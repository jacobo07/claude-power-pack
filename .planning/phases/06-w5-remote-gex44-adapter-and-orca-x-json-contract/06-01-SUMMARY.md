---
phase: 06-w5-remote-gex44-adapter-and-orca-x-json-contract
plan: 01
status: complete
requirements: [UAEF-W5]
commits: [abf424389, 0c1ae3d87]
plan_start_sha: a469a7c25
---

# 06-01 SUMMARY: Orca X JSON contract `uaef.job.v1`

## What was built
- `modules/durable_job/contract/job_v1.schema.json`: `$id` uaef.job.v1, with `$defs` job, result_ref, versioned,
  status, list, cancel, results and error. No `additionalProperties: false`, so a new key is forward compatible.
- `modules/durable_job/contract/checker.py`: `validate(obj, def_name)`, a stdlib subset covering type, required,
  properties, items, enum, const, allOf and local $ref. A bool is never accepted as an integer or a number.
- `modules/durable_job/contract/__init__.py`: SCHEMA_VERSION, SCHEMA_PATH, load_schema, job_view (store dict plus
  attempt, timestamps and result{count, latest}), cancel_view (outcome cancelled / requested / already_terminal)
  and error_view.
- `tools/job.py`:
  - every dict JSON emission carries `schema_version`;
  - status, list and results build each job through job_view, and cancel carries `outcome`;
  - an unknown id on status, cancel or results with --json prints a JSON `error` and exits 2;
  - main's DurableJobError path prints JSON when `getattr(a, "json", False)`.
  All existing keys stay, including `contract: cpp-job-cli/1`. The docstring names the contract.
- `tools/test_durable_job_contract.py`: 14 V-DJ-CONTRACT gates.
- `vault/plans/deferred-backlog.md`: one new item, D49 (Orca adoption), with 23 lines added and 0 deleted
  (`git diff --numstat a469a7c25..HEAD`).

## Evidence (run 2026-12-11, this host, from the repo root)
```
python tools/test_durable_job_contract.py
PASS  V-DJ-CONTRACT-TRACER            status --json valid, 26 keys
PASS  V-DJ-CONTRACT-ERROR-STATUS      rc 2, error.code not_found
PASS  V-DJ-CONTRACT-LIST              3 jobs, each a valid job
PASS  V-DJ-CONTRACT-CANCEL            {'QUEUED': 'cancelled', 'RUNNING': 'requested', 'SUCCEEDED': 'already_terminal'}
PASS  V-DJ-CONTRACT-RESULTS           count 1, latest 74b5ae3f
PASS  V-DJ-CONTRACT-ERROR-RESULTS     rc 2
PASS  V-DJ-CONTRACT-ERROR-CANCEL      rc 2
PASS  V-DJ-CONTRACT-SCHEMA-PINS-D4    job.required == D4; cancel.required pinned
PASS  V-DJ-CONTRACT-STATE-ENUM-SYNC   10 states, 4 classes
PASS  V-DJ-CONTRACT-ADDITIVE-OK       added key accepted
PASS  V-DJ-CONTRACT-MUT-DROP-KEY      $.fence: missing required key
PASS  V-DJ-CONTRACT-MUT-RENAME-STATE  $.state: missing required key
PASS  V-DJ-CONTRACT-MUT-TYPE          $.fence: expected integer, got str
PASS  V-DJ-CONTRACT-MUT-EMITTER       $.state: missing required key
14/14 V-DJ-CONTRACT gates   (exit 0)
```

Regression, all exit 0:
- `test_durable_job.py`: 23 passed, 0 failed.
- `test_durable_job_adapt.py`: 30/30.
- `test_durable_job_int.py`: 24 passed.
- `test_durable_job_route.py`: 40/40.
- `modules/liveness/reachability.py`: exit 0, and no durable_job unit is listed. The contract package and checker
  are imported by name from tools/job.py.

## Deviations
- Tasks 1 and 2 landed in one commit (abf424389). They touch the same five files, and the suite went green on its
  first full run.
- `results` for an unknown id used to print `{"results": []}` with rc 0. It now prints a JSON error with rc 2.
  No suite depended on the old behaviour (all four regressions are green).

## Not done / handed on
- Orca itself is not edited: adopting the contract is backlog D49 and needs Orca repo authority.
