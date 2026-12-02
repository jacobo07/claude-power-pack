"""Phase 8 instruments: operational status, docs-vs-runtime, adversarial coverage + mutation, production reality, benchmarks.

Production Reality (contract s18) is run through FRESH PROCESSES against REAL sources with known positive controls,
in a scratch data dir (the real store is not touched). A mock may validate plumbing; it cannot certify this gate.
Every probe is driven from both poles: a positive control that must be found and a negative control that must come back
empty-but-valid, so a check that always passes cannot hide here.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from . import certify as C
from . import http as H
from . import providers as P

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable
PROG = ROOT / "vault" / "programs" / "usie"
BENCH = PROG / "benchmarks"
DATA_CAP_BYTES = 10 * 1024 ** 3

# contract s20 failure classes -> the tests that attack them (a class with no existing test fails the gate)
ADVERSARIAL = {
    "source unavailable": ["test_adversarial::test_auth_limit_and_outage_statuses_fail_over_and_are_reported", "test_degraded::test_no_certified_provider_is_unavailable_with_reasons_not_empty_success"],
    "DNS and connectivity": ["test_adversarial::test_dns_failure_real_transport_is_transport_not_data"],
    "timeouts": ["test_adversarial::test_timeout_real_server_that_hangs", "test_resilience::test_transport_failure_retries_exactly_once_then_stops"],
    "invalid authentication": ["test_adversarial::test_auth_limit_and_outage_statuses_fail_over_and_are_reported"],
    "usage limits": ["test_adversarial::test_auth_limit_and_outage_statuses_fail_over_and_are_reported", "test_resilience::test_422_timeout_slow_down_is_rate_limited_not_blocked"],
    "incompatible response": ["test_resilience::test_bad_payload_and_challenge_are_failures_not_data"],
    "format change": ["test_adversarial::test_format_change_is_bad_payload_and_stores_nothing"],
    "partial results": ["test_adversarial::test_partial_results_items_without_identity_are_dropped_not_invented"],
    "duplicate results": ["test_adversarial::test_duplicate_and_repeated_page_collapse_to_one_identity", "test_identity::test_same_item_from_two_providers_is_one_identity"],
    "faulty pagination": ["test_adversarial::test_duplicate_and_repeated_page_collapse_to_one_identity"],
    "deleted posts": ["test_degraded::test_removed_or_deleted_content_is_flagged_not_hidden"],
    "stale content": ["test_adversarial::test_stale_content_not_reused_after_invalidation"],
    "missing metadata": ["test_adversarial::test_missing_metadata_is_absent_not_zero"],
    "ambiguous identity": ["test_adversarial::test_ambiguous_identity_without_platform_is_refused_before_any_request", "test_identity::test_prefix_and_case_collapse_but_kinds_do_not"],
    "false redundancy between providers": ["test_resilience::test_wrapper_over_same_upstream_is_not_offered_as_fallback"],
    "corrupt cache": ["test_adversarial::test_corrupt_cache_entry_is_a_miss_not_a_crash", "test_adversarial::test_corrupt_evidence_row_does_not_poison_other_reads"],
    "stale cache": ["test_reuse::test_miss_when_unknown_expired_or_invalidated"],
    "unexpected cost": ["test_budget::test_paid_provider_needs_ceiling_and_known_price", "test_budget::test_paid_x_api_is_never_called_by_default"],
    "budget exhaustion": ["test_budget::test_per_provider_request_budget_stops_before_the_network"],
    "failure under concurrency": ["test_adversarial::test_concurrent_failures_keep_store_and_ledger_consistent"],
    "process restart": ["test_resilience::test_restart_keeps_evidence_and_ledger", "test_resilience::test_corrupt_ledger_line_does_not_break_accounting"],
    "job resumption": ["test_adversarial::test_killed_flywheel_cycle_resumes_without_repeating_finished_trials"],
    "external prompt injection": ["test_untrusted::test_injection_text_is_flagged_and_inert_in_prompt_rendering"],
    "valid-looking but semantically wrong": ["test_adversarial::test_semantically_wrong_but_valid_looking_answer_is_not_stored_as_the_requested_item", "test_adversarial::test_community_results_from_another_subreddit_are_excluded_and_flagged"],
}

# each mutant must be KILLED by the suite: (file, old, new, tests that must fail)
MUTANTS = [
    ("modules/usie/router.py", "    items, off = _off_target(op, items, args or {})", "    off = 0", "tests/usie/test_adversarial.py"),
    ("modules/usie/router.py", 'if not isinstance(i.get("id"), str) or not i["id"]:', 'if "id" not in i:', "tests/usie/test_adversarial.py"),
    ("modules/usie/router.py", 'if not miss and op == "retrieve" and not platform:', 'if False:', "tests/usie/test_adversarial.py"),
    ("modules/usie/store.py", "            self.db.execute(\"DELETE FROM query_cache WHERE key=?\", (r[\"key\"],))", "            raise", "tests/usie/test_adversarial.py"),
    ("modules/usie/store.py", "            if row is None or row[\"stale\"]:", "            if row is None:", "tests/usie/test_adversarial.py tests/usie/test_reuse.py"),
    ("modules/usie/evidence.py", '    text = sub(_EMAIL, "[REDACTED_EMAIL]", text)', "    pass", "tests/usie/test_untrusted.py"),
    ("modules/usie/http.py", "    if status == 429:\n        return \"RATE_LIMITED\", \"HTTP 429\"", "    if status == 429:\n        return \"OK\", \"HTTP 429\"", "tests/usie/test_adversarial.py"),
    ("modules/usie/yieldlab.py", "                if key in done:", "                if False:", "tests/usie/test_adversarial.py"),
]


def _run(argv, env=None, timeout=300):
    return subprocess.run(argv, capture_output=True, text=True, cwd=ROOT, env=env, timeout=timeout)


def adversarial() -> int:
    """Coverage: every s20 class maps to tests that exist. Execution: those tests pass."""
    from glob import glob
    names = {}
    for f in glob(str(ROOT / "tests" / "usie" / "test_*.py")):
        names[Path(f).stem] = Path(f).read_text()
    missing = []
    wanted = set()
    for cls, tests in ADVERSARIAL.items():
        if not tests:
            missing.append((cls, "no test mapped"))
        for t in tests:
            mod, fn = t.split("::")
            wanted.add(t)
            if fn not in names.get(mod, ""):
                missing.append((cls, f"{t} does not exist"))
    for cls, why in missing:
        print(f"FAIL {cls}: {why}")
    if missing:
        return 1
    ids = [f"tests/usie/{t.split('::')[0]}.py::{t.split('::')[1]}" for t in sorted(wanted)]
    r = _run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", *ids], timeout=600)
    print(f"classes mapped: {len(ADVERSARIAL)}; tests: {len(ids)}; {r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:]}")
    return r.returncode


def mutation() -> int:
    """Kill every mutant in a scratch copy of the tree. A surviving mutant means a test cannot see that failure."""
    survived = []
    for rel, old, new, tests in [("modules/usie/router.py", "OK, DEGRADED,", "OK, DEGRADED,", "tests/usie/test_adversarial.py tests/usie/test_reuse.py tests/usie/test_untrusted.py")] + MUTANTS:
        control = old == new
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(ROOT / "modules" / "usie", Path(d) / "modules" / "usie", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(ROOT / "tests" / "usie", Path(d) / "tests" / "usie", ignore=shutil.ignore_patterns("__pycache__"))
            for extra in ("conftest.py", "pytest.ini"):
                if (ROOT / extra).is_file():
                    shutil.copy(ROOT / extra, Path(d) / extra)
            (Path(d) / "modules" / "__init__.py").touch()
            (Path(d) / "vault" / "programs" / "usie").mkdir(parents=True)
            shutil.copytree(PROG / "flywheel", Path(d) / "vault" / "programs" / "usie" / "flywheel")
            f = Path(d) / rel
            src = f.read_text()
            if old not in src:
                print(f"FAIL mutant not applicable (target text moved): {rel}: {old[:50]!r}")
                survived.append(rel)
                continue
            f.write_text(src.replace(old, new, 1))
            env = {**os.environ, "USIE_DATA": d + "/data", "USIE_CERT_DIR": str(PROG / "certs"), "PYTHONPATH": d}
            r = subprocess.run([PY, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *tests.split()], capture_output=True, text=True, cwd=d, env=env, timeout=300)
            killed = r.returncode != 0
            if control:
                print(f"{'control ok (unmutated tree passes in the scratch harness)' if not killed else 'CONTROL FAILED: harness itself is broken: ' + r.stdout[-300:]}")
                if killed:
                    survived.append("control")
                continue
            print(f"{'killed  ' if killed else 'SURVIVED'} {rel}: {old.strip()[:60]!r} -> {new.strip()[:30]!r}")
            if not killed:
                survived.append(rel)
    print(f"mutants: {len(MUTANTS)}, survived: {len(survived)}")
    return 1 if survived else 0


def docs_runtime() -> int:
    """Every command SKILL.md documents must dispatch (not 'unknown command'); every dispatched command must be documented."""
    from . import cli
    doc = (ROOT / "skills" / "usie" / "SKILL.md").read_text()
    documented = {m.split()[0] for m in re.findall(r"^\| `([a-z]+[^`]*)`", doc, re.M)}
    documented |= {m for row in re.findall(r"^\| `[^|]*\| ", doc, re.M) for m in re.findall(r"`([a-z]+)", row)} & set(cli.COMMANDS)
    dispatched = set(cli.COMMANDS)
    bad = False
    for c in sorted(documented):
        if c not in dispatched:
            print(f"FAIL documented but not dispatched: {c}")
            bad = True
    for c in sorted(dispatched - documented):
        print(f"FAIL dispatched but undocumented in SKILL.md: {c}")
        bad = True
    print(f"documented={sorted(documented)} dispatched={sorted(dispatched)}")
    return 1 if bad else 0


def status() -> dict:
    """Operational state in one call: certificates, store, ledger health, disk against the 10 GB cap, request totals."""
    from . import router as R
    from .store import Store
    d = H.data_dir()
    size = sum(f.stat().st_size for f in d.rglob("*") if f.is_file())
    certs = {}
    for pid in sorted(__import__("modules.usie.providers", fromlist=["x"]).registry()):
        cert = C.load(pid)
        for cap in (cert or {}).get("capabilities", {}):
            st, why = C.effective_state(cert, cap)
            certs[f"{pid}/{cap}"] = st
    bad_lines = 0
    for fn in ("requests.jsonl", "router_ledger.jsonl"):
        p = d / fn
        for line in (p.read_text(errors="replace").splitlines() if p.is_file() else []):
            try:
                json.loads(line)
            except ValueError:
                bad_lines += 1
    s = Store()
    try:
        rows = s.count()
    finally:
        s.close()
    counts: dict = {}
    for v in certs.values():
        counts[v] = counts.get(v, 0) + 1
    led = R.ledger_summary()
    return {"engine": "usie", "data_dir": str(d), "data_bytes": size, "data_cap_bytes": DATA_CAP_BYTES, "within_cap": size < DATA_CAP_BYTES,
            "evidence_rows": rows, "certified_capabilities": counts, "capabilities": certs, "ledger_unreadable_lines": bad_lines,
            "ledger": led, "paid_providers": "BLOCKED:payment-not-authorised", "operational": bool(counts.get(C.VERIFIED)) and size < DATA_CAP_BYTES,
            "next": "python3 -m modules.usie.cli capabilities | plan OP | skills/usie/SKILL.md"}


# ---- production reality + benchmarks -------------------------------------------------------------------------------
def _cli(env, *a, timeout=240):
    t0 = time.time()
    r = subprocess.run([PY, "-m", "modules.usie.cli", *a], capture_output=True, text=True, cwd=ROOT, env=env, timeout=timeout)
    try:
        out = json.loads(r.stdout)
    except ValueError:
        out = {"_raw": r.stdout[-300:], "_err": r.stderr[-300:]}
    return r.returncode, out, round(time.time() - t0, 3)


def production(write: bool = True) -> tuple[int, dict]:
    scratch = H.data_dir() / f"pr-{int(time.time())}"
    scratch.mkdir(parents=True)
    env = {**os.environ, "USIE_DATA": str(scratch)}
    env.pop("USIE_CERT_DIR", None)
    steps, ok = [], True

    def step(name, cond, detail, secs=None, **kw):
        nonlocal ok
        ok &= bool(cond)
        steps.append({"step": name, "ok": bool(cond), "detail": detail, "seconds": secs, **kw})
        print(f"{'ok  ' if cond else 'FAIL'} {name}: {detail}")
    mi = "--min-interval", "3"
    rc, out, s = _cli(env, "capabilities", "--json")
    step("fresh process discovers certified capabilities", rc == 0 and bool(out), f"{len(out) if isinstance(out, (dict, list)) else 0} capability rows", s)
    rc, st, s = _cli(env, "status")
    step("fresh process reports operational status", rc == 0 and st.get("operational") is True, f"operational={st.get('operational')} certified={st.get('certified_capabilities')}", s)
    rc, plan, s = _cli(env, "plan", "retrieve", "--platform", "reddit")
    step("plan names the provider and the reasons others are excluded", rc == 0 and bool(plan.get("chosen")), f"chosen={plan.get('chosen')}", s)
    rc, r1, s1 = _cli(env, "retrieve", "reddit:post:1ya1a1g", *mi, "--investigation", "pr-a")
    ids = r1.get("evidence_ids") or []
    step("REAL reddit retrieve of a known post (positive control)", rc == 0 and ids == ["reddit:post:1ya1a1g"], f"status={r1.get('status')} ids={ids} requests={r1.get('requests')}", s1, latency=s1, requests=r1.get("requests", 0))
    rc, r2, s2 = _cli(env, "retrieve", "reddit:post:1ya1a1g", *mi, "--investigation", "pr-b")
    step("repeat in a second investigation is served from the cache with zero requests", r2.get("cached") is True and r2.get("requests", 1) == 0, f"cached={r2.get('cached')} requests={r2.get('requests')}", s2, latency=s2)
    rc, r3, s3 = _cli(env, "retrieve", "reddit:post:zzzzzzz", *mi)
    step("REAL negative control: unknown id is a valid empty answer, not an error and not data", rc == 0 and r3.get("evidence_ids") == [], f"status={r3.get('status')} reason={r3.get('reason','')[:70]}", s3, latency=s3, requests=r3.get("requests", 0))
    rc, r4, s4 = _cli(env, "retrieve", "x:post:20", *mi)
    step("REAL x retrieve by id (positive control: tweet 20)", rc == 0 and r4.get("evidence_ids") == ["x:post:20"], f"status={r4.get('status')} ids={r4.get('evidence_ids')}", s4, latency=s4, requests=r4.get("requests", 0))
    rc, r5, s5 = _cli(env, "discover", *mi, "--limit", "10")
    cands = r5.get("candidates") or []
    step("REAL discovery of X posts linked from a public source, with limitations exposed", rc == 0 and len(cands) > 0 and all(c.get("limitations") for c in cands), f"{len(cands)} candidates, limitations on all={all(c.get('limitations') for c in cands)}", s5, latency=s5, requests=r5.get("requests", 0), candidates=len(cands))
    rc, r6, s6 = _cli(env, "search", "--query", "invoices")
    step("global keyword search answers UNAVAILABLE honestly (limitation exposed, no guess)", rc == 1 and r6.get("status") == "UNAVAILABLE" and not r6.get("candidates"), f"status={r6.get('status')} reason={r6.get('reason','')[:60]}", s6)
    rc, r7, s7 = _cli(env, "enrich", "reddit:post:1ya1a1g", "x:post:20")
    step("enrich is store-only (zero requests) and reports provenance", rc == 0 and r7.get("requests") == 0 and len(r7.get("enriched", [])) == 2, f"enriched={len(r7.get('enriched', []))} requests={r7.get('requests')}", s7)
    row = (r7.get("enriched") or [{}])[0]
    step("provenance survives into a NEW process", bool(row.get("providers")) and row.get("sightings", 0) >= 1, f"providers={row.get('providers')} sightings={row.get('sightings')}")
    import sqlite3
    db = sqlite3.connect(scratch / "evidence.sqlite")
    rec = json.loads(db.execute("select record from evidence where evidence_id='reddit:post:1ya1a1g'").fetchone()[0])
    db.close()
    step("record is normalised: author hashed (no raw handle), raw hash, times, observed", rec.get("epistemic") == "OBSERVED" and bool(rec.get("raw_sha256")) and rec.get("author") in (None, "") and bool(rec.get("acquired_at")), f"epistemic={rec.get('epistemic')} author_hash={str(rec.get('author_hash'))[:10]} raw_sha={str(rec.get('raw_sha256'))[:10]}")
    rc, led, s8 = _cli(env, "ledger")
    step("cost and requests are accounted", rc == 0 and led.get("requests", 0) >= 3 and led.get("cost_eur") == 0, f"requests={led.get('requests')} cost_eur={led.get('cost_eur')}", s8)
    rc, ex, s9 = _cli(env, "export", "copy")
    blob = json.dumps(ex)
    os.environ["USIE_DATA"] = str(scratch)   # the control fetch is accounted in the scratch ledger too
    ctl = H.fetch(f"{P.ARCTIC}/posts/ids?ids=t3_1ya1a1g", provider="arctic_shift", purpose="pr-control", min_interval=3)
    handles = {str(d.get("author")) for d in (ctl.json().get("data") or [])} - {"", "None", "[deleted]"} if ctl.ok else set()
    step("result reaches a consumer export; no raw author handle in it (control: the handle exists in the raw record)", rc == 0 and bool(handles) and not any(h.lower() in blob.lower() for h in handles), f"handles checked={len(handles)} export keys={sorted(ex)[:5]}", s9)
    rc, again, _ = _cli(env, "retrieve", "reddit:post:1ya1a1g", *mi, "--no-cache")
    db = sqlite3.connect(scratch / "evidence.sqlite")
    hashes = [r[0] for r in db.execute("select raw_sha256 from sighting where evidence_id='reddit:post:1ya1a1g'")]
    db.close()
    step("reproducible: a forced second acquisition gives the same raw hash", len(hashes) >= 2 and len(set(hashes)) == 1, f"sightings={len(hashes)} distinct hashes={len(set(hashes))}")
    summary = {"verdict": "PASS" if ok else "FAIL", "date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "scratch": str(scratch), "steps": steps}
    if write:
        BENCH.mkdir(parents=True, exist_ok=True)
        (BENCH / "production_reality_last.json").write_text(json.dumps(summary, indent=2, sort_keys=True))
    print(f"PRODUCTION-REALITY: {'PASS' if ok else 'FAIL'} ({sum(s['ok'] for s in steps)}/{len(steps)})")
    return (0 if ok else 1), summary


def bench() -> int:
    """Measure first, then derive targets from the measured baseline (contract s20). Reads the last production run + ledgers."""
    p = BENCH / "production_reality_last.json"
    if not p.is_file():
        print("no production run to measure: run `gate production-reality` first", file=sys.stderr)
        return 1
    run = json.loads(p.read_text())
    net = [s for s in run["steps"] if s.get("latency") is not None and s.get("requests", 0) > 0]
    lat = [s["latency"] for s in net]
    cache = [s for s in run["steps"] if "cache" in s["step"]]
    scratch = Path(run["scratch"])
    req = [json.loads(line) for line in (scratch / "requests.jsonl").read_text().splitlines() if line.strip()]
    ok_req = [r for r in req if r.get("outcome") in ("OK", "NOT_FOUND")]
    import sqlite3
    db = sqlite3.connect(scratch / "evidence.sqlite")
    rows = db.execute("select count(*) from evidence").fetchone()[0]
    sight = db.execute("select count(*) from sighting").fetchone()[0]
    db.close()
    disc = next((s for s in run["steps"] if s["step"].startswith("REAL discovery")), {})
    hist = {}
    real = Path(os.environ.get("USIE_REAL_DATA", str(Path.home() / "missions" / "usie-data"))) / "requests.jsonl"
    if real.is_file():
        recs = []
        for line in real.read_text(errors="replace").splitlines():
            try:
                recs.append(json.loads(line))
            except ValueError:
                pass
        by: dict = {}
        for r in recs:
            by[r.get("outcome")] = by.get(r.get("outcome"), 0) + 1
        hist = {"requests": len(recs), "by_outcome": by, "success_rate": round((by.get("OK", 0) + by.get("NOT_FOUND", 0)) / len(recs), 3) if recs else None,
                "note": "includes certification probes, burst tests and the invalid flywheel cycle 1 (HTTP 429 at 1 req/s): the pessimistic number"}
    base = {
        "date": run["date"], "sample_size_warning": f"clean production run only {len(req)} requests: the floor below is a floor for that run, not a population estimate",
        "success_rate_all_time_ledger": hist, "n_requests": len(req), "evidence_rows": rows, "sightings": sight,
        "latency_s": {"median": round(statistics.median(lat), 2), "max": round(max(lat), 2), "n": len(lat)} if lat else None,
        "success_rate": round(len(ok_req) / len(req), 3) if req else None,
        "coverage": {"platforms_with_acquire": ["reddit", "x"], "global_keyword_search": "UNAVAILABLE (not claimed)", "x_discovery": "linked posts only (biased sample)"},
        "freshness": "raw acquired_at per record; cache TTL 7 days; stale flag on invalidation",
        "duplication_ratio": round(1 - rows / sight, 3) if sight else None,
        "cost_eur_total": 0.0, "cost_per_evidence_eur": 0.0,
        "requests_per_evidence": round(len(req) / rows, 2) if rows else None,
        "cache_efficiency": {"repeat_requests": 0 if any(s["ok"] for s in cache) else None, "note": "repeat investigation served with zero requests"},
        "recovery": "restart, corrupt ledger line, corrupt cache and killed flywheel cycle all covered by the adversarial suite",
        "tokens": {"engine_llm_tokens": 0, "note": "the engine calls no model; tokens are consumed only by the consuming agent"},
        "human_intervention": "none needed after certification; paid providers need Owner authorisation and are BLOCKED",
        "x_discovery_candidates": disc.get("candidates"),
    }
    # targets are derived FROM the baseline, never invented: a future run must not regress against what was measured
    base["targets"] = {
        "success_rate_floor": base["success_rate"], "cache_repeat_requests": 0,
        "median_latency_ceiling_s": round(base["latency_s"]["median"] * 2, 2) if base["latency_s"] else None,
        "duplication_ratio_not_above": base["duplication_ratio"],
        "rule": "targets = measured baseline with a 2x latency allowance; improve only with a new measured run",
    }
    (BENCH / "baseline.json").write_text(json.dumps(base, indent=2, sort_keys=True))
    print(json.dumps(base, indent=2, sort_keys=True))
    return 0
