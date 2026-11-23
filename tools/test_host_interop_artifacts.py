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
REQUIRED_SECTIONS = ALL_SECTIONS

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


# --------------------------------------------------------------------------
# V-HIA-CONTRACTS: 01-CODEX-CONTRACTS.md (plan 01-05)
#
# Every contract row is PROVEN or UNKNOWN. A PROVEN row must rest on a probe
# row (HIP-*, MOCK-*, CCR-*) that the committed reports resolve and whose own
# verdict discriminates; docs alone never make a contract PROVEN.
# --------------------------------------------------------------------------

CONTRACTS_PATH = os.path.join(PHASE_DIR, "01-CODEX-CONTRACTS.md")
PROBE_REPORTS = ("01-probe-codex.json", "01-probe-codex-mock.json", "01-probe-ccr.json")
CONTRACT_COLS = (
    "id",
    "question",
    "answer",
    "verdict",
    "probe evidence",
    "doc evidence",
    "settles in",
    "architecture row",
)
REQUIRED_CONTRACTS = (
    "AGENTS-LOOKUP",
    "AGENTS-OVERRIDE",
    "AGENTS-BUDGET",
    "AGENTS-FALLBACK",
    "SKILLS-DIR",
    "SKILL-FORMAT",
    "SKILL-DISCLOSURE",
    "HOOKS-CONFIG",
    "HOOKS-EVENTS",
    "HOOK-POSTTOOLUSE-REPLACE",
    "HOOKS-TRUST",
    "MCP-CONFIG",
    "SUBAGENTS",
    "PLUGIN",
    "CODEX-HOME",
    "CONFIG-OVERRIDE",
    "FEATURES",
    "ROLLOUT-TOKENS",
    "TRUST",
    "NOHOST-ATTACH",
    "NOHOST-PIXELGC",
    "NOHOST-SECTIONS",
    "CLAUDE-CCR-MODE",
)
# Contract ids that ask a STATE question ("which keys / roots / mode"), the only
# ones an OBSERVED probe row may carry to PROVEN. A behaviour question never.
STATE_QUESTION_IDS = frozenset({"SKILLS-DIR", "PLUGIN", "ROLLOUT-TOKENS", "CLAUDE-CCR-MODE"})
DECISIVE_VERDICTS = ("PROVEN", "REFUTED")
MAPPING_ENFORCED = True  # architecture mapping + conflicts status (plan 01-05 Task 2)
TARGETS = ("certify-candidate", "SHADOW", "OFF", "measure")
SETTLED_BY_OK = ("PROVEN", "REFUTED", "OBSERVED")
SETTLES_TOKEN = re.compile(r"^(P[2-7]|P1 \(01-06\)|OFF-no-host-API)$")
PROBE_TOKEN = re.compile(r"^(HIP|MOCK|CCR)-[A-Za-z0-9_.-]+$")
MOCK_PHRASE = "request-plane (mock provider)"
ARCH_ROWS = (
    "Instruction linking / kernel",
    "Lean skill/agent listing",
    "Context page faults",
    "Tool output projection",
    "Token accounting / receipts",
    "Attachment projection, Pixel GC, sections",
    "Subagent optimization",
)
NOHOST_CITES = ("HIP-HELP-TREE", "HIP-APPSERVER-SCHEMA", "HIP-FEATURES", "HIP-BINARY-LITERALS")


def _split_ids(cell: str) -> list[str]:
    return [t for t in re.split(r"[,\s]+", cell.strip()) if t and t not in ("-", "none")]


def load_probe_verdicts(base: str = PHASE_DIR) -> dict[str, str]:
    """id -> verdict over every committed probe report (a missing one adds none)."""
    import json

    out: dict[str, str] = {}
    for name in PROBE_REPORTS:
        path = os.path.join(base, name)
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        for row in data.get("rows", []):
            out[str(row.get("id"))] = str(row.get("verdict"))
    return out


def load_doc_ids(text: str) -> set[str]:
    ids: set[str] = set()
    for title, rows in parse_sections(text).items():
        if title.startswith("DOC-"):
            ids.update(r[0] for r in rows if r and r[0].startswith("DOC-"))
    return ids


def load_conflict_ids(text: str) -> list[str]:
    return [r[0] for r in parse_sections(text).get("Conflicts", []) if r and re.fullmatch(r"C-\d+", r[0])]


def contract_rows(text: str) -> list[list[str]]:
    secs = parse_sections(text)
    rows: list[list[str]] = []
    for title in ("Host: Codex", "Host: Claude Code"):
        rows.extend(r for r in secs.get(title, []) if r and r[0] != "id")
    return rows


def set_cell(text: str, row_id: str, col: int, value: str) -> str | None:
    """Return text with cell `col` of the first table row whose first cell is row_id replaced."""
    out: list[str] = []
    done = False
    for raw in text.split("\n"):
        if not done and raw.lstrip().startswith("|"):
            cells = split_row(raw)
            if cells and cells[0] == row_id and len(cells) > col:
                cells[col] = value
                raw = "| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |"
                done = True
        out.append(raw)
    return "\n".join(out) if done else None


def drop_row(text: str, row_id: str) -> str | None:
    out: list[str] = []
    done = False
    for raw in text.split("\n"):
        if not done and raw.lstrip().startswith("|"):
            cells = split_row(raw)
            if cells and cells[0] == row_id:
                done = True
                continue
        out.append(raw)
    return "\n".join(out) if done else None


def validate_contracts(
    text: str,
    probe: dict[str, str],
    doc_ids: set[str],
    required: tuple[str, ...] = REQUIRED_CONTRACTS,
    state_ids: frozenset[str] = STATE_QUESTION_IDS,
) -> list[str]:
    errs: list[str] = []
    header = [split_row(l) for l in text.split("\n") if l.lstrip().startswith("| id ")]
    if not header or tuple(c.lower() for c in header[0]) != CONTRACT_COLS:
        errs.append(f"contract table header is not {CONTRACT_COLS}")
    rows = contract_rows(text)
    seen: dict[str, int] = {}
    for cells in rows:
        cid = cells[0] if cells else "?"
        seen[cid] = seen.get(cid, 0) + 1
        if len(cells) != len(CONTRACT_COLS):
            errs.append(f"{cid}: row has {len(cells)} cells, expected {len(CONTRACT_COLS)}")
            continue
        _, _question, answer, verdict, pe, de, settles, arch = cells
        if verdict not in ("PROVEN", "UNKNOWN"):
            errs.append(f"{cid}: verdict {verdict!r} is not PROVEN or UNKNOWN")
            continue
        probes = _split_ids(pe)
        docs = _split_ids(de)
        for p in probes:
            if not PROBE_TOKEN.match(p) or p not in probe:
                errs.append(f"{cid}: probe id {p} does not resolve in the committed reports")
        for d in docs:
            if d not in doc_ids:
                errs.append(f"{cid}: doc id {d} does not resolve in 01-DOCS.md")
        for a in [t.strip() for t in arch.split(";") if t.strip()]:
            if a != "none" and a not in ARCH_ROWS:
                errs.append(f"{cid}: architecture row {a!r} is not one of the seven ROADMAP rows")
        if not arch.strip():
            errs.append(f"{cid}: architecture row is empty (use 'none')")
        tokens = [t.strip() for t in settles.split(";") if t.strip() and t.strip() != "none"]
        for t in tokens:
            if not SETTLES_TOKEN.match(t):
                errs.append(f"{cid}: settles in value {t!r} is not P2-P7, P1 (01-06) or OFF-no-host-API")
        if verdict == "PROVEN":
            if not probes:
                errs.append(f"{cid}: PROVEN with no probe row (docs alone cannot prove a contract)")
            else:
                dec = probes[0]
                dv = probe.get(dec)
                ok = dv in DECISIVE_VERDICTS or (dv == "OBSERVED" and cid in state_ids)
                if not ok:
                    errs.append(f"{cid}: PROVEN but decisive probe row {dec} is {dv}")
                if dec not in answer:
                    errs.append(f"{cid}: answer does not name its decisive probe row {dec}")
            if not re.match(r"^(Yes|No):", answer):
                errs.append(f"{cid}: PROVEN answer must start with 'Yes:' or 'No:'")
            if any(p.startswith("MOCK-") for p in probes):
                if MOCK_PHRASE not in answer:
                    errs.append(f"{cid}: mock-plane evidence but the answer lacks '{MOCK_PHRASE}'")
                if "P4" not in tokens:
                    errs.append(f"{cid}: mock-plane evidence must name P4 in settles in")
        else:
            if not tokens:
                errs.append(f"{cid}: UNKNOWN row has an empty settles in value")
            if not answer.startswith("UNKNOWN:") or len(answer) < 25:
                errs.append(f"{cid}: UNKNOWN answer must start 'UNKNOWN:' and give the reason")
        if cid.startswith("NOHOST-"):
            if verdict != "UNKNOWN" or tokens != ["OFF-no-host-API"]:
                errs.append(f"{cid}: NOHOST row must be UNKNOWN with settles in OFF-no-host-API")
            for need in NOHOST_CITES:
                if need not in probes:
                    errs.append(f"{cid}: NOHOST row lacks the scanned-surface citation {need}")
        if cid == "HOOK-POSTTOOLUSE-REPLACE" and verdict == "PROVEN" and probes[:1] != ["MOCK-HOOK-POSTTOOLUSE"]:
            errs.append(f"{cid}: PROVEN requires MOCK-HOOK-POSTTOOLUSE as the decisive row")
    for rid in required:
        n = seen.get(rid, 0)
        if n == 0:
            errs.append(f"missing required contract id {rid}")
        elif n > 1:
            errs.append(f"contract id {rid} appears {n} times")
    return errs


