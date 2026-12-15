"""May a recorded APPROVE carry over to new bytes of the same page? (backlog D48-B12, Owner question 14.)

A perf-only edit used to demand a full design review. The safe carry-over is decided here from evidence, never from a
declaration. ALL of these must hold:
  1. the page is the same once load hints are removed (`structure_key`): same tags, attributes, text, comments, inline
     CSS and inline scripts;
  2. every local file the page can reach has the same bytes (`local_files`): scripts and their imports, stylesheets and
     their @import/url(), images, media, fonts, and files a script names in a string;
  3. every still render (all viewports and hidden screens) is byte-identical to the one the review looked at;
  4. the new render shows no defect the reviewed one did not show.

A reference that cannot be followed is recorded as "" and refuses (review of a50bcff5b, H1-H2: what a pattern missed
used to compare as equal). That covers a missing file, a bare or computed import, an import map, <base>, and an embedded
local page. Remote URLs are named in the structure, but their content is NOT compared.

Pixels alone are not enough: on 2026-12-14 a drag-feedback change altered behaviour with identical stills.
Caller: tools/design_review_record.py (`render` captures the evidence, `record` stores it, `carry` uses it).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from html.parser import HTMLParser
from urllib.parse import unquote

# attributes that only say when or how eagerly a resource loads
HINT_ATTRS = {"img": {"loading", "decoding", "fetchpriority"}, "iframe": {"loading"},
              "link": {"fetchpriority"}, "script": {"fetchpriority"}, "video": {"preload"}, "audio": {"preload"}}
HINT_RELS = {"preload", "modulepreload", "prefetch", "preconnect", "dns-prefetch"}
# a hint <link> is dropped only with these: an `onload` handler is code, not a hint (review H3)
HINT_LINK_ATTRS = {"rel", "href", "as", "type", "crossorigin", "fetchpriority", "media", "imagesrcset", "imagesizes",
                   "integrity", "referrerpolicy"}
NAV_RELS = {"canonical", "alternate", "next", "prev", "author", "license", "help", "search", "me"}
MAX_FILES = 2000
MAX_LITERAL = 300
_RAW = {"script", "style", "pre", "textarea"}
_HTML_SPACE = re.compile(r"[ \t\n\r\f]+")   # not \s: a no-break space is content (review L1)
_REMOTE = re.compile(r"^[a-z][a-z0-9+.-]*:|^//", re.I)
_CSS_REF = re.compile(r"""url\(\s*(?:"([^"]*)"|'([^']*)'|([^"')\s]+))\s*\)|@import\s+(?:"([^"]*)"|'([^']*)')""", re.I)
_CSS_COMMENT = re.compile(r"/\*.*?\*/", re.S)
_LITERAL = re.compile(r"""["'`]([^"'`\s<>]{1,%d}\.[A-Za-z0-9]{1,5})(?:[?#][^"'`]*)?["'`]""" % MAX_LITERAL)
_COMPUTED_IMPORT = re.compile(r"""\bimport\s*\(\s*(?!["'])""")


class _Page(HTMLParser):
    """The page as a comparable token list (`out`) plus every reference it makes (`refs`, `css`, `js`, `blind`)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.refs, self.css, self.js, self.blind = [], [], [], [], []
        self.raw = 0
        self._text: list = []
        self._in = ""

    def _flush(self):
        text, self._text = "".join(self._text), []
        if self._in == "style":
            self.css.append(text)
        elif self._in == "script":
            self.js.append(text)
        text = text if self.raw else _HTML_SPACE.sub(" ", text).strip(" ")
        if text:
            self.out.append(["text", text])

    def _references(self, tag: str, a: dict):
        rels = set((a.get("rel") or "").lower().split())
        for key in ("src", "poster", "data", "background"):
            if a.get(key):
                self.refs.append(a[key])
        for key in ("srcset", "imagesrcset"):
            self.refs += [p.split()[0] for p in (a.get(key) or "").split(",") if p.split()]
        if tag == "link" and a.get("href") and not (rels and rels <= NAV_RELS):
            self.refs.append(a["href"])
        if tag in ("image", "use", "feimage"):
            self.refs += [a[k] for k in ("href", "xlink:href") if a.get(k)]
        if a.get("style"):
            self.css.append(a["style"])
        self.js += [v for k, v in a.items() if k.startswith("on") and v]
        if tag == "base":
            self.blind.append("<base> changes what every reference means")
        if tag == "script" and (a.get("type") or "").lower() == "importmap":
            self.blind.append("an import map")
        if tag in ("iframe", "embed", "object", "frame"):
            target = a.get("src") or a.get("data") or ""
            if a.get("srcdoc") is not None or (target and not _REMOTE.match(target)):
                self.blind.append("an embedded local page")

    def handle_starttag(self, tag, attrs):
        a = {}
        for k, v in attrs:
            a.setdefault(k, v or "")   # a browser keeps the first of a repeated attribute
        self._references(tag, a)
        rels = set(a.get("rel", "").lower().split())
        if tag == "link" and rels and rels <= HINT_RELS and set(a) <= HINT_LINK_ATTRS:
            return
        self._flush()
        drop = HINT_ATTRS.get(tag, set())
        self.out.append(["open", tag, sorted([k, v or ""] for k, v in attrs if k not in drop)])
        if tag in _RAW:
            self.raw += 1
            self._in = tag

    def handle_startendtag(self, tag, attrs):
        raw, inside = self.raw, self._in
        self.handle_starttag(tag, attrs)
        self.raw, self._in = raw, inside   # `<x/>` has no end tag to leave raw mode

    def handle_endtag(self, tag):
        self._flush()
        if tag in _RAW and self.raw:
            self.raw -= 1
            self._in = ""
        self.out.append(["close", tag])

    def handle_data(self, data):
        self._text.append(data)

    def _other(self, kind, data):
        self._flush()
        self.out.append([kind, data])

    # Comments stay in the key: this parser and a browser disagree on where an odd one (`<!-->`) ends, and dropping it
    # could drop a script the browser runs.
    def handle_comment(self, data):
        self._other("comment", data)

    def handle_decl(self, decl):
        self._other("decl", decl.lower())

    def unknown_decl(self, data):
        self._other("unknown", data)

    def handle_pi(self, data):
        self._other("pi", data)


def _parse(html: str) -> _Page:
    p = _Page()
    p.feed(html)
    p.close()
    p._flush()
    return p


def structure_key(html: str) -> str:
    """sha256 of the page with load hints and collapsible whitespace removed."""
    return hashlib.sha256(json.dumps(_parse(html).out, ensure_ascii=False).encode("utf-8")).hexdigest()


def sha_file(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _read(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def _candidates(ref: str, base: str, page_dir: str, top: str) -> list:
    """Absolute paths a local reference may mean. `/x` is tried from the page's folder up to the project root, and in
    each one's public/ folder."""
    ref = unquote(re.split(r"[?#]", ref, maxsplit=1)[0])
    if not ref.startswith("/"):
        return [os.path.join(base, ref)]
    out, here = [], page_dir
    while True:
        out += [os.path.join(here, ref.lstrip("/")), os.path.join(here, "public", ref.lstrip("/"))]
        up = os.path.dirname(here)
        if here == top or up == here:
            return out
        here = up


def local_files(page: str) -> dict:
    """{path: sha256} of every local file the page can reach; {"<why>": ""} for what could not be followed."""
    from modules.cdio import code_checks as cc
    page = os.path.realpath(page)
    page_dir, top = os.path.dirname(page), cc.site_root_for(page)
    doc = _parse(_read(page))
    out: dict = {"unread: " + b: "" for b in doc.blind}
    queue: list = []

    def add(ref: str, base: str, exts: tuple = (), required: bool = True):
        ref = ref.strip()
        if not ref or ref.startswith("#") or _REMOTE.match(ref):
            return
        for cand in _candidates(ref, base, page_dir, top):
            for p in (cand, *(cand + e for e in exts), *(os.path.join(cand, "index" + e) for e in exts)):
                if os.path.isfile(p):
                    p = os.path.realpath(p)
                    if p not in out and p != page:
                        out[p] = sha_file(p)
                        queue.append(p)
                    return
        if required:
            out["unread: " + ref] = ""

    def css(text: str, base: str):
        for m in _CSS_REF.finditer(_CSS_COMMENT.sub(" ", text)):
            add(next((g for g in m.groups() if g), ""), base)

    def js(text: str, base: str):
        code = cc.strip_comments(text)
        for spec in cc._IMPORT.findall(text):
            if spec.startswith((".", "/")):
                add(spec, base, cc.CODE_EXT)
        for spec in cc._IMPORT.findall(code):
            if not spec.startswith((".", "/")) and not _REMOTE.match(spec):
                out["unread: import of " + spec] = ""
        if _COMPUTED_IMPORT.search(code):
            out["unread: a computed import()"] = ""
        for lit in _LITERAL.findall(text):   # fetch('data.json'), new Worker('w.js'): script-relative or page-relative
            add(lit, base, required=False)
            add(lit, page_dir, required=False)

    for r in doc.refs:
        add(r, page_dir)
    for t in doc.css:
        css(t, page_dir)
    for t in doc.js:
        js(t, page_dir)
    while queue:
        if len(out) > MAX_FILES:
            out["unread: more than %d files" % MAX_FILES] = ""
            break
        p = queue.pop()
        low = p.lower()
        if low.endswith(".css"):
            css(_read(p), os.path.dirname(p))
        elif low.endswith(cc.CODE_EXT):
            js(_read(p), os.path.dirname(p))
    return out


def captured(page: str | None, pngs: list) -> dict:
    """What `render` stores the moment it has rendered: the stills' hashes (a PNG path can be overwritten by a later
    render, review M1) and the files the page used then."""
    row = {"stills": [sha_file(p) if os.path.isfile(p) else "" for p in pngs]}
    if page:
        row["local_files"] = local_files(page)
    return row


def evidence(page: str, render_row: dict, defects: list) -> dict:
    return {"structure": structure_key(_read(page)), "files": render_row.get("local_files"),
            "stills": render_row.get("stills") or [], "defects": sorted(set(defects))}


def decide(old: dict | None, new: dict) -> tuple:
    """(carry?, reasons it may not). `old` is the evidence of the last DONE review."""
    if not old:
        return False, ["the last approval recorded no carry-over evidence (reviewed before this check existed)"]
    why = []
    if old.get("structure") != new["structure"]:
        why.append("the page differs beyond load hints: markup, text, comments, inline CSS or inline script changed")
    was, now = old.get("files"), new["files"]
    if was is None or now is None:
        why.append("the render did not record the page's local files (render again)")
    else:
        blind = sorted({k for f in (was, now) for k, v in f.items() if v == ""})
        if blind:
            why.append("not everything the page uses can be compared: %s" % "; ".join(blind[:5]))
        moved = sorted(os.path.basename(k) for k in set(was) | set(now) if was.get(k) != now.get(k) and k not in blind)
        if moved:
            why.append("files the page uses changed: %s" % ", ".join(moved[:6]))
    if not new["stills"] or "" in new["stills"] or "" in (old.get("stills") or [""]):
        why.append("a still render is missing: nothing to compare")
    elif old["stills"] != new["stills"]:
        n = sum(1 for a, b in zip(old["stills"], new["stills"]) if a != b)
        why.append("the render looks different (%d of %d stills, %d before)" % (n, len(new["stills"]), len(old["stills"])))
    worse = sorted(set(new["defects"]) - set(old.get("defects") or []))
    if worse:
        why.append("new render defects: %s" % "; ".join(w[:120] for w in worse[:4]))
    return not why, why
