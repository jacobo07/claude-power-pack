"""V-SYN-BROWSER-* -- optimistic UI under a stale-response race (Synsation done-gate item 9, backlog SY-1).

tools/bcap2_browser_bench.py already proves UX-11 rollback on one request (good + bad poles). It does not cover
the race the done-gate names: two quick intents whose server replies arrive out of order. This suite drives
vault/programs/bcap-2/synsation/browser/optimistic-race.html in headless Chromium (Playwright):

  RACE        like then unlike; the FIRST reply arrives LAST. The screen must end on the last intent (unliked).
  RACE-RED    the `?mutant=apply-every-reply` page ends on the stale reply (liked) -- the check rejects it.
  ROLLBACK    like (succeeds), then unlike whose request fails: back to the last CONFIRMED state, with a message.

Plane: headless Chromium, file:// page, a fake in-page server. Run: python tools/test_bcap2_synsation_browser.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "vault" / "programs" / "bcap-2" / "synsation" / "browser" / "optimistic-race.html"
P = F = 0
SETTLE_MS = 700


def check(name, cond, detail):
    global P, F
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}: {detail}")
    if cond:
        P += 1
    else:
        F += 1


def race(pg, url: str) -> dict:
    pg.goto(url)
    pg.evaluate("() => { window.plan = [{delay: 400, ok: true}, {delay: 80, ok: true}]; }")
    pg.click("#like")
    pg.click("#like")
    pg.wait_for_timeout(SETTLE_MS)
    return pg.evaluate("() => window.state()")


def main() -> int:
    from playwright.sync_api import sync_playwright

    url = PAGE.as_uri()
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        good = race(pg, url)
        bad = race(pg, url + "?mutant=apply-every-reply")
        check("V-SYN-BROWSER-RACE", good["shown"] is False and good["confirmed"] is False and good["sent"] == 2,
              f"like then unlike with the first reply arriving last ends on the last intent: {good}")
        check("V-SYN-BROWSER-RACE-RED", bad["shown"] is True,
              f"the mutant that applies every reply ends on the stale one and is rejected: {bad}")

        pg.goto(url)
        pg.evaluate("() => { window.plan = [{delay: 40, ok: true}, {delay: 40, ok: false}]; }")
        pg.click("#like")
        pg.wait_for_timeout(200)
        pg.click("#like")
        immediate = pg.evaluate("() => window.state()")
        pg.wait_for_timeout(300)
        after = pg.evaluate("() => window.state()")
        check("V-SYN-BROWSER-ROLLBACK", immediate["shown"] is False and after["shown"] is True
              and after["confirmed"] is True and bool(after["message"]),
              f"the unlike shows at once ({immediate['label']}); its failure restores the confirmed like "
              f"({after['label']}) and says so: {after['message']!r}")
        b.close()

    print(f"SYN_BROWSER_PASS={P}/{P + F}")
    return 1 if F else 0


if __name__ == "__main__":
    sys.exit(main())
