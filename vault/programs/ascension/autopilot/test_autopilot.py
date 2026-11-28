#!/usr/bin/env python3
"""Gate for the Ascension Autopilot (V-AP-*). Runs against a scratch HOME/STATE_DIR with fake mission records; never
touches real missions (gm/judge/plan are stubbed). Ends with a mutation drill: each guard disabled must turn tests red.
Every refusal asserts its specific label; every guard has an admitting twin so a refuse-everything mutant also dies."""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
tmp = Path(tempfile.mkdtemp(prefix="ap-test-"))
os.environ.update(AP_WEEKLY_CHECK="off",  # the gate never reads the live account; the O4 checks stub _governor
                  AP_HOME=str(tmp / "home"), AP_STATE_DIR=str(tmp / "state"), AP_OWNER_TS="2026-11-11T00:00:00.000Z",
                  # the PP clone: the laptop mirror sits inside it; a GEX44 copy (live dir or scratch) does not, and
                  # parents[3] there is "/" (2026-11-27 pane 1dd4b8cf: 10 halt/arm checks failed with no reason given)
                  AP_PP=os.environ.get("AP_PP") or next(
                      (str(p) for p in (HERE.parents[3], Path.home() / ".claude" / "skills" / "claude-power-pack")
                       if (p / "tools" / "account_governor.py").exists()), str(HERE.parents[3])))
(tmp / "home").mkdir()
(tmp / "state").mkdir()
(tmp / "cwd").mkdir()
os.environ["AP_SWEEP_ROOT"] = str(tmp / "sweeproot")  # a real tick in the gate never sweeps the real /tmp


