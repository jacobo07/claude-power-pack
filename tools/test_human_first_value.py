#!/usr/bin/env python3
"""V-HF-* gates for the human-first-value capability (HFPE phase 1).

The capability is a contract in the existing capability_runtime, selected by the
existing applicability engine. These gates drive the REAL engine and the REAL
contracts directory: a classifier that works in isolation but is never reached
by `evaluate_all` would pass a unit test and still select nothing.

Every negative gate is paired with a positive in the same gate, so the
instrument is shown able to answer both ways (instrument-before-claim).

Run: python3 -B tools/test_human_first_value.py   (exit 1 on any FAIL)
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(_ROOT / "tools"))

import design_gate as DG  # noqa: E402

from modules.capability_runtime import human_first as HF  # noqa: E402
from modules.capability_runtime import value_receipt as VR  # noqa: E402
from modules.capability_runtime.applicability import (  # noqa: E402
    MissionContext, Verdict, evaluate_all)
from modules.capability_runtime.contract import from_dict, load_contracts  # noqa: E402

HF_ID = "human_first_value"
_PASS = 0
_FAIL = 0


def _ok(gate: str, evidence: str) -> None:
    global _PASS
    _PASS += 1
    print(f"  OK   {gate}: {evidence}")


def _fail(gate: str, diag: str) -> None:
    global _FAIL
    _FAIL += 1
    print(f"  FAIL {gate}: {diag}")


def _hf_result(prompt, changed_files=None):
    """The human_first_value verdict from the real engine over the real contracts."""
    ctx = MissionContext(description=prompt, changed_files=list(changed_files or []))
    for a in evaluate_all(ctx):
        if a.capability_id == HF_ID:
            return a
    return None


def _applicable(a) -> bool:
    return a is not None and a.verdict not in (Verdict.NOT_APPLICABLE,) and not a.blocked


class _Env:
    """Set or clear CPP_HF_VALUE for a block, restoring the prior value."""

    def __init__(self, value):
        self.value = value

    def __enter__(self):
        self.prior = os.environ.get("CPP_HF_VALUE")
        if self.value is None:
            os.environ.pop("CPP_HF_VALUE", None)
        else:
            os.environ["CPP_HF_VALUE"] = self.value

    def __exit__(self, *exc):
        if self.prior is None:
            os.environ.pop("CPP_HF_VALUE", None)
        else:
            os.environ["CPP_HF_VALUE"] = self.prior


ONBOARDING = "Add an onboarding screen so new customers reach their first result"
REST_REFACTOR = "Refactor the retry logic in the billing REST API handler"


def g_contract_loaded() -> None:
    gate = "V-HF-CONTRACT-LOADED"
    by_id = {c.id: c for c in load_contracts()}
    c = by_id.get(HF_ID)
    if c is None:
        _fail(gate, f"{HF_ID} not among {len(by_id)} loaded contracts")
        return
    if not getattr(c, "surface_gate", ""):
        _fail(gate, "surface_gate was dropped by from_dict (empty on the loaded contract)")
        return
    _ok(gate, f"loaded; surface_gate={c.surface_gate}; entrypoint={c.entrypoint!r}")


def g_tracer_select() -> None:
    gate = "V-HF-TRACER-SELECT"
    with _Env(None):
        a = _hf_result(ONBOARDING)
    if _applicable(a) and "surface" in a.reason.lower():
        _ok(gate, f"{a.verdict.value} score={a.score}; reason={a.reason[:70]}")
    else:
        _fail(gate, f"not applicable through the real engine: {a}")


def g_tracer_control() -> None:
    gate = "V-HF-TRACER-CONTROL"
    with _Env(None):
        neg = _hf_result(REST_REFACTOR)
        pos = _hf_result(ONBOARDING)
    if (neg is not None and neg.verdict is Verdict.NOT_APPLICABLE) and _applicable(pos):
        _ok(gate, f"REST refactor -> {neg.verdict.value}; onboarding -> {pos.verdict.value} "
                  "(engine answers both ways)")
    else:
        _fail(gate, f"neg={neg} pos={pos}")


def g_kill_switch() -> None:
    gate = "V-HF-KILL-SWITCH"
    with _Env("off"):
        off = _hf_result(ONBOARDING)
    with _Env(None):
        on = _hf_result(ONBOARDING)
    if (off is not None and off.verdict is Verdict.NOT_APPLICABLE
            and "CPP_HF_VALUE" in off.reason and _applicable(on)):
        _ok(gate, f"off -> NOT_APPLICABLE ({off.reason[:60]}); unset -> {on.verdict.value}")
    else:
        _fail(gate, f"off={off} on={on}")


def _fold(s: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKD", s)
                   if not unicodedata.combining(ch))


def _cls(prompt, files=None, kind=""):
    with _Env(None):
        return HF.classify(prompt, files, kind)


EN_POS = ("Build a signup flow and welcome screen for new users",
          "Improve the customer dashboard empty state",
          "Design the landing page for the mobile app")
ES_POS = ("Diseña la pantalla de bienvenida y la configuración inicial para usuarios nuevos",
          "Mejora el panel de control de la aplicación para clientes")
NEG = ("Add pagination to the REST API endpoint",
       "Publish the python library to the package index",
       "Add a --json flag to the CLI",
       "Create a database migration for the orders table",
       "Rotate the cron worker logs",
       "Agrega paginación al endpoint de la API",
       "Actualiza la biblioteca de utilidades")


def g_lex_en() -> None:
    gate = "V-HF-LEX-EN"
    bad = [p for p in EN_POS if _cls(p).state != "applicable" or not _cls(p).evidence]
    if not bad:
        _ok(gate, f"{len(EN_POS)} EN end-user prompts applicable, each with evidence")
    else:
        _fail(gate, f"not applicable-with-evidence: {bad}")


def g_lex_es() -> None:
    gate = "V-HF-LEX-ES"
    bad = [p for p in ES_POS if _cls(p).state != "applicable"]
    if not bad:
        _ok(gate, f"{len(ES_POS)} ES prompts (accents present) applicable")
    else:
        _fail(gate, f"not applicable: {bad}")


def g_lex_es_folded() -> None:
    gate = "V-HF-LEX-ES-FOLDED"
    diffs = []
    for p in ES_POS + NEG[5:]:
        a, b = _cls(p), _cls(_fold(p))
        if (a.state, a.kind, a.evidence) != (b.state, b.kind, b.evidence):
            diffs.append((p, a.state, b.state))
    folded_pos = _cls(_fold(ES_POS[0])).state == "applicable"
    if not diffs and folded_pos:
        _ok(gate, "accents present and stripped give identical state/kind/evidence "
                  "(positive and negative prompts)")
    else:
        _fail(gate, f"diffs={diffs} folded_pos={folded_pos}")


def g_negatives() -> None:
    gate = "V-HF-NEGATIVES"
    not_neg = [p for p in NEG if _cls(p).state != "not_applicable"]
    pos_ok = all(_cls(p).state == "applicable" for p in EN_POS + ES_POS)
    if not not_neg and pos_ok:
        _ok(gate, f"{len(NEG)} headless/library/CLI/migration/cron EN+ES prompts "
                  f"not_applicable; paired {len(EN_POS) + len(ES_POS)} positives applicable")
    else:
        _fail(gate, f"wrongly not not_applicable: {not_neg}; positives_ok={pos_ok}")


def g_changed_files() -> None:
    gate = "V-HF-CHANGED-FILES"
    pos = ["src/onboarding/page.html", "app/screens/Welcome.tsx", "web/landing/index.html"]
    neg = ["src/api/handlers.py", "lib/utils.py", "cmd/main.go", "migrations/0007_add_col.sql"]
    bad_pos = [f for f in pos if _cls("", [f]).state != "applicable"]
    bad_neg = [f for f in neg if _cls("", [f]).state != "not_applicable"]
    with _Env(None):
        eng = _hf_result("Tidy things up", ["src/onboarding/page.html"])
        eng_neg = _hf_result("Tidy things up", ["src/api/handlers.py"])
    if (not bad_pos and not bad_neg and _applicable(eng)
            and eng_neg is not None and eng_neg.verdict is Verdict.NOT_APPLICABLE):
        _ok(gate, f"{len(pos)} user-facing files applicable, {len(neg)} headless files "
                  "not_applicable; real engine selects on a silent prompt")
    else:
        _fail(gate, f"bad_pos={bad_pos} bad_neg={bad_neg} eng={eng} eng_neg={eng_neg}")


def g_contradiction_unknown() -> None:
    gate = "V-HF-CONTRADICTION-UNKNOWN"
    a = _cls("Write the CLI tool", ["app/screens/Welcome.tsx"])
    b = _cls("Add a CLI flag for the onboarding screen")
    ok_a = (a.state == "unknown"
            and any("headless" in r for r in a.reasons)
            and any("end-user" in r for r in a.reasons))
    ctrl = _cls("Write the CLI tool", ["cmd/main.go"]).state == "not_applicable"
    if ok_a and b.state == "unknown" and ctrl:
        _ok(gate, "prompt-vs-files and prompt-vs-prompt contradictions are unknown with both "
                  "sides named; agreeing control is not_applicable")
    else:
        _fail(gate, f"a={a} b={b} ctrl={ctrl}")


def g_declared_kind() -> None:
    gate = "V-HF-DECLARED-KIND"
    silent_user = _cls("Tidy things up", None, "end_user")
    contra = _cls(ONBOARDING, None, "headless")
    junk = _cls("Tidy things up", None, "banana")
    agree = _cls(ONBOARDING, None, "end_user")
    if (silent_user.state == "applicable" and contra.state == "unknown"
            and junk.state == "not_applicable"
            and any("banana" in r for r in junk.reasons) and agree.state == "applicable"):
        _ok(gate, "declared end_user selects; declared headless vs end-user prompt is unknown "
                  "(never an override); junk kind ignored with a recorded reason")
    else:
        _fail(gate, f"silent_user={silent_user} contra={contra} junk={junk} agree={agree}")


def g_absence() -> None:
    gate = "V-HF-ABSENCE"
    e = _cls("")
    pos = _cls(ONBOARDING)
    if e.state == "not_applicable" and "no surface signal" in e.reasons and not e.evidence \
            and pos.state == "applicable":
        _ok(gate, "empty prompt + no files -> not_applicable 'no surface signal'; "
                  "positive control applicable")
    else:
        _fail(gate, f"empty={e} pos={pos}")


def g_robust() -> None:
    gate = "V-HF-ROBUST"
    cases = [(None, None), (42, None), ([["nested"]], None), ({"a": 1}, None),
             ("x" * 500000, None), ("ok", "src/onboarding/page.html"),
             ("ok", [[1], None, 3, b"bytes", {"p": 1}]),
             ("ok", ["a/b/c.py"] * 5000)]
    try:
        outs = [_cls(d, f) for d, f in cases]
        unread = _cls(42, ["src/onboarding/page.html"])
        absent = _cls(None, ["src/onboarding/page.html"])
    except Exception as exc:  # noqa: BLE001
        _fail(gate, f"raised {type(exc).__name__}: {exc}")
        return
    if (all(isinstance(o, HF.Surface) for o in outs) and unread.state == "unknown"
            and absent.state == "applicable"):
        _ok(gate, f"{len(cases)} hostile inputs return a Surface; unreadable prompt + user file "
                  "is unknown, absent prompt (None) + same file is applicable")
    else:
        _fail(gate, f"unread={unread} absent={absent}")


def g_unknown_not_applicable() -> None:
    gate = "V-HF-UNKNOWN-NOT-APPLICABLE"
    with _Env(None):
        unk = _hf_result("Add a CLI flag for the onboarding screen")
        pos = _hf_result(ONBOARDING)
    if (unk is not None and unk.verdict is Verdict.NOT_APPLICABLE
            and unk.reason.startswith("unknown") and unk.factors.get("surface") == "unknown"
            and _applicable(pos) and pos.factors.get("surface") == "applicable"):
        _ok(gate, f"engine: unknown -> NOT_APPLICABLE, reason {unk.reason[:48]!r}, "
                  "factors.surface=unknown; applicable control carries factors.surface=applicable")
    else:
        _fail(gate, f"unk={unk} pos={pos}")


def g_gate_path_safe() -> None:
    gate = "V-HF-GATE-PATH-SAFE"
    base = {c.id: c for c in load_contracts()}[HF_ID].to_dict()
    hostile = ("os:getcwd", "modules.nonexistent_zz:f",
               "modules.capability_runtime.human_first:nope",
               "modules.capability_runtime.human_first:enabled")
    bad = []
    with _Env(None):
        for path in hostile:
            c = from_dict({**base, "surface_gate": path})
            a = evaluate_all(MissionContext(description=ONBOARDING), contracts=[c])[0]
            if (a.verdict is not Verdict.NOT_APPLICABLE
                    or not a.reason.startswith("surface gate unavailable")):
                bad.append((path, a.verdict.value, a.reason[:50]))
        pos = evaluate_all(MissionContext(description=ONBOARDING),
                           contracts=[from_dict(dict(base))])[0]
    if not bad and _applicable(pos):
        _ok(gate, f"{len(hostile)} hostile/broken gate paths -> 'surface gate unavailable' "
                  "(never a pass); the genuine path is applicable")
    else:
        _fail(gate, f"bad={bad} pos={pos}")


# --- Task 3: tier pass-through and invariance ------------------------------------------------
# The eight prompts tools/test_gsd_x.py uses, plus the headless negatives above. None of them
# concerns an end-user surface, so adding the new contract must change nothing about them.
GSDX_CORPUS = ("que hora es", "fix the typo in the readme",
               "wire the liveness module and register it so the gate can reach it",
               "is this done and ready to ship to production?",
               "deploy the plugin to the live server and restart it",
               "build a new institutional knowledge fabric for the whole estate",
               "add a column to the orders table and migrate existing rows",
               "integrate the capability runtime with the done gate and verify it")
NON_APPLICABLE_CORPUS = GSDX_CORPUS + NEG
_EVIDENCE_SETS = (["source", "tests"], [])


def _contracts_without_hf():
    """A temporary copy of the real contracts directory minus the new contract. The real
    directory is never edited."""
    import shutil
    import tempfile
    from modules.capability_runtime.contract import CONTRACTS_DIR
    td = tempfile.TemporaryDirectory()
    for p in Path(CONTRACTS_DIR).glob("*.json"):
        if p.stem != HF_ID:
            shutil.copy2(p, Path(td.name) / p.name)
    return td


def g_tier_passthrough() -> None:
    gate = "V-HF-TIER-PASSTHROUGH"
    from modules.gsd_x import tier
    silent = "Tidy things up"
    with _Env(None):
        with_files = tier.classify_prompt(silent, evidence=["source"],
                                          changed_files=["src/onboarding/page.html"])
        without = tier.classify_prompt(silent, evidence=["source"])
        default_eq = (tier.classify_prompt(silent, evidence=["source"], changed_files=None)
                      == without)
    drivers = [d[0] for d in with_files.drivers]
    if HF_ID in drivers and HF_ID not in [d[0] for d in without.drivers] and default_eq:
        _ok(gate, f"changed_files reaches the contract: tier={with_files.tier} drivers={drivers}; "
                  "same prompt without files omits it; changed_files=None == omitted")
    else:
        _fail(gate, f"with={with_files} without={without} default_eq={default_eq}")


def g_tier_invariant() -> None:
    gate = "V-HF-TIER-INVARIANT"
    from modules.gsd_x import tier
    diffs, hf_applicable = [], []
    with _Env(None), _contracts_without_hf() as tmp:
        for p in NON_APPLICABLE_CORPUS:
            a = _hf_result(p)
            if _applicable(a):
                hf_applicable.append(p)
            for ev in _EVIDENCE_SETS:
                real = tier.classify_prompt(p, evidence=ev)
                bare = tier.classify_prompt(p, contracts_dir=tmp, evidence=ev)
                if (real.tier, real.by_floor, real.abstained) != (
                        bare.tier, bare.by_floor, bare.abstained):
                    diffs.append((p, ev, real.tier, bare.tier))
        # positive control: a prompt that IS applicable must be able to move the tier
        pos_real = tier.classify_prompt(ONBOARDING, evidence=["source", "tests"])
        pos_bare = tier.classify_prompt(ONBOARDING, contracts_dir=tmp,
                                        evidence=["source", "tests"])
    moved = pos_real.tier != pos_bare.tier or pos_real.drivers != pos_bare.drivers
    if not diffs and not hf_applicable and len(NON_APPLICABLE_CORPUS) >= 8 and moved:
        _ok(gate, f"{len(NON_APPLICABLE_CORPUS)} non-applicable prompts x {len(_EVIDENCE_SETS)} "
                  f"evidence sets resolve to the same tier with and without the contract; "
                  f"applicable control moves it ({pos_bare.tier} -> {pos_real.tier})")
    else:
        _fail(gate, f"diffs={diffs} hf_applicable={hf_applicable} control_moved={moved}")


def g_existing_contracts_unchanged() -> None:
    gate = "V-HF-EXISTING-CONTRACTS-UNCHANGED"

    def snapshot(contracts_dir, prompt):
        ctx = MissionContext(description=prompt, available_evidence=["source", "tests"])
        return {a.capability_id: (a.verdict, a.score, a.reason)
                for a in evaluate_all(ctx, contracts_dir=contracts_dir)
                if a.capability_id != HF_ID}

    diffs, checked = [], 0
    with _Env(None), _contracts_without_hf() as tmp:
        for p in NON_APPLICABLE_CORPUS + (ONBOARDING,):
            a, b = snapshot(None, p), snapshot(tmp, p)
            checked += len(b)
            if a != b:
                diffs.append(p)
        ids_real = {c.id for c in load_contracts()} - {HF_ID}
        ids_bare = {c.id for c in load_contracts(tmp)}
    if not diffs and ids_real == ids_bare and checked > 0:
        _ok(gate, f"{len(ids_bare)} pre-existing contracts give identical verdict/score/reason "
                  f"on {len(NON_APPLICABLE_CORPUS) + 1} prompts ({checked} comparisons)")
    else:
        _fail(gate, f"diffs={diffs} ids_equal={ids_real == ids_bare}")


def g_retirement_covered() -> None:
    gate = "V-HF-RETIREMENT-COVERED"
    from modules.capability_runtime import retirement as R

    def unaccounted(contracts):
        ids = {c.id for c in contracts}
        covered = set(R.PROBES) | set(R.EXTERNAL_CONDITIONS)
        never = {v.contract_id for v in R.evaluate_all(contracts=contracts)
                 if v.status == R.NEVER}
        return ids - covered - never

    contracts = load_contracts()
    real = unaccounted(contracts)
    base = {c.id: c for c in contracts}[HF_ID].to_dict()
    control = from_dict({**base, "id": "hf_retirement_control",
                         "retirement_condition": "when nobody needs it any more"})
    ctrl = unaccounted([control])
    if HF_ID not in real and "hf_retirement_control" in ctrl:
        _ok(gate, f"{HF_ID} is accounted (never-retirement); control with a non-never condition "
                  f"is listed unaccounted; real unaccounted={sorted(real)}")
    else:
        _fail(gate, f"real={sorted(real)} control={sorted(ctrl)}")


# --------------------------------------------------------------------------------------
# HF-03: the design_gate value contract (plan 01-02). These gates drive the REAL
# tools/design_gate.design_gate on real DESIGN.md files in a temporary project, so the
# path measured is the path the PreToolUse hook crosses.
# --------------------------------------------------------------------------------------

# Golden SHA-256 values of the design_gate output WITHOUT any HFPE code, over these two
# fixtures judged from inside their own temp project by project-relative path so no machine
# path enters the output. Each pair is (sha256 of json.dumps(result, sort_keys=True,
# ensure_ascii=False), sha256 of the rendered text). On main they were captured at base
# e553499e5 (the tip of plan 01-01). This branch carries the port onto
# feature/knowledge-acquisition, whose design_gate differs from main's independently of HFPE,
# so the values are re-captured on feature fc5b677cb (before the port), and CPP_HF_VALUE=off
# on the port reproduces them byte for byte (measured on GEX44, 2026-12-06).
GOLDEN_FIXTURES = {
    "plain": ("---\nfamily: F2\ndescription: Heritage editorial, type-led, minimal motion\n"
              "fonts:\n  - Fraunces\ncolors:\n  - \"#1a1a1a\"\n---\n# Design\n",
              "5b817f22b689cba03264980a497190d28a6b38d050edcc5e60a0301fea650c9d",
              "29bd3d5cdbbb10495541e6a58bc28c13cea47d7c48f7f64f34e01f0027258389"),
    "experience": ("---\nfamily: F2\ndescription: Heritage editorial\nfonts:\n  - Fraunces\n"
                   "experience:\n  expressiveness: none\n  motion_budget: none\n---\n# Design\n",
                   "82613b936f0518c06c69b94be68493171344f5b84c1f8c8effa36f36f7530f46",
                   "3b4089c60a87e9f4186ba1bd6c5b4cd6a0bc40c78b8324e8e1f3dab1bc5f089f"),
}
GOLDEN_SURFACE = "src/page.html"


def _design(front: str) -> str:
    """A sound DESIGN.md (APPROVE, 100, is_done True without the value axis) plus `front`
    extra front-matter lines. `aesthetic_family`/`fontFamily`/`neutral` are the keys the
    gate actually reads."""
    return ("---\naesthetic_family: F2\n" + front +
            "typography:\n  headline:\n    fontFamily: Fraunces\n"
            "colors:\n  primary: \"#7a2e1d\"\n  neutral: \"#f6f1e7\"\n---\n# Design\n")


END_USER_FRONT = ("surface_kind: end_user\n"
                  "description: Warm editorial research notes for new customers\n")
VALID_LIVE = ("value:\n  role: new customer\n  goal: see their own first report\n"
              "  first_value: first report generated and delivered\n"
              "  value_kind: live\n  evidence: effect_receipt\n")
VALID_SAMPLE = ("value:\n  role: evaluator\n  goal: understand what a report looks like\n"
                "  first_value: a sample report rendered from fixture data\n"
                "  value_kind: sample\n  evidence: sample\n")


def _design_value(block: str, front: str = END_USER_FRONT) -> str:
    """Like _design, with a `value:` block placed AFTER the front-matter keys but still
    inside the fence (a top-level key, sibling of experience:)."""
    doc = _design(front)
    return doc.replace("---\n# Design\n", block + "---\n# Design\n")


@contextlib.contextmanager
def _project(doc):
    """A temp project holding `doc` (str or bytes, written byte-exact so CRLF survives);
    the cwd is the project so the gate sees project-relative paths."""
    prior = os.getcwd()
    with tempfile.TemporaryDirectory(prefix="hfv-") as d:
        os.chdir(d)
        try:
            Path("DESIGN.md").write_bytes(doc if isinstance(doc, bytes) else doc.encode("utf-8"))
            yield d
        finally:
            os.chdir(prior)


def _gate(doc, surface=None, env=None) -> dict:
    with _project(doc):
        with _Env(env):
            return DG.design_gate("DESIGN.md", surface=surface)


def _sha(obj) -> str:
    return hashlib.sha256(obj.encode("utf-8")).hexdigest()


def g_value_tracer() -> None:
    gate = "V-HF-VALUE-TRACER"
    doc = _design(END_USER_FRONT)
    off = _gate(doc, env="off")
    on = _gate(doc)
    good = _gate(_design_value(VALID_LIVE))
    if (off["is_done"] is True and "value_state" not in off
            and on["is_done"] is False and on.get("value_state") == "breached"
            and good.get("value_state") == "declared" and good["is_done"] is True):
        _ok(gate, f"end-user DESIGN.md, no value: -> is_done False, value_state breached; "
                  f"same document with kill switch -> is_done True; with a valid value: -> "
                  f"declared, is_done True (problems={on['value_problems']})")
    else:
        _fail(gate, f"off={off['is_done']},{off.get('value_state')} "
                    f"on={on['is_done']},{on.get('value_state')} "
                    f"good={good['is_done']},{good.get('value_state')}")


def g_value_not_scored() -> None:
    gate = "V-HF-VALUE-NOT-SCORED"
    doc = _design(END_USER_FRONT)
    off, on = _gate(doc, env="off"), _gate(doc)
    same = (on["score"] == off["score"] and on["verdict"] == off["verdict"]
            and on["critical"] == off["critical"] and on["major"] == off["major"]
            and on["minor"] == off["minor"])
    breach = [f for f in on["hard_filters"] if f.get("criterion") == "human-first-value"]
    if (same and on["verdict"] == "APPROVE" and len(breach) == 1
            and breach[0]["severity"] == "" and breach[0]["passed"] is False):
        _ok(gate, f"score={on['score']} verdict={on['verdict']} identical with and without the "
                  f"axis; the filter is passed=False severity='' (report-only), no deduction")
    else:
        _fail(gate, f"same={same} on={on['score']}/{on['verdict']} off={off['score']}/"
                    f"{off['verdict']} breach={breach}")


def g_value_non_applicable_unassessed() -> None:
    gate = "V-HF-VALUE-NON-APPLICABLE-UNASSESSED"
    visual = _design("description: Heritage editorial, type-led, minimal motion\n")
    headless = _design("surface_kind: headless\ndescription: REST API for report export\n")
    on_v, off_v = _gate(visual), _gate(visual, env="off")
    on_h, off_h = _gate(headless), _gate(headless, env="off")
    # positive control: the same visual document made end-user DOES breach
    ctrl = _gate(_design(END_USER_FRONT))
    ok = ("value_state" not in on_v and "value_state" not in on_h
          and json.dumps(on_v, sort_keys=True) == json.dumps(off_v, sort_keys=True)
          and json.dumps(on_h, sort_keys=True) == json.dumps(off_h, sort_keys=True)
          and on_v["is_done"] is True and on_h["is_done"] is True
          and DG._render(on_v) == DG._render(off_v)
          and ctrl.get("value_state") == "breached")
    if ok:
        _ok(gate, "visual-identity and headless documents: no value_state key, result and "
                  "rendered text identical to the kill-switched run, is_done True; control "
                  "end-user document breached")
    else:
        _fail(gate, f"on_v={on_v.get('value_state')} on_h={on_h.get('value_state')} "
                    f"ctrl={ctrl.get('value_state')}")


def g_value_killswitch_identical() -> None:
    gate = "V-HF-VALUE-KILLSWITCH-IDENTICAL"
    bad = []
    for name, (doc, g_json, g_text) in GOLDEN_FIXTURES.items():
        out = _gate(doc, surface=GOLDEN_SURFACE, env="off")
        j = _sha(json.dumps(out, sort_keys=True, ensure_ascii=False))
        t = _sha(DG._render(out))
        if (j, t) != (g_json, g_text):
            bad.append(f"{name}: json={j[:12]} text={t[:12]}")
    # positive control: the goldens are able to differ -- a different document must not match
    other = _gate(_design(END_USER_FRONT), surface=GOLDEN_SURFACE, env="off")
    sensitive = _sha(json.dumps(other, sort_keys=True, ensure_ascii=False)) != \
        GOLDEN_FIXTURES["plain"][1]
    if not bad and sensitive:
        _ok(gate, f"CPP_HF_VALUE=off output (JSON and rendered text) of {len(GOLDEN_FIXTURES)} "
                  f"fixtures matches the SHA-256 goldens of the pre-HFPE design_gate; a "
                  f"different document does not match them")
    else:
        _fail(gate, f"mismatch={bad} sensitive={sensitive}")


def g_value_isolation() -> None:
    gate = "V-HF-VALUE-ISOLATION"
    doc = _design(END_USER_FRONT)
    base = _gate(doc, env="off")
    real = HF.classify

    def boom(*a, **k):
        raise RuntimeError("injected classifier fault")

    HF.classify = boom
    try:
        hit = _gate(doc)
    finally:
        HF.classify = real
    rest_equal = all(hit[k] == base[k] for k in base if k not in ("parsed",)) \
        and hit["parsed"] == base["parsed"]
    after = _gate(doc)
    if ("value_state" not in hit and hit.get("value_unevaluated") == "RuntimeError"
            and rest_equal and hit["is_done"] is True
            and after.get("value_state") == "breached"):
        _ok(gate, "classifier fault -> no value_state, value_unevaluated=RuntimeError, every "
                  "other key equal to the kill-switched result; fault removed -> breached "
                  "again (the isolation is not a permanent off switch)")
    else:
        _fail(gate, f"value_state={hit.get('value_state')} unevaluated="
                    f"{hit.get('value_unevaluated')} rest_equal={rest_equal} "
                    f"after={after.get('value_state')}")


def _vb(**over) -> str:
    """A `value:` block from a complete live base with fields overridden or (None) removed."""
    base = {"role": "new customer", "goal": "see their own first report",
            "first_value": "first report generated and delivered",
            "value_kind": "live", "evidence": "effect_receipt"}
    base.update(over)
    return "value:\n" + "".join(f"  {k}: {v}\n" for k, v in base.items() if v is not None)


def _vstate(block: str, front: str = END_USER_FRONT):
    out = _gate(_design_value(block, front))
    return out.get("value_state"), out.get("value_problems") or [], out


def g_value_live() -> None:
    gate = "V-HF-VALUE-LIVE"
    st, probs, out = _vstate(VALID_LIVE)
    neg_st, neg_probs, _ = _vstate(_vb(evidence="none"))
    if st == "declared" and not probs and out["is_done"] is True \
            and neg_st == "breached" and neg_probs:
        _ok(gate, "complete live value (effect_receipt) -> declared, no problems, is_done True; "
                  "paired live+evidence none -> breached")
    else:
        _fail(gate, f"st={st} probs={probs} neg={neg_st}/{neg_probs}")


def g_value_sample() -> None:
    gate = "V-HF-VALUE-SAMPLE"
    st, probs, out = _vstate(VALID_SAMPLE)
    neg_st, _, _ = _vstate(_vb(value_kind="sample", evidence="effect_receipt"))
    if st == "declared" and not probs and out["is_done"] is True and neg_st == "breached":
        _ok(gate, "complete sample value (evidence sample) -> declared, is_done True; "
                  "paired sample+effect_receipt -> breached")
    else:
        _fail(gate, f"st={st} probs={probs} neg={neg_st}")


def g_value_required_fields() -> None:
    gate = "V-HF-VALUE-REQUIRED-FIELDS"
    bad = []
    for field in ("role", "goal", "first_value", "value_kind", "evidence"):
        st, probs, out = _vstate(_vb(**{field: None}))
        if not (st == "breached" and out["is_done"] is False
                and any(f"missing required field {field}" == p for p in probs)):
            bad.append(f"{field}: {st} {probs}")
    ok_st, ok_probs, _ = _vstate(_vb())
    if not bad and ok_st == "declared" and not ok_probs:
        _ok(gate, "each of role, goal, first_value, value_kind, evidence missing in turn -> "
                  "breached and named; the complete block -> declared")
    else:
        _fail(gate, f"unnamed={bad} control={ok_st}/{ok_probs}")


def g_value_live_needs_receipt() -> None:
    gate = "V-HF-VALUE-LIVE-NEEDS-RECEIPT"
    r = {e: _vstate(_vb(evidence=e)) for e in ("none", "sample", "effect_receipt")}
    needs = all(any("needs an effect receipt" in p for p in r[e][1]) for e in ("none", "sample"))
    if needs and r["effect_receipt"][0] == "declared":
        _ok(gate, "live + evidence none and live + evidence sample -> 'needs an effect "
                  "receipt'; live + effect_receipt -> declared")
    else:
        _fail(gate, f"{ {e: (r[e][0], r[e][1]) for e in r} }")


def g_value_sample_no_receipt() -> None:
    gate = "V-HF-VALUE-SAMPLE-NO-RECEIPT"
    bad = _vstate(_vb(value_kind="sample", evidence="effect_receipt"))
    good = _vstate(_vb(value_kind="sample", evidence="none"))
    if (bad[0] == "breached" and any("cannot carry an effect receipt" in p for p in bad[1])
            and good[0] == "declared"):
        _ok(gate, "sample + effect_receipt -> 'cannot carry an effect receipt'; sample + "
                  "evidence none -> declared")
    else:
        _fail(gate, f"bad={bad[0]}/{bad[1]} good={good[0]}/{good[1]}")


ACTIVITY_PAIRS = (
    # (activity phrase, paired real-value phrase)
    ("click", "first report generated and delivered"),
    ("install", "workspace created and ready to use"),
    ("dismiss", "invoice emailed to the customer"),
    ("page view", "first report generated and delivered"),
    ("viewed the page", "dashboard populated with their own data"),
    ("request queued", "export file delivered to their inbox"),
    ("submitted", "first report generated and delivered"),
    ("clic", "primer informe generado y entregado"),
    ("instalación", "espacio de trabajo creado y listo"),
    ("descartar", "factura enviada al cliente"),
    ("vista de página", "informe entregado en su bandeja"),
)


def g_value_activity_not_value() -> None:
    gate = "V-HF-VALUE-ACTIVITY-NOT-VALUE"
    leaked, blocked = [], []
    for act, real in ACTIVITY_PAIRS:
        a_st, a_probs, _ = _vstate(_vb(first_value=act))
        r_st, r_probs, _ = _vstate(_vb(first_value=real))
        if not (a_st == "breached" and any("activity" in p for p in a_probs)):
            leaked.append(act)
        if r_st != "declared" or r_probs:
            blocked.append(real)
    if not leaked and not blocked:
        _ok(gate, f"{len(ACTIVITY_PAIRS)} activity phrases (EN+ES: click, install, dismiss, "
                  f"page view, queued request, submitted, clic, instalacion, descartar, vista "
                  f"de pagina) breach; each paired real-value phrase is declared")
    else:
        _fail(gate, f"activity accepted={leaked} real value refused={blocked}")


def g_value_ttv_basis() -> None:
    gate = "V-HF-VALUE-TTV-BASIS"
    no_basis = _vstate(_vb(time_to_value_minutes="5"))
    with_basis = _vstate(_vb(time_to_value_minutes="5", time_to_value_basis="measured, p50 of 40 sessions"))
    negative = _vstate(_vb(time_to_value_minutes="-2", time_to_value_basis="estimate"))
    nonnum = _vstate(_vb(time_to_value_minutes="soon", time_to_value_basis="estimate"))
    absent = _vstate(_vb())
    ok = (no_basis[0] == "breached" and any("time_to_value_basis" in p for p in no_basis[1])
          and with_basis[0] == "declared" and not with_basis[1]
          and negative[0] == "breached" and nonnum[0] == "breached" and absent[0] == "declared")
    if ok:
        _ok(gate, "ttv without basis breaches; with basis declared; negative and non-numeric "
                  "breach; ttv absent is fine (absent is not zero)")
    else:
        _fail(gate, f"no_basis={no_basis[:2]} with={with_basis[:2]} neg={negative[0]} "
                    f"nonnum={nonnum[0]} absent={absent[0]}")


def g_value_unknown_keys() -> None:
    gate = "V-HF-VALUE-UNKNOWN-KEYS"
    st, probs, out = _vstate(_vb(colour_of_sky="blue"))
    bad_kind = _vstate(_vb(value_kind="maybe"))
    bad_evid = _vstate(_vb(evidence="trust_me"))
    if (st == "declared" and not probs and out["is_done"] is True
            and out.get("value_warnings") == ["unknown key colour_of_sky"]
            and "warnings: unknown key colour_of_sky" in DG._render(out)
            and bad_kind[0] == "breached" and bad_evid[0] == "breached"):
        _ok(gate, "an unknown key is a named warning (declared, is_done True, rendered); an "
                  "unknown value_kind and an unknown evidence word breach")
    else:
        _fail(gate, f"st={st} probs={probs} warn={out.get('value_warnings')} "
                    f"kind={bad_kind[0]} evid={bad_evid[0]}")


def g_value_misplaced_nested() -> None:
    gate = "V-HF-VALUE-MISPLACED-NESTED"
    exp_only = "experience:\n  expressiveness: none\n  motion_budget: none\n"
    nested = exp_only + "  value:\n    role: new customer\n    goal: x\n"
    a = _gate(_design_value(exp_only, "description: Heritage editorial\n"), env=None)
    b = _gate(_design_value(nested, "description: Heritage editorial\n"), env=None)
    # the existing experience result must be identical with and without the nested block
    same_exp = (a["parsed"]["experience"] == b["parsed"]["experience"]
                and a["experience_state"] == b["experience_state"]
                and [f for f in a["hard_filters"] if f["criterion"] == "experience-contract"]
                == [f for f in b["hard_filters"] if f["criterion"] == "experience-contract"])
    c = _gate(_design_value(nested, END_USER_FRONT))
    probs = c.get("value_problems") or []
    # control: a document that never nested anything reports no misplacement
    d = _vstate(VALID_LIVE)
    if (same_exp and any("top-level key" in p for p in probs) and c["is_done"] is False
            and not any("top-level key" in p for p in d[1])):
        _ok(gate, "value: nested under experience: is reported ('must be a top-level key'); the "
                  "experience result (parsed, state, filter) is identical with and without it; "
                  "a correctly placed block reports no misplacement")
    else:
        _fail(gate, f"same_exp={same_exp} probs={probs} ctrl={d[1]}")


def g_value_line_endings() -> None:
    gate = "V-HF-VALUE-LINE-ENDINGS"
    lf = _design_value(VALID_LIVE)
    crlf = lf.replace("\n", "\r\n").encode("utf-8")
    tabs = lf.replace("\n  ", "\n\t").encode("utf-8")
    no_nl = lf.rstrip("\n").encode("utf-8")
    ref = _gate(lf)
    res = {"crlf": _gate(crlf), "tabs": _gate(tabs), "no_trailing_newline": _gate(no_nl)}
    bad = [k for k, v in res.items()
           if (v.get("value_state"), v.get("value_problems")) !=
           (ref.get("value_state"), ref.get("value_problems"))]
    if not bad and ref["value_state"] == "declared":
        _ok(gate, "CRLF, tab-indented and no-trailing-newline documents give the same "
                  "value_state/problems as the LF reference (declared)")
    else:
        _fail(gate, f"differ={bad} ref={ref.get('value_state')}")


# --------------------------------------------------------------------------------------
# HF-04: value_receipt.verify_receipt -- pure, typed, versioned, never raises.
# --------------------------------------------------------------------------------------
NOW = 1_800_000_000.0                      # a fixed instant; the verifier owns no clock
AUTH = frozenset({"billing-service", "report-service"})


def _receipt(**over):
    base = {"schema": VR.SCHEMA, "event": "report_delivered", "subject": "acct-42",
            "effect": "report 7 delivered to inbox", "observed_at": NOW - 30,
            "source": "server", "idempotency_key": "key-0001", "authority": "report-service",
            "kind": "live"}
    base.update(over)
    return {k: v for k, v in base.items() if v is not None}


def _verify(receipt, **over):
    kw = dict(expected_event="report_delivered", authorities=AUTH, now=NOW,
              max_age_seconds=3600, seen_keys=frozenset())
    kw.update(over)
    return VR.verify_receipt(receipt, **kw)


def g_receipt_accept() -> None:
    gate = "V-HF-RECEIPT-ACCEPT"
    v = _verify(_receipt())
    # an ISO-8601 observed_at (NOW is 2027-01-15T08:00:00Z) reads the same as epoch seconds
    iso = _verify(_receipt(observed_at="2027-01-15T07:59:30Z"))
    garbage = _verify(_receipt(observed_at="yesterday-ish"))
    if (v.status == "accepted" and not v.reasons and v.fields_checked
            and iso.status == "accepted" and garbage.status == "rejected"):
        _ok(gate, f"well-formed {VR.SCHEMA} receipt -> accepted, no reasons, "
                  f"{len(v.fields_checked)} fields checked; ISO-8601 observed_at accepted, "
                  f"unreadable observed_at rejected")
    else:
        _fail(gate, f"status={v.status} reasons={v.reasons} iso={iso.status}/{iso.reasons}")


def g_receipt_missing() -> None:
    gate = "V-HF-RECEIPT-MISSING"
    missing = [_verify(None), _verify({}), _verify("receipt")]
    named = []
    for f in ("event", "subject", "effect", "observed_at", "source", "idempotency_key",
              "authority", "kind"):
        v = _verify(_receipt(**{f: None}))
        named.append(v.status == "rejected" and any(f in r for r in v.reasons))
    if all(m.status == "rejected" for m in missing) and all(named):
        _ok(gate, "None, empty, non-mapping and each of 8 required fields missing -> rejected, "
                  "field named; the complete receipt is accepted (paired)")
    else:
        _fail(gate, f"missing={[m.status for m in missing]} named={named}")


def g_receipt_version() -> None:
    gate = "V-HF-RECEIPT-VERSION"
    bad = [_verify(_receipt(schema=s)) for s in ("hfpe.value_receipt/2", "other/1", "", 1)]
    gone = _verify(_receipt(schema=None))
    ok = _verify(_receipt())
    if all(b.status == "rejected" and any("schema" in r for r in b.reasons) for b in bad) \
            and gone.status == "rejected" and ok.status == "accepted":
        _ok(gate, "wrong version, foreign schema, empty, non-text and absent schema -> "
                  "rejected naming schema; hfpe.value_receipt/1 accepted")
    else:
        _fail(gate, f"{[b.status for b in bad]} gone={gone.status} ok={ok.status}")


def g_receipt_stale_future() -> None:
    gate = "V-HF-RECEIPT-STALE-FUTURE"
    stale = _verify(_receipt(observed_at=NOW - 3601))
    edge_old = _verify(_receipt(observed_at=NOW - 3600))
    future = _verify(_receipt(observed_at=NOW + 61))
    edge_new = _verify(_receipt(observed_at=NOW + 60))
    if (stale.status == "rejected" and any("stale" in r for r in stale.reasons)
            and edge_old.status == "accepted"
            and future.status == "rejected" and any("future" in r for r in future.reasons)
            and edge_new.status == "accepted"):
        _ok(gate, "1s beyond max_age -> stale; exactly at max_age -> accepted; 1s beyond the "
                  "60s skew -> future-dated; exactly at the skew -> accepted")
    else:
        _fail(gate, f"stale={stale.status} edge_old={edge_old.status} future={future.status} "
                    f"edge_new={edge_new.status}")


def g_receipt_duplicate() -> None:
    gate = "V-HF-RECEIPT-DUPLICATE"
    seen = {"key-0001", "key-0002"}
    before = set(seen)
    dup = _verify(_receipt(), seen_keys=seen)
    fresh = _verify(_receipt(idempotency_key="key-9999"), seen_keys=seen)
    lst = ["key-0001"]
    _verify(_receipt(idempotency_key="key-5"), seen_keys=lst)
    if (dup.status == "rejected" and any("duplicate" in r for r in dup.reasons)
            and fresh.status == "accepted" and seen == before and lst == ["key-0001"]):
        _ok(gate, "a seen idempotency key -> rejected; a fresh key -> accepted; seen_keys "
                  "(set and list) unchanged after accepting")
    else:
        _fail(gate, f"dup={dup.status} fresh={fresh.status} seen={seen} lst={lst}")


def g_receipt_unauthorized() -> None:
    gate = "V-HF-RECEIPT-UNAUTHORIZED"
    bad = _verify(_receipt(authority="marketing-site"))
    ok = _verify(_receipt(authority="billing-service"))
    if bad.status == "rejected" and any("authority" in r for r in bad.reasons) \
            and ok.status == "accepted":
        _ok(gate, "an authority outside the allowed set -> rejected; one inside -> accepted")
    else:
        _fail(gate, f"bad={bad.status}/{bad.reasons} ok={ok.status}")


def g_receipt_no_authority_unknown() -> None:
    gate = "V-HF-RECEIPT-NO-AUTHORITY-UNKNOWN"
    cases = [_verify(_receipt(), authorities=a) for a in (None, (), frozenset(), [])]
    bad_and_none = _verify(_receipt(source="client"), authorities=None)
    with_auth = _verify(_receipt())
    if (all(c.status == "unknown" for c in cases) and bad_and_none.status == "rejected"
            and with_auth.status == "accepted"):
        _ok(gate, "no authority supplied (None, (), frozenset(), []) -> unknown, never "
                  "accepted; a receipt that is also malformed is still rejected; with an "
                  "authority the same receipt is accepted")
    else:
        _fail(gate, f"{[c.status for c in cases]} {bad_and_none.status} {with_auth.status}")


def g_receipt_client_asserted() -> None:
    gate = "V-HF-RECEIPT-CLIENT-ASSERTED"
    bad = [_verify(_receipt(source=s)) for s in ("client", "browser", "device", "", "Client")]
    gone = _verify(_receipt(source=None))
    ok = _verify(_receipt(source="server"))
    if all(b.status == "rejected" and any("client-asserted" in r or "source" in r
                                          for r in b.reasons) for b in bad) \
            and gone.status == "rejected" and ok.status == "accepted":
        _ok(gate, "client, browser, device, empty and absent source -> rejected; server "
                  "accepted")
    else:
        _fail(gate, f"{[b.status for b in bad]} gone={gone.status} ok={ok.status}")


def g_receipt_sample_as_live() -> None:
    gate = "V-HF-RECEIPT-SAMPLE-AS-LIVE"
    sample = _receipt(kind="sample")
    as_live = _verify(sample)
    as_sample = _verify(sample, expected_kind="sample")
    live_ok = _verify(_receipt())
    if (as_live.status == "rejected" and any("sample" in r for r in as_live.reasons)
            and as_sample.status == "accepted" and live_ok.status == "accepted"):
        _ok(gate, "a sample receipt presented as live -> rejected; as sample -> accepted; a "
                  "live receipt as live -> accepted")
    else:
        _fail(gate, f"as_live={as_live.status} as_sample={as_sample.status}")


def g_receipt_activity_not_value() -> None:
    gate = "V-HF-RECEIPT-ACTIVITY-NOT-VALUE"
    acts = ("click", "install", "dismiss", "page_view", "request_queued", "clic")
    res = [_verify(_receipt(event=a), expected_event=a) for a in acts]
    real = _verify(_receipt())
    if all(r.status == "rejected" and any("activity" in x for x in r.reasons) for r in res) \
            and real.status == "accepted":
        _ok(gate, f"{len(acts)} activity events expected AND received -> rejected as activity, "
                  f"not value; a real effect event accepted")
    else:
        _fail(gate, f"{[r.status for r in res]} real={real.status}")


def g_receipt_event_mismatch() -> None:
    gate = "V-HF-RECEIPT-EVENT-MISMATCH"
    bad = _verify(_receipt(event="invoice_sent"))
    ok = _verify(_receipt(event="invoice_sent"), expected_event="invoice_sent")
    if bad.status == "rejected" and any("event" in r for r in bad.reasons) \
            and ok.status == "accepted":
        _ok(gate, "receipt event != expected event -> rejected; matching event -> accepted")
    else:
        _fail(gate, f"bad={bad.status}/{bad.reasons} ok={ok.status}")


def g_receipt_constant_zero() -> None:
    gate = "V-HF-RECEIPT-CONSTANT-ZERO"
    zero = _verify(_receipt(time_since_completed_ms=0))
    measured = _verify(_receipt(time_since_completed_ms=0, started_at=NOW - 31,
                                completed_at=NOW - 30))
    nonzero = _verify(_receipt(time_since_completed_ms=420))
    if (zero.status == "rejected" and any("constant" in r for r in zero.reasons)
            and measured.status == "accepted" and nonzero.status == "accepted"):
        _ok(gate, "time_since_completed_ms literal 0 with no measured start/end -> rejected "
                  "as a constant; the same 0 with both measured -> accepted; a non-zero "
                  "value -> accepted")
    else:
        _fail(gate, f"zero={zero.status} measured={measured.status} nonzero={nonzero.status}")


def g_receipt_robust() -> None:
    gate = "V-HF-RECEIPT-ROBUST"
    hostile = [None, "x", 0, [[[]]], {"schema": [1]}, {"schema": VR.SCHEMA, "event": {}},
               _receipt(observed_at=10 ** 400), _receipt(observed_at=float("nan")),
               _receipt(observed_at="not a date"), _receipt(idempotency_key=["a"]),
               _receipt(idempotency_key={"a": 1}), _receipt(event=["x"], subject=object()),
               _receipt(effect="e" * 10 ** 6)]
    raised, wrong = [], []
    for i, r in enumerate(hostile):
        try:
            v = _verify(r)
            if v.status == "accepted":
                wrong.append(i)
        except Exception as exc:  # noqa: BLE001
            raised.append((i, type(exc).__name__))
    odd_args = []
    for kw in ({"now": None}, {"now": "x"}, {"max_age_seconds": None}, {"seen_keys": 5},
               {"seen_keys": None}, {"authorities": 7}, {"expected_event": None}):
        try:
            _verify(_receipt(), **kw)
        except Exception as exc:  # noqa: BLE001
            odd_args.append((list(kw), type(exc).__name__))
    ctrl = _verify(_receipt())
    if not raised and not wrong and not odd_args and ctrl.status == "accepted":
        _ok(gate, f"{len(hostile)} hostile receipts and 7 hostile arguments never raise and "
                  f"are never accepted; the well-formed control is accepted")
    else:
        _fail(gate, f"raised={raised} accepted={wrong} odd_args={odd_args}")


# ---------------------------------------------------------------------------
# Mutation harness (HFPE plan 01-03). A gate nobody has seen fail is a rumour:
# plant a defect in a load-bearing place, run THIS file as a child, and require
# a NAMED V-HF gate to print FAIL. Pattern copied from test_gsd_x_mutation.py.
#
# The child is the same file run with HF_MUTATION_CHILD=1. In child mode the
# mutation section, the owner-matrix / documentation gates and the liveness gate
# (everything that reads the working tree through git) are skipped, so a child
# can never recurse and a mutant is judged only by the behavioural gates.
# ---------------------------------------------------------------------------
CHILD_ENV = "HF_MUTATION_CHILD"
CHILD_TIMEOUT = 60
_FAIL_LINE = re.compile(r"^  FAIL (V-HF-[A-Z0-9-]+):", re.M)


def _child_mode() -> bool:
    return os.environ.get(CHILD_ENV) == "1"


def _sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


class ChildRun:
    def __init__(self, rc, timed_out, stdout, stderr):
        self.rc = rc
        self.timed_out = timed_out
        self.stdout = stdout
        self.stderr = stderr
        self.failed_gates = _FAIL_LINE.findall(stdout or "")

    @property
    def clean(self) -> bool:
        """Exit 0, no FAIL line, and the summary line says every gate passed."""
        m = re.search(r"HF_PASS=(\d+)/(\d+)", self.stdout or "")
        return (self.rc == 0 and not self.timed_out and not self.failed_gates
                and bool(m) and m.group(1) == m.group(2))


def _run_child(cmd=None, timeout=CHILD_TIMEOUT) -> ChildRun:
    cmd = cmd or [sys.executable, "-B", str(Path(__file__).resolve())]
    env = {**os.environ, CHILD_ENV: "1", "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONIOENCODING": "utf-8"}
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, cwd=str(_ROOT),
                           env=env, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        return ChildRun(None, True, out, "")
    return ChildRun(p.returncode, False, p.stdout, p.stderr)


class MutResult:
    """status: CAUGHT | NOT_CAUGHT_BY_A_GATE | ANCHOR_INVALID | CHANGED_BY_OTHER_WRITER
    | RESTORE_MISMATCH"""

    def __init__(self, status, detail="", gates=(), restored=None, run=None):
        self.status = status
        self.detail = detail
        self.gates = list(gates)
        self.restored = restored
        self.run = run


def run_mutant(path: Path, anchor: str, replacement: str, child=None, between=None) -> MutResult:
    """Plant one defect, run the child, restore in `finally`.

    Fails closed: an anchor that does not occur exactly once edits nothing. The
    restore is conditional on the file still holding the bytes WE wrote; if it
    does not, another writer changed it and we refuse to clobber their work.
    `between(path)` is a test hook that simulates that other writer.
    """
    child = child or _run_child
    original = path.read_bytes()
    original_sha = _sha256(original)
    a, r = anchor.encode("utf-8"), replacement.encode("utf-8")
    if b"\r\n" in original:                      # match the file's own line endings
        a, r = a.replace(b"\n", b"\r\n"), r.replace(b"\n", b"\r\n")
    n = original.count(a)
    if n != 1:
        return MutResult("ANCHOR_INVALID", f"anchor occurs {n} times in {path.name}, need exactly 1; "
                         "nothing edited")
    mutated = original.replace(a, r, 1)
    if mutated == original:
        return MutResult("ANCHOR_INVALID", "replacement equals anchor; nothing to plant")
    mutated_sha = _sha256(mutated)
    run = None
    path.write_bytes(mutated)
    try:
        run = child()
        if between is not None:
            between(path)
    finally:
        current = path.read_bytes()
        if _sha256(current) == mutated_sha:
            path.write_bytes(original)
            restored = _sha256(path.read_bytes()) == original_sha
            other_writer = False
        else:
            restored, other_writer = False, True        # refuse to overwrite
    if other_writer:
        return MutResult("CHANGED_BY_OTHER_WRITER",
                         f"{path} changed during the run (neither original nor mutant bytes); "
                         "left untouched", run=run, restored=False)
    if not restored:
        return MutResult("RESTORE_MISMATCH", f"{path}: restored bytes differ from the original",
                         run=run, restored=False)
    if run is not None and not run.timed_out and run.rc not in (0, None) and run.failed_gates:
        return MutResult("CAUGHT", "", run.failed_gates, True, run)
    why = ("timed out" if run.timed_out else f"rc={run.rc}") + ", no named V-HF gate printed FAIL"
    if run.rc == 0:
        why = "child exited 0: the suite did not notice the defect"
    return MutResult("NOT_CAUGHT_BY_A_GATE", why, [], True, run)


def _git_dirty() -> frozenset:
    """Dirty set (status lines) of the working tree; an unreadable repo is an error."""
    p = subprocess.run(["git", "status", "--porcelain=v1", "--untracked-files=all"],
                       capture_output=True, text=True, cwd=str(_ROOT), timeout=60)
    if p.returncode != 0:
        raise RuntimeError(f"git status failed: {p.stderr.strip()[:120]}")
    return frozenset(p.stdout.splitlines())


# One row per load-bearing place. `expect` are the V-HF gates that are expected to
# fail; the harness requires at least one of them among the failing names, so a
# mutant "caught" only by an unrelated gate is reported as such.
APPLICABILITY_PY = _ROOT / "modules" / "capability_runtime" / "applicability.py"
MUTANTS = [
    {"name": "engine-surface-gate-short-circuit-removed", "gate": "V-HF-MUT-TRACER-CAUGHT",
     "path": APPLICABILITY_PY,
     "anchor": '    if state == "applicable" and evidence:\n        return _SurfaceHit(',
     "replace": '    if True:\n        return _SurfaceHit(',
     "expect": ("V-HF-NEGATIVES", "V-HF-UNKNOWN-NOT-APPLICABLE", "V-HF-TRACER-CONTROL")},
    # Expected gates below were written down BEFORE the first run (not fitted to it).
    {"name": "surface-classifier-calls-headless-applicable", "gate": "V-HF-MUT-SURFACE-GATE",
     "path": _ROOT / "modules" / "capability_runtime" / "human_first.py",
     "anchor": '    if head_ev:\n        return Surface(NOT_APPLICABLE, "headless",',
     "replace": '    if head_ev:\n        return Surface(APPLICABLE, "headless",',
     "expect": ("V-HF-NEGATIVES", "V-HF-TRACER-CONTROL", "V-HF-CHANGED-FILES")},
    {"name": "scorer-filter-passes-an-undeclared-end-user-surface",
     "gate": "V-HF-MUT-SCORER-FILTER",
     "path": _ROOT / "modules" / "cdio" / "scorer.py",
     "anchor": '    if value is None:\n        return HardFilter(\n            criterion=criterion, passed=False,',
     "replace": '    if value is None:\n        return HardFilter(\n            criterion=criterion, passed=True,',
     # First run: SURVIVED (design_gate appends a problem before this arm is reached).
     # V-HF-FILTER-DIRECT was added to close the gap; the mutant was not weakened.
     "expect": ("V-HF-FILTER-DIRECT",)},
    {"name": "value-required-field-check-removed", "gate": "V-HF-MUT-PARSE-VALUE",
     "path": _ROOT / "tools" / "design_gate.py",
     "anchor": '            if not str(value.get(key, "")).strip():\n                problems.append(f"missing required field {key}")',
     "replace": '            if False:\n                problems.append(f"missing required field {key}")',
     "expect": ("V-HF-VALUE-REQUIRED-FIELDS",)},
    {"name": "engine-maps-unknown-surface-to-applicable", "gate": "V-HF-MUT-ENGINE-VETO",
     "path": APPLICABILITY_PY,
     "anchor": '    label = "unknown" if state == "unknown" else "surface not_applicable"\n',
     "replace": '    if state == "unknown":\n        return _SurfaceHit(state, kind, evidence or ["forced"]), None\n'
                '    label = "unknown" if state == "unknown" else "surface not_applicable"\n',
     "expect": ("V-HF-UNKNOWN-NOT-APPLICABLE", "V-HF-CONTRADICTION-UNKNOWN")},
    {"name": "receipt-duplicate-key-accepted", "gate": "V-HF-MUT-RECEIPT-DUPLICATE",
     "path": _ROOT / "modules" / "capability_runtime" / "value_receipt.py",
     "anchor": '                seen_ok = receipt["idempotency_key"] not in seen_keys',
     "replace": '                seen_ok = True',
     "expect": ("V-HF-RECEIPT-DUPLICATE",)},
    {"name": "kill-switch-ignores-CPP_HF_VALUE", "gate": "V-HF-MUT-KILL-SWITCH",
     "path": _ROOT / "modules" / "capability_runtime" / "human_first.py",
     "anchor": '    return os.environ.get("CPP_HF_VALUE", "").strip().lower() not in _OFF_VALUES',
     "replace": '    return True',
     "expect": ("V-HF-KILL-SWITCH", "V-HF-VALUE-KILLSWITCH-IDENTICAL")},
    {"name": "parse-value-hoists-nested-keys", "gate": "V-HF-MUT-PARSE-VALUE-NESTED",
     "path": _ROOT / "tools" / "design_gate.py",
     "anchor": '            if indent != base_indent:\n                continue\n            # a comment starts at whitespace',
     "replace": '            if indent != base_indent:\n                pass\n            # a comment starts at whitespace',
     # First run: SURVIVED. V-HF-VALUE-NESTED-NOT-HOISTED was added to close the gap.
     "expect": ("V-HF-VALUE-NESTED-NOT-HOISTED",)},
]

_MUT = {"results": {}}


def _mutant_attributed(m: dict, res: MutResult) -> bool:
    return res.status == "CAUGHT" and any(g in res.gates for g in m["expect"])


def g_mutation_section() -> None:
    """Positive control, then every mutant in MUTANTS, then the harness self-tests."""
    gate = "V-HF-MUT-POSITIVE-CONTROL"
    targets = sorted({m["path"] for m in MUTANTS})
    before_bytes = {p: p.read_bytes() for p in targets}
    before_dirty = _git_dirty()
    control = _run_child()
    if control.clean:
        _ok(gate, f"unmutated child rc=0, no FAIL line, {re.search(r'HF_PASS=[0-9/]+', control.stdout).group(0)}")
    else:
        _fail(gate, f"harness unreliable: unmutated child rc={control.rc} timed_out={control.timed_out} "
                    f"failed={control.failed_gates}; no mutant is run")
        return
    for m in MUTANTS:
        res = run_mutant(m["path"], m["anchor"], m["replace"])
        _MUT["results"][m["name"]] = res
        if _mutant_attributed(m, res):
            _ok(m["gate"], f"{m['name']} CAUGHT by {', '.join(g for g in res.gates if g in m['expect'])} "
                           f"(all failing: {', '.join(res.gates)}) rc={res.run.rc}")
        else:
            _fail(m["gate"], f"{m['name']} {res.status}: {res.detail} failing={res.gates} "
                             f"expected one of {m['expect']}")
    after_dirty = _git_dirty()
    hashes_ok = all(_sha256(p.read_bytes()) == _sha256(before_bytes[p]) for p in targets)
    gate = "V-HF-MUT-RESTORE-HASH"
    if hashes_ok and before_dirty == after_dirty:
        _ok(gate, f"{len(targets)} mutated file(s) byte-identical after the run (sha256 equal), "
                  f"dirty set unchanged ({len(after_dirty)} path(s))")
    else:
        _fail(gate, f"hashes_ok={hashes_ok} dirty_added={sorted(after_dirty - before_dirty)} "
                    f"dirty_removed={sorted(before_dirty - after_dirty)}")
    g_mut_anchor_exactly_once()
    g_mut_concurrent_writer()
    g_mut_crash_is_not_catch()
    # Per-mutant report: target, anchor, failing gate names. An uncaught mutant is a gap
    # in the gates, never a skip.
    for m in MUTANTS:
        res = _MUT["results"][m["name"]]
        first_line = m["anchor"].strip().splitlines()[0][:60]
        print(f"  MUT  {m['name']}: {m['path'].relative_to(_ROOT)} anchor={first_line!r} -> "
              f"{res.status} by {res.gates}")
    gate = "V-HF-MUT-ALL-CAUGHT"
    attributed = [m for m in MUTANTS if _mutant_attributed(m, _MUT["results"][m["name"]])]
    distinct = {(str(m["path"]), m["anchor"]) for m in MUTANTS}
    targets_n = len({str(m["path"]) for m in MUTANTS})
    dirty_same = _git_dirty() == before_dirty
    if (len(MUTANTS) >= 6 and len(distinct) == len(MUTANTS) and targets_n >= 5
            and len(attributed) == len(MUTANTS) and dirty_same and hashes_ok):
        _ok(gate, f"{len(attributed)}/{len(MUTANTS)} mutants CAUGHT by a named gate across "
                  f"{targets_n} files; every file restored; dirty set unchanged")
    else:
        missed = [m["name"] for m in MUTANTS if m not in attributed]
        _fail(gate, f"uncaught={missed} distinct={len(distinct)} files={targets_n} "
                    f"dirty_same={dirty_same} hashes_ok={hashes_ok}")


_SAMPLE = "alpha = 1\nbeta = 2\nbeta = 2\n"


def g_mut_anchor_exactly_once() -> None:
    gate = "V-HF-MUT-ANCHOR-EXACTLY-ONCE"
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "t.py"
        f.write_text(_SAMPLE, encoding="utf-8")
        calls = []
        zero = run_mutant(f, "gamma = 3", "gamma = 4", child=lambda: calls.append(1))
        many = run_mutant(f, "beta = 2", "beta = 9", child=lambda: calls.append(1))
        untouched_ok = f.read_text(encoding="utf-8") == _SAMPLE
        once = run_mutant(f, "alpha = 1", "alpha = 7",
                          child=lambda: ChildRun(1, False, "  FAIL V-HF-X: planted\n", ""))
        restored_ok = f.read_text(encoding="utf-8") == _SAMPLE
    if (zero.status == "ANCHOR_INVALID" and many.status == "ANCHOR_INVALID" and not calls
            and untouched_ok and once.status == "CAUGHT" and restored_ok):
        _ok(gate, f"anchor x0 -> {zero.detail!r}; anchor x2 -> {many.detail!r}; child never ran; "
                  f"file untouched; anchor x1 control -> {once.status}")
    else:
        _fail(gate, f"zero={zero.status} many={many.status} child_calls={len(calls)} "
                    f"untouched={untouched_ok} once={once.status} restored={restored_ok}")


def g_mut_concurrent_writer() -> None:
    gate = "V-HF-MUT-CONCURRENT-WRITER"
    other = "alpha = 1\nbeta = 2\nbeta = 2\n# edited by another writer\n"

    def _other_writer(p: Path) -> None:
        p.write_text(other, encoding="utf-8")

    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "t.py"
        f.write_text(_SAMPLE, encoding="utf-8")
        res = run_mutant(f, "alpha = 1", "alpha = 7",
                         child=lambda: ChildRun(1, False, "  FAIL V-HF-X: planted\n", ""),
                         between=_other_writer)
        kept = f.read_text(encoding="utf-8") == other
    if res.status == "CHANGED_BY_OTHER_WRITER" and kept:
        _ok(gate, f"file changed during the run: refused to overwrite ({res.status}), "
                  "the other writer's bytes are intact")
    else:
        _fail(gate, f"status={res.status} other_writer_bytes_kept={kept}")


def g_mut_crash_is_not_catch() -> None:
    gate = "V-HF-MUT-CRASH-IS-NOT-CATCH"
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "t.py"
        f.write_text(_SAMPLE, encoding="utf-8")
        crash = run_mutant(f, "alpha = 1", "alpha = 7", child=lambda: _run_child(
            cmd=[sys.executable, "-B", "-c", "raise SystemExit(3)"], timeout=20))
        hang = run_mutant(f, "alpha = 1", "alpha = 7", child=lambda: _run_child(
            cmd=[sys.executable, "-B", "-c", "import time; time.sleep(30)"], timeout=1))
        named = run_mutant(f, "alpha = 1", "alpha = 7", child=lambda: _run_child(
            cmd=[sys.executable, "-B", "-c",
                 "print('  FAIL V-HF-PLANTED: x'); raise SystemExit(1)"], timeout=20))
        clean = run_mutant(f, "alpha = 1", "alpha = 7", child=lambda: _run_child(
            cmd=[sys.executable, "-B", "-c", "print('HF_PASS=1/1')"], timeout=20))
    if (crash.status == "NOT_CAUGHT_BY_A_GATE" and crash.run.rc == 3
            and hang.status == "NOT_CAUGHT_BY_A_GATE" and hang.run.timed_out
            and named.status == "CAUGHT" and named.gates == ["V-HF-PLANTED"]
            and clean.status == "NOT_CAUGHT_BY_A_GATE"):
        _ok(gate, f"crash rc=3 -> {crash.status}; timeout -> {hang.status}; child exit 0 -> "
                  f"{clean.status}; control with a named FAIL -> {named.status} by {named.gates}")
    else:
        _fail(gate, f"crash={crash.status} hang={hang.status} named={named.status}/{named.gates} "
                    f"clean={clean.status}")


# ---------------------------------------------------------------------------
# HF-01 owner matrix: an executable premise gate. Every row is re-derived from
# the repository, so a row that stops matching fails instead of going stale.
# ---------------------------------------------------------------------------
MATRIX = _ROOT / "vault" / "specs" / "hfpe-owner-matrix.md"
MATRIX_STATUSES = ("LIVE", "PARTIAL", "ORPHAN", "UNKNOWN")
_PIN_RE = re.compile(r"^Pinned revision:\s*([0-9a-f]{40})\s*$", re.M)
_MISSING_PATH = re.compile(r"MISSING path=(\S+)")
_MISSING_SYM = re.compile(r"MISSING symbol=(.+?) in=(\S+)")
_HIST_REVS = ("bb4db9f45", "a9db1d434", "4597c444c")


def _git(*args, timeout=60):
    """(returncode, stdout). An unreadable repository is (None, reason), never a skip."""
    try:
        p = subprocess.run(["git", *args], capture_output=True, text=True, cwd=str(_ROOT),
                           timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, f"{type(exc).__name__}: {exc}"
    return p.returncode, p.stdout


def _sym_found(path: str, sym: str) -> bool:
    rc, out = _git("grep", "-F", "-q", "-e", sym, "--", path)
    if rc not in (0, 1):
        raise RuntimeError(f"git grep failed for {sym!r} in {path}: {out[:80]}")
    return rc == 0


def _tracked_or_present(path: str) -> bool:
    rc, out = _git("ls-tree", "-r", "--name-only", "HEAD", "--", path)
    if rc != 0:
        raise RuntimeError(f"git ls-tree failed for {path}: {out[:80]}")
    return (_ROOT / path).exists() or bool(out.strip())


def _matrix_rows(text: str):
    rows = []
    for ln in text.splitlines():
        if not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) == 6 and cells[4] in MATRIX_STATUSES:
            rows.append(dict(zip(("obligation", "owner", "path", "symbol", "status", "evidence"),
                                 cells)))
    return rows


def _matrix_row_problems(r: dict) -> list:
    p, sym, st, ev = r["path"], r["symbol"], r["status"], r["evidence"]
    problems = []
    if st == "UNKNOWN":
        if _tracked_or_present(p):
            problems.append(f"{p}: UNKNOWN but the path is present")
        return problems
    if not (_ROOT / p).exists():
        return [f"{p}: {st} but the path does not exist"]
    if not _sym_found(p, sym):
        problems.append(f"{p}: symbol {sym!r} not found")
    if st == "ORPHAN":
        ident = sym.split()[-1]
        rc, out = _git("grep", "-l", "-w", "-F", "-e", ident, "--", "modules", "tools", "hooks")
        if rc not in (0, 1):
            raise RuntimeError(f"git grep failed for {ident}: {out[:80]}")
        callers = [f for f in out.splitlines() if f != p and not f.startswith("tools/test_")]
        if callers:
            problems.append(f"{p}: ORPHAN but {ident} is mentioned by {callers[:3]}")
    if st == "PARTIAL":
        miss_p, miss_s = _MISSING_PATH.findall(ev), _MISSING_SYM.findall(ev)
        if not (miss_p or miss_s):
            problems.append(f"{p}: PARTIAL names no MISSING part")
        for mp in miss_p:
            if (_ROOT / mp).exists():
                problems.append(f"{mp}: claimed MISSING but exists")
        for ms, mpath in miss_s:
            if (_ROOT / mpath).exists() and _sym_found(mpath, ms):
                problems.append(f"{mpath}: symbol {ms!r} claimed MISSING but found")
    return problems


def _matrix_problems(text: str) -> list:
    rows = _matrix_rows(text)
    if len(rows) < 10:
        return [f"only {len(rows)} matrix rows parsed"]
    out = []
    for r in rows:
        out.extend(_matrix_row_problems(r))
    return out


def g_matrix_premises() -> None:
    gate = "V-HF-MATRIX-PREMISES"
    text = MATRIX.read_text(encoding="utf-8")
    rows = _matrix_rows(text)
    try:
        problems = _matrix_problems(text)
    except RuntimeError as exc:
        _fail(gate, f"unreadable repository is a FAIL, not a skip: {exc}")
        return
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in MATRIX_STATUSES}
    needed = {s: counts[s] for s in ("LIVE", "ORPHAN", "UNKNOWN")}
    if not problems and all(counts[s] for s in MATRIX_STATUSES):
        _ok(gate, f"{len(rows)} rows match the repository ({counts}); every status class is "
                  f"exercised {needed}")
    else:
        _fail(gate, f"problems={problems[:4]} counts={counts}")


def g_matrix_pin() -> None:
    gate = "V-HF-MATRIX-PIN"
    m = _PIN_RE.search(MATRIX.read_text(encoding="utf-8"))
    if not m:
        _fail(gate, "no 'Pinned revision: <40 hex>' header")
        return
    rev = m.group(1)
    rc_exists, _ = _git("cat-file", "-e", rev + "^{commit}")
    rc_anc, _ = _git("merge-base", "--is-ancestor", rev, "HEAD")
    rc_bad, _ = _git("merge-base", "--is-ancestor", "0" * 39 + "1", "HEAD")
    if rc_exists == 0 and rc_anc == 0 and rc_bad not in (0, None):
        _ok(gate, f"pinned {rev[:9]} exists and is an ancestor of HEAD (control: a nonexistent "
                  f"revision is refused, rc={rc_bad})")
    else:
        _fail(gate, f"exists_rc={rc_exists} ancestor_rc={rc_anc} control_rc={rc_bad}")


def g_matrix_tower_status() -> None:
    """The two Stop scripts after the Phase 2 port: the family script is LIVE and byte-pinned to its source
    revision, the dispatcher row is LIVE, and the design script is still UNKNOWN (absent, held elsewhere)."""
    gate = "V-HF-MATRIX-TOWER-STATUS"
    rows = {r["path"]: r for r in _matrix_rows(MATRIX.read_text(encoding="utf-8"))}
    bad = []
    fam = "tools/family_donegate_stop.py"
    r = rows.get(fam)
    if r is None or r["status"] != "LIVE":
        bad.append(f"{fam}: row={'absent' if r is None else r['status']} (want LIVE)")
    else:
        m = re.search(r"\b([0-9a-f]{64})\b", r["evidence"])
        if not m or "4597c444c" not in r["evidence"]:
            bad.append(f"{fam}: evidence lacks the 64-hex sha or the source revision 4597c444c")
        else:
            have = hashlib.sha256((_ROOT / fam).read_bytes()).hexdigest() if (_ROOT / fam).is_file() else "ABSENT"
            if have != m.group(1):
                bad.append(f"{fam}: sha256 of the file {have[:12]} != matrix {m.group(1)[:12]}")
            rc, out = _git("ls-tree", "--name-only", "4597c444c", fam)
            if out.strip() != fam:
                bad.append(f"{fam}: source revision 4597c444c does not hold it (rc={rc})")
    disp = rows.get("hooks/hook-dispatcher.js")
    if disp is None or disp["status"] != "LIVE":
        bad.append(f"hooks/hook-dispatcher.js: row={'absent' if disp is None else disp['status']} (want LIVE)")
    elif not _sym_found("hooks/hook-dispatcher.js", disp["symbol"]):
        bad.append(f"hooks/hook-dispatcher.js: symbol {disp['symbol']!r} not found")
    des = "tools/design_donegate_stop.py"
    d = rows.get(des)
    # The design script differs by branch (absent on main, live on feature), so the row's status decides
    # what is checked -- and each status is checked against the repository, never taken on trust.
    if d is None or d["status"] not in ("UNKNOWN", "LIVE"):
        bad.append(f"{des}: row={'absent' if d is None else d['status']} (want UNKNOWN or LIVE)")
    elif d["status"] == "UNKNOWN":
        if _tracked_or_present(des):
            bad.append(f"{des}: row UNKNOWN but present at HEAD")
        named = [h for h in _HIST_REVS if h in d["evidence"]]
        holders = [h for h in named if _git("ls-tree", "--name-only", h, des)[1].strip() == des]
        if not named or not holders:
            bad.append(f"{des}: no named history revision actually holds it (named={named})")
    else:
        if not _tracked_or_present(des):
            bad.append(f"{des}: row LIVE but absent at HEAD")
        elif not _sym_found(des, d["symbol"]):
            bad.append(f"{des}: row LIVE but symbol {d['symbol']!r} not found")
        dsrc = (_ROOT / "hooks" / "hook-dispatcher.js").read_text(encoding="utf-8")
        i = dsrc.find("'Stop-chain': [")
        j = dsrc.find("\n  ],", i) if i >= 0 else -1
        if i < 0 or j <= i or des not in dsrc[i:j]:
            bad.append(f"{des}: row LIVE but the repository Stop chain does not run it")
    if not bad:
        _ok(gate, "family_donegate_stop.py LIVE (file sha256 equals the matrix sha and 4597c444c holds it), "
                  f"dispatcher row LIVE with its symbol present, design_donegate_stop.py {d['status']} and "
                  "consistent with the repository")
    else:
        _fail(gate, "; ".join(bad))


def g_matrix_control() -> None:
    gate = "V-HF-MATRIX-CONTROL"
    text = MATRIX.read_text(encoding="utf-8")
    controls = {
        "LIVE row with a nonexistent symbol":
            text.replace("| def evaluate |", "| def evaluate_nope_zz |", 1),
        "UNKNOWN row pointing at a present path":
            text.replace("| %s |" % next((r["path"] for r in _matrix_rows(text) if r["status"] == "UNKNOWN"),
                                         "tools/design_donegate_stop.py"), "| tools/design_gate.py |", 1),
        "ORPHAN row whose symbol has a live caller":
            text.replace("| modules/capability_runtime/value_receipt.py | def verify_receipt |",
                         "| modules/capability_runtime/human_first.py | def classify |", 1),
        "PARTIAL row whose MISSING part exists":
            text.replace("MISSING symbol=def enforce in=modules/tower/donegate.py",
                         "MISSING symbol=def judge in=modules/tower/donegate.py", 1),
    }
    results = {}
    try:
        baseline = _matrix_problems(text)
        for name, mutated in controls.items():
            results[name] = (mutated != text) and bool(_matrix_problems(mutated))
    except RuntimeError as exc:
        _fail(gate, f"unreadable repository: {exc}")
        return
    if not baseline and all(results.values()):
        _ok(gate, f"the real matrix has 0 problems and each of {len(results)} planted wrong "
                  f"rows is reported ({', '.join(results)})")
    else:
        _fail(gate, f"baseline={baseline[:2]} controls={results}")


# ---------------------------------------------------------------------------
# Documentation gates: what CDIO-07 and the template say must parse.
# ---------------------------------------------------------------------------
CDIO07 = _ROOT / "vault" / "knowledge_base" / "cdio" / "CDIO-07-experience-contract.md"
TEMPLATE = _ROOT / "modules" / "design-md" / "DESIGN.md.template"
# Result of the UNMODIFIED template (base commit 5726eae11, template last changed in
# c533aa1e6), captured before the value: comment block was added.
TEMPLATE_BASELINE = {"score": 100, "verdict": "APPROVE", "is_done": True,
                     "experience_state": "declared", "value_state": None}


def _cdio07_example() -> str:
    text = CDIO07.read_text(encoding="utf-8")
    for m in re.finditer(r"(?:^    .*\n)+", text, re.M):
        body = "".join(ln[4:] for ln in m.group(0).splitlines(True))
        if re.search(r"^value:[ \t]*$", body, re.M):
            return body
    return ""


def g_doc_example_parses() -> None:
    gate = "V-HF-DOC-EXAMPLE-PARSES"
    ex = _cdio07_example()
    if not ex:
        _fail(gate, "no indented value: example found in CDIO-07")
        return
    val = DG.parse_value(ex)
    probs = DG.value_problems(val) if val is not None else ["not parsed"]
    broken = "".join(ln for ln in ex.splitlines(True) if not ln.strip().startswith("first_value:"))
    bval = DG.parse_value(broken)
    bprobs = DG.value_problems(bval) if bval is not None else ["not parsed"]
    if (val is not None and not probs and bval is not None
            and any("first_value" in p for p in bprobs)):
        _ok(gate, f"the CDIO-07 example parses with keys {sorted(val)} and no problem; the same "
                  f"example without first_value is reported ({bprobs})")
    else:
        _fail(gate, f"val={val} problems={probs} broken_problems={bprobs}")


def _template_gate(text: str) -> dict:
    with _project(text):
        with _Env(None):
            return DG.design_gate("DESIGN.md")


def g_template_inert() -> None:
    gate = "V-HF-TEMPLATE-INERT"
    text = TEMPLATE.read_text(encoding="utf-8")
    r = _template_gate(text)
    got = {k: r.get(k) for k in TEMPLATE_BASELINE}
    fm = DG._front_matter(text)
    has_block = "\n# value:" in text
    if got == TEMPLATE_BASELINE and DG.parse_value(fm) is None and has_block:
        _ok(gate, f"the template carries a commented value: block, parse_value is None and the "
                  f"gate result is unchanged: {got}")
    else:
        _fail(gate, f"got={got} baseline={TEMPLATE_BASELINE} parse_value={DG.parse_value(fm)} "
                    f"commented_block_present={has_block}")


def g_template_uncomment_parses() -> None:
    gate = "V-HF-TEMPLATE-UNCOMMENT-PARSES"
    lines = TEMPLATE.read_text(encoding="utf-8").splitlines(True)
    try:
        start = next(i for i, ln in enumerate(lines) if ln.rstrip() == "# value:")
    except StopIteration:
        _fail(gate, "no '# value:' line in the template")
        return
    end = start + 1
    while end < len(lines) and lines[end].startswith("#   "):
        end += 1
    lines[start:end] = [ln[2:] for ln in lines[start:end]]
    r = _template_gate("".join(lines))
    val = DG.parse_value(DG._front_matter("".join(lines)))
    if (val is not None and not DG.value_problems(val) and r.get("value_state") == "declared"
            and r.get("is_done") is True and r.get("score") == TEMPLATE_BASELINE["score"]
            and r.get("verdict") == TEMPLATE_BASELINE["verdict"]):
        _ok(gate, f"uncommenting {end - start} lines declares the value: keys {sorted(val)}; "
                  f"value_state declared, score/verdict/is_done unchanged")
    else:
        _fail(gate, f"val={val} value_state={r.get('value_state')} is_done={r.get('is_done')} "
                    f"score={r.get('score')} verdict={r.get('verdict')}")


# Gates added because the FIRST mutation run reported two SURVIVORS (a gap in the gates,
# not in the mutants):
#   scorer-filter-passes-an-undeclared-end-user-surface -- the only caller (design_gate)
#       appends a problem first, so the filter's own `value is None` arm was never reached
#       by any gate; V-HF-FILTER-DIRECT drives the filter directly in every state.
#   parse-value-hoists-nested-keys -- no gate put a deeper key under value: and asked
#       whether it leaked into the contract; V-HF-VALUE-NESTED-NOT-HOISTED does.
def g_filter_direct() -> None:
    from modules.cdio.scorer import (HFV_BREACHED, HFV_DECLARED, HFV_UNASSESSED,
                                     check_human_first_value)
    gate = "V-HF-FILTER-DIRECT"
    good = {"role": "r", "goal": "g", "first_value": "first report generated and delivered",
            "value_kind": "live", "evidence": "effect_receipt"}
    a = check_human_first_value("applicable", None, [])
    b = check_human_first_value("applicable", good, [])
    c = check_human_first_value("not_applicable", None, [])
    d = check_human_first_value("applicable", good, ["missing required field goal"])
    e = check_human_first_value("not_applicable", good, [])
    ok = (a.state == HFV_BREACHED and a.passed is False and a.severity == ""
          and b.state == HFV_DECLARED and b.passed is True
          and c.state == HFV_UNASSESSED and c.passed is True
          and d.state == HFV_BREACHED and d.passed is False
          and e.state == HFV_DECLARED and e.passed is True)
    if ok:
        _ok(gate, "filter driven directly: applicable+no value -> breached/not passed; "
                  "applicable+value -> declared; not_applicable+nothing -> unassessed; "
                  "problems -> breached; a non-applicable surface that chose to declare -> declared")
    else:
        _fail(gate, f"a={a.state}/{a.passed} b={b.state}/{b.passed} c={c.state}/{c.passed} "
                    f"d={d.state}/{d.passed} e={e.state}/{e.passed}")


def g_value_nested_not_hoisted() -> None:
    gate = "V-HF-VALUE-NESTED-NOT-HOISTED"
    flat = ("value:\n  role: new customer\n  goal: see a report\n"
            "  first_value: first report generated and delivered\n"
            "  value_kind: live\n  evidence: effect_receipt\n")
    nested = flat + "  other:\n    role: attacker\n    time_to_value_minutes: 1\n"
    f, n = DG.parse_value(flat), DG.parse_value(nested)
    if (f is not None and n is not None and n.get("role") == "new customer"
            and "time_to_value_minutes" not in n and set(n) >= set(f)
            and n.get("evidence") == "effect_receipt"):
        _ok(gate, f"a deeper key under value: neither overwrites role ({n.get('role')!r}) nor "
                  f"adds time_to_value_minutes; the flat control parses {sorted(f)}")
    else:
        _fail(gate, f"flat={f} nested={n}")


# Liveness: the ledger is judged by NAME, not by exit code (it already exits 1 on
# pre-existing debt). Baseline before this phase: 548 modules, 213 ORPHAN, 59 gate offenders (main).
# Port onto feature: feature's own base fc5b677cb has 64 offenders, and the port has the SAME 64 by name
# (GEX44 2026-12-06: new in port [], gone []), so the ceiling is feature's count, not main's.
LIVENESS_OFFENDER_CEILING = 64
NEW_MODULES = ("capability_runtime/human_first", "capability_runtime/value_receipt")


def _liveness_problems(report: dict) -> list:
    rows = {r.get("unit"): r for r in report.get("rows", [])}
    problems = []
    for unit in NEW_MODULES:
        r = rows.get(unit)
        if r is None:
            problems.append(f"{unit}: not in the ledger at all")
        elif r.get("status") != "REACHABLE" and not r.get("klass"):
            problems.append(f"{unit}: {r.get('status')} and undeclared")
    if len(report.get("offenders", [])) > LIVENESS_OFFENDER_CEILING:
        problems.append(f"{len(report['offenders'])} gate offenders > {LIVENESS_OFFENDER_CEILING}")
    return problems


def g_liveness_new_modules() -> None:
    gate = "V-HF-LIVENESS-NEW-MODULES"
    try:
        p = subprocess.run([sys.executable, "-B", "modules/liveness/reachability.py", "--json"],
                           capture_output=True, text=True, cwd=str(_ROOT), timeout=150)
        report = json.loads(p.stdout)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        _fail(gate, f"ledger unreadable (a FAIL, not a skip): {type(exc).__name__}: {exc}")
        return
    problems = _liveness_problems(report)
    # control: the same judge must flag a planted undeclared ORPHAN
    planted = json.loads(json.dumps(report))
    for r in planted["rows"]:
        if r.get("unit") == NEW_MODULES[0]:
            r["status"], r["klass"] = "ORPHAN", None
    control = _liveness_problems(planted)
    if not problems and control:
        by = {r["unit"]: (r["status"], r.get("via")) for r in report["rows"]
              if r["unit"] in NEW_MODULES}
        _ok(gate, f"{len(report['rows'])} modules, {len(report['offenders'])} gate offenders "
                  f"(<= {LIVENESS_OFFENDER_CEILING}); neither new module is unreachable-and-undeclared: "
                  f"{by}; control: a planted ORPHAN is flagged ({control[0]})")
    else:
        _fail(gate, f"problems={problems} control_flagged={bool(control)}")


def main() -> int:
    g_value_tracer()
    g_value_not_scored()
    g_value_non_applicable_unassessed()
    g_value_killswitch_identical()
    g_value_isolation()
    g_value_live()
    g_value_sample()
    g_value_required_fields()
    g_value_live_needs_receipt()
    g_value_sample_no_receipt()
    g_value_activity_not_value()
    g_value_ttv_basis()
    g_value_unknown_keys()
    g_value_misplaced_nested()
    g_value_line_endings()
    g_receipt_accept()
    g_receipt_missing()
    g_receipt_version()
    g_receipt_stale_future()
    g_receipt_duplicate()
    g_receipt_unauthorized()
    g_receipt_no_authority_unknown()
    g_receipt_client_asserted()
    g_receipt_sample_as_live()
    g_receipt_activity_not_value()
    g_receipt_event_mismatch()
    g_receipt_constant_zero()
    g_receipt_robust()
    g_contract_loaded()
    g_tracer_select()
    g_tracer_control()
    g_kill_switch()
    g_lex_en()
    g_lex_es()
    g_lex_es_folded()
    g_negatives()
    g_changed_files()
    g_contradiction_unknown()
    g_declared_kind()
    g_absence()
    g_robust()
    g_unknown_not_applicable()
    g_gate_path_safe()
    g_tier_passthrough()
    g_tier_invariant()
    g_existing_contracts_unchanged()
    g_retirement_covered()
    g_filter_direct()
    g_value_nested_not_hoisted()
    if not _child_mode():
        # Gates that read the working tree through git are not behavioural: a child
        # judging a mutant must not run them (and they would not see the mutant).
        g_matrix_premises()
        g_matrix_pin()
        g_matrix_tower_status()
        g_matrix_control()
        g_doc_example_parses()
        g_template_inert()
        g_template_uncomment_parses()
        g_liveness_new_modules()
        g_mutation_section()
    total = _PASS + _FAIL
    print(f"HF_PASS={_PASS}/{total}  threshold={total}/{total}")
    return 0 if _FAIL == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
