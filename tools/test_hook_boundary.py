#!/usr/bin/env python3
"""V-HOOK gates -- the process boundary CDIO enforcement actually crosses.

Every existing CDIO gate calls `design_gate()` in-process. That proves the gate
computes the right verdict; it proves NOTHING about the thing the product does,
which is: the harness spawns `node cdio_visual_advisory.js`, that spawns
`python design_gate.py --json`, and the FIRST process turns the SECOND process's
stdout into a `permissionDecision`. Three processes, two serialisation hops, and
until this file nothing had ever run them together.

The in-process suites cannot see any of: argv construction, the interpreter the
hook resolves, the working directory, JSON round-tripping, a BOM on either hop,
stdout/stderr separation, the exit-code convention (the hook ALWAYS exits 0 and
carries its refusal in the payload), or the `.git`-bounded upward walk that finds
the DESIGN.md in the first place. A regression in any of them leaves every
existing suite green and the enforcement silently absent.

WHAT THIS FILE DOES NOT PROVE. It drives the hook as the harness drives it, but
it is not the harness: it does not prove the harness HONOURS a returned
`permissionDecision: deny`, only that the hook emits one. That last hop is the
harness's own contract. `V-HOOK-TRIGGER-REGISTERED` covers the other end -- that
something is wired to invoke this hook at all -- and between them the chain is
attributable end to end except for that single harness-internal step, which is
named here rather than quietly claimed.

The subject is the WORKING-TREE hook, which is what actually runs. At the time of
writing that file also carries uncommitted work from another session; these gates
assert only behaviour this repo's committed contract defines.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.liveness.reachability import (  # noqa: E402
    live_root,
    registration_sites,
)

PP_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(PP_ROOT, "hooks", "cdio_visual_advisory.js")
STATE_DIR = os.path.join(os.path.expanduser("~"), ".claude", "state", "cdio")

_passes = 0
_fails = 0
# Unique per run so the hook's 15-minute advisory throttle can never make a gate
# depend on whether this suite ran recently. A throttled advisory returns `{}`,
# which is indistinguishable from "the hook declined to fire" -- the exact
# ambiguity that would let a broken hook read as a passing control.
_SESSION = f"vhookbnd{int(time.time() * 1000) % 100000000}"


def _ok(gate: str, evidence: str) -> None:
    global _passes
    _passes += 1
    print(f"  [PASS] {gate}: {evidence}")


def _fail(gate: str, diagnostic: str) -> None:
    global _fails
    _fails += 1
    print(f"  [FAIL] {gate}: {diagnostic}")


def _node() -> str:
    found = shutil.which("node")
    if found:
        return found
    fallback = r"C:\Program Files\nodejs\node.exe"
    return fallback if os.path.isfile(fallback) else "node"


def _run_hook(payload: dict, env_extra: dict | None = None):
    """Drive the hook exactly as the harness does: JSON on stdin, JSON on stdout.

    Returns (parsed_dict_or_None, exit_code, raw_stdout).
    """
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(
        [_node(), HOOK],
        input=json.dumps(payload),
        capture_output=True, text=True, timeout=60,
        cwd=PP_ROOT, env=env,
    )
    try:
        parsed = json.loads(proc.stdout) if proc.stdout.strip() else None
    except json.JSONDecodeError:
        parsed = None
    return parsed, proc.returncode, proc.stdout


def _decision(parsed) -> str:
    if not isinstance(parsed, dict):
        return ""
    return str(parsed.get("hookSpecificOutput", {}).get("permissionDecision", ""))


def _context(parsed) -> str:
    if not isinstance(parsed, dict):
        return ""
    return str(parsed.get("hookSpecificOutput", {}).get("additionalContext", ""))


def _write(directory: str, name: str, body: str) -> str:
    path = os.path.join(directory, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(body)
    return path


SLOP_DESIGN = """---
name: SlopProject
colors:
  accent: "#8b5cf6"
  neutral: "#ffffff"
typography:
  h1:
    fontFamily: Roboto
---
No declared family, inherited fonts, purple on white.
"""

CLEAN_DESIGN = """---
name: CleanProject
aesthetic_family: F1
colors:
  accent: "#5e6ad2"
  neutral: "#ffffff"
typography:
  body-md:
    fontFamily: Inter
