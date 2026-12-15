# CDIO backlog: verified inventory and execution order (2026-12-12)

Owner, 2026-12-12: "the backlog is everything I've sent it through chatgpt about CDIO inside the claude power pack
repo ... get it in production here". Sources read (11): vault/backlog/2026-10-02 saas-styles, 2026-10-03
handoff-harvest (CDIO rows), 2026-10-10 animejs, 2026-10-11 addyosmani (CDIO rows), 2026-10-13 synsation,
2026-10-21 brand-identity, 2026-10-30 cdio-21-design-resources, 2026-10-31 github-issues-design-cdio,
2026-10-31 orca-relay (no CDIO items), 2026-11-22 tranche2, and vault/plans/deferred-backlog.md D44 + D48.
Status was checked against the repo (paths and commits), not taken from the docs.

**Counts:** 115 open or partial; 63 an agent can do in this repo; 13 blocked on an Owner question; the rest need
network reads, paid providers or another repo (TUA-X, the portfolio repo).

## Already done (proof)
SaaS style 1 (c5980004e, bcap-2/saas-styles/LIVE_MEASURE_2026-11-22.json) and 3 (visual-patterns
enterprise-systematic-structural-axis.md, test_bcap2_saas.py); harvest A6 (scorer.py ABSTAIN/REVISE); D44.5
(b6ca32200); Synsation UX-01..20 dispositions; Anime.js inventory + drills (test_bcap2_animejs.py); brand BI-01..05,
21, 27, 32 (test_bcap2_brand.py); D21 A01-A08, B01-B07, C03-C07, D03, D05-D09, E05-E07, F06, H01-H02
(test_bcap2_d21*.py); tranche 2 items 1-7 and B-1..B-8. CDIO-14 Eased (feat/cdio-eased f48ec1ac3).

