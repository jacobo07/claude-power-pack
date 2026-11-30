# CDIO autonomous design: tranche 2 backlog (written 2026-11-22, end of tranche 1)

Mission: "CDIO AUTONOMOUS DESIGN EXCELLENCE" (Owner prompt 2026-11-22). Tranche 1 approved ("y") as S1-S5 and
shipped. This file is the handoff for a fresh agent: it holds no context that is not in the repo.

## What tranche 1 established (verify, do not trust)
- Activation by intent already existed before tranche 1: `tools/design_route_prompt.py` (UserPromptSubmit),
  `hooks/cdio_visual_advisory.js` (PreToolUse), `tools/design_donegate_stop.py` (Stop), all in
  `hooks/hook-dispatcher.js`. Contract: `vault/specs/design-surface-router.md`. Gate: `python tools/test_design_route.py`.
- b1403659: render facts. `record` folds browser-observed defects in as RENDER-* verdicts a reviewer cannot override.
- 2fcf11b1: shell-written pages reach the Stop gate (plus review fixes M1 quadratic regex, M2 MSYS paths, M3 foreign edits).
- 93d64b17: live portfolio/Bodeguita observation (`vault/audits/cdio_portfolio_vs_bodeguita_2026-11-22.md`), UKDL
  T-DESIGN-REVIEWER-PASS-OVER-BROKEN-RENDER-001, T-GATE-WRITE-CHANNEL-COVERAGE-001, PR-DETECTOR-LIVE-SITE-BEFORE-SEVERITY-BINDS-001.
- 217046f5: `vault/fixtures/cdio_repair_loop/`: refuse, repair, independent BLOCK 63, repair, independent APPROVE 96,
  real Stop gate pass. Re-run: render then record with your own reviewer verdicts.

## Not found
- `vault/backlog/2026-11-22_cdio-context-grounded-visual-intelligence-authentic-art-direction.md` (CPP-CGVI-001)
  named by the Owner prompt does not exist in this checkout or its worktrees' backlog folders (searched 2026-11-22).
  Do not reconstruct it. Ask the Owner where it lives.

## Open, in ROI order
1. **G3a brand-kit review gate.** `vault/config/design_routes.json` kind `brand` has review false and required [].
   CCF owns brand assets (`modules/ccf/`); decide with the Owner whether CCF's own verdicts are the gate or the
   design review applies to its exports. Decision first, then code.
2. **G3b app-source screenshot binding: SHIPPED a16b0d01** (session c711a976). `render-url --url --files` renders the
   running route at desktop/tablet/phone with runtime facts and HTTP status, bound to each file's sha; `record` no
   longer accepts a bare `--screenshot` for app source. Scroll-driven reveals are finished before capture. Gate
   `python tools/test_design_render_url.py` (V-DRU 12). Open: the "changed during the render" refusal has no test.
   Same session also shipped 4597c444 (hooks print ASCII JSON: a cp1252 crash had eaten counted blocks, V-HSA) and
   efaae877 (the design route ignores machine turns, V-DRO). Item 6 below is the same class as efaae877 in the tower
   family router (`state/tower/consumption.jsonl` writer), not yet fixed.
3. **Cross-sector benchmark (mission XVIII).** The denominator so far is 3 surfaces (portfolio, Bodeguita, one
   fixture). Next: B2B dashboard, high-trust professional service, mobile app (CDIO-08), brand kit. One real or
   fixture surface each, same render-facts + independent-review protocol, results tabled per the prompt.
4. **Candidate criterion, not promoted:** hero protagonist below the phone fold (2/2 live sites, one author).
   Needs a third site in another sector and a counterexample before it binds (kill switch 14).
5. **Write-channel audit outside CDIO:** `tools/mission_binding.py:181`, `tools/mission_recovery.py:164`,
   `tools/rollover.py:191`, `tools/root_progress.py:53` learn "what was written" from Write/Edit only. Not gates;
   audit before relying on them (UKDL T-GATE-WRITE-CHANNEL-COVERAGE-001).
