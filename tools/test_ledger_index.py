"""V-LEDGER-*: the append-aware ledger index returns exactly what a full re-parse returns (AMH R1, 2026-11-28).

Run from the repo root: python tools/test_ledger_index.py   (exit 0 = all gates pass)
Each gate compares ledger_events() with the index ON against the reference full re-parse (index OFF) on the
same bytes. Mutation drills plant the two plausible bugs and require the comparison to go red."""
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gsd_long_run as lr  # noqa: E402

FAILS: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    print(("PASS " if cond else "FAIL ") + name + (f"  {detail}" if detail and not cond else ""))
    if not cond:
        FAILS.append(name)


def both(sid=None):
    os.environ["CPP_LEDGER_INDEX"] = "off"
    ref = lr.ledger_events(sid)
    os.environ["CPP_LEDGER_INDEX"] = "on"
    got = lr.ledger_events(sid)
    return ref, got


def row(sid, ev, **kw):
    return json.dumps({"ts": "2026-11-28T00:00:00+00:00", "session_id": sid, "event": ev, **kw},
                      ensure_ascii=False) + "\n"


def same(name):
    for sid in (None, "a", "b", "zz"):
        ref, got = both(sid)
        check(f"{name} [{sid}]", ref == got, f"ref={len(ref)} got={len(got)}")


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="ledger-index-"))
    os.environ["GSD_LONG_RUN_STATE_DIR"] = str(tmp)
    lp = lr.ledger_path()

    # V-LEDGER-01 no file
    check("V-LEDGER-01 absent file -> []", both() == ([], []))

    # V-LEDGER-02 append through the real writer, between reads
    for i in range(50):
        lr.ledger_append("a" if i % 2 else "b", "e", i=i)
    same("V-LEDGER-02 initial")
    lr.ledger_append("a", "later", n=1)
    same("V-LEDGER-02 after append")
    check("V-LEDGER-02 new row visible", any(r.get("event") == "later" for r in lr.ledger_events("a")))

    # V-LEDGER-03 a partial last line (a concurrent writer mid-write) is not consumed, then completes
    with open(lp, "ab") as fh:
        fh.write(row("a", "partial")[:20].encode())
    same("V-LEDGER-03 fragment pending")
    with open(lp, "ab") as fh:
        fh.write(row("a", "partial")[20:].encode())
    same("V-LEDGER-03 fragment completed")
    check("V-LEDGER-03 completed row counted once",
          sum(1 for r in lr.ledger_events("a") if r.get("event") == "partial") == 1)

    # V-LEDGER-04 a complete last line WITHOUT newline is visible (as the full read showed it), and still once
    with open(lp, "ab") as fh:
        fh.write(row("b", "nonl").rstrip("\n").encode())
    same("V-LEDGER-04 unterminated complete line")
    with open(lp, "ab") as fh:
        fh.write(b"\n")
    same("V-LEDGER-04 then terminated")
    check("V-LEDGER-04 once", sum(1 for r in lr.ledger_events("b") if r.get("event") == "nonl") == 1)

    # V-LEDGER-05 truncation / rewrite / replacement re-parse from zero
    lp.write_text(row("a", "fresh1") + row("b", "fresh2"), encoding="utf-8")
    same("V-LEDGER-05 rewritten shorter")
    lp.write_text(row("a", "FRESH1") + row("b", "fresh2") + row("a", "x" * 9000), encoding="utf-8")
    same("V-LEDGER-05 rewritten longer, same length prefix")
    body = lp.read_bytes()
    lp.write_bytes(body[:-60] + b'"zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz"}\n')
    same("V-LEDGER-05 tail edited in place")

    # V-LEDGER-06 BOM at file start; U+2028 inside a value (splitlines splits it in both paths)
    lp.write_bytes(b"\xef\xbb\xbf" + row("a", "bom").encode())
    same("V-LEDGER-06 BOM")
    with open(lp, "a", encoding="utf-8") as fh:
        fh.write(row("a", "sep", s="x y") + row("b", "after"))
    same("V-LEDGER-06 U+2028 and garbage")
    with open(lp, "ab") as fh:
        fh.write(b"not json\n[1,2]\n" + row("a", "ok").encode())
    same("V-LEDGER-06 non-dict and junk rows")

    # V-LEDGER-07 returned rows are fresh: editing them never edits the index
    r = lr.ledger_events("a")
    r[0]["event"] = "MUTATED"
    r.clear()
    check("V-LEDGER-07 caller edits do not leak", all(x.get("event") != "MUTATED" for x in lr.ledger_events()))

    # V-LEDGER-08 a second state dir is a separate cache
    tmp2 = Path(tempfile.mkdtemp(prefix="ledger-index-2-"))
    os.environ["GSD_LONG_RUN_STATE_DIR"] = str(tmp2)
    lr.ledger_append("a", "other-dir")
    check("V-LEDGER-08 per-path cache", [e["event"] for e in lr.ledger_events("a")] == ["other-dir"])
    os.environ["GSD_LONG_RUN_STATE_DIR"] = str(tmp)

    # V-LEDGER-09 kill switch takes effect per call
    os.environ["CPP_LEDGER_INDEX"] = "off"
    n0 = len(lr._ledger_cache)
    lr._ledger_cache.clear()
    lr.ledger_events()
    check("V-LEDGER-09 off -> no index built", lr._ledger_cache == {}, f"was {n0}")
    os.environ["CPP_LEDGER_INDEX"] = "on"

    # V-LEDGER-10 incremental: a read after an append parses only the new bytes
    lr._ledger_cache.clear()
    for i in range(2000):
        lr.ledger_append("a", "bulk", i=i)
    lr.ledger_events()
    calls = {"n": 0}
    orig = lr._parse_ledger_text

    def spy(text):
        calls["n"] += len(text)
        return orig(text)
    lr._parse_ledger_text = spy
    lr.ledger_append("a", "one")
    lr.ledger_events("a")
    lr._parse_ledger_text = orig
    check("V-LEDGER-10 only appended bytes parsed", 0 < calls["n"] < 400, f"parsed {calls['n']} chars")

    # Mutation drills: each planted bug must turn a gate red.
    drills = 0
    # M1: the fragment is cached as if complete (consumes a partial line)
    src = Path(lr.__file__).read_text(encoding="utf-8")
    m1 = src.replace('cut = new.rfind(b"\\n") + 1', "cut = len(new)")
    # The size check is a backstop (every shrink also fails the head or tail check, measured 2026-11-28 when a
    # size-check mutant survived), so the third load-bearing guard drilled here is the head signature.
    m2 = src.replace('ok = fh.read(min(_LEDGER_SIG, off)) == c["head"]', "ok = True")
    m3 = src.replace('ok = fh.read(t) == c["tail"]', "ok = True")
    for name, mutated in (("M1 fragment consumed", m1), ("M2 head edit ignored", m2), ("M3 tail edit ignored", m3)):
        if mutated == src:
            check(f"V-LEDGER-MUT {name}: mutation applied", False, "pattern not found")
            continue
        ns: dict = {"__name__": "lr_mut", "__file__": lr.__file__}
        exec(compile(mutated, lr.__file__, "exec"), ns)  # noqa: S102 -- test-only mutant of our own source
        caught = mutant_caught(ns, tmp)
        check(f"V-LEDGER-MUT {name}: caught", caught)
        drills += caught
    # Negative control: the unmutated source must NOT be reported as caught (the drill can say no).
    ns0: dict = {"__name__": "lr_ctl", "__file__": lr.__file__}
    exec(compile(src, lr.__file__, "exec"), ns0)  # noqa: S102
    check("V-LEDGER-MUT control: real source not flagged", not mutant_caught(ns0, tmp))
    print(f"mutants caught: {drills}/3")
    print("ALL PASS" if not FAILS else f"FAILED: {FAILS}")
    return 0 if not FAILS else 1


