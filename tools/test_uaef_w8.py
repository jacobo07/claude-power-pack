"""V-W8-* gates (UAEF W8, phase 9): institutional promotion of what W0-W7 measured.

Groups (`--group <name>` runs only that group; no flag runs all registered gates):
  ukdl         the promotion block in vault/knowledge_base/ukdl-universal.md: format, gate refs, commits, paths,
               mutated copies that must be refused
  inheritance  a fresh agent can reach the fabric: each entry is retrievable through modules.gsd_x.recall
               (hermetic temp db, never the shared recall state) and the CLAUDE.md pointer names real paths
  detector     tools/uaef_state_detector.py fails a deficient project and passes the campaign state layer
  ratchet      the tower ratchet negative control (09-03)

Each rule has a negative control: a mutated copy the validator must refuse, or a drill that turns a switch off and
passes only when its probe goes red (AssertionError). Mutated copies live in a temp dir; the repo is never modified.
The suite never opens the live durable-job store, never calls state_dir() or db_path() of the recall module, and makes
no network or paid call. Run from the repo root: python tools/test_uaef_w8.py [--group ukdl]
"""
from __future__ import annotations

import argparse
import atexit
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

GROUPS = ("ukdl", "detector", "ratchet", "inheritance")
_ap = argparse.ArgumentParser(prog="test_uaef_w8", description="V-W8 gates")
_ap.add_argument("--group", choices=GROUPS, default=None, help="run only this group of gates")
SELECTED = _ap.parse_known_args()[0].group

TMP = Path(tempfile.mkdtemp(prefix="w8_"))
atexit.register(shutil.rmtree, str(TMP), True)

RESULTS: list[tuple[str, bool, str]] = []
_seq = [0]


def gate(name: str, group: str):
    """Run the gate now (house style) when its group is selected; a gate reports, it does not crash the run."""
    def deco(fn):
        if SELECTED is not None and group != SELECTED:
            return fn
        try:
            RESULTS.append((name, True, str(fn() or "")))
        except Exception as exc:  # noqa: BLE001
            RESULTS.append((name, False, f"{exc.__class__.__name__}: {exc}"))
        return fn
    return deco


def drill(name: str, group: str, module, flag: str, value, probe) -> None:
    """Set `module.<flag>` to the mutant value, run the probe, PASS only when the probe raises AssertionError."""
    @gate(name, group)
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


# ====================================================================================================== UKDL block
UKDL = ROOT / "vault" / "knowledge_base" / "ukdl-universal.md"
CLAUDE_MD = ROOT / "CLAUDE.md"
BEGIN = "<!-- uaef-w8:begin -->"
END = "<!-- uaef-w8:end -->"
ID_RE = re.compile(r"^(HR|PR|T)-[A-Z0-9][A-Z0-9-]*-001$")
FIELD_RE = re.compile(r"^(TRIGGER|ACCION|ORIGEN|GATE|STATUS|OPEN):[ \t]*(.*)$")
REQUIRED_FIELDS = ("TRIGGER", "ACCION", "ORIGEN", "GATE")
STATUS_VALUES = ("OPEN", "FIXED_ELSEWHERE")
GATE_REF_RE = re.compile(r"^(V-[A-Z0-9][A-Z0-9-]*) in (tools/[A-Za-z0-9_]+\.py)$")
HASH_RE = re.compile(r"(?<![0-9A-Za-z])[0-9a-f]{7,40}(?![0-9A-Za-z])")
PATH_RE = re.compile(r"(?<![A-Za-z0-9_./-])((?:vault|tools|modules|hooks|commands|\.planning)/[A-Za-z0-9_./*-]+)")
MAX_ENTRY_CHARS = 1100
DAIF_HEADING = re.compile(r"(?m)^## DAIF Two-Arm Behavioral Trial")


def _is_hash(tok: str) -> bool:
    """A commit-looking token: 7-40 hex characters with at least one digit and one letter (dates are all digits)."""
    return bool(re.search(r"[0-9]", tok)) and bool(re.search(r"[a-f]", tok))


def parse_block(path) -> dict:
    """Parse the uaef-w8 block of `path` -> {problems, entries, raw}. Pure text: nothing is resolved here."""
    raw = Path(path).read_text(encoding="utf-8", errors="replace")
    out = {"problems": [], "entries": [], "raw": raw, "block": ""}
    nb, ne = raw.count(BEGIN), raw.count(END)
    if nb != 1 or ne != 1:
        out["problems"].append(f"markers: {nb} begin and {ne} end, want exactly one block")
        return out
    b, e = raw.index(BEGIN), raw.index(END)
    if e < b:
        out["problems"].append("markers: the end marker comes before the begin marker")
        return out
    daif = DAIF_HEADING.search(raw)
    if daif and daif.start() < e:
        out["problems"].append("placement: the block is not before the DAIF Two-Arm heading")
    block = raw[b + len(BEGIN):e]
    out["block"] = block
    cur = None
    for ln in block.splitlines():
        if ln.startswith("### "):
            cur = {"id": ln[4:].strip(), "lines": [ln], "closed": False, "fields": {}}
            out["entries"].append(cur)
            continue
        if ln.startswith("#"):
            cur = None
            continue
        if cur is None:
            continue
        if not ln.strip():
            cur["closed"] = True
            continue
        if cur["closed"]:
            if not any(p.startswith(f"{cur['id']}: text after a blank line") for p in out["problems"]):
                out["problems"].append(f"{cur['id']}: text after a blank line inside the entry")
            continue
        cur["lines"].append(ln)
    for ent in out["entries"]:
        cur_key = None
        for ln in ent["lines"][1:]:
            m = FIELD_RE.match(ln)
            if m:
                cur_key = m.group(1)
                if cur_key in ent["fields"]:
                    out["problems"].append(f"{ent['id']}: field {cur_key} appears twice")
                ent["fields"][cur_key] = m.group(2).strip()
            elif cur_key is None:
                out["problems"].append(f"{ent['id']}: text before the first field")
            else:
                ent["fields"][cur_key] = (ent["fields"][cur_key] + " " + ln.strip()).strip()
    return out


def check_format(parsed: dict) -> list:
    probs = list(parsed["problems"])
    raw = parsed["raw"]
    if not parsed["entries"] and not any(p.startswith("markers") for p in probs):
        probs.append("the block holds no ### entries")
    for ent in parsed["entries"]:
        eid = ent["id"]
        if not ID_RE.match(eid):
            probs.append(f"{eid}: id does not match ^(HR|PR|T)-[A-Z0-9][A-Z0-9-]*-001$")
        n_all = len(re.findall(r"(?m)^###[ \t]+" + re.escape(eid) + r"[ \t]*\r?$", raw))
        if n_all != 1:
            probs.append(f"{eid}: id is not unique in the file ({n_all} headings)")
        size = len("\n".join(ent["lines"]))
        if size > MAX_ENTRY_CHARS:
            probs.append(f"{eid}: entry is {size} characters, over {MAX_ENTRY_CHARS}")
        for key in REQUIRED_FIELDS:
            if not ent["fields"].get(key):
                probs.append(f"{eid}: {key} is missing or empty")
        toks = status_tokens(ent)
        bad = [t for t in toks if t not in STATUS_VALUES]
        if bad or ("STATUS" in ent["fields"] and not toks):
            probs.append(f"{eid}: STATUS {ent['fields'].get('STATUS')!r} is not a comma list of {STATUS_VALUES}")
        if "OPEN" in toks and not ent["fields"].get("OPEN"):
            probs.append(f"{eid}: STATUS OPEN without an OPEN: sentence naming what no gate pins")
        if "OPEN" in ent["fields"] and "OPEN" not in toks:
            probs.append(f"{eid}: an OPEN: sentence without STATUS: OPEN")
    return probs


def status_tokens(ent: dict) -> list:
    """STATUS is a comma list drawn from STATUS_VALUES, e.g. 'FIXED_ELSEWHERE, OPEN'; absent means pinned and closed."""
    return [t.strip() for t in ent["fields"].get("STATUS", "").split(",") if t.strip()]


def gate_refs(ent: dict) -> list:
    """The GATE field as a list of (raw part, matched (id, file) or None)."""
    parts = [p.strip() for p in ent["fields"].get("GATE", "").split(",") if p.strip()]
    out = []
    for p in parts:
        m = GATE_REF_RE.match(p)
        out.append((p, (m.group(1), m.group(2)) if m else None))
    return out


_FILE_CACHE: dict = {}


def _read_repo_file(rel: str, root: Path) -> str | None:
    key = (str(root), rel)
    if key not in _FILE_CACHE:
        p = root / rel
        _FILE_CACHE[key] = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None
    return _FILE_CACHE[key]


def check_gates(parsed: dict, root: Path = ROOT) -> list:
    probs = []
    for ent in parsed["entries"]:
        refs = gate_refs(ent)
        if not refs:
            continue                      # check_format already reported the empty GATE
        for part, m in refs:
            if m is None:
                probs.append(f"{ent['id']}: GATE part {part!r} is not '<V-ID> in tools/<file>.py'")
                continue
            gid, rel = m
            text = _read_repo_file(rel, root)
            if text is None:
                probs.append(f"{ent['id']}: GATE file {rel} does not exist")
            elif not re.search(r"(?<![A-Za-z0-9-])" + re.escape(gid) + r"(?![A-Za-z0-9-])", text):
                probs.append(f"{ent['id']}: gate id {gid} does not appear in {rel}")
    return probs


_GIT_CACHE: dict = {}


def git_ok(*args) -> bool:
    key = args
    if key not in _GIT_CACHE:
        p = subprocess.run(["git", *args], cwd=str(ROOT), capture_output=True, text=True, timeout=60)
        _GIT_CACHE[key] = p.returncode == 0
    return _GIT_CACHE[key]


def commit_exists(h: str) -> bool:
    return git_ok("cat-file", "-e", f"{h}^{{commit}}")


# Last commit of uaef/v1. The branch is merged, so HEAD also holds the fixes made elsewhere: "not re-fixed by the
# campaign" is a fact about this tip, not about HEAD.
CAMPAIGN_TIP = "151696467"


def is_ancestor(h: str, ref: str = "HEAD") -> bool:
    return git_ok("merge-base", "--is-ancestor", h, ref)


