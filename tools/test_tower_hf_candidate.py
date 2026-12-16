"""V-TCAND-* -- the HF candidate path: the ported family done-gate Stop script, its wiring, and how it behaves.

Phase 2 of the human-first-value programme (HF-11). The Stop script `tools/family_donegate_stop.py` is a PORT of
`4597c444c:tools/family_donegate_stop.py` (byte-identical, sha256 pinned below); it is not a cherry-pick. This suite
is NEW: it pins that the port is the same bytes, that the repository Stop chain calls it, that its writer
(`modules/gsd_x/cli.py:_tower_dir`) and reader agree on the ledger directory, and that it blocks and does not block
exactly when its docstring says.

Hermetic. Every gate builds a temp root holding families/, baselines/, state/ and a target repo, patches
`families.FAMILIES_DIR` and `baselines.BASELINES_DIR` (in the Stop subprocess through a tiny wrapper, in-process
through a context manager that restores them), and exports CPP_TOWER_STATE_DIR. Nothing under ~/.claude or under the
repository's vault/ is written; the Stop subprocess runs with a temp HOME, and V-TCAND-STOP-LEDGER checks that no row
with a tcand sid was appended to the real ledger during the run (a whole-file stat compare flaked under live sessions).

Run (repo root): python3 -B tools/test_tower_hf_candidate.py     (exit 0 = every gate passed)
Output: "  OK   <gate>: <evidence>" / "  FAIL <gate>: <diagnostic>", final line "TCAND_PASS=n/total".
"""
from __future__ import annotations

import contextlib
import hashlib
import io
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
    """sha256 of the LF content: a Windows checkout (core.autocrlf) holds the same blob with CRLF."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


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
                 status: str = "reviewed", check: str = "file:README.md", quote: str = "must ship a README",
                 surface_gate: str = ""):
        self.base = Path(base)
        self.fam_dir = self.base / "families"
        self.bl_dir = self.base / "baselines"
        self.state = self.base / "state"
        self.home = self.base / "home"
        self.repo = self.base / "repo"
        for d in (self.fam_dir, self.bl_dir, self.state, self.home, self.repo):
            d.mkdir(parents=True, exist_ok=True)
        fam_json = {"id": FAM_ID, "name": "TCAND fixture", "triggers": ["tcand fixture widget"],
                    "anti_triggers": [], "repo_markers": markers or []}
        if surface_gate:
            fam_json["surface_gate"] = surface_gate
        (self.fam_dir / (FAM_ID + ".json")).write_text(json.dumps(fam_json), encoding="utf-8")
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

    def family_block(self, sid: str, prompt: str = "build the tcand fixture widget", **env) -> str:
        """The REAL writer: modules.gsd_x.cli.family_block, with the state dir exported."""
        from modules.gsd_x import cli
        from modules.tower import families as fm
        with _env(CPP_TOWER_STATE_DIR=str(self.state), CPP_FAMILY_DONEGATE=None, **env):
            return cli.family_block(prompt, {"session_id": sid},
                                    families=fm.load_families(str(self.fam_dir)), root=str(self.bl_dir))

    def kinds(self, sid: str) -> dict:
        """kind -> rows for one session id in the consumption ledger."""
        out: dict = {}
        for r in self.rows("consumption.jsonl"):
            if r.get("sid") == sid:
                out.setdefault(r.get("kind"), []).append(r)
        return out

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
    # The design script is absent on main and live on feature: the owner matrix row states which, and the
    # file must agree with it (UNKNOWN -> absent, LIVE -> present). A missing or other status is a failure.
    present = (ROOT / "tools" / "design_donegate_stop.py").exists()
    m = re.search(r"^\|[^|]*\|[^|]*\| tools/design_donegate_stop\.py \|[^|]*\| (\w+) \|",
                  (ROOT / "vault" / "specs" / "hfpe-owner-matrix.md").read_text(encoding="utf-8"), re.M)
    row = m.group(1) if m else "NO_ROW"
    design_ok = (row == "UNKNOWN" and not present) or (row == "LIVE" and present)
    ok = got == PINNED_SHA and src == PINNED_SHA and design_ok
    _gate("V-TCAND-PORT-SHA", ok,
          "sha256 %s.. equals the pinned digest and the %s blob; design_donegate_stop.py %s, as the owner matrix "
          "row says (%s)" % (got[:12], SOURCE_REV, "present" if present else "absent", row),
          "working=%s source_blob=%s pinned=%s design_present=%s matrix_row=%s"
          % (got, src, PINNED_SHA, present, row))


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


def _appended_tcand_rows(path: Path, before_size) -> list:
    """Rows appended to `path` after it had `before_size` bytes (None = it did not exist) whose sid starts with
    'tcand'. A live Claude session on this host appends to the real ledger at any time, so a whole-file stat compare
    is a coin flip under load; only a row carrying THIS suite's sid prefix proves THIS suite leaked."""
    try:
        size = path.stat().st_size
    except OSError:
        return []
    start = before_size or 0
    if size < start:
        return ["<ledger shrank from %d to %d bytes: cannot attribute>" % (start, size)]
    with path.open("rb") as fh:
        fh.seek(start)
        tail = fh.read(size - start).decode("utf-8", "replace")
    out = []
    for line in tail.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and str(row.get("sid", "")).startswith("tcand"):
            out.append(line[:120])
    return out


def gate_ledger(tmp, before):
    # Re-run one judged Stop in a fresh world so the count is exact, then check every world for stray writes.
    fx = Fixture(os.path.join(tmp, "ledger"))
    fx.family_block("tcand-led")
    fx.stop(fx.payload("tcand-led"))
    rows = fx.rows()
    judged = [r for r in rows if "verdicts" in r]
    blocks = [r for r in rows if r.get("decision") == "block"]
    stray_home = [str(p) for p in Path(tmp).glob("*/home/.claude")]
    leaks = {n: _appended_tcand_rows(Path.home() / ".claude" / "state" / "tower" / n, (before.get(n) or (None,))[0])
             for n in before}
    # Control: the leak detector can say yes. A planted tcand row after a foreign row is reported; the foreign row,
    # written by a live session in the same window, is not.
    probe = Path(tmp) / "ledger-probe.jsonl"
    probe.write_text(json.dumps({"sid": "old-tcand-ignored"}) + "\n", encoding="utf-8")
    size0 = probe.stat().st_size
    with probe.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"sid": "live-session-x"}) + "\n" + json.dumps({"sid": "tcand-planted"}) + "\n")
    control = _appended_tcand_rows(probe, size0)
    control_ok = len(control) == 1 and "tcand-planted" in control[0] and _appended_tcand_rows(probe, None) != []
    ok = (len(judged) == 1 and len(blocks) == 1 and not stray_home and not any(leaks.values()) and control_ok)
    _gate("V-TCAND-STOP-LEDGER", ok,
          "one judged row + one block row per violated Stop; no .claude under any temp HOME; no row with a tcand sid "
          "was appended to the real ledger during the run (a live session's rows are ignored; a planted tcand row is "
          "detected by the control)",
          "judged=%d blocks=%d stray_home=%s real_ledger_tcand_rows=%s control_ok=%s control=%s" % (
              len(judged), len(blocks), stray_home, leaks, control_ok, control))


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


# ---------------------------------------------------------------------------------------------------------------
# Plan 02-02 task 2: recorded promotion and checked writes (modules/tower/ratchet.py, tools/family_baseline.py)
# ---------------------------------------------------------------------------------------------------------------
REASON = "readme became mechanically checkable"
AUTHORITY = "tcand-suite (recorded string, not an authenticated identity)"


def _raw_world(base: str, status: str = "candidate", check: str = "file:README.md",
               quote: str = "must ship a README") -> tuple:
    """A bare baselines root holding one B0 entry; returns (root, entry)."""
    from modules.tower import baselines as bl
    d = Path(base)
    (d / "bl").mkdir(parents=True, exist_ok=True)
    origin = d / "GOVERNANCE.md"
    origin.write_text("The repository must ship a README file.\n", encoding="utf-8")
    e = {"id": ENTRY_ID, "requirement": REQUIREMENT, "why": "fixture", "class": "D", "status": status,
         "check": check, "origin": {"file": str(origin), "line": 1, "quote": quote}}
    bl.write_generation(FAM_ID, [dict(e)], "B0 fixture", root=str(d / "bl"))
    return str(d / "bl"), e


def _refused(fn, *args, **kw):
    """RatchetRefusal message, or None when the call succeeded. Anything else propagates."""
    from modules.tower import ratchet as rt
    try:
        fn(*args, **kw)
    except rt.RatchetRefusal as exc:
        return str(exc)
    return None


def gate_promote_refused(tmp):
    from modules.tower import baselines as bl, ratchet as rt
    cases = []
    root, _ = _raw_world(os.path.join(tmp, "pr-ok"))
    cases.append(("empty reason", root, (ENTRY_ID, "", AUTHORITY)))
    cases.append(("empty authority", root, (ENTRY_ID, REASON, "  ")))
    cases.append(("unknown id", root, ("nope", REASON, AUTHORITY)))
    r_aut, _ = _raw_world(os.path.join(tmp, "pr-auto"), status="auto")
    cases.append(("status auto, not candidate", r_aut, (ENTRY_ID, REASON, AUTHORITY)))
    r_del, _ = _raw_world(os.path.join(tmp, "pr-del"), check="registry:some.check")
    cases.append(("delegated check", r_del, (ENTRY_ID, REASON, AUTHORITY)))
    r_pro, _ = _raw_world(os.path.join(tmp, "pr-prose"), check="the readme should exist")
    cases.append(("prose check", r_pro, (ENTRY_ID, REASON, AUTHORITY)))
    r_emp, _ = _raw_world(os.path.join(tmp, "pr-empty"), check="")
    cases.append(("empty check", r_emp, (ENTRY_ID, REASON, AUTHORITY)))
    r_org, _ = _raw_world(os.path.join(tmp, "pr-origin"), quote="a quote the file never held")
    cases.append(("origin not VERIFIED", r_org, (ENTRY_ID, REASON, AUTHORITY)))
    bad, detail = [], []
    for label, rt_root, args in cases:
        before = bl.generations(FAM_ID, rt_root)
        msg = _refused(rt.promote_candidate, FAM_ID, *args, root=rt_root)
        after = bl.generations(FAM_ID, rt_root)
        if msg is None or after != before:
            bad.append(label)
        detail.append("%s=%s" % (label, "refused" if msg else "WROTE"))
    # Control: the same call on an untouched valid candidate is NOT refused (the instrument can say yes).
    ok_root, _ = _raw_world(os.path.join(tmp, "pr-control"))
    ctl = _refused(rt.promote_candidate, FAM_ID, ENTRY_ID, REASON, AUTHORITY, root=ok_root)
    ctl_gens = bl.generations(FAM_ID, ok_root)
    ok = not bad and ctl is None and ctl_gens == [0, 1]
    _gate("V-TCAND-PROMOTE-REFUSED", ok,
          "%d refusals, each with the generation list unchanged (%s); control: the valid candidate promotes "
          "(generations [0, 1])" % (len(cases), ", ".join(c[0] for c in cases)),
          "bad=%s control_msg=%r control_gens=%s detail=%s" % (bad, ctl, ctl_gens, detail))


