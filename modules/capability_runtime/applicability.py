#!/usr/bin/env python3
"""applicability.py -- Capability Applicability Engine (CPP-APIR DS05).

Decides which capability contracts apply to a mission, and how strongly.

The three routers this estate already has each route the wrong object: skills
(`skill_router`), models (`cognitive_os/router`), task shape
(`spec_gate.classify_tier`). All three decide by keyword match. The source
document rejects that mechanism explicitly, so keyword overlap is ONE of six
benefit factors here, never the decision.

Ordering is load-bearing. The four blocking verdicts are DETERMINISTIC GATES
evaluated BEFORE any score, because a composite score must never be mapped onto
a hard conjunct -- a blocked capability that scores well is still blocked, and a
score threshold cannot express "the evidence does not exist".

  gate 1  anti-trigger hit          -> NOT_APPLICABLE
  gate 2  owner unresolved          -> BLOCKED_BY_UNRESOLVED_OWNER
  gate 3  required evidence absent  -> BLOCKED_BY_MISSING_EVIDENCE
  gate 4  scope already held        -> REJECTED_AS_DUPLICATE
  gate 5  runtime/prereq unmet      -> CAPABILITY_INSUFFICIENT

Only then does the score choose among MANDATORY / RECOMMENDED /
AVAILABLE_ON_TRIGGER / NOT_APPLICABLE.

Stdlib-only. Fail-open at the boundary: an unreadable contract set yields no
verdicts, never a crash.
"""
from __future__ import annotations

import importlib
import re
import sys
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

_PP_ROOT = Path(__file__).resolve().parents[2]
if str(_PP_ROOT) not in sys.path:
    sys.path.insert(0, str(_PP_ROOT))

from modules.capability_runtime.contract import (  # noqa: E402
    COST_SCALE, FAILURE_SCALE, MATURITY_SCALE, CapabilityContract, Cost,
    FailureRisk, Maturity, load_contracts,
)


class Verdict(str, Enum):
    MANDATORY = "MANDATORY"
    RECOMMENDED = "RECOMMENDED"
    AVAILABLE_ON_TRIGGER = "AVAILABLE_ON_TRIGGER"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    CAPABILITY_INSUFFICIENT = "CAPABILITY_INSUFFICIENT"
    BLOCKED_BY_MISSING_EVIDENCE = "BLOCKED_BY_MISSING_EVIDENCE"
    BLOCKED_BY_UNRESOLVED_OWNER = "BLOCKED_BY_UNRESOLVED_OWNER"
    REJECTED_AS_DUPLICATE = "REJECTED_AS_DUPLICATE"


BLOCKING = frozenset({
    Verdict.CAPABILITY_INSUFFICIENT, Verdict.BLOCKED_BY_MISSING_EVIDENCE,
    Verdict.BLOCKED_BY_UNRESOLVED_OWNER, Verdict.REJECTED_AS_DUPLICATE,
})

MANDATORY_SCORE = 0.55
RECOMMENDED_SCORE = 0.35


@dataclass
class MissionContext:
    """What the runtime knows when it asks the question."""
    description: str = ""
    available_evidence: list = field(default_factory=list)
    runtime: str = ""
    resolved_owners: list = field(default_factory=list)
    satisfied_prerequisites: list = field(default_factory=list)
    held_scopes: list = field(default_factory=list)     # scopes already covered
    budget_pressure: bool = False
    changed_files: list = field(default_factory=list)   # paths the mission touches
    declared_kind: str = ""                              # optional caller-declared surface kind


@dataclass
class Applicability:
    capability_id: str
    verdict: Verdict
    score: float
    reason: str
    escalates: bool = False
    factors: dict = field(default_factory=dict)

    @property
    def blocked(self) -> bool:
        return self.verdict in BLOCKING


def _norm(items) -> set:
    return {str(x).strip().lower() for x in (items or []) if str(x).strip()}


# Technical names whose identity lives in a symbol (ACV S5a, measured 2026-10-03): `\b` needs a
# word character on one side, so "c++", "c#", "f#" and ".net" could never match, and the
# resolver's [a-z0-9]+ tokenizer turned "C++" into nothing. Each entry carries its own edges so
# ordinary text is untouched ("example.network", "asp.net", "c++11" stay as they are), and no
# output contains an input, so applying it twice changes nothing.
_LEXICON = (
    (re.compile(r"(?<!\w)c\+\+(?![\w+])", re.I), "cpp"),
    (re.compile(r"(?<!\w)c#(?![\w#])", re.I), "csharp"),
    (re.compile(r"(?<!\w)f#(?![\w#])", re.I), "fsharp"),
    (re.compile(r"(?<![\w.])\.net(?![\w.])", re.I), "dotnet"),
)


