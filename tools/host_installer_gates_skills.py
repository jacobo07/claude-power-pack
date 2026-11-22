#!/usr/bin/env python3
"""V-HI-SKILLS-* gates (plan 02-02): the rule-derived Codex compatibility declaration and the skills projector.

Discovered by tools/test_host_installer.py through the host_installer_gates_*.py glob.
Every gate drives its control and its mutants from both poles: a check that cannot go RED proves nothing.
Tests use temp repos and temp homes only; the real ~/.codex is never touched.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import host_installer_gate_kit as kit  # noqa: E402

PP = kit.PP
INV_REL = "tools/_inventory/skills.json"


def skills_mod():
    """The skills module of the repo under test, imported in process."""
    if str(PP) not in sys.path:
        sys.path.insert(0, str(PP))
    from modules.host_interop import skills  # noqa: WPS433
    return skills


# --------------------------------------------------------------------------- shared helpers

def declared(item: dict):
    cx = (item.get("hosts") or {}).get("codex")
    return cx if isinstance(cx, dict) else None


def declaration_mismatches(repo: Path, mod, require_dirs: bool = True) -> list:
    """Per inventory item: committed hosts.codex vs the verdict recomputed from the skill directory on disk.
    A skill with no hosts.codex key is declared 'not projected'. require_dirs=False skips items whose
    directory is absent (a temp repo only carries the skills it needs)."""
    repo = Path(repo)
    inv = json.loads((repo / INV_REL).read_text(encoding="utf-8"))
    out = []
    for it in inv["items"]:
        name = it["name"]
        d = repo / "skills" / name
        if not d.is_dir():
            if require_dirs:
                out.append(f"{name}: skill directory missing")
            continue
        comp, reason = mod.codex_compat_verdict(d)
        cx = declared(it)
        if cx is None:
            if comp:
                out.append(f"{name}: no hosts.codex declaration but the rule says compatible")
            continue
        if cx.get("compatible") is not comp:
            out.append(f"{name}: declared compatible={cx.get('compatible')!r}, recomputed {comp!r} ({reason})")
        elif cx.get("reason") != reason:
            out.append(f"{name}: declared reason {cx.get('reason')!r} != recomputed {reason!r}")
    return out


def edit_inventory(repo: Path, fn) -> None:
    p = repo / INV_REL
    data = json.loads(p.read_text(encoding="utf-8"))
    fn(data)
    p.write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="")


def first_compatible(repo: Path) -> str:
    inv = json.loads((repo / INV_REL).read_text(encoding="utf-8"))
    for it in inv["items"]:
        cx = declared(it)
        if cx and cx.get("compatible") is True:
            return it["name"]
    return ""


def write_skill(root: Path, name: str, fm_lines: str, body: str = "# T\n\nplain body\n", extra=None) -> Path:
    d = root / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_bytes(f"---\n{fm_lines}\n---\n{body}".encode("utf-8"))
    for fname in (extra or ()):
        (d / fname).write_text("x\n", encoding="utf-8")
    return d


# --------------------------------------------------------------------------- V-HI-SKILLS-DECLARATION

PARSE_OK = [
    ("plain", b"---\nname: a\ndescription: Hello plain world\n---\nB\n", ("a", "Hello plain world")),
    ("double-quoted-colon", b'---\nname: a\ndescription: "He said: hi"\n---\nB\n', ("a", "He said: hi")),
    ("single-quoted", b"---\nname: a\ndescription: 'it''s fine'\n---\nB\n", ("a", "it's fine")),
    ("folded", b"---\nname: a\ndescription: >\n  line one\n  line two\n---\nB\n", ("a", "line one line two")),
    ("folded-strip", b"---\nname: a\ndescription: >-\n  line one\n  line two\n---\nB\n", ("a", "line one line two")),
    ("literal", b"---\nname: a\ndescription: |\n  line one\n  line two\n---\nB\n", ("a", "line one\nline two")),
    ("literal-strip", b"---\nname: a\ndescription: |-\n  line one\n  line two\n---\nB\n", ("a", "line one\nline two")),
    ("extra-keys-nested", b"---\nname: a\nmetadata:\n  k: v\n  j: \"x: y\"\norigin: ECC\ndescription: D\n---\nB\n", ("a", "D")),
    ("crlf-file", b"---\r\nname: a\r\ndescription: Crlf text\r\n---\r\nB\r\n", ("a", "Crlf text")),
]
PARSE_ERR = [
    ("no-front-matter", b"just a body\n"),
    ("unterminated", b"---\nname: a\ndescription: D\nbody never closes\n"),
    ("duplicate-description", b"---\nname: a\ndescription: D\ndescription: E\n---\nB\n"),
    ("duplicate-name", b"---\nname: a\nname: b\ndescription: D\n---\nB\n"),
    ("description-no-value", b"---\nname: a\ndescription:\n---\nB\n"),
    ("missing-description", b"---\nname: a\n---\nB\n"),
    ("plain-colon-space", b"---\nname: a\ndescription: has: colon\n---\nB\n"),
    ("block-scalar-no-lines", b"---\nname: a\ndescription: >\nnext: x\n---\nB\n"),
]


def parser_arms(g: str, mod) -> None:
    for label, raw, want in PARSE_OK:
        try:
            fields, body = mod.parse_frontmatter(raw)
        except Exception as exc:
            kit.fail(f"{g}:parse-{label}", f"valid shape raised {exc!r}")
            continue
        kit.check(f"{g}:parse-{label}", (fields.get("name"), fields.get("description")) == want and body.startswith(b"B"),
                  f"parsed {want[1]!r}", f"parsed {fields!r} body={body[:10]!r}, wanted {want!r}")
    for label, raw in PARSE_ERR:
        try:
            res = mod.parse_frontmatter(raw)
        except mod.ParseError as exc:
            kit.ok(f"{g}:parse-err-{label}", f"ParseError: {exc}")
        except Exception as exc:
            kit.fail(f"{g}:parse-err-{label}", f"raised {type(exc).__name__}, not ParseError")
        else:
            kit.fail(f"{g}:parse-err-{label}", f"returned {res!r} instead of ParseError (a guess)")


def verdict_arms(g: str, mod) -> None:
    root = kit.make_temp_dir("hi-verdict-")
    d = write_skill(root, "syn-ok", "name: syn-ok\ndescription: A host neutral skill.")
    comp, reason = mod.codex_compat_verdict(d)
    kit.check(f"{g}:rule-control", comp is True, f"control skill is compatible ({reason})", f"control skill rejected: {reason}")
    cases = [
        ("sibling-file", write_skill(root, "syn-sib", "name: syn-sib\ndescription: D.", extra=["notes.txt"]), "SKILL.md"),
        ("name-mismatch", write_skill(root, "syn-nm", "name: other-name\ndescription: D."), "name"),
        ("bad-name", write_skill(root, "Bad_Name", "name: Bad_Name\ndescription: D."), "name"),
        ("angle-bracket", write_skill(root, "syn-ang", 'name: syn-ang\ndescription: "uses <tags> here"'), "angle"),
        ("long-description", write_skill(root, "syn-long", "name: syn-long\ndescription: " + "x" * 1025), "1024"),
        ("no-front-matter", None, "front matter"),
        ("marker-ask", write_skill(root, "syn-m1", "name: syn-m1\ndescription: D.", "Use the AskUserQuestion tool.\n"), "AskUserQuestion"),
        ("marker-claude-home", write_skill(root, "syn-m2", "name: syn-m2\ndescription: D.", "Read ~/.claude/notes.md first.\n"), ".claude"),
        ("marker-mcp", write_skill(root, "syn-m3", "name: syn-m3\ndescription: D.", "Call mcp__server__tool now.\n"), "mcp__"),
        ("marker-slash", write_skill(root, "syn-m4", "name: syn-m4\ndescription: D.", "Run /cpp-sdd-os to start.\n"), "/cpp-sdd-os"),
        ("marker-subagent", write_skill(root, "syn-m5", "name: syn-m5\ndescription: D.", "Set subagent_type to general.\n"), "subagent_type"),
    ]
    for label, path, needle in cases:
        if path is None:
            path = root / "syn-nofm"
            path.mkdir()
            (path / "SKILL.md").write_bytes(b"no front matter at all\n")
        comp, reason = mod.codex_compat_verdict(path)
        kit.check(f"{g}:rule-{label}", comp is False and needle in reason,
                  f"incompatible, reason names {needle!r}: {reason}", f"wrong verdict ({comp}, {reason!r}); wanted incompatible naming {needle!r}")
    # a marker inside an HTML comment is provenance, never an instruction
    d = write_skill(root, "syn-cmt", "name: syn-cmt\ndescription: D.", "<!-- copy into ~/.claude/skills -->\nplain\n")
    comp, reason = mod.codex_compat_verdict(d)
    kit.check(f"{g}:rule-html-comment", comp is True, "a marker inside an HTML comment does not make a skill incompatible",
              f"html-comment provenance wrongly rejected: {reason}")
    # a plain path that merely contains the slash-command word is not a slash command
    d = write_skill(root, "syn-path", "name: syn-path\ndescription: D.", "See modules/liveness/reachability.py for it.\n")
    comp, reason = mod.codex_compat_verdict(d)
    kit.check(f"{g}:rule-path-not-slash", comp is True, "modules/liveness/... is a path, not the /liveness command",
              f"path wrongly read as a slash command: {reason}")


def gate_declaration():
    g = "V-HI-SKILLS-DECLARATION"
    mod = skills_mod()
    parser_arms(g, mod)
    verdict_arms(g, mod)

    inv = json.loads((PP / INV_REL).read_text(encoding="utf-8"))
    items = inv["items"]
    n_dirs = len([p for p in (PP / "skills").iterdir() if p.is_dir() and (p / "SKILL.md").is_file()])
    kit.check(f"{g}:inventory-complete", len(items) == n_dirs and all(declared(i) is not None for i in items),
              f"all {len(items)} skills carry a hosts.codex object",
              f"inventory has {len(items)} items for {n_dirs} skill dirs / an item has no hosts.codex")
    ncomp = sum(1 for i in items if declared(i) and declared(i).get("compatible") is True)
    ninc = sum(1 for i in items if declared(i) and declared(i).get("compatible") is False)
    kit.check(f"{g}:both-classes", ncomp >= 1 and ninc >= 1,
              f"both classes are present: {ncomp} compatible, {ninc} incompatible",
              f"single class only ({ncomp} compatible, {ninc} incompatible); the gate would prove nothing")
    probs = declaration_mismatches(PP, mod)
    kit.check(f"{g}:declaration-equals-recompute", not probs,
              f"all {len(items)} committed declarations equal the recomputed verdict and reason",
              f"{len(probs)} declaration(s) disagree: {probs[:3]}")

    # control: the temp repo copy is clean before any mutant touches it
    base = kit.make_temp_repo()
    kit.check(f"{g}:temp-repo-clean", not declaration_mismatches(base, mod, require_dirs=False),
              "unmutated temp repo agrees with the rule (the mutants below start from a green baseline)",
              "unmutated temp repo already disagrees")
    name = first_compatible(base)
    if not kit.check(f"{g}:has-compatible", bool(name), f"mutant target skill: {name}", "no compatible skill to mutate"):
        return

    def flip(data):
        for it in data["items"]:
            if it["name"] == name:
                it["hosts"]["codex"]["compatible"] = False
    m1 = kit.make_temp_repo()
    edit_inventory(m1, flip)
    p1 = declaration_mismatches(m1, mod, require_dirs=False)
    kit.check(f"{g}:mutant-flipped-flag", any(name in p for p in p1), "flipped compatible flag goes RED",
              "a flipped compatible flag was not detected")

    def reason_only(data):
        for it in data["items"]:
            if it["name"] == name:
                it["hosts"]["codex"]["reason"] = "hand-edited reason"
    m1b = kit.make_temp_repo()
    edit_inventory(m1b, reason_only)
    kit.check(f"{g}:mutant-edited-reason", any(name in p for p in declaration_mismatches(m1b, mod, require_dirs=False)),
              "a hand-edited reason string goes RED", "a hand-edited reason was not detected")

    m2 = kit.make_temp_repo()
    (m2 / "skills" / name / "extra.txt").write_text("sibling\n", encoding="utf-8")
    kit.check(f"{g}:mutant-sibling-file", any(name in p for p in declaration_mismatches(m2, mod, require_dirs=False)),
              "a compatible skill gaining a sibling file goes RED", "a sibling file was not detected")

    m3 = kit.make_temp_repo()
    sk = m3 / "skills" / name / "SKILL.md"
    sk.write_bytes(sk.read_bytes() + b"\nUse the AskUserQuestion tool.\n")
    kit.check(f"{g}:mutant-claude-marker", any(name in p for p in declaration_mismatches(m3, mod, require_dirs=False)),
              "a compatible skill body gaining a Claude-only marker goes RED", "a Claude-only marker was not detected")

    # a skill with no hosts.codex key is not projected (control: with the key it is)
    from modules.host_interop import codex_installer as ci
    ctl = kit.make_temp_repo()
    res = mod.plan(ci.Context(ctl, kit.make_temp_dir("hi-ch-"), True))
    kit.check(f"{g}:declared-is-projected", any(a.rel == f"skills/{name}/SKILL.md" for a in res.actions),
              "control: a declared skill is projected", "control failed: declared skill not projected")

    def drop(data):
        for it in data["items"]:
            if it["name"] == name:
                it["hosts"] = {}
    nokey = kit.make_temp_repo()
    edit_inventory(nokey, drop)
    res = mod.plan(ci.Context(nokey, kit.make_temp_dir("hi-ch-"), True))
    kit.check(f"{g}:absent-key-not-projected", not any(a.rel == f"skills/{name}/SKILL.md" for a in res.actions),
              "a skill with no hosts.codex key is not projected", "a skill with no hosts.codex key was projected")


# --------------------------------------------------------------------------- projection helpers

VALIDATOR = Path.home() / ".codex" / "skills" / ".system" / "skill-creator" / "scripts" / "quick_validate.py"
FM_RE = re.compile(rb"---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)


def codex_args(codex_home, repo, *extra):
    return ["--host", "codex", "--codex-home", codex_home, "--repo", repo, *extra]


def project(repo):
    """CLI projection of `repo` into a fresh temp codex home (child sees a temp HOME). Returns (result, codex_home)."""
    home = kit.make_temp_home()
    ch = kit.make_temp_dir("hi-codex-") / "codex"
    ch.mkdir()
    r = kit.run_cli(codex_args(ch, repo), path=kit.sanitized_path(), home=home)
    return r, ch


def validator_unavailable(home: Path):
    """None when Codex's shipped quick_validate.py can run under python -I, else the reason (UNMEASURED, never a pass)."""
    if not VALIDATOR.is_file():
        return f"{VALIDATOR} not found"
    pre = kit.run_proc([kit.PY, "-I", "-c", "import yaml"], kit._child_env(home), home, 30)
    return None if pre.rc == 0 else "PyYAML does not import under python -I; the validator cannot run"