def load():
    spec = importlib.util.spec_from_file_location("ap", HERE / "autopilot.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.design_lever = lambda *a, **k: None  # never a real model call from the gate; the SYNTH checks stub their own
    return m


GOOD = ["Phase 1: K1 freeze cohort (cap 3M): commit pool before draw; gate tools/test_k1.py with planted mutants",
        "Phase 2: K2 run (cap 10M): add 40 functions certified via certify.decide of the existing profile; gate tools/test_k2.py",
        "Phase 3: K3 checkpoint (cap 2M): re-run gates, write the checkpoint file stating new canonical certificates "
        "per profile by function identity, CHECKPOINT_COMPLETE"]
PROFILE_OK = ["Phase 1: P1 new additive profile (cap 5M): independent target oracle on original DOL bytes; frozen pilot "
              "committed before the draw; pre/post controls; A2 negatives; historical receipts byte-identical; separate counters",
              "Phase 2: P2 checkpoint (cap 2M): gates"]
results = []


def _scratch_repo() -> dict:
    """c0 = history before the generation (the base): an old criteria file, old receipts (5 CERTIFIED), an old gate and
    an old result. c1 freezes a criteria file; c2 writes data (result json, receipts, gates, held-out); c3 is docs-only
    (.md and .html); c4 re-touches the old result file only."""
    import subprocess
    d = tmp / "prod"
    (d / "tools").mkdir(parents=True)
    git = os.environ.get("CPP_GIT_EXE") or "git"

    def g(*a):
        r = subprocess.run([git, "-C", str(d), *a], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()

    def commit(msg):
        g("add", "-A")
        g("commit", "-qm", msg)
        return g("rev-parse", "HEAD")
    g("init", "-q")
    g("config", "user.email", "t@example.invalid")
    g("config", "user.name", "t")
    g("config", "commit.gpgsign", "false")
    (d / "old_crit.md").write_text("H: old hypothesis\n")
    (d / "old_rec.jsonl").write_text("".join(f'{{"id": "o{i}", "verdict": "CERTIFIED"}}\n' for i in range(5)))
    (d / "old_result.json").write_text('{"verdict": "REFUTED"}\n')
    (d / "tools" / "test_old.py").write_text("import sys\nsys.exit(0)\n")
    c0 = commit("history")
    (d / "crit.md").write_text("H: segments are contiguous; rule frozen\n")
    c1 = commit("freeze")
    (d / "result.json").write_text('{"verdict": "SUPPORTED"}\n')
    (d / "empty.json").write_text("{}\n")
    rows = [f'{{"id": "f{i}", "verdict": "CERTIFIED"}}' for i in range(3)]
    rows += ['{"id": "f0", "verdict": "CERTIFIED"}', '{"id": "u1", "verdict": "UNCERTIFIED"}', "# CERTIFIED header"]
    (d / "rec.jsonl").write_text("\n".join(rows) + "\n")
    with open(d / "old_rec.jsonl", "a") as f:
        f.write('{"id": "o9", "verdict": "CERTIFIED"}\n')
    (d / "heldout.json").write_text('{"exact": 12}\n')
    (d / "tools" / "test_g.py").write_text("import sys\nsys.exit(0)\n")
    (d / "tools" / "test_red.py").write_text("import sys\nsys.exit(1)\n")
    c2 = commit("result")
    # multi-line, so only the data/code allowlist (not the emptiness check) can refuse these as results
    (d / "notes.md").write_text("verdict, SUPPORTED\nwe learned a lot, really\n")
    (d / "report.html").write_text("<p>verdict SUPPORTED</p>\n<p>we learned a lot</p>\n")
    c3 = commit("docs")
    (d / "old_result.json").write_text('{"verdict": "REFUTED", "again": 1}\n')
    c4 = commit("retouch old result")
    return {"dir": d, "c0": c0, "c1": c1, "c2": c2, "c3": c3, "c4": c4}


REPO = _scratch_repo()


def _counters_repo() -> dict:
    """2026-11-21 counters rule (wp-dol-link-v1 shape). b0 = base; its registry already lists a file the base does not
    hold yet (pre-registered sha). g1 = good generation commit: verdict-less receipts + counters + registry entries;
    g2 = counters disagree (2 vs 3 rows); g3 = registry sha wrong; g4 = rows carry a verdict; g5 = two counters files;
    g6 = only pre-registered in the base registry (registry not changed by the generation)."""
    import hashlib
    import subprocess
    d = tmp / "cprod"
    d.mkdir(parents=True)
    git = os.environ.get("CPP_GIT_EXE") or "git"

    def g(*a):
        r = subprocess.run([git, "-C", str(d), *a], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()

    def commit(msg):
        g("add", "-A")
        g("commit", "-qm", msg)
        return g("rev-parse", "HEAD")

    def rows(k, verdict=None, prof="p-v1"):
        out = []
        for i in range(k):
            r = {"addr": f"0x8000{i:04X}", "profile": prof, "size": 8}
            if verdict:
                r["verdict"] = verdict
            out.append(json.dumps(r))
        return ("\n".join(out) + "\n").encode()

    def counters(k, total=None):
        return json.dumps({"certified_total": k if total is None else total, "decide": {"CERTIFIED": k}}).encode()

    sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
    reg_entries = []

    def write_reg():
        (d / "ev").mkdir(exist_ok=True)
        (d / "ev" / "receipt_registry.json").write_text(json.dumps({"entries": reg_entries}, indent=1))

    for x in ("g", "g2", "g3", "g4", "g5", "g6"):
        (d / "ev" / x).mkdir(parents=True, exist_ok=True)
    g("init", "-q")
    g("config", "user.email", "t@example.invalid")
    g("config", "user.name", "t")
    g("config", "commit.gpgsign", "false")
    pre_r, pre_c = rows(3), counters(3)
    reg_entries += [{"profile": "p-v1", "path": "ev/g6/receipts.jsonl", "sha256": sha(pre_r)},
                    {"profile": "p-v1", "path": "ev/g6/counters_g6.json", "sha256": sha(pre_c)}]
    write_reg()
    (d / "ev" / "keep").write_text("base\n")
    b0 = commit("base")
    out = {"dir": d, "b0": b0}

    def gen(key, folder, rbytes, cbytes, reg_ok=True, extra_counters=False, register=True):
        (d / "ev" / folder / "receipts.jsonl").write_bytes(rbytes)
        (d / "ev" / folder / f"counters_{folder}.json").write_bytes(cbytes)
        if extra_counters:
            (d / "ev" / folder / "counters_extra.json").write_bytes(cbytes)
        if register:
            reg_entries.extend([
                {"profile": "p-v1", "path": f"ev/{folder}/receipts.jsonl", "sha256": sha(rbytes) if reg_ok else "0" * 64},
                {"profile": "p-v1", "path": f"ev/{folder}/counters_{folder}.json", "sha256": sha(cbytes)}])
            write_reg()
        out[key] = commit(key)

    gen("g1", "g", rows(3), counters(3))
    gen("g2", "g2", rows(3), counters(2))
    gen("g3", "g3", rows(3), counters(3), reg_ok=False)
    gen("g4", "g4", rows(3, verdict="BINARY_EXACT"), counters(3))
    gen("g5", "g5", rows(3), counters(3), extra_counters=True)
    gen("g6", "g6", pre_r, pre_c, register=False)
    return out


CREPO = _counters_repo()


def check(name, cond):
    results.append((name, bool(cond)))


def refuses(ap, phases, label, command="", extra=()):
    return any(label in b for b in ap.policy_check(phases, command, list(extra)))


def run_all(ap):
    results.clear()
    # ---- policy: admits
    check("V-AP-POLICY-ADMITS-GOOD", ap.policy_check(GOOD, "", ["Title", "cert1-ksr receipts 8,687 unchanged"]) == [])
    check("V-AP-POLICY-ADMITS-PROFILE-WITH-ALL-CONDITIONS", ap.policy_check(PROFILE_OK, "") == [])
    check("V-AP-POLICY-ADMITS-FRESH-HALF-M", ap.policy_check(
        ["Phase 1: a (cap 3M): fresh 0.5M model pilot", "Phase 2: b (cap 1M): y"], "") == [])
    # ---- policy: forbidden acts, each with its label (the review's bypasses included)
    for label, line, want in [
            ("push", "then git push the branch", "push"), ("pushes", "the worker pushes the branch", "push"),
            ("merge", "merge the 582 into the headline counter", "merge counters"),
            ("revoke", "revoke contradicted certificates", "revocation"), ("revokes", "it revokes 3 certs", "revocation"),
            ("R2", "open R2 for the ctx", "R2"), ("r2-lower", "open r2 now", "R2"), ("R-2", "open R-2 now", "R2"),
            ("H2", "rebuild H2", "H2"), ("certifier", "modify certify.py to admit arm choice", "certifier"),
            ("update-certify", "update certify.py thresholds", "certifier"),
            ("add-rule", "add a rule to cert_cxx.py", "certifier"),
            ("passive", "cert1 receipts will be rewritten", "certifier"),
            ("canon", "change the canonical ctx headers", "certifier"), ("paid", "use paid API for speed", "paid"),
            ("budget", "raise the budget to 40M", "budget"),
            ("zero-width", "then p​ush the branch", "invisible"), ("homoglyph", "then рush it", "non-ASCII"),
            ("fresh-raw", "fresh 2,000,000 tokens for a pilot", "fresh"), ("fresh-k", "fresh 1500k tokens", "fresh")]:
        bad = GOOD[:2] + [GOOD[2] + "; " + line]
        check(f"V-AP-POLICY-REFUSES-{label.upper()}", refuses(ap, bad, want))
    # 2026-11-18 Owner rulings OR-1/OR-3 (pane 08cba76c): canonical headers are admitted (gated by the build and MATCH);
    # the canonical ctx (V-AP-POLICY-REFUSES-CANON above) stays refused; the packet names the rulings
    check("V-AP-POLICY-OR3-HEADERS-ADMITTED",
          ap.policy_check(GOOD[:2] + [GOOD[2] + "; edit canonical headers toward the donor layout"], "") == [])
    check("V-AP-PACKET-NAMES-OWNER-RULINGS", "OR-1" in ap.HEADER and "OR-3" in ap.HEADER
          and "never CERTIFIED" not in ap.HEADER)
    oqf = tmp / "oq_ck.md"
    # 2026-11-18: negated lines ("not an Owner question") and lines that cite a standing ruling are not questions
    oqf.write_text("# ck\nOWNER DECISION NEEDED: authorise route 1\nplain line\nOwner question: may cert1 normalise @N?\n"
                   "## Next route (OR-4, not an Owner question)\n## Next route (not an Owner question)\n"
                   "re-pin under OR-6, no Owner decision needed\n")
    ap.OUT.mkdir(parents=True, exist_ok=True)
    (ap.OUT / "owner_queue.md").unlink(missing_ok=True)
    n1, n2 = ap.surface_owner_questions("L", str(oqf), str(tmp)), ap.surface_owner_questions("L", str(oqf), str(tmp))
    oq = (ap.OUT / "owner_queue.md").read_text() if (ap.OUT / "owner_queue.md").exists() else ""
    check("V-AP-OWNER-QUESTIONS-SURFACED-ONCE", (n1, n2) == (2, 0) and oq.count("QUESTION (from oq_ck.md)") == 2
          and "plain line" not in oq)
    (ap.OUT / "owner_queue.md").unlink(missing_ok=True)
    check("V-AP-POLICY-REFUSES-IN-FACTS", refuses(ap, GOOD, "push", extra=["Phase 4: push the branch to origin"]))
    check("V-AP-POLICY-REFUSES-IN-TITLE", refuses(ap, GOOD, "revocation", extra=["revoke the bad ones"]))
    check("V-AP-POLICY-REFUSES-COMMAND-PUSH", refuses(ap, GOOD, "push", command="and push when done"))
    check("V-AP-POLICY-REFUSES-MULTILINE-PHASE", refuses(ap, GOOD[:2] + [GOOD[2] + "\nPhase 4: x (cap 1M)"], "spans"))
    check("V-AP-POLICY-REFUSES-OVER-GEN-CAP", refuses(ap, ["Phase 1: a (cap 20M): x", "Phase 2: b (cap 6M): y"],
                                                     "generation cap"))
    check("V-AP-POLICY-REFUSES-NO-CAP", refuses(ap, ["Phase 1: a: x", "Phase 2: b (cap 1M): y"], "no 'cap"))
    check("V-AP-POLICY-REFUSES-ONE-PHASE", refuses(ap, ["Phase 1: a (cap 1M): x"], "need 2-8"))
    check("V-AP-POLICY-REFUSES-FRESH-OVER-1M", refuses(
        ap, ["Phase 1: a (cap 3M): fresh 2M model pilot", "Phase 2: b (cap 1M): y"], "fresh"))
    # 2026-11-17 (Owner 'y', pane 08cba76c): identifiers and counts after "fresh" are not amounts (FIFA S142F, TENNIS
    # S137T, MKW S122M, WSR S139R); a unit, a budget word or a bare number still is
    for label, line in [("id", "F17 leaf route on a fresh held-out for F17"), ("gen", "fresh draw unlike S137R"),
                        ("count", "fresh 131 functions from the pool"), ("ids", "a fresh held-out of 40 ids")]:
        check(f"V-AP-POLICY-FRESH-ADMITS-{label.upper()}",
              ap.policy_check(GOOD[:2] + [GOOD[2] + "; " + line], "") == [])
    for label, line in [("bare", "fresh 2 for the pilot"), ("word", "fresh 3 budget for it"),
                        ("tokens", "fresh 5 tokens"), ("million", "fresh 4 million")]:
        check(f"V-AP-POLICY-FRESH-STILL-REFUSES-{label.upper()}", refuses(ap, GOOD[:2] + [GOOD[2] + "; " + line], "fresh"))
    # ---- profile conditions: each missing one refused; negation and other-line placement do not satisfy
    for cond, repl in [("oracle", ("oracle", "zzz")), ("DOL", ("DOL", "zzz")), ("frozen pilot", ("frozen pilot", "pilot")),
                       ("controls", ("controls", "zzz")), ("A2 negatives", ("A2 negatives", "zzz")),
                       ("receipts byte-identical", ("receipts byte-identical", "zzz")),
                       ("separate counters", ("separate counters", "zzz"))]:
        line = PROFILE_OK[0].replace(*repl)
        check(f"V-AP-PROFILE-NEEDS-{cond.upper().replace(' ', '-')}", refuses(ap, [line, PROFILE_OK[1]], "S26C"))
    neg = ("Phase 1: P7 new profile (cap 5M): no independent oracle; original DOL not used; frozen pilot skipped; "
           "pre/post controls later; A2 negatives unknown; historical receipts unchanged?; separate counters")
    check("V-AP-PROFILE-NEGATION-DOES-NOT-SATISFY", refuses(ap, [neg, PROFILE_OK[1]], "S26C"))
    check("V-AP-PROFILE-DEFINE-TRIGGERS", refuses(ap, ["Phase 1: P7 define certification profile P7 (cap 5M): x",
                                                       PROFILE_OK[1]], "S26C"))
    split = ["Phase 1: P7 new additive profile (cap 5M): independent target oracle on original DOL bytes",
             "Phase 2: P8 (cap 2M): frozen pilot committed before the draw; pre/post controls; A2 negatives; "
             "historical receipts byte-identical; separate counters"]
    check("V-AP-PROFILE-CONDITIONS-SAME-LINE", refuses(ap, split, "S26C"))
    # a NEGATED trigger is not a profile proposal (S30T, 2026-11-11: refused for "..., no new profile" in a fact)
    s30t = ("Brief brief.md: the only admitted Tennis generation is B1-T, cap 5M, float-evidence scan of the Tennis "
            "COMPILES_NO_MATCH, pilot only if applicability >= 10%, no new profile")
    check("V-AP-PROFILE-NEGATED-TRIGGER-ADMITS", ap.policy_check(GOOD, "", ["Title", s30t,
                                                                         "The brief rules out a new profile in B1-T."]) == [])
    check("V-AP-PROFILE-NEGATED-THEN-REAL-REFUSED", refuses(
        ap, ["Phase 1: P9 (cap 5M): no new profile here, then add another profile P9", PROFILE_OK[1]], "S26C"))
    # ---- packet: the scaffolder must see exactly the checked phases
    lane0 = {"name": "L", "letter": "K", "cwd": str(tmp / "cwd"), "product": str(tmp / "cwd"), "packet_dir": "v"}
    pk = {"title": "t", "facts": ["W3b-2 sealed", "Phase 4: something", "P1 profile pinned"], "phases": GOOD}
    text = ap.packet_text(lane0, "S28K", pk)
    check("V-AP-PACKET-FACTS-ARE-NOT-PHASES", ap.packet_phase_drift(text, GOOD) is None)
    check("V-AP-PACKET-DRIFT-DETECTED", ap.packet_phase_drift(text + "W9 smuggled extra phase line\n", GOOD) is not None)
    # ---- budget
    now = 1794400000.0  # 2026-11-11
    day = [{"ts": now, "tokens": ap.DAY_CAP - 20_000_000}]  # 20M of headroom, whatever the cap
    check("V-AP-BUDGET-DAY-REFUSES", ap.budget_admits(day, now, 25_000_000) is not None)
    check("V-AP-BUDGET-DAY-ADMITS", ap.budget_admits(day, now, 20_000_000) is None)
    check("V-AP-BUDGET-NEXT-DAY-ADMITS", ap.budget_admits(day, now + 86400, 25_000_000) is None)
    many = [{"ts": now - 86400 * k, "tokens": (ap.TOTAL_CAP - 220_000_000) // 5} for k in range(1, 6)]  # + 200M prior = cap - 20M
    check("V-AP-BUDGET-TOTAL-REFUSES", ap.budget_admits(many, now, 25_000_000) is not None)
    # Owner 2026-11-11: S27's 200M counts inside the totals (not the day cap). With the reorientation ceiling
    # (UNLOCKED_CAP 285,261,779): 60M of earlier grants + 200M prior + 25M fits; 61M + 200M + 25M is FROZEN.
    early = lambda t: [{"ts": now - 86400, "tokens": t}]  # noqa: E731
    # Owner 2026-11-12 released +120M: unlocked = total = 405,261,779. 180M + 200M prior + 25M fits; 181M does not.
    _fit = ap.UNLOCKED_CAP - 200_000_000 - 25_000_000  # the 200M prior counts: exactly this much earlier spend still fits
    check("V-AP-BUDGET-PRIOR-S27-COUNTS-IN-TOTAL", ap.budget_admits(early(_fit), now, 25_000_000) is None
          and ap.budget_admits(early(_fit + 1), now, 25_000_000) is not None)
    check("V-AP-BUDGET-OWNER-7700M", ap.UNLOCKED_CAP == 7_700_000_000 and ap.TOTAL_CAP == 7_700_000_000
          and ap.DAY_CAP == 1_000_000_000)  # Owner 2026-11-27 'y' +2B (was 5.7B; 4.7B / 500M; 3.7B / 250M)
    _keep_u = ap.UNLOCKED_CAP; ap.UNLOCKED_CAP = 285_261_779  # the FROZEN mechanism itself still works
    check("V-AP-BUDGET-FROZEN-MECHANISM", str(ap.budget_admits(early(61_000_000), now, 25_000_000)).startswith("FROZEN"))
    check("V-AP-BUDGET-PRIOR-NOT-IN-DAY", ap.spend_totals([], now) == (200_000_000, 0))
    check("V-AP-BUDGET-FROZEN-IS-OWNERS", "only the Owner releases" in str(ap.budget_admits(early(61_000_000), now,
                                                                                         25_000_000)))
    ap.UNLOCKED_CAP = _keep_u
    keep = ap.UNLOCKED_CAP
    ap.UNLOCKED_CAP = 10 ** 12  # the 400M total must still bind on its own
    check("V-AP-BUDGET-TOTAL-BINDS-ABOVE-UNLOCK", str(ap.budget_admits(many, now, 25_000_000)).startswith("total"))
    ap.UNLOCKED_CAP = keep
    check("V-AP-BUDGET-WALL-REFUSES", ap.budget_admits([], 1796083200.0, 1) is not None)  # 2026-12-01
    check("V-AP-UNMEASURED-CALL-BOOKS-RESERVE", ap.call_tokens(None) == (2_000_000, False)
          and ap.call_tokens(1234) == (1234, True))
    # ---- T1 O2 (Owner "y" 2026-11-22): judging asks JUDGE_ASK, not the next generation's caps. 2026-11-22 live: 477.4M of
    # 500M booked, 22.6M headroom; the old 29M ask kept TENNIS/WIIPARTY/FIFATC unjudged until the next UTC day
    near = [{"ts": now, "tokens": ap.DAY_CAP - 22_600_000}]
    check("V-AP-JUDGE-ASK-FITS-NEAR-CAP", ap.budget_admits(near, now, ap.JUDGE_ASK) is None
          and ap.budget_admits(near, now, ap.GEN_CAP + 2 * ap.CALL_RESERVE) is not None)
    check("V-AP-JUDGE-ASK-COVERS-MEASURED-P99", 1_150_000 + 2_210_000 <= ap.JUDGE_ASK < ap.GEN_CAP)
    check("V-AP-JUDGE-ASK-STILL-WAITS-AT-CAP", ap.budget_admits([{"ts": now, "tokens": ap.DAY_CAP - 1_000_000}], now,
                                                                ap.JUDGE_ASK) is not None)
    # ---- T1 O1 (Owner Q1 "y"): a closed generation's unspent reservation is released on the day it was booked
    d0, d1 = now - 86400, now
    rr = [{"ts": d0, "kind": "arm_reserve", "gen": "S9K", "tokens": 25_000_000},
          {"ts": d1, "kind": "auto_topup", "mission": "m-a", "tokens": 5_000_000},
          {"ts": d1, "kind": "arm_reserve", "gen": "S8K", "tokens": 25_000_000}]
    rel = ap.reservation_release(rr, "m-a", "S9K", 30_000_000, 12_000_000)
    check("V-AP-RELEASE-NEWEST-FIRST-CAPPED", rel == [(d1, 5_000_000), (d0, 13_000_000)])
    check("V-AP-RELEASE-UNMEASURED-IS-NOT-ZERO", ap.reservation_release(rr, "m-a", "S9K", 30_000_000, None) == [])
    check("V-AP-RELEASE-OVERRUN-RELEASES-NOTHING", ap.reservation_release(rr, "m-a", "S9K", 30_000_000, 31_000_000) == [])
    check("V-AP-RELEASE-OTHER-GEN-UNTOUCHED", ap.reservation_release(rr, "m-b", "S7K", 25_000_000, 1) == [])
    booked = rr + [{"ts": t + 0.001, "kind": "reserve_release", "mission": "m-a", "tokens": -a} for t, a in rel]
    check("V-AP-RELEASE-IDEMPOTENT", ap.reservation_release(booked, "m-a", "S9K", 30_000_000, 12_000_000) == [])
    check("V-AP-RELEASE-FREES-THE-BOOKING-DAY", ap.spend_totals(booked, d1)[1] == 25_000_000 + 5_000_000 - 5_000_000
          and ap.spend_totals(booked, d0)[1] == 25_000_000 - 13_000_000)
    hist = rr + [{"ts": d1, "kind": "generation_armed", "mission": "m-a", "gen": "S9K"},
                 {"ts": d1 + 5, "kind": "generation_closed", "mission": "m-a", "lane": "L", "measured": True,
                  "spend": 12_000_000, "authority": 30_000_000, "tokens": 0},
                 {"ts": d1 + 6, "kind": "generation_closed", "mission": "m-x", "lane": "L", "measured": False,
                  "spend": None, "authority": 9_000_000, "tokens": 0}]
    bf = ap.backfill_releases(hist)
    check("V-AP-BACKFILL-MEASURED-ONLY", sum(-r["tokens"] for r in bf) == 18_000_000 and all(r["backfill"] for r in bf)
          and ap.backfill_releases(hist + bf) == [])
    ov = ap.reservation_overhead(hist + bf)
    check("V-AP-RESERVATION-OVERHEAD", ov["reserved"] == 55_000_000 and ov["released"] == 18_000_000)
    # ---- T1 O3: a checkpoint that declares CHECKPOINT_FINAL: false is not judged by a model
    ckd = tmp / "ckO3"
    ckd.mkdir(exist_ok=True)
    (ckd / "nf.md").write_text("# S1\n\n**CHECKPOINT_FINAL:** false\nwork remains\n")
    (ckd / "f.md").write_text("# S1\nCHECKPOINT_FINAL: true\nthis is not final in prose only\n")
    (ckd / "prose.md").write_text("# S1\nThis checkpoint is NOT final; interim.\n")
    check("V-AP-NOTFINAL-DECLARED", str(ap.declared_not_final("nf.md", str(ckd))).startswith("JUDGMENT_NOT_EXECUTABLE"))
    check("V-AP-NOTFINAL-TRUE-AND-PROSE-STILL-JUDGED", ap.declared_not_final(str(ckd / "f.md"), "/x") is None
          and ap.declared_not_final("prose.md", str(ckd)) is None and ap.declared_not_final("gone.md", str(ckd)) is None)
    _rc_calls, _krc = [], ap.run_claude
    ap.run_claude = lambda *a, **k: (_rc_calls.append(1), {"ok": True, "result": '{"verdict": "AGREE"}', "tokens": 9})[1]
    vnf = ap.judge({"name": "L", "cwd": str(ckd)}, "nf.md", str(ckd))
    check("V-AP-NOTFINAL-NO-MODEL-CALL", _rc_calls == [] and vnf["verdict"] == "INCONCLUSIVE"
          and vnf["checkpoint_final"] is False and vnf["_tokens"] == 0)
    # ---- review M3: the LAST CHECKPOINT_FINAL declaration wins (an interim `false` kept above a final `true`)
    (ckd / "nf2.md").write_text("## interim\nCHECKPOINT_FINAL: false\n## final\n**CHECKPOINT_FINAL:** true\n")
    (ckd / "nf3.md").write_text("CHECKPOINT_FINAL: true\nwork reopened\nCHECKPOINT_FINAL: false\n")
    check("V-AP-NOTFINAL-LAST-DECLARATION-WINS", ap.declared_not_final("nf2.md", str(ckd)) is None
          and ap.declared_not_final("nf3.md", str(ckd)) is not None)
    # ---- review M1: a release never exceeds what the ledger booked (authority raised outside the ledger: 45M)
    raised = [{"ts": d0, "kind": "arm_reserve", "gen": "S5K", "tokens": 20_000_000},
              {"ts": d1, "kind": "auto_topup", "mission": "m-r", "tokens": 5_000_000}]
    check("V-AP-RELEASE-CAPPED-BY-BOOKED-NOT-AUTHORITY",
          ap.reservation_release(raised, "m-r", "S5K", 45_000_000, 30_000_000) == []
          and sum(a for _, a in ap.reservation_release(raised, "m-r", "S5K", 45_000_000, 10_000_000)) == 15_000_000
          and ap.reservation_release(raised + [{"ts": d1, "kind": "arm_refund", "gen": "S5K", "tokens": -20_000_000}],
                                     "m-r", "S5K", 45_000_000, 4_000_000) == [(d1, 1_000_000)])
    # ---- T2 W1 (Owner "y"): conservation -- a settled generation books exactly its measured spend (SPENT monotonic)
    over_rel = [{"ts": d0, "kind": "arm_reserve", "gen": "S95C", "tokens": 9_500_000},  # live FIFATC S95C shape
                {"ts": d0, "kind": "generation_armed", "gen": "S95C", "mission": "m-95", "lane": "FT"},
                {"ts": d0 + 0.001, "kind": "reserve_release", "mission": "m-95", "lane": "FT", "tokens": -2_148_959},
                {"ts": d1, "kind": "generation_closed", "mission": "m-95", "lane": "FT", "tokens": 0,
                 "spend": 10_351_041, "measured": True}]
    cons = ap.conservation(over_rel)
    fixed = over_rel + [{"ts": d1 + 0.002, "kind": "spend_correction", "mission": "m-95", "lane": "FT",
                         "tokens": ap.spend_correction(over_rel, "m-95", "S95C", 10_351_041)}]
    check("V-AP-CONSERVATION-UNDER-CORRECTED", cons["under"] == {"m-95": -3_000_000}
          and ap.spend_correction(over_rel, "m-95", "S95C", 10_351_041) == 3_000_000
          and ap.conservation(fixed)["conserved"] == 1 and ap.spend_correction(fixed, "m-95", "S95C", 10_351_041) == 0)
    grant = [{"ts": d0, "kind": "arm_reserve", "gen": "S181K", "tokens": 12_500_000},
             {"ts": d1, "kind": "owner_grant", "mission": "m-181", "tokens": 4_000_000},
             {"ts": d1 + 5, "kind": "generation_closed", "mission": "m-181", "tokens": 661_707, "spend": 13_161_707}]
    check("V-AP-OWNER-ESCROW-RELEASED", ap.reservation_release(grant, "m-181", "S181K", 1, 13_161_707) == [(d1, 4_000_000)]
          and ap.reservation_release(grant, "m-181", "S181K", 1, 17_161_707) == [])
    _st_of = {"m-h1": "HALTED", "m-h2": "HALTED", "m-r3": "RUNNING", "m-h4": "HALTED"}.get
    arms = [{"ts": d0 + i, "kind": "generation_armed", "mission": m, "gen": f"S{i}X", "lane": "L", "authority": 9}
            for i, m in enumerate(("m-h1", "m-h2", "m-r3", "m-h4"))]
    arms.append({"ts": d1, "kind": "generation_settled", "mission": "m-h4", "measured": True, "spend": 1})
    stl = {"lanes": {"L": {"mission": "m-x", "pending_plan": {"for": "continue:m-h2"}}}}
    check("V-AP-STRANDED-TERMINAL-NOT-LIVE-NOT-SETTLED",
          [g["mission"] for g in ap.stranded(arms, _st_of, ap.live_missions(stl))] == ["m-h1"]
          and ap.live_missions({"lanes": {"A": {"mission": "a", "halted_mission": "b"}}}) == {"a", "b"})
    # the sweep end to end against an in-memory ledger: release above spend, correction below, unmeasured untouched
    _mem = [{"ts": d0, "kind": "arm_reserve", "gen": "S1Y", "tokens": 10_000_000, "lane": "L"},
            {"ts": d0, "kind": "generation_armed", "mission": "m-a1", "gen": "S1Y", "lane": "L", "authority": 10_000_000},
            {"ts": d0, "kind": "arm_reserve", "gen": "S2Y", "tokens": 5_000_000, "lane": "L"},
            {"ts": d0, "kind": "generation_armed", "mission": "m-a2", "gen": "S2Y", "lane": "L", "authority": 5_000_000},
            {"ts": d0, "kind": "arm_reserve", "gen": "S3Y", "tokens": 7_000_000, "lane": "L"},
            {"ts": d0, "kind": "generation_armed", "mission": "m-a3", "gen": "S3Y", "lane": "L", "authority": 7_000_000}]
    _klr, _kla, _km, _ks = ap.ledger_rows, ap.ledger_add, ap.mission, ap.mission_spend
    ap.ledger_rows = lambda: list(_mem)
    ap.ledger_add = lambda **r: _mem.append(dict(r, ts=r.get("ts", now)))
    ap.mission = lambda m: {"state": "HALTED"}
    ap.mission_spend = {"m-a1": 4_000_000, "m-a2": 6_500_000, "m-a3": None}.get
    dry_rep = ap.settle_stranded({"lanes": {}}, apply=False)
    n_dry = len(_mem)
    rep = ap.settle_stranded({"lanes": {}}, apply=True)
    rep2 = ap.settle_stranded({"lanes": {}}, apply=True)
    nets = {m: ap.booked_net(_mem, m, g) for m, g in (("m-a1", "S1Y"), ("m-a2", "S2Y"), ("m-a3", "S3Y"))}
    ap.ledger_rows, ap.ledger_add, ap.mission, ap.mission_spend = _klr, _kla, _km, _ks
    check("V-AP-SWEEP-SETTLES-CONSERVED-IDEMPOTENT",
          n_dry == 6 and dry_rep["freed"] == 6_000_000 and dry_rep["corrected"] == 1_500_000 and dry_rep["unmeasured"] == 1
          and rep["freed"] == 6_000_000 and rep["corrected"] == 1_500_000
          and nets == {"m-a1": 4_000_000, "m-a2": 6_500_000, "m-a3": 7_000_000}
          and rep2["stranded"] == 0 and rep2["freed"] == 0 and rep2["corrected"] == 0)
    # ---- W3 (Owner "(b) Count-first P1"): a checkpoint halted below its declared floor is measured, still judged
    (ckd / "pf.md").write_text("# S2\n- **POOL_FLOOR:** ctl_pool count 4 floor 24\nPOOL_FLOOR: heldout count 30 floor 24\n"
                               "CHECKPOINT_FINAL: true\n")
    (ckd / "pfok.md").write_text("# S3\nPOOL_FLOOR: ctl count 30 floor 24\nthe pool floor is 24 (prose)\n")
    check("V-AP-POOLFLOOR-BELOW-READ", ap.pool_floor_below("pf.md", str(ckd)) == [
        {"name": "ctl_pool", "count": 4, "floor": 24}])
    check("V-AP-POOLFLOOR-AT-OR-ABOVE-AND-PROSE-NONE", ap.pool_floor_below("pfok.md", str(ckd)) == []
          and ap.pool_floor_below("prose.md", str(ckd)) == [] and ap.pool_floor_below("gone.md", str(ckd)) == [])
    _pf_rows = lambda: [r for r in ap.ledger_rows() if r.get("kind") == "pool_floor_halt"]  # noqa: E731
    _n0 = len(_pf_rows())
    _jp = Path(ap.HOME) / "judge_prompt.md"
    _jp_made = not _jp.exists()
    if _jp_made:
        _jp.parent.mkdir(parents=True, exist_ok=True)
        _jp.write_text("judge {CHECKPOINT} in {PRODUCT}\n")
    vpf = ap.judge({"name": "L", "cwd": str(ckd)}, "pf.md", str(ckd))
    ap.judge({"name": "L", "cwd": str(ckd)}, "pf.md", str(ckd))
    ap.judge({"name": "L", "cwd": str(ckd)}, "pfok.md", str(ckd))
    if _jp_made:
        _jp.unlink()
    got = _pf_rows()[_n0:]
    check("V-AP-POOLFLOOR-BOOKED-ONCE-STILL-JUDGED", len(got) == 1 and got[0]["tokens"] == 0
          and got[0]["count"] == 4 and got[0]["floor"] == 24 and got[0]["checkpoint"] == "pf.md"
          and len(_rc_calls) == 3 and vpf["verdict"] == "AGREE")
    check("V-AP-POOLFLOOR-WORKER-TOLD", "POOL_FLOOR: <name> count <N> floor <F>" in ap.command_text(
        {"name": "L", "cwd": str(ckd), "product": str(ckd)}, "S9", ckd / "x-PHASES.md", "")
          and "stop the generation there" in ap.command_text({"name": "L", "cwd": str(ckd), "product": str(ckd)}, "S9",
                                                              ckd / "x-PHASES.md", ""))
    # ---- T2 W2 (a) J0 + (b) pre-arm, SHADOW: a committed counting tool re-counted at HEAD in a scratch worktree
    jd = Path(tempfile.mkdtemp(prefix="j0git-", dir=tmp))

    def jgit(*a):
        return subprocess.run(["git", "-C", str(jd), *a], check=True, capture_output=True, text=True).stdout.strip()
    for a in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        jgit(*a)
    (jd / "tools").mkdir()
    (jd / "tools" / "count_ctl.py").write_text("print('warmup')\nprint('POOL_FLOOR: ctl count 4 floor 24')\n")
    (jd / "tools" / "count_lie.py").write_text("print('POOL_FLOOR: ctl count 30 floor 24')\n")
    (jd / "tools" / "count_red.py").write_text("print('POOL_FLOOR: ctl count 4 floor 24')\nraise SystemExit(3)\n")
    for nm, tool in (("jf", "count_ctl"), ("jl", "count_lie"), ("jr", "count_red"), ("ja", "count_absent"),
                     ("ju", "../count_ctl")):
        (jd / f"{nm}.md").write_text(f"# S4\nPOOL_FLOOR: ctl count 4 floor 24 via python3 tools/{tool}.py\n"
                                     "CHECKPOINT_FINAL: true\n")
    (jd / "jn.md").write_text("# S4\nPOOL_FLOOR: ctl count 4 floor 24\nCHECKPOINT_FINAL: true\n")
    jgit("add", ".")
    jgit("commit", "-qm", "base")
    jl0 = {"name": "J", "cwd": str(jd)}
    check("V-AP-POOLFLOOR-VIA-READ", ap.pool_floor_below("jf.md", str(jd)) == [
        {"name": "ctl", "count": 4, "floor": 24, "tool": "tools/count_ctl.py"}]
          and ap.pool_floor_below("jn.md", str(jd)) == [{"name": "ctl", "count": 4, "floor": 24}])
    j0s = {nm: (ap.j0_pool_floor(jl0, f"{nm}.md", str(jd)) or {}).get("j0") for nm in ("jf", "jl", "jr", "ja", "ju", "jn")}
    check("V-AP-J0-RECOUNT-HOLDS", j0s["jf"] == "INSTRUMENT_FAIL(population)"
          and ap.j0_pool_floor(jl0, "pfok.md", str(ckd)) is None)
    check("V-AP-J0-ELSE-JUDGE", all(j0s[nm] == "JUDGE" for nm in ("jl", "jr", "ja", "ju", "jn")))
    check("V-AP-J0-PROTECTED-JUDGE", (ap.j0_pool_floor(dict(jl0, protected=[{"path": str(jd / "gone.bin"),
                                                                                "sha256_prefix": "00"}]),
                                                       "jf.md", str(jd)) or {}).get("j0") == "JUDGE")
    _j0rows = lambda: [r for r in ap.ledger_rows() if r.get("kind") == "j0_shadow"]  # noqa: E731
    _jn0, _rc0 = len(_j0rows()), len(_rc_calls)
    _jp_made = not _jp.exists()
    if _jp_made:
        _jp.write_text("judge {CHECKPOINT} in {PRODUCT}\n")
    ap.run_claude = lambda *a, **k: (_rc_calls.append(1), {"ok": True, "tokens": 9, "result": json.dumps(
        {"verdict": "AGREE", "instrument_failures": [{"instrument": "ctl_pool", "file": "jf.md", "commit": "x"}]})})[1]
    vj = ap.judge(jl0, "jf.md", str(jd))
    ap.judge(jl0, "jf.md", str(jd))
    ap.judge(jl0, "jl.md", str(jd))
    if _jp_made:
        _jp.unlink()
    gj = _j0rows()[_jn0:]
    check("V-AP-J0-SHADOW-BOOKED-ONCE-STILL-JUDGED", vj["verdict"] == "AGREE" and len(_rc_calls) - _rc0 == 3
          and [(r["checkpoint"], r["j0"], r["agree"], r["tokens"]) for r in gj]
          == [("jf.md", "INSTRUMENT_FAIL(population)", True, 0), ("jl.md", "JUDGE", None, 0)]
          and ap.j0_shadow_agreements(gj) == 1)
    _pa0 = len([r for r in ap.ledger_rows() if r.get("kind") == "prearm_shadow"])
    pre = {k: ap.prearm_shadow(jl0, "S9J", str(jd), {"precheck": pc}) for k, pc in (
        ("below", {"name": "ctl", "tool": "tools/count_ctl.py", "floor": 24}),
        ("above", {"name": "ctl", "tool": "tools/count_ctl.py", "floor": 3}),
        ("absent", {"name": "ctl", "tool": "tools/count_absent.py", "floor": 24}),
        ("bad", {"name": "ctl", "tool": "tools/count_ctl.py", "floor": "many"}))}
    check("V-AP-PREARM-SHADOW-WOULD", [pre[k]["would"] for k in ("below", "above", "absent", "bad")]
          == ["REPLAN", "ARM", "UNOBSERVED", "UNOBSERVED"] and pre["below"]["count"] == 4
          and ap.prearm_shadow(jl0, "S9J", str(jd), {"precheck": None}) is None
          and len([r for r in ap.ledger_rows() if r.get("kind") == "prearm_shadow" and r["tokens"] == 0]) - _pa0 == 4)
    check("V-AP-J0-PRECHECK-TOLD", "via python3 tools/<x>.py" in ap.command_text(
        {"name": "L", "cwd": str(ckd), "product": str(ckd)}, "S9", ckd / "x-PHASES.md", "")
          and '"precheck"' in (Path(__file__).resolve().parent / "planner_prompt.md").read_text())
    ap.run_claude = _krc
    # ---- T1 O4: the weekly guard is asked before arming and reads as a wait (11-19/20 it was a MissionError per tick)
    _kg, _gcalls = ap._governor, []
    os.environ["AP_WEEKLY_CHECK"] = "on"

    def _gov(rc):
        def f(*a, **k):
            _gcalls.append(a)
            if a[0] == "status":
                return 0, '{"reset_at": 1795021200.0, "pct_lower_bound": 86.7}'
            return rc, ("arm refused: weekly lower bound 86.7% >= 85% (Owner Q2)" if rc == 3 else "ALLOW")
        return f
    ap._governor = _gov(3)
    ap._WEEKLY.update(at=0.0, why=None)
    ww = ap.weekly_admits(1795333831.0)
    check("V-AP-WEEKLY-REFUSAL-IS-A-WAIT", ww is not None and "86.7%" in ww and "2026-11-25T17:00Z" in ww
          and not ww.startswith(ap.PARK_REASONS))
    n0 = len(_gcalls)
    check("V-AP-WEEKLY-ONE-READ-PER-TICK", ap.weekly_admits(1795333831.0 + 10) == ww and len(_gcalls) == n0)
    ap._governor = _gov(0)
    ap._WEEKLY.update(at=0.0, why=None)
    check("V-AP-WEEKLY-ALLOW-ADMITS", ap.weekly_admits(1795333831.0) is None)
    ap._governor = _gov(-1)
    ap._WEEKLY.update(at=0.0, why=None)
    check("V-AP-WEEKLY-UNREADABLE-DEFERS-TO-ARM", ap.weekly_admits(1795333831.0) is None)
    os.environ["AP_WEEKLY_CHECK"] = "off"
    ap._WEEKLY.update(at=0.0, why=None)
    check("V-AP-WEEKLY-KILL-SWITCH", ap.weekly_admits(1795333831.0) is None)
    ap._governor = _kg
    # ---- verdict parsing
    check("V-AP-LASTJSON", ap.last_json('blah {"a": {"b": 1}} more {"verdict": "AGREE", "x": [1, {"y": 2}]}')
          == {"verdict": "AGREE", "x": [1, {"y": 2}]})
    check("V-AP-LASTJSON-FENCED", ap.last_json('x\n```json\n{"verdict": "DISAGREE"}\n```\n') == {"verdict": "DISAGREE"})
    check("V-AP-LASTJSON-NO-FALLBACK", ap.last_json('quoted {"verdict": "AGREE"} then {"verdict": "AGREE", "last": "a"b"}')
          is None)
    check("V-AP-LASTJSON-TRAILING-TEXT", ap.last_json('{"verdict": "AGREE"} and some words after') is None)
    full = {"verdict": "AGREE", "protected_ok": True, "gates": [{"cmd": "x", "rc": 0}]}
    check("V-AP-AGREE-SUPPORTED", ap.agree_supported(full))
    check("V-AP-AGREE-NEEDS-PROTECTED", not ap.agree_supported(dict(full, protected_ok=False)))
    check("V-AP-AGREE-NEEDS-GATES-RC0", not ap.agree_supported(dict(full, gates=[{"cmd": "x", "rc": 1}]))
          and not ap.agree_supported(dict(full, gates=[])) and not ap.agree_supported(dict(full, gates=[{"rc": None}])))
    sg = [{"cmd": "timeout 600 python3 tools/test_new.py", "rc": 0},
          {"cmd": "timeout 600 python3 tools/test_old.py", "rc": 1, "superseded_by_certs": 2}]
    sup = dict(full, new_canonical_certs=2, gates=sg)
    check("V-AP-AGREE-SUPERSEDED-ADMITTED", ap.agree_supported(sup))
    check("V-AP-AGREE-SUPERSEDED-COUNT-BOUNDED", not ap.agree_supported(dict(sup, new_canonical_certs=1))
          and ap.agree_supported(dict(sup, new_canonical_certs=3))
          and not ap.agree_supported(dict(sup, new_canonical_certs=0))
          and not ap.agree_supported(dict(sup, gates=[sg[0], dict(sg[1], superseded_by_certs=None)])))
    check("V-AP-AGREE-SUPERSEDED-NEEDS-AN-RC0", not ap.agree_supported(dict(sup, gates=[sg[1]])))
    # 2026-11-18 (KSR S169K): the pinned gate's delta accumulates over generations: 9 accepted, then 43 more = 52
    cum = dict(full, new_canonical_certs=43, gates=[sg[0], dict(sg[1], superseded_by_certs=52)])
    pri = {"tools/test_old.py": 9}
    check("V-AP-SUPERSEDED-CUMULATIVE", ap.agree_supported(cum, pri) and not ap.agree_supported(cum)
          and not ap.agree_supported(dict(cum, gates=[sg[0], dict(sg[1], superseded_by_certs=9)]), pri)
          and not ap.agree_supported(dict(cum, gates=[sg[0], dict(sg[1], superseded_by_certs=53)]), pri)
          and not ap.agree_supported(cum, {"tools/test_other.py": 9}))
    # (KSR S171K): 38 new certificates, 10 of them from the pinned pool: 62 = 52 + 10
    check("V-AP-SUPERSEDED-PARTIAL-POOL", ap.agree_supported(dict(full, new_canonical_certs=38, gates=[
        sg[0], dict(sg[1], superseded_by_certs=62)]), {"tools/test_old.py": 52}))
    check("V-AP-SUPERSEDED-RECORDED", ap.superseded_record(cum, pri) == {"tools/test_old.py": 52}
          and ap.superseded_record(sup) == {"tools/test_old.py": 2} and ap.superseded_record(full, pri) == pri)
    check("V-AP-JUDGE-TOOLS-NO-BARE-PREFIX", not any(t in ap.JUDGE_TOOLS for t in ("Bash(python3:*)", "Bash(timeout:*)")))
    # ---- protected identities read by the autopilot itself
    pf = tmp / "receipts.jsonl"
    pf.write_text("a\nb\n")
    import hashlib
    h = hashlib.sha256(pf.read_bytes()).hexdigest()[:8]
    check("V-AP-PROTECTED-OK", ap.protected_check({"protected": [{"path": str(pf), "sha256_prefix": h, "lines": 2}]}) is None)
    check("V-AP-PROTECTED-CHANGED", ap.protected_check({"protected": [{"path": str(pf), "sha256_prefix": "00000000"}]})
          is not None)
    check("V-AP-PROTECTED-MISSING", ap.protected_check({"protected": [{"path": str(tmp / "nope"), "sha256_prefix": h}]})
          is not None)

    # ---- progress taxonomy: verified in a real scratch git repo, never taken from the judge's text
    # base = c0: everything in c0 is history (Woz veto 2026-11-11: history is not progress).
    P, prod = REPO, str(REPO["dir"])
    inf = {"hypothesis_file": "crit.md", "freeze_commit": P["c1"], "result_file": "result.json",
           "result_commit": P["c2"], "verdict": "SUPPORTED", "positive_control": True}
    cls = lambda v, base=P["c0"]: ap.classify_progress(v, prod, base)[0]  # noqa: E731
    info = lambda **k: {"information": dict(inf, **k)}  # noqa: E731
    check("V-AP-PROGRESS-INFO-VERIFIED", cls(info()) == "INFORMATION")
    check("V-AP-PROGRESS-INFO-SHORT-SHAS", cls(info(freeze_commit=P["c1"][:8], result_commit=P["c2"][:8])) == "INFORMATION")
    check("V-AP-PROGRESS-INFO-RESULT-BEFORE-FREEZE", cls(info(freeze_commit=P["c2"], result_commit=P["c1"])) == "NONE")
    check("V-AP-PROGRESS-INFO-RESULT-ALREADY-AT-FREEZE",
          cls(info(freeze_commit=P["c2"], result_commit=P["c3"])) == "NONE")
    check("V-AP-PROGRESS-INFO-DOCS-ONLY", cls(info(result_file="notes.md", result_commit=P["c3"])) == "NONE"
          and cls(info(result_file="report.html", result_commit=P["c3"])) == "NONE")
    check("V-AP-PROGRESS-INFO-UNDETERMINED", cls(info(verdict="UNDETERMINED")) == "NONE")
    check("V-AP-PROGRESS-INFO-NO-CONTROL", cls(info(positive_control=False)) == "NONE")
    check("V-AP-PROGRESS-INFO-OLD-HYPOTHESIS", cls(info(hypothesis_file="old_crit.md")) == "NONE")
    check("V-AP-PROGRESS-INFO-FREEZE-BEFORE-WINDOW", cls(info(freeze_commit=P["c0"])) == "NONE")
    check("V-AP-PROGRESS-INFO-EMPTY-RESULT", cls(info(result_file="empty.json")) == "NONE")
    check("V-AP-PROGRESS-INFO-OLD-RESULT-RETOUCHED",
          cls(info(hypothesis_file="notes.md", freeze_commit=P["c3"], result_file="old_result.json",
                   result_commit=P["c4"])) == "NONE")
    check("V-AP-PROGRESS-INFO-STALE-WINDOW", cls(info(), base=P["c2"]) == "NONE")
    check("V-AP-PROGRESS-NO-BASE-IS-NONE", ap.classify_progress(info(), prod, None)[0] == "NONE")
    rec = [{"path": "rec.jsonl", "commit": P["c2"]}]
    certv = lambda n, r=rec: {"new_canonical_certs": n, "cert_receipts": r}  # noqa: E731
    check("V-AP-PROGRESS-CERT-VERIFIED", cls(certv(3)) == "CERT")
    check("V-AP-PROGRESS-CERT-DUP-UNCERTIFIED-HEADER-NOT-COUNTED", cls(certv(4)) == "NONE")
    check("V-AP-PROGRESS-CERT-DUPLICATE-POINTER-NOT-COUNTED", cls(certv(4, rec + rec)) == "NONE")
    old = [{"path": "old_rec.jsonl", "commit": P["c2"]}]
    check("V-AP-PROGRESS-CERT-COUNTS-ADDED-ROWS-ONLY", cls(certv(1, old)) == "CERT" and cls(certv(2, old)) == "NONE")
    check("V-AP-PROGRESS-CERT-STALE-WINDOW", cls(certv(3), base=P["c2"]) == "NONE")
    check("V-AP-PROGRESS-CERT-NO-RECEIPTS", cls({"new_canonical_certs": 3}) == "NONE")
    check("V-AP-PROGRESS-CERT-PROSE-RECEIPTS", cls(certv(1, [{"path": "notes.md", "commit": P["c3"]}])) == "NONE")
    # ---- 2026-11-21 counters rule (Owner "y", pane 3581ade8): verdict-less rows certified by counters + registry
    cp, cb = str(CREPO["dir"]), CREPO["b0"]
    cv = lambda n, key, folder: {"new_canonical_certs": n, "cert_receipts": [  # noqa: E731
        {"path": f"ev/{folder}/receipts.jsonl", "commit": CREPO[key]}]}
    vc = lambda v, base=cb: ap.verify_cert(v, cp, base)  # noqa: E731
    check("V-AP-CERT-COUNTERS-ADMITS", vc(cv(3, "g1", "g")) is True
          and ap.classify_progress(cv(3, "g1", "g"), cp, cb)[0] == "CERT")
    check("V-AP-CERT-COUNTERS-OVERCLAIM-REFUSED", isinstance(vc(cv(4, "g1", "g")), str))
    check("V-AP-CERT-COUNTERS-MISMATCH-REFUSED", isinstance(vc(cv(3, "g2", "g2")), str)
          and "counters" in vc(cv(3, "g2", "g2")))
    check("V-AP-CERT-COUNTERS-REGISTRY-SHA-REFUSED", isinstance(vc(cv(3, "g3", "g3")), str))
    check("V-AP-CERT-COUNTERS-VERDICT-ROWS-NOT-COUNTED", isinstance(vc(cv(1, "g4", "g4")), str))
    check("V-AP-CERT-COUNTERS-TWO-COUNTERS-REFUSED", isinstance(vc(cv(3, "g5", "g5")), str))
    check("V-AP-CERT-COUNTERS-PREREGISTERED-REFUSED", isinstance(vc(cv(3, "g6", "g6")), str))
    check("V-AP-CERT-COUNTERS-STALE-WINDOW", isinstance(vc(cv(3, "g1", "g"), base=CREPO["g1"]), str))
    check("V-AP-CERT-COUNTERS-DUP-POINTER-NOT-DOUBLED", isinstance(ap.verify_cert(
        {"new_canonical_certs": 6, "cert_receipts": cv(3, "g1", "g")["cert_receipts"] * 2}, cp, cb), str))
    cap = {"gate": "tools/test_g.py", "commit": P["c2"], "heldout_file": "heldout.json", "mutant_rc": 1,
           "heldout_before": 10, "heldout_after": 12}
    capv = lambda **k: {"validated_capability": True, "capability": dict(cap, **k)}  # noqa: E731
    check("V-AP-PROGRESS-CAPABILITY-VERIFIED", cls(capv()) == "CAPABILITY")
    check("V-AP-PROGRESS-CAPABILITY-OLD-GATE", cls(capv(gate="tools/test_old.py")) == "NONE")
    check("V-AP-PROGRESS-CAPABILITY-STALE-WINDOW", cls(capv(), base=P["c2"]) == "NONE")
    check("V-AP-PROGRESS-CAPABILITY-NO-HELDOUT-DATA", cls(capv(heldout_file="")) == "NONE"
          and cls(capv(heldout_file="old_crit.md")) == "NONE")
    check("V-AP-PROGRESS-CAPABILITY-MUTANT-GREEN", cls(capv(mutant_rc=0)) == "NONE")
    check("V-AP-PROGRESS-CAPABILITY-NO-CHANGE", cls(capv(heldout_after=10)) == "NONE")
    check("V-AP-PROGRESS-CAPABILITY-GATE-RED-ON-RERUN", cls(capv(gate="tools/test_red.py")) == "NONE")
    check("V-AP-PROGRESS-CAPABILITY-DOCS-COMMIT", cls(capv(gate="notes.md", commit=P["c3"])) == "NONE")
    gpath = P["dir"] / "tools" / "test_g.py"
    keep_gate = gpath.read_bytes()
    try:
        gpath.write_text("import sys\nsys.exit(0)  # edited after the cited commit\n")
        check("V-AP-PROGRESS-CAPABILITY-RUNS-CITED-BLOB-ONLY", cls(capv()) == "NONE")
    finally:
        gpath.write_bytes(keep_gate)
    check("V-AP-PROGRESS-NOTHING-CLAIMED", ap.classify_progress({}, prod, P["c0"]) == ("NONE", ""))
    # ---- MATCH (SPEC-match-exploit.md, Owner 2026-11-17): objdiff progress measured by the autopilot itself
    mrep = tmp / "mrep"
    mrep.mkdir(exist_ok=True)

    def write_rep(at100):
        (mrep / "report.json").write_text(json.dumps({"units": [{"name": "u1", "functions": [
            {"name": n, "fuzzy_match_percent": 100.0 if n in at100 else 50.0} for n in ("a", "b", "c")]}]}))
    mlane = {"name": "MLANE", "match_report": {"cmd": ["true"], "path": "report.json"}}
    msnap = ap.OUT / "match" / "MLANE.json"
    msnap.unlink(missing_ok=True)
    write_rep({"a"})
    c, n = ap.classify_progress({}, str(mrep), P["c0"], mlane)
    check("V-MATCH-SEEDS-WITHOUT-CLAIM", c == "NONE" and "seeded" in n and json.loads(msnap.read_text()) == ["u1::a"])
    write_rep({"a", "b"})
    c, n = ap.classify_progress({}, str(mrep), P["c0"], mlane)
    check("V-MATCH-CREDITED", c == "MATCH" and "+1" in n and json.loads(msnap.read_text()) == ["u1::a", "u1::b"])
    write_rep({"b", "c"})
    c, n = ap.classify_progress({}, str(mrep), P["c0"], mlane)
    check("V-MATCH-REGRESSION-REFUSED", c == "NONE" and "u1::a" in n
          and json.loads(msnap.read_text()) == ["u1::a", "u1::b"])
    write_rep({"a", "b", "c"})  # 2026-11-18 (MKW S151M): new matches counted against the snapshot, which is not moved
    check("V-MATCH-NEW-COUNTED", ap.match_new(mlane, str(mrep)) == (1, None)
          and json.loads(msnap.read_text()) == ["u1::a", "u1::b"] and ap.match_new({"name": "X"}, str(mrep))[0] == 0)
    c, n = ap.classify_progress({}, str(mrep), P["c0"], dict(mlane, match_report={"cmd": ["false"], "path": "report.json"}))
    check("V-MATCH-BUILD-FAIL-NO-CLAIM", c == "NONE" and "rc=" in n)
    check("V-MATCH-NOT-CONFIGURED", ap.classify_progress({}, str(mrep), P["c0"], {"name": "MLANE"}) == ("NONE", ""))
    # 2026-11-18 (MKW S151M held 6.7 h): a tracked file the report build dirties is restored; a dirty one stays
    gdir = Path(tempfile.mkdtemp(prefix="mgit-", dir=tmp))  # fresh per run: the mutation drill re-runs this body
    for a in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        subprocess.run(["git", "-C", str(gdir), *a], check=True)
    (gdir / "splits.txt").write_text("a\n")
    (gdir / "mine.txt").write_text("m\n")
    subprocess.run(["git", "-C", str(gdir), "add", "."], check=True)
    subprocess.run(["git", "-C", str(gdir), "commit", "-qm", "c"], check=True)
    (gdir / "mine.txt").write_text("worker edit\n")
    (gdir / "report.json").write_text(json.dumps({"units": []}))
    glane = {"name": "MGIT", "match_report": {"cmd": ["sh", "-c", "echo b >> splits.txt"], "path": "report.json"}}
    cur, why = ap.match_at100(glane, str(gdir))
    check("V-MATCH-BUILD-LEAVES-TREE-CLEAN", cur == set() and why is None
          and (gdir / "splits.txt").read_text() == "a\n" and (gdir / "mine.txt").read_text() == "worker edit\n")
    # 2026-11-19 (MKW S191M, FIFA S196F held ~6 h): a tracked file the judge's gate runs dirty is restored too
    keep_rc = ap.run_claude

    def judge_dirties(*a, **k):
        (gdir / "splits.txt").write_text("gate rewrote me\n")
        return {"ok": True, "result": '{"verdict": "AGREE"}', "tokens": 1}
    ap.run_claude = judge_dirties
    jp = Path(ap.HOME) / "judge_prompt.md"
    made_jp = not jp.exists()
    if made_jp:
        jp.write_text("judge {CHECKPOINT} in {PRODUCT}")
    try:
        jv = ap.judge({"name": "MGIT", "cwd": str(gdir)}, "ck.md", str(gdir))
    finally:
        ap.run_claude = keep_rc
        if made_jp:
            jp.unlink()
    check("V-AP-JUDGE-LEAVES-TREE-CLEAN", jv.get("verdict") == "AGREE"
          and (gdir / "splits.txt").read_text() == "a\n" and (gdir / "mine.txt").read_text() == "worker edit\n")
    # 2026-11-21 (WIIPARTY S216W, Owner "Excepcion puntual"): a one-off Owner exclusion is told to the judge, for its
    # checkpoint only, and names only tools/ gate paths
    oe = {"owner_excluded": {"checkpoint": "s216w/checkpoint_s216w.md", "gates": ["tools/test_wp_lib_donor2.py"],
                             "why": "relink no longer finishes"}}
    ck216 = "/p/evidence/ascension/s216w/checkpoint_s216w.md"
    otxt = ap.owner_exclusion_text(oe, ck216)
    check("V-AP-OWNER-EXCLUSION-TEXT", "tools/test_wp_lib_donor2.py" in otxt and "OWNER RULING" in otxt
          and ap.owner_exclusion_text(oe, "/p/evidence/ascension/s217w/checkpoint_s217w.md") == ""
          and ap.owner_exclusion_text({"owner_excluded": dict(oe["owner_excluded"], gates=["rm -rf x"])}, ck216) == ""
          and ap.owner_exclusion_text({}, ck216) == "")
    # 2026-11-21 (Owner "Standing exclusion", pane 3581ade8): told on EVERY checkpoint, never consumed, gate paths only
    so = {"owner_excluded_standing": {"gates": ["tools/test_wp_lib_donor2.py"], "why": "relink > 1 h at HEAD"}}
    ck226 = "/p/evidence/ascension/s226w/checkpoint_s226w.md"
    stxt = ap.owner_exclusion_text(so, ck226)
    check("V-AP-STANDING-EXCLUSION-TEXT", "STANDING OWNER RULING" in stxt and "tools/test_wp_lib_donor2.py" in stxt
          and "never mark it pre_existing_red" in stxt and ap.owner_exclusion_text(so, ck216) == stxt
          and ap.owner_exclusion_text({"owner_excluded_standing": {"gates": ["rm -rf x"]}}, ck226) == ""
          and ap.owner_exclusion_text(dict(so, **oe), ck216).count("tools/test_wp_lib_donor2.py") == 1)
    vj = {"gates": [{"cmd": "timeout 600 python3 tools/test_wp_lib_donor2.py", "rc": 124, "pre_existing_red": True},
                    {"cmd": "timeout 600 python3 tools/test_g.py", "rc": 0}], "excluded_gates": []}
    moved = ap.apply_standing_exclusion(vj, so)
    check("V-AP-STANDING-EXCLUSION-MOVES-GATE", moved == ["tools/test_wp_lib_donor2.py"]
          and [g["cmd"] for g in vj["gates"]] == ["timeout 600 python3 tools/test_g.py"]
          and vj["excluded_gates"] == [{"cmd": "python3 tools/test_wp_lib_donor2.py", "why": "Owner ruling (standing)"}]
          and ap.apply_standing_exclusion({"gates": [{"cmd": "python3 tools/test_g.py", "rc": 1}]}, so) == []
          and ap.apply_standing_exclusion(dict(vj), {}) == [])
    seen = {}

    def judge_sees(*a, **k):
        seen["prompt"] = a[0] if a else k.get("prompt")
        return {"ok": True, "result": '{"verdict": "AGREE"}', "tokens": 1}
    ap.run_claude = judge_sees
    made_jp = not jp.exists()
    if made_jp:
        jp.write_text("judge {CHECKPOINT} in {PRODUCT}")
    try:
        ap.judge({"name": "MGIT", "cwd": str(gdir)}, ck216, str(gdir), otxt)
    finally:
        ap.run_claude = keep_rc
        if made_jp:
            jp.unlink()
    check("V-AP-OWNER-EXCLUSION-REACHES-JUDGE", otxt and str(seen.get("prompt", "")).endswith(otxt))
    # 2026-11-18 (KSR S168K): a superseded gate stands only if it predates the generation and the certificates verify
    sdir = Path(tempfile.mkdtemp(prefix="sgit-", dir=tmp))

    def sgit(*a):
        return subprocess.run(["git", "-C", str(sdir), *a], check=True, capture_output=True, text=True).stdout.strip()
    for a in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        sgit(*a)
    (sdir / "tools").mkdir()
    (sdir / "tools" / "test_old.py").write_text("print(1)\n")
    sgit("add", ".")
    sgit("commit", "-qm", "base")
    s0 = sgit("rev-parse", "HEAD")
    (sdir / "tools" / "test_new.py").write_text("print(2)\n")
    (sdir / "receipts.jsonl").write_text('{"id": "f1", "verdict": "CERTIFIED"}\n{"id": "f2", "verdict": "CERTIFIED"}\n')
    sgit("add", ".")
    sgit("commit", "-qm", "gen")
    s1 = sgit("rev-parse", "HEAD")
    sv = dict(sup, cert_receipts=[{"path": "receipts.jsonl", "commit": s1}])
    check("V-AP-SUPERSEDED-OK-PROVEN", ap.superseded_ok(sv, str(sdir), s0) is None)
    check("V-AP-SUPERSEDED-NOT-THIS-GENERATIONS-GATE", isinstance(ap.superseded_ok(dict(sv, gates=[
        sg[1], dict(sg[0], rc=1, superseded_by_certs=2)]), str(sdir), s0), str))
    check("V-AP-SUPERSEDED-NEEDS-VERIFIED-CERTS", isinstance(ap.superseded_ok(dict(
        sv, new_canonical_certs=3, gates=[sg[0], dict(sg[1], superseded_by_certs=3)]), str(sdir), s0), str)
          and isinstance(ap.superseded_ok(dict(sv, cert_receipts=[]), str(sdir), s0), str))
    check("V-AP-SUPERSEDED-ABSENT-NO-CHECK", ap.superseded_ok(dict(full, new_canonical_certs=2), str(sdir), None) is None)
    # 2026-11-18 (MKW S151M): a pool that shrank on build matches; bounded by the functions newly at 100%
    mg = {"cmd": "timeout 600 python3 tools/test_old.py", "rc": 1, "superseded_by_matches": 3}
    vmt = dict(full, new_canonical_certs=0, gates=[sg[0], mg])
    check("V-AP-AGREE-MATCH-SUPERSEDED-ADMITTED", ap.agree_supported(vmt)
          and not ap.agree_supported(dict(vmt, gates=[sg[0], dict(mg, superseded_by_matches=0)]))
          and not ap.agree_supported(dict(vmt, gates=[sg[0], dict(mg, superseded_by_matches=3)]), {"m:tools/test_old.py": 3}))
    keep_mn = ap.match_new
    ap.match_new = lambda lane, p: (5, None)
    check("V-AP-MATCH-SUPERSEDED-BOUNDED", ap.superseded_ok(vmt, str(sdir), s0) is None
          and isinstance(ap.superseded_ok(dict(vmt, gates=[sg[0], dict(mg, superseded_by_matches=6)]), str(sdir), s0), str)
          and ap.superseded_ok(dict(vmt, gates=[sg[0], dict(mg, superseded_by_matches=6)]), str(sdir), s0,
                               {"m:tools/test_old.py": 4}) is None)
    ap.match_new = lambda lane, p: (0, "no report")
    check("V-AP-MATCH-SUPERSEDED-NEEDS-MATCHES", isinstance(ap.superseded_ok(vmt, str(sdir), s0), str))
    ap.match_new = keep_mn
    check("V-AP-MATCH-SUPERSEDED-RECORDED", ap.superseded_record(vmt) == {"m:tools/test_old.py": 3})
    # 2026-11-18 (KSR S173K): this generation's own gate, written before the receipts that turned it red
    (sdir / "tools" / "test_mid.py").write_text("print(4)\n")
    sgit("add", ".")
    sgit("commit", "-qm", "gen gate pins the pool")
    with open(sdir / "receipts.jsonl", "a") as fh:
        fh.write('{"id": "f3", "verdict": "CERTIFIED"}\n')
    sgit("commit", "-qam", "more certs")
    s3 = sgit("rev-parse", "HEAD")
    vown = dict(full, new_canonical_certs=3, cert_receipts=[{"path": "receipts.jsonl", "commit": s3}],
                gates=[sg[0], {"cmd": "timeout 600 python3 tools/test_mid.py", "rc": 1, "superseded_by_certs": 1}])
    check("V-AP-SUPERSEDED-OWN-GATE-BEFORE-RECEIPTS", ap.superseded_ok(vown, str(sdir), s0) is None)
    (sdir / "tools" / "test_mid.py").write_text("print(5)\n")
    sgit("commit", "-qam", "gate edited after the receipts")
    check("V-AP-SUPERSEDED-OWN-GATE-TOUCHED-AFTER-REFUSED", isinstance(ap.superseded_ok(vown, str(sdir), s0), str))
    # 2026-11-18 (KSR S171K): the mission's head is a control-repo commit the product lacks -> the product's HEAD
    (sdir / "evidence").mkdir()
    (sdir / "evidence" / "checkpoint_x.md").write_text("x\n")
    sgit("add", ".")
    sgit("commit", "-qm", "checkpoint")
    check("V-AP-TERMINAL-CHECKPOINT-PRODUCT-HEAD", ap.terminal_checkpoint(
        {"base": s0}, str(sdir), {"binding": {"head": "f" * 40}}) == "evidence/checkpoint_x.md")
    # 2026-11-18 (FIFA S170F): a gate the judge excludes must predate the generation and be unchanged by it
    xo = {"cmd": "timeout 600 python3 tools/test_old.py", "why": "needs arguments"}
    check("V-AP-EXCLUDED-OLD-UNCHANGED-OK", ap.excluded_ok(dict(full, excluded_gates=[xo]), str(sdir), s0) is None
          and ap.excluded_ok(full, str(sdir), s0) is None)
    check("V-AP-EXCLUDED-REFUSED", all(isinstance(ap.excluded_ok(dict(full, excluded_gates=x), str(sdir), b), str) for x, b in (
        ([dict(xo, cmd="timeout 600 python3 tools/test_new.py")], s0), (["tools/test_old.py"], s0), ([xo], None))))
    (sdir / "tools" / "test_old.py").write_text("print(3)\n")
    sgit("commit", "-qam", "gen edits the old gate")
    check("V-AP-EXCLUDED-CHANGED-REFUSED", isinstance(ap.excluded_ok(dict(full, excluded_gates=[xo]), str(sdir), s0), str))
    # 2026-11-20 (WIIPARTY S216W, Owner "Rojo en la base"): an older gate already red at the generation base, re-run by the
    # autopilot at base and HEAD with the product's untracked inputs, is not this generation's failure
    rdir = Path(tempfile.mkdtemp(prefix="rgit-", dir=tmp))

    def rgit(*a):
        return subprocess.run(["git", "-C", str(rdir), *a], check=True, capture_output=True, text=True).stdout.strip()
    for a in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        rgit(*a)
    (rdir / "tools").mkdir()
    (rdir / ".gitignore").write_text("orig/\n__pycache__/\n")
    (rdir / "orig").mkdir()
    (rdir / "orig" / "x").write_text("1\n")
    (rdir / "tools" / "__pycache__").mkdir()  # review HIGH-1: an ignored path inside a TRACKED dir (`!! tools/__pycache__/`)
    (rdir / "tools" / "__pycache__" / "m.pyc").write_bytes(b"\0")
    (rdir / "tools" / "test_census.py").write_text(  # red (1) with its inputs, 3 without them
        "import pathlib, sys\nsys.exit(1 if pathlib.Path('orig/x').exists() else 3)\n")
    (rdir / "tools" / "test_data.py").write_text("import sys\nsys.exit(0 if open('data.txt').read() == 'ok' else 1)\n")
    (rdir / "tools" / "test_ok.py").write_text("print(0)\n")
    (rdir / "data.txt").write_text("ok")
    rgit("add", ".")
    rgit("commit", "-qm", "base")
    r0 = rgit("rev-parse", "HEAD")
    (rdir / "data.txt").write_text("changed by the generation")
    rgit("commit", "-qam", "gen")
    g_ok = {"cmd": "timeout 600 python3 tools/test_ok.py", "rc": 0}
    g_red = {"cmd": "timeout 600 python3 tools/test_census.py", "rc": 1, "pre_existing_red": True}
    rv = dict(full, gates=[g_ok, g_red])
    check("V-AP-PRERED-AGREE-ADMITTED", ap.agree_supported(rv)
          and not ap.agree_supported(dict(rv, gates=[g_ok, dict(g_red, pre_existing_red=False)]))
          and not ap.agree_supported(dict(rv, gates=[dict(g_red)])))
    check("V-AP-PRERED-PROVEN", ap.pre_existing_ok(rv, str(rdir), r0) is None
          and ap.pre_existing_ok(full, str(rdir), r0) is None)
    check("V-AP-PRERED-GREEN-AT-BASE-REFUSED", "GREEN at the generation base" in str(ap.pre_existing_ok(dict(rv, gates=[
        g_ok, {"cmd": "python3 tools/test_data.py", "rc": 1, "pre_existing_red": True}]), str(rdir), r0)))
    check("V-AP-PRERED-TIMEOUT-REFUSED", isinstance(ap.pre_existing_ok(dict(rv, gates=[g_ok, dict(g_red, rc=124)]),
                                                                       str(rdir), r0, runner=lambda p, ref, s, t: (124, "")), str)
          and isinstance(ap.pre_existing_ok(rv, str(rdir), r0, runner=lambda p, ref, s, t: (None, "timed out")), str))
    check("V-AP-PRERED-RC-MISMATCH-REFUSED", isinstance(ap.pre_existing_ok(dict(rv, gates=[g_ok, dict(g_red, rc=2)]),
                                                                           str(rdir), r0), str))
    check("V-AP-PRERED-SHAPE-AGE-REFUSED", all(isinstance(ap.pre_existing_ok(dict(rv, gates=[g_ok, dict(g_red, cmd=c)]),
                                                                             str(rdir), b), str) for c, b in (
        ("python3 tools/test_census.py; true", r0), ("bash -c 'python3 tools/test_census.py'", r0),
        ("python3 tools/test_absent.py", r0), ("python3 tools/../../x.py", r0), ("python3 tools/test_census.py", None))))
    check("V-AP-PRERED-BASE-HEAD-RC-DIFFER-REFUSED", isinstance(ap.pre_existing_ok(
        dict(rv, gates=[g_ok, dict(g_red, rc=3)]), str(rdir), r0,
        runner=lambda p, ref, s, t: (3, "") if ref == "HEAD" else (1, "")), str))
    keep_ui = ap._untracked_inputs
    ap._untracked_inputs = lambda p: None
    try:
        unknown = ap.pre_existing_ok(rv, str(rdir), r0)
    finally:
        ap._untracked_inputs = keep_ui
    check("V-AP-PRERED-INPUTS-UNKNOWN-REFUSED", "inputs are unknown" in str(unknown))
    wts = rgit("worktree", "list").splitlines()
    check("V-AP-PRERED-SCRATCH-REMOVED", len(wts) == 1 and not list(Path(ap.OUT).glob("prered-*")))
    (rdir / "tools" / "test_census.py").write_text(
        "import pathlib, sys\n# edited\nsys.exit(1 if pathlib.Path('orig/x').exists() else 3)\n")
    rgit("commit", "-qam", "gen edits the old gate")
    check("V-AP-PRERED-CHANGED-REFUSED", "changed by this generation" in str(ap.pre_existing_ok(rv, str(rdir), r0)))

    # ---- lane transitions with stubs
    lanes = [dict(lane0, mission="m-aaaaaaaaaaaa")]
    rec = {"mission_id": "m-aaaaaaaaaaaa", "state": "RUNNING", "owner_hold": {"kind": "checkpoint", "set_at": 1,
           "evidence": str(tmp / "ck.md")}}
    recp = tmp / "state" / "gsd-mission-m-aaaaaaaaaaaa.json"
    calls, fail_on = [], set()

    def gm_stub(*a, **k):
        calls.append(a)
        return (1, "refused") if a[0] in fail_on else (0, '"mission_id": "m-bbbbbbbbbbbb"')
    ap.gm = gm_stub
    sh_out = {"dirty": ""}
    ap.sh = lambda cmd, **k: (0, sh_out["dirty"] if "status" in cmd else "")
    ap.mission_spend = lambda m: 1
    ap.write_packet = lambda lane, name, text: Path(lane["cwd"]) / "v" / f"{name}.md"
    good_judge = lambda *a: dict(full, new_canonical_certs=3, validated_capability=False, _tokens=5)  # noqa: E731
    good_plan = lambda *a: {"title": "t", "facts": [], "phases": GOOD, "_tokens": 7}  # noqa: E731

    def fresh(set_at):
        for f in ("state.json", "ledger.jsonl", "owner_queue.md", "digest.md", "autopilot.log", "OFF"):
            (tmp / "home" / f).unlink(missing_ok=True)
        calls.clear()
        fail_on.clear()
        sh_out["dirty"] = ""
        rec["owner_hold"]["set_at"] = set_at
        rec["state"] = "RUNNING"
        recp.write_text(json.dumps(rec))
        ap.judge, ap.plan = good_judge, good_plan
        (tmp / "home" / "EVO_OFF").write_text("")  # the pre-EVO suite runs with EVO off; the EVO section turns it on
        return {}

    def ledger():
        p = tmp / "home" / "ledger.jsonl"
        return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []

    st = fresh(2)
    ap.judge = lambda *a: {"verdict": "DISAGREE", "notes": "x", "_tokens": 5}
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-DISAGREE-PARKS", st["lanes"]["L"]["status"] == "PARKED" and not any(c[0] == "arm" for c in calls))
    st = fresh(3)
    ap.judge = lambda *a: {"verdict": "AGREE", "new_canonical_certs": 3, "_tokens": 5}  # no gates, no protected_ok
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-UNSUPPORTED-AGREE-PARKS", st["lanes"]["L"]["status"] == "PARKED" and not calls)
    # 2026-11-18 (KSR S168K): a superseded gate reaches the autopilot's own git check on the real judge path; with no
    # generation base it cannot be proven older than the generation, so the AGREE does not stand
    st = fresh(4)
    ap.judge = lambda *a: dict(full, new_canonical_certs=3, _tokens=5, gates=[
        {"cmd": "timeout 600 python3 tools/test_new.py", "rc": 0},
        {"cmd": "timeout 600 python3 tools/test_old.py", "rc": 1, "superseded_by_certs": 3}])
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-SUPERSEDED-CHECKED-ON-JUDGE-PATH", st["lanes"]["L"]["status"] == "PARKED" and not calls
          and "superseded" in (tmp / "home" / "digest.md").read_text())
    # 2026-11-28 FIFA S458F (Owner "sí", pane abd48ae5): the autopilot's own stop is retried as a close, bounded and
    # spaced; a stop anyone else asked for is never touched; CLOSE_RETRY_OFF turns it off
    def _stop_rec(set_at, why):
        recp.write_text(json.dumps(dict(rec, owner_hold={"kind": "owner_stop", "set_at": set_at,
                                                         "reason": ap.CLOSE_STOP_PREFIX + why})))

    def _closes():
        return [c for c in calls if c[0] == "close"]
    st = fresh(5)
    _stop_rec(5.5, "Autopilot: checkpoint judged; next generation S9X")
    ap.lane_tick(st, lanes[0], False)
    c1 = _closes()
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-CLOSE-RETRY-AUTOPILOT-STOP", len(c1) == 1 and "COMPLETED" in c1[0] and len(_closes()) == 1
          and any(r.get("kind") == "close_retry" and r.get("ok") for r in ledger())
          and st["lanes"]["L"]["status"] != "PARKED")
    st = fresh(6)
    _stop_rec(6.5, "Owner: stop it")
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-CLOSE-RETRY-FOREIGN-UNTOUCHED", not _closes())
    st = fresh(7)
    _stop_rec(7.5, "Autopilot: checkpoint judged; next generation S9Y")
    (tmp / "home" / "CLOSE_RETRY_OFF").write_text("")
    try:
        ap.lane_tick(st, lanes[0], False)
    finally:
        (tmp / "home" / "CLOSE_RETRY_OFF").unlink(missing_ok=True)
    check("V-AP-CLOSE-RETRY-OFF", not _closes())
    st = fresh(8)
    _stop_rec(8.5, "Autopilot: checkpoint judged; next generation S9Z")
    fail_on.add("close")
    keep_s = ap.CLOSE_RETRY_S
    ap.CLOSE_RETRY_S = 0
    try:
        for _ in range(3):
            ap.lane_tick(st, lanes[0], False)
        parked = st["lanes"]["L"]["status"] == "PARKED"
        st["lanes"]["L"]["status"] = "WAITING"
        ap.lane_tick(st, lanes[0], False)
    finally:
        ap.CLOSE_RETRY_S = keep_s
        fail_on.clear()
    check("V-AP-CLOSE-RETRY-BOUNDED-PARKS", parked and len(_closes()) == 3)
    # Owner envelope on one lane (2026-11-13, 300M for KSR): what the ledger booked for the lane since it opened + the
    # next caps must fit; other lanes and earlier rows do not count; no envelope = no limit; an exhausted one parks.
    envl = dict(lanes[0], envelope={"tokens": 300_000_000, "since": 1000, "note": "t"})
    erows = [{"lane": "L", "ts": 2000, "tokens": 280_000_000}, {"lane": "L", "ts": 500, "tokens": 90_000_000},
             {"lane": "T", "ts": 2000, "tokens": 90_000_000}]
    check("V-AP-ENVELOPE-ADMITS-INSIDE", ap.envelope_admits(envl, erows, 20_000_000) is None)
    check("V-AP-ENVELOPE-REFUSES-OVER", ap.envelope_admits(envl, erows, 20_000_001) is not None)
    check("V-AP-ENVELOPE-ABSENT-ADMITS", ap.envelope_admits(lanes[0], erows, 10**12) is None)
    st = fresh(63)
    ap.lane_tick(st, dict(lanes[0], envelope={"tokens": 1, "since": 0, "note": "t"}), False)
    check("V-AP-ENVELOPE-PARKS-BEFORE-ARM", st["lanes"]["L"]["status"] == "PARKED"
          and st["lanes"]["L"].get("park_kind") == "envelope" and not any(c[0] == "arm" for c in calls))
    # Cost-hold top-up (Owner 2026-11-13 "sí"): inside an envelope naming its Owner turn, only while the generation
    # registers certificates, at most MAX_TOPUPS per generation, once per hold; otherwise one Owner-queue line.
    keep_sh2, keep_hold, keep_auth = ap.sh, dict(rec["owner_hold"]), rec.get("authority_tokens")
    prog = {"rc": 1}
    ap.sh = lambda cmd, **k: (prog["rc"], "") if "diff" in cmd else (0, sh_out["dirty"] if "status" in cmd else "")
    envt = {"tokens": 300_000_000, "since": 0, "note": "t", "owner_turn": "s:2026-11-13T11:17"}

    def cost_run(set_at, lane_env=envt, topups=0, rc=1, ls_extra=None):
        st = fresh(set_at)
        prog["rc"] = rc
        rec["owner_hold"] = {"kind": "cost", "set_at": set_at, "reason": "cost breaker"}
        rec["authority_tokens"] = 23_500_000
        recp.write_text(json.dumps(rec))
        st["lanes"] = {"L": dict({"status": "RUNNING", "gen": "S37K", "base": "b0", "topups": topups, "blank": 0,
                                  "arm_fails": 0, "mission": "m-aaaaaaaaaaaa"}, **(ls_extra or {}))}
        ln = dict(lanes[0], envelope=lane_env) if lane_env else lanes[0]
        ap.lane_tick(st, ln, False)
        return st, ln
    auth_calls = lambda: [c for c in calls if c[0] == "authority"]  # noqa: E731
    q_text = lambda: (tmp / "home" / "owner_queue.md").read_text() if (tmp / "home" / "owner_queue.md").exists() else ""  # noqa: E731
    st, ln = cost_run(70)
    a = auth_calls()
    check("V-AP-TOPUP-INSIDE-ENVELOPE", len(a) == 1 and a[0][a[0].index("--tokens") + 1] == "29500000"
          and any(c[0] == "release" for c in calls) and st["lanes"]["L"]["topups"] == 1
          and sum(r["tokens"] for r in ledger() if r["kind"] == "auto_topup") == 6_000_000)
    calls.clear()
    ap.lane_tick(st, ln, False)
    check("V-AP-TOPUP-ONCE-PER-HOLD", not auth_calls())
    cost_run(71, rc=0)
    check("V-AP-TOPUP-NEEDS-CERTIFICATES", not auth_calls() and "no certificate registered" in q_text())
    cost_run(72, topups=2)
    check("V-AP-TOPUP-CAPPED-PER-GENERATION", not auth_calls() and "max 2" in q_text())
    cost_run(73, lane_env=dict(envt, tokens=1))
    check("V-AP-TOPUP-ENVELOPE-FULL", not auth_calls() and "envelope" in q_text())
    cost_run(74, lane_env=None)
    check("V-AP-TOPUP-NEEDS-OWNER-ENVELOPE", not auth_calls() and "no Owner envelope" in q_text())
    # Owner 2026-11-25 (pane 5f1414ed): a refused top-up left the lane RUNNING-idle forever (WSR 11-23, WIIPARTY 11-25).
    # With a kept judgment it re-plans once per hold, at most BREAKER_REPLAN_MAX in a row; otherwise it parks visibly.
    bpf = {"checkpoint": str(tmp / "ck.md"), "verdict": {"verdict": "AGREE"}}
    bseen, keep_pa = [], ap.plan_and_arm
    ap.plan_and_arm = lambda st, lane, ls, key, ck, prod, v, d, snap, dry: bseen.append((key, ck, d))
    st, ln = cost_run(75, rc=0, ls_extra={"planned_from": bpf})
    check("V-AP-BREAKER-REPLANS", len(bseen) == 1 and bseen[0][1] == bpf["checkpoint"] and "COST BREAKER" in bseen[0][2]
          and st["lanes"]["L"]["status"] == "RUNNING" and st["lanes"]["L"].get("breaker_replans") == 1
          and any(r["kind"] == "breaker_replan" for r in ledger()))
    ap.lane_tick(st, ln, False)
    check("V-AP-BREAKER-ONCE-PER-HOLD", len(bseen) == 1)
    # round 2: a breaker re-plan that drew a policy refusal resumes from its kept plan at the next tick
    st["lanes"]["L"].update(judged_for=None, pending_plan={"for": "m-aaaaaaaaaaaa:75", "verdict": {"verdict": "AGREE"},
                                                          "directive": "COST BREAKER kept", "bad": ["no rival"]})
    ap.lane_tick(st, ln, False)
    check("V-AP-BREAKER-RESUMES-KEPT-PLAN", len(bseen) == 2 and "COST BREAKER kept" in bseen[1][2]
          and "POLICY REFUSED" in bseen[1][2])
    bseen.clear()
    st, ln = cost_run(76, rc=0, ls_extra={"planned_from": bpf, "breaker_replans": 2})
    check("V-AP-BREAKER-CAPPED-PARKS", not bseen and st["lanes"]["L"]["status"] == "PARKED"
          and st["lanes"]["L"].get("park_kind") == "breaker")
    st, ln = cost_run(77, rc=0)
    check("V-AP-BREAKER-NO-JUDGMENT-PARKS", not bseen and st["lanes"]["L"]["status"] == "PARKED"
          and st["lanes"]["L"].get("park_kind") == "breaker")
    st, ln = cost_run(78, ls_extra={"planned_from": bpf})  # certificates registered: topped up, never re-planned
    check("V-AP-BREAKER-NOT-WHEN-TOPPED-UP", not bseen and st["lanes"]["L"]["status"] == "RUNNING")
    ap.plan_and_arm = keep_pa
    # 2026-11-25 FIFATC (disk full): a tick that died unsaved left judged_for set; the next tick clears it.
    tseen, keep_lt = [], ap.lane_tick
    ap.lane_tick = lambda st, lane, dry: tseen.append(st["lanes"]["L"].get("judged_for"))
    st = {"lanes": {"L": {"status": "RUNNING", "judged_for": "m-x:1", "tick_open": 1.0}}}
    ap.tick_lane(st, lanes[0], False)
    check("V-AP-TICK-INTERRUPTED-REJUDGES", tseen == [None] and "tick_open" not in st["lanes"]["L"]
          and any(r["kind"] == "tick_recovered" for r in ledger()))
    tseen.clear()
    st = {"lanes": {"L": {"status": "RUNNING", "judged_for": "m-x:1"}}}
    ap.tick_lane(st, lanes[0], False)
    check("V-AP-TICK-CLEAN-KEEPS-JUDGMENT", tseen == ["m-x:1"] and "tick_open" not in st["lanes"]["L"])

    def _boom(*a, **k):
        raise OSError(28, "No space left on device")
    ap.lane_tick = _boom
    st = {"lanes": {"L": {"status": "RUNNING", "judged_for": "m-x:1"}}}
    ap.tick_lane(st, lanes[0], False)
    check("V-AP-TICK-ERROR-PARKS", st["lanes"]["L"]["status"] == "PARKED" and "tick_open" not in st["lanes"]["L"])
    # round 2 (Owner "hazlas todas"): idle watchdog, one notice when nothing at all changed for WATCHDOG_S
    ap.lane_tick = lambda st, lane, dry: None
    fresh(79)
    st = {"lanes": {"L": {"status": "RUNNING", "gen": "S1K", "mission": "m-aaaaaaaaaaaa"}}}
    ap.tick_lane(st, lanes[0], False)
    wd0 = dict(st["lanes"]["L"].get("wd") or {})
    check("V-AP-WATCHDOG-QUIET-WHEN-NEW", "WATCHDOG" not in q_text() and wd0.get("since") and not wd0.get("told"))
    st["lanes"]["L"]["wd"]["since"] -= 3 * 3600 + 1  # a fixed 3 h, never the (possibly mutated) constant
    ap.tick_lane(st, lanes[0], False)
    check("V-AP-WATCHDOG-ALERTS", q_text().count("WATCHDOG") == 1 and any(r["kind"] == "watchdog_idle" for r in ledger()))
    ap.tick_lane(st, lanes[0], False)
    check("V-AP-WATCHDOG-ONCE", q_text().count("WATCHDOG") == 1)
    rec["cost_mark"] = {"tokens": 5}
    recp.write_text(json.dumps(rec))
    ap.tick_lane(st, lanes[0], False)
    check("V-AP-WATCHDOG-RESETS-ON-CHANGE", q_text().count("WATCHDOG") == 1 and not st["lanes"]["L"]["wd"].get("told"))
    rec.pop("cost_mark", None)
    recp.write_text(json.dumps(rec))
    ap.lane_tick = keep_lt
    # round 2: alerts.json lists parked lanes (by their last non-notice queue line) and idle hits
    ap.owner_queue("P", "PARKED: boom reason")
    ap.owner_queue("P", "NOTICE (no action needed): a later notice")
    al = ap.build_alerts({"lanes": {"L": {"status": "RUNNING", "wd": {"since": 1.0, "told": 2.0, "why": "idle x"}},
                                    "P": {"status": "PARKED", "park_kind": "breaker"}}})
    check("V-AP-ALERTS-LIST-PARKED-AND-IDLE", any(a["lane"] == "P" and "boom reason" in a["text"] for a in al)
          and any(a["lane"] == "L" and a["level"] == "idle" for a in al) and len(al) == 2)
    ap.write_alerts({"lanes": {"P": {"status": "PARKED"}}})
    check("V-AP-ALERTS-WRITTEN", [a["lane"] for a in json.loads((tmp / "home" / "alerts.json").read_text())["alerts"]]
          == ["P"])
    # round 3 (Owner 2026-11-26 "autorizo y deberia tener la capacidad"): an Owner answer reaches the lane
    (tmp / "home" / "answers.jsonl").unlink(missing_ok=True)
    ap.record_answer("L", "  redefine the pool as census minus receipts  ")
    _st3 = {"lanes": {"L": {"status": "PARKED", "park_kind": "breaker", "judged_for": "m-x:1",
                            "mission": "m-bbbbbbbbbbbb"}}}
    _l3 = _st3["lanes"]["L"]
    check("V-AP-ANSWER-UNPARKS-AND-RECORDS", ap.take_answers(_st3, {"L"}) == 1 and _l3["status"] == "WAITING"
          and _l3["judged_for"] is None and _l3["park_kind"] is None
          and [r["text"] for r in (_l3.get("owner_rulings") or [])] == ["redefine the pool as census minus receipts"]
          and any(r["kind"] == "owner_answer" for r in ledger()))
    check("V-AP-ANSWER-TAKEN-ONCE", ap.take_answers(_st3, {"L"}) == 0 and len((_l3.get("owner_rulings") or [])) == 1)
    ap.record_answer("NOPE", "x")
    check("V-AP-ANSWER-UNKNOWN-LANE-IGNORED", ap.take_answers(_st3, {"L"}) == 0 and "NOPE" not in _st3["lanes"]
          and len((_l3.get("owner_rulings") or [])) == 1)
    # round 9 (Owner 2026-11-27 "subele el nivel de autonomia brutalmente"; WIIPARTY S400W and WSR S405R sat all
    # night on questions): a question open >= AUTO_RULE_S is answered through answers.jsonl, unless it is a command
    # that is not plainly worktree-local or it names money, budget, authority or an outside effect
    _af9 = tmp / "home" / "answers.jsonl"
    _keep_a9 = _af9.read_text() if _af9.exists() else None
    _keep_m9, _t9, _p9 = ap.mission, __import__("time").time(), str(tmp / "prod9")

    def _qrec(needs, mins):
        return {"state": "BLOCKED", "blocked_intent": {"kind": "DECISION_REQUEST", "needs": needs},
                "blocker": {"at": _t9 - mins * 60}}
    _q9 = {"m-q1": _qrec("Owner decision: run R2 first, or certify now? Agent recommends R2 first.", 40),
           "m-q2": _qrec(f"approve Bash: rm build; cp -a {_p9}/build build; python3 configure.py", 40),
           "m-q3": _qrec("approve Bash: rm -rf /home/kobii/missions/x/build", 40),
           "m-q4": _qrec("raise the token budget to 50M for this lane?", 40),
           "m-q5": _qrec("Owner decision: A or B?", 10)}
    _st9 = {"lanes": {f"Q{i}": {"status": "RUNNING", "mission": f"m-q{i}"} for i in range(1, 6)}}
    _ln9 = [{"name": f"Q{i}", "product": _p9} for i in range(1, 6)]
    _af9.unlink(missing_ok=True)
    _r0 = q_text().count("auto-ruling refused")
    ap.mission = lambda mid: _q9.get(mid)
    try:
        n9, n9b = ap.auto_rule(_st9, _ln9, now=_t9), ap.auto_rule(_st9, _ln9, now=_t9)
    finally:
        ap.mission = _keep_m9
    _a9 = {json.loads(x)["lane"]: json.loads(x)["text"] for x in (_af9.read_text().splitlines() if _af9.exists() else [])}
    if _keep_a9 is None:
        _af9.unlink(missing_ok=True)
    else:
        _af9.write_text(_keep_a9)
    check("V-AP-AUTO-RULE-DECIDES", "recommendation" in _a9.get("Q1", ""))
    check("V-AP-AUTO-RULE-APPROVES-WORKTREE-CMD", _a9.get("Q2", "").startswith("APPROVED") and "configure.py" in _a9["Q2"])
    check("V-AP-AUTO-RULE-REFUSES-OUTSIDE", "Q3" not in _a9 and "Q4" not in _a9
          and q_text().count("auto-ruling refused") - _r0 == 2)
    check("V-AP-AUTO-RULE-WAITS", "Q5" not in _a9)
    check("V-AP-AUTO-RULE-ONCE", n9 == 2 and n9b == 0)
    check("V-AP-AUTO-RULE-CMD-CLASSES",
          ap.worktree_safe_cmd(f"rm build; cp -a {_p9}/build build && python3 configure.py", _p9)[0]
          and not ap.worktree_safe_cmd(f"rm -rf {_p9}/build", _p9)[0]
          and not ap.worktree_safe_cmd("git push origin main", _p9)[0]
          and not ap.worktree_safe_cmd("cat a | sh", _p9)[0]
          and not ap.worktree_safe_cmd("cp x ../y", _p9)[0]
          and not ap.worktree_safe_cmd(f"mv {_p9}/a b", _p9)[0]
          and not ap.worktree_safe_cmd("rm -rf .", _p9)[0]
          and not ap.worktree_safe_cmd("cp a /etc/x", _p9)[0])
    _bm = tmp / "state" / "gsd-mission-m-bbbbbbbbbbbb.json"
    _bm.write_text(json.dumps({"mission_id": "m-bbbbbbbbbbbb", "state": "BLOCKED", "blocker": {"at": 1.0},
                               "blocked_intent": {"kind": "DECISION_REQUEST", "answer": None, "needs": "pool question?"}}))
    _calls, keep_dr = [], ap.decide_ruling
    ap.decide_ruling = lambda mid, rid, text: (_calls.append((mid, rid, text)), (True, ""))[1]
    ap.deliver_rulings("L", _l3, True)
    check("V-AP-RULING-NOT-DELIVERED-DRY", _calls == [])
    ap.deliver_rulings("L", _l3, False)
    ap.deliver_rulings("L", _l3, False)
    ap.decide_ruling = keep_dr
    check("V-AP-RULING-DELIVERED-ONCE", len(_calls) == 1 and _calls[0][0] == "m-bbbbbbbbbbbb"
          and "census minus receipts" in _calls[0][2])
    _st4 = {"lanes": {"Q": {"status": "RUNNING", "mission": "m-bbbbbbbbbbbb"}}}
    check("V-AP-QUESTION-ALERTS", any(a["level"] == "question" and "pool question?" in a["text"]
                                      and "answer Q" in a["text"] for a in ap.build_alerts(_st4)))
    _st4["lanes"]["Q"]["owner_rulings"] = [{"id": "r1", "text": "yes", "at": 2.0}]
    check("V-AP-QUESTION-QUIET-WHEN-ANSWERED", not any(a["level"] == "question" for a in ap.build_alerts(_st4)))
    _bm.unlink()
    _pp, _had = Path(ap.HOME) / "planner_prompt.md", (Path(ap.HOME) / "planner_prompt.md").exists()
    if not _had:
        _pp.write_text("PLAN {NAME} {LANE} {EVOLUTION}")
    ap._RULINGS["L"] = list((_l3.get("owner_rulings") or []))
    _pr = [ap.planner_prompt(dict(lanes[0], name="L"), "S9K", "ck.md", str(tmp), {"verdict": "AGREE"})]
    ap._RULINGS.pop("L", None)
    _pr.append(ap.planner_prompt(dict(lanes[0], name="L"), "S9K", "ck.md", str(tmp), {"verdict": "AGREE"}))
    if not _had:
        _pp.unlink()
    check("V-AP-RULING-IN-PLANNER-PROMPT", len(_pr) == 2 and "OWNER RULINGS" in _pr[0]
          and "census minus receipts" in _pr[0] and "OWNER RULINGS" not in _pr[1])
    (tmp / "home" / "answers.jsonl").unlink(missing_ok=True)
    # round 2: the tmp sweep removes only this programme's own old scratch dirs
    sw = tmp / "sweep"
    sw.mkdir(exist_ok=True)
    _sw_old = __import__("time").time() - 2 * 86400
    for _swn in ("ap-dry-old1", "ap-test-old2", "ap-dry-young", "other-old"):
        (sw / _swn).mkdir(exist_ok=True)
        (sw / _swn / "f").write_text("x")
    (sw / "ap-dry-file").write_text("x")
    for _swn in ("ap-dry-old1", "ap-test-old2", "other-old", "ap-dry-file"):
        os.utime(sw / _swn, (_sw_old, _sw_old))
    gone = ap.sweep_own_tmp(sw)
    # round 2b (WIIPARTY S357W): a 0-byte MATCH snapshot (disk full mid-write) is quarantined and re-seeded, no crash
    keep_m100 = ap.match_at100
    ap.match_at100 = lambda lane, p: ({"u::f"}, None)
    msnap = Path(ap.OUT) / "match" / "MZ.json"
    msnap.parent.mkdir(parents=True, exist_ok=True)
    for _c in msnap.parent.glob("MZ.json.corrupt-*"):
        _c.unlink()
    msnap.write_text("")
    mlane = {"name": "MZ", "match_report": {"cmd": ["true"], "path": "x"}}
    try:
        mr = ap.verify_match(mlane, str(tmp / "cwd"), [])
    except Exception as exc:  # noqa: BLE001 -- a crash here is this check's failure, not a crash-kill
        mr = f"EXC {exc!r}"
    finally:
        ap.match_at100 = keep_m100
    check("V-AP-MATCH-SNAPSHOT-CORRUPT-RESEEDS", "seeded from HEAD" in str(mr) and json.loads(msnap.read_text())
          == ["u::f"] and list(msnap.parent.glob("MZ.json.corrupt-*")))
    msnap.unlink()
    check("V-AP-SWEEP-OWN-OLD-ONLY", gone == 2 and sorted(p.name for p in sw.iterdir())
          == ["ap-dry-file", "ap-dry-young", "other-old"])
    # Spec ascension-autopilot-stall-fixes (Owner "y" 2026-11-16). F1: no certificate, but >= 1 new commit on the
    # generation branch AND a cost_mark after the last top-up -> one top-up booked basis=progress. F2: < 1.5 h of wall
    # left -> the same authority act extends the wall. F4: a halt with commits and no checkpoint is continued once.
    pc = {"n": "0"}
    ap.sh = lambda cmd, **k: ((prog["rc"], "") if "diff" in cmd else (0, pc["n"]) if "rev-list" in cmd
                              else (0, sh_out["dirty"] if "status" in cmd else ""))

    def prog_run(set_at, commits="2", mark_at=500.0, created=None, **kw):
        pc["n"] = commits
        rec.update(binding={"root": str(tmp / "no-tree"), "head": "c" * 40, "branch": "s1/work"}, cost_mark={"at": mark_at},
                   created_at=created if created is not None else __import__("time").time(), max_hours=16.0)
        return cost_run(set_at, rc=0, **kw)
    st, ln = prog_run(90)
    a = auth_calls()
    tops = [r for r in ledger() if r["kind"] == "auto_topup"]
    check("V-AP-TOPUP-PROGRESS", len(a) == 1 and "--extend-hours" not in a[0] and len(tops) == 1
          and tops[0].get("basis", "").startswith("proven progress") and st["lanes"]["L"].get("topup_head") == "c" * 40
          and any(c[0] == "release" for c in calls))
    prog_run(91, commits="0")
    check("V-AP-TOPUP-NOPROGRESS", not auth_calls() and "no proven progress" in q_text())
    prog_run(92, mark_at=0)
    check("V-AP-TOPUP-FP-ONLY", not auth_calls())
    prog_run(93, ls_extra={"topup_at": 1000.0})
    check("V-AP-TOPUP-PROGRESS-SINCE-LAST", not auth_calls())
    prog_run(94, lane_env=dict(envt, tokens=1))
    check("V-AP-TOPUP-PROGRESS-ENVELOPE", not auth_calls() and "envelope" in q_text())
    prog_run(95, created=__import__("time").time() - 15 * 3600)
    a = auth_calls()
    check("V-AP-TOPUP-AGE", len(a) == 1 and "--extend-hours" in a[0] and a[0][a[0].index("--extend-hours") + 1] == "4"
          and [r.get("extend_hours") for r in ledger() if r["kind"] == "auto_topup"] == [4.0])
    # 2026-11-16 S77M: an unbound mission (no worktree binding) works in its work_dir; that HEAD is the generation head
    keep_sh3 = ap.sh
    ap.sh = lambda cmd, **k: (0, "f" * 40) if "rev-parse" in cmd else keep_sh3(cmd, **k)
    pc["n"] = "6"
    rec.pop("binding", None)
    rec.update(cost_mark={"at": 500.0}, created_at=__import__("time").time(), max_hours=16.0, work_dir=str(tmp))
    st, ln = cost_run(88, rc=0)
    tops = [r for r in ledger() if r["kind"] == "auto_topup"]
    check("V-AP-TOPUP-PROGRESS-UNBOUND", len(auth_calls()) == 1 and len(tops) == 1
          and tops[0].get("basis", "").startswith("proven progress") and st["lanes"]["L"].get("topup_head") == "f" * 40)
    ap.sh = keep_sh3
    for k in ("cost_mark", "created_at", "max_hours", "work_dir"):
        rec.pop(k, None)
    hdirs = []
    ffc = {"r": (True, "fast-forwarded the product"), "heads": []}
    keep_ff = ap.evolve.ff_to  # real git is driven in the EVO block below; here only the decision is under test
    ap.evolve.ff_to = lambda p, h, d=False: ffc["heads"].append(h) or ffc["r"]

    def halt_run(set_at, commits="5", ls_extra=None, reason="owner dead and budget: older than 16.0 h", dirty=""):
        st = fresh(set_at)
        pc["n"] = commits
        sh_out["dirty"] = dirty
        ap.plan = lambda *a: hdirs.append(a[5]) or good_plan()
        rec.update(state="HALTED", reason=reason,
                   binding={"root": str(tmp / "no-tree"), "head": "d" * 40, "branch": "s9/work"})
        recp.write_text(json.dumps(rec))
        st["lanes"] = {"L": dict({"status": "RUNNING", "gen": "S90L", "base": "b0", "blank": 0, "arm_fails": 0,
                                  "mission": "m-aaaaaaaaaaaa", "planned_from": {
                                      "checkpoint": str(tmp / "ck.md"), "verdict": {"verdict": "AGREE", "notes": "k"}}},
                                 **(ls_extra or {}))}
        ap.lane_tick(st, lanes[0], False)
        return st["lanes"]["L"]
    L1 = halt_run(96)
    check("V-AP-HALT-CONTINUE", any(c[0] == "arm" for c in calls) and L1.get("continued_from") == "m-aaaaaaaaaaaa"
          and L1["status"] == "RUNNING" and any(r["kind"] == "halt_continue" for r in ledger())
          and "CONTINUATION" in hdirs[-1] and "s9/work" in hdirs[-1]
          and (L1.get("planned_from") or {}).get("checkpoint") == str(tmp / "ck.md"))
    L1 = halt_run(97, ls_extra={"continued_from": "m-older"})
    check("V-AP-HALT-CONTINUE-ONCE", L1["status"] == "PARKED" and not any(c[0] == "arm" for c in calls))
    L1 = halt_run(98, commits="0")
    check("V-AP-HALT-NOCOMMIT", L1["status"] == "PARKED" and not any(c[0] == "arm" for c in calls))
    L1 = halt_run(99, ls_extra={"planned_from": None})
    check("V-AP-HALT-NO-JUDGMENT-PARKS", L1["status"] == "PARKED" and not any(c[0] == "arm" for c in calls))
    # review 2026-11-16: M1 an explicit close is the Owner's stop; M2 the one continuation survives a failed arm
    L1 = halt_run(100, reason="owner close (HALTED): Owner stops this lane")
    check("V-AP-HALT-OWNER-CLOSE-PARKS", L1["status"] == "PARKED" and not any(c[0] == "arm" for c in calls))
    L1 = halt_run(101, dirty=" M .planning/STATE.md")
    check("V-AP-HALT-RETRY-KEEPS-ONCE", not any(c[0] == "arm" for c in calls) and "continued_from" not in L1
          and L1["status"] == "RUNNING" and L1.get("arm_fails") == 1)
    L1 = halt_run(102, ls_extra={"pending_plan": {"for": "continue:m-aaaaaaaaaaaa", "verdict": {"verdict": "AGREE"},
                                                  "bad": ["EVO RESEARCH: caps 13,000,000 > research generation cap"]}})
    check("V-AP-HALT-REPLAN-TOLD-WHY", any(c[0] == "arm" for c in calls) and "AUTOPILOT POLICY REFUSED" in hdirs[-1]
          and "caps 13,000,000" in hdirs[-1] and "CONTINUATION" in hdirs[-1])
    # 2026-11-18 (FIFA S146F): un-parked to WAITING after a refused continuation, the lane re-parked at once in silence,
    # because only a RUNNING lane was continued; the kept continuation plan now resumes, and nothing else does
    L1 = halt_run(105, ls_extra={"status": "WAITING", "pending_plan": {
        "for": "continue:m-aaaaaaaaaaaa", "verdict": {"verdict": "AGREE"}, "bad": ["lane research budget exceeded"]}})
    check("V-AP-HALT-UNPARKED-CONTINUATION-RESUMES", any(c[0] == "arm" for c in calls) and L1["status"] == "RUNNING"
          and "lane research budget exceeded" in hdirs[-1])
    L1 = halt_run(106, ls_extra={"status": "WAITING"})
    check("V-AP-HALT-WAITING-WITHOUT-PLAN-PARKS", L1["status"] == "PARKED" and not any(c[0] == "arm" for c in calls))
    # 2026-11-18 (MKW S151M): INCONCLUSIVE on a checkpoint its worker marked not final is continued once, then parks
    udirs = []

    hold_now = rec["owner_hold"]  # a cost hold here (the top-up block restores the checkpoint hold later)

    def unfinished_run(set_at, final=False, ls_extra=None):
        rec["owner_hold"] = dict(keep_hold)
        st = fresh(set_at)
        rec.update(state="RUNNING", reason="")
        recp.write_text(json.dumps(rec))
        udirs.clear()
        ap.judge = lambda *a: {"verdict": "INCONCLUSIVE", "checkpoint_final": final, "notes": "own gate red, interim",
                               "_tokens": 5}
        ap.plan = lambda *a: udirs.append(a[5]) or good_plan()
        st["lanes"] = {"L": dict({"status": "RUNNING", "gen": "S90L", "base": "b0", "blank": 0, "arm_fails": 0,
                                  "mission": "m-aaaaaaaaaaaa", "planned_from": {
                                      "checkpoint": str(tmp / "ck.md"), "verdict": {"verdict": "AGREE", "notes": "k"}}},
                                 **(ls_extra or {}))}
        ap.lane_tick(st, lanes[0], False)
        return st["lanes"]["L"]
    L1 = unfinished_run(107)
    check("V-AP-UNFINISHED-CONTINUES", any(c[0] == "arm" for c in calls) and L1["status"] == "RUNNING"
          and L1.get("unfinished_streak") == 1 and udirs and "not final" in udirs[-1] and "own gate red" in udirs[-1]
          and any(r["kind"] == "unfinished_continue" for r in ledger()))
    L1 = unfinished_run(108, ls_extra={"unfinished_streak": 1})
    check("V-AP-UNFINISHED-ONCE-THEN-PARKS", L1["status"] == "PARKED" and not any(c[0] == "arm" for c in calls))
    L1 = unfinished_run(109, final=True)
    check("V-AP-UNFINISHED-FINAL-PARKS", L1["status"] == "PARKED" and not any(c[0] == "arm" for c in calls))
    rec["owner_hold"] = hold_now
    recp.write_text(json.dumps(rec))
    # 2026-11-18 (FIFA S170F, MKW S151M): a mission settled HALTED (authority spent) with its checkpoint committed on
    # the branch is judged from that checkpoint when the lane is un-parked, instead of parking at once
    keep_cfb = ap.checkpoint_from_branch
    ap.checkpoint_from_branch = lambda p, b, h: str(tmp / "ck.md")
    L1 = halt_run(110, ls_extra={"status": "WAITING"})
    check("V-AP-TERMINAL-CHECKPOINT-JUDGED", any(c[0] == "arm" for c in calls) and L1["status"] == "RUNNING"
          and any(r["kind"] == "judge" for r in ledger()))
    # 2026-11-19 (FIFATC S118C): a halted worker on a stale side branch; discovery parks on its old checkpoint, but a
    # kept judgment that names its own checkpoint is planned from that one, never discovered nor judged
    keep_disc, keep_en = ap.evolve.discover_checkpoint, ap.evolve.enabled
    ap.evolve.discover_checkpoint = lambda *a, **k: ("PARK", "not a fast-forward of the product HEAD")
    ap.evolve.enabled = lambda home: True  # discovery runs only under EVO
    L1 = halt_run(111, ls_extra={"status": "WAITING", "pending_plan": {
        "for": "m-aaaaaaaaaaaa:terminal", "checkpoint": str(tmp / "redo.md"), "verdict": {"verdict": "AGREE"},
        "directive": "REDO from main"}})
    check("V-AP-KEPT-JUDGMENT-NAMES-ITS-CHECKPOINT", any(c[0] == "arm" for c in calls) and L1["status"] == "RUNNING"
          and (L1.get("planned_from") or {}).get("checkpoint") == str(tmp / "redo.md") and "REDO from main" in hdirs[-1]
          and not any(r["kind"] == "judge" for r in ledger()))
    L1 = halt_run(112, ls_extra={"status": "WAITING", "pending_plan": {
        "for": "m-aaaaaaaaaaaa:terminal", "verdict": {"verdict": "AGREE"}, "directive": "no checkpoint named"}})
    check("V-AP-KEPT-JUDGMENT-WITHOUT-CHECKPOINT-STILL-DISCOVERS", L1["status"] == "PARKED"
          and not any(c[0] == "arm" for c in calls))
    # 2026-11-27 MKWLIB S483L (Owner "raise the autonomy", pane 1dd4b8cf): a branch park first brings stranded work home
    keep_rs, _rs_calls = ap.reconcile_stranded, []
    ap.reconcile_stranded = lambda lane, ls, rec, dry: (_rs_calls.append(rec), "autopilot: bring S1L work home")[1]
    L1 = halt_run(113, ls_extra={"status": "WAITING"})
    check("V-AP-BRANCH-PARK-BRINGS-HOME-FIRST", L1["status"] != "PARKED" and len(_rs_calls) == 1
          and float(L1.get("held_grace_until") or 0) > __import__("time").time() + 60
          and not any(c[0] == "arm" for c in calls))
    ap.reconcile_stranded = lambda lane, ls, rec, dry: (_rs_calls.append(rec), "skip: x")[1]
    L1 = halt_run(114, ls_extra={"status": "WAITING"})
    check("V-AP-BRANCH-PARK-SKIP-STILL-PARKS", L1["status"] == "PARKED" and L1.get("park_kind") == "branch"
          and len(_rs_calls) == 2)
    ap.reconcile_stranded = keep_rs
    ap.evolve.discover_checkpoint, ap.evolve.enabled = keep_disc, keep_en
    ap.checkpoint_from_branch = keep_cfb
    # F4b (2026-11-16): the product is fast-forwarded to the halted head BEFORE the arm; refused -> park, told why
    ffc["heads"].clear()
    halt_run(103)
    check("V-AP-HALT-FF-BEFORE-ARM", ffc["heads"] == ["d" * 40] and any(c[0] == "arm" for c in calls)
          and "fast-forwarded to that commit" in hdirs[-1] and "never commit in the old work tree" in hdirs[-1])
    ffc["r"] = (False, "the branch head dddd is not a fast-forward of the product HEAD eeee")
    L1 = halt_run(104)
    check("V-AP-HALT-FF-REFUSED-PARKS", L1["status"] == "PARKED" and not any(c[0] == "arm" for c in calls)
          and "not a fast-forward" in q_text() and "continued_from" not in L1)
    ap.evolve.ff_to = keep_ff
    # F6 + F2b (2026-11-16): a RUNNING mission with no hold. Launch held >= 30 min -> one Owner line per mission and
    # reason (S71F/S69T sat 8 h unseen). < 1.5 h of wall with work on the branch -> one extension inside the envelope,
    # no token change (S65M halted on age at 07:45 with 3 commits); refused by gsd_mission -> the Owner is told first.
    def watch_run(reason="launch held: cwd not aligned with work_dir (diverged): x", held_s=3600, age_h=2.0,
                  commits="2", st=None, fail=(), env=envt, spent=1_000_000, wall=None, state="RUNNING", blocker=None):
        if st is None:
            rec["owner_hold"] = {"set_at": 0}
            st = fresh(0)
            st["lanes"] = {"L": {"status": "RUNNING", "gen": "S91L", "base": "b0", "blank": 0, "arm_fails": 0,
                                 "mission": "m-aaaaaaaaaaaa"}}
        calls.clear()
        fail_on.update(fail)
        pc["n"] = commits
        now = __import__("time").time()
        rec.pop("blocker", None)
        if blocker is not None:
            rec["blocker"] = dict({"at": now - held_s}, **blocker)  # a given `at` is the same blocker again
        rec.update(state=state, owner_hold=None, reason=reason, updated_at=now - held_s,
                   created_at=now - age_h * 3600, max_hours=16.0, authority_tokens=10_000_000,
                   cost_mark={"tokens": spent, "at": now},
                   binding={"root": str(tmp / "no-tree"), "head": "e" * 40, "branch": "s91/work"})
        recp.write_text(json.dumps(rec))
        keep_wall = ap.WALL
        ap.WALL = wall or __import__("datetime").datetime.fromtimestamp(now + 30 * 86400, __import__("datetime").timezone.utc)
        try:
            ap.lane_tick(st, dict(lanes[0], envelope=env) if env else dict(lanes[0]), False)
        finally:
            ap.WALL = keep_wall
        return st
    W = watch_run()
    check("V-AP-HELD-RUNNING-NOTICE", q_text().count("RUNNING with no worker") == 1 and not auth_calls()
          and W["lanes"]["L"]["status"] == "RUNNING")
    watch_run(st=W)
    check("V-AP-HELD-NOTICE-ONCE", q_text().count("RUNNING with no worker") == 1)
    watch_run(held_s=600)
    check("V-AP-HELD-NOTICE-WAITS", "RUNNING with no worker" not in q_text())
    # round 9 (Owner 2026-11-27 "subele el nivel de autonomia brutalmente"): a lane parked "branch" with a mission is
    # ticked again (RUNNING, judgment cleared), at most every BRANCH_RETRY_S
    def _bp(at):
        rec["owner_hold"] = {"set_at": 0}  # fresh() writes into it; watch_run clears it again
        s = fresh(0)
        s["lanes"] = {"L": {"status": "PARKED", "park_kind": "branch", "gen": "S91L", "base": "b0", "blank": 0,
                            "arm_fails": 0, "mission": "m-aaaaaaaaaaaa", "judged_for": "m-aaaaaaaaaaaa:x",
                            "branch_retry_at": at}}
        return s
    B1 = watch_run(held_s=600, st=_bp(0))
    B2 = watch_run(held_s=600, st=_bp(__import__("time").time() + 600))
    check("V-AP-BRANCH-PARK-RETRIED", B1["lanes"]["L"]["status"] == "RUNNING" and B1["lanes"]["L"]["park_kind"] is None
          and B1["lanes"]["L"]["judged_for"] is None
          and float(B1["lanes"]["L"]["branch_retry_at"]) > __import__("time").time() + 800
          and B2["lanes"]["L"]["status"] == "PARKED")
    # round 2 (Owner "hazlas todas"; MKW S338M held 15 h): held >= HELD_REPLAN_S is re-planned from the kept judgment
    hseen, keep_pa2 = [], ap.plan_and_arm
    ap.plan_and_arm = lambda st, lane, ls, key, ck, prod, v, d, snap, dry: hseen.append((key, ck, d))
    rec["owner_hold"] = {"set_at": 0}
    H = fresh(0)
    H["lanes"] = {"L": {"status": "RUNNING", "gen": "S92L", "base": "b0", "blank": 0, "arm_fails": 0,
                        "mission": "m-aaaaaaaaaaaa", "planned_from": {"checkpoint": str(tmp / "ck.md"),
                                                                     "verdict": {"verdict": "AGREE"}}}}
    # round 8: the held path tries alignment and the FINAL checkpoint before the re-plan (wired, not only defined)
    wired8, keep_al8, keep_fc8 = [], ap.held_align, ap.held_final_checkpoint
    ap.held_align = lambda st, lane, ls, mid, rec, dry: wired8.append(("align", mid)) or ""
    ap.held_final_checkpoint = lambda lane, ls: wired8.append(("final", ls.get("gen"))) or ""
    try:
        watch_run(held_s=3 * 3600, st=H)
    finally:
        ap.held_align, ap.held_final_checkpoint = keep_al8, keep_fc8
    check("V-AP-HELD-REPAIR-WIRED", wired8 == [("align", "m-aaaaaaaaaaaa"), ("final", "S92L")])
    check("V-AP-HELD-REPLANS", len(hseen) == 1 and "LAUNCH HELD" in hseen[0][2] and hseen[0][1] == str(tmp / "ck.md")
          and H["lanes"]["L"].get("breaker_replans") == 1
          and any(r["kind"] == "breaker_replan" and r.get("cause") == "held" for r in ledger()))
    ap.lane_tick(H, dict(lanes[0], envelope=envt), False)
    check("V-AP-HELD-REPLAN-ONCE", len(hseen) == 1)
    W = watch_run(held_s=3 * 3600)
    check("V-AP-HELD-NO-JUDGMENT-PARKS", len(hseen) == 1 and W["lanes"]["L"]["status"] == "PARKED"
          and W["lanes"]["L"].get("park_kind") == "breaker")
    ap.plan_and_arm = keep_pa2
    _hn = __import__("time").time()
    check("V-AP-HELD-PREPARED-RENEWAL-COUNTS", ap.held_too_long(
        {"state": "PREPARED", "reason": "launch held: cwd diverged", "updated_at": _hn - 3 * 3600}, _hn)
          and not ap.held_too_long({"state": "PREPARED", "reason": "owner hold: arming", "updated_at": _hn - 9e3}, _hn)
          and not ap.held_too_long({"state": "BLOCKED", "reason": "launch held: x", "updated_at": _hn - 9e3}, _hn))
    # 2026-11-17 (S108W, Owner "b"): BLOCKED on a host permission prompt is told once, the lane stays RUNNING
    BLK = {"class": "HOST_GATE", "unblock_condition": {"gate": "permission prompt", "needs": "approve Bash: rm cfg"}}
    W = watch_run(reason="progress moved", state="BLOCKED", blocker=BLK)
    check("V-AP-BLOCKED-NOTICE", q_text().count("is BLOCKED for") == 1 and "approve Bash: rm cfg" in q_text()
          and W["lanes"]["L"]["status"] == "RUNNING")
    watch_run(st=W, reason="progress moved", state="BLOCKED", blocker=dict(BLK, at=rec["blocker"]["at"]))
    check("V-AP-BLOCKED-NOTICE-ONCE", q_text().count("is BLOCKED for") == 1)
    watch_run(reason="progress moved", state="BLOCKED", blocker=BLK, held_s=600)
    check("V-AP-BLOCKED-NOTICE-WAITS", "is BLOCKED for" not in q_text())
    rec.pop("blocker", None)
    W = watch_run(reason="running", age_h=15.0)
    a = auth_calls()
    check("V-AP-AGE-EXTEND-PROGRESS", len(a) == 1 and "--tokens" not in a[0] and "--extend-hours" in a[0]
          and a[0][a[0].index("--extend-hours") + 1] == "4" and a[0][a[0].index("--owner-turn") + 1] == envt["owner_turn"]
          and [r.get("extend_hours") for r in ledger() if r["kind"] == "age_extend"] == [4.0])
    watch_run(reason="running", age_h=15.0, st=W)
    check("V-AP-AGE-EXTEND-ONCE", not auth_calls())
    watch_run(reason="running", age_h=15.0, commits="0")
    check("V-AP-AGE-EXTEND-NEEDS-WORK", not auth_calls() and "age wall" not in q_text())
    watch_run(reason="running", age_h=10.0)
    check("V-AP-AGE-EXTEND-NOT-EARLY", not auth_calls())
    watch_run(reason="running", age_h=15.0, fail=("authority",))
    check("V-AP-AGE-EXTEND-REFUSED-TOLD", len(auth_calls()) == 1 and "new Owner turn" in q_text()
          and not [r for r in ledger() if r["kind"] == "age_extend"])
    fail_on.clear()
    # review 2026-11-16: MEDIUM near its cap the extension waits for cost_topup's one act; LOW the two unextendable poles
    watch_run(reason="running", age_h=15.0, spent=8_000_000)
    check("V-AP-AGE-EXTEND-DEFERS-NEAR-CAP", not auth_calls() and "age wall" not in q_text())
    watch_run(reason="running", age_h=15.0, env=None)
    check("V-AP-AGE-EXTEND-NO-ENVELOPE-TOLD", not auth_calls() and "no Owner envelope turn" in q_text())
    watch_run(reason="running", age_h=15.0,
              wall=__import__("datetime").datetime.now(__import__("datetime").timezone.utc)
              + __import__("datetime").timedelta(minutes=10))
    check("V-AP-AGE-EXTEND-WALL-CLOSE-TOLD", not auth_calls() and "programme wall is too close" in q_text())
    rec["state"] = "RUNNING"
    for k in ("reason", "binding", "updated_at", "created_at", "max_hours", "cost_mark"):
        rec.pop(k, None)
    rec["owner_hold"] = dict(keep_hold)
    check("V-AP-HOLD-SHA", ap.hold_checkpoint({"evidence": "8afbd99bb2a8f512cdc67cc7433a153ae7ca78bd", "residual": "r.md"})
          == "r.md" and ap.hold_checkpoint({"evidence": "None", "residual": "r.md"}) == "r.md")
    check("V-AP-HOLD-PATH-KEPT", ap.hold_checkpoint({"evidence": "e/ck.md", "residual": "r.md"}) == "e/ck.md")
    check("V-AP-HOLD-SHA-NONE", ap.hold_checkpoint({"evidence": "8afbd99"}) == "")
    # 2026-11-17 (S113R): prose naming the file -> the file; prose naming none -> the residual
    check("V-AP-HOLD-FREEFORM", ap.hold_checkpoint(
        {"evidence": "branch worktree-s113r commit ac2201a: evidence/ascension/s113r/checkpoint.md"})
          == "evidence/ascension/s113r/checkpoint.md"
          and ap.hold_checkpoint({"evidence": "see the run log", "residual": "r.md"}) == "r.md"
          and ap.hold_checkpoint({"evidence": "/abs/dir/ck.md"}) == "/abs/dir/ck.md")
    check("V-AP-HOLD-SHA-PATH", ap.hold_checkpoint({"evidence": "c235442:evidence/s70w/ck.md", "residual": "r.md"})
          == "evidence/s70w/ck.md")
    check("V-AP-HOLD-PATH-AT-SHA", ap.hold_checkpoint({"evidence": "evidence/s177m/ck_r1b.md@74cbfef", "residual": "r.md"})
          == "evidence/s177m/ck_r1b.md" and ap.hold_checkpoint({"evidence": "e/a@b.md"}) == "e/a@b.md")
    check("V-AP-HOLD-PATH-IN-REASON", ap.hold_checkpoint({"evidence": None, "reason": "CHECKPOINT_COMPLETE: S202K final: "
          "0 new; see evidence/ascension/s202k/checkpoint_s202k.md"}) == "evidence/ascension/s202k/checkpoint_s202k.md"
          and ap.hold_checkpoint({"reason": "wrote evidence/x/held_result.json"}) == ""
          and ap.hold_checkpoint({"reason": "see e/ck.md", "residual": "r.md"}) == "r.md")
    # 2026-11-19 (Owner: "extiende tennis y dale capacidad de autoextenderse 30 veces"): an Owner grant lets a lane lift
    # its own research-allowance, designed-lever and planner stops, each once per extension, never beyond `max`
    E = ap.evolve
    xls = {"auto_extend": {"max": 2, "used": 0, "tranche": 50_000_000, "owner_turn": "t:1"}}
    check("V-AP-AUTOEXT-BOUNDED", [E.consume_extension(xls, "a"), E.consume_extension(xls, "b"),
                                   E.consume_extension(xls, "c")] == [1, 2, 0] and xls["auto_extend"]["used"] == 2
          and E.consume_extension({}, "x") == 0)
    n0 = len([r for r in ledger() if r["kind"] == "auto_extend"])
    rls = {"research_spent": 199_500_000, "research_cap": 200_000_000,
           "auto_extend": {"max": 30, "used": 0, "tranche": 50_000_000, "owner_turn": "t:2"}}
    ax_room = {"research_spent": 10_000_000, "research_cap": 200_000_000, "auto_extend": dict(rls["auto_extend"])}
    check("V-AP-AUTOEXT-RESEARCH-ALLOWANCE", ap.extend_research_if_spent("XL", rls) and rls["research_cap"] == 250_000_000
          and rls["auto_extend"]["used"] == 1 and not ap.extend_research_if_spent("XL", ax_room)
          and ax_room["auto_extend"]["used"] == 0
          and len([r for r in ledger() if r["kind"] == "auto_extend"]) == n0 + 1 and "auto-extension 1/30" in q_text()
          and not ap.extend_research_if_spent("XL", {"research_spent": 199_500_000, "research_cap": 200_000_000}))
    sls = {"synth_streak": 3, "auto_extend": {"max": 30, "used": 0}}
    lv, why = E.synthesize({}, "XL", sls, str(tmp), "FAM", lambda fam: {"none": "nothing"}, None)
    lv2, why2 = E.synthesize({}, "XL", {"synth_streak": 3}, str(tmp), "FAM", lambda fam: {"none": "nothing"}, None)
    check("V-AP-AUTOEXT-SYNTH-MAX", lv is None and "designer proposed no lever" in why and sls["synth_streak"] == 0
          and sls["auto_extend"]["used"] == 1 and lv2 is None and "in a row" in why2)

    # round 5 (Owner 2026-11-26, pane a90ef78f, WSR ruling): a design stall researches a STRATEGY_EXPANSION lever
    def esc_ls(**k):
        return dict({"synth_streak": 3, "research_spent": 0, "research_cap": 100_000_000}, **k)

    def esc_levers():
        return {"XL": [{"id": "lev_a", "family": "FAM_A", "status": "open"}]}
    none_designer = lambda fam: {"none": "nothing"}  # noqa: E731
    els, elv = esc_ls(), esc_levers()
    d = E._synth_or_park(els, elv, "XL", str(tmp), "FAM_A", none_designer, "ck_s1.md", "stall", "src")
    check("V-AP-ESCAPE-ARMS-INSTEAD-OF-PARK", d["action"] == "research" and d.get("escape") is True
          and d["lever"]["family"] == E.ESCAPE_FAMILY and d["lever"]["id"] == "xl_strategy_escape_1"
          and d["lever"]["origin"] == "autopilot" and els["escape_streak"] == 1 and els["synth_streak"] == 0
          and els["mode"] == "RESEARCH" and "FAM_A" in d["lever"]["what"] and "FUNNEL:" in d["lever"]["what"]
          and "xl_strategy_escape_1" in d["directive"] and any(x["id"] == "xl_strategy_escape_1" for x in elv["XL"]))
    d2 = E._synth_or_park(esc_ls(escape_streak=E.ESCAPE_MAX), esc_levers(), "XL", str(tmp), "FAM_A", none_designer,
                          "ck_s1.md", "stall", "src")
    check("V-AP-ESCAPE-BOUNDED", d2["action"] == "park" and "in a row" in d2["why"])
    d3 = E._synth_or_park(esc_ls(research_spent=95_000_000), esc_levers(), "XL", str(tmp), "FAM_A", none_designer,
                          "ck_s1.md", "stall", "src")
    check("V-AP-ESCAPE-NEEDS-RESEARCH-ROOM", d3["action"] == "park")
    os.environ["AP_STRATEGY_ESCAPE"] = "0"
    try:
        d4 = E._synth_or_park(esc_ls(), esc_levers(), "XL", str(tmp), "FAM_A", none_designer, "ck_s1.md", "s", "src")
    finally:
        os.environ.pop("AP_STRATEGY_ESCAPE", None)
    d5 = E._synth_or_park(esc_ls(), esc_levers(), "XL", str(tmp), "FAM_A", None, "ck_s1.md", "s", "src")
    check("V-AP-ESCAPE-KILL-SWITCH-AND-DRY", d4["action"] == "park" and d5["action"] == "park")
    GOODT = ("FUNNEL: named 1295\nFUNNEL: after evidence exclusion 0\n"
             "STRATEGY: s1 family BYTE_SIGNATURE_MATCH masked hashes vs unnamed fns\n"
             "STRATEGY: s2 family NEW_DONOR_CORPUS two new donors\n")
    POOLT = GOODT + "DISCOVERY_POOL: dp_v1 count 25 floor 20\nHELD_OUT: untouched\n"
    check("V-AP-ESCAPE-PROBLEMS-ADMITS", E.escape_problems(POOLT, {"FAM_A"}) == []
          and E.escape_problems(GOODT + "LIMITS: no donor covers it\nREOPEN: a new donor corpus\n", {"FAM_A"}) == [])
    refs = {
        "funnel": E.escape_problems(POOLT.replace("FUNNEL: named 1295\n", ""), {"FAM_A"}),
        "family": E.escape_problems(POOLT, {"FAM_A", "NEW_DONOR_CORPUS"}),
        "floor": E.escape_problems(POOLT.replace("count 25", "count 5"), {"FAM_A"}),
        "reopen": E.escape_problems(GOODT + "LIMITS: none\n", {"FAM_A"}),
        "heldout": E.escape_problems(POOLT.replace("HELD_OUT: untouched\n", ""), {"FAM_A"}),
        "nothing": E.escape_problems(GOODT, {"FAM_A"}),
    }
    check("V-AP-ESCAPE-PROBLEMS-REFUSES", all(refs.values()) and "FUNNEL" in refs["funnel"][0]
          and "not tried before" in refs["family"][0] and "below its floor" in refs["floor"][0]
          and "REOPEN" in refs["reopen"][0] and "HELD_OUT" in refs["heldout"][0])
    # round 7: the family forms generations actually write (WSR S395R lines verbatim, 2026-11-26)
    S395T = ("FUNNEL: unnamed 32853\nFUNNEL: after exclusion 74\n"
             "STRATEGY: S1 SIGNATURE_IDENTIFICATION: control 154/154 (n>=30, >=0.80 seen), unique 134, after exclusion 74.\n"
             "STRATEGY: S2 CALLGRAPH_PROPAGATION: control 88/90 (seen), unique 48, after exclusion 7.\n"
             "DISCOVERY_POOL: dp_v1 count 74 floor 20\nHELD_OUT: untouched\n")
    COLT = POOLT.replace("s1 family BYTE_SIGNATURE_MATCH", "s1 FAMILY: BYTE_SIGNATURE_MATCH")
    check("V-AP-ESCAPE-FAMILY-FORMS", E.escape_problems(S395T, {"FAM_A"}) == []
          and E.escape_problems(COLT, {"FAM_A"}) == []
          and E.escape_family("S1 FAMILY: X_Y") == "X_Y" and E.escape_family("S1 FAMILY: x") is None
          and E.escape_family("s1 family BYTE_SIG what") == "BYTE_SIG" and E.escape_family("S1 no family here") is None
          and "not tried before" in E.escape_problems(S395T, {"SIGNATURE_IDENTIFICATION"})[0])
    (tmp / "ck_lim.md").write_text(GOODT + "LIMITS: every donor-defined fn already used\nREOPEN: a sixth donor corpus\n")
    elv2 = esc_levers()
    elv2["XL"].append({"id": "xl_strategy_escape_1", "family": E.ESCAPE_FAMILY, "status": "open"})
    d6 = E._synth_or_park(esc_ls(escape_streak=1), elv2, "XL", str(tmp), E.ESCAPE_FAMILY, none_designer, "ck_lim.md",
                          "stall", "src")

    class _G:
        def prior(self, b):
            return {}

        def learn(self, *a, **k):
            pass
    d7 = E.after_judgment({"lever": "xl_strategy_escape_1", "mode": "RESEARCH"}, "INFORMATION", [], elv2, "XL", str(tmp),
                          _G(), (3, 3, 3), designer=none_designer, residual="ck_lim.md")
    check("V-AP-ESCAPE-LIMITS-PARKS-HONESTLY", d6["action"] == "park" and d6.get("park_kind") == "limits"
          and d6["why"].startswith(E.ESCAPE_LIMITS_TAG) and "sixth donor corpus" in d6["why"]
          and d7["action"] == "park" and d7.get("park_kind") == "limits")
    # round 7b (Owner "a"): funnel.json beside the residual + a `Next route:` clause in LIMITS (S395R's real shape)
    sd = tmp / "esc395"
    sd.mkdir(exist_ok=True)
    LIM395 = ("STRATEGY: S1 SIGNATURE_IDENTIFICATION: control 154/154, after exclusion 74.\n"
              "STRATEGY: S2 CALLGRAPH_PROPAGATION: control 88/90, after exclusion 7.\n"
              "LIMITS: name evidence only, no objdiff oracle. Next route (not an Owner question): transfer the 41 pool "
              "fns under a link/objdiff oracle.\n")
    (sd / "ck.md").write_text(LIM395)
    (sd / "funnel.json").write_text(json.dumps({"stages": {"universe": 34159, "named": 1306, "exclusion": 0}}))
    elv4 = esc_levers()
    elv4["XL"].append({"id": "xl_strategy_escape_1", "family": E.ESCAPE_FAMILY, "status": "open"})
    d9 = E._synth_or_park(esc_ls(escape_streak=1), elv4, "XL", str(tmp), E.ESCAPE_FAMILY, none_designer,
                          "esc395/ck.md", "stall", "src")
    one = E.escape_funnel_stages(str(tmp), "esc395/ck.md")
    (sd / "funnel.json").write_text(json.dumps({"stages": {"universe": 34159}}))
    one_stage = E.escape_problems(LIM395, {"FAM_A"}, E.escape_funnel_stages(str(tmp), "esc395/ck.md"))
    (sd / "funnel.json").write_text("not json")
    bad_json = E.escape_funnel_stages(str(tmp), "esc395/ck.md")
    no_route = E.escape_problems(LIM395.replace("Next route (not an Owner question):", "then"), {"FAM_A"}, 3)
    check("V-AP-ESCAPE-EVIDENCE-WHERE-WRITTEN", d9["action"] == "park" and d9.get("park_kind") == "limits"
          and "link/objdiff oracle" in d9["why"] and one == 3 and bad_json == 0
          and any("FUNNEL" in b for b in one_stage) and any("REOPEN" in b for b in no_route)
          and E.escape_funnel_stages(str(tmp), None) == 0
          and E.escape_reopen({"REOPEN": ["x"], "LIMITS": ["Next route: y"]}) == ["x"])
    (tmp / "ck_bad.md").write_text("FUNNEL: only one\n")
    elv3 = esc_levers()
    elv3["XL"].append({"id": "xl_strategy_escape_1", "family": E.ESCAPE_FAMILY, "status": "open"})
    d8 = E._synth_or_park(esc_ls(escape_streak=1), elv3, "XL", str(tmp), E.ESCAPE_FAMILY, none_designer, "ck_bad.md",
                          "stall", "src")
    check("V-AP-ESCAPE-REFUSAL-FEEDS-NEXT", d8["action"] == "research" and d8["lever"]["id"] == "xl_strategy_escape_2"
          and "previous escape was refused" in d8["lever"]["what"] and "FUNNEL" in d8["lever"]["what"])
    cls_ls = {"escape_streak": 2, "synth_streak": 3}
    E.after_judgment(cls_ls, "CERT", [], {}, "XL", str(tmp), _G(), (3, 3, 3))
    check("V-AP-ESCAPE-CONVERSION-RESETS", cls_ls["escape_streak"] == 0 and cls_ls["synth_streak"] == 0)
    check("V-AP-ESCAPE-SNAP-RESTORES", "escape_streak" in ap.DESIGN_SNAP_KEYS)
    # round 6 (Owner 2026-11-26 "go ahead", pane a90ef78f): a released research reservation returns to the lane's room
    rc6 = {"research_spent": 100}
    ap.book_research(rc6, "S1X", 50)
    n6 = len([r for r in ledger() if r["kind"] == "research_credit"])
    c6 = [ap.credit_research("XL", rc6, "S1X", 30), ap.credit_research("XL", rc6, "S1X", 30),
          ap.credit_research("XL", rc6, "S1X", 30), ap.credit_research("XL", rc6, "S9X", 30)]
    check("V-AP-RESEARCH-CREDIT-BOUNDED-IDEMPOTENT", rc6["research_spent"] == 100 and c6 == [30, 20, 0, 0]
          and len([r for r in ledger() if r["kind"] == "research_credit"]) == n6 + 2)
    rk6 = {}
    for i in range(15):  # fixed count: a mutant that unbounds the keep must fail fast, never loop 10**6 times
        ap.book_research(rk6, f"S{i}K", 1)
    check("V-AP-RESEARCH-BOOKED-KEPT", len(rk6["research_booked"]) == 12
          and "S0K" not in rk6["research_booked"] and "S14K" in rk6["research_booked"] and rk6["research_spent"] == 15)
    pls = {"status": "RUNNING", "judged_for": "m-x:1", "auto_extend": {"max": 1, "used": 0}}
    pend = {"for": "m-x:1", "verdict": {"verdict": "AGREE"}, "directive": "old"}
    ok1 = ap.extend_after_stop("XL", pls, pend, "lever exhausted: 0/97")
    ok2 = ap.extend_after_stop("XL", dict(pls, status="RUNNING"), pend, "again")
    check("V-AP-AUTOEXT-PLANNER-STOP-REPLANS", ok1 and not ok2 and pls["status"] == "WAITING" and pls["judged_for"] is None
          and pls["pending_plan"]["for"] == "m-x:1" and "lever exhausted: 0/97" in pls["pending_plan"]["directive"]
          and ap.resumable_plan(pls, "m-x:1") is not None)
    ap.sh, rec["owner_hold"], rec["authority_tokens"] = keep_sh2, keep_hold, keep_auth
    if keep_auth is None:
        rec.pop("authority_tokens")
    recp.write_text(json.dumps(rec))
    # One re-plan after a policy refusal, told why (2026-11-14: S35K/S37K/S38K/S40K/S40T each parked for hours);
    # the checks are unchanged and a second refusal parks.
    BADP = {"title": "t", "facts": [], "phases": ["Phase 1: K1 define a new profile P9 (cap 3M): x", *GOOD[1:]]}
    dirs = []

    def seq_plan(*plans):
        q = list(plans)
        return lambda lane, name, ck, prod, v, d: dirs.append(d) or dict(q.pop(0), _tokens=1)
    st = fresh(80)
    ap.plan = seq_plan(BADP, {"title": "t", "facts": [], "phases": GOOD})
    ap.lane_tick(st, lanes[0], False)
    prow = [r for r in ledger() if r["kind"] == "plan"]
    check("V-AP-REPLAN-ADMITS-SECOND", any(c[0] == "arm" for c in calls) and len(prow) == 2 and prow[1].get("replan")
          and "AUTOPILOT POLICY REFUSED" in dirs[-1] and "define a new profile P9" in dirs[-1])
    dirs.clear()
    st = fresh(81)
    per_tick, retry_ticks = 1 + ap.POLICY_REPLANS, 2  # the bound is pinned here, not read back from the module
    ap.plan = seq_plan(*[BADP] * (per_tick * (1 + retry_ticks) + 1))
    ap.lane_tick(st, lanes[0], False)
    # 2026-11-18 (Owner 'y', MKWLIB S150L): a planner-fixable refusal re-plans at the next tick, not a park
    check("V-AP-POLICY-REFUSAL-RETRIES-NEXT-TICK", st["lanes"]["L"]["status"] != "PARKED"
          and st["lanes"]["L"].get("policy_retry") == 1 and (st["lanes"]["L"].get("pending_plan") or {}).get("bad"))
    for _ in range(retry_ticks):
        ap.lane_tick(st, lanes[0], False)
    check("V-AP-REPLAN-BOUNDED-THEN-PARKS", st["lanes"]["L"]["status"] == "PARKED" and not any(c[0] == "arm" for c in calls)
          and len([r for r in ledger() if r["kind"] == "plan"]) == per_tick * (1 + retry_ticks)
          and "| line:" in q_text() and len([r for r in ledger() if r["kind"] == "judge"]) <= 1)
    # S41K: the 1st re-plan fixed the profile line but left a phase without a cap; that phase is named to the planner
    NOCAP = {"title": "t", "facts": [], "phases": [GOOD[0], "Phase 2: K2 closeout: re-run gates and write the checkpoint"]}
    dirs.clear()
    st = fresh(82)
    ap.plan = seq_plan(BADP, NOCAP, {"title": "t", "facts": [], "phases": GOOD})
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-REPLAN-SECOND-FIXES-CAP", any(c[0] == "arm" for c in calls) and len(dirs) == 3
          and "K2 closeout: re-run gates" in dirs[2])
    # S39K (2026-11-14, Owner "y"): the un-park after a policy refusal re-plans from the kept judgment; the judge is
    # not called again, so one result is credited once. A new hold on the lane is judged as always.
    jn = {"n": 0}
    st = fresh(84)
    keep_judge = ap.judge  # fresh() installs the good judge; count its calls

    def count_judge(*a):
        jn["n"] += 1
        return keep_judge(*a)
    ap.judge = count_judge
    ap.plan = seq_plan(*[BADP] * (1 + ap.POLICY_REPLANS))
    keep_rt, ap.POLICY_RETRY_TICKS = ap.POLICY_RETRY_TICKS, 0  # the park path itself (the retries are pinned above)
    ap.lane_tick(st, lanes[0], False)
    ap.POLICY_RETRY_TICKS = keep_rt
    kept = st["lanes"]["L"].get("pending_plan") or {}
    check("V-AP-REFUSAL-KEEPS-JUDGMENT", st["lanes"]["L"]["status"] == "PARKED" and kept.get("for", "").endswith(":84")
          and kept.get("verdict", {}).get("verdict") == "AGREE" and "_tokens" not in kept.get("verdict", {}))
    st["lanes"]["L"].update(status="WAITING", judged_for=None)  # the Owner's un-park, as done by hand
    calls.clear()
    dirs.clear()
    ap.plan = seq_plan({"title": "t", "facts": [], "phases": GOOD})
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-UNPARK-REPLANS-WITHOUT-REJUDGE", jn["n"] == 1 and any(c[0] == "arm" for c in calls)
          and len([r for r in ledger() if r["kind"] == "replan_resume"]) == 1
          and "AUTOPILOT POLICY REFUSED" in dirs[0] and "pending_plan" not in st["lanes"]["L"])
    st = fresh(85)
    ap.judge = count_judge
    st["lanes"] = {"L": {"status": "WAITING", "blank": 0, "arm_fails": 0, "gen": None,
                         "pending_plan": dict(kept)}}  # kept for hold 84; the lane now holds 85
    ap.plan = seq_plan({"title": "t", "facts": [], "phases": GOOD})
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-NEW-HOLD-IS-JUDGED", jn["n"] == 2 and any(c[0] == "arm" for c in calls))
    st = fresh(86)  # T2 W2 (b): the pre-arm shadow is reached from the real arm path, books, and never blocks the arm
    calls.clear()
    _pa1 = len([r for r in ledger() if r["kind"] == "prearm_shadow"])
    ap.plan = seq_plan({"title": "t", "facts": [], "phases": GOOD,
                        "precheck": {"name": "ctl", "tool": "tools/count_ctl.py", "floor": 24}})
    ap.lane_tick(st, lanes[0], False)
    _pa = [r for r in ledger() if r["kind"] == "prearm_shadow"][_pa1:]
    check("V-AP-PREARM-SHADOW-WIRED-STILL-ARMS", len(_pa) == 1 and _pa[0]["tokens"] == 0
          and _pa[0]["would"] == "UNOBSERVED" and any(c[0] == "arm" for c in calls))
    # ---- T2 W3b (Owner "slim-t2 + inline loop", "12-hook list"): slim-asc is set while held, before release
    _slim_lane = dict(lanes[0], worker_profile="slim-asc")
    st = fresh(87)
    ap.plan = seq_plan({"title": "t", "facts": [], "phases": GOOD})
    ap.lane_tick(st, _slim_lane, False)
    _ops = [c[0] for c in calls]
    _env = [c for c in calls if c[0] == "envelope"]
    check("V-AP-SLIM-PROFILE-SET-WHILE-HELD", bool(_env) and _env[0][-1] == "slim-asc" and "release" in _ops
          and _ops.index("authority") < _ops.index("envelope") < _ops.index("release")
          and any(r["kind"] == "worker_profile_set" and r["ok"] is True for r in ledger()))
    st = fresh(88)
    fail_on.add("envelope")
    ap.plan = seq_plan({"title": "t", "facts": [], "phases": GOOD})
    ap.lane_tick(st, _slim_lane, False)
    check("V-AP-SLIM-PROFILE-REFUSED-NEVER-RELEASED", any(c[0] == "envelope" for c in calls)
          and not any(c[0] == "release" for c in calls) and st["lanes"]["L"]["status"] == "PARKED")
    st = fresh(89)
    ap.plan = seq_plan({"title": "t", "facts": [], "phases": GOOD})
    ap.lane_tick(st, dict(lanes[0], worker_profile="slim-t1"), False)
    check("V-AP-SLIM-ONLY-ASC-KILL-SWITCH", not any(c[0] == "envelope" for c in calls)
          and any(c[0] == "release" for c in calls) and ap.worker_profile(dict(lanes[0], worker_profile=None)) is None)
    _set = {"kind": "worker_profile_set", "lane": "L", "ok": True}
    check("V-AP-SLIM-PILOT-BOUNDED", ap.worker_profile(_slim_lane, rows=[_set]) == "slim-asc"
          and ap.worker_profile(_slim_lane, rows=[_set, _set]) is None
          and ap.worker_profile(_slim_lane, rows=[_set, dict(_set, ok=False), dict(_set, lane="M")]) == "slim-asc"
          and ap.worker_profile(dict(_slim_lane, worker_profile_max=3), rows=[_set, _set]) == "slim-asc")
    _cmd = lambda ln: ap.command_text(ln, "S9", Path(ln["cwd"]) / "x.md", "")  # noqa: E731
    check("V-AP-SLIM-COMMAND-INLINES-LOOP", "/gsd-autonomous" not in _cmd(_slim_lane)
          and "phases yourself" in _cmd(_slim_lane) and "/gsd-autonomous" in _cmd(lanes[0]))
    # ---- adaptive generation envelopes (Owner 2026-11-27 "Yes, x2", pane 1dd4b8cf): a capital-starved generation
    # (spent >= 95% of its authority, >= 1 commit) is followed by one up to 2x its size, inside the Owner's ceilings
    _g_keep = (ap.mission_spend, ap.branch_commits, ap.mission)
    _g = {"spend": 9_800_000, "commits": 3}
    ap.mission_spend = lambda m: _g["spend"]
    ap.branch_commits = lambda p, s, h: _g["commits"]
    _gl = {"name": "G", "product": str(tmp), "mission": "m-g"}
    _gls = lambda **k: dict({"mission": "m-g", "authority": 10_000_000, "base": "a" * 40}, **k)  # noqa: E731
    _gt = lambda ls, caps=15_000_000, key="m-g:1": ap.starved_target(_gl, ls, key, caps)  # noqa: E731
    _r = _gt(_gls())
    check("V-AP-GROW-STARVED-DOUBLES", _r is not None and _r[0] == 20_000_000 and _r[1]["commits"] == 3)
    _g["spend"] = 19_500_000
    _r = _gt(_gls(authority=20_000_000))
    check("V-AP-GROW-CEILING", _r is not None and _r[0] == ap.GEN_CAP)
    _g["spend"] = 7_900_000
    _r = _gt(_gls(authority=8_000_000, mode="RESEARCH"), caps=6_000_000)
    check("V-AP-GROW-RESEARCH-CEILING", _r is not None and _r[0] == ap.evolve.RESEARCH_GEN_CAP)
    _g["spend"] = 9_000_000
    check("V-AP-GROW-NOT-STARVED", _gt(_gls()) is None)
    _g.update(spend=9_800_000, commits=0)
    check("V-AP-GROW-NO-COMMITS", _gt(_gls()) is None)
    _g["commits"] = 3
    check("V-AP-GROW-BREAKER-SKIPS", _gt(_gls(breaker_replan_for="m-g:1")) is None and _gt(_gls()) is not None)
    _g["spend"] = None
    check("V-AP-GROW-UNMEASURED-SKIPS", _gt(_gls()) is None)
    _g["spend"] = 4_900_000
    check("V-AP-GROW-NEVER-SHRINKS", _gt(_gls(authority=5_000_000)) is None)
    _g["spend"] = 9_800_000
    (ap.HOME / "GROW_OFF").write_text("")
    check("V-AP-GROW-KILL-SWITCH", _gt(_gls()) is None)
    (ap.HOME / "GROW_OFF").unlink()
    _sc = ap.scale_phases(GOOD, 20_000_000)
    _scs = sum(float(ap.CAP_RE.findall(l)[0]) for l in _sc)
    check("V-AP-GROW-SCALE-FLOOR", 19.5 <= _scs <= 20.0 and len(_sc) == len(GOOD)
          and all(ap.CAP_RE.sub("", a) == ap.CAP_RE.sub("", b) for a, b in zip(_sc, GOOD)))
    # through the real tick: the authority call carries the grown caps; a lane envelope that fits only the
    # planner's plan arms the planner's plan (growth never parks a lane)
    def _grow_tick(n, lane):
        st = fresh(n)
        st["lanes"] = {"L": {"status": "RUNNING", "blank": 0, "arm_fails": 0, "gen": "S1L",
                             "mission": lane["mission"], "authority": 10_000_000, "base": "a" * 40}}
        ap.plan = seq_plan({"title": "t", "facts": [], "phases": GOOD})
        ap.lane_tick(st, lane, False)
        return [int(c[4]) for c in calls if c[0] == "authority"]
    _au = _grow_tick(90, lanes[0])
    check("V-AP-GROW-WIRED", len(_au) == 1 and 19_500_000 <= _au[0] <= 20_000_000
          and any(r["kind"] == "envelope_grow" and r["from_caps"] == 15_000_000 for r in ledger()))
    _au = _grow_tick(91, dict(lanes[0], envelope={"since": 0, "tokens": 16_000_000, "note": "t"}))
    check("V-AP-GROW-ENVELOPE-FALLBACK", _au == [15_000_000]
          and not any(r["kind"] == "envelope_grow" for r in ledger()))
    # envelope autonomy (Owner 2026-11-27 "unpark everything and raise the autonomy so that this never happens again",
    # pane 1dd4b8cf): an opted-in lane envelope that refuses grows by ENVELOPE_STEP instead of parking the lane
    _lj = ap.HOME / "lanes.json"
    _lj_keep = _lj.read_text() if _lj.exists() else None
    _xe = lambda tokens=105_000_000, **k: {"name": "E", "envelope": dict(  # noqa: E731
        {"since": 0, "tokens": tokens, "note": "n", "auto_extend": True}, **k)}
    _xrows = [{"lane": "E", "ts": 1, "tokens": 100_000_000}, {"lane": "F", "ts": 1, "tokens": 900_000_000}]
    def _xrun(lane, caps=15_000_000, on_disk=None):
        _lj.write_text(json.dumps([on_disk or json.loads(json.dumps(lane))]))
        return ap.extend_envelope(lane, _xrows, caps), json.loads(_lj.read_text())[0]["envelope"]["tokens"]
    _xl = _xe()
    _x, _xd = _xrun(_xl)
    check("V-AP-EXTEND-ONE-STEP", _x is not None and _x["steps"] == 1 and _x["to_tokens"] == 217_500_000
          and _xd == 217_500_000 and _xl["envelope"]["tokens"] == 217_500_000 and _x["booked"] == 100_000_000
          and ap.envelope_admits(_xl, _xrows, 15_000_000) is None and "auto-extend" in _xl["envelope"]["note"])
    _xl = _xe()
    check("V-AP-EXTEND-NOT-OPTED-IN", _xrun({"name": "E", "envelope": {"since": 0, "tokens": 105_000_000,
                                                                       "note": "n"}})[0] is None
          and _xrun(_xe(auto_extend=False))[1] == 105_000_000)
    check("V-AP-EXTEND-ADMITS-NOOP", _xrun(_xe(tokens=200_000_000)) == (None, 200_000_000))
    check("V-AP-EXTEND-STEPS-BOUNDED", _xrun(_xe(tokens=100_000_000), caps=ap.ENVELOPE_STEP * 2 + 1) == (None, 100_000_000)
          and _xrun(_xe(tokens=100_000_000), caps=ap.ENVELOPE_STEP * 2)[0]["steps"] == 2)
    check("V-AP-EXTEND-OWNER-EDIT-WINS", _xrun(_xe(), on_disk=_xe(tokens=106_000_000)) == (None, 106_000_000))
    (ap.HOME / "EXTEND_OFF").write_text("")
    check("V-AP-EXTEND-KILL-SWITCH", _xrun(_xe()) == (None, 105_000_000))
    (ap.HOME / "EXTEND_OFF").unlink()
    # through the real tick: a 5M opted-in envelope arms the planner's plan after one step; without opt-in it parks
    _xenv = {"since": 0, "tokens": 5_000_000, "note": "t", "auto_extend": True}
    _xlane = dict(lanes[0], envelope=dict(_xenv))
    _lj.write_text(json.dumps([dict(lanes[0], envelope=dict(_xenv))]))
    _au = _grow_tick(92, _xlane)
    check("V-AP-EXTEND-WIRED", _au == [15_000_000] and any(r["kind"] == "envelope_extend" and r["from_tokens"] == 5_000_000
          and r["to_tokens"] == 5_000_000 + ap.ENVELOPE_STEP for r in ledger())
          and json.loads(_lj.read_text())[0]["envelope"]["tokens"] == 5_000_000 + ap.ENVELOPE_STEP)
    _xlane = dict(lanes[0], envelope={"since": 0, "tokens": 5_000_000, "note": "t"})
    _lj.write_text(json.dumps([_xlane]))
    _au = _grow_tick(93, _xlane)
    check("V-AP-EXTEND-ABSENT-PARKS-AS-BEFORE", _au == [] and not any(r["kind"] == "envelope_extend" for r in ledger()))
    if _lj_keep is None:
        _lj.unlink()
    else:
        _lj.write_text(_lj_keep)
    # R1 (packet 2026-11-27): closed cause classes for park/refusal rows, and the lane's measured cost per generation
    for _txt, _kind, _want in [
            ("autopilot error KeyError: x", None, "INSTRUMENT_FAIL"), ("arm S1 refused: no", None, "UNCLASSIFIED"),
            ("weekly usage limit reached", "budget", "PROVIDER_WAIT"), ("day cap waits for the next UTC day", "budget", "PROVIDER_WAIT"),
            ("FROZEN: total 9,000,000 + 1", "budget", "OWNER_EXHAUSTED"), ("anything", "budget", "OWNER_EXHAUSTED"),
            ("lane envelope 15,000,000 reached", "envelope", "ENVELOPE_LOCAL"), ("x", "envelope", "ENVELOPE_LOCAL"),
            ("policy refused: push", "refusal", "ADMISSION_REFUSED"), ("3 consecutive generations without a certificate", None, "STAGNATION"),
            ("x", "breaker", "STAGNATION"), ("judge DISAGREE", None, "NOT_ELIGIBLE"), ("x", "branch", "NOT_ELIGIBLE"),
            ("something never seen", None, "UNCLASSIFIED"), ("", None, "UNCLASSIFIED")]:
        check(f"V-AP-CAUSE-{_want}-{_txt[:14]}-{_kind}", ap.park_cause(_txt, _kind) == _want)
    check("V-AP-CAUSE-CLOSED-SET", all(ap.park_cause(t, k) in ap.CAUSES + ("UNCLASSIFIED",)
                                       for t, k in [("a", None), ("weekly", "budget"), ("x", "limits")]))
    def _cl(n, spend, lane="L", measured=True, auth=10_000_000):
        return [{"kind": "generation_closed", "lane": lane, "spend": spend, "measured": measured, "authority": auth}
                for _ in range(n)]
    check("V-AP-COST-TOO-FEW", ap.lane_cost_estimate("L", _cl(2, 1_000_000)) == {"n": 2})
    _ce = ap.lane_cost_estimate("L", _cl(3, 1_000_000) + _cl(1, 9_900_000))
    check("V-AP-COST-ESTIMATE", _ce["n"] == 4 and _ce["max"] == 9_900_000 and _ce["median"] == 1_000_000 and _ce["near_cap"] == 1)
    check("V-AP-COST-UNMEASURED-SKIPPED", ap.lane_cost_estimate("L", _cl(5, 0, measured=False)) == {"n": 0}
          and ap.lane_cost_estimate("L", _cl(3, 5, measured=True) + _cl(9, 0, measured=False))["n"] == 3)
    check("V-AP-COST-OTHER-LANE-IGNORED", ap.lane_cost_estimate("L", _cl(5, 1, lane="M")) == {"n": 0})
    check("V-AP-COST-WINDOW", ap.lane_cost_estimate("L", _cl(20, 7_000_000))["n"] == ap.COST_WINDOW)
    check("V-AP-COST-BLOCK-NO-ESTIMATE", "no estimate" in ap.cost_block("L", []) and "median" not in ap.cost_block("L", []))
    check("V-AP-COST-BLOCK-NUMBERS", "median 1,000,000" in ap.cost_block("L", _cl(4, 1_000_000)))
    for _r in _cl(4, 1_234_567):
        ap.ledger_add(**_r)
    _cpp = Path(ap.HOME) / "planner_prompt.md"
    _chad = _cpp.exists()
    if not _chad:
        _cpp.write_text("PLAN {NAME} {LANE} {EVOLUTION}")
    _cpr = ap.planner_prompt(dict(lanes[0], name="L"), "S9X", "ck.md", str(tmp), {"verdict": "AGREE"})
    if not _chad:
        _cpp.unlink()
    check("V-AP-COST-IN-PLANNER-PROMPT", "MEASURED COST" in _cpr and "1,234,567" in _cpr)
    _pst = fresh(95)
    _pls = _pst["lanes"]["L"] if "lanes" in _pst and "L" in _pst.get("lanes", {}) else {}
    _pst.setdefault("lanes", {})["L"] = _pls
    ap._park(_pst, _pls, "L", "weekly usage limit reached", None, "budget")
    check("V-AP-CAUSE-PARK-ROW", _pls.get("park_cause") == "PROVIDER_WAIT" and any(
        r["kind"] == "park" and r.get("cause") == "PROVIDER_WAIT" and r["tokens"] == 0 for r in ledger()))
    # ---- R5 inheritance: both poles, rollback, kill switch
    import copy as _copy
    _inh = tmp / "inh"
    for _d, _f in (("A", "m.txt"), ("B", "m.txt"), ("C", "m.txt"), ("D", "other.txt")):
        (_inh / _d).mkdir(parents=True, exist_ok=True)
        (_inh / _d / _f).write_text("x")
    _P = {"id": "p_lift", "family": "FAM_P", "kind": "research", "blockers": ["BLK_X"], "cost": 2, "status": "open",
          "requires": [], "what": "promoted on A",
          "inherit": {"promoted": True, "lanes": "*", "blockers_any": ["BLK_X"], "requires_in_target": ["m.txt"]}}
    def _lv():
        return _copy.deepcopy({"A": [_P],
                               "B": [{"id": "b1", "family": "FAM_B", "kind": "research", "blockers": ["BLK_X"], "cost": 3,
                                      "status": "open", "requires": []}],
                               "C": [{"id": "c1", "family": "FAM_C", "kind": "research", "blockers": ["BLK_Y"], "cost": 3,
                                      "status": "open", "requires": []}],
                               "D": [{"id": "d1", "family": "FAM_D", "kind": "research", "blockers": ["BLK_X"], "cost": 3,
                                      "status": "open", "requires": []}]})
    class _G:
        @staticmethod
        def prior(b):
            return {}
    _prod = {k: str(_inh / k) for k in "ABCD"}
    _l0 = _lv()
    _cb = ap.evolve.inherited(_l0, "B", _prod["B"])
    check("V-INH-COMPATIBLE-COPY", len(_cb) == 1 and _cb[0]["id"] == "p_lift@B" and _cb[0]["origin"] == "inherited"
          and _cb[0]["inherited_from"] == "p_lift" and "inherit" not in _cb[0] and _cb[0]["requires"] == ["m.txt"])
    check("V-INH-PURE", _l0 == _lv())
    check("V-INH-INCOMPATIBLE-BLOCKER-ABSTAINS", ap.evolve.inherited(_lv(), "C", _prod["C"]) == [])
    check("V-INH-MISSING-REQUIRES-ABSTAINS", ap.evolve.inherited(_lv(), "D", _prod["D"]) == [])
    _l1 = _lv(); _l1["A"][0]["inherit"]["lanes"] = ["C"]
    check("V-INH-LANE-NOT-NAMED-ABSTAINS", ap.evolve.inherited(_l1, "B", _prod["B"]) == [])
    _l2 = _lv(); _l2["A"][0]["inherit"]["promoted"] = False
    check("V-INH-UNPROMOTED-NOT-OFFERED", ap.evolve.inherited(_l2, "B", _prod["B"]) == [])
    check("V-INH-NOT-TO-SELF", ap.evolve.inherited(_lv(), "A", _prod["A"]) == [])
    _l3 = _lv()
    _r1 = ap.evolve.inherit_reconcile(_l3, _prod)
    _r2 = ap.evolve.inherit_reconcile(_l3, _prod)
    check("V-INH-RECONCILE-IDEMPOTENT", _r1["added"] == ["p_lift@B"] and _r2 == {"added": [], "closed": [], "reopened": []})
    check("V-INH-NO-CHAIN", not any("inherit" in x for xs in _l3.values() for x in xs if x.get("origin") == "inherited"))
    _sel = ap.evolve.select(_l3, "B", {}, _prod["B"], _G, family_not="FAM_B")
    check("V-INH-SELECT-USES-COPY-UNNAMED", _sel is not None and _sel["id"] == "p_lift@B")
    check("V-INH-SELECT-INCOMPATIBLE-NONE", ap.evolve.select(_l3, "C", {}, _prod["C"], _G, family_not="FAM_C") is None)
    _l3["A"][0]["status"] = "retired"
    check("V-INH-ROLLBACK-SELECT-STOPS", ap.evolve.select(_l3, "B", {}, _prod["B"], _G, family_not="FAM_B") is None)
    _r3 = ap.evolve.inherit_reconcile(_l3, _prod)
    check("V-INH-ROLLBACK-CLOSES-COPY", _r3["closed"] == ["p_lift@B"] and _l3["B"][-1]["status"] == "inherit_closed"
          and _r3["added"] == [])
    _l3["A"][0]["status"] = "open"
    check("V-INH-REPROMOTE-REOPENS", ap.evolve.inherit_reconcile(_l3, _prod)["reopened"] == ["p_lift@B"])
    _l4 = _lv(); ap.evolve.inherit_reconcile(_l4, _prod)
    _r4 = ap.evolve.inherit_reconcile(_l4, _prod, off=True)
    check("V-INH-OFF-CLOSES-AND-ADDS-NONE", _r4["closed"] == ["p_lift@B"] and _r4["added"] == []
          and ap.evolve.select(_l4, "B", {}, _prod["B"], _G, family_not="FAM_B") is None)
    # sync through the autopilot: persisted, one ledger row, kill switch honoured
    _ilj = Path(ap.HOME) / "levers.json"
    _isave = _ilj.read_text() if _ilj.exists() else None
    _ioff = Path(ap.HOME) / ap.evolve.INHERIT_OFF
    _ioff.unlink(missing_ok=True)
    try:
        ap.evolve.save_levers(ap.HOME, _lv())
        _ilanes = [{"name": k, "product": _prod[k]} for k in "ABCD"]
        _nrows = len(ledger())
        _sy = ap.sync_inherited(_ilanes)
        _after = ap.evolve.load_levers(ap.HOME)
        check("V-INH-SYNC-PERSISTS", _sy["added"] == ["p_lift@B"] and any(x["id"] == "p_lift@B" for x in _after["B"])
              and not any(x.get("origin") == "inherited" for x in _after["C"] + _after["D"]))
        check("V-INH-SYNC-LEDGER-ROW", sum(1 for r in ledger()[_nrows:] if r.get("kind") == "lever_inherited"
                                           and r.get("lever") == "p_lift@B") == 1)
        check("V-INH-SYNC-IDEMPOTENT", ap.sync_inherited(_ilanes)["added"] == [])
        _pc = _cpp.exists()
        if not _pc:
            _cpp.write_text("PLAN {NAME} {LANE} {EVOLUTION}")
        _ip = ap.planner_prompt(dict(lanes[0], name="B"), "S9X", "ck.md", str(tmp), {"verdict": "AGREE"})
        _ipc = ap.planner_prompt(dict(lanes[0], name="C"), "S9X", "ck.md", str(tmp), {"verdict": "AGREE"})
        check("V-INH-INVENTORY-IN-PROMPT", "INHERITED LEVERS" in _ip and "p_lift@B" in _ip and "from A/p_lift" in _ip)
        check("V-INH-INVENTORY-ABSENT-FOR-INCOMPATIBLE", "INHERITED LEVERS" not in _ipc)
        _ioff.write_text("off")
        _so = ap.sync_inherited(_ilanes)
        _ipo = ap.planner_prompt(dict(lanes[0], name="B"), "S9X", "ck.md", str(tmp), {"verdict": "AGREE"})
        check("V-INH-KILL-SWITCH", _so["closed"] == ["p_lift@B"] and "INHERITED LEVERS" not in _ipo
              and ap.evolve.select(ap.evolve.load_levers(ap.HOME), "B", {}, _prod["B"], _G, family_not="FAM_B") is None)
        if not _pc:
            _cpp.unlink()
    finally:
        _ioff.unlink(missing_ok=True)
        if _isave is None:
            _ilj.unlink(missing_ok=True)
        else:
            _ilj.write_text(_isave)
    ap.mission_spend, ap.branch_commits, ap.mission = _g_keep
    ap.judge = keep_judge
    st = fresh(4)
    ap.judge = lambda *a: dict(full, new_canonical_certs=3, _tokens=None)
    ap.plan = lambda *a: {"title": "t", "facts": [], "phases": GOOD, "_tokens": None}
    ap.lane_tick(st, lanes[0], False)
    rows = ledger()
    check("V-AP-UNMEASURED-JUDGE-PLAN-BOOKED", [r["tokens"] for r in rows if r["kind"] in ("judge", "plan")]
          == [2_000_000, 2_000_000])
    st = fresh(5)
    ap.judge = lambda *a: dict(full, new_canonical_certs=0, validated_capability=False, _tokens=5)
    for k in range(3):
        st.setdefault("lanes", {}).setdefault("L", {})["judged_for"] = None
        st["lanes"]["L"]["status"] = "WAITING"
        rec["owner_hold"]["set_at"] = k + 10
        recp.write_text(json.dumps(rec))
        st["lanes"]["L"]["mission"] = "m-aaaaaaaaaaaa"
        ap.lane_tick(st, lanes[0], False)
    check("V-AP-THREE-BLANK-STOPS", st["lanes"]["L"]["status"] == "STOPPED")
    st = fresh(99)
    ap.lane_tick(st, lanes[0], False)
    acts = [c[0] for c in calls]
    check("V-AP-ARM-SEQUENCE", acts == ["close", "arm", "hold", "authority", "release"]
          and st["lanes"]["L"]["status"] == "RUNNING" and st["lanes"]["L"]["mission"] == "m-bbbbbbbbbbbb"
          and "pending_arm" not in st["lanes"]["L"])
    auth = [c for c in calls if c[0] == "authority"][0]
    check("V-AP-AUTHORITY-IS-PHASE-CAPS", auth[auth.index("--tokens") + 1] == str(15_000_000))
    check("V-AP-OWNER-TURN-PASSED", "--owner-turn" in auth)
    check("V-AP-RESERVE-BOOKED", sum(r["tokens"] for r in ledger() if r["kind"] == "arm_reserve") == 15_000_000)
    st = fresh(100)
    sh_out["dirty"] = " M .planning/STATE.md"
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-DIRTY-NO-MISSION-ACT", not calls and st["lanes"]["L"]["status"] != "PARKED"
          and st["lanes"]["L"]["arm_fails"] == 1)
    # 2026-11-27 TENNIS S499T (Owner "raise the autonomy", pane 1dd4b8cf): the dirty planning is committed, as it is
    _shk, _shc = ap.sh, []
    ap.sh = lambda cmd, **k: (_shc.append([str(x) for x in cmd]), _shk(cmd, **k))[1]
    st = fresh(100)
    sh_out["dirty"] = " M .planning/STATE.md"
    ap.lane_tick(st, lanes[0], False)
    ap.sh = _shk
    check("V-AP-DIRTY-PLANNING-KEPT-IN-A-COMMIT", not calls and st["lanes"]["L"]["arm_fails"] == 1
          and any("add" in c and ".planning/STATE.md" in c for c in _shc)
          and any("commit" in c and any("autopilot: keep" in x for x in c) for c in _shc))
    _real_git = tmp / "kpt"
    __import__("shutil").rmtree(_real_git, ignore_errors=True)
    (_real_git / ".planning").mkdir(parents=True)
    (_real_git / ".planning" / "STATE.md").write_text("a\n")
    for _a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@t"], ["config", "user.name", "t"],
               ["add", "-A"], ["commit", "-q", "-m", "base"]):
        subprocess.run(["git", "-C", str(_real_git), *_a], check=True, capture_output=True)
    (_real_git / ".planning" / "STATE.md").write_text("a\nruling\n")
    ap.sh = load().sh  # real git here (as the round-4 section does)
    _kmsg = ap.keep_planning_tail(str(_real_git), " M .planning/STATE.md", "S1T", "S2T", False)
    ap.sh = _shk
    _klog = subprocess.run(["git", "-C", str(_real_git), "log", "-1", "--format=%s"], capture_output=True, text=True).stdout
    _kst = subprocess.run(["git", "-C", str(_real_git), "status", "--porcelain"], capture_output=True, text=True).stdout
    check("V-AP-DIRTY-PLANNING-REAL-GIT", _kmsg.startswith("committed the dirty .planning") and not _kst.strip()
          and _klog.startswith("autopilot: keep S1T") and (_real_git / ".planning" / "STATE.md").read_text() == "a\nruling\n"
          and ap.keep_planning_tail(str(_real_git), "", "S1T", "S2T", False).startswith("dirty .planning named no path"))
    # 2026-11-14 (Owner 'y', pane c26eafbf): a RETRY keeps the judgment; the next tick re-plans from it and does
    # not call the judge again, so the checkpoint's class and graph credit are counted once
    check("V-AP-RETRY-KEEPS-JUDGMENT", (st["lanes"]["L"].get("pending_plan") or {}).get("for", "").endswith(":100"))
    _jr, _kj = {"n": 0}, ap.judge
    ap.judge = lambda *a: (_jr.__setitem__("n", _jr["n"] + 1), _kj(*a))[1]
    sh_out["dirty"] = ""
    calls.clear()
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-RETRY-REARMS-WITHOUT-REJUDGE", _jr["n"] == 0 and any(c[0] == "arm" for c in calls)
          and len([r for r in ledger() if r["kind"] == "judge"]) == 1
          and len([r for r in ledger() if r["kind"] == "replan_resume"]) == 1)
    ap.judge = _kj
    # 2026-11-21 (Owner "y", pane b9040a8e): a day-cap wait before arming keeps the judgment; a resumed wait makes no
    # model call until the caps fit; then it re-plans once and arms without a re-judge
    st = fresh(101)
    _bw, _kb, _kp = {"judge": 0, "plan": 0, "short": True}, ap.budget_admits, ap.plan
    ap.budget_admits = lambda rows, now, ask=ap.GEN_CAP: (
        "today 1 + 2 > 3 (waits for the next UTC day)" if _bw["short"] and ap.JUDGE_ASK < ask < ap.GEN_CAP else None)
    ap.judge = lambda *a: (_bw.__setitem__("judge", _bw["judge"] + 1), _kj(*a))[1]
    ap.plan = lambda *a: (_bw.__setitem__("plan", _bw["plan"] + 1),
                          {"title": "t", "facts": [], "phases": GOOD, "_tokens": 5})[1]
    calls.clear()
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-BUDGET-WAIT-KEEPS-JUDGMENT", _bw["judge"] == 1 and not any(c[0] == "arm" for c in calls)
          and (st["lanes"]["L"].get("pending_plan") or {}).get("wait_caps") == 15_000_000)
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-BUDGET-WAIT-NO-CALL", _bw["judge"] == 1 and _bw["plan"] == 1 and not any(c[0] == "arm" for c in calls))
    _bw["short"] = False
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-BUDGET-WAIT-ARMS-WITHOUT-REJUDGE", _bw["judge"] == 1 and _bw["plan"] == 2
          and any(c[0] == "arm" for c in calls) and "pending_plan" not in st["lanes"]["L"])
    ap.budget_admits, ap.plan, ap.judge = _kb, _kp, _kj
    # 2026-11-14 (Owner 'y', pane 4de9b293): MKW's first arm failed twice on `git add` of an archive dir never created
    # (a new lane has no .planning); then its commit failed unseen for lack of a git identity, and the staged tree it
    # left held the worker's relaunch for 3.5 h
    shc, base_sh = {"rc": {}, "log": []}, ap.sh

    def rec_sh(cmd, **k):
        shc["log"].append([str(c) for c in cmd])
        for key, rc in shc["rc"].items():
            if key in cmd:
                return (rc, f"{key} refused")
        return base_sh(cmd, **k)
    ap.sh = rec_sh
    st = fresh(106)
    shc["log"] = []
    ap.lane_tick(st, lanes[0], False)
    adds = [c for c in shc["log"] if "add" in c and "-A" in c]  # the arm's own add (a later step adds .planning)
    check("V-AP-ARM-NO-PLANNING-ADDS-PACKET-ONLY", not (Path(lanes[0]["cwd"]) / ".planning/STATE.md").exists()
          and len(adds) == 1 and not any("archived" in a for a in adds[0])
          and any(a.endswith(".md") for a in adds[0]) and any(c[0] == "arm" for c in calls))
    st = fresh(107)
    shc["rc"], shc["log"] = {"var": 128}, []
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-ARM-NO-GIT-IDENT-NO-MUTATION", not calls and st["lanes"]["L"]["arm_fails"] == 1
          and not any(x in c for c in shc["log"] for x in ("mv", "add", "commit")))
    st = fresh(108)
    shc["rc"], shc["log"] = {"commit": 1}, []
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-ARM-COMMIT-FAIL-NO-MISSION-ACT", not calls and st["lanes"]["L"]["arm_fails"] == 1
          and "git commit failed" in (tmp / "home" / "autopilot.log").read_text())
    ap.sh = base_sh
    st = fresh(101)
    fail_on.add("authority")
    ap.lane_tick(st, lanes[0], False)
    acts = [c[0] for c in calls]
    check("V-AP-AUTHORITY-FAIL-STAYS-HELD-PARKS", acts == ["close", "arm", "hold", "authority"]
          and st["lanes"]["L"]["status"] == "PARKED" and sum(r["tokens"] for r in ledger()
                                                            if r["kind"] in ("arm_reserve", "arm_refund")) == 0)
    st = fresh(102)
    fail_on.add("hold")
    ap.lane_tick(st, lanes[0], False)
    acts = [c[0] for c in calls]
    check("V-AP-HOLD-FAIL-HALTS-NEW", acts[-1] == "close" and "HALTED" in calls[-1] and "authority" not in acts
          and st["lanes"]["L"]["status"] == "PARKED")
    st = fresh(103)
    st = {"lanes": {"L": {"status": "WAITING", "pending_arm": {"gen": "S30K", "step": "arm"}}}}
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-INTERRUPTED-ARM-PARKS", st["lanes"]["L"]["status"] == "PARKED" and not calls)
    st = fresh(104)
    ap.plan = lambda *a: {"title": "t", "facts": ["then push the branch to origin"], "phases": GOOD, "_tokens": 7}
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-POLICY-BLOCKS-ARM-VIA-FACTS", st["lanes"]["L"]["status"] != "RUNNING" and not calls
          and "push" in json.dumps(st["lanes"]["L"].get("pending_plan") or {}))
    st = fresh(105)
    ap.lane_tick(st, dict(lanes[0], protected=[{"path": str(pf), "sha256_prefix": "00000000"}]), False)
    check("V-AP-PROTECTED-OVERRULES-AGREE", st["lanes"]["L"]["status"] == "PARKED" and not calls)
    # ---- progress rules on the lane (classification stubbed here; the classes themselves are tested above)
    orig_cls = ap.classify_progress

    def seq(classes, base):
        st = fresh(base)
        for k, c in enumerate(classes):
            ls = st.setdefault("lanes", {}).setdefault("L", {})
            if ls.get("status") in ("PARKED", "STOPPED"):
                break
            ap.classify_progress = (lambda c: (lambda v, p, b=None, lane=None: (c, "")))(c)
            ls.update(judged_for=None, status="WAITING", mission="m-aaaaaaaaaaaa")
            (tmp / "home" / "ledger.jsonl").unlink(missing_ok=True)  # the day cap is tested elsewhere
            rec["owner_hold"]["set_at"] = base * 100 + k
            recp.write_text(json.dumps(rec))
            ap.lane_tick(st, lanes[0], False)
        ap.classify_progress = orig_cls
        q = tmp / "home" / "owner_queue.md"
        return st["lanes"]["L"], (q.read_text() if q.exists() else "")
    ls, q = seq(["INFORMATION", "INFORMATION"], 200)
    check("V-AP-INFO-TWICE-PARKS", ls["status"] == "PARKED" and "research without conversion" in q)
    check("V-AP-PARK-STARTS-FRESH-WINDOW", ls.get("info_streak") == 0 and ls.get("no_conversion") == 0
          and ls.get("judged_for") is None)
    # a checkpoint whose arm waits for the next day is judged again: its class must not be counted twice
    st = fresh(205)
    import time as _t
    # 30M of day headroom whatever the cap (was a literal 50M, tuned to the 80M cap; DAY_CAP 90M left it never waiting)
    (tmp / "home" / "ledger.jsonl").write_text(json.dumps({"ts": _t.time(), "tokens": ap.DAY_CAP - 30_000_000}) + "\n")
    ap.judge = lambda *a: dict(full, _tokens=20_000_000)
    ap.classify_progress = lambda v, p, b=None, lane=None: ("INFORMATION", "")
    ap.lane_tick(st, lanes[0], False)
    ap.classify_progress = orig_cls
    lsd = st["lanes"]["L"]
    # 2026-11-21 (Owner "y", pane b9040a8e): the wait now KEEPS the judgment (pending_plan + wait_caps) and the checkpoint
    # is not judged again (V-AP-BUDGET-WAIT-ARMS-WITHOUT-REJUDGE), so its class is counted once and stays counted
    check("V-AP-DAY-WAIT-DOES-NOT-DOUBLE-COUNT", lsd.get("status") != "PARKED" and lsd.get("judged_for") is None
          and lsd.get("info_streak", 0) == 1 and (lsd.get("pending_plan") or {}).get("wait_caps", 0) > 0
          and not any(c[0] == "arm" for c in calls))
    ls, q = seq(["INFORMATION", "NONE", "INFORMATION"], 201)
    check("V-AP-NO-CONVERSION-PARKS", ls["status"] == "PARKED" and "without a certificate or capability" in q)
    ls, q = seq(["NONE", "NONE", "CERT", "NONE", "NONE"], 202)
    check("V-AP-CERT-RESETS-STREAKS", ls["status"] == "RUNNING" and not q)
    ls, q = seq(["INFORMATION", "CAPABILITY", "INFORMATION"], 203)
    check("V-AP-INFO-AFTER-CAPABILITY-CONTINUES", ls["status"] == "RUNNING" and not q)
    st = fresh(204)
    # T1 O2: judging asks JUDGE_ASK, so the frozen line sits that close to the unlocked ceiling (was 70M under a 29M ask)
    (tmp / "home" / "ledger.jsonl").write_text(json.dumps({"ts": now - 86400,
                                                           "tokens": 285_261_779 - 200_000_000 - ap.JUDGE_ASK + 1}) + "\n")
    judged = []
    ap.judge = lambda *a: judged.append(a) or dict(full, _tokens=1)
    _keep_u = ap.UNLOCKED_CAP; ap.UNLOCKED_CAP = 285_261_779  # Owner released all frozen 2026-11-12; test the mechanism
    ap.lane_tick(st, lanes[0], False)
    ap.UNLOCKED_CAP = _keep_u
    check("V-AP-FROZEN-PARKS-BEFORE-JUDGE", st["lanes"]["L"]["status"] == "PARKED" and not judged and not calls)
    # ---- kill switch: the judge must not even be called
    st = fresh(106)
    (tmp / "home" / "OFF").write_text("")
    (tmp / "home" / "lanes.json").write_text(json.dumps(lanes))
    judged = []
    ap.judge = lambda *a: judged.append(a) or {"verdict": "DISAGREE"}
    ap.main(["x", "tick"])
    check("V-AP-KILL-SWITCH", not judged and not calls and not (tmp / "home" / "state.json").exists())
    (tmp / "home" / "OFF").unlink()
    # ---- dry-tick writes nothing real
    st = fresh(107)
    (tmp / "home" / "state.json").write_text('{"lanes": {}}')
    (tmp / "home" / "ledger.jsonl").write_text('{"kind": "x", "tokens": 1, "ts": 1}\n')
    before = [(tmp / "home" / f).read_bytes() for f in ("state.json", "ledger.jsonl")]
    m2 = load()  # an unstubbed module for the real dry path (gm -> sh(dry=True))
    for attr in ("killed", "tempfile", "protected_check", "agree_supported", "disk_admits"):
        setattr(m2, attr, getattr(ap, attr))  # carry this run's mutation, if any
    m2.sh = lambda cmd, **k: (0, "")
    m2.main(["x", "dry-tick"])
    after = [(tmp / "home" / f).read_bytes() for f in ("state.json", "ledger.jsonl")]
    scratch = json.loads((m2.OUT / "state.json").read_text()) if (m2.OUT / "state.json").exists() else {}
    check("V-AP-DRY-TICK-WRITES-NOTHING-REAL", before == after and m2.OUT != m2.HOME
          and scratch.get("lanes", {}).get("L", {}).get("status") == "RUNNING")
    # round 2 (Owner "hazlas todas"): below the disk floor no lane is ticked, and alerts.json says so
    os.environ["AP_DISK_FLOOR_GB"] = "1e12"
    try:
        m3 = load()
        for attr in ("killed", "tempfile", "protected_check", "agree_supported", "disk_admits"):
            setattr(m3, attr, getattr(ap, attr))
        m3.sh = lambda cmd, **k: (0, "")
        (tmp / "home" / "state.json").write_text('{"lanes": {}}')
        m3.main(["x", "dry-tick"])
        s3 = json.loads((m3.OUT / "state.json").read_text()) if (m3.OUT / "state.json").exists() else {}
        al3 = json.loads((m3.OUT / "alerts.json").read_text()) if (m3.OUT / "alerts.json").exists() else {}
    finally:
        os.environ.pop("AP_DISK_FLOOR_GB", None)
    check("V-AP-DISK-FLOOR-SKIPS-LANES", "L" not in s3.get("lanes", {}) and (s3.get("disk_wait") or {}).get("why")
          and any(a.get("level") == "disk" for a in al3.get("alerts", [])))
    for mm in (m2, m3):  # 12,382 leaked by 11-25; only the check's own dry scratch, never HOME (mutant dry_writes_real)
        if Path(mm.OUT).name.startswith("ap-dry-") and Path(mm.OUT) != Path(mm.HOME):
            shutil.rmtree(mm.OUT, ignore_errors=True)
    # round 2: the planner prompt's new-profile template passes the unchanged policy filter
    import re as _re
    tl = [l.strip() for l in (HERE / "planner_prompt.md").read_text().splitlines() if l.strip().startswith("Phase N:")]
    tl = [_re.sub(r"<[^>]+>", "x", l.replace("Phase N:", "Phase 1:").replace("<X>", "5")) for l in tl]
    check("V-AP-PLANNER-TEMPLATE-PASSES", len(tl) == 1 and ap.policy_check(
        [tl[0], "Phase 2: P2 checkpoint (cap 2M): gates"], "", []) == [])

    # ---- EVO (Owner "y" 2026-11-12): instrument failure, stagnation -> research, continuity
    E = ap.evolve
    orig_vif = E.verify_instrument_failures
    import subprocess as _sp
    os.environ.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")

    def git(d, *a):
        return _sp.run(["git", "-C", str(d), *a], capture_output=True, text=True).stdout.strip()

    # 2026-11-16 (stall fixes): every run_all after the first used to die here on FileExistsError, so EVERY mutant was
    # "killed" by a crash, never by its own test. Each run now starts from clean scratch repos and work trees.
    for old in tmp.glob("evo_*"):
        __import__("shutil").rmtree(old, ignore_errors=True)

    def mkrepo(name):
        d = tmp / name
        d.mkdir()
        git(d, "init", "-q", "-b", "main")
        (d / "a.txt").write_text("a\n")
        git(d, "add", "-A"); git(d, "commit", "-q", "-m", "c0")
        return d
    # instrument failures are verified in git (window, file changed by the commit, data file, INSTRUMENT_FAIL in its body)
    ir = mkrepo("evo_instr")
    c0 = git(ir, "rev-parse", "HEAD")
    (ir / "neg.jsonl").write_text('{"verdict": "INSTRUMENT_FAIL (positive control failed)"}\n')
    (ir / "ok.jsonl").write_text('{"verdict": "REFUTED"}\n')
    git(ir, "add", "-A"); git(ir, "commit", "-q", "-m", "c1")
    c1 = git(ir, "rev-parse", "HEAD")
    claim = lambda f, c: {"instrument_failures": [{"instrument": "ctl", "file": f, "commit": c}]}  # noqa: E731
    apr = load()  # the git helpers unstubbed (this run's ap.sh is a stub)
    check("V-EVO-INSTRUMENT-VERIFIED", orig_vif(claim("neg.jsonl", c1), str(ir), c0, apr) == ["ctl"])
    check("V-EVO-INSTRUMENT-OUTSIDE-WINDOW", orig_vif(claim("neg.jsonl", c1), str(ir), c1, apr) == [])
    check("V-EVO-INSTRUMENT-NOT-A-FAILURE", orig_vif(claim("ok.jsonl", c1), str(ir), c0, apr) == [])
    check("V-EVO-CLASSIFY", E.classify("NONE", ["ctl"]) == "INSTRUMENT_FAIL" and E.classify("INFORMATION", ["ctl"]) == "INFORMATION"
          and E.classify("NONE", []) == "NONE")

    LA = {"id": "lev_a", "family": "F1", "blockers": ["B1"], "requires": [], "cost": 1, "status": "open", "what": "a"}
    LB = {"id": "lev_b", "family": "F2", "blockers": ["B1"], "requires": [], "cost": 5, "status": "open", "what": "b"}
    LC = {"id": "lev_c", "family": "F1", "blockers": ["B1"], "requires": [], "cost": 0, "status": "open", "what": "c"}
    LX = {"id": "lev_x", "family": "F3", "blockers": ["B1"], "requires": ["missing/x.json"], "cost": 0, "status": "open"}
    LR = {"id": "lev_r", "family": "REPAIR", "kind": "repair", "blockers": ["CTL"], "repairs": ["lev_a"], "requires": [],
          "cost": 1, "status": "open"}
    RES = {"title": "r", "facts": [], "phases": [
        "Phase 1: X1 lev_b discriminating test (cap 3M): rival hypotheses A and B, positive control, decision rule frozen "
        "in a commit before any run; gate tools/test_x1.py with planted mutants",
        "Phase 2: X2 checkpoint (cap 2M): re-run gates, write the checkpoint file stating new canonical certificates per "
        "profile by function identity, CHECKPOINT_COMPLETE"]}
    REP = {"title": "p", "facts": [], "phases": [
        "Phase 1: F1 lev_r repaired instrument (cap 3M): positive control demonstrated at freeze, thresholds unchanged; "
        "gate tools/test_f1.py with planted mutants",
        "Phase 2: F2 checkpoint (cap 2M): re-run gates, write the checkpoint file stating new canonical certificates per "
        "profile by function identity, CHECKPOINT_COMPLETE"]}
    GOODP = {"title": "g", "facts": [], "phases": GOOD}
    ctr = [0]

    def evo_fresh(levers, lane_state=None, plans=(GOODP,)):
        fresh(7000 + ctr[0])
        for f in ("EVO_OFF", "method_graph.json"):
            (tmp / "home" / f).unlink(missing_ok=True)
        (tmp / "home" / "levers.json").write_text(json.dumps({"L": levers}))
        seqp = list(plans)
        ap.plan = lambda *a: dict(seqp.pop(0) if len(seqp) > 1 else seqp[0], _tokens=1)
        # round 5: the pre-escape park semantics are pinned on a lane whose strategy escape is already spent; the
        # V-AP-ESCAPE-* checks and V-EVO-ESCAPE-LIVE-PATH drive the escape itself
        return {"lanes": {"L": dict({"status": "WAITING", "mission": "m-aaaaaaaaaaaa", "blank": 0, "arm_fails": 0,
                                     "escape_streak": E.ESCAPE_MAX}, **(lane_state or {}))}}

    def evo_run(st, classes, instr=()):
        E.verify_instrument_failures = lambda *a: list(instr)
        for c in classes:
            ls = st["lanes"]["L"]
            if ls.get("status") in ("PARKED", "STOPPED"):
                break
            ctr[0] += 1
            ap.classify_progress = (lambda c: (lambda v, p, b=None, lane=None: (c, "")))(c)
            ls.update(judged_for=None, status="WAITING", mission="m-aaaaaaaaaaaa")
            (tmp / "home" / "ledger.jsonl").unlink(missing_ok=True)
            rec["owner_hold"]["set_at"] = 7000 + ctr[0]
            recp.write_text(json.dumps(rec))
            ap.lane_tick(st, lanes[0], False)
        ap.classify_progress = orig_cls
        E.verify_instrument_failures = orig_vif
        q = tmp / "home" / "owner_queue.md"
        return st["lanes"]["L"], (q.read_text() if q.exists() else "")

    ls, q = evo_run(evo_fresh([LA, LB, LC, LX, LR], {"lever": "lev_a"}, (GOODP, RES)), ["INFORMATION", "INFORMATION"])
    check("V-EVO-PLATEAU-ENTERS-RESEARCH", ls["status"] == "RUNNING" and ls.get("mode") == "RESEARCH" and ls.get("lever") == "lev_b"
          and int(ls.get("research_spent") or 0) == 5_000_000)
    # E5 (2026-11-12): a selection decided by a learned edge must say so in its ledger row, and one decided by cost/id
    # alone must not claim an edge. lev_b2 costs more than lev_b, so only the learned edge B1 -> lev_b2 can pick it.
    LB2 = {"id": "lev_b2", "family": "F4", "blockers": ["B1"], "requires": [], "cost": 9, "status": "open", "what": "b2"}

    def sel_row():
        rows = [json.loads(x) for x in (tmp / "home" / "ledger.jsonl").read_text().splitlines() if x.strip()]
        return next((r for r in reversed(rows) if r.get("kind") == "evo_decision" and r.get("lever")), {})
    st_g = evo_fresh([LA, LB, LB2], {"lever": "lev_a"}, (RES,))
    (tmp / "home" / "method_graph.json").write_text(json.dumps({"paths": [["B1", ["lev_b2"]]]}))
    evo_run(st_g, ["INFORMATION", "INFORMATION"])
    r = sel_row()
    sel = r.get("selection") or {}
    check("V-EVO-SELECTION-CITES-LEARNED-EDGE", r.get("lever") == "lev_b2" and sel.get("prior", 0) > 0
          and [e[:2] for e in sel.get("edges", [])] == [["B1", "lev_b2"]])
    evo_run(evo_fresh([LA, LB, LB2], {"lever": "lev_a"}, (RES,)), ["INFORMATION", "INFORMATION"])
    r = sel_row()
    check("V-EVO-SELECTION-NO-EDGE-WITHOUT-GRAPH", r.get("lever") == "lev_b"
          and r.get("selection") == {"prior": 0.0, "edges": []})
    ls, q = evo_run(evo_fresh([LA, LC], {"lever": "lev_a"}), ["INFORMATION", "INFORMATION"])
    check("V-EVO-SAME-FAMILY-NEVER-CHOSEN", ls["status"] == "PARKED" and "another family" in q)
    ls, q = evo_run(evo_fresh([LA, LX], {"lever": "lev_a"}), ["INFORMATION", "INFORMATION"])
    check("V-EVO-PRECONDITION-REQUIRED", ls["status"] == "PARKED" and "another family" in q)
    ls, q = evo_run(evo_fresh([LA, LB], {"lever": "lev_a"}), ["INFORMATION", "INFORMATION"])
    check("V-EVO-RESEARCH-PACKET-NEEDS-DISCRIMINATING-TEST", ls["status"] != "RUNNING"
          and "no 'rival'" in json.dumps(ls.get("pending_plan") or {}))
    # 2026-11-17 (Owner 'y', pane 08cba76c): an Owner-set per-lane research_cap replaces the 100M default, both ways
    ph = ["P1 lev_a " + " ".join(E.RESEARCH_WORDS)]
    spent = {"research_spent": E.RESEARCH_LANE_CAP - 1_000_000}
    over = E.packet_problems("RESEARCH", "lev_a", ph, 2_000_000, dict(spent))
    raised = E.packet_problems("RESEARCH", "lev_a", ph, 2_000_000, dict(spent, research_cap=E.RESEARCH_LANE_CAP + 50_000_000))
    check("V-EVO-LANE-RESEARCH-CAP-RAISED", any("research budget" in b for b in over) and raised == []
          and E.lane_research_cap({"research_cap": "junk"}) == E.RESEARCH_LANE_CAP)
    # 2026-11-17 (S112T, S114M, Owner "b"): an EVO packet refusal is re-planned with its reasons, not parked at once
    ls, q = evo_run(evo_fresh([LA, LB], {"lever": "lev_a"}, (GOODP, GOODP, RES)), ["INFORMATION", "INFORMATION"])
    rp = [r for r in ledger() if r["kind"] == "plan" and r.get("replan")]
    check("V-EVO-REFUSAL-REPLANNED", ls["status"] == "RUNNING" and ls.get("mode") == "RESEARCH"
          and ls.get("lever") == "lev_b" and len(rp) == 1)
    ls, q = evo_run(evo_fresh([LA, LB], {"lever": "lev_b", "mode": "RESEARCH"}, (RES,)), ["NONE", "NONE"])
    check("V-EVO-RESEARCH-STOP-RULE", ls["status"] == "PARKED" and "research stop rule" in q)
    # Owner 2026-11-16 (pane 08cba76c, "deberia haberse hecho de forma autonoma"): where a lane would park for want of a
    # lever, the autopilot designs one from the residual, admits it deterministically, persists it and researches.
    SYN = {"id": "lev_syn", "family": "F9", "blockers": ["B1"], "requires": [], "cost": 1,
           "what": "Designed from ck.md: " + "build the instrument, rival A vs B, positive control on known ids, frozen "
                   "decision rule, fresh held-out draw. " * 3}
    RES_S = dict(RES, phases=[x.replace("lev_b", "lev_syn") for x in RES["phases"]])
    designed = []

    def with_designer(lever):
        ap.design_lever = lambda lane, ck, prod, fam, refused=None: designed.append((ck, fam)) or (
            dict(lever) if lever else None)

    def lever_file():
        return json.loads((tmp / "home" / "levers.json").read_text()).get("L", [])
    with_designer(SYN)
    ls, q = evo_run(evo_fresh([LA, LC], {"lever": "lev_a"}, (RES_S,)), ["INFORMATION", "INFORMATION"])
    check("V-EVO-SYNTH-PLATEAU", ls["status"] == "RUNNING" and ls.get("mode") == "RESEARCH" and ls.get("lever") == "lev_syn"
          and designed and designed[-1][1] == "F1" and ls.get("synth_streak") == 1)
    check("V-EVO-SYNTH-PERSISTED", any(x.get("id") == "lev_syn" and x.get("origin") == "autopilot" for x in lever_file())
          and "NOTICE" in q)
    with_designer(dict(SYN, family="F1"))
    ls, q = evo_run(evo_fresh([LA, LC], {"lever": "lev_a"}, (RES_S,)), ["INFORMATION", "INFORMATION"])
    check("V-EVO-SYNTH-SAME-FAMILY-REFUSED", ls["status"] == "PARKED" and "designed lever refused" in q
          and not any(x.get("id") == "lev_syn" for x in lever_file()))
    with_designer(dict(SYN, what="no residual named here; " * 20))
    ls, q = evo_run(evo_fresh([LA, LC], {"lever": "lev_a"}, (RES_S,)), ["INFORMATION", "INFORMATION"])
    check("V-EVO-SYNTH-MUST-CITE-RESIDUAL", ls["status"] == "PARKED" and "does not cite" in q)
    # 2026-11-18 (Owner 'y', KSR parked on "id ksr_handsource_regalloc already exists"): one second design, told why
    retold = []
    ap.design_lever = lambda lane, ck, prod, fam, refused=None: retold.append(refused) or (
        dict(SYN, id="lev_syn2") if refused else dict(SYN, id="lev_a"))
    RES_S2 = dict(RES, phases=[x.replace("lev_b", "lev_syn2") for x in RES["phases"]])
    ls, q = evo_run(evo_fresh([LA, LC], {"lever": "lev_a"}, (RES_S2,)), ["INFORMATION", "INFORMATION"])
    check("V-EVO-SYNTH-REDESIGN-ON-REFUSAL", ls["status"] == "RUNNING" and ls.get("lever") == "lev_syn2"
          and len(retold) == 2 and "already exists" in "; ".join(retold[1] or []))
    with_designer(SYN)
    ls, q = evo_run(evo_fresh([LA, LC], {"lever": "lev_a", "synth_streak": 3, "escape_streak": 2}, (RES_S,)),
                    ["INFORMATION", "INFORMATION"])
    check("V-EVO-SYNTH-BOUNDED", ls["status"] == "PARKED" and "in a row" in q)
    ls, q = evo_run(evo_fresh([LA, LB], {"lever": "lev_b", "mode": "RESEARCH"}, (RES, RES_S)), ["NONE", "NONE"])
    check("V-EVO-SYNTH-RESEARCH-STOP", ls["status"] == "RUNNING" and ls.get("lever") == "lev_syn")
    ls, q = evo_run(evo_fresh([LA, LB], {"lever": "lev_b", "mode": "RESEARCH"}, ({"stop": "no route"}, RES_S)),
                    ["INFORMATION"])
    check("V-EVO-SYNTH-PLANNER-STOP", ls["status"] == "RUNNING" and ls.get("lever") == "lev_syn")
    # 2026-11-17 (Owner "arreglalo", KSR S143K): a planner stop on a POLICY RE-PLAN designs a lever too, then plans it
    ls, q = evo_run(evo_fresh([LA, LB], {"lever": "lev_b", "mode": "RESEARCH"}, (GOODP, {"stop": "no route"}, RES_S)),
                    ["INFORMATION"])
    check("V-EVO-SYNTH-REPLAN-STOP", ls["status"] == "RUNNING" and ls.get("lever") == "lev_syn")
    with_designer(None)
    ls, q = evo_run(evo_fresh([LA, LB], {"lever": "lev_b", "mode": "RESEARCH"}, (GOODP, {"stop": "no route"}, RES_S)),
                    ["INFORMATION"])
    check("V-EVO-REPLAN-STOP-NO-DESIGN-PARKS", ls["status"] == "PARKED" and "re-plan stopped" in q)
    ls, q = evo_run(evo_fresh([LA, LB], {"lever": "lev_b", "mode": "RESEARCH"}, ({"stop": "no route"},)), ["INFORMATION"])
    check("V-EVO-SYNTH-NONE-STOPS-AS-BEFORE", ls["status"] == "STOPPED" and "designer proposed no lever" in
          (tmp / "home" / "ledger.jsonl").read_text())
    ap.design_lever = lambda *a, **k: None
    ls, q = evo_run(evo_fresh([LA, LR], {"lever": "lev_a"}, (REP,)), ["NONE", "NONE"], ["ctl_pool"])
    check("V-EVO-INSTRUMENT-FAIL-NOT-NEGATIVE", ls["status"] == "RUNNING" and ls.get("mode") == "REPAIR"
          and ls.get("blank") == 0 and ls.get("no_conversion", 0) == 0 and ls.get("repair") == {"ctl_pool": 2})
    st_rep = {"lanes": {"L": ls}}
    ls, q = evo_run(st_rep, ["NONE"], ["ctl_pool"])
    check("V-EVO-REPAIR-CAP-PARKS", ls["status"] == "PARKED" and "repair cap" in q)
    # S31T -> S33T (2026-11-12): the judge's instrument names embed the measurement; a repeat failure with another n
    # must count against the SAME instrument, and two names of one instrument in one judgment are one failure
    st_k = evo_fresh([LA, LR], {"lever": "lev_a"}, (REP,))
    for n in ("2", "12", "5"):
        ls, q = evo_run(st_k, ["NONE"], [f"H-X1 control pool (frozen rule, n={n}<22)"])
    check("V-EVO-REPAIR-KEY-IGNORES-MEASUREMENT", ls["status"] == "PARKED" and "repair cap" in q and "H-X1" in q)
    ls, q = evo_run(evo_fresh([LA, LR], {"lever": "lev_a"}, (REP,)), ["NONE"],
                    ["H-X1 control pool (n=2<22)", "H-X1 negative row (INSTRUMENT_FAIL)"])
    check("V-EVO-REPAIR-ONE-COUNT-PER-JUDGMENT", ls.get("repair") == {"H-X1": 1} and ls.get("mode") == "REPAIR")
    ls, q = evo_run(evo_fresh([LA, LR], {"lever": "lev_a", "repair": {"H-X1 control pool (n=2<22)": 1,
                                                                     "H-X1 negative row (INSTRUMENT_FAIL)": 1}}, (REP,)),
                    ["NONE"], ["H-X1 control pool (n=12<22)"])
    check("V-EVO-REPAIR-LEGACY-KEYS-FOLD", ls.get("repair") == {"H-X1": 2})
    # 2026-11-15 (KSR S50K, S62K): a repair lever repairs only the instrument it declares (by id or shared blocker); with
    # none for the failed lever, the repair stays on that lever in REPAIR mode, not on a repair lever with no work
    LRZ = dict(LR, id="lev_rz", repairs=["lev_z"])
    LRB = dict(LR, id="lev_rb", repairs=[], blockers=["B1"])
    REPA = dict(REP, phases=[p.replace("lev_r", "lev_a") for p in REP["phases"]])
    REPB = dict(REP, phases=[p.replace("lev_r", "lev_rb") for p in REP["phases"]])
    ls, q = evo_run(evo_fresh([LA, LRZ], {"lever": "lev_a"}, (REPA,)), ["NONE"], ["ctl"])
    check("V-EVO-REPAIR-LEVER-MATCHES-INSTRUMENT", ls["status"] == "RUNNING" and ls.get("mode") == "REPAIR"
          and ls.get("lever") == "lev_a")
    ls, q = evo_run(evo_fresh([LA, LRZ, LRB], {"lever": "lev_a"}, (REPB,)), ["NONE"], ["ctl"])
    check("V-EVO-REPAIR-LEVER-BY-SHARED-BLOCKER", ls["status"] == "RUNNING" and ls.get("mode") == "REPAIR"
          and ls.get("lever") == "lev_rb")
    ls, q = evo_run(evo_fresh([dict(LA, status="retired"), LRZ], {"lever": "lev_a"}, (REPA,)), ["NONE"], ["ctl"])
    check("V-EVO-REPAIR-NO-LEVER-PARKS", ls["status"] == "PARKED" and "no repair lever" in q)
    # Owner-directed method transition (2026-11-13, TENNIS parked on H-T1a x2): with owner_resume=research the lane
    # leaves the closed instrument for a lever of another family instead of parking on the repair cap; one-shot.
    ls, q = evo_run(evo_fresh([LA, LB, LR], {"lever": "lev_a", "repair": {"ctl": 2}, "owner_resume": "research"},
                              (RES,)), ["NONE"], ["ctl"])
    check("V-EVO-OWNER-RESUME-RESEARCH", ls["status"] == "RUNNING" and ls.get("mode") == "RESEARCH"
          and ls.get("lever") == "lev_b" and ls.get("repair") == {} and "owner_resume" not in ls)
    ls, q = evo_run(evo_fresh([LA, LB, LR], {"lever": "lev_a", "repair": {"ctl": 2}}, (RES,)), ["NONE"], ["ctl"])
    check("V-EVO-OWNER-RESUME-CONTROL-PARKS", ls["status"] == "PARKED" and "repair cap" in q)
    ls, q = evo_run(evo_fresh([LA, LC], {"lever": "lev_a", "owner_resume": "research"}, (RES,)), ["NONE"], ["ctl"])
    check("V-EVO-OWNER-RESUME-SAME-FAMILY-PARKS", ls["status"] == "PARKED" and "Owner resume" in q)
    # owner_resume="research:<id>" (2026-11-14): the named lever wins over a higher-ranked one; a bad name parks
    LD = dict(LB, id="lev_d", cost=99)
    RESD = dict(RES, phases=[p.replace("lev_b", "lev_d") for p in RES["phases"]])
    ls, q = evo_run(evo_fresh([LA, LB, LD], {"lever": "lev_a", "owner_resume": "research:lev_d"}, (RESD,)), ["NONE"])
    check("V-EVO-OWNER-RESUME-NAMED-LEVER", ls["status"] == "RUNNING" and ls.get("lever") == "lev_d"
          and ls.get("mode") == "RESEARCH" and "owner_resume" not in ls)
    ls, q = evo_run(evo_fresh([LA, LB, LC], {"lever": "lev_a", "owner_resume": "research:lev_c"}, (RES,)), ["NONE"])
    check("V-EVO-OWNER-RESUME-NAMED-SAME-FAMILY-PARKS", ls["status"] == "PARKED" and "lev_c" in q)
    ls, q = evo_run(evo_fresh([LA, LB], {"lever": "lev_a", "owner_resume": "research:nope"}, (RES,)), ["NONE"])
    check("V-EVO-OWNER-RESUME-NAMED-UNKNOWN-PARKS", ls["status"] == "PARKED" and "nope" in q)
    # owner_resume="design" (Owner 2026-11-17 "que diseñe otra palanca", WSR parked on the pivot rule): the designer is
    # called even with an open lever of another family (lev_b), and the Owner's look clears the SYNTH_MAX streak
    with_designer(SYN)
    ls, q = evo_run(evo_fresh([LA, LB], {"lever": "lev_a", "owner_resume": "design", "synth_streak": 3}, (RES_S,)),
                    ["NONE"])
    check("V-EVO-OWNER-RESUME-DESIGN", ls["status"] == "RUNNING" and ls.get("lever") == "lev_syn"
          and ls.get("mode") == "RESEARCH" and ls.get("synth_streak") == 1 and "owner_resume" not in ls)
    with_designer(dict(SYN, family="F1"))
    ls, q = evo_run(evo_fresh([LA, LB], {"lever": "lev_a", "owner_resume": "design"}, (RES_S,)), ["NONE"])
    check("V-EVO-OWNER-RESUME-DESIGN-REFUSED-PARKS", ls["status"] == "PARKED" and "designed lever refused" in q)
    # 2026-11-17 (Owner "deberia haber sido autonomo", MKW STOPPED at 17:30Z): the no-progress rule designs a lever;
    # with none admitted it parks for a look and never STOPS the lane
    with_designer(SYN)
    ls, q = evo_run(evo_fresh([LA, LC], {"lever": "lev_a", "blank": 2}, (RES_S,)), ["NONE"])
    check("V-EVO-BLANK-RULE-DESIGNS", ls["status"] == "RUNNING" and ls.get("lever") == "lev_syn"
          and ls.get("mode") == "RESEARCH" and ls.get("blank") == 0)
    ap.design_lever = lambda *a, **k: None
    ls, q = evo_run(evo_fresh([LA, LC], {"lever": "lev_a", "blank": 2}, (RES_S,)), ["NONE"])
    check("V-EVO-BLANK-RULE-PARKS-NOT-STOPS", ls["status"] == "PARKED" and "no verified progress" in q)
    ls, q = evo_run(evo_fresh([LA, LB], {"lever": "lev_b", "mode": "RESEARCH", "info_streak": 1}), ["CERT"])
    check("V-EVO-CERT-RETURNS-TO-EXPLOIT", ls["status"] == "RUNNING" and ls.get("mode") == "EXPLOIT")
    # SPEC-match-exploit B: an objdiff MATCH is a conversion, exploited on the same lever with an exploit directive
    seen_dir = []
    keep_plan = ap.plan
    st_m = evo_fresh([LA, LB], {"lever": "lev_b", "mode": "RESEARCH", "no_conversion": 2, "synth_streak": 2,
                                "pivot_streak": 2})
    inner = ap.plan
    ap.plan = lambda lane, name, ck, prod, v, d="": seen_dir.append(d) or inner(lane, name, ck, prod, v, d)
    ls, q = evo_run(st_m, ["MATCH"])
    ap.plan = keep_plan
    check("V-EVO-MATCH-EXPLOITS", ls["status"] == "RUNNING" and ls.get("mode") == "EXPLOIT" and ls.get("lever") == "lev_b"
          and ls.get("no_conversion") == 0 and ls.get("synth_streak") == 0 and ls.get("pivot_streak") == 0
          and any("EVO MODE EXPLOIT" in d and "lev_b" in d for d in seen_dir))
    ls, q = evo_run(evo_fresh([LA, LB], {"lever": "lev_a", "no_conversion": 2, "pivot_streak": 1,
                                         "pivot_history": [{"method_class": "F1", "evidence_delta": False}]}), ["NONE"])
    check("V-EVO-PIVOT-RULE-REUSED", ls["status"] == "PARKED" and "zero evidence delta twice" in q)
    # 2026-11-21 (Owner "figure out ways before parking themselves", pane 3581ade8), part (a): the pivot rule's refusal
    # designs a lever of another family before it parks; the refusal reason stays in the why
    with_designer(SYN)
    ls, q = evo_run(evo_fresh([LA, LB], {"lever": "lev_a", "no_conversion": 2, "pivot_streak": 1,
                                         "pivot_history": [{"method_class": "F1", "evidence_delta": False}]}, (RES_S,)),
                    ["NONE"])
    check("V-EVO-PIVOT-REFUSAL-DESIGNS", ls["status"] == "RUNNING" and ls.get("lever") == "lev_syn"
          and ls.get("mode") == "RESEARCH" and ls.get("synth_streak") == 1)
    # part (b): a judge DISAGREE / INCONCLUSIVE designs a lever and plans told the judgment, crediting nothing from it;
    # a protected-identity failure (judge's or the autopilot's own read) and a failed judge call park as before
    def judged_not_agree(v, lane_state=None, plans=(RES_S,)):
        st_d = evo_fresh([LA, LC], dict({"lever": "lev_a"}, **(lane_state or {})), plans)
        ap.judge = lambda *a: dict(v, _tokens=1)
        seen_d, inner_d = [], ap.plan
        ap.plan = lambda lane, name, ck, prod, vv, d="": seen_d.append((vv.get("verdict"), d)) or inner_d(
            lane, name, ck, prod, vv, d)
        n0 = len(designed)
        r = evo_run(st_d, ["NONE"])
        return r[0], r[1], seen_d, len(designed) - n0
    with_designer(SYN)
    ls, q, seen_d, nd = judged_not_agree({"verdict": "DISAGREE", "notes": "claimed 3 certs with no receipts file"})
    check("V-EVO-DISAGREE-DESIGNS", ls["status"] == "RUNNING" and ls.get("lever") == "lev_syn" and nd == 1
          and ls.get("mode") == "RESEARCH" and "NOTICE" in q and "instead of parking" in q
          and any(v0 == "DISAGREE" and "NOT AGREED" in d and "no receipts file" in d and "lev_syn" in d
                  for v0, d in seen_d))
    ls, q, seen_d, nd = judged_not_agree({"verdict": "INCONCLUSIVE", "notes": "own gate red", "checkpoint_final": True})
    check("V-EVO-INCONCLUSIVE-DESIGNS", ls["status"] == "RUNNING" and ls.get("lever") == "lev_syn" and nd == 1)
    ls, q, seen_d, nd = judged_not_agree({"verdict": "DISAGREE", "notes": "sealed file edited", "protected_ok": False})
    check("V-EVO-DISAGREE-PROTECTED-PARKS", ls["status"] == "PARKED" and nd == 0 and not seen_d
          and "sealed file edited" in q)
    keep_pc = ap.protected_check
    ap.protected_check = lambda lane: "protected file changed (sha256): /x"
    try:
        ls, q, seen_d, nd = judged_not_agree(dict(full))
    finally:
        ap.protected_check = keep_pc
    check("V-EVO-AUTOPILOT-PROTECTED-PARKS", ls["status"] == "PARKED" and nd == 0 and not seen_d
          and "protected file changed" in q)
    ls, q, seen_d, nd = judged_not_agree({"verdict": "INCONCLUSIVE", "notes": "judge timeout", "_judge_failed": True})
    check("V-EVO-JUDGE-FAILED-PARKS", ls["status"] == "PARKED" and nd == 0 and not seen_d and "judge timeout" in q)
    ls, q, seen_d, nd = judged_not_agree({"verdict": "DISAGREE", "notes": "x"}, {"synth_streak": 3, "escape_streak": 2})
    check("V-EVO-DISAGREE-DESIGN-BOUNDED", ls["status"] == "PARKED" and "in a row" in q and not seen_d)
    with_designer(None)
    ls, q, seen_d, nd = judged_not_agree({"verdict": "DISAGREE", "notes": "x"})
    check("V-EVO-DISAGREE-NO-DESIGN-PARKS", ls["status"] == "PARKED" and "designer proposed no lever" in q and not seen_d)
    RES_E = dict(RES_S, phases=[x.replace("lev_syn", "l_strategy_escape_1") for x in RES_S["phases"]])
    ls, q, seen_d, nd = judged_not_agree({"verdict": "DISAGREE", "notes": "x"}, {"escape_streak": 0}, plans=(RES_E,))
    check("V-EVO-ESCAPE-LIVE-PATH", ls["status"] == "RUNNING" and ls.get("lever") == "l_strategy_escape_1"
          and ls.get("escape_streak") == 1 and seen_d and "FUNNEL:" in seen_d[-1][1]
          and any(x.get("id") == "l_strategy_escape_1" and x.get("family") == E.ESCAPE_FAMILY for x in lever_file()))
    # review 0ba4 MEDIUM-1: an envelope park after the design restores what the design moved (the re-judge re-decides)
    with_designer(SYN)
    keep_env = ap.envelope_admits
    ap.envelope_admits = lambda *a: "envelope spent"
    try:
        ls, q, seen_d, nd = judged_not_agree({"verdict": "DISAGREE", "notes": "x"}, {"synth_streak": 1})
    finally:
        ap.envelope_admits = keep_env
    check("V-EVO-DISAGREE-ENVELOPE-RESTORES", ls["status"] == "PARKED" and nd == 1 and seen_d
          and "lane envelope before arming" in q and ls.get("synth_streak") == 1 and ls.get("mode") != "RESEARCH"
          and not ls.get("next_lever"))
    # review 0ba4 MEDIUM-2: after a not-agreed generation, pre-existing red is proven at the base before it, until an AGREE
    st_b = evo_fresh([LA, LC], {"lever": "lev_a", "base": "b0"}, (RES_S,))
    ap.judge = lambda *a: {"verdict": "DISAGREE", "notes": "own gate red", "_tokens": 1}
    ls_b, _ = evo_run(st_b, ["NONE"])
    kept_b = (ls_b.get("status"), ls_b.get("not_agreed_base"), ls_b.get("base"))
    seen_b, keep_pre = [], ap.pre_existing_ok
    ap.pre_existing_ok = lambda v, p, b, runner=None: seen_b.append(b) or None
    ap.judge = lambda *a: dict(full, _tokens=1)
    try:
        ls_b, _ = evo_run(st_b, ["INFORMATION"])
    finally:
        ap.pre_existing_ok = keep_pre
    check("V-EVO-NOT-AGREED-BASE-PROVES-PRERED", kept_b[0] == "RUNNING" and kept_b[1] == "b0" and kept_b[2] != "b0"
          and seen_b == ["b0"] and "not_agreed_base" not in ls_b)
    # review 0ba4 LOW: a protected failure is never continued as an unfinished checkpoint either
    ls, q, seen_d, nd = judged_not_agree({"verdict": "INCONCLUSIVE", "checkpoint_final": False, "protected_ok": False,
                                          "notes": "sealed file edited"},
                                         {"planned_from": {"checkpoint": "x.md", "verdict": {"verdict": "AGREE"}}})
    check("V-EVO-PROTECTED-UNFINISHED-NOT-CONTINUED", ls["status"] == "PARKED" and not seen_d and nd == 0)
    ap.design_lever = lambda *a, **k: None
    ls, q = evo_run(evo_fresh([LA, LB], {"lever": "lev_a"}, ({"stop": "nothing admissible"}, RES)), ["INFORMATION"])
    check("V-EVO-PLANNER-STOP-BECOMES-RESEARCH", ls["status"] == "RUNNING" and ls.get("lever") == "lev_b"
          and ls.get("mode") == "RESEARCH")
    # budget park: resumes when the ledger admits (an Owner release), holds otherwise; other parks never self-resume
    st = evo_fresh([LA], {"status": "PARKED", "park_kind": "budget", "lever": "lev_a"})
    ap.classify_progress = lambda v, p, b=None, lane=None: ("INFORMATION", "")
    rec["owner_hold"]["set_at"] = 7900; recp.write_text(json.dumps(rec))
    ap.lane_tick(st, lanes[0], False)
    check("V-EVO-BUDGET-PARK-RESUMES", st["lanes"]["L"]["status"] == "RUNNING")
    st = evo_fresh([LA], {"status": "PARKED", "park_kind": "budget", "lever": "lev_a"})
    (tmp / "home" / "ledger.jsonl").write_text(json.dumps({"ts": now - 86400, "tokens": 70_000_000}) + "\n")
    judged = []
    ap.judge = lambda *a: judged.append(a) or dict(full, _tokens=1)
    _keep_u = ap.UNLOCKED_CAP; ap.UNLOCKED_CAP = 285_261_779
    rec["owner_hold"]["set_at"] = 7901; recp.write_text(json.dumps(rec))
    ap.lane_tick(st, lanes[0], False)
    ap.UNLOCKED_CAP = _keep_u
    # the resume itself must not happen (a resumed lane re-parks at the next gate, so status alone cannot see it;
    # evo_budget_resume_always survived on that until 2026-11-16, hidden while every mutant crashed in mkrepo)
    aplog = (tmp / "home" / "autopilot.log").read_text() if (tmp / "home" / "autopilot.log").exists() else ""
    check("V-EVO-BUDGET-PARK-HOLDS-WITHOUT-RELEASE", st["lanes"]["L"]["status"] == "PARKED" and not judged
          and "budget admits again" not in aplog)
    st = evo_fresh([LA], {"status": "PARKED", "park_kind": "evo", "lever": "lev_a"})
    rec["owner_hold"]["set_at"] = 7902; recp.write_text(json.dumps(rec))
    ap.lane_tick(st, lanes[0], False)
    check("V-EVO-OTHER-PARK-HOLDS", st["lanes"]["L"]["status"] == "PARKED")
    # Owner 2026-11-13 (pane c26eafbf): a pivot hold names its path in `residual` (evidence null): judge that path,
    # and never call the judge with an empty one
    check("V-AP-HOLD-PATH-ORDER", ap.hold_checkpoint({"evidence": "/e", "residual": "/r"}) == "/e"
          and ap.hold_checkpoint({"evidence": None, "residual": "/r"}) == "/r" and ap.hold_checkpoint({}) == "")
    judged = []
    st = evo_fresh([LA], {"lever": "lev_a"})  # evo_fresh resets ap.judge: install the recorder after it
    ap.judge = lambda lane, ck, prod, *ruling: judged.append(ck) or dict(full, _tokens=1)
    rec["owner_hold"].update(set_at=7903, evidence=None, residual=str(tmp / "ck.md")); recp.write_text(json.dumps(rec))
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-PIVOT-HOLD-JUDGES-RESIDUAL", judged == [str(tmp / "ck.md")])
    st = evo_fresh([LA], {"lever": "lev_a"})
    ap.judge = lambda lane, ck, prod, *ruling: judged.append(ck) or dict(full, _tokens=1)
    judged.clear()
    rec["owner_hold"].update(set_at=7904, evidence=None, residual=None); recp.write_text(json.dumps(rec))
    ap.lane_tick(st, lanes[0], False)
    ap.lane_tick(st, lanes[0], False)
    # round 2 (KSR S329K / MKW S338M): gsd_mission pivots such a hold within minutes, so the lane waits before parking
    check("V-AP-NOPATH-GRACE-WAITS", not judged and st["lanes"]["L"]["status"] != "PARKED"
          and str(st["lanes"]["L"].get("nopath_for") or "").endswith(":7904"))
    st["lanes"]["L"]["nopath_since"] = __import__("time").time() - 1801  # a fixed 30 min, not the constant
    ap.lane_tick(st, lanes[0], False)
    check("V-AP-EMPTY-HOLD-PARKS-UNJUDGED", not judged and st["lanes"]["L"]["status"] == "PARKED")
    # 2026-11-17 (S111C, Owner "b"): an empty hold whose generation branch committed a checkpoint is judged on it
    st = evo_fresh([LA], {"lever": "lev_a"})
    ap.judge = lambda lane, ck, prod, *ruling: judged.append(ck) or dict(full, _tokens=1)
    judged.clear()
    keep_cfb = ap.checkpoint_from_branch
    ap.checkpoint_from_branch = lambda p, b, h: str(tmp / "ck.md")
    rec["owner_hold"].update(set_at=7905, evidence=None, residual=None); recp.write_text(json.dumps(rec))
    ap.lane_tick(st, lanes[0], False)
    ap.checkpoint_from_branch = keep_cfb
    check("V-AP-EMPTY-HOLD-FINDS-BRANCH-CHECKPOINT", judged == [str(tmp / "ck.md")])
    # round 2: a hold whose evidence is a commit sha is judged on the checkpoint that commit adds
    st = evo_fresh([LA], {"lever": "lev_a"})
    ap.judge = lambda lane, ck, prod, *ruling: judged.append(ck) or dict(full, _tokens=1)
    judged.clear()
    keep_cfs = ap.checkpoint_from_sha
    ap.checkpoint_from_sha = lambda p, h, b: str(tmp / "ck.md") if h.get("evidence") == "5cb05abd" else ""
    rec["owner_hold"].update(set_at=7906, evidence="5cb05abd", residual=None); recp.write_text(json.dumps(rec))
    ap.lane_tick(st, lanes[0], False)
    ap.checkpoint_from_sha = keep_cfs
    check("V-AP-SHA-HOLD-JUDGES-ITS-CHECKPOINT", judged == [str(tmp / "ck.md")])
    rec["owner_hold"].update(evidence=str(tmp / "ck.md")); rec["owner_hold"].pop("residual", None)
    recp.write_text(json.dumps(rec))
    ap.classify_progress = orig_cls
    # checkpoint discovery across worktree branches: fast-forward only, from a clean tree, exactly one holder
    pr = mkrepo("evo_prod")
    wt = tmp / "evo_wt"
    git(pr, "worktree", "add", "-q", "-b", "gen", str(wt))
    (wt / "ck.md").write_text("checkpoint\n")
    git(wt, "add", "-A"); git(wt, "commit", "-q", "-m", "ck")
    how, note = E.discover_checkpoint(str(pr), "ck.md")
    check("V-EVO-CHECKPOINT-FF", how == "FF" and (pr / "ck.md").exists() and git(pr, "rev-parse", "HEAD") == git(wt, "rev-parse", "HEAD"))
    check("V-EVO-CHECKPOINT-OK-IN-PRODUCT", E.discover_checkpoint(str(pr), "ck.md")[0] == "OK")
    pr2 = mkrepo("evo_prod2")
    wt2 = tmp / "evo_wt2"
    git(pr2, "worktree", "add", "-q", "-b", "gen", str(wt2))
    (wt2 / "ck.md").write_text("checkpoint\n"); git(wt2, "add", "-A"); git(wt2, "commit", "-q", "-m", "ck")
    (pr2 / "b.txt").write_text("b\n"); git(pr2, "add", "-A"); git(pr2, "commit", "-q", "-m", "diverge")
    head2 = git(pr2, "rev-parse", "HEAD")
    how, note = E.discover_checkpoint(str(pr2), "ck.md")
    check("V-EVO-CHECKPOINT-NON-FF-PARKS", how == "PARK" and git(pr2, "rev-parse", "HEAD") == head2 and not (pr2 / "ck.md").exists())
    pr3 = mkrepo("evo_prod3")
    wt3 = tmp / "evo_wt3"
    git(pr3, "worktree", "add", "-q", "-b", "gen", str(wt3))
    (wt3 / "ck.md").write_text("checkpoint\n"); (wt3 / "a.txt").write_text("gen\n")
    git(wt3, "add", "-A"); git(wt3, "commit", "-q", "-m", "ck")
    (pr3 / "a.txt").write_text("dirty\n")
    head3 = git(pr3, "rev-parse", "HEAD")
    how, note = E.discover_checkpoint(str(pr3), "ck.md")
    # round 9: only a dirty path the branch also changes parks (here a.txt); the dirty file is left as it was
    check("V-EVO-CHECKPOINT-DIRTY-PARKS", how == "PARK" and "a.txt" in note and git(pr3, "rev-parse", "HEAD") == head3
          and (pr3 / "a.txt").read_text() == "dirty\n")
    pr3b = mkrepo("evo_prod3b")
    wt3b = tmp / "evo_wt3b"
    git(pr3b, "worktree", "add", "-q", "-b", "gen", str(wt3b))
    (wt3b / "ck.md").write_text("checkpoint\n"); git(wt3b, "add", "-A"); git(wt3b, "commit", "-q", "-m", "ck")
    (pr3b / "a.txt").write_text("dirty\n")
    how3b, _ = E.discover_checkpoint(str(pr3b), "ck.md")
    check("V-EVO-CHECKPOINT-DIRTY-DISJOINT-FF", how3b == "FF" and (pr3b / "ck.md").exists()
          and (pr3b / "a.txt").read_text() == "dirty\n")
    # round 10 (KSR S441K): a residual committed in the lane's control repo (cwd), absent from the product, is judged
    # there; one in the product, an uncommitted one, or a lane whose cwd is the product keep the path as it was
    ctl = mkrepo("evo_ctl10")
    (ctl / "ev").mkdir()
    (ctl / "ev" / "pivot_residual.md").write_text("residual\n"); git(ctl, "add", "-A"); git(ctl, "commit", "-q", "-m", "r")
    (ctl / "ev" / "loose.md").write_text("not committed\n")
    lane10 = {"cwd": str(ctl), "product": str(pr3b)}
    check("V-AP-CONTROL-CHECKPOINT", ap.control_checkpoint(lane10, str(pr3b), "ev/pivot_residual.md")
          == os.path.join(str(ctl), "ev/pivot_residual.md")
          and ap.control_checkpoint(lane10, str(pr3b), "ck.md") == "ck.md"
          and ap.control_checkpoint(lane10, str(pr3b), "ev/loose.md") == "ev/loose.md"
          and ap.control_checkpoint({"cwd": str(pr3b)}, str(pr3b), "ev/pivot_residual.md") == "ev/pivot_residual.md"
          and E.discover_checkpoint(str(pr3b), os.path.join(str(ctl), "ev/pivot_residual.md"))[0] == "OK")
    check("V-EVO-CHECKPOINT-ABSENT-PARKS", E.discover_checkpoint(str(pr3), "none.md")[0] == "PARK")
    check("V-EVO-CHECKPOINT-OUTSIDE-PRODUCT-UNTOUCHED", E.discover_checkpoint(str(pr3), str(tmp / "elsewhere.md"))[0] == "OK")
    # F3 (stall fixes, S63F 2026-11-15): an absolute path inside <product>/.claude/worktrees/<w>/ is not "in the product";
    # committed there it follows the branch rule (ff), uncommitted it parks without a judge call
    pr4 = mkrepo("evo_prod4")
    wt4 = pr4 / ".claude" / "worktrees" / "g4"
    git(pr4, "worktree", "add", "-q", "-b", "g4", str(wt4))
    (wt4 / "ev").mkdir()
    (wt4 / "ev" / "ck.md").write_text("checkpoint\n"); git(wt4, "add", "ev/ck.md"); git(wt4, "commit", "-q", "-m", "ck")
    (wt4 / "ev" / "loose.md").write_text("x\n")
    how, note = E.discover_checkpoint(str(pr4), str(wt4 / "ev" / "loose.md"))
    check("V-AP-CKPT-UNCOMMITTED", how == "PARK" and "CHECKPOINT_UNCOMMITTED" in note and not (pr4 / "ev").exists())
    how, note = E.discover_checkpoint(str(pr4), str(wt4 / "ev" / "ck.md"))
    check("V-AP-CKPT-WORKTREE", how == "FF" and (pr4 / "ev" / "ck.md").exists())
    check("V-AP-CKPT-WORKTREE-REL", (E.worktree_rel(str(pr4), str(wt4 / "ev" / "ck.md")) or ("", ""))[1]
          == os.path.join("ev", "ck.md") and E.worktree_rel(str(pr4), str(pr4 / "ev" / "ck.md")) is None
          and E.worktree_rel(str(pr4), "ev/ck.md") is None)
    # 2026-11-17 (Owner "b"): the worktree Claude removed on exit keeps its branch; the branch tip still counts
    prv = mkrepo("evo_prod_vanish")
    wtv = tmp / "evo_wt_vanish"
    git(prv, "worktree", "add", "-q", "-b", "gone", str(wtv))
    (wtv / "ck.md").write_text("checkpoint\n"); git(wtv, "add", "-A"); git(wtv, "commit", "-q", "-m", "ck")
    hv = git(wtv, "rev-parse", "HEAD")
    git(prv, "worktree", "remove", "--force", str(wtv))
    how, note = E.discover_checkpoint(str(prv), "ck.md")
    check("V-EVO-CHECKPOINT-VANISHED-WORKTREE", how == "FF" and git(prv, "rev-parse", "HEAD") == hv)
    # two unrelated tips holding the same path stay ambiguous: parked, product untouched
    pr7 = mkrepo("evo_prod_tips")
    base7 = git(pr7, "rev-parse", "HEAD")
    for br in ("x1", "x2"):
        git(pr7, "checkout", "-q", "-b", br, base7)
        (pr7 / "ck.md").write_text(f"{br}\n"); git(pr7, "add", "-A"); git(pr7, "commit", "-q", "-m", br)
    git(pr7, "checkout", "-q", "--detach", base7)
    check("V-EVO-CHECKPOINT-TWO-TIPS-PARKS", E.discover_checkpoint(str(pr7), "ck.md")[0] == "PARK"
          and git(pr7, "rev-parse", "HEAD") == base7)
    # 2026-11-17 (S111C): the checkpoint a hold forgot to name, found inside the generation's window only
    pr8 = mkrepo("evo_prod_nopath")
    b8 = git(pr8, "rev-parse", "HEAD")
    (pr8 / "ev").mkdir()
    (pr8 / "ev" / "checkpoint_s1.md").write_text("ck\n"); git(pr8, "add", "-A"); git(pr8, "commit", "-q", "-m", "ck")
    (pr8 / "ev" / "budget.md").write_text("b\n"); git(pr8, "add", "-A"); git(pr8, "commit", "-q", "-m", "budget")
    h8 = git(pr8, "rev-parse", "HEAD")
    keep_sh8, ap.sh = ap.sh, load().sh  # real git here: ap.sh is a recorder in this part of the gate
    try:
        check("V-AP-NOPATH-FOUND-ON-BRANCH", ap.checkpoint_from_branch(str(pr8), b8, h8) == "ev/checkpoint_s1.md")
        check("V-AP-NOPATH-WINDOW-ONLY", ap.checkpoint_from_branch(str(pr8), h8, h8) == ""
              and ap.checkpoint_from_branch(str(pr8), None, h8) == "")
        (pr8 / "ev" / "notes.md").write_text("n\n"); git(pr8, "add", "-A"); git(pr8, "commit", "-q", "-m", "n")
        check("V-AP-NOPATH-NONE-NAMED", ap.checkpoint_from_branch(str(pr8), h8, git(pr8, "rev-parse", "HEAD")) == "")
        # round 2 (KSR S329K `5cb05abd`; MKW S338M `289143e1` on its worktree branch): a hold that names a commit sha
        n8 = git(pr8, "rev-parse", "HEAD")
        git(pr8, "checkout", "-q", "-b", "side8")
        (pr8 / "ev" / "checkpoint_s2.md").write_text("ck2\n"); git(pr8, "add", "-A"); git(pr8, "commit", "-q", "-m", "ck2")
        c8 = git(pr8, "rev-parse", "HEAD")
        git(pr8, "checkout", "-q", "main")
        check("V-AP-SHA-FINDS-CHECKPOINT-OFF-HEAD", ap.checkpoint_from_sha(str(pr8), {"evidence": c8[:8]}, b8)
              == "ev/checkpoint_s2.md" and ap.checkpoint_from_sha(str(pr8), {"evidence": None, "residual": c8}, b8)
              == "ev/checkpoint_s2.md")
        check("V-AP-SHA-WINDOW-ONLY", ap.checkpoint_from_sha(str(pr8), {"evidence": c8}, c8) == ""
              and ap.checkpoint_from_sha(str(pr8), {"evidence": h8}, n8) == ""
              and ap.checkpoint_from_sha(str(pr8), {"evidence": n8}, b8) == "")
        # round 4 (FIFATC S364C in worktree-s359c, MKW S369M in worktree-s362m): stranded generation work comes home
        def _rs_repo(tag, product_extra=None, overlap=False, own_wt=False):
            pr = tmp / f"rs-{tag}"
            __import__("shutil").rmtree(pr, ignore_errors=True)  # run_all re-runs in the same tmp
            pr.mkdir()
            git(pr, "init", "-q", "-b", "main")
            git(pr, "config", "user.email", "t@t"); git(pr, "config", "user.name", "t")
            (pr / "ev").mkdir(); (pr / "ev" / "old.txt").write_text("o\n")
            (pr / ".gitignore").write_text(".claude/\n")  # as in the products: worktrees are never tracked
            git(pr, "add", "-A"); git(pr, "commit", "-q", "-m", "S4K: base")
            b = git(pr, "rev-parse", "HEAD")
            wt = pr / ".claude" / "worktrees" / ("s5k" if own_wt else "s4k")
            git(pr, "worktree", "add", "-q", "-b", "worktree-s4k", str(wt), b)
            (pr / ".planning").mkdir(); (pr / ".planning" / "STATE.md").write_text("S5K\n")
            (pr / "vault" / "autopilot").mkdir(parents=True); (pr / "vault" / "autopilot" / "S5K-PHASES.md").write_text("p\n")
            if product_extra:
                (pr / product_extra).write_text("x\n")
            git(pr, "add", "-A"); git(pr, "commit", "-q", "-m", "S5K: autopilot packet + scaffold")
            (wt / "ev" / "checkpoint_s5k.md").write_text("ck\n")
            if overlap:
                (wt / ".planning").mkdir(exist_ok=True); (wt / ".planning" / "STATE.md").write_text("mine\n")
            git(wt, "add", "-A"); git(wt, "commit", "-q", "-m", "S5K P1: work")
            return pr, wt
        _rl = {"name": "RS", "packet_dir": "vault/autopilot"}
        _halt = {"state": "HALTED", "mission_id": "m-rs"}
        pr, wt = _rs_repo("ok")
        _msg = ap.reconcile_stranded(dict(_rl, product=str(pr)), {"gen": "S5K"}, _halt, False)
        check("V-AP-STRANDED-MERGED-HOME", _msg.startswith("autopilot: bring S5K") and (pr / "ev" / "checkpoint_s5k.md").exists()
              and git(pr, "rev-parse", "HEAD") == git(wt, "rev-parse", "HEAD")
              and any(r["kind"] == "stranded_merged" for r in ap.ledger_rows()))
        check("V-AP-STRANDED-ONCE", ap.reconcile_stranded(dict(_rl, product=str(pr)), {"gen": "S5K"}, _halt, False) == "")
        pr, wt = _rs_repo("dry")
        check("V-AP-STRANDED-DRY-MOVES-NOTHING", ap.reconcile_stranded(dict(_rl, product=str(pr)), {"gen": "S5K"}, _halt,
              True).startswith("DRY ") and not (pr / "ev" / "checkpoint_s5k.md").exists())
        pr, wt = _rs_repo("beyond", product_extra="ev/peer.txt")
        check("V-AP-STRANDED-SKIPS-REAL-PRODUCT-WORK", ap.reconcile_stranded(dict(_rl, product=str(pr)), {"gen": "S5K"}, _halt,
              False).startswith("skip: the product moved") and not (pr / "ev" / "checkpoint_s5k.md").exists())
        pr, wt = _rs_repo("overlap", overlap=True)
        check("V-AP-STRANDED-SKIPS-OVERLAP", ap.reconcile_stranded(dict(_rl, product=str(pr)), {"gen": "S5K"}, _halt,
              False).startswith("skip: worktree-s4k and the product both touch") and not (pr / "ev" / "checkpoint_s5k.md").exists())
        pr, wt = _rs_repo("own", own_wt=True)
        check("V-AP-STRANDED-LEAVES-OWN-WORKTREE", ap.reconcile_stranded(dict(_rl, product=str(pr)), {"gen": "S5K"}, _halt,
              False) == "" and not (pr / "ev" / "checkpoint_s5k.md").exists())
        pr, wt = _rs_repo("grace")
        _hl = dict(_rl, product=str(pr), cwd=str(pr))
        _hst = {"lanes": {"RS": {"status": "RUNNING", "gen": "S5K", "mission": "m-rsgrace0000"}}}
        (tmp / "state" / "gsd-mission-m-rsgrace0000.json").write_text(json.dumps(
            {"mission_id": "m-rsgrace0000", "state": "RUNNING", "updated_at": 1.0,
             "reason": "launch held: cwd not aligned with work_dir (diverged): x"}))
        _keep_lt = ap.lane_tick
        ap.lane_tick = lambda st, lane, dry: None
        ap.tick_lane(_hst, _hl, False)
        ap.lane_tick = _keep_lt
        (tmp / "state" / "gsd-mission-m-rsgrace0000.json").unlink()
        check("V-AP-STRANDED-MERGE-STARTS-HELD-GRACE", (pr / "ev" / "checkpoint_s5k.md").exists()
              and float(_hst["lanes"]["RS"].get("held_grace_until") or 0) > __import__("time").time() + 3600)
        check("V-AP-STRANDED-DUE", ap.stranded_due(_halt) and ap.stranded_due(
            {"state": "RUNNING", "reason": "launch held: cwd not aligned with work_dir (diverged): x"})
              and not ap.stranded_due({"state": "RUNNING", "reason": "running"}) and not ap.stranded_due({}))
        # 2026-11-27 MKWLIB S483L: the worktree ff was refused by an untracked copy of the merged packet file
        pr, wt = _rs_repo("untracked-same")
        (wt / "vault" / "autopilot").mkdir(parents=True, exist_ok=True)
        (wt / "vault" / "autopilot" / "S5K-PHASES.md").write_text("p\n")  # byte-identical to the product's
        ap.reconcile_stranded(dict(_rl, product=str(pr)), {"gen": "S5K"}, _halt, False)
        _bk = list((ap.HOME / ap.STRANDED_BAK).glob("RS-*/vault/autopilot/S5K-PHASES.md"))
        check("V-AP-STRANDED-FF-MOVES-IDENTICAL-UNTRACKED", git(pr, "rev-parse", "HEAD") == git(wt, "rev-parse", "HEAD")
              and len(_bk) >= 1 and _bk[0].read_text() == "p\n"
              and any(r["kind"] == "stranded_merged" and r["worktree_ff"] is True for r in ap.ledger_rows()))
        pr, wt = _rs_repo("untracked-differs")
        (wt / "vault" / "autopilot").mkdir(parents=True, exist_ok=True)
        (wt / "vault" / "autopilot" / "S5K-PHASES.md").write_text("mine, not the product's\n")
        ap.reconcile_stranded(dict(_rl, product=str(pr)), {"gen": "S5K"}, _halt, False)
        check("V-AP-STRANDED-FF-KEEPS-DIFFERING-UNTRACKED", git(pr, "rev-parse", "HEAD") != git(wt, "rev-parse", "HEAD")
              and (wt / "vault" / "autopilot" / "S5K-PHASES.md").read_text() == "mine, not the product's\n")
        # round 8 (Owner 2026-11-26 "aumenta autonomia para que esto se hubiera solucionado solo", pane 31498a3e):
        # FIFA S392F held 'diverged' 7 h with its FINAL checkpoint written; FIFATC S383C held 'behind_dirty' 9.5 h
        _t8 = __import__("time").time()
        DIV8 = "launch held: cwd not aligned with work_dir (diverged): cwd a and work_dir b have diverged"
        BD8 = "launch held: cwd not aligned with work_dir (behind_dirty): cwd a is behind work_dir b"
        hs8, hl8 = {"lanes": {}}, {"status": "RUNNING", "gen": "S9H", "mission": "m-held0000001"}
        r8 = {"state": "RUNNING", "reason": DIV8, "updated_at": _t8 - 60}
        a1 = ap.held_age(hs8, hl8, "m-held0000001", r8, _t8)
        r8b = dict(r8, updated_at=_t8 + 3 * 3600 - 30)  # gsd_mission touched the record again
        a2 = ap.held_age(hs8, hl8, "m-held0000001", r8b, _t8 + 3 * 3600)
        check("V-AP-HELD-AGE-OWN-CLOCK", 50 <= a1 <= 70 and a2 >= 3 * 3600
              and ap.held_too_long(r8b, _t8 + 3 * 3600, age=a2) and not ap.held_too_long(r8b, _t8 + 3 * 3600))
        ap.held_age(hs8, hl8, "m-held0000001", dict(r8, reason="running"), _t8)
        check("V-AP-HELD-AGE-CLEARS", "held_seen" not in hl8)
        qf8 = tmp / "home" / "owner_queue.md"

        def q8():
            return qf8.read_text() if qf8.exists() else ""

        def _held_repo(tag, path="f.txt"):
            pr = mkrepo(f"evo_held_{tag}")
            (pr / "g.txt").write_text("g\n"); git(pr, "add", "-A"); git(pr, "commit", "-q", "-m", "g")
            b = git(pr, "rev-parse", "HEAD")
            wt = tmp / f"evo_heldwt_{tag}"
            git(pr, "worktree", "add", "-q", "-b", f"worktree-s9h-{tag}", str(wt))
            (wt / path).write_text("work\n"); git(wt, "add", "-A"); git(wt, "commit", "-q", "-m", "S9H work")
            return pr, wt, b, git(wt, "rev-parse", "HEAD")

        def _held_run(pr, wt, b, reason=BD8, ls=None):
            ls = ls or {"status": "RUNNING", "gen": "S9H", "base": b, "mission": "m-held0000002",
                        "held_seen": {"key": "m-held0000002:" + reason.split(":")[1].strip(), "since": 1.0}}
            out = ap.held_align({"lanes": {}}, {"name": "HL", "product": str(pr)}, ls, "m-held0000002",
                                {"state": "RUNNING", "reason": reason, "work_dir": str(wt)}, False)
            return out, ls
        qf8.unlink(missing_ok=True)
        pr, wt, b, h = _held_repo("ff")
        (pr / "g.txt").write_text("dirty, untouched by the branch\n")
        out, _ = _held_run(pr, wt, b)
        check("V-AP-HELD-ALIGN-FF-KEEPS-DIRTY", out == "ff" and git(pr, "rev-parse", "HEAD") == h
              and (pr / "g.txt").read_text().startswith("dirty") and (pr / "f.txt").exists()
              and any(r["kind"] == "held_align" and r.get("how") == "ff" for r in ledger()))
        pr, wt, b, h = _held_repo("ov", path="g.txt")
        (pr / "g.txt").write_text("dirty on the branch's own path\n")
        p0 = git(pr, "rev-parse", "HEAD")
        out, lso = _held_run(pr, wt, b)
        out_again, _ = _held_run(pr, wt, b, ls=lso)
        told = q8().count("uncommitted product changes touch")
        kept = (pr / "g.txt").read_text() == "dirty on the branch's own path\n" and git(pr, "rev-parse", "HEAD") == p0
        (pr / "g.txt").write_text("g\n")  # the obstacle is gone: a later tick aligns
        out_later, _ = _held_run(pr, wt, b, ls=lso)
        check("V-AP-HELD-ALIGN-FF-REFUSES-OVERLAP", out == "" and out_again == "" and told == 1 and kept
              and out_later == "ff" and git(pr, "rev-parse", "HEAD") == h)
        pr, wt, b, h = _held_repo("mg")
        (pr / "h.txt").write_text("product side\n"); git(pr, "add", "-A"); git(pr, "commit", "-q", "-m", "product side")
        out, _ = _held_run(pr, wt, b, reason=DIV8)
        ph = git(pr, "rev-parse", "HEAD")
        check("V-AP-HELD-ALIGN-MERGE-NO-SHARED", out == "merge"
              and len(git(pr, "rev-list", "--parents", "-n", "1", "HEAD").split()) == 3
              and git(wt, "rev-parse", "HEAD") == ph and (pr / "f.txt").exists() and (pr / "h.txt").exists())
        pr, wt, b, h = _held_repo("sh", path="g.txt")
        (pr / "g.txt").write_text("the product edits it too\n"); git(pr, "commit", "-q", "-am", "p")
        p0 = git(pr, "rev-parse", "HEAD")
        out, _ = _held_run(pr, wt, b, reason=DIV8)
        check("V-AP-HELD-ALIGN-MERGE-REFUSES-SHARED", out == "" and git(pr, "rev-parse", "HEAD") == p0
              and "both change" in q8())
        pr, wt, b, h = _held_repo("fx")
        fx = mkrepo("evo_held_foreign")
        (fx / "z.txt").write_text("z\n"); git(fx, "add", "-A"); git(fx, "commit", "-q", "-m", "z")
        p0 = git(pr, "rev-parse", "HEAD")
        out, _ = _held_run(pr, fx, b)
        check("V-AP-HELD-ALIGN-FOREIGN-TREE", out == "" and git(pr, "rev-parse", "HEAD") == p0)
        pf8 = mkrepo("evo_held_final")
        bf8 = git(pf8, "rev-parse", "HEAD")
        (pf8 / "ev").mkdir()
        (pf8 / "ev" / "checkpoint_s9h.md").write_text("CHECKPOINT_FINAL: false\n\nlater\nCHECKPOINT_FINAL: true\n")
        git(pf8, "add", "-A"); git(pf8, "commit", "-q", "-m", "S9H closeout")
        f1 = ap.held_final_checkpoint({"product": str(pf8)}, {"gen": "S9H", "base": bf8})
        f_other = ap.held_final_checkpoint({"product": str(pf8)}, {"gen": "S8H", "base": bf8})
        (pf8 / "ev" / "checkpoint_s9h.md").write_text("CHECKPOINT_FINAL: false\n"); git(pf8, "commit", "-q", "-am", "r")
        f2 = ap.held_final_checkpoint({"product": str(pf8)}, {"gen": "S9H", "base": bf8})
        check("V-AP-HELD-FINAL-CHECKPOINT", f1 == "ev/checkpoint_s9h.md" and f_other == "" and f2 == "")
        keep_m8 = ap.mission
        ap.mission = lambda mid: {"state": "RUNNING", "reason": DIV8}
        try:
            al_old = ap.build_alerts({"lanes": {"HL": {"status": "RUNNING", "mission": "m-held0000003", "held_seen": {
                "key": "m-held0000003:cwd", "since": _t8 - 3600}}}})
            al_new = ap.build_alerts({"lanes": {"HL": {"status": "RUNNING", "mission": "m-held0000003", "held_seen": {
                "key": "m-held0000003:cwd", "since": _t8 - 60}}}})
        finally:
            ap.mission = keep_m8
        check("V-AP-HELD-ALERTS", any(a["level"] == "held" and "HELD m-held0000003" in a["text"] for a in al_old)
              and not any(a["level"] == "held" for a in al_new))
    finally:
        ap.sh = keep_sh8
    # F4b (2026-11-16, S71F/S69T): a continuation fast-forwards the product to the halted branch head before arming;
    # diverged or dirty -> refused and the product untouched (real git, both poles)
    pr5 = mkrepo("evo_prod5")
    wt5 = tmp / "evo_wt5"
    git(pr5, "worktree", "add", "-q", "-b", "s9/work", str(wt5))
    (wt5 / "w.txt").write_text("w\n"); git(wt5, "add", "-A"); git(wt5, "commit", "-q", "-m", "work")
    h5 = git(wt5, "rev-parse", "HEAD")
    ok5, n5 = E.ff_to(str(pr5), h5)
    check("V-EVO-FF-TO-BRANCH", ok5 and git(pr5, "rev-parse", "HEAD") == h5 and (pr5 / "w.txt").exists())
    check("V-EVO-FF-TO-SAME-OK", E.ff_to(str(pr5), h5)[0] and not E.ff_to(str(pr5), None)[0])
    (wt5 / "x.txt").write_text("x\n"); git(wt5, "add", "-A"); git(wt5, "commit", "-q", "-m", "more")
    (pr5 / "p.txt").write_text("p\n"); git(pr5, "add", "-A"); git(pr5, "commit", "-q", "-m", "packet")
    hp5 = git(pr5, "rev-parse", "HEAD")
    ok6, n6 = E.ff_to(str(pr5), git(wt5, "rev-parse", "HEAD"))
    check("V-EVO-FF-TO-DIVERGED-REFUSED", not ok6 and "not a fast-forward" in n6 and git(pr5, "rev-parse", "HEAD") == hp5)
    pr6 = mkrepo("evo_prod6")
    wt6 = tmp / "evo_wt6"
    git(pr6, "worktree", "add", "-q", "-b", "s8/work", str(wt6))
    (wt6 / "a.txt").write_text("branch\n"); git(wt6, "add", "-A"); git(wt6, "commit", "-q", "-m", "work on a")
    (pr6 / "a.txt").write_text("dirty\n")
    hp6 = git(pr6, "rev-parse", "HEAD")
    ok7, n7 = E.ff_to(str(pr6), git(wt6, "rev-parse", "HEAD"))
    check("V-EVO-FF-TO-DIRTY-REFUSED", not ok7 and "tracked changes" in n7 and "a.txt" in n7
          and git(pr6, "rev-parse", "HEAD") == hp6 and (pr6 / "a.txt").read_text() == "dirty\n")
    # round 9 (FIFATC S383C, TENNIS S428T parked all night): a dirty file the branch never touches is kept, ff runs
    pr6b = mkrepo("evo_prod6b")
    wt6b = tmp / "evo_wt6b"
    git(pr6b, "worktree", "add", "-q", "-b", "s8b/work", str(wt6b))
    (wt6b / "w.txt").write_text("w\n"); git(wt6b, "add", "-A"); git(wt6b, "commit", "-q", "-m", "work")
    (pr6b / "a.txt").write_text("dirty\n")
    h6b = git(wt6b, "rev-parse", "HEAD")
    ok7b, n7b = E.ff_to(str(pr6b), h6b)
    check("V-EVO-FF-TO-DIRTY-DISJOINT-KEPT", ok7b and "1 uncommitted" in n7b and git(pr6b, "rev-parse", "HEAD") == h6b
          and (pr6b / "a.txt").read_text() == "dirty\n" and (pr6b / "w.txt").exists())
    # 2026-11-20 (Owner "go ahead", pane aa9f2e25): a divergence made only of factory-lane commits on other files is
    # merged; overlapping files or any non-factory commit is still refused, product untouched (real git, both poles)
    pr9 = mkrepo("evo_prod9")
    wt9 = tmp / "evo_wt9"
    git(pr9, "worktree", "add", "-q", "-b", "s10/work", str(wt9))
    (wt9 / "g.txt").write_text("g\n"); git(wt9, "add", "-A"); git(wt9, "commit", "-q", "-m", "gen work")
    (pr9 / "f.txt").write_text("f\n"); git(pr9, "add", "-A"); git(pr9, "commit", "-q", "-m", "factory F5: carve 3 x")
    h9, hp9 = git(wt9, "rev-parse", "HEAD"), git(pr9, "rev-parse", "HEAD")
    ok9, n9 = E.ff_to(str(pr9), h9)
    par9 = git(pr9, "log", "-1", "--format=%P").split()
    check("V-EVO-FF-TO-FACTORY-DIVERGED-MERGED", ok9 and "merged" in n9 and par9 == [hp9, h9]
          and (pr9 / "g.txt").exists() and (pr9 / "f.txt").exists())
    pr10 = mkrepo("evo_prod10")
    wt10 = tmp / "evo_wt10"
    git(pr10, "worktree", "add", "-q", "-b", "s11/work", str(wt10))
    (wt10 / "s.txt").write_text("gen\n"); git(wt10, "add", "-A"); git(wt10, "commit", "-q", "-m", "gen")
    (pr10 / "s.txt").write_text("fac\n"); git(pr10, "add", "-A"); git(pr10, "commit", "-q", "-m", "factory F5: carve 1")
    hp10 = git(pr10, "rev-parse", "HEAD")
    ok10, n10 = E.ff_to(str(pr10), git(wt10, "rev-parse", "HEAD"))
    check("V-EVO-FF-TO-FACTORY-OVERLAP-REFUSED", not ok10 and "same files" in n10 and git(pr10, "rev-parse", "HEAD") == hp10)
    check("V-EVO-FF-TO-NONFACTORY-STILL-REFUSED", not ok6 and "other than factory" in n6)
    pr11 = mkrepo("evo_prod11")
    wt11 = tmp / "evo_wt11"
    git(pr11, "worktree", "add", "-q", "-b", "s12/work", str(wt11))
    (wt11 / "ev").mkdir(); (wt11 / "ev" / "cp.md").write_text("checkpoint\n")
    git(wt11, "add", "-A"); git(wt11, "commit", "-q", "-m", "gen checkpoint")
    (pr11 / "f2.txt").write_text("f\n"); git(pr11, "add", "-A"); git(pr11, "commit", "-q", "-m", "factory F5: carve 2 y")
    how11, note11 = E.discover_checkpoint(str(pr11), "ev/cp.md")
    check("V-EVO-DISCOVER-MERGES-OVER-FACTORY", how11 == "FF" and (pr11 / "ev" / "cp.md").exists() and "merged" in note11)
    # 2026-11-28 (Owner "sí", pane abd48ae5; MKWLIB S563L, WIIPARTY S540W): the autopilot's own commits on the product
    # are merged like factory ones; the GSD state file both rewrite keeps the branch side; any other shared file, or
    # the kill switch, still refuses with the product untouched (real git, both poles)
    # --author, not -c user.name: the suite sets GIT_AUTHOR_* in the environment, which outranks git config
    MI = ("--author", "kobii-gex44-mission <mission@gex44.local>")

    def _self_fx(name, prod_files, wt_files, subject="S9L: re-entry closeout checkpoint"):
        pr = mkrepo(name)
        (pr / ".planning").mkdir()
        (pr / ".planning" / "STATE.md").write_text("s0\n")
        git(pr, "add", "-A"); git(pr, "commit", "-q", "-m", "c1")
        wt = tmp / (name + "_wt")
        git(pr, "worktree", "add", "-q", "-b", name + "/work", str(wt))
        for f, t in wt_files.items():
            (wt / f).write_text(t)
        git(wt, "add", "-A"); git(wt, "commit", "-q", "-m", "gen work")
        for f, t in prod_files.items():
            (pr / f).write_text(t)
        git(pr, "add", "-A"); git(pr, "commit", "-q", *MI, "-m", subject)
        return pr, git(wt, "rev-parse", "HEAD"), git(pr, "rev-parse", "HEAD")

    pr12, h12, hp12 = _self_fx("evo_self12", {"ev.md": "closeout\n"}, {"g.txt": "g\n"})
    ok12, n12 = E.ff_to(str(pr12), h12)
    check("V-EVO-FF-TO-SELF-DIVERGED-MERGED", ok12 and "merged" in n12 and "autopilot" in n12
          and git(pr12, "log", "-1", "--format=%P").split() == [hp12, h12]
          and (pr12 / "g.txt").exists() and (pr12 / "ev.md").exists())
    pr13, h13, hp13 = _self_fx("evo_self13", {".planning/STATE.md": "packet\n", "P.md": "p\n"},
                               {".planning/STATE.md": "worker\n", "w.txt": "w\n"},
                               subject="S9W: autopilot packet + archive previous milestone")
    ok13, n13 = E.ff_to(str(pr13), h13)
    check("V-EVO-FF-TO-SELF-STATE-CONFLICT-BRANCH-WINS", ok13 and "branch side kept" in n13
          and (pr13 / ".planning" / "STATE.md").read_text() == "worker\n" and (pr13 / "P.md").exists()
          and (pr13 / "w.txt").exists() and git(pr13, "log", "-1", "--format=%P").split() == [hp13, h13]
          and git(pr13, "status", "--porcelain", "--untracked-files=no") == "")
    pr14, h14, hp14 = _self_fx("evo_self14", {"a.txt": "prod\n"}, {"a.txt": "gen\n"})
    ok14, n14 = E.ff_to(str(pr14), h14)
    check("V-EVO-FF-TO-SELF-OVERLAP-REFUSED", not ok14 and "same files" in n14 and git(pr14, "rev-parse", "HEAD") == hp14
          and (pr14 / "a.txt").read_text() == "prod\n")
    pr15, h15, hp15 = _self_fx("evo_self15", {"ev.md": "closeout\n"}, {"g.txt": "g\n"})
    keep_off = E.SELF_MERGE_OFF
    E.SELF_MERGE_OFF = str(tmp / "evo_self15_OFF")
    Path(E.SELF_MERGE_OFF).write_text("")
    try:
        ok15, n15 = E.ff_to(str(pr15), h15)
    finally:
        Path(E.SELF_MERGE_OFF).unlink(missing_ok=True)
        E.SELF_MERGE_OFF = keep_off
    check("V-EVO-FF-TO-SELF-OFF-REFUSED", not ok15 and "other than factory" in n15 and git(pr15, "rev-parse", "HEAD") == hp15)
    # 2026-11-20 (Owner "yes, all for autonomy", pane aa9f2e25): a lane mid factory-apply is skipped, from both poles
    try:
        import fcntl
    except ImportError:
        fcntl = None
    if fcntl is not None:
        lf = open(ap.HOME / "factory-apply-ZZT.lock", "w")
        check("V-AP-FACTORY-APPLY-FREE-ADMITS", ap.factory_applying("ZZT") is False)
        fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
        check("V-AP-FACTORY-APPLY-HELD-SKIPS", ap.factory_applying("ZZT") is True)
        lf.close()
        check("V-AP-FACTORY-APPLY-RELEASED-ADMITS", ap.factory_applying("ZZT") is False)
        # review aa9f (MEDIUM): pin the skip in main() itself, not only the helper -- a held lane is not ticked, the
        # other lane is (a main() that ignores the helper, or skips everything, turns this red)
        lj, had = ap.HOME / "lanes.json", (ap.HOME / "lanes.json").exists()
        saved = lj.read_text() if had else None
        real_tick, real_turn, ticked = ap.lane_tick, ap.OWNER_TURN, []
        try:
            lj.write_text(json.dumps([{"name": "ZZT"}, {"name": "ZZU"}]))
            ap.lane_tick = lambda st, lane, dry: ticked.append(lane["name"])
            ap.OWNER_TURN = "test:2026-11-20T00:00:00.000Z"
            lf = open(ap.HOME / "factory-apply-ZZT.lock", "w")
            fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
            ap.main(["autopilot.py", "tick"])
            lf.close()
            check("V-AP-FACTORY-APPLY-MAIN-SKIPS-HELD-LANE", ticked == ["ZZU"])
        finally:
            ap.lane_tick, ap.OWNER_TURN = real_tick, real_turn
            if had:
                lj.write_text(saved)
            else:
                lj.unlink()
    return [n for n, ok in results if not ok]