def mutant_caught(ns: dict, tmp: Path) -> bool:
    """Replay the scenarios that discriminate the three planted bugs against a mutant module."""
    d = Path(tempfile.mkdtemp(prefix="ledger-mut-", dir=tmp))
    os.environ["GSD_LONG_RUN_STATE_DIR"] = str(d)
    p = ns["ledger_path"]()
    ev = ns["ledger_events"]

    def ref():
        os.environ["CPP_LEDGER_INDEX"] = "off"
        try:
            return ev()
        finally:
            os.environ["CPP_LEDGER_INDEX"] = "on"
    p.write_text(row("a", "1") + row("a", "2"), encoding="utf-8")
    ev()
    with open(p, "ab") as fh:
        fh.write(row("a", "3")[:15].encode())
    ev()
    with open(p, "ab") as fh:
        fh.write(row("a", "3")[15:].encode())
    if ev() != ref():
        return True
    p.write_text(row("b", "short"), encoding="utf-8")
    if ev() != ref():
        return True
    # head edited, same length, file grown, last 4 KB unchanged: only the head signature can see it
    long = row("a", "y" * 6000)
    p.write_text(row("a", "1") + long, encoding="utf-8")
    ev()
    p.write_text(row("a", "9") + long + row("a", "new"), encoding="utf-8")
    if ev() != ref():
        return True
    # past the 4 KB head signature, so only the tail check can see the edit
    p.write_text(row("a", "x" * 6000) + row("a", "2"), encoding="utf-8")
    ev()
    b = p.read_bytes()
    p.write_bytes(b[:-4] + b'Z"}\n' + row("a", "grow").encode())
    return ev() != ref()


if __name__ == "__main__":
    sys.exit(main())
