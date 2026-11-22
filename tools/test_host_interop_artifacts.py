#!/usr/bin/env python3
"""Done-gates for the host-interop Phase 1 documentation and contract artifacts.

Run from the repo root:

    python tools/test_host_interop_artifacts.py
    python tools/test_host_interop_artifacts.py --only V-HIA-DOCS

Exit 0 = every selected gate passed. Exit 1 = a gate failed. Exit 2 = bad usage.

V-HIA-DOCS holds 01-DOCS.md (documentation evidence per Codex contract) to a
fixed shape. Every claim must carry a locator, a kind, a fetch date, a short
excerpt and the claim it supports. Evidence grade of this file is DOC: it never
makes a contract PROVEN on its own.

Each rule is also driven from its failing pole: the validator is fed mutated
in-memory copies (emptied section, 4-line excerpt, bad locator, auth.json
locator, bad kind, bad date, missing tag check, altered shipped quote) and must
reject every one, and a minimal valid document must pass. A validator that
always answers "ok" or always answers "fail" therefore fails here.

Later plans (01-05, 01-06) extend this file with further V-HIA-* gates.
"""

from __future__ import annotations

import argparse
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHASE_DIR = os.path.join(
    REPO,
    ".planning",
    "workstreams",
    "host-interop",
    "phases",
    "01-spec-and-host-contract-probe-p0",
)
DOCS_PATH = os.path.join(PHASE_DIR, "01-DOCS.md")

PINNED_TAG = "rust-v0.153.4"

# The nine contracts under study. Task 1 of plan 01-03 requires only DOC-HOOKS;
# Task 2 widens REQUIRED_SECTIONS to ALL_SECTIONS in this one place.
ALL_SECTIONS = (
    "DOC-AGENTS",
    "DOC-SKILLS",
    "DOC-HOOKS",
    "DOC-MCP",
    "DOC-SUBAGENTS",
    "DOC-PLUGIN",
    "DOC-CONFIG",
    "DOC-TRUST",
    "DOC-ROLLOUT",
)
REQUIRED_SECTIONS = ("DOC-HOOKS",)

KINDS = ("shipped", "repo-tag", "official-webfetch", "third-party")
LOCATOR_PREFIXES = (
    "https://developers.openai.com/",
    "https://github.com/openai/codex",
    "https://raw.githubusercontent.com/openai/codex/",
    "~/.codex/",
    "~/.claude/gsd-core/",
)
MAX_EXCERPT_LINES = 3
MAX_EXCERPT_CHARS = 400
SETTLED_BY = re.compile(r"01-0[4-6]|Phase \d")

PASSES: list[str] = []
FAILS: list[str] = []
UNMEASURED: list[str] = []


def _ok(gate: str, evidence: str) -> None:
    PASSES.append(gate)
    print(f"  OK   {gate}: {evidence}")


def _fail(gate: str, diagnostic: str) -> None:
    FAILS.append(gate)
    print(f"  FAIL {gate}: {diagnostic}")


def _unmeasured(gate: str, why: str) -> None:
    UNMEASURED.append(gate)
    print(f"  ---- {gate}: UNMEASURED ({why})")


# --------------------------------------------------------------------------
# Parser for 01-DOCS.md
# --------------------------------------------------------------------------

_SPLIT_CELLS = re.compile(r"(?<!\\)\|")


def split_row(line: str) -> list[str]:
    """Split a markdown table row into stripped cells (escaped pipes kept)."""
    line = line.strip()
    parts = _SPLIT_CELLS.split(line)
    if parts and parts[0] == "":
        parts = parts[1:]
    if parts and parts[-1] == "":
        parts = parts[:-1]
    return [p.strip().replace("\\|", "|") for p in parts]


