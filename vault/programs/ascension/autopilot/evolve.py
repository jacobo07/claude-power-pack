"""EVO: strategy evolution for the Ascension autopilot (Owner "y" 2026-11-12 to vault/programs/ascension/EVO-PLAN.md).

What it adds to autopilot.lane_tick, nothing else:
- an outcome class INSTRUMENT_FAIL (a verified failed positive control) that is never a negative result: it never
  increments blank / no_conversion and opens INSTRUMENT REPAIR (at most MAX_REPAIR attempts per instrument);
- the stagnation -> research transition. The existing INFO_PARK / NO_CONVERSION_PARK triggers no longer park on their
  own: they ask the Mission Runtime's pivot_decision (tools/gsd_mission.py, reused, not copied) whether a pivot is
  allowed. If so, the lane enters RESEARCH with a lever of a DIFFERENT mechanism family, chosen deterministically from
  levers.json and ranked by a MethodGraph (recon-general, reused) learned from verified outcomes. Research has its own
  budget and stop rule;
- continuity: a lane parked on a budget reason resumes when the ledger admits again (an Owner release), and a
  checkpoint that lives on a worktree branch is fast-forwarded into the product (only fast-forward, only from a clean
  tree) or the lane parks naming the branch.
Kill switch: file EVO_OFF in the autopilot home -> the pre-EVO behaviour everywhere."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time

MAX_REPAIR = 2               # attempts per instrument; the next failure parks the lane with the instrument named
_HYP_ID = re.compile(r"^(H-[A-Za-z0-9]+)\b")
_MEASURED = re.compile(r"\s*\([^)]*\)")


def instrument_key(name: str) -> str:
    """The identity a repair is counted under. The judge's instrument names embed measurements ("... (frozen rule,
    n=2<22)"), so a repeat failure with another n was a NEW key and MAX_REPAIR never tripped (S31T -> S33T, 2026-11-12).
    A leading hypothesis id (H-T1a) is the identity; otherwise the name without parenthesised parts, case-folded
    (or the whole name case-folded when nothing is left, so "(n=2)" and "(x)" never share one empty key)."""
    s = " ".join(str(name).split())
    m = _HYP_ID.match(s)
    if m:
        return m.group(1)
    return " ".join(_MEASURED.sub("", s).split()).lower() or s.lower()


RESEARCH_FAIL_STOP = 2       # consecutive research generations without verified INFORMATION/CAPABILITY park the lane
RESEARCH_GEN_CAP = 10_000_000
RESEARCH_LANE_CAP = 100_000_000
RESEARCH_WORDS = ("rival", "positive control", "decision rule")
OWNER_RESUME = "owner_resume"  # lane-state key the Owner sets to "research" for a one-shot method transition
OWNER_DESIGN = "design"  # owner_resume value: the autopilot DESIGNS a lever of another family (not select an open one)
REPAIR_WORDS = ("positive control", "thresholds unchanged")
RECON = os.environ.get("AP_RECON", "/home/kobii/missions/recon-general")


def enabled(home) -> bool:
    return not (home / "EVO_OFF").exists()


# ---------------------------------------------------------------- reused machinery
def _method_graph():
    if RECON not in sys.path:
        sys.path.insert(0, RECON)
    from modules.reconstruction_factory.method_graph import MethodGraph  # noqa: PLC0415  (recon-general, reused)
    return MethodGraph


def _pivot_decision():
    pp_tools = os.path.join(os.environ.get("AP_PP", "/home/kobii/.claude/skills/claude-power-pack"), "tools")
    if pp_tools not in sys.path:
        sys.path.insert(0, pp_tools)
    import gsd_mission  # noqa: PLC0415  (the Mission Runtime pivot rules, reused)
    return gsd_mission.pivot_decision


def load_graph(home):
    mg = _method_graph()
    p = home / "method_graph.json"
    return mg.from_json(p.read_text()) if p.exists() else mg()


def save_graph(home, g) -> None:
    tmp = home / "method_graph.json.tmp"
    tmp.write_text(g.to_json())
    tmp.replace(home / "method_graph.json")


def load_levers(home) -> dict:
    p = home / "levers.json"
    return json.loads(p.read_text()) if p.exists() else {}


def save_levers(home, levers: dict) -> None:
    tmp = home / "levers.json.tmp"
    tmp.write_text(json.dumps(levers, indent=2))
    tmp.replace(home / "levers.json")


def lever_by_id(levers: dict, lane: str, lid):
    return next((x for x in levers.get(lane, []) if x["id"] == lid), None)


# ---------------------------------------------------------------- R5 inheritance
# A lever that converted on one lane may carry a machine rule `inherit` = {promoted: true, lanes: [..] | "*",
# blockers_any: [..], requires_in_target: [..]}. Every compatible lane then gets a lane-local COPY (id `<src>@<LANE>`,
# origin "inherited", inherited_from) so all lane-scoped code (lever_by_id, retire, select) works unchanged. A lane is
# compatible when the rule names it, the rule's blockers_any meets the blockers of the lane's OWN levers, and every
# requires_in_target file exists in that lane's product. Copies never inherit again. Rollback = the source stops being
# promoted/open (or INHERIT_OFF exists): its copies are no longer selectable.
INHERIT_OFF = "INHERIT_OFF"


def _own(x: dict) -> bool:
    return x.get("origin") != "inherited"


def inherit_source(levers: dict, lever: dict):
    """The promoted, open source lever of an inherited copy; None when it is gone, retired or no longer promoted."""
    src = lever.get("inherited_from")
    for xs in levers.values():
        for x in xs if isinstance(xs, list) else []:
            if isinstance(x, dict) and x.get("id") == src and _own(x):
                rule = x.get("inherit") or {}
                return x if (rule.get("promoted") is True and x.get("status") == "open") else None
    return None


def inherited(levers: dict, lane: str, product: str) -> list[dict]:
    """Pure: the copies `lane` should hold now (not yet in levers). Never mutates `levers`."""
    mine = [x for x in levers.get(lane, []) if isinstance(x, dict)]
    have = {x.get("id") for x in mine}
    lane_blockers = {b for x in mine if _own(x) for b in x.get("blockers", [])}
    out = []
    for src_lane, xs in levers.items():
        if src_lane == lane or not isinstance(xs, list):
            continue
        for x in xs:
            if not isinstance(x, dict) or not _own(x) or x.get("status") != "open":
                continue
            rule = x.get("inherit") or {}
            if rule.get("promoted") is not True:
                continue
            lanes = rule.get("lanes")
            if lanes != "*" and lane not in (lanes or []):
                continue
            if not (set(rule.get("blockers_any") or []) & lane_blockers):
                continue
            req = list(rule.get("requires_in_target") or [])
            if not all(os.path.exists(os.path.join(product, r)) for r in req):
                continue
            cid = f"{x['id']}@{lane}"
            if cid in have:
                continue
            cp = {k: v for k, v in x.items() if k != "inherit"}
            cp.update(id=cid, origin="inherited", inherited_from=x["id"], inherited_lane=src_lane,
                      status="open", requires=req)
            out.append(cp)
    return out


def inherit_reconcile(levers: dict, lane_products: dict, off: bool = False) -> dict:
    """Mutates `levers`: adds the copies each lane should hold and closes copies whose source is gone or INHERIT_OFF is
    set (status inherit_closed, reopened when the source is valid again). Returns {"added": [ids], "closed": [ids],
    "reopened": [ids]}; idempotent."""
    res = {"added": [], "closed": [], "reopened": []}
    for lane, xs in levers.items():
        if not isinstance(xs, list):
            continue
        for x in xs:
            if not isinstance(x, dict) or _own(x):
                continue
            ok = (not off) and inherit_source(levers, x) is not None
            if x.get("status") == "open" and not ok:
                x["status"] = "inherit_closed"
                res["closed"].append(x["id"])
            elif x.get("status") == "inherit_closed" and ok:
                x["status"] = "open"
                res["reopened"].append(x["id"])
    if off:
        return res
    for lane, product in lane_products.items():
        for cp in inherited(levers, lane, product):
            levers.setdefault(lane, []).append(cp)
            res["added"].append(cp["id"])
    return res


def inventory(levers: dict, lane: str) -> list[dict]:
    """The lane's inherited copies that are selectable now, for the planner's inventory block."""
    return [x for x in levers.get(lane, []) if isinstance(x, dict) and not _own(x) and x.get("status") == "open"
            and inherit_source(levers, x) is not None]


# ---------------------------------------------------------------- autonomous lever design
# Owner 2026-11-16 (pane 08cba76c, after WIIPARTY waited on him for a new lever): "deberia haberse hecho de forma
# autonoma". Standing authorization (pane f3df357a, 2026-11-14): new routes are always authorized until everything is
# reconstructed. So where the lane used to park for "no admissible lever", the autopilot designs one from the residual
# (a model call, `designer`), admits it deterministically, appends it to levers.json (origin "autopilot") and researches
# with it. Budgets stay the Owner's: the research caps, the lane envelope and the day cap still bind. Bounded: SYNTH_MAX
# designed levers in a row without a verified CAPABILITY or CERT park the lane for an Owner look.
SYNTH_MAX = 3
SYNTH_MIN_WHAT = 200
_SYNTH_ID = re.compile(r"[a-z0-9_]{4,48}")


def synth_problems(lv, levers: dict, lane: str, product: str, family, residual) -> list[str]:
    """Deterministic admission of a designed lever. Empty list = admitted."""
    if not isinstance(lv, dict) or lv.get("none"):
        return [f"designer proposed no lever: {str((lv or {}).get('none') if isinstance(lv, dict) else lv)[:200]}"]
    bad = []
    lid = str(lv.get("id") or "")
    if not _SYNTH_ID.fullmatch(lid):
        bad.append("id must be 4-48 chars of [a-z0-9_]")
    if any(x.get("id") == lid for xs in levers.values() if isinstance(xs, list) for x in xs if isinstance(x, dict)):
        bad.append(f"id {lid} already exists")
    if not lv.get("family") or lv.get("family") == family:
        bad.append(f"family must be set and differ from {family}")
    if lv.get("kind") not in (None, "research"):
        bad.append("kind must be research")
    if not lv.get("blockers"):
        bad.append("no blockers named")
    what = str(lv.get("what") or "")
    if len(what) < SYNTH_MIN_WHAT:
        bad.append(f"what shorter than {SYNTH_MIN_WHAT} chars")
    if residual and os.path.basename(str(residual)) not in what:
        bad.append(f"what does not cite the residual it answers ({os.path.basename(str(residual))})")
    for r in lv.get("requires") or []:
        if not os.path.exists(os.path.join(product, r)):
            bad.append(f"requires {r} does not exist in the product")
    return bad


def consume_extension(ls: dict, why: str, now: float | None = None) -> int:
    """Owner 2026-11-19 (pane 08cba76c): "extiende tennis y dale capacidad de autoextenderse 30 veces ... hasta que
    termine todas sus funciones". A lane whose state carries an Owner grant `auto_extend` {max, used, tranche,
    owner_turn} may lift one of its own stops (research allowance spent, SYNTH_MAX designed levers, a planner stop)
    instead of waiting for the Owner, at most `max` times. -> the extension's number (1..max), or 0 when none is left.
    The day cap and the unlocked total still bind: an extension never touches them."""
    ax = ls.get("auto_extend")
    if not isinstance(ax, dict):
        return 0
    used, mx = int(ax.get("used") or 0), int(ax.get("max") or 0)
    if used >= mx:
        return 0
    ax["used"] = used + 1
    ax["log"] = (list(ax.get("log") or []) + [{"n": used + 1, "at": now or time.time(), "why": str(why)[:240]}])[-40:]
    return used + 1


def synthesize(levers: dict, lane: str, ls: dict, product: str, family, designer, residual):
    """-> (lever, None) when a designed lever is admitted (and appended to `levers`), else (None, why)."""
    if designer is None:
        return None, "no lever designer"
    streak = int(ls.get("synth_streak") or 0)
    if streak >= SYNTH_MAX and consume_extension(ls, f"{SYNTH_MAX} designed levers in a row without a conversion"):
        streak = ls["synth_streak"] = 0
    if streak >= SYNTH_MAX:
        return None, f"{SYNTH_MAX} autopilot-designed levers in a row without a verified CAPABILITY or CERT"
    lv = designer(family)
    if not isinstance(lv, dict) or lv.get("none"):  # structural, before admission: nothing to admit or persist
        return None, f"designer proposed no lever: {str((lv or {}).get('none') if isinstance(lv, dict) else lv)[:200]}"
    bad = synth_problems(lv, levers, lane, product, family, residual)
    retry = getattr(designer, "retry", None)
    if bad and callable(retry):
        # 2026-11-18 (Owner 'y', pane 08cba76c): KSR parked on "id ksr_handsource_regalloc already exists". One second
        # design, told the refusals; it meets the same admission.
        lv2 = retry(family, bad)
        if isinstance(lv2, dict) and not lv2.get("none"):
            lv, bad = lv2, synth_problems(lv2, levers, lane, product, family, residual)
    if bad:
        return None, "designed lever refused: " + "; ".join(bad)[:400]
    lv = dict(lv, kind="research", status="open", origin="autopilot", requires=list(lv.get("requires") or []),
              cost=lv.get("cost", 1))
    levers.setdefault(lane, []).append(lv)
    ls["synth_streak"] = streak + 1
    return lv, None


# ---------------------------------------------------------------- strategy escape (round 5)
# Owner 2026-11-26 (pane a90ef78f, "OWNER RULING — WSR SCIENTIFIC ESCAPE AND STRATEGY EVOLUTION"): a stalled generation
# must open a strategic investigation by itself instead of waiting for the Owner to invent the next route; reusable for
# every lane. Where _synth_or_park would park (SYNTH_MAX reached, design refused or none), a lane with research room
# researches ONE fixed-template STRATEGY_EXPANSION lever (not model-designed): causal funnel, >= 2 hypotheses of new
# families, a versioned discovery pool apart from any held-out set, or demonstrated LIMITS with REOPEN conditions.
# Bounded: ESCAPE_MAX in a row without a conversion; the research cap, envelope and day cap bind as before; no
# certifier, breaker or held-out change. Kill switch AP_STRATEGY_ESCAPE=0. Spec: PP vault/specs/ascension-autopilot-
# strategy-escape.md.
ESCAPE_FAMILY = "STRATEGY_EXPANSION"
ESCAPE_MAX = 2
ESCAPE_LIMITS_TAG = "STRATEGY LIMITS DEMONSTRATED"
_ESC_LINE = re.compile(r"^[ \t>*_`-]*(FUNNEL|STRATEGY|DISCOVERY_POOL|HELD_OUT|LIMITS|REOPEN)[*_`]*\s*:\s*(.+?)\s*$", re.M)
_ESC_FAMILY = re.compile(r"\b(?i:family)\s*:?\s+([A-Z][A-Z0-9_]{2,})\b")
# round 7 (Owner 2026-11-26 "go ahead", pane 31498a3e): the template asks `STRATEGY: <id> family <F> <what>`, and the
# first real escape (WSR S395R) wrote `STRATEGY: S1 SIGNATURE_IDENTIFICATION: <what>`. Both are read: an explicit
# `family <F>` / `FAMILY: <F>` wins, else an UPPER_SNAKE token right after the id and before a colon. The novelty rule
# (a family not tried by this lane) is unchanged.
_ESC_FAMILY_LEAD = re.compile(r"^\s*\S+\s+([A-Z][A-Z0-9_]{2,})\s*:")
_ESC_POOL = re.compile(r"count\s+(\d+)\s+floor\s+(\d+)")
# round 7b (Owner 2026-11-26 "a", pane 31498a3e): WSR S395R wrote its funnel as funnel.json beside the residual (no
# FUNNEL lines) and its reopen condition as a `Next route (...):` clause inside LIMITS (no REOPEN line). Both count:
# a funnel.json with >= 2 integer stages adds its stages to the FUNNEL lines; a LIMITS line's `Next route:` /
# `reopen ...:` clause stands in for REOPEN only when no REOPEN line exists. A LIMITS with neither is still refused.
ESCAPE_FUNNEL_FILE = "funnel.json"
_ESC_REOPEN_IN_LIMITS = re.compile(r"(?i)\b(?:next\s+route|reopen(?:\s+(?:if|when|on))?)\b\s*(?:\([^)]*\))?\s*:\s*(\S.*)$")


def escape_lines(text: str) -> dict:
    out: dict = {}
    for m in _ESC_LINE.finditer(text or ""):
        out.setdefault(m.group(1), []).append(m.group(2))
    return out


def escape_family(s: str):
    """The mechanism family a STRATEGY line names, in either written form; None when it names none."""
    m = _ESC_FAMILY.search(s or "") or _ESC_FAMILY_LEAD.match(s or "")
    f = m.group(1) if m else None
    return None if f == "FAMILY" else f


def escape_reopen(ln: dict) -> list[str]:
    """REOPEN lines, else the reopen clause a LIMITS line carries (`Next route (...): <what>`); [] when neither."""
    if ln.get("REOPEN"):
        return list(ln["REOPEN"])
    return [m.group(1) for s in ln.get("LIMITS", []) if (m := _ESC_REOPEN_IN_LIMITS.search(s))]


def escape_funnel_stages(product: str, residual) -> int:
    """Integer stages of the funnel.json beside the residual (0 when absent, unreadable or not a stage map)."""
    if not residual:
        return 0
    p = residual if os.path.isabs(str(residual)) else os.path.join(product or "", str(residual))
    try:
        with open(os.path.join(os.path.dirname(p), ESCAPE_FUNNEL_FILE), encoding="utf-8") as f:
            st = json.load(f).get("stages")
    except (OSError, ValueError, AttributeError):
        return 0
    if not isinstance(st, dict):
        return 0
    n = sum(1 for v in st.values() if isinstance(v, int) and not isinstance(v, bool) and v >= 0)
    return n if n >= 2 else 0


def escape_problems(text: str, known_families, funnel_file_stages: int = 0) -> list[str]:
    """Deterministic admission of a STRATEGY_EXPANSION checkpoint. Empty list = it did its job (an eligible discovery
    pool, or demonstrated limits with reopen conditions). A pool below its floor is exploration, never eligible."""
    ln, bad = escape_lines(text), []
    known = {str(f) for f in known_families or ()} | {ESCAPE_FAMILY}
    if len(ln.get("FUNNEL", [])) + int(funnel_file_stages or 0) < 2:
        bad.append(f"fewer than 2 FUNNEL lines (where the candidates disappear) and no {ESCAPE_FUNNEL_FILE} with >= 2 stages")
    fams = [f for s in ln.get("STRATEGY", []) if (f := escape_family(s))]
    new = sorted(set(fams) - known)
    if len(new) < 2:
        bad.append(f"fewer than 2 STRATEGY hypotheses of a family not tried before (new: {new or 'none'})")
    if ln.get("LIMITS"):
        if not escape_reopen(ln):
            bad.append("LIMITS without a REOPEN condition (a REOPEN line or a `Next route:` clause)")
        return bad
    pools = [(int(m.group(1)), int(m.group(2))) for s in ln.get("DISCOVERY_POOL", []) if (m := _ESC_POOL.search(s))]
    if not pools:
        bad.append("no DISCOVERY_POOL line and no LIMITS line")
    elif not any(c >= f > 0 for c, f in pools):
        bad.append(f"discovery pool below its floor {pools}: exploration only, not eligible")
    if not any("untouched" in s.lower() for s in ln.get("HELD_OUT", [])):
        bad.append("no 'HELD_OUT: untouched' line")
    return bad


def _read_residual(product: str, residual) -> str:
    if not residual:
        return ""
    p = residual if os.path.isabs(str(residual)) else os.path.join(product or "", str(residual))
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.read(400_000)
    except OSError:
        return ""


def strategy_escape(ls: dict, levers: dict, lane: str, family, residual, stall: str, refused=None):
    """-> the escape lever (appended to `levers`), or None when the escape is off, spent or has no research room."""
    if os.environ.get("AP_STRATEGY_ESCAPE", "1") == "0" or not lane:
        return None
    if int(ls.get("escape_streak") or 0) >= ESCAPE_MAX:
        return None
    if lane_research_cap(ls) - int(ls.get("research_spent") or 0) < RESEARCH_GEN_CAP:
        return None
    mine = [x for x in levers.get(lane, []) if isinstance(x, dict)]
    known = sorted({str(x.get("family")) for x in mine if x.get("family")} - {ESCAPE_FAMILY})
    n = 1 + sum(1 for x in mine if x.get("family") == ESCAPE_FAMILY)
    lid = f"{re.sub(r'[^a-z0-9]', '', lane.lower())}_strategy_escape_{n}"
    res = os.path.basename(str(residual)) if residual else "the last checkpoint"
    what = (f"STRATEGY ESCAPE {n}/{ESCAPE_MAX} from {res}: the lane stalled ({stall[:300]}). "
            + (f"The previous escape was refused: {'; '.join(refused)[:400]}. " if refused else "")
            + "Do not repeat a failed search with new seeds or parameters. Phase 1 diagnoses causally and writes one "
            "machine line per stage, `FUNNEL: <stage> <count>` (at least 2), proving where the candidates disappear "
            "(universe, eligibility, generation, filters, dedup, target coverage, input data, instruments, planner "
            "constraints). Then it writes at least 2 materially different hypotheses as `STRATEGY: <id> family <FAMILY> "
            "<what>`, each FAMILY absent from the families already tried by this lane: " + (", ".join(known) or "none")
            + ". These are the rival hypotheses; name a positive control and a decision rule. If a strategy can bring new "
            "candidates, build a NEW versioned discovery pool independent of every held-out set and write "
            "`DISCOVERY_POOL: <name> count <N> floor <F>` (the lane's floor, never lowered) and `HELD_OUT: untouched`; "
            "pilots below the floor are exploration only. If no informative strategy fits the authorised resources, "
            "write `LIMITS: <what was demonstrated>` and `REOPEN: <precise condition>` and stop: no invented progress.")
    lv = {"id": lid, "family": ESCAPE_FAMILY, "kind": "research", "status": "open", "origin": "autopilot",
          "escape": n, "blockers": ["DESIGN_EXHAUSTED"], "requires": [], "cost": 1, "what": what}
    levers.setdefault(lane, []).append(lv)
    ls["escape_streak"] = int(ls.get("escape_streak") or 0) + 1
    ls["synth_streak"] = 0  # the escape is the strategic look SYNTH_MAX waits for (Owner standing ruling, above)
    return lv


def escape_review(levers: dict, lane: str, product: str, family, residual):
    """After a STRATEGY_EXPANSION generation: (limits_park | None, refusals). A checkpoint that demonstrates LIMITS with
    REOPEN conditions parks the lane honestly (park_kind limits); refusals feed the next escape's directive."""
    if family != ESCAPE_FAMILY:
        return None, None
    text = _read_residual(product, residual)
    known = {x.get("family") for x in levers.get(lane, []) if isinstance(x, dict)}
    refused, ln = escape_problems(text, known, escape_funnel_stages(product, residual)), escape_lines(text)
    if not refused and ln.get("LIMITS"):
        return ({"action": "park", "park_kind": "limits",
                 "why": f"{ESCAPE_LIMITS_TAG}: {'; '.join(ln['LIMITS'])[:300]} | REOPEN: "
                        f"{'; '.join(escape_reopen(ln))[:300]}"}, [])
    return None, refused


