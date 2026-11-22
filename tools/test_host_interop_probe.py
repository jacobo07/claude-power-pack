#!/usr/bin/env python3
"""Done-gates (V-HIP-*) for tools/host_interop_probe.py, the Codex static contract probe.

Run from the Power Pack repo root:

    python tools/test_host_interop_probe.py [--only V-HIP-GUARD,V-HIP-TRACER]

Exit 0 = every selected gate passed. Exit 1 = a gate FAILED or was UNMEASURED
(an unmeasured gate is not a pass).

Every guard is driven from BOTH poles: a mutant that removes the protection must
turn its gate RED. A gate that cannot go RED proves nothing.

No gate here starts a model-reaching Codex command. Gates that touch the real
binary run only allowlisted introspection (see refuse_model_reaching).
"""

from __future__ import annotations

import builtins
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(REPO, "tools")
for _p in (TOOLS, REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import host_interop_probe as hip  # noqa: E402

PROBE = os.path.join(TOOLS, "host_interop_probe.py")
PYTHON = sys.executable

PASSES: list[str] = []
FAILS: list[str] = []
UNMEASURED: list[str] = []


def _ok(gate: str, evidence: str) -> None:
    PASSES.append(gate)
    print(f"  OK   {gate}: {evidence}")


def _fail(gate: str, diagnostic: str) -> None:
    FAILS.append(gate)
    print(f"  FAIL {gate}: {diagnostic}")


def _unmeasured(gate: str, why: str) -> None:
    UNMEASURED.append(gate)
    print(f"  ---- {gate}: UNMEASURED ({why})")


def _scratch(prefix: str = "cpp-hip-test-") -> str:
    return tempfile.mkdtemp(prefix=prefix)


def _write(path: str, text: str = "x") -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def _fake_home(root: str) -> str:
    home = os.path.join(root, "fakehome")
    _write(os.path.join(home, "config.toml"), 'model = "m"\n')
    _write(os.path.join(home, "skills", "s1", "SKILL.md"), "---\nname: s1\n---\n")
    _write(os.path.join(home, "auth.json"), "FAKE-NOT-A-REAL-CREDENTIAL")
    _write(os.path.join(home, "sessions", "2026", "01", "01", "rollout-a.jsonl"), "{}\n")
    return home


# --------------------------------------------------------------------------- open recorder


class OpenRecorder:
    """Patches builtins.open, io.open and os.open and records every path opened."""

    def __init__(self) -> None:
        self.opened: list[str] = []
        self._saved: dict[str, object] = {}

    def _wrap(self, real):
        def wrapper(file, *a, **k):
            try:
                self.opened.append(os.path.abspath(os.fspath(file)))
            except TypeError:
                pass  # an int fd, not a path
            return real(file, *a, **k)

        return wrapper

    def __enter__(self):
        self._saved = {"b": builtins.open, "i": io.open, "o": os.open}
        builtins.open = self._wrap(self._saved["b"])
        io.open = self._wrap(self._saved["i"])
        os.open = self._wrap(self._saved["o"])
        return self

    def __exit__(self, *exc):
        builtins.open = self._saved["b"]
        io.open = self._saved["i"]
        os.open = self._saved["o"]

    def saw(self, basename: str) -> bool:
        return any(os.path.basename(p).lower() == basename.lower() for p in self.opened)


def _mutant_snapshot_hashes_everything(home: str) -> None:
    """A deliberately broken snapshot: hashes every file, including auth.json."""
    import hashlib

    for dirpath, _dirs, files in os.walk(home):
        for name in files:
            with open(os.path.join(dirpath, name), "rb") as fh:
                hashlib.sha256(fh.read()).hexdigest()


# --------------------------------------------------------------------------- gates


def gate_guard() -> None:
    root = _scratch()
    try:
        home = _fake_home(root)
        s1 = hip.snapshot_codex_home(home)
        s2 = hip.snapshot_codex_home(home)
        d0 = hip.diff_snapshots(s1, s2)
        if d0["added"] or d0["removed"] or d0["changed"]:
            _fail("V-HIP-GUARD", f"two snapshots of an untouched home differ: {d0}")
            return
        planted = os.path.join(home, "skills", "s1", "planted.md")
        _write(planted, "planted")
        s3 = hip.snapshot_codex_home(home)
        d1 = hip.diff_snapshots(s2, s3)
        names = [e["path"] for e in d1["added"]]
        if not any("planted.md" in n for n in names):
            _fail("V-HIP-GUARD", f"planted file not named by the diff: {d1}")
            return
        if not hip.config_class_changes(d1):
            _fail("V-HIP-GUARD", "a planted skill file is not classed config-class")
            return
        _write(os.path.join(home, "config.toml"), 'model = "other"\n')
        s4 = hip.snapshot_codex_home(home)
        d2 = hip.diff_snapshots(s3, s4)
        if not any(e["path"] == "config.toml" for e in d2["changed"]):
            _fail("V-HIP-GUARD", f"config.toml edit not seen as changed: {d2}")
            return
        # A rewrite with identical bytes but a new mtime must NOT register for config-class.
        _write(os.path.join(home, "config.toml"), 'model = "other"\n')
        d3 = hip.diff_snapshots(s4, hip.snapshot_codex_home(home))
        if hip.config_class_changes(d3):
            _fail("V-HIP-GUARD", "a same-bytes rewrite was reported as a config change")
            return

        # auth.json: never opened, stat-only entry.
        with OpenRecorder() as rec:
            snap = hip.snapshot_codex_home(home)
        if rec.saw("auth.json"):
            _fail("V-HIP-GUARD", "snapshot_codex_home opened auth.json")
            return
        if not rec.opened:
            _fail("V-HIP-GUARD", "recorder saw no open at all (config-class hashing did not run)")
            return
        auth = snap.get("auth.json")
        if not auth or "size" not in auth or "mtime_ns" not in auth or "sha256" in auth:
            _fail("V-HIP-GUARD", f"auth.json entry is not stat-only: {auth}")
            return
        # Instrument control: the recorder CAN see an open of auth.json.
        with OpenRecorder() as rec2:
            _mutant_snapshot_hashes_everything(home)
        if not rec2.saw("auth.json"):
            _fail("V-HIP-GUARD", "recorder is blind: the hash-everything mutant did not trip it")
            return
        # Credential-ish names other than auth*.
        _write(os.path.join(home, "my_token_cache.json"), "FAKE")
        _write(os.path.join(home, "credentials.json"), "FAKE")
        with OpenRecorder() as rec3:
            snap3 = hip.snapshot_codex_home(home)
        if rec3.saw("my_token_cache.json") or rec3.saw("credentials.json"):
            _fail("V-HIP-GUARD", "a credential/token-named file was opened")
            return
        if "sha256" in snap3.get("credentials.json", {}):
            _fail("V-HIP-GUARD", "credentials.json carries a hash")
            return
        _ok("V-HIP-GUARD", "planted/edited files named, same-bytes rewrite quiet, auth*/credential/token never opened, mutant trips the recorder")
    finally:
        shutil.rmtree(root, ignore_errors=True)


REFUSED = [
    (["exec", "say hi"], "exec with a prompt"),
    (["e", "say hi"], "exec alias"),
    (["exec"], "bare exec"),
    (["resume"], "resume"),
    (["resume", "--last"], "resume --last"),
    (["review"], "review"),
    (["login"], "login"),
    (["logout"], "logout"),
    (["apply"], "apply"),
    (["a"], "apply alias"),
    (["cloud"], "cloud"),
    (["agents"], "agents"),
    (["mcp-server"], "mcp-server"),
    (["sandbox", "x"], "sandbox"),
    ([], "empty argv"),
    (["codex"], "bare word"),
    (["say hello to the model"], "bare prompt"),
    (["exec", "write a poem about files", "--help"], "help carrying a prompt with a space"),
    (["--help", "tail"], "help not last"),
    (["fork"], "fork"),
    (["-c", "model=x"], "only an override"),
    (["-c", "novalue", "mcp", "list"], "override without ="),
    (["a", "b", "c", "d", "--help"], "help path deeper than 3"),
    (["doctor", "--bogus"], "doctor with an unknown flag"),
    (["doctor", "--summary", "--summary"], "doctor with a repeated flag"),
    (["plugin", "add", "x"], "plugin add"),
    (["update"], "update"),
]


def gate_allowlist() -> None:
    root = _scratch()
    try:
        probe_root = os.path.join(root, "probe")
        sandbox = os.path.join(probe_root, "home1")
        os.makedirs(sandbox)
        real = os.path.join(root, "realhome")  # outside the probe root
        out_ok = os.path.join(probe_root, "schema-out")
        out_bad = os.path.join(root, "elsewhere")

        for argv, what in REFUSED:
            try:
                hip.refuse_model_reaching(argv, sandbox, probe_root)
            except hip.ModelReachingRefused:
                continue
            _fail("V-HIP-ALLOWLIST", f"not refused ({what}): {argv}")
            return

        refused_real = [
            (["mcp", "add", "x", "--", "hip-nonexistent"], "mcp add on the real home"),
            (["mcp", "remove", "x"], "mcp remove on the real home"),
            (["doctor"], "doctor on the real home"),
            (["app-server", "generate-json-schema", "--out", out_ok], "schema gen on the real home"),
        ]
        for argv, what in refused_real:
            try:
                hip.refuse_model_reaching(argv, real, probe_root)
            except hip.ModelReachingRefused:
                continue
            _fail("V-HIP-ALLOWLIST", f"not refused ({what}): {argv}")
            return
        for argv, what in [
            (["mcp", "add", "x", "--", "/bin/sh"], "mcp add of a real executable"),
            (["app-server", "generate-json-schema", "--out", out_bad], "schema out dir outside the probe root"),
        ]:
            try:
                hip.refuse_model_reaching(argv, sandbox, probe_root)
            except hip.ModelReachingRefused:
                continue
            _fail("V-HIP-ALLOWLIST", f"not refused ({what}): {argv}")
            return

        allowed = [
            ["--version"],
            ["-V"],
            ["--help"],
            ["-h"],
            ["mcp", "--help"],
            ["mcp", "add", "--help"],
            ["app-server", "generate-json-schema", "-h"],
            ["exec", "--help"],
            ["features", "list"],
            ["mcp", "list"],
            ["mcp", "get", "hipprobe"],
            ["-c", "features.hooks=false", "features", "list"],
            ["-c", "a=1", "-c", "b=2", "mcp", "list"],
            ["-c", 'mcp_servers.hipovr.command="hip-x"', "mcp", "list"],
        ]
        for argv in allowed:
            try:
                hip.refuse_model_reaching(argv, real, probe_root)
            except hip.ModelReachingRefused as exc:
                _fail("V-HIP-ALLOWLIST", f"allowed form refused (instrument too tight): {argv}: {exc}")
                return
        for argv in [
            ["doctor"],
            ["doctor", "--summary", "--no-color"],
            ["mcp", "add", "hipx", "--", "hip-nonexistent", "--flag"],
            ["mcp", "add", "hipx", "--", "hip-nonexistent"],
            ["mcp", "remove", "hipx"],
            ["app-server", "generate-json-schema", "--out", out_ok],
            ["-c", "k=v", "mcp", "add", "hipx", "--", "hip-nonexistent"],
        ]:
            try:
                hip.refuse_model_reaching(argv, sandbox, probe_root)
            except hip.ModelReachingRefused as exc:
                _fail("V-HIP-ALLOWLIST", f"sandbox form refused: {argv}: {exc}")
                return

        # run_codex refuses BEFORE a process exists.
        spawned: list[object] = []
        real_popen = subprocess.Popen

        def counting_popen(*a, **k):
            spawned.append(a)
            raise AssertionError("a process was spawned for a refused argv")

        subprocess.Popen = counting_popen  # type: ignore[assignment]
        try:
            try:
                hip.run_codex(["exec", "say hi"], sandbox, probe_root=probe_root)
            except hip.ModelReachingRefused:
                pass
            else:
                _fail("V-HIP-ALLOWLIST", "run_codex did not refuse exec")
                return
        finally:
            subprocess.Popen = real_popen  # type: ignore[assignment]
        if spawned:
            _fail("V-HIP-ALLOWLIST", "Popen was reached for a refused argv")
            return
        _ok("V-HIP-ALLOWLIST", f"{len(REFUSED)} refused forms + home/path scoping refused, {len(allowed)} allowed forms pass, no process for a refusal")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _arm(out: str = "", exit_code: int = 0, **extra) -> dict:
    d = {"output": out, "exit_code": exit_code, "timed_out": False}
    d.update(extra)
    return d


def gate_discriminate() -> None:
    m = lambda arm: "NEEDLE" in arm["output"]  # noqa: E731
    yes, no = _arm("has NEEDLE"), _arm("nothing")
    ctrl_ok = _arm("control NEEDLE")
    cases = [
        (("positive matches, negative does not", yes, no, None), "PROVEN"),
        (("both match", yes, yes, None), "INCONCLUSIVE"),
        (("neither, control matched", no, no, ctrl_ok), "REFUTED"),
        (("neither, no control", no, no, None), "INCONCLUSIVE"),
        (("control does not match", yes, no, no), "BLOCKED"),
        (("positive errored", _arm("has NEEDLE", error="spawn failed"), no, None), "BLOCKED"),
        (("negative timed out", yes, _arm("", timed_out=True), None), "BLOCKED"),
        (("control timed out", yes, no, _arm("", timed_out=True)), "BLOCKED"),
        (("inverted arms", no, yes, None), "INCONCLUSIVE"),
        (("one of two negatives matches", yes, [no, yes], None), "INCONCLUSIVE"),
        (("two clean negatives", yes, [no, no], None), "PROVEN"),
        (("agreeing arms with a good control", yes, yes, ctrl_ok), "INCONCLUSIVE"),
    ]
    for (label, p, n, c), want in cases:
        verdict, reason = hip.discriminate(p, n, m, c)
        if verdict != want or not reason:
            _fail("V-HIP-DISCRIMINATE", f"{label}: got {verdict!r} ({reason!r}), want {want}")
            return
    # Agreeing arms must never be PROVEN, whatever the content.
    for out in ("NEEDLE", "", "NEEDLE NEEDLE"):
        v, _r = hip.discriminate(_arm(out), _arm(out), m, None)
        if v == "PROVEN":
            _fail("V-HIP-DISCRIMINATE", f"agreeing arms {out!r} produced PROVEN")
            return
    _ok("V-HIP-DISCRIMINATE", f"{len(cases)} poles correct, agreeing arms never PROVEN")


def gate_redact() -> None:
    fake_key = "sk-ant-" + ("A" * 50)  # built at runtime, never one literal (HR-SECRET-005)
    fake_mail = "probe.user" + "@" + "example.invalid"
    text = f"token {fake_key} and mail {fake_mail} then " + ("pad " * 400)
    out = hip.redact_excerpt(text)
    if fake_key in out or ("A" * 20) in out:
        _fail("V-HIP-REDACT", "the fake key survived redact_excerpt")
        return
    if fake_mail in out or "example.invalid" in out:
        _fail("V-HIP-REDACT", "the fake e-mail survived redact_excerpt")
        return
    if len(out) > 400:
        _fail("V-HIP-REDACT", f"excerpt is {len(out)} chars, limit 400")
        return
    # Path tokenisation.
    tmp = tempfile.gettempdir()
    home = os.path.expanduser("~")
    toks = hip.tokenise_paths(f"a {tmp}\\x and {tmp.replace(chr(92), '/')}/y and {home}\\z and {tmp.replace(chr(92), chr(92) * 2)}\\\\w")
    if tmp.lower() in toks.lower() or home.lower() in toks.lower():
        _fail("V-HIP-REDACT", f"path prefix survived tokenisation: {toks}")
        return
    if "%TEMP%" not in toks or "~" not in toks:
        _fail("V-HIP-REDACT", f"path tokens missing: {toks}")
        return
    # Mutant: an identity redactor must be detected by the same check.
    real_fn = hip.redact_for_log
    hip.redact_for_log = lambda t, **k: t  # type: ignore[assignment]
    try:
        leaked = hip.redact_excerpt(f"x {fake_key} y")
    finally:
        hip.redact_for_log = real_fn  # type: ignore[assignment]
    if fake_key not in leaked:
        _fail("V-HIP-REDACT", "identity-redactor mutant was not detected: the check cannot go RED")
        return
    _ok("V-HIP-REDACT", "key + e-mail removed, <=400 chars, paths tokenised, identity mutant detected")


def _run_cli(args: list[str], timeout: int = 300) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [PYTHON, "-I", PROBE, *args], capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=timeout, env=env, cwd=REPO,
    )