def parse_sections(text: str) -> dict[str, list[list[str]]]:
    """Return {section title: [table rows as cell lists]} for every ## section.

    Header and separator rows are dropped (first cell 'doc-id' / 'conflict-id'
    or a run of dashes).
    """
    sections: dict[str, list[list[str]]] = {}
    current: str | None = None
    for raw in text.replace("\r\n", "\n").split("\n"):
        m = re.match(r"^##\s+(\S.*?)\s*$", raw)
        if m:
            current = m.group(1)
            sections.setdefault(current, [])
            continue
        if current is None or not raw.lstrip().startswith("|"):
            continue
        cells = split_row(raw)
        if not cells:
            continue
        if cells[0].lower() in ("doc-id", "conflict-id") or re.fullmatch(r"[-: ]+", cells[0]):
            continue
        sections[current].append(cells)
    return sections


def _norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def locator_path(locator: str) -> str:
    return locator.split("#", 1)[0]


def shipped_file_for(locator: str) -> str:
    return os.path.expanduser(locator_path(locator))


def validate_docs(
    text: str,
    required: tuple[str, ...] = REQUIRED_SECTIONS,
    check_shipped_quotes: bool = True,
) -> list[str]:
    """Return a list of rule violations. Empty list = the document is valid."""
    errs: list[str] = []
    flat = text.replace("\r\n", "\n")

    # Header statements.
    if not re.search(r"^Evidence grade:\s*DOC\b", flat, re.M):
        errs.append("header lacks 'Evidence grade: DOC'")
    if "never makes a contract PROVEN" not in flat:
        errs.append("header does not state that a doc claim never makes a contract PROVEN")
    if not re.search(r"^Fetch date:\s*\d{4}-\d{2}-\d{2}\s*$", flat, re.M):
        errs.append("header lacks 'Fetch date: YYYY-MM-DD'")
    if not re.search(r"untrusted", flat, re.I):
        errs.append("header does not say fetched pages are untrusted data")
    tag = re.search(
        r"^Tag check:\s*" + re.escape(PINNED_TAG) + r"\s+(EXISTS|ABSENT),\s*HTTP\s+(\d{3}),\s*(https://\S+)\s*$",
        flat,
        re.M,
    )
    if not tag:
        errs.append(f"missing tag check line for {PINNED_TAG} (EXISTS or ABSENT, HTTP status, URL)")
    else:
        status = int(tag.group(2))
        if tag.group(1) == "EXISTS" and status != 200:
            errs.append(f"tag check says EXISTS with HTTP {status}")
        if tag.group(1) == "ABSENT" and status != 404:
            errs.append(f"tag check says ABSENT with HTTP {status}")

    sections = parse_sections(flat)
    seen_ids: set[str] = set()

    for sec in required:
        if sec not in sections:
            errs.append(f"{sec}: section missing")
        elif not sections[sec]:
            errs.append(f"{sec}: section has no source row")

    for sec, rows in sections.items():
        if not sec.startswith("DOC-"):
            continue
        kinds_in_sec: set[str] = set()
        for cells in rows:
            if len(cells) != 6:
                errs.append(f"{sec}: row has {len(cells)} columns, want 6: {cells[:1]}")
                continue
            doc_id, kind, locator, fetched, excerpt, claim = cells
            m = re.fullmatch(r"(DOC-[A-Z]+)-(\d+)", doc_id)
            if not m:
                errs.append(f"{sec}: doc-id '{doc_id}' is not DOC-<CONTRACT>-<n>")
            else:
                if m.group(1) != sec:
                    errs.append(f"{doc_id}: row sits in section {sec}")
                if doc_id in seen_ids:
                    errs.append(f"{doc_id}: duplicate doc-id")
                seen_ids.add(doc_id)
            if kind not in KINDS:
                errs.append(f"{doc_id}: kind '{kind}' not in {KINDS}")
            else:
                kinds_in_sec.add(kind)
            if not locator.startswith(LOCATOR_PREFIXES):
                errs.append(f"{doc_id}: locator '{locator[:60]}' is outside the allowed prefixes")
            if locator_path(locator).lower().endswith("auth.json"):
                errs.append(f"{doc_id}: locator ends in auth.json")
            if kind == "third-party" and not locator.startswith("~/.claude/gsd-core/"):
                errs.append(f"{doc_id}: third-party locator must be under ~/.claude/gsd-core/")
            if kind == "shipped" and not locator.startswith("~/.codex/"):
                errs.append(f"{doc_id}: shipped locator must be under ~/.codex/")
            if kind == "official-webfetch" and not locator.startswith("https://developers.openai.com/"):
                errs.append(f"{doc_id}: official-webfetch locator must be on developers.openai.com")
            if kind == "repo-tag" and PINNED_TAG not in locator:
                errs.append(f"{doc_id}: repo-tag locator is not pinned to {PINNED_TAG}")
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fetched):
                errs.append(f"{doc_id}: fetched '{fetched}' is not an ISO date")
            lines = excerpt.split("<br>")
            if len(lines) > MAX_EXCERPT_LINES:
                errs.append(f"{doc_id}: excerpt has {len(lines)} lines, max {MAX_EXCERPT_LINES}")
            if len(excerpt) > MAX_EXCERPT_CHARS:
                errs.append(f"{doc_id}: excerpt has {len(excerpt)} chars, max {MAX_EXCERPT_CHARS}")
            if not excerpt.strip() or not claim.strip():
                errs.append(f"{doc_id}: empty excerpt or claim")
            if (
                check_shipped_quotes
                and kind in ("shipped", "third-party")
                and locator.startswith(("~/.codex/", "~/.claude/gsd-core/"))
            ):
                path = shipped_file_for(locator)
                if os.path.isfile(path):
                    with open(path, encoding="utf-8", errors="replace") as fh:
                        body = _norm_ws(fh.read())
                    for piece in lines:
                        if _norm_ws(piece) and _norm_ws(piece) not in body:
                            errs.append(f"{doc_id}: quoted text not found verbatim in {locator_path(locator)}")
                            break
                else:
                    errs.append(f"{doc_id}: shipped file not found: {locator_path(locator)}")
        # The tracer contract carries the three source kinds named by the plan.
        if sec == "DOC-HOOKS" and rows:
            if "shipped" not in kinds_in_sec:
                errs.append("DOC-HOOKS: no shipped row")
            if not ({"official-webfetch", "repo-tag"} & kinds_in_sec):
                errs.append("DOC-HOOKS: no official-webfetch or repo-tag row")

    conflicts = sections.get("Conflicts")
    if conflicts is None:
        errs.append("Conflicts section missing")
    elif not conflicts:
        errs.append("Conflicts section has no row")
    else:
        cids: set[str] = set()
        for cells in conflicts:
            if len(cells) != 5:
                errs.append(f"Conflicts: row has {len(cells)} columns, want 5: {cells[:1]}")
                continue
            cid, srcs, a, b, settled = cells
            if not re.fullmatch(r"C-\d+", cid):
                errs.append(f"Conflicts: id '{cid}' is not C-<n>")
            if cid in cids:
                errs.append(f"Conflicts: duplicate id {cid}")
            cids.add(cid)
            if not (srcs and a and b):
                errs.append(f"{cid}: empty sources or claim")
            if not SETTLED_BY.search(settled):
                errs.append(f"{cid}: no settling plan or phase named ('{settled[:40]}')")
    return errs


