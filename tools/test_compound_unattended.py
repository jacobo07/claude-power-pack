#!/usr/bin/env python3
"""Gate for compound_unattended.py -- the drive-case cursor split and the
verdict that replaced `rc == 0`.

Why this file exists: for 60 consecutive firings the driver reported success
while the consolidation cursor never moved. Two independent causes, both mute:
(1) `/cpp-compound` was defined under skills/*/commands/, which the CLI's slash
resolver does not walk, so the child answered "Unknown command" and exited 0;
(2) the repo path arrived with a lowercase drive letter, so the child advanced
`c--...` while every marker producer reads `C--...`.

Both were invisible because the only instrument was a process exit code. A chat
CLI's exit code reports that it replied, never that your command ran.

Run: python tools/test_compound_unattended.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compound_unattended as cu  # noqa: E402

_PASS = 0
_FAIL = 0


def _ok(gate: str, evidence: str) -> None:
    global _PASS
    _PASS += 1
    print(f"  OK   {gate}: {evidence}")


def _fail(gate: str, diagnostic: str) -> None:
    global _FAIL
    _FAIL += 1
    print(f"  FAIL {gate}: {diagnostic}")


def check(gate: str, condition: bool, evidence: str) -> None:
    _ok(gate, evidence) if condition else _fail(gate, evidence)


# --------------------------------------------------------------- drive case

def test_drive_letter_normalizes_up() -> None:
    # Arrange / Act
    got = str(cu._canonical_repo(r"c:\Users\User\Desktop"))

    # Assert
    check("V-CU-DRIVE-UP", got[:2] == "C:", f"c:\\... -> {got[:2]}")


def test_already_upper_is_unchanged() -> None:
    # A normalizer that only ever changes things is as wrong as one that never
    # does. Drive the branch where there is nothing to fix.
    got = str(cu._canonical_repo(r"C:\Users\User\Desktop"))
    check("V-CU-DRIVE-IDEMPOTENT", got[:2] == "C:", f"C:\\... -> {got[:2]}")


def test_both_cases_collapse_to_one_key() -> None:
    # THE defect, stated as an assertion: the two spellings must now produce
    # ONE project key. Before the fix they produced two, and each side cleared
    # a cursor the other never read.
    lower = cu.project_key(cu._canonical_repo(r"c:\Users\User\Desktop\Proj"))
    upper = cu.project_key(cu._canonical_repo(r"C:\Users\User\Desktop\Proj"))
    check("V-CU-KEY-COLLAPSE", lower == upper,
          f"lower={lower} upper={upper}")


# ------------------------------------------------- positive control on real data

def test_positive_control_real_state_file() -> None:
    """The sweep must be shown capable of finding something.

    A key-derivation test that only ever runs against strings I invented
    confirms my own spelling. This one asserts the derived key MATCHES an entry
    that the real producers wrote, so a change in Claude Code's slug rule breaks
    this gate instead of silently splitting the cursor again.
    """
    state = cu._CURSOR_STATE
    if not state.is_file():
        _fail("V-CU-POSCTRL", f"no state file at {state} -- gate cannot judge")
        return
    try:
        keys = set(json.loads(state.read_text(encoding="utf-8"))
                   .get("projects", {}))
    except (OSError, ValueError) as exc:
        _fail("V-CU-POSCTRL", f"state unreadable: {exc}")
        return

    check("V-CU-POSCTRL-NONEMPTY", bool(keys),
          f"{len(keys)} project keys present in the real cursor file")

    # Derive the key for this very checkout and require the real file to know it.
    here = cu._canonical_repo(Path(__file__).resolve().parents[1])
    derived = cu.project_key(here)
    check("V-CU-POSCTRL-SHAPE", derived in keys,
          f"derived {derived!r} {'found' if derived in keys else 'ABSENT'} "
          f"among real keys -- if ABSENT the slug rule changed")


def test_cursor_read_is_falsifiable() -> None:
    # An absent key must read as "", not raise and not invent a timestamp.
    check("V-CU-CURSOR-ABSENT", cu._cursor_for("definitely--not--a--project") == "",
          "unknown key -> empty string")


# ------------------------------------------------------------------- verdicts

def _classify(stdout: str, rc: int, marker_before: bool, marker_after: bool,
              cur_before: str, cur_after: str) -> str:
    """Mirror of run_one's ladder, in the SAME order of precedence: observed
    state first, scraped prose last."""
    if (marker_before and not marker_after) or cur_after != cur_before:
        return "ADVANCED"
    if rc != 0:
        return "FAILED"
    if cu._UNRESOLVED_COMMAND.search(stdout):
        return "NOT_RUN"
    return "RAN_NO_ADVANCE"


def test_verdict_ladder() -> None:
    cases = [
        ("the exact 2026-09-10 failure: rc 0 and nothing happened",
         ("Unknown command: /cpp-compound\n", 0, True, True, "a", "a"), "NOT_RUN"),
        ("marker cleared", ("done\n", 0, True, False, "a", "a"), "ADVANCED"),
        ("cursor moved", ("done\n", 0, True, True, "a", "b"), "ADVANCED"),
        ("ran, changed nothing", ("no patterns\n", 0, True, True, "a", "a"),
         "RAN_NO_ADVANCE"),
        ("non-zero exit", ("boom\n", 1, True, True, "a", "a"), "FAILED"),
        # The 15:42 run: it ADVANCED, and its own report discussed the
        # Unknown-command bug by name. Prose must never outrank moved state.
        ("report narrates the bug it fixed",
         ("...the CLI answered Unknown command: /cpp-compound, so I...\n",
          0, True, False, "a", "b"), "ADVANCED"),
        # ...but the CLI's real rejection line, with nothing moved, still bites.
        ("real rejection, nothing moved",
         ("Unknown command: /cpp-compound\n", 0, True, True, "a", "a"),
         "NOT_RUN"),
        # A bare mention with nothing moved is not the CLI's line: no slash.
        ("prose mention without the slash, nothing moved",
         ("the unknown command problem persists\n", 0, True, True, "a", "a"),
         "RAN_NO_ADVANCE"),
    ]
    for label, argv, expected in cases:
        got = _classify(*argv)
        check(f"V-CU-VERDICT[{expected}]", got == expected,
              f"{label}: expected {expected}, got {got}")


def test_rc_zero_is_no_longer_sufficient() -> None:
    """The regression this whole file exists to prevent: rc == 0 with a still
    frozen cursor must NOT be a pass."""
    got = _classify("Unknown command: /cpp-compound", 0, True, True, "x", "x")
    check("V-CU-RC0-NOT-ENOUGH", got != "ADVANCED",
          f"rc=0 + frozen cursor classified {got} (must never be ADVANCED)")


def main() -> int:
    print("=== compound_unattended gate ===")
    for fn in (test_drive_letter_normalizes_up,
               test_already_upper_is_unchanged,
               test_both_cases_collapse_to_one_key,
               test_positive_control_real_state_file,
               test_cursor_read_is_falsifiable,
               test_verdict_ladder,
               test_rc_zero_is_no_longer_sufficient):
        fn()
    total = _PASS + _FAIL
    print(f"COMPOUND_UNATTENDED_PASS={_PASS}/{total}  threshold={total}/{total}")
    return 0 if _FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
