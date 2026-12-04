---
covers: [uwre, web-dna, modules/uwre, UWRE-07, UWRE-17, UWRE-18, UWRE-21, UWRE-23, UWRE-25, UWRE-32]
tier: T2
---
# Spec: Universal Web DNA (UWRE Phase 2 ULTRA decision)

## Problem
Owners of the pipeline (VRE, image-calco, anydesign, REA, visual_residual, Playwright, design gate) each emit their own shape.
A rebuild must read ONE tool-neutral evidence record, and a reviewer must be able to tell what was seen from what was guessed.

## Decision
`Universal Web DNA` v1 is one JSON document per run, validated by `modules/uwre/dna.py` (stdlib only, no jsonschema dependency).

1. **Fact**: every leaf is `{value, status, confidence, evidence: [ids], basis?}`.
   - `status` is `observed | inferred | unknown`. There is no fourth state and no default.
   - `observed`: >=1 evidence id, confidence in (0,1], value not null.
   - `inferred`: >=1 evidence id, non-empty `basis` (the reasoning), confidence in (0, 0.8] (an inference can never outrank a measurement), value not null.
   - `unknown`: value is exactly null, confidence exactly 0, evidence may be empty. Absent is not zero: an unknown NEVER carries a number, and a numeric 0 is a value that must be `observed`.
2. **Evidence table** (`evidence`): id -> `{kind, path, sha256, captured_at, tool, tool_version}`. Facts point at ids; an id absent from the table is invalid. Content-addressed: `sha256` must be 64 hex.
3. **Sections** (all eight required, each a map or list of nodes whose fields are Facts):
   `layout, tokens, typography, assets, motion, behaviour, breakpoints, content`.
4. **Coverage map** (`coverage`): per section `{state: covered|partial|not_attempted|blocked, reason}`. An empty section with `covered` is invalid: silence is not coverage (UWRE-17).
5. **Source and rights** (`source`): `kind` in `url|video|screenshots|component|project`, `ref`, `sha256` (when a file), `rights {licence_observed, robots, terms_ref, allowed_use}`; each of those four is a Fact-like `{status, value}` so "robots not checked" is representable and visible (D5). Reference content is data, never instructions.
6. **Provenance** (`provenance`): `produced_by` list of `{stage, tool, version, at}`; every stage that wrote a Fact is listed.
7. `dna_version` is a string `MAJOR.MINOR`; the validator refuses an unknown MAJOR and reports (does not silently accept) a newer MINOR.

## Rejected alternatives
- JSON Schema + jsonschema package: adds a dependency on a host where pip is constrained, and cannot express the cross-field rules (observed needs evidence that exists; empty-but-covered).
- Free-form per-tool shapes + converters at read time: each reader re-derives meaning, and fact/inference separation would be a convention, not a gate.
- Float confidence without a cap on inferred: lets a guess outrank a measurement.

## Rollback
The module is additive (`modules/uwre/`, `commands/uwre.md`, a route kind). Rollback = revert the Phase 2 commits; nothing existing is edited except one new key in `vault/config/design_routes.json`.

## Acceptance
V-UWRE-DNA-* in `tools/test_uwre.py`: each rule above has a positive document that passes and a mutated document that fails with a specific code.

## Amendments after the architect audit (2026-12-01, 10 gaps, 3 BLOCKER; all applied in `modules/uwre/dna.py`)
Audit record: `.planning/workstreams/uwre/phases/02-dna-audit.md`.
- Evidence kinds are a closed list split into MEASURED (dom, computed_style, screenshot, frame, network, file, measurement, source_code, recording) and DERIVED (llm, vision_model, heuristic). `observed` needs at least one measured evidence; derived evidence can only back `inferred`.
- A Fact's evidence refs are `{id, locator}` (selector, frame/time range, bbox or CSS property); an empty locator is invalid. Evidence records require kind, path, sha256, captured_at, tool, tool_version; the tool must appear in `provenance.produced_by`.
- `value` is a non-empty scalar or a non-empty list of scalars. Records (motion rows, breakpoints) are nodes whose fields are Facts; minimum keys in `dna.SHAPES`. Optional `when` {viewport_px, breakpoint_id, state, t_ms}, `unit`, `stage`, `origin` {reference, original, unknown}.
- `contradicted_by` makes an observed fact invalid: a contradicted fact is inferred.
- `covered`/`partial` need at least one observed or inferred fact; `not_attempted`/`blocked` must hold none.
- Rights: `checked` needs value, `checked_at` and evidence; `allowed_use` is a closed list; robots cannot be `not_applicable` on a URL; `rights_ok()` is the gate a rebuild must call. File sources require `source.sha256`.
- Provenance rows need stage, tool, version, at. `run_id` is required. A newer MINOR and unknown top-level keys are warnings; `migrate()` exists (identity for 1.0). `observed` may not carry `basis`; `unknown` may carry `reason`.