def gate_promote_blocks_and_rollback(tmp):
    from modules.tower import baselines as bl, ratchet as rt
    fx = Fixture(os.path.join(tmp, "promo"), status="candidate")
    root = str(fx.bl_dir)
    pre = fx.family_block("tcand-promo-pre")
    _, pre_out, pre_p = fx.stop(fx.payload("tcand-promo-pre"))
    path = rt.promote_candidate(FAM_ID, ENTRY_ID, REASON, AUTHORITY, root=root)
    g1 = bl.load_generation(FAM_ID, 1, root)
    e1 = [e for e in g1["entries"] if e["id"] == ENTRY_ID][0]
    ch = (g1.get("changes") or {}).get(ENTRY_ID)
    chain1 = rt.verify_chain(FAM_ID, root)
    text = fx.family_block("tcand-promo-post")
    rows = [r for r in fx.rows("consumption.jsonl") if r.get("kind") == "family" and r.get("sid") == "tcand-promo-post"]
    _, _, post_p = fx.stop(fx.payload("tcand-promo-post"))
    ok = (pre == "" and not _blocked(pre_p) and not pre_out.strip() and path.endswith("B1.json")
          and e1["status"] == "auto" and ch == {"kind": rt.PROMOTED, "reason": REASON, "authority": AUTHORITY}
          and chain1.ok and bool(text) and len(rows) == 1 and _blocked(post_p)
          and ENTRY_ID in post_p.get("reason", ""))
    _gate("V-TCAND-PROMOTE-BLOCKS", ok,
          "before promotion no family block and no Stop block; promote_candidate wrote B1 (status auto, changes kind "
          "PROMOTED with reason+authority, verify_chain ok); after it family_block writes a family row and the Stop "
          "script blocks naming %s" % ENTRY_ID,
          "pre=%r pre_blocked=%s status=%s changes=%s chain_ok=%s text=%s rows=%d post_blocked=%s regressions=%s" % (
              pre[:40], _blocked(pre_p), e1.get("status"), ch, chain1.ok, bool(text), len(rows), _blocked(post_p),
              chain1.regressions))
    # Rollback through the existing revert path.
    rpath = rt.revert(FAM_ID, ENTRY_ID, "promotion was premature", AUTHORITY, root=root)
    g2 = bl.load_generation(FAM_ID, 2, root)
    ch2 = (g2.get("changes") or {}).get(ENTRY_ID) or {}
    chain2 = rt.verify_chain(FAM_ID, root)
    after = fx.family_block("tcand-promo-rolled")
    _force_family_row(fx, "tcand-promo-rolled")
    _, out_r, rolled = fx.stop(fx.payload("tcand-promo-rolled"))
    ok2 = (rpath.endswith("B2.json") and ch2.get("kind") == rt.REVERTED and chain2.ok and after == ""
           and not _blocked(rolled) and not out_r.strip() and bl.generations(FAM_ID, root) == [0, 1, 2])
    _gate("V-TCAND-ROLLBACK", ok2,
          "ratchet.revert on the promoted entry wrote B2 (changes kind REVERTED, verify_chain ok); a fresh session is "
          "offered no family block and the Stop script (forced family row) no longer blocks",
          "path=%s kind=%s chain_ok=%s after=%r blocked=%s regressions=%s" % (
              rpath, ch2.get("kind"), chain2.ok, after[:40], _blocked(rolled), chain2.regressions))


def _mutations(rt) -> dict:
    """kind -> function(entry) returning the child entries list (a decoy keeps the child non-empty)."""
    decoy = {"id": "tcand-decoy", "requirement": "decoy", "why": "d", "class": "D", "status": "reviewed",
             "check": "file:README.md", "origin": {"file": "x", "line": 1}}

    def swap(**kw):
        return lambda e: [dict(e, **kw), dict(decoy)]
    return {
        rt.WITHDRAWN: lambda e: [dict(decoy)],
        rt.REVERTED: swap(status="reverted"),
        rt.WEAKENED: swap(check="registry:some.check"),
        rt.CHECK_CHANGED: swap(check="file:OTHER.md"),
        rt.REWORDED: swap(requirement="A different requirement text"),
    }


def gate_refuse_weakening(tmp):
    from modules.tower import baselines as bl, ratchet as rt
    muts = _mutations(rt)
    cases = []          # (label, status of the entry in the parent generation, kind, mutation)
    for k, m in muts.items():
        cases.append(("candidate/%s" % k, "candidate", k, m))
    cases.append(("candidate/PROMOTED->auto", "candidate", rt.PROMOTED, lambda e: [dict(e, status="auto")]))
    cases.append(("candidate/PROMOTED->reviewed", "candidate", rt.PROMOTED, lambda e: [dict(e, status="reviewed")]))
    for k, m in muts.items():
        cases.append(("promoted/%s" % k, "auto", k, m))
    cases.append(("promoted/DEMOTED->candidate", "auto", rt.DEMOTED, lambda e: [dict(e, status="candidate")]))
    cases.append(("reviewed/DEMOTED->candidate", "reviewed", rt.DEMOTED, lambda e: [dict(e, status="candidate")]))
    bad = []
    for i, (label, status, kind, mut) in enumerate(cases):
        root, e = _raw_world(os.path.join(tmp, "rw-%d" % i), status=status)
        before = bl.generations(FAM_ID, root)
        msg = _refused(rt.write_checked, FAM_ID, mut(e), "make it pass", AUTHORITY, root=root)
        after = bl.generations(FAM_ID, root)
        if msg is None or ENTRY_ID not in msg or kind not in msg or after != before:
            bad.append("%s(msg=%r after=%s)" % (label, msg, after))
    _gate("V-TCAND-REFUSE-WEAKENING", not bad,
          "%d unrecorded changes (candidate, promoted and reviewed entries x WITHDRAWN/REVERTED/WEAKENED/CHECK_CHANGED/"
          "REWORDED/DEMOTED/PROMOTED) each refused naming id and kind, nothing written" % len(cases),
          "unrefused or wrong: %s" % bad)
    # Accepted when recorded: WEAKENED on a candidate, DEMOTED on a promoted entry.
    acc = []
    for label, status, kind, mut in [("weakened", "candidate", rt.WEAKENED, muts[rt.WEAKENED]),
                                     ("demoted", "auto", rt.DEMOTED, lambda e: [dict(e, status="candidate")])]:
        root, e = _raw_world(os.path.join(tmp, "acc-" + label), status=status)
        changes = {ENTRY_ID: {"kind": kind, "reason": "owner accepted", "authority": AUTHORITY}}
        path = rt.write_checked(FAM_ID, mut(e), "recorded change", AUTHORITY, changes=changes, root=root)
        chain = rt.verify_chain(FAM_ID, root)
        acc.append((label, path.endswith("B1.json"), chain.ok, bl.generations(FAM_ID, root)))
    # Recorded with a blank authority is NOT a record.
    root, e = _raw_world(os.path.join(tmp, "acc-blank"))
    blank = _refused(rt.write_checked, FAM_ID, muts[rt.WEAKENED](e), "r", AUTHORITY,
                     changes={ENTRY_ID: {"kind": rt.WEAKENED, "reason": "r", "authority": ""}}, root=root)
    _gate("V-TCAND-REFUSE-ACCEPTED", all(a[1] and a[2] for a in acc) and blank is not None,
          "WEAKENED (candidate) and DEMOTED (promoted) written once changes[id] carries kind, reason and authority, "
          "verify_chain ok; the same WEAKENED with a blank authority is still refused",
          "accepted=%s blank_refused=%s" % (acc, blank))
    # Duplicate ids.
    root, e = _raw_world(os.path.join(tmp, "dupe"))
    before = bl.generations(FAM_ID, root)
    dmsg = _refused(rt.write_checked, FAM_ID, [dict(e), dict(e)], "dupe", AUTHORITY, root=root)
    _gate("V-TCAND-REFUSE-DUPLICATE", dmsg is not None and bl.generations(FAM_ID, root) == before,
          "write_checked with a duplicated id is refused and writes nothing", "msg=%r" % dmsg)


def gate_raw_still_detected(tmp):
    from modules.tower import baselines as bl, ratchet as rt
    out = {}
    for label, status, flip, kind in [("demotion", "auto", "candidate", rt.DEMOTED),
                                      ("promotion", "candidate", "auto", rt.PROMOTED)]:
        root, e = _raw_world(os.path.join(tmp, "raw-" + label), status=status)
        path = bl.write_generation(FAM_ID, [dict(e, status=flip)], "raw " + label, root=root)
        rep = rt.verify_chain(FAM_ID, root)
        out[label] = (path.endswith("B1.json"), {"generation": 1, "id": ENTRY_ID, "kind": kind} in rep.regressions,
                      rep.ok)
    ok = all(w and r and not o for w, r, o in out.values())
    _gate("V-TCAND-RAW-STILL-DETECTED", ok,
          "raw bl.write_generation still writes an unrecorded demotion and promotion (path unchanged), and "
          "verify_chain reports DEMOTED and PROMOTED at B1 (chain not ok)",
          "results (written, detected, chain_ok)=%s" % out)


def gate_cli_promote(tmp):
    import importlib.util
    from modules.tower import baselines as bl
    spec = importlib.util.spec_from_file_location("tcand_family_baseline_cli", str(ROOT / "tools" / "family_baseline.py"))
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    fx = Fixture(os.path.join(tmp, "cli"), status="candidate")
    saved = bl.BASELINES_DIR
    bl.BASELINES_DIR = str(fx.bl_dir)
    try:
        # Refusal first (no --authority), on a candidate that WOULD otherwise promote: isolates the missing flag.
        buf2 = io.StringIO()
        with contextlib.redirect_stdout(buf2):
            rc_no = cli.main(["promote-candidate", FAM_ID, ENTRY_ID, "--reason", REASON])
        gens_no = bl.generations(FAM_ID)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_ok = cli.main(["promote-candidate", FAM_ID, ENTRY_ID, "--reason", REASON, "--authority", AUTHORITY])
        gens_ok = bl.generations(FAM_ID)
    finally:
        bl.BASELINES_DIR = saved
    ok = (rc_no == 2 and "REFUSED" in buf2.getvalue() and gens_no == [0]
          and rc_ok == 0 and gens_ok == [0, 1])
    _gate("V-TCAND-CLI-PROMOTE", ok,
          "family_baseline promote-candidate without --authority prints REFUSED, returns 2, adds no generation; the "
          "same call with --authority returns 0 and adds exactly one (B1)",
          "rc_no=%s out_no=%r gens_no=%s rc_ok=%s gens_ok=%s" % (rc_no, buf2.getvalue()[:80], gens_no, rc_ok, gens_ok))


