"""Skills inventory (tools/_inventory/skills.json) and the Codex skills projector.

A skill is projected into CODEX_HOME/skills/<name>/SKILL.md only when the inventory declares
hosts.codex.compatible == true for it (absent declaration = not projected). The projector rewrites the
front matter to exactly `name` plus a double-quoted `description` (Phase 1 HIP-SKILL-VALIDATE: an
unquoted ": " breaks Codex's validator) and copies the body bytes unchanged. Anything it cannot parse
unambiguously is REJECTED (fail closed), never copied.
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


class SkillParseError(ValueError):
    pass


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


def write_inventory(repo) -> Path:
    repo = Path(repo)
    p = repo / INVENTORY_REL
    prior = None
    if p.is_file():
        prior = load_inventory(repo)
    data = build_inventory(repo, prior)
    text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode("utf-8"))
    return p


def _scalar(value: str, key: str) -> str:
    v = (value or "").strip()
    if not v:
        raise SkillParseError(f"{key}: empty value")
    if v[0] in "|>":
        raise SkillParseError(f"{key}: block scalar is ambiguous")
    if v[0] == '"':
        try:
            out = json.loads(v)
        except ValueError as exc:
            raise SkillParseError(f"{key}: bad double-quoted scalar ({exc})")
        if not isinstance(out, str):
            raise SkillParseError(f"{key}: not a string")
        return out
    if v[0] == "'":
        if len(v) < 2 or v[-1] != "'":
            raise SkillParseError(f"{key}: bad single-quoted scalar")
        return v[1:-1].replace("''", "'")
    if ": " in v or " #" in v or v.endswith(":") or v[0] in "[]{}&*!%@`":
        raise SkillParseError(f"{key}: plain scalar is ambiguous")
    return v


def parse_skill(raw: bytes) -> tuple[dict, bytes]:
    """Return ({name, description}, body bytes) or raise SkillParseError."""
    m = _FM_RE.match(raw)
    if not m:
        raise SkillParseError("no front matter block")
    try:
        fm = m.group(1).decode("utf-8")
    except UnicodeDecodeError:
        raise SkillParseError("front matter is not UTF-8")
    fields: dict[str, str] = {}
    last_key = None
    for line in fm.split("\n"):
        line = line.rstrip("\r")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] in " \t":
            if last_key in ("name", "description"):
                raise SkillParseError(f"{last_key}: multi-line value is ambiguous")
            continue
        km = _KEY_RE.match(line)
        if not km:
            raise SkillParseError(f"unparsable front matter line: {line[:40]!r}")
        key = km.group(1)
        last_key = key
        if key in ("name", "description"):
            if key in fields:
                raise SkillParseError(f"{key}: duplicate key")
            fields[key] = _scalar(km.group(2), key)
    for need in ("name", "description"):
        if need not in fields:
            raise SkillParseError(f"missing {need}")
    return fields, raw[m.end():]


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
        src = repo / "skills" / name / "SKILL.md"
        try:
            fields, body = parse_skill(src.read_bytes())
            if fields["name"] != name:
                raise SkillParseError(f"name {fields['name']!r} != directory {name!r}")
            if not _NAME_RE.match(fields["name"]) or len(fields["name"]) > MAX_NAME:
                raise SkillParseError("name is not hyphen-case within 64 chars")
            desc = fields["description"]
            if len(desc) > MAX_DESC:
                raise SkillParseError(f"description {len(desc)} chars > {MAX_DESC}")
            if "<" in desc or ">" in desc:
                raise SkillParseError("description contains an angle bracket")
        except (SkillParseError, OSError) as exc:
            rejected.append(Rejected(name, str(exc)))
            continue
        actions.append(Action(f"skills/{name}/SKILL.md", _project(fields, body),
                              f"skills/{name}/SKILL.md", "skills projector"))
    return PlanResult(actions, rejected)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="skills inventory tooling")
    ap.add_argument("--write-inventory", action="store_true")
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]))
    args = ap.parse_args(argv)
    if not args.write_inventory:
        ap.error("nothing to do; pass --write-inventory")
    p = write_inventory(args.repo)
    print(f"wrote {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