def _codex_present() -> bool:
    path, _src = hip.resolve_codex()
    return bool(path) and os.path.isfile(path)


def gate_tracer() -> None:
    if not _codex_present():
        _unmeasured("V-HIP-TRACER", "codex binary not found on this host")
        return
    root = _scratch()
    try:
        out = os.path.join(root, "tracer.json")
        cp = _run_cli(["--host", "codex", "--only-row", "HIP-MCP-CONFIG,HIP-CODEX-HOME",
                       "--out", out, "--sandbox-root", os.path.join(root, "sb")])
        if cp.returncode != 0 or not os.path.isfile(out):
            _fail("V-HIP-TRACER", f"CLI exit {cp.returncode}: {cp.stdout[-300:]} {cp.stderr[-300:]}")
            return
        with open(out, encoding="utf-8") as fh:
            rep = json.load(fh)
        if rep.get("schema") != "host-interop-probe/1":
            _fail("V-HIP-TRACER", f"schema is {rep.get('schema')!r}")
            return
        rows = {r["id"]: r for r in rep["rows"]}
        row = rows.get("HIP-MCP-CONFIG")
        if not row or row["verdict"] != "PROVEN":
            _fail("V-HIP-TRACER", f"HIP-MCP-CONFIG is {row and row['verdict']}: {row and row.get('reason')}")
            return
        if len(row["arms"]) != 3 or any(a["home_kind"] != "sandbox" for a in row["arms"]):
            _fail("V-HIP-TRACER", "HIP-MCP-CONFIG must hold exactly 3 sandbox arms")
            return
        home_row = rows.get("HIP-CODEX-HOME")
        if not home_row or home_row["verdict"] != "PROVEN":
            _fail("V-HIP-TRACER", f"HIP-CODEX-HOME is {home_row and home_row['verdict']}")
            return
        if rep["real_home_diff"]["config_class"]:
            _fail("V-HIP-TRACER", f"config-class diff of the real home: {rep['real_home_diff']['config_class']}")
            return
        for r in rows.values():
            for a in r["arms"]:
                if len(a["excerpt"]) > 400:
                    _fail("V-HIP-TRACER", f"excerpt over 400 chars in {r['id']}")
                    return
        # Wrong host must exit 2 naming the accepted set.
        bad = _run_cli(["--host", "gemini"])
        if bad.returncode != 2 or "codex" not in (bad.stdout + bad.stderr):
            _fail("V-HIP-TRACER", f"--host gemini exit {bad.returncode}")
            return
        _ok("V-HIP-TRACER", "HIP-MCP-CONFIG PROVEN (3 sandbox arms), HIP-CODEX-HOME PROVEN, real-home config diff empty, bad host exits 2")
    finally:
        shutil.rmtree(root, ignore_errors=True)


