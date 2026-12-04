#!/usr/bin/env python3
"""SDD-OS task-to-spec binding -- closes RC-2 (BL-SDD-ACT-001).

The pre-existing spec gate asked "does this repo contain a spec-shaped
file?". It accepted any `vault/plans/*.md`, so a repo with 131 historical
plan files (KobiiCraft) passed the gate forever, for every future task,
on files describing unrelated work. The question it must ask is "does
THIS TASK have a spec?".

Binding contract (Owner decision OD-1, 2026-07-26): a spec DECLARES what
it covers in front matter. A task binds to a spec when the task's tokens
contain every sub-token of at least one `covers` entry.

    ---
    title: Waitlist gate rework
    covers: [waitlist, signup-flow, gate]
    tier: 2
    ---

A spec with no `covers` key binds to nothing. That is deliberate: the
27 repos whose gate was auto-satisfied by undeclared plan files stop
passing silently, which is the defect being closed. `infer_covers()`
exists to make migration cheap, but it never writes on its own -- an
inferred value is a suggestion to a human, not a binding.

Stdlib only, cwd-relative, no hardcoded paths (E11). Works in any repo.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

# Spec locations honored, in priority order. Superset of the legacy
# spec_gate.SPEC_GLOBS so no existing location loses eligibility -- the
# narrowing happens on `covers`, not on where a spec may live.
SPEC_GLOBS: tuple[str, ...] = (
    ".specify/specs/*/spec.md",
    "vault/specs/*.md",
    "vault/plans/*.md",
    "docs/specs/*.md",
    "*.prd.md",
    "spec.md", "SPEC.md", "PRD.md", "requirements.md",
    "docs/spec.md", "docs/PRD.md", "docs/requirements.md",
)

# Bilingual: the Owner's prompts mix English and Spanish, so a
# single-language stoplist would leak connectives into the token set and
# make every spec match every task.
_STOPWORDS: frozenset[str] = frozenset("""
the and for with from this that then than into onto over under also
are was were will would should could must can may not but any all
each other more most some such only own same too very just now
new add fix use using make made get set put run task work code file
files repo project system need needs want sure please
para por con sin desde hasta este esta esto esos esas como cual
que qué los las una unos unas del les son ser estar hacer
todo toda todos todas cada otro otra donde cuando porque pero
mas más muy solo sólo ya sea si no nuevo nueva
create creating build building implement implementing update updating
change changing improve improving refactor refactoring support
crear crea construir implementar actualizar cambiar mejorar
""".split())
# Action verbs belong in the stoplist, not in `covers`. A spec declaring
# `covers: [create]` would bind to nearly every task -- which is RC-2
# wearing a different hat. Empirically caught 2026-07-26: infer_covers()
# on "create a new billing integration module" proposed 'create' as its
# first entry.

_TOKEN_RX = re.compile(r"[a-z0-9]+")
_FM_FENCE = "---"
_MIN_TOKEN_LEN = 3


@dataclass
class SpecBinding:
    """Result of resolving a task against the repo's declared specs."""
    bound: bool
    spec_path: Path | None = None
    covers: tuple[str, ...] = ()
    matched: tuple[str, ...] = ()
    reason: str = ""
    candidates_seen: int = 0
    undeclared: tuple[Path, ...] = field(default_factory=tuple)
    # W3: how much the match can be trusted. `bound` is True only for STRONG/REFERENCED.
    strength: str = "UNBOUND"     # REFERENCED | STRONG | WEAK | AMBIGUOUS | UNBOUND
    alternatives: tuple[Path, ...] = field(default_factory=tuple)   # tied specs when AMBIGUOUS


def tokenize(text: str) -> set[str]:
    """Lowercase alnum tokens, stopwords and sub-3-char noise removed."""
    return {
        t for t in _TOKEN_RX.findall((text or "").lower())
        if len(t) >= _MIN_TOKEN_LEN and t not in _STOPWORDS
    }