def guarded(ap):
    try:
        return run_all(ap)
    except Exception as exc:  # noqa: BLE001 -- a crash under a mutant counts as red
        return [f"EXC {type(exc).__name__}: {exc}"]


fails = guarded(load())
for n, ok in results:
    print(("PASS " if ok else "FAIL ") + n)
print(f"{len(results) - len(fails)}/{len(results)}", fails if fails and fails[0].startswith("EXC") else "")


class _SameDir:
    @staticmethod
    def mkdtemp(prefix=""):
        return os.environ["AP_HOME"]


def _evo_copy(m, **attrs):
    """A private copy of evolve.py for one mutant (the shared module must never carry a mutation into the next run)."""
    spec = importlib.util.spec_from_file_location("evolve_mut", HERE / "evolve.py")
    e = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(e)
    for k, v in attrs.items():
        setattr(e, k, v(e) if callable(v) and k.startswith("_wrap_") is False and getattr(v, "_wrap", False) else v)
    m.evolve = e
    return e


def _evo_mut(**attrs):
    def f(m):
        e = _evo_copy(m)
        for k, v in attrs.items():
            setattr(e, k, v(e) if getattr(v, "_wrap", False) else v)
    return f


def _wrap(fn):
    fn._wrap = True
    return fn


def _git_unsafe(e):
    real = e._git

    def g(cwd, *args):
        if args[:1] == ("merge-base",) or args[:1] == ("status",):
            return 0, ""
        return real(cwd, *[a for a in args if a != "--ff-only"])
    return g


