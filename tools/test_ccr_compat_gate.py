"""V-COMPAT-* gates for tools/ccr_compat_gate.py (spec vault/specs/ccr-compat-gate.md). Run from the repo root:
    python tools/test_ccr_compat_gate.py
Every gate is driven from both poles on the real file shapes; the mutant gates prove the assertions can go red."""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import ccr_compat_gate as g  # noqa: E402

passes = fails = 0


def ok(name: str, ev: str) -> None:
    global passes
    passes += 1
    print(f"PASS {name}: {ev}")


def fail(name: str, why: str) -> None:
    global fails
    fails += 1
    print(f"FAIL {name}: {why}")


def gate(name: str, cond: bool, ev: str) -> None:
    (ok if cond else fail)(name, ev)


POLICY = "// header\nexport const RUNTIME_VERSION = '0.1.0'\nexport const COMPAT = ['2.1.296', '2.1.302']\nexport type Mode = 'enforce'\n"
REGISTER = "import x from 'y'\nconst compatible = COMPAT.includes(version)\n"


def mutant(old: str, new: str) -> dict:
    src = (HERE / "ccr_compat_gate.py").read_text(encoding="utf-8")
    assert old in src, f"mutation anchor missing: {old}"
    ns: dict = {"__name__": "mutant", "__file__": str(HERE / "ccr_compat_gate.py")}
    exec(compile(src.replace(old, new), "mutant", "exec"), ns)
    return ns


def verdict_file(d: pathlib.Path, version: str, host: str, verdicts: dict, flag: bool = True, limits=None) -> None:
    (d / f"verdict-{version}.json").write_text(json.dumps({"host_version": host, "verdicts": verdicts, "all_required_pass": flag, "named_limits": limits or []}), encoding="utf-8")