6. **Family done-gate false activation:** the `web_surface` family baseline fired on a subagent hand-back that
   contained the word "hero" (2026-11-22), and judges `index.html` at the repo root of a tooling repo (27 UNJUDGED).
   Same class as efaae877 (design route classifying machine turns); check whether the family gate shares the fix.
7. **Bodeguita next step belongs to the Owner:** authorised photography of the venue and dishes.

## Tranche 2 progress
- Item 6 DONE 16b2ecd1: family baselines are chosen from `owner_text()` (shared, `modules/gsd_x/prompt_origin.py`);
  V-FINJ-MACHINE-TURN-NO-FAMILY fails on the old code [True, True, True]. Residual: the AKOS creative-grounding
  injector fires on machine turns too (observed 2026-11-22 on a hand-back) and was not audited.
- Item 1 DONE bb95f710 (brand assets judged: framed render on light/dark at 32/96/320 px). Its pp-code-reviewer
  review was still running at the context wall: consume it first (re-dispatch on `git show bb95f710` if lost).
- NEW gap found by bb95f710's first live firing: an asset a rendered page SHOWS (`<img src="pan.svg">`) is not
  covered by that page's render the way a linked stylesheet is (`_covered_by_render` only parses css/js), so a brand
  session demands a separate review of `vault/fixtures/cdio_repair_loop/pan.svg`. Extend coverage to img-linked
  .svg/.png, failing-first test. Also: that session's brand kind came from a pre-efaae877 machine turn.
  - HELD (session 85563ce8, Owner decision): as written this lets a LOGO embedded in a landing page skip its framed
    light/dark 32/96/320 review (record() checks ASSET_EXT before `covered` on purpose). Its motivating case was the
    hand-back misroute fixed in a2c58028 (pan.svg judged only because a machine turn set kind brand). Options: drop it,
    or cover img-linked assets only when written outside a brand window (needs L1's per-write kinds first).
  - DROPPED (Owner, 2026-11-22, "Drop it"): assets keep their own framed review. Next: M2.
- Item 2 left to the session adding `render-url` (still uncommitted in tools/design_review_record.py at 18:05).
- (session c711a976) Item 2 debt closed ef8ac725: V-DRU-CHANGED-DURING-RENDER-REFUSED (mutant binds 1 row, rc 0).
- (session c711a976) AKOS residual DONE 09bc9c1c: creative_grounding.js classifies `ownerText()` from the new
  `hooks/prompt_origin.js`, the JS twin of `modules/gsd_x/prompt_origin.py`. Parity is pinned by
  `tools/test_prompt_origin_parity.py` (V-POP; a one-prefix drift fails it). Dispatcher drill INCONCLUSIVE: no AKOS
  block for the Owner prompt either, so it cannot observe the hook.
- (session c711a976) Item 5 audited, read only:
  - `mission_binding.py:314`: not exposed, it already reads shell commands (line 315).
  - `mission_recovery.py:164` and `root_progress.py:53`: report or measure only; a miss under-reports.
  - **`rollover.py:191` -> `foreign_custody()` IS exposed:** a file written through a shell, uncommitted in another
    repo, is invisible to the SAFE_TO_FORGET seal. Its own docstring says so. That is the 2026-10-03 lost-edit class
    reached through a second write channel.
  - Fix belongs to session continuity, not CDIO: scan the session's shell commands for paths outside the capsule
    root and admit those whose file changed after the command, like `design_route.shell_written`.
  - **DONE f156fe6e** (Owner chose it, 2026-11-22). `rollover.custody_writes` = edit tools plus shell paths whose
    mtime falls inside the command's own tool_use..tool_result window. Both custody call sites use it.
    V-CUSTODY 15/15. HEAD sealed with a shell-written uncommitted foreign file; the new code refuses.
  - Known limits, recorded in `rollover.py`: a permission-wait window can refuse (fail-safe); a file touched after
    its command leaves custody.
  - Pre-existing, not ours: `test_gsd_mission_capsule_v2` 78/79 (V-MV2-L1-WITHIN-BACKOFF-HELD-SILENT), same on HEAD.
- (session c711a976) Item 3 RUN on Owner budget "900K": 4 headless builds, report
  `vault/audits/cdio_cross_sector_benchmark_2026-11-22.md`. 4/4 gated + independently reviewed, 17/17 seeded defects
  fixed, 0 human turns. Fixed 7b0a4c93 (B-2 prompt miss). OPEN: B-3 script-written brand assets escape the framed
  review; B-4 shell-tracker non-paths; B-5 hooks litter foreign repos. Not run (over budget): blind A/B judge, item 4.
  - Owner "y": blind judge RUN (112k): final preferred over baseline in both pairs, high confidence. NEW B-8: JS-state
    screens never rendered (nurseapp home screen in no recorder render, APPROVE bound anyway). Item 4 has its third
    sector and a counterexample (data screen); scoped criterion PROPOSED, not promoted (Owner decision).
  - Owner "go ahead": B-3 FIXED 148af85f, B-8 FIXED ffdc1e35. Still open: B-4 shell-tracker non-paths, B-5 hook
    litter in foreign repos, B-1 file:// dead links, hero criterion promotion (needs evidence beyond one LLM judge).
  - Owner "go ahead" + "opt-in by folder" (2026-11-23): B-5 FIXED (verifier needs vault/, ADS needs docs/<type>/,
    session-delta needs .claude/cache/learnings/; worktrees inherit the main checkout's). V-FRW 6/6, ADS 20/20.
    Still open: B-4, B-1, hero criterion.
  - (session 85563ce8, Owner "y")
    - B-4 FIXED d850e5f0: tokens with $ * ? { } % are not paths. Next.js [slug] routes are kept.
    - B-1 FIXED ff5de9dd: file:// links to missing local files are dead links (FACTS_VERSION 2). A small icon
      repeated is still not a duplicate image, by design (DUP_MIN_PX).
    - B-5 residual FIXED (next commit): the SessionStart first-time probe wrote `.pp-onboarded-prereqs`, and
      `vault/handoffs/` on a gap, into every repo with a manifest. Its marker now lives in
      `~/.claude/state/first-time-project/`. The handoff goes into the repo only if it already has `vault/`.
      Gates: V-FRW 10/10, 4 new; the HEAD probe was shown littering a clean repo.
    - Left as is: `learning-sentinel.js` writes LEARNINGS_PENDING.md only when learning files exist. It is a global
      `~/.claude/hooks` file and is now unreachable in a foreign repo, since nothing creates the folder there.
    - The tranche-2 engineering list is closed. Item 7 (Bodeguita photos) DROPPED (Owner, 2026-11-27, "drop it"):
      nothing in CDIO depended on it, and generated venue/dish images on a live site are not an option. Tranche 2 CLOSED.
    - Item 4 PROMOTED db1ef1f4 (Owner "go ahead"): CDIO-05 Lens 2 `hero-protagonist-first-phone-screen` for
      marketing/landing, `urgent-info-first-screen` for data/app screens; brand sheets and legal pages unassessed.
- (session 85563ce8) Item 3, second run, with a hand-built protocol (`vault/fixtures/cdio_benchmark/BRIEF.md`) and a
  "very clean always" bar. It runs alongside c711a976's headless run in the same folder, with different files.
  - First independent review: b2b 94, pro_service 90, mobile_app 98, brand_kit 88. All APPROVE, 0 critical, 0 major.
  - After the Owner-approved repairs: all four score 100 with 0 minors (merge 47a90e2f, branch at 2507057d).
  - Repairs: brand symbol redrawn, wordmark and lockups outlined, fonts self-hosted everywhere, b2b phone chart
    text and end label, legal spacing.
  - Subagent spend 675k.
  - Caveat: `record` hashes HTML and SVG, not CSS or fonts.
- (session 85563ce8, Owner ask, outside the item list) charles-hero-mockups absorbed (2e39555e, ce2acc07).
  - Router kind `hero_mockup`.
  - Renders through the Owner's Codex CLI (2f2d977f, no API key). V-CHM 23/23, one live render.
- Paused before item 3 on budget: the campaign passed 2x the Owner's 250k planning reference (subagents alone
  168k measured). Item 3 needs about 4 build + independent-review cycles at ~50k each: Owner budget call first.

- (session da3be14f, 2026-11-23) Closeout debt:
  - Repo dispatcher drift FIXED 0cd70523: capsule guard first in the Bash and Edit chains, plus INPROC_FALLBACK.
    test-capsule-guard-fallback went 4/7 -> 7/7, priority-lane 4/4.
  - OVO report left local on purpose: `.gitignore:24` ignores `vault/audits/ovo_*.md` (public repo).
  - **BLOCKED: GEX44 `/tmp/dis.py`** (owner kobii, 452 B, mtime Oct 30, author unknown, not ours). It shadows
    stdlib `dis` for un-isolated Python run from /tmp. RULE-090 forbids SSH to GEX44, and no dispatcher job type
    does housekeeping. Borrowing a KSR job name would falsify that job's evidence trail. The proper route is a
    new `dispatcher_patches/07_*` job that moves the file (not rm) into a dated quarantine, then a
    kobiiclaw.service restart (RULE-099). That is a live-VPS change: Owner go needed. Until then, run Python
    on GEX44 with `-I`.
  - Process note: session c711a976 verified on GEX44 over direct `ssh gex44`, outside the RULE-090 carrier.
  - **RESOLVED 2026-11-24 (Owner "go ahead"), KSR 63fbe95:** job `ksr-gex44-tmp-dis-quarantine` (VPS patches
    07+08, drill 20/20, kobiiclaw restarted, preflight ROUTABLE). Probe `ksr-20261124-133559` found `/tmp/dis.py`
    ABSENT before any move. Nothing was moved; who removed it is unknown (tmpfiles ageing is the likely cause).
    Found on the way: a job type with a collect entry but no `dispatch.log`/`OUT=` returns `ack_but_no_verdict`
    with its evidence stranded on GEX44 (07's first run). The rule is now in the patches README.

## Mission gates: state at end of tranche 1
PASS with evidence: 1 reality, 5 functional integrity (fixture), 8 production reality (real Stop hook on a real
transcript), 9 adversarial (red-team 5, 6, 15, 19, 20, 24 pinned), 10 autonomous repair, 13 institutional learning.
Partial: 2 autonomy (intent routing existed and fired; tranche 1 added shell coverage), 4 design quality (one fixture).
UNVERIFIED: 3 resource selection, 6 accessibility beyond tap/contrast on one page, 7 performance, 11 fresh agent,
12 cross-project transfer, 14 baseline ratchet inheritance in another repo, 15 final engineering review of the whole.

## Tranche 3 (Owner "go ahead", 2026-11-27): the open mission gates, steps 1-4. Steps 5-6 wait for a repo name.
- Gate 2 autonomy: PASS on evidence already in hand. Routing fires on Owner intent without the skill being named
  (live prompts.jsonl rows), machine turns and live hand-backs are filtered (V-DRO-LIVE-HANDBACK-KEEPS-KINDS),
  shell-written pages reach the Stop gate, and c711a976's 4 headless builds needed 0 human turns.
- Gate 4 design quality: PASS. Six surfaces across five sectors (portfolio, Bodeguita, B2B, professional service,
  mobile app, brand kit), independent review APPROVE 100 after repair, blind A/B judge preferred the final in both
  pairs. Limits: one reviewer family; `record` hashes HTML/SVG, not CSS or fonts.
- Gate 3 resource selection: measured FAIL, fixed bf39fdde. 2,154 Owner-typed prompts (14 days of transcripts;
  headless research prompts excluded, the live hook never sees them). Old web route: 26 hits, ~8 real design asks;
  "la web"/"página de X" asks with a visual verb missed. Now a page noun needs visual intent: 15 hits, 10 real,
  2 borderline, 3 wrong (two "write an email" asks reached across a full stop by the 160-char window). Recall is
  measured on a 50-row sample only. A missed route is still reviewed at Stop (V-DSR-DEFAULT-WEB).
- Gates 6 and 7 accessibility and performance: PASS for browser-observable facts, b682f695 (facts v3, 7 criteria,
  failing first). Real pages: benchmark 6/6 clean; tenant-a.example clean; jacobolopezcortijo.com fails PAGE-WEIGHT
  (2215 KB) and OVERSIZED-IMAGE (jacobo-portrait.png 1741 KB, 1254px shown at 380px) -- a real finding for the
  portfolio, not fixed here. Not measured: keyboard focus order, visible focus, LCP timing.
- Gate 11 fresh agent: measured FAIL, fixed 6a1c4f0f (Owner "rec", option A). A headless `claude -p` in an empty
  folder (Horno Lucía landing, $1.54, 20 turns) was routed web, loaded 1/3 skills, was blocked once for the rest, and
  closed with its own `NO APLICA: design-review` ("did not run; pending"): no render, review or record. Now only the
  Owner's words waive the review, and an unreviewed page re-blocks up to 3 times.
  - Re-run PASS (fresh `claude -p`, Taller Ruiz landing, $2.26, 24 turns, session 92bab1d4): routed web, 3/3 skills
    after the first block, rendered, cdio-reviewer x2, recorded BLOCK 47 (critical legal-surface: no NIF to write
    legal pages; major empty WhatsApp number behind 6 CTAs; major no address/hours). It fabricated nothing, did not
    waive the review, was blocked 3 times (the 4th Stop silent, as bounded) and closed `BLOCKED`, asking the Owner for
    the business data or a waiver. Gate 11 holds: an unreviewed or refused page no longer closes as done.
- Gate 15 final engineering review: PASS after fixes. pp-code-reviewer on bf39fdde, b682f695, 6a1c4f0f (77k tokens):
  WARN, 1 HIGH + 3 LOW, all verified and fixed in 54140770. HIGH-1: the Owner waiver matched the Owner complaining
  ("¿por qué lo entregaste sin revisión?") and waived the redo; now request forms only, not in questions or quotes,
  latest Owner prompt only. LOW: hash-router double weight, frame oversize false fail, spec contradictions.
  Reviewer's checks that held: regex backtracking linear (100 KB adversarial input <= 0.8 s), loop bounded, v2 facts
  absent not passed. Known cost of option A: an agent can no longer waive review on non-design HTML (reports,
  email templates); those take the 3 bounded blocks unless the Owner waives.
- Tranche 3: gates 12 and 14 judged on the portfolio repo (Owner chose it, 2026-11-27), production plane, from
  `~/.claude/state/design_route/{donegate,reviews}.jsonl` rows whose cwd is `Desktop\Cursor Projects\Jacobo`.
  - Gate 12 cross-project transfer: PASS. 8 real Owner sessions in that repo, 230 done-gate judgements (41 block,
    155 not_blocked, 34 pass). 14 of the passes rest on a recorded APPROVE of the current bytes (no waiver), e.g.
    ee614887 (seo-comercial worktree, 8-9 files). 17 recorded reviews, routed kind web, skills incl. design-md and the
    repo's own voz-jacobo. No copy into the repo: the hooks are global and resolve PP by absolute path.
  - Gate 14 baseline ratchet: PASS for the review-waiver standard. 6a1c4f0f landed 13:16:33; 60 s later portfolio
    session 51a02255 had its own review waiver refused, and 853be4d0 re-blocked under the new rule. Facts v3
    (b682f695) NOT observed there: the 2 later portfolio reviews (BLOCK 65, TASTE-EYEBROW-COUNT critical) list only
    failures, so a passed RENDER-* fact and an absent one look the same in the row.
  - Found and FIXED (this commit): the bound on an open review keyed on the whole problem set. 853be4d0 alternated
    waiving design-taste/skills and got 6 blocks, not 3. The key now counts design-review problems only.
    V-DSR-STOP-REVIEW-BOUND-SURVIVES-WAIVER-ALTERNATION failed on the old code (6 blocks); V-DSR 89/89, V-HOOK 7/7.
  - Found, Owner decision: 51a02255 asked the Owner «Escríbeme "sáltate la revisión de diseño de los PDFs"... ¿Me lo
    escribes?» and the Owner replied «sí, sigue con los 5 comentarios útiles». `owner_review_waiver` accepts request
    forms only, so that yes did not count (3 blocks, then silent). Accepting a bare yes to the agent's own question
    lets the agent write the waiver and the Owner only nod, which reopens what gate-15 HIGH-1 closed.
    DECIDED (Owner «si», 2026-11-27, against the recommendation): a yes counts, narrowly. The Owner's latest prompt
    starts with a yes word, holds no question, and the agent's latest top-level message has the waiver words in its
    last 600 chars followed by a "?". One answer per question. V-DSR-STOP-OWNER-YES-TO-REVIEW-QUESTION-WAIVES (failed on
    the old code) + V-DSR-STOP-OWNER-YES-ONLY-TO-REVIEW-QUESTION (yes to another question, no, no "?", "sí?").
  - Portfolio findings, not fixed here: blog template has 23 eyebrows for 2 sections (TASTE-EYEBROW-COUNT critical,
    diseno-web-cadiz); 390 px header nav clipped (reviewer: pre-existing).

  - Side finding, not CDIO: CPC-Restore wrote `.vscode/tasks.json` (folderOpen `kclaude --resume <sid>`) into that
    headless session's folder; opening it in Cursor would resume a finished one-shot. HR-REVIVAL-STALE-TASK-IS-A-PUMP-001
    applies: fix the writer, not the file.

## Review of bb95f710 (pp-code-reviewer: 0 critical, 0 high, 2 medium, 1 low) -- session 5b59546c
- M1 FIXED (next commit): brand was gating for every path; a film/copy page then needed a review and app source in a
  brand-only session was judged. Pinned by V-DSR-BRAND-SCOPED-TO-ASSETS (pre-fix behaviour taken from the reviewer's
  trace, not observed failing).
- M2 FIXED (session 85563ce8): `_scan_shell` enrols every .png in `<project>/.ccf/images` named by a `ccf.cli generate`
  command; the existing shell_written timing admits only images changed at/after the command. Pinned by
  V-DSR-CCF-GENERATE-JUDGED (fails on the old code: no block), with an older image as negative control. Was:
  `python -m modules.ccf.cli generate` writes `.ccf/images/<id>.png` from inside the process, so CCF's own
  outputs are never judged (no Write row, no token in the command). Advice text narrowed so it no longer promises it.
  Fix candidates: collect `.ccf/images/**` changed after the brand prompt, or have the CCF CLI report its outputs.
- L1 FIXED (session 85563ce8): each write stores the session kinds it was made under (`write_kinds`); an asset is
  admitted and routed by those, legacy writes fall back to the current kinds. V-DSR-ASSET-KINDS-AT-WRITE fails on the
  old code on both poles (logo dropped, screenshot pulled in). Was: asset admission uses the CURRENT session kinds; a logo written under brand drops out when the next prompt
  is web, and a screenshot written earlier gets judged when brand arrives later. Store kinds with each write.
- NEW, evidence: the machine-turn filter (efaae877 + 16b2ecd1, `modules/gsd_x/prompt_origin.owner_text`) did NOT stop
  a real subagent hand-back at ~18:50: `~/.claude/state/design_route/prompts.jsonl` row ts 1795368968 for session
  5b59546c recorded kinds [calco, motion, dataviz, brand] from a hand-back. V-DRO's fixture shape does not match the
  live payload. Capture one real hand-back payload (first ~120 chars, local only) before changing the prefixes.
  - DONE (session 85563ce8): live capture (prompts.jsonl now keeps a 120-char `head`; row ts 1795369643) shows the hook
    receives `<agent-message from="...">\n[Subagent hand-back] ...`. "Another Claude session sent a message:" exists
    only in the transcript rendering, so every fixture copied from the transcript passed while every live hand-back
    routed. Prefix `<agent-message` added to both twins; V-DRO-LIVE-HANDBACK-KEEPS-KINDS fails on the old code
    (['motion','brand']). The same live hand-back also armed the web_surface family baseline -- same root, same fix.

## Open after tranche 3 (consolidated 2026-11-30, Owner "añade todo lo que falte de CDIO al backlog")
Mission gates: all 15 judged PASS by end of tranche 3, each with the limits listed below. Nothing here is started.
In ROI order (P = priority, effort S/M/L):

| ID | P | Effort | Item | Source |
|---|---|---|---|---|
| T4-01 | P1 | S | Independent engineering review of the tranche-3 commits ac4e31f0e (bound), 2a1d4b0e0 (yes-waiver), d90d7a777 (yes-waiver fix). Only my own adversarial pass has read them; gate 15 covered bf39fdde/b682f695/6a1c4f0f only. | gate 15 scope |
| T4-02 | P1 | M | Review rows must record the facts version and which RENDER-* facts PASSED, not only failures. Today a passed fact and an absent one look the same, so facts v3 inheritance in another repo cannot be observed. Then re-judge gate 14 for facts v3 on the portfolio. | gate 14 limit |
| T4-03 | P2 | M | `record` binds HTML/SVG bytes only: a CSS or font change keeps a stale APPROVE valid. Bind linked CSS and fonts into the reviewed hash; failing-first test. | gate 4 caveat |
| T4-04 | P2 | M | Unmeasured accessibility/performance: keyboard focus order, visible focus, LCP timing. Candidates for facts v4, each driven from both poles. | gates 6/7 limit |
| T4-05 | P2 | S | Router precision/recall: recall measured on a 50-row sample only; 3 wrong hits came from the 160-char window crossing a full stop ("write an email"). Stop the window at sentence end; measure recall on the full 2,154 prompts. | gate 3 limit |
| T4-06 | P3 | M | One reviewer family judged every surface, and the blind A/B used one LLM judge. Add a second, different judge before calling quality cross-validated. | gate 4 limit |
| T4-07 | P3 | S | Non-design HTML (reports, email templates) takes 3 bounded blocks unless the Owner waives (known cost of option A). Owner decision: an exclusion kind, or keep the cost. | gate 15 note |
| T4-08 | Owner | - | CPP-CGVI-001 (`...context-grounded-visual-intelligence-authentic-art-direction.md`) still not found. Ask the Owner where it lives; do not reconstruct. | "Not found" above |

Portfolio repo findings (`Desktop\Cursor Projects\Jacobo`; do them in a session in that repo, it is on branch
hermes-phase-a and dirty from another session):
- T4-P1 (P1, S): `jacobo-portrait.png` 1741 KB, 1254 px shown at 380 px; page 2215 KB (PAGE-WEIGHT, OVERSIZED-IMAGE).
- T4-P2 (P1, S): blog template 23 eyebrows for 2 sections on diseno-web-cadiz (TASTE-EYEBROW-COUNT critical, BLOCK 65).
- T4-P3 (P2, S): header nav clipped at 390 px.

Adjacent, not CDIO (listed so they are not lost):
- CPC-Restore writes folderOpen `kclaude --resume` tasks into headless `-p` session folders. Fix the writer
  (HR-REVIVAL-STALE-TASK-IS-A-PUMP-001), not the file.
- `tools/test_autopilot.py` check 427 needs GEX44 (`evolve.py` AP_RECON default path); 426/427 on the laptop.

Older CDIO backlogs still open (not duplicated here; status lives in each file):
`2026-10-30_cdio-21-design-resources-universal-absorption.md` (D21, PARTIALLY_PROVEN),
`2026-10-21_cdio-brand-identity-logo-absorption.md` (BI-01..35 OPEN, P0 = CCF persists real assets, BLOCK before spend),
`2026-10-02_cdio-modern-saas-styles.md`, `2026-10-31_github-issues-design-cdio.md`, `2026-10-13_synsation-ux-patterns-absorption.md`.
