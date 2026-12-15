"""May a recorded APPROVE carry over to new bytes of the same page? (backlog D48-B12, Owner question 14.)

A perf-only edit used to demand a full design review. The safe carry-over is decided here from evidence, never from a
declaration. ALL of these must hold, and anything that cannot be compared refuses:
  1. the page is the same once load hints are removed (`structure_key`): same tags, attributes, text, inline CSS and
     inline scripts;
  2. every local script, stylesheet and font it uses has the same bytes;
  3. every still render (all viewports and hidden screens) is byte-identical to the one the review looked at;
  4. the new render has no defect the reviewed one did not have.

Pixels alone are not enough: on 2026-12-14 a drag-feedback change altered behaviour with identical stills. Inline script
text is part of the key, so that change is refused at step 1. Out of scope on purpose: `src`/`srcset`, `async`/`defer`
and any CSS change, because they can change what a visitor gets at a size or order the stills do not show.
Caller: tools/design_review_record.py (`record` stores the evidence, `carry` uses it).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from html.parser import HTMLParser

# attributes that only say when or how eagerly a resource loads
HINT_ATTRS = {"img": {"loading", "decoding", "fetchpriority"}, "iframe": {"loading"},
              "link": {"fetchpriority"}, "script": {"fetchpriority"}, "video": {"preload"}, "audio": {"preload"}}
HINT_RELS = {"preload", "modulepreload", "prefetch", "preconnect", "dns-prefetch"}
_RAW = {"script", "style", "pre", "textarea"}
_REMOTE = re.compile(r"^[a-z]+:|^//", re.I)


class _Structure(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: list = []
        self.raw = 0
        self._text: list = []

    def _flush(self):
        text = "".join(self._text)
        self._text = []
        text = text if self.raw else " ".join(text.split())
        if text:
            self.out.append(["text", text])

    def handle_starttag(self, tag, attrs):
        rels = {r for k, v in attrs if k == "rel" for r in (v or "").lower().split()}
        if tag == "link" and rels and rels <= HINT_RELS:
            return
        self._flush()
        drop = HINT_ATTRS.get(tag, set())
        self.out.append(["open", tag, sorted([k, v or ""] for k, v in attrs if k not in drop)])
        if tag in _RAW:
            self.raw += 1

    def handle_startendtag(self, tag, attrs):
        # `<x/>` never enters raw mode: there is no end tag to leave it
        raw, self.raw = self.raw, 0
        self.handle_starttag(tag, attrs)
        self.raw = raw

    def handle_endtag(self, tag):
        self._flush()
        if tag in _RAW and self.raw:
            self.raw -= 1
        self.out.append(["close", tag])

    def handle_data(self, data):
        self._text.append(data)

    def handle_decl(self, decl):
        self._flush()
        self.out.append(["decl", decl.lower()])


def structure_key(html: str) -> str:
    """sha256 of the page with load hints, comments and collapsible whitespace removed."""
    p = _Structure()
    p.feed(html)
    p.close()
    p._flush()
    return hashlib.sha256(json.dumps(p.out, ensure_ascii=False).encode("utf-8")).hexdigest()


def _sha(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def script_hashes(page: str, html: str) -> dict:
    """{path: sha256} of every local script the page runs, following relative imports (code_checks.collect). A local
    script that cannot be found, or a walk that stopped early, is recorded as "": `decide` refuses on it, because a
    change in a file nobody read would look like no change. Remote scripts are named by their URL in the structure."""
    from modules.cdio import code_checks as cc
    _markup, sources, complete = cc.collect(page)
    out = {k: _sha(k) for k in sources if os.path.isfile(k)}
    root = cc._page_root(page, None)
    for ref in cc._SCRIPT_SRC.findall(html):
        if not _REMOTE.match(ref) and cc._resolve(page, ref, root) is None:
            out["unresolved " + ref] = ""
    if not complete:
        out["unread scripts"] = ""
    return out


def evidence(page: str, pngs: list, render_failed: list) -> dict:
    """What a later carry-over compares. `pngs` are the stills the review looked at, in render order. They are named
    after the page's own hash, so they are keyed by position, not by file name."""
    with open(page, encoding="utf-8", errors="replace") as fh:
        html = fh.read()
    return {"structure": structure_key(html), "scripts": script_hashes(page, html),
            "stills": [_sha(p) if os.path.isfile(p) else "" for p in pngs], "render_failed": sorted(set(render_failed))}


def decide(old: dict | None, new: dict, old_deps: dict | None, new_deps: dict) -> tuple:
    """(carry?, reasons it may not). `old` is the evidence of the last DONE review."""
    if not old:
        return False, ["the last approval recorded no carry-over evidence (reviewed before this check existed)"]
    why = []
    if old.get("structure") != new["structure"]:
        why.append("the page differs beyond load hints: markup, text, inline CSS or inline script changed")
    if "" in new["scripts"].values():
        why.append("a local script could not be read, so a change in it would go unseen")
    elif old.get("scripts") != new["scripts"]:
        why.append("a script the page runs changed")
    if (old_deps or {}) != new_deps:
        why.append("a linked stylesheet or font changed")
    if not new["stills"] or "" in new["stills"] or "" in (old.get("stills") or [""]):
        why.append("a still render is missing: nothing to compare")
    elif old["stills"] != new["stills"]:
        n = sum(1 for a, b in zip(old["stills"], new["stills"]) if a != b)
        why.append("the render looks different (%d of %d stills, %d before)" % (n, len(new["stills"]), len(old["stills"])))
    worse = sorted(set(new["render_failed"]) - set(old.get("render_failed") or []))
    if worse:
        why.append("new render defects: %s" % ", ".join(worse))
    return not why, why