---
Editorial Minimalism; Inter is deliberate here.
"""

REVISE_DESIGN = """---
name: ContradictoryProject
aesthetic_family: F3
colors:
  accent: "#2d6cdf"
  neutral: "#ffffff"
typography:
  body-md:
    fontFamily: Charter
experience:
  trust_posture: critical
  celebration_policy: milestones_only
  waiting: optimistic
  error_posture: terse
  feedback_latency_ms: 2000
  progress_threshold_ms: 500
---
Three independent contract contradictions, no floor breach.
"""


def _surface_payload(surface: str) -> dict:
    """One session id PER FIXTURE, derived from its project directory.

    A single shared session id silently broke this suite. The hook's throttle key
    is sanitised and then TRUNCATED to 32 characters, and every fixture lives under
    one long temp path, so `.../tmpoyp0_oft/cleanproj.tsx` and
    `.../tmpoyp0_oft/reviseproj.tsx` both reduce to `CUsersUserAppDataLocalTemptmpoyp`
    -- the part that distinguishes them falls off the end. The second case was
    therefore throttled by the first and the hook returned `{}` without ever running
    the gate, while the assertion "not denied" passed.

    An action that never happened and an action correctly declined leave identical
    evidence, so the fix is to make the two distinguishable at the source: the
    session id is not truncated, and each project directory yields its own.
    """
    case = os.path.basename(os.path.dirname(surface))
    return {"tool_name": "Write",
            "tool_input": {"file_path": surface, "content": "export const X = 1;"},
            "session_id": f"{_SESSION}{case}"}


def gate_block_denies(tmp: str) -> None:
    """THE claim the previous session left open: a BLOCK becomes a real deny."""
    project = os.path.join(tmp, "blockproj")
    os.makedirs(os.path.join(project, ".git"), exist_ok=True)
    _write(project, "DESIGN.md", SLOP_DESIGN)
    surface = _write(project, "hero.tsx", "export const Hero = () => null;\n")

    parsed, code, raw = _run_hook(_surface_payload(surface))
    decision = _decision(parsed)
    reason = str(parsed.get("hookSpecificOutput", {}).get("permissionDecisionReason", "")
                 if isinstance(parsed, dict) else "")

    # The surface basename is required as well as the verdict: "BLOCK appears in
    # the reason" does not establish that THIS fixture's document produced the
    # judgment, and a gate that had judged some other file found by the upward walk
    # would satisfy the weaker assertion.
    if decision == "deny" and code == 0 and "BLOCK" in reason \
            and os.path.basename(surface) in reason:
        _ok("V-HOOK-BLOCK-DENIES",
            f"node->python->deny across the real boundary; exit {code} (the refusal "
            f"rides in the payload, never the exit code); the reason names both the "
            f"verdict and this fixture's own surface")
    else:
        _fail("V-HOOK-BLOCK-DENIES",
              f"a BLOCKing DESIGN.md must deny at the hook boundary; got "
              f"decision={decision!r} exit={code} raw={raw[:200]!r}")


def gate_approve_allows(tmp: str) -> None:
    """Negative control. Without it, a hook that denied EVERYTHING would pass the
    gate above and read as working enforcement."""
    project = os.path.join(tmp, "cleanproj")
    os.makedirs(os.path.join(project, ".git"), exist_ok=True)
    _write(project, "DESIGN.md", CLEAN_DESIGN)
    surface = _write(project, "hero.tsx", "export const Hero = () => null;\n")

    parsed, code, raw = _run_hook(_surface_payload(surface))
    decision = _decision(parsed)
    context = _context(parsed)
    # "Not denied" alone is satisfied by `{}` -- which is equally what a throttled
    # hook, a crashed gate, and a hook that never located the DESIGN.md all return.
    # So require the hook to SAY what it judged and to name THIS fixture's own
    # document: that payload is only producible by a gate that actually ran, on the
    # right file.
    if decision != "deny" and code == 0 and "APPROVE" in context \
            and os.path.dirname(surface) in context:
        _ok("V-HOOK-APPROVE-ALLOWS",
            "a conforming design system is not denied, and the hook reports APPROVE "
            "against this fixture's own DESIGN.md -- evidence the gate RAN, not "
            "merely that nothing was refused")
    else:
        _fail("V-HOOK-APPROVE-ALLOWS",
              f"a clean DESIGN.md must not be denied AND must be judged; got "
              f"decision={decision!r} exit={code} context={context[:160]!r}")


def gate_revise_does_not_deny(tmp: str) -> None:
    """REVISE became reachable today. Only BLOCK may refuse a write.

    Making a verdict reachable is exactly the moment to check it did not become a
    new way to refuse: the hook branches on the verdict STRING, so a newly
    producible value lands in whichever branch happens to catch it.
    """
    project = os.path.join(tmp, "reviseproj")
    os.makedirs(os.path.join(project, ".git"), exist_ok=True)
    _write(project, "DESIGN.md", REVISE_DESIGN)
    surface = _write(project, "dashboard.tsx", "export const D = () => null;\n")

    parsed, code, raw = _run_hook(_surface_payload(surface))
    decision = _decision(parsed)
    context = _context(parsed)
    # Same requirement as the APPROVE control, and not hypothetical here: this exact
    # gate passed against a `{}` produced by the throttle-key collision, so it was
    # asserting about a hook that had never run the gate at all.
    if decision != "deny" and code == 0 and "REVISE" in context:
        _ok("V-HOOK-REVISE-DOES-NOT-DENY",
            "the hook REPORTS REVISE and does not refuse -- making the verdict "
            "reachable did not widen what the gate may block")
    else:
        _fail("V-HOOK-REVISE-DOES-NOT-DENY",
              f"REVISE must be surfaced and must not deny; got decision={decision!r} "
              f"exit={code} context={context[:160]!r}")


def gate_non_surface_inert(tmp: str) -> None:
    """A non-visual write must not even reach the gate."""
    project = os.path.join(tmp, "inertproj")
    os.makedirs(os.path.join(project, ".git"), exist_ok=True)
    _write(project, "DESIGN.md", SLOP_DESIGN)
    surface = _write(project, "util.py", "x = 1\n")

    parsed, code, raw = _run_hook(_surface_payload(surface))
    if parsed == {} and code == 0:
        _ok("V-HOOK-NON-SURFACE-INERT",
            "a .py write beside a BLOCKing DESIGN.md returns exactly {} -- the hook "
            "is scoped, not universal")
    else:
        _fail("V-HOOK-NON-SURFACE-INERT",
              f"non-surface write must be inert; got {raw[:200]!r} exit={code}")


def gate_unavailable_fails_open(tmp: str) -> None:
    """Infrastructure failure must not become a refusal -- nor a crash.

    Driven by pointing PP_PYTHON at a REAL executable that is not python, which
    is the honest shape of the failure: `spawnSync` succeeds, the child writes
    something that is not the gate's JSON, and the hook has to decide what an
    unreadable answer means. Pointing it at a nonexistent path would NOT drive
    this branch at all -- the hook's resolver tests the override with existsSync
    and silently falls back to a working interpreter, so that fixture would have
    measured the healthy path while appearing to measure the broken one.
    """
    project = os.path.join(tmp, "brokenproj")
    os.makedirs(os.path.join(project, ".git"), exist_ok=True)
    _write(project, "DESIGN.md", SLOP_DESIGN)
    surface = _write(project, "hero.tsx", "export const Hero = () => null;\n")

    parsed, code, raw = _run_hook(_surface_payload(surface),
                                  env_extra={"PP_PYTHON": _node()})
    decision = _decision(parsed)
    if decision != "deny" and code == 0 and parsed is not None:
        _ok("V-HOOK-GATE-UNAVAILABLE-FAILS-OPEN",
            "an unusable interpreter yields valid JSON, exit 0 and no refusal -- a "
            "broken gate stands down instead of blocking real work")
    else:
        _fail("V-HOOK-GATE-UNAVAILABLE-FAILS-OPEN",
              f"a broken gate must fail open, not deny or crash; got "
              f"decision={decision!r} exit={code} raw={raw[:200]!r}")


# --- The trust root -------------------------------------------------------- #
# Everything above proves the hook behaves once something runs it. This asks the
# other half -- whether anything DOES -- and it is where the recursion stops.
# A registration is an ordinary line in an ordinary file that can be read
# directly, so there is no checker-of-the-checker regress here: the chain
# terminates at an artifact, not at another gate.

_DISPATCH_EVENT_RE = re.compile(r"--event=([A-Za-z0-9\-]+)")
_JS_REF_RE = re.compile(r"([A-Za-z0-9_\-./\\]+\.js)")


def _chain_members(text: str, chain: str) -> set[str]:
    """Basenames named inside one CHAIN_MAP entry, by bracket matching."""
    match = re.search(r"['\"]" + re.escape(chain) + r"['\"]\s*:\s*\[", text)
    if not match:
        return set()
    depth, index = 0, match.end() - 1
    while index < len(text):
        if text[index] == "[":
            depth += 1
        elif text[index] == "]":
            depth -= 1
            if depth == 0:
                break
        index += 1
    body = text[match.end():index]
    return {r.replace("\\", "/").rsplit("/", 1)[-1] for r in _JS_REF_RE.findall(body)}


def double_invocations(settings: dict, dispatcher_text: str) -> list[str]:
    """Scripts reachable TWICE for one tool: directly from settings AND via a chain.

    Accumulates PER TOOL, not per settings entry.

    Grouping by entry reported a clean bill against a duplicate measured by hand
    minutes earlier: the two registrations of the CDIO hook live in TWO SEPARATE
    entries that happen to share one matcher, so the intersection inside either
    entry alone is necessarily empty. An instrument whose grouping key is finer
    than the effect it measures can only ever return "clean".

    Splitting the matcher into individual tool names rather than comparing matcher
    STRINGS is that correction one step further: "Write" and "Write|Edit" are
    different strings that both fire on a Write, so string equality would still
    under-report. Per tool, the question is exactly the question -- when the harness
    runs tool T, is this script reached twice.
    """
    per_tool: dict[str, dict[str, set]] = {}
    for entry in settings.get("hooks", {}).get("PreToolUse", []):
        tools = [t.strip() for t in str(entry.get("matcher", "*")).split("|")
                 if t.strip()] or ["*"]
        for hook in entry.get("hooks", []):
            command = " ".join([str(hook.get("command") or ""), *map(str, hook.get("args") or [])])
            refs = {r.replace("\\", "/").rsplit("/", 1)[-1]
                    for r in _JS_REF_RE.findall(command)}
            event = _DISPATCH_EVENT_RE.search(command)
            for tool in tools:
                slot = per_tool.setdefault(tool, {"direct": set(),
                                                  "reachable": set()})
                if event:
                    slot["reachable"] |= _chain_members(dispatcher_text,
                                                        event.group(1))
                else:
                    slot["direct"] |= refs
    found = []
    for tool, slot in sorted(per_tool.items()):
        for name in sorted(slot["direct"] & slot["reachable"]):
            found.append(f"{name} on tool {tool}")
    return found


_SYNTH_DISPATCH = """
const CHAIN_MAP = {
  'PreToolUse-Edit-chain': [
    { exe: NODE, script: './alpha.js' },
    { exe: NODE, script: '../pack/hooks/beta.js', block: true },
  ],
  'PreToolUse-Read-chain': [
    { exe: NODE, script: './gamma.js' },
  ],
};
"""


def _synth_settings(direct_script: str) -> dict:
    return {"hooks": {"PreToolUse": [
        {"matcher": "Write|Edit",
         "hooks": [{"command": '"node" "/x/hooks/hook-dispatcher.js" '
                               '--event=PreToolUse-Edit-chain'}]},
        {"matcher": "Write|Edit",
         "hooks": [{"command": f'"node" "/x/hooks/{direct_script}"'}]},
    ]}}


def gate_registry_detector_works() -> None:
    """Positive control for the duplicate branch, on a SYNTHETIC registry.

    The duplicate check returned a false clean bill once during its own
    development, and an empty result is exactly what a broken parser produces --
    so a green from it means nothing without a case that MUST come back non-empty.

    Synthetic on purpose. Pinning this to the real duplicate in settings.json would
    give the drill an interest in that duplicate surviving: the moment the Owner
    removes it, the control would pass vacuously at precisely the moment it stopped
    proving anything. A planted registry keeps working after the estate is clean and
    still exercises the real predicates.
    """
    planted = double_invocations(_synth_settings("beta.js"), _SYNTH_DISPATCH)
    clean = double_invocations(_synth_settings("delta.js"), _SYNTH_DISPATCH)
    # A script belonging to a DIFFERENT chain must not count: gamma is in the Read
    # chain, so a Write-matcher direct registration of it is one invocation, not two.
    cross = double_invocations(_synth_settings("gamma.js"), _SYNTH_DISPATCH)

    want = {"beta.js on tool Edit", "beta.js on tool Write"}
    if set(planted) == want and clean == [] and cross == []:
        _ok("V-HOOK-REGISTRY-DETECTOR-WORKS",
            "planted duplicate found on both tools; an unrelated direct script and a "
            "script from a DIFFERENT chain both report clean -- the detector "
            "discriminates rather than always answering")
    else:
        _fail("V-HOOK-REGISTRY-DETECTOR-WORKS",
              f"planted={sorted(planted)} (want {sorted(want)}) "
              f"clean={clean} cross-chain={cross}")


def gate_trigger_registered() -> None:
    """Is CDIO enforcement wired to anything, and wired exactly once per matcher?

    Absence is the severe case and it is the one this asserts hard: a gate with no
    registration is not weak enforcement, it is no enforcement, while every
    in-process suite stays green. Duplication is REPORTED, not failed -- the fix
    lives in ~/.claude/settings.json, which is Owner-owned (HR-001), and a gate
    that is red on arrival for a file it may not edit is the shape that gets
    switched off within a week.
    """
    hook_name = os.path.basename(HOOK)
    sites = registration_sites(Path(PP_ROOT))
    where = sites.get(hook_name, [])

    if not where:
        _fail("V-HOOK-TRIGGER-REGISTERED",
              f"{hook_name} is named by NO registration surface -- the CDIO design "
              f"gate cannot be reached automatically, and no in-process suite can "
              f"see that")
        return

    settings_path = live_root() / "settings.json"
    dispatcher_path = live_root() / "hooks" / "hook-dispatcher.js"
    doubles = []
    try:
        settings = json.loads(settings_path.read_text(encoding="utf-8-sig"))
        dispatcher_text = dispatcher_path.read_text(encoding="utf-8-sig")
        doubles = double_invocations(settings, dispatcher_text)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        # An unreadable registration surface is NOT a clean bill. Say which of the
        # two questions went unanswered rather than reporting the silence as "no
        # duplicates found".
        _ok("V-HOOK-TRIGGER-REGISTERED",
            f"registered on {len(where)} surface(s): {', '.join(sorted(set(where)))}; "
            f"duplicate-invocation check UNEVALUATED ({exc})")
        return

    mine = [d for d in doubles if d.startswith(hook_name)]
    if mine:
        _ok("V-HOOK-TRIGGER-REGISTERED",
            f"registered on {len(where)} surface(s): {', '.join(sorted(set(where)))}. "
            f"REPORTED, not failed -- DOUBLE INVOCATION: {'; '.join(mine)}. The hook "
            f"runs twice per matching write, spawning design_gate.py twice. The fix "
            f"is Owner-side in ~/.claude/settings.json (HR-001): remove the standalone "
            f"entry, keep the dispatcher chain, which carries block:true and the "
            f"larger timeout budget")
    else:
        _ok("V-HOOK-TRIGGER-REGISTERED",
            f"registered on {len(where)} surface(s): {', '.join(sorted(set(where)))}; "
            f"no matcher reaches it twice"
            + (f"; other hooks double-registered: {len(doubles)}" if doubles else ""))


def _walk(surface: str) -> str:
    """'deny', 'no-design', 'unevaluated' (gate timed out: proves nothing) or 'other'. A negative pole must read
    'no-design', never merely "not denied": a timed-out gate is not denied either."""
    parsed, _code, _raw = _run_hook(_surface_payload(surface))
    if _decision(parsed) == "deny":
        return "deny"
    ctx = _context(parsed)
    if "NOT evaluated" in ctx:
        return "unevaluated"
    return "no-design" if "has no DESIGN.md" in ctx else "other"


def gate_walk_reaches_ancestor(tmp: str) -> None:
    """B56: the walk climbs from a deep surface to the project's DESIGN.md (both poles: with and without it)."""
    proj = os.path.join(tmp, "walkanc")
    os.makedirs(os.path.join(proj, ".git"), exist_ok=True)
    _write(proj, "DESIGN.md", SLOP_DESIGN)
    deep = _write(os.path.join(proj, "src", "ui", "walkancdeep"), "card.tsx", "export const C = 1;\n")
    bare = os.path.join(tmp, "walkancnone")
    os.makedirs(os.path.join(bare, ".git"), exist_ok=True)
    none = _write(os.path.join(bare, "src", "ui", "walkancnodeep"), "card.tsx", "export const C = 1;\n")
    found, control = _walk(deep), _walk(none)
    if found == "deny" and control == "no-design":
        _ok("V-HOOK-WALK-REACHES-ANCESTOR", "a surface three folders below a BLOCKing DESIGN.md is denied; the same "
            "layout with no DESIGN.md reports no design system")
    else:
        _fail("V-HOOK-WALK-REACHES-ANCESTOR", f"deep surface -> {found}, no-DESIGN control -> {control}")