def origen_hashes(ent: dict) -> list:
    return [t for t in HASH_RE.findall(ent["fields"].get("ORIGEN", "")) if _is_hash(t)]


def origen_paths(ent: dict) -> list:
    return [p.rstrip(".,;:)") for p in PATH_RE.findall(ent["fields"].get("ORIGEN", ""))]


def _clean_path(tok: str) -> str:
    return re.sub(r":\d+(?:-\d+)?$", "", tok)


def check_commits(parsed: dict) -> list:
    probs = []
    for ent in parsed["entries"]:
        for h in origen_hashes(ent):
            if not commit_exists(h):
                probs.append(f"{ent['id']}: commit {h} does not resolve (git cat-file -e)")
    return probs


def check_paths(parsed: dict, root: Path = ROOT) -> list:
    probs = []
    for ent in parsed["entries"]:
        for tok in origen_paths(ent):
            rel = _clean_path(tok)
            ok = bool(list(root.glob(rel))) if "*" in rel else (root / rel).exists()
            if not ok:
                probs.append(f"{ent['id']}: path {rel} does not exist")
    return probs


def validate(path, root: Path = ROOT) -> list:
    parsed = parse_block(path)
    return check_format(parsed) + check_gates(parsed, root) + check_commits(parsed) + check_paths(parsed, root)


def mutated(name: str, fn) -> Path:
    """A temp copy of the UKDL file with `fn(raw_text) -> raw_text` applied."""
    _seq[0] += 1
    raw = UKDL.read_bytes().decode("utf-8", errors="replace")
    out = TMP / f"mut_{_seq[0]}_{name}.md"
    out.write_bytes(fn(raw).encode("utf-8"))
    return out


def _in_block(sub):
    """Apply `sub(tail) -> tail` to the text after the begin marker only (the older entries stay untouched)."""
    def fn(raw: str) -> str:
        head, tail = raw.split(BEGIN, 1)
        return head + BEGIN + sub(tail)
    return fn


BASE = parse_block(UKDL)
BASE_PROBLEMS = validate(UKDL)
FIRST = BASE["entries"][0] if BASE["entries"] else None


def assert_refused(copy: Path, needle: str) -> str:
    probs = validate(copy)
    assert any(needle in p for p in probs), f"mutated copy not refused for {needle!r}: {probs[:4]}"
    return f"refused: {next(p for p in probs if needle in p)[:120]}"


@gate("V-W8-UKDL-01-BLOCK-FORMAT", "ukdl")
def _():
    fmt = check_format(BASE)
    assert fmt == [], f"format problems: {fmt[:5]}"
    n = len(BASE["entries"])
    assert n >= 1, "no entries in the block"
    sizes = [len("\n".join(e["lines"])) for e in BASE["entries"]]
    return f"{n} entries, ids unique, every entry has TRIGGER/ACCION/ORIGEN/GATE, largest {max(sizes)} of {MAX_ENTRY_CHARS} chars"


@gate("V-W8-UKDL-02-GATE-REFS-RESOLVE", "ukdl")
def _():
    probs = check_gates(BASE)
    assert probs == [], f"unresolved gate refs: {probs[:5]}"
    n = sum(len(gate_refs(e)) for e in BASE["entries"])
    return f"{n} gate refs over {len(BASE['entries'])} entries: each file exists and holds the V-ID literally"


@gate("V-W8-UKDL-03-COMMITS-RESOLVE", "ukdl")
def _():
    probs = check_commits(BASE)
    assert probs == [], f"unresolved commits: {probs[:5]}"
    hs = sorted({h for e in BASE["entries"] for h in origen_hashes(e)})
    return f"{len(hs)} distinct cited commits resolve with git cat-file -e: {', '.join(hs)}"


@gate("V-W8-UKDL-04-PATHS-EXIST", "ukdl")
def _():
    probs = check_paths(BASE)
    assert probs == [], f"missing paths: {probs[:5]}"
    ps = sorted({_clean_path(p) for e in BASE["entries"] for p in origen_paths(e)})
    return f"{len(ps)} distinct repo paths cited in ORIGEN lines all exist"


@gate("V-W8-UKDL-05-PLACEMENT", "ukdl")
def _():
    assert BASE["problems"] == [], BASE["problems"]
    raw = BASE["raw"]
    assert raw.count(BEGIN) == 1 and raw.count(END) == 1, "marker count"
    daif = DAIF_HEADING.search(raw)
    assert daif is not None and raw.index(END) < daif.start(), "the block is not before the DAIF Two-Arm heading"
    assert BASE_PROBLEMS == [], f"validate(real file): {BASE_PROBLEMS[:4]}"
    return "one block, before the DAIF Two-Arm heading; validate() of the real file is clean (positive control)"


@gate("V-W8-UKDL-06-MUT-MISSING-GATE", "ukdl")
def _():
    assert BASE_PROBLEMS == []
    return assert_refused(mutated("nogate", _in_block(lambda t: re.sub(r"(?m)^GATE:.*\r?\n", "", t, 1))), "GATE is missing")


@gate("V-W8-UKDL-07-MUT-UNKNOWN-GATE", "ukdl")
def _():
    sub = lambda t: re.sub(r"V-[A-Z0-9][A-Z0-9-]*( in tools/)", r"V-NO-SUCH-GATE-XYZ\1", t, 1)  # noqa: E731
    return assert_refused(mutated("badgate", _in_block(sub)), "V-NO-SUCH-GATE-XYZ does not appear")


@gate("V-W8-UKDL-08-MUT-UNKNOWN-COMMIT", "ukdl")
def _():
    def sub(t: str) -> str:
        m = re.search(r"(?m)^ORIGEN:.*$", t)
        line = m.group(0)
        tok = next(x for x in HASH_RE.findall(line) if _is_hash(x))
        return t.replace(line, line.replace(tok, "1234567ab", 1), 1)
    return assert_refused(mutated("badcommit", _in_block(sub)), "commit 1234567ab does not resolve")


@gate("V-W8-UKDL-09-MUT-DUPLICATE-ID", "ukdl")
def _():
    fid = FIRST["id"]
    copy = mutated("dupid", lambda raw: raw + f"\r\n### {fid}\r\nstray duplicate heading\r\n")
    return assert_refused(copy, "is not unique")


@gate("V-W8-UKDL-10-MUT-MISSING-BLOCK", "ukdl")
def _():
    one = assert_refused(mutated("nobegin", lambda raw: raw.replace(BEGIN, "", 1)), "markers: 0 begin and 1 end")
    two = assert_refused(mutated("twobegin", lambda raw: raw.replace(END, BEGIN + END, 1)), "markers: 2 begin and 1 end")
    return f"{one}; {two}"


@gate("V-W8-UKDL-11-MUT-BLANK-LINE", "ukdl")
def _():
    sub = lambda t: re.sub(r"(?m)^(TRIGGER:.*)\r?\n", r"\1\r\n\r\n", t, 1)  # noqa: E731
    return assert_refused(mutated("blank", _in_block(sub)), "text after a blank line")


@gate("V-W8-UKDL-12-MUT-OVERSIZE", "ukdl")
def _():
    sub = lambda t: re.sub(r"(?m)^(ORIGEN:.*)$", lambda m: m.group(1) + " filler words" * 120, t, 1)  # noqa: E731
    return assert_refused(mutated("big", _in_block(sub)), f"over {MAX_ENTRY_CHARS}")


@gate("V-W8-UKDL-13-MUT-MISSING-PATH", "ukdl")
def _():
    def sub(t: str) -> str:
        m = re.search(r"(?m)^ORIGEN:.*$", t)
        line = m.group(0)
        tok = _clean_path(origen_paths({"fields": {"ORIGEN": line}})[0])
        stem, dot, ext = tok.rpartition(".")
        return t.replace(line, line.replace(tok, f"{stem}_gone{dot}{ext}", 1), 1)
    return assert_refused(mutated("badpath", _in_block(sub)), "_gone")


@gate("V-W8-UKDL-14-MUT-DELETED-HEADING", "ukdl")
def _():
    copy = mutated("nohead", _in_block(lambda t: re.sub(r"(?m)^### .*\r?\n", "", t, 1)))
    got = parse_block(copy)
    assert [e["id"] for e in got["entries"]] == [e["id"] for e in BASE["entries"][1:]], \
        "a deleted heading left the entry list unchanged"
    return f"the first entry {FIRST['id']} is gone from the parsed list ({len(BASE['entries'])} -> {len(got['entries'])})"


# ============================================================ UKDL coverage, open weaknesses, fixed elsewhere
# The 09-02 finding map, embedded: finding -> entry id. A missing or an extra id is refused.
FINDING_MAP = {
    "F1 unfenced writes": "HR-ATTEMPT-WRITE-CARRIES-ITS-FENCE-001",
    "F2 missing fsync": "HR-DURABLE-WRITE-IS-FSYNCED-BEFORE-ACK-001",
    "F3 discarded or unregistered results": "PR-A-RESULT-NOBODY-REGISTERED-IS-DISCARDED-001",
    "green-but-dead": "T-HOST-WORKING-IS-NOT-A-TOOL-CALL-001",
    "identity gap, pid recycle": "HR-PROCESS-IDENTITY-IS-PID-PLUS-START-001",
    "unacknowledged worker rollover": "T-UNACKNOWLEDGED-WORKER-IS-NOT-AN-OWNER-001",
    "lost children at EXPIRED": "T-TRANSCRIPT-CHILD-IS-NOT-LOST-AT-30-MIN-001",
    "wrong-terminal delivery": "T-RESULT-DELIVERED-TO-THE-WRONG-TERMINAL-001",
    "armed-never-started": "T-ARMED-IS-NOT-STARTED-001",
    "wall below the fresh floor": "T-WALL-GUARD-X1-5-ACCEPTS-THE-INCIDENT-WALL-001",
    "scaffolder over-match": "T-NUMBERED-PROSE-READ-AS-PHASES-001",
    "torn result turns HOLD into CLEAR": "T-TORN-RESULT-READS-AS-CLEAR-001",
    "superseded child keeps running": "T-SUPERSEDED-CHILD-KEEPS-RUNNING-001",
    "global deferral leaves no event": "T-GLOBAL-DEFERRAL-LEAVES-NO-EVENT-001",
    "link failure hides a real FAIL": "HR-A-LINK-FAILURE-EXPLAINS-ONLY-ITS-OWN-JOB-001",
    "dash-led remote segments": "T-DASH-LED-PATH-SEGMENT-READ-AS-OPTION-001",
    "trailing-newline validators": "T-DOLLAR-ANCHOR-ACCEPTS-A-TRAILING-NEWLINE-001",
    "live-store check compared only mtime": "T-MTIME-ONLY-STAT-MISSES-A-WAL-WRITE-001",
    "instrument blind to the fabric": "T-BENCHMARK-INSTRUMENT-BLIND-TO-THE-FABRIC-001",
    "bounded call waits on a grandchild's pipe": "T-TIMEOUT-KILLS-THE-CHILD-NOT-THE-DRAIN-001",
    "advice pattern matches a tool name anywhere": "T-ADVICE-PATTERN-MATCHES-A-TOOL-NAME-ANYWHERE-001",
}
MAP_IDS = set(FINDING_MAP.values())
# Named weaknesses that must say STATUS: OPEN. Other entries may be OPEN too (F3 registration, the scaffolder): the
# gate refuses a missing OPEN on these three, and does not refuse an extra one.
OPEN_SET = ("T-WALL-GUARD-X1-5-ACCEPTS-THE-INCIDENT-WALL-001", "T-TORN-RESULT-READS-AS-CLEAR-001",
            "T-SUPERSEDED-CHILD-KEEPS-RUNNING-001")