def parse_front_matter(text: str) -> dict[str, object]:
    """Parse the leading `---` fenced block. Minimal YAML subset.

    Supports `key: value`, `key: [a, b]`, and a block list:

        key:
          - a
          - b

    Returns {} when there is no leading fence. Never raises: a malformed
    header yields the keys it could read, so one bad line cannot make a
    whole spec invisible.
    """
    if not text:
        return {}
    lines = text.splitlines()
    # Tolerate a UTF-8 BOM and blank lines before the fence.
    start = 0
    while start < len(lines) and not lines[start].strip().lstrip("﻿"):
        start += 1
    if start >= len(lines):
        return {}
    if lines[start].strip().lstrip("﻿") != _FM_FENCE:
        return {}

    out: dict[str, object] = {}
    pending_key: str | None = None
    for raw in lines[start + 1:]:
        stripped = raw.strip()
        if stripped == _FM_FENCE:
            break
        if not stripped or stripped.startswith("#"):
            continue
        # Continuation of a block list.
        if stripped.startswith("- ") and pending_key:
            item = stripped[2:].strip().strip("'\"")
            if item:
                cur = out.get(pending_key)
                if isinstance(cur, list):
                    cur.append(item)
                else:
                    out[pending_key] = [item]
            continue
        if ":" not in stripped:
            continue
        key, _, value = stripped.partition(":")
        key = key.strip().lower()
        value = value.strip()
        if not key:
            continue
        if not value:
            out[key] = []
            pending_key = key
            continue
        pending_key = None
        if value.startswith("[") and value.endswith("]"):
            items = [
                v.strip().strip("'\"")
                for v in value[1:-1].split(",")
            ]
            out[key] = [v for v in items if v]
        else:
            out[key] = value.strip("'\"")
    return out


def _as_entries(value: object) -> tuple[str, ...]:
    if isinstance(value, list):
        return tuple(str(v).strip() for v in value if str(v).strip())
    if isinstance(value, str) and value.strip():
        # Tolerate `covers: waitlist, signup-flow` written without braces.
        return tuple(v.strip() for v in value.split(",") if v.strip())
    return ()


_HEAD_BYTES = 16_384   # front matter lives at the top; a 1.6 MB plan corpus need not be read


def _head(spec_path: Path) -> str:
    with open(spec_path, "r", encoding="utf-8-sig", errors="replace") as fh:
        return fh.read(_HEAD_BYTES)


def read_covers(spec_path: Path) -> tuple[str, ...] | None:
    """Declared `covers` entries, or None when the spec declares none."""
    try:
        text = _head(spec_path)
    except OSError:
        return None
    fm = parse_front_matter(text)
    entries = _as_entries(fm.get("covers"))
    return entries or None


# OI L4c (2026-12-04): find_bound_spec runs on every non-trivial prompt (jit_skill_loader -> sdd_os) and
# read 436 spec heads each time: 1.8 s warm, 11 s cold on the laptop, inside a 3 s hook chain. The
# parsed `covers` is cached on disk keyed by (mtime_ns, size), so an edited spec is re-read and an
# unchanged one is not. Any cache fault falls back to reading the file. CPP_SDD_COVERS_CACHE=0 disables.
_COVERS_CACHE_VERSION = 1


def _covers_cache_path() -> Path | None:
    import os
    if os.environ.get("CPP_SDD_COVERS_CACHE", "1") == "0":
        return None
    return Path.home() / ".claude" / "cache" / "sdd_covers_cache.json"


def _load_covers_cache(path: Path | None) -> dict:
    if path is None:
        return {}
    try:
        import json
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("v") == _COVERS_CACHE_VERSION and isinstance(data.get("e"), dict):
            return data["e"]
    except (OSError, ValueError):
        pass
    return {}


def _save_covers_cache(path: Path | None, entries: dict) -> None:
    if path is None:
        return
    try:
        import json, os
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps({"v": _COVERS_CACHE_VERSION, "e": entries}), encoding="utf-8")
        os.replace(tmp, path)                   # atomic: concurrent panes never see a torn file
    except OSError:
        pass


def _cached_covers(spec: Path, cache: dict, dirty: list) -> tuple[str, ...] | None:
    try:
        st = spec.stat()
        key = str(spec.resolve()) if not spec.is_absolute() else str(spec)
    except OSError:
        return read_covers(spec)
    stamp = [st.st_mtime_ns, st.st_size]
    hit = cache.get(key)
    if isinstance(hit, list) and len(hit) == 3 and hit[:2] == stamp:
        return tuple(hit[2]) if hit[2] is not None else None
    covers = read_covers(spec)
    cache[key] = stamp + [list(covers) if covers is not None else None]
    dirty.append(key)
    return covers


def read_tier(spec_path: Path) -> int | None:
    """Declared `tier`, when the spec carries one."""
    try:
        text = spec_path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return None
    raw = parse_front_matter(text).get("tier")
    try:
        tier = int(str(raw).strip())
    except (TypeError, ValueError):
        return None
    return tier if 0 <= tier <= 3 else None


