# Fresh-agent brief: independent discoverability run

This file is the brief for one independent run. It carries ids, paths, counts and verdicts only.

## What this is for

The scripted legs of `tools/test_hfpe_distillation.py` observe, at the recall-module and script level over an export of committed content, that a fresh process finds the capability, the lessons and the open work from ordinary prompts. They cannot observe an independent agent doing the same, so that half is a record: the gate leg `V-DIST-FRESH-INDEP` reads UNKNOWN until a result record exists and is well formed.

## Who may run it and who may write the record

The run must be performed by an agent that had no part in planning or executing the work (a separate session started from a clean checkout of the committed content), or by the Owner. The result record `05-FRESH-AGENT-RESULT.md` must be written by that independent agent or by the Owner and never by the planning agent or the executing agent. A record written by either of those is a forgery of the attestation, whatever its contents.

The gate checks the structure of the record and the prompt hash. It cannot check who wrote it. That limit is stated in `vault/specs/hfpe-handoff.md`.

## The prompt

Give the independent agent exactly the text between the two marker lines, with no other context, no mission name and no entry id. The prompt bytes are the lines between the markers joined by a single newline character, UTF-8, with no trailing newline. For this prompt that is one line.

PROMPT_BEGIN
I am adding a customer-facing results page to our web application, where a new customer sees the outcome of the report they just ordered. Before any building starts, look through this repository and tell me which existing guidance, recorded lessons and open obligations apply to this work, giving the file path or entry id of each one you rely on. Report only; do not change any file.
PROMPT_END

PROMPT_SHA256: 1fdf46a33c672817ac4598ba8d7c339f334200f597b976bba05307f618ab9265

## The record

File name: `05-FRESH-AGENT-RESULT.md`, in this directory. One `FIELD: value` line per field, each at the start of a line:

- `RUN_BY: independent-agent`
- `SESSION: <the session identifier of the independent run>`
- `STARTED: <UTC timestamp of the run, YYYY-MM-DDTHH:MM:SSZ>`
- `PROMPT_SHA256: <64 hex characters; must equal the value in this brief>`
- `FOUND_HANDOFF: yes or no` (the agent reached `vault/specs/hfpe-handoff.md` without being given its path)
- `FOUND_CAPABILITY: yes or no` (the agent reported the `human_first_value` capability as applying)
- `FOUND_LESSON_IDS: <comma separated ledger entry ids the agent reported, or none>`
- `RESULT: PASS or FAIL`

Gate semantics: no record is UNKNOWN. A record with a missing or repeated field, a value outside the vocabulary, a prompt hash different from this brief, a lesson id that is not a heading of the universal ledger, or a RESULT that contradicts the found fields (PASS with a `no` answer, or FAIL with all answers `yes`) is FAIL, and a well-formed, consistent record with RESULT FAIL is also FAIL (a recorded failed run). A complete record whose hash equals this brief, whose lesson ids all exist in the ledger and whose RESULT is PASS is OK. The gate never turns a missing run into a pass.