def run_validator(skill_dir: Path, home: Path):
    """python -I quick_validate.py <dir>, cwd = the scratch parent; the validator only reads."""
    return kit.run_proc([kit.PY, "-I", "-X", "utf8", str(VALIDATOR), str(skill_dir)], kit._child_env(home), Path(skill_dir).parent, 60)


def validate_bytes(data: bytes, name: str, home: Path):
    sk = kit.make_temp_dir("hi-val-") / name
    sk.mkdir()
    (sk / "SKILL.md").write_bytes(data)
    return run_validator(sk, home)


def listing(ch: Path) -> list:
    d = Path(ch) / "skills"
    return sorted(p.name for p in d.iterdir()) if d.is_dir() else []


def declared_names(flag: bool) -> list:
    inv = json.loads((PP / INV_REL).read_text(encoding="utf-8"))
    return sorted(i["name"] for i in inv["items"] if declared(i) and declared(i).get("compatible") is flag)


# --------------------------------------------------------------------------- V-HI-SKILLS-VALID

def gate_valid():
    g = "V-HI-SKILLS-VALID"
    comp, incomp = declared_names(True), declared_names(False)
    if not kit.check(f"{g}:declared-both-classes", bool(comp) and bool(incomp),
                     f"{len(comp)} declared compatible, {len(incomp)} declared incompatible",
                     "the inventory holds a single class; the gate would prove nothing"):
        return
    home = kit.make_temp_home()
    if not kit.check(f"{g}:home-precondition", kit.home_precondition(home),
                     "child Path.home() equals the temp home", "child Path.home() is not the temp home; refusing to run"):
        return
    r, ch = project(PP)
    kit.check(f"{g}:cli-exit0", r.rc == 0, "--host codex against the real repo exits 0",
              f"exit {r.rc}: {r.out[-300:]} {r.err[-300:]}")
    kit.check(f"{g}:no-rejection-on-real-repo", "REJECTED" not in r.out,
              "no skill of the real repo is rejected at projection time",
              f"real repo produced rejections: {[ln for ln in r.out.splitlines() if ln.startswith('REJECTED')][:3]}")
    got = listing(ch)
    kit.check(f"{g}:exact-set", got == comp,
              f"projected exactly the {len(comp)} declared-compatible skills",
              f"projected set differs: missing={sorted(set(comp) - set(got))} extra={sorted(set(got) - set(comp))}")
    kit.check(f"{g}:undeclared-absent", not (set(incomp) & set(got)),
              f"none of the {len(incomp)} incompatible skills is in the home",
              f"incompatible skills present: {sorted(set(incomp) & set(got))}")
    only = all(sorted(p.name for p in (ch / "skills" / n).iterdir()) == ["SKILL.md"] for n in got)
    kit.check(f"{g}:only-skill-md", only, "every projected directory holds only SKILL.md",
              "a projected directory holds something besides SKILL.md")
    why = validator_unavailable(home)
    if why:
        kit.unmeasured(f"{g}:validator", why)
        return
    bad = []
    for n in got:
        v = run_validator(ch / "skills" / n, home)
        if v.rc != 0:
            bad.append(f"{n}: {v.out.strip()[:80]}")
    kit.check(f"{g}:validator-pass", len(got) >= 1 and not bad,
              f"python -I quick_validate.py passes for all {len(got)} projected skills",
              f"{len(bad)} projected skill(s) rejected by the validator: {bad[:3]}")
    if got:
        src = (ch / "skills" / got[0] / "SKILL.md").read_bytes()
        m = FM_RE.match(src)
        c = validate_bytes(src[m.end():] if m else b"no front matter\n", got[0], home)
        kit.check(f"{g}:validator-can-fail", c.rc != 0, "control: a skill with the front matter stripped fails the same validator",
                  "the validator accepted a skill with no front matter; the instrument cannot fail")


