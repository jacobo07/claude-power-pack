"""OI L4c: sdd_os covers cache + substring prefilter keep find_bound_spec's answers, and an edit is seen.

Run: python tools/test_oi_sdd_covers_cache.py            (poles)
     python tools/test_oi_sdd_covers_cache.py --mutate   (each mutant must fail the suite; exit 0 only if all do)
Poles: (1) equivalence on THIS repo's real specs, cache on vs CPP_SDD_COVERS_CACHE=0, cold and warm, for
prompts that bind REFERENCED / STRONG / nothing; (2) a spec whose covers change is re-read (stale-cache
negative control); (3) the warm run reads no spec head (proves the cache is what got faster); (4) _named_in
still refuses a name embedded in a longer one ("ready.md" inside "billing-ready.md").
"""
import importlib.util, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "modules" / "sdd_os" / "spec_binding.py"


def load(path):
    name = f"sb_{time.time_ns()}"
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m                       # @dataclass looks its module up in sys.modules
    spec.loader.exec_module(m)
    return m


def answer(m, prompt, cwd):
    b = m.find_bound_spec(prompt, cwd)
    return (b.bound, str(b.spec_path) if b.spec_path else None, b.strength, b.covers, b.matched, b.reason,
            b.candidates_seen, tuple(str(p) for p in b.undeclared), tuple(str(p) for p in b.alternatives))


def suite(path):
    home = Path(tempfile.mkdtemp(prefix="oi_sdd_home_"))
    saved = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE", "CPP_SDD_COVERS_CACHE")}
    os.environ["HOME"] = os.environ["USERPROFILE"] = str(home)      # Path.home() reads USERPROFILE on Windows
    try:
        m = load(path)
        prompts = ["fix the spec binding in modules/sdd_os and the vault/specs/design-surface-router.md path",
                   "rework the waitlist signup-flow gate",
                   "implement the OI verdict shadow gate for the power pack jit hook",
                   "ok"]
        os.environ["CPP_SDD_COVERS_CACHE"] = "0"
        base = [answer(m, p, ROOT) for p in prompts]
        os.environ["CPP_SDD_COVERS_CACHE"] = "1"
        cold = [answer(m, p, ROOT) for p in prompts]
        cache = home / ".claude" / "cache" / "sdd_covers_cache.json"
        assert cache.is_file(), "cache was never written"
        reads = {"n": 0}
        orig = m._head
        m._head = lambda p: (reads.__setitem__("n", reads["n"] + 1), orig(p))[1]
        warm = [answer(m, p, ROOT) for p in prompts]
        m._head = orig
        assert base == cold == warm, f"cache changed an answer:\n{base}\n{cold}\n{warm}"
        assert reads["n"] == 0, f"warm run still read {reads['n']} spec heads"
        assert any(a[0] for a in base), "instrument blind: no prompt bound a spec in this repo"

        # stale-cache control: covers edited after caching must be seen
        repo = Path(tempfile.mkdtemp(prefix="oi_sdd_repo_"))
        sp = repo / "vault" / "specs"; sp.mkdir(parents=True)
        f = sp / "alpha.md"
        f.write_text("---\ncovers: [zebra-crossing]\n---\nbody\n", encoding="utf-8")
        assert answer(m, "paint the zebra crossing", repo)[0] is True, "positive pole: fresh spec not bound"
        f.write_text("---\ncovers: [giraffe-neck, longer]\n---\nbody\n", encoding="utf-8")
        st = f.stat(); os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns + 2_000_000_000))
        assert answer(m, "paint the zebra crossing", repo)[0] is False, "stale cache: edited covers not re-read"
        assert answer(m, "stretch the giraffe neck", repo)[0] is True, "edited covers not bound"
        shutil.rmtree(repo, ignore_errors=True)

        assert m._named_in("ready.md", "see vault/specs/ready.md now") is True
        assert m._named_in("ready.md", "see billing-ready.md now") is False, "prefilter broke the boundary rule"
    finally:
        for k, v in saved.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        shutil.rmtree(home, ignore_errors=True)


def mutants():
    src = SRC.read_text(encoding="utf-8")
    yield "stamp ignored", src.replace("hit[:2] == stamp", "True", 1)
    yield "prefilter without boundary", src.replace(
        "needle in haystack and re.search(", "needle in haystack or re.search(", 1)
    yield "cache never read", src.replace("return data[\"e\"]", "return {}", 1)


def main():
    if "--mutate" in sys.argv:
        survived = []
        for name, text in mutants():
            assert text != SRC.read_text(encoding="utf-8"), f"mutant {name!r} did not apply"
            d = Path(tempfile.mkdtemp(prefix="oi_sdd_mut_")); f = d / "spec_binding.py"
            f.write_text(text, encoding="utf-8")
            try:
                suite(f); survived.append(name)
            except AssertionError as e:
                print(f"mutant {name!r} killed: {str(e).splitlines()[0]}")
            shutil.rmtree(d, ignore_errors=True)
        if survived:
            print("SURVIVED:", survived)
        sys.exit(1 if survived else 0)
    suite(SRC)
    print("OK test_oi_sdd_covers_cache")


if __name__ == "__main__":
    main()
