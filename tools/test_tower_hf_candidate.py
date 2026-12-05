"""V-TCAND-* -- the HF candidate path: the ported family done-gate Stop script, its wiring, and how it behaves.

Phase 2 of the human-first-value programme (HF-11). The Stop script `tools/family_donegate_stop.py` is a PORT of
`4597c444c:tools/family_donegate_stop.py` (byte-identical, sha256 pinned below); it is not a cherry-pick. This suite
is NEW: it pins that the port is the same bytes, that the repository Stop chain calls it, that its writer
(`modules/gsd_x/cli.py:_tower_dir`) and reader agree on the ledger directory, and that it blocks and does not block
exactly when its docstring says.

Hermetic. Every gate builds a temp root holding families/, baselines/, state/ and a target repo, patches
`families.FAMILIES_DIR` and `baselines.BASELINES_DIR` (in the Stop subprocess through a tiny wrapper, in-process
through a context manager that restores them), and exports CPP_TOWER_STATE_DIR. Nothing under ~/.claude or under the
repository's vault/ is written; the Stop subprocess runs with a temp HOME, and V-TCAND-STOP-LEDGER compares the real
ledger's stat before and after the whole run.

Run (repo root): python3 -B tools/test_tower_hf_candidate.py     (exit 0 = every gate passed)
Output: "  OK   <gate>: <evidence>" / "  FAIL <gate>: <diagnostic>", final line "TCAND_PASS=n/total".
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

STOP_REL = "tools/family_donegate_stop.py"
STOP = ROOT / STOP_REL
PINNED_SHA = "2f171c22f07fb33616c7d182208b21be7c4fa13fa3534304342824f69598819f"
SOURCE_REV = "4597c444c"
FAM_ID = "tcand_fixture"
ENTRY_ID = "tcand_fixture-readme-present"
# Non-ASCII on purpose, and outside cp1252: the block reason quotes the requirement.
REQUIREMENT = "The repository ships a README (unicode: 文 → ñ)"
NA_LINE = "NO APLICA: %s: fixture has no readme by design" % ENTRY_ID

_RESULTS: list = []

# The Stop script is run through this wrapper so the two module-level directories it reads at call time
# (families.FAMILIES_DIR, baselines.BASELINES_DIR) point at the fixture, never at the repository's vault/.
_WRAPPER = (
    "import runpy, sys\n"
    "repo, fam_dir, bl_dir, script = sys.argv[1:5]\n"
    "sys.path.insert(0, repo)\n"
    "from modules.tower import families, baselines\n"
    "families.FAMILIES_DIR = fam_dir\n"
    "baselines.BASELINES_DIR = bl_dir\n"
    "sys.argv = [script]\n"
    "runpy.run_path(script, run_name='__main__')\n"
)


def _gate(name, ok, evidence, diag=""):
    _RESULTS.append(bool(ok))
    print("  %s %s: %s" % ("OK  " if ok else "FAIL", name, evidence if ok else (diag or evidence)))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@contextlib.contextmanager
def _env(**kv):
    """Set/unset environment variables; None unsets. Restored in finally."""
    old = {k: os.environ.get(k) for k in kv}
    try:
        for k, v in kv.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        yield
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


class Fixture:
    """One hermetic world: a family, its B0, a state dir, a target repo, a transcript factory."""

    def __init__(self, base: str, markers: list | None = None, readme: bool = False, marker_file: bool = False,
                 status: str = "reviewed", check: str = "file:README.md", quote: str = "must ship a README"):
        self.base = Path(base)
        self.fam_dir = self.base / "families"
        self.bl_dir = self.base / "baselines"
        self.state = self.base / "state"
        self.home = self.base / "home"
        self.repo = self.base / "repo"
        for d in (self.fam_dir, self.bl_dir, self.state, self.home, self.repo):
            d.mkdir(parents=True, exist_ok=True)
        (self.fam_dir / (FAM_ID + ".json")).write_text(json.dumps(
            {"id": FAM_ID, "name": "TCAND fixture", "triggers": ["tcand fixture widget"],
             "anti_triggers": [], "repo_markers": markers or []}), encoding="utf-8")
        origin = self.base / "GOVERNANCE.md"
        origin.write_text("The repository must ship a README file.\n", encoding="utf-8")
        from modules.tower import baselines as bl
        bl.write_generation(FAM_ID, [{
            "id": ENTRY_ID, "requirement": REQUIREMENT, "why": "fixture", "class": "D", "status": status,
            "check": check,
            "origin": {"file": str(origin), "line": 1, "quote": quote}}],
            "B0 fixture", root=str(self.bl_dir))
        if readme:
            (self.repo / "README.md").write_text("# fixture\n", encoding="utf-8")
        if marker_file:
            (self.repo / "tcand-marker.txt").write_text("marker\n", encoding="utf-8")
        self._n = 0
        self.origin = origin

    def family_block(self, sid: str) -> str:
        """The REAL writer: modules.gsd_x.cli.family_block, with the state dir exported."""
        from modules.gsd_x import cli
        from modules.tower import families as fm
        with _env(CPP_TOWER_STATE_DIR=str(self.state), CPP_FAMILY_DONEGATE=None):
            return cli.family_block("build the tcand fixture widget", {"session_id": sid},
                                    families=fm.load_families(str(self.fam_dir)), root=str(self.bl_dir))

    def transcript(self, text: str | None) -> str:
        self._n += 1
        p = self.base / ("transcript-%d.jsonl" % self._n)
        rows = []
        if text is not None:
            rows.append(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}))
        p.write_text("\n".join(rows) + ("\n" if rows else ""), encoding="utf-8")
        return str(p)

    def stop(self, payload, extra_env: dict | None = None, raw_stdin: str | None = None, pyenc: str | None = None):
        """Run the real script as a subprocess; returns (rc, stdout_bytes, parsed-json-or-None)."""
        env = dict(os.environ)
        env.pop("CPP_FAMILY_DONEGATE", None)
        env.update({"CPP_TOWER_STATE_DIR": str(self.state), "HOME": str(self.home),
                    "USERPROFILE": str(self.home)})
        if pyenc:
            env["PYTHONIOENCODING"] = pyenc
        env.update(extra_env or {})
        stdin = raw_stdin if raw_stdin is not None else json.dumps(payload)
        r = subprocess.run([sys.executable, "-B", "-c", _WRAPPER, str(ROOT), str(self.fam_dir), str(self.bl_dir),
                            str(STOP)], input=stdin.encode("utf-8"), capture_output=True, env=env, timeout=60)
        parsed = None
        if r.stdout.strip():
            try:
                parsed = json.loads(r.stdout.decode("ascii", errors="replace"))
            except ValueError:
                parsed = None
        return r.returncode, r.stdout, parsed

    def payload(self, sid: str, transcript: str | None = None, active: bool = False) -> dict:
        return {"session_id": sid, "cwd": str(self.repo), "transcript_path": transcript or self.transcript(None),
                "stop_hook_active": active}

    def rows(self, name: str = "donegate_stop.jsonl") -> list:
        p = self.state / name
        if not p.is_file():
            return []
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def _blocked(parsed) -> bool:
    return bool(parsed) and parsed.get("decision") == "block"


def _real_ledger_stat():
    out = {}
    for n in ("donegate_stop.jsonl", "consumption.jsonl"):
        p = Path.home() / ".claude" / "state" / "tower" / n
        try:
            s = p.stat()
            out[n] = (s.st_size, s.st_mtime_ns)
        except OSError:
            out[n] = None
    return out


def gate_port_sha():
    got = _sha(STOP) if STOP.is_file() else "ABSENT"
    try:
        blob = subprocess.run(["git", "show", "%s:%s" % (SOURCE_REV, STOP_REL)], cwd=str(ROOT),
                              capture_output=True, timeout=60)
        src = hashlib.sha256(blob.stdout).hexdigest() if blob.returncode == 0 else "GIT_SHOW_RC_%d" % blob.returncode
    except (OSError, subprocess.SubprocessError) as exc:
        src = "GIT_UNAVAILABLE_%s" % type(exc).__name__
    design_absent = not (ROOT / "tools" / "design_donegate_stop.py").exists()
    ok = got == PINNED_SHA and src == PINNED_SHA and design_absent
    _gate("V-TCAND-PORT-SHA", ok,
          "sha256 %s.. equals the pinned digest and the %s blob; design_donegate_stop.py absent" % (got[:12], SOURCE_REV),
          "working=%s source_blob=%s pinned=%s design_absent=%s" % (got, src, PINNED_SHA, design_absent))


def gate_port_state_dir(tmp):
    from modules.gsd_x import cli
    want_env = Path(tmp) / "env-state"
    with _env(CPP_TOWER_STATE_DIR=str(want_env)):
        a = cli._tower_dir()
    home2 = Path(tmp) / "home2"
    home2.mkdir()
    with _env(CPP_TOWER_STATE_DIR=None, HOME=str(home2), USERPROFILE=str(home2)):
        b = cli._tower_dir()
    want_home = home2 / ".claude" / "state" / "tower"
    ok = a == want_env and a.is_dir() and b == want_home and b.is_dir()
    _gate("V-TCAND-PORT-STATE-DIR", ok,
          "env var wins (%s); unset falls back to HOME/.claude/state/tower under the temp HOME" % a.name,
          "env=%s expected=%s | fallback=%s expected=%s" % (a, want_env, b, want_home))


def gate_wired():
    p = ROOT / "hooks" / "hook-dispatcher.js"
    src = p.read_text(encoding="utf-8")
    i = src.find("'Stop-chain': [")
    j = src.find("\n  ],", i) if i >= 0 else -1
    chain = src[i:j] if i >= 0 and j > i else ""
    n_chain = chain.count(STOP_REL)
    n_all = src.count(STOP_REL)
    a = chain.find("hooks/output_contract_stop.js")
    b = chain.find(STOP_REL)
    chk = subprocess.run(["node", "--check", str(p)], capture_output=True, timeout=60)
    ok = n_chain == 1 and n_all == 1 and 0 <= a < b and chk.returncode == 0
    _gate("V-TCAND-PORT-WIRED", ok,
          "Stop-chain references %s exactly once, after output_contract_stop.js; node --check rc=0" % STOP_REL,
          "in_chain=%d in_file=%d output_contract_idx=%d stop_idx=%d node_rc=%d %s" % (
              n_chain, n_all, a, b, chk.returncode, chk.stderr.decode("utf-8", "replace")[:200]))


def gate_blocks(tmp):
    fx = Fixture(os.path.join(tmp, "blocks"))
    sid = "tcand-e2e"
    text = fx.family_block(sid)
    cons = [r for r in fx.rows("consumption.jsonl") if r.get("kind") == "family" and r.get("sid") == sid]
    wrote = bool(text) and len(cons) == 1 and cons[0].get("family") == FAM_ID
    rc, out, parsed = fx.stop(fx.payload(sid))
    ok = wrote and rc == 0 and _blocked(parsed) and ENTRY_ID in parsed.get("reason", "")
    _gate("V-TCAND-STOP-BLOCKS", ok,
          "family row written by the real cli.family_block, then the real Stop script blocked and named %s" % ENTRY_ID,
          "family_block_text=%s rows=%d rc=%s stdout=%r" % (bool(text), len(cons), rc, out[:200]))


def gate_no_loop(tmp):
    fx = Fixture(os.path.join(tmp, "noloop"))
    sid = "tcand-noloop"
    fx.family_block(sid)
    _, _, active = fx.stop(fx.payload(sid, active=True))
    _, _, control = fx.stop(fx.payload(sid, active=False))
    ok = not _blocked(active) and _blocked(control)
    _gate("V-TCAND-STOP-NO-LOOP", ok,
          "stop_hook_active=true returns no block; the same violated session without it blocks (control)",
          "active_blocked=%s control_blocked=%s" % (_blocked(active), _blocked(control)))


def gate_once(tmp):
    fx = Fixture(os.path.join(tmp, "once"))
    sid = "tcand-once"
    fx.family_block(sid)
    _, _, first = fx.stop(fx.payload(sid))
    _, _, second = fx.stop(fx.payload(sid))
    seen = list(fx.state.glob("donegate-stop-*.seen"))
    ok = _blocked(first) and not _blocked(second) and len(seen) == 1
    _gate("V-TCAND-STOP-ONCE", ok,
          "first Stop blocks, the identical second Stop does not (one seen-file recorded the violated set)",
          "first=%s second=%s seen_files=%d" % (_blocked(first), _blocked(second), len(seen)))


def gate_kill(tmp):
    fx = Fixture(os.path.join(tmp, "kill"))
    sid = "tcand-kill"
    fx.family_block(sid)
    _, out_off, off = fx.stop(fx.payload(sid), extra_env={"CPP_FAMILY_DONEGATE": "off"})
    _, _, control = fx.stop(fx.payload(sid))
    ok = not _blocked(off) and not out_off.strip() and _blocked(control)
    _gate("V-TCAND-STOP-KILL", ok,
          "CPP_FAMILY_DONEGATE=off returns no block and no output; the same session without it blocks (control)",
          "off_blocked=%s off_out=%r control_blocked=%s" % (_blocked(off), out_off[:80], _blocked(control)))


def gate_unrelated(tmp):
    fx = Fixture(os.path.join(tmp, "unrelated"))
    fx.family_block("tcand-shown")
    _, out, parsed = fx.stop(fx.payload("tcand-never-shown"))
    ok = not _blocked(parsed) and not out.strip()
    _gate("V-TCAND-STOP-UNRELATED", ok,
          "a session id with no kind=family row is never judged (a family row exists for another session)",
          "blocked=%s out=%r" % (_blocked(parsed), out[:80]))


def gate_non_member(tmp):
    marker = [{"file": "tcand-marker.txt"}]
    out_fx = Fixture(os.path.join(tmp, "nonmember-out"), markers=marker, marker_file=False)
    in_fx = Fixture(os.path.join(tmp, "nonmember-in"), markers=marker, marker_file=True)
    out_fx.family_block("tcand-nm")
    in_fx.family_block("tcand-nm")
    _, _, skipped = out_fx.stop(out_fx.payload("tcand-nm"))
    _, _, control = in_fx.stop(in_fx.payload("tcand-nm"))
    ledger = [r for r in out_fx.rows() if r.get("decision") == "skipped"]
    ok = not _blocked(skipped) and len(ledger) == 1 and _blocked(control)
    _gate("V-TCAND-STOP-NON-MEMBER", ok,
          "a repo proven outside the family (marker absent) is skipped and ledgered; with the marker present it blocks",
          "skipped_blocked=%s skipped_rows=%d control_blocked=%s" % (_blocked(skipped), len(ledger), _blocked(control)))


def gate_na(tmp):
    fx = Fixture(os.path.join(tmp, "na"))
    fx.family_block("tcand-na")
    fx.family_block("tcand-na-control")
    import importlib.util
    spec = importlib.util.spec_from_file_location("tcand_family_stop_probe", str(STOP))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    parsed_na = mod.not_applicable(NA_LINE)
    t_ok = fx.transcript("done.\n" + NA_LINE)
    _, out, na = fx.stop(fx.payload("tcand-na", t_ok))
    row = [r for r in fx.rows() if r.get("sid") == "tcand-na" and "verdicts" in r]
    verdict = row[-1]["verdicts"].get(ENTRY_ID) if row else None
    na_ids = row[-1].get("na") if row else None
    ok = (not _blocked(na) and verdict == "NOT_APPLICABLE" and na_ids == [ENTRY_ID]
          and parsed_na.get(ENTRY_ID, "").startswith("fixture has no readme"))
    _gate("V-TCAND-STOP-NA", ok,
          "NO APLICA with the exact entry id and a reason -> no block, ledger verdict NOT_APPLICABLE, reason parsed",
          "blocked=%s verdict=%s ledger_na=%s parsed=%s" % (_blocked(na), verdict, na_ids, parsed_na))
    t_bad = fx.transcript("done.\nNO APLICA: tcand_fixture-readme-presnt: fixture has no readme by design")
    _, _, bad = fx.stop(fx.payload("tcand-na-control", t_bad))
    _gate("V-TCAND-STOP-NA-CONTROL", _blocked(bad),
          "a misspelt entry id silences nothing: the same turn still blocks",
          "misspelt id did not block: %r" % (bad,))


def gate_passes(tmp):
    fx = Fixture(os.path.join(tmp, "passes"), readme=True)
    fx.family_block("tcand-pass")
    _, out, parsed = fx.stop(fx.payload("tcand-pass"))
    row = [r for r in fx.rows() if r.get("sid") == "tcand-pass" and "verdicts" in r]
    verdict = row[-1]["verdicts"].get(ENTRY_ID) if row else None
    ok = not _blocked(parsed) and not out.strip() and verdict == "APPLIED_VERIFIED"
    _gate("V-TCAND-STOP-PASSES", ok,
          "README.md present -> the entry is APPLIED_VERIFIED and the Stop does not block",
          "blocked=%s verdict=%s out=%r" % (_blocked(parsed), verdict, out[:80]))


def gate_ascii(tmp):
    fx = Fixture(os.path.join(tmp, "ascii"))
    fx.family_block("tcand-ascii")
    rc, out, parsed = fx.stop(fx.payload("tcand-ascii"), pyenc="cp1252")
    is_ascii = all(b < 128 for b in out)
    reason = (parsed or {}).get("reason", "")
    carries_non_ascii = any(ord(c) > 127 for c in reason)       # control: the instrument could have failed
    ok = rc == 0 and bool(out.strip()) and is_ascii and carries_non_ascii
    _gate("V-TCAND-STOP-ASCII", ok,
          "PYTHONIOENCODING=cp1252: rc 0, stdout is pure ASCII, and the decoded reason carries a non-cp1252 character",
          "rc=%s ascii=%s decoded_non_ascii=%s stdout=%r" % (rc, is_ascii, carries_non_ascii, out[:120]))


def gate_fail_open(tmp):
    fx = Fixture(os.path.join(tmp, "failopen"))
    fx.family_block("tcand-fo")
    rc, out, _ = fx.stop(None, raw_stdin="{this is not json")
    err = [r for r in fx.rows() if r.get("decision") == "error"]
    ok = rc == 0 and not out.strip() and len(err) == 1
    _gate("V-TCAND-STOP-FAIL-OPEN", ok,
          "a malformed payload exits 0 with no output, and the failure is ledgered, never silent",
          "rc=%s out=%r error_rows=%d" % (rc, out[:80], len(err)))


def gate_ledger(tmp, before):
    # Re-run one judged Stop in a fresh world so the count is exact, then check every world for stray writes.
    fx = Fixture(os.path.join(tmp, "ledger"))
    fx.family_block("tcand-led")
    fx.stop(fx.payload("tcand-led"))
    rows = fx.rows()
    judged = [r for r in rows if "verdicts" in r]
    blocks = [r for r in rows if r.get("decision") == "block"]
    stray_home = [str(p) for p in Path(tmp).glob("*/home/.claude")]
    after = _real_ledger_stat()
    ok = len(judged) == 1 and len(blocks) == 1 and not stray_home and after == before
    _gate("V-TCAND-STOP-LEDGER", ok,
          "one judged row + one block row per violated Stop; no .claude under any temp HOME; real ledger stat unchanged",
          "judged=%d blocks=%d stray_home=%s real_ledger_changed=%s" % (len(judged), len(blocks), stray_home,
                                                                         after != before))


def _force_family_row(fx, sid: str) -> None:
    """Hand-write the consumption row cli.family_block would have written, so the Stop script is exercised even
    when family_block (correctly) wrote none."""
    with (fx.state / "consumption.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": 0, "sid": sid, "kind": "family", "family": FAM_ID}) + "\n")


def gate_inert(tmp):
    from modules.tower import baselines as bl, donegate as dg
    fx = Fixture(os.path.join(tmp, "inert"), status="candidate")
    root = str(fx.bl_dir)
    active = bl.active_entries(FAM_ID, root=root)
    cands = [e.get("id") for e in bl.candidate_entries(FAM_ID, root=root)]
    rep = dg.judge(FAM_ID, str(fx.repo), root=root)
    judged = [x["entry_id"] for x in rep["entries"]]
    sid = "tcand-inert"
    text = fx.family_block(sid)
    fam_rows = [r for r in fx.rows("consumption.jsonl") if r.get("kind") == "family"]
    _, out1, p1 = fx.stop(fx.payload(sid))                  # real path: no family row exists
    _force_family_row(fx, sid)
    _, out2, p2 = fx.stop(fx.payload(sid))                  # forced row: the Stop script does judge this family
    judged_rows = [r for r in fx.rows() if r.get("sid") == sid and "verdicts" in r]
    ok = (active == [] and cands == [ENTRY_ID] and ENTRY_ID not in judged and text == "" and fam_rows == []
          and not _blocked(p1) and not out1.strip() and not _blocked(p2) and not out2.strip()
          and len(judged_rows) == 1 and judged_rows[0]["verdicts"] == {})
    _gate("V-TCAND-INERT", ok,
          "candidate stored (candidate_entries=[%s]) yet active_entries empty, judge lists no entry, family_block "
          "returns '' with no family row, and the Stop script (also with a forced family row, ledger verdicts {}) "
          "does not block" % ENTRY_ID,
          "active=%s cands=%s judged=%s text=%r fam_rows=%d p1=%s p2=%s judged_rows=%s" % (
              active, cands, judged, text[:60], len(fam_rows), _blocked(p1), _blocked(p2), judged_rows))


def gate_inert_control(tmp):
    from modules.tower import baselines as bl
    fx = Fixture(os.path.join(tmp, "inert-control"), status="auto")
    root = str(fx.bl_dir)
    sid = "tcand-inert-control"
    text = fx.family_block(sid)
    fam_rows = [r for r in fx.rows("consumption.jsonl") if r.get("kind") == "family"]
    _, _, parsed = fx.stop(fx.payload(sid))
    ok = (bool(text) and len(fam_rows) == 1 and _blocked(parsed) and ENTRY_ID in parsed.get("reason", "")
          and [e["id"] for e in bl.active_entries(FAM_ID, root=root)] == [ENTRY_ID]
          and bl.candidate_entries(FAM_ID, root=root) == [])
    _gate("V-TCAND-INERT-CONTROL", ok,
          "identical fixture with status auto: active_entries holds it, family_block writes a family row, Stop blocks "
          "naming %s (so the inertness above is caused by the candidate status only)" % ENTRY_ID,
          "text=%s rows=%d blocked=%s" % (bool(text), len(fam_rows), _blocked(parsed)))


def gate_inert_select():
    from modules.tower import select as sel
    mk = lambda i, st: {"id": i, "requirement": "r %s" % i, "check": "file:README.md", "status": st}
    s = sel.select_for_injection([mk("rev", "reviewed"), mk("aut", "auto"), mk("cnd", "candidate")])
    d = s.as_dict()
    everywhere = set(d["injected"]) | set(d["deferred"]) | set(d["reasons"])
    # Control: an overflow forces a deferral, so the 'deferred' / 'reasons' channels are proven reachable.
    s2 = sel.select_for_injection([mk("rev", "reviewed"), mk("aut", "auto"), mk("cnd", "candidate")], max_entries=1)
    d2 = s2.as_dict()
    ok = ("cnd" not in everywhere and sorted(d["injected"]) == ["aut", "rev"]
          and "cnd" not in d2["deferred"] and "cnd" not in d2["reasons"] and len(d2["deferred"]) == 1)
    _gate("V-TCAND-INERT-SELECT", ok,
          "select_for_injection: candidate in neither injected, deferred nor reasons (also under overflow, where "
          "deferred is proven reachable); the reviewed and auto entries are injected",
          "d=%s d2=%s" % (d, d2))


def main() -> int:
    print("V-TCAND gates (port + Stop behaviour)")
    before = _real_ledger_stat()
    tmp = tempfile.mkdtemp(prefix="tcand_")
    from modules.tower import baselines as bl, families as fm
    saved = (fm.FAMILIES_DIR, bl.BASELINES_DIR)
    try:
        gate_port_sha()
        gate_port_state_dir(tmp)
        gate_wired()
        gate_blocks(tmp)
        gate_no_loop(tmp)
        gate_once(tmp)
        gate_kill(tmp)
        gate_unrelated(tmp)
        gate_non_member(tmp)
        gate_na(tmp)
        gate_passes(tmp)
        gate_ascii(tmp)
        gate_fail_open(tmp)
        gate_ledger(tmp, before)
        gate_inert(tmp)
        gate_inert_control(tmp)
        gate_inert_select()
    finally:
        fm.FAMILIES_DIR, bl.BASELINES_DIR = saved
        shutil.rmtree(tmp, ignore_errors=True)
    total = len(_RESULTS)
    passed = sum(_RESULTS)
    print("TCAND_PASS=%d/%d" % (passed, total))
    return 0 if passed == total and total > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