# --------------------------------------------------------------------------- V-HI-SKILLS-FAILCLOSED

FC_SYNTH = ("syn-valid", "syn-colon", "syn-angle", "syn-long", "syn-mismatch")


def build_failclosed_repo(mutate=None) -> Path:
    """Temp repo + five synthetic skills, declared compatible by force so the PROJECTION-TIME checks are under test."""
    repo = kit.make_temp_repo(mutate)
    sk = repo / "skills"
    write_skill(sk, "syn-valid", "name: syn-valid\ndescription: A plain valid synthetic skill.")
    write_skill(sk, "syn-colon", 'name: syn-colon\ndescription: "Use when: the colon matters"')
    write_skill(sk, "syn-angle", 'name: syn-angle\ndescription: "uses <tags> here"')
    write_skill(sk, "syn-long", "name: syn-long\ndescription: " + "x" * 1025)
    write_skill(sk, "syn-mismatch", "name: other-name\ndescription: A mismatched name.")
    skills_mod().write_inventory(repo)

    def force(data):
        for it in data["items"]:
            if it["name"] in FC_SYNTH:
                it["hosts"] = dict(it.get("hosts") or {})
                it["hosts"]["codex"] = {"compatible": True, "reason": "forced by the gate"}
    edit_inventory(repo, force)
    return repo