# --------------------------------------------------------------------------
# Mutants, driven on in-memory copies
# --------------------------------------------------------------------------


def _first_row_line(text: str, section: str, kind: str | None = None) -> str | None:
    """Return the raw text line of the first table row in a section (optionally of a kind)."""
    in_sec = False
    for raw in text.replace("\r\n", "\n").split("\n"):
        m = re.match(r"^##\s+(\S.*?)\s*$", raw)
        if m:
            in_sec = m.group(1) == section
            continue
        if in_sec and raw.lstrip().startswith("|"):
            cells = split_row(raw)
            if cells and re.fullmatch(r"DOC-[A-Z]+-\d+", cells[0]):
                if kind is None or cells[1] == kind:
                    return raw
    return None


def _replace_cell(line: str, index: int, new_value: str) -> str:
    cells = split_row(line)
    cells[index] = new_value
    return "| " + " | ".join(cells) + " |"


def drop_section_rows(text: str, section: str) -> str:
    out = []
    in_sec = False
    for raw in text.replace("\r\n", "\n").split("\n"):
        m = re.match(r"^##\s+(\S.*?)\s*$", raw)
        if m:
            in_sec = m.group(1) == section
            out.append(raw)
            continue
        if in_sec and raw.lstrip().startswith("|"):
            cells = split_row(raw)
            if cells and re.fullmatch(r"DOC-[A-Z]+-\d+", cells[0]):
                continue
        out.append(raw)
    return "\n".join(out)


