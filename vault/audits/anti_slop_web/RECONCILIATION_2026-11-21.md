---
title: Anti-Slop Web audit — 80-finding reconciliation (Reality Scan, Phase 0)
date: 2026-11-21
head: 8af361d1 (feature/knowledge-acquisition)
audit_base: ddde1a224e7074bf1f334b2204ffafbe4ed19a08 — NOT PRESENT in this repo (git cat-file fails); no audit document found in-tree. Every finding was treated as a hypothesis.
method: two read-only reconciliation agents (001-040, 041-080), each finding read against current source; top claims re-read by the integrating session (marked [V]).
status_taxonomy: CONFIRMED / ALREADY_FIXED / FALSE_POSITIVE / DUPLICATE_ROOT_CAUSE / DESIGN_RISK / DOCUMENTATION_ONLY / UNVERIFIED / PARTIAL
---

# Reconciliation ledger

Registration facts: `hooks/cdio_visual_advisory.js` is the only design hook in `~/.claude/settings.json`
(PreToolUse Write|Edit|MultiEdit|NotebookEdit, advisory). `tools/design_route_prompt.py` (UserPromptSubmit),
`tools/design_donegate_stop.py` and `family_donegate_stop.py` (Stop) are reached through
`hooks/hook-dispatcher.js` (:304, :309, :662). The done-gate is fail-open by design and re-blocks at most 3x.