def entry_matches(entry: str, task_tokens: set[str]) -> bool:
    """A `covers` entry matches when ALL its sub-tokens are in the task.

    Multi-word entries (`signup-flow`, `spec gate`) are conjunctive on
    purpose: matching on any single sub-token would let a generic word
    like "gate" bind an unrelated spec, which is RC-2 in a new costume.
    """
    sub = tokenize(entry)
    if not sub:
        return False
    return sub.issubset(task_tokens)


def iter_candidates(cwd: Path,
                    globs: tuple[str, ...] = SPEC_GLOBS) -> list[Path]:
    """Every spec-shaped file in the repo, newest first, de-duplicated."""
    seen: set[Path] = set()
    found: list[Path] = []
    for pattern in globs:
        try:
            matches = cwd.glob(pattern)
        except (OSError, ValueError):
            continue
        for p in matches:
            try:
                if not p.is_file():
                    continue
                resolved = p.resolve()
            except OSError:
                continue
            if resolved in seen:
                continue
            seen.add(resolved)
            found.append(p)
    return found


_RANK = {"WEAK": 1, "STRONG": 2, "REFERENCED": 3}


def _named_in(needle: str, haystack: str) -> bool:
    """`needle` occurs in `haystack` as a whole path/file token, not inside a longer name
    ("ready.md" must not be found inside "billing-ready.md")."""
    # Plain substring first: the regex can only match where the substring occurs, and on a 400-spec
    # repo almost no name is in the task, so this skips ~870 regex compiles per prompt (OI L4c).
    return bool(needle) and needle in haystack and re.search(
        r"(?<![\w.-])" + re.escape(needle) + r"(?![\w-])", haystack) is not None


def _referenced(spec: Path, root: Path, low_task: str) -> bool:
    """The task names this spec by repo-relative path or by file name.

    Candidates come from `root.glob`, so they are already root-prefixed; no
    `resolve()` (two per candidate cost ~125 ms on 203 specs on Windows).
    """
    try:
        rel = spec.relative_to(root).as_posix().lower()
    except ValueError:
        rel = ""
    return _named_in(rel, low_task) or _named_in(spec.name.lower(), low_task)


def _active_feature(root: Path) -> str | None:
    """Spec Kit's own active-feature identity: SPECIFY_FEATURE, else the git branch.

    Spec Kit specs never declare `covers`; their binding is the feature directory named like
    the branch (`.specify/specs/<branch>/spec.md`). Using Spec Kit's rule -- not the newest
    file -- keeps the JIT's Spec Kit injection without restoring mtime authority.
    """
    import os
    env = (os.environ.get("SPECIFY_FEATURE") or "").strip()
    if env:
        return env
    try:
        git = root / ".git"
        if git.is_file():                       # worktree: "gitdir: <path>"
            line = git.read_text(encoding="utf-8").strip()
            git = Path(line.partition(":")[2].strip()) if line.startswith("gitdir:") else None
        head = (git / "HEAD").read_text(encoding="utf-8").strip() if git else ""
    except OSError:
        return None
    return head.partition("refs/heads/")[2] or None if head.startswith("ref:") else None


def _speckit_feature(spec: Path, root: Path) -> str | None:
    """`<feature>` when `spec` is `.specify/specs/<feature>/spec.md`, else None."""
    try:
        parts = spec.relative_to(root).parts
    except ValueError:
        return None
    if len(parts) == 4 and parts[:2] == (".specify", "specs") and parts[3] == "spec.md":
        return parts[2]
    return None