def canonical_text(text) -> str:
    """Rewrite symbol-bearing technical names to their word form; everything else unchanged."""
    s = str(text or "")
    for rx, word in _LEXICON:
        s = rx.sub(word, s)
    return s


def _hits(text: str, phrases) -> list:
    """Phrase presence anchored on non-word edges. A naive substring test makes short tokens
    match unrelated words and destroys precision. `(?<!\\w)`/`(?!\\w)` equal `\\b` for a phrase
    that starts and ends with a word character, and still work when it starts or ends with a
    symbol. Text and phrase pass through the same lexicon; the ORIGINAL phrase is returned, so
    callers' hit lists and reason strings do not change."""
    t = canonical_text(text).lower()
    out = []
    for p in phrases or []:
        p = str(p).strip().lower()
        if p and re.search(r"(?<!\w)" + re.escape(canonical_text(p)) + r"(?!\w)", t):
            out.append(p)
    return out


def _ratio(part: int, whole: int, *, empty: float = 1.0) -> float:
    """Fraction satisfied. An EMPTY requirement is fully satisfied by
    definition -- stated explicitly so it is a decision, not an accident of
    an all([]) truth value."""
    return empty if whole == 0 else part / whole


@dataclass
class _SurfaceHit:
    state: str
    kind: str
    evidence: list


def _run_surface_gate(c: CapabilityContract, ctx: MissionContext):
    """Resolve and call a contract's surface_gate. Returns (surface, early).

    `early` is a finished Applicability when the gate settles the question
    (not_applicable / unknown / unavailable), else None and `surface` is the
    applicable result. Unknown and absent are NEVER a pass: both map to
    NOT_APPLICABLE with the state kept visible in `reason` and `factors`
    (Verdict has no UNKNOWN member). Only `modules.` paths are resolved (T-01-01).
    """
    path = str(c.surface_gate).strip()
    mod_name, _, attr = path.partition(":")
    try:
        if not (mod_name.startswith("modules.") and attr):
            raise ValueError(f"surface_gate {path!r} is not a modules.* path")
        fn = getattr(importlib.import_module(mod_name), attr)
        s = fn(ctx.description or "", list(ctx.changed_files or []),
               ctx.declared_kind or "")
        state = str(s.state)
        reasons = "; ".join(str(r) for r in s.reasons)
        evidence = [str(e) for e in s.evidence]      # joined later: must be strings
        kind = str(s.kind)
    except Exception as exc:  # noqa: BLE001 -- an unreachable gate is never a pass
        return None, Applicability(
            c.id, Verdict.NOT_APPLICABLE, 0.0,
            f"surface gate unavailable ({type(exc).__name__}: {exc})",
            c.escalates, {"surface": "unavailable"})
    if state == "applicable" and evidence:
        return _SurfaceHit(state, kind, evidence), None
    if state == "applicable":
        # applicable without evidence is not an observation; refuse it.
        state, reasons = "unknown", "applicable claimed without evidence"
    elif state not in ("not_applicable", "unknown"):
        # an unrecognised state is unreadable, and unreadable is unknown (never a pass)
        state, reasons = "unknown", f"unrecognised surface state {state!r}"
    label = "unknown" if state == "unknown" else "surface not_applicable"
    return None, Applicability(
        c.id, Verdict.NOT_APPLICABLE, 0.0, f"{label}: {reasons}", c.escalates,
        {"surface": state, "surface_kind": kind, "surface_evidence": evidence})