CLI_ROWS = [
    "HIP-VERSION", "HIP-HELP-TREE", "HIP-FEATURES", "HIP-FEATURES-OVERRIDE", "HIP-CONFIG-OVERRIDE",
    "HIP-MCP-REAL-HOME", "HIP-MCP-ADD-SHAPE", "HIP-PLUGIN-HELP", "HIP-DOCTOR-SANDBOX", "HIP-APPSERVER-SCHEMA",
]
COMPARATIVE = ["HIP-HELP-TREE", "HIP-FEATURES-OVERRIDE", "HIP-CONFIG-OVERRIDE", "HIP-MCP-ADD-SHAPE"]

HELP_FIXTURE = (
    "Manage external MCP servers\n\nUsage: codex mcp [OPTIONS] <COMMAND>\n\nCommands:\n"
    "  list    \n  get     \n  add     \n  remove  \n  help    Print this message\n\nOptions:\n  -h, --help\n"
)
NOISE_FIXTURE = "error: unrecognized subcommand 'x'\n\nUsage: codex mcp [OPTIONS] <COMMAND>\n\nFor more information, try '--help'.\n"


def gate_cli() -> None:
    # Parser poles, driven from recorded shapes: it must find real subcommands and reject noise.
    subs = hip.parse_subcommands(HELP_FIXTURE)
    if subs != ["list", "get", "add", "remove"]:
        _fail("V-HIP-CLI", f"help parser read {subs} from a clap fixture")
        return
    if hip.parse_subcommands(NOISE_FIXTURE) != []:
        _fail("V-HIP-CLI", "help parser invented subcommands from an error text")
        return
    feats = hip.parse_features("hooks                                    stable             true\nnoise line\n")
    if feats != [{"name": "hooks", "stage": "stable", "enabled": True}]:
        _fail("V-HIP-CLI", f"feature parser read {feats}")
        return
    shape = hip.toml_shape('[mcp_servers.a]\ncommand = "SECRETVALUE"\n[mcp_servers.a.env]\nK = "SECRETVALUE"\n')
    if shape != ["table:mcp_servers.a", "key:mcp_servers.a.command", "table:mcp_servers.a.env", "key:mcp_servers.a.env.K"]:
        _fail("V-HIP-CLI", f"toml_shape read {shape}")
        return
    if any("SECRETVALUE" in s for s in shape):
        _fail("V-HIP-CLI", "toml_shape leaked a value")
        return
    if not _codex_present():
        _unmeasured("V-HIP-CLI", "codex binary not found on this host")
        return
    root = _scratch()
    try:
        out = os.path.join(root, "cli.json")
        cp = _run_cli(["--host", "codex", "--only-row", ",".join(CLI_ROWS), "--out", out,
                       "--sandbox-root", os.path.join(root, "sb")], timeout=600)
        if cp.returncode != 0 or not os.path.isfile(out):
            _fail("V-HIP-CLI", f"CLI exit {cp.returncode}: {cp.stdout[-300:]} {cp.stderr[-300:]}")
            return
        with open(out, encoding="utf-8") as fh:
            rep = json.load(fh)
        rows = {r["id"]: r for r in rep["rows"]}
        for rid in CLI_ROWS:
            r = rows.get(rid)
            if r is None:
                _fail("V-HIP-CLI", f"row {rid} missing")
                return
            if r["verdict"] not in hip.VERDICTS or not r["reason"]:
                _fail("V-HIP-CLI", f"row {rid} verdict {r['verdict']!r} / empty reason")
                return
        for rid in COMPARATIVE:
            if len(rows[rid]["arms"]) < 2:
                _fail("V-HIP-CLI", f"comparative row {rid} has {len(rows[rid]['arms'])} arm(s)")
                return
        if any(a["home_kind"] == "real" for a in rows["HIP-DOCTOR-SANDBOX"]["arms"]):
            _fail("V-HIP-CLI", "doctor ran against the real home")
            return
        tree = rows["HIP-HELP-TREE"]
        bogus = [a for a in tree["arms"] if "bogus" in a["name"]]
        if not bogus or bogus[0]["exit_code"] in (0, None):
            _fail("V-HIP-CLI", f"help tree has no failing bogus-subcommand control: {bogus}")
            return
        if not tree["data"]["paths"]:
            _fail("V-HIP-CLI", "help tree recorded no subcommand paths")
            return
        fo = rows["HIP-FEATURES-OVERRIDE"]
        if fo["verdict"] != "PROVEN" and "arm" not in fo["reason"]:
            _fail("V-HIP-CLI", f"features override not PROVEN and its reason names no arm: {fo['reason']}")
            return
        if fo["verdict"] == "PROVEN" and fo["data"]["hooks_with_override"] == fo["data"]["hooks_without_override"]:
            _fail("V-HIP-CLI", "features override arms agree but verdict is PROVEN")
            return
        if rep["real_home_diff"]["config_class"]:
            _fail("V-HIP-CLI", f"config-class diff of the real home: {rep['real_home_diff']['config_class']}")
            return
        verdicts = {rid: rows[rid]["verdict"] for rid in CLI_ROWS}
        _ok("V-HIP-CLI", f"{len(CLI_ROWS)} rows present, comparative rows have 2+ arms, doctor sandbox-only, bogus control exit "
                         f"{bogus[0]['exit_code']}, real-home config diff empty; verdicts {verdicts}")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def gate_shipped() -> None:
    fm = hip.frontmatter_keys
    good = "---\nname: a\ndescription: b\n---\nbody"
    if fm(good) != ["name", "description"]:
        _fail("V-HIP-SHIPPED", f"front-matter parser read {fm(good)}")
        return
    if fm("no front matter here\n") is not None or fm("---\nname: a\n") is not None:
        _fail("V-HIP-SHIPPED", "front-matter parser accepted a file with no terminated block")
        return
    # Rollout reader: prose in a message must never reach the folded state; token_count key paths must.
    root = _scratch()
    try:
        prose = "PRIVATEPROSE the user said something personal"
        rollout = os.path.join(root, "rollout-x.jsonl")
        lines = [
            {"type": "session_meta", "payload": {"cli_version": "0.153.4", "text": prose}},
            {"type": "event_msg", "payload": {"type": "user_message", "message": prose}},
            {"type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": {"input_tokens": 7}}}},
        ]
        with open(rollout, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(json.dumps(x) for x in lines) + "\nnot json at all\n")
        st = hip.new_rollout_state()
        hip.read_rollout(rollout, st)
        data = {"cli_versions": sorted(st["cli_versions"]), "event_types": sorted(st["event_types"]),
                "token_count_key_paths": sorted(st["token_count_key_paths"])}
        blob = json.dumps(data)
        if "PRIVATEPROSE" in blob or "personal" in blob:
            _fail("V-HIP-SHIPPED", "rollout reader let message text into the folded state")
            return
        if "info.total_token_usage.input_tokens" not in data["token_count_key_paths"] or data["cli_versions"] != ["0.153.4"]:
            _fail("V-HIP-SHIPPED", f"rollout reader missed the token_count key path or cli_version: {data}")
            return
        if st["unparsable_lines"] != 1 or not hip.rollout_values_clean(data):
            _fail("V-HIP-SHIPPED", f"clean check or unparsable count wrong: {st['unparsable_lines']}")
            return
        if hip.rollout_values_clean({"event_types": [prose]}):
            _fail("V-HIP-SHIPPED", "clean-value check accepted prose")
            return
        # Oversized line: skipped, counted, never kept.
        big = os.path.join(root, "rollout-big.jsonl")
        with open(big, "wb") as fh:
            fh.write(b'{"type":"a","payload":{"x":"' + b"A" * (hip.ROLLOUT_MAX_LINE_BYTES + 10) + b'"}}\n{"type":"b"}\n')
        st2 = hip.new_rollout_state()
        hip.read_rollout(big, st2)
        if st2["oversized_lines_skipped"] != 1 or "b" not in st2["event_types"]:
            _fail("V-HIP-SHIPPED", f"oversized line handling wrong: {st2['oversized_lines_skipped']} {st2['event_types']}")
            return
    finally:
        shutil.rmtree(root, ignore_errors=True)
    _ok("V-HIP-SHIPPED", "front-matter parser poles, rollout reader keeps key paths and drops prose, oversized line skipped, clean check rejects prose")


