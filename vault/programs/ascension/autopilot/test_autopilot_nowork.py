"""V-AP-NOWORK-*: STATE-NOWORK-006 (2026-11-29). An Owner ruling whose subject an earlier ruling on the same lane
already decided is refused unless it names the one it supersedes. Regression = the real FIFA pair from answers.jsonl:
e804a88d (11-28, fifa_lift_cert_v5 authorised, then built 35/35) and c4e993f0 (11-29 13:05Z, the duplicate).
Run: python test_autopilot_nowork.py   (exit 0 = all pass)"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = Path(tempfile.mkdtemp(prefix="ap-nowork-"))
os.environ["AP_HOME"] = str(TMP)
spec = importlib.util.spec_from_file_location("autopilot_nw", HERE / "autopilot.py")
ap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ap)

# verbatim from GEX44 ~/agora/ascension-autopilot/answers.jsonl (ids e804a88d, c4e993f0)
E804 = ("Owner 2026-11-28 (pane 01d0f06a, reply 'all rec' to the R3 question): AUTHORISED new additive certification "
        "profile fifa_lift_cert_v5 over the 35 alias-store ids (cfglift3, checkpoint_pivot_s458f.md), exactly as "
        "specified in mission m-1a4dea6c9a97 R3_REPORT.md: own frozen manifest of the 35 ids + source shas, A2 specs, "
        "pre/post controls, own output names and counter, history sha over the v4 files. It is a separate counter merged "
        "into no headline, same as v4. It certifies those 35 sources only and is not evidence that the lifter "
        "generalises (canary 0/608). Do not change v4 or any existing certifier.")
C4E9 = ("Owner 2026-11-29 12:29Z (pane d7cd349e, typed '1. y 2. y'): AUTHORISED -- the additive certification profile "
        "fifa_lift_cert_v5 over the 35 alias_sources ids named in pp-ascension-inheritance "
        "vault/programs/ascension/r3/R3_REPORT.md section A. Build it as R3 specifies: own frozen manifest of the 35 ids "
        "+ source shas, A2 negative specs, controls pre and post, own output names and counter, history sha over the v4 "
        "files. v4 stays untouched. The v5 count is a SEPARATE counter merged into no headline, and it is a "
        "profile-level certificate of those 35 sources, not evidence that the lifter generalises.")
passes = fails = 0


def check(gate, cond, ev=""):
    global passes, fails
    passes, fails = (passes + 1, fails) if cond else (passes, fails + 1)
    print(f"{'PASS' if cond else 'FAIL'} {gate} {ev}")


def reset(lines):
    (TMP / "answers.jsonl").write_text("".join(json.dumps(l) + "\n" for l in lines))


def refused(fn):
    try:
        fn()
        return None
    except ValueError as exc:
        return str(exc)


def main() -> int:
    reset([{"lane": "FIFA", "text": E804, "at": 1795900000.0, "id": "e804a88d"}])
    msg = refused(lambda: ap.record_answer("FIFA", C4E9))
    check("V-AP-NOWORK-DUPLICATE-REFUSED", bool(msg) and "e804a88d" in msg and "fifa_lift_cert_v5" in msg, str(msg)[:90])
    n_lines = len((TMP / "answers.jsonl").read_text().splitlines())
    check("V-AP-NOWORK-REFUSAL-WRITES-NOTHING", n_lines == 1, f"lines={n_lines}")
    row = ap.record_answer("FIFA", C4E9, supersedes="e804a88d")
    check("V-AP-NOWORK-SUPERSEDES-ACCEPTED", row.get("supersedes") == "e804a88d", str(row.get("supersedes")))
    reset([{"lane": "FIFA", "text": E804, "at": 1795900000.0, "id": "e804a88d"}])
    check("V-AP-NOWORK-WRONG-SUPERSEDES-REFUSED", bool(refused(lambda: ap.record_answer("FIFA", C4E9, supersedes="zzz"))))
    check("V-AP-NOWORK-OTHER-LANE-ACCEPTED", refused(lambda: ap.record_answer("WSR", C4E9)) is None)
    check("V-AP-NOWORK-PROSE-ACCEPTED", refused(lambda: ap.record_answer("FIFA", "Owner: yes, go ahead with it.")) is None)
    check("V-AP-NOWORK-OTHER-SUBJECT-ACCEPTED",
          refused(lambda: ap.record_answer("FIFA", "authorise wiiparty_link_scope_v2 for the 2 rows")) is None)
    check("V-AP-NOWORK-SUBJECTS", ap.ruling_subjects(C4E9) == {"fifa_lift_cert_v5"}, str(ap.ruling_subjects(C4E9)))
    # CLI: the real command refuses with exit 2 and names the prior id
    reset([{"lane": "FIFA", "text": E804, "at": 1795900000.0, "id": "e804a88d"}])
    (TMP / "lanes.json").write_text(json.dumps([{"name": "FIFA"}, {"name": "WSR"}]))
    p = subprocess.run([sys.executable, str(HERE / "autopilot.py"), "answer", "FIFA", C4E9], capture_output=True,
                       text=True, env={**os.environ, "AP_HOME": str(TMP)}, timeout=120)
    check("V-AP-NOWORK-CLI-REFUSES", p.returncode == 2 and "NO_WORK" in p.stdout and "e804a88d" in p.stdout,
          f"rc={p.returncode} out={p.stdout.strip()[:80]!r}")
    p = subprocess.run([sys.executable, str(HERE / "autopilot.py"), "answer", "FIFA", "--supersedes", "e804a88d", C4E9],
                       capture_output=True, text=True, env={**os.environ, "AP_HOME": str(TMP)}, timeout=120)
    check("V-AP-NOWORK-CLI-SUPERSEDES", p.returncode == 0 and '"supersedes": "e804a88d"' in p.stdout,
          f"rc={p.returncode}")
    print(f"\n{passes} passed, {fails} failed")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
