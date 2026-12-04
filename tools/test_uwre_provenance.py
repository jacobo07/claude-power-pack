#!/usr/bin/env python3
"""V-UWRE-PROV gates: rights evidence beyond robots.txt (idea: Mohammad Jahid Hasan). Asset origins, the rights an
image declares about itself, and terms-page clauses, driven from both poles: a site declared owned whose photo carries
someone else's copyright and whose terms forbid copying must WARN; the same evidence for a source not declared owned
is a note, never a warning; a clean owned site must pass. PROV-18 drives the real acquisition (Playwright).
    python tools/test_uwre_provenance.py      Exit 0 = all pass."""
import functools
import http.server
import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from modules.uwre import acquire_dna as AD, provenance as PV, store  # noqa: E402

CLI = os.path.join(REPO, "tools", "uwre_rights.py")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a, **k) -> None:
        return None


def jpeg(copyright_text=None) -> bytes:
    from PIL import Image
    im = Image.new("RGB", (8, 8), (200, 120, 40))
    buf = io.BytesIO()
    if copyright_text:
        ex = Image.Exif()
        ex[0x8298] = copyright_text
        im.save(buf, "JPEG", exif=ex)
    else:
        im.save(buf, "JPEG")
    return buf.getvalue()


def site(root, foreign_port, with_terms=True, tagged=True):
    os.makedirs(os.path.join(root, "img"))
    os.makedirs(os.path.join(root, "private"))
    with open(os.path.join(root, "robots.txt"), "w", encoding="utf-8") as f:
        f.write("User-agent: *\nDisallow: /private/\n")
    with open(os.path.join(root, "img", "own.jpg"), "wb") as f:
        f.write(jpeg("(c) Someone Else Photography" if tagged else None))
    foreign = '<img src="http://127.0.0.2:%d/x.jpg">' % foreign_port if foreign_port else ""
    terms = ('<a href="/terms.html">Terms of use</a> <a href="/private/legal.html">Legal</a>' if with_terms else "")
    with open(os.path.join(root, "index.html"), "w", encoding="utf-8") as f:
        f.write('<!doctype html><html><head><title>t</title><link rel="stylesheet" href="/s.css"></head><body>'
                '<main><h1>Villas</h1><img src="/img/own.jpg">%s<p>%s</p></main></body></html>' % (foreign, terms))
    with open(os.path.join(root, "s.css"), "w", encoding="utf-8") as f:
        f.write("@font-face{font-family:x;src:url(https://fonts.gstatic.com/s/x/v1/x.woff2)}")
    with open(os.path.join(root, "terms.html"), "w", encoding="utf-8") as f:
        f.write("<html><body><p>We love our customers and answer every email.</p>"
                "<p>You may not copy or reproduce any content of this site without written permission.</p>"
                "<script>var copy = 'not a clause';</script></body></html>")
    with open(os.path.join(root, "private", "legal.html"), "w", encoding="utf-8") as f:
        f.write("<html><body><p>Queda prohibida la reproducción total o parcial de los contenidos.</p></body></html>")


def serve(root):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Quiet, directory=root))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d" % port


def cli(*args):
    p = subprocess.run([sys.executable, CLI, *args], capture_output=True, text=True, encoding="utf-8")
    try:
        return p.returncode, json.loads(p.stdout)
    except json.JSONDecodeError:
        return p.returncode, {"raw": p.stdout + p.stderr}