def failclosed_eval(repo: Path, home: Path) -> dict:
    """Run the CLI on `repo`; per-arm booleans plus the validator verdict on every projected synthetic file."""
    r, ch = project(repo)
    out = r.out.replace("\\", "/")
    f = lambda n: ch / "skills" / n / "SKILL.md"  # noqa: E731
    arms = {"exit0": r.rc == 0, "out": out}
    arms["valid"] = f("syn-valid").is_file()
    colon_ok = False
    if f("syn-colon").is_file():
        head = (FM_RE.match(f("syn-colon").read_bytes()) or [None, b""])[1].decode("utf-8", "replace")
        colon_ok = 'description: "' in head
    arms["a"] = colon_ok
    for arm, n in (("b", "syn-angle"), ("c", "syn-long"), ("d", "syn-mismatch")):
        arms[arm] = (not f(n).is_file()) and f"REJECTED {n}:" in out
    arms["validator"] = {n: run_validator(f(n).parent, home).rc for n in FC_SYNTH if f(n).is_file()}
    arms["a"] = arms["a"] and arms["validator"].get("syn-colon") == 0
    return arms


def gate_failclosed():
    g = "V-HI-SKILLS-FAILCLOSED"
    home = kit.make_temp_home()
    why = validator_unavailable(home)
    if why:
        kit.unmeasured(f"{g}:validator", why)
        return
    base = failclosed_eval(build_failclosed_repo(), home)
    nrej = sum(1 for n in FC_SYNTH if f"REJECTED {n}:" in base["out"])
    kit.check(f"{g}:exit0", base["exit0"], "a rejection never changes the exit code (0)", "run exited non-zero")
    kit.check(f"{g}:valid-projected", base["valid"], "the valid synthetic skill is projected beside the rejected ones",
              "the valid skill was lost when its neighbours were rejected")
    kit.check(f"{g}:arm-a-colon-quoted", base["a"],
              "a description with ': ' is emitted double-quoted and passes quick_validate.py (the Phase 1 refuted case, fixed)",
              f"colon description not quoted or rejected by the validator: {base['validator']}")
    kit.check(f"{g}:arm-b-angle", base["b"], "angle-bracket description: absent from the home, REJECTED line printed",
              "angle-bracket skill was projected or not named in a REJECTED line")
    kit.check(f"{g}:arm-c-length", base["c"], "description over 1024 chars: absent, REJECTED line printed",
              "over-length skill was projected or not named in a REJECTED line")
    kit.check(f"{g}:arm-d-name", base["d"], "name differing from its directory: absent, REJECTED line printed",
              "mismatched-name skill was projected or not named in a REJECTED line")
    print(f"  [INFO] {g}: validated {len([v for v in base['validator'].values() if v == 0])} fixture skills, rejected {nrej} in the fixture")

    mutants = [
        ("unquoted", "a", "syn-colon",
         "description: {json.dumps(fields['description'], ensure_ascii=False)}", "description: {fields['description']}"),
        ("angle-check-removed", "b", "syn-angle", 'if "<" in desc or ">" in desc:', "if False:"),
        ("length-check-removed", "c", "syn-long", "if len(desc) > MAX_DESC:", "if False:"),
    ]
    for label, arm, target, old, new in mutants:
        try:
            repo = build_failclosed_repo({"skills.py": (old, new)})
        except kit.MutantNotApplicable as exc:
            kit.fail(f"{g}:mutant-{label}", f"mutant not applicable: {exc}")
            continue
        m = failclosed_eval(repo, home)
        # the validator itself must reject what the mutant let through, so the RED is about the real defect
        vrc = m["validator"].get(target)
        kit.check(f"{g}:mutant-{label}", (not m[arm]) and vrc is not None and vrc != 0,
                  f"mutant goes RED on arm {arm}: the projected {target} is rejected by quick_validate.py (rc {vrc})",
                  f"mutant not caught on arm {arm}: arm_ok={m[arm]} validator_rc={vrc}")


