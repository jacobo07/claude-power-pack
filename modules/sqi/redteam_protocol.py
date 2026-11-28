#!/usr/bin/env python3
"""redteam_protocol.py -- H1: Dataset Red-Team Protocol (D2A+ Replacement Systems
Discovery, macrofamily H).

SQI's own constitution admits the gap this closes, by name: "does not test and
cannot test" adversarial properties of a claim (`sqi_00_constitution_v1.txt:62`).
Every existing SQI adversarial mechanism -- `weakening_detectors.py`,
`baseline_guardian.py` -- targets CODE test suites (assertion counts, mock
deltas, content hashes). Nothing targets a sealed KB dataset's prose FINAL LAW:
the claim that a mechanism exists and enforces something. See
`vault/plans/d2a-replacement-2026-07-17.md` macrofamily H for the reality scan.

Refuting a prose claim is not mechanically decidable the way a test-count diff
is -- it requires actual judgment (an adversarial agent hunting for the case
where the claimed gate is silent, absent, or circumventable). This module is
therefore a PROTOCOL, not an algorithm:

  1. `extract_claims()`     -- mechanically pulls every FINAL LAW from a sealed
                               dataset (reuses test_sqi.py's own PART_LAW regex).
  2. (external)              -- a red-team agent is dispatched per claim, tasked
                               with finding a real counter-example. THIS STEP IS
                               NOT CODE. It rides the same Agent-dispatch pattern
                               already used elsewhere in this estate.
  3. `validate_artifact()`  -- mechanically checks the agent's returned verdict
                               satisfies SQI's own Article Five artifact shape
                               (invariant, transferable_pattern, routing_decision,
                               evidence_citation) before it is trusted. A REFUTED
                               verdict with no counter-example citing a real
                               file:line is malformed, not evidence.
  4. `record_verdict()`      -- appends the validated artifact to an append-only
                               ledger (mirrors FD-07's deposits_*.jsonl shape).

Fail-open ABSOLUTE: any error -> a benign UNKNOWN/invalid verdict, never an
exception. This module writes NOTHING to vault/knowledge_base -- it only reads
sealed datasets and writes to vault/audits/.
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path

_PP_ROOT = Path(__file__).resolve().parents[2]
if str(_PP_ROOT) not in sys.path:
    sys.path.insert(0, str(_PP_ROOT))

# Verdict vocabulary (single source of truth), naming convention matches
# baseline_guardian.py's PASS/REGRESSED/CREATED/ENV_MISMATCH/UNKNOWN.
REFUTED = "REDTEAM_REFUTED"           # a real counter-example was found
SURVIVED = "REDTEAM_SURVIVED"          # the claim held against the attempt
INCONCLUSIVE = "REDTEAM_INCONCLUSIVE"  # neither refuted nor demonstrated to hold
MALFORMED = "REDTEAM_MALFORMED"        # the submitted artifact fails structural validation

_VALID_VERDICTS = {REFUTED, SURVIVED, INCONCLUSIVE}

PART_HEAD = re.compile(r"(?m)^PART ([IVXL]+) —")

# Two conventions observed across sealed corpora, both matched by one pattern:
#   SQI style:  a standalone "PART I FINAL LAW" header line; the claim is the
#               following paragraph, up to the next Part header.
#   DAIF style: "PART I FINAL LAW. <claim text, one dense-prose line>" -- the
#               claim is captured inline, group(2) non-empty.
# A parser tuned to only one corpus's convention is exactly the kind of
# untested generalization this protocol exists to catch in OTHER datasets'
# claims -- it must not be true of its own code.
PART_LAW = re.compile(r"(?m)^PART ([IVXL]+) FINAL LAW\.?[ \t]*(.*)$")

# A counter-example citation must look like a real pointer, not prose: a
# non-whitespace path, a colon, and a line number. Mirrors the file:line
# convention this whole estate cites evidence with.
_CITATION_RX = re.compile(r"\S+:\d+")

_STATE_DIR = _PP_ROOT / "vault" / "audits"
_LEDGER_NAME = "sqi_redteam_ledger.jsonl"


@dataclass
class Claim:
    dataset: str
    part: str
    text: str


@dataclass
class RedTeamArtifact:
    dataset: str
    part: str
    claim: str
    verdict: str
    counter_example: str = ""
    invariant: str = ""
    transferable_pattern: str = ""
    routing_decision: str = ""
    evidence_citation: str = ""
    submitted_by: str = ""
    note: str = ""


@dataclass
class ValidationResult:
    ok: bool
    missing_fields: list[str] = field(default_factory=list)
    reason: str = ""


def _ledger_path(ledger_path=None) -> Path:
    import os
    env = os.environ.get("SQI_REDTEAM_LEDGER_PATH")
    if ledger_path:
        return Path(ledger_path)
    if env:
        return Path(env)
    return _STATE_DIR / _LEDGER_NAME


def extract_claims(dataset_path: Path) -> list[Claim]:
    """Pull every FINAL LAW claim from a sealed dataset, handling both
    conventions observed on disk: SQI's standalone header (claim = the
    following paragraph, up to the next Part) and DAIF's inline form
    (`PART I FINAL LAW. <claim text>` on one line). Fail-open -> empty list,
    never an exception."""
    try:
        text = Path(dataset_path).read_text(encoding="utf-8-sig", errors="replace")
        dataset = Path(dataset_path).stem
        law_marks = list(PART_LAW.finditer(text))
        head_marks = list(PART_HEAD.finditer(text))
        claims: list[Claim] = []
        for m in law_marks:
            part = m.group(1)
            inline = m.group(2).strip()
            if inline:
                # DAIF-style: the claim is captured on the same line as the header.
                body = inline
            else:
                # SQI-style: a bare header; the claim is the following paragraph,
                # up to the next Part header.
                start = m.end()
                later_heads = [h.start() for h in head_marks if h.start() > start]
                end = min(later_heads) if later_heads else len(text)
                body = text[start:end].strip()
            if body:
                claims.append(Claim(dataset=dataset, part=part, text=body))
        return claims
    except (OSError, UnicodeDecodeError):
        return []


def validate_artifact(artifact: RedTeamArtifact) -> ValidationResult:
    """Mechanical structural check -- SQI's own Article Five shape, reused not
    reinvented. This does NOT judge whether the claim is TRUE or FALSE; only
    whether the submitted verdict is well-formed enough to be trusted. A
    REFUTED verdict with no citation is not evidence -- it is an assertion,
    exactly the failure mode this protocol exists to prevent."""
    try:
        missing: list[str] = []
        if artifact.verdict not in _VALID_VERDICTS:
            return ValidationResult(
                ok=False, missing_fields=["verdict"],
                reason=f"verdict must be one of {sorted(_VALID_VERDICTS)}, got {artifact.verdict!r}",
            )
        if not artifact.dataset.strip():
            missing.append("dataset")
        if not artifact.part.strip():
            missing.append("part")
        if not artifact.claim.strip():
            missing.append("claim")
        if artifact.verdict == REFUTED:
            if not artifact.counter_example.strip():
                missing.append("counter_example")
            if not _CITATION_RX.search(artifact.evidence_citation):
                missing.append("evidence_citation (must cite path:line)")
            if not artifact.invariant.strip():
                missing.append("invariant")
            if not artifact.transferable_pattern.strip():
                missing.append("transferable_pattern")
            if not artifact.routing_decision.strip():
                missing.append("routing_decision")
        else:
            # SURVIVED / INCONCLUSIVE still owe a reason -- a bare verdict with
            # no note is unfalsifiable in the other direction.
            if not artifact.note.strip():
                missing.append("note (required when not REFUTED)")
        if missing:
            return ValidationResult(
                ok=False, missing_fields=missing,
                reason=f"artifact missing required field(s) for verdict={artifact.verdict}: {missing}",
            )
        return ValidationResult(ok=True, missing_fields=[], reason="structurally valid")
    except Exception as e:  # noqa: BLE001 -- fail-open
        return ValidationResult(ok=False, missing_fields=[], reason=f"validation error (fail-open): {e}")


def record_verdict(artifact: RedTeamArtifact, *, ledger_path=None,
                    now: datetime | None = None) -> bool:
    """Validate, then append to the append-only JSONL ledger. Refuses to record
    a MALFORMED artifact -- a ledger that stores invalid entries is worse than
    an empty one, because it looks authoritative. Fail-open -> False, never
    raises."""
    try:
        v = validate_artifact(artifact)
        if not v.ok:
            return False
        path = _ledger_path(ledger_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        row = asdict(artifact)
        row["recorded"] = (now or datetime.now(timezone.utc)).isoformat()
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        return True
    except OSError:
        return False


def load_ledger(ledger_path=None) -> list[dict]:
    """Read back every recorded artifact. Fail-open -> empty list."""
    try:
        path = _ledger_path(ledger_path)
        if not path.is_file():
            return []
        rows = []
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue  # a corrupt line is skipped, never fatal
        return rows
    except OSError:
        return []


def summarize(rows: list[dict]) -> dict:
    """Counts by verdict and by dataset. Fail-open -> a zeroed summary."""
    try:
        by_verdict: dict[str, int] = {}
        by_dataset: dict[str, dict[str, int]] = {}
        for r in rows:
            v = r.get("verdict", "UNKNOWN")
            d = r.get("dataset", "unknown")
            by_verdict[v] = by_verdict.get(v, 0) + 1
            by_dataset.setdefault(d, {})[v] = by_dataset.setdefault(d, {}).get(v, 0) + 1
        return {"total": len(rows), "by_verdict": by_verdict, "by_dataset": by_dataset}
    except Exception:  # noqa: BLE001 -- fail-open
        return {"total": 0, "by_verdict": {}, "by_dataset": {}}


def redteam_prompt(claim: Claim) -> str:
    """The protocol's step 2 as a dispatchable prompt (NOT executed by this
    module -- handed to an Agent call). Kept here so the prompt shape is
    version-controlled alongside the artifact schema it must satisfy."""
    return (
        f"You are red-teaming a sealed knowledge-base claim. Do NOT assume it is true.\n\n"
        f"Dataset: {claim.dataset}  Part: {claim.part}\n"
        f"Claim (FINAL LAW):\n{claim.text}\n\n"
        f"Actively try to find a REAL scenario in this repository where the claimed "
        f"mechanism is silent, absent, or circumventable -- not a hypothetical, a "
        f"concrete file:line. If you find one, that is REFUTED. If you check the "
        f"claimed enforcement path and it holds, that is SURVIVED. If you cannot "
        f"reach a verdict either way, that is INCONCLUSIVE -- say why.\n\n"
        f"Return a JSON object matching RedTeamArtifact: dataset, part, claim, verdict "
        f"(one of REDTEAM_REFUTED/REDTEAM_SURVIVED/REDTEAM_INCONCLUSIVE), "
        f"counter_example, invariant (what general rule the outcome establishes), "
        f"transferable_pattern (how this generalizes beyond this one claim), "
        f"routing_decision (hard rule / process rule / trap / dataset Part / benchmark), "
        f"evidence_citation (path:line), note."
    )


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="H1 Dataset Red-Team Protocol")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_claims = sub.add_parser("claims", help="extract FINAL LAW claims from a dataset")
    p_claims.add_argument("dataset", type=Path)
    p_claims.add_argument("--json", action="store_true")

    p_submit = sub.add_parser("submit", help="validate + record a red-team artifact")
    p_submit.add_argument("artifact_json", type=Path)

    p_sum = sub.add_parser("summary", help="summarize the ledger")
    p_sum.add_argument("--json", action="store_true")

    args = ap.parse_args(argv)

    if args.cmd == "claims":
        claims = extract_claims(args.dataset)
        if args.json:
            print(json.dumps([asdict(c) for c in claims], ensure_ascii=False, indent=2))
        else:
            for c in claims:
                print(f"[{c.dataset} Part {c.part}]\n{c.text}\n")
        return 0

    if args.cmd == "submit":
        try:
            data = json.loads(args.artifact_json.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            print(f"unreadable artifact file: {e}")
            return 1
        artifact = RedTeamArtifact(**{k: data.get(k, "") for k in RedTeamArtifact.__dataclass_fields__})
        v = validate_artifact(artifact)
        if not v.ok:
            print(f"MALFORMED: {v.reason}")
            return 1
        ok = record_verdict(artifact)
        print(f"recorded={ok} verdict={artifact.verdict}")
        return 0 if ok else 1

    if args.cmd == "summary":
        rows = load_ledger()
        s = summarize(rows)
        if args.json:
            print(json.dumps(s, ensure_ascii=False, indent=2))
        else:
            print(f"total={s['total']}  by_verdict={s['by_verdict']}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