## Execution order (agent-executable, ROI first)
| # | id | item | size | state |
|---|---|---|---|---|
| 1 | B55 | Advisory tells SKIP it "clears the anti-slop floor"; add an ABSTAIN branch (hooks/cdio_visual_advisory.js) | S | DONE 184e98ce8 (V-ADV-VERDICT 6/6) |
| 2 | D48-B10 | Score multiplied per bound file: dedupe per page | S | DONE (this commit; V-REVIEW-DEDUPE 6/6) |
| 3 | D48-B9 | Done-gate replays fixed findings: cite current code | M | DONE (V-DSR-STOP-NO-REPLAY-AFTER-CHANGE) |
| 4 | T4-03 | Bind linked CSS and fonts into the reviewed hash | M | DONE (V-DSR-DEPS-*, failing-first) |
| 5 | B57 | Wire check_contrast / check_spacing_system / check_type_levels into tools/design_gate.py | M | DONE contrast (on-role pairs) + declared-base spacing; type-levels not from tokens (V-TOKEN-FLOOR 10/10; 0 new fails on 28 real DESIGN.md) |
| 6 | T4-01 | Independent review of a83d432aa, 5996bb876, 615d6dbbe (fix the doc's wrong SHAs) | S | REVIEWED (pp-code-reviewer, WARNING). HIGH-1 + MEDIUM-1 FIXED (yes-waiver: words must be in the final question or quoted right before it; a yes that negates or answers a two-option question does not waive). OPEN: MEDIUM-2 once the review bound is spent, new taste slop on that page stops blocking (design_donegate_stop.py:65, a83d432aa); LOW-1 "sí, sin revisión" missed; LOW-2 yes missed when the agent's last text no longer repeats the question; "¿Me salto...?" form not in the regex |
| 7 | T4-05 | Router window stops at sentence end; recall over the 2,154 prompts | S | MEASURED, NOT APPLIED: on 2,267 Owner prompts (14 days) the sentence-end window removes 1 false web hit and gains 0, but drops the pinned true positive V-DSR-CLASSIFY-WEB-PAGE-WITH-INTENT ("... BRIEF.md). Necesito que transmita confianza"). Full recall needs hand labels; not fabricated. Owner call if the trade should change |
| 8 | D48-B15, B13 | Weigh the production build; contract-declared single colour scheme | S+S | B13 DONE: the exemption already existed (DESIGN.md taste_overrides with a reason) but the recorder deducted waived findings; now reported under taste_waived, not deducted (V-DSR-TASTE-WAIVER-*, failing-first). B15 DONE: a render whose resources carry dev-server paths (/@vite/, /node_modules/, HMR, Next dev webpack.js) is weighed as plane `dev`; RENDER-PAGE-WEIGHT then passes with "not weighed ... weigh the production build", never deducts (V-DSR-WEIGH-DEV-*, failing-first) |
| 9 | T4-02 | Review rows record facts version and passed facts; re-judge gate 14 | M | ROW HALF DONE: reviews.jsonl rows carry `facts_versions`, `render_passed` (failed anywhere = not passed) and `render_not_measured` ("not weighed"); a v1 render no longer reads as passing the v3 checks (V-DSR-ROW-*, failing-first). OPEN: re-judging gate 14 needs portfolio review rows recorded after this change (portfolio repo, Owner question 13) |
| 10 | D48-A1, A5 | Static checks: rAF lerp without dt; .src vs currentSrc (as librarian proposals) | S | PROPOSED: vault/proposals/2026-12-12_cdio-d48-a1-a5-static-checks.md, both detectors measured on the real Fermento tree from both poles (A1: loader.js hit before 4c4de6f, gone after; A5: pre-fix pizza.js + <picture> markup = 1 hit, fixed = 0). PROMOTED (Owner 2026-12-12 "add them all"): CDIO-07 §13 + CDIO-05 §13, code `modules/cdio/code_checks.py` (follows relative ES imports inside the project root), folded by design_review_record for HTML pages and script files (V-CODE-* 12/12, V-DSR-RECORD-FOLDS-CODE-CHECKS). Live Fermento source: 1 hit, film.js:176. D48-A2/A3/A4/A6/A7/A8 have no proposal yet |
| 11 | B54 | Test that launches design_gate.py like the hook and asserts the deny; automatic trigger for the callables ratchet and the boundary suite | M | DONE: the deny test already existed (V-HOOK-BLOCK-DENIES). New pre-push check 4 (`tools/boundary_prepush.py`, spec vault/specs/boundary-prepush-trigger.md) runs test_hook_boundary / test_callable_reach when a push touches their inputs, only on a checkout that IS the pushed commit (else NOT VERIFIED, pass). pp-code-reviewer APPROVE, 3 MEDIUM + 3 LOW all fixed; V-BPP 12/12; e2e drill of the installed hook ran both real suites (265 s on a starved host) |
| 12 | B56 | Harness honours the deny; fixtures for the ancestor walk and the .git stop | M | DONE: `tools/drill_harness_honours_deny.py` (opt-in, 2 Haiku calls): real headless harness refused the Write in a BLOCK project and let it land in a clean one. V-HOOK-WALK-REACHES-ANCESTOR / STOPS-AT-GIT / NESTED-REPO-PROMOTES (both poles; a timed-out gate reads 'unevaluated', never a pass); V-HOOK 10/10 |
| 13 | B58 | callable_reach transitive reach; V-DESIGN-HARD-FILTERS-REACHED ignores the experience filter; "resolved" = declared in package.json | L | DONE: (a) `scan(transitive=True)` / `--transitive` (report-only; roots = files outside modules/, package __init__ and from-import submodules keyed after review): 174 of 584 union-CALLED symbols lose credit; the ratchet stays on the union sweep (moving it is an Owner baseline call). (b) V-DESIGN-EXPERIENCE-FILTER-REACHED (mutation drill red). (c) a declared package missing from an existing node_modules is unresolved (V-CDICF-SCOPE-11, failing-first). pp-code-reviewer APPROVE, MEDIUM+LOW fixed, drill-proven |
| 14 | AJ-6/7/10/11 | Anime.js done-gate items 6 (reachable), 7 (reduced motion + browser), 10 (UKDL/KV scope), 11 (baseline ratchet) | M | DONE: 7 by library-free reference pages for VP-AJS-001..003 checked in headless Chromium (`tools/test_bcap2_animejs_browser.py` 12/12, a mutant per rule rejected); 6, 10, 11 recorded with evidence in vault/programs/bcap-2/animejs/DISPOSITIONS.md (11: evaluated, not promoted, evidence stays research). Also fixed the pre-existing V-AJS-CORPUS-CLEAN failure from c2c8cdb10 (scroll-pinned-chapter: evidence `observed` -> `local`, Spanish heading the parser requires); Anime.js gate 37/37 |
| 15 | SY-1..4 | Synsation done-gate gaps: 9 stale-reply race, 14 negative corpus discoverable, stale ledger lines, 16 learning scope | M | DONE: SY-1 `tools/test_bcap2_synsation_browser.py` 3/3 (race ends on the last intent; apply-every-reply mutant rejected; failed latest request rolls back with a message). SY-2 the router's web/app_ui/mobile advice names the checker's defect ids on every such prompt (V-SYN-TRAPS-DISCOVERABLE, failing-first; advice deduped across kinds). SY-3 ledger no longer says the videos are missing or the browser plane blocked (the 2026-11-20 bench ran 21/0). SY-4 recorded, not promoted. State-space ontology still not built |
| 16 | BI-12/17/19/20/22/23/24/26/28/35 | Brand items already built | - | DONE before this programme: each is named by a control+pole check in `tools/test_bcap2_brand.py` (exit 0, 2026-12-14), code in modules/ccf/{visual_dna,brand_review,brand_color,brand_release,brand_book,asset_validator}.py |
| 17 | BI-07, BI-30, BI-33 | Brand items still open | - | OPEN: BI-07 no test names it (asset_validator's docstring range BI-01..09 is not proof); BI-30 partial, read-only audit at vault/programs/bcap-2/**/IMPECCABLE_AUDIT.md ("BI-30 stays open"); BI-33 not started |
| 18 | D21-E08 | Motion negative examples observed in a browser | S | DONE: cases 3 (hover-only), 5 (focus lost after a transition), 6 (split-text name: Chromium reads inline-block letters as "W e l c o m e") in `vault/programs/bcap-2/negatives/browser/motion-negatives.html`, `tools/test_bcap2_negatives_browser.py` 7/7 with a rejected mutant per case; case 4 via V-AJS-BROWSER-DRAG-RED; 1, 2, 7 contract-only |
| 19 | D48-D17/D18/D19 | Reusable opening measurement (A/B, phases, waterfall) | M | DONE: `tools/opening_qa.py`; times also from HTML arrival (D18), phases by `--mark` (D17), reached fps; an unseen value is None, a predicate that always throws times out naming its error. `tools/test_opening_qa.py` 11/11 on a fixture with known answers. pp-code-reviewer APPROVE with notes; all 4 MEDIUM + 3 LOW fixed (KB and LCP on the page clock, fps from the first frame, predicates compiled once + bypass_csp, unexposed sizes None, rounding-tolerant identity, KB / slow-HTML fps / LCP-after-release checks added). Decode cost, request audit, crop compare, live smoke stay per-site |
| 20 | D48-B12 | Perf-only edits demand a full design review | M | DONE: `design_review_record.py carry --files page.html` (code `modules/cdio/perf_carry.py`). An approval carries over only if the page differs in load hints alone, every local file it reaches is unchanged, every still is identical and no new render defect appears; anything that cannot be followed refuses. Any change in the project folder refuses too, without parsing. `tools/test_perf_carry.py` 60/60 (GEX44). Two reviews, both WARNING (4 HIGH false carries in total), every finding fixed with its own check; the last fix was not reviewed a third time. Not covered: `<picture>`/AVIF swaps, CSS or script changes, content of remote URLs |
| 21+ | | B60, C01, C08, G03-G07, H03/H05/H06/H07/H09, AGSK-E/FE, D48-B14/C16 | | |

## How to resume (for the next session)
- Work lands on the shared `feature/knowledge-acquisition` checkout, which also holds ~90 commits from other sessions
  that were never audited or pushed. Only this programme's commits are published, on branch `feat/cdio-eased`:
  cherry-pick them onto it in a worktree based on `origin/feature/knowledge-acquisition`, run the touched suites
  there, run OVO (`python tools/oracle_delta.py --project . --json`, ~7 min), record the verdict in ONE call, then
  push the exact sha in a SEPARATE call (`git push origin <sha>:refs/heads/feat/cdio-eased`): the push gate reads
  the verdict before the command runs.
- Pre-existing failures, not from this programme: `test_asc_design_gate` V-ASC-DG-RESUMED-ONCE ([4, 1], same with
  the origin versions of the touched files); `test_cdio_componentry` V-CMP-WIRING (looks for the stale literal
  `EXPECTED_DATASETS = 12`, and a live mirror); `test_cdio_build` / `test_cdio_mobile` mirror drift of
  `cdio-core.md`.
- Next in order: #6 T4-01, #7 T4-05, #8 D48-B15 + B13, #9 T4-02, #10 D48-A1/A5, then the 11+ row.

## Blocked on the Owner (exact questions)
1. S2: a new CDIO-15 dataset for conversational AI surfaces, or extend CDIO-07/09?
2. A4: remove the direct cdio_visual_advisory entry from the live ~/.claude/settings.json (line 368), keeping the dispatcher one?
3. A5: is "6 majors -> 52 -> BLOCK" the severity wanted, or change the major deduction / APPROVE_MIN?
4. D48-B11 / T4-07: honour a project+stage waiver ("demo until launch") with expiry? an exclusion kind for non-design HTML?
5. T4-08: where does CPP-CGVI-001 live?
6. T4-06: which second judge (vendor/model) and budget?
7. BI-16: ship sigilgen (Node dependency) as the CCF vector-lane adapter?
8. BI-31: budget for the 12-brief paid brand benchmark?
9. D44.3: which real Owner site gets the first CDIO-13 recipe run?
10. B59: which second motion reference for REF-MOTION-001?
11. D48-A1..A8: approve promoting them into CDIO-05/07 once proposed?
12. TUA-X #4/#6/#8/#10: authorize work under the TUA-X AGENTS.md code freeze?
13. T4-P1..P3: run the portfolio fixes in the Jacobo repo (dirty, branch hermes-phase-a)?
14. (Answered 2026-12-15, Owner "all rec": strictest option, see row 20.)

## Needs network / paid / another repo (not started)
21-resources C02, D01, D02, D04, E02-E04, F01-F05, G01-G02, H04, H08, A03r; brand BI-00, 06, 08-11, 13-16, 18,
25, 29, 31, 34; D44.1; AJ-12/13 (small paid drill).
