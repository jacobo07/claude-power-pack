"""D4 jit_skill_loader: relevance gate, lazy imports, hard deadline. Both poles + mutants.

Run: python tools/test_oi_jit_d4.py            (all poles)
     python tools/test_oi_jit_d4.py --mutate   (each mutant must make the suite FAIL; exit 0 only if all do)
Poles: spec relevance (negative control: PP/OI prompt gets no WSR spec; positive: a WSR prompt does; control
env PP_JIT_SPEC_ALWAYS=1 proves the negative pole could fail), displacement by a stem-matching spec,
trivial-prompt equivalence vs PP_JIT_EAGER=1 and lazy import proof, error context keeps the full path,
deadline answers fail-open fast (control: deadline 0 waits).
"""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT / "tools" / "jit_skill_loader.py"


_LINKS = []


def mk_home(root=ROOT):
    h = Path(tempfile.mkdtemp(prefix="oi_d4_"))
    (h / ".claude" / "skills").mkdir(parents=True)
    link = h / ".claude" / "skills" / "claude-power-pack"
    try:
        link.symlink_to(root)
    except OSError:
        # Windows without the symlink privilege (WinError 1314): a directory junction needs none.
        if os.name != "nt":
            raise
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(root)], check=True,
                       capture_output=True, stdin=subprocess.DEVNULL)
    _LINKS.append(link)
    return h


def _rm(d):
    """Remove a temp tree, unlinking any link we made first so the linked repo can never be walked."""
    for link in [l for l in _LINKS if str(l).startswith(str(d))]:
        try:
            os.rmdir(link) if os.name == "nt" else link.unlink()
        except OSError as e:
            print(f"warning: could not unlink {link}: {e}; leaving {d} in place", file=sys.stderr)
            _LINKS.remove(link)
            return
        _LINKS.remove(link)
    shutil.rmtree(d, ignore_errors=True)


def mk_cwd(extra=None):
    c = Path(tempfile.mkdtemp(prefix="oi_d4cwd_"))
    sp = c / "vault" / "specs"
    sp.mkdir(parents=True)
    (sp / "other-thing.md").write_text("# Other thing\nunrelated body about gardening tomatoes\n")
    for name, body in (extra or {}).items():
        (sp / name).write_text(body)
    # newest = WSR
    (sp / "wsr-reconstruction.md").write_text(
        "# Wii Sports Resort reconstruction\nMatch the WSR boot.dol decompilation, wii sports resort assets.\n" * 5)
    now = time.time()
    for f in sp.glob("*.md"):                       # same-tick writes tie on mtime: pin the order explicitly
        os.utime(f, (now - 100, now - 100))
    os.utime(sp / "wsr-reconstruction.md", (now, now))
    return c


def run_loader(loader, home, cwd, prompt, env_extra=None, sid="t"):
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), **(env_extra or {}))
    env.pop("PP_JIT_EAGER", None) if not (env_extra or {}).get("PP_JIT_EAGER") else None
    t0 = time.time()
    r = subprocess.run([sys.executable, str(loader)], input=json.dumps(
        {"prompt": prompt, "cwd": str(cwd), "session_id": sid + str(time.time())}),
        capture_output=True, text=True, env=env, cwd=cwd, timeout=60)
    dt = time.time() - t0
    out = json.loads(r.stdout)
    # The loader prints the spec path with the host separator (vault\specs\x.md on Windows); compare in POSIX form.
    return out.get("additionalContext", "").replace("\\", "/"), dt