# ---------------------------------------------------------------------------------------------------------------
# Plan 02-02 task 3: every active_entries caller is DISCOVERED and carries an audit verdict
# (PR-COVERAGE-BY-CONSTRUCTION-001: the audited set is what exists, never what someone remembered).
# Each verdict says what the caller does with the entries and why excluding status "candidate" is right for it.
# ---------------------------------------------------------------------------------------------------------------
AUDIT = {
    "modules/tower/baselines.py":
        ("DEFINITION", "defines active_entries and candidate_entries; the exclusion lives here once"),
    "modules/gsd_x/cli.py":
        ("INJECTS", "family_block offers the active entries in the prompt and writes the consumption row the Stop "
                    "script later judges; a candidate must not be offered, so excluding it is the point"),
    "modules/tower/donegate.py":
        ("JUDGES", "judge() verdicts every active entry and sets would_block; a candidate must not be judged "
                   "or block, so excluding it is the point"),
    "modules/tower/ratchet.py":
        ("MENTION", "docstring only: says candidates are inert 'to baselines.active_entries'; ratchet._active and diff "
                    "deliberately keep candidates so a weakened candidate is still a regression"),
    "modules/tower/select.py":
        ("MENTION", "comment only: select_for_injection also drops candidates itself (defensive), callers already "
                    "pass baselines.active_entries"),
    "tools/founder_round.py":
        ("INJECTS", "context_for() hands the business_round baseline to compiler.compile_context as lens context; a "
                    "candidate is not yet a governing rule, so it must not appear (no candidate exists there today)"),
    "tools/o0_measure.py":
        ("MEASURES", "coverage_check() demands every B0 id be covered by exactly one probe; probes exist only for "
                     "enforced entries, so a candidate (not yet enforced) must not be demanded a probe"),
    "wiki/tools/cbr_probe.py":
        ("MEASURES", "read-only P1 real-data report (counts, check kinds, injected/deferred); reports what is in "
                     "force, and candidate_entries is the place to report candidates"),
    "wiki/raw/2026-10-01-cbr-internal-inventory.md":
        ("DOC", "historical inventory sentence that mentions the name; frozen record, never rewritten"),
    # Feature-branch callers (port onto feature/knowledge-acquisition, audited 2026-12-06).
    "modules/backlog_autopilot/promotion.py":
        ("PROMOTES", "promote() dedupes deltas against the rules in force before writing a generation; a candidate is "
                     "not in force, so a delta repeating one is not a repeat of a governing rule, and an id collision "
                     "with a candidate is still refused by ratchet.promote_with_evidence ('entry id .. already exists')"),
    "tools/asc_inherit_run.py":
        ("PROMOTES", "candidate_root() builds a throwaway web_surface root for a treated/control run and keeps the "
                     "promotable deltas via promotion.classify against the rules in force; same reasoning as promotion.py"),
    "tools/family_baseline.py":
        ("RETRIEVES", "rule_cmd prints the full content of rules in force and ledgers the retrieval; a candidate is not "
                      "a rule to apply, so `rule` must not hand it out (promote-candidate is the path that changes that)"),
    "tools/test_asc_b7.py": ("TEST", "asserts the B7 taste entry is live or a candidate generation is next; no candidate present"),
    "tools/test_asc_baseline.py": ("TEST", "asserts promotion on temp roots and the real web_surface chain; no candidate present"),
    "tools/test_taste_absorption.py": ("TEST", "asks whether an active entry carries a taste: check; no candidate present"),
    "tools/test_tower_fidelity.py": ("TEST", "re-reads the citations of the real active entries; no candidate present"),
    "tools/test_baseline_generations.py": ("TEST", "asserts revert/promote behaviour on real and temp chains; unaffected"),
    "tools/test_family_injection.py": ("TEST", "drives family_block and select on real families; no candidate present"),
    "tools/test_tower_checks.py": ("TEST", "collects real active entries to count check kinds; no candidate present"),
    "tools/test_tower_donegate.py": ("TEST", "compares judge entry count with active_entries; consistent by construction"),
    "tools/test_tower_ratchet.py": ("TEST", "asserts active_entries after revert on temp chains; unaffected"),
    "tools/test_tower_select.py": ("TEST", "real-population selection check; no candidate present"),
    # Callers that arrived with the 2026-12-16 branch merge (uaef/v1 and UWRE), audited then.
    "tools/test_uaef_w8.py": ("TEST", "asserts the UAEF entries are active and name a runnable detector; a candidate "
                                      "would not satisfy 'active', so excluding it is the point"),
    "tools/test_uwsre.py": ("TEST", "counts the security entries in force for web_surface; a candidate is not in force"),
    "tools/test_tower_hf_candidate.py": ("TEST", "this suite; asserts the candidate exclusion directly"),
}


def _discover_callers() -> list:
    r = subprocess.run(["git", "grep", "-l", "-w", "active_entries", "--", "modules", "tools", "hooks", "wiki"],
                       cwd=str(ROOT), capture_output=True, timeout=120)
    if r.returncode not in (0, 1):
        raise RuntimeError("git grep rc=%d %s" % (r.returncode, r.stderr.decode("utf-8", "replace")[:200]))
    return sorted(x.strip() for x in r.stdout.decode("utf-8").splitlines() if x.strip())


def _audit_diff(found: list, audit: dict) -> tuple:
    return sorted(set(found) - set(audit)), sorted(set(audit) - set(found))


def _real_candidate_count() -> tuple:
    """(generation files, entries, candidate entries) over the repository's real vault/tower/baselines."""
    files = sorted((ROOT / "vault" / "tower" / "baselines").glob("*/B*.json"))
    entries = cands = 0
    for p in files:
        for e in json.loads(p.read_text(encoding="utf-8")).get("entries", []):
            entries += 1
            cands += 1 if e.get("status") == "candidate" else 0
    return len(files), entries, cands


def gate_caller_audit():
    found = _discover_callers()
    unaudited, stale = _audit_diff(found, AUDIT)
    # Planted controls: the comparison must name an omitted path and a bogus one, or it could not have failed.
    drop = "tools/o0_measure.py"
    c_un, _ = _audit_diff(found, {k: v for k, v in AUDIT.items() if k != drop})
    _, c_stale = _audit_diff(found, dict(AUDIT, **{"modules/ghost/never_existed.py": ("TEST", "planted")}))
    control = c_un == [drop] and c_stale == ["modules/ghost/never_existed.py"]
    files, entries, cands = _real_candidate_count()
    classes = {}
    for k in found:
        classes[AUDIT.get(k, ("UNAUDITED",))[0]] = classes.get(AUDIT.get(k, ("UNAUDITED",))[0], 0) + 1
    ok = bool(found) and not unaudited and not stale and control
    _gate("V-TCAND-CALLER-AUDIT", ok,
          "git grep discovered %d files naming active_entries (%s); every one audited, no stale row; planted controls "
          "(row removed -> unaudited, bogus row -> stale) both reported; real data: %d generation files, %d entries, "
          "%d candidates (excluding candidates changes nothing on real data today)"
          % (len(found), ", ".join("%s=%d" % kv for kv in sorted(classes.items())), files, entries, cands),
          "unaudited caller(s): %s | stale audit row(s): %s | control_ok=%s (c_un=%s c_stale=%s)"
          % (unaudited, stale, control, c_un, c_stale))


def gate_review_no_flip(tmp):
    """Advisory from plan 02-01: can `family_baseline review` flip a candidate to reviewed? It must not."""
    import importlib.util
    from modules.tower import baselines as bl
    spec = importlib.util.spec_from_file_location("tcand_family_baseline_review", str(ROOT / "tools" / "family_baseline.py"))
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    res = {}
    saved = bl.BASELINES_DIR
    try:
        for label, status in (("candidate", "candidate"), ("auto", "auto")):
            fx = Fixture(os.path.join(tmp, "review-" + label), status=status)
            bl.BASELINES_DIR = str(fx.bl_dir)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli.main(["review", FAM_ID])
            latest = bl.latest(FAM_ID)
            res[label] = (rc, bl.generations(FAM_ID), latest["entries"][0]["status"], buf.getvalue())
    finally:
        bl.BASELINES_DIR = saved
    c, a = res["candidate"], res["auto"]
    # `review` is read-only: no generation written, status untouched; it lists `auto` entries (control) and not candidates.
    ok = (c[0] == 0 and c[1] == [0] and c[2] == "candidate" and ENTRY_ID not in c[3]
          and a[0] == 0 and a[1] == [0] and a[2] == "auto" and ENTRY_ID in a[3])
    _gate("V-TCAND-REVIEW-NO-FLIP", ok,
          "`family_baseline review` writes nothing: a candidate stays candidate (one generation, not listed); control: "
          "the same fixture as auto IS listed. The only writers of status reviewed are build-b0 (B0) and a raw write",
          "candidate=%s auto=%s" % (c[:3], a[:3]))


# ---------------------------------------------------------------------------------------------------------------
# Plan 02-03 task 1: HF-11 applicability on the real caller path (cli.family_block + modules/tower/families.surface_of)
# ---------------------------------------------------------------------------------------------------------------
HF_GATE = "modules.capability_runtime.human_first:classify"
P_EN = "build the tcand fixture widget onboarding screen for new users"
P_ES = "construye la pantalla de bienvenida del tcand fixture widget para usuarios nuevos"
P_HEADLESS = "build the tcand fixture widget rest api endpoint"
P_UNKNOWN = "build the tcand fixture widget dashboard and its api"
# Keys of a kind family row before this plan: the fixed ones plus select_for_injection's as_dict().
FAMILY_ROW_KEYS = {"ts", "sid", "kind", "family", "judged_under", "generation_sha256", "hits",
                   "injected", "deferred", "reasons", "overflow"}


def _surface(rows: list) -> dict:
    return (rows[0].get("surface") or {}) if rows else {}