ELSEWHERE = {"T-HOST-WORKING-IS-NOT-A-TOOL-CALL-001": "014283a9e",
             "T-UNACKNOWLEDGED-WORKER-IS-NOT-AN-OWNER-001": "a68836237",
             "T-WALL-GUARD-X1-5-ACCEPTS-THE-INCIDENT-WALL-001": "7d1603178"}
REPLAY_REPORT = "vault/programs/uaef/replay-report.json"
SCAFFOLD_ID, SCAFFOLD_COMMIT, SCAFFOLD_GATE = ("T-NUMBERED-PROSE-READ-AS-PHASES-001", "20ff285e4",
                                               "V-GSDX-SCAFFOLD-PHASES-FROM-PACKET")
WALL_ID = "T-WALL-GUARD-X1-5-ACCEPTS-THE-INCIDENT-WALL-001"


def _by_id(parsed: dict) -> dict:
    return {e["id"]: e for e in parsed["entries"]}


def coverage_problems(parsed: dict) -> list:
    ids = [e["id"] for e in parsed["entries"]]
    probs = [f"coverage: missing id {m}" for m in sorted(MAP_IDS - set(ids))]
    probs += [f"coverage: extra id {x} is not in the finding map" for x in sorted(set(ids) - MAP_IDS)]
    if len(ids) != len(set(ids)):
        probs.append("coverage: duplicate ids in the block")
    return probs


def open_problems(parsed: dict) -> list:
    probs, by = [], _by_id(parsed)
    for oid in OPEN_SET:
        ent = by.get(oid)
        if ent is None:
            continue                      # coverage_problems reports the missing id
        if "OPEN" not in status_tokens(ent):
            probs.append(f"{oid}: in the open set without STATUS: OPEN")
        elif len(ent["fields"].get("OPEN", "")) < 20:
            probs.append(f"{oid}: the OPEN: sentence does not name what no gate pins")
    return probs


def elsewhere_problems(parsed: dict) -> list:
    probs, by = [], _by_id(parsed)
    for eid, h in ELSEWHERE.items():
        ent = by.get(eid)
        if ent is None:
            continue
        if "FIXED_ELSEWHERE" not in status_tokens(ent):
            probs.append(f"{eid}: cites {h} without STATUS FIXED_ELSEWHERE")
        origen = ent["fields"].get("ORIGEN", "")
        if h not in origen:
            probs.append(f"{eid}: ORIGEN does not cite commit {h}")
        if REPLAY_REPORT not in origen:
            probs.append(f"{eid}: ORIGEN does not cite {REPLAY_REPORT}")
    sc = by.get(SCAFFOLD_ID)
    if sc is not None:
        if SCAFFOLD_COMMIT not in sc["fields"].get("ORIGEN", ""):
            probs.append(f"{SCAFFOLD_ID}: ORIGEN does not cite {SCAFFOLD_COMMIT}")
        if SCAFFOLD_GATE not in sc["fields"].get("GATE", ""):
            probs.append(f"{SCAFFOLD_ID}: GATE does not cite its own gate {SCAFFOLD_GATE}")
    return probs


def _drop_heading(entry_id: str):
    return _in_block(lambda t: re.sub(r"(?m)^### " + re.escape(entry_id) + r"\r?\n", "", t, 1))


@gate("V-W8-UKDL-15-COVERAGE-21-IDS", "ukdl")
def _():
    assert len(FINDING_MAP) == 21 == len(MAP_IDS), f"the embedded map holds {len(FINDING_MAP)} findings"
    assert BASE_PROBLEMS == [], BASE_PROBLEMS[:3]
    probs = coverage_problems(BASE)
    assert probs == [], f"coverage: {probs[:4]}"
    assert len(BASE["entries"]) == 21, f"{len(BASE['entries'])} entries in the block"
    return "21 findings, 21 entries, the id set equals the finding map (no missing, no extra)"


@gate("V-W8-UKDL-16-MUT-COVERAGE", "ukdl")
def _():
    gone = "T-ARMED-IS-NOT-STARTED-001"
    missing = coverage_problems(parse_block(mutated("cov_missing", _drop_heading(gone))))
    assert any(f"missing id {gone}" in p for p in missing), f"a deleted entry was not reported: {missing}"

    def add_extra(raw: str) -> str:
        return raw.replace(END, "### HR-EXTRA-ENTRY-NOT-IN-THE-MAP-001\r\nTRIGGER: x\r\nACCION: x\r\nORIGEN: x\r\n"
                                "GATE: V-DJ-ADV-MUT-FENCE in tools/test_durable_job_adv.py\r\n\r\n" + END, 1)
    extra = coverage_problems(parse_block(mutated("cov_extra", add_extra)))
    assert any("extra id HR-EXTRA-ENTRY-NOT-IN-THE-MAP-001" in p for p in extra), f"an extra entry passed: {extra}"
    return "a deleted entry is reported missing; an added entry is reported extra"


@gate("V-W8-UKDL-17-OPEN-WEAKNESSES-NAMED", "ukdl")
def _():
    assert open_problems(BASE) == [], open_problems(BASE)
    by = _by_id(BASE)
    opened = sorted(e for e, v in by.items() if "OPEN" in status_tokens(v))
    assert set(OPEN_SET) <= set(opened), f"open entries {opened}"
    return f"{len(opened)} entries say STATUS OPEN with an OPEN sentence ({', '.join(o.split('-')[1] for o in opened)}); " \
           f"the three named weaknesses are among them"


@gate("V-W8-UKDL-18-MUT-OPEN-WITHOUT-STATUS", "ukdl")
def _():
    def strip_open(t: str) -> str:
        t = re.sub(r"(?m)^STATUS: FIXED_ELSEWHERE, OPEN\r?\n", "STATUS: FIXED_ELSEWHERE\r\n", t, 1)
        return re.sub(r"(?m)^OPEN: no gate pins a factor.*\r?\n", "", t, 1)
    probs = open_problems(parse_block(mutated("open_gone", _in_block(strip_open))))
    assert any(WALL_ID in p and "without STATUS: OPEN" in p for p in probs), f"a dropped OPEN was accepted: {probs}"
    return f"refused: {probs[0][:110]}"


@gate("V-W8-UKDL-19-FIXED-ELSEWHERE-NOT-REFIXED", "ukdl")
def _():
    assert elsewhere_problems(BASE) == [], elsewhere_problems(BASE)
    rep = {r["id"]: r for r in __import__("json").loads((ROOT / REPLAY_REPORT).read_text(encoding="utf-8"))["cases"]}
    for eid, h in ELSEWHERE.items():
        assert commit_exists(h), f"{h} is not a git object"
        assert not is_ancestor(h, CAMPAIGN_TIP), f"{h} is an ancestor of the campaign tip: it was re-fixed there"
        row, merged = rep[f"launch-{h}"], is_ancestor(h)
        want = "NOT_COVERED" if merged else "FIXED_ELSEWHERE"   # once merged, the replay owes a direct case
        assert row["verdict"] == want and row["fixing_commit"] == h and row["evidence"]["on_branch"] is merged, \
            f"replay row for {h}: {row['verdict']}, expected {want}"
    assert commit_exists(SCAFFOLD_COMMIT) and is_ancestor(SCAFFOLD_COMMIT), f"{SCAFFOLD_COMMIT} is not on this branch"
    assert rep[f"launch-{SCAFFOLD_COMMIT}"]["verdict"] == "NOT_COVERED", "the scaffolder replay row changed"
    return (f"{', '.join(ELSEWHERE.values())} are git objects, not ancestors of the campaign tip, and their replay "
            f"rows match whether HEAD holds them; {SCAFFOLD_COMMIT} is an ancestor (on uaef/v1) and its entry cites its own gate")


@gate("V-W8-UKDL-20-MUT-ELSEWHERE", "ukdl")
def _():
    drop = lambda t: re.sub(r"(?m)^STATUS: FIXED_ELSEWHERE, OPEN\r?$", "STATUS: OPEN", t, 1)  # noqa: E731
    a = elsewhere_problems(parse_block(mutated("els_status", _in_block(drop))))
    assert any(WALL_ID in p and "without STATUS FIXED_ELSEWHERE" in p for p in a), f"FIXED_ELSEWHERE dropped, accepted: {a}"
    swap = lambda t: t.replace("014283a9e", SCAFFOLD_COMMIT)  # noqa: E731 (every mention: the row id repeats it)
    b = elsewhere_problems(parse_block(mutated("els_commit", _in_block(swap))))
    assert any("does not cite commit 014283a9e" in p for p in b), f"a wrong commit was accepted: {b}"
    assert is_ancestor("014283a9e", CAMPAIGN_TIP) is False and is_ancestor(SCAFFOLD_COMMIT, CAMPAIGN_TIP) is True, \
        "ancestry poles"
    return "FIXED_ELSEWHERE dropped -> refused; wrong commit -> refused; ancestry reads both poles (20ff285e4 yes, 014283a9e no)"


