# PRD (Tier 1 -- Standard Task) -- `tools/test_rollover_capsule_v2.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-CAP2-* gates: capsule-v2 identity, leased claims, reality-bound certify, precert markers.

**Files:** 1  ·  **LOC:** 248  ·  **Public symbols:** 9

### Public interface
- `check(gate, cond, ev)` (function, `tools/test_rollover_capsule_v2.py`)
- `git(root, *args)` (function, `tools/test_rollover_capsule_v2.py`)
- `live_fingerprint()` (function, `tools/test_rollover_capsule_v2.py`)
- `quiet(fn, *a, **k)` (function, `tools/test_rollover_capsule_v2.py`)
- `cf(key, claimant, answers, state)` (function, `tools/test_rollover_capsule_v2.py`)
- `make_repo(tmp: Path)` (function, `tools/test_rollover_capsule_v2.py`)
- `mission_capsule(repo: Path, mid='m-test00000001', epoch=3, **kw)` (function, `tools/test_rollover_capsule_v2.py`)
- `claim_in_subprocess(state: Path, key: str, claimant: str, out: Path)` (function, `tools/test_rollover_capsule_v2.py`)
- `main()` (function, `tools/test_rollover_capsule_v2.py`)

### Dependencies
`__future__`, `contextlib`, `io`, `json`, `os`, `shutil`, `subprocess`, `sys`, `tempfile`, `time`, `pathlib`, `rollover`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