def gate_binary() -> None:
    root = _scratch()
    try:
        path = os.path.join(root, "fake.bin")
        # A literal that straddles a small chunk edge must be counted exactly once; a second one sits further on.
        blob = b"\x00" * 10 + b"PostToolUse" + b"\x00" * 30 + b"PostToolUse" + b"\x00" * 5
        with open(path, "wb") as fh:
            fh.write(blob)
        for chunk in (16, 7, 1024):
            res, total = hip.scan_literals(path, ["PostToolUse", "nothere"], chunk=chunk)
            if res["PostToolUse"]["count"] != 2 or res["nothere"]["count"] != 0 or total != len(blob):
                _fail("V-HIP-BINARY", f"chunk {chunk}: counted {res['PostToolUse']['count']} (want 2), bytes {total}")
                return
            if res["PostToolUse"]["first_offsets"] != [10, 51]:
                _fail("V-HIP-BINARY", f"chunk {chunk}: offsets {res['PostToolUse']['first_offsets']}")
                return
        res, _ = hip.scan_literals(path, ["PostToolUse", "hipabsentzzz"])
        if hip.evaluate_controls(res, "PostToolUse", "hipabsentzzz")[0] is not True:
            _fail("V-HIP-BINARY", "healthy scanner was refused")
            return
        blind, _ = hip.scan_literals(path, ["version-not-in-file", "hipabsentzzz"])
        if hip.evaluate_controls(blind, "version-not-in-file", "hipabsentzzz")[0] is not False:
            _fail("V-HIP-BINARY", "a missed present control did not block the row")
            return
        liar, _ = hip.scan_literals(path, ["PostToolUse", "PostToolUse"])
        if hip.evaluate_controls(liar, "PostToolUse", "PostToolUse")[0] is not False:
            _fail("V-HIP-BINARY", "a found absent control did not block the row")
            return
        hood = hip._neighbourhood(path, 10)
        if "\n" in hood or "\x00" in hood or len(hood) > hip.NEIGHBOURHOOD_BYTES:
            _fail("V-HIP-BINARY", "neighbourhood is not printable-only or too long")
            return
    finally:
        shutil.rmtree(root, ignore_errors=True)
    _ok("V-HIP-BINARY", "straddling literal counted once at 3 chunk sizes, present-control-missed and absent-control-found both block, neighbourhood printable")