def _synth_or_park(ls, levers, lane, product, family, designer, residual, why: str, src: str) -> dict:
    limits, refused = escape_review(levers, lane, product, family, residual)
    if limits:
        return limits
    lever, swhy = synthesize(levers, lane, ls, product, family, designer, residual)
    if lever is None and designer is not None:
        esc = strategy_escape(ls, levers, lane, family, residual, f"{why} ({swhy})", refused or None)
        if esc is not None:
            ls.update(mode="RESEARCH", info_streak=0, no_conversion=0, research_fail=0, repair={})
            return {"action": "research", "lever": esc, "designed": True, "escape": True,
                    "why": f"{src}: strategy escape {esc['escape']}/{ESCAPE_MAX} instead of parking ({swhy})"[:600],
                    "directive": directive(esc, "RESEARCH")}
    if lever is None:
        return {"action": "park", "why": f"{why} ({swhy})" if designer is not None else why}
    ls.update(mode="RESEARCH", info_streak=0, no_conversion=0, research_fail=0, repair={})
    return {"action": "research", "lever": lever, "designed": True,
            "why": f"{src}: autopilot-designed lever {lever['id']} ({lever.get('family')})",
            "directive": directive(lever, "RESEARCH")}


# ---------------------------------------------------------------- outcome taxonomy
def verify_instrument_failures(v: dict, product: str, base, ap) -> list[str]:
    """Instruments whose failure is anchored in this generation: the judge names a data file and the commit that wrote it
    inside base..HEAD, and that file (as written by that commit) says INSTRUMENT_FAIL. A claim that fails a check is dropped."""
    out = []
    for f in v.get("instrument_failures") or []:
        if not isinstance(f, dict):
            continue
        name, path, commit = str(f.get("instrument") or ""), str(f.get("file") or ""), str(f.get("commit") or "")
        if not (name and path and commit and base):
            continue
        if not (ap.in_window(product, base, commit) and path in ap._changed(product, commit) and ap.DATA.search(path)):
            continue
        body = ap._git(product, "show", f"{ap._sha(product, commit)}:{path}")[1]
        if "INSTRUMENT_FAIL" in body:
            out.append(name)
    return sorted(set(out))