def gate_applies(tmp):
    detail, ok = [], True
    for label, prompt in (("EN", P_EN), ("ES", P_ES)):
        fx = Fixture(os.path.join(tmp, "applies-" + label), surface_gate=HF_GATE)
        sid = "tcand-applies-" + label
        text = fx.family_block(sid, prompt)
        k = fx.kinds(sid)
        fam = k.get("family", [])
        sf = _surface(fam)
        _, _, parsed = fx.stop(fx.payload(sid))
        good = (bool(text) and len(fam) == 1 and sf.get("state") == "applicable" and sf.get("kind") == "end_user"
                and bool(sf.get("evidence")) and "family_abstained" not in k and _blocked(parsed)
                and ENTRY_ID in parsed.get("reason", ""))
        ok = ok and good
        detail.append("%s: text=%s family_rows=%d state=%s evidence=%s abstained=%d blocked=%s" % (
            label, bool(text), len(fam), sf.get("state"), sf.get("evidence"), len(k.get("family_abstained", [])),
            _blocked(parsed)))
    _gate("V-TCAND-APPLIES-EN", ok,
          "EN and ES user-facing prompts: family_block returns a block, writes ONE kind family row whose surface "
          "carries state applicable, kind end_user and non-empty evidence, no abstained row, and the real Stop script "
          "blocks naming %s (%s)" % (ENTRY_ID, "; ".join(detail)), "; ".join(detail))
    # V-TCAND-APPLIES-ES is the same fixture family under the Spanish prompt; reported as its own line so a
    # regression names the language.
    es = [d for d in detail if d.startswith("ES")]
    _gate("V-TCAND-APPLIES-ES", bool(es) and "state=applicable" in es[0] and "blocked=True" in es[0],
          "Spanish prompt (pantalla de bienvenida, usuarios nuevos): " + (es[0] if es else "missing"),
          "ES result: %s" % es)


def _abstain(tmp, name, prompt, **kw):
    fx = Fixture(os.path.join(tmp, name), surface_gate=kw.pop("surface_gate", HF_GATE))
    sid = "tcand-" + name
    text = fx.family_block(sid, prompt, **kw)
    k = fx.kinds(sid)
    rc, out, parsed = fx.stop(fx.payload(sid))
    return fx, sid, text, k, out, parsed


def gate_abstains_headless(tmp):
    fx, sid, text, k, out, parsed = _abstain(tmp, "abs-headless", P_HEADLESS)
    ab = k.get("family_abstained", [])
    sf = _surface(ab)
    ok = (text == "" and len(ab) == 1 and "family" not in k and sf.get("state") == "not_applicable"
          and sf.get("kind") == "headless" and not _blocked(parsed) and not out.strip())
    _gate("V-TCAND-ABSTAINS-HEADLESS", ok,
          "headless prompt: family_block returns '', writes one family_abstained row (state not_applicable, kind "
          "headless) and no kind family row; the Stop script does not block (APPLIES-EN is the control)",
          "text=%r abstained=%d family_rows=%d state=%s kind=%s blocked=%s" % (
              text[:40], len(ab), len(k.get("family", [])), sf.get("state"), sf.get("kind"), _blocked(parsed)))


def gate_abstains_unknown(tmp):
    fx, sid, text, k, out, parsed = _abstain(tmp, "abs-unknown", P_UNKNOWN)
    ab = k.get("family_abstained", [])
    sf = _surface(ab)
    ok = (text == "" and len(ab) == 1 and "family" not in k and sf.get("state") == "unknown"
          and not _blocked(parsed) and not out.strip())
    _gate("V-TCAND-ABSTAINS-UNKNOWN", ok,
          "mixed prompt (dashboard and its api): unknown is never applicable -- abstained row with state unknown, no "
          "kind family row, no Stop block",
          "text=%r abstained=%d family_rows=%d state=%s blocked=%s" % (
              text[:40], len(ab), len(k.get("family", [])), sf.get("state"), _blocked(parsed)))


def gate_abstains_kill(tmp):
    fx, sid, text, k, out, parsed = _abstain(tmp, "abs-kill", P_EN, CPP_HF_VALUE="off")
    ab = k.get("family_abstained", [])
    sf = _surface(ab)
    why = " ".join(sf.get("reasons", []))
    ok = (text == "" and len(ab) == 1 and "family" not in k and sf.get("state") == "not_applicable"
          and "CPP_HF_VALUE" in why and not _blocked(parsed) and not out.strip())
    _gate("V-TCAND-ABSTAINS-KILL", ok,
          "CPP_HF_VALUE=off with the EN user-facing prompt (the same prompt APPLIES-EN enforces): abstained, reason "
          "names CPP_HF_VALUE, Stop does not block",
          "text=%r abstained=%d family_rows=%d state=%s reasons=%r blocked=%s" % (
              text[:40], len(ab), len(k.get("family", [])), sf.get("state"), why, _blocked(parsed)))


def gate_abstains_refused_path(tmp):
    fx, sid, text, k, out, parsed = _abstain(tmp, "abs-refused", P_EN, surface_gate="os:getcwd")
    ab = k.get("family_abstained", [])
    sf = _surface(ab)
    why = " ".join(sf.get("reasons", []))
    fx2, sid2, text2, k2, _, _ = _abstain(tmp, "abs-import", P_EN, surface_gate="modules.tcand_no_such_module:classify")
    sf2 = _surface(k2.get("family_abstained", []))
    why2 = " ".join(sf2.get("reasons", []))
    ok = (text == "" and len(ab) == 1 and sf.get("state") == "unavailable" and "not a modules.* path" in why
          and not _blocked(parsed) and text2 == "" and sf2.get("state") == "unavailable"
          and "ModuleNotFoundError" in why2)
    _gate("V-TCAND-ABSTAINS-REFUSED-PATH", ok,
          "surface_gate os:getcwd is never imported: abstained with state unavailable and the reason 'not a modules.* "
          "path'; a modules.* path that does not import abstains as unavailable naming ModuleNotFoundError",
          "os: state=%s reasons=%r | missing module: state=%s reasons=%r | text=%r blocked=%s" % (
              sf.get("state"), why, sf2.get("state"), why2, text[:30], _blocked(parsed)))


def gate_abstain_bounded(tmp):
    from modules.gsd_x import cli
    fx = Fixture(os.path.join(tmp, "abs-bounded"), surface_gate=HF_GATE)
    sid = "tcand-abs-bounded"
    n = cli.MAX_OFFERS + 2
    for _ in range(n):
        fx.family_block(sid, P_HEADLESS)
    abstained = fx.kinds(sid).get("family_abstained", [])
    # Control: the abstain counter is its own key, so a user-facing prompt in the same session is still offered.
    text = fx.family_block(sid, P_EN)
    fam = fx.kinds(sid).get("family", [])
    ok = len(abstained) == cli.MAX_OFFERS and bool(text) and len(fam) == 1
    _gate("V-TCAND-ABSTAIN-BOUNDED", ok,
          "%d headless prompts in one session wrote exactly MAX_OFFERS=%d family_abstained rows; control: a "
          "user-facing prompt afterwards is still enforced (own counter key)" % (n, cli.MAX_OFFERS),
          "abstained=%d (want %d) later_text=%s family_rows=%d" % (len(abstained), cli.MAX_OFFERS, bool(text), len(fam)))


def gate_ungated_unchanged(tmp):
    fx = Fixture(os.path.join(tmp, "ungated"))
    sid = "tcand-ungated"
    text = fx.family_block(sid)
    k = fx.kinds(sid)
    fam = k.get("family", [])
    keys = set(fam[0]) if fam else set()
    gx = Fixture(os.path.join(tmp, "ungated-control"), surface_gate=HF_GATE)
    gx.family_block("tcand-ungated-c", P_EN)
    gkeys = set((gx.kinds("tcand-ungated-c").get("family") or [{}])[0])
    ok = (bool(text) and len(fam) == 1 and keys == FAMILY_ROW_KEYS and "family_abstained" not in k
          and gkeys == FAMILY_ROW_KEYS | {"surface"})
    _gate("V-TCAND-UNGATED-UNCHANGED", ok,
          "a family with no surface_gate writes a kind family row with exactly the pre-plan key set (%d keys), no "
          "surface key and no abstained row; control: the gated family's row is that set plus surface"
          % len(FAMILY_ROW_KEYS),
          "ungated_keys_extra=%s missing=%s abstained=%d gated_extra=%s" % (
              sorted(keys - FAMILY_ROW_KEYS), sorted(FAMILY_ROW_KEYS - keys), len(k.get("family_abstained", [])),
              sorted(gkeys - FAMILY_ROW_KEYS)))


# ---------------------------------------------------------------------------------------------------------------
# Plan 02-03 task 2: the candidate registry and scaffold_family (HF-23 inheritance)
# ---------------------------------------------------------------------------------------------------------------
REGISTRY = ROOT / "vault" / "tower" / "candidates" / "human_first_value.json"
ID_DESIGN = "human_first_value-design-md-present"
ID_VALUE = "human_first_value-value-declared"
P_APP = "an onboarding screen for new users"


@contextlib.contextmanager
def _in_root():
    """bl.verify_origin resolves a relative origin.file against the cwd: run from the repository root."""
    old = os.getcwd()
    os.chdir(str(ROOT))
    try:
        yield
    finally:
        os.chdir(old)


def _registry() -> dict:
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def _scaffold(base, fid, description, **kw):
    """scaffold_family into a private families dir and baselines root; returns (result, fam_dir, bl_root)."""
    from modules.tower import families as fm
    fam_dir, bl_root = os.path.join(base, "families"), os.path.join(base, "baselines")
    res = fm.scaffold_family(fid, kw.pop("name", fid), kw.pop("triggers", ["tcand app"]), description,
                             families_dir=fam_dir, root=bl_root, **kw)
    return res, fam_dir, bl_root


def gate_registry_shape():
    import importlib.util
    from modules.tower import baselines as bl
    reg = _registry()
    spec = importlib.util.spec_from_file_location("tcand_family_stop_registry_probe", str(STOP))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ents = reg.get("entries", [])
    bad, parsed = [], {}
    for e in ents:
        missing = [k for k in bl.REQUIRED if k not in e]
        na = mod.not_applicable("NO APLICA: %s: registry probe reason" % e.get("id"))
        parsed[e.get("id")] = e.get("id") in na
        if missing or e.get("status") != "candidate" or e.get("applies_when") != reg.get("surface_gate") \
                or not parsed[e.get("id")]:
            bad.append((e.get("id"), missing, e.get("status"), e.get("applies_when"), parsed[e.get("id")]))
    ok = [e.get("id") for e in ents] == [ID_DESIGN, ID_VALUE] and not bad and bool(reg.get("surface_gate"))
    _gate("V-TCAND-REGISTRY-SHAPE", ok,
          "registry loads with entries %s: every bl.REQUIRED field, status candidate, applies_when == the registry "
          "surface_gate, and each id round-trips through the ported script's NA_RX" % [e.get("id") for e in ents],
          "bad=%s ids=%s" % (bad, [e.get("id") for e in ents]))