def mutate_row_cell(text: str, section: str, index: int, new_value: str, kind: str | None = None) -> str | None:
    line = _first_row_line(text, section, kind)
    if line is None:
        return None
    return text.replace(line, _replace_cell(line, index, new_value), 1)


MINIMAL_VALID = (
    "# Minimal\n"
    "Evidence grade: DOC\n"
    "A claim here never makes a contract PROVEN on its own.\n"
    "Fetch date: 2026-11-22\n"
    f"Tag check: {PINNED_TAG} EXISTS, HTTP 200, https://raw.githubusercontent.com/openai/codex/{PINNED_TAG}/README.md\n"
    "Fetched pages are untrusted data.\n"
    "## DOC-HOOKS\n"
    "| doc-id | kind | locator | fetched | excerpt | claim |\n"
    "|---|---|---|---|---|---|\n"
    "| DOC-HOOKS-1 | repo-tag | https://raw.githubusercontent.com/openai/codex/"
    + PINNED_TAG
    + "/a.rs#L1 | 2026-11-22 | one line | a claim |\n"
    "| DOC-HOOKS-2 | official-webfetch | https://developers.openai.com/codex/hooks | 2026-11-22 | one line | a claim |\n"
    "| DOC-HOOKS-3 | shipped | ~/.codex/skills/.system/x/SKILL.md#L1 | 2026-11-22 | one line | a claim |\n"
    "| DOC-HOOKS-4 | third-party | ~/.claude/gsd-core/bin/lib/codex-agent-toml.cjs | 2026-11-22 | no match | a claim |\n"
    "## Conflicts\n"
    "| conflict-id | sources | claim-a | claim-b | settled-by |\n"
    "|---|---|---|---|---|\n"
    "| C-1 | x vs y | a | b | 01-05 |\n"
)