def gate_walk_stops_at_git(tmp: str) -> None:
    """B56: a .git folder is a project boundary; an outer non-repository's DESIGN.md is never used."""
    outer = os.path.join(tmp, "walkstopouter")
    _write(outer, "DESIGN.md", SLOP_DESIGN)
    inner = os.path.join(outer, "walkstopinner")
    os.makedirs(os.path.join(inner, ".git"), exist_ok=True)
    fenced = _write(inner, "hero.tsx", "export const H = 1;\n")
    unfenced = _write(os.path.join(outer, "walkstopopen"), "hero.tsx", "export const H = 1;\n")
    fenced_out, open_out = _walk(fenced), _walk(unfenced)
    if fenced_out == "no-design" and open_out == "deny":
        _ok("V-HOOK-WALK-STOPS-AT-GIT", "behind its own .git the walk finds no design system (the outer DESIGN.md is "
            "not used); the same surface without the .git is denied by it")
    else:
        _fail("V-HOOK-WALK-STOPS-AT-GIT", f"behind .git -> {fenced_out}, without .git -> {open_out}")


def gate_walk_nested_repo_promotes(tmp: str) -> None:
    """B56: a repository nested in another repository is promoted once to the enclosing one's DESIGN.md."""
    outer = os.path.join(tmp, "walknestouter")
    os.makedirs(os.path.join(outer, ".git"), exist_ok=True)
    _write(outer, "DESIGN.md", SLOP_DESIGN)
    inner = os.path.join(outer, "walknestfrontend")
    os.makedirs(os.path.join(inner, ".git"), exist_ok=True)
    out = _walk(_write(inner, "page.tsx", "export const P = 1;\n"))
    if out == "deny":
        _ok("V-HOOK-WALK-NESTED-REPO-PROMOTES", "a surface in a nested repo is judged by the enclosing repo's "
            "DESIGN.md (with V-HOOK-WALK-STOPS-AT-GIT: promotion needs an enclosing .git)")
    else:
        _fail("V-HOOK-WALK-NESTED-REPO-PROMOTES", f"nested repo surface -> {out}, expected deny")