def gate_registry_origin():
    from modules.tower import baselines as bl
    with _in_root():
        got = {e["id"]: bl.verify_origin(e) for e in _registry()["entries"]}
        # Control: a quote the file never held is not VERIFIED (the instrument can say no).
        e0 = dict(_registry()["entries"][0])
        e0["origin"] = dict(e0["origin"], quote="a sentence this file never held")
        ctl = bl.verify_origin(e0)
    ok = bool(got) and all(v == bl.VERIFIED for v in got.values()) and ctl != bl.VERIFIED
    _gate("V-TCAND-REGISTRY-ORIGIN", ok,
          "bl.verify_origin re-reads both cited lines in this repository: %s; control: an altered quote is %s"
          % (got, ctl), "origins=%s control=%s" % (got, ctl))


def gate_registry_evaluable(tmp):
    from modules.tower import checks as ck, donegate as dg, ratchet as rt
    ents = {e["id"]: e for e in _registry()["entries"]}
    rungs = {i: rt.check_rung(e["check"]) for i, e in ents.items()}
    worlds = [("no DESIGN.md", None, (dg.VIOLATED, dg.UNJUDGED)),
              ("DESIGN.md without value", "# Design\nexperience:\n  expressiveness: none\n",
               (dg.APPLIED_VERIFIED, dg.VIOLATED)),
              ("nested value key", "# Design\nexperience:\n  value:\n    claim: x\n",
               (dg.APPLIED_VERIFIED, dg.VIOLATED)),
              ("top-level value key", "# Design\nexperience:\n  expressiveness: none\nvalue:\n  claim: x\n",
               (dg.APPLIED_VERIFIED, dg.APPLIED_VERIFIED))]
    bad, seen = [], []
    for i, (label, body, want) in enumerate(worlds):
        repo = Path(tmp) / ("evaluable-%d" % i)
        repo.mkdir(parents=True)
        if body is not None:
            (repo / "DESIGN.md").write_text(body, encoding="utf-8")
        got = tuple(dg._FROM_CHECK.get(ck.evaluate(ents[k], str(repo)).outcome, dg.UNJUDGED)
                    for k in (ID_DESIGN, ID_VALUE))
        seen.append("%s -> %s" % (label, "/".join(got)))
        if got != want:
            bad.append((label, got, want))
    ok = all(r == 0 for r in rungs.values()) and len(rungs) == 2 and not bad
    _gate("V-TCAND-REGISTRY-EVALUABLE", ok,
          "both checks are rung 0 (evaluable); verdicts (design-md, value): %s" % "; ".join(seen),
          "rungs=%s mismatches=%s" % (rungs, bad))