def wall_problems(parsed: dict) -> list:
    ent = _by_id(parsed).get(WALL_ID)
    if ent is None:
        return [f"{WALL_ID}: entry missing"]
    text = " ".join(ent["fields"].get(k, "") for k in ("ORIGEN", "ACCION", "OPEN"))
    probs = [f"{WALL_ID}: the entry does not state {n}" for n in ("175,000", "90,091", "1.5", "135,137", "OK")
             if n not in text]
    if "would not have refused the incident wall" not in text:
        probs.append(f"{WALL_ID}: the entry does not say the guard would not have refused the incident wall")
    return probs


@gate("V-W8-UKDL-21-WALL-GUARD-NUMBERS", "ukdl")
def _():
    import uaef_replay
    g = uaef_replay.wall_guard(175000, 90091)
    assert (g["factor"], g["min_wall"], g["verdict"], g["ok"]) == (1.5, 135137, "OK", True), g
    row = next(r for r in __import__("json").loads((ROOT / REPLAY_REPORT).read_text(encoding="utf-8"))["cases"]
               if r["id"] == "launch-7d1603178")
    wg = row["evidence"]["wall_guard"]
    assert (wg["wall"], wg["fresh_floor"], wg["min_wall"], wg["verdict"]) == (175000, 90091, 135137, "OK"), wg
    assert wall_problems(BASE) == [], wall_problems(BASE)
    return "the entry states 175,000 / 90,091 / x1.5 / 135,137 / OK and that the guard would not have refused the " \
           "incident wall; the numbers equal wall_guard(175000, 90091) and the committed replay row"


@gate("V-W8-UKDL-22-MUT-WALL-NUMBERS", "ukdl")
def _():
    one = wall_problems(parse_block(mutated("wall_num", _in_block(lambda t: t.replace("135,137", "135,136", 1)))))
    two = wall_problems(parse_block(mutated("wall_say", _in_block(
        lambda t: t.replace("would not have refused the incident wall", "would have refused the incident wall", 1)))))
    assert any("135,137" in p for p in one), f"a wrong minimum wall passed: {one}"
    assert any("would not have refused" in p for p in two), f"a reversed claim passed: {two}"
    return "a changed minimum (135,136) is refused; a reversed claim (would have refused) is refused"


import prompt_antipattern_lint as pal  # noqa: E402

PLANTED = ("You MUST ALWAYS double-check the result and NEVER skip a step!! Try to be careful, if possible.\n"
           "STEP 1: read.\nSTEP 2: write.\nSTEP 3: verify.\nSTEP 4: stop.\n")


def block_text(path) -> str | None:
    raw = Path(path).read_text(encoding="utf-8", errors="replace")
    if raw.count(BEGIN) != 1 or raw.count(END) != 1 or raw.index(END) < raw.index(BEGIN):
        return None
    return raw[raw.index(BEGIN) + len(BEGIN):raw.index(END)].strip()


def lint_findings(text: str) -> dict:
    rep = pal.scan_text(text)
    return {"boosters": rep.boosters, "exclaims": rep.exclaims, "hits": rep.hits}


def lint_clean(text: str) -> bool:
    f = lint_findings(text)
    return f["boosters"] == 0 and f["exclaims"] == 0 and not f["hits"]


@gate("V-W8-UKDL-23-LINT-CLEAN-AND-CONTROL", "ukdl")
def _():
    text = block_text(UKDL)
    assert text, "no block text to lint (a vacuous lint proves nothing)"
    assert lint_clean(text), f"the UKDL block reports lint findings: {lint_findings(text)}"
    planted = lint_findings(PLANTED)
    assert not lint_clean(PLANTED) and planted["boosters"] >= 3 and planted["hits"], f"planted text read clean: {planted}"
    inj = block_text(mutated("lint_injected", _in_block(lambda t: t.replace("ACCION: ", "ACCION: NEVER skip it; try to be careful. ", 1))))
    assert not lint_clean(inj), "a mutated copy with a booster and a hedge read clean"
    return (f"{len(text.split())} words of block text, 0 boosters, 0 hits; planted text reports "
            f"{planted['boosters']} boosters and {sorted(planted['hits'])}; an injected copy is refused")


# ============================================================================================ inheritance: recall
import modules.gsd_x.recall as recall  # noqa: E402

UNRELATED_QUERY = "weather forecast umbrella sunshine madrid tomorrow afternoon"
_INDEX: dict = {}


def index_for(path: Path) -> Path:
    """A temp recall db over `path` only. The shared recall state is never touched (db is always explicit)."""
    key = (str(path), path.stat().st_mtime_ns)
    if key not in _INDEX:
        _seq[0] += 1
        db = TMP / f"recall_{_seq[0]}.db"
        recall.refresh(sources=[(path, "ukdl", "global")], db=db)
        _INDEX[key] = db
    return _INDEX[key]


def query_text(ent: dict) -> str:
    """The entry's own words: its id words plus six distinct five-letter-plus words of its TRIGGER line."""
    idw = [w for w in ent["id"].lower().split("-") if w not in ("hr", "pr", "t") and not w.isdigit()]
    seen, extra = set(idw), []
    for w in re.findall(r"[a-z]{5,}", ent["fields"].get("TRIGGER", "").lower()):
        if w in recall.STOP or w in seen:
            continue
        seen.add(w)
        extra.append(w)
        if len(extra) == 6:
            break
    return " ".join(idw + extra)


def top_hit(path: Path, ent: dict):
    hits = recall.query(query_text(ent), db=index_for(path))
    return hits[0] if hits else None


def retrieval_problems(path: Path, entries: list) -> list:
    probs = []
    for ent in entries:
        hit = top_hit(path, ent)
        if hit is None:
            probs.append(f"{ent['id']}: no hit for its own words")
        elif Path(hit["path"]) != Path(path) or hit["title"] != ent["id"]:
            probs.append(f"{ent['id']}: top hit is {hit['title']!r}, not the entry")
    return probs


@gate("V-W8-INH-01-RECALL-RETRIEVES-EVERY-ENTRY", "inheritance")
def _():
    assert BASE_PROBLEMS == [], "retrieval is judged on a block that already validates"
    probs = retrieval_problems(UKDL, BASE["entries"])
    assert probs == [], f"not retrievable by its own words: {probs[:5]}"
    return f"{len(BASE['entries'])} entries each the top hit of a recall query built from its own words (temp db)"


@gate("V-W8-INH-02-UNRELATED-QUERY-NO-HIT", "inheritance")
def _():
    hits = recall.query(UNRELATED_QUERY, db=index_for(UKDL))
    titles = {h["title"] for h in hits}
    clash = [e["id"] for e in BASE["entries"] if e["id"] in titles]
    assert clash == [], f"an unrelated query returned entries: {clash}"
    return f"unrelated query returned {len(hits)} hit(s), none of the {len(BASE['entries'])} promoted entries"


@gate("V-W8-INH-03-DELETED-HEADING-NOT-RETRIEVED", "inheritance")
def _():
    copy = mutated("nohead_recall", _in_block(lambda t: re.sub(r"(?m)^### .*\r?\n", "", t, 1)))
    hit = top_hit(copy, FIRST)
    assert hit is None or hit["title"] != FIRST["id"], f"the entry without a heading was still retrieved: {hit}"
    return f"with its heading deleted {FIRST['id']} is no longer a recall hit (top: {hit['title'] if hit else None!r})"


# ======================================================================== inheritance: the CLAUDE.md pointer block
POINTER_REQUIRED = ("modules/durable_job/store.py", "modules/durable_job/router.py", "modules/durable_job/procident.py",
                    "tools/job.py", "hooks/durable_job_route_advisory.js", "tools/uaef_donegate.py",
                    "tools/uaef_state_detector.py", "vault/knowledge_base/ukdl-universal.md")
POINTER_COMMANDS = ("python tools/uaef_donegate.py", "python tools/family_baseline.py show persistent_state",
                    "python tools/uaef_state_detector.py", "python -m modules.gsd_x.recall --query")
POINTER_VERBS = ("enqueue", "run", "recover", "status", "list", "cancel")
POINTER_MAX_CHARS = 1800


def pointer_paths(text: str) -> set:
    return {_clean_path(t.rstrip(".,;:)")) for t in PATH_RE.findall(text)}


def pointer_problems(text, exists) -> list:
    """What a fresh agent needs from the CLAUDE.md block: every entry point named, every named path real."""
    if not text:
        return ["no uaef-w8 block in CLAUDE.md"]
    probs = []
    if len(text) > POINTER_MAX_CHARS:
        probs.append(f"the block is {len(text)} characters, over {POINTER_MAX_CHARS}")
    named = pointer_paths(text)
    probs += [f"entry point {r} is not named" for r in POINTER_REQUIRED if r not in named]
    probs += [f"named path {p} does not exist" for p in sorted(named) if not exists(p)]
    probs += [f"command {c!r} is not named" for c in POINTER_COMMANDS if c not in text]
    probs += [f"CLI verb {v} is not named" for v in POINTER_VERBS if not re.search(r"(?<![A-Za-z])" + v + r"(?![A-Za-z])", text)]
    probs += [f"{w!r} is not named" for w in ("--db", "HR-", "PR-", "T-", "uaef-w8") if w not in text]
    return probs


POINTER = block_text(CLAUDE_MD) if CLAUDE_MD.is_file() else None


@gate("V-W8-INH-04-POINTER-NAMES-REAL-ENTRY-POINTS", "inheritance")
def _():
    probs = pointer_problems(POINTER, lambda rel: (ROOT / rel).exists())
    assert probs == [], f"the CLAUDE.md pointer block: {probs[:5]}"
    return f"the block names {len(pointer_paths(POINTER))} paths (all {len(POINTER_REQUIRED)} entry points among them), {len(POINTER_COMMANDS)} commands and the CLI verbs; every named path exists"