def gate_keys() -> None:
    typed = _arm("Error: invalid type: integer `5`, expected a boolean in `hooks`\n", 1)
    accepted = _arm("hooks  stable  true\n", 0)
    ctl_ok = _arm("Error: invalid type: integer `123`, expected a string\n", 1)
    ctl_bad = _arm("model  stable  true\n", 0)
    m = hip.type_error_matcher
    if not m(typed) or m(accepted) or m(_arm("Error: boom\n", 1)) or m(_arm("invalid type", 0)):
        _fail("V-HIP-KEYS", "type_error_matcher poles wrong")
        return
    cases = [
        ("PROVEN", typed, accepted, ctl_ok),
        ("REFUTED", accepted, accepted, ctl_ok),
        ("BLOCKED", typed, accepted, ctl_bad),
        ("INCONCLUSIVE", typed, typed, ctl_ok),
    ]
    for want, pos, neg, ctl in cases:
        got, why = hip.discriminate(pos, neg, m, ctl)
        if got != want:
            _fail("V-HIP-KEYS", f"expected {want}, got {got}: {why}")
            return
    timed = _arm("", None, timed_out=True)
    if hip.discriminate(typed, accepted, m, timed)[0] != "BLOCKED":
        _fail("V-HIP-KEYS", "a timed-out control did not block")
        return
    _ok("V-HIP-KEYS", "type-error matcher poles; PROVEN/REFUTED/BLOCKED/INCONCLUSIVE and timed-out control driven on fixtures")