def classify(cls: str, instruments: list[str]) -> str:
    """The autopilot's class, with INSTRUMENT_FAIL split out of NONE: a generation whose only outcome is a verified
    instrument failure did not test its hypothesis, so it is not 'no progress' and not a negative result."""
    return "INSTRUMENT_FAIL" if cls == "NONE" and instruments else cls


# ---------------------------------------------------------------- selection
def _requires_met(lever: dict, product: str) -> bool:
    return all(os.path.exists(os.path.join(product, r)) for r in lever.get("requires", []))


def select(levers: dict, lane: str, ls: dict, product: str, graph, family_not=None, kind=None, repairs_for=None):
    """A lever that is open (not retired by levers.json or by this lane's history), whose preconditions exist in the
    product, whose mechanism family differs from `family_not` (materially different), and of `kind` when given
    ('repair' for an instrument repair). Ranked by the MethodGraph prior on its blocker classes, then cost, then id."""
    retired = set(ls.get("retired") or [])
    cands = []
    for x in levers.get(lane, []):
        if x.get("status") != "open" or x["id"] in retired or not _requires_met(x, product):
            continue
        if not _own(x) and inherit_source(levers, x) is None:  # rollback: a copy follows its source
            continue
        if family_not and x.get("family") == family_not:
            continue
        if (x.get("kind") == "repair") != (kind == "repair"):  # repair levers only repair; research never picks one
            continue
        if kind == "repair" and not repair_admits(x, repairs_for):  # a repair lever repairs only what it declares
            continue
        pri = max([graph.prior(b).get(x["id"], 0.0) for b in x.get("blockers", [])] or [0.0])
        cands.append((-pri, float(x.get("cost", 99)), x["id"], x))
    cands.sort(key=lambda t: t[:3])
    return cands[0][3] if cands else None


