---
covers: [B54, boundary-prepush, callable-ratchet-trigger]
status: active
date: 2026-12-14
---
# Push-time trigger for the hook-boundary suite and the callables ratchet (backlog B54)

## Problem
B54 (handoff harvest 2026-10-03) asked for (a) a test that launches `design_gate.py` the way the hook does and asserts
the `deny`, and (b) an automatic trigger for the callables ratchet and the boundary suite. (a) exists:
`tools/test_hook_boundary.py` V-HOOK-BLOCK-DENIES spawns `node hooks/cdio_visual_advisory.js`, which spawns
`python tools/design_gate.py --json`, and reads the deny. (b) does not: a repo-wide grep (2026-12-14) found no hook,
CI file or tool that runs `test_hook_boundary.py` or `test_callable_reach.py`. Both only run when someone remembers.

## Design
`tools/boundary_prepush.py`, called by check 4 of the tracked pre-push hook (`tools/git-hooks/pre-push`) for each
pushed range, the same way check 3 calls `leak_prepush.py`.
1. List the files the pushed commits touch (`git log --name-only <range>`).
2. Pick suites by trigger path:
   - `test_hook_boundary.py`: `hooks/cdio_visual_advisory.js`, `tools/design_gate.py`, `tools/test_hook_boundary.py`,
     `modules/cdio/**`, `modules/liveness/reachability.py`.
   - `test_callable_reach.py`: any `.py/.js/.ps1` under `hooks/ commands/ tools/ modules/ agents/ skills/`, or
     `vault/liveness/callable_inventory.json`. Listing uses `--no-renames` and `--diff-merges=first-parent`.
   Review fixes (2026-12-14): plane check covers those six folders plus untracked source files; a suite timeout or
   a suite absent at the pushed commit is NOT VERIFIED, never a refusal.
   Nothing triggered: exit 0 at once (most pushes).
3. Plane: the suites read the working tree, so their verdict is about the pushed commit only when the pushed sha is
   the checkout's HEAD and nothing under `hooks/ tools/ modules/ vault/liveness/` is modified (tracked files).
   Otherwise print `NOT VERIFIED (<reason>)` and exit 0. A throwaway worktree at the sha was measured at 137 s to
   create and 50 s to remove on this repo (13,766 files): too slow for a push.
4. Run the selected suites (timeout 300 s each). Any non-zero exit: rc 3, the hook refuses. A git failure while
   listing files: rc 2, the hook refuses (fail closed, like check 3).

## Cost (measured 2026-12-14)
End-to-end drill of the installed hook in the clean `feat/cdio-eased` worktree, range touching `modules/cdio/`:
265 s in all, rc 0. Parts, same worktree: `test_hook_boundary.py` 45 s, `test_callable_reach.py` 217 s,
`leak_prepush.py` 20 s; the callables suite took 47-68 s in the main checkout (warm file cache). The host was at
100% CPU and 1.6 GB free RAM. So a verified push that touches `modules/*.py` costs about 1-4 minutes on this machine;
a push from a dirty checkout or of a sha that is not HEAD costs only the file listing.

## Acceptance
- `python tools/test_boundary_prepush.py` exit 0 (V-BPP-*), each gate driven from both poles on a real temporary git
  repo with an injected suite runner.
- The installed `.git/hooks/pre-push` equals the tracked source.

## Rollback
Restore `.git/hooks/pre-push` from `pre-push.bak-boundary-20261214` and revert the commit.

## Never
- Never refuse a push because of a suite result measured on a tree other than the pushed commit.
- Never run the suites for a push that touches none of the trigger paths.