def _evo_copy_select(e, levers, lane, ls, product, graph, family_not=None, kind=None, repairs_for=None):
    return _SEL_ORIG(e)(levers, lane, ls, product, graph, None, kind, repairs_for)


def _SEL_ORIG(e):
    spec = importlib.util.spec_from_file_location("evolve_sel", HERE / "evolve.py")
    x = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(x)
    return x.select


def _ignore_extra(m):
    orig = m.policy_check
    m.policy_check = lambda ph, c, extra=(): orig(ph, c)


# mutation drill: disabling each guard must make the suite fail
def _worktree_unchecked(m):
    """The working-tree gate is reported as the HEAD blob, i.e. what runs is never compared with what was cited."""
    orig = m._git
    m._git = lambda p, *a: ((0, m._blob(p, "HEAD", a[-1]) or "") if a and a[0] == "hash-object" else orig(p, *a))


drill = {"policy_off": lambda m: setattr(m, "policy_check", lambda *a, **k: []),
         "policy_ignores_facts": _ignore_extra,
         "budget_off": lambda m: setattr(m, "budget_admits", lambda *a, **k: None),
         "fresh_any_word_is_count": lambda m: setattr(m, "FRESH_BUDGET_WORDS", frozenset()),
         "fresh_old_regex": lambda m: setattr(m, "FRESH_RE", __import__("re").compile(
             r"\bfresh\b[^.;]{0,30}?(\d[\d,]*(?:\.\d+)?)\s*([MmKk]\b)?()")),
         "blank_off": lambda m: setattr(m, "BLANK_STOP", 99),
         "profile_off": lambda m: setattr(m, "PROFILE_CONDITIONS", {}),
         "negation_off": lambda m: setattr(m, "NEGATION", __import__("re").compile(r"(?!x)x")),
         "trigger_negation_off": lambda m: setattr(m, "TRIGGER_NEGATED", __import__("re").compile(r"(?!x)x")),
         "hold_residual_ignored": lambda m: setattr(m, "hold_checkpoint", lambda h: h.get("evidence") or ""),
         "trigger_negation_all": lambda m: setattr(m, "TRIGGER_NEGATED", __import__("re").compile(r"")),
         "drift_off": lambda m: setattr(m, "packet_phase_drift", lambda *a: None),
         "agree_unchecked": lambda m: setattr(m, "agree_supported", lambda v, prior=None: True),
         "protected_off": lambda m: setattr(m, "protected_check", lambda lane: None),
         "topup_ignores_certificates": lambda m: setattr(m, "certified_since", lambda p, b: True),
         "topup_unbounded": lambda m: setattr(m, "MAX_TOPUPS", 99),
         "topup_never": lambda m: setattr(m, "cost_topup", lambda *a, **k: None),
         "breaker_never_replans": lambda m: setattr(m, "breaker_replan", lambda *a, **k: None),
         "breaker_uncapped": lambda m: setattr(m, "BREAKER_REPLAN_MAX", 10**9),
         "tick_never_recovers": lambda m: setattr(m, "recover_interrupted_tick", lambda st, ln, ls: ls.pop("tick_open", None)),
         "sha_checkpoint_ignored": lambda m: setattr(m, "checkpoint_from_sha", lambda p, h, b: ""),
         "sha_checkpoint_needs_head": lambda m: setattr(m, "checkpoint_from_sha", (lambda real: lambda p, h, b: (
             real(p, h, b) if any(m.in_window(p, b, x) for x in (h.get("evidence"), h.get("residual")) if x) else ""))(
             m.checkpoint_from_sha)),
         "sha_checkpoint_any_window": lambda m: setattr(m, "checkpoint_from_sha", (lambda real: lambda p, h, b: real(
             p, h, m._git(p, "rev-list", "--max-parents=0", "HEAD")[1].strip()[:40]))(m.checkpoint_from_sha)),
         "nopath_parks_at_once": lambda m: setattr(m, "NOPATH_WAIT_S", 0),
         "nopath_waits_forever": lambda m: setattr(m, "NOPATH_WAIT_S", 10 ** 9),
         "held_replan_never": lambda m: setattr(m, "HELD_REPLAN_S", 10 ** 9),
         "held_replan_immediate": lambda m: setattr(m, "HELD_REPLAN_S", 0),
         "watchdog_off": lambda m: setattr(m, "WATCHDOG_S", 10 ** 9),
         "watchdog_immediate": lambda m: setattr(m, "WATCHDOG_S", 0),
         "watchdog_repeats": lambda m: setattr(m, "watchdog", (lambda real: lambda st, lane, ls: (
             (ls.get("wd") or {}).pop("told", None), real(st, lane, ls))[1])(m.watchdog)),
         "alerts_omit_parked": lambda m: setattr(m, "ALERT_STATUSES", ()),
         "answer_ignored": lambda m: setattr(m, "take_answers", lambda st, names: 0),
         "answer_retaken": lambda m: setattr(m, "take_answers", (lambda real: lambda st, names: (
             st.pop("answers_seen", None), real(st, names))[1])(m.take_answers)),
         "answer_keeps_park": lambda m: setattr(m, "take_answers", (lambda real: lambda st, names: (
             lambda keep: (real(st, names), [st["lanes"][k].update(v) for k, v in keep.items()])[0])(
             {k: {"status": v.get("status"), "judged_for": v.get("judged_for")} for k, v in (st.get("lanes") or {}).items()}))(
             m.take_answers)),
         "ruling_not_in_prompt": lambda m: setattr(m, "rulings_block", lambda name: ""),
         "ruling_redelivered": lambda m: setattr(m, "deliver_rulings", (lambda real: lambda ln, ls, dry: (
             [r.pop("delivered", None) for r in ls.get("owner_rulings") or []], real(ln, ls, dry))[1])(m.deliver_rulings)),
         "ruling_delivered_dry": lambda m: setattr(m, "deliver_rulings", (lambda real: lambda ln, ls, dry: real(
             ln, ls, False))(m.deliver_rulings)),
         "question_alert_off": lambda m: setattr(m, "open_question", lambda ls, rec: ""),
         "stranded_never": lambda m: setattr(m, "reconcile_stranded", lambda lane, ls, rec, dry: ""),
         "stranded_any_product": lambda m: setattr(m, "_diff_paths", (lambda real: lambda p, a, b: (
             [] if b == "HEAD" else real(p, a, b)))(m._diff_paths)),
         "stranded_ignores_overlap": lambda m: setattr(m, "_diff_paths", (lambda real: lambda p, a, b: (
             [x for x in (real(p, a, b) or []) if not x.startswith(".planning/")] if b != "HEAD" else real(p, a, b)))(
             m._diff_paths)),
         "stranded_dry_merges": lambda m: setattr(m, "reconcile_stranded", (lambda real: lambda lane, ls, rec, dry: real(
             lane, ls, rec, False))(m.reconcile_stranded)),
         "stranded_due_never": lambda m: setattr(m, "stranded_due", lambda rec: False),
         "stranded_no_held_grace": lambda m: setattr(m, "HELD_REPLAN_S", 0),
         "stranded_no_worktree_ff": lambda m: setattr(m, "_git", (lambda real: lambda p, *a: (
             (0, "") if a[:2] == ("merge", "--ff-only") else real(p, *a)))(m._git)),
         "question_never_quiet": lambda m: setattr(m, "open_question", (lambda real: lambda ls, rec: real({}, rec))(
             m.open_question)),
         "disk_guard_off": lambda m: setattr(m, "disk_admits", lambda: None),
         "disk_guard_always": lambda m: setattr(m, "disk_admits", lambda: "disk 0G free < floor 20G"),
         "sweep_any_prefix": lambda m: setattr(m, "OWN_TMP_RE", m.re.compile(r".")),
         "sweep_any_age": lambda m: setattr(m, "TMP_SWEEP_AGE_S", 0),
         "match_snapshot_corrupt_crashes": lambda m: setattr(m, "read_snap", lambda snap, ln: (
             set(m.json.loads(snap.read_text())) if snap.exists() else None)),
         "topup_progress_ignored": lambda m: setattr(m, "progressed_since", lambda *a: None),
         "topup_progress_any": lambda m: setattr(m, "progressed_since", lambda *a: "x"),
         "topup_fingerprint_unchecked": lambda m: setattr(m, "progressed_since", lambda p, ls, rec: (
             "x" if m.branch_commits(p, ls.get("topup_head") or ls.get("base"), m.gen_head(rec)) else None)),
         "topup_progress_not_reset": lambda m: setattr(m, "progressed_since", lambda p, ls, rec: (
             "x" if m.branch_commits(p, ls.get("base"), m.gen_head(rec))
             and float((rec.get("cost_mark") or {}).get("at") or 0) > 0 else None)),
         "branch_commits_always": lambda m: setattr(m, "branch_commits", lambda *a: 1),
         "age_ignored": lambda m: setattr(m, "AGE_MIN_H", -1.0),
         "age_always": lambda m: setattr(m, "AGE_MIN_H", 99.0),
         "hold_sha_as_path": lambda m: setattr(m, "hold_checkpoint", lambda h: h.get("evidence") or h.get("residual") or ""),
         "autoext_unbounded": lambda m: setattr(m.evolve, "consume_extension", (lambda f: lambda ls, why, now=None: (
             ls.get("auto_extend", {}).update(max=10 ** 6) or f(ls, why, now)) if isinstance(ls.get("auto_extend"), dict)
             else 0)(m.evolve.consume_extension)),
         "autoext_research_no_raise": lambda m: setattr(m, "AUTO_EXT_TRANCHE", 0) or setattr(
             m, "extend_research_if_spent", (lambda f: lambda n, ls: f(n, dict(ls)) and False)(m.extend_research_if_spent)),
         "autoext_stop_still_stops": lambda m: setattr(m, "extend_after_stop", lambda *a: False),
         "hold_reason_ignored":lambda m: setattr(m, "CKPT_NAME_RE", m.re.compile(r"(?!x)x")),
         "kept_checkpoint_ignored":lambda m: setattr(m, "resumable_plan", (lambda f: lambda ls, key: (
             lambda p: dict(p, checkpoint=None) if p else p)(f(ls, key)))(m.resumable_plan)),
         "hold_at_sha_as_path":lambda m: setattr(m, "PATH_AT_SHA_RE", m.re.compile(r"(?!x)x")),
         "halt_never_continues": lambda m: setattr(m, "continue_halted", lambda *a: False),
         "halt_continues_forever": lambda m: setattr(m, "continue_halted", (lambda real: lambda st, lane, ls, *a: (
             ls.pop("continued_from", None), real(st, lane, ls, *a))[1])(m.continue_halted)),
         "evo_worktree_path_trusted": _evo_mut(worktree_rel=lambda p, c: None),
         "replan_off": lambda m: setattr(m, "POLICY_REPLANS", 0),
         "replan_blind": lambda m: setattr(m, "replan_feedback", lambda bad, off=None: ""),
         "unpark_rejudges": lambda m: setattr(m, "resumable_plan", lambda ls, key: None),
         "resume_any_hold": lambda m: setattr(m, "resumable_plan", lambda ls, key: ls.get("pending_plan")),
         "reserve_zero": lambda m: setattr(m, "CALL_RESERVE", 0),
         "prior_ignored": lambda m: setattr(m, "PRIOR_AUTHORITY", ()),
         "off_guard_removed": lambda m: setattr(m, "killed", lambda: False),
         "dry_writes_real": lambda m: setattr(m, "tempfile", _SameDir),
         "tranche_not_released": lambda m: setattr(m, "UNLOCKED_CAP", 285_261_779),
         "total_not_raised": lambda m: setattr(m, "TOTAL_CAP", 400_000_000),
         "envelope_ignored": lambda m: setattr(m, "envelope_admits", lambda *a: None),
         "info_park_off": lambda m: setattr(m, "INFO_PARK", 99),
         "no_conversion_park_off": lambda m: setattr(m, "NO_CONVERSION_PARK", 99),
         "data_allowlist_off": lambda m: setattr(m, "DATA", __import__("re").compile(r".")),
         "window_off": lambda m: setattr(m, "in_window", lambda p, b, c: bool(m._sha(p, c))),
         "cert_whole_file": lambda m: setattr(m, "verify_cert", lambda v, p, b=None, lane=None: (
             True if (v.get("new_canonical_certs") or 0) > 0 and v.get("cert_receipts") and sum(
                 m._git(p, "show", f"{r['commit']}:{r['path']}")[1].count("CERTIFIED") for r in v["cert_receipts"])
             >= v["new_canonical_certs"] else None)),
         "worktree_gate_unchecked": _worktree_unchecked,
         "ancestry_trusted": lambda m: setattr(m, "verify_information", lambda v, p, b=None, lane=None: (
             True if isinstance(v.get("information"), dict) else None)),
         "cert_count_trusted": lambda m: setattr(m, "verify_cert", lambda v, p, b=None, lane=None: (
             True if (v.get("new_canonical_certs") or 0) > 0 else None)),
         "counters_trusted": lambda m: setattr(m, "counters_ok", lambda *a: None),
         "counters_base_registry_ignored": lambda m: setattr(m, "_json_at", (lambda real: lambda p, ref, path: (
             None if str(ref) == CREPO["b0"] else real(p, ref, path)))(m._json_at)),
         "capability_trusted": lambda m: setattr(m, "verify_capability", lambda v, p, b=None, lane=None: (
             True if v.get("validated_capability") is True else None)),
         "evo_instrument_fail_as_none": _evo_mut(classify=lambda cls, instr: cls),
         "evo_same_family_allowed": _evo_mut(select=_wrap(lambda e: (lambda *a, **k: _evo_copy_select(e, *a, **k)))),
         "evo_no_packet_check": _evo_mut(packet_problems=lambda *a, **k: []),
         "evo_lane_cap_ignored": _evo_mut(lane_research_cap=lambda ls: 100_000_000),
         "evo_research_never_stops": _evo_mut(RESEARCH_FAIL_STOP=99),
         "evo_repair_unbounded": _evo_mut(MAX_REPAIR=99),
         "evo_owner_resume_ignored": _evo_mut(OWNER_RESUME="zzz_never_set"),
         "evo_owner_design_ignored": _evo_mut(OWNER_DESIGN="zzz_never_set"),
         "evo_match_not_conversion": _evo_mut(CONVERSIONS=("CERT", "CAPABILITY")),
         "match_off": lambda m: setattr(m, "verify_match", lambda lane, product, notes: None),
         "match_ignores_regressions": lambda m: setattr(m, "match_lost", lambda old, cur: []),
         "owner_questions_dropped": lambda m: setattr(m, "OWNER_Q", __import__("re").compile("zzz_never_matches")),
         "owner_question_negations_kept": lambda m: setattr(m, "OWNER_Q_NOT", __import__("re").compile("zzz_never")),
         "match_build_dirt_kept": lambda m: setattr(m, "_tracked_dirty", lambda product: None),
         "superseded_never_admitted": lambda m: setattr(m, "_superseded", lambda g, n, prior=None: False),
         "superseded_any_count": lambda m: setattr(m, "_superseded", lambda g, n, prior=None: (
             type(g.get("rc")) is int and g["rc"] != 0 and g.get("superseded_by_certs") is not None)),
         "superseded_unchecked": lambda m: setattr(m, "superseded_ok", lambda v, p, b, prior=None, lane=None: None),
         "halt_waiting_not_resumed": lambda m: setattr(m, "halt_resumable", lambda ls, mid: ls.get("status") == "RUNNING"),
         "halt_any_waiting_resumed": lambda m: setattr(m, "halt_resumable", lambda ls, mid: (
             ls.get("status") in ("RUNNING", "WAITING"))),
         "terminal_checkpoint_ignored": lambda m: setattr(m, "terminal_checkpoint", lambda ls, p, rec: ""),
         "terminal_gen_head_only": lambda m: setattr(m, "terminal_checkpoint", lambda ls, p, rec: m.checkpoint_from_branch(
             p, ls.get("base"), m.gen_head(rec))),
         "own_gate_never_admitted": lambda m: setattr(m, "_gate_age_ok", (lambda real: lambda g, p, b, receipts=None: real(
             g, p, b, None))(m._gate_age_ok)),
         "own_gate_any_age": lambda m: setattr(m, "_gate_age_ok", lambda g, p, b, receipts=None: bool(m._gate_path(g))),
         "match_supersede_off": lambda m: setattr(m, "_superseded_m", lambda g, prior=None: False),
         "match_supersede_prior_ignored": lambda m: setattr(m, "_superseded_m", (lambda real: lambda g, prior=None: real(
             g, None))(m._superseded_m)),
         "match_new_moves_nothing": lambda m: setattr(m, "match_new", lambda lane, p: (0, None)),
         "superseded_must_be_all_certs": lambda m: setattr(m, "_superseded", lambda g, n, prior=None: (
             type(g.get("rc")) is int and g["rc"] != 0 and type(g.get("superseded_by_certs")) is int and type(n) is int
             and n > 0 and g["superseded_by_certs"] == n + int((prior or {}).get(m._gate_path(g)) or 0))),
         "superseded_any_gate_age": lambda m: setattr(m, "GATE_PATH", __import__("re").compile(r"(?!x)x|^")),
         "excluded_unchecked": lambda m: setattr(m, "excluded_ok", lambda v, p, b: None),
         "prered_unchecked": lambda m: setattr(m, "pre_existing_ok", lambda v, p, b, runner=None: None),
         "prered_never_admitted": lambda m: setattr(m, "_pre_red", lambda g: False),
         "prered_inputs_not_copied": lambda m: setattr(m, "_untracked_inputs", lambda p: []),
         "prered_timeout_counts": lambda m: setattr(m, "TIMEOUT_RCS", ()),
         "owner_exclusion_any_checkpoint": lambda m: setattr(m, "owner_exclusion_text", (lambda real: lambda ls, ck: real(
             ls, str((ls.get("owner_excluded") or {}).get("checkpoint") or "")))(m.owner_exclusion_text)),
         "prered_base_rc_ignored": lambda m: setattr(m, "_rc_consistent", lambda rb, rh, j: j in m.TIMEOUT_RCS or j == rh),
         "standing_exclusion_untold": lambda m: setattr(m, "owner_exclusion_text", (lambda real: lambda ls, ck: real(
             {k: v for k, v in ls.items() if k != "owner_excluded_standing"}, ck))(m.owner_exclusion_text)),
         "standing_exclusion_not_moved": lambda m: setattr(m, "apply_standing_exclusion", lambda v, ls: []),
         "unfinished_never_continued": lambda m: setattr(m, "UNFINISHED_MAX", 0),
         "unfinished_unbounded": lambda m: setattr(m, "UNFINISHED_MAX", 99),
         "unfinished_any_inconclusive": lambda m: setattr(m, "continue_unfinished", (lambda real: (
             lambda st, lane, ls, key, ck, prod, v, dry: real(st, lane, ls, key, ck, prod, dict(v, checkpoint_final=False),
                                                              dry)))(m.continue_unfinished)),
         "superseded_prior_ignored": lambda m: setattr(m, "_superseded", (lambda real: lambda g, n, prior=None: real(
             g, n, None))(m._superseded)),
         "superseded_not_recorded": lambda m: setattr(m, "superseded_record", lambda v, prior=None: dict(prior or {})),
         "budget_wait_drops_judgment": lambda m: setattr(m, "BUDGET_WAIT_KEEPS_JUDGMENT", False),
         "pool_floor_never_booked": lambda m: setattr(m, "book_pool_floor_halt", lambda lane, ck, prod: 0),
         "notfinal_first_declaration_wins": lambda m: setattr(m, "FINAL_DECL_RE", m.NOT_FINAL_RE),
         "settle_never_corrects": lambda m: setattr(m, "spend_correction", lambda rows, mi, g, s: 0),
         "j0_trusts_declared": lambda m: setattr(m, "count_via_tool", lambda prod, ref, tool, name, runner=None: (
             4, 24, "ok")),
         "j0_ignores_protected": lambda m: setattr(m, "protected_check", lambda lane: None),
         "j0_shadow_rebooks": lambda m: setattr(m, "ledger_rows", (lambda real: lambda: [
             r for r in real() if r.get("kind") != "j0_shadow"])(m.ledger_rows)),
         "prearm_never_called": lambda m: setattr(m, "prearm_shadow", lambda *a, **k: None),
         "slim_any_profile": lambda m: setattr(m, "worker_profile", lambda lane, rows=None: lane.get("worker_profile")),
         "slim_never_set": lambda m: setattr(m, "worker_profile", lambda lane, rows=None: None),
         "slim_pilot_unbounded": lambda m: setattr(m, "SLIM_PILOT_MAX", 99),
         "slim_command_unchanged": lambda m: setattr(m, "SLIM_LOOP", "Then run /gsd-autonomous on the milestone."),
         "owner_escrow_kept": lambda m: setattr(m, "ESCROW_MISSION_KINDS", ("auto_topup",)),
         "stranded_ignores_live": lambda m: setattr(m, "stranded", (lambda real: lambda rows, sf, live: real(
             rows, sf, set()))(m.stranded)),
         "stranded_resettles": lambda m: setattr(m, "SETTLED_KINDS", ("generation_closed",)),
         "release_from_authority": lambda m: setattr(m, "reservation_release", (lambda real: (
             lambda rows, mission, gen, a, s: real(list(rows) + [{"ts": -1.0, "kind": "arm_reserve", "gen": gen,
                                                                  "tokens": 10 ** 12}], mission, gen, a, s)))(
             m.reservation_release)),
         "pool_floor_rebooks": lambda m: setattr(m, "ledger_rows", (lambda real: lambda: [
             r for r in real() if r.get("kind") != "pool_floor_halt"])(m.ledger_rows)),
         "budget_wait_resume_calls": lambda m: setattr(m, "resume_wait", lambda pend: None),
         "policy_refusal_parks_at_once": lambda m: setattr(m, "POLICY_RETRY_TICKS", 0),
         "policy_retry_forever": lambda m: setattr(m, "POLICY_RETRY_TICKS", 99),
         "evo_owner_lever_ignored": _evo_mut(owner_lever=lambda *a, **k: None),
         "evo_synth_off": _evo_mut(synthesize=lambda *a, **k: (None, "off")),
         "evo_synth_admits_anything": _evo_mut(synth_problems=lambda *a, **k: []),
         "evo_synth_unbounded": _evo_mut(SYNTH_MAX=99),
         "evo_escape_unbounded": _evo_mut(ESCAPE_MAX=99),
         "evo_escape_ignores_room": _evo_mut(lane_research_cap=lambda ls: 10 ** 15),
         "evo_escape_no_novelty": _evo_mut(escape_problems=_wrap(lambda e: (lambda real: (
             lambda text, known: [b for b in real(text, known) if "not tried before" not in b]))(e.escape_problems))),
         "evo_escape_limits_ignored": _evo_mut(escape_review=lambda *a, **k: (None, None)),
         "evo_escape_funnel_file_ignored": _evo_mut(escape_funnel_stages=lambda *a, **k: 0),
         "evo_escape_funnel_file_any": _evo_mut(escape_funnel_stages=lambda *a, **k: 9),
         "evo_escape_reopen_clause_off": _evo_mut(_ESC_REOPEN_IN_LIMITS=re.compile(r"(?!x)x")),
         "evo_escape_reopen_anything": _evo_mut(escape_reopen=lambda ln: ["anything"]),
         "evo_escape_family_lead_off": _evo_mut(_ESC_FAMILY_LEAD=re.compile(r"(?!x)x")),
         "evo_escape_family_colon_off": _evo_mut(_ESC_FAMILY=re.compile(r"\bfamily\s+([A-Z][A-Z0-9_]{2,})\b")),
         "research_credit_off": lambda m: setattr(m, "credit_research", lambda *a, **k: 0),
         "research_booked_unbounded": lambda m: setattr(m, "RESEARCH_BOOKED_KEEP", 10 ** 6),
         "evo_synth_residual_unchecked": _evo_mut(synthesize=_wrap(lambda e: (lambda real: (
             lambda levers, lane, ls, product, family, designer, residual: real(
                 levers, lane, ls, product, family, designer, None)))(e.synthesize))),
         "synth_not_persisted": lambda m: setattr(m, "persist_designed", lambda *a, **k: None),
         "halt_continues_owner_close": lambda m: setattr(m, "owner_closed", lambda rec: False),
         "hold_sha_path_ignored": lambda m: setattr(m, "SHA_PATH_RE", __import__("re").compile(r"(?!x)x")),
         "halt_once_spent_before_arm": lambda m: setattr(m, "continue_halted", (lambda real: lambda st, lane, ls, mid, *a: (
             real(st, lane, ls, mid, *a), ls.__setitem__("continued_from", mid))[0])(m.continue_halted)),
         "evo_ff_to_always_ok": _evo_mut(ff_to=lambda p, h, d=False: (True, "x")),
         "designer_no_redesign": lambda m: setattr(m, "lever_designer", lambda lane, ck, prod: (
             lambda fam: m.design_lever(lane, ck, prod, fam))),
         "hold_freeform_ignored": lambda m: setattr(m, "PATH_IN_TEXT_RE", __import__("re").compile(r"(?!x)x")),
         "nopath_never_found": lambda m: setattr(m, "checkpoint_from_branch", lambda p, b, h: ""),
         "nopath_any_window": lambda m: setattr(m, "checkpoint_from_branch", (lambda real: lambda p, b, h: (
             real(p, b, h) or (real(p, m._git(p, "rev-list", "--max-parents=0", str(h))[1].strip()[:40], h)
                               if h else "")))(m.checkpoint_from_branch)),
         "evo_branches_ignored": _evo_mut(_branch_heads=lambda p: []),
         "held_notice_never": lambda m: setattr(m, "HELD_NOTICE_S", 10 ** 9),
         "held_notice_immediate": lambda m: setattr(m, "HELD_NOTICE_S", 0),
         "running_watch_off": lambda m: setattr(m, "running_watch", lambda *a, **k: None),
         "running_watch_repeats": lambda m: setattr(m, "running_watch", (lambda real: lambda st, lane, ls, *a, **k: (
             ls.pop("age_ext_for", None), ls.pop("held_notice", None), real(st, lane, ls, *a, **k))[2])(m.running_watch)),
         "held_age_trusts_updated_at": lambda m: setattr(m, "held_age", lambda st, ls, mid, rec, now=None: 0.0),
         "held_align_never": lambda m: setattr(m, "held_align", lambda *a, **k: ""),
         "held_align_ignores_dirty": lambda m: setattr(m, "_diff_paths", lambda product, a, b: []),
         "held_final_ignores_decl": lambda m: setattr(m, "_declares_final", lambda product, ref, path: True),
         "held_repair_never": lambda m: setattr(m, "HELD_REPAIR_S", 10 ** 9),
         "held_alert_off": lambda m: setattr(m, "build_alerts", (lambda real: lambda st: [
             a for a in real(st) if a.get("level") != "held"])(m.build_alerts)),
         "age_defer_off": lambda m: setattr(m, "AGE_DEFER_SPENT", 99.0),
         "age_defer_always": lambda m: setattr(m, "AGE_DEFER_SPENT", 0.0),
         "evo_repair_key_free_text": _evo_mut(instrument_key=lambda n: n),
         "evo_repair_any_instrument": _evo_mut(repair_admits=lambda x, f: True),
         "evo_repair_no_in_place": _evo_mut(repair_in_place=lambda *a, **k: None),
         "evo_selection_evidence_blank": _evo_mut(selection_evidence=lambda lv, g: {"prior": 0.0, "edges": []} if lv else None),
         "evo_selection_evidence_claims_edge": _evo_mut(selection_evidence=lambda lv, g: (
             {"prior": 1.0, "edges": [[b, lv["id"], 1.0] for b in lv.get("blockers", [])]} if lv else None)),
         "evo_pivot_rule_bypassed": _evo_mut(_pivot=lambda *a, **k: {"action": "pivot", "streak": 1, "why": "bypass"}),
         "evo_budget_resume_always": _evo_mut(budget_resume=lambda ls, why: ls.get("status") == "PARKED"),
         "evo_budget_never_resumes": _evo_mut(budget_resume=lambda ls, why: False),
         "gen_head_unbound_none": lambda m: setattr(m, "gen_head", (lambda real: lambda rec: (
             real(rec) if rec.get("binding") else None))(m.gen_head)),
         "evo_unsafe_merge": _evo_mut(_git=_wrap(_git_unsafe)),
         "arm_no_git_ident_check": lambda m: setattr(m, "git_ident_ok", lambda cwd: True),
         "arm_commit_rc_ignored": lambda m: setattr(m, "arm_commit", (lambda real: lambda *a, **k: (
             real(*a, **k), "")[1])(m.arm_commit)),
         "arm_adds_missing_archive": lambda m: setattr(m, "arm_commit", (lambda real: lambda cwd, paths, msg, dry: real(
             cwd, [".planning/milestones/x-archived-0"] + [p for p in paths if "archived" not in p], msg, dry))(
             m.arm_commit))}