def repair_admits(x: dict, failed: dict | None) -> bool:
    """Whether repair lever `x` repairs the instrument of `failed` (the lever whose positive control failed): the failed
    lever's id is in x's `repairs`, or the two share a blocker class. 2026-11-15 (KSR S50K, S62K): every KSR
    INSTRUMENT_FAIL went to tu_boundary_repair, whose work was done, and the planner stopped the lane twice."""
    if not failed:
        return False
    return (failed.get("id") in (x.get("repairs") or [])
            or bool(set(x.get("blockers") or []) & set(failed.get("blockers") or [])))


def repair_in_place(levers: dict, lane: str, ls: dict, product: str) -> dict | None:
    """The lane's own lever, to repair its failed instrument when no repair lever declares it: open, not retired by
    this lane, preconditions met. None parks."""
    retired = set(ls.get("retired") or [])
    return next((x for x in levers.get(lane, []) if x.get("id") == ls.get("lever") and x.get("status") == "open"
                 and x["id"] not in retired and _requires_met(x, product)), None)


def owner_lever(levers: dict, lane: str, ls: dict, product: str, want: str, family) -> dict | None:
    """The lever the Owner named in owner_resume="research:<id>", under the same admission as select: open, not retired
    by this lane, preconditions met, research kind, and of another family than the one the lane leaves. None refuses."""
    retired = set(ls.get("retired") or [])
    return next((x for x in levers.get(lane, []) if x.get("id") == want and x.get("status") == "open"
                 and x["id"] not in retired and _requires_met(x, product) and x.get("kind") != "repair"
                 and x.get("family") != family), None)