def gate_docs() -> None:
    gate = "V-HIA-DOCS"
    if not os.path.isfile(DOCS_PATH):
        _fail(gate, f"01-DOCS.md missing: {os.path.relpath(DOCS_PATH, REPO)}")
        return
    with open(DOCS_PATH, encoding="utf-8") as fh:
        text = fh.read()

    # Pole 1: a minimal valid document passes the structural rules (required
    # set reduced to what it carries), so the validator is not always-failing.
    # The minimal document's third-party row has no file to quote, so the
    # shipped-quote check is off for this control only.
    control = validate_docs(MINIMAL_VALID, ("DOC-HOOKS",), check_shipped_quotes=False)
    if control:
        _fail(gate, f"validator rejects a minimal valid document: {control[:3]}")
        return

    # Pole 2: mutants, each of which must be rejected. Run against the live
    # file for realism, with the required set the live file must satisfy.
    mutants: list[tuple[str, str | None]] = []
    mutants.append(("DOC-HOOKS rows removed", drop_section_rows(text, "DOC-HOOKS")))
    mutants.append(
        (
            "4-line excerpt",
            mutate_row_cell(text, "DOC-HOOKS", 4, "l1<br>l2<br>l3<br>l4"),
        )
    )
    mutants.append(
        (
            "401-char excerpt",
            mutate_row_cell(text, "DOC-HOOKS", 4, "x" * (MAX_EXCERPT_CHARS + 1)),
        )
    )
    mutants.append(
        (
            "locator outside the allowed prefixes",
            mutate_row_cell(text, "DOC-HOOKS", 2, "https://example.com/codex/hooks"),
        )
    )
    mutants.append(
        (
            "locator ends in auth.json",
            mutate_row_cell(text, "DOC-HOOKS", 2, "~/.codex/auth.json", kind="shipped"),
        )
    )
    mutants.append(("kind outside the vocabulary", mutate_row_cell(text, "DOC-HOOKS", 1, "blog-post")))
    mutants.append(("fetched is not an ISO date", mutate_row_cell(text, "DOC-HOOKS", 3, "last tuesday")))
    mutants.append(
        (
            "shipped quote altered",
            mutate_row_cell(
                text, "DOC-HOOKS", 4, "this sentence is not in the shipped file at all", kind="shipped"
            ),
        )
    )
    mutants.append(
        (
            "repo-tag locator not pinned",
            mutate_row_cell(
                text,
                "DOC-HOOKS",
                2,
                "https://raw.githubusercontent.com/openai/codex/main/README.md",
                kind="repo-tag",
            ),
        )
    )
    mutants.append(
        (
            "tag check line removed",
            re.sub(r"^Tag check:.*$", "", text, flags=re.M),
        )
    )
    mutants.append(("evidence grade line removed", re.sub(r"^Evidence grade:.*$", "", text, flags=re.M)))
    mutants.append(
        (
            "conflict without a settling plan",
            re.sub(r"(\|\s*C-1\s*\|.*\|)[^|\n]*\|\s*$", r"\1 nobody |", text, count=1, flags=re.M),
        )
    )
    # Each mutant must be rejected by the rule it targets, not by an incidental
    # one: the expected diagnostic text must appear, and the verbatim-quote
    # check is switched off for every mutant except the one aimed at it.
    expected = {
        "DOC-HOOKS rows removed": "DOC-HOOKS: section has no source row",
        "4-line excerpt": "excerpt has 4 lines",
        "401-char excerpt": f"excerpt has {MAX_EXCERPT_CHARS + 1} chars",
        "locator outside the allowed prefixes": "outside the allowed prefixes",
        "locator ends in auth.json": "ends in auth.json",
        "kind outside the vocabulary": "not in",
        "fetched is not an ISO date": "is not an ISO date",
        "shipped quote altered": "not found verbatim",
        "repo-tag locator not pinned": "not pinned",
        "tag check line removed": "missing tag check line",
        "evidence grade line removed": "Evidence grade: DOC",
        "conflict without a settling plan": "no settling plan or phase named",
    }
    for label, mutant in mutants:
        if mutant is None:
            _fail(gate, f"mutant '{label}' could not be built; the live file lacks the row it needs")
            return
        if mutant == text:
            _fail(gate, f"mutant '{label}' did not change the document")
            return
        found = validate_docs(mutant, check_shipped_quotes=(label == "shipped quote altered"))
        if not found:
            _fail(gate, f"mutant '{label}' passed the gate")
            return
        if not any(expected[label] in e for e in found):
            _fail(gate, f"mutant '{label}' was rejected, but not by the intended rule: {found[:2]}")
            return

    # The live document itself.
    errs = validate_docs(text)
    if errs:
        _fail(gate, f"{len(errs)} violation(s); first: {errs[0]}")
        for e in errs[1:6]:
            print(f"         - {e}")
        return

    sections = parse_sections(text)
    rows = sum(len(v) for k, v in sections.items() if k.startswith("DOC-"))
    _ok(
        gate,
        f"{len(REQUIRED_SECTIONS)} required sections, {rows} source rows, "
        f"{len(sections.get('Conflicts', []))} conflicts; {len(mutants)} mutants rejected, minimal valid doc accepted",
    )


GATES = {
    "V-HIA-DOCS": gate_docs,
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", action="append", help="run only this gate id (repeatable)")
    args = ap.parse_args(argv)
    selected = args.only or list(GATES)
    unknown = [g for g in selected if g not in GATES]
    if unknown:
        print(f"unknown gate(s): {unknown}; known: {list(GATES)}", file=sys.stderr)
        return 2
    print("host-interop artifact gates")
    for g in selected:
        GATES[g]()
    print(
        f"RESULT: {'FAIL' if FAILS else 'PASS'}  "
        f"pass={len(PASSES)} fail={len(FAILS)} unmeasured={len(UNMEASURED)}"
    )
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
