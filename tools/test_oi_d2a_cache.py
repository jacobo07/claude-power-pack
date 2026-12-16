"""OI hook-deadline: d2a discovery cache must be fast AND never change the answer.

Poles: (1) cached registry == live registry, EVERY field of every family (laptop review 2026-12-04: the
first version compared only kw/derived); (2) touching a REAL input file invalidates (the first version only
faked a stale fingerprint); (2b) a stale fingerprint is ignored; (3) corrupt cache falls back to live.
--mutate: a cache that ignores the fingerprint must fail pole 2.
"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "modules" / "duplicate_to_advantage" / "d2a_engine.py"
CODE = ("import json;import modules.duplicate_to_advantage.d2a_engine as e;"
        "print(json.dumps(e.FAMILY_REGISTRY,sort_keys=True,"
        "default=lambda o: sorted(o) if isinstance(o,(set,frozenset)) else list(o)))")


def run(cache):
    env = dict(os.environ, D2A_REGISTRY_CACHE=str(cache))
    r = subprocess.run([sys.executable, "-c", CODE], cwd=ROOT, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def suite():
    d = Path(tempfile.mkdtemp(prefix="oi_d2a_"))
    c = d / "c.json"
    try:
        live = run(c)                                   # cold: computes + writes
        assert c.exists(), "cache not written"
        assert run(c) == live, "cached registry differs from live"
        # pole 2: a real input touched -> recompute (sentinel planted under the OLD fingerprint must vanish)
        doc = json.loads(c.read_text())
        doc["families"]["KB-SENTINEL"] = {"name": "x", "kw": ["a", "b", "c"], "derived": True}
        c.write_text(json.dumps(doc))
        assert "KB-SENTINEL" in run(c), "instrument blind: a valid cache was not served"
        kb = next((ROOT / "vault" / "knowledge_base").rglob("*.md"))
        st = kb.stat()
        os.utime(kb, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000_000))
        try:
            again = run(c)
        finally:
            os.utime(kb, ns=(st.st_atime_ns, st.st_mtime_ns))
        assert "KB-SENTINEL" not in again, "touched input did not invalidate the cache"
        assert again == live, "recomputed registry differs from live"
        # pole 2b: stale fingerprint ignored
        doc["fp"] = "stale"
        c.write_text(json.dumps(doc))
        assert "KB-SENTINEL" not in run(c), "stale fingerprint was served"
        # pole 3: corrupt cache
        c.write_text("{not json")
        assert run(c) == live, "corrupt cache changed the answer"
        # pole 4 (L4d): the fingerprint follows the tracked KB list, not .git/index churn
        # A FAKE git dir: never touch the shared checkout's real .git/index.
        # L4e: the tracked list is memoised on the index stat, so an idle index forks no git.
        probe = """
import os, json, tempfile, pathlib
import modules.duplicate_to_advantage.d2a_engine as e
p = e._provenance
g = pathlib.Path(tempfile.mkdtemp()); (g/'index').write_bytes(b'a'); (g/'HEAD').write_bytes(b'ref')
e._git_dir = lambda: g
n = [0]; o = p.tracked_paths; extra = set(); olr = p.last_reason; bad = [False]
def counted(*a, **k):
    n[0] += 1
    return frozenset() if bad[0] else (o(*a, **k) | extra)
p.tracked_paths = counted
p.last_reason = lambda *a, **k: 'git ls-files exit 128' if bad[0] else olr(*a, **k)
k = [10**18]
def churn(b):
    k[0] += 10**9; (g/'index').write_bytes(b); os.utime(g/'index', ns=(1, k[0]))
f0 = e._discovery_fingerprint(); c0 = n[0]
fa = e._discovery_fingerprint(); ca = n[0]
churn(b'bb'); f1 = e._discovery_fingerprint(); c1 = n[0]
extra.add('vault/knowledge_base/zz_new/x.md'); churn(b'ccc'); f2 = e._discovery_fingerprint()
extra.clear(); bad[0] = True; churn(b'dddd'); e._discovery_fingerprint(); bad[0] = False
cb = n[0]; e._discovery_fingerprint(); cg = n[0]
os.environ['PP_AUDIT_CUTOFF'] = '2026-01-01'; f3 = e._discovery_fingerprint()
print(json.dumps(dict(f0=f0, fa=fa, f1=f1, f2=f2, f3=f3, c0=c0, ca=ca, c1=c1, cb=cb, cg=cg)))
"""
        r = subprocess.run([sys.executable, "-c", probe], cwd=ROOT, capture_output=True, text=True,
                           env=dict(os.environ, D2A_REGISTRY_CACHE=str(c)))
        assert r.returncode == 0, r.stderr[-800:]
        v = json.loads(r.stdout.strip().splitlines()[-1])
        assert v["c0"] == 1, "instrument blind: the first fingerprint never asked git"
        assert v["fa"] == v["f0"] and v["ca"] == v["c0"], "an unchanged index still forked git"
        assert v["f0"] and v["f1"] == v["f0"] and v["c1"] == v["c0"] + 1, \
            "a .git/index rewrite alone expired the cache (or did not re-ask git)"
        assert v["f2"] != v["f0"], "a newly tracked KB file did not change the fingerprint"
        assert v["cg"] == v["cb"] + 1, "a degraded git answer was memoised"
        assert v["f3"] is None, "a declared audit cutoff must disable the cache"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def main():
    if "--mutate" in sys.argv:
        # Rewrites the engine in place: run --mutate in a worktree, never under live hooks.
        orig = SRC.read_text(encoding="utf-8")
        survived = []
        for name, mutant in (
                ("fingerprint ignored", orig.replace('if doc.get("fp") == fp and', "if", 1)),
                ("index-stat fingerprint", orig.replace(
                    'tracked = getattr(_provenance, "tracked_paths", None)', "tracked = None", 1)),
                ("cutoff cached", orig.replace('return None                                  # history', "pass  # history", 1)),
                ("memo ignores index stat", orig.replace('if m.get("key") == key and m.get("digest"):',
                                                         'if m.get("digest"):', 1)),
                ("memo never read", orig.replace('if m.get("key") == key and m.get("digest"):', "if False:", 1)),
                ("degraded answer memoised", orig.replace("if key is not None and not reason:",
                                                          "if key is not None:", 1))):
            assert mutant != orig, f"mutant {name!r} did not apply"
            SRC.write_text(mutant, encoding="utf-8")
            try:
                suite()
                survived.append(name)
            except AssertionError as e:
                print(f"mutant {name!r} killed: {e}")
            finally:
                SRC.write_text(orig, encoding="utf-8")
        assert SRC.read_text(encoding="utf-8") == orig
        if survived:
            print("SURVIVED:", survived)
        sys.exit(1 if survived else 0)
    suite()
    print("OK test_oi_d2a_cache")


if __name__ == "__main__":
    main()
