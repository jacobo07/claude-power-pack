"""V-OQA-* -- tools/opening_qa.py measured against a fixture whose answers are known (backlog D48-D17/D18/D19).

tools/fixtures/opening_qa/opening.html is served over a local HTTP server (so Resource Timing and the network
emulation behave as on a real host). Its opening lasts ?ms= milliseconds, its counter reaches 50 halfway, early.svg
loads with the HTML and late.svg only after the release. Every check is driven from both poles:

  AB        a 400 ms opening beats a 1500 ms one, and swapping A and B flips the sign of the delta
  PHASES    marks land in order (half < full <= release) and a mark that never comes true is None, not 0
  FROM-HTML every *_from_html_ms is the same time minus the document's responseEnd
  WATERFALL the opening's own asset finished before the release; the deferred one did not
  TYPO      a release predicate that throws on every frame times out with its error named
  CLI       the command line rejects a malformed --mark and an unknown profile

Plane: headless Chromium on this machine, emulated desktop profile. Run: python tools/test_opening_qa.py
"""
from __future__ import annotations

import functools
import http.server
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import opening_qa as OQ  # noqa: E402

FIX = ROOT / "tools" / "fixtures" / "opening_qa"
RELEASE = "!document.body.classList.contains('is-loading')"
P = F = 0


def check(name: str, cond: bool, detail: str) -> None:
    global P, F
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}: {detail}")
    if cond:
        P += 1
    else:
        F += 1


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a: object) -> None:  # the suite prints its own lines
        return None


def serve() -> tuple[http.server.ThreadingHTTPServer, str]:
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(FIX)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/opening.html"


def main() -> int:
    from playwright.sync_api import sync_playwright

    srv, base = serve()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            fast, slow = base + "?ms=400", base + "?ms=1500"
            ab = OQ.cmd_ab(b, slow, fast, RELEASE, 2, ["desktop"])["desktop"]
            ba = OQ.cmd_ab(b, fast, slow, RELEASE, 2, ["desktop"])["desktop"]
            check("V-OQA-AB", ab["delta_release_from_html_ms"] < -600,
                  f"B (400 ms) minus A (1500 ms), from HTML: {ab['delta_release_from_html_ms']} ms")
            check("V-OQA-AB-SWAP", ba["delta_release_from_html_ms"] > 600,
                  f"swapped, the delta flips: {ba['delta_release_from_html_ms']} ms")

            marks = OQ.parse_marks(["half=Number(document.querySelector('.n').textContent)>=50",
                                    "full=document.querySelector('.n').textContent==='100'",
                                    "never=document.title==='no such title'"])
            ph = OQ.cmd_phases(b, base + "?ms=900", RELEASE, marks, 2, "desktop")["desktop"]
            check("V-OQA-PHASES-ORDER", ph["half_ms"] < ph["full_ms"] <= ph["release_ms"]
                  and 300 <= ph["full_ms"] - ph["half_ms"] <= 700,
                  f"half {ph['half_ms']} < full {ph['full_ms']} <= release {ph['release_ms']} (half to full ~450 ms "
                  f"on a 900 ms opening)")
            check("V-OQA-PHASES-NEVER-IS-NONE", ph["never_ms"] is None and ph["never_from_html_ms"] is None,
                  f"a mark that never came true reads {ph['never_ms']!r}, not 0")
            check("V-OQA-FPS", ph["fps"] is not None and ph["fps"] > 10, f"frame rate during the opening {ph['fps']}")

            one = OQ.run_once(b, base + "?ms=600", RELEASE, {"full": marks["full"]}, "desktop")
            check("V-OQA-FROM-HTML", one["release_from_html_ms"] == one["release_ms"] - one["html_ms"]
                  and one["full_from_html_ms"] == one["full_ms"] - one["html_ms"] and one["html_ms"] > 0,
                  f"release {one['release_ms']} - html {one['html_ms']} = {one['release_from_html_ms']}")

            wf = OQ.cmd_waterfall(b, base + "?ms=600", RELEASE, "desktop")["desktop"]
            names = [x["name"] for x in wf["resources"]]
            check("V-OQA-WATERFALL", "early.svg" in names and "late.svg" not in names,
                  f"finished before the release: {names}")

            try:
                OQ.run_once(b, base, "document.body.classList.contains(", {}, "desktop", timeout_ms=1500)
                typo = "no timeout"
            except OQ.OpeningTimeout as e:
                typo = str(e)
            check("V-OQA-TYPO-NAMED", "SyntaxError" in typo, f"a broken predicate times out naming it: {typo[:140]}")
            b.close()
    finally:
        srv.shutdown()

    def _exits(argv: list[str]) -> bool:
        try:
            OQ.main(argv)
        except SystemExit as e:
            return bool(e.code)
        return False

    check("V-OQA-CLI-REJECTS", _exits(["phases", "--url", base, "--release", "1", "--mark", "nojs"])
          and _exits(["waterfall", "--url", base, "--release", "1", "--profile", "tablet"]),
          "a --mark without '=' and an unknown profile both exit non-zero before any browser starts")

    print(f"OQA_PASS={P}/{P + F}")
    return 1 if F else 0


if __name__ == "__main__":
    sys.exit(main())
