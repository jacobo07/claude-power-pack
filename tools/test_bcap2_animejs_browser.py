"""V-AJS-BROWSER-* -- browser-plane check of VP-AJS-001 (backlog AJ-7, Anime.js done-gate item 7).

tools/test_bcap2_animejs.py proves the pattern corpus and resolver, and says so: "real-browser behaviour
(reduced-motion exercised, timeline cancel, unmount cleanup) is NOT verified here". This suite runs the
library-free reference implementation vault/programs/bcap-2/animejs/browser/vp-ajs-001-stagger.html in headless
Chromium (Playwright) and checks the pattern's own rules:

  ORDER      entrance delays rise with reading order
  BOUNDED    every animation ends by TOTAL_MAX_MS and the scene lands on the real final state (opacity 1)
  REDUCED    under prefers-reduced-motion: reduce, nothing animates and everything is already final
  CANCEL     cancelling mid-scene leaves zero running animations and every element final
  RED        the `?mutant=ignore-reduced` page (reduced-motion branch removed) FAILS the REDUCED check

Plane: headless Chromium on this machine, file:// page. Not Safari or Firefox, and not an Owner project.
Run: python tools/test_bcap2_animejs_browser.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "vault" / "programs" / "bcap-2" / "animejs" / "browser" / "vp-ajs-001-stagger.html"
P = F = 0

STATE_JS = """() => {
  const items = [...document.querySelectorAll('#scene li')];
  return {
    running: document.getAnimations().filter(a => a.playState === 'running').length,
    opacity: items.map(el => Number(getComputedStyle(el).opacity)),
    delays: document.getAnimations().map(a => a.effect.getTiming().delay),
    ends: document.getAnimations().map(a => a.effect.getComputedTiming().endTime),
    max: window.vp.TOTAL_MAX_MS,
  };
}"""


def check(name, cond, detail):
    global P, F
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}: {detail}")
    if cond:
        P += 1
    else:
        F += 1


def reduced_ok(st) -> bool:
    return st["running"] == 0 and not st["delays"] and all(o == 1 for o in st["opacity"])


PAGE2 = PAGE.with_name("vp-ajs-002-draggable.html")
PAGE3 = PAGE.with_name("vp-ajs-003-morph.html")


def _keyboard_reaches(pg) -> bool:
    pg.focus("#vp")
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("ArrowRight")
    return pg.evaluate("() => window.vp.index") == 2


def check_draggable(b) -> None:
    """VP-AJS-002: drag snaps; buttons and keys reach the same positions; reduced = no snap animation; teardown."""
    url = PAGE2.as_uri()
    pg = b.new_page(reduced_motion="no-preference")
    pg.goto(url)
    box = pg.locator("#vp").bounding_box()
    y = box["y"] + box["height"] / 2
    pg.mouse.move(box["x"] + 250, y)
    pg.mouse.down()
    pg.mouse.move(box["x"] + 60, y, steps=8)          # 190 px left: past half a 300 px slide
    pg.mouse.up()
    dragged = pg.evaluate("() => window.vp.index")
    pg.click("#next")
    by_button = pg.evaluate("() => window.vp.index")
    pg.goto(url)
    keys = _keyboard_reaches(pg)
    check("V-AJS-BROWSER-DRAG-ALTERNATIVE", dragged == 1 and by_button == 2 and keys,
          f"drag past half a slide snaps to 1; Next then reaches {by_button}; two ArrowRight presses reach 2: {keys}")
    animated = pg.evaluate("() => getComputedStyle(document.getElementById('track')).transitionDuration")
    pg.evaluate("() => window.vp.destroy()")
    pg.focus("#vp")
    pg.keyboard.press("ArrowRight")
    after = pg.evaluate("() => window.vp.index")
    check("V-AJS-BROWSER-DRAG-TEARDOWN", after == 2, f"after destroy(), ArrowRight leaves the index at {after}")
    pg.close()

    rp = b.new_page(reduced_motion="reduce")
    rp.goto(url)
    still = rp.evaluate("() => getComputedStyle(document.getElementById('track')).transitionDuration")
    rp.click("#next")
    moved = rp.evaluate("() => window.vp.index")
    check("V-AJS-BROWSER-DRAG-REDUCED", still == "0s" and animated != "0s" and moved == 1,
          f"snap transition {animated} normally, {still} under reduce; Next still works (index {moved})")
    rp.goto(url + "?mutant=no-keyboard")
    check("V-AJS-BROWSER-DRAG-RED", not _keyboard_reaches(rp),
          "the mutant without its keyboard path fails the alternative check")
    rp.close()


def _label_now(pg) -> str:
    pg.click("#toggle")
    return pg.evaluate("() => document.getElementById('toggle').getAttribute('aria-label')")


def check_morph(b) -> None:
    """VP-AJS-003: label at the state change, path interpolates, reduced = final shape at once."""
    url = PAGE3.as_uri()
    pg = b.new_page(reduced_motion="no-preference")
    pg.goto(url)
    lab = _label_now(pg)
    pg.wait_for_timeout(100)
    mid = pg.evaluate("() => document.getElementById('shape').getAttribute('d')")
    ends = pg.evaluate("() => [window.vp.PLAY, window.vp.PAUSE, window.vp.DURATION_MS]")
    pg.wait_for_timeout(ends[2] + 200)
    final = pg.evaluate("() => document.getElementById('shape').getAttribute('d')")
    check("V-AJS-BROWSER-MORPH-LABEL-FIRST", lab == "Pause" and mid not in ends[:2] and final == ends[1],
          f"label is '{lab}' the instant the state changes; mid-motion the path is between the shapes; it ends "
          f"on the pause shape: {final == ends[1]}")
    pg.close()

    rp = b.new_page(reduced_motion="reduce")
    rp.goto(url)
    rp.click("#toggle")
    now = rp.evaluate("() => document.getElementById('shape').getAttribute('d')")
    check("V-AJS-BROWSER-MORPH-REDUCED", now == ends[1], "under reduce the final shape is there at once")
    mp = b.new_page(reduced_motion="no-preference")
    mp.goto(url + "?mutant=label-at-end")
    check("V-AJS-BROWSER-MORPH-RED", _label_now(mp) != "Pause",
          "the mutant that labels at the end of the motion fails the label check")
    rp.close()
    mp.close()


def main() -> int:
    from playwright.sync_api import sync_playwright

    url = PAGE.as_uri()
    with sync_playwright() as p:
        b = p.chromium.launch()

        pg = b.new_page(reduced_motion="no-preference")
        pg.goto(url)
        st0 = pg.evaluate(STATE_JS)
        ordered = st0["delays"] == sorted(st0["delays"]) and len(set(st0["delays"])) == len(st0["delays"]) >= 3
        check("V-AJS-BROWSER-ORDER", ordered and st0["opacity"][-1] < 1,
              f"delays {st0['delays']} rise with reading order; the last item starts hidden "
              f"(opacity {st0['opacity'][-1]})")
        pg.wait_for_timeout(st0["max"] + 300)
        st1 = pg.evaluate(STATE_JS)
        check("V-AJS-BROWSER-BOUNDED", max(st0["ends"]) <= st0["max"] and st1["running"] == 0
              and all(o == 1 for o in st1["opacity"]),
              f"longest end {max(st0['ends']):.0f} ms <= {st0['max']} ms; after it, {st1['running']} running, "
              f"opacities {st1['opacity']}")

        pg.goto(url)
        pg.wait_for_timeout(120)
        mid = pg.evaluate(STATE_JS)
        pg.evaluate("() => window.vp.cancelScene()")
        st2 = pg.evaluate(STATE_JS)
        check("V-AJS-BROWSER-CANCEL", mid["running"] > 0 and st2["running"] == 0
              and all(o == 1 for o in st2["opacity"]),
              f"{mid['running']} running mid-scene; after cancel {st2['running']} running, opacities "
              f"{st2['opacity']}")
        pg.close()

        rp = b.new_page(reduced_motion="reduce")
        rp.goto(url)
        st3 = rp.evaluate(STATE_JS)
        rp.goto(url + "?mutant=ignore-reduced")
        st4 = rp.evaluate(STATE_JS)
        check("V-AJS-BROWSER-REDUCED", reduced_ok(st3),
              f"reduce: {st3['running']} running, opacities {st3['opacity']} (all final at once)")
        check("V-AJS-BROWSER-RED", not reduced_ok(st4),
              f"the mutant without its reduced-motion branch is rejected: {st4['running']} running, "
              f"opacities {st4['opacity']}")
        rp.close()
        check_draggable(b)
        check_morph(b)
        b.close()

    print(f"AJS_BROWSER_PASS={P}/{P + F}")
    return 1 if F else 0


if __name__ == "__main__":
    sys.exit(main())
