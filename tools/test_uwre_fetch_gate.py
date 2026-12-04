#!/usr/bin/env python3
"""V-UWRE-FETCH gates: acquire_dna.fetch_gate, the one pre-fetch gate for acquire, component --url and motion --url
(review 2026-12-03: the last two loaded live URLs with no scheme or robots check, and a redirect could land acquire on a
robots-disallowed path). Driven from both poles against a local server whose robots.txt disallows /private/ and whose
/start.html redirects there. FETCH-06/07 need Playwright (run through tools/uwre_pw_shim.py on GEX44). Exit 0 = all pass."""
import functools
import http.server
import os
import socket
import sys
import tempfile
import threading

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from modules.uwre import acquire_dna as AD, store  # noqa: E402

PAGE = "<!doctype html><html><head><title>t</title></head><body><p>private page</p></body></html>"


class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path.startswith("/start.html"):
            self.send_response(302)
            self.send_header("Location", "/private/x.html")
            self.end_headers()
            return
        super().do_GET()

    def log_message(self, *a, **k) -> None:
        return None


def outcome(url, use):
    try:
        return "allowed:" + AD.fetch_gate(url, use)["verdict"]
    except AD.RobotsRefusal:
        return "REFUSED-robots"
    except ValueError:
        return "REFUSED-scheme"


def acquire_outcome(url, use, runs, rid):
    try:
        AD.acquire(url, store.Run.create(rid, {"kind": "url", "ref": url}, runs), use, "test", viewports=(1280,), settle_ms=200)
        return "acquired"
    except AD.RobotsRefusal:
        return "REFUSED-robots"


def main() -> int:
    site = tempfile.mkdtemp(prefix="uwre-fg-")
    runs = tempfile.mkdtemp(prefix="uwre-fg-runs-")
    os.makedirs(os.path.join(site, "private"))
    with open(os.path.join(site, "robots.txt"), "w", encoding="utf-8") as f:
        f.write("User-agent: *\nDisallow: /private/\n")
    for p in ("index.html", os.path.join("private", "x.html")):
        with open(os.path.join(site, p), "w", encoding="utf-8") as f:
            f.write(PAGE)
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=site))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % port
    try:
        r = [("V-UWRE-FETCH-01 non-http scheme refused even when owned", outcome("file:///etc/hosts", "owned") == "REFUSED-scheme"),
             ("V-UWRE-FETCH-02 robots-disallowed path refused when not owned", outcome(base + "/private/x.html", "public_reference_study") == "REFUSED-robots"),
             ("V-UWRE-FETCH-03 robots-disallowed path refused when rights unknown", outcome(base + "/private/x.html", None) == "REFUSED-robots"),
             ("V-UWRE-FETCH-04 robots-disallowed path allowed when owned", outcome(base + "/private/x.html", "owned").startswith("allowed")),
             ("V-UWRE-FETCH-05 allowed path passes", outcome(base + "/index.html", "public_reference_study") == "allowed:allowed")]
        try:
            import playwright  # noqa: F401
            has_pw = True
        except ImportError:
            has_pw = False
        if has_pw:
            r.append(("V-UWRE-FETCH-06 acquire refuses when a redirect lands on a robots-disallowed path",
                      acquire_outcome(base + "/start.html", "public_reference_study", runs, "redir-ref") == "REFUSED-robots"))
            r.append(("V-UWRE-FETCH-07 the same redirect is acquired when the source is owned (control)",
                      acquire_outcome(base + "/start.html", "owned", runs, "redir-own") == "acquired"))
        else:
            print("SKIP V-UWRE-FETCH-06/07: playwright not importable on this host")
    finally:
        srv.shutdown()
    for n, ok in r:
        print(("PASS " if ok else "FAIL ") + n)
    print("%d/%d" % (sum(ok for _, ok in r), len(r)))
    return 0 if all(ok for _, ok in r) else 1


if __name__ == "__main__":
    sys.exit(main())