def selection_evidence(lever, graph) -> dict | None:
    """What the MethodGraph contributed to selecting `lever`: its prior and every learned edge (blocker -> lever) with a
    positive prior. The graph learns only from verified CERT/CAPABILITY, so a non-empty `edges` is the reuse pointer
    (E5); `edges == []` says the pick came from cost/id alone. None when no lever was selected."""
    if not lever:
        return None
    edges = [[b, lever["id"], round(p, 4)] for b in lever.get("blockers", [])
             if (p := graph.prior(b).get(lever["id"], 0.0)) > 0]
    return {"prior": max([e[2] for e in edges] or [0.0]), "edges": edges}


CONVERSIONS = ("CERT", "MATCH", "CAPABILITY")  # MATCH: objdiff progress verified by the autopilot (SPEC-match-exploit.md)


def exploit_directive(lever_id, cls: str) -> str:
    """Owner 2026-11-17 (SPEC-match-exploit B): a lever that converted is applied at scale, not re-researched."""
    return (f"EVO MODE EXPLOIT (the previous generation converted: {cls}, verified by the autopilot). Stay on lever "
            f"{lever_id or 'the current one'} and apply the SAME method to the rest of the functions it serves, at scale: "
            "no new hypothesis, no new held-out draw, no method change. Each phase states the functions it targets and "
            "ends with the build and the objdiff report re-generated; the autopilot counts functions newly at 100% and "
            "refuses a generation that drops any function from 100%.")


def directive(lever: dict, mode: str, instrument: str | None = None) -> str:
    if mode == "REPAIR":
        return (f"EVO MODE REPAIR (instrument {instrument}, attempt counted by the autopilot). The previous generation's "
                f"positive control failed, so its hypothesis is untested, not refuted. Selected lever {lever['id']}: "
                f"{lever.get('what', '')} Pre-register a repaired instrument whose positive control is demonstrated "
                "adequate AT FREEZE TIME, keep every decision threshold unchanged (write 'thresholds unchanged'), then "
                "re-run the same hypothesis. Name the lever id in Phase 1.")
    return (f"EVO MODE RESEARCH (method transition decided by the autopilot after a plateau). Selected lever {lever['id']} "
            f"(family {lever.get('family')}, blockers {', '.join(lever.get('blockers', []))}): {lever.get('what', '')} "
            "Phase 1 must name the lever id and pre-register a DISCRIMINATING test: two rival hypotheses with different "
            "predicted outcomes (write 'rival'), a positive control (write 'positive control') and a decision rule "
            f"(write 'decision rule'), frozen in a commit before any run. Phase caps sum <= {RESEARCH_GEN_CAP // 1_000_000}M. "
            "A certificate, if the lever yields one, still goes only through the unchanged certify.decide.")


def packet_problems(mode: str, lever_id, phases: list[str], caps: int, ls: dict) -> list[str]:
    """Deterministic refusal of a research/repair packet that does not carry its discriminating test or budget."""
    if mode not in ("RESEARCH", "REPAIR"):
        return []
    text = " ".join(phases).lower()
    bad = []
    if lever_id and lever_id.lower() not in text:
        bad.append(f"EVO {mode}: the packet does not name the selected lever {lever_id}")
    for w in (RESEARCH_WORDS if mode == "RESEARCH" else REPAIR_WORDS):
        if w not in text:
            bad.append(f"EVO {mode}: no '{w}' in the phases")
    if mode == "RESEARCH":
        if caps > RESEARCH_GEN_CAP:
            bad.append(f"EVO RESEARCH: caps {caps:,} > research generation cap {RESEARCH_GEN_CAP:,}")
        if int(ls.get("research_spent") or 0) + caps > lane_research_cap(ls):
            bad.append(f"EVO RESEARCH: lane research budget {lane_research_cap(ls):,} would be exceeded")
    return bad


def lane_research_cap(ls: dict) -> int:
    """The lane's research allowance: an Owner-set `research_cap` in its state, else RESEARCH_LANE_CAP.
    2026-11-17 (Owner 'y', pane 08cba76c): KSR/MKW/TENNIS/WIIPARTY reached 100M; the Owner raised them per lane."""
    try:
        return int(ls.get("research_cap") or RESEARCH_LANE_CAP)
    except (TypeError, ValueError):
        return RESEARCH_LANE_CAP


# ---------------------------------------------------------------- the decision after a judged generation
def _pivot(ls: dict, family: str, evidence_delta: bool, failure_class: str, residual: str) -> dict:
    left = max(0, lane_research_cap(ls) - int(ls.get("research_spent") or 0))
    rec = {"pivot_streak": int(ls.get("pivot_streak") or 0), "pivot_history": list(ls.get("pivot_history") or []),
           "authority_tokens": left, "cost_mark": {"tokens": 0}}
    hold = {"checkpoint": "METHOD_PIVOT_REQUIRED", "reason": f"method plateau on {family}", "residual": residual,
            "gain": False, "receipt": {"method_class": family, "evidence_delta": evidence_delta,
                                       "failure_class": failure_class, "authority_objects": [], "methods_falsified": []}}
    return _pivot_decision()(rec, hold)


