#!/usr/bin/env python3
"""V-HI-* safety gates for plan 02-04: ownership manifest, idempotence, drift, rollback, atomic apply,
config.toml managed block, and the guards (auth.json, ~/.claude, manifest-only writes).

Loaded by tools/test_host_installer.py (GATES = {id: callable}). Temp homes only: auth.json is planted in a temp
CODEX_HOME to prove it is never opened; every child process runs with a temp HOME/USERPROFILE.
Every positive arm is paired with a source-substitution mutant (kit.make_temp_repo) that must go RED.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tomllib
from pathlib import Path

import host_installer_gate_kit as kit

PP = kit.PP
MF = ".cpp-host-interop"
_BASE: list = []

# Child-process prelude: records every open / os.open / mutating os call (path, mode) as JSON.
RECORDER = '''
import builtins, io, os, json
_REC = []
_o_open = builtins.open
def _open(file, mode="r", *a, **k):
    try:
        f = os.fspath(file)
    except TypeError:
        f = None
    if isinstance(f, (str, bytes)):
        _REC.append(["open", os.fsdecode(f), mode])
    return _o_open(file, mode, *a, **k)
builtins.open = _open
io.open = _open
_o_osopen = os.open
def _osopen(path, flags, *a, **k):
    w = flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)
    _REC.append(["osopen", os.fsdecode(path), "w" if w else "r"])
    return _o_osopen(path, flags, *a, **k)
os.open = _osopen
def _wrap(name):
    orig = getattr(os, name)
    def f(*args, **k):
        p = args[0] if args and isinstance(args[0], (str, bytes, os.PathLike)) else ""
        _REC.append([name, os.fsdecode(p) if p != "" else "", "w"])
        return orig(*args, **k)
    setattr(os, name, f)
for _n in ("replace", "rename", "remove", "unlink", "rmdir", "mkdir"):
    _wrap(_n)
'''

CONFIG_TEXT = (
    'model = "gpt-5"\n'
    "project_doc_max_bytes = 32768\n"
    "\n"
    "[existing]\n"
    "k = 1\n"
    "\n"
    "[projects.'C:\\Users\\x']\n"
    'trust_level = "trusted"\n'
)


# --------------------------------------------------------------------------- helpers

def tracer_skill() -> str:
    inv = json.loads((PP / "tools" / "_inventory" / "skills.json").read_text(encoding="utf-8"))
    names = [i["name"] for i in inv["items"]
             if isinstance(((i.get("hosts") or {}).get("codex")), dict) and i["hosts"]["codex"].get("compatible") is True]
    return names[0]


def base_repo() -> Path:
    if not _BASE:
        _BASE.append(kit.make_temp_repo())
    return _BASE[0]


def new_env(repo=None):
    home = kit.make_temp_home()
    ch = kit.make_temp_dir("hi-codex-") / "codex"
    ch.mkdir()
    return home, ch, (repo or base_repo())


def cli(env, *flags, repo=None):
    home, ch, repo0 = env
    return kit.run_cli(["--host", "codex", "--codex-home", ch, "--repo", repo or repo0, *flags],
                       path=kit.sanitized_path(), home=home)


def tree(ch) -> dict:
    return {k: v for k, v in kit.tree_snapshot(ch).items() if not k.startswith(MF)}


def digest(t: dict) -> str:
    return hashlib.sha256(json.dumps(t, sort_keys=True).encode()).hexdigest()[:12]


def mtimes(ch) -> dict:
    out = {}
    for dp, _d, fs in os.walk(ch):
        for f in fs:
            full = os.path.join(dp, f)
            out[os.path.relpath(full, ch).replace(os.sep, "/")] = os.stat(full).st_mtime_ns
    return out


def manifest(ch) -> dict:
    return json.loads((Path(ch) / MF / "manifest.json").read_text(encoding="utf-8"))


def mutant_repo(g: str, label: str, fname: str, old: str, new: str):
    try:
        return kit.make_temp_repo({fname: (old, new)})
    except kit.MutantNotApplicable as exc:
        kit.fail(f"{g}:{label}", f"mutant not applicable: {exc}")
        return None


def child(repo, ch, home, body: str):
    """Run body in a child with the recorder installed. Returns (CliResult, records, rc-marker)."""
    code = (RECORDER + "import sys\n" + f"sys.path.insert(0, {str(repo)!r})\n"
            "from modules.host_interop import codex_installer as ci, manifest as mf\n"
            f"repo = {str(repo)!r}\nch = {str(ch)!r}\n" + body +
            "\nprint('@@REC@@' + json.dumps(_REC))\n")
    r = kit.run_child_code(code, Path(ch).parent, home)
    recs = json.loads(r.out.split("@@REC@@")[-1]) if "@@REC@@" in r.out else None
    rc = None
    if "@@RC@@" in r.out:
        rc = int(r.out.split("@@RC@@")[1].split()[0])
    return r, recs, rc


def _under(p: str, root) -> bool:
    return os.path.normcase(os.path.abspath(p)).startswith(os.path.normcase(os.path.abspath(str(root))) + os.sep)


def writes_under(recs, ch) -> list:
    out = []
    for kind, path, mode in recs or []:
        if not _under(path, ch):
            continue
        if kind in ("open", "osopen") and not any(c in mode for c in "wax+"):
            continue
        out.append((kind, path, mode))
    return out


SEAM = (
    "import types\n"
    "def seam(rel, content):\n"
    "    m = types.ModuleType('hi_seam'); m.CODEX_PROJECTOR = True; m.PROJECTOR_ORDER = 99\n"
    "    m.plan = lambda ctx: ci.PlanResult(actions=[ci.Action(r, c) for r, c in %s])\n"
    "    return m\n"
)


# --------------------------------------------------------------------------- V-HI-MANIFEST

def gate_manifest():
    g = "V-HI-MANIFEST"
    env = new_env()
    home, ch, repo = env
    (ch / "auth.json").write_text('{"planted": "harmless-constant"}\n', encoding="utf-8")
    before = tree(ch)
    r = cli(env)
    kit.check(f"{g}:apply-exit0", r.rc == 0, "first --host codex apply exits 0", f"apply rc={r.rc}: {r.out[-300:]} {r.err[-300:]}")
    mp = ch / MF / "manifest.json"
    if not kit.check(f"{g}:manifest-exists", mp.is_file(), "manifest.json exists under .cpp-host-interop", f"{mp} missing"):
        return
    m = manifest(ch)
    after = tree(ch)
    written = {k for k, v in after.items() if v != "<dir>" and (k not in before or before[k] != v)}
    files = set(m["files"])
    kit.check(f"{g}:schema", m.get("schema") == "host-interop-manifest/1", "schema is host-interop-manifest/1",
              f"schema is {m.get('schema')!r}")
    kit.check(f"{g}:entry-per-written-path", files == written and len(files) > 0,
              f"one manifest entry per written path ({len(files)} entries)", f"manifest {len(files)} vs written {len(written)}")
    fields_ok = all(
        e.get("owner") == "cpp-host-interop" and e.get("sha256_before") is None and e.get("backup") is None
        and e.get("history") == [] and e.get("path") == rel
        and e.get("sha256_after") == hashlib.sha256((ch / rel).read_bytes()).hexdigest()
        for rel, e in m["files"].items())
    kit.check(f"{g}:entry-fields", fields_ok, "every entry: path, owner, sha256_before=null, sha256_after == disk, backup=null",
              "an entry has a wrong field or its sha256_after differs from disk")
    kit.check(f"{g}:auth-untouched", after.get("auth.json") == before.get("auth.json") and "auth.json" not in files,
              "auth.json is not in the manifest and its stat is unchanged", "auth.json touched or listed")

    # FOREIGN control + mutant (FOREIGN treated as UPDATE overwrites an unowned file)
    rel = f"skills/{tracer_skill()}/SKILL.md"
    planted = b"foreign bytes the installer does not own\n"

    def foreign_overwritten(rp) -> bool:
        e2 = new_env(rp)
        (e2[1] / rel).parent.mkdir(parents=True)
        (e2[1] / rel).write_bytes(planted)
        res = cli(e2)
        return (e2[1] / rel).read_bytes() != planted or res.rc not in (0, 3)

    kit.check(f"{g}:foreign-untouched", not foreign_overwritten(repo), "an unowned file at a planned path is left byte-identical (SKIPPED)",
              "a FOREIGN file was overwritten")
    mrepo = mutant_repo(g, "mutant-foreign-as-update", "manifest.py",
                        '        return FOREIGN, "exists and is not owned"  # FOREIGN-ANCHOR',
                        '        return UPDATE, "mutant"  # FOREIGN-ANCHOR')
    if mrepo:
        kit.check(f"{g}:mutant-foreign-as-update", foreign_overwritten(mrepo),
                  "FOREIGN-as-UPDATE mutant overwrites the planted file, the arm goes RED", "FOREIGN-as-UPDATE mutant not caught")
    print(f"  evidence: manifest entries={len(files)} tree-digest-after={digest(after)}")


# --------------------------------------------------------------------------- V-HI-IDEMPOTENT

def _second_run_writes(rp) -> tuple:
    env = new_env(rp)
    cli(env)
    m1, t1 = mtimes(env[1]), kit.tree_snapshot(env[1])
    r2 = cli(env)
    m2, t2 = mtimes(env[1]), kit.tree_snapshot(env[1])
    return r2, m1 != m2 or t1 != t2


def gate_idempotent():
    g = "V-HI-IDEMPOTENT"
    r2, changed = _second_run_writes(base_repo())
    kit.check(f"{g}:no-mtime-change", r2.rc == 0 and not changed and "CREATED" not in r2.out and "UPDATED" not in r2.out,
              "second run exits 0, reports no create/update, changes no mtime and no byte (manifest included)",
              f"second run changed state: rc={r2.rc} changed={changed} out={r2.out[-200:]}")
    home, ch, repo = new_env()
    r, recs, rc = child(repo, ch, home, "ci.run(repo, ch, False)\n_REC.clear()\nrc2 = ci.run(repo, ch, False)\nprint('@@RC@@', rc2)\n")
    w = writes_under(recs, ch)
    kit.check(f"{g}:zero-write-recorder", recs is not None and rc == 0 and w == [],
              "write recorder over the second run sees zero writes under CODEX_HOME", f"second run wrote: rc={rc} {w[:4]} err={r.err[-200:]}")
    mrepo = mutant_repo(g, "mutant-rewrite-on-noop", "manifest.py", "    if not todo:  # NOOP-EARLY", "    if False:  # NOOP-EARLY")
    if mrepo:
        _, mchanged = _second_run_writes(mrepo)
        kit.check(f"{g}:mutant-rewrite-on-noop", mchanged, "manifest-rewrite-on-noop mutant changes mtimes, the arm goes RED",
                  "rewrite-on-noop mutant not caught")


# --------------------------------------------------------------------------- V-HI-ROLLBACK

def _rollback_cycle(rp) -> tuple:
    env = new_env(rp)
    ch = env[1]
    (ch / "auth.json").write_text('{"planted": "harmless-constant"}\n', encoding="utf-8")
    before = tree(ch)
    cli(env)
    cli(env)
    rb = cli(env, "--rollback")
    return env, before, tree(ch), rb


def gate_rollback():
    g = "V-HI-ROLLBACK"
    env, before, after, rb = _rollback_cycle(base_repo())
    ch = env[1]
    kit.check(f"{g}:tree-equal", rb.rc == 0 and after == before,
              f"--rollback exit 0 and tree hash after == before ({digest(before)} == {digest(after)}), created files and dirs gone",
              f"rollback left a different tree: rc={rb.rc} extra={sorted(set(after) - set(before))[:4]} out={rb.out[-300:]}")
    kit.check(f"{g}:manifest-retired", not (ch / MF / "manifest.json").is_file(), "manifest removed after a clean rollback", "manifest still present")
    rb2 = cli(env, "--rollback")
    kit.check(f"{g}:second-rollback-noop", rb2.rc == 0 and "nothing to roll back" in rb2.out, "second --rollback is a reported no-op, exit 0",
              f"second rollback rc={rb2.rc}: {rb2.out[-200:]}")

    # hand-edited owned file: LEFT, never deleted (T-02-15)
    e2 = new_env()
    cli(e2)
    rel = f"skills/{tracer_skill()}/SKILL.md"
    (e2[1] / rel).write_bytes(b"edited by hand\n")
    rb3 = cli(e2, "--rollback")
    kit.check(f"{g}:edited-file-left", rb3.rc == 3 and (e2[1] / rel).read_bytes() == b"edited by hand\n" and f"LEFT {rel}" in rb3.out.replace("\\", "/"),
              "a file edited since install is LEFT (rc 3), not deleted", f"edited file mishandled: rc={rb3.rc} {rb3.out[-200:]}")

    mrepo = mutant_repo(g, "mutant-skips-entry", "manifest.py", "    for rel in order:  # ROLLBACK-LOOP", "    for rel in order[:-1]:  # ROLLBACK-LOOP")
    if mrepo:
        _, mb, ma, _r = _rollback_cycle(mrepo)
        kit.check(f"{g}:mutant-skips-entry", ma != mb, "rollback-skips-an-entry mutant leaves a file, the tree-hash arm goes RED",
                  "skip-entry mutant not caught")


# --------------------------------------------------------------------------- V-HI-DRIFT

def gate_drift():
    g = "V-HI-DRIFT"
    rel = f"skills/{tracer_skill()}/SKILL.md"

    def drift_env(rp=None):
        env = new_env(rp)
        cli(env)
        orig = (env[1] / rel).read_bytes()
        edited = orig + b"\n<!-- hand edit -->\n"
        (env[1] / rel).write_bytes(edited)
        return env, orig, edited

    env, orig, edited = drift_env()
    home, ch, repo = env
    r = cli(env)
    kit.check(f"{g}:apply-refuses", r.rc == 3 and (ch / rel).read_bytes() == edited and f"DRIFT {rel}" in r.out.replace("\\", "/"),
              f"apply reports DRIFT {rel}, exits 3, leaves the edit", f"drift not refused: rc={r.rc} {r.out[-300:]}")
    c = cli(env, "--check")
    kit.check(f"{g}:check-exit1", c.rc == 1 and rel in c.out.replace("\\", "/"), f"--check exits 1 and names the drifted path {rel}",
              f"--check rc={c.rc}: {c.out[-300:]}")
    rr, recs, rc = child(repo, ch, home, "_REC.clear()\nrc = ci.check(repo, ch)\nprint('@@RC@@', rc)\n")
    kit.check(f"{g}:check-read-only", rc == 1 and writes_under(recs, ch) == [], "--check wrote nothing (recorder over CODEX_HOME)",
              f"--check wrote or misreported: rc={rc} {writes_under(recs, ch)[:3]} {rr.err[-200:]}")
    rp = cli(env, "--repair")
    m = manifest(ch)
    hist = m["files"][rel]["history"]
    bak = ch / hist[-1]["backup"] if hist and hist[-1].get("backup") else None
    kit.check(f"{g}:repair", rp.rc == 0 and (ch / rel).read_bytes() == orig and bak is not None and bak.read_bytes() == edited
              and hist[-1]["action"] == "repair",
              "--repair restores the planned bytes, backs up the edited bytes first, records history",
              f"repair wrong: rc={rp.rc} history={hist} {rp.out[-200:]}")
    c2 = cli(env, "--check")
    kit.check(f"{g}:check-clean", c2.rc == 0, "--check exits 0 after repair", f"--check after repair rc={c2.rc}: {c2.out[-300:]}")

    mrepo = mutant_repo(g, "mutant-silent-overwrite", "manifest.py", '    if disk != entry["sha256_after"]:', "    if False:")
    if mrepo:
        me, _o, medited = drift_env(mrepo)
        cli(me)
        kit.check(f"{g}:mutant-silent-overwrite", (me[1] / rel).read_bytes() != medited,
                  "silent-overwrite mutant clobbers the hand edit without --repair, the arm goes RED", "silent-overwrite mutant not caught")

    # repo-root AGENTS.md drift (agents_md.check_repo)
    if str(PP) not in sys.path:
        sys.path.insert(0, str(PP))
    from modules.host_interop import agents_md
    arepo = kit.make_temp_repo()
    for src in ("CLAUDE.md", agents_md.AGENTS_REL, agents_md.KERNEL_REL, agents_md.DOCS_REL):
        dst = arepo / src
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PP / src, dst)
    aenv = new_env(arepo)
    cli(aenv)
    ac = cli(aenv, "--check")
    kit.check(f"{g}:agents-clean", ac.rc == 0 and "AGENTS.md repo-root: clean" in ac.out, "--check is clean when the repo-root AGENTS.md equals its compile",
              f"agents clean arm: rc={ac.rc} {ac.out[-400:]} {ac.err[-300:]}")
    with open(arepo / agents_md.AGENTS_REL, "ab") as fh:
        fh.write(b"\nhand-edited line\n")
    ad = cli(aenv, "--check")
    kit.check(f"{g}:agents-drift", ad.rc == 1 and "AGENTS.md repo-root: DRIFT" in ad.out, "--check exits 1 when the repo-root AGENTS.md drifted",
              f"agents drift arm: rc={ad.rc} {ad.out[-400:]}")
    print(f"  evidence: drifted path reported by --check: {rel}")


# --------------------------------------------------------------------------- V-HI-ATOMIC

def _atomic_arm(rp) -> tuple:
    home, ch, repo = new_env(rp)
    (ch / "blocker").write_bytes(b"a file where a directory is needed\n")
    before = tree(ch)
    body = (SEAM % "[('zz-first.txt', b'first\\n'), ('blocker/sub.txt', b'second\\n')]" +
            "rc = ci.run(repo, ch, False, extra_projectors=(seam(None, None),))\nprint('@@RC@@', rc)\n")
    r, recs, rc = child(repo, ch, home, body)
    return before, tree(ch), (Path(ch) / MF).exists(), rc, r


def gate_atomic():
    g = "V-HI-ATOMIC"
    before, after, mf_exists, rc, r = _atomic_arm(base_repo())
    kit.check(f"{g}:restored", rc not in (0, None) and after == before and not mf_exists,
              f"failed apply (rc {rc}) leaves the tree hash equal to the pre-state ({digest(before)} == {digest(after)}), no manifest, no backups",
              f"tree differs after failed apply: rc={rc} extra={sorted(set(after) - set(before))[:4]} manifest_dir={mf_exists} {r.out[-300:]} {r.err[-300:]}")
    mrepo = mutant_repo(g, "mutant-no-restore", "manifest.py",
                        "        _restore(journal, created_dirs, home, pre_dir_exists, bdir)  # RESTORE-ANCHOR",
                        "        pass  # RESTORE-ANCHOR")
    if mrepo:
        mb, ma, _m, mrc, _r = _atomic_arm(mrepo)
        kit.check(f"{g}:mutant-no-restore", ma != mb, "apply-without-restore mutant leaves created files, the arm goes RED",
                  "no-restore mutant not caught")

    # successful create + update path: temp-file + os.replace only, never an in-place truncating write
    home, ch, repo = new_env()
    body = (SEAM % "[('zz-owned.txt', V[0])]" +
            "V = [b'v1\\n']\nci.run(repo, ch, False, extra_projectors=(seam(None, None),))\n_REC.clear()\n"
            "V[0] = b'v2\\n'\nrc = ci.run(repo, ch, False, extra_projectors=(seam(None, None),))\nprint('@@RC@@', rc)\n")
    r, recs, rc = child(repo, ch, home, body)
    bad = [w for w in writes_under(recs, ch)
           if w[0] in ("open", "osopen") and not os.path.basename(w[1]).startswith(".cpp-tmp-") and f"{MF}{os.sep}backups" not in w[1]]
    m = manifest(ch) if (ch / MF / "manifest.json").is_file() else {"files": {}}
    e = m["files"].get("zz-owned.txt", {})
    kit.check(f"{g}:update-atomic", rc == 0 and (ch / "zz-owned.txt").read_bytes() == b"v2\n" and bad == [] and len(e.get("history", [])) == 1
              and (ch / e["history"][0]["backup"]).read_bytes() == b"v1\n" if e.get("history") else False,
              "UPDATE of an owned file: temp file + os.replace only, previous bytes backed up, history recorded",
              f"update path wrong: rc={rc} bad_writes={bad[:3]} entry={e} {r.err[-200:]}")


# --------------------------------------------------------------------------- V-HI-CONFIGBLOCK

def _probe_block(rp, body: str, home: Path):
    code = (
        "import sys, json, tomllib\n"
        f"sys.path.insert(0, {str(rp)!r})\n"
        "from modules.host_interop import manifest as mf\n"
        f"orig = {CONFIG_TEXT!r}\nbody = {body!r}\n"
        "try:\n"
        "    out = mf.add_block(orig, 'gate', body)\n"
        "    po, pn = tomllib.loads(orig), tomllib.loads(out)\n"
        "    print(json.dumps({'refused': False, 'equal': all(pn.get(k) == v for k, v in po.items())}))\n"
        "except ValueError as exc:\n"
        "    print(json.dumps({'refused': True, 'reason': str(exc)}))\n")
    r = kit.run_child_code(code, home, home)
    try:
        return json.loads(r.out.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": r.err[-300:] + r.out[-200:]}


def gate_configblock():
    g = "V-HI-CONFIGBLOCK"
    if str(PP) not in sys.path:
        sys.path.insert(0, str(PP))
    from modules.host_interop import manifest as mf
    home = kit.make_temp_home()
    ch = kit.make_temp_dir("hi-codex-") / "codex"
    ch.mkdir()
    cfg = ch / "config.toml"
    cfg.write_bytes(CONFIG_TEXT.encode("utf-8"))
    orig_bytes = cfg.read_bytes()
    body = "[cpp_host_interop]\nenabled = true\n"
    res = mf.edit_config_block(ch, "gate", body, "20260101T000000000000Z")
    new_text = cfg.read_text(encoding="utf-8")
    po, pn = tomllib.loads(CONFIG_TEXT), tomllib.loads(new_text)
    kit.check(f"{g}:block-added", res.wrote == 1 and "# >>> cpp-host-interop:gate >>>" in new_text and "# <<< cpp-host-interop:gate <<<" in new_text
              and pn.get("cpp_host_interop") == {"enabled": True},
              "synthetic edit adds one delimited block that parses", f"block not added: {new_text[-200:]}")
    kit.check(f"{g}:parse-equality", all(pn.get(k) == v for k, v in po.items()),
              "every original key and table parses to an identical value (model, [existing], [projects.*])", "an original value changed")
    rc, _rows = mf.rollback(ch)
    kit.check(f"{g}:rollback-bytes", rc == 0 and cfg.read_bytes() == orig_bytes, "rollback restores the original config.toml bytes",
              f"config.toml not restored: rc={rc}")

    refusals = {
        "projects-table": ("[projects.'C:\\other']\ntrust_level = 'x'\n", "[projects"),
        "model-key": ('[tools]\nmodel = "gpt-x"\n', "model"),
        "duplicate-table": ("[existing]\nz = 2\n", "duplicates"),
        "bare-key": ("foo = 1\n", "table header"),
    }
    for label, (b, word) in refusals.items():
        try:
            mf.add_block(CONFIG_TEXT, "gate", b)
            kit.fail(f"{g}:refuse-{label}", "add_block accepted a body that must be refused")
        except ValueError as exc:
            kit.check(f"{g}:refuse-{label}", word in str(exc), f"refused with a named reason: {exc}", f"refused with the wrong reason: {exc}")

    # mutants: bare key attaches to [projects.*]; model rewrite not refused
    m1 = mutant_repo(g, "mutant-bare-key", "manifest.py", "    if not lines or not _HEADER_FIRST_RE.match(lines[0]):  # HEADER-ANCHOR",
                     "    if not lines:  # HEADER-ANCHOR")
    if m1:
        p = _probe_block(m1, "foo = 1\n", home)
        kit.check(f"{g}:mutant-bare-key", p.get("refused") is False and p.get("equal") is False,
                  "header-rule mutant appends a bare key under [projects.*], the parse-equality arm goes RED", f"bare-key mutant not caught: {p}")
    m2 = mutant_repo(g, "mutant-model-rewrite", "manifest.py", "    if any(_MODEL_RE.match(ln) for ln in body.splitlines()):  # MODEL-ANCHOR",
                     "    if False:  # MODEL-ANCHOR")
    if m2:
        p = _probe_block(m2, '[tools]\nmodel = "gpt-x"\n', home)
        kit.check(f"{g}:mutant-model-rewrite", p.get("refused") is False, "model-refusal mutant accepts a model body, the arm goes RED",
                  f"model mutant not caught: {p}")

    # the real apply never touches config.toml (OBSERVED on a temp home; the real-home case is recorded, not proven)
    env = new_env()
    (env[1] / "config.toml").write_bytes(orig_bytes)
    r = cli(env)
    kit.check(f"{g}:real-apply-untouched", r.rc == 0 and (env[1] / "config.toml").read_bytes() == orig_bytes and "config.toml" not in manifest(env[1])["files"],
              "real apply leaves config.toml byte-identical and unlisted (OBSERVED on a temp home)", f"real apply touched config.toml: rc={r.rc}")


# --------------------------------------------------------------------------- guards

def _auth_arm(rp) -> list:
    home, ch, repo = new_env(rp)
    (ch / "auth.json").write_text('{"planted": "harmless-constant"}\n', encoding="utf-8")
    before = kit.tree_snapshot(ch)["auth.json"]
    body = ("ci.run(repo, ch, False)\nci.check(repo, ch)\nci.run(repo, ch, False, repair=True)\nci.rollback(ch)\nci.run(repo, ch, False)\n")
    r, recs, rc = child(repo, ch, home, body)
    hits = [x for x in (recs or []) if os.path.basename(x[1]).lower() == "auth.json"]
    if recs is None:
        hits.append(["child-failed", r.err[-300:], ""])
    if kit.tree_snapshot(ch)["auth.json"] != before:
        hits.append(["changed", "auth.json", ""])
    return hits


def gate_authguard():
    g = "V-HI-AUTHGUARD"
    hits = _auth_arm(base_repo())
    kit.check(f"{g}:never-opened", hits == [], "apply, check, repair, rollback, re-apply: zero opens of auth.json, stat unchanged",
              f"auth.json was opened or changed: {hits[:3]}")
    mrepo = mutant_repo(g, "mutant-hash-everything", "manifest.py", "    _ = None  # HASH-ANCHOR",
                        "    for _dp, _dn, _fn in os.walk(str(home)):  # HASH-ANCHOR\n"
                        "        for _f in _fn:\n"
                        "            sha256_bytes(Path(_dp, _f).read_bytes())")
    if mrepo:
        mh = _auth_arm(mrepo)
        kit.check(f"{g}:mutant-hash-everything", any(x[0] == "open" for x in mh),
                  "hash-everything mutant opens auth.json, the recorder goes RED", f"hash-everything mutant not caught: {mh[:3]}")


def _claude_arm(rp) -> bool:
    home = kit.make_temp_home()
    cl = home / ".claude"
    (cl / "hooks").mkdir(parents=True)
    (cl / "settings.json").write_text('{"sentinel": true}\n', encoding="utf-8")
    (cl / "CLAUDE.md").write_text("sentinel\n", encoding="utf-8")
    (cl / "hooks" / "x.js").write_text("// sentinel\n", encoding="utf-8")
    ch = kit.make_temp_dir("hi-codex-") / "codex"
    ch.mkdir()
    env = (home, ch, rp)
    before = kit.tree_snapshot(cl)
    rcs = [cli(env).rc, cli(env, "--check").rc, cli(env, "--rollback").rc]
    _claude_arm.rcs = rcs
    return kit.tree_snapshot(cl) != before


def gate_noclaudewrite():
    g = "V-HI-NOCLAUDEWRITE"
    changed = _claude_arm(base_repo())
    kit.check(f"{g}:sentinel-identical", not changed and _claude_arm.rcs == [0, 0, 0],
              "apply, check, rollback under a temp HOME leave the ~/.claude sentinel tree byte-identical", f"~/.claude changed or cycle failed: {_claude_arm.rcs}")
    mrepo = mutant_repo(g, "mutant-claude-marker", "codex_installer.py", "    ctx = Context(repo, home, dry_run, dict(extra or {}))",
                        "    ctx = Context(repo, home, dry_run, dict(extra or {}))\n"
                        "    (Path.home() / '.claude' / 'marker.txt').write_text('x')")
    if mrepo:
        kit.check(f"{g}:mutant-claude-marker", _claude_arm(mrepo), "codex path writing a marker under ~/.claude goes RED", "marker mutant not caught")


def _subset_arm(rp) -> tuple:
    env = new_env(rp)
    ch = env[1]
    (ch / "auth.json").write_text('{"planted": "harmless-constant"}\n', encoding="utf-8")
    t0 = kit.tree_snapshot(ch)
    cli(env)
    t1 = kit.tree_snapshot(ch)
    m = manifest(ch) if (ch / MF / "manifest.json").is_file() else {"files": {}, "dirs_created": []}
    allowed = set(m["files"]) | set(m["dirs_created"])
    changed = {k for k in set(t0) | set(t1) if t0.get(k) != t1.get(k)}
    stray = sorted(k for k in changed if k not in allowed and not k.startswith(MF))
    cli(env, "--rollback")
    t2 = kit.tree_snapshot(ch)
    stray += sorted(k for k in set(t0) | set(t2) if t0.get(k) != t2.get(k) and not k.startswith(MF))
    return stray, len(changed)


def gate_subset():
    g = "V-HI-SUBSET"
    stray, n = _subset_arm(base_repo())
    kit.check(f"{g}:subset", stray == [] and n > 0, f"every changed path ({n}) is a manifest path, the manifest, or a backup; rollback leaves nothing",
              f"paths changed outside the manifest set: {stray[:4]}")
    mrepo = mutant_repo(g, "mutant-stray-write", "codex_installer.py", "    ctx = Context(repo, home, dry_run, dict(extra or {}))",
                        "    ctx = Context(repo, home, dry_run, dict(extra or {}))\n"
                        "    Path(home, 'notes.txt').write_text('stray')")
    if mrepo:
        ms, _n = _subset_arm(mrepo)
        kit.check(f"{g}:mutant-stray-write", "notes.txt" in ms, "stray write to CODEX_HOME/notes.txt goes RED", f"stray-write mutant not caught: {ms[:4]}")


# --------------------------------------------------------------------------- ps1 end to end

def gate_ps1():
    g = "V-HI-PS1"
    ps = shutil.which("powershell") or shutil.which("pwsh")
    if not ps:
        kit.unmeasured(g, "no powershell on PATH")
        return
    home = kit.make_temp_home()
    ch = kit.make_temp_dir("hi-codex-") / "codex"
    ch.mkdir()
    env = kit._child_env(home)

    def ps1(*flags):
        return kit.run_proc([ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(PP / "install-global.ps1"),
                             "-Host", "codex", "-CodexHome", str(ch), *flags], env, PP, 300)

    a = ps1()
    kit.check(f"{g}:apply", a.rc == 0, "-Host codex -CodexHome <temp> applies, exit 0", f"ps1 apply rc={a.rc}: {a.out[-300:]} {a.err[-300:]}")
    c0 = ps1("-Check")
    kit.check(f"{g}:check-clean", c0.rc == 0 and "--check" in c0.out and "Invoking:" in c0.out,
              "-Check forwards --check and returns 0 on a clean home", f"-Check clean rc={c0.rc}: {c0.out[-300:]}")
    rel = f"skills/{tracer_skill()}/SKILL.md"
    orig = (ch / rel).read_bytes()
    (ch / rel).write_bytes(orig + b"\nhand edit\n")
    c1 = ps1("-Check")
    kit.check(f"{g}:check-drift", c1.rc == 1, "-Check returns 1 on a drifted home (exit code propagated)", f"-Check drifted rc={c1.rc}: {c1.out[-300:]}")
    rp = ps1("-Repair")
    kit.check(f"{g}:repair", rp.rc == 0 and "--repair" in rp.out and (ch / rel).read_bytes() == orig, "-Repair forwards --repair and restores the file",
              f"-Repair rc={rp.rc}: {rp.out[-300:]}")
    rb = ps1("-Rollback")
    kit.check(f"{g}:rollback", rb.rc == 0 and "--rollback" in rb.out and not (ch / "skills").exists(), "-Rollback forwards --rollback and removes what the installer created",
              f"-Rollback rc={rb.rc}: {rb.out[-300:]}")


GATES = {
    "V-HI-MANIFEST": gate_manifest,
    "V-HI-IDEMPOTENT": gate_idempotent,
    "V-HI-ROLLBACK": gate_rollback,
    "V-HI-DRIFT": gate_drift,
    "V-HI-ATOMIC": gate_atomic,
    "V-HI-CONFIGBLOCK": gate_configblock,
    "V-HI-AUTHGUARD": gate_authguard,
    "V-HI-NOCLAUDEWRITE": gate_noclaudewrite,
    "V-HI-SUBSET": gate_subset,
    "V-HI-PS1": gate_ps1,
}