def validate_mapping(text: str, probe: dict[str, str]) -> list[str]:
    """Architecture mapping: exactly the seven ROADMAP rows, each capped by its weakest contract."""
    errs: list[str] = []
    idx = {r[0]: (r[3], r[2]) for r in contract_rows(text) if len(r) == len(CONTRACT_COLS)}
    rows = [r for r in parse_sections(text).get("Architecture mapping", []) if r and r[0] != "architecture row"]
    if sorted(r[0] for r in rows) != sorted(ARCH_ROWS):
        errs.append("Architecture mapping must hold exactly the seven ROADMAP capability rows")
    for r in rows:
        if len(r) != 4:
            errs.append(f"{r[0]}: mapping row has {len(r)} cells, expected 4")
            continue
        name, deps, target, why = r
        if target not in TARGETS:
            errs.append(f"{name}: target {target!r} is not one of {TARGETS}")
        dl = _split_ids(deps)
        if not dl:
            errs.append(f"{name}: no contract dependency named")
        for d in dl:
            if d not in idx:
                errs.append(f"{name}: dependency {d} is not a contract row")
        unknown = [d for d in dl if idx.get(d, ("UNKNOWN", ""))[0] != "PROVEN"]
        if unknown and target == "certify-candidate":
            errs.append(f"{name}: certify-candidate but depends on non-PROVEN contract(s) {unknown}")
        if any(d.startswith("NOHOST-") for d in dl) and target != "OFF":
            errs.append(f"{name}: depends on a NOHOST contract so the target must be OFF")
        if name == "Tool output projection" and target == "certify-candidate":
            v, a = idx.get("HOOK-POSTTOOLUSE-REPLACE", ("UNKNOWN", ""))
            if not (v == "PROVEN" and a.startswith("Yes:")):
                errs.append(
                    "Tool output projection: certify-candidate requires HOOK-POSTTOOLUSE-REPLACE PROVEN with Yes:"
                )
        if not why.strip():
            errs.append(f"{name}: mapping row gives no reason")
    return errs


def validate_conflicts(text: str, probe: dict[str, str], conflict_ids: list[str]) -> list[str]:
    errs: list[str] = []
    rows = {r[0]: r for r in parse_sections(text).get("Conflicts status", []) if r}
    for cid in conflict_ids:
        r = rows.get(cid)
        if r is None:
            errs.append(f"missing conflict {cid} in the Conflicts status table")
            continue
        if len(r) < 3:
            errs.append(f"{cid}: status row needs conflict-id, status and note")
            continue
        m = re.match(r"^settled-by (\S+)$", r[1])
        if m:
            v = probe.get(m.group(1))
            if v not in SETTLED_BY_OK:
                errs.append(f"{cid}: settled-by {m.group(1)} resolves to {v}, not a discriminating or state row")
        elif not re.match(r"^open, settles in (P[2-7]|P1 \(01-06\))$", r[1]):
            errs.append(f"{cid}: status {r[1]!r} is neither 'settled-by <probe id>' nor 'open, settles in Pn'")
    return errs


def mapping_mutants(text: str, probe: dict[str, str]) -> list[tuple[str, str | None, dict[str, str], str]]:
    out: list[tuple[str, str | None, dict[str, str], str]] = []
    rep = "HOOK-POSTTOOLUSE-REPLACE"

    def chain(t: str | None, *edits: tuple[str, int, str]) -> str | None:
        for rid, col, val in edits:
            if t is None:
                return None
            t = set_cell(t, rid, col, val)
        return t

    out.append(
        (
            "(f) projection certify-candidate while the replace contract is UNKNOWN",
            chain(
                text,
                (rep, 3, "UNKNOWN"),
                (rep, 6, "P4"),
                (rep, 2, "UNKNOWN: mutated answer for the projection mutant"),
                ("Tool output projection", 2, "certify-candidate"),
            ),
            probe,
            "certify-candidate",
        )
    )
    out.append(
        (
            "(g) mock-plane PROVEN row without the request-plane phrase",
            chain(text, ("AGENTS-LOOKUP", 2, "Yes: MOCK-AGENTS-ORDER (PROVEN) the order was observed.")),
            probe,
            MOCK_PHRASE,
        )
    )
    out.append(("(h) NOHOST row made PROVEN", chain(text, ("NOHOST-ATTACH", 3, "PROVEN")), probe, "NOHOST row must be UNKNOWN"))
    out.append(
        (
            "(i) no-host-API capability row set to certify-candidate",
            chain(text, ("Attachment projection, Pixel GC, sections", 2, "certify-candidate")),
            probe,
            "certify-candidate",
        )
    )
    out.append(
        (
            "(j) projection certify-candidate on a proven NEGATIVE replace contract",
            chain(text, ("Tool output projection", 2, "certify-candidate")),
            probe,
            "with Yes:",
        )
    )
    out.append(("(k) a Conflicts row dropped from the status table", drop_row(text, "C-4"), probe, "missing conflict"))
    out.append(("(l) a mapping row dropped", drop_row(text, "Subagent optimization"), probe, "exactly the seven"))
    out.append(
        (
            "(m) OBSERVED decisive row on a behaviour question",
            chain(text, ("SUBAGENTS", 4, "MOCK-TOOLS-LIST, HIP-KEY-agents")),
            probe,
            "decisive probe row",
        )
    )
    out.append(
        (
            "(n) replace contract PROVEN on a non-decisive-for-it row",
            chain(text, (rep, 4, "HIP-KEY-hooks, MOCK-HOOK-POSTTOOLUSE")),
            probe,
            "requires MOCK-HOOK-POSTTOOLUSE as the decisive row",
        )
    )
    return out


