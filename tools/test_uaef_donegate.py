"""V-DG-* gates (UAEF W8, phase 9, plan 09-01): the final done-gate engine judges honestly.

Each gate drives tools/uaef_donegate.py against fixture suites (small scripts in a temp directory that print a
chosen summary line and exit with a chosen code) and against one real suite, in both poles: a suite that is green
reads PASS, and a failing, missing, unparsable or nonzero-exit suite never does. Every defending check has a
mutation drill that switches it off and PASSES only when its probe goes red (AssertionError): a gate that cannot fail
proves nothing.

This suite never runs the real table (the donegate row `donegate_selftest` runs THIS file, so running the real table
from here would recurse). It imports the engine and drives it with fixture row lists.
Run from the repo root: python tools/test_uaef_donegate.py
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import uaef_donegate as dg  # noqa: E402

PY = sys.executable
TMP = Path(tempfile.mkdtemp(prefix="dg_fix_"))
RESULTS: list[tuple[str, bool, str]] = []
_seq = [0]


def gate(name):
    def deco(fn):
        try:
            detail = fn() or ""
            RESULTS.append((name, True, str(detail)))
        except Exception as exc:  # noqa: BLE001 -- a gate reports, it does not crash the run
            RESULTS.append((name, False, f"{exc.__class__.__name__}: {exc}"))
        return fn
    return deco


def drill(name: str, module, flag: str, value, probe) -> None:
    """Set `module.<flag>` to the mutant value, run the probe, PASS only on AssertionError. Always restored."""
    @gate(name)
    def _():
        saved = getattr(module, flag)
        setattr(module, flag, value)
        try:
            probe()
        except AssertionError as exc:
            return f"{flag}={value!r} -> red: AssertionError: {str(exc)[:110]}"
        finally:
            setattr(module, flag, saved)
        raise RuntimeError(f"{flag}={value!r} left the probe green: the gate cannot see this check")


def fixture_suite(summary: str | None, rc: int, *, name: str = "fx") -> Path:
    """A fixture suite: prints `summary` (when not None) and exits `rc`."""
    _seq[0] += 1
    path = TMP / f"{name}_{_seq[0]}.py"
    body = "import sys\n"
    if summary is not None:
        body += f"print({summary!r})\n"
    body += f"sys.exit({rc})\n"
    path.write_text(body, encoding="utf-8")
    return path


def fx_row(path, *, id="fx", floor=1, timeout=60.0, mandatory=True, parser="gates") -> dg.Row:
    return dg.Row(id, "fixture", argv=(str(path),), parser=parser, floor=floor, timeout=timeout, mandatory=mandatory)


def judge(path, **kw):
    res = dg.run_rows([fx_row(path, **kw)])
    return res, dg.exit_code(res)


# --- D4 tracer: one real suite, two poles ----------------------------------------------------------------------------

@gate("V-DG-01-TRACER-REAL-ROW")
def _():
    p = subprocess.run([PY, str(ROOT / "tools" / "uaef_donegate.py"), "--only", "dj_contract"], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    assert p.returncode == 0, f"exit {p.returncode}: {p.stdout[-400:]}{p.stderr[-200:]}"
    rows = [ln for ln in p.stdout.splitlines() if ln.startswith("PASS") and "dj_contract" in ln]
    assert len(rows) == 1 and "14/14" in rows[0], f"no single PASS dj_contract 14/14 row in: {p.stdout[-400:]}"
    unknown = subprocess.run([PY, str(ROOT / "tools" / "uaef_donegate.py"), "--only", "nope"], cwd=str(ROOT),
                             capture_output=True, text=True, timeout=60)
    assert unknown.returncode == 2, f"an unknown row id exited {unknown.returncode}, expected 2"
    return f"real subprocess: {rows[0].split()[0]} dj_contract 14/14 exit 0; --only nope -> exit 2"


@gate("V-DG-02-FAILING-SUITE")
def _():
    res, code = judge(fixture_suite("3/4 V-FX gates", 1))
    assert res[0].status == dg.FAIL and code == 1, f"{res[0].status} exit {code}"
    noisy = dg._tail("\n".join(["PASS a"] * 9 + ["FAIL V-FX-NAMED-GATE reason", "PASS b", "3/4 V-FX gates"]))
    assert any("V-FX-NAMED-GATE" in ln for ln in noisy), f"a failing row's tail must name the failing gate: {noisy}"
    return f"3/4 + exit 1 -> {res[0].status} ({res[0].detail}), exit_code {code}"


@gate("V-DG-03-MISSING-SUITE")
def _():
    res, code = judge(TMP / "no_such_suite.py")
    assert res[0].status == dg.FAIL and code == 1 and "missing" in res[0].detail, f"{res[0].status}: {res[0].detail}"
    return f"{res[0].status}: {res[0].detail.split(':')[0]}"


def probe_unparsable_not_pass():
    res, code = judge(fixture_suite(None, 0))   # exits 0, prints nothing parseable
    assert res[0].status == dg.FAIL and code == 1, f"exit 0 with no count read {res[0].status} ({res[0].detail})"


def probe_nonzero_exit_not_pass():
    res, code = judge(fixture_suite("4/4 V-FX gates", 1))   # a clean count but a nonzero exit
    assert res[0].status == dg.FAIL and code == 1, f"a nonzero exit with 4/4 read {res[0].status} ({res[0].detail})"


@gate("V-DG-04-UNPARSABLE-NOT-PASS")
def _():
    probe_unparsable_not_pass()
    return "exit 0 and no parseable count -> FAIL, exit_code 1"


@gate("V-DG-05-EXIT-NONZERO-NOT-PASS")
def _():
    probe_nonzero_exit_not_pass()
    return "4/4 V-FX gates but exit 1 -> FAIL, exit_code 1"


# --- Task 2: parsers, floors, HOME refusal, timeout, exit rule, banners, credential poles ----------------------------

def _statuses(res):
    return [r.status for r in res]


@gate("V-DG-06-PARSER-GATES-SHAPE")
def _():
    assert dg.parse_count("gates", "x\n14/14 V-DJ-CONTRACT gates\n") == {"passed": 14, "total": 14,
                                                                          "line": "14/14 V-DJ-CONTRACT gates"}
    got = dg.parse_count("gates", "3/4 V-FX gates\nnoise\n5/5 V-FX gates\n")
    assert got and (got["passed"], got["total"]) == (5, 5), "the LAST matching line must win"
    for bad in ("14/14 gates", "14 passed, 0 failed", "see 14/14 V-X gates above"):
        assert dg.parse_count("gates", bad) is None, f"{bad!r} must not parse as a gates line"
    res, _ = judge(fixture_suite("14/14 V-FX gates", 0))
    assert res[0].status == dg.PASS
    return "N/M V-<SUITE> gates parsed, last-match-wins, prose containing the shape is not a count line"


@gate("V-DG-07-PARSER-PASSFAIL-SHAPE")
def _():
    res, _ = judge(fixture_suite("23 passed, 0 failed", 0, name="pf"), parser="passfail")
    assert res[0].status == dg.PASS and (res[0].passed, res[0].total) == (23, 23), res[0]
    res, code = judge(fixture_suite("22 passed, 1 failed", 0, name="pf"), parser="passfail")
    assert res[0].status == dg.FAIL and code == 1 and (res[0].passed, res[0].total) == (22, 23), res[0]
    return "`23 passed, 0 failed` -> PASS 23/23; `22 passed, 1 failed` (even at exit 0) -> FAIL 22/23"


@gate("V-DG-08-PARSER-TAGGED-SHAPE")
def _():
    for line in ("EPOCH_PASS=5/5", "HOOK_PASS=7/7  threshold=7/7", "AMCR_PASS=9/9  threshold=9/9"):
        res, _ = judge(fixture_suite(line, 0, name="tg"), parser="tagged")
        assert res[0].status == dg.PASS, f"{line!r} -> {res[0].status} {res[0].detail}"
    for line in ("HOOK_PASS=0/1  threshold=6/6", "EPOCH_PASS=4/5", "X_PASS=5/5  threshold=6/6"):
        res, code = judge(fixture_suite(line, 0, name="tg"), parser="tagged")
        assert res[0].status == dg.FAIL and code == 1, f"{line!r} -> {res[0].status} {res[0].detail}"
    return "NAME_PASS=N/M [threshold=N/M]: green shapes PASS; 0/1 thr 6/6, 4/5, 5/5 below its own threshold -> FAIL"


def probe_floor_enforced():
    res, code = judge(fixture_suite("2/2 V-FX gates", 0), floor=5)
    assert res[0].status == dg.FAIL and code == 1, f"2/2 against floor 5 read {res[0].status} ({res[0].detail})"


@gate("V-DG-09-FLOOR-AND-ZERO-TOTAL")
def _():
    probe_floor_enforced()
    res, _ = judge(fixture_suite("5/5 V-FX gates", 0), floor=5)
    assert res[0].status == dg.PASS, "a total at the floor must pass"
    res, code = judge(fixture_suite("0/0 V-FX gates", 0), floor=0)
    assert res[0].status == dg.FAIL and code == 1, f"0/0 read {res[0].status}"
    return "2/2 vs floor 5 -> FAIL (suite shrank); 5/5 vs floor 5 -> PASS; 0/0 -> FAIL"


@gate("V-DG-10-HOME-REFUSAL-NO-PROCESS")
def _():
    marker = TMP / "home_marker.txt"
    marker.unlink(missing_ok=True)
    _seq[0] += 1
    path = TMP / f"homefx_{_seq[0]}.py"
    path.write_text(f"open({str(marker)!r}, 'w').write('started')\nprint('1/1 V-FX gates')\n", encoding="utf-8")
    nodir = str(TMP / "no_such_home_dir")
    res = dg.run_rows([fx_row(path)], env={"PATH": "x", "USERPROFILE": nodir, "HOME": nodir})
    assert res[0].status == dg.UNVERIFIED and dg.exit_code(res) == 1, f"{res[0].status} / exit {dg.exit_code(res)}"
    assert "HOME" in res[0].detail and "USERPROFILE" in res[0].detail, res[0].detail
    assert not marker.exists(), "the suite process was started although HOME/USERPROFILE name no directory"
    ok = dg.run_rows([fx_row(path)], env={"PATH": os.environ.get("PATH", ""), "USERPROFILE": str(TMP), "HOME": nodir,
                                          "SystemRoot": os.environ.get("SystemRoot", "")})
    assert ok[0].status == dg.PASS and marker.exists(), f"one valid directory must be enough: {ok[0].detail}"
    return "both unset/missing -> UNVERIFIED naming both variables, marker never written; one valid dir -> runs"


@gate("V-DG-11-TIMEOUT-ENDS-THE-TREE")
def _():
    import psutil
    marker = TMP / "tree_marker.txt"
    marker.unlink(missing_ok=True)
    _seq[0] += 1
    path = TMP / f"treefx_{_seq[0]}.py"
    path.write_text(
        "import subprocess, sys, time, psutil\n"
        "g = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\n"
        f"open({str(marker)!r}, 'w').write(str(g.pid) + ' ' + repr(psutil.Process(g.pid).create_time()))\n"
        "time.sleep(120)\n", encoding="utf-8")
    t0 = time.time()
    res = dg.run_rows([fx_row(path, timeout=8.0)])
    took = time.time() - t0
    assert res[0].status == dg.FAIL and "timed out" in res[0].detail, f"{res[0].status}: {res[0].detail}"
    if not marker.exists():
        raise RuntimeError("setup: the fixture never started its grandchild within the row timeout")
    pid_s, created_s = marker.read_text().split()
    pid, created = int(pid_s), float(created_s)
    alive = False
    try:
        alive = abs(psutil.Process(pid).create_time() - created) < 1e-3 and \
            psutil.Process(pid).status() != psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        alive = False
    assert not alive, f"grandchild pid {pid} survived the timeout"
    assert took < 60, f"the timeout took {took:.0f}s to resolve"
    return f"hung suite -> FAIL after the row timeout in {took:.1f}s; grandchild {pid} gone"


def _R(id_, status, mandatory=True, detail="d"):
    return dg.Result(id_, status, detail, mandatory)


@gate("V-DG-12-EXIT-RULE-TABLE")
def _():
    table = [
        ([_R("a", dg.PASS), _R("b", dg.PASS)], 0, "all mandatory PASS"),
        ([_R("a", dg.PASS), _R("l", dg.BLOCKED, False)], 0, "optional BLOCKED does not block"),
        ([_R("a", dg.PASS), _R("l", dg.UNVERIFIED, False)], 0, "optional UNVERIFIED does not block"),
        ([_R("a", dg.PASS), _R("b", dg.UNVERIFIED)], 1, "mandatory UNVERIFIED"),
        ([_R("a", dg.PASS), _R("b", dg.BLOCKED)], 1, "mandatory BLOCKED"),
        ([_R("a", dg.PASS), _R("b", dg.FAIL)], 1, "mandatory FAIL"),
        ([], 1, "empty table"),
        ([_R("o", dg.PASS, False)], 1, "all-optional table"),
    ]
    for results, want, why in table:
        got = dg.exit_code(results)
        assert got == want, f"{why}: exit {got}, expected {want}"
    return f"{len(table)} table cases (mandatory PASS/UNVERIFIED/BLOCKED/FAIL, optional BLOCKED/UNVERIFIED, empty, all-optional)"


def probe_blocked_not_pass():
    results = [_R("a", dg.PASS), _R("live", dg.BLOCKED, False, "no credential")]
    n = dg.tally(results)
    assert n[dg.PASS] == 1 and n[dg.BLOCKED] == 1, f"BLOCKED leaked into the PASS tally: {n}"
    lines = dg.banner(results, partial=False)
    assert lines[0] == "COMPLETE EXCEPT BLOCKED: live API certification", f"banner: {lines}"
    assert dg.exit_code([_R("a", dg.PASS), _R("live", dg.BLOCKED, True)]) == 1, "a mandatory BLOCKED row exited 0"


def probe_zero_mandatory_exit_one():
    assert dg.exit_code([]) == 1, "an empty table exited 0"
    assert dg.exit_code([_R("o", dg.PASS, False)]) == 1, "an all-optional table exited 0"


@gate("V-DG-13-BANNERS")
def _():
    probe_blocked_not_pass()
    ok = [_R("a", dg.PASS), _R("l", dg.UNVERIFIED, False)]
    lines = dg.banner(ok, partial=False)
    assert lines[0].startswith("COMPLETE") and lines[1] == "NOT PROVEN (UNVERIFIED): l", lines
    bad = dg.banner([_R("a", dg.FAIL), _R("b", dg.PASS)], partial=False)
    assert bad[0].startswith("INCOMPLETE") and "a" in bad[0], bad
    part = dg.banner([_R("a", dg.PASS)], partial=True)
    assert part[0].startswith("PARTIAL RUN") and not any(ln.startswith("COMPLETE") for ln in part), part
    return "COMPLETE EXCEPT BLOCKED / NOT PROVEN (UNVERIFIED) / INCOMPLETE / PARTIAL RUN texts"


@gate("V-DG-14-PARTIAL-RUN-NEVER-COMPLETE")
def _():
    import contextlib
    import io
    green = fx_row(fixture_suite("2/2 V-FX gates", 0), id="g1")
    other = fx_row(fixture_suite("2/2 V-FX gates", 0), id="g2")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = dg.main(["--only", "g1,g2"], rows=[green, other])   # --only naming EVERY row is still partial
    lines = buf.getvalue().splitlines()
    assert code == 0, buf.getvalue()
    assert any(ln.startswith("PARTIAL RUN") for ln in lines), buf.getvalue()
    assert not any(ln.startswith("COMPLETE") for ln in lines), "a partial run printed a COMPLETE banner"
    return "main --only g1,g2 (every row) -> exit 0, banner PARTIAL RUN, no COMPLETE line"


def _no_ant_path() -> str:
    keep = [d for d in os.environ.get("PATH", "").split(os.pathsep)
            if d and not (Path(d) / "ant.exe").exists() and not (Path(d) / "ant").exists()]
    return os.pathsep.join(keep)


@gate("V-DG-15-CREDENTIAL-POLES")
def _():
    import contextlib
    import io
    live = [r for r in dg.default_rows() if r.kind == "live"]
    assert {r.id for r in live} == {"live_messages_async", "live_managed_agents"}, [r.id for r in live]
    base = {k: v for k, v in os.environ.items() if not k.startswith("ANTHROPIC_")}
    base["PATH"] = _no_ant_path()
    none = dg.run_rows(live, env=base)
    for r in none:
        assert r.status == dg.BLOCKED and r.mandatory is False, f"{r.id}: {r.status} mandatory={r.mandatory}"
    assert dg.exit_code([_R("a", dg.PASS)] + none) == 0
    fake = "sk-ant-api03-FAKE" + "0123456789abcdef" * 3
    withcred = dict(base, ANTHROPIC_API_KEY=fake)
    have = dg.run_rows(live, env=withcred)
    for r in have:
        assert r.status == dg.UNVERIFIED and r.mandatory is True, f"{r.id}: {r.status} mandatory={r.mandatory}"
        assert "no paid call is authorized" in r.detail, r.detail
    assert dg.exit_code([_R("a", dg.PASS)] + have) == 1, "a mandatory UNVERIFIED live row must exit 1"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        for r in have:
            dg.emit_row(r)
        dg.print_results(have, partial=False)
    blob = buf.getvalue() + repr([(r.detail, r.evidence, dg.format_row(r)) for r in have])
    assert fake not in blob and "FAKE0123" not in blob, "the credential value reached the output"
    return ("no credential -> both BLOCKED optional, exit 0; credential in env -> both UNVERIFIED mandatory, exit 1; "
            "the fake value appears nowhere in the output")


@gate("V-DG-16-LOW-RAM-NOTE-KEEPS-STATUS")
def _():
    saved = dg._free_ram_mb
    dg._free_ram_mb = lambda: 2222
    try:
        res, code = judge(fixture_suite("1/2 V-FX gates", 1))
        ok, _ = judge(fixture_suite("2/2 V-FX gates", 0))
    finally:
        dg._free_ram_mb = saved
    assert res[0].status == dg.FAIL and "2222" in res[0].detail and code == 1, res[0].detail
    assert ok[0].status == dg.PASS and "2222" not in ok[0].detail, "a PASS row must not carry the RAM note"
    return "FAIL row on a 2222 MB host carries the free-RAM figure and stays FAIL; PASS rows are untouched"


@gate("V-DG-17-EXIT-PARSER-IS-NARROW")
def _():
    res, _ = judge(fixture_suite(None, 0, name="ex"), parser="exit")
    assert res[0].status == dg.PASS, res[0]
    res, code = judge(fixture_suite(None, 1, name="ex"), parser="exit")
    assert res[0].status == dg.FAIL and code == 1, res[0]
    users = [r.id for r in dg.default_rows() if r.parser == "exit"]
    assert users == ["tower_chain"], f"only tower_chain may use the exit parser: {users}"
    return "exit parser: rc 0 -> PASS, rc 1 -> FAIL; tower_chain is its only user"


# --- Task 3: reachability, lint, reconciliation, computed rows, file rows, table writer, AST + shape gates ------------

def fixture_json_cmd(payload, rc: int) -> list:
    _seq[0] += 1
    path = TMP / f"rx_{_seq[0]}.py"
    body = "import sys\n" + (f"print({payload!r})\n" if payload is not None else "") + f"sys.exit({rc})\n"
    path.write_text(body, encoding="utf-8")
    return [PY, str(path)]


@gate("V-DG-18-REACHABILITY-POLES")
def _():
    def run(payload, rc):
        return dg.run_row(dg.Row("rx", "fx", kind="reachability", params={"cmd": fixture_json_cmd(payload, rc)}))
    good = '{"passed": true, "offenders": [], "rows": [{"unit": "m", "status": "REACHABLE"}]}'
    assert run(good, 0).status == dg.PASS
    assert run('{"passed": false, "offenders": [{"unit": "m.x"}], "rows": []}', 1).status == dg.FAIL
    assert run('{"passed": true, "offenders": [{"unit": "m.x"}], "rows": []}', 0).status == dg.FAIL, \
        "offenders present with passed=true must still FAIL"
    assert run('{"passed": true, "offenders": [], "rows": []}', 1).status == dg.FAIL, "exit 1 must FAIL"
    assert run("not json", 0).status == dg.FAIL
    real = dg.run_row(next(r for r in dg.default_rows() if r.id == "reachability"))
    assert real.status == dg.PASS, f"the real reachability gate on this HEAD: {real.status} {real.detail}"
    return f"fixture poles (PASS / offenders / passed+offenders / exit 1 / not json); real run: {real.detail}"


def _lint_row(base: Path, sources):
    return dg.Row("lint", "fx", kind="lint", params={"base": str(base), "sources": sources})


@gate("V-DG-19-LINT-POLES")
def _():
    base = TMP / "lintbase"
    (base / "tower").mkdir(parents=True, exist_ok=True)
    blk = lambda t: f"intro\n{dg.LINT_BEGIN}\n{t}\n{dg.LINT_END}\ntail\n"   # noqa: E731
    noisy = "You MUST NEVER ALWAYS skip it. CRITICAL: IMPORTANT, MANDATORY, NON-NEGOTIABLE. Please double-check your work."
    (base / "bad.md").write_text(blk(noisy), encoding="utf-8")
    (base / "clean.md").write_text(blk("Entries cite the gate that pins them and name the measured value."), encoding="utf-8")
    (base / "nomark.md").write_text("plain file without any marker block\n", encoding="utf-8")
    before = (base / "bad.md").read_bytes()
    src = lambda sid, path, mode="markers": {"id": sid, "path": path, "mode": mode}   # noqa: E731
    assert dg.run_row(_lint_row(base, [src("bad", "bad.md")])).status == dg.FAIL, "boosters + ritual phrase must FAIL"
    ok = dg.run_row(_lint_row(base, [src("clean", "clean.md")]))
    assert ok.status == dg.PASS and "0 findings" in ok.detail, ok
    assert dg.run_row(_lint_row(base, [src("n", "nomark.md")])).status == dg.FAIL, "no marker block must FAIL"
    assert dg.run_row(_lint_row(base, [src("m", "absent.md")])).status == dg.FAIL, "a missing source must FAIL"
    (base / "empty.md").write_text("  \n", encoding="utf-8")
    vac = dg.run_row(_lint_row(base, [src("e", "empty.md", "whole")]))
    assert vac.status == dg.FAIL, "an empty source must not read as a clean lint"
    whole = dg.run_row(_lint_row(base, [src("w", "clean.md", "whole")]))
    assert whole.status == dg.PASS, whole
    # tower source: entries in B2 that are not in B1
    tdir = base / "tower" / "fam"
    tdir.mkdir(parents=True, exist_ok=True)
    e = lambda i, t: {"id": i, "requirement": t, "why": t}   # noqa: E731
    (tdir / "B1.json").write_text('{"entries": ' + __import__("json").dumps([e("a", noisy)]) + "}", encoding="utf-8")
    tsrc = {"id": "tower", "mode": "tower", "family": "fam", "dir": "tower", "generation": 2, "parent": 1}
    assert dg.run_row(_lint_row(base, [tsrc])).status == dg.FAIL, "B2 missing must FAIL"
    (tdir / "B2.json").write_text('{"entries": ' + __import__("json").dumps([e("a", noisy), e("b", "A plain requirement.")]) + "}", encoding="utf-8")
    t_ok = dg.run_row(_lint_row(base, [tsrc]))
    assert t_ok.status == dg.PASS, f"only entries NEW in B2 are linted (the noisy one is in B1): {t_ok}"
    (tdir / "B2.json").write_text('{"entries": ' + __import__("json").dumps([e("a", noisy), e("c", noisy)]) + "}", encoding="utf-8")
    assert dg.run_row(_lint_row(base, [tsrc])).status == dg.FAIL, "a noisy NEW B2 entry must FAIL"
    assert (base / "bad.md").read_bytes() == before, "the lint modified a source file"
    return "noisy -> FAIL, clean -> PASS, no marker / missing / empty / no B2 -> FAIL, B2 diff only; sources untouched"


def _g(repo, *args):
    nohooks = TMP / "nohooks"
    nohooks.mkdir(exist_ok=True)
    return subprocess.run([dg._git_exe(), "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t",
                           "-c", "commit.gpgsign=false", "-c", f"core.hooksPath={nohooks}", *args],
                          check=True, capture_output=True, text=True, encoding="utf-8")


def make_repo() -> dict:
    """A throwaway repo shaped like the campaign: fork A, ancestor B on uaef/v1, C on a side branch."""
    _seq[0] += 1
    repo = TMP / f"recon_{_seq[0]}"
    (repo / "tools").mkdir(parents=True)
    _g(repo, "init", "-q", "-b", "uaef/v1")
    (repo / "README.md").write_text("one\n", encoding="utf-8")
    (repo / "tools" / "uaef_x.py").write_text("x = 1\n", encoding="utf-8")
    _g(repo, "add", "README.md", "tools/uaef_x.py")
    _g(repo, "commit", "-q", "-m", "A")
    a = _g(repo, "rev-parse", "HEAD").stdout.strip()
    (repo / "README.md").write_text("two\n", encoding="utf-8")
    _g(repo, "commit", "-q", "-a", "-m", "B")
    b = _g(repo, "rev-parse", "HEAD").stdout.strip()
    _g(repo, "checkout", "-q", "-b", "elsewhere", a)
    (repo / "else.txt").write_text("c\n", encoding="utf-8")
    _g(repo, "add", "else.txt")
    _g(repo, "commit", "-q", "-m", "C")
    c = _g(repo, "rev-parse", "HEAD").stdout.strip()
    _g(repo, "checkout", "-q", "uaef/v1")
    return {"repo": repo, "fork": a, "ancestors": (b,), "elsewhere": (c,), "branch": "uaef/v1"}


def recon(p, **over):
    params = {k: (str(v) if k == "repo" else v) for k, v in dict(p, **over).items()}
    return dg.run_row(dg.Row("rec", "fx", kind="reconcile", params=params))


@gate("V-DG-20-RECONCILIATION-POLES")
def _():
    p = make_repo()
    ok = recon(p)
    assert ok.status == dg.PASS, f"clean throwaway repo: {ok.status}: {ok.detail}"
    assert recon(p, branch="other").status == dg.FAIL, "wrong branch must FAIL"
    assert recon(p, elsewhere=p["ancestors"]).status == dg.FAIL, "an elsewhere commit that is an ancestor must FAIL"
    assert recon(p, elsewhere=("0" * 40,)).status == dg.FAIL, "an absent elsewhere commit must FAIL"
    _g(p["repo"], "update-ref", "refs/remotes/origin/uaef/v1", "HEAD")
    pushed = recon(p)
    assert pushed.status == dg.FAIL and "remote-tracking" in pushed.detail, pushed.detail
    _g(p["repo"], "update-ref", "-d", "refs/remotes/origin/uaef/v1")
    assert recon(p).status == dg.PASS
    # a merge commit after the fork
    _g(p["repo"], "checkout", "-q", "-b", "side")
    (p["repo"] / "side.txt").write_text("s\n", encoding="utf-8")
    _g(p["repo"], "add", "side.txt")
    _g(p["repo"], "commit", "-q", "-m", "D")
    _g(p["repo"], "checkout", "-q", "uaef/v1")
    _g(p["repo"], "merge", "-q", "--no-ff", "-m", "M", "side")
    merged = recon(p)
    assert merged.status == dg.FAIL and "merge commit" in merged.detail, merged.detail
    q = make_repo()
    (q["repo"] / "README.md").write_text("changed\n", encoding="utf-8")
    unrelated = recon(q)
    assert unrelated.status == dg.PASS and "README.md" in unrelated.detail and "never staged" in unrelated.detail, \
        unrelated.detail
    assert _g(q["repo"], "diff", "--cached", "--name-only").stdout.strip() == "", "the donegate staged something"
    _g(q["repo"], "add", "README.md")
    staged = recon(q)
    assert staged.status == dg.FAIL and "index" in staged.detail, staged.detail
    _g(q["repo"], "reset", "-q")
    (q["repo"] / "tools" / "uaef_x.py").write_text("x = 2\n", encoding="utf-8")
    owned = recon(q)
    assert owned.status == dg.FAIL and "tools/uaef_x.py" in owned.detail, owned.detail
    real = dg.run_row(next(r for r in dg.default_rows() if r.id == "reconciliation"))
    assert real.evidence is not None and "unrelated_dirty" in real.evidence
    return (f"clean PASS; wrong branch / ancestor-elsewhere / absent commit / pushed ref / merge commit / staged / "
            f"campaign-path edit -> FAIL; unrelated dirty PASS and listed, never staged; real HEAD row: {real.status}")


@gate("V-DG-21-COMPUTED-ROWS-NEVER-PASS")
def _():
    rec = TMP / "live_record.json"
    rec.write_text('{"row": "PASS", "recorded_at": "2026-01-01T00:00:00+00:00"}', encoding="utf-8")
    row = dg.Row("remote_live_gex44", "fx", kind="computed", mandatory=False,
                 params={"fn": "remote_live", "record": "live_record.json", "base": str(TMP)})
    res = dg.run_row(row)
    assert res.status == dg.UNVERIFIED and "'PASS'" in res.detail and res.mandatory is False, res
    for r in dg.default_rows():
        if r.kind != "computed":
            continue
        out = dg.run_row(r)
        assert out.status == dg.UNVERIFIED and out.mandatory is False, f"{r.id}: {out.status}"
    wall = dg.run_row(next(r for r in dg.default_rows() if r.id == "wall_guard_wired"))
    want = dg._git(dg.ROOT, "merge-base", "--is-ancestor", "7d1603178", "HEAD")[0]
    phrase = "is an ancestor of HEAD" if want == 0 else "is not an ancestor of HEAD"
    assert phrase in wall.detail, f"computed reason disagrees with git: {wall.detail}"
    assert "job.py priors eval" in dg.run_row(next(r for r in dg.default_rows() if r.id == "priors_live_recheck")).detail
    assert sys.platform in dg.run_row(next(r for r in dg.default_rows() if r.id == "posix_hard_timeout")).detail
    return f"a record that says PASS is quoted and stays UNVERIFIED; wall guard reason computed from git ({phrase})"


@gate("V-DG-22-FILECHECK-POLES")
def _():
    base = TMP / "filebase"
    base.mkdir(exist_ok=True)
    spec = {"base": str(base), "path": "h.md", "required": ["## Resume", "Provenance:"]}
    row = dg.Row("fc", "fx", kind="filecheck", params=spec)
    assert dg.run_row(row).status == dg.FAIL, "a missing file must FAIL"
    (base / "h.md").write_text("## Resume\nnothing else\n", encoding="utf-8")
    assert dg.run_row(row).status == dg.FAIL, "a file lacking a required field must FAIL"
    (base / "h.md").write_text("text ## Resume inline\nProvenance: x\n", encoding="utf-8")
    assert dg.run_row(row).status == dg.FAIL, "a heading token must match at a line start"
    (base / "h.md").write_text("## Resume\nProvenance: x\n", encoding="utf-8")
    assert dg.run_row(row).status == dg.PASS
    for rid in ("fresh_agent_record", "handoff_present"):
        real = dg.run_row(next(r for r in dg.default_rows() if r.id == rid))
        assert real.status in (dg.FAIL, dg.PASS), real.status
    return "missing / lacking a field / inline heading -> FAIL; complete -> PASS"


def leaked(text: str) -> list:
    forms = {str(Path.home()), str(Path.home()).replace("\\", "/"), str(Path.home()).replace("\\", "\\\\")}
    return [f for f in forms if f.lower() in text.lower()]


def probe_table_scrubbed():
    planted = Path.home() / "private" / "dir"
    fake = "sk-ant-api03-FAKE" + "abcdef0123456789" * 3
    res = [dg.Result("a", dg.FAIL, f"see {planted} and {dg.ROOT / 'x'} key {fake}", True,
                     {"path": str(planted), "n": 3}, 1, 2, 0.5)]
    jp, mp = dg.write_table(res, TMP / "out" / "table", partial=False, head="deadbeef")
    blob = jp.read_text(encoding="utf-8") + mp.read_text(encoding="utf-8")
    hits = leaked(blob) + ([fake] if fake in blob else []) + (["<root>"] if str(dg.ROOT) in blob else [])
    assert not hits, f"the written table leaks: {hits}"
    return blob


@gate("V-DG-23-TABLE-WRITER-SCRUBBED")
def _():
    import json
    blob = probe_table_scrubbed()
    doc = json.loads((TMP / "out" / "table.json").read_text(encoding="utf-8"))
    assert doc["git_head"] == "deadbeef" and doc["rows"][0]["status"] == dg.FAIL and doc["banner"], doc
    assert doc["rows"][0]["passed"] == 1 and doc["rows"][0]["total"] == 2
    assert "<home>" in blob or "<repo>" in blob, "paths must be rewritten, not dropped"
    for marker in ("PATH=", "USERPROFILE", "SystemRoot"):
        assert marker not in blob, f"environment dump in the table: {marker}"
    md = (TMP / "out" / "table.md").read_text(encoding="utf-8")
    assert md.startswith("# UAEF done-gate table") and "| FAIL | a |" in md, md[:200]
    return "JSON + Markdown carry git_head, banner, per-row status and counts; home/repo paths and a key-shaped value scrubbed"


@gate("V-DG-24-NO-LIVE-STORE-OPEN")
def _():
    import ast
    def violations(source: str) -> list:
        out = []
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.split(".")[0] == "sqlite3" or a.name.startswith("modules.durable_job"):
                        out.append(f"import {a.name}")
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                if mod.split(".")[0] == "sqlite3":
                    out.append(f"from {mod}")
                elif mod.startswith("modules.durable_job") and not (
                        mod == "modules.durable_job" and [a.name for a in node.names] == ["procident"]):
                    out.append(f"from {mod} import {[a.name for a in node.names]}")
            elif isinstance(node, ast.Call):
                f = node.func
                name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
                if name in ("connect", "DurableJobStore", "open_store", "default_db_path"):
                    out.append(f"call {name}")
        return out
    real = violations((ROOT / "tools" / "uaef_donegate.py").read_text(encoding="utf-8"))
    assert real == [], f"the donegate reaches the live store: {real}"
    mutants = ["import sqlite3\nsqlite3.connect('x')\n",
               "from modules.durable_job.store import DurableJobStore\n",
               "from modules.durable_job import integration\n",
               "import modules.durable_job.adapters.messages_async\n",
               "def f(db):\n    return db.connect()\n"]
    for m in mutants:
        assert violations(m), f"the AST check missed an injected store access: {m!r}"
    assert violations("from modules.durable_job import procident\n") == [], "procident alone must be allowed"
    return f"the donegate source: 0 violations; {len(mutants)} injected mutants all caught; only procident is allowed"


@gate("V-DG-25-REAL-TABLE-SHAPE")
def _():
    import ast
    rows = dg.default_rows()
    ids = [r.id for r in rows]
    assert len(ids) == len(set(ids)), "duplicate row ids"
    want_mand = {"dj_core", "dj_int", "dj_route", "dj_adapt", "dj_priors", "dj_remote", "dj_contract", "dj_adv",
                 "hook_boundary", "uaef_baseline", "gsd_epoch", "gsd_milestone_scaffold", "gsd_mission",
                 "mission_continuity", "cpp_gsd_long_routing", "uaef_fixes", "donegate_selftest",
                 "w8_ukdl", "w8_detector", "w8_ratchet", "w8_inheritance", "fresh_agent_record", "handoff_present",
                 "instruction_lint", "tower_chain", "reachability", "reconciliation"}
    want_opt = {"live_messages_async", "live_managed_agents", "remote_live_gex44", "priors_live_recheck",
                "posix_hard_timeout", "wall_guard_wired", "adv_flake_41_42"}
    got_mand = {r.id for r in rows if r.mandatory}
    got_opt = {r.id for r in rows if not r.mandatory}
    assert got_mand == want_mand, f"mandatory set differs: +{sorted(got_mand - want_mand)} -{sorted(want_mand - got_mand)}"
    assert got_opt == want_opt, f"optional set differs: +{sorted(got_opt - want_opt)} -{sorted(want_opt - got_opt)}"
    for r in rows:
        if r.kind == "suite" and r.parser != "exit":
            assert r.floor > 0, f"{r.id} has no floor"
    assert [r.id for r in rows if r.parser == "exit"] == ["tower_chain"]
    for r in rows:
        if r.kind == "computed":
            assert r.mandatory is False, r.id
    tree = ast.parse((ROOT / "tools" / "uaef_donegate.py").read_text(encoding="utf-8"))
    for fn in [n for n in tree.body if isinstance(n, ast.FunctionDef) and (n.name.startswith("_computed_") or n.name == "run_computed")]:
        names = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
        assert "PASS" not in names, f"{fn.name} has a PASS branch"
    return f"{len(got_mand)} mandatory + {len(got_opt)} optional ids match the vocabulary; floors > 0; computed rows have no PASS"


drill("V-DG-MUT-IGNORE-EXIT", dg, "_CHECK_EXIT_CODE", False, probe_nonzero_exit_not_pass)
drill("V-DG-MUT-ACCEPT-UNPARSED", dg, "_REQUIRE_PARSED_COUNT", False, probe_unparsable_not_pass)
drill("V-DG-MUT-NO-FLOOR", dg, "_ENFORCE_FLOOR", False, probe_floor_enforced)
drill("V-DG-MUT-BLOCKED-AS-PASS", dg, "_BLOCKED_COUNTS_AS_PASS", True, probe_blocked_not_pass)
drill("V-DG-MUT-ZERO-MANDATORY", dg, "_ALLOW_ZERO_MANDATORY", True, probe_zero_mandatory_exit_one)
drill("V-DG-MUT-SCRUB-OFF", dg, "_SCRUB_HOME", False, probe_table_scrubbed)


def main() -> int:
    width = max(len(n) for n, _, _ in RESULTS)
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name:<{width}}  {detail}")
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    print(f"\n{passed}/{len(RESULTS)} V-DG gates")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
