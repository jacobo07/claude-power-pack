#!/usr/bin/env python3
"""Pre-push client-name check (Check 3 of tools/git-hooks/pre-push). The PP repo on GitHub is PUBLIC.

Scans what a push would SEND -- the added lines and the file paths of every commit in the range -- for the terms of a
LOCAL denylist (client names, client domains). The denylist names the clients, so it is never in the repo:
  $PP_PUSH_DENYLIST, else ~/.config/claude-power-pack/push-denylist.txt   (one term or /regex/ per line, '#' comments)

Exit codes: 0 clean | 3 hits (the hook refuses the push) | 0 with an UNKNOWN notice when no denylist exists on this
machine (it cannot tell, so it says so instead of claiming clean) | 2 usage/git error (the hook refuses: fail closed).
Matches are printed masked (first letter + length) so the refusal message does not itself leak.
Bypass for one push: PP_LEAK_PUSH=off (announced in the output; use only after reading the hits).

  python tools/leak_prepush.py [--repo DIR] -- <git rev-list range...>     # e.g. -- A..B   or   -- B --not --remotes=origin
Gate: python tools/test_leak_prepush.py (V-LEAKPUSH-*).
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path


def denylist_path() -> Path:
    return Path(os.environ.get("PP_PUSH_DENYLIST") or Path.home() / ".config" / "claude-power-pack" / "push-denylist.txt")


def load_terms(p: Path) -> list[re.Pattern] | None:
    if not p.is_file():
        return None
    pats = []
    for raw in p.read_text(encoding="utf-8-sig").splitlines():
        t = raw.strip()
        if not t or t.startswith("#"):
            continue
        if len(t) > 2 and t.startswith("/") and t.endswith("/"):
            pats.append(re.compile(t[1:-1], re.I))
        else:
            pats.append(re.compile(r"(?<![A-Za-z0-9])" + re.escape(t) + r"(?![A-Za-z0-9])", re.I))
    return pats


def _mask(s: str) -> str:
    return f"{s[:1]}***({len(s)})"


def scan(repo: Path, rng: list[str], pats: list[re.Pattern]) -> list[tuple[str, str, str]]:
    """(commit, where, masked match) for every hit in added lines or paths of the commits in `rng`."""
    # --cc: a merge's own added lines (an "evil merge" resolution) are otherwise never shown.
    # --text: a blob git classes as binary (any NUL; UTF-16 as PowerShell 5.1 `>` writes) would print only
    # "Binary files differ"; with --text its bytes come through and the NUL-stripped form below reads UTF-16 ASCII.
    r = subprocess.run(["git", "log", "-p", "--cc", "--text", "--no-color", "--no-ext-diff", "--format=commit %H", *rng],
                       cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[:300])
    hits, cur, path = [], "?", "?"
    for line in r.stdout.splitlines():
        if line.startswith("commit "):
            cur = line[7:15]
            continue
        is_header = line.startswith(("+++ ", "--- ", "rename to ", "diff --git ", "diff --cc ", "diff --combined "))
        if is_header:
            if line.startswith("+++ "):
                path = line[6:] if line.startswith("+++ b/") else line[4:]
            target = line
        elif line.startswith("+"):
            target = line[1:]
        else:
            continue
        texts = (target, target.replace("\x00", "")) if "\x00" in target else (target,)
        found = [m.group(0) for t in texts for p in pats for m in p.finditer(t)]
        for term in dict.fromkeys(found):
            hits.append((cur, "path" if is_header else _mask_path(path, pats), _mask(term)))
    return hits


def _mask_path(path: str, pats: list[re.Pattern]) -> str:
    """The refusal message must not itself leak: a client name inside the file path is masked like the hit."""
    for p in pats:
        path = p.sub(lambda m: _mask(m.group(0)), path)
    return path


def scan_tags(repo: Path, rng: list[str], pats: list[re.Pattern]) -> list[tuple[str, str, str]]:
    """Hits in annotated TAG objects named in the range (tagger identity + tag message).

    `git log` peels a tag to its commit, and that commit is often already on the remote, so the range is empty and the
    tagger email and the message were published unscanned. Nested tags are followed to the commit.
    """
    hits = []
    for rev in rng:
        if rev.startswith(("-", "^")) or ".." in rev:
            continue
        obj = rev
        for _ in range(10):
            t = subprocess.run(["git", "cat-file", "-t", obj], cwd=repo, capture_output=True, text=True)
            if t.returncode or t.stdout.strip() != "tag":
                break
            body = subprocess.run(["git", "cat-file", "-p", obj], cwd=repo, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace")
            if body.returncode:
                raise RuntimeError(body.stderr.strip()[:300])
            for p in pats:
                for m in p.finditer(body.stdout):
                    hits.append((obj[:8], "tag", _mask(m.group(0))))
            nxt = re.match(r"object ([0-9a-f]{40})", body.stdout)
            if not nxt:
                break
            obj = nxt.group(1)
    return hits


def scan_meta(repo: Path, rng: list[str], pats: list[re.Pattern]) -> list[tuple[str, str, str]]:
    """(commit, where, masked match) for hits in the author/committer identities and the message of each commit.

    The diff scan above never reads them, and on 2026-12-02 the history rewrite found 7,156 commits whose author email
    carried a client domain (the global git user.email) while every file was already clean.
    """
    r = subprocess.run(["git", "log", "--no-color", "--format=%H%x00%an <%ae>%x00%cn <%ce>%x00%B%x1e", *rng],
                       cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[:300])
    hits = []
    for rec in r.stdout.split("\x1e"):
        if not rec.strip():
            continue
        parts = rec.strip("\n").split("\x00")
        if len(parts) != 4:
            # a message holding a NUL or \x1e would leave its tail unscanned: refuse rather than skip (rc 2)
            raise RuntimeError(f"unparseable commit record ({len(parts)} fields): cannot scan identity/message")
        sha, author, committer, msg = parts
        for where, text in (("author", author), ("committer", committer), ("message", msg)):
            for p in pats:
                for m in p.finditer(text):
                    hits.append((sha[:8], where, _mask(m.group(0))))
    return hits


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="pre-push client-name check")
    ap.add_argument("--repo", default=".")
    ap.add_argument("rng", nargs="+", help="rev-list range; pass it after '--' (it may contain --not --remotes=X)")
    a = ap.parse_args(argv)
    if os.environ.get("PP_LEAK_PUSH", "").lower() == "off":
        print("leak-prepush: BYPASSED by PP_LEAK_PUSH=off (client-name check not run for this push)", file=sys.stderr)
        return 0
    dl = denylist_path()
    pats = load_terms(dl)
    if pats is None:
        print(f"leak-prepush: UNKNOWN -- no local denylist at {dl}; client names NOT checked on this machine", file=sys.stderr)
        return 0
    try:
        repo = Path(a.repo)
        hits = scan(repo, a.rng, pats) + scan_meta(repo, a.rng, pats) + scan_tags(repo, a.rng, pats)
    except (RuntimeError, OSError) as e:
        print(f"leak-prepush: ERROR -- {e}", file=sys.stderr)
        return 2
    if not hits:
        return 0
    print(f"leak-prepush: {len(hits)} client-name hit(s) in what this push would publish:", file=sys.stderr)
    for c, where, m in hits[:25]:
        print(f"  {c} {where}: {m}", file=sys.stderr)
    print("  Anonymise (Tenant A..F, {alias:NAME} for local paths) and amend/fixup before pushing.", file=sys.stderr)
    return 3


if __name__ == "__main__":
    sys.exit(main())