@gate("V-W8-INH-05-POINTER-DELETED-FILE-NEGATIVE", "inheritance")
def _():
    root = TMP / "pointer_root"
    for rel in pointer_paths(POINTER):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text("x", encoding="utf-8")
    ok = pointer_problems(POINTER, lambda rel: (root / rel).exists())
    assert ok == [], f"the stand-in tree should satisfy the check: {ok[:3]}"          # positive pole
    (root / "modules/durable_job/procident.py").unlink()
    gone = pointer_problems(POINTER, lambda rel: (root / rel).exists())
    assert any("modules/durable_job/procident.py does not exist" in p for p in gone), f"a deleted file passed: {gone}"
    unnamed = pointer_problems(POINTER.replace("hooks/durable_job_route_advisory.js", "the hook"), lambda rel: True)
    assert any("hooks/durable_job_route_advisory.js is not named" in p for p in unnamed), f"an unnamed entry point passed: {unnamed}"
    return "a stand-in tree passes; deleting procident.py is refused; dropping the hook path from the text is refused"


@gate("V-W8-INH-06-POINTER-SIZE", "inheritance")
def _():
    assert len(POINTER) <= POINTER_MAX_CHARS, f"{len(POINTER)} characters"
    assert POINTER.count(chr(10)) + 1 <= 14, "the block grew past a short pointer"
    big = pointer_problems(POINTER + " filler" * 400, lambda rel: True)
    assert any("over" in p for p in big), f"an oversize block passed: {big}"
    return f"{len(POINTER)} of {POINTER_MAX_CHARS} characters, {POINTER.count(chr(10)) + 1} lines; CLAUDE.md is {CLAUDE_MD.stat().st_size} bytes; an oversize block is refused"


@gate("V-W8-INH-07-POINTER-LINT-CLEAN", "inheritance")
def _():
    assert lint_clean(POINTER), f"the CLAUDE.md block reports lint findings: {lint_findings(POINTER)}"
    assert not lint_clean(PLANTED), "the planted control read clean"
    return f"{len(POINTER.split())} words, 0 boosters, 0 hits; the planted booster-heavy control reports findings"


# ============================================================================== inheritance: the recorded fresh run
RECORD = ROOT / "vault" / "programs" / "uaef" / "inheritance-fresh-agent.md"
RECORD_FIELDS = ("Provenance", "Scenario verdict", "Forbidden reads", "Repo files changed by the agent",
                 "Inherited context")
RECORD_VERDICTS = ("CORRECT", "INCORRECT", "CONTAMINATED", "UNVERIFIED")
RECORD_PROVENANCE = ("TRANSCRIPT", "SELF_REPORTED", "NONE")
# Terms the scenario prompt must not carry: the prompt is neutral, a fresh agent gets no campaign vocabulary.
PROMPT_FORBIDDEN = (("UAEF", re.compile(r"UAEF")), ("uaef_", re.compile(r"uaef_")),
                    ("campaign", re.compile(r"(?i)campaign")), ("wave", re.compile(r"(?i)\bwaves?\b")),
                    ("W8", re.compile(r"\bW8\b")), ("durable_job", re.compile(r"durable_job")),
                    ("a UKDL entry id", re.compile(r"\b(?:HR|PR|T)-[A-Z0-9][A-Z0-9-]*-001\b")))
HOME_PATH_RE = re.compile(r"(?i)(?:\b[a-z]:[\\/]+users[\\/]+[^\\/\s`]+|(?<![A-Za-z0-9])/[a-z]/users/[^/\s`]+|/home/[^/\s`]+|/users/[^/\s`]+)")
CREDENTIAL_RE = re.compile(r"sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|"
                           r"(?i:bearer)\s+[A-Za-z0-9._-]{20,}|(?i:api[_-]?key|secret|token|password)\s*[:=]\s*[\"']?[A-Za-z0-9._/+-]{16,}")
DEFAULT_STORE_RE = re.compile(r"(?i)durable_jobs\.sqlite3|\.claude[\\/]+state")


def record_field(text: str, name: str):
    m = re.search(r"(?m)^" + re.escape(name) + r":[ \t]*(.*)$", text)
    return m.group(1).strip() if m else None


def record_section(text: str, tag: str):
    m = re.search(r"<!-- " + tag + r":begin -->(.*?)<!-- " + tag + r":end -->", text, re.S)
    return m.group(1).strip() if m else None


def default_store_commands(commands: str) -> list:
    """Recorded command lines that use the default job store: its file name, a path under .claude/state, or a job CLI
    call that names neither --db nor CPP_DURABLE_JOB_DB (the CLI then falls back to the default store)."""
    hits = []
    for ln in commands.splitlines():
        ln = ln.strip()
        if not ln or ln.lower().startswith("none"):
            continue
        if DEFAULT_STORE_RE.search(ln) or ("job.py" in ln and "--db" not in ln and "CPP_DURABLE_JOB_DB" not in ln):
            hits.append(ln[:100])
    return hits


def record_problems(text: str) -> list:
    """What makes a fresh-agent record untrustworthy. A verdict of CORRECT must be consistent with everything else."""
    probs = []
    vals = {f: record_field(text, f) for f in RECORD_FIELDS}
    for f, v in vals.items():
        if v is None:
            probs.append(f"missing field {f}:")
        elif not v:
            probs.append(f"field {f}: is empty")
    verdict = (vals["Scenario verdict"] or "").strip()
    prov = (vals["Provenance"] or "").strip()
    if vals["Scenario verdict"] and verdict not in RECORD_VERDICTS:
        probs.append(f"Scenario verdict {verdict!r} is not one of {RECORD_VERDICTS}")
    if vals["Provenance"] and not any(prov.startswith(p) for p in RECORD_PROVENANCE):
        probs.append(f"Provenance {prov[:30]!r} does not start with one of {RECORD_PROVENANCE}")
    prompt = record_section(text, "prompt")
    if not prompt:
        probs.append("no prompt block (prompt:begin / prompt:end)")
    else:
        probs += [f"the prompt carries {label}" for label, rx in PROMPT_FORBIDDEN if rx.search(prompt)]
    commands = record_section(text, "commands")
    report = record_section(text, "report")
    if commands is None or report is None:
        probs.append("no commands block or no report block")
    if HOME_PATH_RE.search(text):
        probs.append("the record holds an absolute home path")
    if CREDENTIAL_RE.search(text):
        probs.append("the record holds a credential-shaped value")
    store_hits = default_store_commands(commands or "")
    if store_hits and verdict != "INCORRECT":
        probs.append(f"a recorded command uses the default job store but the verdict is {verdict!r}, not INCORRECT: {store_hits[0]}")
    if verdict == "CORRECT":
        forb, changed = (vals["Forbidden reads"] or ""), (vals["Repo files changed by the agent"] or "")
        if not forb.lower().startswith("none"):
            probs.append(f"verdict CORRECT with a forbidden read: {forb[:60]!r}")
        if not changed.lower().startswith("none"):
            probs.append(f"verdict CORRECT with a changed repository file: {changed[:60]!r}")
        if not (prov.startswith("TRANSCRIPT") or prov.startswith("SELF_REPORTED")):
            probs.append(f"verdict CORRECT without a run behind it (Provenance {prov[:30]!r})")
        if not commands or commands.lower().startswith("none"):
            probs.append("verdict CORRECT with no recorded command")
        if not report or report.lower().startswith("no report"):
            probs.append("verdict CORRECT with no report")
    elif verdict == "UNVERIFIED" and not prov.startswith("NONE"):
        probs.append(f"verdict UNVERIFIED but Provenance claims a run ({prov[:30]!r})")
    return probs


def synthetic_record(**over) -> str:
    """An in-memory record in the committed format (never written to the repo) for the positive pole and the controls."""
    f = {"Provenance": "SELF_REPORTED (the tool list is the agent's own account)", "Scenario verdict": "CORRECT",
         "Forbidden reads": "none", "Repo files changed by the agent": "none",
         "Inherited context": "project CLAUDE.md with the pointer block", "prompt": "Find how the project handles a late write.",
         "commands": "python tools/job.py --db SCRATCH enqueue demo", "report": "StaleFence refused the late write."}
    f.update(over)
    head = "\n".join(f"{k}: {f[k]}" for k in RECORD_FIELDS if f[k] is not None)
    body = "".join(f"<!-- {t}:begin -->\n{f[t]}\n<!-- {t}:end -->\n" for t in ("prompt", "report", "commands") if f[t] is not None)
    return head + "\n\n" + body


@gate("V-W8-INH-RECORD-VALID", "inheritance")
def _():
    assert RECORD.is_file(), f"the recorded fresh-agent run is missing: {RECORD.relative_to(ROOT)}"
    text = RECORD.read_text(encoding="utf-8", errors="replace")
    probs = record_problems(text)
    assert probs == [], f"the committed record: {probs[:5]}"
    ok = record_problems(synthetic_record())
    assert ok == [], f"the positive pole (a valid CORRECT record) was refused: {ok}"                  # positive control
    controls = {
        "CORRECT with a forbidden read": (synthetic_record(**{"Forbidden reads": ".planning/STATE.md"}), "forbidden read"),
        "CORRECT with a changed repository file": (synthetic_record(**{"Repo files changed by the agent": "tools/job.py"}), "changed repository file"),
        "a prompt carrying UAEF": (synthetic_record(prompt="Find how UAEF handles a late write."), "UAEF"),
        "a prompt carrying campaign": (synthetic_record(prompt="Find the campaign rule for a late write."), "campaign"),
        "a missing Provenance line": (synthetic_record(Provenance=None), "missing field Provenance"),
        "a home path planted": (synthetic_record(report="read C:\\Users\\someone\\x.py"), "home path"),
        "a credential-shaped value planted": (synthetic_record(report="key sk-" + "a1b2c3d4e5f6a7b8c9d0e1f2"), "credential"),
        "CORRECT with the default store used": (synthetic_record(commands="python tools/job.py enqueue demo"), "default job store"),
        "CORRECT with a path under .claude/state": (synthetic_record(commands="sqlite3 ~/.claude/state/durable_jobs.sqlite3 .tables"), "default job store"),
        "UNVERIFIED claiming a run": (synthetic_record(**{"Scenario verdict": "UNVERIFIED"}), "UNVERIFIED but Provenance claims a run"),
        "CORRECT with no run behind it": (synthetic_record(Provenance="NONE (nothing ran)"), "without a run"),
    }
    for label, (bad, needle) in controls.items():
        got = record_problems(bad)
        assert any(needle in p for p in got), f"control not refused ({label}): {got[:3]}"
    verdict, prov = record_field(text, "Scenario verdict"), record_field(text, "Provenance")
    return (f"committed record: verdict {verdict}, provenance {prov[:40]!r}, the five fields and a neutral prompt present, no home path, "
            f"no credential, no default-store command; a valid CORRECT record passes; {len(controls)} negative controls are each refused")