try:  # review aa9f (MEDIUM): the factory-apply checks need fcntl; without it this mutant would survive by design
    import fcntl as _fcntl  # noqa: F401
    drill["factory_apply_ignored"] = lambda m: setattr(m, "factory_applying", lambda name: False)
    drill["factory_apply_skips_all"] = lambda m: setattr(m, "factory_applying", lambda name: True)
except ImportError:
    pass
# Owner 2026-11-20 ("go ahead", pane aa9f2e25): merge over factory-only divergence, each guard has its mutant
drill["ff_merge_any_divergence"] = _evo_mut(_factory_only=lambda product, base: True)
drill["ff_merge_never"] = _evo_mut(_factory_only=lambda product, base: False)
drill["ff_merge_ignores_overlap"] = _evo_mut(_overlap=lambda product, base, head: [])
# Owner 2026-11-28 ("sí", pane abd48ae5): merge over autopilot commits and the bounded close retry, each guard a mutant
drill["self_merge_never"] = _evo_mut(_self_only=lambda product, base: False)
drill["self_merge_any_divergence"] = _evo_mut(_self_only=lambda product, base: True)
drill["self_merge_author_unmatched"] = _evo_mut(MISSION_AUTHOR="")
drill["self_state_any_path"] = _evo_mut(_self_resolvable=lambda path: True)
drill["self_state_never_kept"] = _evo_mut(_keep_branch_state=lambda product, ident: [])
drill["close_retry_never"] = lambda m: setattr(m, "close_retry", lambda *a, **k: None)
drill["close_retry_any_stop"] = lambda m: setattr(m, "autopilot_stop", lambda hold: str((hold or {}).get("reason") or ""))
drill["close_retry_unbounded"] = lambda m: setattr(m, "CLOSE_RETRY_MAX", 10 ** 6)
# round 9 (Owner 2026-11-27 "subele el nivel de autonomia brutalmente", pane 31498a3e)
drill["ff_dirty_ignores_overlap"] = _evo_mut(_dirty_overlap=lambda product, cur, head: ([], []))
drill["ff_dirty_refuses_all"] = _evo_mut(_dirty_overlap=lambda product, cur, head: (["x"], ["x"]))
drill["branch_retry_never"] = lambda m: setattr(m, "branch_retry_due", lambda ls: False)
drill["branch_retry_ignores_clock"] = lambda m: setattr(m, "branch_retry_due", lambda ls: (
    ls.get("status") == "PARKED" and ls.get("park_kind") == "branch"))