def suite(loader):
    home, cwd = mk_home(), mk_cwd()
    PP = "implement the OI verdict shadow gate for the power pack jit hook"
    ctx, _ = run_loader(loader, home, cwd, PP)
    assert "wsr-reconstruction" not in ctx, "negative control: WSR spec leaked into a PP prompt"
    ctx, _ = run_loader(loader, home, cwd, PP, {"PP_JIT_SPEC_ALWAYS": "1"})
    assert "wsr-reconstruction" in ctx, "instrument blind: control env did not reproduce the misroute"
    ctx, _ = run_loader(loader, home, cwd, "continue the wsr reconstruction work on the boot.dol")
    assert "ACTIVE PROJECT SPEC: vault/specs/wsr-reconstruction.md" in ctx, "positive pole: relevant spec not injected"
    # displacement: latest is WSR, prompt names the older spec by two stem words
    cwd2 = mk_cwd({"mission-continuity-handoff.md": "# Mission continuity handoff\nresume contract\n"})
    os.utime(cwd2 / "vault/specs/mission-continuity-handoff.md", (1, 1))
    ctx, _ = run_loader(loader, home, cwd2, "fix the mission continuity handoff resume path please")
    assert "mission-continuity-handoff.md" in ctx and "wsr-reconstruction" not in ctx, "stem-matching spec not selected"
    # trivial prompts: identical output vs eager control, and no heavy import
    for ack in ("ok", "continue", "dale", "yes do it"):
        a, _ = run_loader(loader, home, cwd, ack, sid="same")
        b, _ = run_loader(loader, home, cwd, ack, {"PP_JIT_EAGER": "1"}, sid="same")
        assert a == b, f"trivial path changed output for {ack!r}"
    code = ("import sys,runpy,json;sys.argv=['x'];sys.stdin=__import__('io').StringIO(json.dumps({'prompt':%r,'cwd':%r}));"
            # Load as a real module so the throttle pre-check can be pinned open: its state lives in the repo's
            # vault/pp_agents/throttle, which live sessions (and earlier runs) touch, so leaving it real makes
            # the non-trivial pole depend on whatever fired in the last 5 minutes.
            "import importlib.util as u;s=u.spec_from_file_location('jit',%r);mm=u.module_from_spec(s);s.loader.exec_module(mm);"
            # Same for the CEPS store: through the junction it is the tested repo's real one. error_pole covers it.
            "mm._proactive_any_eligible=lambda:True;mm._recent_error_context=lambda *a,**k:{};m={'run':mm.run};m['run']({'prompt':%r,'cwd':%r,'session_id':'z'});"
            "print(json.dumps([k in sys.modules for k in ('modules.pp_agents.proactive_dispatcher','modules.sdd_os.activation')]))")
    def heavy(prompt):
        c = code % (prompt, str(cwd), str(loader), prompt, str(cwd))
        r = subprocess.run([sys.executable, "-c", c], capture_output=True, text=True,
                           env=dict(os.environ, HOME=str(home), USERPROFILE=str(home)), cwd=cwd)
        return json.loads(r.stdout.strip().splitlines()[-1])
    assert heavy("ok") == [False, False], "trivial prompt imported the heavy graph"
    assert heavy("please implement the full jit dispatcher refactor for the loader module")[0] is True, \
        "non-trivial prompt must still reach the dispatcher"
    # deadline: sitecustomize slows run() (hashlib.sha1 in _active_spec) by 3 s
    sc = Path(tempfile.mkdtemp(prefix="oi_d4sc_"))
    (sc / "sitecustomize.py").write_text(
        "import hashlib,time\n_o=hashlib.sha1\nhashlib.sha1=lambda *a,**k:(time.sleep(3),_o(*a,**k))[1]\n")
    slow = {"PYTHONPATH": str(sc)}
    ctx, dt = run_loader(loader, home, cwd, PP, {**slow, "PP_JIT_DEADLINE_SEC": "0.6"})
    assert dt < 2.5, f"deadline not enforced ({dt:.1f}s)"
    ctx0, dt0 = run_loader(loader, home, cwd, PP, {**slow, "PP_JIT_DEADLINE_SEC": "0"})
    assert dt0 >= 3.0, f"control: slow path did not take >=3s ({dt0:.1f}s); instrument blind"
    for d in (home, cwd, cwd2, sc):
        _rm(d)


def error_pole():
    """A current CEPS error keeps the full proactive path; none lets trivial prompts skip it."""
    import importlib.util
    # Path.home() reads USERPROFILE on Windows, HOME elsewhere: set both or the real CEPS store leaks in.
    os.environ["HOME"] = os.environ["USERPROFILE"] = str(mk_home())
    spec = importlib.util.spec_from_file_location("jl_t", REAL)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    # "No current error" pole. Through the junction the CEPS store is the tested repo's real one, which may hold
    # a recent error; pin it empty here. The error-present pole follows below.
    m._recent_error_context = lambda *a, **k: {}
    assert m._skip_proactive_for_trivial({"prompt": "ok"}) is True
    assert m._skip_proactive_for_trivial({"prompt": "implement the whole thing now, with tests please ok"}) is False
    m._recent_error_context = lambda *a, **k: {"current_error": "boom"}
    assert m._skip_proactive_for_trivial({"prompt": "ok"}) is False, "error context must keep the dispatcher"
    sdd = (ROOT / "modules" / "sdd_os" / "activation.py").read_text()
    assert f"MIN_PROMPT_CHARS = {m._SDD_MIN_PROMPT_CHARS}" in sdd, "sdd_os MIN_PROMPT_CHARS drifted from the lazy gate"


def mutants():
    src = REAL.read_text(encoding="utf-8")
    yield "gate always relevant", src.replace(
        "    ptoks = _spec_tokens(prompt)\n    if not ptoks:\n        return False\n    stem",
        "    return True\n    stem", 1)
    yield "no deadline", src.replace('os.environ.get("PP_JIT_DEADLINE_SEC", "8")', '"0"', 1)
    yield "always skip proactive", src.replace(
        "return _is_trivial_prompt(prompt) and not _recent_error_context()", "return True", 1)


def main():
    if "--mutate" in sys.argv:
        survived = []
        for name, text in mutants():
            assert text != REAL.read_text(encoding="utf-8"), f"mutant {name!r} did not apply"
            d = Path(tempfile.mkdtemp(prefix="oi_d4mut_"))
            f = d / "jit_skill_loader.py"; f.write_text(text, encoding="utf-8")
            try:
                if name == "always skip proactive":
                    # caught by the non-trivial reach check
                    suite(f)
                else:
                    suite(f)
                survived.append(name)
            except AssertionError as e:
                print(f"mutant {name!r} killed: {e}")
            shutil.rmtree(d, ignore_errors=True)
        sys.exit(1 if survived else 0)
    suite(REAL)
    error_pole()
    print("OK test_oi_jit_d4")


if __name__ == "__main__":
    main()