def evaluate(c: CapabilityContract, ctx: MissionContext) -> Applicability:
    """One contract against one mission. Gates first, score second."""
    text = ctx.description or ""

    # --- gate 1: an anti-trigger is a veto, whatever else matches.
    anti = _hits(text, c.anti_triggers)
    if anti:
        return Applicability(c.id, Verdict.NOT_APPLICABLE, 0.0,
                             f"anti-trigger matched: {', '.join(anti)}")

    # --- surface gate (HFPE HF-02): a capability that owns its own relevance
    # question. Runs only for a contract that declares `surface_gate`; every
    # other contract takes the original path below, unchanged. Replaces gate
    # 1.5's keyword test for the gated contract because keywords cannot answer
    # "is this an end-user surface?" (Spanish, silent prompts, changed files).
    surface = None
    if getattr(c, "surface_gate", ""):
        surface, early = _run_surface_gate(c, ctx)
        if early is not None:
            return early

    # --- gate 1.5: relevance precedes every capability gate.
    # A capability the mission never reached for is DORMANT, not BLOCKED. The
    # four blocking verdicts all mean "this capability is wanted here and
    # cannot run"; returning one for a capability nobody wanted reports an
    # inability to judge where the truth is simple irrelevance, and fills the
    # blocked list with noise that hides the one entry an operator must act on.
    # Measured by the cross-domain benchmark: a one-line CLI typo reported the
    # transactional component installer as BLOCKED_BY_MISSING_EVIDENCE.
    # This is not the score deciding a gate -- no trigger matched is a
    # deterministic fact about the mission text, evaluated before any scoring,
    # and a capability with no trigger match never activated under the old
    # ordering either. Only the verdict's honesty changes.
    trig = _hits(text, c.triggers)
    if not trig and surface is None:
        return Applicability(
            c.id, Verdict.NOT_APPLICABLE, 0.0,
            "no trigger matched -- dormant by default (standing risk is not "
            "mission relevance)", c.escalates)

    # --- gate 2: HR-APA-018. Only enforced when the caller supplies the set.
    if ctx.resolved_owners and c.owner.strip().lower() not in _norm(ctx.resolved_owners):
        return Applicability(c.id, Verdict.BLOCKED_BY_UNRESOLVED_OWNER, 0.0,
                             f"owner {c.owner!r} is not resolved in this project")

    # --- gate 3: evidence the capability cannot run without.
    need_ev, have_ev = _norm(c.required_evidence), _norm(ctx.available_evidence)
    missing_ev = sorted(need_ev - have_ev)
    if missing_ev:
        return Applicability(c.id, Verdict.BLOCKED_BY_MISSING_EVIDENCE, 0.0,
                             f"required evidence absent: {', '.join(missing_ev)}")

    # --- gate 4: HR-APA-011 at runtime. Scope already held by a live owner.
    dup = sorted(_norm(c.scope) & _norm(ctx.held_scopes))
    if dup:
        return Applicability(c.id, Verdict.REJECTED_AS_DUPLICATE, 0.0,
                             f"scope already held: {', '.join(dup)}")

    # --- gate 5: the capability exists but cannot serve this project as-is.
    if c.compatible_runtimes and ctx.runtime:
        if ctx.runtime.strip().lower() not in _norm(c.compatible_runtimes):
            return Applicability(c.id, Verdict.CAPABILITY_INSUFFICIENT, 0.0,
                                 f"runtime {ctx.runtime!r} not in compatible set")
    need_pre = _norm(c.prerequisites)
    missing_pre = sorted(need_pre - _norm(ctx.satisfied_prerequisites))
    if missing_pre:
        return Applicability(c.id, Verdict.CAPABILITY_INSUFFICIENT, 0.0,
                             f"prerequisites unmet: {', '.join(missing_pre)}")

    # --- scoring. Five benefit factors in [0,1], three cost penalties.
    # Compatibility is deliberately NOT a factor: gate 5 already rejects an
    # incompatible runtime, so any survivor scores 1.0 on it. A constant term
    # is not a factor, and a factor that cannot vary is decoration.
    relevance = (1.0 if surface is not None
                 else _ratio(len(trig), len(c.triggers or []), empty=0.0))
    # counterfactual term: what breaks if this capability is NOT activated.
    risk_reduction = FAILURE_SCALE[FailureRisk(c.failure_risk_if_omitted)] / 4.0
    leverage = COST_SCALE[Cost(c.expected_leverage)] / 3.0
    evidence = _ratio(len(need_ev & have_ev), len(need_ev))
    maturity_fit = MATURITY_SCALE[Maturity(c.maturity)] / 4.0

    benefit = (relevance * 0.30 + risk_reduction * 0.25 + leverage * 0.15
               + evidence * 0.15 + maturity_fit * 0.15)

    act = COST_SCALE[Cost(c.activation_cost)] / 3.0
    ctxc = COST_SCALE[Cost(c.context_cost)] / 3.0
    ops = COST_SCALE[Cost(c.operational_cost)] / 3.0
    penalty = act * 0.10 + ctxc * (0.15 if ctx.budget_pressure else 0.08) + ops * 0.05

    score = max(0.0, min(1.0, benefit - penalty))
    factors = {"relevance": round(relevance, 3),
               "risk_reduction": round(risk_reduction, 3),
               "leverage": round(leverage, 3), "evidence": round(evidence, 3),
               "maturity_fit": round(maturity_fit, 3),
               "penalty": round(penalty, 3)}
    if surface is not None:
        factors["surface"] = surface.state
        factors["surface_evidence"] = list(surface.evidence)

    # HR-APA-005 / HR-APA-014: mission relevance is NECESSARY, not merely
    # weighted. The five benefit factors are constant per contract except
    # relevance -- so without it, a capability whose standing risk is high
    # outscores the threshold on EVERY mission and the stack becomes "activate
    # everything for safety", the exact posture minimum-sufficient activation
    # exists to refuse. A capability no trigger reached stays dormant however
    # high its stake; a genuinely standing guard belongs on an always-on hook,
    # not in a per-mission stack. ENFORCED AT GATE 1.5, above: anything
    # reaching this line already matched at least one trigger, so relevance is
    # a live factor here rather than a veto.
    high_stakes = FAILURE_SCALE[FailureRisk(c.failure_risk_if_omitted)] >= 3
    if score >= MANDATORY_SCORE and high_stakes:
        v, why = Verdict.MANDATORY, "high omission risk with a strong match"
    elif score >= RECOMMENDED_SCORE:
        v, why = Verdict.RECOMMENDED, "net benefit exceeds activation cost"
    else:
        v, why = Verdict.AVAILABLE_ON_TRIGGER, "trigger matched, benefit marginal"

    if surface is not None:
        why = (f"surface applicable ({surface.kind}: "
               f"{', '.join(surface.evidence)}); {why}")
    return Applicability(c.id, v, round(score, 3),
                         f"{why} (score={score:.2f})", c.escalates, factors)