# --------------------------------------------------------------------------- V-HI-SKILLS-UPDATE

def tree_hashes(ch: Path) -> dict:
    return {k: v for k, v in kit.tree_snapshot(ch).items() if v != "<dir>"}


def update_arms(repo: Path) -> dict:
    """Two CLI projections of `repo`: determinism, BOM, carriage-return and single-source body arms."""
    r1, c1 = project(repo)
    r2, c2 = project(repo)
    t1, t2 = tree_hashes(c1), tree_hashes(c2)
    arms = {"runs": r1.rc == 0 and r2.rc == 0 and bool(t1), "files": len(t1)}
    arms["deterministic"] = t1 == t2
    names = listing(c1)
    arms["bom"] = all(not (c1 / "skills" / n / "SKILL.md").read_bytes().startswith(b"\xef\xbb\xbf") for n in names)
    cr = body = True
    for n in names:
        got = (c1 / "skills" / n / "SKILL.md").read_bytes()
        src = (Path(repo) / "skills" / n / "SKILL.md").read_bytes()
        if got.count(b"\r") > src.count(b"\r"):
            cr = False
        gm, sm = FM_RE.match(got), FM_RE.match(src)
        if not (gm and sm and hashlib.sha256(got[gm.end():]).digest() == hashlib.sha256(src[sm.end():]).digest()):
            body = False
    arms["no_cr_gain"], arms["body_equals_source"] = cr, body
    return arms