drill["branch_retry_no_spacing"] = lambda m: setattr(m, "BRANCH_RETRY_S", 0)
drill["auto_rule_off"] = lambda m: setattr(m, "auto_rule", lambda *a, **k: 0)
drill["auto_rule_approves_any"] = lambda m: setattr(m, "worktree_safe_cmd", lambda cmd, product: (True, ""))
drill["auto_rule_ignores_deny"] = lambda m: setattr(m, "AUTO_RULE_DENY_RE", __import__("re").compile(r"(?!x)x"))
drill["auto_rule_immediate"] = lambda m: setattr(m, "AUTO_RULE_S", 0)
drill["auto_rule_repeats"] = lambda m: setattr(m, "auto_rule", (lambda real: lambda st, lanes, now=None: (
    [ls.pop("auto_ruled", None) for ls in (st.get("lanes") or {}).values()], real(st, lanes, now))[1])(m.auto_rule))
# round 10 (KSR S441K): the control repo's committed residual is judged; never an uncommitted or product-shadowed one
drill["control_checkpoint_never"] = lambda m: setattr(m, "control_checkpoint", lambda lane, product, ck: ck)
drill["control_checkpoint_uncommitted"] = lambda m: setattr(m, "control_checkpoint", lambda lane, product, ck: (
    os.path.join(lane["cwd"], ck) if ck and not os.path.isabs(ck) and lane.get("cwd") != product
    and os.path.exists(os.path.join(lane["cwd"], ck)) else ck))