def main() -> int:
    r = []
    c = PV.classify
    r.append(("V-UWRE-PROV-01 subdomain of the same site = same_site",
              c("https://www.villa.com/", "https://cdn.villa.com/a.jpg")["origin"] == "same_site"))
    r.append(("V-UWRE-PROV-02 stock host = stock", c("https://villa.com/", "https://images.unsplash.com/p-1")["origin"] == "stock"))
    r.append(("V-UWRE-PROV-03 font service = font_service",
              c("https://villa.com/", "https://fonts.gstatic.com/s/x.woff2")["origin"] == "font_service"))
    r.append(("V-UWRE-PROV-04 builder storage = builder_cdn",
              c("https://villa.framer.website/", "https://framerusercontent.com/images/a.png")["origin"] == "builder_cdn"))
    r.append(("V-UWRE-PROV-05 unknown host = third_party", c("https://villa.com/", "https://other.net/a.png")["origin"] == "third_party"))
    r.append(("V-UWRE-PROV-06 two-level suffix: same site kept, other site split",
              c("https://shop.foo.co.uk/", "https://img.foo.co.uk/a.jpg")["origin"] == "same_site"
              and c("https://foo.co.uk/", "https://bar.co.uk/a.jpg")["origin"] == "third_party"))
    r.append(("V-UWRE-PROV-07 EXIF copyright is read",
              PV.image_rights(jpeg("(c) Studio X")).get("exif_copyright") == "(c) Studio X"))
    xmp = (b"\xff\xd8junk<x:xmpmeta xmlns:x='adobe:ns:meta/'><dc:rights><rdf:Alt><rdf:li xml:lang='x-default'>"
           b"Copyright Agency Y</rdf:li></rdf:Alt></dc:rights><dc:creator><rdf:Seq><rdf:li>Ana Lopez</rdf:li></rdf:Seq>"
           b"</dc:creator></x:xmpmeta>")
    xr = PV.image_rights(xmp)
    r.append(("V-UWRE-PROV-08 XMP rights and creator are read",
              xr.get("xmp_rights") == "Copyright Agency Y" and xr.get("xmp_creator") == "Ana Lopez"))
    r.append(("V-UWRE-PROV-09 an untagged image declares nothing", PV.image_rights(jpeg()) == {}))
    cl = PV.terms_clauses("We love our customers and answer every email. You may not copy or reproduce any content "
                          "without permission.\nQueda prohibida la reproducción total o parcial de los contenidos.")
    r.append(("V-UWRE-PROV-10 copying clauses found in EN and ES, the friendly sentence is not",
              len(cl) == 2 and not any("customers" in x for x in cl)))
    foreign = [{"url": "https://other.net/a.png", "type": "image"}]
    builder = [{"url": "https://framerusercontent.com/a.png", "type": "image"}]
    r.append(("V-UWRE-PROV-11 owned + foreign asset = warning; unknown = note; owned + builder storage = clean",
              PV.report("https://villa.com/", "owned", foreign, [])["warnings"]
              and not PV.report("https://villa.com/", "unknown", foreign, [])["warnings"]
              and PV.report("https://villa.com/", "unknown", foreign, [])["notes"]
              and not PV.report("https://villa.framer.website/", "owned", builder, [])["warnings"]))

    root = tempfile.mkdtemp(prefix="uwre-prov-")
    clean = tempfile.mkdtemp(prefix="uwre-prov-clean-")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); dead = s.getsockname()[1]; s.close()
    site(root, dead)
    site(clean, None, with_terms=False, tagged=False)
    srv, base = serve(root)
    srv2, base2 = serve(clean)
    try:
        rc, out = cli(base + "/index.html", "--allowed-use", "owned")
        w = " ".join(out.get("warnings", []))
        pages = {p["url"].rsplit("/", 1)[-1]: p for p in out.get("terms_pages", [])}
        r.append(("V-UWRE-PROV-12 owned site with foreign asset, tagged photo and a no-copy clause warns (exit 1)",
                  rc == 1 and "127.0.0.2" in w and "Someone Else" in w and "terms pages" in w
                  and pages.get("terms.html", {}).get("clauses") == ["You may not copy or reproduce any content of this site without written permission."]))
        r.append(("V-UWRE-PROV-13 owned: the robots-disallowed terms page is read (same rule as acquire)",
                  pages.get("legal.html", {}).get("status") == "read"))
        rc, out = cli(base + "/index.html", "--allowed-use", "unknown")
        pages = {p["url"].rsplit("/", 1)[-1]: p for p in out.get("terms_pages", [])}
        r.append(("V-UWRE-PROV-14 not owned: same evidence is notes only (exit 0) and the disallowed page is refused",
                  rc == 0 and not out.get("warnings") and out.get("notes")
                  and pages.get("legal.html", {}).get("status") == "refused"))
        rc, out = cli(base2 + "/index.html", "--allowed-use", "owned")
        r.append(("V-UWRE-PROV-15 clean owned site passes, says no terms page is not permission",
                  rc == 0 and not out.get("warnings") and any("absence of terms" in n for n in out.get("notes", []))
                  and out.get("origins", {}).get("font_service") == 1))
        rc, _ = cli(base + "/private/legal.html")
        r.append(("V-UWRE-PROV-16 page disallowed by robots and not owned = exit 4", rc == 4))
        rc, _ = cli("http://127.0.0.1:%d/" % dead, "--allowed-use", "owned")
        r.append(("V-UWRE-PROV-17 unreachable page = exit 3, file:// = exit 2",
                  rc == 3 and cli("file:///etc/hosts", "--allowed-use", "owned")[0] == 2))
        try:
            import playwright  # noqa: F401
            runs = tempfile.mkdtemp(prefix="uwre-prov-runs-")
            url = base + "/index.html"
            summ = AD.acquire(url, store.Run.create("prov", {"kind": "url", "ref": url}, runs), "owned", "test",
                              viewports=(1280,), settle_ms=200)
            ow = " ".join(summ.get("ownership_warnings", []))
            r.append(("V-UWRE-PROV-18 real acquisition records the same evidence and warnings",
                      "Someone Else" in ow and "terms pages" in ow and summ.get("asset_origins", {}).get("same_site", 0) >= 1))
        except ImportError:
            r.append(("V-UWRE-PROV-18 real acquisition (playwright NOT importable here: counted as FAIL, not skipped)", False))
    finally:
        srv.shutdown()
        srv2.shutdown()
    for n, ok in r:
        print(("PASS " if ok else "FAIL ") + n)
    print("%d/%d" % (sum(bool(ok) for _, ok in r), len(r)))
    return 0 if all(ok for _, ok in r) else 1


if __name__ == "__main__":
    sys.exit(main())
