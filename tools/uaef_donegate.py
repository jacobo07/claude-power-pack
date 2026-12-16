"""UAEF W8 final executable done-gate (phase 9, plan 09-01).

Source: vault/plans/uaef-campaign-20261210.md lines 128-134 ("Final executable done-gate"). One command whose exit
code is the campaign's answer:

    python tools/uaef_donegate.py [--only ID[,ID]] [--list] [--out STEM]

Every row is judged to exactly one of four statuses:

    PASS        the evidence was produced and agrees (exit code AND a parsed count at or above its floor)
    BLOCKED     an external precondition is absent (no credential): the row cannot be run, so it proves nothing
    UNVERIFIED  the row was not, or could not honestly be, proven (no POSIX host, live store not opened, ...)
    FAIL        the evidence is missing, red, short of its floor, or unparsable

Exit rule: 0 only when every MANDATORY row is PASS and at least one mandatory row was judged. BLOCKED and
UNVERIFIED are listed with their reasons and are never counted as PASS; an empty or all-optional table exits 1; a
partial run (--only) never prints the COMPLETE banner. With a BLOCKED row and exit 0 the banner is
"COMPLETE EXCEPT BLOCKED: live API certification": the campaign is never reported as fully proven without it.

Honesty rules (09-CONTEXT D4): a suite is a subprocess started from the repo root with HOME/USERPROFILE intact; its
exit code and its printed count line are the only evidence believed. A missing suite, an unparsable count, a count of
zero and a count below the row's floor are FAIL. A suite that needs HOME/USERPROFILE is not started when neither names
a directory (07 W1): the row is UNVERIFIED and says so. The live job store is never opened here (no store import, no
sqlite3, no connect). The credential rows consult presence only (through the adapters' own detection, in a
subprocess) and never read or print a value.

Printed shapes the parsers accept (read from the suites in tools/): `N passed, M failed`; `N/M V-<SUITE> gates`;
`<NAME>_PASS=N/M` with an optional `threshold=N/M`; and the `exit` parser (exit code 0 is the whole evidence) used by
exactly one row, tower_chain, whose command prints no count.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from modules.durable_job import procident  # noqa: E402  (the only modules.durable_job import: identity + tree kill)

PASS, BLOCKED, UNVERIFIED, FAIL = "PASS", "BLOCKED", "UNVERIFIED", "FAIL"
STATUSES = (PASS, BLOCKED, UNVERIFIED, FAIL)

# Mutation-drill switches (tests only; production never sets them). Each turns one defending check off so a drill in
# tools/test_uaef_donegate.py can prove the matching gate goes red.
_CHECK_EXIT_CODE = True          # False: a nonzero exit with a clean count is believed (V-DG-MUT-IGNORE-EXIT)
_REQUIRE_PARSED_COUNT = True     # False: exit 0 with no count line is believed (V-DG-MUT-ACCEPT-UNPARSED)
_ENFORCE_FLOOR = True            # False: a suite that shrank below its floor is believed (V-DG-MUT-NO-FLOOR)
_BLOCKED_COUNTS_AS_PASS = False  # True: BLOCKED is tallied as PASS (V-DG-MUT-BLOCKED-AS-PASS)
_ALLOW_ZERO_MANDATORY = False    # True: an empty / all-optional table exits 0 (V-DG-MUT-ZERO-MANDATORY)

DEFAULT_TIMEOUT_S = 1200.0
LOW_RAM_MB = 3500                # T-LOW-RAM-SUITE-NAMES-DRIFT: below this a suite outcome can change; noted, not softened

_PLATFORM = sys.platform


@dataclass(frozen=True)
class Row:
    id: str
    title: str
    kind: str = "suite"             # suite | live
    argv: tuple = ()                # suite: script path (relative to the repo root, or absolute) + extra args
    parser: str = "gates"           # gates | passfail | tagged | exit
    floor: int = 0                  # a suite whose total shrinks below this is FAIL
    timeout: float = DEFAULT_TIMEOUT_S
    mandatory: bool = True
    params: dict = field(default_factory=dict)


@dataclass
class Result:
    id: str
    status: str
    detail: str
    mandatory: bool = True
    evidence: dict = field(default_factory=dict)
    passed: int | None = None
    total: int | None = None
    seconds: float = 0.0
    tail: list = field(default_factory=list)   # console-only: the last output lines of a failing row

    def count_text(self) -> str:
        return f"{self.passed}/{self.total}" if self.total is not None else "-"


# --- parsing ---------------------------------------------------------------------------------------------------------

_RX = {
    "gates": re.compile(r"^(\d+)/(\d+) V-[A-Z0-9][A-Z0-9-]* gates\s*$"),
    "passfail": re.compile(r"^(\d+) passed, (\d+) failed\s*$"),
    "tagged": re.compile(r"^([A-Z][A-Z0-9_]*_PASS)=(\d+)/(\d+)(?:\s+threshold=(\d+)/(\d+))?\s*$"),
}


def parse_count(parser: str, text: str) -> dict | None:
    """The LAST line of `text` matching the parser's shape, as {passed, total, line[, threshold]}; None when no line
    matches. Last-match-wins: a suite that prints interim counts is judged by its final one."""
    rx = _RX.get(parser)
    if rx is None:
        return None
    found = None
    for line in text.splitlines():
        m = rx.match(line.strip("\r"))
        if not m:
            continue
        if parser == "gates":
            found = {"passed": int(m.group(1)), "total": int(m.group(2))}
        elif parser == "passfail":
            found = {"passed": int(m.group(1)), "total": int(m.group(1)) + int(m.group(2))}
        else:
            found = {"passed": int(m.group(2)), "total": int(m.group(3))}
            if m.group(4) is not None:
                found["threshold"] = (int(m.group(4)), int(m.group(5)))
        found["line"] = line.strip()
    return found


# --- running one subprocess ------------------------------------------------------------------------------------------

def _child_env(env=None) -> dict:
    """The environment passes through unchanged (HOME/USERPROFILE intact); only PYTHONIOENCODING is added. The
    donegate never sets CPP_DURABLE_JOB_DB or any other CPP variable."""
    child = dict(os.environ if env is None else env)
    child["PYTHONIOENCODING"] = "utf-8"
    return child


def _spawn(argv, env, timeout, *, merge_stderr=True):
    """Run argv from the repo root, capture output, end the whole tree on a timeout. -> (rc, out, err, timed_out, secs).
    Only a tree this call started is ever killed (procident.kill_tree refuses a recycled pid)."""
    t0 = time.time()
    proc = subprocess.Popen(
        [str(a) for a in argv], cwd=str(ROOT), env=_child_env(env), stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT if merge_stderr else subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace", **procident.popen_group_kwargs())
    try:
        out, err = proc.communicate(timeout=timeout)
        return proc.returncode, out or "", err or "", False, time.time() - t0
    except subprocess.TimeoutExpired:
        ident = procident.identify(proc.pid)
        if ident is not None:
            procident.kill_tree(ident)
        else:  # pragma: no cover - psutil missing: the root alone is all that can be ended
            proc.kill()
        try:
            out, err = proc.communicate(timeout=15)
        except Exception:  # noqa: BLE001 -- a pipe still held open must not hang the gate
            out = err = ""
        return None, out or "", err or "", True, time.time() - t0


def _tail(text: str, n: int = 6) -> list:
    """What a failing row shows on the console: the suite's own FAIL lines first (they name the failing gate), then
    the last two lines; with no FAIL line, simply the last n lines."""
    lines = [ln.rstrip()[:240] for ln in text.splitlines() if ln.strip()]
    failing = [ln for ln in lines if re.match(r"\s*\[?FAIL", ln)][:n]
    if not failing:
        return lines[-n:]
    return failing + [ln for ln in lines[-2:] if ln not in failing]


def _free_ram_mb() -> int | None:
    try:
        import psutil
        return int(psutil.virtual_memory().available // (1024 * 1024))
    except Exception:  # noqa: BLE001 -- unknown RAM is simply not reported
        return None


def _msys_git_note() -> str:
    """Worktree-creating suites read falsely red when `git` on PATH is the MSYS build (it prints /c/... paths)."""
    exe = (shutil.which("git") or "").replace("\\", "/").lower()
    if "/msys64/" in exe or "/usr/bin/" in exe:
        return ("; git on PATH is the MSYS build (worktree paths print as /c/...): run from native PowerShell "
                "so `C:\\Program Files\\Git\\cmd` comes first")
    return ""


def _ram_note(detail: str) -> str:
    detail += _msys_git_note()
    free = _free_ram_mb()
    if free is not None and free < LOW_RAM_MB:
        return (f"{detail}; host free RAM {free} MB is under {LOW_RAM_MB} MB: a low-RAM host can change suite "
                "outcomes (status not softened)")
    return detail


def _home_ok(env=None) -> bool:
    """07 W1: a suite that needs HOME/USERPROFILE must have at least one that names an existing directory."""
    e = os.environ if env is None else env
    for key in ("USERPROFILE", "HOME"):
        val = e.get(key)
        if val and Path(val).is_dir():
            return True
    return False


# --- judging a count -------------------------------------------------------------------------------------------------

def judge_count(row: Row, rc, text: str) -> tuple:
    """-> (status, detail, passed, total, evidence). PASS needs the exit code AND the parsed count to agree, the count
    to be above zero and at or above the row's floor."""
    ev = {"exit_code": rc, "parser": row.parser, "floor": row.floor}
    if row.parser == "exit":
        # The one documented exception to "no count = FAIL": the exit code IS the evidence (tower_chain prints no count).
        if rc != 0:
            return FAIL, f"exit code {rc}", None, None, ev
        return PASS, "exit 0 (this row's only evidence; the command prints no count)", None, None, ev
    if _CHECK_EXIT_CODE and rc != 0:
        return FAIL, f"exit code {rc}", None, None, ev
    parsed = parse_count(row.parser, text)
    if parsed is None:
        if _REQUIRE_PARSED_COUNT:
            return FAIL, f"no parseable {row.parser} count line in the output (exit {rc})", None, None, ev
        return PASS, f"exit {rc}, no count line (unparsed accepted)", None, None, ev
    p, t = parsed["passed"], parsed["total"]
    ev.update(passed=p, total=t, line=parsed["line"])
    if p != t:
        return FAIL, f"{p}/{t}: {t - p} failing", p, t, ev
    if t <= 0:
        return FAIL, "count line reports zero checks", p, t, ev
    thr = parsed.get("threshold")
    if thr is not None and p < thr[0]:
        return FAIL, f"{p}/{t} is below its own printed threshold {thr[0]}/{thr[1]}", p, t, ev
    if _ENFORCE_FLOOR and t < row.floor:
        return FAIL, f"{p}/{t}: total {t} is below the floor {row.floor} (the suite shrank)", p, t, ev
    return PASS, f"{p}/{t}", p, t, ev