| id | status | RC | owner | evidence |
|---|---|---|---|---|
|001|CONFIRMED [V]|A|modules/cdio/design_route.py|:20 WRITE_TOOLS = Write/Edit/MultiEdit/NotebookEdit; shell writes are invisible to the Stop gate too|
|002|DUP 001|A|same|generators write through the shell|
|003|CONFIRMED|F|vault/config/design_routes.json:5, advisory.js:56|no .astro/.mdx/.less/.svg/.php|
|004|CONFIRMED|F|advisory.js:59, design_route.py:314|.ts/.js only by name regex; Taste lint is HTML-only|
|005|UNVERIFIED|-|advisory.js:146-169|walk to fs root without .git; no weaker control observed|
|006|FALSE_POSITIVE|-|-|no DESIGN.optout mechanism exists; the waiver is `NO APLICA:` (design_route.py:23)|
|007|DESIGN_RISK|D|advisory.js:102-105|DESIGN_SYSTEM.md is a pointer, deliberately unscored|
|008|CONFIRMED|F|advisory.js:95-100|4 filenames; no tailwind/theme/CSS-var discovery|
|009|DESIGN_RISK (partly fixed)|B|design_gate.py:483-496, donegate_stop.py:89|fail-open but loud; SKIP keeps is_done False|
|010|FALSE_POSITIVE|-|agents/woz.md, steve-jobs.md|no host paths|
|011|CONFIRMED|D|design_donegate_stop.py:23,59-66|refused review re-blocks max 3x then passes|
|012|CONFIRMED|D|design_gate.py:649|enforce_hard_filters=False|
|013|CONFIRMED|D|design_gate.py:675-686|capability decisions reported, never move verdict|
|014|CONFIRMED|D|design_gate.py:696 vs advisory.js:361|is_done withheld; only BLOCK denies|
|015|CONFIRMED (mitigated at Stop)|C|design_gate.py:625|declarations only; Stop renders via design_review_record.py|
|016|UNVERIFIED|-|modules/design-md|not examined|
|017|CONFIRMED|C|design_review_record.py:144,180|observed_experience None; --experience optional|
|018|CONFIRMED|C|modules/cdio/scorer.py:406|font names only|
|019|CONFIRMED|G|scorer.py:354-383|purple hue band + one teal only|
|020|UNVERIFIED|-|-|no Zero-Issue module found|
|021|CONFIRMED|C|taste.py, design_gate.py|no token-consumption check|
|022|CONFIRMED|A|advisory.js:23|DESIGN.md edits never gated (design-md lint not run)|
|023|CONFIRMED (absence)|I|-|no token export/sync wiring|
|024|CONFIRMED|I|modules/cdio/componentry_catalog.py|only its test imports it|
|025|FALSE_POSITIVE|-|cdio datasets|0 KobiiCraft hits|
|026|FALSE_POSITIVE|-|design-md, ccf, done_gate, …|0 hits|
|027|CONFIRMED|C|scorer.py:56,285|reviewer-supplied fills, no DOM measure|
|028|DESIGN_RISK (partly fixed)|D|design_route.py:49-67|tsx/vue/css judged only when the prompt names a visual surface|
|029|DESIGN_RISK|D|design_routes.json calco|reference compare only on calco prompts|
|030|CONFIRMED [V]|J|sleepless_qa/dumpers/web.py:181|1280x720 only|
|031|CONFIRMED [V]|J|web.py:200-201|domcontentloaded then screenshot, no settle|
|032|CONFIRMED [V]|J|web.py:179|chromium only|
|033|CONFIRMED|C|scorer.py:197-217|contrast fn, no rendered measurement|
|034|CONFIRMED (absence)|C|-|no keyboard traversal test|
|035|CONFIRMED|C|scorer.py:49,221|44px on supplied value|
|036|CONFIRMED|C|taste.py:216, design_gate.py:221|static regex only|
|037|UNVERIFIED (likely)|C|modules/cdio/ux_contracts.py|not read|
|038|CONFIRMED (absence)|C|-|no perf/web-vitals gate|
|039|DOCUMENTATION_ONLY|H|vault/specs/cdio-12-website-build-workflow.md:37|dataset only, by spec|
|040|CONFIRMED|B|tools/readiness_check.py:79-84|no tests/ -> "(skipped)" passes|
|041|CONFIRMED (design risk)|F|scorer.py:386-403|family outside F1..F10 rejected; no custom/hybrid|
|042|CONFIRMED|C|scorer.py:342|only font sanction automated|
|043|ALREADY_FIXED (CCF scope)|-|ccf/brand_review.py:65, brand_release.py:88|human_signoff / owner_approval|
|044|PARTIAL|H|ccf/identity_set.py:52|logo/palette/font preserved; approved site features not|
|045|CONFIRMED|D|design_routes.json:32|anydesign only under calco|
|046|DESIGN_RISK (waivable)|F|modules/cdio/taste.py:315-333|bans custom cursor, pure #000/#fff, Fraunces/Instrument Serif, beige+brass|
|047|DESIGN_RISK (waivable)|F|CDIO-05:315-331, CDIO-06:276|split header / zigzag / 3-col grid as fingerprints|
|048|CONFIRMED|H|-|no cross-project repetition detector|
|049|CONFIRMED|D|ccf/brand_release.py:139|adapting an existing brand does not route to CCF|
|050|CONFIRMED (documented)|C|ccf/evaluation_engine.py:7-9,23|substring on prompt, no pixels|
|051|CONFIRMED|C|evaluation_engine.py:27|avoid-list vs text|
|052|PARTIAL|C|ccf/brand_review.py:48-67|caller-supplied observations|
|053|ALREADY_FIXED|-|ccf/artifact_compiler.py:83-108|PDF embeds final image|
|054|PARTIAL|C|brand_release.py:110-121|ids compared, not pixels|
|055|CONFIRMED (absence)|G|-|no photo rights/provenance gate|
|056|CONFIRMED|C|taste.py:102|alt read only for em-dash|
|057|CONFIRMED (mitigated)|C|cdio/motion_patterns.py:51-103|path tokens; unknown withheld|
|058|CONFIRMED|D|advisory.js|motion claimed = shown is prose|
|059|PARTIAL|A|karimo-harness/refresh_sources.json|VP-019 absent from hand-enrolled list|
|060|ALREADY_FIXED|-|visual-patterns README:108|V-MGRAM-NO-SINGLE-REF-PROMOTION|
|061|CONFIRMED|A|visual-patterns README:128|--refresh by hand|
|062|CONFIRMED|C|web.py:179|chromium only|
|063|CONFIRMED (design)|H|CDIO-07|floors only (needs human judgment — stays human)|
|064|CONFIRMED [V]|C|web.py:203-223|no scroll step, one viewport|
|065|CONFIRMED [V]|B|web.py:221-232 + verdict/log_pattern.py|`[step_error]` logged, worker exits 0, verdict PASS|
|066|CONFIRMED [V]|B|log_pattern.py:69,100|only 5xx fail; unexpected 401/403/404 pass|
|067|CONFIRMED|H|verdict/visual.py:70|max 3 frames|
|068|CONFIRMED (scope)|C|visual.py:27-48|functional judge; design is cdio-reviewer's|
|069|DOCUMENTATION_ONLY|C|governance/COPY_GOVERNANCE.md:31-37|tone benchmark, no checker|
|070|CONFIRMED|D|COPY_GOVERNANCE.md|V-COPY-01 has no script/hook|
|071|CONFIRMED (mild)|C|COPY_GOVERNANCE.md:13-17|greps served HTML incl. hidden text|
|072|DESIGN_RISK|E|COPY_GOVERNANCE.md:22-29, taste.py:283|universal banned words, no audience waiver|
|073|ALREADY_FIXED (declared)|D|vault/tower/baselines/web_surface/B7.json:179,311|HR-8 status `reviewed`, not automatic|
|074|PARTIAL|G|B7.json:311|hours/address/phone not covered|
|075|CONFIRMED|D|modules/executionos-lite/overlays/seo.md|no route/hook loads it|
|076|CONFIRMED|D|seo.md:7|advice only|
|077|CONFIRMED|D|seo.md:3|advice only (external comparison needs authorised sources)|
|078|CONFIRMED|E|-|served-page gate exists only in the portfolio repo|
|079|CONFIRMED|C|governance/DEPLOY_GOVERNANCE.md:36|DONE = HTTP 200; no robots/noindex/canonical|
|080|CONFIRMED (low confidence)|H|cdio-ux-research agent|no results loop found (shallow search)|

Counts: CONFIRMED 50 (incl. mitigated/absence/design), PARTIAL 5, DESIGN_RISK 7, DOCUMENTATION_ONLY 2,
ALREADY_FIXED 4, FALSE_POSITIVE 5, DUPLICATE 1, UNVERIFIED 5 (005, 016, 020, 037 + 080 low confidence counted as confirmed).

## Root-cause groups

- RC-A write-path blindness (001, 002, 022, 059, 061): detection keyed on tool names / hand-enrolled lists.
- RC-B failure becomes PASS (040, 065, 066; 009 partly): a recorded failure that no verdict consumes.
- RC-C declared, not rendered (015, 017, 018, 021, 027, 033-038, 042, 050-052, 054, 056, 057, 062, 064, 068, 071, 079).
- RC-D advisory where it should bind (011-014, 028, 029, 045, 049, 058, 070, 075-077).
- RC-E wrong layer (072 universal word ban; 078 reusable gate stuck in one project).
- RC-F surface detection / creative over-restriction (003, 004, 008; 041, 046, 047).
- RC-G claims without source (019 palette heuristic aside; 055, 074).
- RC-H no feedback loop (039, 044, 048, 063, 067, 080).
- RC-I built not wired (023, 024).
- RC-J QA realism (030-032).