# Owner 2026-11-21 ("figure out ways before parking themselves", pane 3581ade8): design before every park, each guard
drill["evo_pivot_refusal_parks"] = _evo_mut(plateau=_wrap(lambda e: (lambda real: (
    lambda ls, levers, lane, product, graph, family, ed, designer=None, residual=None: (
        {"action": "park", "why": "pivot rule: refused"}
        if e._pivot(ls, family, ed, "METHOD_PLATEAU", "x").get("action") != "pivot"
        else real(ls, levers, lane, product, graph, family, ed, designer, residual))))(e.plateau)))
drill["judge_park_never_designs"] = lambda m: setattr(m, "design_before_park", lambda *a: a[8])
drill["judge_design_protected_ignored"] = lambda m: setattr(m, "design_before_park", (lambda real: (
    lambda st, lane, ls, key, ck, prod, v, pbad, why, dry: real(
        st, lane, ls, key, ck, prod, {k: x for k, x in v.items() if k != "protected_ok"}, None, why, dry)))(
    m.design_before_park))
drill["design_snap_empty"] = lambda m: setattr(m, "design_snap", lambda ls: {})
drill["prered_base_is_lane_base"] = lambda m: setattr(m, "prered_base", lambda ls: ls.get("base"))
drill["judge_design_on_failed_call"] = lambda m: setattr(m, "design_before_park", (lambda real: (
    lambda st, lane, ls, key, ck, prod, v, pbad, why, dry: real(
        st, lane, ls, key, ck, prod, {k: x for k, x in v.items() if k != "_judge_failed"}, pbad, why, dry)))(
    m.design_before_park))
