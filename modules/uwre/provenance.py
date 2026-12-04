"""Rights evidence beyond robots.txt (idea: Mohammad Jahid Hasan, AI Automation Agency Hub).

robots.txt only says whether a bot may FETCH a page, not whether anyone may REUSE what is on it. This module
collects three kinds of evidence a person needs before calling a reference "owned":

1. where every image, font and media file comes from (the site itself, a site builder's CDN, a stock or font
   service, or some other host);
2. what the image files say about themselves (EXIF Copyright/Artist, XMP dc:rights/dc:creator/photoshop:Credit);
3. which sentences of the site's terms pages talk about copying, reproducing or automated access, quoted
   verbatim for a person to read.

It never grants rights and never changes rights_ok(): it only warns, and only when the caller declared the
source owned, licensed or authorised_clone (for any other declaration the rebuild is geometry-only anyway).
The clause finder is a keyword match: it says where to read, it does not interpret what the clause means.
"""
from __future__ import annotations

import io
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

OWNED_LIKE = ("owned", "licensed", "authorised_clone")

# Hosts where a site builder keeps the OWNER's own uploads: assets here are not evidence of someone else's work.
BUILDER_CDNS = ("framerusercontent.com", "framer.com", "wixstatic.com", "squarespace-cdn.com", "shopify.com",
                "shopifycdn.com", "website-files.com", "webflow.com", "wp.com", "cloudinary.com", "imgix.net",
                "ctfassets.net", "sanity.io", "vercel-storage.com", "githubusercontent.com")
FONT_SERVICES = ("fonts.gstatic.com", "fonts.googleapis.com", "typekit.net", "fonts.bunny.net",
                 "fontawesome.com", "fonts.net", "myfonts.net")
STOCK_HOSTS = ("unsplash.com", "pexels.com", "pixabay.com", "shutterstock.com", "gettyimages.com",
               "istockphoto.com", "ftcdn.net", "stock.adobe.com", "depositphotos.com", "dreamstime.com",
               "123rf.com", "alamy.com", "freepik.com")
_TWO_LEVEL = ("co.uk", "org.uk", "ac.uk", "com.au", "com.br", "com.mx", "com.ar", "co.jp", "co.nz", "com.es",
              "com.tr", "co.za", "com.co")

CLAUSE_RE = re.compile(
    r"\b(cop(y|ies|ying|ied)|reproduc\w*|scrap\w*|crawl\w*|spider\w*|robots?\b|automated|bots?\b|mirror\w*|framing|"
    r"redistribut\w*|derivative|reverse[- ]engineer\w*|data mining|"
    r"copiar|copia\w*|reproducci\w*|reproducir|extracci\w*|rastre\w*|automatizad\w*|obra derivada|distribuci\w*)", re.I)


def site_of(host: str) -> str:
    """Registrable part of a host, by a small fixed rule (last two labels, three for common two-level suffixes)."""
    h = (host or "").lower().split(":")[0].strip(".")
    parts = h.split(".")
    if len(parts) >= 3 and ".".join(parts[-2:]) in _TWO_LEVEL:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:]) if len(parts) >= 2 else h


def _matches(host: str, suffixes) -> str | None:
    h = (host or "").lower().split(":")[0]
    for s in suffixes:
        if h == s or h.endswith("." + s):
            return s
    return None


def classify(page_url: str, asset_url: str) -> dict:
    page_host = urlparse(page_url).hostname or ""
    host = urlparse(asset_url).hostname or ""
    scheme = urlparse(asset_url).scheme
    if scheme == "data":
        return {"origin": "inline", "host": None, "label": "data: URL inside the page"}
    if host and site_of(host) == site_of(page_host):
        return {"origin": "same_site", "host": host, "label": "served by the site itself"}
    hit = _matches(host, STOCK_HOSTS)
    if hit:
        return {"origin": "stock", "host": host, "label": "stock photo host (%s): owned only if the site bought a licence" % hit}
    hit = _matches(host, FONT_SERVICES)
    if hit:
        return {"origin": "font_service", "host": host, "label": "font service (%s): the font's own licence applies" % hit}
    hit = _matches(host, BUILDER_CDNS)
    if hit:
        return {"origin": "builder_cdn", "host": host, "label": "site builder storage (%s): usually the owner's own uploads" % hit}
    return {"origin": "third_party", "host": host, "label": "another host: who owns it is not known"}