def run_suite(row: Row, env=None) -> Result:
    if row.params.get("needs_home", True) and not _home_ok(env):
        return Result(row.id, UNVERIFIED,
                      "HOME and USERPROFILE both missing or naming no directory: the suite needs them (07 W1), "
                      "so it was not started", row.mandatory, {"exit_code": None, "not_run": True})
    script = row.argv[0] if row.argv else ""
    path = Path(script)
    if not path.is_absolute():
        path = ROOT / script
    if not path.is_file():
        return Result(row.id, FAIL, f"suite file missing: {script}", row.mandatory, {"exit_code": None})
    rc, out, _err, timed_out, secs = _spawn([sys.executable, *row.argv], env, row.timeout)
    if timed_out:
        return Result(row.id, FAIL, _ram_note(f"timed out after {row.timeout:.0f}s (process tree ended)"),
                      row.mandatory, {"exit_code": None, "timed_out": True}, seconds=secs, tail=_tail(out))
    status, detail, p, t, ev = judge_count(row, rc, out)
    if status == FAIL:
        detail = _ram_note(detail)
    return Result(row.id, status, detail, row.mandatory, ev, p, t, secs, [] if status == PASS else _tail(out))


# --- live-provider rows ----------------------------------------------------------------------------------------------

# The adapters' own capability detection, run in a SUBPROCESS so the donegate never imports an adapter (which imports
# the job store). Only the capability's free-text detail is printed; no credential value is ever read here.
_LIVE_PROBE = (
    "import sys, json\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "mod = __import__('modules.durable_job.adapters.' + sys.argv[2], fromlist=['x'])\n"
    "caps = getattr(mod, sys.argv[3])().capabilities()\n"
    "print(json.dumps({c.name: c.detail for c in caps if c.name == sys.argv[4]}))\n")