def after_judgment(ls: dict, cls: str, instruments: list[str], levers: dict, lane: str, product: str, graph,
                   triggers: tuple[int, int, int], designer=None, residual=None) -> dict:
    """-> {"action": continue|stop|park|research|repair, "why", "lever"?, "directive"?, "designed"?}. Mutates the lane
    counters. triggers = (BLANK_STOP, INFO_PARK, NO_CONVERSION_PARK) of the autopilot. `designer(family) -> dict` designs
    a lever from `residual` where the lane would otherwise park for want of one (see synthesize)."""
    blank_stop, info_park, noconv_park = triggers
    cur = lever_by_id(levers, lane, ls.get("lever"))
    family = (cur or {}).get("family") or "UNREGISTERED"
    if cls in CONVERSIONS:
        ls["synth_streak"] = 0
        ls["escape_streak"] = 0

    def synth_or_park(why: str, src: str) -> dict:
        return _synth_or_park(ls, levers, lane, product, family, designer, residual, why, src)
    # learning: a verified conversion teaches the graph; repeated zero evidence on a lever retires it
    if cur:
        if cls in CONVERSIONS:
            for b in cur.get("blockers", []):
                graph.learn(b, [cur["id"]], solved=True)
        hist = ls.setdefault("lever_history", [])
        hist.append({"lever": cur["id"], "cls": cls})
        del hist[:-20]
        zero = [h for h in hist if h["lever"] == cur["id"] and h["cls"] == "NONE"]
        if len(zero) >= 2 and cur["id"] not in ls.setdefault("retired", []):
            ls["retired"].append(cur["id"])
    # Owner-directed method transition, one-shot (Owner 2026-11-13 "y", pane c84eb8e1: TENNIS parked on H-T1a x2 with
    # every lever retired). The Owner is the pivot authority: no pivot-streak rule and the closed instrument is not
    # counted again; the lever of another family is still chosen by select (MethodGraph prior, preconditions).
    # 2026-11-14 (Owner "crea las capacidades directamente y pegalas a las misiones", session 423c9c50): the value may
    # name the lever, "research:<id>"; a new lever has no MethodGraph prior, so select alone would never reach it.
    ro = ls.pop(OWNER_RESUME, None)
    if ro == OWNER_DESIGN:  # 2026-11-17 (Owner "que diseñe otra palanca", pane 08cba76c, WSR parked on the pivot rule)
        ls["synth_streak"] = 0  # the Owner's look is what the SYNTH_MAX bound waits for
        r = synth_or_park(f"Owner resume: design a lever of another family than {family}", "Owner-directed design")
        if r["action"] == "research":
            ls["blank"] = 0
        return r
    if ro == "research" or (isinstance(ro, str) and ro.startswith("research:")):
        ls["repair"] = {}
        want = ro.split(":", 1)[1] if ":" in ro else None
        lever = (owner_lever(levers, lane, ls, product, want, family) if want
                 else select(levers, lane, ls, product, graph, family_not=family))
        if lever is None:
            return {"action": "park", "why": (f"Owner resume: lever {want} is not open, is retired, is of family {family}, "
                                              "or lacks its preconditions" if want else
                                              f"Owner resume: no open lever of another family than {family} with its "
                                              "preconditions met")}
        ls.update(mode="RESEARCH", blank=0, info_streak=0, no_conversion=0, research_fail=0, synth_streak=0)
        return {"action": "research", "lever": lever, "why": f"Owner-directed method transition from {family}: "
                                                             f"research with {lever['id']} ({lever.get('family')})",
                "directive": directive(lever, "RESEARCH")}
    # round 5: an escape generation that demonstrated LIMITS stops here, whatever the class: no invented progress
    limits, _ = escape_review(levers, lane, product, family, residual)
    if limits and cls not in CONVERSIONS:
        return limits
    # one count per instrument per judgment; legacy free-text keys fold onto their identity (max, not sum: the old
    # code wrote one key per name, and two names of one instrument in one judgment were one failure)
    rep: dict = {}
    for k, v in (ls.get("repair") or {}).items():
        kk = instrument_key(k)
        rep[kk] = max(rep.get(kk, 0), int(v))
    if instruments or ls.get("repair") is not None:
        ls["repair"] = rep
    for key in dict.fromkeys(instrument_key(n) for n in instruments):
        rep[key] = rep.get(key, 0) + 1
        if rep[key] > MAX_REPAIR:
            return synth_or_park(f"instrument {key} failed its positive control {rep[key]} times "
                                 f"(repair cap {MAX_REPAIR}); a new instrument needs a new idea", "repair cap")
    if cls in ("CERT", "MATCH"):  # SPEC-match-exploit B: a conversion is exploited at scale on the same lever
        ls.update(mode="EXPLOIT", blank=0, info_streak=0, no_conversion=0, research_fail=0, pivot_streak=0)
        return {"action": "continue", "why": f"{'certificates' if cls == 'CERT' else 'objdiff matches'}: exploit",
                "directive": exploit_directive(ls.get("lever"), cls)}
    if cls == "INSTRUMENT_FAIL":
        name = instruments[0]
        failed = next((x for x in levers.get(lane, []) if x.get("id") == ls.get("lever")), None) if lane else None
        lever = select(levers, lane, ls, product, graph, kind="repair", repairs_for=failed) if lane else None
        if lever is None and lane:
            lever = repair_in_place(levers, lane, ls, product)
        if lever is None:
            return synth_or_park(f"instrument {name} failed and no repair lever for {ls.get('lever')} is open in {lane}",
                                 "no repair lever")
        ls.update(mode="REPAIR", repair_instrument=name)
        return {"action": "repair", "lever": lever, "why": f"instrument {name} failed: repair, not a negative result",
                "directive": directive(lever, "REPAIR", name)}
    conv = cls == "CAPABILITY"
    ls["blank"] = ls.get("blank", 0) + 1 if cls == "NONE" else 0
    ls["info_streak"] = ls.get("info_streak", 0) + 1 if cls == "INFORMATION" else 0
    ls["no_conversion"] = 0 if conv else ls.get("no_conversion", 0) + 1
    if ls.get("mode") == "RESEARCH":
        ls["research_fail"] = 0 if cls in ("INFORMATION", "CAPABILITY") else int(ls.get("research_fail") or 0) + 1
        if ls["research_fail"] >= RESEARCH_FAIL_STOP:
            return synth_or_park(f"{RESEARCH_FAIL_STOP} research generations without verified "
                                 "INFORMATION or CAPABILITY: research stop rule", "research stop rule")
    if ls["blank"] >= blank_stop:
        # 2026-11-17 (Owner "deberia haber sido autonomo": MKW STOPPED at 17:30Z on this rule and waited for him): the
        # no-progress rule designs a lever of another family like every other rule that runs out of levers; with none
        # admitted it parks for a look (never STOPPED). SYNTH_MAX still bounds designed levers without a conversion.
        r = synth_or_park(f"{blank_stop} consecutive generations with no verified progress of any class",
                          "no-progress rule")
        if r["action"] == "research":
            ls["blank"] = 0
        return r
    if ls["info_streak"] >= info_park or ls["no_conversion"] >= noconv_park:
        return plateau(ls, levers, lane, product, graph, family, cls in ("INFORMATION", "CAPABILITY"), designer, residual)
    if ls.get("mode") == "REPAIR":
        ls["mode"] = "EXPLOIT"
    return {"action": "continue", "why": f"{cls}: continue in {ls.get('mode') or 'EXPLOIT'}"}