def validate_all(text: str, probe: dict[str, str], doc_ids: set[str], conflict_ids: list[str]) -> list[str]:
    errs = validate_contracts(text, probe, doc_ids)
    if MAPPING_ENFORCED:
        errs += validate_mapping(text, probe)
        errs += validate_conflicts(text, probe, conflict_ids)
    return errs


def gate_contracts() -> None:
    gate = "V-HIA-CONTRACTS"
    if not os.path.isfile(CONTRACTS_PATH):
        _fail(gate, f"01-CODEX-CONTRACTS.md missing: {os.path.relpath(CONTRACTS_PATH, REPO)}")
        return
    with open(CONTRACTS_PATH, encoding="utf-8") as fh:
        text = fh.read()
    if not os.path.isfile(DOCS_PATH):
        _fail(gate, "01-DOCS.md missing, so DOC ids cannot resolve")
        return
    with open(DOCS_PATH, encoding="utf-8") as fh:
        docs_text = fh.read()
    probe = load_probe_verdicts()
    doc_ids = load_doc_ids(docs_text)
    conflict_ids = load_conflict_ids(docs_text)
    if not probe:
        _fail(gate, "no probe report could be loaded")
        return

    # Mutants: each is rejected by the rule it targets (diagnostic substring checked).
    mutants: list[tuple[str, str | None, dict[str, str], str]] = []
    base = "MCP-CONFIG"
    mutants.append(("(a) PROVEN citing only a DOC id", set_cell(text, base, 4, ""), probe, "no probe row"))
    mutants.append(
        (
            "(b) decisive probe row rewritten to INCONCLUSIVE",
            text,
            dict(probe, **{"HIP-MCP-CONFIG": "INCONCLUSIVE"}),
            "decisive probe row",
        )
    )
    mutants.append(
        (
            "(c) dangling probe id",
            text.replace("HIP-MCP-ADD-SHAPE", "HIP-NO-SUCH-ROW"),
            probe,
            "does not resolve",
        )
    )
    unk = set_cell(text, base, 3, "UNKNOWN")
    mutants.append(
        (
            "(d) UNKNOWN row with empty settles in",
            set_cell(unk, base, 6, "") if unk else None,
            probe,
            "empty settles in",
        )
    )
    mutants.append(("(e) required row deleted", drop_row(text, base), probe, "missing required"))
    if MAPPING_ENFORCED:
        mutants.extend(mapping_mutants(text, probe))

    for label, mtext, mprobe, expected in mutants:
        if mtext is None:
            _fail(gate, f"mutant {label} could not be built; the live file lacks the row it needs")
            return
        if mtext == text and mprobe == probe:
            _fail(gate, f"mutant {label} did not change anything")
            return
        found = validate_all(mtext, mprobe, doc_ids, conflict_ids)
        if not found:
            _fail(gate, f"mutant {label} passed the gate")
            return
        if not any(expected in e for e in found):
            _fail(gate, f"mutant {label} rejected, but not by the intended rule ({expected!r}): {found[:2]}")
            return

    errs = validate_all(text, probe, doc_ids, conflict_ids)
    if errs:
        _fail(gate, f"{len(errs)} violation(s); first: {errs[0]}")
        for e in errs[1:8]:
            print(f"         - {e}")
        return
    rows = contract_rows(text)
    proven = sum(1 for r in rows if r[3] == "PROVEN")
    _ok(
        gate,
        f"{len(rows)} contract rows ({proven} PROVEN, {len(rows) - proven} UNKNOWN), "
        f"{len(REQUIRED_CONTRACTS)} required ids present, {len(probe)} probe rows and {len(doc_ids)} doc ids resolved; "
        f"{len(mutants)} mutants rejected",
    )


# --------------------------------------------------------------------------
# V-HIA-SPEC-BINDING and V-HIA-SPEC-AUTHORITY: vault/specs/host-interop.md (plan 01-06)
#
# The spec is an SDD T2 spec. It must bind host-interop work through the real
# binder (modules/sdd_os/spec_binding.find_bound_spec), must not capture
# unrelated or CCR-only work, and its authority map names one canonical path
# per institutional asset (R3), with every EXISTS path on disk.
# --------------------------------------------------------------------------

if REPO not in sys.path:
    sys.path.insert(0, REPO)

SPEC_PATH = os.path.join(REPO, "vault", "specs", "host-interop.md")
EXPECTED_COVERS = (
    "host-interop",
    "codex",
    "codex-adapter",
    "codex-hooks",
    "codex-skills",
    "codex-mcp",
    "codex-agents",
    "ccr-codex",
    "per-host-compat",
    "codex-installer",
    "codex-run-cap",
)
HI_TASK = "host-interop codex adapter and codex installer for agents"
UNRELATED_TASK = "kobiicraft paper plugin scoreboard"
CCR_TASK = "ccr safe-to-forget main projection"
CCR_SPECIFIC_TASK = "cr-09 cr-10 cr-13 page fault"
CCR_SPEC_NAME = "ccr-safe-to-forget-main.md"

AUTH_COLS = ("asset", "canonical path", "status", "derived copies")
AUTH_STATUS = re.compile(r"^(EXISTS|PLANNED P[2-7])$")
CONTRACTS_REL = ".planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-CODEX-CONTRACTS.md"
MISSION_LEDGER_REL = ".planning/workstreams/host-interop/codex-run-ledger.jsonl"
# (canonical path, status): the assets the authority map must carry.
REQUIRED_AUTHORITY = (
    ("mods/cpp-cognitive-runtime/hooks/policy.ts", "EXISTS"),
    ("mods/cpp-cognitive-runtime/kernel/HARD-RULES-DIGEST.md", "EXISTS"),
    ("CLAUDE.md", "EXISTS"),
    ("vault/hard_rules/HARD_RULES.md", "EXISTS"),
    ("vault/knowledge_base/ukdl-universal.md", "EXISTS"),
    ("tools/_inventory/agents.json", "EXISTS"),
    ("tools/_inventory/commands.json", "EXISTS"),
    ("tools/_inventory/hooks.json", "EXISTS"),
    ("vault/liveness/reachability_registry.json", "EXISTS"),
    (CONTRACTS_REL, "EXISTS"),
    # Created by Phase 2 (02-02 skills inventory, 02-05 run ledger, 02-03 compiled AGENTS.md).
    ("tools/_inventory/skills.json", "EXISTS"),
    (MISSION_LEDGER_REL, "EXISTS"),
    ("AGENTS.md", "EXISTS"),
)


def _clean(cell: str) -> str:
    return cell.strip().strip("`").strip()


def authority_rows(text: str) -> list[list[str]]:
    rows = parse_sections(text).get("Authority map", [])
    return [[_clean(c) for c in r] for r in rows if r and r[0].strip().lower() != "asset"]


