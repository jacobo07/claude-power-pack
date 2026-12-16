#!/usr/bin/env python3
"""activation.py -- intent + changed-surface activation over the Applicability Engine (ACT-ROUTE-01..02).

EXTENDS applicability.py; it does not route on its own. `applicability.evaluate` stays the only
decision engine. This module (1) turns an intent and a changed-surface set into extra trigger
evidence for the mission text, (2) decides WHEN to re-evaluate (material diffs only), and
(3) guards the loop: abstention, dedupe, recursion.

Stdlib-only. Fail-open: any error yields an abstention, never a crash or a block.
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

_PP_ROOT = Path(__file__).resolve().parents[2]
if str(_PP_ROOT) not in sys.path:
    sys.path.insert(0, str(_PP_ROOT))

from modules.capability_runtime.applicability import (  # noqa: E402
    MissionContext, Verdict, _hits, compile_stack,
)

SURFACES_PATH = _PP_ROOT / "vault" / "capability_runtime" / "surfaces.json"
DEPTH_ENV = "CPP_ACTIVATION_DEPTH"      # set by a spawned agent; any value >= 1 is a nested call
MAX_EVALS_PER_SESSION = 20              # hard ceiling against evaluation storms
MIN_PROMPT_WORDS = 3                    # below this with no intent/surface the router abstains


@dataclass
class ActivationState:
    """Per-session memory. Plain dict-serialisable so a hook can persist it."""
    seen_fingerprint: str = ""
    emitted: list = field(default_factory=list)
    evals: int = 0

    def to_dict(self) -> dict:
        return {"seen_fingerprint": self.seen_fingerprint, "emitted": sorted(self.emitted), "evals": self.evals}

    @classmethod
    def from_dict(cls, d) -> "ActivationState":
        d = d if isinstance(d, dict) else {}
        return cls(str(d.get("seen_fingerprint", "")), list(d.get("emitted", [])), int(d.get("evals", 0) or 0))


@dataclass
class Decision:
    action: str                 # "activate" | "abstain" | "unchanged"
    reason: str
    new: list = field(default_factory=list)       # capability ids newly surfaced this call
    active: list = field(default_factory=list)    # full active set after this call
    intents: list = field(default_factory=list)
    surfaces: list = field(default_factory=list)  # capability ids reached by changed surface
    fingerprint: str = ""


def load_surfaces(path: Path | None = None) -> dict:
    try:
        return json.loads((path or SURFACES_PATH).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 -- missing/corrupt map means no surface evidence, never a crash
        return {"intents": {}, "capabilities": {}}


def mask_ignored(prompt: str, smap: dict) -> str:
    """Remove ignore_phrases (names that contain an intent word, e.g. the GEO-audit repo) before
    any matching, case-insensitively. The rest of the prompt still decides."""
    for p in smap.get("ignore_phrases") or []:
        p = str(p).strip()
        if p:
            prompt = re.sub(r"(?<!\w)" + re.escape(p) + r"(?!\w)", " ", prompt, flags=re.IGNORECASE)
    return prompt


def hints_for(cap_ids, smap: dict) -> dict:
    caps = smap.get("capabilities") or {}
    return {c: caps[c]["hint"] for c in cap_ids if isinstance(caps.get(c), dict) and caps[c].get("hint")}


def classify_intents(prompt: str, smap: dict) -> list:
    """Intent names whose phrases appear in the prompt (word-edge anchored, same matcher as the engine)."""
    return sorted(i for i, phrases in (smap.get("intents") or {}).items() if _hits(prompt, phrases))


def _glob_to_re(g: str) -> "re.Pattern":
    out, i = "", 0
    while i < len(g):
        if g.startswith("**/", i):
            out += "(?:.*/)?"; i += 3
        elif g.startswith("**", i):
            out += ".*"; i += 2
        elif g[i] == "*":
            out += "[^/]*"; i += 1
        elif g[i] == "?":
            out += "[^/]"; i += 1
        else:
            out += re.escape(g[i]); i += 1
    return re.compile("^" + out + "$")


def surface_hits(paths, smap: dict) -> dict:
    """capability id -> sorted matching paths."""
    out: dict = {}
    norm = [str(p).replace("\\", "/").lstrip("./") for p in (paths or []) if str(p).strip()]
    for cid, rule in (smap.get("capabilities") or {}).items():
        rx = [_glob_to_re(g) for g in rule.get("surfaces", [])]
        m = sorted(p for p in norm if any(r.match(p) for r in rx))
        if m:
            out[cid] = m
    return out


def fingerprint(intents, reached: dict, phrase_hit=()) -> str:
    """Material-change key: the intent set, WHICH capabilities' surfaces are touched, and which
    owned capabilities' own phrases appear. Editing another line of an already-touched file, or
    touching a second file of the same surface, is not material and leaves this unchanged."""
    blob = json.dumps({"i": sorted(intents), "c": sorted(reached), "p": sorted(phrase_hit)},
                      sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def _with_triggers(c, trigs):
    import dataclasses
    return dataclasses.replace(c, triggers=list(trigs))


def _nested() -> bool:
    try:
        return int(os.environ.get(DEPTH_ENV, "0") or 0) >= 1
    except ValueError:
        return True   # unparseable depth is treated as nested: the safe side of a recursion guard


def decide(prompt: str, changed_paths, state: ActivationState, contracts=None,
           contracts_dir=None, surfaces_path: Path | None = None, runtime: str = "") -> tuple:
    """Return (Decision, new ActivationState). Never raises."""
    try:
        return _decide(prompt, changed_paths, state, contracts, contracts_dir, surfaces_path, runtime)
    except Exception as e:  # noqa: BLE001
        return Decision("abstain", f"fail-open: {type(e).__name__}"), state


def _decide(prompt, changed_paths, state, contracts, contracts_dir, surfaces_path, runtime):
    if _nested():
        return Decision("abstain", "recursion guard: nested activation call"), state
    if state.evals >= MAX_EVALS_PER_SESSION:
        return Decision("abstain", "evaluation ceiling reached for this session",
                        active=sorted(state.emitted)), state

    smap = load_surfaces(surfaces_path)
    prompt = mask_ignored(prompt or "", smap)
    intents = classify_intents(prompt, smap)
    reached = surface_hits(changed_paths, smap)

    if not intents and not reached and len((prompt or "").split()) < MIN_PROMPT_WORDS:
        return Decision("abstain", "no intent, no changed surface, prompt too short to judge"), state

    cs = contracts
    if cs is None:
        from modules.capability_runtime.contract import load_contracts
        cs = load_contracts(contracts_dir)
    caps = smap.get("capabilities") or {}
    # Owned capabilities (an entry in surfaces.json) whose own trigger phrase is in the prompt.
    phrase_hit = sorted(c.id for c in cs if c.id in caps and _hits(prompt, c.triggers))

    fp = fingerprint(intents, reached, phrase_hit)
    if state.seen_fingerprint == fp:
        return Decision("unchanged", "no material change since last evaluation",
                        active=sorted(state.emitted), intents=intents,
                        surfaces=sorted(reached), fingerprint=fp), state

    # Extra trigger evidence for owned capabilities, seen by evaluate() as ordinary text hits.
    # - A changed file the capability owns, or one of its own trigger phrases, is SUFFICIENT
    #   relevance: its trigger list is a set of alternatives, so it is narrowed to the phrases
    #   that matched plus the surface token (relevance 1.0). Anti-triggers still veto first.
    # - Reached by intent only: the token is appended to the full list (relevance stays a
    #   ratio), as before. Estate contracts with no surfaces.json entry are untouched.
    extra = []
    for cid, rule in caps.items():
        if cid in reached or cid in phrase_hit or set(rule.get("intents", [])) & set(intents):
            extra.append(f"surface:{cid}")
    boosted = []
    for c in cs:
        tok = f"surface:{c.id}"
        if c.id in reached or c.id in phrase_hit:
            c = _with_triggers(c, _hits(prompt, c.triggers) + [tok])
        elif tok in extra:
            c = _with_trigger(c, tok)
        boosted.append(c)
    text = (prompt or "") + (" || " + " ".join(extra) if extra else "")
    stack = compile_stack(MissionContext(description=text, runtime=runtime), contracts=boosted)

    active = sorted(set(stack["activate"]))
    new = sorted(set(active) - set(state.emitted))      # dedupe: never re-announce an emitted id
    ns = ActivationState(fp, sorted(set(state.emitted) | set(active)), state.evals + 1)
    if not active:
        return Decision("abstain", "evaluated: nothing met the activation threshold",
                        intents=intents, surfaces=sorted(reached), fingerprint=fp), ns
    return Decision("activate" if new else "unchanged",
                    "material change re-evaluated" if state.seen_fingerprint else "first evaluation",
                    new=new, active=active, intents=intents, surfaces=sorted(reached), fingerprint=fp), ns


def _with_trigger(c, trig: str):
    import dataclasses
    return dataclasses.replace(c, triggers=list(c.triggers) + [trig])


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Intent + changed-surface activation")
    ap.add_argument("prompt", nargs="*")
    ap.add_argument("--changed", default="", help="comma-separated changed paths")
    ap.add_argument("--state", default="", help="json state file (read and rewritten)")
    ap.add_argument("--contracts-dir", default=None)
    a = ap.parse_args(argv)
    sp = Path(a.state) if a.state else None
    st = ActivationState()
    if sp and sp.exists():
        try:
            st = ActivationState.from_dict(json.loads(sp.read_text()))
        except Exception:  # noqa: BLE001
            st = ActivationState()
    d, ns = decide(" ".join(a.prompt), [p for p in a.changed.split(",") if p.strip()], st,
                   contracts_dir=a.contracts_dir)
    if sp:
        sp.write_text(json.dumps(ns.to_dict()))
    print(json.dumps(d.__dict__, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
