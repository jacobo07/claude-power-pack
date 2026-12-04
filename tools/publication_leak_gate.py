#!/usr/bin/env python3
"""Publication leak gate: run it on anything distilled from private work BEFORE it enters a public repo.

Categories it fails on:
  denylist   a term from a LOCAL denylist (client names, brands, people, seed keywords): one term or /regex/ per line,
             '#' comments. The denylist itself names the clients, so it NEVER lives in the repo; pass --denylist FILE or set
             PP_LEAK_DENYLIST. Matches are printed masked (first letter + length), so the gate's own log does not leak.
  email      any address except the --allow-email regex (default: example.com/org/net, noreply)
  phone      a run of 9+ digits, optionally grouped (international or national)
  domain     any hostname not on the domain allowlist (built-in public sources + --allow-domain)
  home_path  a path under a user's home (C:\\Users\\<name>\\..., /home/<name>/..., /Users/<name>/...)

Verdicts / exit codes: PASS 0 (denylist loaded, zero hits) | FAIL 1 | usage 2 | UNKNOWN 3 when no denylist was given:
without it the gate cannot see client names, and an absence claim over an unread list is not a PASS.

  python tools/publication_leak_gate.py PATH [PATH ...] [--denylist FILE] [--allow-domain D ...]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Iterator

PUBLIC_DOMAINS = {
    "example.com", "example.org", "example.net", "github.com", "githubusercontent.com", "reddit.com", "news.ycombinator.com",
    "ycombinator.com", "dataforseo.com", "anthropic.com", "claude.ai", "claude.com", "python.org", "pypi.org", "wikipedia.org",
    "google.com", "schema.org", "w3.org", "json-schema.org", "arctic-shift.photon-reddit.com", "fxtwitter.com", "x.com",
    "twitter.com", "hn.algolia.com", "opensource.org", "creativecommons.org", "keepachangelog.com", "semver.org",
}
EMAIL_RX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
# noreply senders are allowed only at public domains: `noreply@.*` used to pass noreply@<client-domain> as an email AND
# (being inside an email) as a domain.
DEFAULT_ALLOW_EMAIL = (r"^(?:[^@]*@example\.(?:com|org|net)|(?:noreply|no-reply)@(?:[\w-]+\.)*(?:github\.com|anthropic\.com)"
                       r"|.*@users\.noreply\.github\.com)$")
PHONE_RX = re.compile(r"(?<![\w.])\+?\d(?:[ .-]?\d){8,13}(?![\w.])")
# hostname: at least one dot, a known-looking TLD, not a file name (we skip common source/data extensions).
# '/' is NOT in the lookbehind: with it, every host written as a URL (https://host.es/x) or after www. was never matched.
DOMAIN_RX = re.compile(r"(?<![\w@.-])((?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:com|net|org|io|ai|es|co|uk|de|fr|it|eu|app|dev|info|biz|me|us|ca|au|nl|pt|ch|travel|law|legal|abogado|lawyer|car|cars|auto)\b)(?![\w-])", re.I)
FILE_EXT = re.compile(r"\.(?:py|md|json|jsonl|txt|csv|ts|js|yml|yaml|toml|html|css|sh|ps1|db|sqlite|log|patch|png|jpg|svg)$", re.I)
HOME_RX = re.compile(r"(?:[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s]+|/home/[^/\s]+|/Users/[^/\s]+)[\\/]")


def load_denylist(path: str | None) -> list[re.Pattern] | None:
    p = path or os.environ.get("PP_LEAK_DENYLIST")
    if not p:
        return None
    pats = []
    for raw in Path(p).read_text(encoding="utf-8-sig").splitlines():   # -sig: a BOM must not swallow the first term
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


def _domain_ok(host: str, allowed: set[str]) -> bool:
    h = host.lower().rstrip(".")
    return any(h == d or h.endswith("." + d) for d in allowed)


def scan_text(text: str, deny: list[re.Pattern], allowed: set[str], allow_email: re.Pattern) -> Iterator[tuple[int, str, str]]:
    for i, line in enumerate(text.splitlines(), 1):
        for pat in deny:
            for m in pat.finditer(line):
                yield i, "denylist", _mask(m.group(0))
        for m in EMAIL_RX.finditer(line):
            if not allow_email.match(m.group(0)):
                yield i, "email", _mask(m.group(0))
        emails = {m.span() for m in EMAIL_RX.finditer(line)}
        for m in DOMAIN_RX.finditer(line):
            host = m.group(1)
            inside_email = any(a <= m.start() < b for a, b in emails)
            if inside_email or FILE_EXT.search(host) or _domain_ok(host, allowed):
                continue
            yield i, "domain", _mask(host)
        for m in PHONE_RX.finditer(line):
            digits = re.sub(r"\D", "", m.group(0))
            if len(digits) >= 9 and not re.fullmatch(r"(19|20)\d{6,}", digits):   # skip dates/timestamps like 20261201...
                yield i, "phone", _mask(m.group(0))
        for m in HOME_RX.finditer(line):
            yield i, "home_path", _mask(m.group(0))


def _files(paths: list[str]) -> Iterator[tuple[Path, Path]]:
    """(file, root it was found under). Directory mode used to keep only a suffix allowlist, so README, .rst, .xml, .sql
    and the like were skipped and the verdict was still PASS; every file is now read and _decode() decides."""
    for p in map(Path, paths):
        if p.is_dir():
            yield from ((f, p) for f in sorted(p.rglob("*")) if f.is_file())
        elif p.is_file():
            yield p, p.parent
        else:
            raise FileNotFoundError(str(p))


def _decode(raw: bytes) -> str | None:
    """Text of a file, or None when it is binary. UTF-16 (BOM, as PowerShell 5.1 writes) is decoded, not read as NULs."""
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", errors="replace")
    if b"\x00" in raw[:8192]:
        return None
    return raw.decode("utf-8", errors="replace")


def _mask_terms(s: str, deny: list[re.Pattern]) -> str:
    for pat in deny:
        s = pat.sub(lambda m: _mask(m.group(0)), s)
    return s


def run(paths: list[str], denylist: str | None = None, allow_domains: tuple[str, ...] = (),
        allow_email: str = DEFAULT_ALLOW_EMAIL) -> tuple[str, list[dict]]:
    deny = load_denylist(denylist)
    allowed = PUBLIC_DOMAINS | {d.lower() for d in allow_domains}
    aem = re.compile(allow_email, re.I)
    hits = []
    for f, root in _files(paths):
        shown = _mask_terms(str(f), deny or [])   # the report must not itself leak a client-named path
        rel = str(f.relative_to(root)) if f != root else f.name
        for pat in deny or []:                    # file and directory names are published too
            for m in pat.finditer(rel):
                hits.append({"file": shown, "line": 0, "category": "denylist_path", "match": _mask(m.group(0))})
        text = _decode(f.read_bytes())
        if text is None:
            continue
        for line, cat, masked in scan_text(text, deny or [], allowed, aem):
            hits.append({"file": shown, "line": line, "category": cat, "match": masked})
    if hits:
        return "FAIL", hits
    return ("PASS" if deny is not None else "UNKNOWN"), hits


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="publication leak gate")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--denylist")
    ap.add_argument("--allow-domain", action="append", default=[])
    ap.add_argument("--allow-email", default=DEFAULT_ALLOW_EMAIL)
    a = ap.parse_args(argv)
    try:
        verdict, hits = run(a.paths, a.denylist, tuple(a.allow_domain), a.allow_email)
    except (FileNotFoundError, OSError) as e:
        print(json.dumps({"verdict": "ERROR", "error": str(e)}))
        return 2
    by_cat: dict[str, int] = {}
    for h in hits:
        by_cat[h["category"]] = by_cat.get(h["category"], 0) + 1
    print(json.dumps({"verdict": verdict, "hits": len(hits), "by_category": by_cat, "first": hits[:40],
                      "note": None if verdict != "UNKNOWN" else "no denylist: client names were not checked"}, indent=1))
    return {"PASS": 0, "FAIL": 1, "UNKNOWN": 3}[verdict]


if __name__ == "__main__":
    sys.exit(main())
