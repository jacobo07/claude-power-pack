"""V-NEG-BROWSER-* -- browser-plane evidence for VP-NEG-MOTION-001 (backlog D21-E08).

vault/knowledge_base/visual-patterns/motion-negative-examples.md lists seven motion counterexamples "reasoned from
CDIO-07 and WCAG, not yet observed in a rendered build". This suite observes cases 3, 5 and 6 in headless Chromium
on vault/programs/bcap-2/negatives/browser/motion-negatives.html: the correct widget passes, and the `?mutant=`
counterexample is rejected by the same check (both poles).

  HOVER   case 3  the details are reachable by keyboard alone (Tab to the trigger, Enter)
  FOCUS   case 5  after the transition removes the focused trigger, focus is inside the new panel, not on body
  NAME    case 6  the per-letter heading's accessible name is the whole word; reduced motion = no letter animates

Case 4 (drag without keyboard) is observed by V-AJS-BROWSER-DRAG-RED in tools/test_bcap2_animejs_browser.py.
Cases 1, 2 and 7 are contract decisions refused by modules/cdicf/motion_select.py (D21-E05/E06 gates).
Plane: headless Chromium on this machine, file:// page. Not Safari or Firefox, not a screen reader.
Run: python tools/test_bcap2_negatives_browser.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "vault" / "programs" / "bcap-2" / "negatives" / "browser" / "motion-negatives.html"
P = F = 0


def check(name: str, cond: bool, detail: str) -> None:
    global P, F
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}: {detail}")
    if cond:
        P += 1
    else:
        F += 1


def keyboard_reveals(pg) -> bool:
    """Tab from the top of the page to the first control, press Enter: are the details visible?

    The pointer is parked off the card first: it survives a navigation, so a pointer still over the card from an
    earlier hover would open a hover-only reveal and read as "reachable by keyboard"."""
    pg.mouse.move(0, 0)
    pg.keyboard.press("Tab")
    pg.keyboard.press("Enter")
    return pg.locator("#more").is_visible()


def focus_after_transition(pg) -> str:
    pg.click("#open")
    pg.wait_for_timeout(300)                       # the 200 ms transition has ended
    return pg.evaluate("() => { const a = document.activeElement;"
                       " return a === document.body ? 'body' : (a.closest('#panel') ? 'panel' : a.id || a.tagName); }")


def heading_name(pg) -> str:
    snap = pg.locator("#title").aria_snapshot()     # e.g. '- heading "Welcome" [level=2]'
    return snap.split('"')[1] if '"' in snap else snap


def main() -> int:
    from playwright.sync_api import sync_playwright

    url = PAGE.as_uri()
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(reduced_motion="no-preference")

        pg.goto(url)
        good = keyboard_reveals(pg)
        pg.goto(url + "?mutant=hover-only")
        pg.hover("#card")
        by_hover = pg.locator("#more").is_visible()
        pg.goto(url + "?mutant=hover-only")
        bad = keyboard_reveals(pg)
        check("V-NEG-BROWSER-HOVER", good, f"Tab + Enter opens the details on the correct card: {good}")
        check("V-NEG-BROWSER-HOVER-RED", by_hover and not bad,
              f"the hover-only mutant opens on hover ({by_hover}) but not by keyboard ({bad}): rejected")

        pg.goto(url)
        good_f = focus_after_transition(pg)
        pg.goto(url + "?mutant=focus-lost")
        bad_f = focus_after_transition(pg)
        check("V-NEG-BROWSER-FOCUS", good_f == "panel", f"after the transition focus is on: {good_f}")
        check("V-NEG-BROWSER-FOCUS-RED", bad_f == "body",
              f"the mutant that never moves focus drops it to: {bad_f}: rejected")

        pg.goto(url)
        good_n = heading_name(pg)
        pg.goto(url + "?mutant=split-name")
        bad_n = heading_name(pg)
        check("V-NEG-BROWSER-NAME", good_n == "Welcome", f"split-letter heading is named {good_n!r}")
        check("V-NEG-BROWSER-NAME-RED", bad_n != "Welcome",
              f"the mutant without a hidden full string is named {bad_n!r}: rejected")
        pg.close()

        rp = b.new_page(reduced_motion="reduce")
        rp.goto(url)
        running = rp.evaluate("() => document.getAnimations().length")
        normal = b.new_page(reduced_motion="no-preference")
        normal.goto(url)
        animated = normal.evaluate("() => document.getAnimations().length")
        check("V-NEG-BROWSER-NAME-REDUCED", running == 0 and animated > 0 and heading_name(rp) == "Welcome",
              f"{animated} letter animations normally, {running} under reduce; the name stays whole")
        rp.close()
        normal.close()
        b.close()

    print(f"NEG_BROWSER_PASS={P}/{P + F}")
    return 1 if F else 0


if __name__ == "__main__":
    sys.exit(main())