def validate_authority(text: str, repo: str = REPO, required=REQUIRED_AUTHORITY) -> list[str]:
    errs: list[str] = []
    header = None
    in_sec = False
    for raw in text.replace("\r\n", "\n").split("\n"):
        m = re.match(r"^##\s+(\S.*?)\s*$", raw)
        if m:
            in_sec = m.group(1) == "Authority map"
            continue
        if in_sec and raw.lstrip().startswith("|"):
            header = [c.lower() for c in split_row(raw)]
            break
    if header is None:
        return ["Authority map section or its table is missing"]
    if tuple(header) != AUTH_COLS:
        errs.append(f"Authority map header is not {AUTH_COLS}")
    rows = authority_rows(text)
    if not rows:
        errs.append("Authority map has no row")
    seen: dict[str, int] = {}
    for cells in rows:
        asset = cells[0] if cells else "?"
        seen[asset] = seen.get(asset, 0) + 1
        if len(cells) != len(AUTH_COLS):
            errs.append(f"{asset}: row has {len(cells)} cells, expected {len(AUTH_COLS)}")
            continue
        _, path, status, derived = cells
        if not asset:
            errs.append("a row has an empty asset name")
        if not derived:
            errs.append(f"{asset}: derived copies cell is empty (write 'none' if nothing is derived)")
        if path.startswith("~"):
            errs.append(f"{asset}: canonical path {path!r} is ~-prefixed; only repo-relative paths are allowed")
            continue
        if os.path.isabs(path) or ".." in path.replace("\\", "/").split("/"):
            errs.append(f"{asset}: canonical path {path!r} is not repo-relative")
            continue
        if not AUTH_STATUS.match(status):
            if status.startswith("PLANNED"):
                errs.append(f"{asset}: PLANNED row names no phase P2 to P7 (got {status!r})")
            else:
                errs.append(f"{asset}: status {status!r} is not EXISTS or PLANNED Pn")
            continue
        if status == "EXISTS" and not os.path.exists(os.path.join(repo, path.replace("/", os.sep))):
            errs.append(f"{asset}: EXISTS path is missing on disk: {path}")
    for asset, n in seen.items():
        if n > 1:
            errs.append(f"asset {asset!r} appears {n} times (one canonical path per asset)")
    have = {(r[1], r[2]) for r in rows if len(r) == len(AUTH_COLS)}
    for path, status in required:
        if (path, status) not in have:
            errs.append(f"required authority row missing: {path} as {status}")
    return errs


def dup_row(text: str, row_id: str, col: int, value: str) -> str | None:
    """Return text with a copy of the row (first cell row_id) inserted after it, cell `col` replaced."""
    out: list[str] = []
    done = False
    for raw in text.split("\n"):
        out.append(raw)
        if not done and raw.lstrip().startswith("|"):
            cells = split_row(raw)
            if cells and _clean(cells[0]) == row_id and len(cells) > col:
                cells[col] = value
                out.append("| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |")
                done = True
    return "\n".join(out) if done else None


def _bind(task: str, cwd: str):
    from pathlib import Path

    from modules.sdd_os import spec_binding as sb

    return sb.find_bound_spec(task, cwd=Path(cwd))


