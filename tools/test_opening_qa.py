"""V-OQA-* -- tools/opening_qa.py measured against a fixture whose answers are known (backlog D48-D17/D18/D19).

tools/fixtures/opening_qa/opening.html is served over a local HTTP server (so Resource Timing and the network
emulation behave as on a real host). Its opening lasts ?ms= milliseconds, its counter reaches 50 halfway, early.svg
loads with the HTML, late.svg only after the release, and the 64 px heading (the largest paint) shows only after the
release. /slow/opening.html is the same page with the HTML held back 1.2 s. Every check is driven from both poles:

  AB        a 400 ms opening beats a 1500 ms one, and swapping A and B flips the sign of the delta
  PHASES    marks land in order (half < full <= release) and a mark that never comes true is None, not 0
  FROM-HTML every *_from_html_ms is the same time minus the document's responseEnd (to the millisecond)
  WATERFALL the opening's own asset finished before the release; the deferred one did not
  KB        kb_before_release is the HTML plus what finished before the release, and excludes late.svg
  FPS-SLOW  with the HTML held back 1.2 s the frame rate is not diluted by the time with no document
  LCP       the largest paint is read after the release, so it is the heading, not the loader
  TYPO      a release predicate that does not compile times out with its error named
  CLI       the command line rejects a malformed --mark and an unknown profile

Plane: headless Chromium on this machine, emulated desktop profile. Run: python tools/test_opening_qa.py
"""
from __future__ import annotations

import functools
import http.server
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import opening_qa as OQ  # noqa: E402

FIX = ROOT / "tools" / "fixtures" / "opening_qa"
RELEASE = "!document.body.classList.contains('is-loading')"
SLOW_HTML_S = 1.2
P = F = 0


def check(name: str, cond: bool, detail: str) -> None:
    global P, F
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}: {detail}")
    if cond:
        P += 1
    else:
        F += 1


class _Handler(http.server.SimpleHTTPRequestHandler):
    """Serves the fixture; /slow/<file> is the same file after SLOW_HTML_S (a slow first byte)."""

    def do_GET(self) -> None:
        if self.path.startswith("/slow/"):
            time.sleep(SLOW_HTML_S)
            self.path = self.path[len("/slow"):]
        super().do_GET()

    def log_message(self, *a: object) -> None:  # the suite prints its own lines
        return None


class _Server(http.server.ThreadingHTTPServer):
    def handle_error(self, request: object, client_address: object) -> None:
        # A context closed mid-response aborts the socket (WinError 10053); that is the browser leaving, not a
        # fault in what is measured. Anything else keeps the default traceback.
        if isinstance(sys.exc_info()[1], (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)


def serve() -> tuple[http.server.ThreadingHTTPServer, str]:
    srv = _Server(("127.0.0.1", 0), functools.partial(_Handler, directory=str(FIX)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def close(a: float | None, b: float) -> bool:
    """The tool rounds once (round(x - y)); recomputing from rounded parts can differ by 1 ms (review MEDIUM-4)."""
    return a is not None and abs(a - b) <= 1


def main() -> int:
    from playwright.sync_api import sync_playwright

    srv, host = serve()
    base = host + "/opening.html"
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

            one = OQ.run_once(b, base + "?ms=600", RELEASE, {"full": marks["full"]}, "desktop")
            check("V-OQA-FROM-HTML", close(one["release_from_html_ms"], one["release_ms"] - one["html_ms"])
                  and close(one["full_from_html_ms"], one["full_ms"] - one["html_ms"]) and one["html_ms"] > 0,
                  f"release {one['release_ms']} - html {one['html_ms']} = {one['release_from_html_ms']} (+-1 ms)")
            # The release is polled once per frame, so a heading painted in the release frame is stamped up to a frame
            # earlier (8/8 runs on GEX44: 10-13 ms). Two frames; the loader paints hundreds of ms before.
            check("V-OQA-LCP-AFTER-RELEASE", one["lcp_ms"] is not None and one["lcp_ms"] >= one["release_ms"] - 34,
                  f"largest paint at {one['lcp_ms']} ms, release at {one['release_ms']} ms: the heading, not the "
                  f"loader")

            wf = OQ.cmd_waterfall(b, base + "?ms=600", RELEASE, "desktop")["desktop"]
            names = [x["name"] for x in wf["resources"]]
            check("V-OQA-WATERFALL", "early.svg" in names and "late.svg" not in names,
                  f"finished before the release: {names}")
            late_kb = (FIX / "late.svg").stat().st_size / 1024
            parts = sum(x["kb"] for x in wf["resources"] if x["kb"] is not None)
            check("V-OQA-KB", wf["kb_before_release"] is not None and wf["kb_unexposed_before_release"] == 0
                  and parts <= wf["kb_before_release"] <= parts + 5,
                  f"{wf['kb_before_release']} KB = HTML + {parts:.1f} KB of resources before the release; "
                  f"late.svg ({late_kb:.2f} KB) is not among them")

            slow_html = OQ.run_once(b, host + "/slow/opening.html?ms=900", RELEASE, {}, "desktop")
            diluted = round(slow_html["fps"] * (slow_html["release_ms"] - slow_html["html_ms"])
                            / slow_html["release_ms"])
            check("V-OQA-FPS-SLOW-HTML", slow_html["html_ms"] >= SLOW_HTML_S * 1000 * 0.9
                  and slow_html["fps"] is not None and slow_html["fps"] >= 1.5 * diluted,
                  f"HTML at {slow_html['html_ms']} ms; fps {slow_html['fps']} over the frames' own span, against "
                  f"~{diluted} had navigation-to-release been the denominator")

            try:
                OQ.run_once(b, base, "document.body.classList.contains(", {}, "desktop", timeout_ms=1500)
                typo = "no timeout"
            except OQ.OpeningTimeout as e:
                typo = str(e)
            check("V-OQA-TYPO-NAMED", "does not compile" in typo and "SyntaxError" in typo,
                  f"a broken predicate times out naming it: {typo[:150]}")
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
