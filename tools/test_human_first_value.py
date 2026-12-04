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

import os
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from modules.capability_runtime.applicability import (  # noqa: E402
    MissionContext, Verdict, evaluate_all)
from modules.capability_runtime.contract import load_contracts  # noqa: E402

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


def main() -> int:
    g_contract_loaded()
    g_tracer_select()
    g_tracer_control()
    g_kill_switch()
    total = _PASS + _FAIL
    print(f"HF_PASS={_PASS}/{total}  threshold={total}/{total}")
    return 0 if _FAIL == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
