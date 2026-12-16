#!/usr/bin/env python
"""V-ORDER-CAP-* gates: an Owner order over the card's per-order cap is REFUSED, never silently cut.

Incident HAPE m-51ed30dc8e12 (GEX44, 2026-12-05): `directive --text` with a 2,691-char priority stored its first 1,000
chars and printed success; the part that said what to build never reached a worker, and the mission ran two phases
without it. Hermetic: state goes to a temp dir BEFORE import. Mutation control: the real module with the length check
removed must accept the long order (the gate goes red on it).
"""
from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="gsd-mission-order-cap-")
os.environ["GSD_LONG_RUN_STATE_DIR"] = TMP
os.environ["CPP_MISSION_ACCOUNT_ADMISSION"] = "off"
os.environ["GSD_LONG_RUN_SESSIONS_DIR"] = str(Path(TMP) / "sessions")
os.environ["GSD_AUTORUN_MARKER_DIR"] = TMP
os.environ["CPP_CLAUDE_JOBS_DIR"] = str(Path(TMP) / "jobs")
os.environ["GSD_LONG_RUN_PROJECTS_DIR"] = str(Path(TMP) / "projects")
os.environ["CPP_CLAUDE_EXE"] = "__no_such_claude_in_tests__"
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import gsd_mission as gm  # noqa: E402

gm.progress_fingerprint = lambda work_dir: None
NOW = 1_800_000_000.0
_seq = [0]


def _mission(module):
    _seq[0] += 1
    mid = f"m-0c{_seq[0]:010d}"
    module.arm(TMP, f"/gsd-autonomous --ws oc{_seq[0]}", launch=False, now=NOW, mission_id=mid)
    return mid


def _refused(fn) -> str | None:
    try:
        fn()
    except gm.MissionError as e:
        return str(e)
    except Exception as e:   # the mutant raises its own MissionError class
        return str(e) if type(e).__name__ == "MissionError" else None
    return None


def test_long_directive_is_refused_and_nothing_is_recorded():
    mid = _mission(gm)
    why = _refused(lambda: gm.add_directive(mid, "x" * (gm.ORDER_MAX_CHARS + 1), now=NOW))
    assert why and "nothing recorded" in why and "file" in why, why
    assert not (gm.load(mid).get("directives") or [])


def test_long_decision_is_refused_and_nothing_is_recorded():
    mid = _mission(gm)
    why = _refused(lambda: gm.deliver_decision(mid, "y" * (gm.ORDER_MAX_CHARS + 1), wake=False, now=NOW))
    assert why and "nothing recorded" in why, why
    assert not (gm.load(mid).get("decisions") or [])


def test_control_an_order_at_the_cap_is_stored_whole():
    mid = _mission(gm)
    text = "PRIORITY " + "z" * (gm.ORDER_MAX_CHARS - len("PRIORITY "))
    gm.add_directive(mid, text, now=NOW)
    assert gm.load(mid)["directives"][-1] == text
    mid2 = _mission(gm)
    gm.deliver_decision(mid2, text, decision_id="D1", wake=False, now=NOW)
    assert gm.load(mid2)["decisions"][-1]["text"] == text


def test_mutation_without_the_length_check_goes_red():
    src = (TOOLS / "gsd_mission.py").read_text(encoding="utf-8")
    needle = "    if len(text) > ORDER_MAX_CHARS:\n"
    assert src.count(needle) == 1, "mutation anchor moved: update the control"
    d = Path(TMP) / "mutant"
    d.mkdir(exist_ok=True)
    (d / "gsd_mission_ocmut.py").write_text(src.replace(needle, "    if False:\n"), encoding="utf-8")
    spec = importlib.util.spec_from_file_location("gsd_mission_ocmut", d / "gsd_mission_ocmut.py")
    mut = importlib.util.module_from_spec(spec)
    sys.modules["gsd_mission_ocmut"] = mut
    spec.loader.exec_module(mut)
    mut.progress_fingerprint = lambda work_dir: None
    mid = _mission(mut)
    assert _refused(lambda: mut.add_directive(mid, "x" * (gm.ORDER_MAX_CHARS + 1), now=NOW)) is None, \
        "the control is blind: the mutant still refused the long order"


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
