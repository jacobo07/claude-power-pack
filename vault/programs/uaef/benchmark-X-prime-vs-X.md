# UAEF W7 benchmark: X-prime versus X (uaef.benchmark-compare/1)

X: label X, git head `40af1544f4f9`, generated 2026-12-10T22:09:52+00:00. X-prime: label X-prime, git head `9ad35d43cc6e`, generated 2026-12-11T17:13:58+00:00. Instrument sha256 `cc32d2ebddbc3c7e`, unchanged: True. Rendered from the JSON comparison by tools/uaef_compare.py; never edited by hand.

## Workloads

| workload | n X / X-prime | median sync_ms X / X-prime (delta) | caller-blocked ms X / X-prime (delta) | chosen X / X-prime | verdict X / X-prime | host noise sync_ms spread X / X-prime |
|---|---|---|---|---|---|---|
| `short_sync` | 5 / 5 | 206.703 / 163.288 (-43.415) | 20.861 / 25.104 (4.243) | n/a / sync | NO_CHOOSER / **CORRECT** | 130.261 / 28.112 |
| `long_sleep` | 5 / 5 | 2162.581 / 2192.429 (29.848) | 16.771 / 28.524 (11.753) | n/a / sync | NO_CHOOSER / **WRONG_SYNC** | 35.51 / 104.137 |

| workload | n X / X-prime | verdict X / X-prime | dispatcher | note |
|---|---|---|---|---|
| `repeat_call` | 5 / 5 | DUPLICATES / DUPLICATES | subprocess.run (no job registry) | instrument CLI path is subprocess.run by construction |
| `repeat_call` through the fabric (supplementary) | 5 | **IDEMPOTENT** | fabric_dispatch | a mkdtemp job store, named to job.py with the db flag; never the live store |

## Facts

| fact | X | X-prime | flipped | D3 expected flip | measured target | by construction |
|---|---|---|---|---|---|---|
| `F1` | UNFENCED | FENCED | **flipped** | UNFENCED -> FENCED | modules.knowledge_acquisition Store.transition, reproduced in a temp DB (the pre-fabric knowledge-acquisition store, fixed in place by W1 70d5d740c; not modules.durable_job) | False |
| `F2` | NO_FSYNC | FSYNC_PRESENT | **flipped** | NO_FSYNC -> FSYNC | write_job in tools/continuation_transport.py, read via ast (fixed in place by W1 70d5d740c) | False |
| `F3` | DISCARDED/UNREGISTERED | WRITTEN/UNREGISTERED | **flipped** | DISCARDED -> WRITTEN or retired | hooks/async_wrapper.js header claim versus its code, plus settings registration (code fixed in place by W1 70d5d740c; registration is read, never changed) | False |
| `CHILD_WAIT_EXPIRY` | EXPIRES_AFTER_S=1800 | EXPIRES_AFTER_S=1800 | **unflipped** | EXPIRED -> recoverable | the CHILD_WAIT_S constant and the EXPIRED branch of decide_turn_end in tools/gsd_epoch.py, read via ast | True |

## Supplementary

- repeat_call_fabric: verdict **IDEMPOTENT**, n 5, dispatcher fabric_dispatch, measured 2026-12-11T17:15:47+00:00.
- child_wait_recoverable (EXPIRED -> recoverable): verdict **PREVENTED** from replay case `lost-children-at-expired`.

## Must-not-async

- cases short_sync; instrument covers 1; X-prime short_sync chosen sync, verdict **CORRECT**.
- the instrument scores must-not-async by the workload name short_sync (_modality); a second case would change the instrument and its sha256, and D3 locks a rerun unchanged, so the instrument covers one (08-CONTEXT D3: otherwise record that the instrument covers one)

## Notes

- chooser semantics: router.decide(cls=unknown, job_class from the payload) settles only the off switch and durable-required; otherwise the router's own duration rule (modality_for over thresholds_for of the loaded config) is applied to the instrument's measured median
- the chooser opens no job store, so measured history and W6 learned priors play no part in the X-prime choices; the live store is out of bounds
- repeat_call in both records dispatches through plain subprocess.run (the instrument CLI path), so it re-measures the pre-fabric path by construction; the fabric is measured in supplementary.repeat_call_fabric with the same, unchanged measurement function
- D3 re-pin route declined: D3 also locks a rerun of the instrument UNCHANGED, so its probes were not re-pointed at the fabric; the supplementary rows (repeat_call_fabric, child_wait_recoverable) and the replay cases stand in for the facts the instrument cannot observe by construction
- long_sleep reads WRONG_SYNC in X-prime: its measured median (2192.429 ms) is below the router's background_s threshold (30 s), so the router chooses sync, while the W0 expectation is background_or_durable for any multi-second block; a threshold disagreement reported as measured, not tuned (W8 finding for the Owner)
