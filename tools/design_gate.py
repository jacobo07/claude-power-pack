#!/usr/bin/env python3
"""design_gate.py -- the anti-slop done-gate for any PP output with a visual surface.

This is an ENTRYPOINT, not an engine. Every verdict it emits is computed by
`modules.cdio.scorer` -- the same deterministic scorer the cdio-reviewer agent uses
and the same sealed verdict contract (PR-CDIO-REVIEW-GATE-001: APPROVE requires
score >= 80 AND zero critical). There is exactly one definition of "acceptable
design" in the Power Pack, and it does not live in this file.

What it adds on top of the scorer: it reads a project's DESIGN.md, extracts the
declared family, the font stack, and the palette, and feeds them to the CDIO-06
anti-slop checks. Before this, the Anti-Slop Kit could not FAIL anything.

It also reads the CDIO-07 `experience:` contract, when one is declared, and does two
things with it that nothing else in the repo could do before:

  1. Refuses an INCOHERENT contract at declaration time -- a contract that cannot be
     conformed to without breaching a floor should never have a surface built against
     it. This needs no rendered pixel; it is a property of the declaration itself.
  2. EMITS the CDICF selector's project context from it (--emit-context). The
     DESIGN.md template states its provenance decisions "are the context object the
     CDICF selector consumes", but the selector reads a hand-authored --context file
     and no producer joined the two. A declared budget that no filter ever reads is
     the write-without-read defect; this is the missing reader's producer.

An ABSENT experience block is `unassessed` -- reported, never failed, and it appends
no verdict at all, so every project that predates the contract scores byte-identically.

FAIL-OPEN, ABSOLUTELY (design constraint): a gate that cannot read its artifact
returns SKIP and exit 0. A broken gate must never block real work -- it must only
ever be the reason a genuinely-slop surface is stopped, never the reason a good one
is. Every unreadable / missing / unparseable input is a SKIP with a stated reason,
never a BLOCK. This extends to writing: an unwritable --out path is reported and
returns 0, because a tool whose contract is fail-open cannot make its own output
path a blocking condition.

Usage:
    python tools/design_gate.py <path/to/DESIGN.md>
    python tools/design_gate.py <path/to/DESIGN.md> --json
    python tools/design_gate.py <path/to/DESIGN.md> --emit-context --out ctx.json

Exit codes:
    0  APPROVE (score >= 80, zero critical) or SKIP (gate could not evaluate)
    1  REVISE  (majors to resolve)
    2  BLOCK   (a critical -- slop detected, or no family declared)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.cdio.scorer import (  # noqa: E402
    Verdict,
    check_design_md_exists,
    check_family_declared,
    check_font_stack,
    check_palette_cliche,
    review_gate,
    score_review,
)
from modules.capability_runtime.value_receipt import is_activity  # noqa: E402

HEX_RE = re.compile(r"#[0-9a-fA-F]{3,8}")
FONT_RE = re.compile(r"^\s*fontFamily:\s*(.+?)\s*$", re.MULTILINE)
FAMILY_RE = re.compile(r"^\s*aesthetic_family:\s*([A-Za-z0-9]+)", re.MULTILINE)
# The page ground: the token a surface actually sits on. `neutral` is the DESIGN.md
# convention for it; `background` and `bg` are accepted as common aliases.
GROUND_RE = re.compile(r"^\s*(?:neutral|background|bg):\s*\"?(#[0-9a-fA-F]{3,8})\"?",
                       re.MULTILINE)

# --- CDIO-07 experience contract -------------------------------------------- #
# The block is an indented mapping under `experience:`. Parsed with the same
# deliberate tolerance as everything else here: the point is to extract declared
# values, not to validate YAML. But tolerance stops at SILENCE -- a field that did
# not parse is reported as undeclared, and a block that yields nothing at all is
# treated as no block rather than as an empty-but-valid contract.
EXPERIENCE_BLOCK_RE = re.compile(
    r"^experience:[ \t]*\r?\n((?:[ \t]+\S.*\r?\n?|[ \t]*\r?\n)*)", re.MULTILINE)
# Captures the indent so nested sub-keys can be rejected rather than hoisted into the
# contract. Without the indent group, `notes:\n    reduced_motion: ...` two levels
# down silently overwrote the real top-level `reduced_motion` on a last-wins match.
EXPERIENCE_FIELD_RE = re.compile(r"^([ \t]+)([a-z_]+):[ \t]*(.+?)[ \t]*$", re.MULTILINE)

# Ordered ceilings. `motion_budget` may never outrank `expressiveness`: a budget
# above the declared ceiling is a ceiling that does not cap anything.
EXPRESSIVENESS_RANK = {"none": 0, "restrained": 1, "moderate": 2, "high": 3}
MOTION_RANK = {"none": 0, "low": 1, "medium": 2, "high": 3}

EXPERIENCE_ENUMS = {
    "expressiveness": set(EXPRESSIVENESS_RANK),
    "motion_budget": set(MOTION_RANK),
    "reduced_motion": {"equivalent", "absent"},
    "waiting": {"skeleton", "spinner", "progress", "optimistic", "none"},
    "progress_language": {"numeric", "staged", "indeterminate", "none"},
    "success_posture": {"silent", "confirm", "acknowledge", "celebrate"},
    "error_posture": {"terse", "explain", "explain_and_recover"},
    "celebration_policy": {"never", "milestones_only", "first_success", "unrestricted"},
    "character_policy": {"none", "voice_only", "illustrated", "persistent_character"},
    "trust_posture": {"standard", "elevated", "critical"},
}
EXPERIENCE_INTS = ("feedback_latency_ms", "progress_threshold_ms")

# A surface at or above this expressiveness cannot honour an `absent` reduced-motion
# declaration without breaching the accessibility floor (CDIO-07 sec.5).
REDUCED_MOTION_REQUIRED_AT = EXPRESSIVENESS_RANK["moderate"]

# WCAG AA is the CDIO-00 sec.4 floor for every surface in the Power Pack, so a
# document that does not restate it has not left the field unknown. Emitted with its
# derivation named, because a defaulted value that looks declared is how an
# assumption becomes a fact nobody checked.
WCAG_FLOOR = "AA"
# The consumer's vocabulary, mirrored from `modules/cdicf/selector.js` WCAG_RANK.
# Case-sensitive there, so a lowercase `aa` is not a different requirement -- it is
# the same requirement spelled in a way the consumer cannot look up.
WCAG_VOCABULARY = {"fail", "unassessed", "A", "AA", "AAA"}

# Context fields the selector reads that a DESIGN.md may declare directly at the top
# level of its front-matter. Undeclared ones are OMITTED, never guessed: the selector
# treats a missing field as "unconstrained", and emitting an invented value would
# turn a filter that never runs into a filter that runs on fiction.
CONTEXT_SCALARS = {
    "required_wcag": re.compile(r"^required_wcag:[ \t]*\"?([A-Za-z]+)\"?", re.MULTILINE),
    "bundle_budget_kb": re.compile(r"^bundle_budget_kb:[ \t]*(\d+)", re.MULTILINE),
}
UX_FINDINGS_RE = re.compile(
    r"^unresolved_ux_findings:[ \t]*\r?\n((?:[ \t]+-[ \t]*.+\r?\n?)*)", re.MULTILINE)
UX_FINDING_ITEM_RE = re.compile(r"^[ \t]+-[ \t]*(.+?)[ \t]*$", re.MULTILINE)


class SkipGate(Exception):
    """Raised when the gate cannot evaluate. Always fail-open -> SKIP, exit 0."""


def _front_matter(text: str) -> str:
    """Return the YAML front-matter block, or the whole text if there is no fence.

    Deliberately tolerant: the point is to extract tokens, not to validate YAML. A
    malformed fence yields the whole document, and the regexes simply find less.
    """
    if text.lstrip().startswith("---"):
        parts = text.lstrip().split("---", 2)
        if len(parts) >= 3:
            return parts[1]
    return text


def parse_experience(fm: str):
    """Extract the CDIO-07 `experience:` contract from front-matter.

    Returns None when no block is declared OR when a declared block yields no usable
    field. Both are `unassessed` -- a project that promised nothing has nothing to
    break, and an `experience:` header over comments or an unparseable body is a
    contract that was started, not one that was made. Returning an empty dict there
    would let `{}` read as "declared and internally coherent", which is an unknown
    laundered into a yes.

    Only fields at the block's FIRST indent level are contract fields. A key nested
    deeper belongs to some other structure, and hoisting it silently overwrote real
    declarations on a last-wins match.
    """
    block = EXPERIENCE_BLOCK_RE.search(fm)
    if not block:
        return None
    exp, base_indent = {}, None
    for indent, key, raw in EXPERIENCE_FIELD_RE.findall(block.group(1)):
        if base_indent is None:
            base_indent = indent
        if indent != base_indent:
            continue                      # nested under another key, not a contract field
        value = raw.split("#", 1)[0].strip().strip("\"'")
        if not value:
            continue
        if key in EXPERIENCE_INTS:
            try:
                exp[key] = int(value)
            except ValueError:
                exp[key] = value          # kept verbatim; flagged by the coherence check
        else:
            exp[key] = value
    return exp or None


# --- Human-first value contract (HFPE HF-03) ----------------------------------- #
# `value:` is a TOP-LEVEL sibling of `experience:`, parsed on its own. It must not be
# nested under `experience:`: parse_experience reads a block by indent and a nested
# mapping next to real fields changes which indent counts as the contract's own (measured
# in plan 01-02), so nesting would corrupt the existing experience state.
VALUE_BLOCK_RE = re.compile(
    r"^value:[ \t]*\r?\n((?:[ \t]+\S.*\r?\n?|[ \t]*\r?\n)*)", re.MULTILINE)
VALUE_FIELD_RE = re.compile(r"^([ \t]+)([A-Za-z_][A-Za-z0-9_]*):[ \t]*(.*?)[ \t]*$",
                            re.MULTILINE)
VALUE_NESTED_RE = re.compile(r"^[ \t]+value:[ \t]*\r?$", re.MULTILINE)
VALUE_REQUIRED = ("role", "goal", "first_value", "value_kind", "evidence")
VALUE_OPTIONAL = ("time_to_value_minutes", "time_to_value_basis")
VALUE_KINDS = {"live", "sample"}
VALUE_EVIDENCE = {"effect_receipt", "sample", "none"}


def parse_value(fm: str):
    """Extract the top-level `value:` mapping from front-matter, or None.

    None when no block is declared or the block yields no field: a `value:` header over
    nothing is a declaration that was started, not one that was made, and `{}` must not
    read as "declared and coherent". Only fields at the block's first indent level count;
    deeper keys belong to some other structure. LF, CRLF and tabs parse alike."""
    try:
        block = VALUE_BLOCK_RE.search(fm)
        if not block:
            return None
        val, base_indent = {}, None
        for indent, key, raw in VALUE_FIELD_RE.findall(block.group(1)):
            if base_indent is None:
                base_indent = indent
            if indent != base_indent:
                continue
            # a comment starts at whitespace + '#', so '#1' inside a sentence survives
            value = re.split(r"[ \t]#", raw, maxsplit=1)[0].strip().strip("\"'").strip()
            if value:
                val[key] = value
        return val or None
    except Exception:  # noqa: BLE001 -- a parser fault is "not declared", never a raise
        return None


def value_misplaced(fm: str) -> bool:
    """True when a `value:` header sits indented inside the `experience:` block.

    Scoped to experience: on purpose. An unrelated nested `value:` elsewhere in the
    front-matter (a token tree, say) is not this contract and must not breach a document
    that never meant to declare one."""
    try:
        block = EXPERIENCE_BLOCK_RE.search(fm)
        return bool(block and VALUE_NESTED_RE.search(block.group(1)))
    except Exception:  # noqa: BLE001
        return False


def value_problems(value, *, misplaced: bool = False):
    """Named problems with a declared value contract. Never raises, never scores.

    Reasons name field names and rule identifiers, not the declared text (T-02-04)."""
    problems = []
    if misplaced:
        problems.append("value: must be a top-level key, not nested under experience:")
    if value is None:
        return problems
    try:
        for key in VALUE_REQUIRED:
            if not str(value.get(key, "")).strip():
                problems.append(f"missing required field {key}")
        kind = str(value.get("value_kind", "")).strip().lower()
        evid = str(value.get("evidence", "")).strip().lower()
        if kind and kind not in VALUE_KINDS:
            problems.append("value_kind is not one of live, sample")
        if evid and evid not in VALUE_EVIDENCE:
            problems.append("evidence is not one of effect_receipt, sample, none")
        # An honest pairing: a live value is proven by an effect receipt, and a sample is
        # by definition not an effect, so it cannot carry one.
        if kind == "live" and evid in VALUE_EVIDENCE and evid != "effect_receipt":
            problems.append("a live first value needs an effect receipt "
                            "(evidence: effect_receipt)")
        if kind == "sample" and evid == "effect_receipt":
            problems.append("a sample first value cannot carry an effect receipt")
        # LEXICAL guard (limits recorded in CDIO-07): activity is not value. One
        # definition of the vocabulary, shared with the receipt verifier.
        if is_activity(value.get("first_value", "")):
            problems.append("first_value names an activity (click, install, dismiss, "
                            "page view, queued request), not a delivered effect")
        # time_to_value is optional; absent is not zero. A number is only honest with the
        # basis it was measured or estimated on.
        if "time_to_value_minutes" in value:
            try:
                ttv = float(str(value["time_to_value_minutes"]).strip())
                bad_num = ttv < 0 or ttv != ttv or ttv == float("inf")
            except ValueError:
                bad_num = True
            if bad_num:
                problems.append("time_to_value_minutes is not a non-negative number")
            if not str(value.get("time_to_value_basis", "")).strip():
                problems.append("time_to_value_minutes needs a time_to_value_basis")
    except Exception as exc:  # noqa: BLE001
        problems.append(f"value block unreadable ({type(exc).__name__})")
    return problems


def value_warnings(value):
    """Unknown keys inside `value:`: reported, never a breach (a typo is not a lie)."""
    try:
        known = set(VALUE_REQUIRED) | set(VALUE_OPTIONAL)
        return [f"unknown key {k}" for k in sorted(value or {}) if k not in known]
    except Exception:  # noqa: BLE001
        return []


def _front_matter_field(fm: str, key: str) -> str:
    m = re.search(r"^" + re.escape(key) + r":[ \t]*(.*?)[ \t]*$", fm, re.MULTILINE)
    return m.group(1).strip().strip("\"'").strip() if m else ""


def _human_first_value(text: str, surface, design_md_path: str):
    """Value-contract state for one DESIGN.md, or None when nothing is to be reported.

    Isolated by the caller: a fault here leaves the rest of the gate result untouched.
    Classifies from the front-matter description, the declared surface_kind and the
    project-relative surface path ONLY -- never the body prose: the DESIGN.md template
    body mentions onboarding and must not make every document an end-user surface."""
    from modules.capability_runtime import human_first
    from modules.cdio.scorer import HFV_UNASSESSED, check_human_first_value

    if not human_first.enabled():
        return None
    fm = _front_matter(text)
    kind = _front_matter_field(fm, "surface_kind")
    files = [_project_relative(surface, design_md_path)] if surface else None
    sfc = human_first.classify(_front_matter_field(fm, "description"), files, kind)
    value = parse_value(fm)
    problems = value_problems(value, misplaced=value_misplaced(fm))
    if value is None and sfc.state == "applicable":
        problems.append("end-user surface declares no top-level value: block")
    flt = check_human_first_value(sfc.state, value, problems, surface_kind=sfc.kind)
    if flt.state == HFV_UNASSESSED:
        return None
    return {"state": flt.state, "problems": problems, "filter": flt,
            "warnings": value_warnings(value)}


def check_experience_coherence(exp, *, criterion: str = "experience-contract-coherent"):
    """Refuse a declared contract that contradicts itself or a CDIO-00 floor.

    Returns a LIST of verdicts -- one per independent contradiction, so N wrongs cost
    N deductions. Returning a single joined verdict capped the axis at one deduction
    and was the mechanism that made REVISE unreachable (see the comment at the return).

    Returns an EMPTY LIST when no contract is declared, so an unassessed project
    appends no verdict and its score is byte-identical to what it was before this axis
    existed. Empty rather than None because the caller extends unconditionally: a
    sentinel the caller must remember to test for is how the unassessed path acquires
    a bug the assessed path never sees.

    This is a DECLARATION-time check. It sees what a project committed to and nothing
    about what it rendered (CDIO-07 sec.8); the rendered surface stays the property of
    the render-verified path (VQ-8). Refusing an unconformable contract before a
    surface is built against it is the cheapest possible moment to refuse it.
    """
    if exp is None:
        return []

    unknown, problems = [], []   # problems: list of (severity, text)

    for key, allowed in EXPERIENCE_ENUMS.items():
        val = exp.get(key)
        if val is not None and val not in allowed:
            unknown.append(f"{key}={val!r}")
    for key in EXPERIENCE_INTS:
        val = exp.get(key)
        if val is not None and not isinstance(val, int):
            unknown.append(f"{key}={val!r}")

    expr = exp.get("expressiveness")
    motion = exp.get("motion_budget")
    reduced = exp.get("reduced_motion")
    expr_rank = EXPRESSIVENESS_RANK.get(expr)
    motion_rank = MOTION_RANK.get(motion)

    # The floor is about MOTION EXISTING, not about which field happens to say so.
    # Keying this on `expressiveness` alone let `motion_budget: high` with
    # `reduced_motion: absent` pass as coherent whenever expressiveness was simply
    # omitted -- and the block is optional, so omission is ordinary. Either field
    # declaring motion arms the requirement.
    declares_motion = (expr_rank is not None and expr_rank >= REDUCED_MOTION_REQUIRED_AT) \
        or (motion_rank is not None and motion_rank > MOTION_RANK["none"])
    if reduced == "absent" and declares_motion:
        problems.append((
            "critical",
            f"reduced_motion=absent with motion declared (expressiveness={expr}, "
            f"motion_budget={motion}) -- the contract cannot be honoured without "
            "breaching the accessibility floor"))
    elif reduced == "absent" and expr is None and motion is None:
        problems.append((
            "major",
            "reduced_motion=absent declared with no expressiveness and no "
            "motion_budget -- the field constrains nothing and will permit motion "
            "added later without re-opening this decision"))

    if expr_rank is not None and motion_rank is not None and motion_rank > expr_rank:
        problems.append((
            "major",
            f"motion_budget={motion} outranks expressiveness={expr} -- a ceiling above "
            "the declared ceiling caps nothing"))

    if exp.get("trust_posture") == "critical" \
            and exp.get("celebration_policy") not in (None, "never"):
        problems.append((
            "major",
            f"trust_posture=critical with celebration_policy="
            f"{exp.get('celebration_policy')} -- a celebration on a surface where "
            "mistakes are costly asserts a confidence the surface exists to withhold"))

    if exp.get("success_posture") == "celebrate" \
            and exp.get("celebration_policy") == "never":
        problems.append((
            "major",
            "success_posture=celebrate with celebration_policy=never -- the contract "
            "contradicts itself"))

    if exp.get("waiting") == "optimistic" and exp.get("error_posture") == "terse":
        problems.append((
            "major",
            "waiting=optimistic with error_posture=terse -- an optimistic update whose "
            "failure is terse leaves the user holding a belief the system has abandoned"))

    fb = exp.get("feedback_latency_ms")
    pt = exp.get("progress_threshold_ms")
    if isinstance(fb, int) and isinstance(pt, int) and fb > pt:
        problems.append((
            "major",
            f"feedback_latency_ms={fb} exceeds progress_threshold_ms={pt} -- an "
            "acknowledgement that arrives after the progress cue inverts the sequence"))

    if unknown:
        problems.append((
            "major",
            "unrecognised value(s): " + ", ".join(sorted(unknown))
            + " -- a value outside the vocabulary silently disables the check that "
              "reads it, and a check nobody can fail is not a check"))

    if not problems:
        return [Verdict(
            criterion=criterion, dimension="experience", status="pass",
            observed=f"{len(exp)} field(s) declared, internally coherent "
                     f"(expressiveness={expr}, motion_budget={motion}, "
                     f"reduced_motion={reduced})")]

    # ONE verdict per contradiction, not one verdict carrying every contradiction
    # joined by a semicolon. Collapsing them capped the whole axis at a single
    # deduction, which is what made REVISE structurally unreachable: the only
    # non-critical deductions this gate can produce are two majors (font stack and
    # coherence), so the floor was 100-16 = 84, already >= APPROVE_MIN, while any
    # critical forces BLOCK. Measured 2026-09-13: a DESIGN.md with FOUR independent
    # contradictions scored 92/APPROVE -- four separate wrongs cost exactly what one
    # costs, so the arithmetic reported the contract as sound.
    #
    # Severity is now per problem rather than per document. Previously a single floor
    # breach promoted every co-occurring contradiction to critical; neither that nor
    # the converse was ever true of the individual finding.
    #
    # The criterion string is deliberately UNCHANGED across the split. The hook's
    # deny path, four gates in test_experience_contract.py and the knowledge-graph
    # node all match it by exact name, so renaming to distinguish the findings would
    # trade a real scoring fix for a broken contract. The distinguishing detail
    # belongs in `observed`, which is where the concrete instance already lives.
    return [Verdict(
        criterion=criterion, dimension="experience", status="fail",
        severity=severity, observed=text,
        recommendation="re-run the CDIO-07 sec.2 picker "
                       "(modules/design-md/prompts/experience-picker.md); a contract "
                       "that cannot be conformed to is not a contract a surface "
                       "should be built against")
        for severity, text in problems]


_TOKEN_COLOR = re.compile(r"^[ \t]{2,}([A-Za-z][\w-]*)[ \t]*:[ \t]*[\"']?(#[0-9a-fA-F]{6})\b", re.M)
_SPACING_BASE = re.compile(r"^[ \t]{2,}(?:base|unit|grid)[ \t]*:[ \t]*[\"']?(\d+)(?:px)?\b", re.M)
_SPACING_PX = re.compile(r"^[ \t]{2,}(?!base\b|unit\b|grid\b)[\w-]+[ \t]*:[ \t]*[\"']?(\d+)px\b", re.M)


def _fm_block(fm: str, name: str) -> str:
    m = re.search(r"^%s:[ \t]*\n((?:[ \t]+.*\n?)+)" % re.escape(name), fm, re.M)
    return m.group(1) if m else ""


def check_token_floors(text: str) -> list:
    """Mechanical checks on DESIGN.md tokens (backlog B57). Only what the tokens state unambiguously:

    - contrast: every `on-<role>` colour against `<role>` (the DESIGN.md convention for text on a fill), at the
      body threshold. `primary` alone is not read as text: it is a brand fill in many projects.
    - spacing: the `spacing:` px values against the base the document DECLARES (`base`/`unit`/`grid`). With no
      declared base nothing is judged: the default 8 px base flagged 4 px steps, a standard scale, in 3 of 28 real
      DESIGN.md files (measured 2026-12-12).
    - type levels are NOT read from tokens: the limit is per viewport, and a scale declares every level (the
      template's own four would fail).
    Absent tokens return [], never a pass, so a project without them scores as before."""
    from modules.cdio.scorer import check_contrast, check_spacing_system
    fm = _front_matter(text)
    out = []
    colors = dict(_TOKEN_COLOR.findall(_fm_block(fm, "colors")))
    for role in sorted(k for k in colors if k.startswith("on-") and k[3:] in colors):
        out.append(check_contrast(colors[role], colors[role[3:]], criterion="token-contrast-%s" % role))
    spacing = _fm_block(fm, "spacing")
    base = _SPACING_BASE.search(spacing)
    values = [int(v) for v in _SPACING_PX.findall(spacing)]
    if base and values and int(base.group(1)) > 0:
        out.append(check_spacing_system(values, base=int(base.group(1)), criterion="token-spacing-grid"))
    return out


def parse_design_md(path: str) -> dict:
    """Extract (family, fonts, colors, ground, experience, context) from a DESIGN.md.
    Raises SkipGate if the file cannot be read -- never a hard failure."""
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:   # -sig: strip a BOM
            text = fh.read()
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        # UnicodeDecodeError is NOT an OSError. Catching only OSError here let a
        # binary / mis-encoded artifact crash the gate instead of failing open --
        # a broken gate would then have blocked good work, which is the one thing
        # this gate must never do. Caught by V-DESIGN-FAIL-OPEN.
        raise SkipGate(f"cannot decode {path}: {exc}") from exc

    fm = _front_matter(text)

    family = ""
    m = FAMILY_RE.search(fm)
    if m:
        family = m.group(1).strip()

    fonts = []
    for raw in FONT_RE.findall(fm):
        # Strip inline comments, then split the STACK on commas: a CSS font-family is
        # a fallback list, and `check_font_stack` judges each family in it.
        #
        # Splitting only on '#' defeated the anti-slop check completely, because the
        # single most common way anyone writes this line is a stack. `Inter,
        # sans-serif` arrived as ONE name, that name is not in DEFAULT_TIER_FONTS --
        # nothing is, with a comma in it -- so it was classified "characterful" and
        # PASSED. The check could only ever fail a document declaring exactly one
        # bare default family, which is the shape almost nobody writes. Measured
        # 2026-09-13: `check_font_stack(["Inter, sans-serif"], "F2")` -> pass, while
        # `check_font_stack(["Inter"], "F2")` -> fail/critical.
        head = raw.split("#", 1)[0]
        for part in head.split(","):
            name = part.strip().strip("\"'")
            if name:
                fonts.append(name)

    colors = sorted(set(HEX_RE.findall(fm)))

    ground = None
    g = GROUND_RE.search(fm)
    if g:
        ground = g.group(1)

    declared = {}
    for key, rx in CONTEXT_SCALARS.items():
        hit = rx.search(fm)
        if hit:
            declared[key] = int(hit.group(1)) if key.endswith("_kb") else hit.group(1)
    findings = UX_FINDINGS_RE.search(fm)
    if findings:
        items = [i.strip().strip("\"'")
                 for i in UX_FINDING_ITEM_RE.findall(findings.group(1))]
        declared["unresolved_ux_findings"] = [i for i in items if i]

    # `source` and `text` are the artifact's own provenance and its own words.
    # They exist so this document can be handed to the capability runtime as a
    # construction ARTIFACT (see `_attach_capability_decisions`), which needs the
    # prose: a design document states what it is designing in sentences, not in
    # typed fields. Both are additive -- every existing consumer reads this dict
    # by key -- and `text` is stripped again before the gate's JSON output,
    # because the PreToolUse hook reads that JSON and has no use for a copy of
    # the whole file.
    return {"family": family, "fonts": fonts, "colors": colors, "ground": ground,
            "experience": parse_experience(fm), "declared_context": declared,
            "source": path, "text": text}


def _normalised_wcag(value):
    """Return the value in the consumer's spelling, or None if it is not in its
    vocabulary. Case is not a difference in requirement -- `aa` and `AA` are the same
    demand -- but `WCAG_RANK` in selector.js is a case-sensitive lookup, so the
    lowercase spelling resolves to undefined and REMOVES EVERY CANDIDATE. Normalising
    a spelling is honest; inventing a level is not, so anything else returns None."""
    raw = str(value or "").strip()
    for known in WCAG_VOCABULARY:
        if raw.lower() == known.lower():
            return known
    return None


def emit_context(design_md_path: str) -> dict:
    """Derive the CDICF selector's project context from a DESIGN.md.

    The DESIGN.md template states its provenance decisions ARE the context object the
    selector consumes; `selector.js` reads a `--context <file.json>` nobody produced.
    This closes that gap in the only honest direction: every emitted field is traced
    to where it came from in `_derivation`, and a field the document does not declare
    is OMITTED rather than invented. The selector treats a missing field as
    unconstrained, so omission costs a filter; a guess costs correctness, and a filter
    running on fiction is worse than a filter not running.

    That last sentence is why every value is checked against the CONSUMER's vocabulary
    before it is emitted. A value outside it does not merely fail to help: in
    `selector.js` an unknown `motion_budget` makes the MOTION_BUDGET filter unable to
    fire for any component, and an unknown `required_wcag` removes the entire
    candidate field. Passing a declared-but-unusable value through would produce
    exactly the fiction this docstring promises to avoid, so it is REJECTED and named.
    """
    parsed = parse_design_md(design_md_path)
    exp = parsed["experience"]
    declared = parsed["declared_context"]

    ctx, derivation, rejected = {}, {}, {}

    motion = (exp or {}).get("motion_budget")
    if motion is not None:
        if motion in MOTION_RANK:
            ctx["motion_budget"] = motion
            derivation["motion_budget"] = "declared: experience.motion_budget"
        else:
            rejected["motion_budget"] = (
                f"declared {motion!r}, which is not one of "
                f"{sorted(MOTION_RANK)}; emitting it would leave the consumer's "
                "MOTION_BUDGET filter unable to fire for any component")

    if "required_wcag" in declared:
        level = _normalised_wcag(declared["required_wcag"])
        if level:
            ctx["required_wcag"] = level
            derivation["required_wcag"] = (
                "declared: required_wcag"
                + ("" if level == declared["required_wcag"]
                   else f" (normalised from {declared['required_wcag']!r}; the "
                        "consumer's lookup is case-sensitive)"))
        else:
            rejected["required_wcag"] = (
                f"declared {declared['required_wcag']!r}, which is not one of "
                f"{sorted(WCAG_VOCABULARY)}; emitting it would remove every candidate")
    if "required_wcag" not in ctx:
        ctx["required_wcag"] = WCAG_FLOOR
        derivation["required_wcag"] = (
            f"defaulted to the CDIO-00 sec.4 floor ({WCAG_FLOOR}); "
            + ("rejected value replaced" if "required_wcag" in rejected
               else "not declared in this document"))

    if "bundle_budget_kb" in declared:
        ctx["bundle_budget_kb"] = declared["bundle_budget_kb"]
        derivation["bundle_budget_kb"] = "declared: bundle_budget_kb"

    if "unresolved_ux_findings" in declared:
        ctx["unresolved_ux_findings"] = declared["unresolved_ux_findings"]
        derivation["unresolved_ux_findings"] = "declared: unresolved_ux_findings"

    omitted = sorted({"motion_budget", "bundle_budget_kb", "unresolved_ux_findings"}
                     - set(ctx) - set(rejected))
    ctx["_derivation"] = {
        "source": design_md_path,
        "fields": derivation,
        "omitted": omitted,
        "rejected": rejected,
        "note": "omitted fields are undeclared, not unconstrained-by-choice; the "
                "selector will not filter on them. Rejected fields WERE declared but "
                "are outside the consumer's vocabulary, which is a defect in the "
                "document, not an absence",
    }
    return ctx


def _skip(design_md_path: str, reason: str) -> dict:
    """A gate that could not evaluate. ALLOWS the work, never claims it is done.

    The action and the assessment are two answers, and this is the one place they were
    collapsed. SKIP used to carry `is_done: True`, so an unreadable artifact or a
    crashed gate returned the same done-claim as a surface that had actually cleared
    every check. A consumer reading `is_done` could not tell "verified" from "never
    looked" -- which is the sealed rule at ukdl-universal.md:7035, recurring here.

    Fail-open is right about the ACTION and wrong about the EVIDENCE. `assessment`
    carries the honest half. Exit code stays 0 and the hook still allows the write:
    this changes what the gate CLAIMS, never what it BLOCKS.
    """
    return {"verdict": "SKIP", "score": None, "reason": reason,
            "design_md": design_md_path,
            "assessment": "unevaluated",
            "is_done": False}


def _attach_capability_decisions(parsed: dict) -> dict:
    """Let every capability that claims a `design_md` weigh in.

    THIS FUNCTION NAMES NO CAPABILITY, and that is the entire point. It hands an
    artifact KIND to the capability runtime and stores whatever comes back, so a
    capability declaring `design_md` tomorrow is inherited here with no edit to
    this file -- the same property `karimo.prd_parser` has for `prd_baseline`.
    The design gate does not import, mention or know about surface architecture.

    FAIL-OPEN, ABSOLUTELY. This gate runs inside a live PreToolUse hook and its
    own contract is that it must never block good work. A design review must not
    fail because a capability is broken, absent or slow, so every error leaves
    the review exactly as it was -- an empty dict, which the caller reports as
    `unassessed` rather than as a pass.

    Returns the decisions keyed by capability id; `{}` means either that nothing
    claimed this artifact kind or that the runtime could not be reached. Those
    two are deliberately indistinguishable HERE and distinguished by the caller's
    state field, because this function's only job is to not raise.
    """
    try:
        from modules.capability_runtime.enrichment import decisions_for_artifact
        return decisions_for_artifact(
            "design_md", parsed, requested_by="design_gate") or {}
    except Exception:  # noqa: BLE001 -- the design gate owes nothing to a capability
        return {}


def _project_relative(surface: str, design_md_path: str) -> str:
    """The surface path as seen from the project root (the DESIGN.md's directory).

    The resolver infers the surface kind from path tokens, so it must see only the
    project's own path. Given the absolute path, every ancestor voted: a checkout
    under `/home/<user>` classified every surface as `landing`, and one under a
    folder named `docs` or `demo` inherited that kind. A surface that is not under
    the root (another drive) is passed through unchanged."""
    try:
        root = os.path.dirname(os.path.abspath(design_md_path))
        abs_surface = os.path.abspath(surface)
        if os.path.commonpath([root, abs_surface]) == root:
            return os.path.relpath(abs_surface, root)
    except ValueError:                        # different drives on Windows
        pass
    return surface


def _attach_motion_guidance(out: dict, parsed: dict, surface, design_md_path: str = "") -> None:
    """Decision-time motion retrieval (modules/cdio/motion_patterns.py).

    Reported beside the score and never inside it, for the CDIO-07 reason: a new
    axis must not re-score history. Isolated for the hard-filter reason: a corpus
    problem must never take the design verdict down with it, and a failure is its
    own named state rather than an empty list that reads as "nothing applies"."""
    if not surface:
        return
    try:
        from modules.cdio.motion_patterns import advisory_line, resolve
        guidance = resolve(parsed.get("experience"),
                           _project_relative(surface, design_md_path) if design_md_path
                           else surface)
        # Rendered HERE so the node hook appends a string and never re-implements
        # the wording: one formatter, not two drifting copies across a language edge.
        guidance["advisory"] = advisory_line(guidance)
        out["motion_guidance"] = guidance
    except Exception as exc:                  # noqa: BLE001 -- isolation is the point
        out["motion_guidance"] = {"state": "unevaluated", "surface": surface,
                                  "reason": f"motion resolver raised "
                                            f"{type(exc).__name__}: {exc}",
                                  "patterns": []}


def design_gate(design_md_path: str, surface: str = None) -> dict:
    """Run the CDIO-06 anti-slop checks against a DESIGN.md.

    Returns a dict with `verdict` in {APPROVE, REVISE, BLOCK, SKIP}. SKIP means the
    gate could not evaluate and is standing down -- it is never a failure verdict,
    and (since 2026-09-13) never a done-claim either.
    """
    presence = check_design_md_exists(design_md_path)
    if presence.status == "fail":
        # No DESIGN.md at all is a REAL finding, not a gate malfunction: a visual
        # surface with no tokens is unreviewable by construction. It BLOCKs.
        result = score_review([presence])
        out = result.to_json()
        out["design_md"] = design_md_path
        return out

    try:
        parsed = parse_design_md(design_md_path)
    except SkipGate as exc:
        return _skip(design_md_path, str(exc))

    verdicts = [
        presence,
        check_family_declared(parsed["family"]),
        check_font_stack(parsed["fonts"], parsed["family"]),
        check_palette_cliche(parsed["colors"], background=parsed["ground"]),
    ]

    # Appended ONLY when a contract is declared. An unassessed project therefore
    # scores exactly what it scored before this axis existed -- the equality that
    # makes adding the axis a gate and not a silent re-score of everyone's history.
    verdicts.extend(check_experience_coherence(parsed["experience"]))
    # B57 (harvest 2026-10-03): the mechanical token checks, also appended only when the tokens exist.
    verdicts.extend(check_token_floors(parsed.get("text") or ""))

    # The hard filters run HERE, on the automatic path, for the first time.
    #
    # Until 2026-09-13 `review_gate` had zero production callers: this entrypoint --
    # the only thing the PreToolUse hook ever invokes -- called `score_review`
    # directly, so the CDICF dependency filter and the CDIO-07 conformance filter were
    # reachable only by an agent choosing to type a command written in an agent
    # markdown file. DESIGN_GOVERNANCE.md sec.8.2 meanwhile stated as a normative rule
    # that dependency resolution "is checked again at review time ... review_gate(
    # verdicts, target=<proj>) runs it as a hard filter BEFORE the score". That rule
    # was operator discipline wearing the costume of a gate.
    #
    # REPORT-ONLY, deliberately. `enforce_hard_filters=False` means a filter can be
    # seen and cannot refuse. Widening what an instrument SEES and widening what it
    # may REFUSE are separate decisions -- the same distinction this gate's own hook
    # already applies to design systems under an unrecognised filename -- and only the
    # first is earned on a path that, until today, ran none of this at all. A failed
    # filter still withholds `is_done`, so the honesty is full strength even though
    # the refusal is not.
    #
    # `observed_experience` is None because nothing here renders anything: this gate
    # reads declarations. That yields `unassessed` rather than `conforming`, which is
    # the honest state for behaviour nobody measured.
    # Human-first value (HF-03): one more REPORT-ONLY hard filter on this same path.
    # Computed here so is_done, the reason line and the verdict inputs come from ONE
    # review_gate pass, and it is isolated: a fault omits `value_state` and is named in
    # `value_unevaluated`, but every other part of the result is exactly what it was.
    hf_value, hf_fault = None, None
    try:
        hf_value = _human_first_value(parsed["text"], surface, design_md_path)
    except Exception as exc:                  # noqa: BLE001 -- isolation is the point
        hf_fault = type(exc).__name__         # the type only: no payload in the output

    # ISOLATED. A filter that crashes must not take the score down with it.
    #
    # The filters read the filesystem; `score_review` does not. Wiring them in therefore
    # introduced a way for an unrelated artifact to raise inside this function -- and
    # `main()` wraps the whole gate in a bare except that degrades ANY exception to
    # SKIP/exit 0/ALLOW. Measured 2026-09-13: a slop DESIGN.md scoring 25 (BLOCK) in a
    # project whose `.cdicf/installed.json` has "components" as a LIST returns exit 0,
    # because check_component_dependencies raises TypeError on the shape. A refusal that
    # already worked was traded for someone else's malformed JSON.
    #
    # Neither of the two tempting fixes is right. Letting it raise keeps the bug. Making
    # the filter itself swallow everything turns an unreadable record into a PASS, which
    # is the unknown-as-yes defect one layer down. So the filter's failure is isolated
    # HERE and reported as its own state: the score stands, the verdict stands, and
    # `is_done` is withheld because conformance was never established.
    try:
        gate = review_gate(
            verdicts,
            target=os.path.dirname(os.path.abspath(design_md_path)) or ".",
            declared_experience=parsed["experience"],
            observed_experience=None,
            enforce_hard_filters=False,
            human_first=hf_value["filter"] if hf_value else None,
        )
        filters, gate_verdict, gate_reason, gate_done = (
            gate.hard_filters, gate.verdict, gate.reason, gate.is_done)
        result = gate.score_result if gate.score_result is not None \
            else score_review(verdicts)
    except Exception as exc:                  # noqa: BLE001 -- isolation is the point
        result = score_review(verdicts)
        filters = [{"criterion": "hard-filters", "passed": False, "severity": "",
                    "state": "unevaluated",
                    "observed": f"the hard filters could not run: "
                                f"{type(exc).__name__}: {exc}",
                    "recommendation": "this says nothing about the surface -- a filter "
                                      "failed, not the design. Fix the filter's input "
                                      "(usually a malformed .cdicf/installed.json)",
                    "detail": {}}]
        gate_verdict, gate_done = result.verdict, False
        gate_reason = (result.reason
                       + "; hard-filters UNEVALUATED -- a filter raised, so conformance "
                         "is unknown and `done` is withheld. The score and verdict are "
                         "unaffected: they never depended on the filters")

    # Keep the FLAT ScoreResult shape. GateResult.to_json() nests the score under
    # `score_result`, and the hook's deny path reads top-level `critical[]` with
    # criterion/observed/recommendation -- returning the nested shape would silently
    # empty the reason text on every BLOCK.
    # Inherited construction obligations. Run AFTER scoring and stored beside it,
    # never inside it: this axis is REPORTED, and it does not move the number.
    #
    # That is the CDIO-07 precedent applied deliberately rather than by habit. An
    # experience contract is reported and never scored so that adding the axis
    # cannot silently re-score every project's history, and the same argument
    # holds here with more force -- a capability's opinion arriving through an
    # inheritance boundary must not retroactively change what a design document
    # scored before that boundary existed. Widening what an instrument SEES and
    # widening what it may REFUSE are separate decisions, and only the first is
    # earned today.
    decisions = _attach_capability_decisions(parsed)

    # `text` is the whole file. It was carried this far because the adapter needs
    # the document's own words; it is dropped here because the PreToolUse hook
    # reads this JSON and a copy of the file in it is pure weight.
    public_parsed = {k: v for k, v in parsed.items() if k != "text"}

    out = result.to_json()
    out["verdict"] = gate_verdict
    out["reason"] = gate_reason
    out["is_done"] = gate_done             # any failed OR unevaluated filter withholds it
    out["hard_filters"] = filters
    out["design_md"] = design_md_path
    out["parsed"] = public_parsed
    out["experience_state"] = "unassessed" if parsed["experience"] is None else "declared"
    if hf_value is not None:
        out["value_state"] = hf_value["state"]
        out["value_problems"] = list(hf_value["problems"])
        if hf_value["warnings"]:
            out["value_warnings"] = list(hf_value["warnings"])
    if hf_fault is not None:
        out["value_unevaluated"] = hf_fault
    # THREE states, not two. "nothing claimed this artifact" and "a capability
    # was asked and declined" are different facts about this document, and only
    # the second one means somebody looked. Collapsing them would turn a
    # capability that never ran into a capability that approved.
    out["capability_decisions"] = decisions
    _attach_motion_guidance(out, parsed, surface, design_md_path)
    statuses = {d.get("status") for d in decisions.values()}
    if not decisions:
        out["capability_state"] = "unassessed"
    elif "invoked" in statuses:
        out["capability_state"] = "inherited"
    elif statuses == {"not_callable"}:
        out["capability_state"] = "not_applicable"
    else:
        # A capability CLAIMED this artifact and could not be reached -- a broken
        # adapter, an unresolvable entrypoint, a capability that raised.
        #
        # This branch exists because the mutation drill found its absence. The
        # first version had three states and an `else: inherited`, so severing
        # the design adapter left the gate reporting `inherited` while nothing
        # had been invoked at all -- a broken capability wearing the word for a
        # working one. Every ordinary test stayed green, because every ordinary
        # test had a working adapter.
        #
        # "reached and declined" and "could not be reached" are different facts
        # about this document and they need different fixes, so they get
        # different words. Collapsing them is how an outage reads as health.
        out["capability_state"] = "unresolved"
    return out


def _render(out: dict) -> str:
    lines = [f"design_gate: {out['verdict']}  (score={out.get('score')})",
             f"  design.md: {out.get('design_md')}",
             f"  reason:    {out.get('reason')}"]
    state = out.get("experience_state")
    if state == "unassessed":
        # Reported, never scored. Silence here would be the absence-reads-as-health
        # defect: nobody would ever learn the contract was missing.
        lines.append("  experience: unassessed -- no CDIO-07 contract declared "
                     "(not a finding; declare one to make behaviour refusable)")
    elif state == "declared":
        lines.append("  experience: declared -- CDIO-07 contract present")
    vstate = out.get("value_state")
    if vstate is not None:
        probs = out.get("value_problems") or []
        lines.append(f"  value:      {vstate} -- human-first value contract"
                     + (f": {'; '.join(probs)}" if probs else "")
                     + (f" [warnings: {'; '.join(out['value_warnings'])}]"
                        if out.get("value_warnings") else "")
                     + " (reported, never scored)")
    if out.get("value_unevaluated"):
        lines.append(f"  value:      unevaluated -- the value check raised "
                     f"{out['value_unevaluated']}; the rest of the review is unaffected")
    cap_state = out.get("capability_state")
    if cap_state == "not_applicable":
        # The reason travels. A document that was CONSIDERED and left alone is
        # different evidence from one nobody ever looked at, and the difference is
        # only visible if the decline says why.
        for cid, d in (out.get("capability_decisions") or {}).items():
            lines.append(f"  capability: {cid} considered, not applicable "
                         f"-- {d.get('note', 'no reason given')}")
    elif cap_state == "inherited":
        for cid, d in (out.get("capability_decisions") or {}).items():
            lines.append(f"  capability: {cid} -> {d.get('status')} "
                         f"({d.get('selected_because') or 'no basis given'})")
    elif cap_state == "unresolved":
        # Loud on purpose. This is the one capability state that IS a defect --
        # something claimed this artifact and could not be reached -- and it is
        # also the state most easily mistaken for a pass, because the design
        # review around it succeeded perfectly well.
        for cid, d in (out.get("capability_decisions") or {}).items():
            lines.append(f"  capability: {cid} claimed this document and could "
                         f"NOT be reached -- {d.get('note', 'no reason given')}")
        lines.append("             -> this says nothing about the design: a "
                     "capability is broken, not the document")
    elif cap_state == "unassessed":
        lines.append("  capability: unassessed -- no capability claims the "
                     "`design_md` artifact kind (not a finding)")
    mg = out.get("motion_guidance")
    if mg:
        ids = ", ".join(p["id"] for p in mg.get("patterns") or []) or "none"
        lines.append(f"  motion:     {mg.get('state')} [{ids}] -- {mg.get('reason')}")
    for sev in ("critical", "major", "minor"):
        for f in out.get(sev, []) or []:
            lines.append(f"  [{sev.upper():8}] {f['criterion']}: {f['observed']}")
            if f.get("recommendation"):
                lines.append(f"             -> {f['recommendation']}")
    for f in out.get("passed", []) or []:
        lines.append(f"  [PASS    ] {f['criterion']}: {f['observed']}")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="CDIO-06 anti-slop design gate")
    ap.add_argument("design_md", help="path to the project's DESIGN.md")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    ap.add_argument("--emit-context", action="store_true",
                    help="emit the CDICF selector project context derived from this "
                         "DESIGN.md, instead of running the gate")
    ap.add_argument("--out", metavar="FILE",
                    help="write the emitted context to FILE as UTF-8 without a BOM. "
                         "Prefer this over a shell redirect on Windows: PowerShell's "
                         "`>` and `Out-File -Encoding utf8` both prepend a BOM, and a "
                         "BOM'd context is a file the consumer cannot parse")
    ap.add_argument("--surface", metavar="PATH",
                    help="the visual surface being written; adds `motion_guidance` "
                         "(contract-aware motion patterns, or why none) to the output")
    args = ap.parse_args(argv)

    if args.emit_context:
        # The whole path is fail-open, WRITING INCLUDED. An unwritable --out is an
        # operator's path mistake; raising would exit 1, which this tool's own exit
        # table means REVISE, so a CI wrapper reading the code could not tell a bad
        # output directory from a failing design.
        try:
            payload = emit_context(args.design_md)
        except (SkipGate, OSError, ValueError) as exc:
            payload = {"_derivation": {"source": args.design_md,
                                       "error": f"cannot read: {exc}"}}
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        if args.out:
            try:
                # newline="" + no BOM: the consumer is `selector.js --context`, and the
                # producer owning its own encoding is the only way the round trip does
                # not depend on which shell the operator happened to use.
                with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(text + "\n")
            except OSError as exc:
                print(f"context NOT written to {args.out}: {exc}")
                print(text)
                return 0
            print(f"context written: {args.out}")
        else:
            print(text)
        return 0

    try:
        out = design_gate(args.design_md, surface=args.surface)
    except Exception as exc:                      # noqa: BLE001 -- fail-open is the contract
        out = _skip(args.design_md,
                    f"gate error, standing down (fail-open): {exc}")

    print(json.dumps(out, indent=2, ensure_ascii=False) if args.json else _render(out))

    # ABSTAIN maps to 0 for the same reason SKIP does: we have nothing to say about
    # this surface, and refusing a write because the gate had no evidence would make
    # silence a refusal. It is listed EXPLICITLY rather than riding the default --
    # `.get(verdict, 0)` turned every unrecognised verdict into ALLOW without a word,
    # which is the unknown-becomes-favourable pattern this gate exists to refuse. The
    # done-claim is withheld in the JSON regardless (`is_done` is False on ABSTAIN),
    # so allowing the write never launders into calling it complete.
    codes = {"APPROVE": 0, "SKIP": 0, "ABSTAIN": 0, "REVISE": 1, "BLOCK": 2}
    if out["verdict"] not in codes:
        # Still fail-open -- a broken gate must not block real work -- but never
        # silently. An unrecognised verdict means this table and the scorer have
        # drifted apart, and the exit code alone could never reveal it.
        print(f"design_gate: unrecognised verdict {out['verdict']!r} -- allowing the "
              f"write (fail-open) but this exit table is out of date",
              file=sys.stderr)
        return 0
    return codes[out["verdict"]]


if __name__ == "__main__":
    raise SystemExit(main())
