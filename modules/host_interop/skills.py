"""Skills inventory (tools/_inventory/skills.json) and the Codex skills projector.

A skill is projected into CODEX_HOME/skills/<name>/SKILL.md only when the inventory declares
hosts.codex.compatible == true for it (absent declaration = not projected). The declaration is recomputed
from disk by a rule (codex_compat_verdict); the projector rewrites the front matter to exactly `name` plus a
double-quoted `description` (Phase 1 HIP-SKILL-VALIDATE: an unquoted ": " breaks Codex's validator) and copies
the body bytes unchanged. Anything it cannot parse unambiguously is REJECTED (fail closed), never copied.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

INVENTORY_REL = "tools/_inventory/skills.json"
SCHEMA = "host-interop-skills/1"
CODEX_PROJECTOR = True
PROJECTOR_ORDER = 10
MAX_DESC = 1024
MAX_NAME = 64
_NAME_RE = re.compile(r"^[a-z0-9-]+$")
_DIRNAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_KEY_RE = re.compile(r"^([A-Za-z0-9_-]+):(?:[ \t]+(.*))?$")
_FM_RE = re.compile(rb"---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)
_BLOCK_HDR_RE = re.compile(r"^([|>])(-?)(?:[ \t]+#.*)?$")


class ParseError(ValueError):
    """Front matter (or a skill directory) that cannot be read unambiguously. Never a guess."""


SkillParseError = ParseError  # name used by the 02-01 tracer


def _lf_sha256(data: bytes) -> str:
    lf = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(lf).hexdigest()


def load_inventory(repo) -> dict:
    p = Path(repo) / INVENTORY_REL
    data = json.loads(p.read_text(encoding="utf-8"))
    if data.get("schema") != SCHEMA or not isinstance(data.get("items"), list):
        raise ValueError(f"{p}: not a {SCHEMA} inventory")
    return data


def build_inventory(repo, prior=None) -> dict:
    repo = Path(repo)
    prior_hosts = {it["name"]: it.get("hosts", {}) for it in (prior or {}).get("items", [])}
    items = []
    skills_dir = repo / "skills"
    for d in sorted((p for p in skills_dir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()),
                    key=lambda p: p.name):
        items.append({
            "name": d.name,
            "path": f"skills/{d.name}/SKILL.md",
            "source": "pp-repo",
            "tag": "pp-original",
            "sha256": _lf_sha256((d / "SKILL.md").read_bytes()),
            "hosts": prior_hosts.get(d.name, {}),
        })
    return {"schema": SCHEMA, "items": items}


def _write_inventory_data(repo, data: dict) -> Path:
    p = Path(repo) / INVENTORY_REL
    text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode("utf-8"))
    return p


def write_inventory(repo) -> Path:
    repo = Path(repo)
    prior = load_inventory(repo) if (repo / INVENTORY_REL).is_file() else None
    return _write_inventory_data(repo, build_inventory(repo, prior))


# --------------------------------------------------------------------------- front matter parser

def _scalar(value: str, key: str) -> str:
    v = (value or "").strip()
    if not v:
        raise ParseError(f"{key}: empty value")
    if v[0] in "|>":
        raise ParseError(f"{key}: unsupported block scalar header {v!r}")
    if v[0] == '"':
        try:
            out = json.loads(v)
        except ValueError as exc:
            raise ParseError(f"{key}: bad double-quoted scalar ({exc})")
        if not isinstance(out, str):
            raise ParseError(f"{key}: not a string")
        return out
    if v[0] == "'":
        if len(v) < 2 or v[-1] != "'":
            raise ParseError(f"{key}: bad single-quoted scalar")
        return v[1:-1].replace("''", "'")
    if ": " in v or " #" in v or v.endswith(":") or v[0] in "[]{}&*!%@`":
        raise ParseError(f"{key}: plain scalar is ambiguous")
    return v


def _block_scalar(lines: list, i: int, style: str, key: str) -> tuple:
    """Literal (|) or folded (>) block scalar whose content starts at lines[i]. Returns (text, next index).
    The trailing newline is dropped (Codex's validator strips descriptions too). Whatever this cannot decide
    exactly (tab indentation, more-indented folded lines) is a ParseError, never a guess."""
    j, content = i, []
    while j < len(lines):
        ln = lines[j]
        if not ln.strip():
            content.append("")
        elif ln[0] in " \t":
            content.append(ln)
        else:
            break
        j += 1
    real = [c for c in content if c]
    if not real:
        raise ParseError(f"{key}: block scalar has no content")
    if any(c.startswith("\t") for c in real):
        raise ParseError(f"{key}: tab indentation in a block scalar is ambiguous")
    indent = min(len(c) - len(c.lstrip(" ")) for c in real)
    rows = [c[indent:] if c else "" for c in content]
    while rows and rows[-1] == "":
        rows.pop()
    if style == "|":
        return "\n".join(rows), j
    if any(r.startswith(" ") for r in rows):
        raise ParseError(f"{key}: more-indented line in a folded scalar is ambiguous")
    text, line, blanks = "", [], 0
    for r in rows:
        if r == "":
            blanks += 1
            continue
        if blanks:
            text += " ".join(line) + "\n" * blanks
            line, blanks = [], 0
        line.append(r)
    return text + " ".join(line), j


def parse_frontmatter(raw: bytes) -> tuple:
    """Return ({name, description}, body bytes) or raise ParseError. Other keys are ignored on purpose."""
    m = _FM_RE.match(raw)
    if not m:
        raise ParseError("no front matter block")
    try:
        fm = m.group(1).decode("utf-8")
    except UnicodeDecodeError:
        raise ParseError("front matter is not UTF-8")
    lines = [ln.rstrip("\r") for ln in fm.split("\n")]
    fields: dict = {}
    others: list = []
    last_key = None
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] in " \t":
            if last_key in ("name", "description"):
                raise ParseError(f"{last_key}: multi-line plain value is ambiguous")
            continue
        km = _KEY_RE.match(line)
        if not km:
            raise ParseError(f"unparsable front matter line: {line[:40]!r}")
        key = km.group(1)
        last_key = key
        if key not in ("name", "description"):
            others.append(key)
            continue
        if key in fields:
            raise ParseError(f"{key}: duplicate key")
        val = (km.group(2) or "").strip()
        if val[:1] in ("|", ">"):
            hm = _BLOCK_HDR_RE.match(val)
            if not hm:
                raise ParseError(f"{key}: unsupported block scalar header {val!r}")
            fields[key], i = _block_scalar(lines, i, hm.group(1), key)
            if not fields[key].strip():
                raise ParseError(f"{key}: empty value")
        else:
            fields[key] = _scalar(val, key)
    for need in ("name", "description"):
        if need not in fields:
            raise ParseError(f"missing {need}")
    fields["_dropped"] = others  # top-level keys the projection drops (not part of the name/description contract)
    return fields, raw[m.end():]


parse_skill = parse_frontmatter  # name used by the 02-01 tracer


# --------------------------------------------------------------------------- compatibility rule

# A marker means the body instructs a Claude-only mechanism, so Codex would read a skill it cannot follow.
CLAUDE_ONLY_MARKERS = (
    r"~/\.claude",
    r"\.claude[/\\]",
    r"CLAUDE_CONFIG_DIR",
    r"CLAUDE\.md",
    r"AskUserQuestion",
    r"\bSkill tool\b",
    r"\bTask tool\b",
    r"\bAgent tool\b",
    r"TodoWrite",
    r"\b(?:Pre|Post)ToolUse\b",
    r"\bSubagentStop\b",
    r"mcp__[A-Za-z0-9_-]+",
    r"(?<![\w/.~-])/(?:cpp-[\w-]+|ultra|gsd-[\w-]+|kclear|liveness|what-now)\b",
    r"subagent_type",
)
_MARKER_RES = tuple(re.compile(p) for p in CLAUDE_ONLY_MARKERS)
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
# Codex's validator rejects an unfinished-work tag in a description or alone on a body line outside a fence.
_UNFINISHED_TAG = "[" + "TO" + "DO:"
_UNFINISHED_LINE_RE = re.compile(r"[ ]{0,3}" + re.escape(_UNFINISHED_TAG) + r"[^\n]*\][ \t]*")
_FENCE_RE = re.compile(r"^[ \t]*(?:(?:[-+*]|\d+[.)])[ \t]+)?(`{3,}|~{3,})(.*)$")
COMPATIBLE_REASON = ("host-neutral single-file skill "
                     "(front matter parses, description within limits, no Claude-only marker)")


def _validate_fields(fields: dict, dirname: str) -> None:
    """Codex quick_validate.py rules on name and description, plus name == directory. Raises ParseError."""
    name, desc = fields["name"], fields["description"]
    if name != dirname:
        raise ParseError(f"name {name!r} != directory {dirname!r}")
    if not _NAME_RE.match(name) or name.startswith("-") or name.endswith("-") or "--" in name or len(name) > MAX_NAME:
        raise ParseError("name is not hyphen-case within 64 chars")
    if len(desc) > MAX_DESC:
        raise ParseError(f"description {len(desc)} chars > {MAX_DESC}")
    if "<" in desc or ">" in desc:
        raise ParseError("description contains an angle bracket")
    if desc.strip().startswith(_UNFINISHED_TAG):
        raise ParseError("description is an unfinished-work tag")


def _first_marker(body: bytes):
    """First Claude-only marker in the body, or None. An HTML comment is provenance, never an instruction."""
    text = _HTML_COMMENT_RE.sub("", body.decode("utf-8", "replace"))
    for rx in _MARKER_RES:
        m = rx.search(text)
        if m:
            return m.group(0)
    return None


def _unfinished_line_in_body(body: bytes) -> bool:
    fence = None
    for line in body.decode("utf-8", "replace").splitlines():
        f = _FENCE_RE.match(line)
        if f:
            if fence is None:
                fence = f.group(1)
            elif f.group(1)[0] == fence[0] and len(f.group(1)) >= len(fence) and not f.group(2).strip():
                fence = None
            continue
        if fence is None and _UNFINISHED_LINE_RE.fullmatch(line):
            return True
    return False


def inspect_skill(skill_dir) -> tuple:
    """The compatibility rule. Returns (fields, body) or raises ParseError naming the first failing rule."""
    d = Path(skill_dir)
    if not _DIRNAME_RE.match(d.name):
        raise ParseError("unsafe skill name")
    extras = sorted(p.name for p in d.iterdir() if p.name != "SKILL.md")
    if extras:
        raise ParseError(f"directory holds more than SKILL.md: {', '.join(extras[:3])}")
    try:
        raw = (d / "SKILL.md").read_bytes()
    except OSError as exc:
        raise ParseError(f"SKILL.md unreadable: {exc.__class__.__name__}")
    try:
        fields, body = parse_frontmatter(raw)
    except ParseError as exc:
        raise ParseError(f"front matter: {exc}")
    _validate_fields(fields, d.name)
    if _unfinished_line_in_body(body):
        raise ParseError("body holds an unfinished-work tag line")
    marker = _first_marker(body)
    if marker is not None:
        raise ParseError(f"body names a Claude-only marker: {marker}")
    return fields, body


def codex_compat_verdict(skill_dir) -> tuple:
    """(compatible, reason). Pure: recomputed from the directory on disk, never from the inventory."""
    try:
        inspect_skill(skill_dir)
    except ParseError as exc:
        return False, str(exc)
    return True, COMPATIBLE_REASON


def declare_codex(repo) -> dict:
    """Rebuild the inventory from disk and rewrite hosts.codex for EVERY skill (other hosts keys preserved)."""
    repo = Path(repo)
    prior = load_inventory(repo) if (repo / INVENTORY_REL).is_file() else None
    data = build_inventory(repo, prior)
    for it in data["items"]:
        comp, reason = codex_compat_verdict(repo / "skills" / it["name"])
        hosts = dict(it.get("hosts") or {})
        hosts["codex"] = {"compatible": comp, "reason": reason}
        it["hosts"] = hosts
    _write_inventory_data(repo, data)
    return data


# --------------------------------------------------------------------------- projector

def _project(fields: dict, body: bytes) -> bytes:
    head = f"---\nname: {fields['name']}\ndescription: {json.dumps(fields['description'], ensure_ascii=False)}\n---\n"
    return head.encode("utf-8") + body


def plan(ctx):
    from .codex_installer import Action, PlanResult, Rejected

    repo = Path(ctx.repo)
    inv = load_inventory(repo)
    actions, rejected = [], []
    for item in sorted(inv["items"], key=lambda it: it["name"]):
        name = item["name"]
        cx = (item.get("hosts") or {}).get("codex")
        if not isinstance(cx, dict) or cx.get("compatible") is not True:
            continue
        if not _DIRNAME_RE.match(name):
            rejected.append(Rejected(name, "unsafe skill name"))
            continue
        try:
            raw = (repo / "skills" / name / "SKILL.md").read_bytes()
            if item.get("sha256") != _lf_sha256(raw):  # STALE-CHECK
                rejected.append(Rejected(name, f"inventory stale for skill {name}: SKILL.md changed after the "
                                               "inventory was built; rebuild with --declare-codex"))
                continue
            fields, body = inspect_skill(repo / "skills" / name)
        except (ParseError, OSError) as exc:
            rejected.append(Rejected(name, str(exc)))
            continue
        dropped = ", ".join(fields.get("_dropped") or ()) or "none"
        actions.append(Action(f"skills/{name}/SKILL.md", _project(fields, body),
                              f"skills/{name}/SKILL.md", f"skills projector; dropped front-matter keys: {dropped}"))
    return PlanResult(actions, rejected)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="skills inventory tooling")
    ap.add_argument("--write-inventory", action="store_true")
    ap.add_argument("--declare-codex", action="store_true",
                    help="recompute every skill's hosts.codex verdict from disk and rewrite the inventory")
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]))
    args = ap.parse_args(argv)
    if not (args.write_inventory or args.declare_codex):
        ap.error("nothing to do; pass --write-inventory or --declare-codex")
    if args.declare_codex:
        data = declare_codex(args.repo)
        comp = [it["name"] for it in data["items"] if it["hosts"]["codex"]["compatible"]]
        print(f"declared {len(data['items'])} skills: {len(comp)} compatible, {len(data['items']) - len(comp)} incompatible")
        dist: dict = {}
        for it in data["items"]:
            cx = it["hosts"]["codex"]
            if not cx["compatible"]:
                dist[cx["reason"]] = dist.get(cx["reason"], 0) + 1
        for reason, n in sorted(dist.items(), key=lambda kv: (-kv[1], kv[0])):
            print(f"  {n:3d}  {reason}")
        print("compatible: " + ", ".join(comp))
        return 0
    p = write_inventory(args.repo)
    print(f"wrote {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