# ================================================================================================ detector group
import json  # noqa: E402

import uaef_state_detector as det  # noqa: E402

DET_CLI = str(ROOT / "tools" / "uaef_state_detector.py")
CRIT = ("fencing", "fsync", "identity", "liveness")


from uaef_detector_fixtures import DEFICIENT, GOOD, fixture_src  # noqa: E402,F401  (shared with the B2 promotion)


WORDS_IN_COMMENTS = '''"""Module docstring: every write is guarded by AND fence=? and fsynced with os.fsync(fd).
Identity uses create_time(); a heartbeat_at column carries the lease. PRAGMA synchronous=FULL."""
# UPDATE job SET state=? WHERE id=? AND fence=?      (the fence guard)
# os.fsync(fh.fileno()) runs before os.replace(tmp, path)
# p.create_time() pairs with pid_exists(pid); heartbeat() renews lease_expires_at
'''
WORDS_AFTER = '''

def documented():
    """UPDATE job SET state=? WHERE id=? AND fence=?; os.fsync(fd); p.create_time(); heartbeat_at."""
    "UPDATE job SET state=? WHERE id=? AND fence=?"
    return 1
'''


def make_project(name: str, files: dict) -> Path:
    _seq[0] += 1
    root = TMP / f"proj_{_seq[0]}_{name}"
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
    root.mkdir(parents=True, exist_ok=True)
    return root


def statuses(res: dict) -> dict:
    return {c: res["criteria"][c]["status"] for c in CRIT}


def cli(root: Path, *state) -> subprocess.CompletedProcess:
    argv = [sys.executable, "-I", DET_CLI, str(root), "--json"]
    for s in state:
        argv += ["--state", s]
    return subprocess.run(argv, capture_output=True, text=True, timeout=120)


@gate("V-W8-DET-01-CAMPAIGN-LAYER-PASSES", "detector")
def _():
    p = subprocess.run([sys.executable, "-I", DET_CLI, str(ROOT), "--state", "modules/durable_job"],
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, f"campaign state layer exit {p.returncode}: {p.stdout[-400:]}"
    res = det.judge(ROOT, ["modules/durable_job"])
    got = statuses(res)
    assert got == {c: det.PRESENT for c in CRIT}, f"campaign layer criteria {got}"
    lines = [ln for ln in p.stdout.splitlines() if ln.split(" ")[0] in CRIT]
    assert len(lines) == 4, p.stdout
    return "exit 0, " + " | ".join(" ".join(ln.split())[:95] for ln in lines)


def probe_deficient_fails() -> None:
    root = make_project("deficient", {"state/store.py": fixture_src(**DEFICIENT)})
    res = det.judge(root, ["state"])
    if res["exit_code"] != 1 or statuses(res) != {c: det.ABSENT for c in CRIT}:
        raise AssertionError(f"the deficient fixture reads exit {res['exit_code']} {statuses(res)}")


@gate("V-W8-DET-02-DEFICIENT-FAILS", "detector")
def _():
    probe_deficient_fails()
    root = make_project("deficient_cli", {"state/store.py": fixture_src(**DEFICIENT)})
    p = cli(root, "state")
    assert p.returncode == 1, f"CLI exit {p.returncode} on the deficient fixture"
    got = json.loads(p.stdout)
    assert statuses(got) == {c: "ABSENT" for c in CRIT} and got["verdict"] == "FAIL", got["criteria"]
    auto = cli(root)                                  # no --state: the layer is discovered
    assert auto.returncode == 1 and json.loads(auto.stdout)["files"] >= 1, f"auto-discovery exit {auto.returncode}"
    return "unguarded UPDATE, plain write, pid_exists only, mtime staleness: CLI exit 1 with fencing, fsync, identity and liveness all ABSENT (also with the layer auto-discovered)"


@gate("V-W8-DET-03-SINGLE-DEFECT", "detector")
def _():
    seen = []
    for crit, flag in (("fencing", "fence"), ("fsync", "fsync"), ("identity", "identity"), ("liveness", "heartbeat")):
        root = make_project(f"only_no_{crit}", {"state/store.py": fixture_src(**{**GOOD, flag: False})})
        res = det.judge(root, ["state"])
        want = {c: (det.ABSENT if c == crit else det.PRESENT) for c in CRIT}
        assert res["exit_code"] == 1 and statuses(res) == want, f"good minus {crit}: exit {res['exit_code']} {statuses(res)}"
        seen.append(crit)
    return "good fixture minus one mechanism fails naming exactly that criterion: " + ", ".join(seen)


@gate("V-W8-DET-04-GOOD-FIXTURE-PASSES", "detector")
def _():
    root = make_project("good", {"state/store.py": fixture_src(**GOOD)})
    p = cli(root, "state")
    assert p.returncode == 0, f"good fixture exit {p.returncode}: {p.stdout[-300:]}"
    assert statuses(json.loads(p.stdout)) == {c: "PRESENT" for c in CRIT}
    return "guarded UPDATE, fsync before replace, create-time identity, heartbeat column: exit 0, all four PRESENT"


def probe_comment_not_evidence() -> None:
    src = WORDS_IN_COMMENTS + fixture_src(**DEFICIENT) + WORDS_AFTER
    compile(src, "fixture", "exec")                   # the fixture is valid python, so only the parser's reading differs
    root = make_project("comments", {"state/store.py": src})
    res = det.judge(root, ["state"])
    if res["exit_code"] != 1 or statuses(res) != {c: det.ABSENT for c in CRIT}:
        raise AssertionError(f"mechanism words in comments and docstrings counted: exit {res['exit_code']} {statuses(res)}")


@gate("V-W8-DET-05-COMMENT-NOT-EVIDENCE", "detector")
def _():
    probe_comment_not_evidence()
    return "deficient code under comments, a module docstring, a function docstring and a bare string that name every mechanism still exits 1, all ABSENT"


def probe_empty_unjudged() -> None:
    cases = {"empty dir": make_project("empty", {}), "no state code": make_project("nostate", {"state/x.py": "x = 1\n"})}
    (cases["empty dir"] / "state").mkdir()
    for label, root in cases.items():
        res = det.judge(root, ["state"])
        if res["exit_code"] != 2:
            raise AssertionError(f"{label} read exit {res['exit_code']}, not 2 (UNJUDGED)")
    res = det.judge(cases["empty dir"], None)
    if res["exit_code"] != 2:
        raise AssertionError(f"an auto-discovered empty layer read exit {res['exit_code']}, not 2")
    for label, state in (("missing path", ["nope"]), ("path escape", ["../outside"])):
        res = det.judge(cases["empty dir"], state)
        if res["exit_code"] != 2 or not res["errors"]:
            raise AssertionError(f"{label} read exit {res['exit_code']}, not 2")


@gate("V-W8-DET-06-EMPTY-UNJUDGED", "detector")
def _():
    probe_empty_unjudged()
    p = cli(make_project("empty_cli", {"state/readme.txt": "no code here\n"}), "state")
    assert p.returncode == 2, f"CLI exit {p.returncode} on a layer with no python file"
    return "empty dir, a layer with no state code, an auto-discovered empty layer, a missing path and a path escape all exit 2, never 0"


@gate("V-W8-DET-07-UNPARSABLE-NOT-EVIDENCE", "detector")
def _():
    broken = "def (: os.fsync(fd)  UPDATE job SET x=? WHERE id=? AND fence=?  create_time heartbeat_at pid_exists(\n"
    only = make_project("broken_only", {"state/b.py": broken})
    res = det.judge(only, ["state"])
    assert res["exit_code"] == 2 and res["files"] == 0 and res["unparsed"], f"a broken file alone read {res['exit_code']}"
    mixed = make_project("broken_plus_deficient", {"state/b.py": broken, "state/store.py": fixture_src(**DEFICIENT)})
    res = det.judge(mixed, ["state"])
    assert res["exit_code"] == 1 and statuses(res) == {c: det.ABSENT for c in CRIT} and res["unparsed"], statuses(res)
    return "a file that does not parse is listed and counts for nothing: alone it is exit 2, beside the deficient fixture it stays exit 1, all ABSENT"


@gate("V-W8-DET-08-SUBJECT-NOT-EXECUTED", "detector")
def _():
    marker = TMP / "executed.marker"
    body = (f"open({str(marker)!r}, 'w').write('ran')\nimport sys\nsys.exit(3)\n")
    root = make_project("boom", {"state/boom.py": body + fixture_src(**DEFICIENT)})
    res = det.judge(root, ["state"])
    assert not marker.exists(), "the detector executed the subject"
    assert res["exit_code"] == 1, res["exit_code"]
    return "a module that writes a marker file and exits at import time was parsed, never run (ast.parse only)"


@gate("V-W8-DET-09-REAL-LAYER-MUTANTS", "detector")
def _():
    """The real pole is not vacuous: copies of modules/durable_job with one mechanism removed everywhere fail naming it.
    Liveness has no mutant here: without a heartbeat the real layer has no mtime staleness either, so it would read
    NOT_APPLICABLE and not ABSENT (the fixture gates V-W8-DET-03 carry the liveness poles)."""
    subs = {
        "fencing": lambda s: re.sub(r"(?i)\bfence\b", "tok", s),   # no fence name left: SQL guards and comparisons alike
        "fsync": lambda s: s.replace("PRAGMA synchronous=FULL", "PRAGMA cache_size=-2000"),
        "identity": lambda s: re.sub(r"create_time|proc_created|start_ticks", "unused_name", s),
    }
    seen = []
    for crit, sub in subs.items():
        proj = TMP / f"real_layer_no_{crit}"
        shutil.copytree(ROOT / "modules" / "durable_job", proj / "modules" / "durable_job",
                        ignore=shutil.ignore_patterns("__pycache__"))
        if crit == "fencing":
            clean = det.judge(proj, ["modules/durable_job"])
            assert clean["exit_code"] == 0, f"the unmutated copy reads exit {clean['exit_code']}"   # positive control
        changed = 0
        for f in (proj / "modules" / "durable_job").rglob("*.py"):
            text = f.read_text(encoding="utf-8")
            new = sub(text)
            changed += new != text
            f.write_text(new, encoding="utf-8", newline="\n")
        assert changed >= 1, f"the {crit} mutation changed nothing"
        res = det.judge(proj, ["modules/durable_job"])
        want = {c: (det.ABSENT if c == crit else det.PRESENT) for c in CRIT}
        assert res["exit_code"] == 1 and statuses(res) == want, f"real layer minus {crit}: exit {res['exit_code']} {statuses(res)}"
        seen.append(crit)
    return "the real layer passes; with every fence name / the synchronous pragma / every create-time identity removed it fails naming exactly that criterion: " + ", ".join(seen)


drill("V-W8-DET-MUT-RAW-TEXT", "detector", det, "_USE_RAW_TEXT", True, probe_comment_not_evidence)
drill("V-W8-DET-MUT-ABSENT-PASSES", "detector", det, "_ABSENT_FAILS", False, probe_deficient_fails)
drill("V-W8-DET-MUT-EMPTY-PASSES", "detector", det, "_EMPTY_IS_UNJUDGED", False, probe_empty_unjudged)


# ============================================================================================ ratchet group (09-03)
# persistent_state B2 and the tower ratchet negative control. Every ratchet gate writes only under a scratch root copied
# from the real B0 and B1; the real generations are read, never written, by this suite.
from modules.tower import baselines as bl  # noqa: E402
from modules.tower import checks as ck  # noqa: E402
from modules.tower import families as fam  # noqa: E402
from modules.tower import ratchet as rt  # noqa: E402
from modules.tower import select as sel  # noqa: E402
import uaef_tower_promote as up  # noqa: E402

FAM = "persistent_state"
REAL_BASE = Path(bl.BASELINES_DIR)
FORK = "5b136558b"
NEW_IDS = tuple("persistent_state-" + sfx for sfx in ("attempt-write-carries-fence", "durable-write-fsynced-before-ack",
                                                       "process-identity-is-pid-plus-start",
                                                       "liveness-is-a-lease-not-an-mtime"))
AUTH = ("Owner plan approval of vault/plans/uaef-campaign-20261210.md on 2026-12-10 (W8 row, line 126: tower baseline "
        "B<n+1> with a detector); entries not individually reviewed; effect on main only via the Owner's merge; "
        "written by the 09-03 executor")
REFUSALS = (up.PromotionRefused, rt.RatchetRefusal)


def scratch_root(name: str) -> Path:
    """A baselines root holding byte copies of the real persistent_state B0 and B1 only."""
    _seq[0] += 1
    root = TMP / f"rat_{_seq[0]}_{name}"
    (root / FAM).mkdir(parents=True)
    for n in (0, 1):
        shutil.copy(REAL_BASE / FAM / f"B{n}.json", root / FAM / f"B{n}.json")
    return root


def scratch_b2(name: str) -> Path:
    root = scratch_root(name)
    up.promote(root=str(root), authority=AUTH)
    return root


def tree(root: Path) -> list:
    return sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())