UPDATE_MUTANTS = (
    ("timestamp", ["deterministic", "body_equals_source"], 'return head.encode("utf-8") + body',
     'return head.encode("utf-8") + body + str(__import__("time").time_ns()).encode()'),
    ("line-endings", ["no_cr_gain"], 'return head.encode("utf-8") + body',
     'return (head.encode("utf-8") + body).replace(b"\\n", b"\\r\\n")'),
)


def tracked_projection_paths(paths) -> list:
    """Tracked paths that would be a committed derived Codex copy (a codex home's skills tree)."""
    rx = re.compile(r"(^|/)\.?codex[^/]*/skills/")
    return [p for p in paths if rx.search(p.replace("\\", "/"))]


def git_ls_files():
    for exe in (shutil.which("git"), r"C:\Program Files\Git\cmd\git.exe"):
        if exe and Path(exe).is_file():
            r = subprocess.run([exe, "-C", str(PP), "ls-files"], capture_output=True, timeout=60)
            if r.returncode == 0:
                return r.stdout.decode("utf-8", "replace").splitlines()
    return None


def gate_update():
    g = "V-HI-SKILLS-UPDATE"
    real = update_arms(PP)
    kit.check(f"{g}:runs", real["runs"], f"two real-repo projections each wrote files ({real['files']} files)",
              "a projection run failed or wrote nothing")
    kit.check(f"{g}:deterministic", real["deterministic"], "two projections are byte-identical as a file tree (paths + sha256)",
              "two projections of the same repo differ")
    kit.check(f"{g}:bom-free", real["bom"], "no projected file starts with a byte order mark", "a projected file has a BOM")
    kit.check(f"{g}:no-cr-gain", real["no_cr_gain"], "no projected file gained a carriage return the source lacked",
              "a projected file gained a carriage return")
    kit.check(f"{g}:body-equals-source", real["body_equals_source"],
              "projected body sha256 equals the source body sha256 for every skill (R4: one source)",
              "a projected body differs from its source body")

    ctl = update_arms(kit.make_temp_repo())
    kit.check(f"{g}:temp-repo-clean", all(ctl[k] for k in ("runs", "deterministic", "bom", "no_cr_gain", "body_equals_source")),
              "unmutated temp repo is green on every arm (the mutants start from green)", f"temp repo control not green: {ctl}")
    for label, arms_red, old, new in UPDATE_MUTANTS:
        try:
            m = update_arms(kit.make_temp_repo({"skills.py": (old, new)}))
        except kit.MutantNotApplicable as exc:
            kit.fail(f"{g}:mutant-{label}", f"mutant not applicable: {exc}")
            continue
        kit.check(f"{g}:mutant-{label}", all(not m[a] for a in arms_red),
                  f"{label} mutant goes RED on {', '.join(arms_red)}", f"{label} mutant not caught: {m}")

    # update path: changed source + rebuilt inventory changes the projection, nothing else
    repo = kit.make_temp_repo()
    name = first_compatible(repo)
    r0, home0 = project(repo)
    old = (home0 / "skills" / name / "SKILL.md").read_bytes()
    src_path = repo / "skills" / name / "SKILL.md"
    src_path.write_bytes(src_path.read_bytes() + b"\nAn added update line.\n")
    skills_mod().write_inventory(repo)
    r1, home1 = project(repo)
    new = (home1 / "skills" / name / "SKILL.md").read_bytes()
    sm = FM_RE.match(src_path.read_bytes())
    nm = FM_RE.match(new)
    others = [n for n in listing(home0) if n != name]
    same_others = all((home0 / "skills" / n / "SKILL.md").read_bytes() == (home1 / "skills" / n / "SKILL.md").read_bytes()
                      for n in others)
    kit.check(f"{g}:update-path", bool(sm and nm) and new[nm.end():] == src_path.read_bytes()[sm.end():] and new != old and same_others,
              f"changed source + rebuilt inventory: {name} projects the new body, the other {len(others)} skills are unchanged",
              f"update path wrong: body_new={bool(sm and nm) and new[nm.end():] == src_path.read_bytes()[sm.end():]} changed={new != old} others_same={same_others}")

    # stale guard: change the body WITHOUT rebuilding the inventory
    repo = kit.make_temp_repo()
    name = first_compatible(repo)
    sp = repo / "skills" / name / "SKILL.md"
    sp.write_bytes(sp.read_bytes() + b"\nA stale edit.\n")
    r, ch = project(repo)
    got = listing(ch)
    out = r.out.replace("\\", "/")
    rej = [ln for ln in out.splitlines() if ln.startswith(f"REJECTED {name}:")]
    want_others = [n for n in declared_names(True) if n != name]
    kit.check(f"{g}:stale-guard", r.rc == 0 and len(rej) == 1 and "stale" in rej[0].lower() and name not in got and got == want_others,
              f"stale inventory rejects only {name} (REJECTED line names it); the other {len(want_others)} skills still project",
              f"stale guard wrong: rc={r.rc} rejected={rej} projected={got} want={want_others}")
    try:
        mrepo = kit.make_temp_repo({"skills.py": ("if item.get(\"sha256\") != _lf_sha256(raw):  # STALE-CHECK",
                                                  "if False:  # STALE-CHECK")})
    except kit.MutantNotApplicable as exc:
        kit.fail(f"{g}:mutant-no-stale-check", f"mutant not applicable: {exc}")
    else:
        mname = first_compatible(mrepo)
        mp = mrepo / "skills" / mname / "SKILL.md"
        mp.write_bytes(mp.read_bytes() + b"\nA stale edit.\n")
        mr, mch = project(mrepo)
        kit.check(f"{g}:mutant-no-stale-check", mname in listing(mch),
                  "no-stale-check mutant projects the stale skill, the stale-guard arm reports RED",
                  "no-stale-check mutant was not caught")

    # R4: the repo never holds the derived copy
    tracked = git_ls_files()
    if tracked is None:
        kit.unmeasured(f"{g}:no-tracked-projection", "git not available")
    else:
        kit.check(f"{g}:no-tracked-projection", not tracked_projection_paths(tracked),
                  f"git ls-files lists {len(tracked)} paths, none under a codex skills projection",
                  f"derived copy tracked: {tracked_projection_paths(tracked)[:3]}")
    kit.check(f"{g}:tracked-predicate-can-fail",
              tracked_projection_paths([".codex/skills/x/SKILL.md", "skills/x/SKILL.md"]) == [".codex/skills/x/SKILL.md"],
              "control: the tracked-copy predicate flags a .codex/skills path and spares the repo skills tree",
              "tracked-copy predicate cannot tell a projection from a source skill")


GATES = {
    "V-HI-SKILLS-DECLARATION": gate_declaration,
    "V-HI-SKILLS-VALID": gate_valid,
    "V-HI-SKILLS-FAILCLOSED": gate_failclosed,
    "V-HI-SKILLS-UPDATE": gate_update,
}