def plateau(ls: dict, levers: dict, lane: str, product: str, graph, family: str, evidence_delta: bool,
            designer=None, residual=None) -> dict:
    """The protection rule fired. Ask the Mission Runtime pivot rule; on 'pivot' enter RESEARCH with a lever of another
    family: an open one from levers.json, else one the autopilot designs from the residual (synthesize)."""
    d = _pivot(ls, family, evidence_delta, "METHOD_PLATEAU", f"lane {lane} plateau on {family}")
    if d.get("action") != "pivot":
        # 2026-11-21 (Owner "y", pane 3581ade8: "figure out ways before parking themselves"): FIFA parked on the Gen2
        # hard cap (5 pivots) and waited. The pivot rule's refusal now designs a lever of another family first; with none
        # admitted it parks as before, and SYNTH_MAX still bounds designed levers that convert nothing.
        return _synth_or_park(ls, levers, lane, product, family, designer, residual, f"pivot rule: {d.get('why')}",
                              "pivot rule (design before park)")
    lever = select(levers, lane, ls, product, graph, family_not=family)
    if lever is None:
        r = _synth_or_park(ls, levers, lane, product, family, designer, residual,
                           f"plateau on {family} and no open lever of another family with its preconditions met",
                           f"plateau on {family}")
        if r["action"] != "research":
            return r
        lever = r["lever"]
    hist = list(ls.get("pivot_history") or [])
    hist.append({"method_class": family, "evidence_delta": bool(evidence_delta)})
    ls.update(mode="RESEARCH", pivot_streak=d.get("streak", 1), pivot_history=hist[-20:], info_streak=0, no_conversion=0,
              research_fail=0)
    return {"action": "research", "lever": lever, "why": f"plateau on {family}: research with {lever['id']} "
                                                         f"({lever.get('family')}); {d.get('why')}",
            "directive": directive(lever, "RESEARCH")}


# ---------------------------------------------------------------- continuity
def budget_resume(ls: dict, why) -> bool:
    """A lane parked on a budget reason resumes only when the ledger admits again (why is None); any other park waits."""
    return ls.get("status") == "PARKED" and ls.get("park_kind") == "budget" and why is None


def _git(cwd: str, *args) -> tuple[int, str]:
    p = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=120)
    return p.returncode, (p.stdout + p.stderr).strip()


def worktree_rel(product: str, checkpoint: str):
    """(tree dir, path inside it) when `checkpoint` is an absolute path under <product>/.claude/worktrees/<w>/, else None.
    2026-11-15 S63F: such a path sat inside the product dir, so it read as 'in the product' (OK) while the product lacked
    the branch; the judge found its gates absent (rc=2) and said INCONCLUSIVE."""
    if not os.path.isabs(checkpoint):
        return None
    base = os.path.join(os.path.realpath(product), ".claude", "worktrees") + os.sep
    p = os.path.realpath(checkpoint)
    if not p.startswith(base):
        return None
    tree, _, rel = p[len(base):].partition(os.sep)
    return (base + tree, rel) if tree and rel else None


def ff_to(product: str, head, dry: bool = False) -> tuple[bool, str]:
    """Fast-forward the product to `head` (a commit on a generation branch) before a continuation is armed. Only a
    fast-forward, only from a clean product. 2026-11-16 (S71F, S69T): the continuation's packet was committed on a
    product that lacked the branch, the two lines diverged, and gsd_mission held the relaunch for 8 h after both
    workers had finished."""
    if not head:
        return False, "the halted generation's branch head is unknown"
    rc, cur = _git(product, "rev-parse", "HEAD")
    if rc != 0:
        return False, f"product HEAD unreadable: {cur[-200:]}"
    if cur == head:
        return True, f"product already at {head[:12]}"
    if _git(product, "merge-base", "--is-ancestor", "HEAD", head)[0] != 0:
        return _merge_over_factory(product, cur, head, dry)
    # Round 9 (Owner 2026-11-27, pane 31498a3e, "debemos aprovechar las noches al 100%"): FIFATC S383C and TENNIS S428T
    # parked all night on "the product has tracked changes" over one dirty file their branches never touch. A
    # fast-forward keeps such a file as it is; only a dirty path the branch also changes refuses.
    dirty, both = _dirty_overlap(product, cur, head)
    if both:
        return False, f"the product has tracked changes the branch also changes: {both[:3]}"
    if dry:
        return True, f"dry: would fast-forward the product to {head[:12]}"
    rc, out = _git(product, "merge", "--ff-only", head)
    if rc != 0:
        return False, f"fast-forward failed: {out[-200:]}"
    return True, f"fast-forwarded the product to {head[:12]}" + (
        f" ({len(dirty)} uncommitted file(s) kept)" if dirty else "")


def _dirty_overlap(product: str, cur: str, head: str) -> tuple[list[str], list[str]]:
    """(tracked uncommitted paths of the product, those of them the range cur..head also changes). Unreadable -> refuse."""
    rc, d = _git(product, "diff", "--name-only", "HEAD")
    if rc != 0:
        return ["<git diff failed>"], ["<git diff failed>"]
    dirty = [p for p in d.splitlines() if p.strip()]
    if not dirty:
        return [], []
    rc, ch = _git(product, "diff", "--name-only", cur, head)
    if rc != 0:
        return dirty, ["<git diff failed>"]
    return dirty, sorted(set(dirty) & {p for p in ch.splitlines() if p.strip()})


# Owner 2026-11-20 ("go ahead", pane aa9f2e25): the 0-token factory lane (agora/factory/lane.py) applies to a product
# while a generation works on its own branch (windows = a held RUNNING lane), so the branch stops being a
# fast-forward and the generation could never land (WIIPARTY S163W parked "branch", merged by hand as 94daae0).
# The only divergence admitted is factory commits that touch no file the branch touches; anything else is refused.
FACTORY_SUBJECT = "factory F5: "


def _factory_only(product: str, base: str) -> bool:
    """True when every commit on the product since `base` is a factory-lane commit (subject FACTORY_SUBJECT)."""
    rc, out = _git(product, "log", "--format=%s", f"{base}..HEAD")
    subjects = [s for s in out.splitlines() if s.strip()]
    return rc == 0 and bool(subjects) and all(s.startswith(FACTORY_SUBJECT) for s in subjects)


# Owner 2026-11-28 ("sí", pane abd48ae5; spec ascension-autopilot-self-merge-close-retry): MKWLIB S563L and WIIPARTY
# S540W parked "branch" on a divergence that was the autopilot's own: its arm commit ("<gen>: autopilot packet +
# archive previous milestone"), the scaffold milestone and a settled generation's closeout, all by the mission
# identity. Those commits are admitted like factory ones (still no shared file), except the GSD state file both sides
# rewrite, where the branch -- the worker's newer state -- is kept. Kill switch: SELF_MERGE_OFF next to this file.
MISSION_AUTHOR = "kobii-gex44-mission"
SELF_STATE_PATHS = (".planning/STATE.md",)
SELF_MERGE_OFF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "SELF_MERGE_OFF")


