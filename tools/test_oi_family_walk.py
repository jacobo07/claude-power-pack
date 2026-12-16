"""OI L5a: repo_family_report walks the tree ONCE and gives exactly the per-family answer.

Reference = the pre-L5a `_marker_hits` (one walk per family), copied below verbatim.
Poles: (1) real repos: new report == reference report; (2) synthetic tree where two families key on the
same filename with different `contains`, in two directories (a body leaking between files or keys fails);
(3) the entry bound cut: both say UNJUDGED; (4) exactly one os.walk per report, zero when no family has
markers. --mutate loads source mutants as separate modules (never rewrites the live file, which the
gsd_x_tier hook imports on every prompt) and each must fail a pole.
"""
import importlib.util, json, os, shutil, sys, tempfile, types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "modules" / "tower" / "families.py"
sys.path.insert(0, str(ROOT))


def load(source=None):
    name = "fam_under_test_%d" % id(source)
    mod = types.ModuleType(name)
    mod.__file__ = str(SRC)
    sys.modules[name] = mod                      # @dataclass looks the module up
    exec(compile(source or SRC.read_text(encoding="utf-8"), str(SRC), "exec"), mod.__dict__)
    return mod


def ref_marker_hits(fm, path, markers):          # pre-L5a implementation, verbatim
    want = {}
    for m in markers or []:
        want.setdefault(m["file"].lower(), []).append(m)
    found, seen = [], 0
    for dirpath, dirnames, filenames in os.walk(path):
        dirnames[:] = [x for x in dirnames if x not in fm._SKIP_DIRS]
        for fn in filenames:
            seen += 1
            if seen > fm._MAX_ENTRIES:
                return found, True
            specs = want.get(fn.lower())
            if not specs:
                continue
            full = os.path.join(dirpath, fn)
            for spec in specs:
                needles = spec.get("contains") or []
                if not needles:
                    found.append(os.path.relpath(full, path))
                    continue
                try:
                    with open(full, "r", encoding="utf-8", errors="replace") as fh:
                        body = fh.read(fm._MAX_READ)
                except OSError:
                    continue
                if any(n in body for n in needles):
                    found.append(os.path.relpath(full, path))
    return found, False


def ref_report(fm, path, fams):
    """Reference for the marker families only (delegates are unchanged by L5a and excluded)."""
    rep = {"in": {}, "unjudged": []}
    for f in fams:
        if not f.repo_markers:
            rep["unjudged"].append(f.id)
            continue
        hits, trunc = ref_marker_hits(fm, path, f.repo_markers)
        if hits:
            rep["in"][f.id] = hits[:5]
        elif trunc:
            rep["unjudged"].append(f.id)
    return rep


def walks(fm, fn):
    n = [0]
    real = fm.os.walk
    def counted(*a, **k):
        n[0] += 1
        return real(*a, **k)
    fm.os.walk = counted
    try:
        out = fn()
    finally:
        fm.os.walk = real
    return out, n[0]


def suite(fm):
    fams = [f for f in fm.load_families() if f.delegate != "family_scan"]
    assert sum(1 for f in fams if f.repo_markers) >= 2, "instrument blind: fewer than 2 marker families"
    # pole 1: real repos
    cands = [ROOT, ROOT.parent / "motion-promo", Path.home() / "Desktop" / "Cursor Projects" / "GEO-audit"]
    real = [p for p in cands if p.is_dir()]
    any_in = False
    for p in real:
        got, ref = fm.repo_family_report(str(p), fams), ref_report(fm, str(p), fams)
        assert got == ref, f"report differs from per-family reference on {p}: {got} vs {ref}"
        any_in |= bool(got["in"])
    # pole 2: shared filename, different contains, two dirs
    d = Path(tempfile.mkdtemp(prefix="oi_famwalk_"))
    try:
        (d / "a").mkdir(); (d / "b").mkdir()
        (d / "a" / "package.json").write_text('{"dependencies": {"alpha-lib": "1"}}', encoding="utf-8")
        (d / "b" / "package.json").write_text('{"dependencies": {"beta-lib": "1"}}', encoding="utf-8")
        (d / "b" / "game.cfg").write_text("x", encoding="utf-8")
        F = fm.Family
        syn = [F("fa", "A", repo_markers=[{"file": "package.json", "contains": ["alpha-lib"]}]),
               F("fb", "B", repo_markers=[{"file": "package.json", "contains": ["beta-lib"]},
                                          {"file": "game.cfg"}]),
               F("fc", "C", repo_markers=[{"file": "package.json", "contains": ["gamma-lib"]}]),
               F("fd", "D")]
        got, n = walks(fm, lambda: fm.repo_family_report(str(d), syn))
        ref = ref_report(fm, str(d), syn)
        assert got == ref, f"synthetic report differs: {got} vs {ref}"
        assert set(got["in"]) == {"fa", "fb"} and got["in"]["fa"] == [os.path.join("a", "package.json")], \
            f"instrument blind: synthetic fixture did not produce the expected split: {got}"
        assert n == 1, f"expected one walk for all families, saw {n}"
        _, n0 = walks(fm, lambda: fm.repo_family_report(str(d), [F("fd", "D")]))
        assert n0 == 0, f"no marker family must mean no walk, saw {n0}"
        # pole 3: the entry bound
        old = fm._MAX_ENTRIES
        fm._MAX_ENTRIES = 1
        try:
            got3, ref3 = fm.repo_family_report(str(d), syn), ref_report(fm, str(d), syn)
        finally:
            fm._MAX_ENTRIES = old
        assert got3 == ref3, f"truncated report differs: {got3} vs {ref3}"
        assert "fc" in got3["unjudged"], "instrument blind: the cut walk did not leave a family UNJUDGED"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return [str(p) for p in real], any_in


def main():
    orig = SRC.read_text(encoding="utf-8")
    if "--mutate" in sys.argv:
        survived = []
        for name, a, b in (
                ("truncation dropped", "return {key: (found[key], True) for key in marker_sets}",
                 "return {key: (found[key], False) for key in marker_sets}"),
                ("body kept across files", "            body = None\n            for key, spec in specs:",
                 "            for key, spec in specs:\n                body = locals().get('body')"),
                ("walk per family", "hits, truncated = walked[i]", "hits, truncated = _marker_hits(path, f.repo_markers)"),
                ("empty sets still walk", "return {}                                # nothing", "pass  # nothing")):
            src = orig.replace(a, b, 1)
            assert src != orig, f"mutant {name!r} did not apply"
            try:
                suite(load(src))
                survived.append(name)
            except AssertionError as e:
                print(f"mutant {name!r} killed: {str(e)[:120]}")
        assert SRC.read_text(encoding="utf-8") == orig
        if survived:
            print("SURVIVED:", survived)
        sys.exit(1 if survived else 0)
    repos, any_in = suite(load())
    print("OK test_oi_family_walk", json.dumps({"real_repos": repos, "some_family_in": any_in}))


if __name__ == "__main__":
    main()