def image_rights(body: bytes) -> dict:
    """Copyright and creator fields an image carries about itself. Empty dict = none found (not 'free to use')."""
    out = {}
    try:
        from PIL import Image
        with Image.open(io.BytesIO(body)) as im:
            ex = im.getexif()
            for tag, name in ((0x8298, "exif_copyright"), (0x013B, "exif_artist")):
                v = ex.get(tag)
                if isinstance(v, bytes):
                    v = v.decode("utf-8", "replace")
                if v and str(v).strip(" \x00"):
                    out[name] = str(v).strip(" \x00")[:200]
    except ImportError:
        out["not_checked"] = "Pillow is not installed: EXIF not read"
    except Exception:  # not an image Pillow can open (svg, ico, broken): XMP below still runs
        pass
    i = body.find(b"<x:xmpmeta")
    if i >= 0:
        xmp = body[i:i + 200_000].decode("utf-8", "replace")
        for tag, name in (("dc:rights", "xmp_rights"), ("dc:creator", "xmp_creator"), ("photoshop:Credit", "xmp_credit")):
            m = re.search(r"<%s\b[^>]*>(.*?)</%s>" % (tag, tag), xmp, re.S)
            if m:
                txt = re.sub(r"<[^>]+>", " ", m.group(1))
                txt = " ".join(txt.split())
                if txt:
                    out[name] = txt[:200]
            else:
                m = re.search(r'\b%s="([^"]+)"' % tag, xmp)
                if m and m.group(1).strip():
                    out[name] = m.group(1).strip()[:200]
    return out


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self._skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self._skip += 1
        elif tag in ("p", "li", "br", "div", "h1", "h2", "h3", "h4", "section", "tr"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def html_text(html: str) -> str:
    p = _Text()
    p.feed(html or "")
    return "".join(p.parts)


def terms_clauses(text: str, limit: int = 12) -> list:
    """Sentences that mention copying, reproduction or automated access, verbatim, at most `limit`."""
    out = []
    for chunk in re.split(r"(?<=[.;!?])\s+|\n+", text or ""):
        s = " ".join(chunk.split())
        if 20 <= len(s) and CLAUSE_RE.search(s) and s not in out:
            out.append(s[:300])
            if len(out) >= limit:
                break
    return out


def read_terms(urls: list, gate, fetch, limit: int = 3) -> list:
    """Fetch up to `limit` terms pages through `gate(url)` (raises to refuse) and `fetch(url) -> (status, text)`."""
    pages = []
    for u in urls[:limit]:
        rec = {"url": u}
        try:
            gate(u)
        except Exception as exc:  # the same pre-fetch gate as the page itself: a refusal is recorded, never bypassed
            rec.update(status="refused", detail=str(exc)[:200], clauses=[])
            pages.append(rec)
            continue
        status, body = fetch(u)
        if status != 200:
            rec.update(status="unreadable", http_status=status, clauses=[])
        else:
            rec.update(status="read", http_status=status, clauses=terms_clauses(html_text(body)))
        pages.append(rec)
    return pages


def report(page_url: str, allowed_use, assets: list, terms_pages: list) -> dict:
    """assets: [{"url", "type", "rights": image_rights(...) or {}}]. Returns evidence + warnings (owned-like only)."""
    rows, counts = [], {}
    for a in assets:
        c = classify(page_url, a["url"])
        row = {"url": a["url"], "type": a.get("type"), **c}
        if a.get("rights"):
            row["self_declared"] = a["rights"]
        rows.append(row)
        counts[c["origin"]] = counts.get(c["origin"], 0) + 1
    declared_owned = allowed_use in OWNED_LIKE
    warnings, notes = [], []
    foreign = [r for r in rows if r["origin"] in ("stock", "third_party")]
    if foreign:
        hosts = sorted({r["host"] for r in foreign if r["host"]})
        msg = "%d asset(s) come from other hosts: %s" % (len(foreign), ", ".join(hosts[:8]))
        (warnings if declared_owned else notes).append(msg + (" (declared %s: check you hold the rights)" % allowed_use
                                                              if declared_owned else ""))
    tagged = [r for r in rows if any(k.startswith(("exif_", "xmp_")) for k in r.get("self_declared", {}))]
    if tagged:
        who = sorted({v for r in tagged for k, v in r["self_declared"].items() if k.startswith(("exif_", "xmp_"))})
        msg = "%d image(s) carry their own copyright or creator: %s" % (len(tagged), "; ".join(who[:6]))
        (warnings if declared_owned else notes).append(msg)
    fonts = [r for r in rows if r["origin"] == "font_service"]
    if fonts:
        notes.append("%d font file(s) from font services: each font's licence applies" % len(fonts))
    quoted = [c for p in terms_pages for c in p.get("clauses", [])]
    if quoted:
        msg = "%d sentence(s) in the terms pages mention copying or automated access: read them before reusing anything" % len(quoted)
        (warnings if declared_owned else notes).append(msg)
    if not terms_pages:
        notes.append("no terms page linked from the page: absence of terms is not permission")
    return {"allowed_use": allowed_use or "not_checked", "assets": rows, "origins": counts, "terms_pages": terms_pages,
            "warnings": warnings, "notes": notes,
            "scope": "evidence only: never grants rights; clause finding is a keyword match for a person to read"}


class _Assets(HTMLParser):
    """Static HTML only (no JavaScript): img/source srcset, link icon/preload/stylesheet, inline style url()."""
    def __init__(self):
        super().__init__()
        self.imgs, self.css, self.inline, self.links = [], [], [], []
        self._a = None

    def handle_endtag(self, tag):
        if tag == "a" and self._a is not None:
            self.links.append(self._a)
            self._a = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self._a = {"href": a["href"], "text": ""}
        if tag in ("img", "source"):
            if a.get("src"):
                self.imgs.append(a["src"])
            for part in (a.get("srcset") or "").split(","):
                if part.strip():
                    self.imgs.append(part.strip().split()[0])
        elif tag == "link":
            rel = (a.get("rel") or "").lower()
            if "stylesheet" in rel and a.get("href"):
                self.css.append(a["href"])
            elif ("icon" in rel or "preload" in rel) and a.get("href"):
                self.imgs.append(a["href"])
        if a.get("style"):
            self.inline.append(a["style"])

    def handle_data(self, data):
        if self._a is not None:
            self._a["text"] += data
        if self.lasttag == "style":
            self.inline.append(data)


def static_links(html: str) -> list:
    p = _Assets()
    p.feed(html or "")
    return p.links


def static_assets(page_url: str, html: str, fetch, gate) -> list:
    """Asset URLs reachable without running the page: HTML, its stylesheets (through `gate`) and their url()s."""
    p = _Assets()
    p.feed(html or "")
    urls = [(urljoin(page_url, u), "image") for u in p.imgs]
    css_bodies = list(p.inline)
    for href in p.css[:10]:
        cu = urljoin(page_url, href)
        try:
            gate(cu)
        except Exception:
            continue
        st, body = fetch(cu)
        if st == 200:
            css_bodies.append((cu, body))
    for item in css_bodies:
        base, body = item if isinstance(item, tuple) else (page_url, item)
        for m in re.finditer(r"url\(\s*['\"]?([^'\")]+?)['\"]?\s*\)", body):
            u = urljoin(base, m.group(1))
            kind = "font" if re.search(r"\.(woff2?|ttf|otf|eot)(\?|$)", u, re.I) else "image"
            urls.append((u, kind))
    seen, out = set(), []
    for u, k in urls:
        if u not in seen and urlparse(u).scheme in ("http", "https", "data"):
            seen.add(u)
            out.append({"url": u, "type": k})
    return out
