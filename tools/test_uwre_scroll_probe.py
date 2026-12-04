#!/usr/bin/env python3
"""V-UWRE-SCROLL gates: acquire.scroll_probe on pages whose DOM changes while scrolling (review 2026-12-03: an element
appended by lazy load raised KeyError, one removed before the end raised TypeError later in acquire_dna). A scripted fake
page drives it, so no browser is needed. Exit 0 = all pass."""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from modules.uwre import acquire as A  # noqa: E402

TOP = ("1", "none", "none")
MOVED = ("0.5", "none", "none")


class _Mouse:
    def wheel(self, dx: int, dy: int) -> None:
        return None


class FakePage:
    """PROBE_JS answers come from `states` in order (the last repeats); height 600 means two scroll stops."""

    def __init__(self, states: list) -> None:
        self.states, self.i, self.mouse = states, 0, _Mouse()

    def evaluate(self, expr: str):
        if expr == A.PROBE_JS:
            s = self.states[min(self.i, len(self.states) - 1)]
            self.i += 1
            return dict(s)
        return 600 if "scrollHeight" in expr else 0

    def wait_for_timeout(self, ms: int) -> None:
        return None


def main() -> int:
    r = []
    # 0 moves; 1 stays; 2 is appended by lazy load at the first stop and must be ignored, not crash
    grow = FakePage([{"0": TOP, "1": TOP}, {"0": MOVED, "1": TOP, "2": TOP}, {"0": MOVED, "1": TOP, "2": MOVED},
                     {"0": MOVED, "1": TOP, "2": MOVED}])
    try:
        out = A.scroll_probe(grow)
        r.append(("V-UWRE-SCROLL-01 appended element does not crash and is not compared", set(out["changed"]) == {"0"}
                  and out["appended_during_scroll"] == 1, out))
    except Exception as e:
        r.append(("V-UWRE-SCROLL-01 appended element does not crash and is not compared", False, repr(e)))
    # 0 moves then leaves the DOM before the end: dropped as unmeasured; 1 moves and stays: kept with its final value
    shrink = FakePage([{"0": TOP, "1": TOP}, {"0": MOVED, "1": MOVED}, {"1": MOVED}, {"1": MOVED}])
    try:
        out = A.scroll_probe(shrink)
        r.append(("V-UWRE-SCROLL-02 element removed before the end is dropped, the rest keeps its final",
                  set(out["changed"]) == {"1"} and out["changed"]["1"]["final"] == MOVED and out["removed_before_end"] == 1, out))
    except Exception as e:
        r.append(("V-UWRE-SCROLL-02 element removed before the end is dropped, the rest keeps its final", False, repr(e)))
    # control: a still page reports no change
    still = FakePage([{"0": TOP}])
    out = A.scroll_probe(still)
    r.append(("V-UWRE-SCROLL-03 still page reports nothing changed", out["changed"] == {}, out))
    for n, ok, d in r:
        print(("PASS " if ok else "FAIL ") + n + ("" if ok else "  %s" % (d,)))
    print("%d/%d" % (sum(ok for _, ok, _ in r), len(r)))
    return 0 if all(ok for _, ok, _ in r) else 1


if __name__ == "__main__":
    sys.exit(main())