def evaluate_all(ctx: MissionContext, contracts=None, contracts_dir=None) -> list:
    """Every contract against one mission, strongest first. Fail-open."""
    try:
        cs = contracts if contracts is not None else load_contracts(contracts_dir)
    except Exception:  # noqa: BLE001 -- a load error never blocks a mission
        return []
    order = {Verdict.MANDATORY: 0, Verdict.RECOMMENDED: 1,
             Verdict.AVAILABLE_ON_TRIGGER: 2}
    out = [evaluate(c, ctx) for c in cs]
    return sorted(out, key=lambda a: (order.get(a.verdict, 3), -a.score))


def compile_stack(ctx: MissionContext, contracts=None, contracts_dir=None) -> dict:
    """HR-APA-005: the MINIMUM sufficient capability stack.

    Activates MANDATORY + RECOMMENDED only. AVAILABLE_ON_TRIGGER stays dormant
    (HR-APA-014) and is reported, not loaded. Escalating capabilities are
    surfaced separately -- automatic activation grants no authority to change
    architecture or production (HR-APA-010).
    """
    results = evaluate_all(ctx, contracts, contracts_dir)
    activate = [a for a in results
                if a.verdict in (Verdict.MANDATORY, Verdict.RECOMMENDED)]
    return {
        "activate": [a.capability_id for a in activate],
        "escalate": [a.capability_id for a in activate if a.escalates],
        "dormant": [a.capability_id for a in results
                    if a.verdict == Verdict.AVAILABLE_ON_TRIGGER],
        "blocked": {a.capability_id: a.verdict.value
                    for a in results if a.blocked},
        "results": results,
    }


def main(argv=None) -> int:
    import argparse
    import json
    ap = argparse.ArgumentParser(description="Capability applicability engine")
    ap.add_argument("mission", nargs="*", help="mission description")
    ap.add_argument("--evidence", default="", help="comma-separated available evidence")
    ap.add_argument("--runtime", default="")
    ap.add_argument("--held-scopes", default="", help="comma-separated scopes already covered")
    ap.add_argument("--budget-pressure", action="store_true")
    ap.add_argument("--contracts-dir", default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    def _split(s):
        return [x.strip() for x in (s or "").split(",") if x.strip()]

    ctx = MissionContext(description=" ".join(args.mission),
                         available_evidence=_split(args.evidence),
                         runtime=args.runtime,
                         held_scopes=_split(args.held_scopes),
                         budget_pressure=args.budget_pressure)
    stack = compile_stack(ctx, contracts_dir=args.contracts_dir)
    if args.json:
        print(json.dumps({k: v for k, v in stack.items() if k != "results"},
                         indent=2))
        return 0
    if not stack["results"]:
        print("no capability contracts found "
              f"(looked in {args.contracts_dir or 'vault/capability_runtime/contracts'})")
        return 0
    print(f"activate: {stack['activate'] or '(none)'}")
    if stack["escalate"]:
        print(f"  escalate to Owner (HR-APA-010): {stack['escalate']}")
    print(f"dormant:  {stack['dormant'] or '(none)'}")
    for cid, v in stack["blocked"].items():
        print(f"blocked:  {cid} -> {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
