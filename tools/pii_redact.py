#!/usr/bin/env python3
"""JSON-safe email redaction for stores of acquired data (distilled from UDIE SI-INC-006).

Redact BEFORE anything acquired is stored or hashed. A plain regex pass over JSON can swallow the tail of an escape such as
a backslash-u sequence that precedes an address and leave invalid JSON; this redactor decodes JSON (or JSON lines), redacts
string by string and re-serialises with the serializer that reproduces the ORIGINAL bytes exactly. It is idempotent, and text
without an address comes back byte-identical (so a clean store keeps its hashes). The placeholder is typed (`[email]`).

Only email addresses are redacted. In UDIE every phone-number match was a published institutional hotline, not personal
data; add a pattern only after measuring what it would match in YOUR store.

CLI (exit codes: 0 clean / changed as asked, 1 `--check` found addresses, 2 usage or unredactable JSON):
  python tools/pii_redact.py --check PATH [PATH ...]     # report files holding an address, change nothing
  python tools/pii_redact.py --apply PATH [PATH ...]     # redact in place; prints {file: replaced} as JSON
  --allow REGEX   keep addresses matching it (default: none kept)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Iterator, Optional, Pattern, Tuple

EMAIL_RX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
EMAIL_PLACEHOLDER = "[email]"


def _sub(s: str, allow: Optional[Pattern] = None) -> Tuple[str, int]:
    """Replace every address not matched by `allow` (e.g. example.com fixtures, noreply senders)."""
    n = 0

    def rep(m: "re.Match[str]") -> str:
        nonlocal n
        if allow is not None and allow.match(m.group(0)):
            return m.group(0)
        n += 1
        return EMAIL_PLACEHOLDER

    return EMAIL_RX.sub(rep, s), n


def _redact_obj(o: Any, allow: Optional[Pattern]) -> Tuple[Any, int]:
    if isinstance(o, str):
        return _sub(o, allow)
    if isinstance(o, list):
        res = [_redact_obj(v, allow) for v in o]
        return [r[0] for r in res], sum(r[1] for r in res)
    if isinstance(o, dict):
        # Keys are redacted too: an address used as a key ({"ana@x.es": {...}}) used to survive with n=0, so --check passed.
        out, total = {}, 0
        for k, v in o.items():
            nk, kn = _sub(k, allow) if isinstance(k, str) else (k, 0)
            if nk in out:
                raise ValueError(f"redacting keys would merge two entries into {nk!r} and drop a value; needs a manual rule")
            nv, vn = _redact_obj(v, allow)
            out[nk] = nv
            total += kn + vn
        return out, total
    return o, 0


def _serializers() -> Iterator[dict]:
    for ascii_ in (True, False):
        for seps in (None, (",", ":")):
            for indent in (None, 1, 2):
                yield dict(ensure_ascii=ascii_, separators=seps, indent=indent)


def _json_doc(doc: str, allow: Optional[Pattern]) -> Optional[Tuple[str, int]]:
    """Redact one JSON document, re-serialised with the serializer that round-trips the original byte-exact; None if none does."""
    body = doc.rstrip("\n")
    tail = doc[len(body):]
    try:
        obj = json.loads(body)
    except ValueError:
        return None
    for kw in _serializers():
        if json.dumps(obj, **kw) == body:
            new_obj, n = _redact_obj(obj, allow)
            return json.dumps(new_obj, **kw) + tail, n
    return None


def _json_aware(text: str, allow: Optional[Pattern]) -> Optional[Tuple[str, int]]:
    whole = _json_doc(text, allow)
    if whole is not None:
        return whole
    out, total = [], 0
    for ln in text.split("\n"):
        if not ln.strip():
            out.append(ln)
            continue
        r = _json_doc(ln, allow)
        if r is None:
            return None
        out.append(r[0])
        total += r[1]
    return "\n".join(out), total


def _parses(s: str) -> bool:
    try:
        json.loads(s)
        return True
    except ValueError:
        return False


def _is_json(text: str) -> bool:
    if _parses(text):
        return True
    return bool(text.strip()) and all(_parses(l) for l in text.split("\n") if l.strip())


def redact_text(text: str, allow: Optional[Pattern] = None) -> Tuple[str, int]:
    """(redacted text, addresses replaced). Raises ValueError if the text is JSON that no pass can redact without breaking it."""
    if not EMAIL_RX.search(text):
        return text, 0
    aware = _json_aware(text, allow)
    if aware is not None:
        out, n = aware
    else:
        out, n = _sub(text, allow)
        if _is_json(text) and not _is_json(out):
            raise ValueError("redaction would break JSON that cannot be re-serialised byte-exact; needs a manual rule")
    # Final guard: whatever path ran, no non-allowed address may survive (the JSON-key gap returned n=0 silently).
    left = [m for m in EMAIL_RX.findall(out) if not (allow is not None and allow.match(m))]
    if left:
        raise ValueError(f"{len(left)} address(es) survived redaction; refusing to report clean")
    return out, n


def redact(text: str, allow: Optional[Pattern] = None) -> str:
    return redact_text(text, allow)[0]


def redact_bytes(raw: bytes, allow: Optional[Pattern] = None) -> bytes:
    """Redact a fetched payload before hashing/storing. Non-UTF-8 comes back untouched; a payload without an address is the SAME bytes."""
    try:
        s = raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw
    out, n = redact_text(s, allow)
    return raw if n == 0 else out.encode("utf-8")


def _files(paths: list[str]) -> Iterator[Path]:
    for p in map(Path, paths):
        if p.is_dir():
            yield from (f for f in sorted(p.rglob("*")) if f.is_file())
        elif p.is_file():
            yield p
        else:
            raise FileNotFoundError(str(p))


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="JSON-safe email redaction")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--apply", action="store_true")
    ap.add_argument("--allow")
    ap.add_argument("paths", nargs="+")
    a = ap.parse_args(argv)
    allow = re.compile(a.allow, re.I) if a.allow else None
    found: dict[str, int] = {}
    try:
        for f in _files(a.paths):
            raw = f.read_bytes()
            # Non-UTF-8 (a cp1252 CSV) used to be skipped, so --check reported it clean. latin-1 maps every byte to one
            # code point, so the pass is byte-exact: only the ASCII addresses change, every other byte is written back.
            try:
                s, enc = raw.decode("utf-8"), "utf-8"
            except UnicodeDecodeError:
                s, enc = raw.decode("latin-1"), "latin-1"
            out, n = redact_text(s, allow)
            if n:
                found[str(f)] = n
                if a.apply:
                    f.write_bytes(out.encode(enc))
    except (FileNotFoundError, ValueError) as e:
        print(json.dumps({"error": str(e)}))
        return 2
    print(json.dumps(found, indent=1, sort_keys=True))
    return 1 if (a.check and found) else 0


if __name__ == "__main__":
    sys.exit(main())
