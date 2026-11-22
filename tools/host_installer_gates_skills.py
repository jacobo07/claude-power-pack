#!/usr/bin/env python3
"""V-HI-SKILLS-* gates (plan 02-02): the rule-derived Codex compatibility declaration and the skills projector.

Discovered by tools/test_host_installer.py through the host_installer_gates_*.py glob.
Every gate drives its control and its mutants from both poles: a check that cannot go RED proves nothing.
Tests use temp repos and temp homes only; the real ~/.codex is never touched.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import host_installer_gate_kit as kit  # noqa: E402

PP = kit.PP
INV_REL = "tools/_inventory/skills.json"


def skills_mod():
    """The skills module of the repo under test, imported in process."""
    if str(PP) not in sys.path:
        sys.path.insert(0, str(PP))
    from modules.host_interop import skills  # noqa: WPS433
    return skills


# --------------------------------------------------------------------------- shared helpers

def declared(item: dict):
    cx = (item.get("hosts") or {}).get("codex")
    return cx if isinstance(cx, dict) else None


def declaration_mismatches(repo: Path, mod, require_dirs: bool = True) -> list:
    """Per inventory item: committed hosts.codex vs the verdict recomputed from the skill directory on disk.
    A skill with no hosts.codex key is declared 'not projected'. require_dirs=False skips items whose
    directory is absent (a temp repo only carries the skills it needs)."""
    repo = Path(repo)
    inv = json.loads((repo / INV_REL).read_text(encoding="utf-8"))
    out = []
    for it in inv["items"]:
        name = it["name"]
        d = repo / "skills" / name
        if not d.is_dir():
            if require_dirs:
                out.append(f"{name}: skill directory missing")
            continue
        comp, reason = mod.codex_compat_verdict(d)
        cx = declared(it)
        if cx is None:
            if comp:
                out.append(f"{name}: no hosts.codex declaration but the rule says compatible")
            continue
        if cx.get("compatible") is not comp:
            out.append(f"{name}: declared compatible={cx.get('compatible')!r}, recomputed {comp!r} ({reason})")
        elif cx.get("reason") != reason:
            out.append(f"{name}: declared reason {cx.get('reason')!r} != recomputed {reason!r}")
    return out


def edit_inventory(repo: Path, fn) -> None:
    p = repo / INV_REL
    data = json.loads(p.read_text(encoding="utf-8"))
    fn(data)
    p.write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="")


def first_compatible(repo: Path) -> str:
    inv = json.loads((repo / INV_REL).read_text(encoding="utf-8"))
    for it in inv["items"]:
        cx = declared(it)
        if cx and cx.get("compatible") is True:
            return it["name"]
    return ""


def write_skill(root: Path, name: str, fm_lines: str, body: str = "# T\n\nplain body\n", extra=None) -> Path:
    d = root / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_bytes(f"---\n{fm_lines}\n---\n{body}".encode("utf-8"))
    for fname in (extra or ()):
        (d / fname).write_text("x\n", encoding="utf-8")
    return d


# --------------------------------------------------------------------------- V-HI-SKILLS-DECLARATION

PARSE_OK = [
    ("plain", b"---\nname: a\ndescription: Hello plain world\n---\nB\n", ("a", "Hello plain world")),
    ("double-quoted-colon", b'---\nname: a\ndescription: "He said: hi"\n---\nB\n', ("a", "He said: hi")),
    ("single-quoted", b"---\nname: a\ndescription: 'it''s fine'\n---\nB\n", ("a", "it's fine")),
    ("folded", b"---\nname: a\ndescription: >\n  line one\n  line two\n---\nB\n", ("a", "line one line two")),
    ("folded-strip", b"---\nname: a\ndescription: >-\n  line one\n  line two\n---\nB\n", ("a", "line one line two")),
    ("literal", b"---\nname: a\ndescription: |\n  line one\n  line two\n---\nB\n", ("a", "line one\nline two")),
    ("literal-strip", b"---\nname: a\ndescription: |-\n  line one\n  line two\n---\nB\n", ("a", "line one\nline two")),
    ("extra-keys-nested", b"---\nname: a\nmetadata:\n  k: v\n  j: \"x: y\"\norigin: ECC\ndescription: D\n---\nB\n", ("a", "D")),
    ("crlf-file", b"---\r\nname: a\r\ndescription: Crlf text\r\n---\r\nB\r\n", ("a", "Crlf text")),
]
PARSE_ERR = [
    ("no-front-matter", b"just a body\n"),
    ("unterminated", b"---\nname: a\ndescription: D\nbody never closes\n"),
    ("duplicate-description", b"---\nname: a\ndescription: D\ndescription: E\n---\nB\n"),
    ("duplicate-name", b"---\nname: a\nname: b\ndescription: D\n---\nB\n"),
    ("description-no-value", b"---\nname: a\ndescription:\n---\nB\n"),
    ("missing-description", b"---\nname: a\n---\nB\n"),
    ("plain-colon-space", b"---\nname: a\ndescription: has: colon\n---\nB\n"),
    ("block-scalar-no-lines", b"---\nname: a\ndescription: >\nnext: x\n---\nB\n"),
]


def parser_arms(g: str, mod) -> None:
    for label, raw, want in PARSE_OK:
        try:
            fields, body = mod.parse_frontmatter(raw)
        except Exception as exc:
            kit.fail(f"{g}:parse-{label}", f"valid shape raised {exc!r}")
            continue
        kit.check(f"{g}:parse-{label}", (fields.get("name"), fields.get("description")) == want and body.startswith(b"B"),
                  f"parsed {want[1]!r}", f"parsed {fields!r} body={body[:10]!r}, wanted {want!r}")
    for label, raw in PARSE_ERR:
        try:
            res = mod.parse_frontmatter(raw)
        except mod.ParseError as exc:
            kit.ok(f"{g}:parse-err-{label}", f"ParseError: {exc}")
        except Exception as exc:
            kit.fail(f"{g}:parse-err-{label}", f"raised {type(exc).__name__}, not ParseError")
        else:
            kit.fail(f"{g}:parse-err-{label}", f"returned {res!r} instead of ParseError (a guess)")


def verdict_arms(g: str, mod) -> None:
    root = kit.make_temp_dir("hi-verdict-")
    d = write_skill(root, "syn-ok", "name: syn-ok\ndescription: A host neutral skill.")
    comp, reason = mod.codex_compat_verdict(d)
    kit.check(f"{g}:rule-control", comp is True, f"control skill is compatible ({reason})", f"control skill rejected: {reason}")
    cases = [
        ("sibling-file", write_skill(root, "syn-sib", "name: syn-sib\ndescription: D.", extra=["notes.txt"]), "SKILL.md"),
        ("name-mismatch", write_skill(root, "syn-nm", "name: other-name\ndescription: D."), "name"),
        ("bad-name", write_skill(root, "Bad_Name", "name: Bad_Name\ndescription: D."), "name"),
        ("angle-bracket", write_skill(root, "syn-ang", 'name: syn-ang\ndescription: "uses <tags> here"'), "angle"),
        ("long-description", write_skill(root, "syn-long", "name: syn-long\ndescription: " + "x" * 1025), "1024"),
        ("no-front-matter", None, "front matter"),
        ("marker-ask", write_skill(root, "syn-m1", "name: syn-m1\ndescription: D.", "Use the AskUserQuestion tool.\n"), "AskUserQuestion"),
        ("marker-claude-home", write_skill(root, "syn-m2", "name: syn-m2\ndescription: D.", "Read ~/.claude/notes.md first.\n"), ".claude"),
        ("marker-mcp", write_skill(root, "syn-m3", "name: syn-m3\ndescription: D.", "Call mcp__server__tool now.\n"), "mcp__"),
        ("marker-slash", write_skill(root, "syn-m4", "name: syn-m4\ndescription: D.", "Run /cpp-sdd-os to start.\n"), "/cpp-sdd-os"),
        ("marker-subagent", write_skill(root, "syn-m5", "name: syn-m5\ndescription: D.", "Set subagent_type to general.\n"), "subagent_type"),
    ]
    for label, path, needle in cases:
        if path is None:
            path = root / "syn-nofm"
            path.mkdir()
            (path / "SKILL.md").write_bytes(b"no front matter at all\n")
        comp, reason = mod.codex_compat_verdict(path)
        kit.check(f"{g}:rule-{label}", comp is False and needle in reason,
                  f"incompatible, reason names {needle!r}: {reason}", f"wrong verdict ({comp}, {reason!r}); wanted incompatible naming {needle!r}")
    # a marker inside an HTML comment is provenance, never an instruction
    d = write_skill(root, "syn-cmt", "name: syn-cmt\ndescription: D.", "<!-- copy into ~/.claude/skills -->\nplain\n")
    comp, reason = mod.codex_compat_verdict(d)
    kit.check(f"{g}:rule-html-comment", comp is True, "a marker inside an HTML comment does not make a skill incompatible",
              f"html-comment provenance wrongly rejected: {reason}")
    # a plain path that merely contains the slash-command word is not a slash command
    d = write_skill(root, "syn-path", "name: syn-path\ndescription: D.", "See modules/liveness/reachability.py for it.\n")
    comp, reason = mod.codex_compat_verdict(d)
    kit.check(f"{g}:rule-path-not-slash", comp is True, "modules/liveness/... is a path, not the /liveness command",
              f"path wrongly read as a slash command: {reason}")


def gate_declaration():
    g = "V-HI-SKILLS-DECLARATION"
    mod = skills_mod()
    parser_arms(g, mod)
    verdict_arms(g, mod)

    inv = json.loads((PP / INV_REL).read_text(encoding="utf-8"))
    items = inv["items"]
    n_dirs = len([p for p in (PP / "skills").iterdir() if p.is_dir() and (p / "SKILL.md").is_file()])
    kit.check(f"{g}:inventory-complete", len(items) == n_dirs and all(declared(i) is not None for i in items),
              f"all {len(items)} skills carry a hosts.codex object",
              f"inventory has {len(items)} items for {n_dirs} skill dirs / an item has no hosts.codex")
    ncomp = sum(1 for i in items if declared(i) and declared(i).get("compatible") is True)
    ninc = sum(1 for i in items if declared(i) and declared(i).get("compatible") is False)
    kit.check(f"{g}:both-classes", ncomp >= 1 and ninc >= 1,
              f"both classes are present: {ncomp} compatible, {ninc} incompatible",
              f"single class only ({ncomp} compatible, {ninc} incompatible); the gate would prove nothing")
    probs = declaration_mismatches(PP, mod)
    kit.check(f"{g}:declaration-equals-recompute", not probs,
              f"all {len(items)} committed declarations equal the recomputed verdict and reason",
              f"{len(probs)} declaration(s) disagree: {probs[:3]}")

    # control: the temp repo copy is clean before any mutant touches it
    base = kit.make_temp_repo()
    kit.check(f"{g}:temp-repo-clean", not declaration_mismatches(base, mod, require_dirs=False),
              "unmutated temp repo agrees with the rule (the mutants below start from a green baseline)",
              "unmutated temp repo already disagrees")
    name = first_compatible(base)
    if not kit.check(f"{g}:has-compatible", bool(name), f"mutant target skill: {name}", "no compatible skill to mutate"):
        return

    def flip(data):
        for it in data["items"]:
            if it["name"] == name:
                it["hosts"]["codex"]["compatible"] = False
    m1 = kit.make_temp_repo()
    edit_inventory(m1, flip)
    p1 = declaration_mismatches(m1, mod, require_dirs=False)
    kit.check(f"{g}:mutant-flipped-flag", any(name in p for p in p1), "flipped compatible flag goes RED",
              "a flipped compatible flag was not detected")

    def reason_only(data):
        for it in data["items"]:
            if it["name"] == name:
                it["hosts"]["codex"]["reason"] = "hand-edited reason"
    m1b = kit.make_temp_repo()
    edit_inventory(m1b, reason_only)
    kit.check(f"{g}:mutant-edited-reason", any(name in p for p in declaration_mismatches(m1b, mod, require_dirs=False)),
              "a hand-edited reason string goes RED", "a hand-edited reason was not detected")

    m2 = kit.make_temp_repo()
    (m2 / "skills" / name / "extra.txt").write_text("sibling\n", encoding="utf-8")
    kit.check(f"{g}:mutant-sibling-file", any(name in p for p in declaration_mismatches(m2, mod, require_dirs=False)),
              "a compatible skill gaining a sibling file goes RED", "a sibling file was not detected")

    m3 = kit.make_temp_repo()
    sk = m3 / "skills" / name / "SKILL.md"
    sk.write_bytes(sk.read_bytes() + b"\nUse the AskUserQuestion tool.\n")
    kit.check(f"{g}:mutant-claude-marker", any(name in p for p in declaration_mismatches(m3, mod, require_dirs=False)),
              "a compatible skill body gaining a Claude-only marker goes RED", "a Claude-only marker was not detected")

    # a skill with no hosts.codex key is not projected (control: with the key it is)
    from modules.host_interop import codex_installer as ci
    ctl = kit.make_temp_repo()
    res = mod.plan(ci.Context(ctl, kit.make_temp_dir("hi-ch-"), True))
    kit.check(f"{g}:declared-is-projected", any(a.rel == f"skills/{name}/SKILL.md" for a in res.actions),
              "control: a declared skill is projected", "control failed: declared skill not projected")

    def drop(data):
        for it in data["items"]:
            if it["name"] == name:
                it["hosts"] = {}
    nokey = kit.make_temp_repo()
    edit_inventory(nokey, drop)
    res = mod.plan(ci.Context(nokey, kit.make_temp_dir("hi-ch-"), True))
    kit.check(f"{g}:absent-key-not-projected", not any(a.rel == f"skills/{name}/SKILL.md" for a in res.actions),
              "a skill with no hosts.codex key is not projected", "a skill with no hosts.codex key was projected")


GATES = {
    "V-HI-SKILLS-DECLARATION": gate_declaration,
}