LIVE_BLOCKED_REASON = "no ANTHROPIC_API_KEY / auth token and no ant CLI: live certification cannot run"
LIVE_UNVERIFIED_REASON = "a credential exists; live certification was not run: no paid call is authorized"


def _credential_reported(detail: str) -> bool | None:
    """True/False from the adapter's own detail text; None when the text is not one the adapters print."""
    low = detail.strip().lower()
    if low.startswith("credential present"):
        return True
    if low.startswith("no ") and ("credential" in low or "anthropic_api_key" in low):
        return False
    return None


def run_live(row: Row, env=None) -> Result:
    p = row.params
    rc, out, _err, timed_out, secs = _spawn(
        [sys.executable, "-I", "-c", _LIVE_PROBE, str(ROOT), p["module"], p["cls"], p["cap"]], env, 120,
        merge_stderr=False)
    detail = None
    if rc == 0 and not timed_out:
        try:
            detail = json.loads(out.strip().splitlines()[-1]).get(p["cap"])
        except (ValueError, IndexError, AttributeError):
            detail = None
    present = _credential_reported(detail) if isinstance(detail, str) else None
    if present is False:
        return Result(row.id, BLOCKED, LIVE_BLOCKED_REASON, False, {"credential_present": False}, seconds=secs)
    if present is True:
        return Result(row.id, UNVERIFIED, LIVE_UNVERIFIED_REASON, True, {"credential_present": True}, seconds=secs)
    # The adapter's detection could not be read: no claim either way, so the row is mandatory and unproven.
    return Result(row.id, UNVERIFIED, "credential detection through the adapter could not be read; live "
                  "certification was not run", True, {"credential_present": None, "probe_exit": rc}, seconds=secs)


# --- non-suite rows --------------------------------------------------------------------------------------------------

def run_reachability(row: Row, env=None) -> Result:
    """modules/liveness/reachability.py --json: PASS only on exit 0, `passed` true and an empty offenders list."""
    cmd = list(row.params.get("cmd") or [sys.executable, "modules/liveness/reachability.py", "--json"])
    rc, out, err, timed_out, secs = _spawn(cmd, env, row.timeout, merge_stderr=False)
    ev = {"exit_code": rc}
    if timed_out:
        return Result(row.id, FAIL, f"timed out after {row.timeout:.0f}s", row.mandatory, ev, seconds=secs)
    try:
        rep = json.loads(out)
        offenders, passed = rep["offenders"], rep["passed"]
    except (ValueError, KeyError, TypeError):
        return Result(row.id, FAIL, f"report is not the --json shape (exit {rc})", row.mandatory, ev, seconds=secs,
                      tail=_tail(out + err))
    if not isinstance(offenders, list):
        return Result(row.id, FAIL, "offenders is not a list", row.mandatory, ev, seconds=secs)
    if rc != 0 or passed is not True or offenders:
        names = ", ".join(str(o.get("unit", o) if isinstance(o, dict) else o) for o in offenders[:3])
        return Result(row.id, FAIL, f"exit {rc}, passed={passed!r}, {len(offenders)} offender(s) {names}".rstrip(),
                      row.mandatory, ev, seconds=secs)
    mods = rep.get("rows") if isinstance(rep.get("rows"), list) else []
    reach = sum(1 for m in mods if isinstance(m, dict) and m.get("status") == "REACHABLE")
    ev.update(modules=len(mods), reachable=reach, offenders=0)
    return Result(row.id, PASS, f"0 offenders; {len(mods)} modules, {reach} reachable", row.mandatory, ev, seconds=secs)


LINT_BEGIN = "<!-- uaef-w8:begin -->"
LINT_END = "<!-- uaef-w8:end -->"
_LINT_BLOCK = re.compile(re.escape(LINT_BEGIN) + r"(.*?)" + re.escape(LINT_END), re.DOTALL)


def lint_sources_default() -> list:
    """The new W8 instruction text (09-02 / 09-03 land it): marker blocks in two files, one whole file, and the
    requirement/why text of the persistent_state B2 entries that are not in B1."""
    return [
        {"id": "ukdl", "path": "vault/knowledge_base/ukdl-universal.md", "mode": "markers"},
        {"id": "claude_md", "path": "CLAUDE.md", "mode": "markers"},
        {"id": "resumption", "path": ".planning/UAEF-RESUMPTION.md", "mode": "whole"},
        {"id": "tower_b2", "mode": "tower", "family": "persistent_state", "dir": "vault/tower/baselines",
         "generation": 2, "parent": 1},
    ]