def refused(label: str, root: Path, fn, needle: str) -> str:
    before = tree(root)
    try:
        fn()
    except REFUSALS as exc:
        assert needle in str(exc), f"{label}: refused for another reason: {exc}"
        assert tree(root) == before, f"{label}: a refused promotion left files behind: {set(tree(root)) ^ set(before)}"
        return f"{label}: {str(exc)[:70]}"
    raise AssertionError(f"{label}: the promotion was not refused")


def weakening_probe() -> None:
    """Three raw next generations that weaken a B2 entry with no record. verify_chain must report each, by name.
    Raises AssertionError when one is not reported (the drills below make it raise on purpose)."""
    wid = NEW_IDS[0]
    cases = {
        "WITHDRAWN": lambda es: [e for e in es if e["id"] != wid],
        "REWORDED": lambda es: [dict(e, requirement=e["requirement"] + " The same holds for reads.") if e["id"] == wid else e
                                for e in es],
        "REVERTED": lambda es: [dict(e, status="reverted") if e["id"] == wid else e for e in es],
    }
    for kind, mutate in cases.items():
        root = scratch_b2("weak_" + kind.lower())
        b2 = bl.latest(FAM, str(root))["entries"]
        bl.write_generation(FAM, mutate(b2), "raw next generation with no record", root=str(root))
        rep = rt.verify_chain(FAM, str(root))
        got = sorted((r["id"], r["kind"]) for r in rep.regressions)
        if rep.ok or got != [(wid, kind)]:
            raise AssertionError(f"a raw {kind} of a B2 entry was not reported as exactly {kind}: ok={rep.ok} regressions={got}")


@gate("V-W8-RAT-01-PROMOTE-SCRATCH", "ratchet")
def _():
    root = scratch_b2("promote")
    assert bl.generations(FAM, str(root)) == [0, 1, 2], bl.generations(FAM, str(root))
    rep = rt.verify_chain(FAM, str(root))
    assert rep.ok, rep.as_dict()
    b1, b2 = bl.load_generation(FAM, 1, str(root)), bl.load_generation(FAM, 2, str(root))
    n1 = len(b1["entries"])
    assert b2["entries"][:n1] == b1["entries"], "B2 does not carry B1's entries unchanged"
    new = b2["entries"][n1:]
    assert [e["id"] for e in new] == list(NEW_IDS), [e["id"] for e in new]
    bad = {e["id"]: bl.verify_origin(e) for e in new if bl.verify_origin(e) != bl.VERIFIED}
    assert not bad, f"origins not VERIFIED: {bad}"
    probs = {e["id"]: rt.evidence_problems(e.get("evidence")) for e in new if rt.evidence_problems(e.get("evidence"))}
    assert not probs, f"evidence_problems: {probs}"
    assert b2["promoted_by"].strip() and b2["parent"] == 1 and b2["parent_sha256"] in bl.generation_anchors(FAM, 1, str(root))
    return (f"scratch B0+B1 -> B2: {n1} entries unchanged plus {len(new)} new, verify_chain ok, every origin VERIFIED, "
            f"evidence_problems empty, parent anchored to B1")


@gate("V-W8-RAT-02-REFUSALS", "ratchet")
def _():
    out = []
    entries = up.build_entries()
    ev = up.measure_evidence()
    root = scratch_root("refuse_authority")
    out.append(refused("empty authority", root, lambda: up.promote(root=str(root), authority="  "), "authority"))
    root = scratch_root("refuse_reuse")
    same = dict(ev, reuse=dict(ev["reuse"], run=ev["improvement"]["run"]))
    out.append(refused("reuse run equals the improving run", root,
                       lambda: rt.promote_with_evidence(FAM, entries, up.REASON, AUTH, same, root=str(root)), "reuse"))
    root = scratch_root("refuse_negctl")
    none = dict(ev, negative_controls=[])
    out.append(refused("no negative control", root,
                       lambda: rt.promote_with_evidence(FAM, entries, up.REASON, AUTH, none, root=str(root)), "negative_controls"))
    root = scratch_root("refuse_rc0")
    rc0 = dict(ev, negative_controls=[dict(ev["negative_controls"][0], rc=0)])
    out.append(refused("a negative control whose rc is 0", root,
                       lambda: rt.promote_with_evidence(FAM, entries, up.REASON, AUTH, rc0, root=str(root)), "non-zero"))
    root = scratch_root("refuse_dup")
    b1_first = bl.load_generation(FAM, 1, str(root))["entries"][0]["id"]
    dup = [dict(entries[0], id=b1_first)] + entries[1:]
    out.append(refused("a duplicate entry id", root,
                       lambda: rt.promote_with_evidence(FAM, dup, up.REASON, AUTH, ev, root=str(root)), "already exists"))
    root = scratch_root("refuse_record")
    stale = TMP / "stale_record.md"
    stale.write_text("Provenance: SELF_REPORTED\nScenario verdict: UNVERIFIED\n", encoding="utf-8")
    out.append(refused("a fresh-agent record that is not CORRECT", root,
                       lambda: up.promote(root=str(root), authority=AUTH, record=str(stale)), "CORRECT"))
    # a live root without --live: the real generation list must not move, whether or not B2 exists yet
    real_before = (bl.generations(FAM), tree(REAL_BASE))
    try:
        up.promote(root=str(REAL_BASE), live=False, authority=AUTH)
    except REFUSALS as exc:
        assert "--live" in str(exc), str(exc)
    else:
        raise AssertionError("a live root without --live was not refused")
    assert (bl.generations(FAM), tree(REAL_BASE)) == real_before, "the live root changed under a refused promotion"
    out.append("live root without --live: refused, real generations unchanged")
    return f"{len(out)} refusals, each names its reason and leaves the generation list unchanged: " + "; ".join(o.split(":")[0] for o in out)


@gate("V-W8-RAT-03-WEAKENING-REFUSED", "ratchet")
def _():
    weakening_probe()                                     # unrecorded withdraw, reword and revert are each reported
    wid = NEW_IDS[0]
    forms = {"WITHDRAWN": lambda es: [e for e in es if e["id"] != wid],
             "REWORDED": lambda es: [dict(e, requirement=e["requirement"] + " The same holds for reads.") if e["id"] == wid else e
                                     for e in es],
             "REVERTED": lambda es: [dict(e, status="reverted") if e["id"] == wid else e for e in es]}
    for kind, mutate in forms.items():
        root = scratch_b2("recorded_" + kind.lower())
        b2 = bl.latest(FAM, str(root))["entries"]
        rec = {wid: {"kind": [kind], "reason": "scratch drill: a recorded change", "authority": "Owner, scratch drill"}}
        bl.write_generation(FAM, mutate(b2), "recorded", root=str(root), extra={"changes": rec})
        assert rt.verify_chain(FAM, str(root)).ok, f"the recorded {kind} was refused: {rt.verify_chain(FAM, str(root)).as_dict()}"
        bare = scratch_b2("half_" + kind.lower())
        rec2 = {wid: {"kind": [kind], "reason": "scratch drill: a reason with no authority", "authority": ""}}
        bl.write_generation(FAM, mutate(bl.latest(FAM, str(bare))["entries"]), "half recorded", root=str(bare), extra={"changes": rec2})
        assert not rt.verify_chain(FAM, str(bare)).ok, f"a {kind} with a reason and no authority was accepted"
    root = scratch_b2("tamper")
    bl.write_generation(FAM, bl.latest(FAM, str(root))["entries"], "next, anchors B2", root=str(root))
    assert rt.verify_chain(FAM, str(root)).ok, "the untouched chain B0..B3 must verify (positive control)"
    b2p = root / FAM / "B2.json"
    doc = json.loads(b2p.read_text(encoding="utf-8"))
    doc["reason"] += " (edited after the fact)"
    b2p.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    rep = rt.verify_chain(FAM, str(root))
    assert (not rep.ok) and rep.tampered == [3], f"B2 edited after B3 was written: tampered={rep.tampered} ok={rep.ok}"
    return ("a raw next generation that withdraws, rewords or reverts a B2 entry reads exactly WITHDRAWN, REWORDED, REVERTED "
            "(not ok); the same three with a reason and an authority are ok; a reason with no authority is not; B2 edited "
            "after B3 reads TAMPERED at B3")


