"""OI L4c: tis.read_log(session_id=X) skips lines lacking X before parsing; the answer must not change.

Run: python tools/test_oi_tis_prefilter.py            (poles)
     python tools/test_oi_tis_prefilter.py --mutate   (each mutant must fail the suite; exit 0 only if all do)
Poles: (1) on the REAL token logs, for the live session id, several real ids and an absent one, the filtered
read equals "parse everything, then keep session_id == X"; (2) synthetic logs: an id JSON must escape
(quote, backslash, non-ASCII) is still found, a line naming X in another field but with a different
session_id is still excluded, and a malformed line is still skipped; (3) the filtered read is faster on the
real logs (instrument: the prefilter is what is being exercised).
"""
import importlib.util, json, shutil, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "tools" / "tis.py"


def load(path):
    name = f"tis_{time.time_ns()}"
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m)
    return m


def suite(path):
    m = load(path)
    real_dir = load(SRC).LOGS_DIR
    m.LOGS_DIR = real_dir
    t0 = time.perf_counter(); full = m.read_log(); t_full = time.perf_counter() - t0
    assert full, f"instrument blind: no entries under {real_dir}"
    sids = [s for s in dict.fromkeys(e.get("session_id") for e in reversed(full)) if isinstance(s, str) and s][:6]
    sids += [m.get_session_id(), "no-such-session-zz"]
    for sid in sids:
        want = [e for e in full if e.get("session_id") == sid]
        got = m.read_log(session_id=sid)
        assert got == want, f"real logs: read_log(session_id={sid!r}) returned {len(got)} vs {len(want)}"
    t0 = time.perf_counter(); m.read_log(session_id=sids[0]); t_fast = time.perf_counter() - t0
    assert t_fast < t_full, f"prefilter not exercised ({t_fast:.3f}s vs {t_full:.3f}s)"

    d = Path(tempfile.mkdtemp(prefix="oi_tis_"))
    try:
        odd = 'we"ird\\id-é'
        rows = [{"session_id": odd, "n": 1}, {"session_id": "abc", "n": 2},
                {"session_id": "other", "note": "mentions abc here", "n": 3}, {"session_id": "abc", "n": 4}]
        text = "\n".join(json.dumps(r, ensure_ascii=asc) for r, asc in zip(rows, (True, False, False, False)))
        (d / "2026-12-04.jsonl").write_text(text + "\n{not json abc\n", encoding="utf-8")
        m.LOGS_DIR = d
        assert [r["n"] for r in m.read_log(session_id="abc")] == [2, 4], "substring line or bad line leaked"
        assert [r["n"] for r in m.read_log(session_id=odd)] == [1], "escaped session id lost by the prefilter"
        assert len(m.read_log()) == 4, "unfiltered read changed"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def mutants():
    src = SRC.read_text(encoding="utf-8")
    yield "no escape guard", src.replace(
        "if session_id and session_id.isascii() and json.dumps(session_id)[1:-1] == session_id:",
        "if session_id:", 1)
    yield "prefilter replaces exact match", src.replace(
        'if session_id and obj.get("session_id") != session_id:', "if False:", 1)


def main():
    if "--mutate" in sys.argv:
        survived = []
        for name, text in mutants():
            assert text != SRC.read_text(encoding="utf-8"), f"mutant {name!r} did not apply"
            d = Path(tempfile.mkdtemp(prefix="oi_tis_mut_")); f = d / "tis.py"
            f.write_text(text, encoding="utf-8")
            try:
                suite(f); survived.append(name)
            except AssertionError as e:
                print(f"mutant {name!r} killed: {e}")
            shutil.rmtree(d, ignore_errors=True)
        if survived:
            print("SURVIVED:", survived)
        sys.exit(1 if survived else 0)
    suite(SRC)
    print("OK test_oi_tis_prefilter")


if __name__ == "__main__":
    main()
