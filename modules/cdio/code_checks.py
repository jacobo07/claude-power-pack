"""Static code checks for CDIO: what a read of the page's own scripts can decide that a render cannot.

Promoted by the Owner on 2026-12-12 ("add them all") from vault/proposals/2026-12-12_cdio-d48-a1-a5-static-checks.md
(deferred-backlog D48, the Regina Margherita "Fermento" landing):

  MOTION-FRAME-RATE-INDEPENDENT (CDIO-07 §13, major): a file that runs a frame loop updates a value as
      `x += (target - x) * k` with k a literal. The step then depends on the display rate: the Fermento loader counter
      reached 48 in 0.79 s at ~120 fps and in 1.18 s at 60 Hz. Pass: k derived from elapsed time,
      e.g. `1 - Math.exp(-rate * dt)`. A dt elsewhere on the line does not excuse a literal k.
  ASSET-CURRENTSRC (CDIO-05 §13, minor): the markup (HTML, or markup a script builds) lets the browser pick the
      image resource (<picture>, srcset) and a script reads an image element's `getAttribute('src')` / `.src` instead
      of `currentSrc`. The read returns the fallback URL, so using it downloads a second copy (497 KB WebP on Fermento).

Unlike `taste.load`, this reader follows relative ES imports (`import ... from './x.js'`, `export ... from`,
`import('./x')`) and `<script src>` of any code extension (.ts/.tsx too), because a bundled page's one <script> is an
entry that imports everything else: the Fermento defect sat in a file only `main.js` imported. Package imports
(`'gsap'`) are not read. Every path is confined to the site root exactly like the taste loader (`taste._local`).
Comments are blanked before scanning (line numbers kept). Static and read-only; never executes code. Line-based, so
an update split over several lines is not seen (proposal, "Limits").

Several files under one review are read as ONE union (`lint_many`): a module two listed files both import is one
observation, never two deductions (review of the promotion, MEDIUM-1; same class as D48-B10).

`python -m modules.cdio.code_checks <page.html|file.js> [...] [--root DIR]`; exit 1 when any check fails.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from modules.cdio import taste  # noqa: E402
from modules.cdio.scorer import Verdict  # noqa: E402

CHECKS = {
    "MOTION-FRAME-RATE-INDEPENDENT": ("CDIO-07 §13", "major", "ux",
                                      "per-frame smoothing is scaled by elapsed time, not a literal factor"),
    "ASSET-CURRENTSRC": ("CDIO-05 §13", "minor", "ux",
                         "scripts read currentSrc where <picture>/srcset lets the browser swap the image"),
}
CODE_EXT = (".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx")
MAX_FILES = 1000

_IMPORT = re.compile(r"""(?:\bimport\s*(?:[\w*${}\s,]+?\s*from\s*)?|\bexport\s*[\w*${}\s,]*?\s*from\s*|\bimport\s*\(\s*)"""
                     r"""["']([^"'\n]+)["']""")
_SCRIPT_SRC = re.compile(r"""<script\b[^>]*\bsrc\s*=\s*["']([^"']+)["']""", re.I)
_FRAME_LOOP = re.compile(r"requestAnimationFrame|ticker\.add|\.on\(\s*['\"]tick['\"]")
# `x += (target - x) * k`, k a literal; the statement may end in ; , ) or the line end (semicolon-free and minified)
_LERP = re.compile(r"([A-Za-z_$][\w$.]*)\s*\+=\s*\((?:[^;]*?)-\s*\1\s*\)\s*\*\s*(\d*\.\d+|\d+(?:\.\d+)?)\s*(?:;|,|\)|$)")
# An image element's src. `.src` counts only on an image-like receiver: `props.src`, `this.src`, a StaticImageData
# import, `currentScript.src` or `video.src` are not an <img> whose resource the browser chose (review MEDIUM-2).
_IMG_RECEIVER = r"(?:img|image|el|elem|element|node|target|whole|pic|photo|[A-Za-z_$][\w$]*(?:Img|Image|El|Photo|Pic))"
_SRC_READ = re.compile(r"getAttribute\(\s*['\"]src['\"]\s*\)|(?<![\w$.])" + _IMG_RECEIVER + r"\.src\b(?!\s*=[^=])")
_SWAPPABLE = re.compile(r"<picture\b|\bsrcset\s*=", re.I)


def strip_comments(text: str) -> str:
    """Blank `//` and `/* */` comments, keeping every newline (line numbers survive) and string contents
    ('http://' in a string is not a comment). Regex literals are not parsed; a `//` inside one is rare."""
    out, i, n, quote = [], 0, len(text), None
    while i < n:
        ch = text[i]
        if quote:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
        elif ch in "'\"`":
            quote = ch
            out.append(ch)
            i += 1
        elif text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append("".join(c if c == "\n" else " " for c in text[i:j]))
            i = j
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def site_root_for(path: str) -> str:
    """The project a file belongs to: the nearest ancestor holding package.json or .git, else the file's folder.
    A bundled page names its entry as `/src/main.js`, which resolves only from the project root (Fermento's
    src/page.html), and the review recorder is handed the page, not the root."""
    d = os.path.dirname(os.path.realpath(path))
    here = d
    while True:
        if os.path.isfile(os.path.join(here, "package.json")) or os.path.exists(os.path.join(here, ".git")):
            return here
        up = os.path.dirname(here)
        if up == here:
            return d
        here = up


def _resolve(base: str, spec: str, root: str) -> str | None:
    """The local file a relative import or script src names, or None (package import, missing, outside the root)."""
    if re.match(r"^[a-z]+:|^//", spec, re.I):
        return None   # a URL: never read
    if not spec.startswith((".", "/")) and not spec.lower().split("?")[0].endswith(CODE_EXT):
        return None   # a bare package name ('gsap', '@scope/pkg'); `<script src="main.js">` still resolves
    for cand in (spec, *(spec + e for e in CODE_EXT), *(spec.rstrip("/") + "/index" + e for e in CODE_EXT)):
        p = taste._local(base, cand, root)
        if p and p.lower().endswith(CODE_EXT):
            return p
    return None


def _label(p: str, root: str) -> str:
    try:
        return os.path.relpath(p, root).replace("\\", "/")
    except ValueError:   # another drive than the root (CLI --root only; review LOW-5)
        return p.replace("\\", "/")


def _page_root(entry: str, site_root: str | None) -> str:
    """The root a page's `/x` script paths resolve against. Given: that one. Otherwise the page's own folder when its
    local scripts resolve there (a dist/index.html naming /assets/x.js, a static site in a monorepo), else the
    project root (Fermento's src/page.html naming /src/main.js) (review LOW-3)."""
    if site_root:
        return os.path.realpath(site_root)
    own = os.path.dirname(os.path.realpath(entry))
    if entry.lower().endswith(CODE_EXT):
        return site_root_for(entry)
    refs = _SCRIPT_SRC.findall(taste._COMMENT.sub(" ", taste._read(entry)))
    local = [r for r in refs if not re.match(r"^[a-z]+:|^//", r, re.I)]
    if not local or any(_resolve(entry, r, own) for r in local):
        return own
    return site_root_for(entry)


def collect(entry: str, site_root: str | None = None) -> tuple[str, dict, bool]:
    """(markup, {key: (label, source)}, complete) for an HTML page or a code file, following relative imports.
    Keys are real paths (inline scripts: page path + index), so several entries can be merged without repeats."""
    root = _page_root(entry, site_root)
    sources: dict = {}
    queue: list = []
    markup = ""
    if entry.lower().endswith(CODE_EXT):
        queue.append(os.path.realpath(entry))
    else:
        body = taste._COMMENT.sub(" ", taste._read(entry))
        markup = body
        for i, m in enumerate(taste._SCRIPT.finditer(body)):
            if m.group(2).strip():
                code = strip_comments(m.group(2))
                sources["%s#%d" % (os.path.realpath(entry), i + 1)] = (
                    "%s<script %d>" % (os.path.basename(entry), i + 1), code)
                queue += [p for p in (_resolve(entry, s, root) for s in _IMPORT.findall(code)) if p]
        for ref in _SCRIPT_SRC.findall(body):
            p = _resolve(entry, ref, root)
            if p:
                queue.append(p)
    seen: set = set()
    while queue and len(seen) < MAX_FILES:
        p = queue.pop(0)
        if p in seen:
            continue
        seen.add(p)
        code = strip_comments(taste._read(p))
        sources[p] = (_label(p, root), code)
        queue += [q for q in (_resolve(p, s, root) for s in _IMPORT.findall(code)) if q and q not in seen]
    return markup, sources, not [q for q in queue if q not in seen]


def _verdict(cid: str, hits: list, recommendation: str, partial: str) -> Verdict:
    where, sev, dim, rule = CHECKS[cid]
    if not hits:
        return Verdict(criterion=cid, dimension=dim, status="pass",
                       observed="%s: none found (%s)%s" % (rule, where, partial))
    shown = "; ".join(hits[:5]) + (" (+%d more)" % (len(hits) - 5) if len(hits) > 5 else "")
    return Verdict(criterion=cid, dimension=dim, status="fail", severity=sev,
                   observed="%s %s: %s%s" % (where, rule, shown, partial), recommendation=recommendation)


def check_frame_rate(sources: dict, partial: str = "") -> Verdict:
    hits = []
    for label, text in sorted(sources.values()):
        if not _FRAME_LOOP.search(text):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            m = _LERP.search(line)
            if m:
                hits.append("%s:%d k=%s `%s`" % (label, n, m.group(2), line.strip()[:80]))
    return _verdict("MOTION-FRAME-RATE-INDEPENDENT", hits,
                    "scale the step by elapsed time: k = 1 - Math.exp(-rate * dt), dt in seconds since the last frame",
                    partial)


def check_currentsrc(markup: str, sources: dict, partial: str = "") -> Verdict:
    hits = []
    if _SWAPPABLE.search(markup) or any(_SWAPPABLE.search(t) for _, t in sources.values()):
        for label, text in sorted(sources.values()):
            for n, line in enumerate(text.splitlines(), 1):
                if _SRC_READ.search(line) and "currentSrc" not in line:
                    hits.append("%s:%d `%s`" % (label, n, line.strip()[:80]))
    return _verdict("ASSET-CURRENTSRC", hits,
                    "read img.currentSrc (falling back to getAttribute('src')): it is the resource the browser chose",
                    partial)


def lint_many(entries: list, site_root: str | None = None) -> list:
    """Every check, pass or fail, over the UNION of what the entries reach: one verdict per criterion for the whole
    review. A read failure is a finding, never a pass; a scan cut at MAX_FILES says so in its observation."""
    markup, sources, complete = "", {}, True
    try:
        for e in entries:
            m, s, c = collect(e, site_root)
            markup += m
            sources.update(s)
            complete = complete and c
    except OSError as exc:
        return [Verdict(criterion=cid, dimension=CHECKS[cid][2], status="fail", severity=CHECKS[cid][1],
                        observed="code check could not read %s: %s" % (", ".join(entries), exc)) for cid in CHECKS]
    partial = "" if complete else " [partial: stopped at %d files, the rest was not read]" % MAX_FILES
    return [check_frame_rate(sources, partial), check_currentsrc(markup, sources, partial)]


def lint(entry: str, site_root: str | None = None) -> list:
    return lint_many([entry], site_root)


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="code_checks", description="CDIO static code checks (D48-A1, D48-A5)")
    ap.add_argument("entries", nargs="+")
    ap.add_argument("--root")
    a = ap.parse_args(argv)
    missing = [e for e in a.entries if not os.path.isfile(e)]
    if missing:
        print("UNREADABLE: %s" % ", ".join(missing))
        return 2
    verdicts = lint_many(a.entries, a.root)
    for v in verdicts:
        print("  %-5s %-30s %s" % ("FAIL" if v.status == "fail" else "pass", v.criterion, v.observed))
    return 1 if any(v.status == "fail" for v in verdicts) else 0


if __name__ == "__main__":
    sys.exit(main())