REPORT_REL = os.path.join(".planning", "workstreams", "host-interop", "phases", "01-spec-and-host-contract-probe-p0", "01-probe-codex.json")
REPORT_PATH = os.path.join(REPO, REPORT_REL)
KEY_ROWS = ("hooks", "agents", "skills", "project_doc_max_bytes", "project_doc_fallback_filenames")
ALL_ROWS = [
    "HIP-GUARD", "HIP-MCP-CONFIG", "HIP-CODEX-HOME", *CLI_ROWS, "HIP-SKILL-FORMAT-SHIPPED", "HIP-SKILL-VALIDATE",
    "HIP-PLUGIN-MANIFEST", "HIP-BINARY-LITERALS", "HIP-ROLLOUT-TOKENS", *[f"HIP-KEY-{k}" for k in KEY_ROWS],
]


def gate_live() -> None:
    if not _codex_present():
        _unmeasured("V-HIP-LIVE", "codex binary not found on this host")
        return
    root = _scratch()
    try:
        os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
        cp = _run_cli(["--host", "codex", "--out", REPORT_PATH, "--sandbox-root", os.path.join(root, "sb")], timeout=900)
        if cp.returncode != 0 or not os.path.isfile(REPORT_PATH):
            _fail("V-HIP-LIVE", f"full run exit {cp.returncode}: {cp.stdout[-300:]} {cp.stderr[-300:]}")
            return
        with open(REPORT_PATH, encoding="utf-8") as fh:
            raw = fh.read()
        rep = json.loads(raw)
        rows = {r["id"]: r for r in rep["rows"]}
        missing = [rid for rid in ALL_ROWS if rid not in rows]
        if missing:
            _fail("V-HIP-LIVE", f"report is missing rows {missing}")
            return
        bad = [r["id"] for r in rep["rows"] if r["verdict"] not in hip.VERDICTS or not r["reason"]]
        if bad:
            _fail("V-HIP-LIVE", f"rows with an unknown verdict or empty reason: {bad}")
            return
        if rep["real_home_diff"]["config_class"]:
            _fail("V-HIP-LIVE", f"config-class diff of the real home: {rep['real_home_diff']['config_class']}")
            return
        auth = rows["HIP-GUARD"]["data"]["auth_json"]
        if auth.get("hashed") or auth.get("opened"):
            _fail("V-HIP-LIVE", f"auth.json entry was hashed or opened: {auth}")
            return
        # The project's own redactor must find nothing left to redact in the committed report.
        # max_len must cover the whole report: the default bound would truncate it and read as a change.
        if hip.redact_for_log(raw, max_len=len(raw) + 16) != raw:
            _fail("V-HIP-LIVE", "the secret redactor still changes the report text")
            return
        roll = rows["HIP-ROLLOUT-TOKENS"]
        if roll["verdict"] != "INCONCLUSIVE" and not hip.rollout_values_clean(roll["data"]):
            _fail("V-HIP-LIVE", "rollout row carries a string that is not a version, event name or key path")
            return
        bl = rows["HIP-BINARY-LITERALS"]
        if bl["verdict"] == "OBSERVED" and (bl["data"]["absent_control"]["count"] != 0 or bl["data"]["present_control"]["count"] < 1):
            _fail("V-HIP-LIVE", "binary row is OBSERVED but its controls are not in the right poles")
            return
        for r in rep["rows"]:
            if r["id"].startswith("HIP-KEY-") and len(r["arms"]) != 3:
                _fail("V-HIP-LIVE", f"{r['id']} has {len(r['arms'])} arms, expected positive, negative and control")
                return
        summary = {rid: rows[rid]["verdict"] for rid in ALL_ROWS}
        _ok("V-HIP-LIVE", f"full run wrote {REPORT_REL}; {len(rep['rows'])} rows, config-class diff empty, auth.json not hashed, redactor finds nothing; {summary}")
    finally:
        shutil.rmtree(root, ignore_errors=True)


