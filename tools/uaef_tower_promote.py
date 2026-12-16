#!/usr/bin/env python3
"""uaef_tower_promote: promote the four state-layer entries into persistent_state B<n+1> (UAEF W8, phase 9, plan 09-03).

    python tools/uaef_tower_promote.py --authority "<text>"                      (the real root: also needs --live)
    python tools/uaef_tower_promote.py --root <dir> --authority "<text>"       (a scratch root)

What it does, in this order, and refuses (exit 2, nothing written) at the first thing that does not hold:
  1. an authority is given (the ratchet also refuses an empty one);
  2. a root that resolves to the real vault/tower/baselines needs --live;
  3. the recorded fresh-agent run (vault/programs/uaef/inheritance-fresh-agent.md) reads `Scenario verdict: CORRECT`
     and its file is committed and unchanged (the short hash of the commit that holds it becomes the reuse pointer);
  4. each new entry's origin quote is VERIFIED by baselines.verify_origin against the UKDL heading it cites;
  5. the evidence object is MEASURED here, never typed: the detector (tools/uaef_state_detector.py) runs as a subprocess
     on a deficient fixture (verdict FAIL), on the good fixture and on modules/durable_job (verdict PASS), and on four
     single-defect fixtures (each must exit non-zero and name its own criterion ABSENT);
  6. ratchet.promote_with_evidence writes B<n+1> as a NEW file (it refuses an existing one, a duplicate id, an empty
     authority, and evidence that fails evidence_problems).

The detector proves the PRESENCE of each mechanism in a state layer; the entries say so in their check text and do not
claim coverage of every write site.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "tools")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from modules.tower import baselines as bl  # noqa: E402
from modules.tower import ratchet as rt  # noqa: E402
from uaef_detector_fixtures import DEFICIENT, GOOD, SINGLE_DEFECTS, fixture_src  # noqa: E402

FAMILY = "persistent_state"
UKDL_REL = "vault/knowledge_base/ukdl-universal.md"
RECORD_REL = "vault/programs/uaef/inheritance-fresh-agent.md"
DETECTOR_REL = "tools/uaef_state_detector.py"
REAL_LAYER = "modules/durable_job"
REASON = ("four constitutive state-layer entries the UAEF state detector covers (attempt-write fence, fsync before ack, "
          "process identity, lease not mtime), each citing its UKDL heading")


class PromotionRefused(ValueError):
    """A promotion that cannot be justified; nothing was written."""


def _check_text(criterion_line: str) -> str:
    return ("run python tools/uaef_state_detector.py <repo> --state <state-layer path> and read the %s line as PRESENT; "
            "the detector proves the mechanism is present in the layer, not that every write site uses it"
            % criterion_line)


# (suffix of the entry id, class, UKDL heading id, requirement, why, detector criterion line)
SPEC = (
    ("attempt-write-carries-fence", "D", "HR-ATTEMPT-WRITE-CARRIES-ITS-FENCE-001",
     "Every write that renews or finishes a job attempt carries the fence its claim was granted, in the same statement, "
     "and is refused when the row's fence has moved.",
     "A worker whose lease had expired completed a job after a second worker held it, and an unfenced update recorded the "
     "stale completion as the final state with no error.",
     "fencing"),
    ("durable-write-fsynced-before-ack", "C", "HR-DURABLE-WRITE-IS-FSYNCED-BEFORE-ACK-001",
     "A file that publishes durable state is flushed and fsynced before the rename that publishes it, and SQLite state "
     "runs with synchronous FULL.",
     "A hand-off record was written and renamed with no fsync, so a crash could leave a published name over empty or "
     "partial content.",
     "fsync"),
    ("process-identity-is-pid-plus-start", "D", "HR-PROCESS-IDENTITY-IS-PID-PLUS-START-001",
     "A process counts as alive, or as the one that was launched, only while its pid, create time and command-line hash "
     "still match what was recorded at launch; nothing else is killed.",
     "A live pid with a different start time is a recycled pid, and a decision made from the pid alone would have "
     "treated a stranger as the worker.",
     "identity"),
    ("liveness-is-a-lease-not-an-mtime", "C", "T-MTIME-ONLY-STAT-MISSES-A-WAL-WRITE-001",
     "A store's liveness is decided from a heartbeat or lease the owner renews, not from a file modification time, which "
     "does not move on a write that landed in the write-ahead log.",
     "A check that compared only the main file's size and modification time stayed green while an advice-row write "
     "landed in the -wal file.",
     "liveness"),
)


def build_entries(repo: Path = ROOT) -> list:
    """The four entries. Each origin quotes the UKDL heading and its line is found in the file, never typed."""
    ukdl = repo / UKDL_REL
    out = []
    for suffix, klass, heading_id, requirement, why, crit in SPEC:
        quote = "### " + heading_id
        line = bl.locate_quote(str(ukdl), quote)
        if not line:
            raise PromotionRefused("UKDL heading %r is not in %s" % (heading_id, UKDL_REL))
        out.append({"id": "%s-%s" % (FAMILY, suffix), "requirement": requirement, "why": why,
                    "origin": {"file": UKDL_REL, "line": line, "quote": quote},
                    "class": klass, "check": _check_text(crit)})
    return out


def verify_origins(entries: list) -> None:
    bad = {e["id"]: bl.verify_origin(e) for e in entries if bl.verify_origin(e) != bl.VERIFIED}
    if bad:
        raise PromotionRefused("origin not VERIFIED: %s" % bad)


def _git(repo: Path, *args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(repo), capture_output=True, text=True, timeout=60)


def read_reuse(repo: Path = ROOT, record: str = RECORD_REL) -> dict:
    """The reuse evidence: the recorded fresh-agent run. Refused unless its verdict is CORRECT and it is committed."""
    path = Path(record) if os.path.isabs(record) else repo / record
    if not path.is_file():
        raise PromotionRefused("the fresh-agent record is missing: %s" % record)
    text = path.read_text(encoding="utf-8", errors="replace")
    verdict = re.search(r"(?m)^Scenario verdict:[ \t]*(\S+)", text)
    prov = re.search(r"(?m)^Provenance:[ \t]*(\S+)", text)
    if not verdict or verdict.group(1) != "CORRECT":
        raise PromotionRefused("the fresh-agent record does not read 'Scenario verdict: CORRECT' (reads %r): no reuse evidence"
                               % (verdict.group(1) if verdict else None))
    rel = os.path.relpath(path, repo) if path.is_relative_to(repo) else None
    if rel is None:
        raise PromotionRefused("the fresh-agent record is outside the repository, so no commit can hold it")
    dirty = _git(repo, "status", "--porcelain", "--", rel)
    if dirty.returncode != 0 or dirty.stdout.strip():
        raise PromotionRefused("the fresh-agent record has uncommitted changes (or git failed): commit it first")
    h = _git(repo, "log", "-1", "--format=%h", "--", rel)
    if h.returncode != 0 or not h.stdout.strip():
        raise PromotionRefused("the fresh-agent record is not committed: its commit hash is the reuse pointer")
    label = prov.group(1) if prov else "UNLABELLED"
    return {"run": "fresh general-purpose subagent given a neutral late-write scenario and only the repository "
                   "(n=1, Provenance %s)" % label,
            "pointer": "%s (verdict CORRECT) at commit %s; the run predates this baseline generation, it saw the UKDL "
                       "block, the CLAUDE.md pointer and persistent_state B1" % (rel.replace(os.sep, "/"), h.stdout.strip())}


def _detector(repo: Path, layer_root: Path, state: str) -> tuple:
    p = subprocess.run([sys.executable, "-I", str(repo / DETECTOR_REL), str(layer_root), "--state", state, "--json"],
                       capture_output=True, text=True, timeout=180)
    try:
        res = json.loads(p.stdout)
    except ValueError:
        raise PromotionRefused("the detector printed no JSON for %s (exit %d): %s" % (state, p.returncode, p.stderr[-200:]))
    return p.returncode, res


def _write_fixture(base: Path, name: str, **flags) -> Path:
    root = base / name
    (root / "state").mkdir(parents=True, exist_ok=True)
    (root / "state" / "store.py").write_text(fixture_src(**flags), encoding="utf-8", newline="\n")
    return root


_MEASURED: dict = {}


def measure_evidence(repo: Path = ROOT, record: str = RECORD_REL) -> dict:
    """The evidence object, built from detector runs made now. Memoised per (repo, record) within one process."""
    key = (str(repo), record)
    if key in _MEASURED:
        return json.loads(json.dumps(_MEASURED[key]))
    reuse = read_reuse(repo, record)
    with tempfile.TemporaryDirectory(prefix="w8_promote_") as tmp:
        base = Path(tmp)
        rc_def, res_def = _detector(repo, _write_fixture(base, "deficient", **DEFICIENT), "state")
        rc_good, res_good = _detector(repo, _write_fixture(base, "good", **GOOD), "state")
        rc_real, res_real = _detector(repo, repo, REAL_LAYER)
        singles = []
        for crit, flag in SINGLE_DEFECTS:
            rc, res = _detector(repo, _write_fixture(base, "no_" + crit, **{**GOOD, flag: False}), "state")
            if res["criteria"][crit]["status"] != "ABSENT":
                raise PromotionRefused("the fixture without %s did not read %s ABSENT" % (crit, crit))
            singles.append((crit, rc))
    if res_def["verdict"] != "FAIL" or rc_def == 0:
        raise PromotionRefused("the deficient fixture did not read FAIL (verdict %r, exit %d)" % (res_def["verdict"], rc_def))
    if res_real["verdict"] != "PASS" or rc_real != 0:
        raise PromotionRefused("%s did not read PASS (verdict %r, exit %d)" % (REAL_LAYER, res_real["verdict"], rc_real))
    if rc_good != 0:
        raise PromotionRefused("the good fixture did not pass (exit %d)" % rc_good)
    ev = {"improvement": {"run": "tools/uaef_state_detector.py over a deficient fixture state layer, then over %s of this "
                                 "repository, both run at promotion time" % REAL_LAYER,
                          "measure": "detector verdict over the state layer (fencing, fsync, identity, liveness)",
                          "before": res_def["verdict"], "after": res_real["verdict"]},
          "negative_controls": ([{"name": "deficient fixture (no fence, no fsync, no identity, mtime liveness)", "rc": rc_def}]
                                + [{"name": "good fixture minus %s" % crit, "rc": rc} for crit, rc in singles]),
          "positive_control": {"name": "good fixture and %s judged by the same detector" % REAL_LAYER,
                               "rc": max(rc_good, rc_real)},
          "reuse": reuse}
    _MEASURED[key] = ev
    return json.loads(json.dumps(ev))


def is_live(root) -> bool:
    return os.path.realpath(root or bl.BASELINES_DIR) == os.path.realpath(bl.BASELINES_DIR)


def promote(root=None, live: bool = False, authority: str = "", repo: Path = ROOT, record: str = RECORD_REL) -> str:
    """Write persistent_state B<n+1>. Raises PromotionRefused / ratchet.RatchetRefusal; nothing is written then."""
    if not str(authority or "").strip():
        raise PromotionRefused("an authority is required")
    if is_live(root) and not live:
        raise PromotionRefused("the root is the real vault/tower/baselines: pass --live to write a live generation")
    entries = build_entries(repo)
    verify_origins(entries)
    evidence = measure_evidence(repo, record)
    return rt.promote_with_evidence(FAMILY, entries, REASON, authority, evidence, root=root)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="uaef_tower_promote", description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=None, help="baselines root (default: the real vault/tower/baselines)")
    ap.add_argument("--live", action="store_true", help="required when the root is the real baselines directory")
    ap.add_argument("--authority", default="", help="who authorised this promotion (required, non-empty)")
    ap.add_argument("--record", default=RECORD_REL, help="the fresh-agent record (repo-relative)")
    args = ap.parse_args(argv)
    try:
        path = promote(args.root, args.live, args.authority, ROOT, args.record)
    except (PromotionRefused, rt.RatchetRefusal) as exc:
        print("REFUSED: %s" % exc, file=sys.stderr)
        return 2
    print("wrote %s" % path.replace("\\", "/"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
