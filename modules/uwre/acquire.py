"""URL acquisition (Phase 3): robots/terms record, breakpoint screenshots, DOM + computed-style snapshot, fonts, network assets,
scroll-motion probe. Needs playwright (run through tools/uwre_pw_shim.py on GEX44). Everything captured is MEASURED evidence.

Nothing here decides what may be reproduced: it records the rights facts; modules.uwre.rebuild consults dna.rights_ok().
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
import urllib.robotparser
from urllib.parse import urljoin, urlparse

VIEWPORTS = (375, 768, 1280, 1440)
VIEWPORT_H = 900
SETTLE_MS = 3500
UA = "uwre-acquire/1 (design study; respects robots.txt)"
TERMS_RE = re.compile(r"terms|t[eé]rminos|condiciones|legal|aviso|privacy|privacidad|licen[cs]e|licencia", re.I)

STYLE_PROPS = (
    "display", "position", "top", "right", "bottom", "left", "z-index", "float", "clear", "box-sizing",
    "width", "height", "min-width", "min-height", "max-width", "max-height",
    "margin-top", "margin-right", "margin-bottom", "margin-left",
    "padding-top", "padding-right", "padding-bottom", "padding-left",
    "border-top-width", "border-right-width", "border-bottom-width", "border-left-width",
    "border-top-style", "border-right-style", "border-bottom-style", "border-left-style",
    "border-top-color", "border-right-color", "border-bottom-color", "border-left-color",
    "border-top-left-radius", "border-top-right-radius", "border-bottom-right-radius", "border-bottom-left-radius",
    "background-color", "background-image", "background-size", "background-position", "background-repeat",
    "color", "font-family", "font-size", "font-weight", "font-style", "line-height", "letter-spacing", "word-spacing",
    "text-transform", "text-align", "text-decoration-line", "text-indent", "white-space", "vertical-align",
    "opacity", "transform", "transform-origin", "clip-path", "filter", "backdrop-filter", "mix-blend-mode", "box-shadow",
    "overflow-x", "overflow-y", "visibility", "cursor", "pointer-events", "object-fit", "object-position", "aspect-ratio",
    "flex-direction", "flex-wrap", "flex-grow", "flex-shrink", "flex-basis", "justify-content", "align-items",
    "align-self", "justify-self", "order", "row-gap", "column-gap",
    "grid-template-columns", "grid-template-rows", "grid-column-start", "grid-column-end", "grid-row-start", "grid-row-end",
    "list-style-type", "text-overflow", "will-change", "writing-mode", "text-shadow", "outline-style", "outline-width", "outline-color",
)

KEEP_ATTRS = ("id", "href", "src", "alt", "aria-label", "aria-hidden", "role", "type", "name", "value", "placeholder",
              "target", "rel", "lang", "width", "height", "title", "for", "viewBox", "xmlns", "d", "fill", "stroke")

# One evaluate: measure a settled page. Returns {head, fonts, tree, sheets}. Written once; run at every viewport.
CAPTURE_JS = r"""
([props, keep]) => {
  const SKIP = new Set(['SCRIPT','STYLE','NOSCRIPT','LINK','META','TEMPLATE','TITLE','HEAD']);
  const REPL = new Set(['IMG','VIDEO','CANVAS','IFRAME','INPUT','TEXTAREA','SELECT','SVG','svg']);
  const px = v => parseFloat(v) || 0;
  function styles(el, pseudo){
    const cs = getComputedStyle(el, pseudo || null), o = {};
    for (const p of props) o[p] = cs.getPropertyValue(p);
    return o;
  }
  function pseudoOf(el, which){
    const cs = getComputedStyle(el, which), c = cs.getPropertyValue('content');
    if (!c || c === 'none' || c === 'normal') return null;
    return {content: c, styles: styles(el, which)};
  }
  function autoDims(el, cs){
    // is the used size reproducible from auto? (measured, restored immediately)
    const r0 = el.getBoundingClientRect(), r = {};
    const sw = el.style.width, sh = el.style.height, sw2 = el.style.getPropertyPriority('width');
    el.style.setProperty('width', 'auto', 'important');
    const r1 = el.getBoundingClientRect();
    r.autoW = Math.abs(r1.width - r0.width) < 0.6;
    if (sw) el.style.setProperty('width', sw, sw2); else el.style.removeProperty('width');
    el.style.setProperty('height', 'auto', 'important');
    const r2 = el.getBoundingClientRect();
    r.autoH = Math.abs(r2.height - r0.height) < 0.6;
    if (sh) el.style.setProperty('height', sh); else el.style.removeProperty('height');
    return r;
  }
  const qi = new Map(); let qn = 0;
  document.body.querySelectorAll('*').forEach(e => qi.set(e, qn++));
  function walk(el){
    const tag = el.tagName.toLowerCase();
    const cs = getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    const node = {tag, qi: qi.has(el) ? qi.get(el) : -1, attrs: {}, rect: [rect.x + scrollX, rect.y + scrollY, rect.width, rect.height], kids: []};
    for (const a of keep) if (el.hasAttribute(a)) node.attrs[a] = el.getAttribute(a);
    if (tag === 'img') { node.attrs.src = el.currentSrc || el.src; }
    if (el.namespaceURI === 'http://www.w3.org/2000/svg' && tag === 'svg') { node.svg = el.outerHTML; node.styles = styles(el); return node; }
    node.styles = styles(el);
    if (!REPL.has(tag.toUpperCase())) Object.assign(node, autoDims(el, cs));
    const b = pseudoOf(el, '::before'), a = pseudoOf(el, '::after');
    if (b) node.before = b; if (a) node.after = a;
    for (const c of el.childNodes) {
      if (c.nodeType === 3) { if (c.textContent.length) node.kids.push(c.textContent); }
      else if (c.nodeType === 1 && !SKIP.has(c.tagName.toUpperCase())) node.kids.push(walk(c));
    }
    return node;
  }
  const faces = [], sheets = [];
  for (const sh of document.styleSheets) {
    sheets.push(sh.href || 'inline');
    let rules; try { rules = sh.cssRules; } catch (e) { continue; }
    for (const r of rules) if (r.type === CSSRule.FONT_FACE_RULE) {
      faces.push({family: r.style.getPropertyValue('font-family'), weight: r.style.getPropertyValue('font-weight'),
        style: r.style.getPropertyValue('font-style'), src: r.style.getPropertyValue('src'),
        display: r.style.getPropertyValue('font-display'), range: r.style.getPropertyValue('unicode-range'), base: sh.href || location.href});
    }
  }
  const used = [];
  for (const f of document.fonts) if (f.status === 'loaded') used.push({family: f.family, weight: f.weight, style: f.style});
  const links = [...document.querySelectorAll('a[href]')].map(a => ({href: a.href, text: (a.textContent || '').trim().slice(0, 60)}));
  const root = getComputedStyle(document.documentElement);
  const head = {title: document.title, lang: document.documentElement.lang,
    description: (document.querySelector('meta[name=description]') || {}).content || '',
    license_meta: (document.querySelector('meta[name=license],link[rel=license]') || {}).content || (document.querySelector('link[rel=license]') || {}).href || '',
    htmlBg: root.backgroundColor, scrollH: document.documentElement.scrollHeight, scrollW: document.documentElement.scrollWidth,
    bodyBg: getComputedStyle(document.body).backgroundColor, bodyAttrs: {'data-page': document.body.getAttribute('data-page') || ''}};
  return {head, faces, used, links, sheets, tree: walk(document.body)};
}
"""

# Scroll probe: opacity/transform of every element by path at 0 and after stepping down. Reports changed elements only.
PROBE_JS = r"""
() => {
  const out = {}; let i = 0;
  const all = document.body.querySelectorAll('*');
  all.forEach(el => { const cs = getComputedStyle(el); out[i++] = [cs.opacity, cs.transform, cs.clipPath]; });
  return out;
}
"""


def fetch_text(url: str, timeout: float = 10.0):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (http/https only, checked by caller)
            return r.status, r.read(200_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return None, "fetch failed: %s" % type(e).__name__


def robots_record(url: str) -> dict:
    """Fetch robots.txt for the origin and judge the starting path. A missing robots.txt (404) is recorded as such."""
    u = urlparse(url)
    ro = "%s://%s/robots.txt" % (u.scheme, u.netloc)
    status, body = fetch_text(ro)
    rp = urllib.robotparser.RobotFileParser()
    if status == 200:
        rp.parse(body.splitlines())
        allowed = rp.can_fetch(UA, url) and rp.can_fetch("*", url)
        verdict = "allowed" if allowed else "disallowed"
    elif status in (404, 410):
        verdict, allowed = "allowed-no-robots-file", True
    else:
        verdict, allowed = "unreadable", False  # fail closed: a robots file we could not read is not permission
    return {"url": ro, "http_status": status, "verdict": verdict, "allowed": allowed, "body": body if status == 200 else ""}


def terms_candidates(links: list, base: str) -> list:
    out = []
    for lk in links:
        if TERMS_RE.search(lk.get("text", "")) or TERMS_RE.search(lk.get("href", "")):
            h = urljoin(base, lk["href"])
            if urlparse(h).scheme in ("http", "https") and h not in out:
                out.append(h)
    return out[:8]


def parse_font_src(src: str, base: str) -> list:
    return [urljoin(base, m) for m in re.findall(r"url\(\s*['\"]?([^'\")]+?)['\"]?\s*\)", src or "")]


def capture_viewport(browser, url: str, width: int, shots_dir, collect: dict, settle_ms: int = SETTLE_MS, height: int = VIEWPORT_H,
                     on_redirect=None):
    """Open the page at one width, wait for it to settle, take viewport + full-page screenshots, capture the DOM. Returns a dict.
    on_redirect(final_url) runs before anything is captured when navigation ended on another URL; it raises to refuse (the
    browser follows redirects itself, so the start URL's robots verdict says nothing about where it landed)."""
    ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1, user_agent=UA)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append("pageerror: %s" % str(e)[:160]))

    def on_response(resp):
        try:
            rt = resp.request.resource_type
            ct = resp.headers.get("content-type", "")
            if resp.status == 200 and rt in ("image", "font", "media", "stylesheet", "document", "script", "fetch", "xhr", "other"):  # noqa: E501
                if resp.url not in collect:
                    collect[resp.url] = {"type": rt, "content_type": ct, "status": resp.status,
                                         "body": resp.body() if rt in ("image", "font", "media", "stylesheet") else None}
        except Exception as ex:  # body may be unavailable (redirect, aborted): record, do not hide
            errors.append("response %s: %s" % (resp.url[-60:], type(ex).__name__))

    page.on("response", on_response)
    page.goto(url, wait_until="networkidle", timeout=45000)
    if on_redirect is not None and page.url.split("#")[0] != url.split("#")[0]:
        try:
            on_redirect(page.url)
        except Exception:
            ctx.close()
            raise
    page.wait_for_timeout(settle_ms)
    shots_dir.mkdir(parents=True, exist_ok=True)
    top, full = shots_dir / ("top-%d.png" % width), shots_dir / ("full-%d.png" % width)
    page.screenshot(path=str(top), full_page=False)
    page.screenshot(path=str(full), full_page=True)
    cap = page.evaluate(CAPTURE_JS, [list(STYLE_PROPS), list(KEEP_ATTRS)])
    cap["errors"] = errors
    cap["viewport"] = [width, height]
    probe = None
    if width == VIEWPORTS[-1]:
        probe = scroll_probe(page)
    ctx.close()
    return cap, top, full, probe