def _cleanup_markers() -> None:
    """Remove this run's throttle markers. The hook writes them into a GLOBAL state
    directory, so a suite that left them behind would slowly fill it and, worse,
    would be writing outside its own fixture -- the non-hermetic shape this estate
    has already been bitten by."""
    try:
        for name in os.listdir(STATE_DIR):
            if _SESSION in name:
                os.remove(os.path.join(STATE_DIR, name))
    except OSError:
        pass


def main() -> int:
    print("V-HOOK gates (CDIO enforcement across the real process boundary)")
    if not os.path.isfile(HOOK):
        print(f"  [FAIL] V-HOOK-PRESENT: {HOOK} absent")
        print("HOOK_PASS=0/1  threshold=6/6")
        return 1

    try:
        with tempfile.TemporaryDirectory() as tmp:
            gate_block_denies(tmp)
            gate_approve_allows(tmp)
            gate_revise_does_not_deny(tmp)
            gate_non_surface_inert(tmp)
            gate_unavailable_fails_open(tmp)
            gate_walk_reaches_ancestor(tmp)
            gate_walk_stops_at_git(tmp)
            gate_walk_nested_repo_promotes(tmp)
        gate_registry_detector_works()
        gate_trigger_registered()
    finally:
        _cleanup_markers()

    total = _passes + _fails
    print(f"HOOK_PASS={_passes}/{total}  threshold={total}/{total}")
    return 0 if _fails == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