def binding_failures() -> list[str]:
    """Drive the real binder from both poles; return every violated rule."""
    import shutil
    import tempfile
    from pathlib import Path

    from modules.sdd_os import spec_binding as sb

    errs: list[str] = []
    spec = Path(SPEC_PATH)
    b = _bind(HI_TASK, REPO)
    if not (b.bound and b.spec_path is not None and b.spec_path.name == "host-interop.md"):
        errs.append(
            f"host-interop task is not bound to host-interop.md (bound={b.bound}, strength={b.strength}, "
            f"spec={getattr(b.spec_path, 'name', None)}, reason={b.reason[:80]})"
        )
    elif b.strength not in ("STRONG", "REFERENCED"):
        errs.append(f"host-interop task binds with strength {b.strength}, not STRONG or REFERENCED")
    u = _bind(UNRELATED_TASK, REPO)
    if u.bound and u.spec_path is not None and u.spec_path.name == "host-interop.md":
        errs.append("an unrelated task binds to host-interop.md")
    w = _bind("codex", REPO)
    if w.bound and w.spec_path is not None and w.spec_path.name == "host-interop.md":
        errs.append("a one-word task 'codex' binds to host-interop.md alone (covers too broad)")
    # The generic CCR wording is AMBIGUOUS among five older CCR specs on its own (observed
    # at plan time of 01-06, independent of this spec). The rule this gate owns is that
    # host-interop.md adds no tie: it must not be a candidate, and CCR's own spec must
    # still bind uniquely when the task is specific.
    c = _bind(CCR_TASK, REPO)
    named = {p.name for p in c.alternatives} | ({c.spec_path.name} if c.spec_path else set())
    if "host-interop.md" in named:
        errs.append(f"host-interop.md is a candidate for the CCR task (strength={c.strength}); it adds a tie")
    c2 = _bind(CCR_SPECIFIC_TASK, REPO)
    if not (c2.bound and c2.spec_path is not None and c2.spec_path.name == CCR_SPEC_NAME) or c2.strength == "AMBIGUOUS":
        errs.append(
            f"the specific CCR task no longer binds to {CCR_SPEC_NAME} "
            f"(bound={c2.bound}, strength={c2.strength}, spec={getattr(c2.spec_path, 'name', None)})"
        )
    tier = sb.read_tier(spec)
    if tier != 2:
        errs.append(f"read_tier is {tier}, expected 2")
    covers = sb.read_covers(spec)
    if covers is None or tuple(covers) != EXPECTED_COVERS:
        errs.append(f"read_covers is {covers}, expected {EXPECTED_COVERS}")

    # Mutants in a throwaway repo shape (tmp/vault/specs/host-interop.md).
    text = open(SPEC_PATH, encoding="utf-8").read()
    mutants = {
        "unmodified copy (positive control)": (text, True),
        "covers line removed": (re.sub(r"^covers:.*\n", "", text, count=1, flags=re.M), False),
        "covers narrowed to one generic word": (re.sub(r"^covers:.*$", "covers: [codex]", text, count=1, flags=re.M), False),
    }
    for label, (body, should_bind) in mutants.items():
        if not should_bind and body == text:
            errs.append(f"mutant '{label}' did not change the spec")
            continue
        tmp = tempfile.mkdtemp(prefix="hia-bind-")
        try:
            os.makedirs(os.path.join(tmp, "vault", "specs"))
            with open(os.path.join(tmp, "vault", "specs", "host-interop.md"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(body)
            r = _bind(HI_TASK, tmp)
            ok = r.bound and r.spec_path is not None and r.spec_path.name == "host-interop.md"
            if should_bind and not ok:
                errs.append(f"harness cannot bind: the {label} did not bind the host-interop task ({r.reason[:80]})")
            if not should_bind and ok:
                errs.append(f"mutant '{label}' still binds the host-interop task")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return errs


def gate_spec_binding() -> None:
    gate = "V-HIA-SPEC-BINDING"
    if not os.path.isfile(SPEC_PATH):
        _fail(gate, f"spec missing: {os.path.relpath(SPEC_PATH, REPO)}")
        return
    errs = binding_failures()
    if errs:
        _fail(gate, f"{len(errs)} violation(s); first: {errs[0]}")
        for e in errs[1:6]:
            print(f"         - {e}")
        return
    b = _bind(HI_TASK, REPO)
    _ok(
        gate,
        f"host-interop task bound {b.strength} to host-interop.md (matched {list(b.matched)[:3]}); "
        f"unrelated, one-word and CCR tasks do not capture it; tier 2, {len(EXPECTED_COVERS)} covers; "
        f"2 covers mutants unbound, positive control bound",
    )


def authority_mutants(text: str) -> list[tuple[str, str | None, str]]:
    return [
        ("EXISTS row pointing at a missing path", set_cell(text, "HR archive", 1, "vault/hard_rules/NO_SUCH_FILE.md"), "EXISTS path is missing"),
        ("duplicated asset with a second canonical path", dup_row(text, "HR archive", 1, "vault/hard_rules/OTHER.md"), "appears 2 times"),
        ("PLANNED row with no phase", set_cell(text, "Skill inventory", 2, "PLANNED"), "names no phase"),
        ("EXISTS row with a ~-prefixed path", set_cell(text, "HR archive", 1, "~/.claude/CLAUDE.md"), "~-prefixed"),
        # Phase 2 created the formerly PLANNED assets, so the old "PLANNED claimed EXISTS" mutant became true.
        ("inventory asset claimed EXISTS at a path not on disk",
         set_cell(text, "Skill inventory", 1, "tools/_inventory/no_such_skills.json"), "EXISTS path is missing"),
        ("status outside the vocabulary", set_cell(text, "HR archive", 2, "DONE"), "not EXISTS or PLANNED"),
    ]


def gate_spec_authority() -> None:
    gate = "V-HIA-SPEC-AUTHORITY"
    if not os.path.isfile(SPEC_PATH):
        _fail(gate, f"spec missing: {os.path.relpath(SPEC_PATH, REPO)}")
        return
    text = open(SPEC_PATH, encoding="utf-8").read()
    mutants = authority_mutants(text)
    for label, mtext, expected in mutants:
        if mtext is None:
            _fail(gate, f"mutant '{label}' could not be built; the spec lacks the row it needs")
            return
        found = validate_authority(mtext)
        if not found:
            _fail(gate, f"mutant '{label}' passed the gate")
            return
        if not any(expected in e for e in found):
            _fail(gate, f"mutant '{label}' rejected, but not by the intended rule ({expected!r}): {found[:2]}")
            return
    errs = validate_authority(text)
    if errs:
        _fail(gate, f"{len(errs)} violation(s); first: {errs[0]}")
        for e in errs[1:6]:
            print(f"         - {e}")
        return
    rows = authority_rows(text)
    exists = sum(1 for r in rows if r[2] == "EXISTS")
    _ok(
        gate,
        f"{len(rows)} assets, one canonical path each ({exists} EXISTS on disk, {len(rows) - exists} PLANNED with a phase); "
        f"{len(mutants)} mutants rejected",
    )


# --------------------------------------------------------------------------
# V-HIA-SPEC-SECTIONS: the T2 spec holds PRD, architecture, AC per phase,
# rollback, Never, Owner steps and a run budget, each capped by facts on disk.
# --------------------------------------------------------------------------

SPEC_SECTIONS = (
    "PRD",
    "Architecture",
    "Authority map",
    "Doc sources",
    "Acceptance criteria",
    "Rollback",
    "Never",
    "Owner steps",
    "Run budget",
)
PHASES = ("P1", "P2", "P3", "P4", "P5", "P6", "P7")
# ROADMAP.md "Requirements" line of each phase (Phase N = Pn).
ROADMAP_REQS = {
    "P1": ("R3", "R5", "R9"),
    "P2": ("R1", "R2", "R4", "R6", "R15", "R16", "R20"),
    "P3": ("R7", "R18", "R20"),
    "P4": ("R8", "R9", "R10", "R11", "R12", "R13"),
    "P5": ("R6", "R7", "R18", "R19", "R21"),
    "P6": ("R14",),
    "P7": ("R17", "R22", "R23", "R24", "R25", "R26", "R27"),
}
ALL_REQS = tuple(f"R{n}" for n in range(1, 28))
TARGET_RANK = {"OFF": 0, "measure": 1, "SHADOW": 2, "certify-candidate": 3}
ARCH_COLS = ("capability", "mechanism", "contract ids", "target today", "certifying phase")
BUDGET_COLS = ("phase", "runs", "note")
BUDGET_ROWS = ("P1", "P2", "P3", "P4", "P5", "P6", "reserve")
RUN_CAP = 30
DECISION_PHRASES = (
    "never a request-rewriting gateway",
    "policy.ts is the one policy authority",
    "per-host compat",
)
P2_PHRASES = (
    "--host codex",
    "claude absent from path",
    "byte-for-byte",
    "second run",
    "no-op",
    "codex-run-ledger.jsonl",
    "row 31",
    "before spawn",
    "modules/gsd_x/goal/providers/codex.py",
    "lock file",
    "codex_usage.jsonl",
)
P4_PHRASES = ("HOOK-POSTTOOLUSE-REPLACE", "ENFORCE", "PROVEN", "real-provider", "PostToolUse")
NEVER_KEYS = (
    "gateway",
    "policy copy",
    "auth.json",
    "push",
    "settings.json",
    "certification without",
    "enforce projection",
    "run past the cap",
)
AC_LINE = re.compile(r"^- AC-(P[1-7])-(\d+) \[(R\d+(?:, R\d+)*); contracts: ([^\]]+)\] (.+)$")


def section_text(text: str, title: str) -> str:
    """Body of the '## title' section (up to the next '## ' heading)."""
    out: list[str] = []
    on = False
    for raw in text.replace("\r\n", "\n").split("\n"):
        m = re.match(r"^##\s+(\S.*?)\s*$", raw)
        if m:
            on = m.group(1) == title
            continue
        if on:
            out.append(raw)
    return "\n".join(out)


def ac_subsections(text: str) -> dict[str, str]:
    body = section_text(text, "Acceptance criteria")
    subs: dict[str, list[str]] = {}
    cur = None
    for raw in body.split("\n"):
        m = re.match(r"^###\s+(P[1-7])\b", raw)
        if m:
            cur = m.group(1)
            subs[cur] = []
            continue
        if cur is not None:
            subs[cur].append(raw)
    return {k: "\n".join(v) for k, v in subs.items()}


def load_contract_facts(path: str = CONTRACTS_PATH) -> tuple[set[str], dict[str, tuple[str, str]]]:
    """(contract ids, {architecture row: (depends on cell, target)}) from 01-CODEX-CONTRACTS.md."""
    with open(path, encoding="utf-8") as fh:
        ctext = fh.read()
    ids = {r[0] for r in contract_rows(ctext) if r}
    mapping = {
        r[0]: (r[1], r[2])
        for r in parse_sections(ctext).get("Architecture mapping", [])
        if r and r[0] != "architecture row" and len(r) == 4
    }
    return ids, mapping


def ccr_mode_verdict(base: str = PHASE_DIR) -> str | None:
    import json

    path = os.path.join(base, "01-probe-ccr.json")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as fh:
        for row in json.load(fh).get("rows", []):
            if row.get("id") == "CCR-MODE":
                return str(row.get("verdict"))
    return None


def validate_sections(
    text: str,
    contract_ids: set[str],
    mapping: dict[str, tuple[str, str]],
    ccr_verdict: str | None,
    docs_text: str,
) -> list[str]:
    errs: list[str] = []
    flat = text.replace("\r\n", "\n")
    low = flat.lower()
    secs = parse_sections(flat)
    heads = {m.group(1) for m in re.finditer(r"^##\s+(\S.*?)\s*$", flat, re.M)}
    for need in SPEC_SECTIONS:
        if need not in heads:
            errs.append(f"required heading '## {need}' is missing")
    if "<NN>-EVIDENCE.md" not in flat:
        errs.append("the evidence-file convention '<NN>-EVIDENCE.md' is not stated")

    # Architecture
    arch_text = section_text(flat, "Architecture").lower()
    for phrase in DECISION_PHRASES:
        if phrase not in arch_text:
            errs.append(f"Architecture lacks the settled decision '{phrase}'")
    arch = [r for r in secs.get("Architecture", []) if r and r[0].strip().lower() != "capability"]
    if sorted(r[0] for r in arch) != sorted(ARCH_ROWS):
        errs.append("Architecture table must hold exactly the seven ROADMAP capability rows")
    for r in arch:
        if len(r) != len(ARCH_COLS):
            errs.append(f"{r[0]}: architecture row has {len(r)} cells, expected {len(ARCH_COLS)}")
            continue
        name, _mech, cids, target, phase = r
        ids = _split_ids(cids)
        if not ids:
            errs.append(f"{name}: cites no contract id")
        for i in ids:
            if i not in contract_ids:
                errs.append(f"{name}: contract id {i} does not resolve in 01-CODEX-CONTRACTS.md")
        want = mapping.get(name)
        if target not in TARGET_RANK:
            errs.append(f"{name}: target {target!r} is not one of {tuple(TARGET_RANK)}")
        elif want is None:
            errs.append(f"{name}: no row in the contract table's Architecture mapping")
        elif TARGET_RANK[target] > TARGET_RANK.get(want[1], -1):
            errs.append(f"{name}: target {target} is above the contract table's {want[1]}")
        if not re.fullmatch(r"P[2-7]|none", phase):
            errs.append(f"{name}: certifying phase {phase!r} is not P2-P7 or none")
    mode_lines = [l for l in flat.split("\n") if "CCR-MODE" in l]
    if not any("SHADOW" in l and ccr_verdict and ccr_verdict in l for l in mode_lines):
        errs.append(f"no line states the observed CCR-MODE with SHADOW and its verdict {ccr_verdict}")

    # Acceptance criteria
    subs = ac_subsections(flat)
    cited: set[str] = set()
    for p in PHASES:
        body = subs.get(p)
        if body is None:
            errs.append(f"{p}: acceptance criteria subsection missing")
            continue
        lines = [l for l in body.split("\n") if l.startswith("- AC-")]
        if not lines:
            errs.append(f"{p}: no AC line ('- AC-{p}-n [Rn; contracts: ...] ... Gate: ...')")
        phase_reqs: set[str] = set()
        for l in lines:
            m = AC_LINE.match(l)
            if not m:
                errs.append(f"{p}: malformed AC line: {l[:70]}")
                continue
            if m.group(1) != p:
                errs.append(f"{p}: AC line of phase {m.group(1)} sits in this subsection")
            phase_reqs.update(t.strip() for t in m.group(3).split(","))
            for cid in _split_ids(m.group(4)):
                if cid not in contract_ids:
                    errs.append(f"{p}: AC cites contract id {cid} that does not resolve")
            if "Gate:" not in m.group(5) and "Evidence:" not in m.group(5):
                errs.append(f"{p}: AC line names no Gate: or Evidence: ({l[:60]})")
        for need in ROADMAP_REQS[p]:
            if need not in phase_reqs:
                errs.append(f"{p}: AC does not cite {need}, which the ROADMAP maps to this phase")
        cited |= phase_reqs
    for r in ALL_REQS:
        if r not in cited:
            errs.append(f"{r} is cited by no phase AC")
    p2 = subs.get("P2", "").lower()
    for phrase in P2_PHRASES:
        if phrase not in p2:
            errs.append(f"P2 AC lacks required phrase '{phrase}'")
    p4 = subs.get("P4", "")
    for phrase in P4_PHRASES:
        if phrase not in p4:
            errs.append(f"P4 AC lacks required phrase '{phrase}'")

    # Run budget
    budget = {
        r[0]: r for r in secs.get("Run budget", []) if r and r[0].strip().lower() != "phase" and len(r) >= 2
    }
    for name in BUDGET_ROWS:
        if name not in budget:
            errs.append(f"Run budget lacks the row {name}")
    total = 0
    for name, r in budget.items():
        if not re.fullmatch(r"\d+", r[1]):
            errs.append(f"Run budget row {name}: runs {r[1]!r} is not an integer")
        else:
            total += int(r[1])
    if total > RUN_CAP:
        errs.append(f"Run budget sums to {total}, which exceeds {RUN_CAP}")
    if "P1" in budget and budget["P1"][1] != "0":
        errs.append("Run budget: P1 must be 0")

    # Rollback, Never, Owner steps, Doc sources
    rb = section_text(flat, "Rollback")
    for p in PHASES:
        if not re.search(rf"^- {p}\b", rb, re.M):
            errs.append(f"Rollback has no line for {p}")
    never = section_text(flat, "Never").lower()
    for key in NEVER_KEYS:
        if key not in never:
            errs.append(f"Never lacks an entry for '{key}'")
    own = section_text(flat, "Owner steps")
    if "HR-001" not in own or len(own.strip()) < 40:
        errs.append("Owner steps is empty or does not cite HR-001")
    src = [r for r in secs.get("Doc sources", []) if r and r[0].strip().lower() != "source"]
    if not src:
        errs.append("Doc sources has no row")
    for r in src:
        if len(r) != 3:
            errs.append(f"Doc sources row has {len(r)} cells, expected 3")
            continue
        url, date = _clean(r[1]), r[2]
        if not url.startswith("https://developers.openai.com/"):
            errs.append(f"Doc sources: {url} is not an official page")
        if url not in docs_text:
            errs.append(f"Doc sources: {url} not found in 01-DOCS.md")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            errs.append(f"Doc sources: fetch date {date!r} is not an ISO date")
    return errs


def _cut_block(text: str, start: str, end: str) -> str:
    i = text.index(start)
    j = text.index(end, i + len(start))
    return text[:i] + text[j:]


def _edit_block(text: str, start: str, end: str, old: str, new: str) -> str | None:
    i = text.find(start)
    j = text.find(end, i + len(start)) if i >= 0 else -1
    if i < 0 or j < 0 or old not in text[i:j]:
        return None
    return text[:i] + text[i:j].replace(old, new) + text[j:]


def sections_mutants(text: str) -> list[tuple[str, str | None, str]]:
    out: list[tuple[str, str | None, str]] = []
    out.append(("budget summing to 31", set_cell(text, "reserve", 1, "6"), "exceeds 30"))
    out.append(("P1 budget raised to 1", set_cell(text, "P1", 1, "1"), "P1 must be 0"))
    out.append(("P4 AC subsection removed", _cut_block(text, "### P4", "### P5") if "### P4" in text else None, "P4: acceptance criteria subsection missing"))
    out.append(("architecture row citing a missing contract id", set_cell(text, "Context page faults", 2, "NO-SUCH-CONTRACT"), "does not resolve"))
    out.append(("projection target raised above the contract table", set_cell(text, "Tool output projection", 3, "certify-candidate"), "is above the contract table"))
    out.append(("R14 dropped from every AC", _edit_block(text, "### P6", "### P7", "R14", "R-14"), "R14 is cited by no phase AC"))
    out.append(("P2 cap guard row 31 changed", _edit_block(text, "### P2", "### P3", "row 31", "row 32"), "row 31"))
    out.append(("P4 replace rule dropped", _edit_block(text, "### P4", "### P5", "HOOK-POSTTOOLUSE-REPLACE", "HOOK-X"), "HOOK-POSTTOOLUSE-REPLACE"))
    out.append(("Never heading renamed", text.replace("## Never", "## Nope", 1) if "## Never" in text else None, "'## Never' is missing"))
    out.append(("doc source not in 01-DOCS.md", text.replace("https://developers.openai.com/codex/mcp", "https://developers.openai.com/codex/no-such-page", 1) if "https://developers.openai.com/codex/mcp" in text else None, "not found in 01-DOCS.md"))
    return out


def gate_spec_sections() -> None:
    gate = "V-HIA-SPEC-SECTIONS"
    if not os.path.isfile(SPEC_PATH):
        _fail(gate, f"spec missing: {os.path.relpath(SPEC_PATH, REPO)}")
        return
    if not (os.path.isfile(CONTRACTS_PATH) and os.path.isfile(DOCS_PATH)):
        _fail(gate, "01-CODEX-CONTRACTS.md or 01-DOCS.md missing, so contract ids and doc sources cannot resolve")
        return
    text = open(SPEC_PATH, encoding="utf-8").read()
    docs_text = open(DOCS_PATH, encoding="utf-8").read()
    ids, mapping = load_contract_facts()
    verdict = ccr_mode_verdict()
    mutants = sections_mutants(text)
    for label, mtext, expected in mutants:
        if mtext is None:
            _fail(gate, f"mutant '{label}' could not be built; the spec lacks what it needs")
            return
        if mtext == text:
            _fail(gate, f"mutant '{label}' did not change the spec")
            return
        found = validate_sections(mtext, ids, mapping, verdict, docs_text)
        if not found:
            _fail(gate, f"mutant '{label}' passed the gate")
            return
        if not any(expected in e for e in found):
            _fail(gate, f"mutant '{label}' rejected, but not by the intended rule ({expected!r}): {found[:2]}")
            return
    errs = validate_sections(text, ids, mapping, verdict, docs_text)
    if errs:
        _fail(gate, f"{len(errs)} violation(s); first: {errs[0]}")
        for e in errs[1:8]:
            print(f"         - {e}")
        return
    subs = ac_subsections(text)
    n_ac = sum(len([l for l in b.split("\n") if l.startswith("- AC-")]) for b in subs.values())
    total = sum(int(r[1]) for r in parse_sections(text).get("Run budget", []) if r and r[0] != "phase" and r[1].isdigit())
    _ok(
        gate,
        f"{len(SPEC_SECTIONS)} sections, 7 architecture rows capped by the contract table, {n_ac} AC lines over P1-P7 "
        f"citing all {len(ALL_REQS)} requirements, run budget {total}/{RUN_CAP}; {len(mutants)} mutants rejected",
    )


EVIDENCE_PATH = os.path.join(PHASE_DIR, "01-EVIDENCE.md")
EVIDENCE_VERDICTS = {"PROVEN", "OBSERVED", "UNVERIFIED", "BLOCKED"}
EVIDENCE_SECTIONS = [
    "SC1", "SC2", "SC3", "R3", "R5", "R9", "Negative controls", "~/.codex guard",
    "Codex runs", "Owner steps and questions", "Blockers", "Phase verdict",
]
EVIDENCE_ROW_SECTIONS = ["SC1", "SC2", "SC3", "R3", "R5", "R9"]
MISSION_LEDGER = os.path.join(REPO, ".planning", "workstreams", "host-interop", "codex-run-ledger.jsonl")
NEG_CONTROL_GATES = [
    "V-HIA-DOCS", "V-HIA-CONTRACTS", "V-HIA-SPEC-BINDING", "V-HIA-SPEC-AUTHORITY",
    "V-HIA-SPEC-SECTIONS", "V-HIA-EVIDENCE",
]


def _git_exe() -> str | None:
    import shutil

    for cand in (r"C:\Program Files\Git\cmd\git.exe", shutil.which("git")):
        if cand and os.path.isfile(cand):
            return cand
    return None


def _mission_ledger_at_evidence_seal(base: str) -> str | None:
    """Mission-ledger state at the commit that last sealed 01-EVIDENCE.md, or None when unsealed/unmeasurable.

    01-EVIDENCE.md is a sealed Phase 1 record. Judging its ledger line against today's disk turned the gate
    stale the moment Phase 2 created the ledger (and let the 'claimed present' mutant pass). A committed,
    unmodified evidence file is judged against the tree it was committed with; a dirty or uncommitted one
    (being written now) against the disk.
    """
    import subprocess

    git = _git_exe()
    ev = os.path.join(base, "01-EVIDENCE.md")
    if git is None or not os.path.isfile(ev):
        return None
    rel_ev = os.path.relpath(ev, REPO).replace(os.sep, "/")
    rel_ledger = os.path.relpath(MISSION_LEDGER, REPO).replace(os.sep, "/")

    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run([git, "-C", REPO, *args], capture_output=True, text=True, timeout=30)

    try:
        if run("diff", "--quiet", "HEAD", "--", rel_ev).returncode != 0:
            return None  # evidence being rewritten now: judge it against the disk
        sha = run("log", "-1", "--format=%H", "--", rel_ev).stdout.strip()
        if not sha:
            return None
        size = run("cat-file", "-s", f"{sha}:{rel_ledger}")
    except (OSError, subprocess.SubprocessError):
        return None
    if size.returncode != 0:
        return "absent"
    return "empty" if size.stdout.strip() == "0" else "non-empty"


def evidence_context(base: str = PHASE_DIR) -> dict:
    """Facts on disk that the evidence file must agree with."""
    import json

    def load(name: str) -> dict:
        with open(os.path.join(base, name), encoding="utf-8") as fh:
            return json.load(fh)

    codex, mock, ccr = load("01-probe-codex.json"), load("01-probe-codex-mock.json"), load("01-probe-ccr.json")
    ledger = os.path.join(base, "01-mock-exec-ledger.jsonl")
    lines = 0
    if os.path.isfile(ledger):
        with open(ledger, encoding="utf-8") as fh:
            lines = sum(1 for ln in fh if ln.strip())
    sealed = _mission_ledger_at_evidence_seal(base)
    if sealed is not None:
        mission = sealed
    elif not os.path.isfile(MISSION_LEDGER):
        mission = "absent"
    else:
        mission = "empty" if os.path.getsize(MISSION_LEDGER) == 0 else "non-empty"
    blocked = sum(
        1 for rep in (codex, mock, ccr) for row in rep.get("rows", []) if row.get("verdict") == "BLOCKED"
    )
    return {
        "ccr": ccr_mode_verdict(base),
        "codex_cfg": len(codex.get("real_home_diff", {}).get("config_class", [])),
        "mock_cfg": len(mock.get("real_home_config_class_changes", [])),
        "mock_execs": lines,
        "mission": mission,
        "blocked": blocked,
    }


def _ev_sections(text: str) -> dict[str, str]:
    parts = re.split(r"(?m)^## ", text)
    out: dict[str, str] = {}
    for part in parts[1:]:
        head, _, body = part.partition("\n")
        out[head.strip()] = body
    return out


def _ev_rows(body: str) -> list[list[str]]:
    rows = []
    for ln in body.split("\n"):
        if not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if cells and (cells[0] == "row" or set(cells[0]) <= set("-: ")):
            continue
        rows.append(cells)
    return rows


def validate_evidence(text: str, ctx: dict) -> list[str]:
    errs: list[str] = []
    secs = _ev_sections(text)
    for name in EVIDENCE_SECTIONS:
        if name not in secs:
            errs.append(f"section '## {name}' is missing")
    if errs:
        return errs
    if "f166bdb5" not in text.split("\n## ", 1)[0]:
        errs.append("header does not name the base commit f166bdb5")
    all_verdicts: list[str] = []
    for name in EVIDENCE_ROW_SECTIONS:
        rows = _ev_rows(secs[name])
        if not rows:
            errs.append(f"{name}: no verdict rows")
        for cells in rows:
            if len(cells) != 4:
                errs.append(f"{name}: row {cells[:1]} has {len(cells)} cells, want 4 (row, verdict, command, exit)")
                continue
            rid, verdict, command, code = cells
            all_verdicts.append(verdict)
            if verdict not in EVIDENCE_VERDICTS:
                errs.append(f"{name}: row {rid} verdict {verdict!r} is not one of {sorted(EVIDENCE_VERDICTS)}")
            if not re.fullmatch(r"`[^`]+`", command):
                errs.append(f"{name}: row {rid} has no command")
            if not code.isdigit():
                errs.append(f"{name}: row {rid} exit code {code!r} is not an integer")
    sc3 = [c for c in _ev_rows(secs["SC3"]) if c and c[0] == "SC3" and len(c) == 4]
    if not sc3:
        errs.append("SC3: no row with id SC3")
    elif sc3[0][1] != ctx["ccr"]:
        errs.append(f"SC3 verdict {sc3[0][1]!r} differs from CCR-MODE {ctx['ccr']!r} in 01-probe-ccr.json")
    neg = secs["Negative controls"]
    for g in NEG_CONTROL_GATES:
        if not re.search(rf"(?m)^- {re.escape(g)}: \S", neg):
            errs.append(f"Negative controls: no line for {g}")
    runs = secs["Codex runs"]
    m = re.search(r"(?m)^- Real codex runs: (\d+)\s*$", runs)
    if not m or m.group(1) != "0":
        errs.append("Codex runs: must state 'Real codex runs: 0'")
    m = re.search(r"(?m)^- Mission ledger: (\w[\w-]*)", runs)
    if not m or m.group(1) != ctx["mission"]:
        errs.append(f"Codex runs: mission ledger statement does not match disk ({ctx['mission']})")
    m = re.search(r"(?m)^- Mock exec count: (\d+)\b", runs)
    if not m or int(m.group(1)) != ctx["mock_execs"]:
        errs.append(f"Codex runs: mock exec count does not equal ledger lines ({ctx['mock_execs']})")
    guard = secs["~/.codex guard"]
    m = re.search(r"(?m)^- Config-class diffs: (\d+) in 01-probe-codex\.json, (\d+) in 01-probe-codex-mock\.json", guard)
    if not m or (int(m.group(1)), int(m.group(2))) != (ctx["codex_cfg"], ctx["mock_cfg"]):
        errs.append(
            f"~/.codex guard: config-class diff statement does not match the reports ({ctx['codex_cfg']}, {ctx['mock_cfg']})"
        )
    owner = secs["Owner steps and questions"]
    q1 = re.search(r"(?m)^- Q1\b.*$", owner)
    q2 = re.search(r"(?m)^- Q2\b.*$", owner)
    if not q1 or "30-run cap" not in q1.group(0) or "mock" not in q1.group(0):
        errs.append("Owner questions: Q1 (mock execs against the 30-run cap) is missing")
    if not q2 or "COMPAT" not in q2.group(0) or "SHADOW" not in q2.group(0):
        errs.append("Owner questions: Q2 (CCR COMPAT and SHADOW) is missing")
    blockers = secs["Blockers"]
    has_none = re.search(r"(?m)^- None\b", blockers) is not None
    if ctx["blocked"] == 0 and not has_none:
        errs.append("Blockers: reports hold no BLOCKED row, so the section must say '- None'")
    if ctx["blocked"] > 0 and has_none:
        errs.append(f"Blockers: reports hold {ctx['blocked']} BLOCKED row(s) but the section says None")
    pv = re.search(r"(?m)^Phase verdict: (.+)$", secs["Phase verdict"])
    if not pv:
        errs.append("Phase verdict: line 'Phase verdict: ...' missing")
    else:
        v = pv.group(1)
        if not (v.startswith("COMPLETE FOR PHASE SCOPE") or v.startswith("BLOCKED:")):
            errs.append(f"Phase verdict: {v!r} is neither COMPLETE FOR PHASE SCOPE nor BLOCKED: reason")
        if v.startswith("COMPLETE") and any(
            c[1] == "BLOCKED" for n in ("SC1", "SC2", "SC3") for c in _ev_rows(secs[n]) if len(c) == 4
        ):
            errs.append("Phase verdict: COMPLETE while an SC row is BLOCKED")
    return errs


def _ev_set_cell(text: str, row_id: str, col: int, value: str) -> str | None:
    out, hit = [], False
    for ln in text.split("\n"):
        if not hit and ln.startswith(f"| {row_id} |"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            cells[col] = value
            ln = "| " + " | ".join(cells) + " |"
            hit = True
        out.append(ln)
    return "\n".join(out) if hit else None


def evidence_mutants(text: str, ctx: dict) -> list[tuple[str, str | None, str]]:
    out: list[tuple[str, str | None, str]] = []
    out.append(("SC1 verdict written as PASS", _ev_set_cell(text, "SC1", 1, "PASS"), "is not one of"))
    out.append(("SC2 row without a command", _ev_set_cell(text, "SC2", 2, ""), "has no command"))
    out.append(("R5 exit code not an integer", _ev_set_cell(text, "R5", 3, "ok"), "not an integer"))
    sc3_over = "PROVEN" if ctx["ccr"] != "PROVEN" else "UNVERIFIED"
    out.append(("SC3 raised above CCR-MODE", _ev_set_cell(text, "SC3", 1, sc3_over), "differs from CCR-MODE"))
    out.append(("SC3 lowered below CCR-MODE", _ev_set_cell(text, "SC3", 1, "UNVERIFIED"), "differs from CCR-MODE"))
    n = ctx["mock_execs"]
    out.append(("mock count off by one", text.replace(f"Mock exec count: {n}", f"Mock exec count: {n + 1}", 1), "mock exec count"))
    out.append(("one real codex run claimed", text.replace("Real codex runs: 0", "Real codex runs: 1", 1), "Real codex runs: 0"))
    out.append(("mission ledger claimed present", text.replace("Mission ledger: absent", "Mission ledger: non-empty", 1), "mission ledger statement"))
    out.append((
        "guard claims a diff the report does not hold",
        text.replace("Config-class diffs: 0 in", "Config-class diffs: 1 in", 1),
        "config-class diff statement",
    ))
    out.append(("Blockers section renamed", text.replace("## Blockers", "## Obstacles", 1), "'## Blockers' is missing"))
    out.append(("Q2 dropped", re.sub(r"(?m)^- Q2\b.*$", "", text, count=1), "Q2"))
    out.append(("negative-control line for the evidence gate dropped", re.sub(r"(?m)^- V-HIA-EVIDENCE: .*$", "", text, count=1), "no line for V-HIA-EVIDENCE"))
    out.append((
        "COMPLETE verdict over a BLOCKED SC row",
        _ev_set_cell(text, "SC1", 1, "BLOCKED"),
        "COMPLETE while an SC row is BLOCKED",
    ))
    return out


def gate_evidence() -> None:
    gate = "V-HIA-EVIDENCE"
    if not os.path.isfile(EVIDENCE_PATH):
        _fail(gate, f"evidence missing: {os.path.relpath(EVIDENCE_PATH, REPO)}")
        return
    try:
        ctx = evidence_context()
    except (OSError, ValueError) as exc:
        _fail(gate, f"phase reports unreadable: {exc}")
        return
    text = open(EVIDENCE_PATH, encoding="utf-8").read()
    mutants = evidence_mutants(text, ctx)
    for label, mtext, expected in mutants:
        if mtext is None:
            _fail(gate, f"mutant '{label}' could not be built; the evidence lacks what it needs")
            return
        if mtext == text:
            _fail(gate, f"mutant '{label}' did not change the evidence")
            return
        found = validate_evidence(mtext, ctx)
        if not found:
            _fail(gate, f"mutant '{label}' passed the gate")
            return
        if not any(expected in e for e in found):
            _fail(gate, f"mutant '{label}' rejected, but not by the intended rule ({expected!r}): {found[:2]}")
            return
    errs = validate_evidence(text, ctx)
    if errs:
        _fail(gate, f"{len(errs)} violation(s); first: {errs[0]}")
        for e in errs[1:8]:
            print(f"         - {e}")
        return
    _ok(
        gate,
        f"{len(EVIDENCE_SECTIONS)} sections, SC3 equals CCR-MODE ({ctx['ccr']}), mock execs {ctx['mock_execs']} equal ledger lines, "
        f"0 real runs, mission ledger {ctx['mission']}, guard diffs match both reports; {len(mutants)} mutants rejected",
    )


GATES = {
    "V-HIA-DOCS": gate_docs,
    "V-HIA-CONTRACTS": gate_contracts,
    "V-HIA-SPEC-BINDING": gate_spec_binding,
    "V-HIA-SPEC-AUTHORITY": gate_spec_authority,
    "V-HIA-SPEC-SECTIONS": gate_spec_sections,
    "V-HIA-EVIDENCE": gate_evidence,
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", action="append", help="run only this gate id (repeatable)")
    args = ap.parse_args(argv)
    selected = [g.strip() for item in (args.only or []) for g in item.split(",") if g.strip()] or list(GATES)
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