def _self_only(product: str, base: str) -> bool:
    """True when every commit on the product since `base` is a factory-lane or a mission-identity commit."""
    if os.path.exists(SELF_MERGE_OFF):
        return False
    rc, out = _git(product, "log", "--format=%an%x09%s", f"{base}..HEAD")
    rows = [l.split("\t", 1) for l in out.splitlines() if l.strip()]
    # at least one mission commit that is not a factory one: a factory-only divergence stays the factory rule's alone
    return (rc == 0 and bool(rows) and all(len(r) == 2 and (r[1].startswith(FACTORY_SUBJECT) or r[0] == MISSION_AUTHOR)
                                           for r in rows)
            and any(not r[1].startswith(FACTORY_SUBJECT) for r in rows))


def _self_resolvable(path: str) -> bool:
    """A path both an autopilot commit and the branch may change: the branch side is kept."""
    return path in SELF_STATE_PATHS


def _keep_branch_state(product: str, ident: tuple) -> list[str]:
    """After a conflicted merge over autopilot commits: when every unmerged path is resolvable, keep the branch side of
    each and commit the merge -> those paths. Otherwise [] and the caller aborts the merge."""
    rc, un = _git(product, "diff", "--name-only", "--diff-filter=U")
    paths = [p for p in un.splitlines() if p.strip()]
    if rc != 0 or not paths or not all(_self_resolvable(p) for p in paths):
        return []
    for p in paths:
        if _git(product, "checkout", "--theirs", "--", p)[0] != 0 or _git(product, "add", "--", p)[0] != 0:
            return []
    rc, _ = _git(product, *ident, "commit", "-q", "--no-edit")
    return paths if rc == 0 else []


def _overlap(product: str, base: str, head: str) -> list[str]:
    """Paths changed both by the product since `base` and by the branch since `base` (any = refuse)."""
    rc1, a = _git(product, "diff", "--name-only", base, "HEAD")
    rc2, b = _git(product, "diff", "--name-only", base, head)
    if rc1 != 0 or rc2 != 0:
        return ["<git diff failed>"]
    return sorted(set(a.split()) & set(b.split()))


def _merge_over_factory(product: str, cur: str, head: str, dry: bool) -> tuple[bool, str]:
    refuse = f"the branch head {head[:12]} is not a fast-forward of the product HEAD {cur[:12]}"
    rc, base = _git(product, "merge-base", "HEAD", head)
    if rc != 0 or not base:
        return False, f"{refuse} (no merge base)"
    kind = "factory" if _factory_only(product, base) else ("autopilot" if _self_only(product, base) else "")
    if not kind:
        return False, f"{refuse} (the product holds commits other than factory-lane or autopilot ones)"
    both = [p for p in _overlap(product, base, head) if not (kind == "autopilot" and _self_resolvable(p))]
    if both:
        return False, f"{refuse} ({kind} commits and the branch touch the same files: {both[:3]})"
    if _git(product, "status", "--porcelain", "--untracked-files=no")[1]:
        return False, "the product has tracked changes"
    if dry:
        return True, f"dry: would merge {head[:12]} over {kind}-only commits"
    ident = ("-c", "user.name=kobii-gex44-mission", "-c", "user.email=mission@gex44.local")
    rc, out = _git(product, *ident, "merge", "--no-ff", "-m",
                   f"merge generation branch {head[:12]} over {kind}-lane commits (no shared files)", head)
    kept = _keep_branch_state(product, ident) if rc != 0 and kind == "autopilot" else []
    if rc != 0 and not kept:
        _git(product, "merge", "--abort")
        return False, f"merge over {kind} commits failed: {out[-200:]}"
    return True, f"merged the generation branch {head[:12]} over {kind}-only commits" + (
        f" (branch side kept for {kept})" if kept else "")


def _branch_heads(product: str) -> list[tuple[str, str]]:
    """(branch, tip sha) for every local branch of the product's repository."""
    rc, out = _git(product, "for-each-ref", "--format=%(refname:short) %(objectname)", "refs/heads")
    return [tuple(l.rsplit(" ", 1)) for l in out.splitlines() if rc == 0 and " " in l]


def discover_checkpoint(product: str, checkpoint: str, dry: bool = False) -> tuple[str, str]:
    """-> (OK|FF|PARK, note). OK: the checkpoint is in the product. FF: exactly one worktree branch holds it COMMITTED,
    the product HEAD is its ancestor and the product has no tracked changes -> `merge --ff-only` was run. Otherwise PARK.
    A path inside a worktree (worktree_rel) must be committed there, then follows the same branch rule by its rel path."""
    wr = worktree_rel(product, checkpoint)
    if wr:
        if _git(wr[0], "cat-file", "-e", f"HEAD:{wr[1].replace(os.sep, '/')}")[0] != 0:
            return "PARK", f"CHECKPOINT_UNCOMMITTED: {wr[1]} is in worktree {os.path.basename(wr[0])} but not committed there"
        checkpoint = wr[1]
    rel = os.path.relpath(checkpoint, product) if os.path.isabs(checkpoint) else checkpoint
    if rel.startswith("..") or os.path.exists(os.path.join(product, rel)):
        return "OK", checkpoint  # in the product, or outside it (no branch to discover): the judge reads it as before
    rc, out = _git(product, "worktree", "list", "--porcelain")
    trees, cur = [], {}
    for line in out.splitlines() + [""]:
        if not line.strip():
            if cur.get("worktree"):
                trees.append(cur)
            cur = {}
        elif " " in line:
            k, val = line.split(" ", 1)
            cur[k] = val
    cands = [t for t in trees if os.path.realpath(t["worktree"]) != os.path.realpath(product) and t.get("HEAD")]
    # 2026-11-17 (Owner "b"): a --worktree checkout Claude removed on exit leaves its branch; the branch tip still
    # holds the checkpoint (MKWLIB s100l, 2026-11-16). Local branch tips count; one commit counts once.
    cands += [{"HEAD": h, "branch": b} for b, h in _branch_heads(product)]
    by_sha = {}
    for t in cands:
        if t["HEAD"] not in by_sha and _git(product, "cat-file", "-e", f"{t['HEAD']}:{rel}")[0] == 0:
            by_sha[t["HEAD"]] = t
    # a tip that is an ancestor of another holder is the same line of work, not a second candidate
    hits = [t for s, t in by_sha.items()
            if not any(o != s and _git(product, "merge-base", "--is-ancestor", s, o)[0] == 0 for o in by_sha)]
    if len(hits) != 1:
        return "PARK", f"CHECKPOINT_ON_BRANCH: {rel} is not in the product and is committed on {len(hits)} worktree branches"
    t = hits[0]
    # Owner 2026-11-20 ("go ahead", pane aa9f2e25): one integration rule, ff_to (fast-forward, or a merge over
    # factory-only commits on other files). This copy refused WIIPARTY S163W ("branch") after factory applies.
    ok, note = ff_to(product, t["HEAD"], dry)
    if not ok:
        return "PARK", f"CHECKPOINT_ON_BRANCH {t.get('branch', t['HEAD'])}: {note}"
    if not dry and not os.path.exists(os.path.join(product, rel)):
        return "PARK", f"CHECKPOINT_ON_BRANCH {t.get('branch')}: integration did not bring {rel}"
    return "FF", f"{note} ({t.get('branch', '')})"