def find_bound_spec(task_description: str,
                    cwd: Path | str | None = None,
                    globs: tuple[str, ...] = SPEC_GLOBS) -> SpecBinding:
    """Resolve the spec that covers THIS task, if any.

    Every candidate is scored REFERENCED (the task names the file) > STRONG
    (a multi-token entry, or two entries, match) > WEAK (one single-word
    entry). The top level decides; a tie at the top is AMBIGUOUS and names
    no spec. Modification time is never consulted: newer is not more
    relevant (W3 gap 6). Specs without `covers` are reported in
    `undeclared` and bind only when the task names them explicitly.
    """
    root = Path(cwd) if cwd else Path.cwd()
    task_tokens = tokenize(task_description)
    candidates = iter_candidates(root, globs)

    if not candidates:
        return SpecBinding(
            bound=False, reason="no spec-shaped file in this repo",
            candidates_seen=0)

    # Deterministic and deliberately NON-semantic: path order only fixes the
    # order of names in a message, it never picks a winner.
    candidates.sort(key=lambda p: p.as_posix().lower())

    # W3: every candidate is scored, then the strongest level decides. Newest-wins on the
    # first match (the old loop) let one shared generic word bind an unrelated spec (D2) and
    # silently picked between equally good specs.
    low_task = (task_description or "").lower().replace("\\", "/")
    undeclared: list[Path] = []
    scored: list[tuple[int, Path, tuple, tuple]] = []
    active: list[str | None] = []               # resolved lazily: most repos have no Spec Kit
    cache_path = _covers_cache_path()
    cache = _load_covers_cache(cache_path)
    dirty: list[str] = []
    for spec in candidates:
        covers = _cached_covers(spec, cache, dirty)
        if _referenced(spec, root, low_task):
            scored.append((_RANK["REFERENCED"], spec, covers or (), ()))
            continue
        feature = _speckit_feature(spec, root)
        if feature is not None:
            if not active:
                active.append(_active_feature(root))
            if active[0] == feature:
                scored.append((_RANK["STRONG"], spec, covers or (), (f"spec-kit:{feature}",)))
                continue
        if covers is None:
            undeclared.append(spec)
            continue
        matched = tuple(e for e in covers if entry_matches(e, task_tokens))
        if matched:
            strong = len(matched) >= 2 or any(len(tokenize(e)) >= 2 for e in matched)
            scored.append((_RANK["STRONG" if strong else "WEAK"], spec, covers, matched))
    if dirty:
        _save_covers_cache(cache_path, cache)

    if scored:
        top = max(s[0] for s in scored)
        best = [s for s in scored if s[0] == top]
        level = next(k for k, v in _RANK.items() if v == top)
        alternatives = tuple(b[1] for b in best)
        if len(best) > 1 and level in ("REFERENCED", "STRONG"):
            # spec_path stays None: any one of them would be a guess, and a consumer that
            # reads spec_path without checking strength must get nothing, not the newest.
            return SpecBinding(
                bound=False,
                reason=(f"{len(best)} specs match equally ({level}): "
                        f"{[b[1].name for b in best]} -- name one explicitly"),
                candidates_seen=len(candidates), undeclared=tuple(undeclared),
                strength="AMBIGUOUS", alternatives=alternatives)
        if level == "WEAK":
            # Never bound. A lone weak candidate is named so the directive can point at it;
            # several are listed and none is chosen.
            only = best[0] if len(best) == 1 else None
            return SpecBinding(
                bound=False, spec_path=only[1] if only else None,
                covers=only[2] if only else (), matched=only[3] if only else (),
                reason=(f"weak: {[b[1].name for b in best]} share only one single-word "
                        f"`covers` entry with the task -- too generic to trust"),
                candidates_seen=len(candidates), undeclared=tuple(undeclared),
                strength="WEAK", alternatives=alternatives)
        _, spec, covers, matched = best[0]
        why = (f"task names {spec.name}" if level == "REFERENCED"
               else f"covers {list(matched)} present in task")
        return SpecBinding(
            bound=True, spec_path=spec, covers=covers,
            matched=matched, reason=why, candidates_seen=len(candidates),
            undeclared=tuple(undeclared), strength=level)

    declared = len(candidates) - len(undeclared)
    if declared == 0:
        reason = (f"{len(undeclared)} spec-shaped file(s) found, none "
                  f"declares `covers` -- none can bind to a task")
    else:
        reason = (f"{len(candidates)} spec(s) scanned ({declared} declared); "
                  f"no `covers` entry matches this task")
    return SpecBinding(
        bound=False, reason=reason, candidates_seen=len(candidates),
        undeclared=tuple(undeclared))


def infer_covers(task_description: str, top_n: int = 6) -> list[str]:
    """Suggest `covers` entries from a task description.

    Suggestion only -- never written automatically. Order is first
    appearance in the task, which reads more naturally to a human
    reviewer than frequency order on a one-line task.
    """
    seen: list[str] = []
    for tok in _TOKEN_RX.findall((task_description or "").lower()):
        if len(tok) < _MIN_TOKEN_LEN or tok in _STOPWORDS:
            continue
        if tok not in seen:
            seen.append(tok)
        if len(seen) >= top_n:
            break
    return seen


__all__ = [
    "SPEC_GLOBS",
    "SpecBinding",
    "tokenize",
    "parse_front_matter",
    "read_covers",
    "read_tier",
    "entry_matches",
    "iter_candidates",
    "find_bound_spec",
    "infer_covers",
]