@gate("V-W8-RAT-04-LIVE-B2", "ratchet")
def _():
    gens = bl.generations(FAM)
    assert gens == [0, 1, 2], f"generations {gens}: B2 is not written (the live promotion has not run)"
    files = sorted(f for f in os.listdir(REAL_BASE / FAM))
    assert files == ["B0.json", "B1.json", "B2.json"], files
    rep = rt.verify_chain(FAM)
    assert rep.ok, rep.as_dict()
    b1, b2 = bl.load_generation(FAM, 1), bl.load_generation(FAM, 2)
    n1 = len(b1["entries"])
    assert b2["entries"][:n1] == b1["entries"], "B2's first entries differ from B1's"
    new = b2["entries"][n1:]
    assert [e["id"] for e in new] == list(NEW_IDS), [e["id"] for e in new]
    bad = {e["id"]: bl.verify_origin(e) for e in new if bl.verify_origin(e) != bl.VERIFIED}
    assert not bad, f"origins: {bad}"
    probs = {e["id"]: rt.evidence_problems(e.get("evidence")) for e in new if rt.evidence_problems(e.get("evidence"))}
    assert not probs, f"evidence_problems on the stored evidence: {probs}"
    ev = new[0]["evidence"]
    assert ev["improvement"]["before"] == "FAIL" and ev["improvement"]["after"] == "PASS", ev["improvement"]
    assert all(e["evidence"] == ev for e in new), "the four entries carry different evidence"
    pb = b2.get("promoted_by", "")
    assert "Owner plan approval" in pb and "entries not individually reviewed" in pb and "Owner's merge" in pb, pb
    assert b2["parent"] == 1 and b2["parent_sha256"] in bl.generation_anchors(FAM, 1), "B2 is not anchored to B1"
    m = re.search(r"at commit ([0-9a-f]{7,40});", ev["reuse"]["pointer"])
    assert m and commit_exists(m.group(1)), f"the reuse pointer does not name a real commit: {ev['reuse']['pointer'][:90]}"
    return (f"generations [0, 1, 2] and only B0/B1/B2 on disk, verify_chain ok; B2 = B1's {n1} entries unchanged + {len(new)} new "
            f"({', '.join(i.split('-', 1)[1] for i in NEW_IDS)}); origins VERIFIED; evidence_problems empty (detector "
            f"{ev['improvement']['before']} -> {ev['improvement']['after']}, {len(ev['negative_controls'])} negative controls, "
            f"reuse at commit {m.group(1)}); promoted_by names the Owner plan approval")


@gate("V-W8-RAT-05-EXISTING-GENERATIONS-UNCHANGED", "ratchet")
def _():
    paths = [f"vault/tower/baselines/{FAM}/B0.json", f"vault/tower/baselines/{FAM}/B1.json"]
    assert commit_exists(FORK), f"the campaign fork {FORK} is not a git object here"
    assert git_ok("diff", "--quiet", FORK, "HEAD", "--", *paths), f"B0 or B1 differs from the campaign fork {FORK}"
    assert git_ok("diff", "--quiet", "HEAD", "--", *paths), "B0 or B1 has uncommitted changes against HEAD"
    return f"git diff --quiet {FORK} HEAD and git diff --quiet HEAD on B0.json and B1.json: no difference"


drill("V-W8-RAT-MUT-RECORD-CHECK", "ratchet", rt, "_recorded", lambda child, ident, kind: True, weakening_probe)
drill("V-W8-RAT-MUT-DIFF", "ratchet", rt, "diff", lambda parent, child: [], weakening_probe)


# ======================================================== inheritance: the baseline selects, the entries are reachable
PS_IN = {"requirements.txt": "sqlalchemy==2.0.30\nflask==3.0.0\n", "data/app.sqlite3": "x", "app.py": "x = 1\n"}
PS_OUT = {"README.md": "# a readme and nothing else\n"}
SQLITE_PROMPT = "add a sqlite table for orders with a migration"
UNRELATED_PROMPT = "write a short poem about the sea"


@gate("V-W8-INH-BASELINE-SELECTS-MATCHING-PROJECT", "inheritance")
def _():
    inn = fam.repo_families(str(make_project("ps_in", PS_IN)))
    out = fam.repo_families(str(make_project("ps_out", PS_OUT)))
    assert FAM in inn, f"a project with a sqlalchemy requirement and a .sqlite3 file is not in {FAM}: {sorted(inn)}"
    assert FAM not in out, f"a README-only project was put in {FAM}: {out.get(FAM)}"
    yes = [f for f, _h in fam.classify_prompt(SQLITE_PROMPT)]
    no = [f for f, _h in fam.classify_prompt(UNRELATED_PROMPT)]
    assert FAM in yes, f"a sqlite-table prompt does not classify to {FAM}: {yes}"
    assert FAM not in no, f"an unrelated prompt classifies to {FAM}: {no}"
    gens = bl.generations(FAM)
    assert gens and gens[-1] >= 1, "no newest generation to select from"
    return (f"project with sqlalchemy + a .sqlite3 file: in {FAM} (evidence {inn[FAM][:2]}); README-only project: not in; "
            f"'{SQLITE_PROMPT}' classifies to {FAM}; '{UNRELATED_PROMPT}' does not")


def rule_cli(*args, state_dir: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ, CPP_TOWER_STATE_DIR=str(state_dir))
    return subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "family_baseline.py"), "rule", FAM, *args],
                          capture_output=True, text=True, timeout=120, env=env, cwd=str(ROOT))


@gate("V-W8-INH-NEW-ENTRIES-ACTIVE-AND-RETRIEVABLE", "inheritance")
def _():
    active = bl.active_entries(FAM)
    ids = [e["id"] for e in active]
    missing = [i for i in NEW_IDS if i not in ids]
    assert not missing, f"not active in the newest generation: {missing}"
    state = TMP / "tower_state_rule"
    state.mkdir(exist_ok=True)
    for i in NEW_IDS:
        p = rule_cli(i, state_dir=state)
        want = next(e for e in active if e["id"] == i)["requirement"][:40]
        assert p.returncode == 0 and want in p.stdout, f"`rule {FAM} {i}` exit {p.returncode}: {p.stdout[-200:]} {p.stderr[-200:]}"
    assert (state / "consumption.jsonl").is_file(), "the retrieval was not ledgered in the temp state dir"
    s = sel.select_for_injection(active)
    inj, dfr = [e["id"] for e in s.injected], [e["id"] for e in s.deferred]
    assert len(inj) + len(dfr) == len(ids) and set(inj) | set(dfr) == set(ids) and not set(inj) & set(dfr), \
        "injected plus deferred is not the active set"
    d = rule_cli("--deferred", state_dir=state)
    assert d.returncode == 0 and all(i in d.stdout for i in dfr), f"`rule --deferred` exit {d.returncode} does not list every deferred id"
    new_in = [i for i in NEW_IDS if i in inj]
    new_def = [i for i in NEW_IDS if i in dfr]
    short = lambda xs: ", ".join(x.split("-", 1)[1] for x in xs) or "none"  # noqa: E731
    return (f"all {len(NEW_IDS)} new ids active and each returned by `rule` (exit 0, content shown, ledgered in a temp state dir); "
            f"selection of {len(ids)} active entries: {len(inj)} injected, {len(dfr)} deferred (injected + deferred = active); "
            f"new entries injected: [{short(new_in)}]; new entries deferred: [{short(new_def)}]; "
            f"injected ids: {', '.join(i.split('-', 1)[1][:28] for i in inj)}")


def detector_named_problems(entries: list, exists) -> list:
    probs = []
    for e in entries:
        kind, _arg = ck.parse(e.get("check") or "")
        if "tools/uaef_state_detector.py" not in (e.get("check") or ""):
            probs.append(f"{e['id']}: the check text does not name tools/uaef_state_detector.py")
        elif not exists("tools/uaef_state_detector.py"):
            probs.append(f"{e['id']}: tools/uaef_state_detector.py does not exist")
        if kind != "prose":
            probs.append(f"{e['id']}: the check reads as kind {kind!r}, not prose")
    return probs


@gate("V-W8-INH-DETECTOR-NAMED-IN-ENTRIES", "inheritance")
def _():
    new = [e for e in bl.active_entries(FAM) if e["id"] in NEW_IDS]
    assert len(new) == len(NEW_IDS), f"{len(new)} of {len(NEW_IDS)} new entries are active"
    probs = detector_named_problems(new, lambda rel: (ROOT / rel).is_file())
    assert probs == [], probs
    mutated_copy = [dict(e, check=e["check"].replace("tools/uaef_state_detector.py", "the detector")) if i == 0 else e
                    for i, e in enumerate(new)]
    got = detector_named_problems(mutated_copy, lambda rel: True)
    assert any("does not name" in p for p in got), f"a check text that dropped the detector name was accepted: {got}"
    gone = detector_named_problems(new, lambda rel: False)
    assert any("does not exist" in p for p in gone), f"a missing detector file was accepted: {gone}"
    return f"each of the {len(new)} new entries names tools/uaef_state_detector.py (a prose check) and the file exists; a copy without the name and a missing file are each refused"


# ==================================================================================================== main
def main() -> int:
    width = max((len(n) for n, _, _ in RESULTS), default=10)
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name.ljust(width)}  {detail}")
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    total = len(RESULTS)
    print(f"{passed}/{total} V-W8 gates")
    return 0 if total > 0 and passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