def extract_lint_sources(sources, base: Path) -> tuple:
    """-> ({id: text}, [problem]). A declared source that is missing or has no marker block is a problem."""
    texts, problems = {}, []
    for src in sources:
        sid, mode = src["id"], src.get("mode", "whole")
        if mode == "tower":
            tdir = base / src["dir"] / src["family"]
            new_p, old_p = tdir / f"B{src['generation']}.json", tdir / f"B{src['parent']}.json"
            if not new_p.is_file() or not old_p.is_file():
                problems.append(f"{sid}: {new_p.name} or {old_p.name} missing under {src['dir']}/{src['family']}")
                continue
            try:
                new = json.loads(new_p.read_text(encoding="utf-8"))["entries"]
                old_ids = {e["id"] for e in json.loads(old_p.read_text(encoding="utf-8"))["entries"]}
            except (ValueError, KeyError, TypeError):
                problems.append(f"{sid}: baseline files are not readable as baselines")
                continue
            added = [e for e in new if e.get("id") not in old_ids]
            body = "\n\n".join(f"{e.get('requirement', '')}\n\n{e.get('why', '')}" for e in added).strip()
            if not body:
                problems.append(f"{sid}: no entries added in B{src['generation']} over B{src['parent']}")
            else:
                texts[sid] = body
            continue
        path = base / src["path"]
        if not path.is_file():
            problems.append(f"{sid}: source missing: {src['path']}")
            continue
        raw = path.read_text(encoding="utf-8", errors="replace")
        if mode == "markers":
            blocks = [b.strip() for b in _LINT_BLOCK.findall(raw) if b.strip()]
            if not blocks:
                problems.append(f"{sid}: no {LINT_BEGIN} ... {LINT_END} block in {src['path']}")
                continue
            texts[sid] = "\n\n".join(blocks)
        else:
            if not raw.strip():
                problems.append(f"{sid}: {src['path']} is empty")
                continue
            texts[sid] = raw
    return texts, problems


def run_lint(row: Row, env=None) -> Result:
    """tools/prompt_antipattern_lint.py exits 0 whenever the scan RAN, so the verdict is the parsed JSON list, and
    nothing extracted is a FAIL (a vacuous lint proves nothing)."""
    p = row.params
    base = Path(p.get("base") or ROOT)
    texts, problems = extract_lint_sources(p.get("sources") or lint_sources_default(), base)
    if problems:
        return Result(row.id, FAIL, "; ".join(problems), row.mandatory, {"extracted": sorted(texts)})
    if not texts:
        return Result(row.id, FAIL, "nothing was extracted to lint", row.mandatory, {"extracted": []})
    lint = str(p.get("lint") or ROOT / "tools" / "prompt_antipattern_lint.py")
    with tempfile.TemporaryDirectory(prefix="dg_lint_") as td:   # a temp copy: the repo is never modified
        for sid, text in texts.items():
            Path(td, f"{sid}.md").write_text(text, encoding="utf-8", newline="\n")
        rc, out, err, timed_out, secs = _spawn([sys.executable, "-I", lint, td, "--json"], env, row.timeout,
                                               merge_stderr=False)
    ev = {"exit_code": rc, "extracted": sorted(texts)}
    if timed_out or rc != 0:
        return Result(row.id, FAIL, f"lint did not run cleanly (exit {rc})", row.mandatory, ev, seconds=secs,
                      tail=_tail(err))
    try:
        report = json.loads(out)
    except ValueError:
        return Result(row.id, FAIL, "lint output is not JSON", row.mandatory, ev, seconds=secs, tail=_tail(out))
    if not isinstance(report, list):
        return Result(row.id, FAIL, "lint output is not a list", row.mandatory, ev, seconds=secs)
    if report:
        names = ", ".join(f"{Path(r.get('path', '?')).stem}({','.join(sorted(r.get('hits', {})))}"
                          f"{' boosters=' + str(r.get('boosters')) if r.get('boosters') else ''})" for r in report)
        return Result(row.id, FAIL, f"{len(report)} source(s) with lint findings: {names}", row.mandatory,
                      dict(ev, findings=len(report)), seconds=secs)
    return Result(row.id, PASS, f"{len(texts)} source(s) linted ({', '.join(sorted(texts))}), 0 findings",
                  row.mandatory, dict(ev, findings=0), seconds=secs)


# Reconciliation constants: the launch findings and the campaign plan (vault/plans/uaef-launch-findings-20261210.md).
CAMPAIGN_BRANCH = "uaef/v1"
FORK_POINT = "5b136558b"
CAMPAIGN_ANCESTORS = ("20ff285e4",)
FIXED_ELSEWHERE = ("014283a9e", "a68836237", "7d1603178")   # feature/knowledge-acquisition: never re-fixed here
CAMPAIGN_OWNED_PREFIXES = ("modules/durable_job", "tools/test_durable_job", "tools/uaef_", "tools/test_uaef_",
                           ".planning/phases", "vault/programs/uaef")


def _git_exe() -> str:
    return shutil.which("git") or r"C:\Program Files\Git\cmd\git.exe"