GATES = [
    ("V-HIP-GUARD", gate_guard),
    ("V-HIP-ALLOWLIST", gate_allowlist),
    ("V-HIP-DISCRIMINATE", gate_discriminate),
    ("V-HIP-REDACT", gate_redact),
    ("V-HIP-TRACER", gate_tracer),
    ("V-HIP-CLI", gate_cli),
    ("V-HIP-SHIPPED", gate_shipped),
    ("V-HIP-BINARY", gate_binary),
    ("V-HIP-KEYS", gate_keys),
    ("V-HIP-LIVE", gate_live),
]


def main(argv: list[str]) -> int:
    only: set[str] | None = None
    if "--only" in argv:
        i = argv.index("--only")
        only = {g.strip() for g in argv[i + 1].split(",") if g.strip()}
        unknown = only - {g for g, _ in GATES}
        if unknown:
            print(f"unknown gate(s): {sorted(unknown)}; known: {[g for g, _ in GATES]}")
            return 2
    for name, fn in GATES:
        if only is not None and name not in only:
            continue
        try:
            fn()
        except Exception as exc:  # a crashing gate is a FAIL, never a silent pass
            _fail(name, f"gate crashed: {type(exc).__name__}: {exc}")
    print(f"\n{len(PASSES)} OK, {len(FAILS)} FAIL, {len(UNMEASURED)} UNMEASURED")
    return 0 if not FAILS and not UNMEASURED else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