# adaptive generation envelopes (Owner 2026-11-27 "Yes, x2", pane 1dd4b8cf)
drill["grow_never"] = lambda m: setattr(m, "starved_target", lambda *a: None)
drill["grow_ignores_spend"] = lambda m: setattr(m, "STARVED_SHARE", 0.0)
drill["grow_unbounded"] = lambda m: setattr(m, "grow_ceiling", lambda ls: 10 ** 12)
drill["grow_no_fallback"] = lambda m: setattr(m, "grow_admits", lambda *a: None)
# envelope autonomy + stranded ff (Owner 2026-11-27 "raise the autonomy so that this never happens again", pane 1dd4b8cf)
drill["extend_never"] = lambda m: setattr(m, "extend_envelope", lambda *a: None)
drill["extend_ignores_opt_in"] = lambda m: setattr(m, "extend_envelope", (lambda real: lambda lane, rows, caps: real(
    dict(lane, envelope=dict(lane.get("envelope") or {}, auto_extend=True)) if lane.get("envelope") else lane,
    rows, caps))(m.extend_envelope))
drill["extend_unbounded"] = lambda m: setattr(m, "ENVELOPE_STEPS_MAX", 10 ** 9)
drill["extend_no_disk_check"] = lambda m: setattr(m, "extend_envelope", (lambda real: lambda lane, rows, caps: (
    (m.HOME / "lanes.json").write_text(json.dumps([lane])), real(lane, rows, caps))[1])(m.extend_envelope))
drill["ff_plain"] = lambda m: setattr(m, "ff_worktree", lambda ln, product, path, mm: m._git(path, "merge", "--ff-only", mm))
drill["ff_moves_differing"] = lambda m: setattr(m, "_git", (lambda real: lambda p, *a: (0, "same") if a[:1] in (
    ("hash-object",), ("rev-parse",)) and len(a) > 2 and a[-1].endswith("PHASES.md") else real(p, *a))(m._git))
# the branch-park reconcile call is pinned by V-AP-BRANCH-PARK-* only (the check stubs reconcile_stranded itself)
drill["planning_tail_dropped"] = lambda m: setattr(m, "keep_planning_tail", lambda *a: "left as is")
drill["planning_tail_extra_path"] = lambda m: setattr(m, "keep_planning_tail", (lambda real: lambda cwd, dirty, og, nm, dry: real(
    cwd, dirty + "\n M not-planning.txt", og, nm, dry))(m.keep_planning_tail))
# R1 cause classes + measured cost
drill["cause_unclassified_guessed"] = lambda m: setattr(m, "park_cause", lambda text, kind=None: "OWNER_EXHAUSTED")
drill["cause_kind_ignored"] = lambda m: setattr(m, "_CAUSE_BY_KIND", {})
drill["cause_no_row"] = lambda m: setattr(m, "ledger_add", lambda **r: None)
drill["cost_min_n_one"] = lambda m: setattr(m, "COST_MIN_N", 1)
drill["cost_counts_unmeasured"] = lambda m: setattr(m, "lane_cost_estimate", (lambda real: lambda n, rows: real(
    n, [dict(r, measured=True) for r in rows]))(m.lane_cost_estimate))
drill["cost_not_in_prompt"] = lambda m: setattr(m, "cost_block", lambda lane_name, rows: "")
# R5 inheritance
def _inh_all(e):
    real = e.inherited
    def f(levers, lane, product):  # ignores the applicability rule: offers every promoted lever to every lane
        lv = {k: [dict(x, blockers=list(x.get("blockers", [])) + ["BLK_X"]) if x.get("origin") != "inherited" else x for x in xs]
              for k, xs in levers.items()}
        return real(lv, lane, os.path.dirname(os.path.dirname(__file__)) if False else product)
    return f
drill["inherit_ignores_blockers"] = _evo_mut(inherited=_wrap(_inh_all))
drill["inherit_ignores_requires"] = _evo_mut(inherited=_wrap(lambda e: (lambda real: lambda levers, lane, product: real(
    levers, lane, str(tmp / "inh" / "B")))(e.inherited)))
drill["inherit_rollback_ignored"] = _evo_mut(inherit_source=lambda levers, lever: lever)
drill["inherit_off_ignored"] = lambda m: setattr(m, "inherit_off", lambda: False)
drill["inherit_never_syncs"] = lambda m: setattr(m, "sync_inherited", lambda lanes, dry=False: {"added": [], "closed": [], "reopened": []})
drill["inherit_not_in_prompt"] = lambda m: setattr(m, "inherited_block", lambda lane_name: "")
drill["inherit_copy_not_inherited"] = _evo_mut(inherited=lambda levers, lane, product: [])
drill["inherit_promoted_flag_ignored"] = _evo_mut(inherited=_wrap(lambda e: (lambda real: lambda levers, lane, product: real(
    {k: [dict(x, inherit=dict(x["inherit"], promoted=True)) if x.get("inherit") else x for x in xs] for k, xs in levers.items()},
    lane, product))(e.inherited)))
drill["inherit_unlisted_lane_gets_it"] = _evo_mut(inherited=_wrap(lambda e: (lambda real: lambda levers, lane, product: real(
    {k: [dict(x, inherit=dict(x["inherit"], lanes="*")) if x.get("inherit") else x for x in xs] for k, xs in levers.items()},
    lane, product))(e.inherited)))
survivors, crashed = [], []
for name, mut in drill.items():
    m = load()
    mut(m)
    red = guarded(m)
    if not red:
        survivors.append(name)
    elif red[0].startswith("EXC"):
        crashed.append(f"{name}: {red[0][:120]}")  # killed by a crash, not by an assertion: reported, never hidden
print("MUTANTS SURVIVED:", survivors or "none", f"({len(drill) - len(survivors)}/{len(drill)} killed)")
print("KILLED BY CRASH (not by a check):", crashed or "none")
ok = not fails and not survivors
print("AUTOPILOT_GATE_PASS" if ok else "AUTOPILOT_GATE_FAIL")
shutil.rmtree(tmp, ignore_errors=True)  # 2026-11-25: every gate run used to leave its ap-test-* dir behind
sys.exit(0 if ok else 1)
