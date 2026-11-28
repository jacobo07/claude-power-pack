#!/usr/bin/env python3
"""Two-way proof for the Session Delta window fix (2026-09-01).

WHAT WAS WRONG
--------------
`delta.py` measured `git status --porcelain` only: the working tree against HEAD.
Its own docstring defended that as "the honest session window" because "a Stop
hook has no session-start ref". The constraint was real; the conclusion was not.
Stop fires once per TURN, so the first turn's Stop is a session-start observation
in all but name, and a ref recorded there is readable on every later turn.

The measured harm, on KobiiCraft Core Files, 2026-08-31..09-01: three sessions
produced four learnings files whose `## Patterns`, `## What Worked`, `## What
Failed` and `**Takeaway:**` were byte-identical, all reporting the same
never-committed `ARCHITECTURE.md` as "Landed". Meanwhile a session that produced
three real commits and a 15/15 gate generated no file at all -- a clean tree read
as an empty delta.

So the producer was inverted twice over:
  - it called an untracked draft "Landed", and
  - it stayed SILENT about work that actually landed.

Each assertion below drives one of those branches. A test that only checks the
new green would pass against the old code for the cases that never mattered.

Run: python tools/test_session_delta_window.py
Exit 0 iff every clause passes. Prints SESSION_DELTA_WINDOW=<pass>/<total>.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from modules.session_delta import delta as sd  # noqa: E402

PASSES: list[str] = []
FAILURES: list[str] = []


def _ok(name: str, evidence: str) -> None:
    PASSES.append(name)
    print(f"  PASS {name}: {evidence}")


def _fail(name: str, diagnostic: str) -> None:
    FAILURES.append(name)
    print(f"  FAIL {name}: {diagnostic}")


def _check(name: str, condition: bool, ok_msg: str, bad_msg: str) -> None:
    _ok(name, ok_msg) if condition else _fail(name, bad_msg)


def main() -> int:
    print("Session Delta window -- two-way proof")

    # --- 1. the silent-skip branch, which is the worse of the two failures ----
    committed_only = sd.SessionDelta(
        repo="r", sid="s", ts="t",
        committed=["abc1234 feat: something real"],
        has_ref=True,
    )
    _check("V-SDW-COMMITTED-IS-NOT-EMPTY",
           not committed_only.is_empty(),
           "a clean tree with commits is NOT an empty delta (old code skipped it)",
           "a session that committed everything is still reported as empty")

    truly_empty = sd.SessionDelta(repo="r", sid="s", ts="t")
    _check("V-SDW-EMPTY-STILL-EMPTY",
           truly_empty.is_empty(),
           "a delta with no commits, no paths and no gaps is still empty",
           "sentinel `count > threshold` semantics broken: empty deltas now write")

    # --- 2. the false-verb branch --------------------------------------------
    uncommitted = sd.SessionDelta(
        repo="r", sid="s", ts="t",
        created=["ARCHITECTURE.md"], has_ref=True,
    )
    body = sd.render(uncommitted)
    _check("V-SDW-UNCOMMITTED-IS-NOT-LANDED",
           "Landed `ARCHITECTURE.md`" not in body,
           "an untracked path is never reported as Landed",
           "an uncommitted draft is still being called Landed -- the original defect")
    _check("V-SDW-UNCOMMITTED-IS-LABELLED",
           "Uncommitted (not landed) `ARCHITECTURE.md`" in body,
           "an untracked path is labelled as uncommitted",
           "an untracked path carries no honest label")

    landed = sd.render(sd.SessionDelta(
        repo="r", sid="s", ts="t",
        committed=["abc1234 feat: real work"], has_ref=True,
    ))
    _check("V-SDW-COMMITTED-IS-LANDED",
           "Landed `abc1234 feat: real work`" in landed,
           "a commit IS reported as Landed",
           "committed work is not reported as landed")

    # --- 3. the window label must state both halves --------------------------
    both = sd.render(sd.SessionDelta(
        repo="r", sid="s", ts="t",
        committed=["abc1234 x"], created=["draft.md"], has_ref=True,
    ))
    _check("V-SDW-WINDOW-STATES-COMMITS",
           "1 commit(s) since the session-start ref" in both,
           "the window names the commit count",
           f"window line does not state commits: {both.splitlines()[5]!r}")
    _check("V-SDW-WINDOW-STATES-UNCOMMITTED",
           "uncommitted working tree vs HEAD" in both,
           "the window still names the uncommitted half, and calls it uncommitted",
           "window line lost or mislabels the working-tree half")

    no_ref = sd.render(sd.SessionDelta(repo="r", sid="s", ts="t", created=["a.md"]))
    _check("V-SDW-NO-REF-IS-DISCLOSED",
           "no ref yet" in no_ref,
           "a delta with no session-start ref says so rather than implying zero commits",
           "absence of a ref is silently rendered as '0 commits' -- unreadable as either")

    # --- 4. the ref round-trip, incl. the first-call None --------------------
    with tempfile.TemporaryDirectory() as tmp:
        state = Path(tmp)
        first = sd.session_start_ref(REPO, "test-sid-xyz", state_dir=state)
        ref_file = sd._session_ref_path("test-sid-xyz", state)
        _check("V-SDW-FIRST-CALL-RETURNS-NONE",
               first is None,
               "the first observation spans no commits and returns None",
               f"first call returned {first!r}; it must not claim a span")
        _check("V-SDW-FIRST-CALL-RECORDS-REF",
               ref_file.is_file(),
               f"the ref was persisted at {ref_file.name}",
               "no ref file was written, so no later turn can measure a span")
        second = sd.session_start_ref(REPO, "test-sid-xyz", state_dir=state)
        _check("V-SDW-SECOND-CALL-READS-REF",
               isinstance(second, str) and len(second) >= 7,
               f"a later turn reads the recorded ref ({(second or '')[:8]})",
               f"second call returned {second!r}; the span can never be computed")

    # --- 5. fail-open, because this runs inside a Stop hook ------------------
    _check("V-SDW-EMPTY-REF-IS-SAFE",
           sd.git_commits_since(REPO, "") == [],
           "an empty ref yields no commits instead of raising inside a Stop hook",
           "empty ref did not fail open")
    _check("V-SDW-NO-SID-IS-SAFE",
           sd.session_start_ref(REPO, "") is None,
           "a missing sid yields None instead of writing a 'nosid' ref shared by all",
           "a missing sid still records a ref, which would collide across sessions")

    total = len(PASSES) + len(FAILURES)
    print(f"SESSION_DELTA_WINDOW={len(PASSES)}/{total}")
    return 0 if not FAILURES else 1


if __name__ == "__main__":
    sys.exit(main())