def _git(repo, *args, timeout=60) -> tuple:
    """A READ-ONLY git call (rev-parse, merge-base, cat-file, for-each-ref, rev-list, status, diff). -> (rc, out)."""
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    try:
        p = subprocess.run([_git_exe(), "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, env=env, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return 127, ""
    return p.returncode, p.stdout


def _porcelain_paths(out: str) -> list:
    paths = []
    for line in out.splitlines():
        if len(line) < 4:
            continue
        path = line[3:].split(" -> ")[-1].strip().strip('"').replace("\\", "/")
        paths.append(path)
    return paths


def _campaign_owned(path: str, prefixes) -> bool:
    p = path.rstrip("/")
    return any(p.startswith(pre) or pre.startswith(p + "/") for pre in prefixes)


def run_reconciliation(row: Row, env=None) -> Result:
    t0 = time.time()
    p = row.params
    repo = Path(p.get("repo") or ROOT)
    branch = p.get("branch", CAMPAIGN_BRANCH)
    fork = p.get("fork", FORK_POINT)
    ancestors = tuple(p.get("ancestors", CAMPAIGN_ANCESTORS))
    elsewhere = tuple(p.get("elsewhere", FIXED_ELSEWHERE))
    prefixes = tuple(p.get("prefixes", CAMPAIGN_OWNED_PREFIXES))
    fails, notes = [], []
    rc, out = _git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    if rc != 0 or out.strip() != branch:
        fails.append(f"branch is {out.strip() or 'unreadable'!r}, expected {branch!r}")
    else:
        notes.append(f"branch {branch}")
    for a in ancestors:
        if _git(repo, "merge-base", "--is-ancestor", a, "HEAD")[0] != 0:
            fails.append(f"{a} is not an ancestor of HEAD")
        else:
            notes.append(f"{a} ancestor")
    elsewhere_ok = True
    for e in elsewhere:
        rc, kind = _git(repo, "cat-file", "-t", e)
        if rc != 0 or kind.strip() != "commit":
            fails.append(f"{e} does not exist as a commit")
            elsewhere_ok = False
            continue
        rc = _git(repo, "merge-base", "--is-ancestor", e, "HEAD")[0]
        if rc == 0:
            fails.append(f"{e} is an ancestor of HEAD: a fix made elsewhere was re-applied here")
            elsewhere_ok = False
        elif rc != 1:
            fails.append(f"{e}: ancestry unreadable (git exit {rc})")
            elsewhere_ok = False
    if elsewhere_ok:
        notes.append(f"{len(elsewhere)} fixed-elsewhere commits present and not ancestors")
    rc, out = _git(repo, "for-each-ref", "refs/remotes", "--contains", "HEAD", "--format=%(refname)")
    if rc != 0:
        fails.append("remote-tracking refs unreadable")
    elif out.strip():
        fails.append(f"HEAD is on a remote-tracking ref (pushed): {out.split()[0]}")
    else:
        notes.append("no remote-tracking ref holds HEAD")
    rc, kind = _git(repo, "cat-file", "-t", fork)
    if rc != 0 or kind.strip() != "commit":
        fails.append(f"fork point {fork} is not a commit")
    else:
        rc, out = _git(repo, "rev-list", "--merges", f"{fork}..HEAD")
        if rc != 0:
            fails.append(f"merge scan since {fork} failed")
        elif out.strip():
            fails.append(f"merge commit(s) since {fork}: {out.split()[0][:9]}")
        else:
            notes.append(f"no merge commit since {fork}")
    rc, out = _git(repo, "diff", "--cached", "--name-only")
    if rc != 0 or out.strip():
        fails.append(f"index is not empty: {', '.join(out.split()[:3]) or 'unreadable'}")
    else:
        notes.append("index empty")
    rc, out = _git(repo, "status", "--porcelain")
    if rc != 0:
        fails.append("working-tree status unreadable")
        paths = []
    else:
        paths = _porcelain_paths(out)
    owned = [x for x in paths if _campaign_owned(x, prefixes)]
    unrelated = [x for x in paths if x not in owned]
    if owned:
        fails.append(f"uncommitted campaign-owned path(s): {', '.join(owned[:4])}")
    else:
        notes.append("campaign-owned paths clean")
    notes.append("unrelated dirty (listed, never staged): " + (", ".join(unrelated) if unrelated else "none"))
    ev = {"unrelated_dirty": unrelated, "campaign_dirty": owned, "failures": len(fails)}
    if fails:
        return Result(row.id, FAIL, "; ".join(fails), row.mandatory, ev, seconds=time.time() - t0)
    return Result(row.id, PASS, "; ".join(notes), row.mandatory, ev, seconds=time.time() - t0)


def run_filecheck(row: Row, env=None) -> Result:
    """A file the next plans must land: missing -> FAIL; present but without a required field/heading -> FAIL."""
    p = row.params
    path = Path(p.get("base") or ROOT) / p["path"]
    if not path.is_file():
        return Result(row.id, FAIL, f"missing: {p['path']}", row.mandatory, {"exists": False})
    text = path.read_text(encoding="utf-8", errors="replace")
    absent = []
    for token in p["required"]:
        found = bool(re.search("^" + re.escape(token) + r"\b", text, re.M)) if token.startswith("## ") \
            else token in text
        if not found:
            absent.append(token)
    if absent:
        return Result(row.id, FAIL, f"{p['path']} lacks: {', '.join(absent)}", row.mandatory,
                      {"exists": True, "absent": absent})
    return Result(row.id, PASS, f"{p['path']} present with {len(p['required'])} required item(s)", row.mandatory,
                  {"exists": True, "absent": []})


# --- computed rows that can never be PASS here -----------------------------------------------------------------------

PRIORS_OWNER_COMMAND = "python tools/job.py priors eval --json"   # read-only; run by the Owner on the live store


def _computed_remote_live(row: Row) -> tuple:
    rec = Path(row.params.get("base") or ROOT) / row.params["record"]
    try:
        d = json.loads(rec.read_text(encoding="utf-8"))
        rowv, when = str(d.get("row")), str(d.get("recorded_at"))
    except (OSError, ValueError, AttributeError):
        return "the canonical live record could not be read; the GEX44 host was not re-probed", {"record_row": None}
    return (f"canonical record row={rowv!r} recorded {when}; the donegate never re-runs the live host, so a "
            "recorded result is quoted here and never counted as PASS"), {"record_row": rowv}


def _computed_wall_guard(row: Row) -> tuple:
    commit = row.params.get("commit", "7d1603178")
    rc = _git(ROOT, "merge-base", "--is-ancestor", commit, "HEAD")[0]
    state = {0: "is an ancestor of HEAD", 1: "is not an ancestor of HEAD"}.get(rc, "ancestry could not be read")
    return (f"{commit} {state}; wiring uaef_replay.wall_guard into envelope --autocompact is outside W8 (D5); the "
            "insertion point is recorded in the handoff"), {"commit": commit, "is_ancestor": rc == 0 if rc in (0, 1) else None}


def _computed_priors_live(row: Row) -> tuple:
    return ("the donegate never opens the live store; the Owner has not allowed a live read "
            f"(read-only command for the Owner: {PRIORS_OWNER_COMMAND})"), {"owner_command": PRIORS_OWNER_COMMAND}


def _computed_posix_timeout(row: Row) -> tuple:
    return (f"hard-timeout kill on POSIX is a Windows simulation here (platform {_PLATFORM}); no POSIX host "
            "was available"), {"platform": _PLATFORM}


def _computed_adv_flake(row: Row) -> tuple:
    return ("one-off 41/42 red in 08-03 unidentified and not reproduced; soak result is recorded by 09-03"), {}


_COMPUTED = {"remote_live": _computed_remote_live, "wall_guard": _computed_wall_guard,
             "priors_live": _computed_priors_live, "posix_timeout": _computed_posix_timeout,
             "adv_flake": _computed_adv_flake}


def run_computed(row: Row, env=None) -> Result:
    """Always UNVERIFIED. There is deliberately no PASS branch in this function: these rows describe what the
    donegate cannot prove, and the shape gate pins that."""
    detail, ev = _COMPUTED[row.params["fn"]](row)
    return Result(row.id, UNVERIFIED, detail, row.mandatory, ev)


_KINDS = {"suite": run_suite, "live": run_live, "reachability": run_reachability, "lint": run_lint,
          "reconcile": run_reconciliation, "filecheck": run_filecheck, "computed": run_computed}


def run_row(row: Row, env=None) -> Result:
    fn = _KINDS.get(row.kind)
    if fn is None:
        return Result(row.id, FAIL, f"unknown row kind {row.kind!r}", row.mandatory)
    return fn(row, env)


def run_rows(rows, env=None, on_result=None) -> list:
    """Results in table order. A row that raises is a FAIL row, never a crash of the gate."""
    results = []
    for row in rows:
        try:
            res = run_row(row, env)
        except Exception as exc:  # noqa: BLE001 -- the gate reports, it does not die
            res = Result(row.id, FAIL, f"row raised {exc.__class__.__name__}: {exc}", row.mandatory)
        results.append(res)
        if on_result is not None:
            on_result(res)
    return results


# --- verdict ---------------------------------------------------------------------------------------------------------

def _eff(res: Result) -> str:
    """The status the verdict reads. Only the BLOCKED-AS-PASS drill's mutant ever maps BLOCKED to PASS."""
    return PASS if (_BLOCKED_COUNTS_AS_PASS and res.status == BLOCKED) else res.status


def exit_code(results) -> int:
    """0 only when every mandatory row is PASS and at least one mandatory row was judged."""
    mandatory = [r for r in results if r.mandatory]
    if not mandatory and not _ALLOW_ZERO_MANDATORY:
        return 1
    return 0 if all(_eff(r) == PASS for r in mandatory) else 1


def tally(results) -> dict:
    n = {s: 0 for s in STATUSES}
    for r in results:
        n[_eff(r)] += 1
    return n


def banner(results, *, partial: bool) -> list:
    code = exit_code(results)
    lines = []
    if partial:
        lines.append("PARTIAL RUN: not a campaign verdict (only the full table's exit code counts)")
    elif code == 0:
        if any(_eff(r) == BLOCKED for r in results):
            lines.append("COMPLETE EXCEPT BLOCKED: live API certification")
        else:
            lines.append("COMPLETE (every mandatory row PASS)")
    else:
        bad = [r.id for r in results if r.mandatory and _eff(r) != PASS]
        lines.append("INCOMPLETE: mandatory rows not PASS: " + (", ".join(bad) if bad else "none judged"))
    blocked = [r.id for r in results if _eff(r) == BLOCKED]
    if blocked and (partial or code != 0):
        lines.append("BLOCKED (listed, never PASS): " + ", ".join(blocked))
    unverified = [r.id for r in results if _eff(r) == UNVERIFIED]
    if unverified:
        lines.append("NOT PROVEN (UNVERIFIED): " + ", ".join(unverified))
    return lines


# --- printing --------------------------------------------------------------------------------------------------------

def format_row(res: Result) -> str:
    flag = "mandatory" if res.mandatory else "optional"
    line = f"{res.status:<10} {res.id:<24} {res.count_text():<9} {res.seconds:7.1f}s  {flag:<9}  {scrub(res.detail)}"
    return line.rstrip()


def emit_row(res: Result, out=None) -> None:
    """One row as it completes: the status line, then (failing rows only) the last output lines."""
    out = out or sys.stdout
    print(format_row(res), file=out, flush=True)
    for ln in res.tail:
        print(f"    | {scrub(ln)}", file=out)


def print_results(results, *, partial: bool, out=None) -> int:
    out = out or sys.stdout
    code = exit_code(results)
    n = tally(results)
    m = [r for r in results if r.mandatory]
    print("", file=out)
    print("ROWS: " + " ".join(f"{s}={n[s]}" for s in STATUSES) + f" total={len(results)}", file=out)
    print(f"MANDATORY: {sum(1 for r in m if _eff(r) == PASS)}/{len(m)} PASS", file=out)
    for ln in banner(results, partial=partial):
        print(ln, file=out)
    return code


# --- the committed table: scrubbed, no environment dump -------------------------------------------------------------

_SCRUB_HOME = True   # mutation-drill switch (tests only): False writes paths as they are (V-DG-MUT-SCRUB-OFF)
_SECRET_RX = (re.compile(r"sk-[A-Za-z0-9_\-]{12,}"), re.compile(r"(?i)(ANTHROPIC_[A-Z_]*=)\S+"))


def _path_forms(p: Path) -> list:
    s = str(p)
    forms = {s, s.replace("\\", "/")}
    if len(s) > 2 and s[1] == ":":
        forms.add("/" + s[0].lower() + s[2:].replace("\\", "/"))   # the MSYS form /c/Users/...
    return sorted(forms, key=len, reverse=True)


def scrub(text: str) -> str:
    """Rewrite the repo root to <repo> and the home directory to <home> (every slash form, case-insensitive), and
    redact credential-shaped values. The committed table never carries the host's home path."""
    out = str(text)
    if _SCRUB_HOME:
        pairs = [(f, "<repo>") for f in _path_forms(ROOT)]
        try:
            _ph = {Path.home()}
        except (RuntimeError, KeyError, OSError):  # no HOME/USERPROFILE at all: the row's own refusal text must still print
            _ph = set()
        homes = _ph | {Path(v) for k in ("USERPROFILE", "HOME") if (v := os.environ.get(k))}
        for h in homes:
            pairs += [(f, "<home>") for f in _path_forms(h)]
        for form, repl in sorted(pairs, key=lambda x: len(x[0]), reverse=True):
            out = re.sub(re.escape(form), repl, out, flags=re.IGNORECASE)
    for rx in _SECRET_RX:
        out = rx.sub(lambda m: (m.group(1) if m.groups() else "") + "<redacted>", out)
    return out


def _scrub_obj(obj):
    if isinstance(obj, str):
        return scrub(obj)
    if isinstance(obj, dict):
        return {k: _scrub_obj(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_scrub_obj(v) for v in obj]
    return obj


def git_head() -> str:
    rc, out = _git(ROOT, "rev-parse", "HEAD")
    return out.strip() if rc == 0 else "unknown"


def build_table(results, *, partial: bool, head: str | None = None) -> dict:
    rows = []
    for r in results:
        rows.append({"id": r.id, "status": r.status, "mandatory": r.mandatory, "detail": scrub(r.detail),
                     "passed": r.passed, "total": r.total, "seconds": round(r.seconds, 1),
                     "evidence": _scrub_obj(r.evidence)})
    return {"schema": "uaef.donegate.table/1", "git_head": head or git_head(),
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "partial": partial,
            "exit_code": exit_code(results), "banner": [scrub(b) for b in banner(results, partial=partial)],
            "tally": tally(results), "rows": rows}


def render_markdown(table: dict) -> str:
    lines = ["# UAEF done-gate table", "",
             f"- git_head: `{table['git_head']}`", f"- generated_at: {table['generated_at']}",
             f"- partial run: {table['partial']}", f"- exit code: {table['exit_code']}", ""]
    lines += [f"**{b}**" for b in table["banner"]]
    lines += ["", "| status | row | mandatory | count | detail |", "|---|---|---|---|---|"]
    for r in table["rows"]:
        count = f"{r['passed']}/{r['total']}" if r["total"] is not None else "-"
        lines.append(f"| {r['status']} | {r['id']} | {'yes' if r['mandatory'] else 'no'} | {count} | "
                     f"{r['detail'].replace('|', '/')} |")
    return "\n".join(lines) + "\n"


def write_table(results, stem, *, partial: bool, head: str | None = None) -> tuple:
    """<stem>.json and <stem>.md: per-row status, detail, evidence counts and the banner. Scrubbed, no env dump."""
    table = build_table(results, partial=partial, head=head)
    base = Path(stem)
    base.parent.mkdir(parents=True, exist_ok=True)
    jp, mp = base.with_name(base.name + ".json"), base.with_name(base.name + ".md")
    jp.write_text(json.dumps(table, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    mp.write_text(render_markdown(table), encoding="utf-8", newline="\n")
    return jp, mp


# --- the table -------------------------------------------------------------------------------------------------------

def _suite(id_, title, script, parser, floor, *, timeout=DEFAULT_TIMEOUT_S, args=()):
    return Row(id_, title, argv=(f"tools/{script}", *args), parser=parser, floor=floor, timeout=timeout)


def default_rows() -> list:
    """The real table. Floors for the first eleven are the counts verified green in phase 8 / the phase plans; the
    five in FLOORS_MEASURED were set from the first full run on this HEAD (2026-12-11, 09-01 Task 2)."""
    rows = [
        _suite("dj_core", "durable-job store core", "test_durable_job.py", "passfail", 23),
        _suite("dj_int", "CPP integration (V-DJ-INT)", "test_durable_job_int.py", "passfail", 24),
        _suite("dj_route", "router + DAG + backpressure (V-DJ-ROUTE)", "test_durable_job_route.py", "gates", 44),
        _suite("dj_adapt", "adapters (V-DJ-ADAPT)", "test_durable_job_adapt.py", "gates", 30),
        _suite("dj_priors", "compounding priors (V-DJ-PRIOR)", "test_durable_job_priors.py", "gates", 35),
        _suite("dj_remote", "remote GEX44 adapter (V-DJ-REMOTE)", "test_durable_job_remote.py", "gates", 33),
        _suite("dj_contract", "uaef.job.v1 contract (V-DJ-CONTRACT)", "test_durable_job_contract.py", "gates", 14),
        _suite("dj_adv", "adversarial certification (V-DJ-ADV)", "test_durable_job_adv.py", "gates", 45),
        _suite("hook_boundary", "PreToolUse hook across the process boundary", "test_hook_boundary.py", "tagged", 7),
        _suite("uaef_baseline", "UAEF measurement baseline", "test_uaef_baseline.py", "passfail", 31),
        _suite("gsd_epoch", "gsd epoch", "test_gsd_epoch.py", "tagged", 111),
        # MEASURED floors (first green run on this HEAD, 2026-12-11): filled in below by FLOORS_MEASURED.
        _suite("gsd_milestone_scaffold", "gsd milestone scaffold", "test_gsd_milestone_scaffold.py", "tagged",
               FLOORS_MEASURED["gsd_milestone_scaffold"]),
        _suite("gsd_mission", "gsd mission", "test_gsd_mission.py", "tagged", FLOORS_MEASURED["gsd_mission"]),
        _suite("mission_continuity", "mission continuity", "test_mission_continuity.py", "tagged",
               FLOORS_MEASURED["mission_continuity"]),
        _suite("cpp_gsd_long_routing", "cpp gsd long routing", "test_cpp_gsd_long_routing.py", "tagged",
               FLOORS_MEASURED["cpp_gsd_long_routing"]),
        _suite("uaef_fixes", "UAEF F1-F3 fixes", "test_uaef_fixes.py", "passfail", FLOORS_MEASURED["uaef_fixes"]),
        _suite("donegate_selftest", "this gate's own engine suite (V-DG)", "test_uaef_donegate.py", "gates",
               SELFTEST_FLOOR),
    ]
    # Rows owned by 09-02 / 09-03: they read FAIL (missing) until those plans land the suite.
    for grp in ("ukdl", "detector", "ratchet", "inheritance"):
        rows.append(_suite(f"w8_{grp}", f"W8 {grp} (V-W8)", "test_uaef_w8.py", "gates", W8_FLOORS[grp],
                           args=("--group", grp)))
    rows.append(Row("tower_chain", "tower persistent_state chain verifies",
                    argv=("tools/family_baseline.py", "verify", "persistent_state"), parser="exit"))
    rows += [
        Row("fresh_agent_record", "recorded fresh-agent inheritance transcript", kind="filecheck",
            params={"path": "vault/programs/uaef/inheritance-fresh-agent.md",
                    "required": ["Provenance:", "Scenario verdict: CORRECT", "Forbidden reads:"]}),
        Row("handoff_present", "handoff a fresh agent can resume from", kind="filecheck",
            params={"path": ".planning/UAEF-RESUMPTION.md",
                    "required": ["## OWNER_QUEUE", "## OWNER DECISION NEEDED", "## Not proven", "## Resume"]}),
        Row("instruction_lint", "prompt anti-pattern lint on the new instruction text", kind="lint",
            params={"sources": lint_sources_default()}),
        Row("reachability", "modules/liveness/reachability.py gate", kind="reachability"),
        Row("reconciliation", "commit / branch reconciliation (read-only git)", kind="reconcile"),
        # Optional rows: BLOCKED / UNVERIFIED by construction, listed with a computed reason, never PASS.
        Row("live_messages_async", "live Messages-API async-tools certification", kind="live", mandatory=False,
            params={"module": "messages_async", "cls": "MessagesAsyncAdapter", "cap": "async_tools_live"}),
        Row("live_managed_agents", "live Managed-Agents session certification", kind="live", mandatory=False,
            params={"module": "managed_agents", "cls": "ManagedAgentsAdapter", "cap": "session_live"}),
        Row("remote_live_gex44", "GEX44 live run (canonical record)", kind="computed", mandatory=False,
            params={"fn": "remote_live", "record": ".planning/phases/06-w5-remote-gex44-adapter-and-orca-x-json-"
                                                   "contract/06-remote-live.json"}),
        Row("priors_live_recheck", "priors held-out recheck on the live store", kind="computed", mandatory=False,
            params={"fn": "priors_live"}),
        Row("posix_hard_timeout", "POSIX hard-timeout kill", kind="computed", mandatory=False,
            params={"fn": "posix_timeout"}),
        Row("wall_guard_wired", "wall guard wired into envelope --autocompact (D5)", kind="computed",
            mandatory=False, params={"fn": "wall_guard", "commit": "7d1603178"}),
        Row("adv_flake_41_42", "one-off 41/42 ADV red (08-03) identified", kind="computed", mandatory=False,
            params={"fn": "adv_flake"}),
    ]
    return rows


# Observed on the first full run on this HEAD (2026-12-11, uaef/v1 after e759d1bca, native git first on PATH; under
# the MSYS git of a Git Bash shell three of these read falsely red). cpp_gsd_long_routing printed 8/9 (red) on the
# host: the deployed ~/.claude/commands/cpp-gsd-long.md lacks the 05-03 routing section; its floor is its total.
FLOORS_MEASURED = {"gsd_milestone_scaffold": 18, "gsd_mission": 248, "mission_continuity": 38,
                   "cpp_gsd_long_routing": 9, "uaef_fixes": 8}
SELFTEST_FLOOR = 31   # this suite's own total (tools/test_uaef_donegate.py: 25 gates + 6 drills)
# V-W8 group totals (tools/test_uaef_w8.py --group <g>), raised to the observed count as each plan lands its gates.
# ukdl and inheritance: 09-02 (the tracer set 14 and 3; the 21 entries raised ukdl to 23, the CLAUDE.md pointer
# gates raised inheritance to 7; 09-03 Task 1 added V-W8-INH-RECORD-VALID: 8; 09-03 Task 2 added the three baseline
# gates: 11). detector: 09-02 Task 3 (12).
# ratchet: 09-03 Task 2 (V-W8-RAT-01..05 and the two drills: 7).
W8_FLOORS = {"ukdl": 23, "detector": 12, "ratchet": 7, "inheritance": 11}


def main(argv=None, rows=None) -> int:
    ap = argparse.ArgumentParser(prog="uaef_donegate", description=__doc__.splitlines()[0])
    ap.add_argument("--only", default="", help="comma-separated row ids (a partial run never prints COMPLETE)")
    ap.add_argument("--list", action="store_true", help="list the rows and exit")
    ap.add_argument("--out", default="", metavar="STEM",
                    help="also write the scrubbed per-row table to STEM.json and STEM.md")
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    table = list(default_rows() if rows is None else rows)
    ids = [r.id for r in table]
    if args.list:
        for r in table:
            print(f"{r.id:<24} {'mandatory' if r.mandatory else 'optional':<9} floor={r.floor:<4} {r.title}")
        return 0
    partial = False
    if args.only:
        want = [s for s in (x.strip() for x in args.only.split(",")) if s]
        unknown = [w for w in want if w not in ids]
        if unknown:
            print(f"unknown row id(s): {', '.join(unknown)}; known: {', '.join(ids)}", file=sys.stderr)
            return 2
        table = [r for r in table if r.id in want]
        partial = True   # any --only run is partial, even when it names every row
    results = run_rows(table, on_result=emit_row)
    code = print_results(results, partial=partial)
    if args.out:
        jp, mp = write_table(results, args.out, partial=partial)
        print(f"table written: {scrub(str(jp))} and {scrub(str(mp))}")
    return code


if __name__ == "__main__":
    sys.exit(main())