def scroll_probe(page) -> dict:
    """Step down the page; report elements whose opacity / transform / clip-path differ between top and a later stop.
    Scroll-scrubbed motion is MEASURED as endpoints here; its easing and timing stay unknown (recorded as such)."""
    before = page.evaluate(PROBE_JS)
    h = page.evaluate("document.documentElement.scrollHeight")
    changed = {}
    y = 0
    while y < h:
        y += 300
        page.mouse.wheel(0, 300)
        page.wait_for_timeout(120)
        cur = page.evaluate(PROBE_JS)
        for k, v in cur.items():
            # only elements present at the top can have a top value; ones a lazy load or infinite scroll appended are
            # counted apart, never compared against a value that does not exist (review 2026-12-03: KeyError on such pages)
            if k not in before:
                continue
            if k not in changed and v != before[k]:
                changed[k] = {"from": before[k], "to": v, "at_scroll_y": page.evaluate("scrollY")}
    page.wait_for_timeout(900)
    final = page.evaluate(PROBE_JS)
    gone = []
    for k, v in changed.items():
        v["final"] = final.get(k)
        if v["final"] is None:
            gone.append(k)  # the element left the DOM before the end: its end value is unmeasured, not a fact
    for k in gone:
        del changed[k]
    return {"elements": len(before), "changed": changed, "page_height": h,
            "appended_during_scroll": len(set(final) - set(before)), "removed_before_end": len(gone)}


def sha_bytes(b: bytes) -> str:
    import hashlib
    return hashlib.sha256(b).hexdigest()


def dumps(o) -> str:
    return json.dumps(o, indent=1, sort_keys=True, ensure_ascii=False)