def gate_inherit(tmp):
    from modules.tower import baselines as bl, families as fm, ratchet as rt
    res, fam_dir, bl_root = _scaffold(os.path.join(tmp, "inh"), "tcand_app", P_APP)
    b0 = bl.load_generation("tcand_app", 0, bl_root)
    fams = fm.load_families(fam_dir)
    fam_json = json.loads(Path(res["family_json"]).read_text(encoding="utf-8"))
    reg = _registry()
    reg_sha = hashlib.sha256(REGISTRY.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    chain = rt.verify_chain("tcand_app", bl_root)
    ok = (res["inherited"] == [ID_DESIGN, ID_VALUE] and [e["id"] for e in b0["entries"]] == [ID_DESIGN, ID_VALUE]
          and all(e["status"] == "candidate" for e in b0["entries"])
          and b0.get("inherited_from_sha256") == reg_sha and (b0.get("scaffold_surface") or {}).get("state") == "applicable"
          and fam_json.get("surface_gate") == reg["surface_gate"]
          and [f.surface_gate for f in fams] == [reg["surface_gate"]]
          and chain.ok and bl.generations("tcand_app", bl_root) == [0] and bl.active_entries("tcand_app", bl_root) == [])
    _gate("V-TCAND-INHERIT", ok,
          "scaffold_family('tcand_app', 'an onboarding screen for new users') wrote a family JSON with the registry "
          "surface_gate and a B0 holding both ids with status candidate, the registry sha256 and surface state "
          "applicable recorded; verify_chain ok; active_entries empty",
          "inherited=%s b0_ids=%s statuses=%s sha_ok=%s surface=%s fam_gate=%s chain_ok=%s active=%s" % (
              res["inherited"], [e["id"] for e in b0["entries"]], [e["status"] for e in b0["entries"]],
              b0.get("inherited_from_sha256") == reg_sha, b0.get("scaffold_surface"), fam_json.get("surface_gate"),
              chain.ok, bl.active_entries("tcand_app", bl_root)))


def _inherits_nothing(tmp, name, fid, description, want_state, **env):
    from modules.tower import baselines as bl
    with _env(**env):
        res, fam_dir, bl_root = _scaffold(os.path.join(tmp, name), fid, description)
    b0 = bl.load_generation(fid, 0, bl_root)
    fam_json = json.loads(Path(res["family_json"]).read_text(encoding="utf-8"))
    sf = b0.get("scaffold_surface") or {}
    ok = (res["inherited"] == [] and b0["entries"] == [] and "surface_gate" not in fam_json
          and sf.get("state") == want_state)
    return ok, "inherited=%s entries=%d family_has_gate=%s recorded_state=%s (want %s) reasons=%s" % (
        res["inherited"], len(b0["entries"]), "surface_gate" in fam_json, sf.get("state"), want_state, sf.get("reasons"))


def gate_inherit_variants(tmp):
    ok, ev = _inherits_nothing(tmp, "inh-headless", "tcand_api", "a rest api endpoint for billing exports",
                               "not_applicable")
    _gate("V-TCAND-INHERIT-HEADLESS", ok,
          "headless scaffold inherits nothing, its family JSON has no surface_gate, B0 records not_applicable (" + ev + ")", ev)
    ok, ev = _inherits_nothing(tmp, "inh-unknown", "tcand_mixed", "a dashboard and its api", "unknown")
    _gate("V-TCAND-INHERIT-UNKNOWN", ok,
          "mixed scaffold (dashboard and its api) inherits nothing and records unknown (" + ev + ")", ev)
    ok, ev = _inherits_nothing(tmp, "inh-kill", "tcand_killed", P_APP, "not_applicable", CPP_HF_VALUE="off")
    _gate("V-TCAND-INHERIT-KILL", ok,
          "CPP_HF_VALUE=off with the onboarding description inherits nothing (V-TCAND-INHERIT, same description, "
          "is the control) (" + ev + ")", ev)


def gate_scaffold_refuses(tmp):
    from modules.tower import baselines as bl, families as fm
    res, fam_dir, bl_root = _scaffold(os.path.join(tmp, "refuse"), "tcand_app", P_APP)
    path = Path(res["family_json"])
    before = (_sha(path), bl.generations("tcand_app", bl_root), sorted(os.listdir(fam_dir)))
    out = {}
    for label, fid in (("existing id", "tcand_app"), ("uppercase", "Tcand_App"), ("hyphen", "tcand-app"),
                       ("empty", ""), ("trailing newline", "tcand_x\n")):
        try:
            fm.scaffold_family(fid, "n", ["tcand app"], P_APP, families_dir=fam_dir, root=bl_root)
            out[label] = "WROTE"
        except ValueError as exc:
            out[label] = "refused"
            _ = exc
    # generations exist but no family JSON: refused as well, and the B0 is untouched.
    orphan_root = os.path.join(tmp, "refuse", "orphan-bl")
    from modules.tower import baselines as bl2
    bl2.write_generation("tcand_orphan", [], "orphan", root=orphan_root)
    try:
        fm.scaffold_family("tcand_orphan", "n", ["tcand app"], P_APP, families_dir=fam_dir, root=orphan_root)
        out["orphan generations"] = "WROTE"
    except ValueError:
        out["orphan generations"] = "refused"
    after = (_sha(path), bl.generations("tcand_app", bl_root), sorted(os.listdir(fam_dir)))
    leaked = [n for n in os.listdir(bl_root) if n != "tcand_app"]
    ok = all(v == "refused" for v in out.values()) and before == after and not leaked \
        and bl2.generations("tcand_orphan", orphan_root) == [0]
    _gate("V-TCAND-SCAFFOLD-REFUSES", ok,
          "%d refusals (%s), each writing nothing: the existing family JSON sha, its generation list and the families "
          "directory are unchanged and no new baseline directory appeared" % (len(out), ", ".join(out)),
          "results=%s before=%s after=%s leaked=%s" % (out, before, after, leaked))


# ---------------------------------------------------------------------------------------------------------------
# Plan 02-03 task 3: the phase done-gate end to end, the scaffold CLI, and the real vault guard
# ---------------------------------------------------------------------------------------------------------------
def _vault_state() -> tuple:
    """(git porcelain, real family ids, content digest) of the real vault/tower/families and vault/tower/baselines."""
    r = subprocess.run(["git", "status", "--porcelain", "--", "vault/tower/families", "vault/tower/baselines"],
                       cwd=str(ROOT), capture_output=True, timeout=120)
    porcelain = r.stdout.decode("utf-8", "replace") if r.returncode == 0 else "GIT_RC_%d" % r.returncode
    from modules.tower import families as fm
    ids = [f.id for f in fm.load_families(os.path.join(str(ROOT), "vault", "tower", "families"))]
    return porcelain, ids, _tree_digest(ROOT, ("vault/tower/families", "vault/tower/baselines"))


def _tree_digest(base: Path, subdirs) -> str:
    """sha256 over every file under base/<subdir> (relative path + bytes), sorted."""
    h = hashlib.sha256()
    for sub in subdirs:
        for p in sorted((base / sub).rglob("*")):
            if p.is_file():
                h.update(str(p.relative_to(base)).encode("utf-8"))
                h.update(p.read_bytes())
    return h.hexdigest()


# Captured at import = suite start, before any gate (including the pre-plan-03 gates) ran.
_VAULT_AT_START = _vault_state()


class World(Fixture):
    """Fixture's Stop/ledger helpers over a world that holds NO family yet (the family is scaffolded in)."""

    def __init__(self, base: str):
        self.base = Path(base)
        self.fam_dir, self.bl_dir = self.base / "families", self.base / "baselines"
        self.state, self.home = self.base / "state", self.base / "home"
        self.repo, self.repo_ok = self.base / "repo", self.base / "repo-with-design"
        for d in (self.fam_dir, self.bl_dir, self.state, self.home, self.repo, self.repo_ok):
            d.mkdir(parents=True, exist_ok=True)
        self._n = 0

    def payload_in(self, sid: str, repo: Path) -> dict:
        p = self.payload(sid)
        p["cwd"] = str(repo)
        return p


def _load_cli():
    import importlib.util
    spec = importlib.util.spec_from_file_location("tcand_family_baseline_scaffold", str(ROOT / "tools" / "family_baseline.py"))
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    return cli


def _run_cli(cli, argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = cli.main(argv)
    return rc, buf.getvalue()


def gate_e2e(tmp):
    """The phase done-gate (02-CONTEXT.md): scaffold -> inert -> promote -> Stop blocks -> DESIGN.md -> no block ->
    headless abstains -> a weakening generation is refused. One hermetic world, every step through the real path."""
    from modules.tower import baselines as bl, ratchet as rt
    cli = _load_cli()
    w = World(os.path.join(tmp, "e2e"))
    fid = "tcand_app"
    prompt = "build the tcand app onboarding screen for new users"
    headless = "build the tcand app rest api endpoint"
    steps, bad = [], []

    def step(name, cond, ev):
        steps.append("%s=%s" % (name, "ok" if cond else "FAIL"))
        if not cond:
            bad.append("%s: %s" % (name, ev))

    saved = bl.BASELINES_DIR
    try:
        rc, out = _run_cli(cli, ["scaffold", fid, "--name", "TCAND app", "--triggers", "tcand app",
                                 "--description", P_APP, "--families-dir", str(w.fam_dir),
                                 "--baselines-root", str(w.bl_dir)])
        info = json.loads(out) if rc == 0 else {}
        step("scaffold", rc == 0 and info.get("inherited") == [ID_DESIGN, ID_VALUE], "rc=%s out=%r" % (rc, out[:200]))
        # 1. candidate only: inert.
        t0 = w.family_block("e2e-inert", prompt)
        k0 = w.kinds("e2e-inert")
        _, o0, p0 = w.stop(w.payload_in("e2e-inert", w.repo))
        step("inert", t0 == "" and "family" not in k0 and "family_abstained" not in k0 and not _blocked(p0)
             and not o0.strip(), "text=%r kinds=%s blocked=%s" % (t0[:40], sorted(k0), _blocked(p0)))
        # 2. recorded promotion of both entries (CLI, run from the repository root).
        bl.BASELINES_DIR = str(w.bl_dir)
        rcs = []
        with _in_root():
            for eid in (ID_DESIGN, ID_VALUE):
                rcs.append(_run_cli(cli, ["promote-candidate", fid, eid, "--reason", REASON, "--authority", AUTHORITY])[0])
        gens = bl.generations(fid, str(w.bl_dir))
        chain = rt.verify_chain(fid, str(w.bl_dir))
        kinds = [((bl.load_generation(fid, n, str(w.bl_dir)).get("changes") or {}).get(i) or {}).get("kind")
                 for n, i in ((1, ID_DESIGN), (2, ID_VALUE))]
        step("promote", rcs == [0, 0] and gens == [0, 1, 2] and chain.ok and kinds == [rt.PROMOTED, rt.PROMOTED],
             "rcs=%s gens=%s chain_ok=%s kinds=%s" % (rcs, gens, chain.ok, kinds))
        # 3. promoted + user-facing + no DESIGN.md: the real Stop script blocks.
        t1 = w.family_block("e2e-block", prompt)
        fam1 = w.kinds("e2e-block").get("family", [])
        _, _, p1 = w.stop(w.payload_in("e2e-block", w.repo))
        step("blocks", bool(t1) and len(fam1) == 1 and _surface(fam1).get("state") == "applicable" and _blocked(p1)
             and ID_DESIGN in p1.get("reason", ""), "text=%s rows=%d blocked=%s reason=%r" % (
                 bool(t1), len(fam1), _blocked(p1), (p1 or {}).get("reason", "")[:120]))
        # 3b. measured, not designed: one user-facing prompt writes the kind family row, so a later headless prompt in
        # the SAME session does not undo the enforcement (session-level, not prompt-level).
        w.family_block("e2e-persist", prompt)
        w.family_block("e2e-persist", headless)
        _, _, pp = w.stop(w.payload_in("e2e-persist", w.repo))
        step("session-persists", _blocked(pp), "blocked=%s" % _blocked(pp))
        # 4. DESIGN.md declares a top-level value: -> no block.
        (w.repo_ok / "DESIGN.md").write_text("# Design\nexperience:\n  expressiveness: none\nvalue:\n  claim: x\n",
                                            encoding="utf-8")
        w.family_block("e2e-ok", prompt)
        _, o2, p2 = w.stop(w.payload_in("e2e-ok", w.repo_ok))
        step("no-block-with-design", not _blocked(p2) and not o2.strip(), "blocked=%s out=%r" % (_blocked(p2), o2[:80]))
        # 5. headless prompt on the promoted family abstains; Stop does not block even without DESIGN.md.
        th = w.family_block("e2e-headless", headless)
        kh = w.kinds("e2e-headless")
        _, oh, ph = w.stop(w.payload_in("e2e-headless", w.repo))
        step("headless-abstains", th == "" and "family" not in kh and len(kh.get("family_abstained", [])) == 1
             and not _blocked(ph) and not oh.strip(), "text=%r kinds=%s blocked=%s" % (th[:40], sorted(kh), _blocked(ph)))
        # 6. a weakening generation is refused, nothing written.
        before = bl.generations(fid, str(w.bl_dir))
        weak = [dict(e, check="registry:some.check") if e["id"] == ID_DESIGN else e
                for e in bl.latest(fid, str(w.bl_dir))["entries"]]
        msg = _refused(rt.write_checked, fid, weak, "make it pass", AUTHORITY, root=str(w.bl_dir))
        after = bl.generations(fid, str(w.bl_dir))
        step("weakening-refused", msg is not None and ID_DESIGN in msg and rt.WEAKENED in msg and after == before,
             "msg=%r before=%s after=%s" % (msg, before, after))
        final = rt.verify_chain(fid, str(w.bl_dir))
        step("chain", final.ok and not final.regressions and not final.tampered, "chain=%s" % (final,))
    finally:
        bl.BASELINES_DIR = saved
    _gate("V-TCAND-E2E", not bad,
          "scaffold (CLI) -> candidate inert -> promote both (recorded B1, B2, chain ok) -> user-facing session in a "
          "repo without DESIGN.md is blocked naming %s -> no block once DESIGN.md declares a top-level value: -> a "
          "headless prompt abstains -> a weakening generation is refused with nothing written (%s)"
          % (ID_DESIGN, ", ".join(steps)), "; ".join(bad))


def gate_cli_scaffold(tmp):
    cli = _load_cli()
    base = Path(tmp) / "cli-scaffold"
    ok_dirs = ["--families-dir", str(base / "f"), "--baselines-root", str(base / "b")]
    common = ["scaffold", "tcand_cli", "--name", "N", "--triggers", "tcand cli", "--description", P_APP]
    rc, out = _run_cli(cli, common + ok_dirs)
    info = json.loads(out) if rc == 0 else {}
    wrote = sorted(os.listdir(base)) if base.is_dir() else []
    refusals = {}
    for label, extra in (("no dirs", []), ("no --families-dir", ok_dirs[2:]), ("no --baselines-root", ok_dirs[:2])):
        base2 = Path(tmp) / ("cli-scaffold-refused-" + label.replace(" ", "-"))
        argv = common + [a if not a.startswith(str(base)) else a.replace(str(base), str(base2)) for a in extra]
        rc2, out2 = _run_cli(cli, argv)
        refusals[label] = (rc2, "REFUSED" in out2, base2.exists())
    # Usage text names the subcommand.
    ok = (rc == 0 and info.get("inherited") == [ID_DESIGN, ID_VALUE] and wrote == ["b", "f"]
          and all(v == (2, True, False) for v in refusals.values()) and "scaffold" in (cli.__doc__ or ""))
    _gate("V-TCAND-CLI-SCAFFOLD", ok,
          "scaffold with temp --families-dir/--baselines-root returns 0 and inherits both entries; without either "
          "directory flag it prints REFUSED, returns 2 and creates nothing (%s)" % refusals,
          "rc=%s out=%r wrote=%s refusals=%s" % (rc, out[:120], wrote, refusals))


def gate_real_vault_untouched():
    now = _vault_state()
    # Control: the instrument can see a change -- the same digest over a COPY of the real tree differs once one
    # byte is appended to one file (and equals the real digest before that).
    cp = Path(tempfile.mkdtemp(prefix="tcand_vault_ctl_"))
    try:
        shutil.copytree(str(ROOT / "vault" / "tower" / "families"), str(cp / "vault" / "tower" / "families"))
        shutil.copytree(str(ROOT / "vault" / "tower" / "baselines"), str(cp / "vault" / "tower" / "baselines"))
        subs = ("vault/tower/families", "vault/tower/baselines")
        same = _tree_digest(cp, subs) == now[2]
        victim = sorted((cp / "vault" / "tower" / "families").glob("*.json"))[0]
        victim.write_bytes(victim.read_bytes() + b" ")
        differs = _tree_digest(cp, subs) != now[2]
    finally:
        shutil.rmtree(str(cp), ignore_errors=True)
    ok = now == _VAULT_AT_START and same and differs and bool(now[1])
    _gate("V-TCAND-REAL-VAULT-UNTOUCHED", ok,
          "vault/tower/families and vault/tower/baselines: git porcelain %r, the real family ids %s and the content "
          "digest are identical at suite end and suite start; no family landed in the real vault"
          % (now[0], now[1]),
          "start=%s end=%s" % (_VAULT_AT_START, now))


PLAN_03_GATES = [gate_applies, gate_abstains_headless, gate_abstains_unknown, gate_abstains_kill,
                 gate_abstains_refused_path, gate_abstain_bounded, gate_ungated_unchanged,
                 lambda tmp: gate_registry_shape(), lambda tmp: gate_registry_origin(), gate_registry_evaluable,
                 gate_inherit, gate_inherit_variants, gate_scaffold_refuses,
                 gate_e2e, gate_cli_scaffold, lambda tmp: gate_real_vault_untouched()]


# ---------------------------------------------------------------------------------------------------------------
# Plan 02-04: mutation proof (HF-11 "planted mutant fails"; a harness failure is UNKNOWN, never a green certificate).
#
# The child is THIS file run with TCAND_MUTATION_CHILD=1. In child mode the whole mutation section is skipped, so a
# child can never recurse and never mutates anything. Mirrors tools/test_human_first_value.py (it is a test file, not a
# library, so nothing is imported from it). Mutants run one at a time, each child under a timeout, the file restore in a
# finally block, and the harness refuses to mutate a file that is dirty or to restore over a file someone else changed.
# ---------------------------------------------------------------------------------------------------------------
CHILD_ENV = "TCAND_MUTATION_CHILD"
CHILD_TIMEOUT = 300
_FAIL_LINE = re.compile(r"^  FAIL (V-TCAND-[A-Z0-9-]+):", re.M)
_PASS_LINE = re.compile(r"TCAND_PASS=(\d+)/(\d+)")


def _child_mode() -> bool:
    return os.environ.get(CHILD_ENV) == "1"


class ChildRun:
    def __init__(self, rc, timed_out, stdout, stderr):
        self.rc, self.timed_out, self.stdout, self.stderr = rc, timed_out, stdout, stderr
        self.failed_gates = _FAIL_LINE.findall(stdout or "")
        m = _PASS_LINE.search(stdout or "")
        self.passed, self.total = (int(m.group(1)), int(m.group(2))) if m else (None, None)

    @property
    def clean(self) -> bool:
        """Exit 0, no FAIL line, and a summary line saying every gate passed."""
        return (self.rc == 0 and not self.timed_out and not self.failed_gates and self.total is not None
                and self.passed == self.total and self.total > 0)


def _run_child(cmd=None, timeout=CHILD_TIMEOUT, env_extra=None) -> ChildRun:
    cmd = cmd or [sys.executable, "-B", str(Path(__file__).resolve())]
    env = {**os.environ, CHILD_ENV: "1", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
    env.pop("CPP_TOWER_STATE_DIR", None)              # a child must never inherit the host's real state dir
    env.update(env_extra or {})
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), env=env, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        return ChildRun(None, True, out, "")
    return ChildRun(p.returncode, False, p.stdout, p.stderr)


class MutResult:
    """status: CAUGHT | WRONG_GATE | SURVIVED | CRASHED | TIMEOUT | ANCHOR_INVALID | DIRTY_BEFORE
    | CHANGED_BY_OTHER_WRITER | RESTORE_MISMATCH. Only CAUGHT is a kill; every other status is a failure of the
    mutant gate (SURVIVED = the suite did not notice; the rest = UNKNOWN, the harness could not say)."""

    def __init__(self, status, detail="", gates=(), run=None, sha_ok=None):
        self.status, self.detail, self.gates, self.run, self.sha_ok = status, detail, list(gates), run, sha_ok


def _path_dirty(path: Path) -> bool:
    """True when git reports any change to `path`, or when git cannot say (unknown is treated as dirty)."""
    r = subprocess.run(["git", "status", "--porcelain=v1", "--untracked-files=all", "--", str(path)],
                       cwd=str(ROOT), capture_output=True, timeout=60)
    return r.returncode != 0 or bool(r.stdout.strip())


def run_mutant(path: Path, anchor: str, replacement: str, expect_gate: str | None = None, child=None,
               between=None, dirty_check=None) -> MutResult:
    """Plant one defect, run the child, restore in `finally`; return what was observed.

    Fails closed: an anchor that does not occur exactly once edits nothing; a file that is dirty before the run is
    not mutated; the restore happens only if the file still holds the bytes WE wrote (otherwise another writer changed
    it and we refuse to clobber their work). `between(path)` is a test hook that simulates that other writer.
    """
    child = child or _run_child
    dirty_check = _path_dirty if dirty_check is None else dirty_check
    if dirty_check(path):
        return MutResult("DIRTY_BEFORE", "%s has uncommitted changes (or git could not say); not mutated" % path.name)
    original = path.read_bytes()
    original_sha = hashlib.sha256(original).hexdigest()
    a, r = anchor.encode("utf-8"), replacement.encode("utf-8")
    if b"\r\n" in original:                           # match the file's own line endings
        a, r = a.replace(b"\n", b"\r\n"), r.replace(b"\n", b"\r\n")
    n = original.count(a)
    if n != 1:
        return MutResult("ANCHOR_INVALID", "anchor occurs %d times in %s, need exactly 1; nothing edited" % (n, path.name))
    mutated = original.replace(a, r, 1)
    if mutated == original:
        return MutResult("ANCHOR_INVALID", "replacement equals anchor; nothing to plant")
    mutated_sha = hashlib.sha256(mutated).hexdigest()
    run, other_writer, restored = None, False, False
    path.write_bytes(mutated)
    try:
        run = child()
        if between is not None:
            between(path)
    finally:
        current = path.read_bytes()
        if hashlib.sha256(current).hexdigest() == mutated_sha:
            path.write_bytes(original)
            restored = hashlib.sha256(path.read_bytes()).hexdigest() == original_sha
        else:
            other_writer = True                       # refuse to overwrite
    if other_writer:
        return MutResult("CHANGED_BY_OTHER_WRITER", "%s changed during the run (neither original nor mutant bytes); "
                         "left untouched" % path.name, run=run, sha_ok=False)
    if not restored:
        return MutResult("RESTORE_MISMATCH", "%s: restored bytes differ from the original" % path.name, run=run,
                         sha_ok=False)
    if run.timed_out:
        return MutResult("TIMEOUT", "child timed out; the suite said nothing", run=run, sha_ok=True)
    if run.rc == 0:
        return MutResult("SURVIVED", "child exited 0 (%s/%s): the suite did not notice the defect" % (
            run.passed, run.total), run=run, sha_ok=True)
    if not run.failed_gates:
        return MutResult("CRASHED", "child rc=%s with no FAIL line (a crash is not a gate): %s" % (
            run.rc, (run.stderr or "")[-160:].strip()), run=run, sha_ok=True)
    if expect_gate is not None and expect_gate not in run.failed_gates:
        return MutResult("WRONG_GATE", "failing %s, expected %s" % (run.failed_gates, expect_gate), run.failed_gates,
                         run, True)
    return MutResult("CAUGHT", "", run.failed_gates, run, True)


def _git_dirty_set() -> frozenset:
    r = subprocess.run(["git", "status", "--porcelain=v1", "--untracked-files=all"], cwd=str(ROOT),
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError("git status failed: %s" % r.stderr.strip()[:120])
    return frozenset(r.stdout.splitlines())


# One row per load-bearing decision. `expect` is the gate that must be among the failing names; it was written down
# BEFORE the first run (not fitted to it). A mutant "caught" only by an unrelated gate is reported WRONG_GATE.
def _p(rel: str) -> Path:
    return ROOT / rel


MUTANTS = [
    {"name": "active_entries-excludes-only-reverted", "gate": "V-TCAND-MUTANT-ACTIVE",
     "path": _p("modules/tower/baselines.py"),
     "anchor": 'if e.get("status") not in ("reverted", CANDIDATE)]',
     "replace": 'if e.get("status") not in ("reverted",)]',
     "expect": "V-TCAND-INERT"},
    {"name": "select-injects-candidates", "gate": "V-TCAND-MUTANT-SELECT",
     "path": _p("modules/tower/select.py"),
     "anchor": '    entries = [e for e in entries if e.get("status") != "candidate"]\n',
     "replace": '    entries = list(entries)\n',
     "expect": "V-TCAND-INERT-SELECT"},
    {"name": "ratchet-diff-stops-emitting-DEMOTED", "gate": "V-TCAND-MUTANT-DEMOTED",
     "path": _p("modules/tower/ratchet.py"),
     "anchor": 'if was != bl.CANDIDATE and now == bl.CANDIDATE:',
     "replace": 'if False:',
     "expect": "V-TCAND-REFUSE-WEAKENING"},
    {"name": "write_checked-skips-its-refusal", "gate": "V-TCAND-MUTANT-CHECKED",
     "path": _p("modules/tower/ratchet.py"),
     "anchor": '        if unrecorded:\n',
     "replace": '        if False:\n',
     "expect": "V-TCAND-REFUSE-WEAKENING"},
    {"name": "promote_candidate-drops-the-rung-0-requirement", "gate": "V-TCAND-MUTANT-RUNG",
     "path": _p("modules/tower/ratchet.py"),
     "anchor": '    if rung != 0:\n',
     "replace": '    if False:\n',
     "expect": "V-TCAND-PROMOTE-REFUSED"},
    {"name": "promote_candidate-drops-the-VERIFIED-origin-requirement", "gate": "V-TCAND-MUTANT-ORIGIN",
     "path": _p("modules/tower/ratchet.py"),
     "anchor": '    if origin != bl.VERIFIED:\n',
     "replace": '    if False:\n',
     "expect": "V-TCAND-PROMOTE-REFUSED"},
    {"name": "family_block-treats-every-gated-family-as-applicable", "gate": "V-TCAND-MUTANT-SURFACE",
     "path": _p("modules/gsd_x/cli.py"),
     "anchor": '                if surface["state"] != "applicable":\n',
     "replace": '                if False:\n',
     "expect": "V-TCAND-ABSTAINS-HEADLESS"},
    {"name": "scaffold_family-inherits-regardless-of-surface", "gate": "V-TCAND-MUTANT-INHERIT",
     "path": _p("modules/tower/families.py"),
     "anchor": 'inherited = [dict(e) for e in reg_entries] if surface["state"] == "applicable" else []',
     "replace": 'inherited = [dict(e) for e in reg_entries]',
     "expect": "V-TCAND-INHERIT-HEADLESS"},
    # The mutated writer would reach the real ~/.claude, so this child runs with HOME pointed at a temp dir (HR-001).
    {"name": "tower_dir-ignores-CPP_TOWER_STATE_DIR", "gate": "V-TCAND-MUTANT-STATE-DIR", "temp_home": True,
     "path": _p("modules/gsd_x/cli.py"),
     "anchor": 'Path(os.environ.get("CPP_TOWER_STATE_DIR") or (Path.home() / ".claude" / "state" / "tower"))',
     "replace": '(Path.home() / ".claude" / "state" / "tower")',
     "expect": "V-TCAND-PORT-STATE-DIR"},
    {"name": "Stop-chain-loses-the-family_donegate_stop-line", "gate": "V-TCAND-MUTANT-STANZA",
     "path": _p("hooks/hook-dispatcher.js"),
     "anchor": "    { exe: PY_EXE, script: '../skills/claude-power-pack/tools/family_donegate_stop.py', timeoutMs: 8000 },\n",
     "replace": "",
     "expect": "V-TCAND-PORT-WIRED"},
    {"name": "registry-check-becomes-prose", "gate": "V-TCAND-MUTANT-REGISTRY",
     "path": _p("vault/tower/candidates/human_first_value.json"),
     "anchor": '"check": "file:DESIGN.md",',
     "replace": '"check": "the design file should exist",',
     "expect": "V-TCAND-REGISTRY-EVALUABLE"},
]
_MUT_RESULTS: dict = {}


def _mutation_gates(tmp) -> None:
    """The harness is only evidence if it can say no: controls first, then the harness's own refusals."""
    py = sys.executable
    # --- V-TCAND-MUTATION-CONTROL -------------------------------------------------------------------------------
    base_inert = MUTANTS[0]
    control = _run_child()
    inert = run_mutant(base_inert["path"], base_inert["anchor"],
                       base_inert["anchor"] + "\n    # tcand inert mutant: a comment, no behaviour")
    fake_bad = _run_child(cmd=[py, "-c", "print('  OK   V-TCAND-A: x'); print('  FAIL V-TCAND-B: y'); "
                                         "print('TCAND_PASS=1/2'); raise SystemExit(1)"], timeout=30)
    fake_good = _run_child(cmd=[py, "-c", "print('  OK   V-TCAND-A: x'); print('TCAND_PASS=2/2')"], timeout=30)
    fake_lie = _run_child(cmd=[py, "-c", "print('TCAND_PASS=1/2')"], timeout=30)       # rc 0 but not every gate passed
    ok = (control.clean and inert.status == "SURVIVED" and inert.run is not None and inert.run.clean
          and fake_bad.failed_gates == ["V-TCAND-B"] and (fake_bad.passed, fake_bad.total) == (1, 2) and not fake_bad.clean
          and fake_good.clean and not fake_lie.clean)
    _gate("V-TCAND-MUTATION-CONTROL", ok,
          "unmutated child rc=0 with TCAND_PASS=%s/%s and no FAIL line; an inert mutant (a comment appended in "
          "active_entries) also passes clean; a fake child's FAIL line and counts are parsed (1/2, V-TCAND-B), a fake "
          "all-pass child is clean and a fake rc-0 child that says 1/2 is not" % (control.passed, control.total),
          "UNKNOWN: harness unreliable -- control rc=%s timed_out=%s failed=%s passed=%s/%s | inert status=%s %s failing=%s | "
          "fake_bad=%s fake_good_clean=%s fake_lie_clean=%s" % (
              control.rc, control.timed_out, control.failed_gates, control.passed, control.total, inert.status,
              inert.detail, inert.gates, fake_bad.failed_gates, fake_good.clean, fake_lie.clean))
    # --- V-TCAND-MUTATION-HARNESS (the harness's own refusals, on throwaway files) ------------------------------
    d = Path(tmp) / "mut-harness"
    d.mkdir(parents=True, exist_ok=True)

    def probe(name: str, body: bytes = b"alpha beta\nbeta gamma\n") -> Path:
        p = d / name
        p.write_bytes(body)
        return p

    never = lambda p: False
    fail_b = lambda: ChildRun(1, False, "  FAIL V-TCAND-B: y\nTCAND_PASS=0/1\n", "")
    got = {}
    f = probe("missing.txt")
    got["anchor-missing"] = (run_mutant(f, "zzz", "q", "V-TCAND-B", fail_b, dirty_check=never).status == "ANCHOR_INVALID"
                             and f.read_bytes() == b"alpha beta\nbeta gamma\n")
    f = probe("twice.txt")
    got["anchor-twice"] = (run_mutant(f, "beta", "q", "V-TCAND-B", fail_b, dirty_check=never).status == "ANCHOR_INVALID"
                           and f.read_bytes() == b"alpha beta\nbeta gamma\n")
    f = probe("normal.txt")
    r = run_mutant(f, "alpha", "ALPHA", "V-TCAND-B", fail_b, dirty_check=never)
    got["caught+restored"] = r.status == "CAUGHT" and r.sha_ok and f.read_bytes() == b"alpha beta\nbeta gamma\n"
    f = probe("wrong.txt")
    got["wrong-gate"] = run_mutant(f, "alpha", "ALPHA", "V-TCAND-Z", fail_b, dirty_check=never).status == "WRONG_GATE"
    got["survived"] = run_mutant(probe("surv.txt"), "alpha", "ALPHA", "V-TCAND-B",
                                 lambda: ChildRun(0, False, "TCAND_PASS=1/1\n", ""), dirty_check=never).status == "SURVIVED"
    got["crash-is-not-a-kill"] = run_mutant(probe("crash.txt"), "alpha", "ALPHA", "V-TCAND-B",
                                            lambda: ChildRun(1, False, "Traceback\n", "boom"),
                                            dirty_check=never).status == "CRASHED"
    f = probe("timeout.txt")
    got["timeout"] = (run_mutant(f, "alpha", "ALPHA", "V-TCAND-B",
                                 lambda: _run_child(cmd=[py, "-c", "import time; time.sleep(30)"], timeout=1),
                                 dirty_check=never).status == "TIMEOUT" and f.read_bytes() == b"alpha beta\nbeta gamma\n")
    f = probe("other.txt")
    other = b"another writer was here\n"
    r = run_mutant(f, "alpha", "ALPHA", "V-TCAND-B", fail_b, between=lambda p: p.write_bytes(other), dirty_check=never)
    got["other-writer-not-clobbered"] = r.status == "CHANGED_BY_OTHER_WRITER" and f.read_bytes() == other
    f = probe("dirty.txt")
    called = []
    r = run_mutant(f, "alpha", "ALPHA", "V-TCAND-B", lambda: called.append(1) or fail_b(), dirty_check=lambda p: True)
    got["dirty-not-mutated"] = r.status == "DIRTY_BEFORE" and not called and f.read_bytes() == b"alpha beta\nbeta gamma\n"
    # _path_dirty against a real throwaway repository: clean tracked file -> False, edited -> True, untracked -> True.
    repo = Path(tmp) / "mut-dirty-repo"
    repo.mkdir()
    gitc = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                                      "-c", "core.hooksPath=/dev/null", *a], cwd=str(repo), capture_output=True,
                                     timeout=60)
    tracked = repo / "t.txt"
    tracked.write_text("x\n", encoding="utf-8")
    ready = gitc("init", "-q").returncode == 0 and gitc("add", "t.txt").returncode == 0 \
        and gitc("commit", "-q", "--no-verify", "-m", "t").returncode == 0
    seen = []
    if ready:
        def dirty(p):
            r2 = subprocess.run(["git", "status", "--porcelain=v1", "--untracked-files=all", "--", str(p)],
                                cwd=str(repo), capture_output=True, timeout=60)
            return r2.returncode != 0 or bool(r2.stdout.strip())
        seen.append(dirty(tracked))
        tracked.write_text("y\n", encoding="utf-8")
        seen.append(dirty(tracked))
        (repo / "u.txt").write_text("u\n", encoding="utf-8")
        seen.append(dirty(repo / "u.txt"))
    got["dirty-probe"] = ready and seen == [False, True, True]
    # And the real _path_dirty must call this very test file's tree something it can say yes to.
    got["real-dirty-probe-runs"] = isinstance(_path_dirty(Path(__file__).resolve()), bool)
    _gate("V-TCAND-MUTATION-HARNESS", all(got.values()),
          "run_mutant refuses a missing or repeated anchor, a dirty file and a concurrent writer (their bytes survive), "
          "restores byte-identically after a kill, and reports WRONG_GATE, SURVIVED, CRASHED and TIMEOUT instead of a "
          "kill (%s)" % ", ".join(sorted(got)),
          "UNKNOWN: failed harness behaviours: %s" % [k for k, v in got.items() if not v])
    # --- the mutants --------------------------------------------------------------------------------------------
    targets = sorted({m["path"] for m in MUTANTS})
    before_bytes = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in targets}
    before_dirty = _git_dirty_set()
    rows = []
    for m in MUTANTS:
        if not control.clean:
            _gate(m["gate"], False, "", "UNKNOWN: not run -- the unmutated control child was not clean, so no mutant "
                                        "can be judged (%s)" % m["name"])
            rows.append((m["name"], m["path"].relative_to(ROOT).as_posix(), m["expect"], "NOT_RUN", "-"))
            continue
        env_extra, home = None, None
        if m.get("temp_home"):
            home = tempfile.mkdtemp(prefix="tcand_mut_home_")
            env_extra = {"HOME": home, "USERPROFILE": home}
        try:
            res = run_mutant(m["path"], m["anchor"], m["replace"], m["expect"],
                             child=(lambda e=env_extra: _run_child(env_extra=e)))
        finally:
            if home:
                shutil.rmtree(home, ignore_errors=True)
        _MUT_RESULTS[m["name"]] = res
        rows.append((m["name"], m["path"].relative_to(ROOT).as_posix(), m["expect"],
                     ",".join(res.gates) or res.status, res.sha_ok))
        _gate(m["gate"], res.status == "CAUGHT",
              "%s: child failed %s (expected %s among them); file restored byte-identically" % (
                  m["name"], ",".join(res.gates), m["expect"]),
              ("UNKNOWN: " if res.status not in ("SURVIVED", "WRONG_GATE") else "") + "%s %s: %s" % (
                  m["name"], res.status, res.detail))
    # --- V-TCAND-MUTATION-RESTORED -------------------------------------------------------------------------------
    after_bytes = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in targets}
    diff = subprocess.run(["git", "diff", "--quiet", "--"] + [str(p) for p in targets], cwd=str(ROOT),
                          capture_output=True, timeout=60)
    after_dirty = _git_dirty_set()
    ok = after_bytes == before_bytes and diff.returncode == 0 and before_dirty == after_dirty
    print("    mutant table | mutant | file | expected gate | observed failing gates / status | restore sha match")
    for row in rows:
        print("    mutant table | %s | %s | %s | %s | %s" % row)
    _gate("V-TCAND-MUTATION-RESTORED", ok,
          "%d mutated file(s) byte-identical after the run (sha256 equal), git diff --quiet over all of them rc=0, the "
          "working-tree dirty set unchanged (%d path(s))" % (len(targets), len(after_dirty)),
          "after==before=%s git_diff_rc=%s dirty_before=%d dirty_after=%d" % (
              after_bytes == before_bytes, diff.returncode, len(before_dirty), len(after_dirty)))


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
        gate_promote_refused(tmp)
        gate_promote_blocks_and_rollback(tmp)
        gate_refuse_weakening(tmp)
        gate_raw_still_detected(tmp)
        gate_cli_promote(tmp)
        gate_caller_audit()
        gate_review_no_flip(tmp)
        with _env(CPP_HF_VALUE=None):           # hermetic: the host's kill switch must not decide a gate
            for g in PLAN_03_GATES:
                g(tmp)
        if not _child_mode():                   # a child never mutates and never recurses
            with _env(CPP_HF_VALUE=None, CPP_TOWER_STATE_DIR=None):
                _mutation_gates(tmp)
    finally:
        fm.FAMILIES_DIR, bl.BASELINES_DIR = saved
        shutil.rmtree(tmp, ignore_errors=True)
    total = len(_RESULTS)
    passed = sum(_RESULTS)
    print("TCAND_PASS=%d/%d" % (passed, total))
    return 0 if passed == total and total > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