ALL = {"S1a": "PASS", "S1b": "PASS", "S2": "PASS", "S3": "PASS", "S4": "PASS", "S5": "PASS"}


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="compat_gate_"))
    try:
        # parse and check
        gate("V-COMPAT-PARSE", g.parse_compat(POLICY) == ["2.1.296", "2.1.302"] and g.parse_compat("export const COMPAT = []  // none") == []
             and g.parse_compat("nothing here") is None, "list, empty list and absent line told apart")
        c1, c2 = g.check("2.1.302", POLICY, "r1"), g.check("2.1.303", POLICY, "r1")
        gate("V-COMPAT-CHECK-POLES", c1["verdict"] == "COVERED" and c2["verdict"] == "UNCOVERED", f"{c1['verdict']} / {c2['verdict']}")
        gate("V-COMPAT-CHECK-UNKNOWN", g.check(None, POLICY, "r")["verdict"] == "UNKNOWN" and g.check("2.1.302", "no line", "r")["verdict"] == "UNKNOWN"
             and g.check("2.1.302", None, "r")["verdict"] == "UNKNOWN", "unreadable version or policy is never COVERED")
        gate("V-COMPAT-CHECK-EMPTY-LIST", g.check("2.1.302", "export const COMPAT = []", "r")["verdict"] == "UNCOVERED", "an empty list covers nothing")
        m = mutant('"COVERED" if version in compat else "UNCOVERED"', '"COVERED"')
        gate("V-COMPAT-CHECK-MUTANT", m["check"]("2.1.999", POLICY, "r")["verdict"] == "COVERED" and c2["verdict"] == "UNCOVERED",
             "a check that ignores the list returns COVERED for 2.1.999, so the UNCOVERED assertion above goes red on it")

        # plan
        d = tmp / "v"
        d.mkdir()
        gate("V-COMPAT-PLAN-NO-FILE", not g.plan("2.1.302", d)["ok"], "no verdict file: refused")
        verdict_file(d, "2.1.302", "2.1.301", ALL)
        gate("V-COMPAT-PLAN-WRONG-VERSION", not g.plan("2.1.302", d)["ok"], "verdict measured on another build: refused")
        verdict_file(d, "2.1.302", "2.1.302", {**ALL, "S3": "FAIL"})
        gate("V-COMPAT-PLAN-FAIL", not g.plan("2.1.302", d)["ok"], "a failing required case: refused")
        verdict_file(d, "2.1.302", "2.1.302", {**ALL, "S2": "INCONCLUSIVE"})
        gate("V-COMPAT-PLAN-INCONCLUSIVE", not g.plan("2.1.302", d)["ok"], "INCONCLUSIVE is not PASS")
        verdict_file(d, "2.1.302", "2.1.302", {k: v for k, v in ALL.items() if k != "S4"})
        gate("V-COMPAT-PLAN-MISSING", not g.plan("2.1.302", d)["ok"], "a required case absent: refused")
        verdict_file(d, "2.1.302", "2.1.302", {**ALL, "S1b": "FAIL"}, flag=True)
        gate("V-COMPAT-PLAN-FLAG-NOT-TRUSTED", not g.plan("2.1.302", d)["ok"], "all_required_pass=true with S1b FAIL: the verdicts win")
        verdict_file(d, "2.1.302", "2.1.302", ALL, flag=False)
        p = g.plan("2.1.302", d)
        gate("V-COMPAT-PLAN-PASS", p["ok"] and len(p["steps"]) == 5 and "2.1.302" in p["steps"][1], "all required PASS: five steps naming the version")
        verdict_file(d, "2.1.302", "2.1.302", {**ALL, "S5": "INCONCLUSIVE"}, limits=["S5=INCONCLUSIVE"])
        p = g.plan("2.1.302", d)
        gate("V-COMPAT-PLAN-S5-LIMIT", p["ok"] and p["named_limits"] == ["S5=INCONCLUSIVE"], "S5 INCONCLUSIVE allowed and named")
        verdict_file(d, "2.1.302", "2.1.301", ALL)
        m = mutant('if v.get("host_version") != version:', "if False:")
        gate("V-COMPAT-PLAN-MUTANT", m["plan"]("2.1.302", d)["ok"] is True and not g.plan("2.1.302", d)["ok"],
             "a plan that ignores the recorded version accepts the 2.1.301 verdict, so the wrong-version assertion goes red on it")

        # reprobe must refuse without --confirm and must not run anything
        before = set(d.iterdir())
        rc, out = g.reprobe(False, "2.1.302", "r")
        gate("V-COMPAT-REPROBE-REFUSES", rc == 2 and not out["ok"] and set(d.iterdir()) == before, "no --confirm: refused, nothing written")

        # source-check
        ccr = tmp / "ccr"
        (ccr / "active" / "hooks").mkdir(parents=True)
        (ccr / "active" / "hooks" / "policy.ts").write_text(POLICY, encoding="utf-8")
        (ccr / "active" / "hooks" / "register.ts").write_text(REGISTER, encoding="utf-8")
        tree = tmp / "tree"
        (tree / "mods" / "cpp-cognitive-runtime" / "hooks").mkdir(parents=True)
        th = tree / "mods" / "cpp-cognitive-runtime" / "hooks"
        (th / "policy.ts").write_text(POLICY.replace("'2.1.302'", "'2.1.296', '2.1.303'").replace("['2.1.296', '2.1.296'", "['2.1.296'"), encoding="utf-8")
        (th / "register.ts").write_text(REGISTER.replace("\n", "\r\n"), encoding="utf-8", newline="")
        gate("V-COMPAT-SOURCE-SAME", g.source_check(tree, ccr)["verdict"] == "SAME_EXCEPT_COMPAT", "only COMPAT and CRLF differ: same")
        (th / "policy.ts").write_text(POLICY + "export const EXTRA = 1\n", encoding="utf-8")
        gate("V-COMPAT-SOURCE-DIFFERS", g.source_check(tree, ccr)["verdict"] == "DIFFERS", "an extra line: DIFFERS (the 2026-10-17 regression shape)")
        (th / "policy.ts").unlink()
        gate("V-COMPAT-SOURCE-UNKNOWN", g.source_check(tree, ccr)["verdict"] == "UNKNOWN", "a missing file is UNKNOWN, not SAME")

        # real environment: the shapes above are the real ones, so read the real active release too
        policy, rel = g.active_release()
        live = g.check(g.host_version(), policy, rel)
        gate("V-COMPAT-LIVE-READ", g.parse_compat(policy) is not None and live["verdict"] in ("COVERED", "UNCOVERED"),
             f"active {rel}: host {live['host']} {live['verdict']} compat={live['compat']}")

        # the durable probe: driver selftest and plugin validation
        run = dict(capture_output=True, text=True, encoding="utf-8", errors="replace")   # validate prints non-cp1252 glyphs
        p1 = subprocess.run([sys.executable, "-I", str(HERE / "ccr_compat_probe.py"), "--selftest"], timeout=120, **run)
        gate("V-COMPAT-PROBE-SELFTEST", p1.returncode == 0 and "UZ_SELFTEST=PASS" in p1.stdout, "driver selftest")
        claude = shutil.which("claude")
        p2 = subprocess.run([claude, "plugin", "validate", str(REPO / "mods" / "ccr-uz-probe")], timeout=180, **run) if claude else None
        gate("V-COMPAT-PROBE-VALIDATES", bool(p2) and p2.returncode == 0 and "Validation passed" in p2.stdout, "claude plugin validate mods/ccr-uz-probe")

        # introspection and unadmitted runs are side-effect free (2026-10-17: --help started the live Haiku probe)
        import os
        import importlib.util
        bindir, marker, rdir = tmp / "bin", tmp / "claude_was_called.txt", tmp / "res"
        bindir.mkdir()
        (bindir / "claude.cmd").write_text(f"@echo off\r\necho called>>\"{marker}\"\r\necho 9.9.9 (Claude Code)\r\n", encoding="ascii")
        env = {**os.environ, "PATH": str(bindir) + os.pathsep + os.environ.get("PATH", "")}
        res_arg = ["--results", str(rdir / "probe-results.json")]

        def raw(*args):
            return subprocess.run([sys.executable, "-I", str(HERE / "ccr_compat_probe.py"), *args], timeout=60, env=env, **run)
        for name, args, want_rc in (("HELP", ["--help"], 0), ("H", ["-h"], 0), ("DESCRIBE", ["--describe"], 0), ("BADARG", ["--bogus"], 64),
                                    ("NOVALUE", ["--cases"], 64), ("NODESC", [], 2), ("NODESC-FRESH", ["--fresh", *res_arg], 2),
                                    ("BADDESC", ["--live-descriptor", str(tmp / "missing.json"), *res_arg], 2)):
            r = raw(*args)
            gate(f"V-COMPAT-RAW-{name}", r.returncode == want_rc and not marker.exists() and not rdir.exists(),
                 f"rc={r.returncode} (want {want_rc}); no claude call, no results dir")
        gate("V-COMPAT-RAW-HELP-TEXT", "--describe" in raw("--help").stdout and '"S5"' in raw("--describe").stdout, "help and describe say what they are")
        spec = importlib.util.spec_from_file_location("probe_mod", HERE / "ccr_compat_probe.py")
        pm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pm)
        import time as _t
        good = tmp / "good.json"
        good.write_text(json.dumps({"issued_by": "ccr_compat_gate", "expires": _t.time() + 60, "results": str(pm.RESULTS)}), encoding="utf-8")
        gate("V-COMPAT-DESC-ADMITS", pm.live_admitted(str(good))[0] is True, "a gate-issued, unexpired descriptor for this path admits")
        for tag, body in (("EXPIRED", {"issued_by": "ccr_compat_gate", "expires": 1, "results": str(pm.RESULTS)}),
                          ("FOREIGN", {"issued_by": "someone", "expires": _t.time() + 60, "results": str(pm.RESULTS)}),
                          ("OTHERPATH", {"issued_by": "ccr_compat_gate", "expires": _t.time() + 60, "results": str(tmp / "x.json")}),
                          ("NOEXPIRY", {"issued_by": "ccr_compat_gate", "results": str(pm.RESULTS)})):
            f = tmp / f"d-{tag}.json"
            f.write_text(json.dumps(body), encoding="utf-8")
            gate(f"V-COMPAT-DESC-{tag}", pm.live_admitted(str(f))[0] is False, "refused")

        # reprobe: a partial or ungoverned result is archived evidence, never a verdict
        fake_repo, fake_v = tmp / "fakerepo", tmp / "fakeverdicts"
        (fake_repo / "tools").mkdir(parents=True)
        fake_v.mkdir()
        (fake_v / "probe-results.json").write_text('{"host":"2.1.302 (Claude Code)","cases":[{"id":"S1a"}],"spent":1}', encoding="utf-8")
        stub = ("import sys,json\nA=sys.argv\nassert '--live-descriptor' in A\nout=A[A.index('--results')+1]\n"
                "full={k:'PASS' for k in ('S1a','S1b','S2','S3','S4','S5')}\n"
                "part={'S1a':'PASS'}\nMODE=open(out+'.mode').read()\n"
                "json.dump({'host':'2.1.302 (Claude Code)','governed':MODE!='ungoverned','verdicts':part if MODE=='partial' else full,"
                "'all_required_pass':True,'named_limits':[],'spent':5},open(out,'w'))\n")
        (fake_repo / "tools" / "ccr_compat_probe.py").write_text(stub, encoding="utf-8")
        old_repo, old_v = g.REPO, g.VERDICTS
        g.REPO, g.VERDICTS = fake_repo, fake_v
        try:
            outcomes = {}
            for mode in ("partial", "ungoverned", "full"):
                (fake_v / "probe-results.json.mode").write_text(mode, encoding="utf-8")
                outcomes[mode] = g.reprobe(True, "2.1.302", "r")
            gate("V-COMPAT-REPROBE-PARTIAL", outcomes["partial"][0] == 1 and outcomes["partial"][1].get("state") == "PROBE_PARTIAL_UNCONFIRMED",
                 "an interrupted run is PROBE_PARTIAL_UNCONFIRMED")
            gate("V-COMPAT-REPROBE-UNGOVERNED", outcomes["ungoverned"][0] == 1, "complete verdicts without governed:true are refused")
            gate("V-COMPAT-REPROBE-FULL", outcomes["full"][0] == 0 and (fake_v / "verdict-2.1.302.json").exists(), "control: a governed complete run writes the verdict")
            gate("V-COMPAT-REPROBE-ARCHIVES-PRIOR", len(list(fake_v.glob("probe-results.unconfirmed-*.json"))) >= 1,
                 "the pre-existing artifact survives --fresh as probe-results.unconfirmed-<sha>.json")
        finally:
            g.REPO, g.VERDICTS = old_repo, old_v

        # the probe plugin and the driver must agree on where rows go (2026-10-24: a hardcoded Windows path in the plugin
        # made every case on Linux read 0 rows = INCONCLUSIVE, which looks exactly like "this host is unmeasurable")
        import ccr_compat_probe as pr
        plugin_src = (REPO / "mods" / "ccr-uz-probe" / "hooks" / "register.ts").read_text(encoding="utf-8")

        def out_env_agrees(src: str, env: dict) -> bool:
            return f"$.env.get('{pr.ENV_OUT}')" in src and env.get(pr.ENV_OUT) == pr.OUT.as_posix()

        gate("V-COMPAT-PROBE-OUT-ENV", out_env_agrees(plugin_src, pr.probe_env()), f"plugin reads {pr.ENV_OUT}; the driver exports it as {pr.OUT.as_posix()}")
        gate("V-COMPAT-PROBE-OUT-ENV-MUTANT", not out_env_agrees(plugin_src.replace(pr.ENV_OUT, "CCR_OTHER"), pr.probe_env())
             and not out_env_agrees(plugin_src, {}), "a renamed variable on either side is caught")

        # widen (Owner Q2 = auto): builds the release CANDIDATE by editing COMPAT; never releases, never edits anything else
        wv, tree = tmp / "wv", tmp / "wtree"
        wv.mkdir()
        wpol = tree / "mods" / "cpp-cognitive-runtime" / "hooks" / "policy.ts"
        wpol.parent.mkdir(parents=True)

        def fresh_tree(text: str = POLICY) -> None:
            wpol.write_bytes(text.encode("utf-8"))

        def untouched(res: dict, text: str = POLICY) -> bool:
            return res["ok"] is False and wpol.read_bytes() == text.encode("utf-8")

        fresh_tree()
        gate("V-COMPAT-WIDEN-NO-VERDICT", untouched(g.widen("2.1.310", tree, wv, "linux-gex44")), "no verdict: refused, policy.ts byte-identical")
        verdict_file(wv, "2.1.310", "2.1.302", ALL)
        gate("V-COMPAT-WIDEN-VERSION-MISMATCH", untouched(g.widen("2.1.310", tree, wv, "linux-gex44")), "verdict from another build: refused")
        verdict_file(wv, "2.1.310", "2.1.310", {**ALL, "S2": "INCONCLUSIVE"})
        gate("V-COMPAT-WIDEN-INCONCLUSIVE", untouched(g.widen("2.1.310", tree, wv, "linux-gex44")), "INCONCLUSIVE is never PASS")
        verdict_file(wv, "2.1.310", "2.1.310", {**ALL, "S3": "FAIL"})
        gate("V-COMPAT-WIDEN-FAILING-CASE", untouched(g.widen("2.1.310", tree, wv, "linux-gex44")), "a failing required case: refused")
        verdict_file(wv, "2.1.310", "2.1.310", {k: v for k, v in ALL.items() if k != "S4"})
        gate("V-COMPAT-WIDEN-MISSING-CASE", untouched(g.widen("2.1.310", tree, wv, "linux-gex44")), "a required case absent: refused")
        verdict_file(wv, "2.1.310", "2.1.310", ALL)
        gate("V-COMPAT-WIDEN-HOST-UNREADABLE", untouched(g.widen(None, tree, wv, "linux-gex44")), "unreadable host version: refused")
        fresh_tree("export const RUNTIME_VERSION = '0.1.0'\n")
        gate("V-COMPAT-WIDEN-NO-COMPAT-LINE", untouched(g.widen("2.1.310", tree, wv, "linux-gex44"), "export const RUNTIME_VERSION = '0.1.0'\n"),
             "a policy.ts without a COMPAT line: refused, never invented")
        fresh_tree()
        w = g.widen("2.1.310", tree, wv, "linux-gex44")
        edited = wpol.read_text(encoding="utf-8")
        gate("V-COMPAT-WIDEN-CONTROL", w["ok"] is True and w["plane"] == "linux-gex44" and w["compat_after"] == ["2.1.296", "2.1.302", "2.1.310"]
             and g.parse_compat(edited) == ["2.1.296", "2.1.302", "2.1.310"], "control: all four PASS reaches the edit, plane labelled")
        gate("V-COMPAT-WIDEN-ONLY-COMPAT-LINE", g.COMPAT_RE.sub("M", edited) == g.COMPAT_RE.sub("M", POLICY), "nothing but the COMPAT line changed")
        gate("V-COMPAT-WIDEN-NEVER-RELEASES", "ccr_release.py release" in " ".join(w["laptop_steps"]) and "released" not in w,
             "the candidate lists the release as a LAPTOP step and did not run it")
        w2 = g.widen("2.1.310", tree, wv, "linux-gex44")
        gate("V-COMPAT-WIDEN-IDEMPOTENT", w2["ok"] is True and w2.get("already") is True and wpol.read_text(encoding="utf-8") == edited, "a second widen changes nothing")
        fresh_tree(POLICY.replace("\n", "\r\n"))
        g.widen("2.1.310", tree, wv, "linux-gex44")
        crlf = wpol.read_bytes()
        gate("V-COMPAT-WIDEN-CRLF", crlf.count(b"\r\n") == POLICY.count("\n") and crlf.count(b"\n") == crlf.count(b"\r\n"), "CRLF line endings survive the edit")
        fresh_tree()
        m = mutant('p = plan(version, verdict_dir)\n    if not p["ok"]:', 'p = plan(version, verdict_dir)\n    if False:')
        verdict_file(wv, "2.1.310", "2.1.310", {**ALL, "S2": "INCONCLUSIVE"})
        mw = m["widen"]("2.1.310", tree, wv, "linux-gex44")
        gate("V-COMPAT-WIDEN-MUTANT", mw.get("ok") is True and "2.1.310" in wpol.read_text(encoding="utf-8")
             and g.widen("2.1.310", tree, wv, "linux-gex44")["ok"] is False,
             "a widen that skips the plan check edits on INCONCLUSIVE, so the refusal assertions above go red on it")

        # auto (spec item 7): the unattended pipeline, driven against a fake active release, fake trees and a scripted runner
        HOOKS = pathlib.Path("mods") / "cpp-cognitive-runtime" / "hooks"

        def world(name: str, trees_same: int = 1, tree_policy: str = POLICY, gates: tuple | None = None, differ: bool = False):
            """gates: the tools/ scripts each tree carries (default: every GATES script). differ: the second tree's mod gets
            one more file, so policy.ts/register.ts still match while the mods (and the release they build) differ."""
            root = tmp / name
            ccr, v = root / "ccr", root / "v"
            (ccr / "active" / "hooks").mkdir(parents=True)
            v.mkdir()
            (ccr / "active" / "hooks" / "policy.ts").write_text(POLICY, encoding="utf-8")
            (ccr / "active" / "hooks" / "register.ts").write_text(REGISTER, encoding="utf-8")
            (ccr / "active" / "RELEASE.json").write_text(json.dumps({"release": "R0"}), encoding="utf-8")
            scripts = [a for _n, argv in g.GATES for a in argv if a.startswith("tools/")] if gates is None else list(gates)
            ts = []
            for i in range(trees_same):
                t = root / f"t{i}"
                (t / HOOKS).mkdir(parents=True)
                (t / HOOKS / "policy.ts").write_text(tree_policy, encoding="utf-8")
                (t / HOOKS / "register.ts").write_text(REGISTER, encoding="utf-8")
                for s in scripts:
                    (t / s).parent.mkdir(parents=True, exist_ok=True)
                    (t / s).write_text("# fixture gate script\n", encoding="utf-8")
                if differ and i == 1:
                    (t / HOOKS / "extra.ts").write_text("export const X = 1\n", encoding="utf-8")
                ts.append(t)
            return ccr, v, ts

        class Runner:
            """Scripted ccr_release / gate runner: `release` copies the tree's policy.ts into the active release unless `bad_release`."""

            def __init__(self, ccr, fail=None, bad_release=False):
                self.ccr, self.fail, self.bad_release, self.calls = ccr, fail, bad_release, []

            def __call__(self, argv, cwd):
                line = " ".join(str(a) for a in argv)
                self.calls.append(line)
                if self.fail and self.fail in line:
                    return 1, "red"
                act = self.ccr / "active"
                if "ccr_release.py release" in line:
                    if not self.bad_release:
                        (act / "hooks" / "policy.ts").write_bytes((cwd / HOOKS / "policy.ts").read_bytes())
                    (act / "RELEASE.json").write_text(json.dumps({"release": "R1"}), encoding="utf-8")
                    return 0, "released"
                if "ccr_release.py rollback" in line:
                    (act / "hooks" / "policy.ts").write_text(POLICY, encoding="utf-8")
                    (act / "RELEASE.json").write_text(json.dumps({"release": "R0"}), encoding="utf-8")
                    return 0, "rolled back"
                return 0, "green"

        def probe_writes(v):
            def fn():
                verdict_file(v, "2.1.310", "2.1.310", ALL)
                probe_calls.append(1)
                return 0, {"spent": 1000}
            return fn

        probe_calls: list = []
        room_ok, ram_ok = (lambda: 5_000_000), (lambda: 8000)

        def boom():
            raise AssertionError("must not be called")

        ccr, av, ts = world("a_cov")
        rc, out = g.auto("2.1.302", ccr=ccr, verdicts=av, trees=ts, run=boom, reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={})
        gate("V-COMPAT-AUTO-COVERED-NOOP", rc == 0 and out["state"] == "COVERED" and not list(av.iterdir()),
             "a covered host: exit 0, no spend, no step run, nothing written")
        ccr, av, ts = world("a_kill")
        rc, out = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=boom, reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={"CCR_COMPAT_AUTO": "0"})
        (ccr / g.AUTO_OFF).write_text("", encoding="utf-8")
        rc2, out2 = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=boom, reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={})
        gate("V-COMPAT-AUTO-KILL-SWITCH", rc == 1 and out["state"] == "DISABLED" and rc2 == 1 and out2["state"] == "DISABLED" and not list(av.iterdir()),
             "the env switch and the OFF file each stop the run before it reads or spends anything")

        no_grant = lambda _v: {"ok": False, "granted": False, "reason": "fixture: refused"}  # noqa: E731
        ccr, av, ts = world("a_room")
        n0 = len(probe_calls)
        rl, ol = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=Runner(ccr), reprobe_fn=probe_writes(av), room_fn=lambda: 1_000_000, ram_fn=ram_ok, env={}, grant_fn=no_grant)
        rr, orr = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=Runner(ccr), reprobe_fn=probe_writes(av), room_fn=room_ok, ram_fn=lambda: 1000, env={}, grant_fn=boom)
        ru, ou = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=Runner(ccr), reprobe_fn=probe_writes(av), room_fn=boom, ram_fn=ram_ok, env={}, grant_fn=boom)
        gate("V-COMPAT-AUTO-NO-ROOM", rl == 1 and ol["state"] == "NO_ROOM" and rr == 1 and orr["state"] == "NO_RAM" and ru == 1 and ou["state"] == "NO_ROOM"
             and len(probe_calls) == n0 and not (av / "verdict-2.1.310.json").exists(),
             "lease under the guard with the grant refused, RAM under 3,000 MB (no grant even asked) and an unreadable ledger each stop with the probe never started")
        gate("V-COMPAT-AUTO-FLOOR-IS-ROOM", g.MIN_LEASE_TOKENS == 3_000_000 and g.PROBE_GRANT_TOKENS >= g.MIN_LEASE_TOKENS + 1_000_000,
             "the room a run needs covers the goal hook's holds (~2.4M for ~8 probe sessions), and a grant exceeds it: "
             "a 1.7M grant let the hook refuse the 2.1.332 probe's own calls")

        # The grant: a room under the guard asks for ONE per-version lease, then re-reads the room and probes.
        ccr, av, ts = world("a_grant")
        rooms, asked = [1_000_000, g.PROBE_GRANT_TOKENS], []
        rg, og = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=Runner(ccr), reprobe_fn=probe_writes(av),
                        room_fn=lambda: rooms.pop(0), ram_fn=ram_ok, env={},
                        grant_fn=lambda v: asked.append(v) or {"ok": True, "granted": True, "lease": "L2"})
        gate("V-COMPAT-AUTO-GRANT", rg == 0 and og["state"] == "RELEASED" and asked == ["2.1.310"]
             and any(s["step"] == "grant" and s["ok"] for s in og["steps"]),
             f"room 1.0M -> one grant for this exact version -> room {g.PROBE_GRANT_TOKENS:,} -> probe -> released (state {og.get('state')})")
        ccr, av, ts = world("a_grant_short")
        rooms = [1_000_000, 1_000_000]
        rs, osh = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=Runner(ccr), reprobe_fn=boom,
                         room_fn=lambda: rooms.pop(0), ram_fn=ram_ok, env={},
                         grant_fn=lambda v: {"ok": True, "granted": False, "reason": "already granted (idempotent)"})
        gate("V-COMPAT-AUTO-GRANT-SHORT", rs == 1 and osh["state"] == "NO_ROOM" and "after the grant" in osh["why"],
             "a grant that does not raise the room (already used, envelope short) stops NO_ROOM with the grant's reason; no probe")

        # A fixture world can never reach the real ledger (2026-11-29: this suite opened L33 on the live `ccr` goal).
        real_grant, touched = g.grant_probe_lease, []
        g.grant_probe_lease = lambda *a, **k: touched.append(a) or {"ok": True, "granted": True}
        try:
            ccr, av, ts = world("a_isolated")
            ri, oi = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=Runner(ccr), reprobe_fn=boom,
                            room_fn=lambda: 1_000_000, ram_fn=ram_ok, env={})
        finally:
            g.grant_probe_lease = real_grant
        gate("V-COMPAT-AUTO-NO-REAL-GRANT", ri == 1 and oi["state"] == "NO_ROOM" and touched == []
             and "outside the real" in json.dumps(oi["steps"]),
             "auto against a fixture ccr with no grant_fn: the real ledger grant is never called, the run stops NO_ROOM")

        class FakeLedger:
            def __init__(self, executable=10_000_000):
                self.recs, self.executable = [], executable

            def _read(self):
                return list(self.recs)

            def _gfold(self, recs):
                return {"leases": [{"id": "L1"}] + [{"id": f"L{i + 2}"} for i, r in enumerate(recs) if r.get("op") == "lease_open"]}

            def lease_open(self, sid, cap, prev_lease=None):
                if cap > self.executable:
                    return {"ok": False, "reason": f"AUTHORITY_REQUIRED: need {cap} > executable {self.executable}"}
                self.recs.append({"op": "lease_open", "succession_id": sid, "cap": cap, "ts": NOW, "prev_lease": prev_lease})
                return {"ok": True, "applied": True, "lease": f"L{len(self.recs) + 1}"}

        class FixedLatest(FakeLedger):
            def _gfold(self, recs):
                return {"leases": [{"id": "L7"}]}

        NOW = 1_800_000_000.0
        fl = FakeLedger()
        a1 = g.grant_probe_lease("9.9.1", ledger=fl, now=NOW)
        a1r = g.grant_probe_lease("9.9.1", ledger=fl, now=NOW)        # its grant was spent: one more, on the new latest lease
        a2 = g.grant_probe_lease("9.9.2", ledger=fl, now=NOW)
        a4 = g.grant_probe_lease("9.9.4", ledger=fl, now=NOW)
        a5 = g.grant_probe_lease("9.9.5", ledger=fl, now=NOW + g.GRANT_WINDOW_S + 1)
        short = g.grant_probe_lease("9.9.6", ledger=FakeLedger(executable=10), now=NOW)
        fx = FixedLatest()
        fx.recs = [{"op": "lease_open", "succession_id": "ccr-compat:9.9.9@L7", "cap": 1, "ts": NOW}]
        idem = g.grant_probe_lease("9.9.9", ledger=fx, now=NOW)
        gate("V-COMPAT-GRANT-LEDGER", a1["granted"] and a1r["granted"] and a2["granted"]
             and not a4["granted"] and "max 3" in a4["reason"] and a5["granted"] and not short["granted"]
             and "AUTHORITY_REQUIRED" in short["reason"] and idem["ok"] and not idem["granted"] and len(fx.recs) == 1
             and [r["succession_id"] for r in fl.recs] == ["ccr-compat:9.9.1@L1", "ccr-compat:9.9.1@L2", "ccr-compat:9.9.2@L3", "ccr-compat:9.9.5@L4"]
             and all(r["cap"] == g.PROBE_GRANT_TOKENS and r["prev_lease"] for r in fl.recs),
             "keyed version@latest-lease: a repeat on the same lease is idempotent, a spent grant may be followed by one more, "
             "the 4th in 7 days is refused, the window reopens, a short envelope is refused, CAS on the latest lease")

        # needs_probe: absent -> probe; FAIL -> never automatically; INCONCLUSIVE-only -> only after the cool-down.
        npd = tmp / "np"
        npd.mkdir()
        n_absent = g.needs_probe(npd, "9.1.1")
        verdict_file(npd, "9.1.2", "9.1.2", {**ALL, "S3": "FAIL"})
        verdict_file(npd, "9.1.3", "9.1.3", {**ALL, "S1b": "INCONCLUSIVE", "S2": "INCONCLUSIVE", "S3": "INCONCLUSIVE"})
        verdict_file(npd, "9.1.4", "9.1.4", ALL)
        t3 = (npd / "verdict-9.1.3.json").stat().st_mtime
        gate("V-COMPAT-NEEDS-PROBE", n_absent and g.needs_probe(npd, "9.1.2", now=t3 + 10 * 86400) is None
             and g.needs_probe(npd, "9.1.3", now=t3 + 60) is None
             and "measured nothing" in (g.needs_probe(npd, "9.1.3", now=t3 + g.REPROBE_INCONCLUSIVE_AFTER_S + 1) or "")
             and g.needs_probe(npd, "9.1.4", now=t3 + 10 * 86400) is None,
             "a FAIL is never re-bought; an INCONCLUSIVE-only verdict is re-bought only after the cool-down; PASS needs nothing")

        # Gate scripts: a non-core script absent in the tree is UNMEASURED (named), a core one absent is a refusal.
        core_only = tuple(a for n, argv in g.GATES if n in g.CORE_GATES for a in argv if a.startswith("tools/"))
        ccr, av, ts = world("a_skip", gates=core_only)
        verdict_file(av, "2.1.310", "2.1.310", ALL)
        rk, ok_ = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=Runner(ccr), reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={})
        ccr, av, ts = world("a_nocore", gates=())
        verdict_file(av, "2.1.310", "2.1.310", ALL)
        rnc, onc = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=Runner(ccr), reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={})
        gate("V-COMPAT-AUTO-GATE-ABSENT", rk == 0 and ok_["state"] == "RELEASED"
             and sum(1 for s in ok_["steps"] if s.get("state") == "UNMEASURED") == len(g.GATES) - len(g.CORE_GATES)
             and rnc == 1 and onc["state"] == "GATE_FAILED" and "absent" in onc["why"]
             and (ts[0] / HOOKS / "policy.ts").read_text(encoding="utf-8") == POLICY,
             "missing non-core gate scripts are named UNMEASURED and the release proceeds; a missing core gate refuses and restores policy.ts")

        ccr, av, ts = world("a_fail")
        verdict_file(av, "2.1.310", "2.1.310", {**ALL, "S3": "FAIL"})
        rf, of = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=boom, reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={})
        gate("V-COMPAT-AUTO-NO-RESPEND", rf == 1 and of["state"] == "NOT_COVERABLE", "a verdict that FAILED is not re-bought every run: no probe, no room check")

        ccr, av, ts2 = world("a_two", trees_same=2, differ=True)
        verdict_file(av, "2.1.310", "2.1.310", ALL)
        r2, o2 = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts2, run=Runner(ccr), reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={})
        ccr, av, ts0 = world("a_none", tree_policy=POLICY + "// extra line, the 2026-10-17 shape\n")
        verdict_file(av, "2.1.310", "2.1.310", ALL)
        r0, o0 = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts0, run=boom, reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={})
        gate("V-COMPAT-AUTO-TREE-DISCOVERY", r2 == 1 and o2["state"] == "TREE" and len(o2["matches"]) == 2 and r0 == 1 and o0["state"] == "TREE"
             and o0["matches"] == [] and all(p.read_text(encoding="utf-8") == POLICY for p in [t / HOOKS / "policy.ts" for t in ts2]),
             "two matching trees whose mods DIFFER and zero matching trees are both refused, named, and no policy.ts was touched")
        ccr, av, ts3 = world("a_twin", trees_same=2)
        verdict_file(av, "2.1.310", "2.1.310", ALL)
        r3, o3 = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts3, run=Runner(ccr), reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={})
        gate("V-COMPAT-AUTO-TREE-TWINS", r3 == 0 and o3["state"] == "RELEASED" and o3["tree"] == str(sorted(ts3, key=str)[0])
             and g.mod_digest(ts3[0]) == g.mod_digest(ts3[1]) is not None,
             "two worktrees with byte-identical mods (COMPAT masked) build the same release: the first by path is used, not refused")
        gate("V-COMPAT-MOD-DIGEST", g.mod_digest(ts2[0]) != g.mod_digest(ts2[1]) and g.mod_digest(tmp / "no-such-tree") is None,
             "one extra mod file changes the digest; an absent mod is None, never 'identical'")

        ccr, av, ts = world("a_ok")
        rn = Runner(ccr)
        n0 = len(probe_calls)
        rc, out = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=rn, reprobe_fn=probe_writes(av), room_fn=room_ok, ram_fn=ram_ok, env={})
        pol_active = g.parse_compat((ccr / "active" / "hooks" / "policy.ts").read_text(encoding="utf-8"))
        journal = (av / "auto-2.1.310.jsonl").read_text(encoding="utf-8").splitlines() if (av / "auto-2.1.310.jsonl").exists() else []
        order = [c for c in rn.calls]
        gate("V-COMPAT-AUTO-RELEASED", rc == 0 and out["state"] == "RELEASED" and out["release"] == "R1" and "2.1.310" in (pol_active or [])
             and len(probe_calls) == n0 + 1 and len(order) == 5 and "ccr_release.py release --impact policy" in order[-1]
             and out["uncommitted"] == [str(ts[0] / HOOKS / "policy.ts")] and len(journal) >= 7 and not (av / "auto.lock").exists(),
             f"control: probe once, four gates then the release, active now covers it, journal {len(journal)} lines, lock released")
        gate("V-COMPAT-AUTO-IDEMPOTENT", g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=boom, reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={})[1]["state"] == "COVERED",
             "a second run after the release finds it covered and does nothing")

        ccr, av, ts = world("a_gate")
        verdict_file(av, "2.1.310", "2.1.310", ALL)
        rn = Runner(ccr, fail="test_ccr_main_shadow")
        rc, out = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=rn, reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={})
        gate("V-COMPAT-AUTO-GATE-RED", rc == 1 and out["state"] == "GATE_FAILED" and not any("ccr_release.py release" in c for c in rn.calls)
             and (ts[0] / HOOKS / "policy.ts").read_text(encoding="utf-8") == POLICY and g.parse_compat((ccr / "active" / "hooks" / "policy.ts").read_text(encoding="utf-8")) == ["2.1.296", "2.1.302"],
             "a red gate: no release was run, policy.ts restored byte for byte, active release untouched")

        ccr, av, ts = world("a_roll")
        verdict_file(av, "2.1.310", "2.1.310", ALL)
        rn = Runner(ccr, bad_release=True)
        rc, out = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=rn, reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={})
        active_after = json.loads((ccr / "active" / "RELEASE.json").read_text(encoding="utf-8"))["release"]
        gate("V-COMPAT-AUTO-ROLLBACK", rc == 2 and out["state"] == "ROLLED_BACK" and any("ccr_release.py rollback" in c for c in rn.calls)
             and active_after == "R0" and (ts[0] / HOOKS / "policy.ts").read_text(encoding="utf-8") == POLICY,
             "a release that does not cover the host after it ran: exit 2, previous release restored, policy.ts restored")
        ccr, av, ts = world("a_mut")
        verdict_file(av, "2.1.310", "2.1.310", ALL)
        mu = mutant('if sc["verdict"] != "SAME_EXCEPT_COMPAT" or ck["verdict"] != "COVERED":', "if False:")
        rm, om = mu["auto"]("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=Runner(ccr, bad_release=True), reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={})
        gate("V-COMPAT-AUTO-ROLLBACK-MUTANT", rm == 0 and om["state"] == "RELEASED",
             "an auto that skips the post-release check calls an uncovering release RELEASED, so the rollback gate above goes red on it")

        ccr, av, ts = world("a_lock")
        (av / "auto.lock").write_text("", encoding="utf-8")
        rk, ok_ = g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=boom, reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={})
        gate("V-COMPAT-AUTO-LOCKED", rk == 1 and ok_["state"] == "LOCKED" and (av / "auto.lock").exists(), "a fresh lock refuses a second run and is not stolen")

        import os
        ccr, av, ts = world("a_bill")
        seen: dict = {}
        real_reprobe = g.reprobe

        def fake_reprobe(confirm, version, release):
            seen.update(goal=os.environ.get("CPP_GOAL"), confirm=confirm)
            verdict_file(av, "2.1.310", "2.1.310", ALL)
            return 0, {"spent": 1}

        before = os.environ.get("CPP_GOAL")
        os.environ["CPP_GOAL"] = "some-other-goal"          # forced, not inherited: a stale value from the caller must lose
        g.reprobe = fake_reprobe
        try:
            g.auto("2.1.310", ccr=ccr, verdicts=av, trees=ts, run=Runner(ccr), room_fn=room_ok, ram_fn=ram_ok, env={})
        finally:
            g.reprobe = real_reprobe
            if before is None:
                os.environ.pop("CPP_GOAL", None)
            else:
                os.environ["CPP_GOAL"] = before
        gate("V-COMPAT-AUTO-BILLS-GOAL-CCR", seen == {"goal": "ccr", "confirm": True},
             f"the probe runs with CPP_GOAL=ccr and --confirm semantics, whatever the caller had set: {seen}")

        # ---- AutoCompat certificates: a release that reads certificates is certified by writing one, never by a release.
        CPOL = POLICY + f"// {g.CERT_SCHEMA}\n"
        import random

        def cworld(name: str, **kw):
            ccr, av, ts = world(name, tree_policy=CPOL, **kw)
            (ccr / "active" / "hooks" / "policy.ts").write_text(CPOL, encoding="utf-8")
            return ccr, av, ts

        def fresh() -> str:      # a holdout host the implementation cannot know in advance
            return f"9.{random.randint(100, 899)}.{random.randint(1000, 8999)}"

        def probe_for(av, host, cases):
            calls = []

            def fn():
                verdict_file(av, host, host, cases)
                calls.append(host)
                return 0, {"spent": 900_000}
            return fn, calls

        st_all = g.surface_states(ALL)
        st_s3 = g.surface_states({**ALL, "S3": "FAIL"})
        st_s2 = g.surface_states({**ALL, "S2": "INCONCLUSIVE"})
        st_s5 = g.surface_states({**ALL, "S5": "FAIL"})
        st_s5i = g.surface_states({**ALL, "S5": "INCONCLUSIVE"})
        gate("V-COMPAT-CERT-SURFACES", set(st_all.values()) == {"certified"}
             and st_s3 == {"subagent": "certified", "main": "certified", "unit": "certified", "project": "quarantined"}
             and st_s2 == {"subagent": "shadow", "main": "shadow", "unit": "shadow", "project": "certified"}
             and st_s5["unit"] == "quarantined" and st_s5["subagent"] == "certified" and st_s5i["unit"] == "certified",
             "each probe case gates only the surfaces that depend on it: FAIL quarantines, INCONCLUSIVE shadows, S5 INCONCLUSIVE is a named limit")

        # Host-update one-shot holdout: unseen host -> pending marker -> probe -> certificate -> next run CERTIFIED, no release.
        h = fresh()
        ccr, av, ts = cworld("c_oneshot")
        (ccr / "state" / "compat").mkdir(parents=True)
        (ccr / "state" / "compat" / f"pending-{h}.json").write_text(json.dumps({"host": h, "first_seen": 1_795_000_000_000}), encoding="utf-8")
        rn = Runner(ccr)
        pf, pcalls = probe_for(av, h, ALL)
        rc1, o1 = g.auto(h, ccr=ccr, verdicts=av, trees=ts, run=rn, reprobe_fn=pf, room_fn=room_ok, ram_fn=ram_ok, env={})
        doc = g.read_cert(ccr, h)
        rc2, o2c = g.auto(h, ccr=ccr, verdicts=av, trees=ts, run=boom, reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={})
        hl = g.health(h, ccr=ccr, verdicts=av, now=1_795_000_600)
        gate("V-COMPAT-ONESHOT", rc1 == 0 and o1["state"] == "CERTIFIED" and pcalls == [h]
             and g.cert_valid(doc, h, "R0") and not any("ccr_release.py release" in c or "ccr_release.py rollback" in c for c in rn.calls)
             and (ts[0] / HOOKS / "policy.ts").read_text(encoding="utf-8") == CPOL
             and g.parse_compat((ccr / "active" / "hooks" / "policy.ts").read_text(encoding="utf-8")) == ["2.1.296", "2.1.302"]
             and not (ccr / "state" / "compat" / f"pending-{h}.json").exists()
             and (ccr / "state" / "compat" / f"resolved-{h}.json").exists()
             and rc2 == 0 and o2c["state"] == "CERTIFIED"
             and hl["state"] == "HEALTHY_CERTIFIED" and hl["metrics"]["time_to_compatibility_s"] is not None,
             f"unseen host {h}: one probe, gates, a certificate bound to R0, COMPAT and policy.ts untouched, no release, "
             f"pending resolved, the next run is CERTIFIED with nothing called, health HEALTHY_CERTIFIED "
             f"[observed: run1={o1.get('state')}/{o1.get('why')} probes={pcalls} run2={o2c.get('state')} health={hl.get('state')} "
             f"ttc={hl.get('metrics', {}).get('time_to_compatibility_s')} calls={rn.calls}]")

        # Partial-incompatibility holdout: S3 FAILS -> only project is quarantined; the run still certifies the rest.
        h = fresh()
        ccr, av, ts = cworld("c_partial")
        pf, _c = probe_for(av, h, {**ALL, "S3": "FAIL"})
        rp, op = g.auto(h, ccr=ccr, verdicts=av, trees=ts, run=Runner(ccr), reprobe_fn=pf, room_fn=room_ok, ram_fn=ram_ok, env={})
        hp = g.health(h, ccr=ccr, verdicts=av)
        gate("V-COMPAT-PARTIAL", rp == 0 and op["state"] == "PARTIAL" and op["surfaces"]["project"] == "quarantined"
             and op["surfaces"]["subagent"] == "certified" and hp["state"] == "PARTIALLY_DEGRADED"
             and hp["why"] == {"project": "quarantined"} and hp["metrics"]["degradation_radius"] == 0.25,
             "one failing case quarantines only its surface; health names it; radius 1/4, not a global downgrade")

        # Evidence reuse: a new CCR release invalidates the certificate (release-bound) and is re-certified from the SAME
        # verdict with zero-model gates: no second probe.
        (ccr / "active" / "RELEASE.json").write_text(json.dumps({"release": "R9"}), encoding="utf-8")
        stale = g.cert_valid(g.read_cert(ccr, h), h, "R9")
        rr2, or2 = g.auto(h, ccr=ccr, verdicts=av, trees=ts, run=Runner(ccr), reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={})
        gate("V-COMPAT-RELEASE-BOUND-REUSE", not stale and rr2 == 0 and or2["release"] == "R9"
             and g.read_cert(ccr, h)["release"] == "R9" and g.read_cert(ccr, h)["surfaces"]["project"] == "quarantined",
             "a certificate for R0 is invalid under R9; the re-certification reuses the verdict (no probe) and binds to R9")

        # Demotion: invalidates in place, keeps a copy, retires the verdict, so the next run must buy NEW evidence.
        dm = g.demote(ccr, h, "projection corruption seen in production", verdict_dir=av)
        retired = not (av / f"verdict-{h}.json").exists() and pathlib.Path(dm["verdict_retired"] or "missing").exists()
        hd = g.health(h, ccr=ccr, verdicts=av)
        pf2, pc2 = probe_for(av, h, ALL)
        rd, od = g.auto(h, ccr=ccr, verdicts=av, trees=ts, run=Runner(ccr), reprobe_fn=pf2, room_fn=room_ok, ram_fn=ram_ok, env={})
        gate("V-COMPAT-DEMOTE", dm["ok"] and retired
             and list((ccr / "state" / "compat" / "demoted").glob(f"{h}.*.json")) and hd["state"] in ("CERTIFYING", "STALLED")
             and pc2 == [h] and rd == 0 and od["state"] == "CERTIFIED",
             "a demoted host stops enforcing at once, its evidence is kept, and re-certification needs a fresh probe")

        # False-compatibility holdout: a certificate copied from another host is not valid for this one.
        h2 = fresh()
        ccr2, av2, ts2b = cworld("c_false")
        (ccr2 / "state" / "compat").mkdir(parents=True)
        forged = {**g.read_cert(ccr, h), "host": h}
        (ccr2 / "state" / "compat" / f"{h2}.json").write_text(json.dumps(forged), encoding="utf-8")
        gate("V-COMPAT-FALSE-COMPAT", not g.cert_valid(g.read_cert(ccr2, h2), h2, "R0")
             and g.health(h2, ccr=ccr2, verdicts=av2)["state"] in ("CERTIFYING", "STALLED"),
             "a certificate whose host is another build certifies nothing, whatever file name it sits under")

        # A release that cannot read certificates keeps the old path (widen + release), so nothing regresses before T2 ships.
        ccr3, av3, ts3c = world("c_old")
        verdict_file(av3, "2.1.310", "2.1.310", ALL)
        r_old, o_old = g.auto("2.1.310", ccr=ccr3, verdicts=av3, trees=ts3c, run=Runner(ccr3), reprobe_fn=boom, room_fn=boom, ram_fn=boom, env={})
        gate("V-COMPAT-OLD-RELEASE-PATH", r_old == 0 and o_old["state"] == "RELEASED" and g.read_cert(ccr3, "2.1.310") is None,
             "an active release without the certificate reader is still released through COMPAT, and no certificate is written")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"COMPAT_PASS={passes}/{passes + fails}  threshold={passes + fails}/{passes + fails}")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
