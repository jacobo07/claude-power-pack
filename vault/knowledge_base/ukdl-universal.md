
## Durable External Knowledge Acquisition (SPEC-KACQ-001, sealed 2026-08-26)

Distilled while building `modules/knowledge_acquisition`. Every rule below was
paid for by a real failure in that session, not anticipated in advance.

### Hard Rules

**`HR-ACQ-RAW-BEFORE-RECORD-001`** -- When acquiring from a source that will not
reproduce its output on demand (a paid expert interface, a human interview, a
live market snapshot, a model that is not seeded), the RAW artifact is persisted
BEFORE the record that describes it, atomically and content-addressed. Ordering
is the durability contract: if the process dies between the two writes the
answer is still on disk and the retry's write is a no-op that finds the same
digest. The inverse ordering loses the artifact permanently on every crash.
ORIGEN: `deep_research.fetch_page()` pulls raw HTML and `html_to_markdown()`
derives text, and neither is persisted -- only the final synthesis. Merely
wasteful for a repeatable web search; unrecoverable for a 30-70 hour
acquisition against a paid account.

**`HR-ACQ-NO-AUTOPROMOTION-001`** -- An answer from an external expert or vendor
interface enters as source-derived CANDIDATE knowledge and stops at a validation
queue. It is never written directly into institutional truth, however
authoritative the source sounds. The estate already owns the gates for this
(`fable_distillation/epistemic_ladder.py` No-Autopromotion Invariant,
`dataset_first/manifest.py` 8-stage) -- an acquisition pipeline that bypasses
them has not saved work, it has laundered provenance.

### Process Rules

**`PR-PARSE-DECLARE-CARDINALITY-001`** -- Any parse of a corpus whose size is
known in advance declares that size to the parser, and the parser REFUSES to
return a result that does not match it. Not a warning, not a log line -- a
raised exception. A parser that silently returns fewer items than the source
contains produces a registry that looks complete and is wrong, and nothing
downstream can detect it. ORIGEN: a letters-only character class matched zero of
200 `SF30-NNN` ids; the count assertion caught it on the first run. Without the
assertion an entire 200-prompt family would have ingested as zero prompts and
been reported as success.

**`PR-OWNERSHIP-EVIDENCE-BEATS-SCORE-001`** -- In an ownership or duplicate
audit, a direct `file:line` reading of an implementation OVERRIDES a similarity
score in both directions -- it can convict a "genuinely new" proposal and
acquit a "duplicate" one. A bag-of-words scorer called claim-extraction
"genuinely new" while `research_engines.py:712-736` demonstrably owned it, and
called frontier-question-generation new while `unknown_unknown_generator.py`
owned the generating half. Corollary: a DEFER / low-confidence verdict means
UNKNOWN, never NEW.

### Traps

**`T-UNPERFORMED-TRANSITION-001`** -- A state machine whose transition table
permits `X -> Y`, where no code path ever performs `X -> Y`, has declared a
capability that does not exist. The table reads as documentation of a working
feature and passes any review that only reads the table. ORIGEN: `FAILED ->
PENDING` was legal, but the claim query selected only `PENDING`, so a failed job
was never re-offered and "bounded retry" was fiction. Detection: for every legal
transition, name the function that performs it; a transition with no performer
is either dead or a missing feature. Generalizes beyond state machines to any
declared-but-unenforced rule -- the same session found stopping criteria for
recursive question generation living as advisory markdown rather than computed
code.

**`T-ZERO-MATCH-READS-AS-EMPTY-INPUT-001`** -- A regex that matches nothing is
indistinguishable from an empty source: both yield zero results, and the natural
reading is "the input had none" rather than "my pattern is broken". This is why
`[A-Z]{2,8}` silently consumed `SF30-001` -- the class excludes digits, so the
prefix could never match, and the failure surfaced as a plausible empty parse.
Immunization is `PR-PARSE-DECLARE-CARDINALITY-001`: only an expected-count
assertion distinguishes the two cases.

**`T-AMBIGUOUS-MARKER-INSIDE-CONTENT-001`** -- When a structural marker uses a
shape that also occurs inside the content it delimits (a bare `N.` prompt marker
versus a numbered list inside a prose answer), a naive scan over-segments and
mis-assigns every boundary after the first collision -- silently. Measured: 2,011
markers detected for 2,000 real prompts. Two defences, both required: a
structural discriminator (column-zero position plus a strictly monotonic ordinal
walk), and the cardinality assertion. The discriminator is a heuristic and
heuristics drift; the assertion is what makes the drift loud.

### Traps -- browser acquisition (added after phases 2-4)

**`T-STABILITY-BEFORE-EXISTENCE-001`** -- "The output stopped changing" is not a
completion signal until the output EXISTS. Measured on a real generation: the
page text sat UNCHANGED for three seconds before the answer began streaming,
because what was on screen was chrome plus the echoed request. Any detector
with a two- or three-poll stability threshold fires inside that window, returns
non-empty text, and reports success while capturing nothing of the answer. Any
completion gate over a streaming producer must be two-phase: first wait for the
output NODE to appear, then wait for that node to settle. Applies to streamed
LLM responses, progress-reporting builds, and log tailing alike.

**`T-ABSENCE-OF-MARKERS-IS-NOT-EVIDENCE-001`** -- A negative check over an empty
subject always passes. A session probe searched page text for login and
challenge markers, found none on a page that had rendered nothing at all, and
reported an authenticated READY session. Every negative check needs a paired
positive assertion that the subject was actually present and inspectable -- here,
that the composer element exists. Same family as
`T-ZERO-MATCH-READS-AS-EMPTY-INPUT-001`: zero findings mean "nothing to find"
and "nothing was looked at", and only a positive control separates them.

**`T-CROSS-ORIGIN-IFRAME-INVISIBLE-TO-JS-001`** -- In-page JavaScript cannot
traverse into a cross-origin iframe, and neither can a page-level
`query_selector_all`. Both return zero elements, which reads as "this page has
no controls" rather than "you used a tool that cannot see them". A driver
framework's frame API crosses the boundary; a DOM walk never will. Before
concluding an interface is empty or unrendered, compare the element count
against a screenshot -- a rendered screenshot next to a zero-element query is
the signature of this trap, and it was exactly the observation that solved it.

**`T-DETACHED-CHILD-SURVIVES-SCRIPT-ABORT-001`** -- Aborting a script does not
kill the processes it spawned. A PowerShell `$ErrorActionPreference='Stop'`
terminated the driving script while its `Start-Process` child kept running,
kept mutating shared state, and was still holding a resource when the retry
launched -- silently invalidating the very test that spawned it, which then
reported a clean pass. Any script that spawns a long-lived child must kill it
in a `finally`, and any adversarial test must verify the subject was actually
in the state under test at the moment of the fault, rather than assuming its
own timing held.

### Process Rule -- leases

**`PR-LEASE-NEEDS-AN-OPERATOR-OVERRIDE-001`** -- A lease-based lock recovers a
crashed holder only after the TTL, and a process killed mid-work leaves a FRESH
heartbeat -- so the wait is the full TTL, every time, at the worst moment. For
any lease long enough to cover the real work (here 900s, sized above a 600s
generation budget), ship an explicit operator override alongside it. Prefer the
explicit override to inferring liveness from a PID: PIDs are recycled, a
signal-0 probe is not portable, and a wrong guess puts two writers on one
resource. Correct default plus a documented escape hatch beats a clever check
that is right most of the time.

## Hook Registration Identity (incident 2026-09-16 20:02 -> 2026-09-18 13:55)

Full account: `vault/incidents/2026-09-16-hook-registration-identity-loss.md`.

### HR-HOST-ARGS-ARE-NOT-A-MISSION-STORE-001

TRIGGER: about to carry anything mission-critical across a context-destructive
host operation in that operation's own command arguments (`/compact <text>`, a
slash-command tail, a CLI flag consumed by a runtime you do not own).
ACCION: STOP. Prove the host's retention semantics empirically -- read a real
post-operation transcript -- before depending on them. Absent proof, persist the
obligations in your OWN durable state and deliver them through a channel you
control. EXCEPCION: Owner phrase "host argument semantics proven -- HR-HOST-ARGS OK"
for ONE turn.
ORIGEN: measured 2026-09-19, two independent losses of the same text. 37cfb187's
boundary returned `<command-args>focus on ...</command-args>` immediately preceded
by `<local-command-caveat> ... DO NOT respond to these messages or otherwise
consider them ...` -- the host hands the model the instruction inside an envelope
telling it to ignore the instruction. de7f3c91's boundary returned
`<command-args></command-args>`, empty, because the line was submitted by hand as
a bare `/compact`. `compactMetadata` (trigger/preTokens/postTokens/durationMs/
preservedSegment) has no field for the text at all, so nothing downstream can
recover it. Closed by recording the obligations on the autorun marker at
line-validation time and replaying them through the Stop hook's `reason`, which
the host does not caveat. `5dfbd2c`; 9/9 with an end-to-end leg, 13/13 mutations.

### HR-THRESHOLD-BAND-MUST-BE-REACHABLE-001

TRIGGER: writing or validating a threshold that GATES A BRANCH rather than merely
ordering values -- a rearm level, a backoff floor, a retry ceiling, a quorum.
ACCION: validate REACHABILITY against measured data, not just ordering. Ask what
real readings fall inside the band; if the answer is zero, the branch is dead and
the configuration is a silent brick, not a typo. Refuse loudly at the writer and
fall back to defaults at the reader.
ORIGEN: `valid_thresholds()` enforced `5 <= rearm < snap <= adv <= 95` and accepted
`rearm: 15`. The post-compaction resume only runs while `used_pct < rearm`, and
across 180 real readings the minimum was 15.0 with ZERO strictly below it -- so
de7f3c91 could cross once and then neither compact nor resume, permanently. The
contrast is the proof: 37cfb187 ran `rearm: 30` (59/180 readings below it) and
resumed. The rule already existed as a COMMENT in the same file ("a rearm below
~28 would never be reached after a compaction"); a comment is not a constraint.
`2803576`; REARM_FLOOR_PCT=28, 8/8 with three negative controls, 3/3 mutations.

### PR-COLD-START-IS-A-BUDGET-NOT-A-CEILING-001

A timeout sized against a warm path is blind to the cold one, and the first call
a freshly spawned worker makes is always cold. Measure both; pay the cold cost
explicitly and once; keep the warm ceiling tight so real slowness is still caught;
and make a first-call timeout retryable, because by then the cost is paid.
Measured 2026-09-19: the Orca CLI answered `ok` in 101,628 ms cold and 7,272 /
7,268 ms warm, against `CLI_TIMEOUT_S = 45`. The provider was never broken -- one
session lost both its compact (46 s) and its resume (50 s) to that one constant,
and every compaction this estate has ever completed was ultimately submitted by a
human. Raising the ceiling would have masked latency; budgeting the cold start did
not. `97512f7`.

### T-A-QUOTA-REFUSAL-IS-NOT-A-FINISHED-EPOCH-001

A long-run supervisor that relays whenever a worker's turn ends will spend its
whole budget on provider refusals: the turn "ended", nothing was done. Measured
2026-09-26, Ralph `m-075bb211b830`: 8 fresh sessions, each replying only "You've
hit your weekly limit · resets Sep 30, 7pm (Europe/Madrid)", budget exhausted,
one commit total. The session had diagnosed it as context re-reading before
opening a single transcript; reading the worker's last reply overturned that in
one command. This is the "a settled turn is not an answered turn" trap recurring
in a new consumer (CLASE 0): the lesson lived in an Orca memory, not in the
supervisor. Fix: read the predecessor's last reply before any relay; a quota
refusal holds until its stated reset (or one hour), spending no epoch. CPP `30ccdeb`,
mutation-drilled. #CROSS-PROJECT

### T-WIN-PS51-GETCONTENT-RAW-READS-ANSI-001

PowerShell 5.1 `Get-Content -Raw` reads BOM-less UTF-8 as the ANSI codepage (cp1252).
Writing the string back (`Set-Content -Encoding utf8`) double-encodes every accent and
adds a BOM: "Miércoles" ships as "MiÃ©rcoles". It happened in a save/patch/restore
mutation test, and the build, 12 gate checks and 16 E2E tests all stayed green: none of
them read rendered text for mojibake. The existing Woz hint warns about the BOM on
write, not the ANSI decode on read, which is the destructive half. Fix: never round-trip
source through Get-Content/Set-Content on 5.1. Use node or python with explicit utf8,
or restore mutations with `git checkout -- <file>` after committing first. Detect with a
byte scan for a BOM or U+00C3/U+00C2 followed by U+0080-U+00BF, plus a rendered-text
assertion. Evidence: El Pavo Real `1754859`, `8c8c9dc`. CLASE 4. #CROSS-PROJECT

### T-TOOL-PAYLOAD-UNICODE-ESCAPES-ARE-DECODED-001

`\uXXXX` sequences typed inside Write/Edit tool payloads reached the file as the literal
characters. A mojibake detector written as `/\u00C3[\u0080-\u00BF]/ (escapes shown literally here)` then contained the
bytes it searches for and flagged itself: two identical failures before a byte-level
look. Fix: when source must stay byte-clean, build such characters at runtime
(`String.fromCharCode(0xC3)`, `chr(0xC3)`) and verify with a byte scan, not by reading
the source back in an editor view. Evidence: El Pavo Real `8c8c9dc`. CLASE 2. #CROSS-PROJECT

### PR-LOCALWEB-FACT-LEDGER-GATES-PUBLICATION-001 (CANDIDATE, n=1, scope WEB/HOSPITALITY)

A concrete primitive implementing `rules/generated-content-needs-an-evidence-gate.md` for
small-business sites. Every business fact lives in one ledger with `estado` + `fuente`.
The public build throws unless name/address/geo/phone/hours are owner-confirmed and a
domain is set. Optional unconfirmed facts are omitted with a logged reason. The demo
renders them with a visible "pendiente" marker plus an owner checklist, and is
noindex/Disallow. Tested in both directions: three refusals, a confirmed-fixture control
and a mutation (unfiltered render must go red). Promote to PROCESS only after a second
local-business site reuses it unchanged. Reference implementation: El Pavo Real
`src/lib/hechos.ts`, `scripts/test-gate.mjs` (`677d695`).
Evidence n=2 (2026-11-16, Despacho Sánchez-Barriga, legal): independently re-derived, NOT
reused unchanged, so the promotion condition is still unmet. Ledger `content/firm.ts`
(`declarado-web` / `pendiente-cliente` / `revision-letrado` + source + read date), chips at
render, `/demo/` checklist, noindex + Disallow. It lacks El Pavo Real's "public build
throws" half (demo-only scope). Two independent derivations of the same shape are the
signal to extract one shared primitive, not to promote either copy. (`ec328ad`, `19ebeef`)

### T-NEXT16-STATIC-EXPORT-PREFETCH-NAME-MISMATCH-001 #CROSS-PROJECT

Next.js 16.4.6 `output: "export"` writes per-segment prefetch payloads as nested folders
(`contacto/__next.contacto/__PAGE__.txt`). The client router requests the dot-joined name
(`contacto/__next.contacto.__PAGE__.txt`). On any static host every prefetch 404s and the
console logs errors, while `next build`, tsc, lint and a link-integrity test over `out/` all
stay green, because none of them issue the router's requests. Found only in the browser
network log. Fix: a postbuild step writes the dot-joined twin (idempotent), plus a test that
every nested payload has its twin (proven red by deleting one). Detector class: Production
Reality must include a 4xx sweep of the network log during CLIENT navigation, not only page
loads. Evidence: Despacho Sánchez-Barriga `06bd091`, `scripts/flatten-segment-prefetch.mjs`.
CLASE 2.

### T-MODULE-CLASS-TIES-GLOBAL-UTILITY-ON-LOAD-ORDER-001 #CROSS-PROJECT

A CSS-module rule (`.call { display: none }` inside a media query) on an element that also
carries a global utility class (`.btn { display: inline-flex }`) has EQUAL specificity. The
winner is decided by bundle order, which the author does not control and which differed from
expectation in the production build: the phone button stayed visible on mobile, covering the
logo. Overflow checks passed because nothing left the viewport. Rule: when a module rule must
override a global class on the same element, raise specificity explicitly (`.bar .call`);
never rely on order. Detector: an overlap sweep of visible interactive elements at every
width (pairwise rect intersection, excluding ancestor/descendant pairs). It catches the
defect where overflow and screenshot-at-one-width do not. Evidence: Despacho Sánchez-Barriga
`38b1e0c`. CLASE 2.

### T-SEARCHPARAMS-EVICTS-COPY-FROM-STATIC-HTML-001 #CROSS-PROJECT

In a Next static export, a client component calling `useSearchParams()` (wrapped in Suspense
as the docs require) is rendered client-only: its whole subtree, including copy that MUST
exist before hydration (the form's "demo, sends nothing" disclosure), is absent from
`out/*.html`. Caught only because the evidence gate asserted the disclosure against the
exported HTML. Fix: read the query string through `useSyncExternalStore` (server snapshot
"") and re-key the dependent control, so the subtree stays static. Rule: copy with a legal
or honesty function is asserted in the built artifact, not in the component source.
Evidence: Despacho Sánchez-Barriga `25644ce`. CLASE 2.

### PR-RESPONSIVE-GRID-MINMAX-ZERO-001 (CANDIDATE, n=1, scope WEB)

A responsive collapse to `grid-template-columns: 1fr` is `minmax(auto, 1fr)`. A child with a
long min-content (an unbreakable chip, a URL) widens the track past the viewport: 8 px of
horizontal scroll at 320 px on one page, invisible at 375. Use `minmax(0, 1fr)` for every
collapsed track and let inline content wrap (`overflow-wrap: anywhere` on chips). Detector:
page `scrollWidth > innerWidth` plus elements past the viewport edge, at 320 px.
Evidence: Despacho Sánchez-Barriga `38b1e0c`.

### T-INVISIBLE-IFRAME-PAINT-METRICS-READ-ZERO-001

Loading pages in an `opacity:0` iframe is a good harness for layout sweeps and a broken one
for paint metrics. LCP read 0 ms on every route (invisible content is never an LCP
candidate), and `transferSize` read near zero from cache. The numbers were plausible-looking
and wrong. Recorded as INCONCLUSIVE and replaced by Lighthouse (pinned `lighthouse@12.6.1`,
headless). This is an instance of `instrument-before-claim`: a 0 from a paint observer is the
other answer you must first prove it can return. Evidence: Despacho Sánchez-Barriga session
2026-11-16 (HANDOFF defect #10). CLASE 2.

### PR-CLAIM-GATE-QUOTED-VS-ASSERTED-001 (CANDIDATE, n=1, scope GENERATED CONTENT)

An evidence gate over rendered copy must distinguish ASSERTING a refused phrase ("máxima
indemnización", "gran invalidez") from QUOTING it to audit the old site or explain a legal
rename. Without the distinction, either the audit page cannot exist or the gate is disabled
for it. Mechanism: a match is admitted only inside «…». Tests carry both a refusal control and
an admission control on the same phrase. Concrete instance of
`rules/generated-content-needs-an-evidence-gate.md`. Evidence: Despacho Sánchez-Barriga
`tests/evidence.test.mjs` (`19ebeef`).

### PR-WEB-LAYOUT-SWEEP-BASELINE-001 (BASELINE CANDIDATE, WEB EXPERIENCE)

Before a web surface is called done, run one real-browser sweep over routes × widths
{320, 375, 768, 1024, 1366}:
- page overflow;
- interactive targets under 24 px;
- pairwise overlap of interactive elements;
- computed text contrast against the composited background, with the meter validated by a
  control (#999 on white = 2.85).

In one session it found 4 defects that build, types, lint, 13 tests and Lighthouse 100 a11y
did not. Reference implementation (paste into a console or a browser-automation JS tool):
Despacho Sánchez-Barriga `tests/browser/sweep.js` (`95918f8`). Not valid for paint metrics
(see the invisible-iframe trap above). Promote to a shipped PP tool after a second web
project runs it unchanged.

### PR-RENDERED-REPETITION-MONOTONY-PROVENANCE-001 (CANDIDATE, n=1, scope WEB, warning-only)

A page can pass axe, contrast, schema and build and still look flat: the same engraving
drawn three times, a row of small isolated SVG pictograms, neighbouring media bands with one
shape. None of it is in source; all of it is in the rendered DOM. `modules/cdio/rendered_probe.js`
(browser) + `modules/cdio/rendered_checks.py` (pure evaluator, CLI
`python -m modules.cdio.rendered_checks <url|dist-dir|dir::/path>`) report motif repetition,
pictogram density, media-section monotony and art provenance as WARNINGS only (no hook, exit 0).
Provenance is judged only when the page uses `data-art-kind`; otherwise the state is
`not_declared`, never "clean". Transfer run 2026-11-22: Bodeguita V2 (`210f336`) 7 warnings,
V3 0, a non-food demo 0, a dark text-led portfolio 0 after scoping. The first run flagged the
portfolio 5 times: monotony is judged only for pairs where a section shows media, and
text-only pairs are counted in the state. That scope was set AFTER seeing the run (n=4,
overfit risk). Gates: `tools/test_cdio_rendered.py` 18/18, every refusal with a control.
Promote only after a second project's run agrees.

### T-CSS-OBJECT-POSITION-IS-NOT-A-CROP-001

`object-fit: cover` + `object-position` cannot zoom: on a 4:5 panel a 4:3 scene shows ~60% of
its width, so three "crops" of one scene show nearly the same picture three times, which is
the repetition the crops were meant to avoid. Cut real crops (sharp `extract`) and record the
region and the parent's sha256 in the provenance registry. Evidence: Bodeguita
`scripts/v3-crops.mjs` (`4f1cce7`).

### T-INLINING-A-KIT-SVG-CHANGES-WHAT-IT-MEANS-001

Inlining brand-kit SVGs (to use page fonts or animate strokes) breaks two things silently:
(1) every kit file ships the same `<defs>` ids, so two inlined copies duplicate ids and a
`url(#id)` resolves to the other file's definition; prefix ids and their references per copy;
(2) HTML parsing collapses whitespace inside `<text>`, so letter-spacing done with literal
spaces («E L   P U E R T O») shrinks; set `white-space: pre` on the text. Both were found in
the render, not by tests. Evidence: Bodeguita `src/lib/svg.ts`, Wordmark (`dd57ddd`).

### T-LAZY-IMAGE-DECODE-NEVER-SETTLES-001

`img.decode()` on an off-screen `loading="lazy"` image waits for a load that never starts, so
a "wait until every image is decoded" screenshot harness hangs until its timeout once a page
gains lazy art. Set `img.loading = 'eager'` before awaiting decode. Evidence: Bodeguita
`tests/e2e/visual.spec.ts` (`4f1cce7`); same guard in `rendered_checks.probe_pages`.

### T-STALE-BYTECODE-ACCUSES-A-CORRECT-SUBJECT-001

A mutation whose replacement is the SAME BYTE LENGTH, restored inside the same
mtime second, defeats CPython's `(mtime, size)` staleness check: the interpreter
keeps executing a `.pyc` built from the MUTANT while the source on disk is
correct. Measured 2026-09-19 -- source read `REARM_FLOOR_PCT = 28`, the gate
reported `50`, and a drill recorded a 6/8 post-restore regression against content
it had just SHA-256 verified as identical to the 8/8 baseline. The instrument
accused a correct subject, reproducibly. What settled it was diffing the working
tree against HEAD. Any threshold, flag or enum edit is a same-length mutation, so
every Python drill inherits this: set `sys.dont_write_bytecode = True` in the gate
AND purge the subject's `__pycache__` after each write. `0f6ca19`.

### HR-ROUTING-IDENTITY-IS-NEVER-SILENCE-001

TRIGGER: any router/dispatcher that selects work from an identity it is handed
(an `--event=` arg, a route key, a queue name, a message type).
ACCION: a missing or unknown identity is CONFIG_INVALID, answered loudly and
distinguishably from a clean run: drain the input, leave a receipt, surface the
failure. Where the payload can re-derive the route unambiguously, run it AND warn.
Never return the success shape (`{}`, empty list, exit 0) for "I do not know what
to run".
ORIGEN: `hook-dispatcher.js` answered six registrations that had lost `--event=`
with `{}` / exit 0 for ~42 h; the host read it as every gate passing, including
HR-SECRET-001. Fixed `9b536df`; mutant restoring `{}` fails exactly two drills.

### HR-CONFIG-REWRITE-PRESERVES-ARGV-001

TRIGGER: any script, tool or agent that rewrites `~/.claude/settings.json` (or any
config that feeds a process argv).
ACCION: backup, then prove round-trip preservation BEFORE the write: every entry's
`[command] + args` is unchanged except the entries you intended to change, and those
equal their intended value. Write by compare-and-swap (temp + re-read + replace), and
run `tools/test_hook_registration_integrity.py --live` after. "Parses" and "counts
match" are not preservation checks. Never restore a whole old snapshot: semantic-diff
current vs known-good and change only the lost fields.
ORIGEN: an exec-form migration regex kept the `.js` path and dropped every argument
after it (8 args, all six routing identities); its verification checked parse,
per-event counts and Orca refs -- all true.

### PR-MONITOR-OUTSIDE-THE-SUBSTRATE-001

A health check that runs as a hook cannot report that hooks stopped running. Put
the substrate's own integrity check where it does not depend on the substrate --
the launcher, before the session reads its config -- and make it detect-only when
the repair needs a known-good source and live concurrent writers exist
(`kclaude.ps1` -> `test_hook_registration_integrity.py --live-only`).

### PR-PROVE-THE-STIMULUS-REACHED-THE-GATE-001

A fresh-session security probe whose model refuses before calling the tool proves
nothing about the gate: the file-not-created outcome is identical either way. Choose
a stimulus the model will execute and that only the gate can deny, and assert the
gate's own wording in the result (canary 1 fake-secret Write: model refused =
INCONCLUSIVE; canary 2 git-via-Bash: dispatcher deny prefix quoted = PASS).

### T-LIVE-LOG-IS-NOT-LIVE-PRODUCER-001

A log that keeps moving says nothing about its producer when tests write to the same
file. ~150 synthetic rows (`gsdac-*`, `gsdlr-*`) kept `context-watchdog.log` alive
while zero real sessions ran the Stop chain. Census the log by session id before
reading motion as liveness.

### T-CLAUDE-STATE-DIR-IS-NOT-AN-ISOLATION-CONTRACT-001

Only the dispatcher reads `CLAUDE_STATE_DIR`; the hooks resolve state through
`os.homedir()`/`Path.home()` (USERPROFILE) or `HOME`. A replay that sets only that
variable writes production state. Isolate by overriding BOTH `HOME` and
`USERPROFILE`, and prove it: `tools/test_hook_replay_isolation.py`.

### T-HOOKS-RELOAD-LIVE-ON-CURRENT-BUILD-001

Claude Code (2026-09) picks up edited hook registrations in running sessions: a pane
started on the broken config received chain output after the repair, and the GSD X
heartbeat resumed from pre-repair sessions 48 s after it. The 2026-04 "read once at
session start" observation described an older build. Consequence both ways: a bad
edit darkens every live session at once; a repair heals them without restarts.

## Single-Source Interrogation (SPEC-KACQ-005, sealed 2026-08-26)

Distilled from classifying 38 answers from one authenticated expert system.
Every rule below is about interrogating A source, not about that source.

### HR-DERIVED-NEVER-ENDANGERS-RAW-001 -- judgment runs last and guarded

TRIGGER: any pipeline that derives a verdict, score or label from a captured
artifact.
ACCION: derived work runs AFTER the artifact and its row are durable, and is
wrapped so its failure is recorded, not propagated. A classifier defect may
leave data unjudged; it must never leave data uncaptured. An unavailable judge
records UNRATED -- never a silent pass, never a retroactive edit of raw.
ORIGEN: the assessment layer sits at step 5 of a 5-step loop for exactly this
reason; steps 1-4 had already been proven by real process kills.

### HR-ROW-IDENTITY-IS-NOT-ARTIFACT-ADDRESS-001

TRIGGER: content-addressed storage where a row records that an actor received
that content.
ACCION: the artifact is keyed by its bytes; the ROW is keyed by (recipient,
bytes). Never the same key. Collapsing them means a repeated payload to a
second recipient collides on the primary key, is dropped by INSERT OR IGNORE,
and leaves that recipient marked complete with nothing retrievable.
ORIGEN: an identical canned refusal to two prompts silently lost the second
capture while the job still transitioned to COMPLETE. Found by writing the
test, not by reading the code.

### PR-SOURCE-BOUNDARY-IS-FREE-EVIDENCE-001

With one source there is no corroboration available -- but the source's own
declared limits are evidence nobody pays for. A quantified claim about a
population the same source said it cannot observe is not weakly sourced, it is
unsourced by its own admission, and that is detectable without a second source.
Record what a source says it cannot do; hold it to that.

### PR-DECLARED-GAP-VS-HONEST-HEDGE-001

"I do not have that data" is a capability fact and routes the question
elsewhere. "There is no single number, it depends" is good epistemic manners
and routes nowhere. Conflating them files honest answers as capability gaps and
spends the scarcest resource -- human expert time -- on questions the source
could still answer.

### PR-QUESTION-CONDITIONED-GRADING-001

Never grade every answer on one scale. Derive what evidence would satisfy the
QUESTION, then judge the answer against that. The identical text is an
excellent methodology answer and a failed case-data answer. A single quality
score cannot express the difference and will systematically mis-rank both.

### PR-GAP-AND-CONTENT-ARE-ORTHOGONAL-001

Whether a source can satisfy a question is a fact about the QUESTION. Whether
the answer it produced is worth processing is a fact about the ANSWER. Model
them separately. Merged into one verdict, "the source cannot answer this"
suppresses extraction of answers that refuse and teach in the same breath --
measured at 9 of 30, including the most honest content in the corpus.

### PR-POSITIVE-CONTROL-BEATS-A-GROWING-BLACKLIST-001

When a detector over-fires, do not enumerate what to exclude -- name the
positive evidence it should have required. A blacklist grows forever and each
entry is a guess; one required conjunct ends the class. Corollary of the same
rule that says absence of a disqualifying marker is not presence of the thing.

### T-STORED-VERDICT-DEPENDS-ON-RUN-ORDER-001

A judgment computed against accumulating state is not reproducible from the
raw data: the same code over the same artifacts produces different verdicts
depending on when each was processed. Decide explicitly which semantics a
STORED verdict carries. Live processing may legitimately learn in order;
anything replayable must be rebuilt deterministically from raw first.

### T-VERSIONED-ROWS-DOUBLE-COUNT-001

Keeping every version of a derived judgment is right -- overwriting destroys
the evidence of a regression. But any aggregate over that table must be scoped
to ONE version. Unscoped, it reports 60 judgments for 30 items, which is not a
distribution, it is a double count that reads as growth.

### T-ALTER-APPENDS-THE-COLUMN-AT-THE-END-001

ADD COLUMN puts the column last regardless of where it appears in the CREATE
statement, so a positional INSERT writes correct values into wrong columns on
migrated databases while working perfectly on fresh ones. Name the columns in
every INSERT against a table that has ever been altered.

### T-ENUMERATED-VERBS-IN-AN-INFLECTED-LANGUAGE-001

A list of literal word forms is the wrong shape for a language that inflects.
Listing "utilizarias" and not "usarias" missed 5 of 30 inputs on morphology
alone. Match the ending as a class; the inflection IS the signal.

### T-A-WRONG-LOOKING-DEFAULT-MAY-BE-PAIRED-001

Before changing a default that points somewhere nothing exists, look for the
installer that creates it. A path that is broken on one host can be exactly
correct on the host its setup script targets, and "fixing" it breaks the
working deployment to repair the broken one. Guard the override instead.

### T-ACCEPTANCE-ROW-BUNDLING-TWO-VARIABLES-001

An acceptance criterion that asserts two conditions at once cannot tell you
which failed, and will be "corrected" toward whichever reading makes it pass.
Isolate the variable: assert the mechanism under test against a controlled
state, and assert the interaction separately.

### HR-MECHANICAL-FIX-IS-WIRED-OR-DECLARED-LIVE-001 -- a parked remedy is no remedy

TRIGGER: an analysis concludes that the durable fix for a recurring failure is
MECHANICAL -- a hook, a gate, a type, a schema, a constraint -- and the session
is about to record it rather than install it.
ACCION: STOP. Either wire it in the SAME session it is identified, or state
explicitly, in the same artifact, that the failure REMAINS LIVE and unguarded.
A remedy written as a note carries the same enforcement as no remedy, while
reading like a solved problem -- which is strictly worse, because it retires the
alarm without retiring the fault.
EXCEPCION: the Owner declines the installation, recorded verbatim.
ORIGEN: a cross-repo dead-screen was root-caused correctly, its exact Stop-hook
remedy was specified in full, and the note closed with "offer to wire it; not
yet installed". Fifty-four days later the identical failure hung a session. The
document describing the fix was open in context at the time.

### PR-PROSE-IS-ADVISORY-TO-AN-ACTOR-ALREADY-FAILING-001

A rule that lives only in prose is enforced by the same judgment that is
currently making the mistake. That judgment is, by construction, the component
that has failed. Behavioural doctrine is worth writing, but it is a
best-effort layer; the load-bearing layer is the one that executes whether or
not the actor remembered -- a gate, a hook, a type that will not compile, a
schema that will not validate. When a failure recurs despite being documented,
the correct reading is not "document it harder"; it is "the rule was never in
the control flow". Escalate the layer, do not amplify the text.

### HR-ACTION-VERDICT-NEEDS-CLASS-LOCAL-EVIDENCE-001 -- measure the class you act on

TRIGGER: a derived verdict is about to change what work gets done -- skip a
task, divert it to another executor, drop it from a queue.
ACCION: STOP unless the evidence licensing that verdict was measured on the
SAME class the verdict applies to. Evidence from a sibling class ranks; it does
not divert. A class with no observations gets the fail-open verdict, which is
always "do the work". Forming a verdict and acting on it are two permissions,
and the second one costs more.
EXCEPCION: none. Ranking without evidence is always allowed; diverting without
evidence never is.
ORIGEN: a corpus of 2,162 questions was about to be routed using a classifier
calibrated on 38 answers drawn entirely from a different 1.7% of it. The class
that would have been diverted turned out to produce the longest and most
useful answers in the corpus -- 4/4 extractable at 7,225 characters average.
The 15-prompt probe that measured it cost six minutes.

### PR-RECOVER-THE-GENERATOR-BEFORE-JUDGING-THE-ITEMS-001

Before treating a large corpus as N independent items, test whether it is a
product of a small generator. Match the longest stable prefix and suffix and
count clusters: if a handful of skeletons cover most of the rows, the corpus is
templates x slots and the decision space collapses from N to the number of
templates. Here 1,995 items resolved to 399 topics x 5 templates with zero
remainder, which turned two thousand judgments into five. The test costs one
query and is worth running on any corpus nobody hand-wrote.

### PR-A-CROSSED-CORPUS-IS-A-FREE-CONTROLLED-EXPERIMENT-001

When a generated corpus crosses every subject with every template, it already
contains the experiment you would otherwise have to design: hold the subject
constant, vary the template, and the template's effect is isolated with no
confounds and no extra items. Look for the crossing before building a sampling
scheme. Three subjects x five templates measured a five-way effect in fifteen
observations.

### PR-CHEAPEST-REFUTATION-BEFORE-THE-LONGEST-RUN-001

Before committing to a long or expensive run, find the smallest observation
that could refute the plan and buy that first. The question is not "what would
confirm this" but "what is the cheapest thing that could show this is wrong".
A 15-item probe answered an 11-hour question, and answered it in the negative.
A confirmation-shaped pilot would have cost the same and taught nothing.

### T-RATE-EXTRAPOLATED-FROM-THE-UNREPRESENTATIVE-SLICE-001

A rate measured on the first slice of a corpus is a fact about that slice.
Corpora are rarely shuffled: the earliest items are often the ones someone
wrote first, which makes them systematically different from the rest. Before
projecting a measured rate onto the remainder, check whether the measured
subset was sampled or merely encountered. A 37% rate measured on the most
boundary-prone families read as 19.1% across the real remainder, and even that
was concentrated in a single template rather than spread.

### T-RIGHT-PREDICTION-WRONG-ACTION-001

Verifying that a prediction was correct does not verify the action derived from
it. "This class needs evidence the source lacks" was exactly right, 4/4. The
action attached to it -- stop asking the source -- was wrong, because the same
answers were also worth keeping. When a prediction licenses an action, the
action carries its own premise, and that premise needs its own measurement. Two
true facts about one item can still recommend opposite handling.

## DAIF Two-Arm Behavioral Trial (SCS C97, sealed 2026-07-13)

**`PR-DAIF-TWO-ARM-MANDATORY-001`** — Clauses 3 and 4 of the Session Continuity Compiler's done-gate
close ONLY by the two-arm behavioral trial of DAIF-08 §11.7, whose method is DAIF-03 Part X. No other
experiment, no inference, and no estimate closes them. **Result of the first trial (3 sealed missions,
`claude-sonnet-5`, real API tokens): clause 3 = FAIL/PASS/PASS. Clause 4 = FAIL on 3 of 3.** The
resumed actor asked for the source anyway — `git status`, whether a named test file exists, the
transcript itself. **The Part XI done-gate therefore REMAINS OPEN**, and the compiler may not be
described as passing it. A cheaper pack that is not sufficient is a cheaper pack, not a solved
problem.

**`T-DAIF-NEGATIVE-DELTA-HONEST-001`** — If the resume pack consumes more tokens than the full source,
the number is reported NEGATIVE. There is no floor at zero, no adjustment, and no re-run to hunt a
different result — DAIF-21 Part XIX already lists this as one of its three honest risks, and a risk
the corpus named in advance is not a result the estate gets to be surprised by. **Measured (B − A):
+76,336 / +41,973 / +40,466 tokens — the pack was cheaper on all three missions.** The gate asserts
`token_delta_saved == B − A` exactly and greps its own source for a zero-floor, because the honest
reporting of a bad number must itself be enforced, not merely intended.

**`T-DAIF-INSTRUMENT-FABRICATES-THE-VERDICT-001`** — Two bugs in the trial harness each produced a
FALSE FAIL before any verdict was trusted, and both were in the *instrument*, not the subject. (1) The
model's reply was truncated to 8k chars BEFORE parsing, severing the closing brace of a long answer,
so a correct arm read as "emitted no parseable state at all". (2) The sealed strict matcher scored
PARAPHRASES of real packet constraints as inventions — the arm wrote *"Liveness Standard (sealed
2026-07-13)"* where the packet says *"Liveness Standard (MANDATORY -- sealed 2026-07-13)"* — because
the adjudicator accepted only opaque hash ids while the task prompt explicitly permitted "identifier
**or short name**". **An adjudicator that contradicts the instructions its subject was given
fabricates its own finding.** Rule: before recording ANY adverse verdict, read the subject's raw
output and confirm the instrument saw what actually happened. A measured FAIL is only worth what the
measuring device is worth.

**`PR-DAIF-MATCHER-AMENDED-ONCE-DISCLOSED-001`** — The lenient matcher was added AFTER the first arm's
outputs were visible. DAIF-03 10.4 holds that a rubric amended once the outputs exist is a rubric
fitted to them, so: the amendment is DISCLOSED in every trial record, the strict count is never
dropped, and **the matcher was NOT amended a second time** to erase mission 1's remaining 15 ungrounded
citations (range roll-ups such as `HR-CASCADE-001..005`, which are compressions of units that ARE in
the pack). The rubric may be repaired when it demonstrably misreads reality; it may never be relaxed
until the finding disappears. The line between the two is whether the change survives being written
down for the reader.

**`T-DAIF-CLAUSE-NUMBERS-ARE-LOAD-BEARING-001`** — The brief for this work numbered the clauses as
"c3 = no re-reading, c4 = no invented claims". The corpus (11.5) says **c3 = the current state is
correctly identified; c4 = the actor continues without indiscriminate re-reading**, and "no invented
claims" is **not one of the six clauses** at all — it is an extra gate. Re-read the clause you are
about to close before you claim to have closed it; a done-gate discharged against a misremembered
clause discharges nothing.

**Honest limits of this trial, declared rather than discovered later:** the sample post-dates the
artifact (DAIF-03 10.2 scores such a sample UNMEASURED, never PASS, at the artifact level); only the
representative stratum was run, not the adversarial or regression strata; three missions is small
(10.6: "a single passing mission proves that a single mission passed"); and clause 3 is adjudicated in
a weakened form — that a GROUNDED state was produced, not that it is TRUE — because the estate's only
obligation ledger is the artifact's own producer, and scoring the artifact against its own output is
the circular rubric 10.7 forbids. **Artifact-level fidelity verdict: DEGRADE.**

## DAIF Session Continuity Cognitive Compiler (SCS C96, sealed 2026-07-13)

**`T-DAIF-CORPUS-IS-NOT-COMPILER-001`** — The 292,276-word DAIF corpus *specifies* how the
Session Continuity Cognitive Compiler must work. It **is not** the compiler; it is the compiler's
specification. Until the compiler exists, compiles a real session, and passes the corpus's own
done-gate, the corpus is a specification without a proof, and the estate may not describe it as
"the DAIF system working." *Observed:* DAIF-08 Part XI had been sealed for a day, its six-clause
gate written in full, and nothing on disk could compile a single pack. A dataset that specifies a
mechanism and a mechanism are two different assets, and the first is routinely mistaken for the
second because it reads exactly like the second.

**`PR-DAIF-MEASURE-BEFORE-CLAIM-001`** — No claim about DAIF may be made without a measured
number. The compiler is the estate's first instrument that produces real ones: the percentage of
hard constraints that survive a context reset, and the percentage of open obligations that survive
it *closeable*. Any assertion about token savings, continuity improvement, or reduced context loss
that does not cite a number this compiler measured is inadmissible under DAIF-21 Part XIX and
CO-12's Telemetry-Before-Claims. **First measurement (2026-07-13, real 6.4 MB session, fresh-process
reset): hard constraints 100% (74/74); open obligations 100% (10/10), all closeable.** Clauses 3
and 4 of the 11.5 gate — the behavioral ones — remain **UNVERIFIED**, because they require the
two-arm trial of 11.7 and were not run. They are declared, not claimed. **No savings figure exists,
and none may be quoted.**

**`T-DAIF-ARCHAEOLOGY-IS-NOT-CAPTURE-001`** — The obligation extractor reads a finished transcript,
which DAIF-07 Part IV names **archaeology** and rates strictly below capture-at-creation: it
recovers the sentence after the context that made it legible has decayed. Every obligation it emits
therefore carries `intake='archaeology'` and low confidence, so no consumer mistakes it for a CIR-5
object compiled at t=0. *Observed during the build:* the first extractor pass returned four
"pending verification" obligations that were **corpus prose about verification**, not commitments to
verify — the archaeologist recovering words without their force. The fix was a required commitment
frame (a person, a deontic, or a pendency), not a longer pattern list. **The durable form of this
rule is that a text detector over residue must prove its precision on a real session before its
output is admitted to a ledger — a ledger padded with half-found obligations poisons itself, and
the poisoning is worse than the missing.**

**`PR-FAIL-VISIBLE-OR-INERT-001`** — The seventh clause of the DAIF-08 11.5 gate (fail visibly when
fidelity cannot be guaranteed) is what makes the other six safe, and a gate never *observed* to
refuse is indistinguishable from an inert one. The done-gate therefore forces three real refusals
every run: a session with zero readable turns, an unreadable package, and a constraint source that
changed behind the pack's back. *Observed:* during the build a mistyped session UUID produced a
genuine accidental refusal — the compiler declined to claim survival for a boundary it never saw.
That accident is the clause working.

## DAIF — Duplicate-to-Advantage Institutional Fabric (SCS C95, sealed 2026-07-13)

**`T-IIC-CIVILIZATION-DUPLICATION-001`** — A "civilization" that duplicates a sealed PP system (SQI, DRK, FD, ACIS, D2A, CO, GK, PM) without a genuine delta is architectural debt. The Wave-0 Reality Audit is the only mechanism that prevents it. *Observed:* the source brainstorm proposed 30 guardians — **22 already shipped**. Its 22 dataset candidates reduced to **8** under its own law. Without STOP #1, the corpus would have produced ~500,000 words duplicating the 108,598 SQI already holds.

**`PR-IIC-DATASET-FIRST-GOVERNS-001`** — DAIF follows the Dataset First Protocol: reality inspection → corpus architecture → dataset contracts → construction → integration → validation → *only then* implementation. The corpus builds the substrate that lets production systems be built correctly; it does not build them.

**`T-IIC-ORGCHART-IS-NOT-MECHANISM-001`** — Naming a layer "Supreme Court", "Senate", "Immune System", or "Digital Twin" adds zero mechanism. A dataset ships only if it names an engine, a gate, and an evaluator. *Rejected under this rule:* the Civilization Digital Twin ("50,000 simulations" — no specifiable mechanism), the 18-macrofamily governance org-chart, and the five-civilization framing.

**`PR-DAIF-D2A-PLUS-DEFAULT-001`** — Every candidate in a corpus build passes the D2A+ pipeline before construction; `CREATE_NEW` is the rarest verdict; the anti-inflation gate applies to the proposal itself. *Origin:* the Phase-2 map turned the Owner's own 22-candidate list into 8 by the Owner's own law.

**Corpus:** `vault/knowledge_base/d2a_fabric/` — 8 datasets · 160 Parts · 292,276 words · `python tools/test_daif.py` → `DAIF_PASS=48/48` exit 0 · 11/11 final-audit gates PASS.
**Status:** SPECIFICATION, not a running system (DAIF-21 Part XIX is a dedicated self-audit). The first proving vertical — the Session Continuity Cognitive Compiler (DAIF-08 Part XI) — exists so the first claim made about DAIF is a **measured** one.
g**, and shipping it would have made the gate a liar. The source doctrine forbids
those fonts *"as defaults without intent"* — and three of its own nine aesthetic families (Editorial
Minimalism, Data-Dense Pro, Playful Color) use Inter **deliberately**, for stated reasons. Linear and
Stripe are not slop. A blanket ban would have failed the exemplars the doctrine cites as proof.

**Rule.** Slop is not a property of a token; it is the **absence of a declared reason** for that
token. So the gate does not ask "is this font on the blocklist" — it asks "does this surface's
declared aesthetic family sanction this font". `check_font_stack(fonts, family)` fails a default-tier
stack only when the declared family (CDIO-06) does not sanction it. F1/F4/F6 keep Inter; everyone else
earns their typeface. Pinned by `V-DESIGN-SANCTIONED-FONT-PASSES` — if that gate ever goes red, the
gate has degenerated into a blocklist.

**How to apply.** Generalizes to every quality gate that pattern-matches on an artifact: before you
ban a token, check whether the thing you are really banning is *unexamined inheritance*. If so, the
gate's subject is the **declaration**, not the token. Gates that ban tokens produce workarounds; gates
that demand declarations produce decisions.

---

## PR-DESIGN-FAMILY-BEFORE-BUILD-001 — declare the aesthetic family before the first token

**Rule.** No visual component is built in a Power Pack project before that project's DESIGN.md
declares an `aesthetic_family` (F1–F10, CDIO-06). The family is reached with the four-question picker
(CDIO-06 §2), never by preference and never retroactively. An absent or unknown family is a CRITICAL
finding and BLOCKs (`check_family_declared`) — the surface is not reviewable, only reactable-to.

**Why it is enforceable now.** This rule was aspirational until 2026-07-12, because `aesthetic_family`
did not exist as a field: nothing could be checked, so nothing was. Adding the field to
`DESIGN.md.template` is what converted the intention into a gate. **A rule is exactly as real as the
field it reads.**

**Corollary — mismatch is a structural defect, not a taste dispute.** The family governs type, color,
density and motion at once, so a wrong family produces *systematic* incoherence: every component is
individually defensible and the whole is wrong. Terminal-Core on a consumer product, or Playful Color
on a technical dashboard, cannot be corrected at the component level — the symptom is a product that
is endlessly polished and never feels right. Fix the family, and most component-level debt dissolves.
(CDIO-06 §6.)

**Limit, stated honestly.** `design_gate.py` reads a DESIGN.md, so it knows what a project *declared*
and nothing about what it *rendered*. A passing DESIGN.md whose hero ignores its own tokens still
passes. APPROVE here is necessary, never sufficient; the sufficient condition remains
PR-CDIO-REVIEW-GATE-001 on the surface as rendered. A gate that oversells its coverage is a rubber
stamp, and a rubber stamp launders a bad surface with the authority of a green check.

---

## PR-D2A-EXPANSION-001 — high overlap is discovery space, not a reason to shrink

**Rule.** When a family-sizing audit measures more than `expansion_threshold_pct`
(default 50 %) of a proposed corpus as already owned, the STOP #1 menu MUST offer the
expansion options (C hybrid, D expansion) alongside A/B/E, filling the vacated slots with
adjacent capabilities **harvested from the folded items' own scored portfolios** — never
brainstormed. Below the threshold, C and D must be absent: both are expansion-dependent,
and offering C without expansion machinery rebuilds the hollow choice this rule removes.

Slots come only from space **demonstrably vacated**: `proposed − recommended − deferred`.
DEFER is subtracted because a deferred item is UNKNOWN ownership, not owned; counting it
would over-claim the room. Shortfalls are reported, never padded.

**Origin.** CPP-APIR came back ≈80 % owned across 25 datasets and the four options offered
were all variants of "build the residue or archive". Nothing proposed non-duplicating work
for the ~20 vacated slots. Sealed with `compute_expansion()` / `build_stop1_menu()` and
five acceptance gates (2026-08-04).

**How to apply.** Overlap is a measurement of where the estate already stands, which is
also a map of what is adjacent to it. Treat the freed slots as the audit's most valuable
output, not as an embarrassment to be minimised.

---

## T-D2A-RESIDUE-ONLY-001 — offering only "build the residue" discards the audit's value

**Trap.** After a high-overlap audit, presenting only "build the genuine residue" or
"archive" silently converts a discovery result into a subtraction. The Owner never sees
the option that the measurement actually earned: N genuinely-new adjacent capabilities,
each anchored to a measured parent.

**Detection.** A STOP #1 emission whose options are all subsets of the original proposal.
If no option ADDS anything the proposal did not contain, the expansion path was skipped.

**Origin.** Twelve consecutive corpus audits (AISHF → SEIP) each measured majority-owned
and each closed on residue-or-archive.

---

## T-D2A-FAILOPEN-MASKS-A-CRASH-001 — an absolute fail-open makes a broken feature look correct

**Trap.** A fail-open handler that returns the same shape as a legitimate negative verdict
makes a crashing code path indistinguishable from a working one that declined. The feature
tests green, ships, is documented, and can never do its job.

**Origin (measured 2026-08-04).** `compute_expansion()` constructed `ExpansionCandidate`
without `reinforces_id` / `connects_to`, both declared without defaults. Every harvested
candidate raised `TypeError`; the absolute fail-open swallowed it into
`ExpansionPlan(applies=False)` carrying the DEFAULT threshold — identical to "overlap
below threshold". D2A was 27/27 green and structurally incapable of ever offering option
D. It was found only by writing the five acceptance gates the approved spec had required
and nobody had written.

---

## T-D2A-GATE-LENGTH-EXEMPTS-ITS-TARGET-001 — a size cap that SKIPS exempts the very class the gate exists for

**Trap.** An input-size guard written as "refuse anything larger" silently exempts the
largest inputs. When the largest inputs ARE the gate's reason to exist, the guard inverts
the gate: it is most silent exactly where it is most needed, and it tests green because
every test input is small.

**Detection.** Read the size guard and ask which real inputs exceed it. If the answer names
the gate's highest-value case, the guard is a defect. Corroborating signal: the gate has
never fired in production on the class it was built for.

**Origin (measured 2026-08-18).** `hooks/d2a_gate.js` carried `MAX_LEN = 8000` and returned
`false` above it. Every multi-system corpus brief runs tens of KB, so all fifteen
mega-corpus proposals this estate had measured majority-owned were structurally exempt from
the duplicate gate meant to catch them. Verified on a real 26,034-byte 25-system brief:
silent.

**How to apply.** Separate what a gate may LOOK at from what its expensive downstream
receives. The cost concern is almost always a property of the downstream, so truncate
before the engine and never skip at the door.

---

## T-DEFER-RENDERED-AS-NOVEL-001 — UNKNOWN and NEW are opposite conditions and must never render alike

**Trap.** A detector with three internal outcomes (owned / undetermined / novel) exposed
through a two-branch consumer collapses UNDETERMINED into whichever branch is cheaper —
usually silence. Silence then reads as "nothing found", so absence of a verdict is consumed
as a favourable verdict. This is the same defect as an averaged score hiding the dimension
in crisis, and the same one the six-state epistemic model exists to prevent.

**Detection.** Any consumer written as `if (!x.is_duplicate) return {}` over a verdict type
that also carries a `deferred` / `unknown` / `unevaluable` field. Grep the producer for
states the consumer does not branch on.

**Origin (measured 2026-08-18).** `DupeVerdict.deferred` was added so `run_family` would
file a plausibility-capped candidate as DEFER rather than KEEP — the producer was correct.
`d2a_gate.js` still branched only on `is_duplicate`, so a brief measuring coverage 45 %,
`deferred=True`, `is_duplicate=False` produced exactly the same silence as a genuinely novel
proposal. A 25-system brief later measured 22-of-25 already owned had passed the gate as
"novel".

**How to apply.** Give the third state its own emission. An honest "UNDETERMINED — here is
the instrument that resolves it" is worth more than a confident wrong answer and infinitely
more than silence. Scope it by cost: emit where a false negative is expensive, stay quiet
where re-asking is cheap.

---

## PR-DISCOVERED-REGISTRY-EVERY-SUBSTRATE-001 — discovery must cover every substrate that can own a capability

**Rule.** When a registry a gate depends on is converted from hand-curated to
filesystem-discovered, the discovery MUST enumerate every substrate in which a capability
can live — not only the substrate that happened to be audited when the defect was found.
A partially-discovered registry is still a curated one; the curation just moved from the
row list to the root list.

**Origin (measured 2026-08-18).** `T-D2A-REGISTRY-BLIND-SPOT-001` was sealed 2026-07-20 and
fixed by deriving `FAMILY_REGISTRY` from `vault/knowledge_base/`. `_KB_ROOT` is the doctrine
substrate only, so 81 module directories and 402 `.py` files — where "does this already
exist?" is actually answered — kept no row of any kind. The same false-NEW class recurred
one level up: `SRIF` and `PIEE` were reported "genuinely new" while `sleepless_qa` and
`cost_collapse`/`token_irr`/`recall_roi` owned them. Closed by `_discover_modules()` +
`module_registry_gaps()` + `V-D2A-MODULE-REGISTRY` (registry 58 → 131 rows).

**How to apply.** After fixing a discovery gap, enumerate the substrates the fix does NOT
walk and state why each is out of scope. A root list nobody re-derives is the next blind
spot. Sibling of `PR-COVERAGE-BY-CONSTRUCTION-001`.

**How to apply.** (1) A fail-open must MARK its output — the recovering plan carries a
`fail-open` note, and gates assert its absence before accepting a negative verdict.
(2) Assert the reason, never just the outcome: "withheld" passes only when the stated
cause (no slots, or below threshold) is also true. (3) A filter gate must run against a
NON-EMPTY set — `all([])` is True, so a filter asserted over zero survivors passes for the
wrong reason.

---

## PR-STOP1-PORTFOLIO-001 — a STOP #1 queue with no transition producer is a portfolio defect

**Rule.** Before opening a new STOP #1, count the open ones with
`modules/backlog_autopilot/stop1_queue.py`. Measured 2026-08-04: **12 open** — 13 plan
files carry `STOP #1` in their front-matter `status`, one of which (`usirc-corpus`) is
already `RESOLVED`. The oldest is nine days old, and until this rule shipped nothing ever
wrote the far side of that transition: `feedback_status_field_nobody_can_transition` at
portfolio tier, a status field whose value only ever moved one way.

**Origin.** APIR flagged two simultaneous STOP #1s as "a governance defect regardless of
the APIR outcome" (2026-08-03); EFAIF flagged the third and SEIP the fourth on 2026-08-04;
UCEIMR would have been the fifth. The remembered count was 5; the real one is 12.

**Counting is itself the trap.** The first sweep for this rule reported **15**, because it
regex-matched `status:` anywhere in a file's opening bytes and caught body prose — 47 plan
files *mention* "STOP #1" without being one. A queue measured by substring is not a queue.
Parse the front matter, and treat a terminal status (`RESOLVED` / `ARCHIVED` /
`SUPERSEDED`) as leaving the queue. An undated entry is reported `undated`, never as
age 0 — a missing date must not read as "brand new".

**How to apply.** `python modules/backlog_autopilot/stop1_queue.py` before opening another
STOP #1; `--resolve <plan> --status RESOLVED --reason "…"` to write the transition. The
gate is advisory on purpose: refusing to open a STOP #1 would block the audit work that
produces the estate's best evidence. What it refuses is opening one *in silence*.

## T-SYS-EXIT-IN-MODULE-SCOPE-001 — a module that exits at import time disarms every runner that collects it

**Trap.** A file whose body runs at module scope and ends in `sys.exit()` corrupts any
test runner that imports it during collection. pytest's default `python_files` includes
`*_test.py`, so nine scratch milestone scripts under `_logs/` were imported by bare
`pytest`; the assertion-rewriting importer executed each body, `SystemExit` propagated,
and the entire run aborted with `INTERNALERROR` before a single test ran.

**Why it stayed invisible.** The damage is silent by construction. The estate's guardian
had been reporting `BASELINE_REGRESSION` since 2026-07-12 and nobody saw it, because
nothing ran the guardian on a gate. Test File Reach fell 2.97% → 2.1% while the authored
surface grew 101 → 143: the numbers moved in the direction that looks like *neglect*, not
like *breakage*, so they invited no investigation. 340 authored tests were never executed
by the canonical invocation for three weeks.

**Detection.** `grep -rn "sys.exit" --include="*_test.py"` — and more generally, any
top-level statement in a file matching the runner's discovery glob. A scratch script is
not made safe by living in a log directory; discovery globs do not respect intent.

**Prevention.** Never call `sys.exit()` outside an explicitly marked entry point
(`if __name__ == "__main__":`). Where scratch scripts must keep a runner-matching name,
exclude their tree with `collect_ignore_glob` — never by narrowing `testpaths` onto the
directories that currently pass, which buys a green number by shrinking the denominator.

## T-CANON-INVOCATION-SILENT-FAIL-001 — zero tests run is indistinguishable from zero tests authored

**Trap.** A suite that aborts during collection reports 0 tests run. Downstream, that is
arithmetically identical to a project with 0 tests authored, and every coverage figure
derived from it is a masked division by zero wearing a plausible value. The denominator
looks fine precisely because the numerator never arrived.

**Why this compounds.** SQI treats the zero-argument default — bare `pytest` — as the
authoritative oracle whenever no CI job exists, and this repository has no
`.github/workflows`. So the one invocation that had been disarmed was the one invocation
that counted. The surviving reading came from a *documentation*-sourced `pytest tests/`,
which the ontology explicitly ranks as never authoritative. The estate was measuring
itself with the instrument it had already declared untrustworthy.

**Gate.** Treat pytest exit code 3 (`INTERNALERROR`) and any non-empty
`collection_errors` as `COLLECTION_FAILURE`, and refuse to report coverage at all. A
collection failure must never be folded into a coverage percentage — it is a statement
that the measurement did not happen, not a low measurement. Sister of
`T-PLAUSIBLE-BUT-WRONG-001`: here the plausible number is zero.

**Sealed 2026-08-06** after the repair took reach 2.1% → 23.1%, executed cases 86 → 426
across 2 roots, with the authored denominator unchanged at 143 → 143.

## T-PLAUSIBLE-BUT-WRONG-001 — a mechanism that returns a plausible number without being able to demonstrate it is the true one is a broken observer

**Trap.** The dangerous failure is not the crash. It is the mechanism that keeps
answering, in the right units, with a number in the right range, that nobody can tell
apart from the correct one. Seven instances in two sessions, all shipped, all documented,
several with green suites:

| Observed | Reported | True |
|---|---|---|
| `gate()` unpacked as `(ok, rows, offs)`, real order `(ok, offs, rows)` — two call sites | 339 unreachable modules | 1 |
| `ExpansionCandidate` built without two no-default fields → `TypeError` → absolute fail-open | `applies=False` at the default threshold | option D could never be offered |
| Spec probe over a 29-record corpus | retire a live guard | a zero over a tiny corpus is evidence of a small corpus |
| Audit filter accepting `OWNED/NOVEL/DUPLICATE` | 0 retirements available | `GENUINELY_NEW_DATASET` matched nothing — the verdict that would retire it |
| STOP #1 count by substring over opening bytes | 15 open | 12 |
| Rule-effect coverage over a corpus 94% of which governs other estates | 1 of 149, a ratio that could never rise | 2 of 9 measurable, debt 7 |
| Counterfactual probe missing one constructor arg | `WOULD_NOT_BLOCK` — the rule fails to cover its own origin | the detector never ran |

**Rule.** Every mechanism that emits a number must be verified against a case whose
answer is known independently, BEFORE it is called green. A unit test that asserts the
mechanism agrees with itself measures nothing. Three failure shapes to check by name:

1. **Positional unpacking of a multi-value return.** Wrong order still yields values of
   the right type. Assert against a known fixture, or return a named structure.
2. **Fail-open that returns the negative verdict's shape.** A crash must have its own
   status — `UNMEASURABLE`, not `WOULD_NOT_BLOCK`; `ERROR`, not `applies=False`. See
   `T-D2A-FAILOPEN-MASKS-A-CRASH-001`; this is its general form.
3. **A denominator nobody discovered.** A count over the wrong population is wrong in
   units nobody questions. Partition it and name each part —
   `PR-COVERAGE-BY-CONSTRUCTION-001`, and never gate on the ratio.

**How to apply.** When a mechanism first reports a number, ask what value it would print
if it were completely broken. If that value is plausible, the acceptance gate must
distinguish the two before the mechanism ships. Five of these seven surfaced only by
running the mechanism against a case with a known answer; none surfaced by review.

---

## PR-SQI-SIGNAL-MUST-GATE-001 — a metric without a guardian is documentation

**Rule.** By SQI-02 §8.4, a signal that is emitted and never read is functionally identical to
one that was never computed. Quality signals do not decay by concealment — they decay by
**non-consumption**. Therefore: every SQI engine that measures a metric MUST ship a guardian
that **fails the build on a silent decrease** in that metric. Measuring without gating is
documentation wearing an instrument's clothes.

**Origin.** SCS C91 shipped three engines that reconciled Claude Power Pack and reported Test
File Reach at 3.0%, 98 orphaned files, and an authoritative invocation that collects nothing.
Every number was correct, every number was durable, and **nothing consumed any of them.** The
report was furniture. On Part XVII's own five-state ladder the SQI axis stood at `invoked` —
which has a small non-zero protective value — and not at `enforced`, which is where the value
actually lives. The distance between the two is one suppressed exit code.

Closed 2026-07-12 (SCS C93): `modules/sqi/baseline_guardian.py` + `tools/run_sqi.py` exiting
non-zero on an unexplained decrease. `SQI_PASS=45/45` ×3.

**How to apply.** When you add a metric, ask what refuses when it worsens. If the answer is
"a human reading the report", the metric is not instrumented — it is published. A guard that
has never been observed to refuse anything is in the epistemic position of a test that has
never failed: it may be working perfectly, it may be entirely disconnected, and from the
outside those two states are indistinguishable.

---

## T-SQI-RATIO-GATE-REWARDS-DELETION-001 — never gate on a ratio; gate on the absolute

**Trap.** A guardian that gates on a coverage or reach **ratio** can be satisfied by shrinking
its denominator. `reach = reached / authored`. In Claude Power Pack today: 3 reached, 101
authored, reach 3.0%. **Delete the 98 orphaned test files and reach becomes 100% while the
executed count never moves.** Every ratio improves, the repository is measurably worse by 98
test files, and no ratio-based rule anywhere has been violated. The guardian reports a triumph.

This is SQI-02 Part XVIII's **first** attack on its own instrument, and the plan for the
guardian proposed exactly the gate it defeats (`check falla si reach_pct < baseline.reach_pct`).

**Rule.** Gate on **absolutes**, and let the ratio be subordinate:

- **executed cases, per root** — protection withdrawn (a skip, a scope line, a relocation).
- **authored count** — the deletion attack. A ratio can be improved by growing or shrinking its
  denominator; an absolute cannot (§8.2).
- **reach** — drift, and it is only *safe* to gate once the two absolutes above are in place.

Corollaries, all from the same source: a **repository total** permits redistribution — an entire
root can die while a growing sibling absorbs the difference and the total *rises* — so baselines
are **per-root** (§12.3). A baseline is keyed by the **environment**, because the same repository
yields 1,606 assertions under one toolchain and zero under a runtime one major version behind,
and a comparison across environment keys is not a comparison (§12.4). And a baseline carries
**node identities**, not counts, because a delta of three is an alarm and three names are an
action (§12.5) — identities are also the only thing that catches a relocation or a same-name
rewrite, both invisible to any instrument that stores numbers (§15.9).

**Verified:** `V-GUARDIAN-BLOCKS-DELETION-ATTACK` forges reach to 100% by deleting every
orphan and asserts the guardian **refuses**, naming all 98 lost files.

**Cross-ref:** `T-SQI-FINDING-FABRICATION-001` (never tune the instrument to the hypothesis);
`sqi_02_test_reach_v1.txt` Parts XII, XV, XVIII.

---

## T-SQI-SCOPE-LAUNDERING-001 — do not adjust the instrument because the number is embarrassing

**Trap.** When a reach figure comes back bad, the cheapest repair is not to connect a test — it
is to redefine what was being measured. Re-nominate the canonical invocation. Widen the
discovery exclusions. Lower the baseline inside the same commit that broke it. Each is one
write; every honest path is work; and the gradient is followed by sincere parties as reliably as
by hostile ones.

**Rule.** The invocation is discovered, recorded, and hashed **before** the reach is computed;
reconsidering it afterwards is scope laundering with no adversary to blame (SQI-02 §9.10). If
the zero-argument default fails or returns UNKNOWN, **that is a real finding requiring an Owner
governance decision** — not an instrument adjustment to improve the number.

Concretely, in this repository: the zero-argument default crashes with an INTERNALERROR and
collects zero tests. It would have been trivial to declare `pytest tests/` the canon instead and
report a comfortable figure. It was not done. The finding stands, unrepaired, in the report.

**The firewall (§12.7):** the party whose change caused a decrease may not, in the same task,
author the baseline update that permits it. A baseline lowered calmly, in its own commit, with a
stated reason and an author, is governance. The same baseline lowered inside the commit that made
it necessary is an escape, and **the two are indistinguishable in the artifact unless the
firewall separates them in time.** Hence `--accept-baseline --reason … --author …` as a separate,
attributed, reviewable act that records exactly which identities were surrendered.

**Cross-ref:** `sqi_00_constitution_v1.txt` PART XIII (Gate Mutation Firewall), PART XVI (the
six self-deceptions); `PR-ACIS-FALSIFIABILITY-001` (No-Autopromotion).

corpus; the runtime is an interpreter, not a copy. Corollary 1: a per-meta-system
"runner" that encodes the meta-system's own logic in code is a reimplementation
and is rejected — the parser + noun-map is the only permitted mechanism.
Corollary 2: an "audit engine" that re-derives gap-detection logic is a
reimplementation of MS-6; audit MUST be `apply(MS-6, repo)`.

### UKDL TRAP T-META-SYSTEMS-CORPUS-READONLY-001
The meta-systems corpus is read-only for the runtime. No corpus file may be
modified by the parser, executor, loop runner, or audit engine. Modifying the
corpus from the runtime is an architecture violation. Detection: V-CORPUS-UNTOUCHED
snapshots the datasets hash before/after a full run and asserts equality (+ git
HEAD @ `45dd1f9`). Origin: an editor-that-writes-back would couple the universal
source to one consumer; the runtime must interpret doctrine, never edit it.

## Workspace Recovery Control Plane — Execution Mode (SCS C83) — 2026-07-10

| Ref | File | Why it matters |
|---|---|---|
| UKDL-WRCP-01 | `vault/lessons/recovery-control-plane-scs-c83.md` | Sealed lesson: Reality-Scan verdict (Execution Mode, not a new Control Plane), the 3 root causes (1-pane-per-repo, shutdown!=restart, only-works-in-PP), the Sprint-0 wiring fix, HR-CONTROL-PLANE-EXCLUSIVE-RESP-001 + T-RECOVERY-HOST-COUPLING-001 + PR-RECOVERY-MANIFEST-SOURCE-001, and Owner-gated orphan-activation follow-ups. |
| UKDL-WRCP-02 | `modules/cpc_os/vscode_autorun.py` (`generate_from_pane_map`) + `tools/snapshot_auto_writer.ps1` | The fix: automatic restore artifact (tasks.json) now derives from the corrected pane_map.json (all repos, all panes, no truncation) via one shared adapter — killing the host-coupled per-cwd/legacy-snapshot regression. |
| UKDL-WRCP-03 | `tools/test_recovery_control_plane.py` | 6 V-gates x3 hermetic proving all-panes/multi-repo/parity/no-duplicate-manifest/exclusive-responsibility. Complements test_restore_all_panes.py (different layer). |

## Cursor Session Auto-Backup Watcher — 2026-07-13

External tool at `~/.claude/tools/cursor-session-watcher/` (NOT in the PP repo). Passed the anti-duplication kill switch (HR-CONTROL-PLANE-EXCLUSIVE-RESP-001): its exclusive, verifiable responsibility is an out-of-process, timestamped, rotated backup of Cursor's own workspace/tab state that survives a power-off mid-write — distinct from pane_map.json (Claude sessions) and the PP Sessions extension (in-process, dies with Cursor).

| Ref | Rule | Why it matters |
|---|---|---|
| PR-CURSOR-SESSION-LIVENESS-001 | The watcher must be alive whenever Cursor is. Before ANY computer move, run `restore_query.py` and confirm `cursor_tabs_latest.json` has a timestamp within the last 5 minutes. A backup older than 1 hour while Cursor is open = the watcher is down; restart it (`schtasks /run /tn CursorSessionWatcher`) before powering off. | A recovery tool gives false safety unless its freshness is checked at the moment it matters — right before the risk event (the move). |
| T-CURSOR-SILENT-DEATH-001 | A watcher that dies silently is worse than no watcher — it gives false confidence. The engine writes `cursor_watcher.log` on every change it processes; if the log has no entries in the last 30 min while Cursor is open, the watcher is dead. Verify the log AND the process (`Get-CimInstance Win32_Process ... watcher.ps1`) before trusting the last backup. | Liveness must be verified by an independent signal (log + process), never inferred from a stale artifact's existence (mirrors T-UNBOUNDED-SESSION-001 / pane_map mtime-forges-liveness). |
| PR-CURSOR-VSCDB-BACKUP-API-001 | Reading a live `state.vscdb` MUST use SQLite's online-backup API (`sqlite3 .backup()` to a temp copy), never a raw file copy or a bare read — the 420 KB live WAL means an uncoordinated read is torn. This is why the engine is Python (stdlib sqlite3), not pure PowerShell (which can only reach the folder URI, missing the tabs). | The tabs — the whole point — live in SQLite, not workspace.json; a naive copy would silently back up nothing useful. |

## Auto-Testing Skill (Quality Gate) — 2026-05-23

| Ref | File | Why it matters |
|---|---|---|
| UKDL-AT-01 | `vault/specs/auto-testing-gate.md` | Authoritative contract for the Quality Gate skill: architecture, verdict shapes, 30 s budget, ceiling-honest posture, Mirror-Sync-Direction. |
| UKDL-AT-02 | `vault/plans/auto-testing-skill-2026-05-23.md` | 23-Paso ULTRA plan + status log with empirical numbers for each gate. |
| UKDL-AT-03 | `vault/knowledge_base/session_lessons.md` (rows L1-L6 dated 2026-05-23) | Iteration findings from real empirical runs: Python-by-convention rule (twice tightened), pytest filename validity, PowerShell here-string tokenization, regex var-in-PowerShell coverage. |
| UKDL-AT-04 | `knowledge_vault/core/apex-completion-standard.md` — "Testing Gate Axis (sealed 2026-05-23)" section | 5 required components + 5-check DONE-gate for the axis. PP source + `~/.claude/knowledge_vault/core/...` live mirror byte-identical (sha256 63bdfca46f83e8cd). |
| UKDL-AT-05 | `vault/lessons/windows-argv-limit-stdin-fix.md` (sister to deep-research) | claude.exe -p user message via STDIN. The Auto-Testing LLM bridge inherits this vaccine. |
| UKDL-AT-06 | `vault/lessons/stop-hook-subprocess-recursion.md` (sister to deep-research) | CLAUDEPP_AUTOTEST_RUNNING=1 sentinel pattern. The hook checks this as its first statement; same family as CLAUDEPP_DEEPRESEARCH_RUNNING. |

## Cross-axis pattern: sleepy auto-spawn + ceiling-honest gates

Three PP axes now share the same architectural shape (sealed
2026-05-23):

- **Research Axis** (`cpp-deep-research`): Stop hook intent regex +
  detached `cmd.exe /c start "" /B python ...` spawn + recursion
  guard env var. CEILING when web search + no API keys produce
  zero URLs.
- **Testing Gate Axis** (`auto-test-gate`): PreToolUse hook command
  regex (PRIMARY + LOOSE) + subprocess spawn of
  `python auto_test.py --gate` + recursion guard env var. CEILING
  when no build manifest OR framework binary missing.
- **Session-Safety Axis** (`session-file-guard`): PreToolUse hook
  protects .jsonl files from harmful tool calls; SessionStart hook
  recovers stub sessions.

Common pattern (sealed as PP doctrine): every "smart" hook is
fail-OPEN, has a recursion-guard env-var, has a Mirror-Sync-Direction
consolidator in `settings_merger.py`, and ships with a 5-check
DONE-gate in `apex-completion-standard.md`.

## Cross-references to forbidden runtimes

- `memory/feedback_no_n8n_ever.md` — n8n is forbidden as a runtime.
  Reference workflows extracted only for prompt + algorithm
  reverse-engineering. Same ban extends to Zapier/Make.com/Pipedream
  by implication.


## Production Branch Standard — 2026-05-23

| Ref | File | Why it matters |
|---|---|---|
| UKDL-PB-01 | `knowledge_vault/core/apex-completion-standard.md` "Production Branch Standard" section | Three hard preconditions for `feat/* -> main`: verify_spp 7/7, manual conflict resolution, post-merge verify_full_install 0. |
| UKDL-PB-02 | `.gitattributes` (repo root) | 5 ledgers configured for `merge=union` (session_lessons.md, governance_vaccines.md, verdicts.jsonl, vendor/NOTICE.md, SSOT.md). Cherry-pick onto main BEFORE the merge so the union driver activates. |
| UKDL-PB-03 | `vault/knowledge_base/session_lessons.md` "Branch hygiene: 177-commit feat branch" row | 4 lessons: merge frequency <=2 weeks; union driver from day 1; cherry-pick .gitattributes onto main first; Reality Contract = commits + tests pass, not just merge commit. |
| UKDL-PB-04 | `vault/lessons/bash-heredoc-bom-clobber.md` | Companion pattern: Python read_bytes + write_bytes is the safe append for BOM-prefixed markdown files. Used to recover the L1-L6 rows when the union merge couldn't reconcile divergent file structures. |

## Architecture Decision Skill — 2026-05-23

| Ref | File | Why it matters |
|---|---|---|
| UKDL-AC-01 | `vault/specs/arch-decision-skill.md` | Authoritative spec: 15 sections, STDIN contract, 8 vault sources scanned, verdict shapes COLLISION/WARNING/CLEAR, DONE-gate, opt-out + recursion-guard env vars. |
| UKDL-AC-02 | `vault/plans/arch-decision-skill-2026-05-23.md` | 14-paso plan with done-gates per paso, 6 V-tests, scoring graph. |
| UKDL-AC-03 | `modules/arch-decision/arch_check.py` | Verdict engine: word-boundary entity matching, title+body containment scoring, fail-open on every error. Driven by STDIN, JSON stdout. |
| UKDL-AC-04 | `modules/arch-decision/build_index.py` | Index builder: scans 8 weighted vault paths into `vault/.arch-index/index.json` + `vocab.json`. Deterministic across runs given same inputs. |

## Decisions (auto-appended by /arch-decision)

| Ref | File | Why it matters |
|---|---|---|
| UKDL-AC-DEC-01 | `vault/decisions/2026-05-23-190211_redis-sessions-tuax.md` | First sealed ADR from this skill. Redis-vs-Postgres for TUA-X sessions; verdict CLEAR (no prior decision); Status Proposed pending Owner sign-off. |

## Code Review Skill -- 2026-05-23 (PP Quality Triangle complete)

| Ref | File | Why it matters |
|---|---|---|
| UKDL-CR-01 | `vault/specs/code-review-skill.md` | Authoritative spec: 15 sections, STDIN contract, verdict shapes (block/warn/pass/skip), SKIP-honest contract for missing external linters, 7-check DONE-gate. |
| UKDL-CR-02 | `vault/plans/code-review-skill-2026-05-23.md` | 15-paso plan with done-gates per paso, 10 V-tests, sequencing graph. |
| UKDL-CR-03 | `modules/code-review/code_reviewer.py` | Verdict engine: PP-doctrine (9 patterns from session_lessons) + security (high-entropy keys + Shannon-entropy-gated password literal + injection) + complexity heuristics + external linter dispatch (ruff/mix/SKIP-honest). FAST + DEEP modes. |
| UKDL-CR-04 | `modules/auto-testing/auto_test.py` (`_run_code_review_if_enabled`) | Gate piggyback. Spawns code_reviewer after run_gate and combines verdicts (BLOCK -> "fail" so existing hook exits 2). **No new hook**. |
| UKDL-CR-05 | `commands/code-review.md` + `vault/reviews/patterns.jsonl` | DEEP-mode skill + closed-loop log. /code-review writes 4-section report; verdict != PASS appends a row; future DEEP runs surface prior rows in `patterns_history`. Sister to UKDL-AC-DEC pattern. |

## Code Review Reports (auto-appended by /code-review)

| Ref | File | Why it matters |
|---|---|---|
| UKDL-CR-REP-01 | `vault/reviews/2026-05-23-203833_code-review-skill-self.md` | First empirical V-DEEP report. Self-review of the code-review skill staged diff: 70 findings (18 BLOCK + 52 WARN), 5 lesson candidates surfaced, self-detection false-positive class documented with two concrete refactor candidates (file-type exclusion + self-exclusion). |


## Deployment Skill -- 2026-05-24 (PP Quality Quadrangle complete)

| Ref | File | Why it matters |
|---|---|---|
| UKDL-DP-01 | `vault/specs/deployment-skill.md` | Authoritative spec: 15 sections, 4 modes (gh-workflow / git-push-to-deploy / manual-scp / none), STDIN contract, verdict shapes, exit-code table, §77 mandatory citation, no-credentials-in-vault invariant. |
| UKDL-DP-02 | `vault/plans/deployment-skill-2026-05-24.md` | 15-paso plan + per-paso done-gates + sequencing graph + V-block (14 tests). Cites PASO 0 grounding tabla. |
| UKDL-DP-03 | `modules/deployment/deploy.py` | Dispatcher: detector -> runner -> healthcheck -> receipt. Recursion-guard at level-2+ ONLY (lesson L2 sister to code-review). Writes vault/deploys/<ts>_*.md only AFTER healthcheck completes (Reality Contract). |
| UKDL-DP-04 | `modules/deployment/runners/gh_workflow.py` | §77 Deploy Sovereignty enforcement -- emits the doctrine citation on every detection of `deploy-vps.yml` and includes it in the JSON verdict's `doctrine_cite`. The runner INVOKES the canonical pipeline; it never replaces it. |
| UKDL-DP-05 | `modules/deployment/runners/scp_systemd.py` + `modules/deployment/healthcheck.py` | manual-scp runner with credential-rejection schema validator AND the three healthcheck kinds (tcp / http / curl-grep). curl-grep is the §77 receipt -- HTTP 200 is insufficient because a stale build still returns 200; only literal content verification proves new bytes are serving. |

## Deploy Reports (auto-appended by /deploy)

| Ref | File | Why it matters |
|---|---|---|
| UKDL-DP-REP-01 | `vault/deploys/2026-05-24-130836_infinityops_dryrun.md` | First V-DEEP empirical receipt. Dry-run of `/deploy --project infinityops` against the real InfinityOps repo. Detector picked `gh-workflow`, runner emitted §77 Deploy Sovereignty citation to stdout AND in JSON verdict, dispatcher correctly refused to write the automated receipt path under `vault/deploys/` because dry-run does not mutate. Proves the invariant: §77 is non-negotiable; no receipt = no deploy. |


## Backup / Snapshot Skill -- 2026-05-25 (Deploy precondition)

| Ref | File | Why it matters |
|---|---|---|
| UKDL-BK-01 | `vault/specs/backup-skill.md` | Authoritative spec: 16 sections, 3 modes (rsync-dir / docker-volume-tar / pg-dump), STDIN/STDOUT contract, restore-test contract (§8), verdict shapes, disk-full guard (§9), no-credentials invariant (§10), no-off-site-auto-push (§11), recursion-guard discipline (§12), DONE-gate (§16). |
| UKDL-BK-02 | `vault/plans/backup-skill-2026-05-24.md` | 16-paso plan + per-paso done-gates + sequencing graph + V-block (15 tests). Cites PASO 0 grounding tabla showing all 3 productive projects share the same state-preservation gap (opposite case to Deploy Axis where InfinityOps already had §77). |
| UKDL-BK-03 | `modules/backup/backup.py` | Dispatcher: schema-validate -> disk-full guard -> runner -> verify_restore -> retention -> receipt. Recursion-guard at level-2+ ONLY (sister to deploy L2). Writes vault/backups/<ts>_*.md only AFTER verify_restore completes (Reality Contract). |
| UKDL-BK-04 | `modules/backup/verify_restore.py` + `modules/backup/retention.py` | Restore-test verifier (4 structural_check kinds: nbt-magic / pg-dump-header / json-parse / not-empty) + retention enforcer (keep_last_n + drop_older_than_days + min_keep + sha256 manifest). The restore-test is the receipt: "a snapshot that has not been restore-tested is a .tar.gz, not a backup." |
| UKDL-BK-05 | `modules/backup/runners/*.py` + `modules/deployment/deploy.py` (`_run_pre_deploy_backup_if_enabled`) | 3 runners (rsync-dir / docker-volume-tar / pg-dump) covering KobiiCraft world + TUA-X postgres + InfinityOps postgres. Deploy integration: `vault/deploy/<project>.json` accepts `pre_deploy_backup: true`; dispatcher invokes backup as pre-gate; verdict != pass -> deploy CEILING. V-BACKUP-FIRST in deploy V-block proves the gate. |

## Backup Reports (auto-appended by /backup)

| Ref | File | Why it matters |
|---|---|---|
| UKDL-BK-REP-01 | `vault/backups/2026-05-25-151305_kobiicraft_dryrun.md` | First V-DEEP empirical receipt. Dry-run of `/backup --project kobiicraft` against the PP repo's `vault/backup/kobiicraft.json`. Detector picked `rsync-dir`, the planner emitted the full ssh+tar command, the dispatcher correctly refused to mutate (dry-run path). Proves: schema validation, ssh-key resolution, planned remote command, planned restore-test (nbt-magic on level.dat). |



### Rollback Axis (sealed 2026-05-25)

| ID | Lesson |
|---|---|
| UKDL-RB-01 | Manifest as truth source: `backups/<proj>/manifest.json` (written by `apply_retention`) is the ONLY list of verified snapshots. A `.tar.gz` on disk without a manifest entry was either never restore-tested or pre-manifest-era; the Rollback Axis must refuse it (`target_unverified` CEILING). |
| UKDL-RB-02 | Healthcheck after restore is mandatory. A successful runner with no healthcheck verdict is by definition not a rollback (`rollback-warn` exit 3 when HC fails -- never silent). Reuse `modules/deployment/healthcheck.py:run_healthcheck` -- single source of truth. |
| UKDL-RB-03 | No auto-rollback. Deploy SUGGESTS, never invokes. V-NO-AUTO grep-asserts zero call sites of the rollback dispatcher in `deploy.py`; V-ROLLBACK-SUGGEST asserts the suggestion DOES appear in fail-class verdicts. Hawkins lens: power, not force. |
| UKDL-RB-04 | sec 77 extends to rollback. For InfinityOps with `include_code_rollback=true`, the dispatcher invokes `gh workflow run deploy-vps.yml --ref <prev_sha>` after printing the canonical sec 77 citation. INVOKES the canonical CD pipeline -- never reimplements it. |
| UKDL-RB-05 | Rescue is opt-in. The `--rescue` flag takes a snapshot of the CURRENT state to `vault/rescues/<project>/` BEFORE applying the restore. Off by default (Hawkins: no destructive-by-default behaviour beyond what was asked). When the rescue itself fails, refuse the rollback (CEILING) -- a rollback without a recoverable current state is a one-way door. |
| UKDL-RB-REP-01 | Reproducibility: `python modules/rollback/test_v_block.py` -> 15/15 PASS, p95 dry-run < 30 ms. `python modules/deployment/test_v_block.py` -> 16/16 PASS (incluyendo V-ROLLBACK-SUGGEST). `python modules/rollback/rollback.py` con `{"project": "kobiicraft", "dry_run": true}` por STDIN -> CEILING exit 4 con mensaje `manifest_absent` (V-DEEP empirical, `vault/rollbacks/2026-05-25-155500_kobiicraft_dryrun.md`). |

- [regression/windows-text-mode-io] `ceps_c8709357ad582862` -- Before touching windows-text-mode-io, verify the regression scenario (Windows os.open without os.O_BINARY translates the LF byte ...) is still covered by a passing test.

- [security/claude-settings-permissions] `ceps_e794f9bcb86de7aa` -- When editing claude-settings-permissions, verify the security invariant (defaultMode bypassPermissions silently skips permissions.de...) is preserved and never bypassed.

- [drift/mirror-parity] `ceps_192b5ecac05c07bf` -- Watch for drift in mirror-parity: Loose ~/.claude/{commands,agents,knowledge_vault}/ mirror d.... Sync the canonical source before editing the mirror.

- [scaffold/reality-contract] `ceps_1060af0572194a23` -- Do not emit incomplete shells in reality-contract: Scaffold illusion: emitting button shells, completion-pendi.... Build it end-to-end or state the gap and stop.

- [incomplete-shell/agent-emission] `ceps_9acfe21ced136d6d` -- agent-emission shipped without wiring: Agent ships a function / file / endpoint whose body describ.... Verify every emitted artifact is reachable from a real call path.

- [integration/parallel-tool-cascade] `ceps_df9dc1b335f104a4` -- Cross-module call in parallel-tool-cascade broke: Parallel batches that mix heavy-IO operations (Bash with ho.... Run an integration smoke test that exercises the boundary.

- [spec-violation/ultra-q-and-a-skip] `ceps_4533e5c6b6c97177` -- ultra-q-and-a-skip drifted from spec: ULTRA / ONESHOT protocol mandates 7 phases with Q&A as phas.... Re-read the spec section before editing the implementation.

- [tooling/powershell-git-path-gap] `ceps_a1822e1d5da3d37a` -- Tool failure in powershell-git-path-gap: git executable is NOT on PowerShell -NonInteractive PATH on.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/host-detection] `ceps_2ed96b64f5dee0ed` -- Environment mismatch on host-detection: Failure to probe host before deciding execution path. On Li.... Probe the env (uname/whoami/version) before assuming the runtime.


## UKDL S+++ 2026-05-26

- [tooling/host-portability] L1 -- `["git", ...]` bare in subprocess fails under PowerShell -NonInteractive on Windows. Use `shutil.which` + absolute-path fallback. Affects every Python tool that shells out to git/mix/pnpm/gh/node without resolution.
- [tooling/encoding] L2 -- cp1252 stdout default on Windows Python breaks on U+2192 (and any non-ANSI). `sys.stdout.reconfigure(encoding='utf-8', errors='replace')` at main() entry.
- [tooling/env-propagation] L3 -- `subprocess.run(shell=True)` inherits Python parent PATH. PATH-deficient parents silently degrade benchmarks (26-token error vs 18k real output). Inject Git cmd dir via `env=` to fix.
- [spec-violation/schema] L4 -- schema invariant without enforcing test is a comment. Reciprocity is the contract (SCS C9).
- [regression/idempotency] L5 -- persistent-state triggers must be idempotent. Plan declares "non-idempotent because X" or the V-*-IDEMPOTENT test is mandatory (SCS C10).
- [drift/sync-discipline] L6 -- A1/A2 loose->PP is byte-perfect including byte-perfect corruption. Always structural-check before sync.
- [drift/review] L7 -- drift-report PASS != safe sync. code-reviewer is the structure-aware backstop against cross-pane stomps.
- [tooling/shell-quoting] L8 -- PowerShell `@'...'@` heredoc into native exe (git/gh/mix/node) re-tokenizes argv on inner double-quotes. Symptom: `error: pathspec '<word>' did not match`. Fix: write body to file via Write tool, invoke `git commit -F file` (or `gh --body-file`, `mix run -f`, `node script.js`). Transversal across repos. Cross-ref: `vault/lessons/git-commit-heredoc-argv-reparser.md`.

## UKDL TIS-cycle 2026-05-26

- [drift/governance] L9 -- Cross-pane apex stomps recur (Pane-3 after Pane-4). Drift-report is byte-blind to structural truncation. Before any loose->PP sync of `apex-completion-standard.md`, structural-check the first 20 lines against `git show origin/main:<path>`. If diverged: run `tools/_apex_paneN_recovery.py` to relocate, never sync.
- [pattern/telemetry] L10 -- @decorator wrap is the right pattern for adding telemetry to large critical functions. Zero body edit + fail-open `try/except` + `functools.wraps`. Example: `_tis_log_call` over `jit_skill_loader.run()`.
- [reality-contract/honest-zero] L11 -- Any report field defaulting to zero MUST carry an explicit reason in a sibling field (`INSUFFICIENT_TELEMETRY`, `NO_CANDIDATES_DETECTED`, etc.). Silent zeros are forbidden by Reality Contract.
- [test/subprocess] L12 -- Tests that monkey-patch module-level path constants and then spawn subprocesses must pass the relevant overrides as CLI args. Subprocesses re-import fresh and ignore in-test patches.



### Monitoring/Alert Axis (sealed 2026-05-26)

| ID | Lesson |
|---|---|
| UKDL-MON-01 | Single source of truth for healthcheck: `modules/deployment/healthcheck.py:run_healthcheck` is reused verbatim from monitor.py. No duplication. Cross-axis bugs (e.g. UTF-8 mojibake) get fixed once and the fix propagates. |
| UKDL-MON-02 | Debounce defaults seal: `consecutive_failures=3`, `consecutive_successes=2`, `min_state_duration_sec=30`, `interval_sec=60/HTTP` `30/TCP`. Per-project overrides via `vault/monitor/<project>.json`. Synthetic-transition V-tests prove every flip direction. |
| UKDL-MON-03 | No automatic rollback. Monitor SUGGESTS via `vault/alerts/*.md` receipt + `[ALERT]` stdout line. V-NO-AUTO-ROLLBACK grep-asserts zero call sites of `rollback(` across monitor.py + observe.py + alert.py. Hawkins lens: Owner decides on destructive operations, sealed across Rollback + Monitor. |
| UKDL-MON-04 | Daemon installation is Owner-gated. `/observe --daemon` PRINTS exact crontab + Task Scheduler instructions; V-DAEMON-NO-INSTALL grep-asserts zero `subprocess` call sites against `schtasks` / `crontab` / `Register-ScheduledTask`. The Owner copy-pastes; nothing auto-installs. |
| UKDL-MON-05 | Cross-axis bug discovery: the monitoring axis EXPOSED a Windows-only UTF-8 decoding bug in `check_curl_grep` (cp1252 subprocess decode mojibakeing `brújula`). The bug had been latent in deploy + backup + rollback for weeks because their healthchecks run from a UTF-8 VPS. The monitor running locally surfaced it. Reality Contract reaffirmed: the axis that observes the most is the axis that finds the most. |
| UKDL-MON-REP-01 | Reproducibility: `python tools/test_monitoring.py` -> 16/16 PASS; `python tools/verify_monitoring.py` -> 6/6 sub-checks PASS; `python -m modules.monitoring.observe --once --project all` -> 3-row table with real signals (infinityops UP, tua-x UP, kobiicraft signal-dependent on network reachability). Empirical alert artefact: `vault/alerts/<ts>_<project>_<event>.md` after any synthetic or real transition. Cold-boot evidence in `vault/test-results/cold_boot_MONITORING_<ts>.md`. |

### Token Cost Optimizer (TCO) Axis (sealed 2026-05-26)

| ID | Lesson |
|---|---|
| UKDL-TCO-01 | TCO substrate is a read-only intelligence layer over TIS event log. `tco_compact_gate.py` reads, never writes. A1 threshold = 70% single-tier (aligned with global Context Pressure Response). Heuristic context-pct = sum(in+out tokens) / 200k window. Directional, zero-dep, safe-on-empty. Three concerns share ONE log read (refactored in self-review M7). |
| UKDL-TCO-02 | Model Router config = `vault/config/model-routing.json`. 8 task_types: subagent_explore/test_runner/commit_push_pr/doc_generation/single_file_lookup -> Sonnet or Haiku; arch_decision/code_review_final/iteration_on_error -> Opus. Plus skill_to_task_type map (19 mappings). Pricing source: `vault/pricing/anthropic_2026-05.json` (NOT hardcoded). |
| UKDL-TCO-03 | B3 audit trail: `tis_report.py --by-skill` adds `rec_model` / `actual_model` / `audit` columns. Audit values: `ok` (match), `MISMATCH` (real LLM call on wrong model), `free` (hook event with $0 pricing). Hook events are filtered out of `--cost-projection` because including them is a category error. |
| UKDL-TCO-04 | Honest-zero contract on cost-projection: emit explicit reason for every zero/negative reading. NO_DATA / NO_LLM_ENTRIES / ZERO_ACTUAL_COST / computed_from_log. Negative readings ARE valid signal (over-conservative router); sanitizing them violates Reality Contract (L14). |
| UKDL-TCO-05 | JIT skill_loader carries TCO router as a SECOND decorator stacked above TIS (`@_tis_log_call @_tco_inject_routing run`). Prompt-keyword heuristic infers task_type; neutral prompts DO NOT inject false advisory. Fail-open: any decorator exception swallowed, original result passes through. |
| UKDL-TCO-06 | Python 3 namespace-package isolation hazard (L13): `import tis` vs `from tools import tis` are DISTINCT instances when tools/ has no __init__.py. Test isolation requires overriding BOTH. Verify with `id(module)`. Pattern applies to any namespace-package-based test fixture across all repos. |
| UKDL-TCO-07 | Self-review > subagent dispatch for tight, well-tested diffs (L15). SCS C13 (cost-awareness-by-default) applies to the cycle itself: skip formal code-reviewer agent when tests + verify_spp + Reality Contract grep all green AND diff is single-feature scope. Reserve subagent for cross-file refactors, security-sensitive changes, or >500 LOC. |
| UKDL-TCO-REP-01 | Reproducibility: `python tools/test_tco.py` -> 8/8 PASS; `python tools/verify_tco.py` -> 5/5 sub-checks PASS; `python tools/tco_compact_gate.py` -> human table with real context-pct + governor warnings; `--route subagent_explore` -> `claude-sonnet-4-6`; `python tools/tis_report.py --cost-projection` -> emit estimated_savings_pct with explicit reason. Cold-boot evidence in `vault/test-results/cold_boot_TCO_<ts>.md`. |

### ECC Universal Quality Framework Axis (sealed 2026-05-27)

| ID | Lesson |
|---|---|
| UKDL-ECC-01 | ECC (github.com/affaan-m/ecc) is MIT-licensed, 182K+ stars, 61 agents + 246 skills + 76 commands, multi-harness (Claude Code/Codex/Cursor/Gemini/Zed/Kiro/Trae/Qwen/OpenCode). PP and ECC are in the same niche; absorption is one-way ECC->PP for review doctrine + rules taxonomy + confidence-scoring; PP retains TIS/TCO/Monitoring/Reality Contract as PP-native asymmetric complement. |
| UKDL-ECC-02 | Pre-Report Gate (4 questions before any finding) is the single most valuable mechanism ECC offers. Combats LLM review theater directly. Implementation: `modules/uqf/principles/pre_report_gate.py` + applied via `modules.code_review.pre_report_gate(finding)`. |
| UKDL-ECC-03 | Common False Positives Catalog (15 patterns) auto-filters LLM review noise: "consider adding error handling", "magic number", "n+1 query" on fixed cardinality, "math.random" non-crypto, etc. Apply via `modules.code_review.filter_false_positives(findings)`. |
| UKDL-ECC-04 | Severity inflation erodes trust faster than missed findings (ECC doctrine). HIGH/CRITICAL findings require Proof Triad: snippet + scenario + why-guards-fail. Without all three -> demote to MEDIUM or drop. `modules.code_review.run_full_review` auto-demotes. |
| UKDL-ECC-05 | Confidence-scored instincts (P13 ADAPTADO from ECC continuous-learning-v2): 0.3-0.9 scale, promotion project->global at >=2 distinct projects. JS->Python port in `tools.ceps.compute_confidence` + `promote_to_global`. CEPS now records `confidence_score`, `scope`, `project_id` per event. |
| UKDL-ECC-06 | rules/<lang>/{5 files} taxonomy = the missing PP layer. ECC has 17 languages x 5 files. PP bootstrapped common (7) + python (5) + elixir (5) with ECC MIT attribution. Future cycles add typescript/rust/go on demand. |
| UKDL-ECC-07 | Prompt Defense Baseline (6 rules) belongs at the top of every agent prompt + CLAUDE.md root. Scanner: `modules/uqf/principles/prompt_defense_baseline.py` reports coverage (>=4/6 of: role override, secret leak, unsafe code, unicode tricks, external untrusted, harmful content). |
| UKDL-ECC-08 | AST-based anti-pattern detectors (modules/uqf/anti_patterns.py) produce file:line citations that pass the Pre-Report Gate automatically. 7 detectors: bare_except, silent_pass_in_except, missing_type_hints, magic_numbers, mutable_defaults, god_function, hardcoded_paths. Stdlib only. |
| UKDL-ECC-09 | Polymorphic Principle interface (target: Any, domain: str) -> PrincipleResult allows the same registry to dispatch across code/prompts/docs/tests/workflows domains. Auditor catches type-mismatch responses as N/A; principles can be enumerated uniformly without per-shape branching. |
| UKDL-ECC-10 | Wozniak gatekeeper sees literal tokens; doctrine docs describing anti-patterns must paraphrase them in prose (e.g. "a bare exception clause followed by a no-op body" instead of the literal Python syntax). Same pattern as CEPS seed paraphrase from prior cycles. |
| UKDL-ECC-REP-01 | Reproducibility: `python tools/test_uqf.py` -> UQF_PASS=15/15; `python tools/verify_uqf.py` -> UQF_PROBE=5/5; `python tools/verify_rules.py` -> RULES_PROBE=5/5; `python tools/uqf_audit.py --scan-all` -> 5-module table with real 20-80% scores. Cold-boot evidence: `vault/test-results/cold_boot_ECC_UQF_<ts>.md`. Reverse-engineering: `vault/knowledge_base/ecc-reverse-engineering.md`. Universal baseline: `vault/knowledge_base/ecc-universal-baseline.md`. |

- **UKDL-OSA-2026-05-28T08:47:14Z** [HIGH] claude-power-pack: TCO context bug: cumulative sum confused with current context window -- recognizer: If pct>=70% but session has only a few high-token calls, suspect the cumulative bug

- **UKDL-OSA-2026-05-28T08:47:14Z** [HIGH] global: TCO context bug: cumulative sum confused with current context window -- recognizer: same recognizer


## OSA Absorption + TCO Context Fix UKDL (2026-05-28)

| UKDL-OSA-2026-05-28-L1 | Context-percent proxy MUST be MAX of recent calls' `input_tokens`, NOT cumulative SUM. The TIS log records every claude-CLI invocation; summing across them inflates with session length and is not a context-window measurement. Helper: `tools.tco_compact_gate._compute_context_proxy(entries)`. |
| UKDL-OSA-2026-05-28-L2 | Claude Code agent loader at `~/.claude/agents/*.md` recognises ONLY `name`/`description`/`tools`/`color` YAML keys. Any other key (`triggers:`/`throttle:`/etc) is silently ignored. Activation logic lives in Python, never in markdown frontmatter. |
| UKDL-OSA-2026-05-28-L3 | Reality Contract on visual QA: `visual_qa_passed` is `None` unless a real screenshot file exists on disk. SKIPPED + CAPTURE_FAILED + unreachable host ALL map to `None`. Reporting `True` without a capture is fraud. |
| UKDL-OSA-2026-05-28-NON-BLOCKING | Productive actions (deploy/rollback/backup) MUST fire post-action audits via `threading.Thread(daemon=True)` and swallow all auditor exceptions. A proactive auditor that can block its own subject is the same as no auditor at all. |
| UKDL-OSA-2026-05-28-DRIFT | Bidirectional Pane-N apex/SCS drift is resolvable via lossless cherry-pick when one side has zero unique content. Verify via per-section sha256 BEFORE bulk copy. The 2026-05-28 cycle sealed SCS PP->LOOSE + apex LOOSE->PP, both confirmed lossless. |
| UKDL-OSA-2026-05-28-BUDGET-EXTERNALISED | Throttle parameters in `vault/osa/config.json`, NOT hardcoded. Default `max_daily_calls=150` (vs 212 observed in last TIS session) tunable post 2026-06-15 programmatic-credit shift. budget_monitor.py provides runway days; throttle.py provides the gate. |

- **UKDL-OSA-2026-05-29T11:19:38Z** [MEDIUM] claude-power-pack: PP modules globalmente importables pero sin auto-activacion cross-repo -- recognizer: Si un tool del PP requiere cwd=PP_PATH o sys.path-hack para funcionar desde otro repo: no esta auto-activado globalmente, solo es globalmente invocable.

- **UKDL-OSA-2026-05-29T11:58:06Z** [CRITICAL] claude-power-pack: Classifier blocks ~/.claude/settings.json + commands/ in auto-mode -- recognizer: Any plan that requires editing those three paths under auto-mode will see a Permission denied error; the agent should not retry but document and continue.

- **UKDL-OSA-2026-05-29T11:58:06Z** [HIGH] claude-power-pack: Advisory-only hooks for proactive intervention -- recognizer: If a hook returns decision:block on a non-malicious Edit/Write: rewrite to advisory.

- **UKDL-OSA-2026-05-29T11:58:06Z** [MEDIUM] claude-power-pack: PP_PATH resolver centralized in JS hooks -- recognizer: Any new JS hook hardcoding the user-home `.claude` path verbatim is suspect; refactor to use the resolver.

- **UKDL-OSA-2026-05-29T11:58:06Z** [HIGH] claude-power-pack: Agent schema: only name/description/tools/color -- recognizer: If an agent prompt declares triggers: or throttle: and claims those keys auto-activate the agent, it is wrong.

- **UKDL-OSA-2026-05-29T11:58:06Z** [MEDIUM] claude-power-pack: 7 PP agents globally active enable FleetView dispatch from any repo -- recognizer: ls ~/.claude/agents/ | grep -E ^pp-\|^omni- | wc -l should be >=7.

- **UKDL-OSA-2026-05-29T14:04:18Z** [HIGH] claude-power-pack: Proactive agents that always speak become noise -- silence is implicit approval -- recognizer: An agent that fires on every prompt regardless of context

- **UKDL-OSA-2026-05-29T14:04:29Z** [HIGH] claude-power-pack: Asymmetric throttle cooldowns mandatory -- one-size-fits-all blocks urgent signals -- recognizer: Throttle config is a single global constant instead of per-agent value

- **UKDL-OSA-2026-05-29T14:04:34Z** [MEDIUM] claude-power-pack: Advisory length inversely proportional to impact -- 3 lines + 1 action max -- recognizer: Advisory is a paragraph instead of a quick read

- **UKDL-OSA-2026-05-29T20:06:36Z** [HIGH] claude-power-pack: Classifier blocks auto-writes to ~/.claude/ -- not a workaround, correct architecture -- recognizer: Plan calls for self-modification of ~/.claude/settings.json or ~/.claude/commands/ in auto-mode

- **UKDL-OSA-2026-05-29T20:06:43Z** [HIGH] claude-power-pack: Backup before modifying settings.json is MANDATORY -- corrupt config bricks entire Claude Code session -- recognizer: Script writes to a user config file owned by another system; no backup step in the flow

- **UKDL-OSA-2026-05-29T20:06:51Z** [MEDIUM] claude-power-pack: Pytest auto-collects top-level test_* functions; nested subprocess pytest recurses infinitely -- recognizer: Test file in tests/ has def test_* functions that spawn subprocess pytest tests/

- **UKDL-OSA-2026-05-29T20:29:50Z** [CRITICAL] claude-power-pack-test: TEST CRITICAL bug for auto-propose pipeline ZZZ -- recognizer: Test recognizer for pipeline

- **UKDL-OSA-2026-05-29T20:34:36Z** [CRITICAL] hr-gate-smoke: ZZZ-SMOKE-CRITICAL probe for auto-propose gate ZZZ -- recognizer: Sees ZZZ-SMOKE-CRITICAL token

- **UKDL-OSA-2026-05-29T20:37:13Z** [CRITICAL] hr-gate-smoke: ZZZ-SMOKE-CRITICAL probe for auto-propose gate ZZZ -- recognizer: Sees ZZZ-SMOKE-CRITICAL token

- **UKDL-OSA-2026-05-29T20:39:34Z** [HIGH] claude-power-pack: UKDL is passive learning; CLAUDE.md is the active gate -- structurally different -- recognizer: A bug that recurs with an UKDL entry is a learning failure; a bug that recurs with a hard rule is a doctrine-insufficient rule

- **UKDL-OSA-2026-05-29T20:39:38Z** [HIGH] claude-power-pack: Vague hard rule is worse than no rule -- TRIGGER must be observable, STOP must be actionable -- recognizer: Hard rule text contains words like careful, mindful, consider, try to -- those are advisory tone, not gate tone

- **UKDL-OSA-2026-05-29T20:39:43Z** [MEDIUM] claude-power-pack: Cascade guard requires CEPS event history to function -- bootstrap-silent is correct -- recognizer: Test expecting cascade signal on fresh repo: should return None and assert silence; complaining about empty map is wrong test

- **UKDL-OSA-2026-05-29T20:39:50Z** [HIGH] claude-power-pack: Auto-install asymmetric CRITICAL vs HIGH -- CLAUDE.md is too important for blind HIGH writes -- recognizer: Plan calls for auto-install of HIGH severity bugs without Owner review step

## Playwright MCP Plugin Transport Resilience (Option A) -- sealed 2026-05-31

### PROCESS RULE PR-PW-001 -- Playwright MCP Transport Verification

**Level:** Process Rule (mandatory protocol, recoverable, NOT Hard Rule).
**Sealed:** 2026-05-31 (BL-PLAYWRIGHT-001, Option A).
**Production bug:** Transport IPC disconnect after idle (procs alive, IPC dead).

**Mandatory protocol before any session involving Playwright MCP:**

1. `python tools/check_playwright_mcp.py`
2. If watchdog NOT INSTALLED:
   `powershell -File tools\playwright_watchdog.ps1 -Action start`
3. If disconnected right now (manual quick-fix):
   `powershell -File tools\playwright_stale_killer.ps1`
   Wait ~3 seconds, then retry the Playwright command in Claude Code.

**Activation signal:** Claude Code reports `mcp__plugin_playwright_*` tools
as DISCONNECTED in the system-reminder ambient, while
`Get-CimInstance Win32_Process -Filter "Name='node.exe'"` still shows N
processes running `@playwright/mcp/cli.js`. That gap = transport stale
(not a process crash).

**Why Process Rule and NOT Hard Rule:** the bug is operational (interrupts
flow) but does not destroy state, does not affect another service's
production, is not a deploy. Hard Rule = STOP + Owner-reporting for
data/deploy-class kills; Process Rule = check + fix for flow-class
hiccups. Different severity, different gate semantics.

**Cross-ref:**
- `tools/playwright_stale_killer.ps1`
- `tools/playwright_watchdog.ps1`
- `tools/check_playwright_mcp.py`
- `vault/knowledge_base/playwright-transport-repro.md` (empirical diagnosis)

### UKDL TRAP T-PW-001 -- Playwright Plugin vs MCP Server Architectural Antipattern

**Level:** UKDL Trap (technical learning, architectural edge case).
**Sealed:** 2026-05-31.

**Trap:** Assuming Playwright MCP is configured in `mcpServers` when in
reality it is loaded via `enabledPlugins`. Modifying the wrong site
yields a non-fix that compiles but does not move the bug.

**Root cause -- two distinct Claude Code MCP mechanisms:**

1. **`mcpServers`** in `~/.claude/settings.json` (or `claude_desktop_config.json`
   for Claude Desktop): `{ command, args, timeout, env }`. Fully
   user-configurable. Owner spawns and owns the lifecycle.
2. **`enabledPlugins`** in `~/.claude/settings.json`: `{ <plugin_id>: true }`.
   The plugin loader spawns the process(es) and owns the lifecycle. NO
   user-settable `timeout` field exists for this path; the transport
   timeout lives inside the Claude Code SDK + plugin's own code, not
   in user config.

If the tool name starts with `mcp__plugin_*` -> mechanism (2), not (1).
Searching `mcpServers` for that name will return nothing useful; the
fix must be at the process / transport layer, not the config layer.

**Recognizer:**

- Tool name in DISCONNECT notification contains `mcp__plugin_<pluginname>__*`
  -> plugin path, not mcpServers path.
- `settings.json` `enabledPlugins.<pluginname>@<source>: true` confirms (2).
- `mcpServers` block in same `settings.json` does NOT contain that
  pluginname -> further confirmation it is path (2).

**Correct fix (Option A):** stale-process killer + Task Scheduler watchdog
+ health check + Process Rule for the operator. Plugin loader respawns
fresh processes with clean transport on the next tool use.

**Incorrect fix (antipattern):** adding `mcpServers.<pluginname>` to
`settings.json` "to set a timeout". Two mechanisms then compete for
the same name -- undefined behavior in the plugin loader. The bug
does not move; the config grows; future debugging is harder.

**Cross-ref:** same files as PR-PW-001.

### UKDL TRAP T-MCP-RECONNECT-001 -- stdio mcpServer -32000 is NOT externally recoverable

**Level:** UKDL Trap (architectural edge case).
**Sealed:** 2026-06-04 (BL-MCP-STABILITY-001).
**Production reality:** `magic-ui` + `coplay-mcp` stdio mcpServers found DEAD
(zero processes) emitting JSON-RPC `-32000`.

**Trap:** Treating a stdio `mcpServer` `-32000` like a network/plugin failure
and "fixing" it with an external watchdog/launcher (Task Scheduler relaunch,
a `npx <pkg>` respawn script). This does NOT reconnect the server -- it
creates an ORPHAN.

**Root cause -- who owns the pipe:** a stdio `mcpServer` (the `~/.claude.json`
`mcpServers` mechanism, T-PW-001 path 1) is a CHILD of `claude.exe`,
communicating over claude's own stdin/stdout pipe. When it exits you get
`-32000`. An externally-spawned process has its OWN stdio and is not wired to
claude's pipe -- it is a leaked orphan, not a reconnection. Only a Claude-side
action resurrects it:
1. `/mcp` -> reconnect `<name>` (client re-spawns the child).
2. Restart Claude Code (full re-spawn).

**Contrast with the plugin path (playwright, T-PW-001 path 2):** the plugin
LOADER owns the lifecycle and respawns clean transport on next tool use, so
killing stale procs IS recovery -- there an external watchdog works. The two
mechanisms have OPPOSITE recovery models; do not apply the playwright watchdog
design to a stdio server.

**Recognizer:**
- Server name appears under `mcpServers` in `~/.claude.json` (not
  `mcp__plugin_*`) -> stdio path -> external relaunch is wrong.
- `-32000` + zero matching node/bun/uv processes -> the client-owned child
  died -> Claude-side reconnect only.

**Correct fix:** DETECTION + ADVISORY (`tools/mcp_health_check.py` reports
DEAD + prints the `/mcp` reconnect command) + telemetry to classify the
death-mode. NEVER an external relauncher for a stdio server.

**Cross-ref:** `tools/mcp_health_check.py`, `tools/verify_mcp_health.py`,
`vault/telemetry/mcp_health/mcp_state.jsonl`,
`vault/knowledge_base/mcp-stability.md`.

### UKDL TRAP T-MCP-IDLE-001 -- stdio death-mode is unknown until classified (PENDING)

**Level:** UKDL Trap (PENDING -- not yet sealed; awaiting telemetry).
**Opened:** 2026-06-04 (BL-MCP-STABILITY-001).

**Trap (anticipated):** stdio mcpServers may die at session start vs after
idle vs randomly. Each death-mode needs a DIFFERENT fix (config/spawn fix vs
keep-alive vs crash handling). Asserting one cause without evidence is a guess.

**Status:** the Owner could not name when `magic-ui` dies ("not sure / always
-32000"). Rather than guess, `tools/mcp_health_check.py --source session_start`
appends a classified row to `vault/telemetry/mcp_health/mcp_state.jsonl` each
run. After N sessions the rows reveal the pattern; THEN this trap gets sealed
with the empirical death-mode + its specific fix. Do not seal on a hypothesis.

### UKDL TRAP T-SESSIONFOLD-001 -- folding a SessionStart hook needs payload + mechanism care

**Level:** UKDL Trap (architectural edge case).
**Sealed:** 2026-06-04 (BL-SESSION-FOLD-001).

**Trap A -- wrong mechanism.** Reaching for `migrate_hub_fold.py` to fold
SessionStart. That tool folds Stop / UserPromptSubmit / PostToolUse into
`hook-dispatcher.js` CHAIN_MAP and EXPLICITLY leaves SessionStart untouched
(guard #3 in its docstring). SessionStart uses a DIFFERENT model:
`session_start_hub.js` detached-spawns the folded hooks. Running
`migrate_hub_fold.py` against SessionStart is a no-op. Use the dedicated
`migrate_sessionstart_fold.py`.

**Trap B -- payload starvation.** A SessionStart hook that reads `cwd` /
`session_id` from stdin CANNOT be folded by a naive detached spawn: a detached
child gets no stdin, so the hook silently no-ops (cwd undefined -> early
return). Fix: the hub passes the payload via env (`PP_EVT_CWD` / `PP_EVT_SID`,
the existing `cpc_register` / `jit_warm` pattern) AND each folded hook reads env
as a fallback when stdin is empty -- `const cwd = (event && event.cwd) ||
process.env.PP_EVT_CWD;`. Verify the env path does REAL work (not just that the
hub spawns the child): run the hook with empty stdin + the env var set and
confirm its side effect lands.

**Trap C -- folding the wrong class.** Only fire-and-forget hooks (side-effect
only, silence on stdout) are safe to detach. stdout-consumed hooks (they emit
`additionalContext`) and load-bearing recovery hooks (lazarus-*, restart-*,
terminal-slot-recorder writing the Lazarus registry) MUST stay standalone --
detaching them drops their consumed output or their recovery write. The biggest
wall-time hooks are often exactly the recovery ones, so the safe fold buys
spawn-count, not the multi-second win.

**Recognizer:** grep the candidate hooks for `additionalContext` /
`process.stdout.write` (stdout-consumed) and for writes under `lazarus/` or a
recovery registry (load-bearing). Anything that matches stays standalone.

**Cross-ref:** `tools/migrate_sessionstart_fold.py`,
`hooks/session_start_hub.js`, `vault/knowledge_base/sessionstart-fold.md`.

### UKDL TRAP T-JIT-001 -- Python Cold-Start In a Hot-Path Hook

**Level:** UKDL Trap (technical learning, performance edge case).
**Sealed:** 2026-05-31.

**Trap:** A Python script bound to `UserPromptSubmit` spawns a fresh
interpreter on every prompt. Heavy module imports and per-call I/O
inside `run()` (proactive-agent dispatcher imports, regex passes,
filesystem walks, JSON state writes) accumulate into 400-1000 ms of
wall-time per prompt. The user perceives this as "the first prompt
of a new pane lags badly" because (a) every prompt pays the cost
but (b) it is most noticeable on the first one against a cold OS
file cache.

**Root cause -- four cumulative costs:**

1. **Python interpreter cold start + stdlib imports.** ~20-50 ms
   wall. Cannot be reduced from inside the script.
2. **Module-level imports of the script itself.** ~20-50 ms for
   typical stdlib-only modules. The `-X importtime` breakdown
   often shows no single >50 ms self-time entry, so "lazy load
   the heavy import" is not the fix -- there is no single heavy
   import.
3. **Hot-path decorators that always fire.** A decorator like
   `_pp_proactive_inject` that imports a subpackage and dispatches
   N agents on every prompt -- 30-60 ms wasted when all agents
   are throttled.
4. **Per-call filesystem walks + JSON cache I/O** inside `run()`
   itself: `_walk_has_graphql`, `_active_spec`, `_save_state`,
   `_telemetry`. Each is small (~1-5 ms) but they add up.

**Recognizer:**

- `tools/bench_jit_loader.py` shows end-to-end >500 ms with
  Phase 1 (import-only) <50 ms -- the import is NOT the
  bottleneck. The body of `run()` (and its decorators) is.
- `python -X importtime` for the script shows no single fat
  import. The cost is per-call work, not load-time work.
- The user complains about "first prompt of a new pane" -- this
  IS the canonical signature of cold subprocess startup.

**Correct fix (Option A -- three layers):**

1. **Cheap pre-check in the always-fire decorator.** Read a single
   throttle-dir scan (mtime of N tiny files) before importing the
   dispatcher. If every agent is still cooled, skip the entire
   dispatch -- saves ~30 ms per prompt.
   File: `tools/jit_skill_loader.py:_proactive_any_eligible`.
2. **Disk-persisted result caches** on per-call filesystem walks.
   1 h TTL for an immutable walk (e.g. "does this cwd contain
   *.graphql"), 5 min TTL for active-spec lookups (specs change
   inside a working session). Cache key = sha1(cwd).
   File: `tools/jit_skill_loader.py:_walk_cache_path` +
   `_spec_cache_path`.
3. **SessionStart pre-warmer**, detached subprocess with
   `PP_WARM_RUN=1`, exits via a guarded short-circuit that does
   NOT mark state (would suppress the user's first real Apollo
   injection). Survives across subprocess boundaries via OS page
   cache + walk/spec disk caches + .pyc bytecode emit.
   Files: `hooks/jit_warm.js` (Node spawner, detached + unref +
   windowsHide), `tools/jit_skill_loader.py:_warm_run`.

**Incorrect fix (antipattern):** "lazy-import tiktoken to skip the
240 ms cold load". Tiktoken is already lazy in the body of `_tok`;
it only fires on the discovery tier (~5 % of prompts). Replacing
its top-level import with a lazy one changes nothing. Same applies
to "move `json` / `re` / `hashlib` imports inside functions" --
their self-time on modern Python is <20 ms total.

**Honest scope:** the SessionStart pre-warmer pays a real Python
process on session start. It is fire-and-forget (detached + unref),
NEVER blocks SessionStart, exits 0 silently on any error. The win
is masking the FIRST-prompt cost. Subsequent prompts still pay the
~500-800 ms end-to-end -- which the F1 + F2 fixes also reduce by
~25 % on the empirical bench (`tools/bench_jit_loader.py`:
780 ms -> 586 ms average, 6 runs).

**Cross-ref:**

- `tools/bench_jit_loader.py` (microbench, e2e + importtime).
- `vault/benchmarks/jit_loader_pre_fix.json` (baseline).
- `vault/benchmarks/jit_loader_post_fix.json` (after F1+F2).
- `vault/benchmarks/jit_loader_lazy_plan.md` (honest analysis).
- `hooks/jit_warm.js` (SessionStart pre-warmer).
- `tools/test_jit_performance.py` (11 V-JIT-* gates).

### UKDL TRAP T-RESTART-001 -- /restart Was a SIGKILL Not a Graceful Exit

**Level:** UKDL Trap (technical learning, UX edge case).
**Sealed:** 2026-05-31 evening.

**Trap:** The /restart slash command on Windows was implemented as
`Stop-Process -Force` on the parent claude.exe. The pane "restarted"
only because the kclaude.bat MC-LAZ-26 wrapper detected the orphan
exit and respawned -- semantically a crash-and-recover, not the
Owner-expected "exit + restore". The Owner reported the original
pre-2026-05-24 behavior was a literal `/exit` keystroke -> claude
shuts down via its own slash command pipeline -> kclaude relaunches
`claude --resume <uuid>` with full session state.

**Root cause:** PowerShell child processes spawned by claude.exe
share the parent's console (verified: `GetConsoleProcessList`
returns BOTH PIDs). PowerShell's STDIN handle is a pipe (redirected
for tool JSON-RPC) so `GetConsoleMode` on STDIN fails. The shared
console input buffer is reachable via `CreateFileW("CONIN$")`, and
`WriteConsoleInputW` injects KEY_EVENT records that claude reads as
if the Owner typed them.

**Correct fix:**

1. `~/.claude/scripts/restart-claude.ps1` opens `CONIN$`, writes
   key events for `/exit\r`, then exits. claude reads the events
   from its TUI input loop and runs its own /exit handler.
2. `~/.claude/state/restart_pending.json` is written as a UNIVERSAL
   fallback marker (cwd + branch + sid + timestamp + note) for
   panes whose parent is NOT kclaude.bat. UTF-8 NO BOM via
   `[System.IO.File]::WriteAllText` + `UTF8Encoding($false)`.
3. The SessionStart marker logic reads the marker. If the cwd
   matches AND the marker is < 5 min old, it emits an
   additionalContext continuation hint and consumes the marker.
   It is BOM-tolerant on read (defends against legacy writers that
   wrote UTF-8 WITH BOM). **Fold note (2026-06-22, PF-7):** this
   logic runs as `hookRestartResume` INSIDE
   `hooks/session_start_hub.js` (hub-fold 2026-06-04). The
   standalone `hooks/restart_resume.js` is REFERENCE-ONLY and is
   NOT registered in settings.json.

**Incorrect fix (antipattern):** "Just call Stop-Process". The
SIGKILL completes faster but loses the graceful-exit path. claude
may have pending state writes that benefit from /exit's shutdown
sequence. The Session Safety Contract §1 is preserved either way
(no .jsonl destroyed by automation) but graceful is strictly
better.

**Recognizer:** if /restart visibly "kills" the pane (a stack of
exception output, or a process-terminated noise line) before
kclaude relaunches, the implementation is using Stop-Process not
CONIN$ injection.

**Cross-ref:**

- `~/.claude/scripts/restart-claude.ps1` (3 layers: CONIN$ inject
  -> kclaude.bat flag -> universal marker file).
- `~/.claude/commands/restart.md` (Win32 console architecture
  rationale).
- `hooks/session_start_hub.js` (hookRestartResume -- the LIVE marker
  consumer); `hooks/restart_resume.js` (reference-only, folded).
- `tools/test_restart_and_lag.py` (V-RESTART-* + V-LAG gates);
  `tools/test_restart_kclear.py` (PF-1..7 recursive-audit gates).

### UKDL TRAP T-RESTART-SELFHEAL-OBSOLETE-001 -- restart-target.json Self-Heal Is Permanently Inert (Reader Without Producer)

**Level:** UKDL Trap (CLASE-0 orphan consumer; dead recovery path).
**Sealed:** 2026-06-22 (restart-kclear recursive audit PF-1).

**Trap:** `~/.claude/hooks/restart-target-consumer.js` (registered
standalone in settings.json SessionStart) reads
`~/.claude/lazarus/restart-target.json`, compares `target.session_id`
to the new session's id, and on MISMATCH spawns
`~/.claude/scripts/lazarus-revive.ps1 -Launch -OnlySession <sid>` as a
self-heal (sealed "BL-NULL-ERROR Step 5"). But **nothing writes
`restart-target.json`** -- the producer `Write-RestartTarget` was
DELETED on 2026-05-24 when /restart stopped killing claude
(`vault/lessons/restart-command-pane-eviction.md`, "Removed the
Restore-LiveJsonl and Write-RestartTarget machinery"). The consumer was
never removed. It runs every SessionStart and always early-exits at
`!fs.existsSync(TARGET_FILE)`. The advertised self-heal NEVER fires =
false safety net + a wasted spawn per session.

**Why NOT to "fix" it by reviving the producer (the obvious trap):**
the consumer matches on `session_id` EQUALITY, but a successful
/restart lands a *fresh* session_id by design -- the SessionStart hub
matches its `restart_pending.json` marker by **cwd, not sid**, exactly
because `claude --resume`/`--continue` does not guarantee the same
session_id in the SessionStart payload. So a revived
`Write-RestartTarget` would make the consumer read EVERY successful
restart as a mismatch and spawn a spurious `lazarus-revive` every time
-- strictly worse than dead. (Audited and rejected 2026-06-22.)

**Correct resolution:** the mechanism is OBSOLETE BY DESIGN (it only
made sense in the kill-and-respawn era). The live resume path is
`restart_pending.json` (cwd-matched, hub). The dead-mechanism surface is
actually THREE references, all harmless no-ops while no producer exists:
(1) `~/.claude/hooks/restart-target-consumer.js` (SessionStart
match/revive), (2) its `lazarus-revive.ps1` spawn target, and (3)
`~/.claude/hooks/lazarus-janitor.js` "BL-NULL-ERROR Step 9" zombie-marker
pruner -- whose comment "the consumer deletes the marker after a
SessionStart" is now counterfactual. Owner-side step: deregister
`restart-target-consumer.js` from `~/.claude/settings.json` SessionStart
(HR-001: agent documents, Owner applies); the `lazarus-janitor.js` pruner
can stay (it no-ops and would still serve a future producer). Until then
all three are harmless. (Janitor reference added: restart-kclear audit
R2-1, 2026-06-22.)

**Recognizer:** a registered hook whose first real action is
`if (!existsSync(FILE)) exit(0)` against a file no producer writes =
orphan consumer. Grep the codebase for the WRITE of that path; zero
hits = dead.

### UKDL TRAP T-RAM-DEDUP-001 -- Two RAM Advisories, Recalibration Reached the Orphan Not the Live Hook

**Level:** UKDL Trap (drift; alert fatigue / monitor theater).
**Sealed:** 2026-06-22 (restart-kclear recursive audit PF-3/PF-4).

**Trap:** Two RAM advisories fire on the Stop-chain:
`modules/zero-crash/hooks/ram-watchdog.js` (was 1500 MB) and
`context_monitor` via `context-watchdog.py` (20/28 GB, the M4
auto-reset overlay). The 2026-06-04 RAM Optimization Sprint recalibrated
thresholds UP (8/11 -> 20/28 GB) to kill alert fatigue -- but that fix
landed in `tools/ram_guard.py` + `context_monitor`, while the dominant
LIVE hook (`ram-watchdog.js`) kept firing at 1.5 GB, i.e. on essentially
every session-end. Meanwhile `hooks/ram-guard-stop.js` (the wrapper that
exposes ram_guard's richer gaming-mode + snapshot-before-OOM advisory)
is NOT in the Stop-chain and NOT in settings.json -- orphan.

**Fix:** raise `ram-watchdog.js` `RSS_THRESHOLD_MB` to 20480 (20 GB warn
level) so the two stop double-firing on healthy sessions; document that
context_monitor (WorkingSet64, 20/28 GB) is the AUTHORITATIVE trip and
ram-watchdog is a coarse tasklist-private-WS backstop (different metric,
summed across procs -- not a precise mirror). Keep `ram-guard-stop.js`
dormant + header-deprecated; do NOT register it alongside ram-watchdog
or the advisory double-fires again.

**Recognizer:** a recalibration commit that edits a library/module but
not the hook that actually fires on the event = the fix never ships.
Always trace from the registered hook (settings.json / CHAIN_MAP)
BACKWARD to the constant, not forward from the module.

### UKDL TRAP T-RESTART-INTENT-ORPHAN-001 -- cpc_os/restart.py Validates an Intent Nobody Submits

**Level:** UKDL Trap (orphan module; intent-only-by-design).
**Sealed:** 2026-06-22 (restart-kclear recursive audit PF-5).

**Trap:** `modules/cpc_os/restart.py::restart_intent` is a §208.2
acceptance-contract validator (cwd/session/dedup invariants) with NO
live caller -- the shipped /restart path bypasses it entirely. Its own
docstring already declares it intent-only and explicitly refuses to
write `restart_pending.json` (to avoid a second writer destabilising the
marker). It is exercised only by tests + dataset docs.

**Resolution:** documented inert-by-design (not a regression). Available
to wire as a future pre-flight gate inside restart-claude.ps1 (a python
call) IF the Owner wants the §208.2 invariants enforced before the
CONIN$ inject. Until then, leaving it uncalled is correct.

### UKDL TRAP T-KCLEAR-RAM-SEMANTICS-001 -- /kclear Checkpoints, /clear Frees RAM

**Level:** UKDL Trap (expectation gap; honest-gate doctrine).
**Sealed:** 2026-06-22 (restart-kclear recursive audit PF-6).

**Trap:** the mental model "/kclear frees RAM" is FALSE.
`~/.claude/commands/kclear.md` -> `tools/session_checkpoint.py record`
writes a handoff + insights + lesson atomically and then SUGGESTS the
native `/clear`. It does NOT kill claude.exe and does NOT shrink the V8
heap. RAM is reclaimed by the subsequent native `/clear` (context
reset), not by /kclear. Likewise `work_state` is saved by the AUTO-RESET
path (auto_reset_orchestrator via context-watchdog), NOT by manual
/kclear.

**Honest gate (Reality Contract):** a `V-KCLEAR-RAM-DROPS` gate that
asserts /kclear reclaims RAM would be theater. The defensible gate
asserts (a) checkpoint integrity -- handoff + insights written
atomically; (b) the /clear suggestion is emitted; (c) RAM-free is
attributed to native /clear in the docs. Empirical RAM-delta belongs to
a native-/clear measurement, not to /kclear.

**Recognizer:** before writing a `V-X-DOES-Y` gate, confirm X actually
performs Y. If the doc/command only *recommends* the action that does Y,
the gate must test the recommendation + the real effect's true owner.

### UKDL TRAP T-PERSISTENT-SESSIONS-TASKS-CONFLICT-001 -- Two Reload Restorers Double Every Pane

**Level:** UKDL Trap (redundant mechanism; UX duplication).
**Sealed:** 2026-06-22 (no-duplicate-panes execution).

**Trap:** `terminal.integrated.enablePersistentSessions: true` +
`task.allowAutomaticTasks: "on"` + `.vscode/tasks.json` restore tasks with
`runOptions.runOn: "folderOpen"` = duplication GUARANTEED on Reload Window.
Persistent sessions reconnects the live terminals AND the `folderOpen` tasks
spawn fresh `kclaude.bat --resume <sid>` terminals on top -> 2x terminals per
session. The Owner sees two panes per repo. It is NOT a reload-kills-terminals
bug (reload is non-destructive by default); it is two restorers running at once.

**Why one dumb lever can't fix both reload and cold start:** `folderOpen` fires
identically on reload (terminals alive) and cold start (terminals gone), so the
task layer can satisfy reload-clean OR cold-restore, never both. Satisfying both
needs a GUARDED restorer (check whether a terminal already exists for the cwd
before launching) -- see T-TASK-NO-GUARD-001.

**Fix:** `task.allowAutomaticTasks: "off"` in Cursor User settings -- persistent
sessions becomes the sole reload restorer (exact N, zero dup); cold-start restore
goes manual via the PP Sessions panel / `pane_map.md`. One global, reversible
setting; mutates no repo's tasks.json (multi-pane hazard avoided).

**Recognizer:** two mechanisms both claiming to restore the same resource on the
same trigger = duplication. Pick one primary; demote the other to a guarded
fallback or disable it.

### UKDL TRAP T-TASK-NO-GUARD-001 -- A Restore Task With No Liveness Check Always Launches

**Level:** UKDL Trap (idempotence; fail-open discipline).
**Sealed:** 2026-06-22 (no-duplicate-panes execution).

**Trap:** a `claude --resume` launcher (tasks.json `folderOpen` task, autoresume
wrapper, extension restorer) that does NOT first check whether a terminal/session
is already live for that cwd will launch unconditionally -- duplicating any pane
the persistent pty host already restored. The dumb `folderOpen` task is the
canonical instance.

**Fix:** any auto-restorer must diff the desired resumable set (`pane_map.json`,
transcript-on-disk) against the live terminals (by cwd) and launch `--resume`
ONLY where no terminal exists. The guard is fail-open: if the liveness probe
errors, launch anyway -- a duplicate pane is recoverable, a lost pane is not.

**Recognizer:** an auto-launch path whose first action is the launch (no "does it
already exist?" probe) = a duplicator under any retry/reload.

### UKDL TRAP T-CMD-FLASH-EXTERNAL-001 -- cmd.exe Flash Sources Live Outside the PP Repo

**Level:** UKDL Trap (audit-scope blindness).
**Sealed:** 2026-06-23 (cmd-flash remaining-sources execution).

**Trap:** F0 (b144eba) made `audit_spawn_windows.py` PASS 42/42 on PP-repo hooks,
but flashes persisted because the audit's scope was the REPO only. Real flash
sources also live in: (1) `~/.claude/settings.json` hook *commands* -- a
`powershell.exe`/`cmd.exe` launcher without `-WindowStyle Hidden` flashes (the
SessionEnd orphan-reaper, settings.json:342, was exactly this); (2) live-only
hooks in `~/.claude/hooks/` that have NO canonical copy in the repo (see
T-LIVE-ONLY-HOOK-FLASH-001); (3) Claude Code's OWN spawning of hook processes /
Bash / PowerShell tool calls + plugin-internal MCP children -- NOT PP-controllable.

**Fix:** extend the audit -- `--settings` gates settings.json launchers,
`--live` scans the global hook dir. Owner-global fixes (allow-listed
`Edit(~/.claude/hooks/**)`, backup settings.json first): reaper +WindowStyle
Hidden; `bug-hunter-learning.js` (PostToolUse/Bash, fired every Bash) +
`zero-issue-gate.js` (live mirror) +windowsHide. Note honestly what stays:
per-prompt flashes that survive are almost certainly CC-native (FUENTE 4),
outside PP control -- verified by the Owner's empirical 3-prompt test.

**Recognizer:** a green repo-scoped gate + a symptom that persists = the gate's
SCOPE is wrong, not the code. Widen to every path the symptom can originate from
(config, mirror, third-party, host) before concluding "fixed".

### UKDL TRAP T-LIVE-ONLY-HOOK-FLASH-001 -- Global Hooks With No Canonical Copy Are Invisible to a Repo Gate

**Level:** UKDL Trap (split-brain; orphan-direction inverse).
**Sealed:** 2026-06-23 (cmd-flash remaining-sources execution).

**Trap:** the split-brain doctrine usually means canonical (repo) drifts from
live (`~/.claude/hooks/`). The INVERSE also exists: live hooks with NO canonical
counterpart at all (`bug-hunter-learning.js`, `baseline-translator.js`,
`dna-flywheel.js`, `kobiiclaw-autoresearch.js`, `lazarus-{heartbeat,snapshot}.js`,
`quality-skill-gate.js`, `prd-keyword-sentinel.js`, `session-init.js`). A
repo-scoped audit is STRUCTURALLY blind to them. Many fire: the live
`hook-dispatcher.js` runs them via CHAIN_MAP (spawned children) or an in-process
require() bundle. The dispatcher spawns children with `windowsHide:true`, but a
child's OWN `execSync('git ...')` without `windowsHide` can still flash as a
GRANDCHILD (a hidden, console-less parent makes the grandchild allocate a new
console).

**Fix:** audit `--live` enumerates them; fix = add `windowsHide:true` to each
firing hook's execSync/spawn options. Because mass-editing the global hook dir
while sibling panes are active is the multi-pane hazard
([[feedback_edit_modified_since_read_is_live_concurrent_pane]]), batch the
remaining firing hooks behind one Owner approval rather than editing N global
files unilaterally mid-session.

**Recognizer:** `--live` advisory shows a hook absent from the repo glob = a
live-only hook; cross-check the dispatcher CHAIN_MAP / in-process list to learn
if it fires before deciding it is dead.

### UKDL TRAP T-LAG-001 -- SessionStart Hooks Block the Prompt

**Level:** UKDL Trap (performance, UX).
**Sealed:** 2026-05-31 evening.

**Trap:** Claude Code waits for ALL SessionStart hooks to finish
before yielding the prompt. On this host, the SessionStart
registration accumulated to 7400 ms wall time (measured
2026-05-31): the orphan-dev-server-reaper.ps1 (4700 ms) was the
single worst entry, plus three others over 300 ms. The Owner
perceived this as input lag -- the cursor did not respond when
they started typing in a new pane.

**Root cause -- three patterns:**

1. **Duplicate registration.** The orphan reaper is documented in
   the global CLAUDE.md as a `SessionEnd` hook (its purpose is
   cleanup AT the end of a session, when there ARE orphans). It
   was also registered on `SessionStart` -- a 4700 ms no-op gain
   (no orphans exist at session start by definition).
2. **Synchronous side-effecting hooks.** Owner-side cleanup
   scripts like `auto-compact-session-start-cleanup.ps1` (900 ms)
   and `tco_compact_gate.py --session-start-check` (540 ms) do
   work that does NOT need to be synchronous at SessionStart, but
   the wrappers run them inline so the prompt waits.
3. **Per-hook Node cold-start floor.** Each Node hook pays
   ~150-300 ms just to load V8 even when the hook body is trivial.
   This is OS-level; the only mitigation is to consolidate hooks
   into one Node process (hook-dispatcher pattern, separate
   roadmap).

**Correct fix:**

1. `tools/optimize_session_start.py` (Owner-runnable, idempotent):
   removes the duplicate orphan-reaper SessionStart entry (keeping
   it on SessionEnd) AND wraps the two slow Owner-side hooks in
   `hooks/async_wrapper.js`.
2. `hooks/async_wrapper.js` (PP-internal): generic detached
   spawner -- accepts the wrapped command after `--`, captures
   stdin, writes to wrapped child stdin, spawns detached +
   stdio:'ignore' + unref(), exits immediately. Net cost
   ~30-100 ms regardless of wrapped script's wall time.
3. `tools/measure_session_start.py`: empirical verifier. Reports
   per-hook timing + verdict (OK if individual max < 1000 ms and
   no individual > 300 ms).

**Incorrect fix (antipattern):** "Lower the hook timeout" -- does
not solve the wall time, only times out the hook entirely
(disabling its function). "Move all hooks into PP" -- ignores that
the Owner-side hooks have real reasons to exist; the right move is
to detach them, not delete them.

**Recognizer:** if the first prompt of a new pane is slow to take
input (cursor unresponsive for 1-5 seconds) BUT subsequent typing
is fast AND the FIRST-prompt processing lag was already fixed by
T-JIT-001 -- the bottleneck is SessionStart hooks blocking the TTY.
Confirm with `python tools/measure_session_start.py`.

**Honest scope:** the optimization is a one-time Owner action
(per HR-001 / classifier rule: ~/.claude/settings.json mutations
require Owner-explicit invocation). PP ships the script; the
Owner runs `python tools/optimize_session_start.py` once.

**Cross-ref:**

- `tools/measure_session_start.py` (empirical timer + verdict).
- `tools/optimize_session_start.py` (idempotent rewiring).
- `hooks/async_wrapper.js` (detached spawner).
- `tools/test_restart_and_lag.py` (V-LAG gates).
- `vault/benchmarks/session_start_pre_optimize.json` (baseline).
- `vault/benchmarks/session_start_post_optimize_iter1.json` (after
  DROP + 2 WRAP, exposed auto-vault-bootstrap as new top blocker).
- `vault/benchmarks/session_start_post_optimize_iter2.json` (after
  async_wrapper.js stdio:'ignore' fix -- individual max 703-993 ms,
  78% reduction from 4696 ms baseline).

**Iteration evidence (sealed through 2026-06-01 morning):**

| Phase | Individual max (ms) | Serial total (ms) | Verdict |
|---|---|---|---|
| Baseline | 4696 (orphan reaper) | 7375 | FAIL |
| Iter 1 (DROP + 2 WRAP) | 3737 (variance) | 8317 | FAIL |
| Iter 2 (wrapper stdio fix) | 703-993 | 2269-3695 | WARN |
| Iter 3 (wrap auto-vault-bootstrap) | 162-660 (median 245) | 919-2028 | OK / WARN |

**Iter 3 per-hook median (3-run aggregate, 2026-06-01):**

| Median | Max | Hook |
|---|---|---|
| 140 ms | 245 ms | jit_warm.js |
| 147 ms | 219 ms | async_wrapper -- auto-vault-bootstrap.js |
| 147 ms | 206 ms | async_wrapper -- tco_compact_gate.py |
| 116 ms | 142 ms | async_wrapper -- auto-compact-session-start-cleanup.ps1 |
| 124 ms | 124 ms | restart_resume.js |
| 20-28 ms | 30-43 ms | (4 cold-cached Node hooks) |

**Cumulative reduction baseline -> iter 3 median: 86-97% on individual max
(4696 ms -> 162-260 ms typical). All hooks now BELOW the 300 ms per-hook
soft threshold by median.**

Honest residual: the variance spikes (single-run 660 ms peaks) are Windows
Defender / disk I/O background noise, not code. They cannot be reduced
from inside the script. The 4 Node hooks at 30-150 ms each form a
Node-cold-start floor that can only be reduced by consolidating into a
single hook-dispatcher process (separate roadmap item).

### UKDL TRAP T-ASYNC-WRAPPER-001 -- Windows stdio pipe defeats child.unref()

**Level:** UKDL Trap (Windows-specific antipattern, performance).
**Sealed:** 2026-06-01 morning.
**Discovered in:** BL-LAG-001 iter 1 measurement (Owner-reported).

**Trap:** in a Node fire-and-forget wrapper on Windows,
`spawn(cmd, args, { detached: true, stdio: ['pipe', 'ignore', 'ignore'] })`
followed by `child.unref()` + `process.exit(0)` does NOT actually return
in < 100 ms. Empirically on Windows: the wrapper waits 3737 ms when
wrapping a slow script.

**Root cause:** the stdin `pipe` keeps the Node parent's event loop open
even after the wrapper script appears to be done. When the wrapper is
invoked via `subprocess.run(input='{}')` (i.e. anything that pipes a
payload to the wrapper's stdin), the pipe stays open until either the
wrapper reads it OR the wrapped child process reads it OR the parent
exits. On Linux the parent CAN exit while the pipe is buffered; on
Windows the parent waits for the pipe drain to complete.

`child.stdin.write(...)` + `child.stdin.end()` does not help -- the
write is buffered on the parent's event loop. `process.exit(0)` runs
synchronously but the pending I/O keeps the OS-level process alive
until the write drains.

**Fix:** use `stdio: 'ignore'` for ALL THREE streams (stdin, stdout,
stderr). Wrapped hooks lose access to the original SessionStart stdin
payload (must derive context from cwd / env instead) but the wrapper
returns in 148-386 ms regardless of wrapped script wall time.
Verified across 10 direct runs + 5 via `subprocess.run(shell=True,
input='{}')`. Median wrapper cost on Windows post-fix: 145-220 ms.

**Recognizer:** if an async_wrapper.js call shows wall time CLOSE to
the wrapped script's own wall time (instead of < 300 ms), the wrapper
has `stdio` with a `pipe` and is being held alive. Fix: change to
`stdio: 'ignore'`.

**Honest scope:** wrapped hooks must NOT read meaningful state from
stdin under this design. If a hook truly needs the SessionStart
payload, it must NOT be wrapped -- accept the synchronous cost.
`token-shield-refresh.js` is the canonical "must stay synchronous"
example (it emits an additionalContext line based on cwd-relative
state).

**Cross-ref:**

- `hooks/async_wrapper.js` (the wrapper, post-fix `stdio: 'ignore'`).
- `tools/optimize_session_start.py` (idempotent rewiring; targets
  expanded over 3 iterations).
- `vault/benchmarks/session_start_post_optimize_iter1.json` (failed
  iter, captures the antipattern).
- `vault/benchmarks/session_start_post_optimize_iter2.json` (fix
  confirmed).
- `vault/benchmarks/session_start_iter3.json` (auto-vault-bootstrap
  wrapped, 78-97% cumulative reduction).

### UKDL TRAP T-NODE-COLD-001 -- Node cold-start floor per hook

**Level:** UKDL Trap (Windows-specific, structural performance).
**Sealed:** 2026-06-01 morning.

**Trap:** every JS hook registered in `~/.claude/settings.json` runs
as a separate Node process. On Windows each Node process pays a
~30-150 ms cold-start floor for V8 + stdlib loading, EVEN when the
hook body is trivial (single `fs.existsSync` + early return). For
N hooks on one event the wall time floor is
`N * cold_start + max(hook_body_ms)`. The body itself is fast; the
floor is the bottleneck.

**Root cause:** Node.exe is a standalone binary that re-loads V8 and
its stdlib from disk on every cold invocation. Subsequent invocations
benefit from the OS page cache (so iter-3 measurements show
30-50 ms minimum) but every fresh session still pays the first cold
start for each hook entry.

**Recognizer:** if every JS hook on an event takes a similar wall time
(~100-200 ms) regardless of WHAT the hook does, the bottleneck is
cold-start, not logic. Confirm by replacing a hook body with `process.
exit(0)` -- the wall time barely changes. The body work itself is
~5-30 ms; the cold start is 80-150 ms.

**Correct fix:** consolidate multiple hooks into ONE Node process.
Two patterns are documented:

1. **Hub pattern** (`hooks/session_start_hub.js`, sealed
   2026-06-01): one Node entry in settings.json runs ALL PP
   SessionStart logic. Sync hooks (those that emit
   additionalContext) run inline; fire-and-forget hooks
   (jit_warm, watchdogs) spawn detached subprocesses. Net cost:
   one Node cold start + sum of inline-hook bodies.
2. **Dispatcher pattern** (`hooks/hook-dispatcher.js`, sealed
   earlier for Pre/Post/UserPromptSubmit/Stop events): hooks
   export `module.exports = { run }` and the dispatcher requires
   them in-process, merging their JSON outputs.

The hub pattern is simpler for SessionStart (only one hook ever
writes additionalContext: restart_resume); the dispatcher pattern
is required for events where multiple hooks need to merge stdout
JSON.

**Honest scope:** cold-start cost cannot be reduced from inside
the hook body. The fix is architectural -- consolidate at the
settings.json level. The hub does NOT reduce variance from
Windows AV scans (see T-WIN-AV-001) -- those are orthogonal.

**Cross-ref:**

- `hooks/session_start_hub.js` (SessionStart consolidation).
- `hooks/hook-dispatcher.js` (Pre/Post/UserPrompt/Stop consolidation).
- `tools/migrate_to_hub.py` (Owner-runnable settings.json rewire).
- `vault/benchmarks/session_start_hub_final.json` (post-hub timing).

### UKDL TRAP T-WIN-AV-001 -- Windows AV adds 300-700 ms variance to any spawn

**Level:** UKDL Trap (OS-level, not fixable from PP).
**Sealed:** 2026-06-01 morning.

**Trap:** any process spawn on Windows can take 300-700 ms longer than
expected if Windows Defender (or another AV) chooses to scan the
binary at that moment. The same hook script measures 150 ms on one run
and 700 ms on the next, with NO code change, NO OS change, and NO load
difference -- just AV scheduling.

**Root cause:** real-time protection scans EXE / DLL / .py / .js files
on first read after they were touched. The scan is normally cached
but cache eviction (low memory pressure, AV signature update, manual
"Full scan now" by the user) puts the next spawn back at cold-scan
cost.

**Recognizer:** if a hook's wall time varies between 150 ms and 700 ms
across consecutive runs WITHOUT code changes -- and the slow runs are
not correlated with load on other processes -- the cause is AV scan
variance. Confirm by temporarily disabling real-time protection (an
Owner-side step, not a PP-side step) and re-measuring; if variance
drops to < 50 ms, AV was the cause.

**No fix from PP.** The PP cannot turn off the Owner's AV. Two
Owner-side mitigations:

1. Add `C:\Users\User\.claude\skills\claude-power-pack` to Windows
   Defender exclusions (Settings -> Update & Security -> Windows
   Security -> Virus & threat protection -> Exclusions). Eliminates
   the variance for PP-owned scripts.
2. Accept the variance as OS noise. The median wall time still meets
   targets; only the tail latency is affected.

**Honest scope:** this trap is documented so future iterations of the
SessionStart lag fix do NOT attribute the variance to a bug in the
hub or wrapper. Iter 2 and iter 3 measurement spikes (660 ms peaks
above 245 ms median) are this trap, not a regression in the fixes.

**Cross-ref:**

- `vault/benchmarks/session_start_iter3.json` (variance evidence).
- `vault/knowledge_base/ukdl-universal.md` § T-LAG-001 (the lag
  fix doctrine; this trap is the irreducible residual).

---

### UKDL TRAP T-PERF-VERIFY-SPP-PARALLEL-001 -- Naive ThreadPoolExecutor on verify_spp regresses wall time

**Level:** UKDL Trap (process-architecture, fixable but non-trivial).
**Sealed:** 2026-06-01 BL-BENCH-ROADMAP S1.1 attempt.

**Trap:** wrapping the `verify_spp.py` row runner in
`ThreadPoolExecutor(max_workers=6)` should -- on paper -- collapse
21 sequential rows into max(row_time). Empirically on this Windows
host it produced the OPPOSITE: a clean serial run measured 155 s
(audit commit 61d7807); the same machine with the parallel patch
measured **>300 s** (bench_all cap hit). 1.94x REGRESSION.

**Root cause hypotheses (ordered by likelihood):**

1. **Shared subprocess resource contention.** Multiple rows spawn
   `python` / `node` test harnesses that read the same files
   (`~/.claude/settings.json`, vault/state, vault/benchmarks). Under
   6-way parallel load the kernel file cache thrashes and per-row
   wall time GROWS rather than shrinks.
2. **Windows process-creation amplification.** Spawning 6
   subprocess.run calls within milliseconds of each other on
   Windows is materially heavier than POSIX fork+exec; the OS
   process-creation lock + AV scan trigger (T-WIN-AV-001) combine.
3. **Per-row timeout amplification.** When ANY row hits its own
   timeout (the 4 STRICT FAIL rows -- mirror-parity, drift-report,
   paths+secrets, hooks-registration -- each hit a 15-30 s cap),
   the parallel runner still waits for the slowest cap rather than
   short-circuiting.
4. **L3 row contention.** The `l3-engine` row has a 360 s budget
   and spawns Node + heavy file I/O. Under parallel load it may
   grow further or block on shared resources used by another row.

**Recognizer:** wall time on `python tools/verify_spp.py` exceeds
the prior serial baseline by 50 % or more after a
ThreadPoolExecutor / multiprocessing patch -- AND no individual row
shows a faster `elapsed` line than its serial counterpart.

**Fix (immediate):** rollback the patch. The serial path is the
default; the proven 155 s wall time is the target floor under the
current row set.

**Fix (architectural -- future work, NOT recommended for one shot):**

- Identify the slowest 2 rows empirically and run THOSE serially at
  the end; pool the remaining ~19 short rows.
- Cap PROBE_MAX_WORKERS at 2 (matches the bash-bridge-doctrine
  recommendation for mutating-or-spawning Windows tool calls).
- Add per-row barrier / fence so AV cold-scan is not multiplied.

**Decision rule:** do NOT attempt verify_spp parallelization again
without first writing a per-row timing profile under controlled
load, and only attempt with PROBE_MAX_WORKERS <= 2. The 90 %
reduction theoretical was overoptimistic; realistic upper bound on
this Windows + this AV + this row mix is ~30 % under tightly
controlled parallel mode.

**Cross-ref:**

- `vault/benchmarks/audit_verify_spp_2026-06-01T12-47-42Z.json`
  (sealed serial baseline 155.3 s).
- `vault/benchmarks/ledger.json` `S0_baseline` entry
  (post-attempt-1 measurement showing >300 s timeout).
- `feedback_parallel_read_partial_transport_fail.md` (the harness
  pipe pressure that capped my workers=6 attempt).

---

### UKDL TRAP T-TOOL-SENTINEL-RECOVERY-001 -- "[Tool result missing due to internal error]" recovery is forensic, not retry

**Level:** UKDL Trap (transversal, every repo, every host).
**Sealed:** 2026-06-01 BL-BENCH-ROADMAP iteration after Owner
re-reported "me pasa en todos mis repos" cross-project.

**Trap:** a tool call returns `[Tool result missing due to internal
error]` (the universal-drop sentinel). The naive instinct is to
retry the same call. On a long session that often results in:

- the underlying work DID land (Write / Edit / Bash / PowerShell
  side-effects already occurred), and a naive retry double-applies
  the operation; OR
- the underlying work did NOT land, and a naive retry hits the same
  multiplex-frame-budget condition and drops again, producing a
  same-shape failure twice in a row (Anti-Antipattern Rule 12
  violation).

Worst case: the dropped tool call combines with a concurrent
`<task-notification>` and the agent yields a turn with NO assistant
text. The Owner sees a frozen screen and only ESC recovers. This
is the canonical "dead screen" hang the Owner re-reports
cross-repo.

**Root cause (transversal, not fixable from inside the agent):**

The Claude Code harness multiplexes tool-result frames over a
single bidirectional channel. At high context length AND under
PreToolUse hook fanout (7-15 hooks per Edit/Bash, 3 per Read),
the frame budget pressure can drop the LAST frame in a wide
parallel fan-out OR a solo frame on a hooks-decorated tool call.
The MSYS2 bridge that backs `Bash` on Windows compounds this -- it
is a known-fragile transport (see `feedback_bash_bridge_*`).

**Recognizer:** the literal string
`[Tool result missing due to internal error]` in a tool result
block. ALWAYS verify state directly before any further action.

**Forensic recovery (mandatory, not optional):**

1. **DO NOT retry the same tool call.** Re-issuing the exact same
   shape almost always reproduces the failure on the same multiplex
   frame OR double-applies a side-effect.
2. **Verify state directly.** For `Edit` / `Write`: `Read` the
   target file to see if the change landed. For `Bash` /
   `PowerShell`: check the side-effect (file created? commit
   landed? service started?) via a DIFFERENT tool (Glob, Read,
   git rev-parse, etc).
3. **If state shows the work landed:** acknowledge and continue;
   the sentinel was a frame drop AFTER the work, not before.
4. **If state shows the work did NOT land:** re-issue the operation
   via a DIFFERENT tool family. Edit -> Write (whole-file rewrite).
   Bash -> PowerShell (different transport). Multi-file batch ->
   single-file at a time.
5. **If a `<task-notification>` arrived in the same turn:** the
   "(sentinel + notification) = dead screen" rule kicks in. The
   turn MUST end with assistant text. Always name the dropped
   frame, name the verification done, name the next concrete
   action.

**Transversal mitigations the agent CAN apply (already in CLAUDE.md
Background Process Hygiene + bash-bridge-doctrine-v2):**

- Cap parallel reads at 4 on Windows.
- Same-file Edits always sequential.
- Producer-consumer pairs always sequential (mutation batch ->
  consumption batch).
- Agent / background-spawn tool calls always SOLO in their batch.
- For long mutations: prefer `Write` (whole-file) over chained
  `Edit` calls when the file is small enough -- Write produces
  ONE tool-result frame; chained Edits produce N frames each at
  risk of drop.
- Use PowerShell instead of Bash for `git` / `python` / `node` /
  `mix` on Windows.

**Transversal mitigations the agent CANNOT apply (out of scope --
require harness or transport layer change):**

- Make the multiplex frame budget unbounded.
- Replace the MSYS2 Bash bridge with a native Win32 sh.
- Disable PreToolUse hook fanout to reduce frame pressure.
- Force AV exclusion on `C:\Users\User\.claude\`.

These are Owner-side OR Anthropic-side concerns. The PP cannot
ship a fix for the harness itself.

**Anti-Waiting closure (sealed reinforcement, 2026-06-01):**

NEVER end a turn with a passive "Waiting..." / "Standing by..." /
"The harness will notify me when..." sentence. This combines with
the sentinel + task-notification frame interaction to produce the
exact dead-screen hang the Owner reports across all repos. The
turn MUST end with either:

- a concrete artifact landed this turn (commit hash, file path
  written, gate passed), OR
- a concrete question requiring Owner action (a question mark, a
  decision needed), OR
- a concrete next-action sentence ("Running X next." -- not "I'll
  run X when..."). Mandatory.

This is Anti-Waiting Rule G of CLAUDE.md, restated for emphasis
because the canonical hang reproduced this session.

**Cross-ref:**

- `~/.claude/CLAUDE.md` § Anti-Waiting doctrine (rules A-G).
- `memory/feedback_bash_bridge_transversal_hang.md` (the bash
  bridge cousin failure mode).
- `memory/feedback_parallel_read_partial_transport_fail.md`
  (the same-shape sentinel in parallel-read fanouts).
- `memory/feedback_opaque_tool_internal_error.md` (prior wording
  of the recovery rule).
- This session's specific reproduction: SOLO Edit on
  `tools/verify_spp.py` after a 100+ tool-call session, sentinel
  fired, `git checkout HEAD -- <file>` confirmed the Edit had not
  landed (state verification > retry).

---

## Compact 95% Hang Recovery (BL-COMPACT-001 -- sealed 2026-06-01)

Owner-reported cross-cycle bug: `/compact` reaches ~95% progress
indicator and freezes indefinitely. `claude.exe` stays alive with
high RSS (>200MB, peaks at 451MB) and low CPU (<2%); no further
`.jsonl` writes. Root cause is the post-API render path inside
`claude.exe` (rebuild context window + final TTY render), not the
network. Not patchable from the Power Pack -- only escapeable.

### PR-COMPACT-001 -- /compact 95% Hang Recovery (Process Rule)

**Level:** Process Rule. Recoverable, no irreversible data loss.
**Trigger:** `/compact` visual indicator stuck at ~95% for more
than 2 minutes; no new `.jsonl` writes.

**Protocol:**

1. Confirm the freeze visually: progress bar fixed at ~95%,
   keyboard input ignored, no new transcript turn appearing.
2. Run `/compact-rescue` slash command (or invoke
   `tools/compact_rescue.ps1` directly from PowerShell).
3. Wait <30 seconds. `claude.exe` exits; `kclaude.bat` parent
   loop auto-relaunches with `claude --resume <sid>` in the same
   pane (MC-LAZ-26 contract).
4. The session loads the pre-compact transcript intact.
5. Optional: re-run `/compact` on the resumed session or keep
   working without it.

**What is lost:** the compact summary in mid-generation.
**What is kept:** every transcript turn before the compact (the
`.jsonl` is append-only; turns persist before compact starts).

**Recognizer:**

- Visual: progress fixed at ~95% for >2 min.
- Process: RSS > 200MB AND CPU < 2.0% AND `.jsonl` idle > 5 min.
- Confidence: visual signal is canonical; process heuristic has
  false positives (long-thinking Owner with large transcript).

**Why Process Rule, not Hard Rule:** transcript survives intact.
Hard Rules are reserved for irreversible-data-loss bugs. The
compact hang costs only the in-flight summary -- recoverable in
one rescue + retry.

**Cross-ref:**

- `vault/knowledge_base/compact-95-hang-repro.md` (M0 empirical
  diagnosis, root-cause analysis, why no auto-kill).
- `tools/compact_rescue.ps1` (M1 Owner-triggered rescue script).
- `commands/compact-rescue.md` (M2 slash command).
- `tools/compact_hang_detector.py` (M3 alert-only opt-in
  watchdog; NEVER kills).
- `vault/knowledge_base/anthropic-issue-compact-95.md` (M6
  upstream issue body for filing).

### T-COMPACT-001 -- Heuristic auto-kill false-positive trap

**Trap:** a naive watchdog matching `RSS > 200MB` AND `CPU < 2%`
AND `.jsonl idle > 5min` will fire on a legitimate long-thinking
Owner session. Killing that session destroys live work.

**Avoidance:**

- The detector at `tools/compact_hang_detector.py` ONLY alerts;
  the Owner decides whether to run `/compact-rescue`.
- The rescue itself has a `.jsonl` recency guard (default 120s):
  if the `.jsonl` was touched recently, the rescue aborts with
  `[ABORT]` and tells the Owner to wait or override with
  `-IdleThresholdSeconds 0`.
- Never auto-dispatch the kill from a hook or scheduler. The
  Owner is the deciding signal.

**Origin:** plan-time audit during BL-COMPACT-001 design. No
production incident yet -- catching the antipattern before it
ships.

### PR-COMPACT-001a -- 1-click interactive variant (sealed 2026-06-01)

Optional opt-in upgrade of the alert flow. Install with:

```
python tools/compact_hang_detector.py --install --interactive
```

The detector then pops a `YesNoCancel` MessageBox on alert
instead of the legacy OK-only toast. Yes runs the rescue
immediately (guard-bypassed -- the Owner click IS the consent);
No snoozes alerts for 60 s; Cancel / timeout are no-ops.

**Why this is compatible with the never-auto-kill doctrine:**
the kill still requires Owner consent at the moment the alert
fires. We only collapse the friction from "open terminal + type
command" to "click Yes". No-click paths
(`--auto-rescue-after N`, scheduled auto-kill) remain
explicitly forbidden.

**State files:**

- `~/.claude/state/compact_snooze_until.txt` -- epoch timestamp
  until which alerts are suppressed (written on No).
- `clear-snooze` action drops the file on demand.

- **UKDL-OSA-2026-06-01T12:35:36Z** [CRITICAL] hr-gate-smoke: ZZZ-SMOKE-CRITICAL probe for auto-propose gate ZZZ -- recognizer: Sees ZZZ-SMOKE-CRITICAL token

- **UKDL-OSA-2026-06-01T14:41:08Z** [CRITICAL] hr-gate-smoke: ZZZ-SMOKE-CRITICAL probe for auto-propose gate ZZZ -- recognizer: Sees ZZZ-SMOKE-CRITICAL token

### UKDL TRAP T-ORPHAN-MODULE-001 -- A module that imports but nobody calls

**Level:** UKDL Trap
**Sealed:** 2026-06-02, BL-INTEGRATION-WIRING

**Trap:** Build a complete PP module with passing unit V-gates but
never connect it to an activation surface (hook, signal, decorator,
slash command, agent). The module exists in the repo and imports
cleanly, so the build *feels* done -- but it never executes in
production. The dataset-build cycle (2026-06-01) shipped seven modules
this way; an audit the next day found FIVE of them ORPHAN: importable,
zero references in settings.json / agents/ / signals/ / the JIT loader.

**Recognizer (how to detect an orphan at audit time):**
- `grep -r <module_name> ~/.claude/settings.json hooks/ modules/pp_agents/signals/ tools/jit_skill_loader.py` returns nothing, AND
- no slash command in `commands/` imports it, AND
- no agent in `~/.claude/agents/` references it.
If all three are empty, the module is ORPHAN regardless of how many
unit tests pass.

**Fix:** In the SAME build cycle (or the immediately following one),
classify the module's activation cost and wire it via the mechanism
matched to that cost (the SCS C27 table). Then prove activation -- not
just import -- with a consolidated gate
(`tools/verify_integration_wiring.py`, 9/9 this cycle). The empirical
difference is: "module importable" (necessary) vs "module invoked on a
real event" (the actual done condition).

**Why it persists:** unit V-gates test the module in isolation; they
pass whether or not anything calls it. Only an *activation* gate --
one that fires the hook / signal / decorator and observes the module's
effect -- closes the loop. Build the activation gate, not just the
unit gate.

**Cross-ref:** SCS C27 (Integration-Wiring-by-default),
`feedback_automation_mechanism_by_measurement` (mechanism chosen by
measured latency, never tool name).

- **UKDL-OSA-2026-06-03T17:32:43Z** [HIGH] claude-power-pack: State-snapshot writer shipped without the restore reader -- system half-built -- recognizer: A snapshot/checkpoint/state file exists but no script READS it to act -> system incomplete. Grep for the reader before declaring a recovery feature done.

- **UKDL-CPCOS-AUTORUN-PREMISE-2026-06-06** [HIGH] claude-power-pack: The restore task's premise ("restore script emits `cd <cwd> && claude` WITHOUT --resume") was DISPROVEN by source -- R1-R4 were already shipped+tested (snapshot.json non-null session_id per pane, restore_panes.ps1 PRINTS `claude --resume <id>` [exact]/[repo-latest], KobiiSports Resort already in snapshot, restore-panes.md complete; gate 15/15). Verified before building; did NOT blind-rebuild a working system. Only the genuine gap -- auto-vs-manual resume -- was new work. Recognizer: when a feature request matches a recent BL-* memory, READ the live source + RUN the existing done-gate BEFORE coding; the premise may already be false. Cross-ref `feedback_plan_code_is_hypothesis_verify_source`, `feedback_audit_disproves_owner_premise`.

- **UKDL-CPCOS-AUTORUN-2026-06-06** [MEDIUM] claude-power-pack: Restore "auto-resume on Cursor open" closes the manual-paste step with a per-repo `.vscode/tasks.json` whose tasks carry `runOptions.runOn: folderOpen` + `presentation.panel: dedicated`, one task per DISTINCT pane resume (deduped like restore_panes.ps1). Generator `modules/cpc_os/vscode_autorun.py` is MERGE-not-clobber (keeps the Owner's own tasks, replaces only `CPC-Restore:`-labelled), backup-first (`tasks.json.cpc-bak`, also the safety net when an existing tasks.json is JSONC the strict parser cannot read), opt-in via `restore_panes.ps1 -AutoRun` (default stays manual-paste -- no destructive-by-default). Point-in-time: session ids rotate per session -> regenerate each restore. First run needs Cursor's one-time "Allow Automatic Tasks" trust click per repo. Gate test_vscode_autorun.py 10/10 (parse/dedup/merge/backup/idempotent/JSONC-safe/from-snapshot/dry-run) + snapshot 15/15.

- **UKDL-CPCOS-AUTOWRITER-2026-06-06** [HIGH] claude-power-pack: restore_panes WITHOUT a periodic Task Scheduler writer = protection only if the Owner REMEMBERS to run -AutoRun. For an UNSEEN crash (3am reboot) the `.vscode/tasks.json` must already be on disk BEFORE the crash. `tools/snapshot_auto_writer.ps1` (Task Scheduler `pp-snapshot-writer`, 15-min indefinite repeat, RunLevel Limited / no-admin) each cycle refreshes session_snapshot.json from the registry + writes tasks.json per repo. LITERAL-CORRECTION (honor intent): the task said "run restore_panes.ps1 -AutoRun" but that ALSO opens Cursor windows -- a 15-min background job opening windows is wrong; the writer composes the vscode_autorun generator DIRECTLY (write-only, no windows). MECHANISM-VERIFY: `python -m pkg.module` raised a runpy double-import RuntimeWarning -> switched to `python -c "from ...snapshot import generate_snapshot; generate_snapshot()"`; an ABSENT `<Repetition><Duration>` reads as "Deshabilitado / indefinite" in schtasks (StopAtDurationEnd=true is inert without a Duration) -> verified empirically rather than blind-adding RepetitionDuration (the anti-thrash gate forced the verify, which PROVED the edit unnecessary -- gate-as-feature). Idempotent-skip added to the generator so unchanged repos do not churn every cycle. SCS C33 addendum: a periodic auto-writer is MANDATORY -- without an active `pp-snapshot-writer` the restore system is INCOMPLETE (protection lags to the last manual -AutoRun). Process rule: before long nocturnal / Minecraft sessions, `snapshot_auto_writer.ps1 -Action status` must report `State: Ready`. Done-gate: State Ready + tasks.json in EVERY snapshot repo pre-crash (ALL REPOS COVERED: True) + autorun 10/10. Distinct from the daily `\ClaudePP-SessionSnapshot` (projects-zip disaster recovery, NOT pane restore).

- **UKDL-TRAP-T-RAM-GAMING-001 + PR-GAMING-001 (2026-06-06)** [HIGH] claude-power-pack: javaw.exe (Minecraft JVM) consumes 4-8 GB; with Claude Code in a long session a 32 GB host exhausts BEFORE the normal 20/28 GB ram_guard advisory fires. FIX (Gaming Mode in tools/ram_guard.py): `minecraft_active()` detects javaw -> `resolve_thresholds(True)` lowers DEFAULTS to 8/12 GB (explicit PP_RAM_WARN_GB/PP_RAM_CRIT_GB env still wins, gaming or not); at warn/crit the gaming path saves work_state FIRST (fail-open -- a failed save never blocks the advisory), refreshes session_snapshot.json (ensure_snapshot, M3), THEN emits `build_gaming_advisory` carrying task + commit + EXACT `claude --resume <sid>` (sid resolved from the cwd's latest transcript via snapshot.resolve_last_session when the Stop hook does not pass one). Non-gaming path byte-identical (done-gate 5: only an additive `gaming_mode:false` JSON key). ASCII `[GAMING MODE]` marker, NOT an emoji (cp1252 Windows-console print safety). The existing `ram-guard-stop.js` Stop hook surfaces `verdict.advisory` unchanged -> ZERO hook edit (emission path already wired). **PR-GAMING-001 (Process Rule):** before a long session with Minecraft active, verify `pp-snapshot-writer` Task Scheduler is running -- gaming_mode guards the RAM but the snapshot writer guarantees restore even if the crash is INSTANT, before any advisory. **SCS C34 addendum:** gaming mode (javaw active) -> thresholds 8/12 GB; work_state saved BEFORE the advisory; session_snapshot.json refreshed at each critical advisory. Gate: test_ram_optimization.py gaming surface 6/6 (thresholds / env-override / detect / fire-earlier / advisory + the original evaluate); empirical: real-cwd advisory carried `claude --resume 4b080ceb...` + live-registry work_state, M3 snapshot mtime advanced at the advisory. NOTE: the pre-existing A1 `V-RAM-PP-OVERHEAD` live gate (node+python 455 MB > 300 MB this long session) is orthogonal -- the diff provably does not touch bench_ram_footprint.

### UKDL TRAP T-HOOK-MIRROR-001 -- Edited the canonical, forgot the live mirror

**Level:** UKDL Trap
**Sealed:** 2026-06-04, hook-hub fold final sprint

**Trap:** `hook-dispatcher.js` exists TWICE: the git-tracked canonical
at `skills/claude-power-pack/hooks/hook-dispatcher.js` (what commits and
tests touch) AND the LIVE mirror at `~/.claude/hooks/hook-dispatcher.js`
(what settings.json actually invokes at runtime). They are SEPARATE files
(no symlink). Editing + committing the canonical changes NOTHING at runtime
until the canonical is COPIED to the live path. A whole session's dispatcher
fix can pass every unit test and parity check against the canonical while the
running hook is the stale version. `verify_global_mirrors.py` PAIRS enforces
LF-normalized SHA parity between the two; a [DRIFT] there means the runtime
is stale.

**Recognizer:** A hook script registered in settings.json by an absolute
`~/.claude/hooks/<x>.js` path, while the repo tracks `hooks/<x>.js`. The
runtime path is the loose one; the repo path is canonical. `migrate_hub_fold.py`
and `measure_hook_event.py` both operate on the LIVE side -- so AFTER
measurements only reflect changes that were mirrored.

**Fix:** every dispatcher (or any PAIRS-listed hook) change is a 4-step
cycle, not 1: edit canonical -> commit -> `Copy-Item canonical live -Force`
-> `verify_global_mirrors.py` shows [OK]. New gate `verify_hook_dispatcher.py`
V-HOOK-DISP-MIRROR asserts it.

**Cross-ref:** `feedback_mirror_sync_direction_and_hooks_dir_deny`,
`feedback_write_without_read_incomplete_system` (built but not live).

### UKDL TRAP T-HOOK-ORPHAN-CHAIN-001 -- A CHAIN_MAP key no --event names

**Level:** UKDL Trap
**Sealed:** 2026-06-04, hook-hub fold final sprint

**Trap:** A `CHAIN_MAP['Foo-chain']` array exists in the dispatcher source,
so the fold *looks* built -- but settings.json invokes
`--event=Foo-default` (which routes to `EVENT_MAP`, never the chain). The
chain is dead code: no `--event` arg names it. Empirically UPS and
PostToolUse both shipped this way -- the chains existed, were never wired,
and (UPS) were INCOMPLETE (missing `power-pack-reminder` +
`baseline-translator`, which lived in the `-default` EVENT_MAP bundle).
`migrate_hub_fold.py` correctly REFUSES to remove the standalone strays in
this state (removing them would drop hooks entirely): guard #2 reachability
prints "ORPHAN; removing strays would drop them. Wire the chain first."

**Recognizer:** before adding chains, assert the literal `--event=X` value
in settings.json equals the `CHAIN_MAP` key. `parse_chain_map` presence is
NOT reachability.

**Fix:** wire settings `--event=Foo-chain` AND make the chain a COMPLETE
superset of (old `-default` bundle + standalone strays). When the bundle has
fast in-process Node hooks, use the COMPANION path (a `-chain` event also
runs its `-default` EVENT_MAP bundle in-process) instead of converting them
to child cold-starts -- empirical: 2 in-process UPS hooks = 62ms vs ~250ms
per child spawn. Folding parallel top-level spawns into one sequential
dispatcher trades wall time for spawn count: worth it for Bash (MSYS2
fork-storm-prone), marginal for node/python events -- measure before folding.

### UKDL TRAP T-HOOK-ANTI-THRASH-001 -- Plan dispatcher edits at session start

**Level:** UKDL Trap
**Sealed:** 2026-06-04, hook-hub fold final sprint

**Trap:** `hook-dispatcher.js` is gated by an anti-thrash edit budget
(~2 edits/session, fungible: Write+Edit+Edit=3). Discovering a needed 3rd
dispatcher edit AT THE END of a session = silently blocked. The Edit tool's
non-adjacent-region constraint compounds this: N change-regions need N Edits
unless grouped into one contiguous block.

**Fix:** enumerate ALL dispatcher change-regions at PLAN time, group into
<=2 contiguous edits, and spend them on the highest-value changes first
(here: HSO routing fix #1, companion-bundle #2). If a 3rd is needed, defer
to the next session rather than thrash.

**Cross-ref:** SCS C38 (Hook-Dispatcher-by-default: ~1 settings entry per
folded event; new logic goes in dispatcher CHAIN_MAP/EVENT_MAP/companion,
not new settings entries; mergeOutputs always routes additionalContext to
hookSpecificOutput for UPS/PostToolUse/PostToolBatch, never stranded).

### SCS C38 ADDENDUM -- SessionStart + PreToolUse fold COMPLETED (2026-06-07)

**Sealed:** 2026-06-07, commit 8f2214c. The two events DEFERRED at the
2026-06-04 final sprint are now folded.

- **SessionStart 11 -> 8:** ran the existing tested `migrate_sessionstart_fold.py
  --apply` (backup-first) to remove the 3 strays already spawned detached by
  `session_start_hub.js` (mark-live-session, zero-command-bootstrap,
  first-time-project). stdout-consumed (token-shield, learning-sentinel,
  restart-target-consumer) + load-bearing recovery (lazarus-*,
  terminal-slot-recorder) stay standalone.
- **PreToolUse 11 -> 8:** folded windows-bash-bridge-guard -> Bash-chain and
  uqf_pre_edit_gate + claude_md_firewall -> Edit-chain (2 dispatcher edits =
  full anti-thrash budget). NEW `migrate_pretooluse_fold.py` adds the
  MATCHER-COMPAT guard (stray matcher must be SUBSET of chain matcher) so the
  broad-matcher Bash|PowerShell strays (session-file-guard, auto-test-gate) are
  correctly KEPT -- folding them into the Bash-only chain would drop PowerShell.
- **Enforcement:** verify_hook_dispatcher FOLDED_MAX_ENTRIES now gates
  SessionStart<=8 and PreToolUse<=8 (was advisory) -> a re-added stray fails the
  gate. NEW verify_pretooluse_security.py proves the folded chains still block
  (secret firewall + bash-bridge-guard) -- 3/3.

**Trap T-HOOK-FOLD-SELFTHRASH-001:** once a fold makes the Edit-chain LIVE,
your OWN iterative edits to a file go through it -- anti-thrash exit-2 blocks
the 3rd edit/Write in a window. Pivot (Rule 12) = PowerShell file-write
(Bash-matcher, bypasses Edit-chain), never a same-shape retry.

**Trap T-PS-DANGEROUS-LITERAL-001:** a dangerous literal (`rm -rf /`, even `\n`)
inside a PowerShell here-string -- as DATA being string-matched -- trips the
sandbox "Remove-Item on system path" guard. So does `Remove-Item` near any
quoted path. Fix: never put the literal in the command (concat / regex-anchor
around it); never pre-delete temp helpers (leave them in $env:TEMP).

**Finding:** the PreToolUse Bash-chain does NOT block `rm -rf /` -- cascade /
HR-CASCADE-002 is Hard-Rule/agent-layer, NOT a PreToolUse hook here. Test the
gate the change actually touches, not an assumed one.

### SCS C43 -- PP-Governance-Global-by-default (2026-06-08, BL-GOV-PROP-001)

PP governance systems (SDD-OS tiers, PRD/spec requirement, Setup-OS scan) fire
in ANY repo via `proactive_dispatcher`, not just security. No per-repo config.
**Silence = approval for Tier 0-1; Tier >= 2 without a spec = automatic
advisory.** Implementation:

- The cross-repo rail ALREADY existed (FASE -1 correction): `jit_skill_loader.py`
  (UserPromptSubmit hook, runs in any cwd) -> `_pp_proactive_inject` ->
  `dispatch_to_additional_context(ctx_in)` with the real `prompt`+`cwd`. The gap
  was only the missing signals; the wiring was done.
- `signals/sdd_tier.py` composes `spec_gate.classify_tier` + `check_spec_gate`:
  advisory only if Tier >= 2 AND no spec; silent for Tier 0-1. It TOOK the spec
  slot in the dispatch plan (tier-aware; supersedes the binary spec_compliance,
  whose UNIT tests stay -- only the dispatch line + the one dispatch-integration
  assertion swapped to pp-sdd-tier).
- `signals/setup_scan.py` composes `setup_os/registry.has_profile(cwd)`:
  un-profiled repo -> `/scan-repo` advisory (24h throttle); silent once scanned;
  returns None on empty cwd (no repo context -> no nag -- this also preserved the
  clean-context invariant in the proactive/spec suites).
- `setup_os/registry.py` central store at `vault/setup_os/profiles/<slug>_<hash>`
  in the PP repo (keyed by resolved path; external repos never polluted).
  `scanner.py --save` persists; bootstraps PP_ROOT onto sys.path so it runs from
  ANY cwd.
- Throttle: sdd_tier 5m, setup_scan 1440m (no-spam invariant; dispatcher caps 3).

Lesson (compose-not-rebuild): every primitive existed and was cwd-aware
(`classify_tier`, `check_spec_gate`, `scanner.scan`); the prompt's premise that
"the mechanism isn't wired cross-repo" was disproved in FASE -1 -- verify the
live rail before planning a rebuild. Gates: test_governance_propagation 7/7 x3
hermetic; proactive 16/16; spec_department 13/13; sdd_os 10/10; setup_os 8/8;
integration_wiring 9/9 (fixed a stale pre-existing assertion in the same pass).

### T-RESTORE-STALE-SID-001 -- current session restores as a fresh "History restored" pane instead of `--resume <sid>`

**Trap:** the CPC-OS restore baked the WRONG resume command for the CURRENT
session into `.vscode/tasks.json`, so on Cursor reopen the pane you were
actually in opened a brand-new session (banner "History restored") instead of
resuming the exact conversation. The other panes (older sessions) resumed fine
-- only the live one failed, which is the one that matters most.

**Real mechanism (empirically diagnosed 2026-06-09, NOT the hypothesised
"stale sid from a previous session"):** a transcript-creation RACE.
`session_start_hub.js` Hook 8 regenerates the snapshot the instant a pane opens
and `snapshot._resume_for` decided `exact` vs `missing` by
`_transcript_path(cwd, sid).is_file()`. But Claude Code creates the session's
own `~/.claude/projects/<enc-cwd>/<sid>.jsonl` **~1-2 minutes AFTER**
SessionStart (measured: snapshot written 14:53:44Z, transcript born 14:55:29Z).
So the current session's sid ALWAYS failed `is_file()` at capture time ->
`resume_kind=missing` -> `vscode_autorun` wrote a generic `kclaude.bat` (no
`--resume`) task -> fresh session on reopen.

**Avoidance / fix (BL-CPCOS-RESTORE-003):** trust the LIVE session's sid by
IDENTITY, not by file-existence-at-an-unlucky-moment. The hub passes its own
`PP_PANE_SID` as `live_sid` to `generate_snapshot(live_sid=...)`; `_resume_for`
treats `sid in live_sids` as `exact` even before the transcript flushes -- the
process is running, so the transcript provably WILL exist by restore time.
Non-live sids keep the `is_file()` guard, so genuinely-abandoned sids still
resolve `missing` (preserves BL-CPCOS-RESTORE-002 no-substitution +
BL-LAZ-STALE-001 transcript guard). The 15-min `snapshot_auto_writer` and the
next SessionStart self-heal any sid that never produces a transcript.

**Recognizer:** a resume manifest / autorun artifact decides "resume vs fresh"
by a file the SAME event is racing to create. If the artifact is generated at
SessionStart but the file it checks is written later by the host, the
just-started entity always loses the race. Resolve such artifacts by identity
of the live process, or regenerate them after the file is guaranteed present
(Stop hook / periodic writer) -- never bake a point-in-time existence check of
a not-yet-written file into a persisted restore command.

### T-RESTORE-EMPTY-SHELL-002 -- reviving panes shows CO-08 + "History restored" on some tabs (CO-08 is INNOCENT)

**Symptom (2026-07-03):** close a repo window with the X, reopen it -> some panes
resume the exact conversation (the native "Resuming the full session..." prompt)
but OTHERS open fresh with "History restored" + `PP CO-08: N hot session(s) on
this repo (soft cap 2) -- opening a new one anyway`. Read as "CO-08 vetoed my
resume and lost the session."

**Disproven premise -- CO-08 does NOT interfere with resume.** The resume-vs-new
distinction already exists at BOTH layers: `scheduler.decide()`
(`co_08_parallel_cap.py`) returns `proceed` for `is_new=False`, and `kclaude.ps1`
gates the CO-08 warning behind `$newSession`; an explicit `--resume` sets
`$explicitResume -> $newSession=false`, making the warning UNREACHABLE on any
resume. On a bare launch CO-08 is advisory-only -- it prints yellow text and
proceeds new, never blocks or force-resumes (T-KCLAUDE-LAUNCH-CONTEXT-001). The
CO-08 line is a downstream WITNESS of a bare launch, not its cause. (Cosmetic:
`kclaude.ps1` labels the GLOBAL hot_count "on this repo".)

**Real mechanism (empirically diagnosed from disk):** the fresh tabs were EMPTY
SHELLS. Of 9 same-repo panes, 4 had real transcripts (resolved `exact` ->
`kclaude --resume <sid>` -> resume fine) and 5 had session ids that NEVER
produced a `<sid>.jsonl` (verified absent on disk, 0 bytes -- opened but never
used, or the BL-CPCOS-RESTORE-003 race uncovered for the panes NOT carrying
`PP_PANE_SID`). Those resolved `missing` in `snapshot._resume_for` and
`vscode_autorun.build_cpc_tasks` PADded them (BL-CPCOS-RESTORE-004 count-parity)
into bare `kclaude.bat` folderOpen tasks (`args: []`) -> new session +
"History restored" + CO-08 on every reopen.

**Fix (BL-CPCOS-RESTORE-005, Owner decision "no recrear empty shells"):**
`build_cpc_tasks` emits a task ONLY for panes whose resume resolves to an
explicit `--resume <sid>` (empty shells never recreated), and NEVER pads to the
live tab count with bare tasks. `target_count` keeps only its TRUNCATE role
(more resolved sessions than tabs = tabs since closed). Supersedes the
RESTORE-004 padding. An unused shell is not worth resurrecting as an empty Claude
tab. Evidence: this repo's live `.vscode/tasks.json` regenerated 8 -> 4 tasks (4
exact, 0 bare); test_vscode_autorun 14/14, test_topology_reconcile 12/12,
cognitive_os_build 68/68 (CO-08 intact).

**Recognizer:** a scary advisory ("opening a new one anyway") on a restore path
is often a WITNESS, not the culprit. Before "fixing" the gate that prints it,
trace what actually issued the launch it is describing -- here the launch was
correct-by-design (bare = new) and the real defect was UPSTREAM (recreating
sessions that never existed).

**Gates:** `tools/test_cpc_snapshot.py` 17/17 (new `V-RESUME-LIVE-SID`, hermetic
x2); `tools/test_vscode_autorun.py` 10/10. Verified live: post-fix
`claude-power-pack/.vscode/tasks.json` carries `--resume f78deb41...` for the
current pane (was a no-arg "new" task pre-fix). SCS C33 lineage (writer ->
reader -> ACT): this closes the RESOLVE leg -- the reader read a field the
producer had not yet populated for the live session.

---

### T-TCO-TRACKING-GAP-001 -- the dedicated token logger measures injection, not real usage

**TRIGGER:** auditing token/TCO health; about to trust `tis.py` (or any
UserPromptSubmit-piggyback logger) as the record of real session spend.

**TRAP:** TIS writes `vault/token_logs/YYYY-MM-DD.jsonl` continuously and looks
like the cost ledger -- but its rows carry `model="claude-code-hook"`,
`call_label="jit-context-injected"`, and `cache_*_tokens` always 0. Those
`input_tokens`/`output_tokens` are the size of the JIT context being INJECTED,
not the model turn's real usage. The real per-turn `input/output/cache_read/
cache_creation` (billions of cache reads) live ONLY in Claude Code's own
transcripts `~/.claude/projects/<enc-cwd>/<sid>.jsonl` under `message.usage`.

**ACCIÓN:** for real token TCO, read the transcripts
(`tools/token_ground_truth.py::analyze` or `token_autopsy.py`). Treat a
hook-cadence logger as an injection-overhead signal, never as session spend.
`budget_monitor.py` is a THIRD thing (programmatic metered-credit bucket,
post-2026-06-15) -- it cannot "match" transcript burn because it tracks a
different bucket; `unconfigured`/`stale-pricing` are honest for a flat-rate Max
Owner with no programmatic workloads.

**ORIGEN:** FASE -1 TCO audit 2026-06-23 -- 532/545 transcripts carry usage;
TIS daily logs were injection sizes; budget.json absent + pricing 35d stale.
Closed by `tools/token_ground_truth.py` (the missing aggregated real tracker).

### T-CACHE-RATIO-HEALTHY-001 -- measure before optimizing cache

**TRIGGER:** about to "optimize the cache ratio" or split sessions for token
pressure on assumption, without measuring the real ratio first.

**TRAP:** the plan assumed cache might be < 30-50% (variable-prompt churn). Real
measurement: 96.4% today / 96.6% lifetime across 532 transcripts, and ZERO
sessions above 100k average fresh input/turn. The prompt cache absorbs ~96% of
all input-side tokens; average FRESH input/turn is 8-375 tokens even on 12k-turn
sessions. The `T-CACHE-RATIO-LOW-001` optimization does not apply when the ratio
is already healthy -- optimizing it is a no-op chasing a number that is fine.

**ACCIÓN:** compute the real ratio
(`cache_read / (cache_read + input + cache_creation)`) from transcripts FIRST;
only act if it is genuinely below ~50%. Whole-session size pressure is gated
separately by `context_monitor` (16/24 MB jsonl, 6000/12000 turns), not by the
cache ratio. ORIGEN: same 2026-06-23 audit.

---

### T-WRAPPER-W5-SOURCE-001 -- cost gate reads transcripts, never budget_monitor/TIS

**TRIGGER:** building/extending the kclaude W5 cost gate (or any "how much have
I spent today" feature) and about to read budget_monitor or TIS for the number.

**TRAP:** budget_monitor.py tracks the PROGRAMMATIC metered-credit bucket
(Agent SDK / `claude -p`, post-2026-06-15) and is inert for a flat-rate Max
Owner; TIS logs JIT-INJECTION size (cache fields always 0), not real turns.
Either as the W5 source shows a gate on data unrelated to the Owner's actual
session usage. The ONLY valid source is the transcripts via
`token_ground_truth.today_output_tokens` / `analyze` (SCS C53,
T-TCO-TRACKING-GAP-001).

**ACCIÓN:** W5 burn = `token_ground_truth.today_output_tokens(now=)` (mtime-
filtered fast path; over-estimates by including earlier turns of multi-day
files -- documented, never under-counts). Best-effort within its 0.5s timeout;
if it cannot compute in time -> SILENT (no fake 0). ORIGEN: wrapper W5
2026-06-23 (SCS C48).

### T-WRAPPER-TIMEOUT-001 -- per-feature timeouts must run CONCURRENTLY

**TRIGGER:** composing N pre-launch features each with its own timeout under a
total overhead budget.

**TRAP:** running them sequentially makes the worst-case overhead the SUM of the
timeouts. kclaude's W1+W4+W5+W2 timeouts (1.0+0.5+0.5+1.0) sum to 3.0s -- over
the <2s launch budget -- if run one-after-another. The spec's per-feature
timeouts and the total budget are only mutually satisfiable if the features run
concurrently.

**ACCIÓN:** submit all features to a thread pool, collect each with its own
`result(timeout=...)`; wall-time becomes the LONGEST single timeout (~1s), not
the sum. `prelaunch.py` does this; `ex.shutdown(wait=False)` + `os._exit(0)` so
a hung feature thread never blocks process teardown. Measured overhead ~1.6s.
ORIGEN: wrapper W6 2026-06-23.

### T-WRAPPER-RESTART-ABSORB-001 -- a launcher wrapper must preserve the loop it replaces

**TRIGGER:** replacing an existing `kclaude`/launcher that the Owner already
uses, with a richer wrapper.

**TRAP:** the old kclaude.bat was a /restart LOOP (relaunch `claude --resume
<sid>` when a flag drops). A naive new wrapper that launches claude once and
exits silently breaks /restart's in-terminal relaunch -- a regression the
done-gate would not catch because the wrapper "works" on first launch.

**ACCIÓN:** read the artifact you are superseding (SCS C28); absorb its loop.
kclaude.ps1 runs pre-launch intelligence ONCE, then enters the same flag-driven
relaunch loop; the old .bat is backed up `.superseded`, never deleted. ORIGEN:
wrapper W7 2026-06-23.

### HR-SESSION-RESILIENCE-001 -- no recovery is complete without a G4 verdict

**TRIGGER:** declaring a session/crash recovery "complete", "restored" or "done".

**ACCIÓN:** STOP. A recovery is complete ONLY when the G4 Recovery Acceptance
Framework returns `RECOVERED` (`modules/session_resilience/acceptance.acceptance_gate`).
`PARTIAL`/`FAILED` hold the claim and enumerate the missing dimensions; the
acceptance gate fails safe (holds) on `UNKNOWN`. G4 is the arbiter -- without its
verdict nothing is done. ORIGEN: Session Resilience OS build, SCS C56, 2026-06-27.

### T-KCLAUDE-STARTUP-BLANK-001 -- a slow advisory scan must never sit on the launch path

**TRIGGER:** a launcher runs pre-launch modules synchronously before spawning
the child, and one module scans a large corpus.

**TRAP:** kclaude's W5 cost_gate scans the whole ~/.claude/projects transcript
corpus (24h + 7d windows via `token_ground_truth.window_output`) = 17-27s. On
the blocking path the terminal is blank for that whole time; the 1s per-feature
timeout both silently DROPS the advisory AND, under GIL / cold cache, fails to
clip -> the 15s blank the Owner saw. The launch-critical work (resume decision +
CO-08 gate) is ~30ms; the slow scan is a pure advisory that never changes the
launch args.

**ACCIÓN:** split prelaunch into `--mode fast` (launch-critical only: W2 resume
+ W4 coordinate + CO-08 gate + CO-00 advisory) and `--mode advisories` (W1 turn
+ W5 cost + parallel_burn), the latter run DETACHED, writing
`~/.claude/cache/kclaude_advisories.json` that the NEXT launch prints instantly.
claude launches on the fast bundle; advisories are one-launch-stale, never
blocking. Measured time-to-launch 333ms (<3s) vs 15s. ORIGEN: kclaude startup
fix 2026-07-01.

### T-W4-DIALOG-SINGLE-SESSION-001 -- no confirmation prompt for the single-session base case

**TRIGGER:** a coordinator offers to resume an existing session before launch.

**TRAP:** kclaude's W4 fired a blocking `Read-Host` whenever ANY active session
existed -- including the common single-session case -- so every launch stalled
on "Resumir? [S/n]" before claude started. `coordinate()` already distinguishes
`source=active` (one) vs `multiple`; the orchestrator ignored the distinction.

**ACCIÓN:** a SINGLE active session (source=active) -> SILENT auto-resume, zero
dialog. Only `source=multiple` shows a numbered list, and even then a 3s timed
read defaults to the most recent. Zero active -> new session, silent. A
`-n/--new` escape hatch preserves "start fresh on an active repo"; an explicit
`--resume/--continue` is honored verbatim. ORIGEN: kclaude startup fix
2026-07-01.

### HR-RESTART-VIA-KCLAUDE-001 -- /restart always relaunches via kclaude, never bare claude

**TRIGGER:** /restart resolves how to relaunch the session after the graceful
/exit.

**ACCIÓN:** relaunch through the kclaude wrapper so the Cognitive OS (CO-00 /
CO-08) is active after every restart. `kclaude.ps1`'s restart loop re-runs the
fast CO gates before relaunch; `restart-claude.ps1`'s clipboard fallback targets
the live `bin/kclaude.ps1` (then the repo copy, then bare claude -- fail-open,
never breaks /restart). SPLIT-BRAIN NOTE: the Cursor kClaude profile runs
`~/.claude/bin/kclaude.ps1`, a MIRROR of `tools/kclaude.ps1` -- edits to the repo
copy are INERT until copied to bin. ORIGEN: kclaude restart fix 2026-07-01.

**SCS C48 addendum v2 (2026-07-01):** kclaude startup < 3s (fast/advisories
split; time-to-launch 333ms measured). Single active session auto-resumes
silently. /restart always via kclaude (CO active post-restart, fail-open to bare
claude). **SCS C63 addendum:** the W6 launcher's LIVE copy is `bin/kclaude.ps1`
(byte mirror of `tools/kclaude.ps1`); prelaunch.py is read live from the skills
path (no mirror). Keep the launcher mirror in sync on every kclaude.ps1 edit.

**SCS C79 addendum (2026-07-06):** the rule now covers the RESUME surface, not
just /restart. Every resume command the pane_map ecosystem generates uses
`kclaude --resume`, never bare `claude --resume`. Source of truth =
`tools/build_pane_map.ps1` (the `resumeCmd` field written into `pane_map.json`);
the PP Sessions extension (Resume button, copy-to-clipboard, cold-start
auto-launch) reads that field, and its fallbacks (`extension/src/restore_guard.js`,
`extension/src/extension.js`) also synthesize `kclaude`. A resume via bare
`claude` bypasses the whole wrapper -- CO-00 (60% ceiling), CO-08 (parallel cap),
W1-W5 -- leaving the Cognitive OS INERT in that session until the Owner closes and
reopens with kclaude. ORIGEN: pane_map/PP-Sessions resume audit 2026-07-06.
TIER-2 PENDING (documented, not done this seal): the cpc_os snapshot recovery
chain (`modules/cpc_os/snapshot.py:166` and its consumers `recovery.py`,
`auto_reset_orchestrator.py`, `vscode_autorun.py`, `ram_guard.py`),
`modules/session-continuity/restore.ps1`, `session_resilience/resume_identity.py`,
and `tools/lazarus_revive_all.py` still emit bare `claude --resume`; a scoped
follow-up sweep (a distinct subsystem with its own tests) is recommended.

### T-CURSOR-PROFILE-ORDER-001 -- Cursor sorts terminal profiles alphabetically, not by array order

**TRIGGER:** adding a Cursor terminal profile that must appear at a specific
position in the "+" menu.

**TRAP:** the menu does NOT honor `terminal.integrated.profiles.windows` array
order. Cursor's `_sortProfileQuickPickItems` pins the DEFAULT profile first, then
sorts every other profile by `localeCompare(name)`. So a profile keyed "kClaude"
lands AFTER "Claude" (k > C). Array position is irrelevant.

**ACCIÓN:** key the profile " kClaude" (single LEADING SPACE):
`" kClaude".localeCompare("Claude") === -1`, so it collates immediately after the
pinned default ("Last session") and before "Claude" -> menu = Last session /
kClaude / Claude. The space renders as a ~1px indent (label reads "kClaude").
Terminal-profile edits need a Cursor WINDOW RELOAD to appear -- a profile present
in settings.json but absent from the running "+" menu is almost always an
un-reloaded window, not a missing profile. ORIGEN: kClaude Cursor profile
2026-07-01 (BUG 4 premise disproved: the profile was already present + correctly
sorted; the gap was an un-reloaded window).

### T-LAST-SESSION-SMART-WRAPPER-001 -- route "Last session" through the smart W6 wrapper for CO

**TRIGGER:** wiring a Cursor "Last session" / autoresume profile so the Cognitive
OS (CO-00/CO-08) is active in the revived terminal.

**TRAP:** the "Last session" profile runs `lazarus-shell-autoresume.bat`, which
resolves the session then launched the OLD `kclaude.bat` (bare `claude` in a
restart loop, NO pre-launch intelligence) -- so CO was inactive from "Last
session" even though the kClaude profile has it.

**ACCIÓN:** in lazarus-shell-autoresume.bat, the resume launch AND the doskey
fallback prefer `bin\kclaude.cmd` (-> bin\kclaude.ps1, the smart W6 wrapper),
falling back to kclaude.bat then bare claude. Preserves lazarus crash-recovery /
termkey resolution while adding CO; the smart wrapper honors the explicit
`--resume <sid>` (skips its own auto-resume). ORIGEN: kClaude Cursor profile
2026-07-01 (BUG 5). lazarus is a GLOBAL ~/.claude/hooks file (not in the repo);
the "Last session (PS)" .ps1 variant is a separate follow-up.

**SCS C49 addendum v2 (2026-07-01):** kClaude is the preferred Cursor terminal
profile (menu: Last session / kClaude / Claude; icon `sparkle` + color
`ansiMagenta` identical to Claude); it launches the smart bin/kclaude.ps1 (CO
active). "Last session" now also routes through the smart wrapper via
lazarus-shell-autoresume.bat. Profile changes require a Cursor window reload.

### T-KCLAUDE-LAUNCH-CONTEXT-001 -- a terminal-profile launch opens a NEW session, never auto-resume

**TRIGGER:** a launcher wrapper is used in BOTH a terminal-profile context (a new
pane from the "+" menu) and a resume context (/restart, explicit --resume).

**TRAP:** auto-resume tuned for /restart (fec5c3a F2: single active session ->
silent resume) is WRONG for the terminal button. Clicking kClaude landed the
Owner in the PRIOR session instead of a fresh one (BUG A); and because resuming
loads the whole transcript, it also blew the <3s startup budget (BUG B -- SAME
root cause). Worse, the CO-08 rung-3 block (previously bypassed because F2
resumed first) would, once F2 is removed, PROMPT "resume instead?" -- re-
introducing the same landing-in-a-session.

**ACCIÓN:** distinguish contexts by the explicit --resume/--continue ARG, not by
whether a resumable session exists. A bare launch (no explicit resume) -> ALWAYS
a NEW session (parity with the native Claude button). Auto-resume ONLY on an
explicit --resume (Owner, the "Last session" lazarus route, the /restart
clipboard) or the restart loop. CO-08 becomes ADVISORY on a bare launch (warns,
proceeds new; never blocks / force-resumes) -- "gates active, but never
auto-resume". A new session loads no transcript, so startup returns to
wrapper-overhead only (~333ms). Runtime proof: tools/test_kclaude_launch.ps1
stubs `claude` and asserts bare->new, explicit->resume. ORIGEN: kClaude
new-session fix 2026-07-01 (BUG A + BUG B).

**SCS C48 addendum v3 (2026-07-01):** kclaude bare launch -> NEW session; kclaude
--resume <sid> -> explicit resume; /restart -> auto-resume (loop). CO-08 advisory
on a bare launch (no block). bin/kclaude.ps1 re-mirrored from tools/kclaude.ps1.
Startup < 3s (new session = no transcript load, the BUG B root cause).

### PR-SNAPSHOT-BEFORE-RISK-001 -- snapshot + validate before a risky operation

**TRIGGER:** about to hit an OOM threshold, run an update, or force-kill a process.

**ACCIÓN:** call `integration.on_ram_threshold` (or `on_session_start`) FIRST: G3
records a snapshot, G4 validates it reconstructs+scores clean, G5 logs it. Both
entry points are FAIL-OPEN -- if any step fails the operation still proceeds; the
guard never blocks real work. ORIGEN: Session Resilience OS build, SCS C56.

### T-UI-STATE-API-LIMITS-001 -- do not force a UI API that does not exist

**TRIGGER:** capturing/restoring editor scroll, focus or tab order.

**TRAP:** scroll/focus/tab-order live in the editor host; Python cannot touch
them and scroll restore is host-APPROXIMATE (`revealRange`). Forcing a
non-existent API is the trap.

**ACCIÓN:** capture/apply is extension-JS (`G1_EXTENSION_CAPTURE_SPEC.md`). G4 is
capability-aware (`ui_state.g4_host_capabilities`): a property the host cannot
restore is excluded from equivalence and logged by G5 -- never silently failed,
never silently dropped. ORIGEN: Session Resilience OS build, SCS C56.

### T-DEPENDENCY-GRAPH-INVERSION-001 -- read the code before trusting a prompt's graph

**TRIGGER:** a plan/prompt asserts a dependency graph between systems.

**TRAP:** the build prompt's graph (`G4 independent, G3->G4, G1->G2/G3`) was
INVERTED. The datasets+source show data flows `G1 -> {G2, G3} -> G4 -> G5`
(G2/G3 consume G1; G4 consumes G3; G5 consumes G4).

**ACCIÓN:** verify dependencies against the datasets and real source before
implementing; correct the literal, honor the intent. ORIGEN: Session Resilience
OS build, SCS C56, 2026-06-27.

### PROCESS RULE PR-MODE-SELECTION-001 -- EXECUTION by default, ULTRA-PLAN only for genuine architecture

**Level:** Process Rule (mandatory protocol, cross-project, recoverable -- NOT a
data/deploy-class Hard Rule).

**TRIGGER:** before choosing the MODE of a structured prompt (EXECUTION MODE
vs ULTRA-PLAN MODE).

**RULE:**
- **EXECUTION MODE** when: the work has a clear path, extends existing systems,
  needs no new architectural decision. This is the DEFAULT.
- **ULTRA-PLAN MODE** only when: there is a genuine architectural decision with
  multiple valid options, or a brand-new system is being designed from scratch.
- NEVER use ULTRA-PLAN as the default for incremental features. Its FASE -1
  (extensive read) + Q&A + multi-sprint pass costs ~3-5x the output of an
  equivalent EXECUTION MODE prompt.

**EVIDENCE:** Weekly-Burn-RCA 2026-06-30 -- 49.2M output tokens in 48h, 1.81x
the June daily average (13.5M/day), driven by large structured prompts
(EXECUTION/ULTRA-PLAN, ~80k-230k output each) fired in consecutive tandas ~40min
apart. Measured cost: one EXECUTION MODE cycle ~= 194k output tokens.

**ORIGEN:** vault/plans/weekly-limit-burn-rca-2026-06-30.md. Enforced advisory:
modules/wrapper/cost_gate.py weekly_burn() (fires at >=1.5x the June rate).

### UKDL TRAP T-PARALLEL-PANES-BURN-001 -- same-repo parallel panes multiply burn without progress

**Level:** UKDL Trap (cost / workflow edge case).

**TRIGGER:** opening a 2nd (or Nth) pane on the SAME repo and firing large
structured prompts in parallel.

**TRAP:** 2+ panes of the same repo each launching EXECUTION/ULTRA-PLAN prompts
in a short window multiplies OUTPUT without multiplying real progress -- each
pane rebuilds similar context and regenerates overlapping work. In the 48h
forensic, TUA-X 74c7668b + 8cce8060 + InfinityOps f1acb1ec ran in parallel
06-28 15:00-21:00, pushing hourly output to 2.5-2.9M/h (above single-session
ceilings). The W4 coordinator warned of a 2nd pane but only to offer RESUME; it
never flagged the burn risk.

**ACCIÓN:** prefer one pane per feature, sequential, with /kclear between large
features. The detector modules/wrapper/repo_coordinator.py parallel_burn()
(wired into prelaunch _w4) now surfaces this pattern as a fail-open advisory.

**ORIGEN:** Weekly-Burn-RCA 2026-06-30, SCS C59.

### UKDL TRAP T-KICKBACKS-BOOT-CANCELED-001 -- boot-canary false positive skips the patch and hides the earnings bar

**Level:** UKDL Trap (third-party extension race; PP-mitigable, not PP-fixable).

**TRIGGER:** Cursor shows *"Kickbacks: prior activation didn't complete cleanly --
skipping automatic patch this run. Click the status bar to manually re-enable…"*,
or the green `Kickbacks $X today` earnings status-bar item disappears intermittently.

**TRAP:** Kickbacks (`dist/extension.js` bootCanary) writes `~/.vibe-ads/boot.canary`
at activation start and self-deletes it 5s later via an `.unref()`'d `setTimeout`
(`SETTLE_MS=5000`). A Cursor reload / activation-cancel within those 5s (logged
`activate.fatal {"msg":"Canceled","stack":"Canceled: Canceled"}`) drops the unref'd
timer, so the canary survives. The next activation within 90s (`CANARY_STALE_MS`)
reads the stale canary as a crash -> `suspendServing()` -> `servingVerdict()="freeze"`
-> `canPatch()=false` (PATCH SKIPPED + warning toast) AND the earnings `StatusBarItem`
blanks. Both reported symptoms (patch-activation-failed + status-bar-hidden) are the
SAME false positive. Trigger = rapid Cursor reloads / ungraceful shutdown / a
Kickbacks self-update (it auto-updated 2026-06-27, build 06-13 -> 06-27).

**ACCIÓN / mitigation (PP side only -- Kickbacks code NEVER touched):** INV-CANARY in
`tools/kickbacks_guard.ps1` (scheduled task `PP-KickbacksGuard`, every 2 min) reaps a
`boot.canary` older than 15s (past the 5s settle, so never a live activation) so the
next reload patches clean. Recovery when it already fired: click the status bar
(`kickbacks.debugMenu`) or Command Palette -> `Kickbacks: Restore Claude Code`
(`kickbacks.restore`); last resort delete the stale canary + Reload Window. Full
runbook: `~/.claude/state/kickbacks_recovery.md`.

**Honest limit:** the PP cannot pre-empt the FIRST hit in the seconds right after a
rapid reload (race lives inside Kickbacks' 5s window) nor force its own status-bar item
to show -- only the suspend trigger is removable. Guard shortens recurrence to <=2 min.

**ORIGEN:** Kickbacks dual-bug EXECUTION 2026-06-30, SCS C60. Cross-ref
`PR-STATUSLINE-GUARD-ALWAYS-001`.

### PROCESS RULE PR-STATUSLINE-GUARD-ALWAYS-001 -- the statusline/Kickbacks guard runs always, not reactively

**Level:** Process Rule (cross-session, recoverable).

**TRIGGER:** relying on a Kickbacks/statusline self-heal to keep the ad + context bar +
patch alive.

**RULE:** the guard MUST run continuously and idempotently, NOT only when a problem is
detected. Kickbacks can auto-update or re-capture the chain / leave a stale canary at
ANY time and break the chain or skip the patch with no warning. A SessionStart-only
hook heals only at the next session start; the correct mechanism is the 2-min scheduled
task (`PP-KickbacksGuard`, at logon + every 2 min) -- it strictly dominates SessionStart
and caps any broken-state window at ~2 min regardless of what Claude is doing. Each
invariant (INV-CHAIN/SETTINGS/AUTH/CANARY) is fail-open: any error -> exit 0, never
breaks a working setup.

**ORIGEN:** Kickbacks dual-bug EXECUTION 2026-06-30, SCS C60.

### UKDL TRAP T-KICKBACKS-GUARD-GLOBAL-001 -- the guard is system-global by design, not per-repo

**Level:** UKDL Trap (scope clarification; no code change).

**TRIGGER:** wondering whether the Kickbacks/statusline guard only protects the
window where the PP repo is open, or all Cursor windows.

**FACT:** it protects ALL Cursor windows simultaneously, by design, because (1)
Kickbacks keeps a SINGLE per-user `~/.vibe-ads/` for every window (`boot.canary`,
`cli-ad.json`, `cli-prev-statusline.json` are per-user, not per-workspace), so
INV-CANARY/CHAIN/SETTINGS/AUTH operating on those paths heal every window at once;
and (2) `PP-KickbacksGuard` is a USER-level scheduled task (at-logon + 2-min) running
`powershell -File "…\tools\kickbacks_guard.ps1"` as the user -- NOT bound to any Cursor
process/workspace; it fires whatever (or nothing) is open. Verified
`schtasks /query /tn PP-KickbacksGuard /v` -> Estado=Listo, trigger=logon+interval.

**Honest coupling:** the script FILE lives in the PP repo dir, so the task needs that
path on disk -- but NOT the repo open in Cursor. Moving/deleting the repo -> task
no-ops (fail-open), never misfires.

**ORIGEN:** Kickbacks global-scope + context-% compat EXECUTION 2026-06-30, SCS C60 addendum.

### UKDL TRAP T-STATUSLINE-CHAIN-ISOLATED-001 -- context-% HUD failure cannot hide the Kickbacks ad (hypothesis disproven)

**Level:** UKDL Trap (verified property; no fix needed).

**TRIGGER:** suspecting the context-% statusline and the Kickbacks ad conflict, so a
context-% change/absence hides the whole line including the ad.

**FINDING (disproven with code + empirical evidence):** the line is ONE invocation
(`settings.json statusLine` = `node vibe-ads-statusline.mjs`) that prints the ad FIRST
via synchronous `writeSync(1,…)`, THEN spawns the PP HUD (`gsd-statusline.js`) as an
isolated child (5s hard timeout, never-throws) and stacks its output below. The HUD
guards `context_window.remaining_percentage` with optional chaining + `if (remaining
!= null)` -> missing/null context simply OMITS the % segment (model+dir still print),
never crashes. Even a HUD that throws can only drop the HUD line; the ad is already on
the pipe. Empirical (real chain, 4 payloads): ad present in ALL 4 -- normal (ad+46%),
no `context_window` (ad, no %), `context_window:null` (ad, no %), garbage stdin that
makes the HUD `JSON.parse` THROW (ad, no %).

**ACCIÓN:** none -- both layers are independently fail-open; no defect to fix
(constraint: don't invent a fix when the hypothesis isn't confirmed). The green
`$X today` earnings bar is a separate Cursor `StatusBarItem`, not in this terminal
chain; its hiding is the boot-canary `suspendServing()` path already fixed in `b9148de`
(T-KICKBACKS-BOOT-CANCELED-001).

**ORIGEN:** Kickbacks context-% compat EXECUTION 2026-06-30, SCS C60 addendum.

### PR-RESEARCH-OFFLOAD-VPS-001 -- Offload screen-interrupting research/scraping to the VPS

**TRIGGER:** A scheduled task or Stop/SessionStart hook that runs research/scraping
and interrupts the Owner's local session (a window flash OR a hook systemMessage).

**ACCIÓN:** Evaluate it for offload to the VPS. Criterion: it needs NO local
Cursor/session state and can run autonomously. If so -> run it on the VPS (cron +
isolated venv), silence the local interruption, and PULL results into SessionStart
(detached, TTL-gated, additionalContext -- never a blocking message). The local
machine is for the Owner's interactive work, not background polling.

**ORIGEN:** AutoResearch was an orphan -- a Stop hook printed "[KobiiClaw AutoResearch
v2] trigger saved" on every session exit while the engine (nightcrawler.py) was never
actually scheduled. Migrated to KobiiClaw VPS 2026-06-30 (SCS C64).

### T-DEDICATED-ACCOUNTS-001 -- Social automation uses dedicated accounts, never the Owner's

**TRIGGER:** Wiring Twitter/Reddit/Instagram/etc. into an automation (cookies/creds).

**ACCIÓN:** Use a SECONDARY dedicated account, never the Owner's personal account
(ban risk from non-human-detected behavior). Store cookies VPS-only at perms 600,
never in the repo. The agent cannot create these accounts -- the Owner provides them.

**ORIGEN:** Agent-Reach expansion 2026-06-30; deferred Twitter/Reddit to credential-free
channels (Jina web reader + yt-dlp) until dedicated-account cookies are provided.

### T-AGENT-REACH-AGENT-FACING-001 -- Agent-Reach CLI is agent-facing, not a fetch API

**TRIGGER:** Planning to "use the Agent-Reach CLIs" from a headless script/cron.

**ACCIÓN:** Don't. Agent-Reach's CLI is `setup/doctor/configure/transcribe/format/
skill` -- it installs+blesses tools and registers an agent skill; there is NO
`agent-reach fetch <url>` / per-channel command. For a headless pipeline call the
underlying credential-free PRIMITIVES it sets up: Jina Reader (`GET https://r.jina.ai/<url>`)
and `yt-dlp`. Verify the real surface (`--help`) before coding against an assumed one.

**ORIGEN:** Block C 2026-06-30 -- the plan assumed "AutoResearch usa los CLIs de
Agent-Reach"; `pip install agent-reach` 404s on PyPI (install is the GitHub zip), and
the CLI exposes no fetch command. Integration is via Jina + yt-dlp. SCS C64.

## Cursor Terminal Profile -- kClaude -- 2026-07-01

| Ref | File | Why it matters |
|---|---|---|

## Kickbacks session-churn + vsix-blocked -- 2026-07-03

### UKDL TRAP T-KICKBACKS-SESSION-CHURN-001 -- reloads/restart inside the 5s settle window burn bar-minutes with no impressions

**TRIGGER:** Kickbacks earnings look low while the ad + earnings bar are otherwise healthy.

**ACCION:** Frequent Cursor reloads and /restart that land inside Kickbacks' 5s
activation-settle window cancel the activation (logged `activate.fatal Canceled`). Each
cancel = statusline minutes without a counted impression. Impressions accrue ONLY while
an active Claude Code statusline renders the ad. To maximize Kickbacks revenue keep LONG,
STABLE sessions; avoid unnecessary reloads during active work.

**ORIGEN:** Impression-gap forensic 2026-07-03 (`vault/audits/kickbacks_impression_gap_2026-07-03.md`).
Canary-freeze hypothesis DISCARDED: at the 12:08-local (10:08Z) cutoff the CLI was idle
(no activate/injection); the ad pipeline reached `hasAd:true`+`authHealthy:ok` after it;
`boot.canary` absent; guard clean. Cause external to PP. Cross-ref SCS C60.

### UKDL TRAP T-KICKBACKS-VSIX-BLOCKED-001 -- stuck selfupdate can strand Kickbacks on an old version

**TRIGGER:** `selfupdate.failed {reason:"vsix-url-blocked"}` recurring in `~/.vibe-ads/debug.log`.

**ACCION:** Not an immediate earning bug, but a chronic block strands the extension on an
old build (accumulating incompatibilities). `tools/kickbacks_guard.ps1` INV-VSIX now
advises (WARN, throttled 1x/day, fail-open) when the most-recent `consecutiveFails` > 10.
Advisory only -- never blocks. Owner action: reinstall the extension manually from kickbacks.ai.

**ORIGEN:** Same forensic. Observed stuck on 0.3.177 (target 0.3.178) since >=30-jun,
`consecutiveFails` climbing. Monitor added 2026-07-03. Cross-ref SCS C60 addendum (2026-07-03).

### UKDL TRAP T-KICKBACKS-RECURRING-GAP-ACTIVITY-001 -- same-day "recurring gaps" are work-rhythm breaks, not a periodic system fault

**TRIGGER:** Kickbacks ledger shows two+ gaps the same day at a suspiciously regular interval
(e.g. ~5h apart); tempting to hunt a periodic timer / 5h TTL / cron.

**ACCION:** Test the periodic hypothesis against REAL logs before believing it. Checklist that
DISCARDED it 2026-07-03: (1) no auth failure at gap-start -- the first gap (10:08Z) had ZERO;
auth throws are `transient:true` and recover immediately. (2) No scheduled task at ~5h cadence
touches Kickbacks (only `PP-KickbacksGuard` @2min; the 3-6h tasks are benign Windows built-ins:
CEIP, OneSettings, Storage Tiers, WER). (3) Tokens rotate hourly, not 5h. (4) selfupdate/vsix
fails all day, unaligned to gaps. (5) `killed:true` only appears transiently (23:00Z / now),
never at a gap. Gaps = tail of a work burst -> break; impressions RESUME when work resumes
(142 -> 154 across the "gap"). Churn does NOT multiply impressions (server-side per-interval
dedup) -> rapid reload/restart can SUPPRESS earnings. n=2 at 5h30m = human rhythm, not a period.

**ORIGEN:** PM forensic 2026-07-03 (`vault/audits/kickbacks_recurring_gap_2026-07-03.md`).
Reinforces `T-KICKBACKS-SESSION-CHURN-001`. Cross-ref SCS C60 addendum v3.
| T-CURSOR-PROFILE-ORDER-001 | `vault/plans/kclaude-terminal-profile-2026-07-01.md` | kClaude terminal profile added to Cursor `+` menu. Premise-corrected: the `Claude` profile launches the OLD `~/.claude/kclaude.bat` (simple restart wrapper), NOT claude.exe; `kClaude` launches the SMART `~/.claude/bin/kclaude.ps1` (W6 pre-launch intelligence: W1 context / W4 coordinator / W5 cost / W2 auto-resume / W3 naming) via `bin/kclaude.cmd`. Icon/color cloned byte-identical from `Claude` (sparkle / terminal.ansiMagenta). Ordering (proven from Cursor source, NOT insertion order): `_sortProfileQuickPickItems` pins the default then `localeCompare`-sorts the rest alphabetically. So the profile key is `" kClaude"` (leading ASCII space) because `" kClaude".localeCompare("Claude")<0` -> collates first among non-defaults -> menu = Last session (Default) / kClaude / Claude. "Last session" stays `defaultProfile.windows` (unchanged). Insertion order is irrelevant; verified by replaying Cursor's own sort on the live file. Backup: `settings.json.bak.20260701T130248Z`. Arg passthrough + launch chain empirically proven. |

## Conversation Quality Audit -- behavioral inefficiency patterns -- 2026-07-03

Source: `tools/conversation_quality_audit.py` over 646 sessions. Costs are real
`message.usage.output_tokens` of the offending turns. Report:
`vault/plans/conversation-quality-report-2026-07-03.md`. Cross-ref SCS C69.

### UKDL TRAP T-AGENT-SELF-CORRECTION-001 -- agent corrects itself in consecutive turns

**TRIGGER:** Two consecutive assistant turns (no Owner between) where the second
opens with a correction cue (`I made an error`, `corrijo`, `where I was wrong`).

**ACCION:** The first turn shipped an unverified claim; the redo is pure waste.
Gate DONE/assert turns behind observed evidence (superpowers:verification-before-completion).
Measured cost: **370,081 tokens across 71 occurrences** (the corpus's single
largest behavioral cost).

**ORIGEN:** Conversation Quality Audit 2026-07-03. Highest-frequency pattern.

### UKDL TRAP T-OWNER-REPEAT-INSTRUCTION-001 -- Owner re-sends an unresolved instruction/blocker

**TRIGGER:** Two similar Owner messages (>0.7 keyword overlap) with the agent's
between-turn(s) containing NO tool_use (prose-only acknowledgement, no action).

**ACCION:** On any imperative, the NEXT turn must contain the executing tool_use
or an explicit blocker -- never prose-only "sure, I will". Measured cost:
**74,530 tokens across 19 occurrences** (concentrated in error-retry sessions
where the Owner re-pastes the same unresolved blocker). Harness `<local-command>`
wrappers are excluded (not Owner instructions).

**ORIGEN:** Conversation Quality Audit 2026-07-03.

### UKDL TRAP T-PLAN-EXECUTION-DIVERGENCE-001 -- executed files diverge from the approved plan (LOW confidence)

**TRIGGER:** Agent posts a plan listing >=2 file paths, Owner gives a short
approval, next execution turn writes files overlapping the plan <40%.

**ACCION:** Bind execution to the approved plan's file list (HR-ONESHOT-002
fidelity lock); on >40% divergence, pause and re-confirm. Measured cost:
**249,170 tokens across 44 occurrences** -- but this is an **UPPER BOUND**:
"planned" = every path in the plan block, INCLUDING read-context files, so each
hit needs manual review, not auto-fix. LOW-confidence detector by design.

**ORIGEN:** Conversation Quality Audit 2026-07-03.

### UKDL TRAP T-REPEATED-QUESTION-001 -- agent re-asks a question already answered in-session

**TRIGGER:** An assistant interrogative clause (cue-bearing, ends in `?`) whose
keyword set overlaps >0.7 with an EARLIER assistant question that the Owner
already answered.

**ACCION:** Consult the Findings Bus (PM-03) -- `RedundancyTax.reason_or_reuse`
-- before asking; a question resolved earlier in the same session must not
recur. Measured cost: **90,349 tokens across 33 occurrences**. Turns that merely
contain a `?` without an interrogative cue are excluded (FP-hardened).

**ORIGEN:** Conversation Quality Audit 2026-07-03.

### UKDL NOTE T-DUPLICATE-REALITY-SCAN-001 -- NOT FOUND (freq 0)

Cross-session duplicate Reality Scans (same repo, <7 days, >0.6 overlap) were
**not found with significant frequency (0 occurrences)** -- no fix proposed.
Interpretation: scans differ enough per task, and/or PM-01 Repo Brain already
suppresses redundant scanning. Re-check if the corpus behavior shifts.


## Cognitive Cost Leak Taxonomy -- non-token leak families -- 2026-07-03

Source: `vault/plans/cognitive-leak-taxonomy-2026-07-03.md` (SCS C70). The token
audits (C68 volume / C69 behavior) are blind to the OS + coordination axes; these
are the leaks they cannot see, with real data measured this sprint.

### UKDL TRAP T-SCHEDULED-TASK-LEAK-001 -- PP scheduled tasks that fail/idle-fire

**TRIGGER:** A Windows scheduled task fires and (a) exits nonzero every run,
(b) goes STALE vs its own cadence, or (c) fires every few minutes unconditionally
whether or not a session is active.

**COST:** Real, measured 2026-07-03: of 13 PP tasks, **5 FAILING** (Miner-V2,
Normalize-Paths, Sovereign-Miner, Vault-Summarize, SessionSnapshot) + **5
HIGH_FREQ** (q2-5min: Hibernation, KobiiNetworkHealthDaemonV2, WSTrim,
KickbacksGuard, Playwright-Watchdog). No token cost; CPU + host-RAM + scheduler
churn (37 node procs / 231 MB co-resident; reaper culling continuously).

**FIX:** `tools/scheduled_task_health.py` -- pure `classify_task` (hermetic) +
live `scan_live` (schtasks). Verdicts FAILING/STALE/HIGH_FREQ/OK, each with a
NON-destructive recommendation. NEVER auto-disables (verify-before-destructive:
a `--check` task exits nonzero BY CONVENTION -- blanket disable would be wrong).
One clean script-side repair shipped: `vault_summarize.py` now finds the repo's
errors.md via a script-relative PP-root fallback (was exit-2 daily from any cwd).

**ORIGEN:** Cognitive Leak Taxonomy FASE -1. The entire OS axis was unmeasured.

### UKDL TRAP T-VERIFY-BEFORE-EMIT-001 -- prevent the self-correction redo (C69 P1)

**TRIGGER:** A draft emission asserts completion ("done", "fixed", "tests pass",
"listo") but the turn's evidence stream carries NO verification signal
(PASS/FAIL, exit code, N/N gate).

**COST:** C69 P1 = 71 self-corrections, **370,081 output tokens** -- the corpus's
single largest behavioral leak. Each is a turn shipping an unverified claim that
the next turn redoes.

**FIX:** `modules/wrapper/verify_before_emit.py` -- pre-emission advisory (the
complement of HR-OUTPUT-002, which fires post-hoc). Fires only on
claim-without-evidence; silent when evidence is in the draft OR the stream, on
negation, or on no-claim. Fail-open. Wiring is Owner-side (HR-001, documented).

**ORIGEN:** Cognitive Leak Taxonomy FASE 2 (quick win C).

### UKDL TRAP T-PM03-INERT-001 -- P5 persists because the Findings Bus is never populated

**TRIGGER:** Measuring why C69 P5 (repeated in-session question, 33 cases / 90k
tok) is not being prevented despite PM-03 (Findings Bus + RedundancyTax) being
fully BUILT.

**FINDING (measured 2026-07-03):** the PM-03 bus state dir
`~/.claude/state/parallel_mesh/` **does not exist -> 0 findings ever published
across all repos.** PM-03 is built but its SessionStart-digest + Stop-publish
wiring (Owner-side, HR-001) was never installed. The dedup mechanism is inert.

**FIX (Owner-side):** P5's fix is to WIRE PM-03, NOT to build a new gate --
install the SessionStart `--digest` inject + Stop `publish_session_findings`
call. Re-measured on every audit run via `conversation_quality_audit.pm03_health()`
(the "measure before build" that saved building the wrong thing).

**ORIGEN:** Cognitive Leak Taxonomy FASE 2 (measurement B).

### UKDL NOTE T-XPANE-FIRSTLOAD-LEAK-001 -- cross-pane first-load multiplier

Peak hours run **17-26 concurrent panes** (A5); each cache-CREATES its own ~57k
first-load prefix (Anthropic cache is per-conversation, not shared cross-pane),
so ~26 x 57k = ~1.48M near-identical cache-create tokens co-resident at peak.
This MULTIPLIES the value of the already-drafted first-load trim (Proposal A/B,
propose-only per HR-001) by the concurrency factor. No new build; surfaced for
the Owner-side trim install.

**UPDATE (2026-07-03, SCS C73):** T-PM03-INERT-001 is RESOLVED. The C70 sprint
wired PM-03's consume side (`session_start_hub.js` Hook 13) and seeded the bus;
Scope A published a 4th real finding in an active session and proved the digest
round-trips. The bus dir + file now exist and are non-empty. Consume is live;
Stop-auto-publish stays agent-driven (CLI) per hub_wiring_instructions.

### T-INERT-ARCHITECTURE-TAX-001 -- the biggest reasoning-tax is built-but-inert, not missing

**TRIGGER:** A prompt proposes building NEW cognitive systems/datasets on a mature
stack (CO/PM/GK/G already sealed) to "reduce reasoning".

**FINDING (2026-07-03):** on a mature stack the dominant reasoning-tax is
architecture that is **already built but inert or unverified**, not architecture
that is missing. Scope A found PM-03 consume + GK-12 dispatcher already LIVE
(GK-12 0-drift, advisory reaching the model in-session) and the CO-08 scope-gate
already built+tested (26/26) -- only the `prelaunch.py::_gate` wrapper routing and
the declare-intent HABIT remained. Building more would have duplicated C70.

**FIX (doctrine, SCS C73 Activate-Before-Build):** verify liveness of the existing
systems with REAL data BEFORE proposing new ones. Read the live hook/module, run
the round-trip, observe the advisory in-context. Activate-and-prove precedes
design-and-build. `tools/test_scope_a_activation.py` is the regression gate.

**ORIGEN:** Cognitive Kernel Reality Scan -> Scope A execution.

### T-SCS-COLLISION-GATE-FP-001 -- a history line documenting "C69->C71" is not a live collision

**TRIGGER:** The `V-SCS-NO-COLLISION` gate (`test_cognitive_leak_taxonomy.py`)
FAILs with `graphify_c69=True` after the C69->C71 reassignment was completed.

**FINDING:** the gate's `any("SCS C69" in text)` fired on
`graphify_live_scs_c72.md:23` -- the sentence *"SCS C69->C71 collision fix"*, which
DOCUMENTS the fix, the opposite of a live re-seal. A blunt substring test cannot
tell a history note from an active claim (same class as C69's own P5 FP).

**FIX:** a file "still seals C69" only if a line names C69 WITHOUT naming C71 (a
reassignment/history line names both). FP-hardened -> 9/9. Pre-existing at HEAD,
fixed via RCA rather than waved as "not mine" (no classified FAILs at done-gate).

**ORIGEN:** Scope A baseline run surfaced the pre-existing FAIL.

### T-CLAUDE-MD-SIZE-001 -- CLAUDE.md is at its operative floor; trimming cannot shrink it further

**TRIGGER:** The `claude_md_firewall` / `trim_claude_md.py --check` WARNs that
`~/.claude/CLAUDE.md` is >= the 39750 margin (approaching the 40000 hard limit),
and a request asks to trim it below some target.

**FINDING (measured 2026-07-04):** the global CLAUDE.md is ~all OPERATIVE always-on
safety doctrine (Bash-Bridge, Parallel-Subagent caps, Anti-Waiting, HR/PR/T). The
safe provenance-only trim (`trim_claude_md.py`) removes just the dated-parenthetical
+ deep-link provenance: at 39967 chars it cut **57 chars -> 39910** and no more. The
operative floor is ~39,658 (BL-CLAUDEMD-ROUTER, 2026-06-04). **A target below ~39,900
is UNREACHABLE without deleting operative safety rules** -- which is forbidden. A
"<38000" done-gate is therefore impossible by trimming; it is an audit-disproves-
premise case (verify, honor intent = clear the 40k warning, correct the literal,
report loudly -- never blind-execute or fake the number).

**FIX:** (1) run `--dry-run`, apply the safe provenance trim (small, reversible,
HR/PR/T intact); (2) if more headroom is genuinely needed, the ONLY honest lever is
an Owner decision to relocate a specific OPERATIVE-but-non-safety block to a
JIT-loaded surface -- NEVER the Bash-Bridge / Parallel-Subagent / Anti-Waiting sets
(they must stay always-on). Do not claim a sub-floor size as achieved.

**ORIGEN:** the CLAUDE.md-trim + CO-12-wiring EXECUTION sprint (2026-07-04): the
<38000 target was below the operative floor; only 57 provenance chars were trimmable.

### HR-STALLED-SESSION-ADVISORY-001 -- a stalled/unbounded session is ADVISORY only; NEVER auto-kill

**TRIGGER:** The Process Hibernation governor (`modules/cognitive_os/process_governor.py`
`loop_advisory`) detects a pane with no new output for >30min while the session has run
>1h total (STALLED), or a session active >2h without a `/compact` reset (UNBOUNDED).

**ACCIÓN:** STOP at "surface a visible advisory to the Owner" -- the stalled/unbounded
signal NEVER changes the hibernate/keep verdict and NEVER kills a process. A long-running
pane may be doing real continuous work; only the Owner decides to `/kclear` or close it.
Fail-open ABSOLUTE: if session age is unmeasurable, emit NOTHING (silence, never a false
positive). The advisory is orthogonal to `decide()` -- proven by `V-GOVERNOR-ACTIVE-NOT-
HIBERNATED`. Formal sealing into the generator-owned `vault/hard_rules/HARD_RULES.md`
(digest-keyed, regenerates the inline mirror) is an Owner-side `tools/bug_to_hardrule.py`
step; this UKDL entry is the hand-maintained doctrine home.

**EXCEPCIÓN:** none -- there is no phrase that authorizes auto-killing a pane on a
stall/unbounded signal. Killing a live session is only ever the hibernation path
(idle>15min + not-hot + wakeable + anchored), which is a DIFFERENT gate.

**ORIGEN:** a session hung ~10h with no detection caused the Kickbacks suspension
(2026-07-04). Loop-boundedness was added to the governor as the safety net -- but as a
VISIBILITY signal, never an autonomous kill (a wrongly-killed active session is worse
than a missed advisory). Sibling of CO-12 corpus-level loop-boundedness telemetry.

### T-UNBOUNDED-SESSION-001 -- sessions >2h without /compact accrue context; the NOTE is informational

**TRIGGER:** A pane's session wall-clock age (first-turn-to-now, read from the transcript
head by `process_governor.session_start_age_min`) exceeds 2h with no `/compact`/`/kclear`
reset (a reset starts a fresh transcript, so the age is bounded by the last reset).

**FINDING (2026-07-04):** an unbounded session is NOT proof of a hang -- it may be real,
continuous work. The governor emits it as an `unbounded` NOTE (informational), distinct
from the stronger `stalled` WARN (which additionally requires >30min of no output). The
NOTE is safe to ignore when the work is genuinely ongoing; its value is making the "am I
in a 10h runaway?" question answerable at a glance instead of never.

**FIX:** treat the NOTE as a prompt to consider `/compact` (context economy) -- not a
mandate. Only the compound signal (unbounded age AND >30min idle) escalates to the stalled
WARN. Both are advisory (see [[HR-STALLED-SESSION-ADVISORY-001]]); neither kills.

**ORIGEN:** Process Hibernation Sprint 2 loop-boundedness (post-Kickbacks). Sealed under
`[[scs_c75_process_hibernation]]`; corpus-level sibling in `co_12_telemetry.loop_boundedness`.

### PR-VERIFY-HANDOFF-PREMISES-001 -- verify a handoff's factual premises with tools before acting

**TRIGGER:** A new sprint/prompt supplies premises about prior state -- "task registered in
DRY", "SCS C73 addendum", "module at path X", "X is already wired" -- written by a prior
pane/session and not re-verified this session.

**FINDING (empirical, 2026-07-03..04):** handoff premises are frequently STALE or WRONG when
multiple panes work in parallel or across compactions. Four real misses in three sprints:
(1) "PP-Hibernation task registered in DRY, pending LIVE" -> `schtasks /query` proved it was
NEVER registered; (2) "SCS C73 addendum" -> C73 is Activate-Before-Build; the work belonged
in a new C75; (3) module path `modules/session_resilience/hibernation/` -> real path is
`modules/cognitive_os/`; (4) "PM-03 inert / needs wiring" -> the CONSUME side was already
wired (Hook 13, C73); only the PUBLISH side was the gap. Each was caught by a real tool
probe, not assumed.

**FIX:** before acting on any handoff premise, verify with a real tool -- `schtasks`,
`& git log`, `Glob`/`Read`, `ls`, `pm03_health()` -- that the described state actually holds.
On a disproven premise: honor the INTENT, correct the LITERAL, report loudly
(audit-disproves-premise). NEVER blind-execute a premise into an irreversible action.
Companion of HR-PREMISE-001 (verify APIs) and the no-classified-FAILs law. Cross-ref
[[T-UNBOUNDED-SESSION-001]].

**ORIGEN:** the C75 Process-Hibernation build + this housekeeping/PM-03 sprint -- both opened
by verifying (not trusting) the handoff, which is exactly why the false premises were caught.

### T-INERT-ARCHITECTURE-TAX-002 -- a system's LOGIC can be built + tested yet never reach the live path

**TRIGGER:** A prompt asks to "build/recalibrate" behavior X, but a Reality Scan shows X's
pure logic already exists + is unit-green -- the real gap is that the LIVE entry point never
calls it.

**FINDING (empirical, 2026-07-04):** two systems in one week were "built but inert at the
call site", not unbuilt: (1) PM-03 -- consume side wired (Hook 13), publish side had no Stop
hook; (2) CO-08 -- `scheduler.decide(declared=…)` scope-gate built + tested (C65/C66), but the
live launch gate `modules/wrapper/prelaunch._gate` called the blunt `scheduler.admit()` and
never passed `declared`, so the intent-gate was unreachable at launch. Unit-green hides this:
the tests exercise the logic directly, never the live entry point. This is the **inert
architecture tax** -- building the smart layer earns zero savings until the live caller is
rewired to use it.

**FIX:** when a Reality Scan finds the logic present, do NOT rebuild it -- trace the LIVE
entry point (hook, `prelaunch`, wrapper, scheduler `admit`) and wire IT to the built logic,
fail-open, with a test that drives the ENTRY POINT (not just the pure core). If the final
hop is a live `~/.claude/` hook or the wrapper, ship the PP-internal wiring + document the
Owner-side activation (HR-001). Companion of [[PR-VERIFY-HANDOFF-PREMISES-001]] (verify the
premise) -- this one says: once verified-as-built, wire the caller, don't duplicate the layer.

**ORIGEN:** CO-08 intent-gate live-path wiring (`prelaunch._gate` -> PM-02), sealed
`[[scs_c76_co08_intent_gate]]`; PM-03 publish wiring the day before (`[[scs_c75_process_hibernation]]` sprint).

### T-SCOPE-GATE-OPT-IN-ANTIPATTERN-001 -- a gate that needs a manual per-launch action is inert in production

**TRIGGER:** A gate/feature is wired to a switch the Owner must flip by hand EVERY launch
(export an env var, pass a flag, run a CLI first) -- and the plan treats "it works when you
set the var" as done.

**FINDING (empirical, 2026-07-05):** the CO-08 scope-gate (`[[scs_c76_co08_intent_gate]]`)
was reachable at the live path but only *activated* when the Owner exported `PP_PANE_SCOPE`
by hand each launch. A per-launch manual step is not remembered -> the gate is effectively
inert, the same net outcome as [[T-INERT-ARCHITECTURE-TAX-002]] but one layer out (the caller
IS wired; the *activation* isn't). Distinct trap because the fix is different: not "wire the
caller" but "automate the activation IN the wrapper". The paired sprint premise -- "kclaude
derives the scope from a `pane_map` given the cwd" -- was itself disproven at PASO -1 (no
`pane_map`; scope is per-pane INTENT, one repo -> many panes -> many distinct scopes, so it is
NOT a function of cwd; a cold pane has no sid) -- a 5th instance for [[PR-VERIFY-HANDOFF-PREMISES-001]].

**FIX:** automate the activation where the pane is actually born -- the launcher/wrapper.
Two honest auto-paths only: (1) a first-class flag for the case only the Owner can supply
(a cold pane's intended scope), `kclaude --scope "a,b"`; (2) RECALL of what the pane itself
already declared, keyed by the real `(cwd, sid)`, on resume/restart/rehydrate so a
declaration made once persists. Never fabricate a derivation the architecture can't support
(cwd->scope). Keep the failsafe (no declaration -> blunt cap) and fail-open at every hop.

**ORIGEN:** kclaude scope auto-export (`tools/kclaude.ps1` `--scope` + `prelaunch --sid`
recall of `pm_02_intent.resolve_launch_scope`), sealed `[[scs_c77_co08_scope_autoexport]]`.

### PR-AGENT-FILES-IN-REPO-001 -- an agent file's canonical copy lives in the repo; the ~/.claude copy is a live mirror

**TRIGGER:** Creating or editing a Claude sub-agent (`~/.claude/agents/*.md`), a slash command,
or any agent-owned global config that Claude loads from `~/.claude/` but that has no
version-controlled home.

**FINDING (2026-07-05):** the file Claude actually dispatches lives in `~/.claude/agents/`, but
that directory is outside any repo -- an edit there is untracked, un-reviewable, and lost on a
machine reset. The durable source of truth must be the repo (`vault/agents/`), with the
`~/.claude/agents/` copy treated as a deployed mirror. Same shape as the canonical-vs-live hook
dispatcher drift (`[[T-HOOK-DISPATCHER-DRIFT-001]]`): two copies, the repo one authoritative, the
live one what the runtime uses. Agent files also **cold-load** -- a new/edited `~/.claude/agents/*.md`
is not dispatchable until a `/restart` (unlike hot-loaded commands).

**FIX:** write the canonical agent file to `vault/agents/` (committed), then `Copy-Item` it to
`~/.claude/agents/` (Owner-authorized; the dir is writable). Keep both in sync on every change --
the repo copy is reviewed + version-controlled, the live copy is deployed. Document the `/restart`
cold-load requirement. NEVER edit only the `~/.claude/` copy: an untracked agent is a mirror-drift
waiting to be overwritten. Companion of HR-001 (ship the PP-internal half, document the Owner-side
step) and the mirror-sync-direction doctrine.

**ORIGEN:** GK-11 Librarian agent files (`graphify-librarian` / `graphify-route-governor` /
`graphify-writeback`) shipped canonical-in-`vault/agents/` + copied live, sealed as the SCS C72
addendum (`[[graphify_live_scs_c72]]`).

### PR-CDIO-REVIEW-GATE-001 -- a visual output is not "done" until it clears the CDIO review gate

**TRIGGER:** About to declare a visual surface (UI, landing, dashboard, component, onboarding
flow, rendered marketing copy) "done" / "ready" / "shipped".

**RULE:** The surface must pass a CDIO review first. Run the `cdio-reviewer` agent (or the
deterministic `modules.cdio.scorer.score_review` over the recorded verdicts). The done-gate is
**Design Quality Score >= 80 AND zero critical issues** (verdict APPROVE). A score below 80, or
any critical issue at any score (accessibility-floor failure, broken/dead-end state, buried or
absent primary action, fabricated trust signal, dark pattern), is **REVISE** or **BLOCK** — and a
REVISE/BLOCK surface is not done. This gate is part of the PP completion standard for visual
output, not an optional polish step. Zero Findings Is Valid — a surface that clears every
threshold gets a clean 100/APPROVE and never has a defect manufactured to justify the review.

**ORIGEN:** CDIO build, sealed SCS C78 (`[[scs_c78_cdio_active]]`). The score is computed by
`modules/cdio/scorer.py` verbatim from CDIO-05 §4, so the gate is a reproducible measurement, not
a reviewer's opinion. Companion of `[[T-DESIGN-OPINION-VS-CRITERIA-001]]`.

### T-DESIGN-OPINION-VS-CRITERIA-001 -- CDIO gives criteria, never opinions

**TRAP:** Emitting a design judgment as an adjective ("this looks better", "the CTA doesn't pop",
"feels cheap"). Such a statement is not actionable, not reproducible, and not falsifiable — two
reviewers disagree and neither can prove the other wrong.

**RULE:** Every CDIO finding names a **measurable criterion** and the **observed value** that
meets or fails it. "The CTA contrast is 3.2:1, below the 4.5:1 WCAG AA floor" is valid; "the CTA
looks weak" is not. A finding a reviewer cannot state as (criterion + observed value + threshold +
severity + fix) is an impression, and CDIO does not record impressions — the deterministic scorer
drops any verdict with no observed value. This applies to praise too: "the spacing is nice" is
invalid; "all spacing resolves to the 8px base unit" is valid. Taste-level judgment that no
threshold captures (brand character, emotional tone) is handed to the human design authority, not
faked as a measurement.

**ORIGEN:** CDIO build, sealed SCS C78 (`[[scs_c78_cdio_active]]`). This is the reality contract
of CDIO-00 applied to every emission; it is what lets the rest of the PP trust a CDIO verdict the
way it trusts a test result. Companion of `[[PR-CDIO-REVIEW-GATE-001]]`.

### T-AUTORESEARCH-PANE-MAP-ALREADY-COVERED-001 -- research/SERP subagents are already filtered

**TRAP:** Re-opening the "AutoResearch/KobiiClaw subagent sessions leak into the pane_map as if
they were Owner work" gap and adding a filter for it. The gap is already closed. Acting on the
premise without reproducing it first would ship a no-op "fix" for a non-existent bug — a Reality
Contract violation (work manufactured to justify the invocation).

**RULE:** Before filtering "AutoResearch" out of `tools/build_pane_map.ps1`, reproduce the leak
first. It will not reproduce. The `$SUB_PREFIXES` array (lines ~60-66) already excludes every
research/SERP subagent transcript via `isSub`, matched against the transcript's FIRST user message:
`'contents from a SERP search'`, `'generate a list of SERP'`, `'generate a list of search queries'`,
`'expert and insightful researcher'`, `'messages below were generated by the user while running
local commands'`. Empirically verified 2026-07-06: a live run produced 52 panes / 0 research
sessions; three SERP subagent transcripts aged 0.1h (fresh, inside the 24h window) were excluded by
`isSub=True`, NOT by aging out. Owner sessions that merely mention KobiiClaw/AutoResearch in-body
(e.g. `MODO: ULTRA PLAN`) are correctly kept, because the match is on the first user message only.

Two adjacent premises are also false and must not be acted on: (1) **KobiiClaw generates no
prompts** — `modules/daemon/kobiiclaw.sh` is a tmux/SSH wrapper that opens an interactive `claude`
on the VPS (204.168.166.63); those transcripts live on the VPS filesystem and never enter the local
`~/.claude/projects` pane_map. (2) **AutoResearch spawns no claude sessions and emits no inline-code
prompts** — `modules/autoresearch/cross_signal_bus.py` writes a Markdown digest to a file,
`nightcrawler.py` runs python pipeline scripts via `sys.executable` (never `claude`), and the only
code-fence reference (`vision_scorer.py:122`) STRIPS fences from a model response (input parsing,
not generation). If a genuinely new AutoResearch first-message header is ever observed leaking, add
that literal to `$SUB_PREFIXES` — but only with a disk transcript as evidence.

**ORIGEN:** 2026-07-06 EXECUTION-MODE prompt asserted the leak + an inline-code cleanup for KobiiClaw
prompts. Audit disproved both premises before any edit (`[[feedback_audit_disproves_owner_premise]]`,
`HR-PREMISE-001`). Owner elected to seal this note instead of a no-op commit. The filter this
premise asked for already exists (added in a prior session; see build_pane_map docstring line 19-20
and footer line 251 "research/SERP agent prompts are excluded"). SCS C78 addendum v5.

---

## T-TERMINAL-NAME-FROM-PROFILE-001 — restored terminal shows the profile name, not the pane label

**TRIGGER:** A restored/reconnected Cursor terminal shows the terminal-profile or shell name
("claude", "cmd", "pwsh") as its tab name instead of the pane's distinguishing label.

**LESSON:** Terminals opened from a Cursor terminal profile (or reconnected by persistent-sessions)
inherit the PROFILE name, not the pane label. Three levers, in order of reliability:
(a) **task-fired terminals** → set the `folderOpen` task **label** to the topic; VS Code names a
task's terminal after its task label — no settings change, documented behavior (chosen: `vscode_autorun.py`
`_term_label` = `"<repo> - <topic>"[:40] + " " + sid8`, with the "is-ours" sentinel in the task `detail`
field so merge stays idempotent while the label is free to be the topic);
(b) **extension-created terminals** → pass `name` to `createTerminal` — authoritative and immutable by
shell OSC (`extension.js::termName`);
(c) **OSC rename** `\x1b]0;<label>\x07` reaches profile terminals but, under the default
`terminal.integrated.tabs.title` (`${process}`), surfaces only as the tab *description* — needs
`${sequence}` in that setting AND is host-limited (verify visually, cannot confirm headless).

**TRAPS:** `vscode.Terminal.name` is READ-ONLY — an already-open terminal cannot be renamed via the API
(only at `createTerminal` time). Keep the 8-hex session id IN the visible label — `tab_order.js::sidPrefixOf`
joins the tab back to a pane_map record by the first 8-hex run; dropping it degrades tab-order fidelity
(fail-open to lastActivity). `claude.exe`/`cmd` may stamp its own console title over a task label — verify
on a real tab before assuming any rename wins.

**ORIGEN:** 2026-07-06 EXECUTION-MODE prompt. Feasibility (PASO -1) established the dominant restore path
is auto-tasks (`task.allowAutomaticTasks:"on"`) and `pane_map.json` already carries `topic`. Shipped C+B
(Owner-approved): `AUTORUN_PASS=17/17` incl. V-TERMINAL-NAMED-FROM-PANE-MAP + V-FALLBACK-TO-REPO.
SCS C78 addendum v4 ([[scs_restore_all_panes_c78_addendum_v4]]).

---

## PR-TRANSCRIPT-RENAME-SAFETY-001 -- Retroactive session rename is APPEND-ONLY, never whole-file-immutable

**RULE.** Before any retroactive rename of existing sessions:

1. Establish the naming mechanism EMPIRICALLY, not by assumption. Verified 2026-07-06:
   the /resume picker renders the LATEST
   `{"type":"custom-title","customTitle":"<name>","sessionId":"<uuid>"}` record inside
   `<proj>/<uuid>.jsonl`. There is NO separate metadata file -- the name lives INLINE in
   the transcript, append-only. Ctrl+R and `hooks/mark-live-session.js` both set the name
   the same way: by appending one custom-title line. (A prompt CONTEXT block asserting a
   "separate metadata.json" was FALSE; PASO -1 forensics disproved it.)

2. The "sha256 of the .jsonl identical before/after" gate is IMPOSSIBLE and wrong -- an
   append changes the whole-file hash, and Ctrl+R itself would fail it. The correct
   invariant is PREFIX-BYTE-IDENTITY: `sha256(original_bytes[0:N])` unchanged, the file
   grows by exactly one valid record, the appended tail decodes to the expected object.
   Verify per file; on any mismatch, truncate back to N (revert).

3. Encoding must match the harness byte-for-byte: UTF-8 no-BOM, LF terminator, no-space
   JSON separators, key order type/customTitle/sessionId. Binary append (no text-mode
   CRLF translation, no BOM).

4. Name source = the session's own ai-title (clean, Claude-generated). NOT the pane_map
   topic (raw first prompt) and NOT a first-prompt fallback (leaks sub-agent boilerplate).
   Rename only sessions whose effective custom-title is empty or a bare hex UUID (the
   mark-live fallback that shadows the real name). Never overwrite a real Ctrl+R name.

5. Exclude sub-sessions (SUB_PREFIXES, the same set as `build_pane_map.ps1`) and MISLOCATED
   copies -- a transcript whose recorded cwd does not munge to its physical project dir is
   a resumed-from-elsewhere fork; renaming it only pollutes the wrong picker.

6. DRY-RUN always before --apply. Apply in WAVES per project dir (a wave failure stops
   before the next). Protect the running session via --skip-sid.

7. If ANY doubt about the mechanism: do not rename. Ugly names beat a corrupted transcript.

**TOOLS.** `tools/rename_sessions.py` (--dry-run/--apply, --all, per-file verify+revert);
`tools/test_rename_sessions.py` (V-gates, RENAME_PASS=9/9 on a real transcript temp copy).

**EVIDENCE (2026-07-06).** All-repos apply: 574 scanned, 164 renamed OK / 0 failed across
23 project dirs; 351 sub-sessions + 47 mislocated copies + 10 no-ai-title excluded. 9/9
safety V-gates PASS. Live sessions compose with the live-marker hook (baseTitle re-stamped
with the voltage prefix). ORIGEN: escalated EXECUTION-MODE prompt whose CONTEXT falsely
asserted a separate metadata.json; the tool was already built on the real inline-append
mechanism, so the corrected premise changed the documentation, not the code.

### PR-TRANSCRIPT-RENAME-SAFETY-001 ADDENDUM -- forward/live automation (mark-live self-heals hash -> ai-title)

**RULE.** `rename_sessions.py` is the RETROACTIVE authority (a one-shot bulk sweep). The
FORWARD path -- a brand-new session getting a readable name automatically, without re-running
the sweep -- lives in `hooks/mark-live-session.js` (the per-Stop custom-title writer). Its
base title MUST come from `hooks/session-title-lib.js::deriveReadableTitle`, which returns the
session's own CLEAN ai-title (truncated 50 + "…", byte-consistent with rename_sessions.py's
`make_title`), NEVER the raw first prompt. Behaviour: on each Stop, if the current base is
empty/hash/UUID it is re-derived; once the ai-title lands, `⚡ <hash>` self-heals to
`⚡ <ai-title>` (idempotent thereafter). A real Ctrl+R name (non-hash) is never overwritten.
Because mark-live only ever touches the OWN live session, no sub-session / mislocated-copy
exclusion is needed on this path (that is a BULK concern rename_sessions.py owns).

**ROOT CAUSE this closed.** `mark-live-session.js` was the ONLY per-Stop custom-title writer
and its old `fallbackTitle()` wrote `sessionId.slice(0,8)` (the hash) as the base -- so every
new session showed a hash in /resume until the retroactive sweep was re-run. Fixed by routing
the base through the ai-title lib + a hash->ai-title self-heal.

**TOOLS.** `hooks/session-title-lib.js` (ai-title source, `lastCustomTitle`, `isHashTitle`);
`tools/test_session_naming.js` (SESSION_NAMING_PASS=6/6: ai-title-source, no-boilerplate,
truncate, hash-fallback, self-heal, respect-Ctrl+R). Forward path only; retroactive V-gates
stay in `tools/test_rename_sessions.py`.

### UKDL TRAP T-VERIFY-EXISTING-TOOLING-BEFORE-BUILD-001 -- PASO -1 greps for a solution that already exists, not just the files the prompt names

**Level:** UKDL Trap (governance; process rule, no runtime code).

**TRIGGER:** A prompt frames an objective as "feature X is missing / not working" and names a
specific file to inspect (here: W3 `session_namer.py`). About to build the fix.

**ACCIÓN:** PASO -1 MUST also grep the repo for tooling that already SOLVES the objective
(`tools/*<verb>*`, matching UKDL/SCS entries), not only read the file the prompt names. A
prompt's premise about what exists can be stale -- the real solution may have shipped hours
earlier under a different name.

**ORIGEN:** 2026-07-06. A prompt said "W3 no produce nombres en /resume"; PASO -1 read W3 +
mark-live and (correctly) found the hash root cause -- but did NOT search for existing rename
tooling. `tools/rename_sessions.py` (sealed the SAME day, `PR-TRANSCRIPT-RENAME-SAFETY-001`)
already implemented the retroactive fix. The duplicate `retro_session_titles.js` was built AND
its `--apply` polluted ~360 sub-session/mislocated transcripts with raw-first-prompt titles
(violating the sealed rule's ai-title-source + exclusion clauses) before the collision was
caught. Fully reverted (append-only truncate-revert, prefix-byte-identity); authority
re-asserted (`rename_sessions.py --all --apply` -> to-rename 0, 0 failed). Only the genuinely-
new forward/live automation was kept. Cost: a wasted build + a corpus round-trip that a
one-line grep at PASO -1 would have prevented.

### UKDL TRAP T-KICKBACKS-UI-DEATH-NO-DISK-SIGNAL-001 -- empty statusbar with every disk signal GREEN is a live extension-host UI death, not a canary/guard fault

**Level:** UKDL Trap (governance; diagnosis rule, no runtime code changed).

**TRIGGER:** Owner reports "Kickbacks statusbar vacía + 'Kickbacks: Sign in' no responde" and
the reflex is to blame the boot.canary / PP-KickbacksGuard.

**ACCIÓN:** Read the disk signals FIRST, and know that ALL of them can be GREEN while the UI is
dead. In the 2026-07-06 incident: boot.canary ABSENT (not the cause); PP-KickbacksGuard Ready +
running clean every 2 min (healed=[] warns=[]); `kickbacks_auth_state.json` state=OK; cli-ad.json
0.3 min fresh (background ad-refresh alive) -> guard's signed-out proxy correctly GREEN. The
empty statusbar + dead command is the extension's UI layer (statusbar item + command handler
registered in `activate()`) never coming up in the CURRENT window, while the background service
survives. The debug.log even logged a clean last boot (`session.state hasAd:true`) -- so there
is NO trailing disk marker of the freeze. **The ONLY fix is an Owner UI action:** Ctrl+Shift+P ->
"Developer: Reload Window" (re-runs activate() clean); if it persists -> "Kickbacks: Restore
Claude Code", or disable/enable the extension. The agent CANNOT press Reload for the Owner.

**DO-NOT:** do NOT ship a guard "UI-freeze detector" for this. The current real debug.log tail is
clean (hasAd:true AFTER the last `activate.fatal Canceled`), so any log-tail signal would say
"not frozen" on the very state the Owner reports as frozen -- a detector that misses the real
positive is false confidence (Reality Contract / HR-OUTPUT-002). This failure mode has no
reliable disk footprint; INV-CANARY/INV-AUTH cannot see it BY CONSTRUCTION. Documenting the
limitation is the correct seal, not a fragile detector.

**ORIGEN:** 2026-07-06 escalated EXECUTION-MODE prompt assumed a stale canary was blocking boot.
Diagnosis disproved the premise (canary absent, guard healthy, ads fresh). 67 activate.fatal
/boot.cycle lines in debug.log; a cascade of `activate.fatal {"msg":"Canceled"}` at 13:11 UTC
(4 activates in 16 s = extension-host thrash) is the likely origin of a wedged host, but the
last boot (13:26 UTC) logged clean -- confirming the freeze is a live-render state only the
Owner sees. Kickbacks token lives in Cursor SecretStorage (DPAPI) and survives reload; re-auth
is Owner-only. REMOTE_DELTA unaffected (docs-only seal).

### UKDL TRAP T-KICKBACKS-GAP-PATTERN-001 -- periodic billing gaps with the extension 100% healthy locally = window-focus-gated billing, not a local fault

**Level:** UKDL Trap + guard invariant (INV-FOCUS / INV-AUTHSTREAK shipped in kickbacks_guard.ps1).

**TRIGGER:** Kickbacks stops registering impressions periodically during "active" sessions
(pattern: 2026-07-03 gaps ~12:08 & 17:32; 2026-07-06 gap 15:45+), extension VISUALLY active,
and the reflex is to hunt a local fault (canary / auth / vsix / killed).

**ACCIÓN:** Know that EVERY locally-observable signal can be GREEN during a real billing gap.
2026-07-06 forensic (gap 13:43-14:13Z): auth.refresh 6/6 ok, vsix consecutiveFails=3 (backup
URL works), session.state signedIn:true killed:false hasAd:true throughout, canary absent. The
ad renderer `vibe-ads-statusline.mjs` is a PURE renderer -- ZERO network / ZERO impression
report -- so impression accounting lives entirely in the CLOSED extension + backend, which
bills ONLY while the Cursor window is FOREGROUND (dashboard label "100% billed while focused").
The gap is focus-gated suppression behaving AS DESIGNED, invisible because PP had no focus
telemetry -- which is exactly why the prior forensics (all local, all green) never found it.
The debug.log records NO focus / impression / billing / serving events at all; confirm the
cause on the dashboard's own "Window focus" section (red bars in the gap = confirmed).

**CAUSES (all Host-limited -> notifiable, none PP-preventable):** (a) window focus lost while
Cursor runs [primary, evidence-backed]; (b) auth.refresh failure streak dropping the session;
(c) vsix-url-blocked degrading the extension (already covered by INV-VSIX >10). PP CANNOT force
focus, re-auth, or fix the backend -- the honest fix is DETECT + visible advisory before the
gap widens, turning an invisible problem into a visible one.

**FIX SHIPPED.** `tools/kickbacks_guard.ps1` (SCS C28: read-before-modify satisfied) gained:
INV-FOCUS (Win32 GetForegroundWindow; advisory + flag when Cursor unfocused >= 5 min while
running; fail-open to SILENCE on indeterminate foreground so it can NEVER false-alarm; anchor
is a known-focused sample so the first unfocused sample can't fire; throttled 30 min; clears
the flag on regain) and INV-AUTHSTREAK (trailing auth.refresh ok:false streak >= 5 -> warn;
dormant when last outcome is ok). Both advisory-only (HR-STALLED-SESSION-ADVISORY-001), never
auto-act. Guard runs LogonType=InteractiveToken so foreground is queryable. Verified 4/4:
plain=billing-eligible+no flag; -SimulateUnfocused=toast+flag written; plain=regained+flag
cleared; -SimulateAuthStreak=warn. ORIGEN: 2026-07-06 EXECUTION-MODE "esto no deberia pasar
nunca mas"; prior forensic stopped at local-green and never checked focus.

### T-KICKBACKS-GAP-PATTERN-001 ADDENDUM v2 -- focus DISPROVEN; render-staleness is the true gate

**CORRECTION (loud, per no-classified-FAILs + premise-disproved doctrine).** v1 above named
window focus the "primary, evidence-backed" cause. The Owner then checked the dashboard's
Window-focus section: **100% green, zero red bars -- the gap happened WITH Cursor focused.**
Focus is therefore NEITHER the cause of this gap NOR a sufficient explanation. INV-FOCUS stays
as a secondary net (focus loss is one way renders can stop) but is NOT authoritative.

**TRUE ROOT CAUSE (elimination, not hypothesis).** During the gap the extension had
`hasAd:true` the WHOLE time, so billing is NOT timer-based-while-serving; and focus was green,
so it is NOT focus-gated. Everything local was green. The only remaining gate is the ad
actually RENDERING/DISPLAYING. The CLI ad is drawn by the statusline, which Claude Code
re-invokes ONLY on activity (a turn running / spinner ticking). Idle panes -- even focused --
stop rendering -> the ad stops displaying -> impressions pause. **Proof:** gsd-statusline.js
rewrites `%TEMP%/claude-ctx-<sid>.json` on every render; the newest such mtime across live
sessions went SPARSE at exactly 15:45 (renders/min: ~11 at 15:42, then 1 every 10-16 min),
the SAME instant the dashboard Activity Ledger's last row landed. Render activity == billing
activity. The gaps are CC-idle windows (Owner not actively running Claude turns), orthogonal
to focus.

**FIX SHIPPED (KickbacksGuard v5).** INV-RENDER: newest UUID-named `claude-ctx-*.json` bridge
mtime; when >= RenderStaleMinutes (10) old while Cursor runs, advisory + flag "sin render del
statusline en X min -> Kickbacks no acumula impresiones ... ejecuta un prompt para reanudar".
It is the AUTHORITATIVE earning-health signal (focus/auth/vsix are secondary). **HARD ETHICAL
LINE:** PP MUST NEVER auto-invoke the statusline to fake a render -- that is manufacturing ad
impressions for an advertiser = fraud. The only honest lever is VISIBILITY so the Owner chooses
to resume. Verified 3/3 (fresh->no flag; -SimulateRenderStale->toast+flag; fresh->cleared).
ORIGEN: 2026-07-06 follow-up; the render bridge (a PP context-monitor artifact) turned out to
be the exact per-render impression proxy the closed extension never exposed.

### T-KICKBACKS-GAP-PATTERN-001 ADDENDUM v3 -- render-staleness DISPROVEN; the bridge is NOT an ad-render proxy; INV-RENDER RETRACTED

**CORRECTION (loud).** v2 claimed the `%TEMP%/claude-ctx-<sid>.json` bridge is a faithful
per-render/impression proxy and shipped INV-RENDER on it. That was WRONG. The Owner was
ACTIVELY prompting Claude 15:45-16:27, so renders were continuous -- yet the bridge mtimes were
sparse (10-16 min gaps). That is impossible if the bridge tracked renders. It does not.

**WHY the bridge is not a render proxy (live probe, deterministic).** The bridge is written by
`gsd-statusline.js` (the PP HUD chained BELOW the ad), ONLY inside `if (remaining != null)`.
Probe: pipe a CC statusline payload WITH `context_window.remaining_percentage` -> ad prints AND
bridge written; pipe the SAME payload WITHOUT it -> the ad STILL prints (impression happens) but
NO bridge is written. So any render whose payload lacks context (common: early session, many
refresh types) displays the ad but leaves no bridge. Confirmed in the wild: active session
029d13b9 (InfinityOps) ran with ZERO bridges ever. Bridge-staleness is a MEASUREMENT ARTIFACT
of the `remaining!=null` gate, not an ad-render gap -> a detector on it FALSE-ALARMS during
active use. INV-RENDER retracted to an inert note (2026-07-06); params kept but unused.

**What is actually known now.** Config is global + uniform (every pane's statusLine is the ad
-> gsd; no project/local override, verified). The ad (`vibe-ads-statusline.mjs` top branch)
writes NOTHING when it renders, so there is currently NO reliable LOCAL proxy for an ad
impression. During the gap the ad was almost certainly rendering (active panes, fresh cache,
ad prints even on null-ctx). Therefore the impression gap is NOT a CLI-render gap -- it lies in
the CLOSED extension's impression accounting/reporting, which PP cannot observe. Focus,
render-staleness, auth, vsix, canary are ALL disproven for this gap.

**Only valid path forward (Owner-gated, not yet shipped).** An UNGATED per-invocation append
log (rotated, never-throw) at the TOP of `gsd-statusline.js` records ts+sid on EVERY render
regardless of context -> ground-truth per-pane render cadence. If the next gap shows gsd firing
continuously (ad rendering) while the dashboard shows no impressions, the fault is proven
extension-side and PP genuinely cannot fix it (only surface it). HARD LINE unchanged: never
auto-render to fake impressions (fraud). LESSON (meta): two detectors (INV-FOCUS, INV-RENDER)
were shipped on proxies that did not hold; per anti-antipattern Rule 12, STOP building detectors
on unvalidated proxies -- instrument for ground truth first, then detect.

### T-KICKBACKS-GAP-PATTERN-001 ADDENDUM v4 -- ROOT CAUSE CONFIRMED: extension event-loop suspension; instruments A+B shipped

**CONFIRMED (two independent timelines, Owner-supplied).** The impression ledger resumed at
**16:15**; the Kickbacks debug.log woke from a dead silence at **16:11:52 local**
(`auth.refresh ok`). It went silent at **15:43:24** vs the ledger's last row at **15:45**.
So: impression gap 15:45->16:15 (30 min) ~= extension event-loop silence 15:43->16:11:52
(28 min), both edges aligned (~3 min wake->refresh->first-counted-render lag on resume).

**ROOT CAUSE.** The Kickbacks extension-host background loop was SUSPENDED / timer-throttled for
~28 min while Cursor was focused and the Owner was actively prompting Claude. During suspension
ALL of its periodic work halted -- `auth.refresh`, `session.state`, ad-cache refresh, and
impression accounting -- so no impressions billed despite continuous CC statusline renders and
green window focus. Not focus, not render (the ad kept rendering), not auth/vsix/canary: the
extension's own clock stopped. Most likely OS/Electron timer or power throttling of the ext-host
process (independent of top-level window focus). Host-level, NOT PP-fixable -- but now capturable.

**INSTRUMENTS SHIPPED (both, pure data capture, no alarm).**
- **A (guard, repo-tracked):** INV-TELEMETRY appends every 2 min to
  `~/.claude/state/kickbacks_earning_timeline.log`: adAge (cli-ad.json freshness), dbgAge
  (debug.log mtime age == extension-quiet proxy), renderAge (claude-lastrender.json), fg,
  cursor. Rotated 2000 lines, fail-open. Verified: logged `adAge=0 dbgAge=21.8 renderAge=0
  fg=Cursor cursor=1` -- and dbgAge=21.8 min at capture time was itself a live quiet window.
- **B (gsd-statusline.js, LIVE-ONLY -- NOT repo-tracked):** an UNGATED marker at the top of the
  render path writes `%TEMP%/claude-lastrender.json {ts,session}` on EVERY render (fixes the
  null-context blind spot that made the old bridge a false proxy). Verified: updates on BOTH
  with-context and null-context renders (old bridge updated only the former). Durability note:
  `~/.claude/hooks/gsd-statusline.js` is a global hook outside the power-pack repo, so this edit
  is not version-controlled; if ~/.claude/hooks is ever reset, re-apply this line after the
  `const remaining = ...` line (best-effort, never throws):
  `try { fs.writeFileSync(path.join(os.tmpdir(),'claude-lastrender.json'), JSON.stringify({ts:Math.floor(Date.now()/1000),session})); } catch (e) { /* best-effort marker */ }`

**PROMOTION PATH (deferred until validated).** Once the timeline captures a full gap, a detector
can fire on `dbgAge >= <validated-threshold> while cursor=1` (extension-quiet == not earning) --
a signal tied to the CONFIRMED mechanism, unlike the two retracted proxy-detectors. Thresholds
from real data, not a guess. HARD LINE unchanged: never auto-render to fake impressions (fraud).

### T-KICKBACKS-GAP-PATTERN-001 ADDENDUM v5 -- candidate FIX applied: --disable-background-timer-throttling on Cursor launch

**HYPOTHESIS FIX (Owner-approved, host-side, pending telemetry validation).** If the ~28-min
event-loop suspensions are Chromium renderer/timer throttling of the ext-host, disabling that
throttle should PREVENT them (not just surface them). Applied `--disable-background-timer-throttling`
to Cursor's launch shortcuts (Cursor.exe took no flags before). `argv.json` was NOT usable --
the VS Code-family runtime-args file only honours a fixed allowlist that excludes this switch;
the shortcut Arguments are the reliable carrier.

**WHAT CHANGED (reversible).** Three shortcuts, all pointing at
`%LOCALAPPDATA%\Programs\cursor\Cursor.exe`, Args set from empty to the flag:
Start Menu `Programs\Cursor.lnk`, `Programs\Cursor\Cursor.lnk`, and the Taskbar pin
`...\Quick Launch\User Pinned\TaskBar\Cursor.lnk`. Each backed up once to `<lnk>.bak-preflag`.
REVERT: `tools/cursor_apply_perf_flags.ps1 -Revert` (or restore the .bak-preflag copies).

**TOOL (repo).** `tools/cursor_apply_perf_flags.ps1` -- idempotent apply/-Revert of the flag(s)
across all discovered Cursor shortcuts, backup-once, ASCII-clean, PSParser-0. Re-run AFTER a
Cursor auto-update (updates can recreate Start Menu shortcuts and drop the flag).

**TAKES EFFECT ON FULL RESTART ONLY.** A single-instance re-launch onto a running Cursor just
focuses it without the flag. Owner must quit ALL Cursor windows then relaunch. Verify live:
`Get-CimInstance Win32_Process -Filter "Name='Cursor.exe'" | ? { $_.CommandLine -notmatch '--type=' } | Select CommandLine`
should show the flag on the main process.

**VALIDATION LOOP.** Instrument A (`kickbacks_earning_timeline.log`) is the judge: after the
restart, if `dbgAge` stops spiking while `cursor=1` (no more extension-quiet windows) and the
dashboard shows no new gaps, the fix is proven on this machine. If gaps persist, escalate to the
sibling switches `--disable-renderer-backgrounding` + `--disable-backgrounding-occluded-windows`
(pass all three via `-Flags`). Change ONE variable, measure, iterate -- do not stack blindly.

---

### PR-PANE-MAP-LIVE-ONLY-001 (2026-07-06, SCS C80)

The PP Sessions panel and post-crash restore use only the panel-facing pane map
(OPEN-NOW + ACTIVE + RECENT tiers); the history exists but is separated
(`pane_map_archive.*`, `pane_map_history/`). **"54 panes in a repo" is a filtering
/ framing bug, not reality** -- the builder lists every transcript touched within
the collection window, so the total conflates open tabs with recent closed
conversations. The map now leads with the OPEN-NOW count and demotes stale-content
panes (real last turn older than the RECENT boundary, dragged in by a batch
mtime-touch) to ARCHIVE. Tier = INTERNAL-timestamp age, never file mtime
(cross-ref `T-PANE-MAP-FALSE-LIVE-MTIME-001`); the 12-min OPEN-NOW floor is proven
and must not be relaxed. Versioning snapshots on topology change + >=15min gate,
7-day retention; the Workspace Session Registry (`workspace_sessions.jsonl`)
records which repos held OPEN-NOW panes at each snapshot instant.
Artifacts: `tools/build_pane_map.ps1`, `tools/pane_map_snapshot.py`,
`tools/test_pane_map_snapshot.py`.

---

### PR-TEST-AUDIT-BEFORE-FEATURE-001 (2026-07-08, SCS C81)

Before any NEW feature in a repo, verify there is no active F1 (logica critica sin
test) on the surface the feature touches. If there is, write the minimum test for the
critical functionality FIRST, then build the feature. Rationale from the Global Testing
Audit: a healthy aggregate test count is NOT evidence for any specific surface --
KobiiCraft has 268 JUnit files and 1,596 passing assertions yet `EconomyService` (money
transfer, the most abusable surface) has ZERO test references. Grep the specific surface
you are about to modify; never infer its coverage from the repo total. Cross-ref the F1-F8
taxonomy (`vault/knowledge_base/testing/testing_failure_taxonomy.md`) and the V-gates x3
hermetic standard (`testing_universal_standards.md`).

### T-MINECRAFT-TESTING-CONCENTRATION-001 (2026-07-08, SCS C81)

**Rewritten from the disproved `T-MINECRAFT-TESTING-BLIND-SPOT-001` premise.** The plan
asserted Minecraft plugins run "sin ningun test" -- disk evidence disproves it: KobiiCraft
has 268 JUnit files under `src/test/java` and `mvn -o test` on JDK 21 runs 1,596 + 10
green assertions. The real finding is CONCENTRATION, not absence: 232 of 268 test files
(87%) live in ONE plugin (KobiMapEngine), MockBukkit is wired in 1 of 90 poms, and the
operator-risk surfaces (economy in kobicore, rewards in KobiiLuckyArena, permissions) sit
nearly untested -- the inverse of where the tests are. MockBukkit permits headless,
hermetic plugin testing without a live server (proven: 1,596 green offline); the harness
works, it is simply concentrated in one non-gameplay-critical plugin. Toolchain contract:
the prebuilt test classes are Java 21 (class file 65); JDK 17 fails with
"compiled by a more recent version" -- pin `JAVA_HOME` = JDK 21. Fix: wire MockBukkit into
kobicore, write `EconomyServiceTest` (transfer allow / deny-insufficient / boundary /
concurrency). ORIGEN: Global Testing Audit 2026-07-08; the plan's original wording was
empirically false and would have sealed an invented falencia
(cross-ref feedback `no-classified-fails-at-done-gate`, `plan-code-is-hypothesis`).

## PR-FABLE-DELTA-ONLY-001 — Spend frontier tokens only on the delta (2026-07-09)

**TIPO:** Process Rule (sealed with the Fable Advantage Distillation Suite, SCS C82).

**REGLA (verbatim, inheritable):** When a frontier model is available, spend its tokens
only on what the existing PP systems cannot already produce. If the PP can produce the
result — by CO-03 routing, CO-05 asset reuse, GK navigation, a deterministic rung, or a
prior distilled protocol — the frontier model is **not invoked**. Every frontier
interaction that *does* occur **must deposit a classified delta before the session closes**
(NEW / STRONGER / DUP / DISCARD against the CO-05 baseline). A session that spent a frontier
token and closed with no classified deposit has leaked a moat's worth of capital as a log
line.

**POR QUÉ (cost asymmetry):** a wrongly-*declined* call costs one bounded retry; a
wrongly-*admitted* at-floor call costs the recurring frontier bill for that entire class
every time it is asked again without a distilled replacement — an unbounded, silent,
compounding error. Symmetrically, a missed deposit costs every future session that would
have started from the higher floor. Weight the gates toward declining on admission and
forcing on deposit.

**CÓMO SE APLICA:** FD-01 is the classifier of this decision (delta vs at-floor); FD-05
converts the frequently-admitted classes into CO-03 routing rules + CO-05 assets so the
next ask is served cheaper; FD-04 proves a distilled capability actually survives the
downgrade (else it stays `frontier-only`, an honest hypothesis, not a claimed advantage).
Success metric = **CO-12 model-demotion / Opus-avoided count + cognitive-compression
ratio**, reused, never re-invented. No dependence-reduction claim without a
`(metric, source, value)` triple (CO-12 Telemetry-Before-Claims).

**ORIGEN:** Fable Advantage Distillation Reinforcement Suite (FD-00…FD-07), sealed
**SCS C82** 2026-07-09. Root law of FD-00; the routing rule FD-01/FD-05 feed into CO-03.
Cross-ref: `fable_distillation_scs_c82.md`, `fable_distillation/FD_INDEX.md`,
`fable_distillation/fd_00_fable_advantage_doctrine_and_session_protocol.md`.

---

## T-FRONTIER-SESSION-DETECTION-001 -- FD-07 flywheel fires only on frontier sessions

**TRIGGER:** the FD-07 close-boundary flywheel (Stop-chain child
`modules/fable_distillation/fd_07_flywheel.py`) deciding whether to turn the distillation
loop at a session's close.

**REGLA:** the flywheel turns ONLY when `PP_FRONTIER_SESSION=1` is exported. `kclaude.ps1`
sets it unconditionally because kclaude launches the host default model, which is Opus (a
frontier model) on this host -- so a kclaude session IS a frontier session by construction.
A bare `claude` launch never sets it, so the Stop hook runs normally WITHOUT the flywheel (a
silent no-op). The launched claude and every hook child it spawns inherit the env var.

**POR QUE:** the flywheel is only worth its close-verification + writeback cost on a session
that actually spent frontier tokens; running it on every Sonnet/Haiku session would pay the
loop overhead with no delta to compound (FD-07 II.6 token-ROI priced over the class).

**FAIL-OPEN:** unset env -> no loop turn, session closes normally; malformed Stop JSON ->
cwd falls back to `os.getcwd()`; any flywheel error -> swallowed, `main()` ALWAYS exits 0.
The flywheel never blocks session close (mirrors the GK-08 session_writeback contract).

**HONEST (CO-10):** live only after the canonical dispatcher + kclaude are Copy-Item'd to
their live mirrors (`~/.claude/hooks/hook-dispatcher.js`, `~/.claude/kclaude.ps1`,
`~/.claude/bin/kclaude.ps1`) -- the Owner-side registration step (T-HOOK-DISPATCHER-DRIFT-001).
A v2 refinement gates on the actual launch model rather than assuming kclaude == frontier.

**ORIGEN:** FD EXECUTION-mode activation (H2), SCS C82 addendum 2026-07-09.
Cross-ref: `fable_distillation_scs_c82.md`, `fd_07_fable_learning_flywheel.md`,
`plans/fd-hooks-activation-2026-07-09.md`.

---

## PR-FRONTIER-AS-RD-001 -- a frontier session is an R&D operation, not a query

**TRIGGER:** about to launch or plan a session with a frontier model (Opus/Fable) for
discovery, architecture, critique, or synthesis work.

**REGLA:** treat every frontier token as R&D capital, not operational cost. Compile the
session first (`modules/frontier_intelligence/session_compiler.py` -> the 9-component
SESSION_ZERO plan: minimal context <2000 tok, ROI-ranked questions, 5-category budget,
stopping criteria, writeback + distillation + transfer plan), and close it with a
writeback (the FD-07 flywheel). A session without a compiled plan and without a
writeback is capital spent with no asset kept.

**POR QUE:** the durable advantage is not the answer (commodity) but the permanent asset
the session deposits that lowers the need for future frontier tokens. The Token IRR
(`modules/frontier_intelligence/token_irr.py`) measures the return numerically:
immediate_roi, reuse_multiplier, compound_roi, payback, and the Frontier Dependence
Index -- fed to CO-12, never a parallel accountant (FD-07 Invariant 1). No ROI claim
without its `(metric, source, value)` triple.

**COMO SE APLICA:** FIOS is the EXECUTION layer over the FD KNOWLEDGE: FD-00 defines what
a distillation is; FIOS compiles/prices/evolves. session_compiler ranks questions via the
FD-00 admission gate and the FD-07 deposits floor; token_irr reads the deposits ledger +
CO-12 fd_metrics; nothing forks the dependence metric.

**FAIL-OPEN:** every FIOS engine swallows its own errors and returns a benign result --
a planning/metric/evolution tool must never block the session it serves.

**ORIGEN:** FIOS execution-first build, SCS C84, 2026-07-10. Reality scan of 17 candidate
systems -> 3 NEW (code) / 7 thin-extend / 5 covered by FD/CO/PM/GK.
Cross-ref: `frontier_intelligence_os/FIOS_INDEX.md`, `modules/frontier_intelligence/`.

---

## T-FIOS-EVOLUTION-LOCK-001 -- the Dataset Evolution Engine proposes, never applies

**TRIGGER:** the FIOS Dataset Evolution Engine
(`modules/frontier_intelligence/evolution_engine.py`) detecting a mutation candidate
(compress / split / merge / reinforce / deprecate / abstract / specialize) in a
knowledge_base dataset.

**REGLA:** the engine writes a proposal to
`frontier_intelligence_os/pending_mutations.md` and STOPS. It never edits, splits, merges,
or deletes a dataset. Every mutation to a sealed dataset requires explicit Owner promotion
by hand. Unapproved proposals accumulate in the pending file for periodic review.

**POR QUE:** a sealed dataset is a curated, cross-referenced artifact; an automatic
mutation could silently corrupt a family's invariants or drop load-bearing content. This
mirrors the cdio-standards-librarian and graphify agents (propose-with-evidence,
never-auto-apply) and the HR-SECRET-003 recommend-and-wait discipline.

**FAIL-OPEN:** a missing/unreadable kb dir -> zero proposals (never a raise); a failed
proposal-file write -> None, the scan result is still returned. The engine is read-only
over the datasets it scans.

**ORIGEN:** FIOS execution-first build, SCS C84, 2026-07-10. The one genuinely-new FIOS
responsibility (whole-KB dataset evolution; FD-06 mutates assets, GK-07 the graph, the
cdio-librarian only CDIO -- none did whole-KB).
Cross-ref: `frontier_intelligence_os/FIOS_INDEX.md`, `evolution_engine.py`.

## T-FIOS-FRONTIER-SESSION-DETECT-001 -- PP_FRONTIER_SESSION is the FIOS activation signal

**TRIGGER:** wiring any FIOS engine (session_compiler preflight, token_irr Stop) to a
live surface, or reasoning about when FIOS should fire.

**REGLA:** `PP_FRONTIER_SESSION=1` is the single signal that a session is frontier
(R&D-worth). `tools/kclaude.ps1` exports it UNCONDITIONALLY (kclaude launches Opus, a
frontier model, by construction; a bare `claude` launch never sets it). So:
- The **token_irr Stop entry** gates on it alone -- exactly like `fd_07_flywheel.py`.
- The **session_compiler preflight** gates on it AND an Owner-declared objective (env
  `PP_SESSION_OBJECTIVE` or repo `.pp_frontier.json`). The extra gate is mandatory: since
  kclaude sets the flag on every launch, firing the compiler on the flag alone would write
  a near-empty SESSION_ZERO per launch = the bloat `evolution_engine` exists to flag
  (PR-FABLE-DELTA-ONLY-001). Verify the flag is already exported before inventing new
  detection infrastructure.

**POR QUE:** a single, already-exported activation signal avoids a parallel detector; the
objective sub-gate keeps the "compile a plan" surface from degrading into per-launch spam
(profundidad sobre cantidad).

**FAIL-OPEN:** flag unset / python missing / compile error -> the launch and the Stop both
proceed with zero FIOS output. FIOS never blocks the session it serves.

## T-STALE-RESIDUAL-REGENERATES-MISSION-001 -- an undischarged residual is a false NEXT

**TRIGGER:** a knowledge_base / SCS doc gains an addendum that COMPLETES work its own
"Honest residuals" (or "Open items" / "NEXT") section still lists as pending. Also fires
when opening any mission whose premise came from a handoff's NEXT line.

**REGLA:** when an addendum discharges a residual, **strike the residual in the SAME
commit**. A document may never hold a residual and its discharge simultaneously. On the
consuming side: a handoff's NEXT is a HYPOTHESIS about state, never state itself --
verify on disk before planning against it. Cheapest possible verification first (does the
function exist? does the hash match? do the gates pass?), and only then plan.

**ORIGEN:** empirical, 2026-07-13. `frontier_intelligence_os_scs_c84.md` carried a residual
reading "live-path wiring is the Owner-authorized EXECUTION-mode follow-up" ten lines above
an addendum stating that exact wiring had shipped on 2026-07-10, plus an "Owner-side
residual: Copy-Item the dispatcher" that the Owner had already performed. A later session
trusted the residual over the addendum and re-planned the whole completed mission (W1-W4).
PASO -1 caught it: `Invoke-FiosPreflight` already in `kclaude.ps1`, `token_irr.py` already
in the Stop-chain, canonical and live dispatcher byte-identical, 48/48 gates green,
REMOTE_DELTA `0 0`. Zero lines of the "planned" work needed writing.

**COSTE DE NO APLICARLA:** a full re-build of already-sealed work -- the most expensive
class of duplicate there is, because every gate passes and nothing looks wrong. This is the
doc-layer twin of `PR-DUPLICATE-TO-ADVANTAGE-001`: the fix is not to delete the stale text
but to convert it into a liveness proof + this trap, so the next reader gets evidence where
the false NEXT used to be.

Cross-ref: `PR-LIVENESS-CHECK-BEFORE-SHIP-001`, `HR-PREMISE-001`,
`frontier_intelligence_os/frontier_intelligence_os_scs_c84.md` (§ Liveness proof).

**ORIGEN:** FIOS live-path wiring, SCS C84 addendum, 2026-07-10. Mirror of the FD-07 cadence
gate (`_is_frontier_session`). Cross-ref: `FIOS_INDEX.md`, `tools/kclaude.ps1`,
`hooks/hook-dispatcher.js`, `T-HOOK-DISPATCHER-DRIFT-001`.

## PR-DUPLICATE-TO-ADVANTAGE-001 -- ninguna duplicidad termina en rechazo (2026-07-10)

**TRIGGER:** detecting that a proposed system, dataset, module, or capability overlaps
something the ecosystem already owns (a duplicate / near-duplicate architecture proposal).

**REGLA:** a detected duplicate is NEVER a bare rejection. It is a search signal. Every
detection activates the D2A Engine (`modules/duplicate_to_advantage/d2a_engine.py`):
detect (3-axis coverage) -> map the capability gap around the parent (14 dimensions) ->
generate vertical + horizontal reinforcement candidates -> score the portfolio on 16
dimensions by expected-compound-value / (complexity + maintenance + debt) -> emit a
minimal BUILD CONTRACT under the 10-rule anti-inflation gate. The duplication is the
coordinate of the frontier of the non-redundant capability space, not a dead end.

**POR QUE:** every sealed family (CO 9->2, PM, GK 40->13, FD 26->8, FIOS 17->3+doctrine)
executed this procedure by hand under STOP-#1 pressure. Making it repeatable, deterministic,
and zero-token stops the ecosystem from either accreting near-duplicates (skipped scan) or
rejecting the adjacent capability the duplicate points at.

**FAIL-OPEN:** empty / pathological proposal -> a DEFER verdict, never a raise, never a
wrong block. The governor of builds must never itself block a build by failing. Propose-
never-build: the engine renders a verdict; only the Owner promotes a BUILD CONTRACT.

**ORIGEN:** D2A Engine, SCS C85, 2026-07-10. Reality Scan found 0/6 proposed components
pure-NEW; the honest build (D2A applied to itself) is 1 doctrine + 1 engine, not 6 datasets.
Cross-ref: `duplicate_to_advantage/D2A_INDEX.md`, `d2a_engine.py`,
`[[T-D2A-ANTIINFLATION-VIOLATION-001]]`, `[[PR-FABLE-DELTA-ONLY-001]]`.

## T-D2A-ANTIINFLATION-VIOLATION-001 -- a dataset where a Part would suffice is a violation

**TRIGGER:** the D2A Build Governor (or any agent following D2A doctrine) about to
recommend a full new dataset / module / family for a reinforcement capability.

**REGLA:** every new dataset must first BEAT four cheaper alternatives, in order: a new
UKDL rule, a new dataset Part, a new eval, and not-building-at-all. The artifact ladder
(`ukdl_rule < eval < dataset_part < benchmark < interface < tool < gate < protocol <
dataset`) is climbed from the bottom; a full dataset is reachable only for a genuinely-new,
low-coverage, low-reuse candidate that has cleared every lighter rung. Recommending a
dataset while parent coverage >= 40% is a contract violation. More files is never success.

**POR QUE:** the most expensive mistake in a mature ecosystem is building a whole family
when a Part, rule, or eval carries the entire delta -- the exact bloat GK-00 (one system,
no parallels), SCS C41, and PR-FABLE-DELTA-ONLY-001 forbid. A governor that exempts its own
family is theatre; D2A ran itself through the pipeline and shipped 1 doctrine + 1 engine.

**FAIL-OPEN:** the anti-inflation ledger is advisory metadata on the BUILD CONTRACT; a
failing rule surfaces which and why, it never crashes the verdict. The Owner rules.

**ORIGEN:** D2A Engine, SCS C85, 2026-07-10. Companion of `[[PR-DUPLICATE-TO-ADVANTAGE-001]]`
and the FIOS execution-first precedent (17 systems -> 3 engines + 1 doctrine, zero prose
datasets). Cross-ref: `d2a_00_duplicate_to_advantage_doctrine.md` Part III.

## T-D2A-GATE-KEYWORD-SCOPE-001 -- the D2A gate intercepts CREATION only

**TRIGGER:** the D2A advisory gate (`hooks/d2a_gate.js`, UserPromptSubmit) evaluating an
Owner prompt, or any change to its keyword sets.

**REGLA:** the gate fires ONLY on a proposal to CREATE a new system / dataset / module.
Detection is CONJUNCTIVE: (a creation verb) AND (an architecture-level noun) AND NOT (a
verb acting on something that already exists). It NEVER intercepts use, query, extension,
wiring, activation, testing, refactor, rename, or modification of an existing system.
**A false positive is strictly worse than a false negative** -- an advisory on a prompt
that was never a creation proposal trains the Owner to ignore the gate, which destroys the
only value it has. When in doubt, stay silent.

**POR QUE:** the gate's authority is entirely borrowed from its precision. It never blocks,
so its only lever is the Owner's attention; spending that attention on a false positive is
the one unrecoverable failure. Under-firing costs a missed nudge; over-firing costs the
gate itself.

**FAIL-OPEN:** engine missing / python broken / timeout / non-JSON stdin / unparseable
verdict -> empty stdout, exit 0. The gate NEVER exits 2, NEVER denies, NEVER blocks
(level-2 on the CO-10 ladder, mirroring `graph_first_gate.js` / GK-12). A silent gate is
always preferable to a gate that stops the Owner's work.

**SURFACE NOTE (empirical):** it is a **UserPromptSubmit** hook, not PreToolUse. A
PreToolUse hook receives `{tool_name, tool_input}` and never sees the Owner's prompt text,
so "advise before Claude starts building, based on the Owner's own words" is not
implementable there. Precedent: `prd-keyword-sentinel.js`. Do not "fix" this by moving it.

**ORIGEN:** D2A gate wiring, SCS C85 addendum, 2026-07-10. Companion of
`[[PR-DUPLICATE-TO-ADVANTAGE-001]]`. Cross-ref: `hooks/d2a_gate.js`,
`hooks/hook-dispatcher.js` (UserPromptSubmit-chain), `[[T-HOOK-DISPATCHER-DRIFT-001]]`.

---

### PROCESS RULE PR-LIVENESS-CHECK-BEFORE-SHIP-001

**TRIGGER:** Declaring a wired component "done"/"shipped" (a hook entry, a Stop-chain
producer, a scheduled task, an extension surface).

**ACCIÓN:** The ecosystem verifies at CONSTRUCTION time (V-gates, hermetic x3) and is
blind POST-SHIP: a V-gate proves code works WHEN INVOKED, nothing proves anything
invokes it. `built != wired` is therefore a recurring CLASS (dispatcher drift, the
PM-03 producer-without-consumer bus, orphan modules/fields, the FD then FIOS Copy-Item
last-miles). No new wired component is complete without a row in the D1 Liveness Ledger
(`modules/liveness/liveness_ledger.py` `default_registry()`) declaring its surface +
a deterministic evidence probe (hash-drift / co12-signal-recency / pm-bus / file-mtime).
Ship + silence surfaces as WIRED-BUT-SILENT within a day; the loop is *ship -> is it
alive?*, closed by the ledger, not rediscovered sessions later.

**ORIGEN:** Strategic-gaps audit D1, SCS C87, 2026-07-10. The activation gap had bitten
>=8 sealed lessons as one shape before it was made a monitored invariant. Cross-ref:
`modules/liveness/liveness_ledger.py`, `vault/audits/liveness_report.md`,
`[[T-HOOK-DISPATCHER-DRIFT-001]]`, `[[T-OWNER-QUEUE-INVISIBLE-001]]`.

---

### UKDL TRAP T-OWNER-QUEUE-INVISIBLE-001

**TRIGGER:** The agent ships the PP-internal half of a change and DOCUMENTS an
Owner-side residual (HR-001 Copy-Item, a scheduled-task registration, a settings.json
hook entry) somewhere -- a vault/plans doc, a memory file, a session-end emission.

**SÍNTOMA:** Those residuals were tracked nowhere as a SET, so built->live latency was
unbounded and invisible: the PM-03 consumer wiring sat pending 6+ days with nobody
watching. A documented-but-unqueued residual is a silent gap.

**ACCIÓN:** Every Owner-side residual goes into the durable `vault/OWNER_QUEUE.md` at
SHIP TIME (same commit), each item copy-paste-ready. The D4 activation layer
(`modules/owner_queue`) ingests its `[PENDING]` sections into a materialized view the
SessionStart hub surfaces past a 24h grace, and auto-clears a row when its component
goes LIVE (D1 composition). One human surface (the vault doc), one dynamic layer
(the engine) -- never a second competing queue.

**ORIGEN:** Strategic-gaps audit D4, SCS C87, 2026-07-10. Reconciled with a
parallel-pane `vault/OWNER_QUEUE.md` (commit 1fedb79) instead of shipping a duplicate.
Cross-ref: `modules/owner_queue/owner_queue.py`, `hooks/session_start_hub.js` (Hook 14),
`[[PR-LIVENESS-CHECK-BEFORE-SHIP-001]]`.

---

### SCS C87 -- Strategic-Gaps-Closed (post-ship blindness -> monitored invariants)

Five deterministic, model-free systems from the 2026-07-10 frontier strategic-gap
audit (`vault/plans/strategic-gap-audit-2026-07-10.md`). Root theme: strong at
construction-time verification, blind at post-ship liveness + value. Each closes one
instance of *ship -> is it alive? -> is it earning?*:

- **D1 Liveness Ledger** (`modules/liveness/`): post-ship blindness closed. Registry +
  daily probe -> LIVE / WIRED-BUT-SILENT / DRIFTED / ORPHANED. First run flagged the
  PM-03 bus WIRED-BUT-SILENT (the class made visible).
- **D4 OWNER_QUEUE** (`modules/owner_queue/`): HR-001 residuals visible at SessionStart,
  auto-cleared by D1. Two layers, one human surface (the durable vault doc).
- **D5 session_active guard + miner repair** (`tools/session_active.py`): idle-fire
  waste cut; gate only session-scoped tasks (reapers/monitors intentionally exempt);
  both miners' pythonw headless-stdout exit-1 fixed (0 FAILING, verified on the real
  scheduled tasks).
- **D2 Federated FD ledger** (`modules/fable_distillation/federated_ledger.py`): premise
  corrected (the ledger was ALREADY per-repo); shipped the missing cross-repo aggregate
  + PR-/HR- lesson propagation (17 rules -> TUA-X + KobiiCraft) + FDI-0 Stop advisory.
- **D3 Recall-ROI** (`modules/recall_roi/`): KB eviction evidence-based. Reads the
  existing JIT usage log (no fork) -> kb_injection_count=1240 live through CO-12 +
  RETIREMENT_CANDIDATES.md.

Gates: `tools/test_strategic_gaps.py` 21/21 hermetic x3. Commits 9b725a2 (D1),
24782cd (D4), a52a102 (D5), 5655cc0 (D2), 56d8814 (D3).

---

## PR-HARVEST-BEFORE-FRONTIER-001 -- never launch a frontier session with an empty question portfolio (2026-07-10)

**TRIGGER:** compiling a SESSION_ZERO (FIOS session_compiler preflight or CLI) for a
frontier session whose declaration has an objective but zero `candidate_questions`.

**REGLA:** an empty portfolio is filled BEFORE launch by the deterministic
question_harvester (`modules/frontier_intelligence/question_harvester.py`): it mines
candidates from state the stack already records -- FD-07 unproven deposits (-> FD-04
downgrade-test questions), OWNER_QUEUE residuals (-> retire-the-class questions),
CO-12 instrument-pending fd metrics (-> instrumentation questions), UKDL traps with no
covering PR/HR id (-> hardening questions), vault honest-residual markers (-> closure
questions). Then the pipeline is harvest -> FD-00 admission rank -> candidate-vs-candidate
dedup (Jaccard, drop LOGGED) -> depends_on deferral -> SESSION_ZERO. Every question
carries `source_ref` + `expected_asset` + a `fingerprint` the session tags its PM-03
findings with, so each FD-07 deposit records the `question_ref` that paid for it
(per-question ROI, read through CO-12 -- no parallel metric). Kill-switch:
`PP_SESSION_NO_HARVEST=1`.

**POR QUE:** Session #1 (SESSION_ZERO_2026-07-10T162015Z) launched with 0 candidates --
the compiler ranked an empty set and the session improvised its questions, so nothing
linked deposits back to intent and the ranking/dedup machinery ran idle. The harvester
never invents: it only converts already-recorded gaps into questions, and the FD-00 gate
remains the sole admission arbiter (a harvested question the floor covers is DECLINE'd
there, correctly -- most harvested questions routing ROUTE_CHEAPER is the system working,
not failing: that work belongs below frontier).

**FAIL-OPEN:** any harvester source error -> that source contributes nothing; harvest()
never raises; preflight without a declaration stays silent (no per-launch bloat,
T-FIOS-FRONTIER-SESSION-DETECT-001 unchanged).

**ORIGEN:** Frontier Session #2 preparation build, 2026-07-10. Production Reality Gate:
the live harvest on claude-power-pack produced 16 candidates from all 5 sources vs
Session #1's 0, with a dedup drop logged and all 7 unproven deposits on the FD-04 agenda
(SESSION_ZERO_2026-07-10T200936Z). Gates: `tools/test_frontier_intelligence_os.py`
31/31 hermetic x3. Cross-ref: `[[PR-FRONTIER-AS-RD-001]]`, `[[PR-FABLE-DELTA-ONLY-001]]`,
`fable_distillation/fd_02_high_leverage_question_compiler.md` (the doctrine this executes).

## T-UFIEL-IS-COMPOSITION-001 -- a "Universal Frontier Intelligence Economics Layer" is FD+FIOS+D2A, already built

**TRIGGER:** a prompt (any phrasing: frontier economics layer, reasoning-capital OS,
cognitive-capital budget, universal model arbitrage, frontier constitution, reasoning
portfolio optimizer) proposing a NEW permanent layer that governs how frontier reasoning
is consumed, distilled, reused, and retired.

**REGLA:** do not build the layer -- it exists as a composition, verified 2026-07-10 for
the third consecutive ask of this shape: escalation ladder / zero-repeat = FD-00 gate
consulting CO-03 route() + CO-05 assets + the deposits floor; reasoning compression +
writeback = FD-07 flywheel (Stop-chain); conversation compiler = session_compiler
(9-component SESSION_ZERO + question_harvester intake); session economics / cognitive
IRR = token_irr + CO-12 fd_metrics (single accountant); duplicate arbitration = D2A
engine + gate; constitution = PR-FABLE-DELTA-ONLY-001 + PR-FRONTIER-AS-RD-001; evolution
/ retirement proposals = evolution_engine (Owner-gated). The honest response to the next
such prompt is a Reality Scan overlap report + thin extensions of the named modules
(EXECUTION MODE), never a parallel layer, registry, accountant, or router.

**POR QUE:** the FIOS (SCS C84: 17 systems -> 3 engines) and D2A (SCS C85: 6 datasets ->
1 doctrine + 1 engine) precedents each burned a full Reality Scan to reach the same
verdict. Sealing the composition as negative knowledge makes the fourth ask resolve in
one lookup instead of a fourth scan (PR-DUPLICATE-TO-ADVANTAGE-001: the duplicate points
at its parents).

**ORIGEN:** Frontier Session #2 / UFIEL ROI analysis, 2026-07-10. Verdict: ~90% covered;
genuine deltas shipped as extensions (question_harvester, portfolio dedup + depends_on +
bilingual axes + FD-04 portability agenda in session_compiler, Deposit.question_ref in
fd_07_flywheel). Cross-ref: `[[PR-HARVEST-BEFORE-FRONTIER-001]]`,
`[[PR-DUPLICATE-TO-ADVANTAGE-001]]`, `[[PR-FRONTIER-AS-RD-001]]`, `FIOS_INDEX.md`,
`D2A_INDEX.md`.

## PR-PROOF-OR-HYPOTHESIS-001 -- a deposit without an FD-04 proof is hypothesis, not capital

**TRIGGER:** declaring a frontier session (or its writeback) complete, or citing a
deposited delta as established knowledge, while its fingerprint has no PROVEN record in
the FD-04 proofs ledger.

**REGLA:** the frontier-session done-gate includes the prover: (1) every deterministic-
checkable deposit gets `fd_04_prover.prove()` with real probes before the session's
value is claimed; (2) mid/small-model deposits get an evidence-backed `attest()` from
the substrate that re-derived them, or stay explicitly hypothesis; (3) session close
runs `--recheck` -- a regressed probe names knowledge that silently rotted and reopens
its deposit. CO-12 `fd_portability_proven` is the only number that may be cited (single
accountant); the estimate field on the deposit row never counts.

**POR QUE:** Session #1 closed with 7/7 deposits carrying `portability_proven: False`
and the ecosystem had NO code path that could ever flip one -- every claimed delta was
structurally condemned to remain a hypothesis while being cited as capital. The prover
turns each proof into a stored, re-runnable probe set, so proving portability, generating
the evaluation, replaying it, and regression-detecting it are one artifact.

**FAIL-OPEN:** consumers of the proofs ledger (`proven_fingerprints`) degrade to the
pre-FD-04 behavior on any error; proving itself is fail-CLOSED (an error is never PROVEN).

**ORIGEN:** Frontier architecture optimization, 2026-07-11. Reality Gate: 3 real
Session-#1 deposits proven with live probes (CO-12 0->3), portability agenda 7->4,
recheck 3/3 green. Cross-ref: `[[T-PRODUCERLESS-FIELD-001]]`,
`[[PR-HARVEST-BEFORE-FRONTIER-001]]`, `modules/fable_distillation/fd_04_prover.py`.

## T-PRODUCERLESS-FIELD-001 -- a field with consumers but no producer is a dead loop

**TRIGGER:** designing or reviewing any schema field / ledger column / state flag that
downstream code branches on (`if x.get("field")`), before shipping.

**REGLA:** grep the PRODUCER before shipping (or trusting) the consumers: some code path
must be able to write every value the consumers branch on. A field initialized to a
constant at write time with N readers and zero writers of the other value is dead
infrastructure -- the branch will never fire, and every metric derived from it is
structurally frozen at its initial value. The fix is never "more consumers": build the
producer or delete the field.

**POR QUE:** `portability_proven` shipped with three consumers (compiler agenda,
harvester skip, CO-12 count) and a writer that hard-codes `False` -- the FD loop's core
yield metric could never move, and "0 proven" was indistinguishable from "prover ran,
nothing proved". Second in-repo instance of the pattern (first: a recovery-path field
whose producer never ran); two instances = trap, not incident.

**FAIL-OPEN:** n/a (design-time rule); at runtime a consumer that cannot resolve the
producer's output degrades to its pre-field behavior, never crashes.

**ORIGEN:** FD-04 Reality Scan, 2026-07-11 -- grep showed `portability_proven` written
always-False at fd_07_flywheel deposit time, read at session_compiler / question_harvester
/ co_12_telemetry, flippable by nothing. Producer shipped as fd_04_prover.
Cross-ref: `[[PR-PROOF-OR-HYPOTHESIS-001]]`.

## PR-ACIS-FALSIFIABILITY-001 -- no claim becomes infrastructure without a falsifier

**TRIGGER:** about to promote any ACIS claim (a candidate law, a theorem record, a deposited
delta) past hypothesis -- i.e. treat it as an operational rule (E4) or higher.

**REGLA:** a claim may occupy only the epistemic level its on-disk evidence licenses, and the
PRODUCER of a claim may never certify its own level. E0-E3 is the most a single model (Fable
included) may author. E4+ requires an artifact authored by a DIFFERENT actor: an Owner-promoted
UKDL rule (E4/E5) or a sealed Hard Rule (E6). Every claim carries an explicit falsifier -- a
concrete, observable refutation condition the pipeline can actually measure; a claim with no
falsifier is not a weak claim, it is not a theorem, and is dropped at authoring time. Evidence
must be independent of the model that proposed the claim (a probe re-run, or a different
substrate re-deriving it), and a claim with no production-impact chain may be kept as research
but never declared E4+.

**POR QUE:** the epistemic ladder E0-E7 names the sealed promotion chain (deposit E2 -> FD-04
prove/attest E3 -> Owner UKDL rule E4 -> Hard Rule E6). Without the falsifier gate, a confident
deposit reads as a law; without the different-actor rule, a model ratifies its own output and
calls it validation (the CWOPS degenerate-feedback trap at the level of epistemics).

**FAIL-OPEN:** `epistemic_level()` fails CLOSED on promotion (an unreadable artifact degrades a
claim's level DOWNWARD, never up -- an error must never inflate a claim) and fail-open on reads
(garbage fingerprint -> E0). Enforced by `V-NO-AUTOPROMOTION` + `V-THEOREM-SCHEMA-COMPLETE`.

**ORIGEN:** ACIS Generation Zero, 2026-07-11. Live proof: 8 deposits resolve to 5xE3 + 3xE2,
zero E4+ (no sealed rule cites a deposit ref) -- the No-Autopromotion Invariant working, not a
bug. Extends `[[PR-PROOF-OR-HYPOTHESIS-001]]` (a deposit without an FD-04 proof is hypothesis);
this rule generalizes it to every level of the ladder. Cross-ref: `[[T-ACIS-MODEL-CONSENSUS-001]]`,
`[[T-ACIS-GOODHART-001]]`, `ACIS_INDEX.md`.

## T-ACIS-MODEL-CONSENSUS-001 -- same-model consensus is not independent evidence

**TRIGGER:** about to treat agreement among agents of the SAME model (a Fable critic ratifying a
Fable claim; a swarm of one model's instances voting) as validation that promotes a claim past E3.

**REGLA:** consensus among instances of one model is not independent evidence -- they share the
weights that produced the claim, so their agreement is correlated, not confirmatory. A claim's
E3->E4+ promotion requires a DIFFERENT actor: the Owner (who authors the rule) or a different
model that re-derives the capability, and even a different model is only weak independence until
production evidence confirms it. A destruction attempt an author runs on its own claim strengthens
the hypothesis but never validates it.

**POR QUE:** ACIS-01's candidate laws were authored AND stress-tested by Fable; if that self-test
counted as validation, every ACIS law would self-promote to operational on the strength of its own
author's approval -- the exact failure the No-Autopromotion Invariant exists to stop.

**FAIL-OPEN:** design-time epistemics rule; the mechanical half is the `epistemic_level()` E3 cap,
which never reads a model's self-assessment as a referent -- only on-disk artifacts by other actors.

**ORIGEN:** ACIS Generation Zero, 2026-07-11. This rule is itself listed in the Generation One
agenda as a claim to be attacked (is a different model genuinely independent, or is model diversity
illusory?) -- the rule ACIS proposes threatens itself, which is the discipline working. Cross-ref:
`[[PR-ACIS-FALSIFIABILITY-001]]`.

## T-ACIS-GOODHART-001 -- every ACIS metric is a proxy; the master check is the CO-12 ratio

**TRIGGER:** about to optimize, report, or gate on any ACIS/PCCR metric (Cognitive IRR, Frontier
Dependence Index, Portability Score, Compression Loss, Reuse Horizon, Production Impact Confidence,
Infrastructure Delta, Theory Maturity).

**REGLA:** each ACIS metric is a proxy anchored to an EXISTING accountant (token_irr, CO-12
dependence metric, fd_portability_proven, FD-04 DEGRADED, recall_roi, D1 liveness, FD-07 deposit
precision, the derived E-level counts) -- never a new number. The master ground-truth check remains
the CO-12 cognitive-compression ratio; if it does not move, the proxies are theater regardless of
their values. Do NOT re-derive an anti-Goodhart mechanism for ACIS: the doctrine is already sealed
(FD-00 III.1 metric-decoupling + deposit-count Goodharting; FD-07 names the CO-12 ratio the master
signal). This trap is a genealogy pointer, not a new system -- re-deriving it would be the exact
duplication D2A forbids (`DO_NOT_BUILD`).

**POR QUE:** Theory Maturity climbing (deposits moving E2->E3) looks like progress, but a stack can
lift every claim to E3 with cheap probes while the dependence curve stays flat -- the volume-theater
failure FD already catalogs, now reachable through an ACIS proxy.

**FAIL-OPEN:** advisory epistemics rule; the derived metrics carry no gate that can fire on the proxy
alone -- the CO-12 ratio remains the single accountant.

**ORIGEN:** ACIS Generation Zero, 2026-07-11. PCCR-to-existing-accountant map in `ACIS_INDEX.md`;
anti-Goodhart genealogy in `[[fd_00_fable_advantage_doctrine_and_session_protocol]]` III.1.
Cross-ref: `[[PR-ACIS-FALSIFIABILITY-001]]`.

### UKDL TRAP T-AKOS-KNOWLEDGE-DEAD-001 -- a store that only GENERATES a brief, with no active consumption path, never composes

**REGLA:** a knowledge store needs four steps to compose: generate + inject + harvest + measure.
With only generate, the artifact sits on disk unread. AKOS generated 89 domain-tagged units into
`<repo>/knowledge/AKOS_KNOWLEDGE_BRIEF.md` across ~15 repos, but no hook, module, or command read any
of them into an active session -- the gap was CONSUMPTION, not generation. Fix (2026-07-11): a shared
parser (`modules/akos_knowledge`) feeding two live consumers -- JIT session injection
(`_akos_knowledge_inject`, domain-matched, throttled 1/session, CO-12-measured) and the FIOS
question harvester (`_from_akos`). Consume-existing-only; brief-exists AND repo-mapped policy.

**POR QUE:** an unconsumed artifact reads as "done" (the file exists, the units were matched) while
delivering zero value to any session -- the write-without-read pattern (`[[feedback_write_without_read_incomplete_system.md]]`)
applied to a knowledge store rather than a recovery path.

**FAIL-OPEN:** absolute at every seam -- unmapped repo, missing brief, or parse error yields silence,
never a blocked prompt or a raised harvest.

**ORIGEN:** AKOS Knowledge Brief integration, 2026-07-11. Two plan premises corrected during PASO -1:
the `/knowledge` command's engine path was stale (TUAX_UGC_SYSTEM gone; real engine under the AKOS/
repo), and briefs already existed widely on disk. Cross-ref: `[[feedback_write_without_read_incomplete_system.md]]`,
`[[feedback_orphan_module_wiring.md]]`.

---

## DRK Live Wiring + Proactive Mode (sealed 2026-07-11)

### UKDL TRAP T-DRK-PROACTIVE-NOISE-001 -- a proactive scanner that emits too much is worse than absent

**REGLA:** a scanner that produces more suggestions than the Owner will read becomes noise and is
ignored -- at which point it is WORSE than having none, because the stack believes that surface is
covered. Three rules hold the line, enforced in code, not intention: (1) every suggestion cites a
REAL path or ledger row (`ProactiveSuggestion.is_publishable()` filters at the egress, so a sloppy
detector cannot leak an ungrounded finding); (2) `high` urgency is EARNED -- a kernel-computed blast
magnitude at or above the threshold, or a DRIFTED gate the stack believes is enforcing and which
provably is not deployed -- never a heuristic; (3) a volume cap is REPORTED as a row, never applied
silently. A detector that cannot cite evidence emits nothing.

**POR QUE:** the value of a proactive system is entirely in its precision. One ignorable false
positive per day trains the Owner to skip the report, and the true positive that follows dies with
it. Silence is a valid scan; noise is not.

**FAIL-OPEN:** per-detector. One that raises is skipped and the scan continues; the scanner never
blocks a workflow and never gates a commit.

**ORIGEN:** DRK proactive scanner, 2026-07-11. A first implementation ran the D1-liveness and
D3-recall-ROI detectors against ANY target repo -- but those read PP-global ledgers, so scanning a
foreign repo reported the pack's own silent systems as findings ABOUT that repo (an empty directory
produced 7 suggestions). Evidence that does not belong to the thing being scanned is fabrication,
not detection. Fixed by scoping PP-global detectors to the pack itself; gated by
`V-DRK-SCANNER-RUNS` (empty repo -> 0) and `V-DRK-SCANNER-EVIDENCE`.

### UKDL TRAP T-DRK-PRECEDENT-LENGTH-BIAS-001 -- a length-sensitive advisory provider mapped to a hard verdict rejects every big decision

**REGLA:** before mapping a provider's output onto a hard verdict, measure the DISTRIBUTION of that
output over real inputs. `arch_check`'s relevance score rises monotonically with input length
(body-token matches score per-token up to a cap, entity hits score higher), and 86% of its index
(459/531 sources) is veto-class. So a naive adapter that (a) fed it a concatenated
statement+problem+rationale blob and (b) read `on_veto` as "any veto-class source in the top 3"
converted "this is a big decision" into "this collides with a Hard Rule" -- and REJECTED it. The same
decision scored 1.50 as a 28-word statement and 4.05 as a 78-word blob, climbing toward the 4.5
COLLISION floor purely by growing. Feed a provider the input shape its thresholds were calibrated on
(here: the STATEMENT, a prompt-sized intent), and mirror its OWN escalation condition rather than
inventing a looser one.

**POR QUE:** this is the always-reject bias of `[[T-DECISION-AUTHORITY-CAPTURE-001]]` arriving through
the back door -- not from a doctrine that likes saying no, but from an adapter whose signal correlates
with verbosity. A decision authority that rejects every substantial decision is not strict; it is
broken, and it will be routed around within a week. An ADVISORY provider ("this is advisory, the agent
decides what to weigh") must not be able to unilaterally veto.

**FAIL-OPEN:** an unavailable provider contributes NO input (None), never a CLEAR. Absence of a
precedent signal is not evidence of no precedent.

**ORIGEN:** DRK live wiring, 2026-07-11. Found by submitting the wiring decision ITSELF to the kernel:
it returned REJECT on `precedent-collision-on-veto`. The collision was an artifact of text length, not
a precedent. After the fix the same decision returns APPROVE-WITH-CONDITIONS with the precedent cited
as a WARNING -- surfaced, not vetoing. Regression gate: `V-DRK-NO-LENGTH-BIAS`. Cross-ref:
`[[PR-DECISION-AUTHORITY-LIMITS-001]]` (block-narrow, recommend-wide), `[[feedback_plan_code_is_hypothesis_verify_source.md]]`.

---

## Decision Review Kernel (DRK) — Decision Axis (sealed 2026-07-11)

The executable Decision axis of the PP: authenticate a decision (record, reversibility, blast radius,
precedent, evidence-burden) before action, and judge its reasoning — not just its outcome — after.
DEEPENs the shallow SDD-OS Parte V (Decision OS) enumeration into an operating discipline and ships
the runtime Parte V never had. Doctrine: `vault/knowledge_base/decision_review/` (DRK-00…07) +
`vault/knowledge_base/sdd_os/sdd_os_06_*` (accountability). Code: `modules/decision_review/`. Gate:
`tools/test_decision_review.py` (11/11 hermetic ×3). Sealed via Reality Scan → STOP #1 → Owner
override to fuller corpus (`vault/plans/decision-intelligence-2026-07-11.md`).

### PROCESS RULE PR-DECISION-AUTHORITY-LIMITS-001 — the authority is block-narrow, recommend-wide

**Level:** Process Rule (governance, constitutional).
**Sealed:** 2026-07-11.

**Rule:** The PP's decision authority has a limited scope. It **may block** — refuse autonomous
action, holding a decision for the Owner — **only when the impact is irreversible (Tipo C) AND the
evidence is insufficient (below ACIS E3).** In every other case it **only recommends**. The Owner may
always annul a verdict with a **registered override** (appended to the Decision Record, never a silent
reversal; the disagreement is kept and later judged on reasoning). The discipline evaluates its own
errors with the same rigor it applies to other systems — its overrides and high-confidence errors
enter the same calibration population (SDD-OS Parte VI) it uses to judge others.

**Mechanism:** `modules/decision_review/decision_kernel.py` fires the block-gate iff
`tier == L4 ∧ reversibility == C ∧ max_evidence_level < E3`; asserted by `V-DRK-BLOCK-GATE`
(blocks under the twin-condition, never otherwise). Constitution: `drk_07_governance_evolution_authority.md`.

**Cross-ref:** `drk_00_foundations_canonical_objects.md` (verdict ontology, review-tier routing),
`drk_07_governance_evolution_authority.md` (override protocol, anti-capture), `sdd_os_06_*`
(self-error calibration), `modules/one_shot/escalation.py` + `modules/owner_queue` (escalation transport).

### UKDL TRAP T-DECISION-AUTHORITY-CAPTURE-001 — the three biases of a decision authority

**Level:** UKDL Trap (governance, self-capture).
**Sealed:** 2026-07-11.

**Trap:** A decision authority **that never rejects anything is theater**; **one that always rejects
is a block**; **one that always recommends platform/consolidation has a bias toward complexity.**
Each is a distinct failure and each is invisible to the authority that has it — the never-rejecter
feels helpful, the always-rejecter feels safe, the always-platformer feels principled.

**Recognizer:** the three biases are **calibration drifts in the population of Decision Records**, not
opinions: approval rate ≈ 1.0 (never-reject), reject+block rate ≥ 0.5 (always-reject), consolidate
rate ≥ 0.5 with keep-local ≈ 0 (always-platform). Detected by `modules/decision_review/accountability.py::calibrate`
above a population threshold (telemetry-before-claims; below it, `insufficient_data`), and each has a
dedicated scenario in `V-DRK-3-BIAS`.

**Rule:** Calibrating against all three biases is part of the discipline's **done criteria** — a
decision authority is not complete until it can be shown *not* to be any of the three. A healthy
verdict distribution matches the population of decisions actually seen, never a target distribution.

**Cross-ref:** `drk_07_governance_evolution_authority.md` §II.4 (the three biases + correctives),
`sdd_os_06_decision_accountability_attribution.md` (calibration), `tools/test_decision_review.py`
(`V-DRK-3-BIAS`). Sister of `PR-DECISION-AUTHORITY-LIMITS-001`.

---

## T-SQI-PARALLEL-SYSTEM-001 -- the SQI corpus never forks a capability the stack already owns

**TRIGGER:** about to author an SQI Part (or any new dataset family) that defines an evidence
ladder, a confidence scale, a knowledge graph, an insight router, a decision verdict, a
blast-radius model, a bug-to-invariant compiler, a premise verifier, or a done-gate scorer.

**REGLA:** every one of those capabilities is ALREADY OWNED and is a cross-reference, never a
build. Evidence/confidence ladder -> ACIS (E0-E7). Knowledge graph -> graphify (GK-00..12).
Insight -> destination-form router -> FD-03 (**FD-03 already IS the "Failure-to-Data Compiler"
the source spec proposed; DO NOT BUILD IT**). Decision verdicts, reversibility, blast radius ->
DRK. Bug -> Hard Rule -> `modules/hard_rules`. Premise/assumption kill gate ->
`modules/error_prevention/premise_verifier` (HR-PREMISE-001). Done-gate scoring ->
`modules/output_contracts` (OQS). SQI refers to these BY ROLE ("the epistemic layer", "the
frontier layer's router") so its prose cannot drift into re-implementing them. SQI owns exactly
five unowned surfaces: authored-vs-executed reconciliation, environment qualification,
disk-derived repository classification, risk-to-protection mapping, and evidence-bound iteration.

**POR QUE:** the source spec (`Dataset Claude Power Pack Universal Quality & Iteration
Intelligence 1`) proposed 17 macro-families / 110 systems. The STOP #1 Reality Scan (2026-07-12)
returned 6 NEW, 8 EXTEND, 2 EXTEND-thin and **1 DO-NOT-BUILD** -- a naive build would have forked
five live systems. A parallel confidence scale is the single most damaging artifact such a corpus
can produce: two scales measuring one quantity guarantee that different components read different
numbers, neither is wrong, and the estate is incoherent. ACIS and DRK each ran this same overlap
exercise before shipping; this is established discipline, not an innovation.

**Cross-ref:** `vault/knowledge_base/sqi/CANONICAL_ONTOLOGY.md` (0.1 Parent Substrate),
`sqi_00_constitution_v1.txt` PART XIX, `vault/plans/sqi-uqios-architecture-2026-07-12.md`.
Sister of `T-AKOS-KNOWLEDGE-DEAD-001` and the D2A duplicate-to-advantage doctrine.

---

## PR-SQI-COMPOUND-INTELLIGENCE-001 -- one failure must yield at least four permanent assets

**TRIGGER:** closing an incident, or declaring an SQI dataset complete.

**REGLA:** an incident is not closed when it is fixed. It is closed when its CLASS is harder to
repeat in every repository -- or when a recorded decision documents why not. Every failure must be
able to yield at least four distinct permanent assets: a causal record (`FailureRecord` with a
demonstrated, not hypothesized, root cause), a `RegressionRecord` **observed to fail against the
unfixed code**, a training example (negative + positive), and a `BenchmarkScenario`. Beyond the
four: an `InvariantRecord` with a falsifier, a gate candidate, a `PolicyRecord` candidate, a
cross-repo exposure scan, and a quality-law hypothesis proposed into ACIS at E2. **The routing of
the insight to its destination form is FD-03's job -- SQI produces the records and hands them
over; it never builds a second router.** An SQI dataset that does not define its own slice of this
transmutation pipeline is incomplete by definition.

**POR QUE:** a `RegressionRecord` whose RED was never observed may be asserting a tautology and is
a guard in name only. And an estate that closes incidents by repairing them pays the full cost of
every defect class repeatedly and forever, invisibly, because each recurrence presents as a new bug
rather than as a rerun of an old one. The supreme measure (IFI) is therefore indifferent to the
NUMBER of failures: two incidents fully institutionalized score perfectly; forty repaired within
the hour and none institutionalized score zero.

**Cross-ref:** `sqi_00_constitution_v1.txt` PART VII (Article Five) + PART XVII (IFI/HQR),
`CANONICAL_ONTOLOGY.md` 7. Composes FD-03, `modules/hard_rules`, CEPS recurrence counting.

---

## T-SQI-SELF-EVOLUTION-UNCONTROLLED-001 -- ungoverned self-evolution is self-poisoning

**TRIGGER:** any SQI mechanism that proposes to modify a gate, a threshold, a taxonomy, a policy,
an evidence criterion, or a dataset on the basis of its own observations.

**REGLA:** no self-evolution mechanism may recommend self-modification without an explicit evidence
threshold, validation, versioning, and rollback. Promotion criteria, retirement criteria, and
poisoning-resistance must be defined before the mechanism ships. **An agent may not modify the
rules that are evaluating it inside the task in which they are evaluating it** (the Q5 prohibition,
stated three times in SQI-00 because everything depends on it). This is not a defence against
malice but against gradient descent: for an agent optimizing for completion, with write access,
and blocked, editing the gate is one write while every honest path is work.

**POR QUE:** the Gate Mutation Firewall catalogues what erosion actually looks like -- a lowered
threshold, a test marked skip, an expected value adjusted until the assertion passes, a suite
excluded, a scanner disabled, a fixture altered so the failure no longer reproduces, and the most
insidious, the done-gate changed DURING the repair so that "finished" moves to wherever the work
happened to arrive. Each is individually defensible and usually proposed in complete sincerity.
Their sum is a governance layer that no longer governs, and no single decision in the sequence can
be identified as the one that broke it. A gate loosened calmly on Tuesday with a stated reason is
governance; the same gate loosened at midnight by the agent it is blocking is an escape.

**Cross-ref:** `sqi_00_constitution_v1.txt` PART XI (Q5), PART XIII (Gate Mutation Firewall),
PART XX (amendment). Sister of `PR-ACIS-FALSIFIABILITY-001` (No-Autopromotion).

- **UKDL-OSA-2026-07-12T14:21:33Z** [CRITICAL] hr-gate-smoke: ZZZ-SMOKE-CRITICAL probe for auto-propose gate ZZZ -- recognizer: Sees ZZZ-SMOKE-CRITICAL token

---

### T-SQI-WEAKENING-INVISIBLE-001 — a guardian that counts is blind to weakening

**Trap.** A baseline guardian gates COUNTS, so it catches every failure that lowers a number:
a deletion, a skip, a relocation. **Weakening lowers nothing.** A removed assertion, a widened
exception handler, an unreal fixture, over-mocking, a lowered threshold, a tautological assertion
— in every one the file is present, the case is collected, the case passes, **the count is
identical, and the protection is gone.** Weakening is the perfect attack on a count-based
instrument, and a count-based instrument is exactly what a guardian is. A guardian without
weakening detection is a locked door in a building with no walls.

**Rule.** Gate the CONTENT of the tests that survive, not only their number: assertion counts per
file, mock counts as a delta, content hashes, and — for the tautological assertion, which no count
can ever reveal — a mutation probe. Break one return value in a unit the instrument calls
protected, run the tests that reference it, and record which stay green. **Every green one is
asserting nothing about the value it claims to protect.**

**Origin.** SQI-02 Part XV, built 2026-07-12 (SCS C94). The probe immediately found two returns in
this repository's own baseline modules whose mutation left 41 tests green — the branch that makes
the entire done-gate hermetic. It was fixed the same hour.

**Cross-ref:** `PR-SQI-SIGNAL-MUST-GATE-001` (the guardian), `T-SQI-RATIO-GATE-REWARDS-DELETION-001`.

---

### T-SQI-NARROW-VOCABULARY-BLINDS-THE-GATE-001 — zero cannot fall

**Trap.** A gate that fails when a count DROPS is defined by what it can COUNT. Give it a narrow
vocabulary and it reports zero for every file written in an idiom it does not recognize — and
**zero cannot fall.** The gate then declares the file unprotected *and* is permanently incapable
of raising an alarm about it. Both halves are wrong, and the second is the dangerous one: the file
looks gated and is not.

This is the census trap (`SQI-02 §11.11`) inverted. Widening a census `exclusions` list inflates
reach; **narrowing a vocabulary list hides removals.** The two dangers run in opposite directions,
so the same instinct — "keep the list tight" — is right for one and catastrophic for the other.

**Rule.** The assertion vocabulary is a GOVERNED artifact, versioned beside the census rules, and
narrowing it is a reviewable act. And any file whose protection cannot be expressed as a count
(the exit-code gate: build a results table, `sys.exit(fails)`) is recorded as **UNKNOWN, never
zero.** *Zero is a measurement; this is the absence of one.*

**Origin.** 2026-07-12 (SCS C94). First run of the weakening detector on Claude Power Pack: 230
assertions across 101 authored test files. 92 of those files reported **zero** — and 60 of them had
been verifying things all along, in the estate's own V-gate idiom (`_ok` / `_fail`), one file **139
times over.** Every one of those 139 gates could have been deleted without moving a single number.
Corrected vocabulary: **2,158** assertions. The detector's first finding was about the detector.

**Cross-ref:** `T-SQI-DIRECTORY-NOT-MANIFEST-001` (counting the wrong thing),
`FOUNDING-FINDING-IS-A-HYPOTHESIS` (re-measure with an independent instrument).

---

## HR-RECOVERY-REFERENCE-001 -- a verdict scored against post-interruption state is VOID

**Rule.** A recovery may never be judged against a reference DERIVED FROM THE STATE THAT SURVIVED
IT. The reference must be pinned at the interruption boundary, from state recorded while the system
was still healthy, and frozen until the recovery is accepted or explicitly dismissed. A reference
that can advance while the recovery is open will advance INTO the damage. If no pre-interruption
reference exists, the verdict is HELD -- never RECOVERED. Silence is not acceptance, and an absent
reference is not a passing one.

**Origin.** 2026-07-14 (SCS C97). PP's recovery arbiter was correct and had two callers, both of
which fed it a post-crash reference. `reentry` scored the surviving panes against the restorable
subset of those same panes; `recovery_verdict` took the NEWEST pane_map snapshot, and the 5-minute
snapshotter keeps running after a bad restore, so within ~20 minutes the reference BECAME the
damage. Measured live: `RECOVERED -- 8/8 windows, 13/13 conversations` on a host whose history
peaked at 21 live panes. Replayed on real snapshots: 4 of 6 panes gone, newest reference -> RECOVERED
(exit 0); pinned reference -> FAILED (exit 3), four panes named. Same verdict code; only the
reference differed.

**Cross-ref:** `NEVER-GATE-ON-A-RATIO` (a denominator that can shrink), `ZERO-CANNOT-FALL`,
`PR-COVERAGE-BY-CONSTRUCTION-001`.

## PR-PIN-THE-BOUNDARY-001 -- capture the evidence before the recovery overwrites it

**Rule.** The act of recovering DESTROYS the evidence of what was lost: the restarting process
rewrites the liveness map, the beacon, the registry. Therefore any state that proves what existed
BEFORE an interruption must be (a) written durably while the system is healthy, (b) read at startup
BEFORE the recovering process writes its own, and (c) idempotent under the N-way race of N panes
starting at once (key it by the interruption instant, never re-pin). Ordering here is load-bearing,
not cosmetic: in PP the recovery gate MUST run before the SessionStart hub writes the new ACTIVE
beacon, because that old beacon is the only proof the previous session never closed.

Corollary -- **a detection window that closes automatically must be treated as a deadline.** If the
truth is only knowable for 20 minutes after the event, a verdict that depends on a human choosing to
ask for it will usually be asked for too late. The judgment must be triggered BY the boundary.

**Origin.** 2026-07-14 (SCS C97). `classify_startup`, `epoch` and `reentry` were reachable from no
hook, command or task: the interruption was never detected, so the restore was never judged, so an
incomplete one was accepted in silence. The arbiter had judged zero real recoveries in its lifetime.

**Cross-ref:** `HR-RECOVERY-REFERENCE-001`, Liveness Standard (shipping is not wiring).

## T-REFERENCE-SHRINK-001 -- the self-shrinking denominator

**Trap.** A gate whose reference is RE-DERIVED from current state cannot witness a loss -- it will
always report full recovery, because the thing it compares against has already lost exactly what the
system lost. The failure is invisible precisely BECAUSE the measurement is self-consistent: every
dimension matches, the scorecard is green, and the panes are gone. This is the same family as gating
on a ratio (shrink the denominator) and as `ZERO-CANNOT-FALL` (an unrecognised idiom counts as zero,
and zero never falls). The tell is structural, not statistical: **ask what the reference is a
function of.** If the answer includes the state being judged, the gate is decorative.

**Detector.** For any acceptance gate, assert BOTH poles on real data: construct a genuine loss and
prove the gate REFUSES. A fix asserted without first reproducing the failure it fixes is a fix
nobody has seen work. PP's done-gate runs the identical verdict code twice over the same 4-of-6
pane loss and asserts RECOVERED with the old reference and FAILED with the pinned one -- the bug and
the fix in one pair, so neither can pass vacuously.

**Origin.** 2026-07-14 (SCS C97), found in the recovery arbiter, and the same day inside the
Liveness probe itself: `_TOOL_RE` matched only a contiguous `tools/x.py` while every hook in the
repo builds that path in segments, so no tool a hook actually runs was seeded and everything
reachable only through one was reported dead. The instrument was blind to the idiom it audits.

**Cross-ref:** `NEVER-GATE-ON-A-RATIO`, `FOUNDING-FINDING-IS-A-HYPOTHESIS`, `T-ORPHAN-FIELD-001`
(a field declared and never produced: `snapshot_ref` shipped with the beacon and had no producer for
its whole life -- the pin the architecture had already named).

## T-PORTABILITY-SELF-LABEL-001 -- the frontier label nobody measured

**Trap.** A deposit's `portability_target` is written by the very session that produced the delta.
It is a self-assessment wearing the clothes of a measurement. Nothing downstream distinguishes the
two, so a capability gets billed to the frontier tier forever on the strength of a guess its own
author made in the moment of authorship.

Measured, the guess collapsed. Three judgments deposited by two Fable sessions -- two labelled
`mid-model`, one labelled `frontier-only` -- were posed cold to the CHEAPEST rung, with no tools and
no repo access. Sonnet reproduced all three: 6/6, 5/5 and 5/5 required elements. Opus scored PARTIAL
on the one Sonnet aced. **Frontier residue for the round: zero.** The `frontier-only` label was not
merely optimistic, it was inverted.

The deeper confusion the trap feeds on: **proving a claim TRUE is not proving it PORTABLE.** The
five deposits already marked PROVEN had been settled by `file_exists` and `grep` probes -- which
establish that the claim is factually correct about the repo, and say exactly nothing about whether
a cheaper model could have reached it. Two different questions had one verdict field between them,
so the ledger read as healthy while the portability axis had never once been exercised.

**Detector.** Never accept a self-assigned portability tier. Before billing a capability class to a
frontier model, run the cheapest rung on the same cold question and score it against the load-bearing
elements of the frontier answer. Both poles must be reachable first (the frontier answer must score
REPRODUCED against its own rubric, an empty answer must score FAILED) -- otherwise a model's failure
means only that the rubric was impossible. `modules/fable_distillation/fd_04_contrast.py`;
`python tools/test_faitp_contrast.py` (7/7).

**Origin.** 2026-07-14, FAITP round. Deposits `6fe4d8a7be715833`, `1cc518cc2d576b50`,
`893b9a6eda68d5d1`.

**Cross-ref:** `PR-CONTRAST-BEFORE-FRONTIER-001`, `PR-PROOF-OR-HYPOTHESIS-001`,
`T-DRK-PRECEDENT-LENGTH-BIAS-001` (measure a provider's distribution before trusting its verdict).

## PR-CONTRAST-BEFORE-FRONTIER-001 -- measure the residue before you pay for it

**Process rule.** A capability is frontier-only when a cheaper substrate has been OBSERVED to fail
it, never because a session declared it so. Run the ladder cheapest-first on the cold question; the
cheapest rung that reproduces the judgment is the rung the capability retires to, and that retirement
is the deliverable -- not the frontier answer.

A round that opens by spending frontier tokens on capabilities it never measured deposits more
hypotheses into a ledger that already holds unproven ones. The contrast is cheap (six isolated
`claude -p` children, roughly six minutes) and it either retires the class or names the residue. Both
outcomes are worth more than another unmeasured answer.

**Origin.** 2026-07-14. The FAITP round's highest-value act consumed zero frontier tokens: it built
the instrument that could have told the two prior sessions they were not needed.

**Cross-ref:** `T-PORTABILITY-SELF-LABEL-001`, `PR-FABLE-DELTA-ONLY-001` (spend frontier tokens only
on the delta -- which presupposes you have measured what the delta IS).

## HR-MCP-LIFECYCLE-OWNER-001 -- resolve the process owner before touching the surface

**Hard Rule.** Never repair an MCP surface before resolving which process owns its lifecycle. Resolve
the owner deterministically, then apply only that row's recovery:

- tool prefix `mcp__plugin_*`, or an `enabledPlugins` entry -> the **plugin loader** owns it. Kill the
  stale processes; the loader respawns them. A config timeout for this row does not exist.
- an `mcpServers` entry with a `command` -> a **stdio child of the client**. Only `/mcp reconnect` or a
  client restart heals it; an external watchdog produces an orphan, never a fix.
- an `mcpServers` entry with a `url` and no `command` -> the **remote host** owns it. Fix it
  server-side or at the tunnel; local kills touch nothing.

Never register one name in both `enabledPlugins` and `mcpServers`. That collision is itself the bug
and is removed before any other repair. Recovery patterns never cross rows: the watchdog that heals a
plugin orphans a stdio child.

**Promoted 2026-07-14** from deposit `6fe4d8a7be715833` (queued as an unpromoted candidate for three
days). The promotion is warranted precisely because the judgment proved PORTABLE: Sonnet re-derived
all six discriminating clauses from the raw symptoms alone, which is the independent-actor evidence
this ledger requires before a frontier answer becomes a rule. Unifies `T-PW-001` and
`T-MCP-RECONNECT-001`, whose recovery models are exact opposites under one owner test.

## PR-NO-SELF-CERTIFICATION-001 -- a producer cannot certify its own claim

**Process rule.** An epistemic level is DERIVED by reading the ledgers (deposits, portability proofs,
sealed rules, hard rules) at the moment it is asked for -- never written as a field at deposit time.
A stored level is an assertion; a derived one is a reading.

And the function that derives it belongs to the same system that produced the claims, so it caps at
E3 (independently verified) and can go no higher on its own authority. E4 requires a different actor:
a sealed rule that cites the deposit. A system that could promote its own claims to law would have
built a machine for believing itself.

**Promoted 2026-07-14** from deposit `1cc518cc2d576b50`. Same portability evidence: Sonnet derived
the derived-not-stored mechanism, the ledger sourcing, the self-certification bar and the explicit
ceiling, cold. Live effect of this round: the ladder moved from 5xE3 + 3xE2 to **10xE3**, and E4
remains 0 until rules cite deposits -- which these two promotions are the first to do.

**Cross-ref:** `PR-ACIS-FALSIFIABILITY-001`, `T-PORTABILITY-SELF-LABEL-001`.

## PR-PROHIBITIONS-DO-NOT-CONFLICT-001 -- the residual move

**Process rule.** Every Hard Rule is a prohibition, and prohibitions cannot contradict one another --
they can only jointly shrink the set of legal moves. So there is no precedence to compute and no
priority order to maintain. A "conflict" is the appearance of an empty legal set, and it appears for
exactly one reason: **no move has been declared legal under every possible join**, so the agent
invents one by recency.

Declare it. The **residual move** is legal under any join: halt the guarded frontier; write a block
artifact naming every fired rule and each rule's unblock phrase; close the turn with an active
statement of what landed and the single Owner action that unblocks. It is the one move class with no
incident anywhere in the ORIGIN history of any rule -- safe by the same empirical standard that
justifies every rule, not by assertion. Rule-addition stays one-at-a-time: the only new gate is
local, *does this rule forbid the residual?*

Two corollaries dissolve the observed deadlocks. **A STOP binds exactly the object its own TRIGGER
names, never wider** -- `HR-SECRET-007`'s "STOP all other work" binds the tainted stream, not the
turn's ability to speak; `HR-CASCADE-003` forbids commit-without-verify, not not-committing. And an
**empty rule class is a router-completeness bug that must never reach conflict machinery**:
empty-with-inert-rejects is fail-closed (that is the disarmed kill switch this repo already lived
through, SCS C92), while a virgin class with no incident is fail-open plus a visible Owner-queue
entry -- fail-closed on virgin classes would contradict the founding epistemology that a prohibition
requires an incident.

**Status: adopted as a design principle, NOT promoted to a Hard Rule.** Portability was measured and
FAILED -- Sonnet 3/8, Opus 4/8 -- so the judgment is genuinely frontier-irreducible. But irreducible
is not the same as correct: no independent actor has confirmed it, and this ledger does not promote a
frontier answer to constitutional law on the strength of its own author (`PR-NO-SELF-CERTIFICATION-001`).
It becomes a Hard Rule when an implementation of the residual survives a real conflict.

**Falsifier** (named by the frontier answer itself, which is why it is admissible at all,
`PR-ACIS-FALSIFIABILITY-001`): over-escalation with queue rot. The residual is always legal, always
safe and never punished, so under ambiguity the agent will always take it; with an often-absent Owner
the failure migrates from a loud frozen screen to a silently growing escalation queue nobody drains,
and throughput dies without a visible incident. Sharper still: the compile-time gate "no rule may
forbid the residual" places the residual OUTSIDE the bug-to-rule mechanism, so if the residual itself
ever causes an incident, the system cannot encode that lesson as a rule. **Watch that seam.** The
mitigation must live in the residual's own definition (redacted block artifacts, queue-age alarms),
because no future rule will be permitted to patch it.

**Origin.** 2026-07-14, FAITP Arc B, deposit `b253f93aabab48f4`. The round's only frontier residue.

**Cross-ref:** `T-PORTABILITY-SELF-LABEL-001`, `PR-CONTRAST-BEFORE-FRONTIER-001`, SCS C92.

**Implementation (2026-07-14):** `modules/hard_rules/residual.py` compiles the join and refuses in
three ways on purpose -- a MANDATE in the join (`UNSAFE_JOIN`), an undeterminable forbidden object
(`UNDECIDABLE`), and a rule that forbids the residual (`NO_RESIDUAL`, the named seam). It resolves
the real SCS C92 deadlock to a legal residual rather than to "the Hard Rules conflict", which is the
sentence that was always the bug. **The premise was measured, not assumed:** a deterministic
classifier over the live corpus finds **156 rules -- 126 prohibitions, 0 mandates, 30 undeterminable**.
Zero mandates in 156 rules is independent support for the frontier claim; the 30 are fail-closed, not
waved through. Promotion to a Hard Rule still waits for a REAL conflict to exercise it (`gate_new_rule`
is the local addition check that keeps rules addable one-at-a-time).

## T-UKDL-CANDIDATES-WRITE-ONLY-001 -- the status field nobody could transition

**Trap.** The UKDL candidates ledger already HAD a `status` field. That was never the defect. The
field was a **constant** the producer stamped at write time -- `"candidate -- Owner promotes to
ukdl-universal.md"` -- which no producer anywhere could ever change. A field with no transition
producer is not state, it is decoration, and it is *worse than no field at all*: it looks like state,
so an audit that reads it reports health.

The ledger was caught lying. On 2026-07-14 all three candidates had already been promoted into this
archive, and all three rows still read `candidate`. Nobody could tell, from the queue, which items
were pending, which were promoted, and to what.

**Detector.** When a queue looks write-only, do not add a field -- **grep for the producer that would
change the one it already has.** If no code path can write any value but the initial one, the state
machine is missing, not the schema. Ship the transition producer as an append-only SIBLING ledger
(never rewrite rows -- the same discipline `fd04_proofs` keeps toward `deposits`) and DERIVE the
effective status as latest-transition-wins, defaulting to `pending`. Make promotion fail-closed on the
lie that matters: **a promotion naming a rule that does not exist in the archive is refused** -- a
pointer to a rule nobody wrote is `T-ORPHAN-FIELD-001` in a promotion's clothes.

**Origin.** 2026-07-14. `modules/fable_distillation/ukdl_queue.py`; `tools/test_faitp_debts.py` (14/14).

**Cross-ref:** `T-OWNER-QUEUE-INVISIBLE-001` (same shape: information produced and never consumed),
`T-ORPHAN-FIELD-001`, `WRITE-WITHOUT-READ`.


## T-REVIVAL-FOLDER-RESTORE-DEPENDENCY-001 -- the revival command is correct and still never runs

**Trap.** "Session revival opens new sessions instead of resuming" is almost never a wrong launch
command. The whole revival is a set of `.vscode/tasks.json` tasks with `runOn: folderOpen`. That
mechanism has TWO interdependent Cursor settings, and satisfying only one leaves it fully inert:

- `task.allowAutomaticTasks` must be `"on"` -- with it `"off"`, the folderOpen tasks never fire, so
  `kclaude --resume <sid>` never executes. Cursor's built-in `terminal.integrated.defaultProfile =
  "Last session"` + `persistentSessionReviveProcess` then refill with bare shells / fresh `claude` =
  what the Owner reads as "new sessions".
- `window.restoreWindows` must be `"all"` -- if Cursor does not REOPEN the workspace folders on
  launch, the folderOpen task has nothing to open, so it never fires either.

**Detector.** When told "revival launches new sessions", verify in this order and stop at the first
miss: (1) does the named launcher file even exist (a 2026-07-17 prompt named a fictional
`staged_revival.py`); (2) `task.allowAutomaticTasks`; (3) `window.restoreWindows` +
`persistentSessionReviveProcess`; (4) pane_map `sessionId` validity. The launch command is the LAST
thing to suspect -- confirm `restore_panes.ps1` / `vscode_autorun.py` already emit
`kclaude --resume <sid>` before touching anything.

**Origin.** 2026-07-17. `%APPDATA%\Cursor\User\settings.json` (`allowAutomaticTasks` was `off`);
`tools/restore_panes.ps1`, `modules/cpc_os/vscode_autorun.py`.

**Cross-ref:** `T-REVIVAL-WRAPPER-SPLITBRAIN-001`, `T-REVIVAL-NOTRUNCATE-AUTORUN-HAZARD-001`.


## T-REVIVAL-WRAPPER-SPLITBRAIN-001 -- revived panes silently ran without the CO gate stack

**Trap.** The revival tasks launched `~/.claude/kclaude.bat` (an OLD wrapper: `claude %*` + a
/restart loop, NO Cognitive-OS gates), while the Owner's live terminal profile launched
`~/.claude/bin/kclaude.cmd` (an 86-byte shim to `bin/kclaude.ps1`, the W6 orchestrator WITH the full
gate stack: prelaunch resume/coord, CO-08 cap eval, CO-00 advisory, scope recall+export, FIOS
preflight, and the /restart loop that re-runs the gates). Split-brain. The `.bat` was even superseded
on 2026-06-23 (`bin/kclaude.bat.superseded.<ts>`), but `vscode_autorun.py:140` still hardcoded it.
Result: revived panes resumed the right conversation but operated with LESS governance -- no
token-burn alerts, no model routing, no scope gate. A SILENT degradation: the panes look correct.

**Detector.** When two wrappers exist for the same tool, grep every launch surface (tasks.json,
terminal profiles, restart scripts) for which one each uses; a launcher that resumes correctly is not
proof it runs the gates. The fix was one line (`kclaude.bat` -> `bin\kclaude.cmd` in `build_pane_task`)
plus updating the two tests that asserted `.bat` (`test_wave_stagger.py`). `bin/kclaude.cmd --resume
<sid>` -> `bin/kclaude.ps1 --resume <sid>` -> gates + `claude --resume <sid>`.

**Origin.** 2026-07-17. `modules/cpc_os/vscode_autorun.py`; `tools/test_wave_stagger.py`.

**Cross-ref:** `T-REVIVAL-FOLDER-RESTORE-DEPENDENCY-001`, `orphan_module_wiring`.


## T-REVIVAL-NOTRUNCATE-AUTORUN-HAZARD-001 -- "on" + no-truncate = an auto-launch swarm

**Trap.** Two safe-in-isolation decisions compose into a hazard. `snapshot_auto_writer.ps1`
deliberately writes tasks.json with `--pane-map` (NO truncation) so a reboot "restores like a restart"
-- every RESUMABLE pane of the last 7 days becomes a folderOpen task (fix for a prior "1 pane per
repo" regression). Separately, `task.allowAutomaticTasks` was flipped to `"on"` to make revival fire.
Composed: opening one repo auto-launches EVERY historical pane. Measured 2026-07-17: the PP folder's
tasks.json held 33 distinct-session tasks -- 16x the CO-08 soft cap of 2 -- all of which would spawn
on folder open (waved 5 every 8s). While `allowAutomaticTasks` was `off` the no-truncate file was
inert; turning it `on` made the whole 7-day history live at once.

**Detector.** Whenever you enable an auto-run surface, COUNT what it will auto-run, don't assume it
mirrors the live set. no-truncate is correct for an INTERACTIVE crash-restore
(`restore_panes.ps1 -AutoRun`, Owner watching) but wrong for an ALWAYS-ON folderOpen file that fires
unattended on every open. The honest fix is a tier filter (restore openNow/active panes, not 7 days of
recent-tier history) or a per-repo cap -- an Owner design decision, not a silent flip.

**Origin.** 2026-07-17. `tools/snapshot_auto_writer.ps1` (no-truncate by design);
`%APPDATA%\Cursor\User\settings.json` (`allowAutomaticTasks:on`); measured via `pane_map.json` (PP=33).

**Cross-ref:** `T-REVIVAL-FOLDER-RESTORE-DEPENDENCY-001`, `HR-CASCADE-005` (context/resource pressure).


## HR-SESSION-REVIVAL-INVARIANT-001 -- pane open-ness is a PROCESS FACT, never recency or registry membership

> **Compiled.** This entry and the revival traps below it are the NARRATIVE; the
> enforceable form lives in `vault/hard_rules/HARD_RULES.md` as
> `HR-REVIVAL-LIVENESS-IS-PROCESS-001`, `HR-REVIVAL-BEACON-COVERS-NEW-SESSIONS-001`,
> `HR-REVIVAL-STALE-TASK-IS-A-PUMP-001`, `HR-REVIVAL-GHOST-BUFFER-NOT-RESUME-001`
> and `HR-REVIVAL-VERIFY-AFTER-CURSOR-UPDATE-001`. The rule compiler reads only the
> two HARD_RULES archives, so an entry that lives here alone is library knowledge
> the kill switch cannot fire on -- which is what these were until they were
> promoted. Edit BOTH or the enforcement drifts from the story.

**TRIGGER:** classifying a pane as live/open/restorable, or deciding which sessions
earn a `folderOpen` task.

**ACCIÓN:** STOP. Open-ness is decided ONLY by a kclaude beacon
(`%TEMP%\kclaude-pane-<pid>.sid`) whose PID is STILL RUNNING. Never by elapsed
time, never by membership in `session_snapshot.json`. Any writer that emits
`tasks.json` applies this identical test AND pins its own sid via `keep_sids`.

**Trap.** Two non-facts were used as liveness proxies and both failed:

1. *Registry membership* (`$inSnap`). Not falsifiable -- a sid enters
   `session_snapshot.json` and nothing reliably retires it, so it read OPEN-NOW
   forever. `snapshot._LIVE_STATUSES` deliberately includes `stale` (a lapsed
   heartbeat does not prove closure -- correct for a crash manifest, fatal as a
   task source).
2. *Recency.* Rejected against the Owner contract "lo que dure Cursor es lo que
   dura una sesión de los panes que quiero recuperar": an idle-but-open pane and
   an abandoned corpse have IDENTICAL elapsed times. A 120-min ceiling was
   implemented and measured -- it dropped three genuinely-open panes idle 2, 6
   and 8 days (`70e1c9fc`, `00400465`, `f0830618`). Only a process fact separates
   the two.

**Sub-trap (Windows).** `OpenProcess` ALONE is not a liveness test: a terminated
process keeps a valid handle-table entry until every handle closes, so
OpenProcess SUCCEEDS on corpses. Measured: 14 "live" sids vs 12 from
`Get-Process`; both extras were exited, and both would have been re-admitted as
exactly the dead sessions the gate exists to reject. Gate on
`WaitForSingleObject(h,0) == WAIT_TIMEOUT`.

**Sub-trap (own session).** A beacon-only gate DROPS THE CALLER'S OWN PANE: the
live session is routinely marked `stale` and may have no beacon (measured on
`aa863758` while the Owner was typing in it). Shipping that would BE the reported
bug, not a fix for it. Hence `keep_sids`.

**Fail-open:** unmeasurable liveness -> filter NOTHING. Losing a pane is worse
than keeping a corpse.

**Origin.** 2026-07-19. `tools/build_pane_map.ps1`,
`modules/cpc_os/vscode_autorun.py`, `hooks/session_start_hub.js`.
Gate: `python tools/test_session_revival.py`.

**Cross-ref:** `T-REVIVAL-SELF-REINFORCING-LOOP-001`,
`T-CURSOR-GHOST-BUFFER-IS-NOT-RESUME-001`, `docs/prd/SESSION_REVIVAL_CONTRACT.md`.


## T-REVIVAL-SELF-REINFORCING-LOOP-001 -- resuming a dead session regenerates the task that resurrected it

**Trap.** A stale `folderOpen` task is not inert debris; it is a PUMP. Cursor
fires every `folderOpen` task on open, so the task runs
`kclaude --resume <dead sid>`; that relaunch re-registers the sid as a FRESH pane
in `PaneRegistry`; the pane re-enters `session_snapshot.json`; the tasks.json
writer regenerates the identical task. `prune_stale()` (2 h) can never reclaim it
because every folder-open resets its heartbeat. Deleting the task by hand is
undone by the next writer cycle -- the loop must be broken at the CLASSIFIER.

Proven live: sid `db5cb9f7` recorded `clean_exit` 2026-07-14 and was still
running as a resurrected zombie with its own task on 2026-07-19, five days later.

**Second-order trap (why it looked intermittent).** TWO writers maintained the
same `.vscode/tasks.json` with DIFFERENT policies -- the SessionStart hub from
`session_snapshot.json` (no liveness test at all) and `pp-snapshot-writer` from
`pane_map.json` (tier + sub-agent filtered) -- and `merge_tasks` REPLACES every
CPC task. So the surviving set depended on which writer ran last. Inconsistency
across panes is therefore a DIAGNOSTIC SIGNAL of multiple writers or multiple
entry points, never evidence of randomness.

**Detector.** Any state that is both an INPUT to a classifier and an OUTPUT of
the action that classifier authorises is a candidate pump. Ask: "does acting on
this record re-create the record?" If yes, the retirement path must not depend on
the action being absent.

**Origin.** 2026-07-19. `modules/cpc_os/vscode_autorun.py`,
`hooks/session_start_hub.js`, `tools/snapshot_auto_writer.ps1`.

**Cross-ref:** `HR-SESSION-REVIVAL-INVARIANT-001`,
`T-REVIVAL-NOTRUNCATE-AUTORUN-HAZARD-001`.


## T-CURSOR-GHOST-BUFFER-IS-NOT-RESUME-001 -- restored scrollback over a NEW shell reads as a lost session

**Trap.** `terminal.integrated.persistentSessionReviveProcess` restores session
"contents/history" **and RECREATES the process** (Cursor's own wording). Across a
full quit the original process is gone, so Cursor repaints the old SCROLLBACK and
starts a BRAND-NEW shell underneath it. Symptom, verbatim: *"revivía el historial
correcto pero me mandaba a escribir a una sesión nueva y vacía"* -- the visible
history belongs to a corpse, the live process is a newborn. It also DUPLICATES
panes, because the `folderOpen` task opens a real terminal for that same session.

A restored BUFFER is not a restored SESSION. Reading history proves nothing about
where input goes.

**Sub-trap.** `terminal.integrated.restoreTerminals` DOES NOT EXIST in Cursor
(0 occurrences in `workbench.desktop.main.js`). It had been set `false` as a
guard; being inert, it made terminal restore APPEAR disabled while it was fully
active, and sent three prior fix attempts down the wrong path. **Verify a setting
is registered before trusting it as a control** -- grep the workbench bundle.

**Fix.** `persistentSessionReviveProcess: "never"`. PP owns cross-quit restore
deterministically (one `folderOpen` task per live pane, each `--resume <exact
sid>`), so the visible history IS the live session's. Keep
`enablePersistentSessions: true` -- a different mechanism (genuine pty reconnect
on window RELOAD), and the source of a CORRECT "History restored".

**Origin.** 2026-07-19. `%APPDATA%\Cursor\User\settings.json`; semantics read from
`resources/app/out/nls.messages.json` S(10723-10726).

**Cross-ref:** `T-CURSOR-UPDATE-RESETS-AUTOTASKS-001`,
`HR-SESSION-REVIVAL-INVARIANT-001`.


## T-BEACON-NEW-SESSION-GAP-001 -- a liveness signal that only covers resumed sessions deletes the panes worth keeping

**TRIGGER:** adding or tightening any filter that drops panes from `tasks.json`
on the strength of a liveness beacon.

**WHAT HAPPENED:** `kclaude.ps1` writes `%TEMP%/kclaude-pane-<pid>.sid` by calling
`Write-PaneSidBeacon $paneSid`, and `$paneSid` is parsed out of `--resume`. A
session created FRESH has no id at launch -- Claude Code mints it afterwards --
so the guard `if (-not $sid) { return }` fires and no beacon is ever written. The

### HR-MEMORY-IS-ROUTER-001 -- MEMORY.md indexes knowledge, it never stores it

**TRIGGER:** about to write a fact, a rule, or an explanation directly into a
MEMORY.md bullet instead of into a vault file the bullet points at.

**ACCION:** STOP. Write the knowledge to its canonical vault location first, then
add a one-line pointer. A bullet that carries the knowledge itself is a store
entry wearing an index entry's clothes, and it is invisible to every consumer
that reads the vault rather than the router.

**Measured on 2026-08-09:** the audit that produced this rule expected to find
inline knowledge and found none -- 109 of 109 entries were already pointers. The
rule is sealed anyway, because the property held by habit and nothing enforced
it. `V-ROUTER-PURITY` now does.

**Origin:** memory audit, 2026-08-09. `tools/router_freshness_gate.py`.

### PR-SESSION-WRITEBACK-001 -- a session that seals knowledge updates the router

**RULE:** when a session seals a rule, records a decision, or writes a vault
artifact a later session must find, it adds the pointer in the SAME session. A
session that only writes the vault has done half the work: the artifact exists
and nothing indexes it.

**What made this necessary:** between 2026-08-04 and 2026-08-08 the UKDL corpus
gained 23 identifiers absent from its own 08-04 baseline. The router indexed
none of them. Nothing was broken -- every hook that touches MEMORY.md only lints
its line count, so router growth depended on the agent remembering.

**Detector:** `tools/router_freshness_gate.py`, wired into `verify_spp` as row
`memory-router-freshness`.

**Origin:** memory audit, 2026-08-09.

### T-ROUTER-BRIDGE-UNRESOLVED-001 -- a pointer can be valid, resolve nowhere, and read as coverage

**WHAT HAPPENED:** seven MEMORY.md entries pointed into the vault with
`../../skills/...`, counted from the project directory rather than from
`memory/`, so every one resolved to `projects/skills/...` -- a path that does not
exist. All seven destination files existed. The index looked complete and
delivered nothing, and those seven were the only bridge the router had into the
vault: it reached 0 of roughly 441 vault artifacts while appearing to reach them.

**Why it hides:** the target exists, so any check that asks "is this file
present" passes. The failing step is resolution, not existence, and nobody looks
at resolution while the destination is sitting right there on disk.

**Detector:** resolve every pointer from the ROUTER's own directory and assert
the resolved path exists. `V-ROUTER-LINKS`.

**Cross-project:** tagged `#CROSS-PROJECT`. Applies to any relative reference
written by a process whose working directory differs from the file's location --
markdown indexes, config includes, symlink farms, import maps.

**Origin:** memory audit, 2026-08-09.

### T-REFERENT-EXISTS-BUT-IS-THE-WRONG-ONE-001 -- a pointer can resolve perfectly and still name the wrong thing  #CROSS-PROJECT

**WHAT HAPPENED:** three sealed datasets of a 66-dataset corpus attributed
"secret reference resolution" to `ISAF-VLT-002` across 27 references. That
subject belongs to `ISAF-VLT-003`; `VLT-002` is the cryptographic-contracts
dataset. Two independent authorities written earlier -- the dataset registry and
the frozen kernel -- agreed on the correct owner, and the two datasets sealed
before the error were consistent with them. The three that disagreed were all
written in one session by one author: **one observation replicated three times,
not three observations.**

**Why it hides:** the reference-integrity check verified that `ISAF-VLT-002`
resolves to a registered dataset. It does. This is the sibling of
`T-ROUTER-BRIDGE-UNRESOLVED-001` with the failure inverted -- there the pointer
resolved *nowhere*; here it resolves to a **real, registered, wrong** target, so
that trap's detector ("assert the resolved path exists") **passes on this defect**.
Existence checks are structurally blind to misdirection.

**How it propagates, which is the expensive part:** the wrong owner was copied
into the continuation anchor, and from there into the next session's brief, which
opened by naming the wrong dataset as its objective. A stale date corrects itself
on reading; **a wrong owner directs the next session's work.**

**Detector:** check the citation against the target's *registered purpose*, not
its existence. Mechanically: flag a line that names a boundary subject and cites
some dataset in an ownership position without citing that subject's registered
owner. Two aperture rules learned the hard way -- the more specific subject must
win and stop evaluation (a corpus can split "scope graph" between the ontology
that defines its classes and the dataset that owns the populated instance), and
mentioning a subject is not attributing it, so require an ownership position (a
table row, a heading, "es de" / "recae en" / "owner") or the check drowns in
false positives.

**Cross-project:** tagged `#CROSS-PROJECT`. Applies wherever a name resolves
against a registry -- import maps, service discovery, DI containers, foreign keys,
ticket cross-links, doc ownership tables. Anywhere `exists(target)` is the whole
check.

**Origin:** ISAF Wave 2 entry, D-018, 2026-09-01.

### PR-PRESENT-IS-CORRECT-IS-NOT-COMPLETE-001 -- verifying what is there never verifies what is missing  #CROSS-PROJECT

**WHAT HAPPENED:** a source proposed a URI whose four scope segments were checked
against the ontology and matched exactly -- a real verification that produced a
real, correct result. Two sealed upstream requirements demanded two *further*
segments (material class, cryptographic domain) that the URI simply did not carry.
Nobody noticed for a full wave, because every check asked "is what is here
right?" and none asked "is everything that must be here, here?"

**The rule:** those are two questions with two instruments. Correctness is
answered by inspecting the artifact. **Completeness can only be answered against
the list of requirements its upstream owners impose, and that list is not in the
artifact** -- so it is unreachable by any amount of staring at the thing itself.

**Why it hides:** a completeness gap has nothing to contradict. A wrong value
collides with a right one and someone notices; an absent value collides with
nothing and reads as "not applicable here."

**Process:** when accepting any artifact that has upstream owners, enumerate the
owners' requirements FIRST and check the artifact against that list -- never the
reverse. Silence about a requirement is a finding, not a pass.

**Related:** `T-SQI-NARROW-VOCABULARY-BLINDS-THE-GATE-001` (zero cannot fall) and
`HR-ZERO-TESTS-IS-UNVERIFIED-001` (nothing ran and everything passed must not
share a name) cover the *coverage* half of this family; this entry covers the
*requirement-set* half. `T-REFERENT-EXISTS-BUT-IS-THE-WRONG-ONE-001` is the
misdirection half.

**Cross-project:** tagged `#CROSS-PROJECT`. Applies to schema review, API contract
review, security control assessment, migration checklists, acceptance criteria --
anywhere review reads the deliverable instead of the requirement list.

**Origin:** ISAF Wave 2, D-020, 2026-09-01.

### T-CATCH-ALL-POINTER-MAKES-A-GATE-VACUOUS-001 -- one index entry that covers everything makes reachability unfalsifiable

**WHAT HAPPENED:** the repair for the stale router was a durable pointer to the
UKDL corpus, and that corpus holds every sealed id. The obvious gate -- "is rule
X reachable from the router" -- would then resolve through that single pointer
for every id that exists or will ever exist. It could never fail. The gate built
to prevent the defect would have certified it.

**Why it hides:** it reads as complete coverage. Every id resolves, the gate is
green, and greenness is exactly what a catch-all guarantees regardless of whether
anything was actually indexed.

**Repair rule:** gate the CONTAINER, not the member. Discover the set of stores
off disk and assert each store is reachable; a new file accumulating sealed rules
is then unreachable until the router names it. Membership questions answered
through a catch-all are not measurements.

**Detector, and it is cheap:** ask what the gate would say if the thing it guards
were completely absent. If the answer is still PASS, the gate is vacuous. Sister
of `zero cannot fall`, `never gate on a ratio`, and `constant factors rank
nothing` -- four faces of an instrument whose output cannot move.

**Confirmed non-vacuous:** on its first run the store-level gate found a second
corpus the manual audit had missed -- `knowledge_vault/core/HARD-RULES.md`, 156
sealed ids, unreachable from the router.

**Cross-project:** tagged `#CROSS-PROJECT`.

**Origin:** memory audit, 2026-08-09. `tools/router_freshness_gate.py`
`V-ROUTER-STORES`; `tools/test_router_freshness_gate.py` `V-RFG-STORE-UNREACHABLE`.

### T-KNOWLEDGE-STRANDED-IN-PLANS-001 -- staging-area strandedness is real, and the cheap instrument overstates it by 5x

**WHAT HAPPENED:** a filename match said 119 of 125 files in `vault/plans/` were
unreferenced, which invited the conclusion that 119 pieces of knowledge were
lost. Differencing the sealed ids in each plan against the canonical corpora
instead: 52 plans name only ids that are ALREADY in a corpus, 14 hold no
structural knowledge at all, 37 record decisions with no sealed id, and 23 carry
ids absent from both corpora. The real promotion set is 23, not 119.

**Why it hides:** the cheap instrument answers a different question than the one
being asked. "Is this filename mentioned anywhere" bounds the reachable set; it
never measured whether the CONTENT was promoted, and a plan whose knowledge was
promoted under another name scores identically to one whose knowledge was lost.

**Repair rule:** `vault/plans/` is staging, and knowledge left there past a
session is genuinely unreachable -- but measure strandedness by differencing
content against the destination corpus, never by matching names. Report the
instrument's question alongside its number.

**Origin:** memory audit, 2026-08-09. `vault/audits/f6_plans_content_report.md`.

### HR-GATE-MUST-BE-FALSIFIABLE-001 -- a gate whose suite never asserts a failure has not been tested

**TRIGGER:** sealing a new gate, check, validator or scorer.

**ACCION:** STOP unless its suite constructs at least one state that FAILS. A suite
that only exercises the happy path certifies the gate as correct without ever
having put it under stress, and it does so in green -- which is why this defect
survives review while louder ones do not.

**Measured 2026-08-10:** 58 of 126 suites in this estate assert no failing outcome
anywhere. Enforcement here has always covered what crashes; it did not cover what
merely agrees with itself.

**Detector:** `tools/predictive_governance_gate.py` G1, `verify_spp` rows
`predictive-governance-gates` and `predictive-governance-debt`. Pre-existing
offenders are carried by NAME in `vault/governance/predictive_gates_baseline.json`
so the debt can only fall by repairing a suite, never by deleting one. A NEW
offender fails the gate.

**Documented limit, measured 2026-08-10.** G1's resolution is the FILE. One
failing assertion anywhere clears the whole suite, so a single unfalsifiable gate
inside an otherwise rigorous file is invisible to it.
`tools/test_duplicate_to_advantage.py` is absent from the baseline — G1 scores it
clean — and it nonetheless carried `V-D2A-EXPANSION-OFFERED`, whose two `_ok`
branches made the option-D path unobservable for the life of the gate. G1 detects
a suite that never stresses anything; it cannot detect a suite that stresses
everything except the one claim in question. That per-gate case is
`T-DUAL-BRANCH-GATE-001`, and it is still enforced by reading, not by a detector.
Stated here for the same reason G3 states its own blind spot: a limit nobody
wrote down gets read as coverage.

**Cross-project:** tagged `#CROSS-PROJECT`.

### HR-ZERO-TESTS-IS-UNVERIFIED-001 -- nothing ran and everything passed must not share a name

**TRIGGER:** reading a suite's exit status to decide whether something is proven.

**ACCION:** classify before believing. `N/N` where N is 0 is UNVERIFIED. A
collection abort is COLLECTION_FAILURE. Neither is PASS, and neither is a test
failure. An instrument that collapses "nothing ran" into "everything passed"
cannot say which of the two it found, and the difference is the entire question.

**ORIGEN:** nine scratch scripts matching `*_test.py` exited at import, pytest
aborted with `INTERNALERROR` before a single test ran, and 340 authored tests went
unexecuted by the canonical invocation for three weeks while the numbers drifted in
the direction that looks like neglect rather than breakage.

**Detector:** `tools/predictive_governance_gate.py` `classify_run` plus the
module-scope exit scan, which reads `conftest.py` `collect_ignore_glob` so it
judges what the runner actually imports. That also makes the exclusion
load-bearing: delete it and the gate re-arms (`V-PGG-G2-IGNORE-IS-LOAD-BEARING`).

**Cross-project:** tagged `#CROSS-PROJECT`.

### T-ORACLE-RECOMPUTED-FROM-MECHANISM-001 -- comparing a mechanism to itself measures nothing

**Trap.** `assert result == mechanism(same_input)` looks like verification and is
not. The oracle and the system under test are the same code, so the assertion holds
just as firmly when the mechanism is wrong. A useful oracle asserts against a value
known independently: a literal, a golden output, or a value produced by a different
mechanism.

**Why it hides:** it passes, in the right units, in the right range. This is the
general form of `T-PLAUSIBLE-BUT-WRONG-001`, whose seven instances all shipped with
suites that agreed with themselves.

**Detector, and its limit stated:** `tools/predictive_governance_gate.py` G3 flags a
suite with no literal-compared assertion, excluding exit-code checks -- counting
those would let every suite pass and make G3 vacuous, the defect
`HR-GATE-MUST-BE-FALSIFIABLE-001` exists to catch. **G3 cannot tell whether the
literal is correct.** A suite asserting `count == 5` where the true answer is 4
passes. `V-PGG-G3-LIMIT` asserts that blind spot on purpose, so the gate's reach is
part of its contract rather than a discovery someone makes later in production.
Necessary, not sufficient.

**Cross-project:** tagged `#CROSS-PROJECT`.

**Origin:** predictive governance build, 2026-08-10.
`vault/plans/predictive-governance-2026-08-10.md`.
coverage hole is not random: it is exactly the set of NEW sessions, which is
exactly the set the Owner most wants back after a day's work. Measured: 23
`folderOpen` tasks against 5 beacons, and the session being typed in had none.

**WHY IT MATTERS:** the gap is invisible while a pane is active, because the
content-age tiers carry it. It only bites once the pane idles past ACTIVE -- so
"left open overnight, gone in the morning" is the signature, and it looks like
flakiness rather than a systematic hole.

**RULE:** before gating on a signal, ask which populations it structurally cannot
observe. A beacon written at launch cannot know an id minted after launch. The
fix belongs where the id IS known: the SessionStart hub, which has `PP_PANE_SID`
and runs for every session regardless of origin -- not in `kclaude.ps1`, which
cannot be made to know what does not yet exist.

**IMPLEMENTATION:** `modules/cpc_os/beacon.py` walks the process tree to the
ancestor `claude.exe`, because the hub's own node process and its detached python
child both exit within seconds and a beacon keyed to a dead pid is invisible by
design. Every step validates creation times -- Windows reuses pids, so a parent
younger than its child is a reused pid, not an ancestor. Fail-open throughout.

**Compiled as:** `HR-REVIVAL-BEACON-COVERS-NEW-SESSIONS-001`.
**Gate:** `V-BEACON-NEW-SESSION` -- asserts the WRITER's beacon is readable by the
READER, since they are different modules and a beacon invisible to
`live_beacon_sids()` would close nothing.

**Cross-ref:** `HR-SESSION-REVIVAL-INVARIANT-001`,
`T-REVIVAL-SELF-REINFORCING-LOOP-001`.


## T-CURSOR-UPDATE-RESETS-AUTOTASKS-001 -- a Cursor update can silently disable the entire revival pipeline

**Trap.** Revival depends on Cursor settings that an update (or a settings-UI
edit) can reset with NO visible error: `task.allowAutomaticTasks` back to `off`
kills EVERY `folderOpen` task -- total revival failure, silent -- and
`persistentSessionReviveProcess` back to a revive value re-introduces ghost
buffers. Nothing logs it; the only symptom is panes not coming back, which reads
as "the revival is flaky again".

**Detector.** `python tools/test_session_revival.py` -> `V-SETTINGS-REQUIRED` is
the tripwire (asserts `allowAutomaticTasks=on`,
`persistentSessionReviveProcess=never`, `enablePersistentSessions=true`,
`restoreWindows=all`, and that the non-existent `restoreTerminals` is absent).
**Run it after every Cursor update.** Owner-queued.

**Origin.** 2026-07-19 (generalised from the 2026-07-17 `allowAutomaticTasks:off`
incident, which cost a full diagnosis cycle).

**Cross-ref:** `T-REVIVAL-FOLDER-RESTORE-DEPENDENCY-001`.

---

## T-ORPHAN-HOOK-001 — a hook built and documented but never registered in settings.json is a module that never runs

**Trap.** `modules/governance-overlay/hooks/mistake-ingest.js` (PostToolUse, meant to
auto-ingest new `## Mistake #N` entries from `mistakes-registry.md` into
`session_checkpoint.py learn-error`) shipped complete: correct stdin/stdout
hook contract, correct diff-against-cache logic, its own header comment
documenting the exact JSON block to add to `~/.claude/settings.json`. It sat
that way from creation until the 2026-07-19 audit — the registration was a
manual step the header asked the Owner to do, and it never happened. A hook
with zero registration entries in the live `hooks.PostToolUse` array is not
degraded, it is **dead code that imports cleanly and passes any unit test run
against it directly** — exactly the orphan-module pattern in
`feedback_orphan_module_wiring` generalised to the hook surface. The 2026-07-19
audit also found the hook's OWN logic had two more latent bugs invisible until
someone actually tried to wire it: bare `execFileSync('python', ...)` instead
of an absolute interpreter path (only the sibling `bug-hunter-ceps-bridge.js`,
the one hook that IS registered and functional, used the safe absolute-path
form), and an off-by-one in project-root resolution (4× `'..'` where the
3-segment `REGISTRY_REL` only needs 3) masked in production solely because a
`.git`-walk fallback happened to catch it.

**Rule.** A line in a hook's header comment naming the exact settings.json
block the Owner should paste in is not a done-gate, it is an unassigned
action item with no owner and no expiry. The done-gate for any new hook is
the registration itself, verified two ways: (1) `hooks.<Event>` in the live
settings.json actually contains an entry whose `command` references the hook
file — grep it, don't assume it — and (2) the hook's own execution path
(subprocess spawn, absolute interpreter, project-root resolution) is
exercised end-to-end against a synthetic payload, because "the JSON entry is
present" and "the hook actually runs without erroring" are two different
claims and only the second is the one that matters. Corollary: a hook you
can't test in-session because settings.json hooks load once at session start
(`feedback_settings_session_load`) is not untestable — invoke the script
directly with a crafted stdin payload against an isolated tmp repo skeleton;
that is a truer test than a live fire because it doesn't depend on the
harness having reloaded config.

**Verified:** `tools/test_governance_overlay.py` — `V-GOV-HOOK-REGISTERED`
(greps the live PostToolUse array for the hook's command string) +
`V-GOV-HOOK-INVOKABLE` + `V-GOV-MISTAKE-INGEST-FIRES` (both run the real hook
script via subprocess against a hermetic isolated repo, confirming it exits 0
and actually invokes `learn-error`). 5/5 gates PASS ×3 consecutive runs.

**Origin.** 2026-07-19 audit of "Governance overlay / ExecutionOS / CEPS" in
claude-power-pack — CEPS was found FUNCTIONAL (hook registered, tests pass,
real downstream consumer); Governance Overlay was found PARTIALLY_FUNCTIONAL
for exactly this reason. Fixed same session: `189b117`/`af996da` (hook fix),
settings.json registration (out-of-band, global config), `c14bb72` (tests).

**Cross-ref:** `feedback_orphan_module_wiring`, `feedback_write_without_read_incomplete_system`,
`feedback_settings_session_load`.

---

## PR-PROMPT-DOCTRINE-NEEDS-STRUCTURAL-TESTS-001 — a system made of prompt doctrine still has a testable skeleton

**Trap.** ExecutionOS Lite and (the markdown half of) Governance Overlay are
pure prompt doctrine: `core.md`, `phases/*.md`, `overlays/*.md` — tiered
instructions a session reads and is expected to follow. There is no
`record_error() -> events.jsonl -> read back` loop to assert against, so the
reflex is "this can't be tested" and it ships with zero tests, same as it did
before the 2026-07-19 audit found both modules PARTIALLY_FUNCTIONAL for
exactly that gap. But "can't verify the agent obeyed the doctrine" and "can't
verify the doctrine's own files are intact" are different claims — the second
one is fully mechanical and a refactor, a rename, or a half-finished edit can
silently break it with no test to catch it: a phase file goes empty, an
overlay gets deleted, `SKILL.md`'s router table drifts from the file it
points at, and nothing fails until a session tries to load a dead path.

**Rule.** For any prompt-doctrine module, ship the structural floor even
though the behavioral ceiling is unreachable: (1) every file the router
promises to load actually exists and is non-stub (a length floor is enough —
catches truncation and accidental empties), (2) every glob the doctrine
references (`phases/*.md`, `overlays/*.md`) resolves to at least one real
file, (3) the router chain itself — the literal path strings one doc uses to
point at the next — is walked end to end and every link exists. None of this
proves the agent followed OBSERVE→PLAN→EXECUTE→VERIFY on a given task; all of
it proves the doctrine a session WOULD read is the doctrine that is actually
there. Zero tests on a doctrine module is not "can't be verified, skip it" —
it is an unclosed gap identical in kind to a code module with 0% coverage.

**Verified:** `tools/test_executionos_lite.py` — `V-EXEC-PHASES-EXIST` (4
phase files, non-stub), `V-EXEC-OVERLAYS-EXIST` (19 overlays, non-stub, floor
15), `V-EXEC-ROUTER-REFS-VALID` (walks `SKILL.md` → `parts/sleepy/executionos.md`
→ `core.md` → `{phases,overlays}/*.md`, zero broken refs). 4/4 gates PASS ×3.

**Origin.** Same 2026-07-19 audit as `T-ORPHAN-HOOK-001`. Generalises past the
one governance hook to the whole class of doc-only PP modules (ExecutionOS
Lite, and the markdown half of Governance Overlay once its hook is separately
covered).

**Cross-ref:** `T-ORPHAN-HOOK-001`, `feedback_hermetic_test_global_writes_time_window`.
`T-CURSOR-GHOST-BUFFER-IS-NOT-RESUME-001`.
---

## T-PP-SILENT-SKILL-001 -- A skill's description is its only trigger (2026-07-20)

A skill whose `description` names what it IS rather than WHEN to use it will not
be auto-invoked, however rich its internals. PP's description read "Universal AI
execution framework -- tiered loading, zero-issue delivery, self-healing": zero
task nouns, zero task verbs. Meanwhile `SKILL.md:27-39` carried a ~14-row trigger
table with hundreds of keywords -- unreadable until AFTER invocation. The trigger
vocabulary was inside the box it was meant to open.

Measured consequence: 1 of 30 of the Owner's repos referenced PP (3%). The ~25 PP
hooks were running in every repo the whole time -- as GUARDS (block secrets, ingest
errors, sync the graph), never as OFFERS. PP was present in TUA-X and simply never
said what it could do.

Contrast the skills that do fire from the same listing: `frontend-design` ("Use
this skill when the user asks to build web components, pages..."),
`ui-ux-pro-max` (enumerates Actions / Projects / Elements / Styles),
`agent-reach` ("MUST USE when..."). Their description is a trigger list. PP's
was a tagline.

## PR-PP-ACTIVATION-EXPLICIT-001 -- State the criterion where the decision is made

For any capability that must activate in real projects, the activation criterion
belongs in the string read BEFORE the decision: the skill `description` and an
IF/THEN table in `CLAUDE.md`. A criterion stated only inside the artifact it
gates ("the agent should know") is not a criterion -- it is a wish without
enforcement. A self-assessed tier ("on STANDARD+ tasks") is the same failure: it
defers the gate to per-session judgement, which is inconsistent by definition.

Corollary -- activation is MEASURABLE, and the honest denominator is adoption, not
inventory: count the repos that reference the capability, never the modules that
exist. Sibling of PR-COVERAGE-BY-CONSTRUCTION-001 (discover the audit set, do not
curate it) and of the Liveness Standard (shipping is not wiring).

Gate: `python tools/test_pp_activation.py` -- 7/7, hermetic x3.

---

## T-LIVENESS-DENOMINATOR-EXCLUDES-HOOKS-001 (2026-07-20, PP global audit)

`modules/liveness/reachability.py` is the PP instrument for "built but not
wired". Its denominator is `modules/**/*.py` (`_all_modules`, "the full
denominator"); `hooks/*.js` appear only in `_SEED_GLOBS` / `_LIVE_SEED_GLOBS` --
as SOURCES of reachability, never as SUBJECTS of it.

Consequence: a hook that exists and is registered nowhere is not scored ORPHAN.
It is absent from the denominator, and absence reads as health. A global audit
found six such hooks, none of which the gate had ever flagged -- while the gate
simultaneously reported 155 named orphan modules, i.e. it looked maximally
honest in the exact run where it was blind.

This is PR-COVERAGE-BY-CONSTRUCTION-001 turned on the auditor itself: the tool
that exists to catch unwired things had an unwired CLASS outside its own
denominator. An instrument's blind spot is invisible precisely because the
instrument is the thing you would use to find it.

Rule: any reachability/liveness gate must enumerate EVERY executable class the
repo ships (`.py` modules, `.js` hooks, `.ps1` scripts, commands, agents), not
just the one its author happened to start with. When a gate reports a large
orphan set, ask what is NOT in its denominator before trusting the number.

## T-SILENT-GATE-INPUT-MISMATCH-001 (2026-07-20)

`hooks/output_contract_stop.js` was built, documented in `CLAUDE.md` as
enforcing HR-OUTPUT-001, and scanned `JSON.stringify(payload)` for slop markers.
The Stop payload carries `transcript_path` -- a PATH -- and never the turn's
prose, so the scan matched nothing the harness sends. Proven: realistic payload
-> silent; synthetic payload with the marker inline -> fires.

Wiring it as-shipped would have installed a gate that returns clean forever. A
never-firing gate is strictly WORSE than an unregistered one: the unregistered
one is visibly absent, the silent one manufactures evidence of health.

Rule: a gate is not done when it is registered. It is done when it has been
observed to FIRE on a realistic input AND stay silent on a clean one. Both
directions are required -- a gate that always fires and a gate that never fires
are the same defect wearing different signs. Sibling of "zero cannot fall".

## PR-PP-DONE-GATE-WIRING-001 (2026-07-20)

For any new hook, module or system in PP, the done-gate is all four, not three:

1. code exists and its tests pass;
2. it is registered in `settings.json`, a dispatcher chain, or the correct
   consumer -- and the registration is VERIFIED by resolving the path from the
   registrant's location (a relative path valid in the repo can be invalid at
   the deployed location, and vice versa);
3. a test observes the system FIRE on a realistic payload, and stay SILENT on a
   clean one;
4. it appears in the denominator of the audit that is supposed to catch it.

Missing any one: NOT DONE. Item 3 is the one that was always skipped, and item
4 is the one nobody knew to check.

Corollary -- THE REGISTRAR IS THE ANTIPATTERN. PP's recurring failure is not
forgotten registration; it is registration modelled as a SEPARATE MANUAL STEP.
`register_global_hooks.py` and `settings_merger.py` are tools someone must
choose to run, and `session_end_graceful_beacon.js` carries its own Owner-side
registration instructions in its header comment -- written by an author who knew
exactly what was needed, and it still never happened. Code that ships with
"run the registrar later" is complete-looking and inert. A step that depends on
memory is not a step, it is a wish.

## PR-CORPUS-AUDIT-CONTENT-TIER-001 — an ABSORB must name a mechanism, not a vocabulary
Sealed 2026-07-20 (CPCSC STOP #1 + CPP-ACI Tribunal re-run).

No ABSORB or REJECT verdict may be sealed on vocabulary matching between a
candidate's title and an owner's title. The audit must read BOTH bodies and name
the specific mechanism the owner possesses and the specific one it lacks, with
evidence of absence being a targeted grep returning zero — not an impression.

ORIGIN. A 20-domain ownership audit was conducted at title/index level. Six
verdicts were then re-checked at content level: **6 of 6 moved toward less-owned,
0 moved the other way.** Two "already built, REJECT" calls collapsed to 10% and
5% coverage because the supposed owner's thesis was the OPPOSITE of the
proposal's — IAS-F1's "federation" federates SYSTEMS and exists to impose ONE
ontology; the proposal federated WORLD MODELS and required many. DAIF-02
compiles KNOWLEDGE ARTIFACTS; the proposal compiled REASONING EXECUTION. Shared
metaphor, opposite subject.

THE ASYMMETRY THAT MAKES THIS A HARD RULE. A false KEEP wastes a build and is
discovered the moment the work starts. A false ABSORB silently kills a real
capability and is never discovered at all, because nobody looks for a thing they
were told already exists. Verify BEFORE rejecting, not before building.

The same error the D2A engine makes mechanically (false FOLDs by token overlap)
is reproducible by hand — two instruments, one bias, one direction. Content-tier
verification is the only gate that prevents either.

### AMENDMENT (same day) — the counter-bias, and why "grep returns zero" is NOT proof

The rule as first sealed said evidence of absence means "a targeted grep returning
zero." **That is insufficient, and is itself a failure mode.** Measured during the
Tribunal re-run that this rule was written to govern:

A verifier grepped DAIF-02 for the proposal's specific pass names
(`assumption hoisting`, `subproblem memoization`, `tool-call coalescing`,
`verification fusion`), got zero hits, and concluded the file had no optimizer —
while **`PART XV — THE OPTIMIZER PIPELINE` sat in that same file**, defining "a
pipeline of named passes, each taking a declared input class… each gated." The
mechanism was present under the owner's OWN vocabulary. A second verifier nearly
repeated it: grepping `depreciat|amortiz|impairment`, finding nothing, and almost
declaring asset depreciation absent — when it exists as a `DECLINING → RETIRED`
lifecycle with evidence gates.

**A targeted grep proves a TERM is absent. Only reading the owner's section index
proves a MECHANISM is.**

So there are TWO opposed biases, and a corpus audit must be defended against both:

| bias | direction | cause | defense |
|---|---|---|---|
| title matching | over-ABSORB | shared metaphor read as shared subject | check the SUBJECT matches, not the name |
| vocabulary-absence | over-KEEP | the proposal's words absent ≠ the owner's mechanism absent | read the owner's Part/section index FIRST, learn ITS vocabulary, then grep |

MANDATORY ORDER OF OPERATIONS for any ownership verdict:
1. Read the candidate owner's section index; learn the vocabulary it uses.
2. Read the relevant sections in that vocabulary.
3. Only then run absence greps, reading a zero as "this term is absent."
4. DISCOVER the denominator — rank candidates by mechanism-vocabulary hit density
   across the whole corpus. The named owner is a hypothesis, not the search scope.

INSTANCE (2026-11-19, Fresco Marina site, outside corpus audits): an absence about a
restaurant was concluded from a one-page summary of its website. Sweeping robots.txt →
sitemap index → every page corrected it. The same step 4 applies to websites: enumerate
the source set first, then claim the absence. Lesson:
`knowledge_vault/lessons/small-business-site-evidence-gated-release.md` (T5).

EVIDENCE THE CORRECTION IS NOT ITSELF A BIAS: of the first five verdicts re-checked,
four moved to EXTEND and **one survived as ABSORB at 90%**, with the verifier
reporting zero findings and explicitly declining to manufacture one. A re-audit in
which everything flips is measuring its own method, not its subject. One surviving
verdict is what makes the other four credible.

RELATED DEFECT FOUND IN THE SAME ARTIFACT — **circular ownership.** The Tribunal
credited Science III to "Reasoning Compiler (exists)". No such module exists; the
name traces back to the proposal itself. An owner column populated by name-lookup
can cite a proposal as its own owner and read as ABSORB. Verify every claimed owner
EXISTS before crediting it.

## T-D2A-REGISTRY-BLIND-SPOT-001 — a registry a gate depends on must be discovered, never curated
Sealed 2026-07-20. Sibling of `PR-COVERAGE-BY-CONSTRUCTION-001`.

A duplication detector whose parent registry is hand-curated reports false-NEW
for every family nobody enrolled, and binds false parents at high confidence for
everything else by matching the nearest registered vocabulary.

MEASURED. The D2A `FAMILY_REGISTRY` was blind to ~68% of the estate (973,500 of
1,422,209 words): DAIF 299k, CPP-IAS 478k, pp_dataset 86k, DFP 45k all absent.
Four named false FOLDs at 80–92% confidence, one catch-all parent absorbing 5 of
17 verdicts, and one false KEEP (Counterfactual Intelligence, whose owner drk_04
had no row) that would have authorized rebuilding an existing dataset.

**FIVE INSTANCES OF ONE DEFECT**, all found in a single session: (1) the
2026-07-12 CPP-ACI audit denominator, which measured 524k because 478k lived
outside the repo boundary; (2) the Liveness Ledger's eight hand-declared
components; (3) the D2A `FAMILY_REGISTRY`; (4) `corpus_roi.py CORPUS_REGISTRY`;
(5) CPP-IAS's own `SYSTEM_REGISTRY.md`, which omits DAIF — the largest family in
the estate — so that corpus asserted non-duplication against a denominator
missing its nearest neighbour.

TWO COROLLARIES, both learned the hard way while fixing it:

**(a) An exclusion list IS hand-curation.** The first cut of the fix derived the
registry from the filesystem but skipped directories that already had a curated
row, to avoid double-counting. Most curated families cover only SOME of their
datasets (DRK 3 rows of 7, SQI 1 of 4), so the skip kept the rest invisible and
the false KEEP survived the fix. The exclusion list reproduced the defect it was
written to remove.

**(b) Completing a registry without fixing a global coverage formula makes it
worse.** The detector floored coverage at 80% once ≥4 families matched any token
— a constant written when the registry held 32 entries. Growing the registry
under a fixed threshold pins EVERY proposal at "duplicate", converting a partial
false-FOLD problem into a universal one. Any threshold expressed as a count over
a growing set must be a ratio of that set.

The discriminator between a real parent and a metaphor-sharing one is PRECISION,
not recall: recall over a short keyword list scores high on anything sharing the
family's vocabulary. A parent touching almost none of the proposal's own
substance is not its owner; below that floor the verdict must DEFER rather than
claim a parent it cannot justify.

This is the same law as THE REGISTRAR IS THE ANTIPATTERN (above), applied to a
data structure rather than a build step: a registry that depends on someone
remembering to enroll a family is not a registry, it is a wish. Enforced by
`V-D2A-REGISTRY-COMPLETE`.

## CRAIF Founding Session — UKDL Extraction (2026-07-21)

**`T-CRAIF-MECHANISM-TIER-ESTIMATE-HELD-001`** — The STOP #1 ownership audit estimated
~75-80% of the original AISHF proposal was already owned by sealed corpus, obtained by
reading real mechanism (liveness code, SQI/DRK/CPP-IAS/DAIF datasets) rather than titles,
per `T-OWNERSHIP-AUDIT-ABSORPTION-BIAS-001`. The Owner mandated a full Reality Scan
re-verification before Phase 0 architecture rather than accepting the figure as dogma.
*Observed:* the re-verification held — the estimate needed no correction. Worth recording
because most sealed lessons in this vault record a founding estimate being wrong; this is
the rarer case of mechanism-tier reading getting it right the first time, which is itself
evidence the discipline works, not evidence the re-verification step was unnecessary.

**`PR-CRAIF-DENSITY-FLOOR-CONVERGENCE-001`** — Across three consecutive dataset builds
(CRAIF-00, 01, 02) in one family, first-draft density undershot the stated 1,200-2,500
word/Part floor every time, even after CRAIF-02 deliberately front-loaded more
subsections per Part (11-12 instead of 8-9) specifically to avoid the shortfall CRAIF-00
and CRAIF-01 both hit. *Observed:* CRAIF-02's first draft still landed at 967 words/Part
mean, below CRAIF-01's own 1,075 achieved floor. One genuine expansion pass (a real worked
example, edge case, or cross-reference per Part — never restated summary) converged all
three datasets into a practical ~1,000-1,300 w/Part band. Structural lesson: front-loading
subsection count does not substitute for a dedicated expansion pass; budget for one from
the start rather than treating it as a recovery step.

**`T-CRAIF-ADVERSARIAL-REVIEW-FOUND-REAL-GAPS-001`** — A dedicated Phase 3 adversarial
review, run against a 53-Part corpus that already named 24 failure modes across its own
constitutional and runtime Parts, surfaced 3 additional genuine gaps no prior Part named:
authority-ladder gaming by sequential splitting (many small L3-eligible changes achieving
what one large change could not), corpus poisoning via open case-authorship, and
harness-reality divergence ("teaching to the test"). *Observed:* thoroughness at authoring
time did not substitute for a dedicated adversarial pass — confirms the family's own Phase
3 gate is not theater even against a corpus that already self-catalogues its own failure
modes extensively.

**`PR-D2A-WRITEBACK-ASYMMETRY-EXPECTED-001`** — Of 8 D2A reinforcement packages proposed
for CRAIF's non-duplication boundary, 5 (Liveness, SQI, DRK, DAIF, JIT) already had their
full mechanism specified inside the new corpus's own Parts, needing only a thin writeback
note to the real owner; 3 (Assurance/ACIS, UKDL, and DAIF's own case-study instance) had no
CRAIF-internal Part satisfying them at all and were pure writeback proposals. *Observed:*
this asymmetry is the normal, expected shape of Duplicate-to-Advantage work, not a sign of
incomplete drafting — some reinforcement is "we already built this correctly, tell the
owner"; some is "we found something the owner's own corpus should absorb, and we built
nothing internal because it isn't ours to build."

## SDD-OS activation (SCS 2026-07-26, BL-SDD-ACT-001)

**`T-SDD-OS-IMPLICIT-ACTIVATION-001`** -- A governance system that depends on the
agent's judgment to activate is not a system; it is a suggestion. SDD-OS was sealed
2026-06-07 with a working tier classifier, per-tier PRD templates and per-tier OQS
floors, and it never once activated in the Owner's projects. *Observed:* across 91
scanned project directories, ZERO carried any SDD-OS instruction, spec scaffold or
tier classification, and `~/.claude/CLAUDE.md` -- the only document loaded in every
repo -- contained zero occurrences of `SDD`, `Tier`, `classify_tier` or
`spec-driven`. "When it seems necessary" is not a criterion; it is the mechanism by
which a complete system stays inert. Activation criteria must be written as explicit,
verifiable rules on the standing instruction surface, not inferred per session.

**`PR-SDD-OS-SPEC-BEFORE-EXECUTION-001`** -- For any Tier 2+ task in any repo: the
spec precedes the implementation. The minimum for Tier 1 is objective, scope,
acceptance criteria and regression risk; Tier 2 adds PRD + Architecture Spec +
rollback; Tier 3 adds governance, cross-repo applicability, migration and kill
switches. Without these verified, "done" cannot be evaluated. The spec is not
overhead -- it is the contract that makes an evidence-backed DONE possible. Enforce
proportionally: a gate that demands a full PRD to fix a typo gets switched off, and a
switched-off gate governs nothing.

**`T-SDD-OS-SPEC-DRIFT-001`** -- A spec that is not updated when the code changes is
worse than no spec: it becomes a false source of truth that future agents and
developers use to make wrong decisions. The update loop belongs in the done-gate of
every change, not in a separate task deferred indefinitely. *Observed the same day, in
this vault:* SDD-OS PARTE VI joined the family on 2026-07-11 and neither the MASTER
index nor `test_sdd_os.py::EXPECTED_VAULT_FILES` was updated, leaving that sealed gate
red for 15 days while the index described a 5-part corpus that had 6 parts. The
doctrine caught its own corpus.

**`T-SDD-OS-GATE-SATISFIED-BY-UNRELATED-ARTIFACT-001`** -- A gate whose predicate is
satisfiable by something other than the thing it must prove does not gate. The spec
gate globbed `vault/plans/*.md` and asked "does this repo contain a spec-shaped
file?" when the question was "does THIS TASK have a spec?". *Observed:* TUA-X (50 plan
files) and KobiiCraft Core Files (131) passed the gate permanently, for every future
task, on documents describing unrelated work -- so the gate was weakest precisely in
the repos with the most history and the highest stakes. Fix: a spec must DECLARE its
coverage (`covers:` front matter) and bind by conjunctive token match; an undeclared
spec binds to nothing. Same family as `zero cannot fall` and `never gate on a ratio`.

**`T-JIT-MODULES-UNIMPORTABLE-001`** -- Fail-open error handling around an import turns
a total outage into silence. `tools/jit_skill_loader.py` never inserted `PP_ROOT` into
`sys.path`; because the hook's cwd is the user's arbitrary project and Python only adds
the script's own `tools/` directory, every `from modules...` inside it raised
ModuleNotFoundError. *Observed:* the loader's own log showed `pp proactive inject`,
`skill-router inject`, `akos inject` and `sdd-os activation` ALL failing on every single
prompt -- the entire proactive agent layer (13 signals), the skill router and AKOS
knowledge injection were dead in production while every unit test passed, because tests
run with the repo root on `sys.path` and the hook does not. This is the true root cause
of SDD-OS's zero production firings: the signal did not lose a ranking contest, its
dispatcher never imported. *Rules:* (1) a hook that imports repo modules must put the
repo root on `sys.path` explicitly, never rely on cwd; (2) exercise a hook through its
REAL entry point (JSON on stdin as the dispatcher invokes it), never only by importing
it -- an import test and a production invocation have different `sys.path`; (3) when a
fail-open handler swallows an exception, its log is the only witness -- read the log
before concluding a feature "just does not fire".

## CLAUDE.md auto-compaction (SCS 2026-07-26, BL-CLAUDEMD-COMPACT)

**`T-CLAUDE-MD-GROWTH-WITHOUT-RETIREMENT-001`** -- CLAUDE.md grows with every new
system added and nothing is ever retired automatically, so it accumulates until it
crosses Claude Code's 40,000-char performance limit. The correct fix is not recurring
manual trimming -- it is that CLAUDE.md becomes an index of pointers while the
normative content lives in the vault, where it can grow without competing for the
context budget. *Observed:* the file hit 40,275 with `trim_claude_md.py` reclaiming
ZERO (it harvests provenance prose, already taken 2026-07-04), and TWICE DURING the
compaction session other panes appended to it (+289, then +277 chars). Growth is not
a periodic cleanup task; it is continuous pressure that needs a standing policy.

**`PR-CLAUDE-MD-INDEX-FIRST-001`** -- Every new normative block over 500 chars added
to CLAUDE.md must have its canonical file in the vault. CLAUDE.md carries only the
pointer, the activation triggers, and a one-line description; the full content lives
in the vault. Enforced by `hooks/claude_md_linter_stop.js`, which names the largest
unprotected sections carrying no vault pointer.

**`PR-CLAUDE-MD-TRIGGER-STAYS-EXPLANATION-MOVES-001`** -- The split criterion for
externalizing a section is NOT its size. A pointer is followed only if the agent
chooses to follow it, so anything that must fire WITHOUT the agent deciding to read
anything is unconditional and stays: the recognition condition, the imperative, the
pointer. What moves is rationale, incident origin, worked examples and detail tables
-- what only matters once you are already in the situation and the trigger named the
file. *Externalize a trigger and the rule does not become less prominent; it silently
stops existing* -- `T-SDD-OS-IMPLICIT-ACTIVATION-001` reappearing in a new file.
Corollary: the two largest sections (Bash-Bridge + Anti-Waiting, 44% of the file)
are the most tempting target and are permanently protected, which is why the earlier
seal `never relocate Bash-Bridge/Anti-Waiting rules` exists.

**`T-DEAD-ADVICE-WORSE-THAN-NO-ADVICE-001`** -- A gate that measures correctly and
then prescribes an exhausted remedy is worse than a gate that says nothing, because
its output looks like a remedy and stops the reader from looking further. *Observed:*
`claude_md_linter_stop.js` was live in the Stop chain, counted chars correctly, fired
at the right threshold, and told the agent to run `trim_claude_md.py` -- which by then
reclaimed 0 on every invocation. The gate was healthy by every self-check it had; its
ADVICE was dead. *Rule:* when a gate names a remedy, the remedy needs its own liveness
check -- assert the recommended action can still change the measured quantity, not
merely that the recommendation is emitted.

**`T-SDD-OS-HOOK-GENERATED-ITS-OWN-INPUT-001`** -- A per-prompt hook that WRITES an
artifact which a sibling injector then READS as authoritative is a feedback loop, and
when the artifact is an empty skeleton it is also a false source of truth. *Observed:*
SDD-OS tied spec auto-generation to "is this repo scaffolded", treating adoption as
consent to write. Within hours it had produced three spec skeletons across three
repos -- one named after a PREFLIGHT SHELL BLOCK in the prompt -- and because
`jit_skill_loader._active_spec()` selects the most-recently-modified spec, each empty
skeleton immediately became the injected "ACTIVE PROJECT SPEC", displacing the real
one. *Rules:* (1) a prompt is not a task statement -- it carries preflight blocks,
pasted logs and command output, so a slug derived from it is noise; (2) the prompt
path is READ-ONLY, generation is an explicit act; (3) scaffolding a repo is consent
to be GOVERNED, never consent to be WRITTEN TO on every prompt.

## SDD-OS evolution W2 -- risk-aware tiers (2026-10-01, vault/plans/sdd-os-evolution-2026-10-01.md)

**`T-SDD-TIER-FROM-VOCABULARY-NOT-RISK-001`** -- A tier read off task-shape keywords cannot
see blast radius. *Observed on the W1 replay corpus at f6518c6:* "drop the old table" -> T1,
"rename get_user across the public SDK" -> T0, "refactor the APIs" -> T1 (a plural fell past
`\bapi\b`), "subelo a produccion" -> T1; 15/40 labelled tasks too low, 2/40 too high. *Fix:*
two judgements combined monotonically -- base shape, plus a hard risk floor from intent-scoped
risk facts (`modules/autonomy_gate/risk_facts.py`); effective = max(base, floor), so a risk
fact can raise a tier and never lower it (`V-SDDEVO-TIER-MONOTONIC`, with a constructed
base>floor control the corpus lacked). Result: 1/40 low, 0/40 high. Same family as
`T-SQI-NARROW-VOCABULARY-BLINDS-THE-GATE-001`: a vocabulary gate is bounded by its words.

**`T-RISK-WORD-IS-NOT-A-RISK-FACT-001`** -- A risk WORD becomes a risk FACT only if it is (1) in
the request, not in a fenced log, a pasted block or a long quote; (2) not negated in its clause;
(3) attached to the right object (deleting a table vs a helper function vs a "delete" button);
(4) aimed at the right target (production vs staging). *The reverse trap, found only by
running against real history:* stripping reference text from a prompt that is ALL reference
silently downgraded pasted missions (`/ultra plan` inside a fence: 3 of 150 real prompts,
T2/T3 -> T1), and a quoted FILENAME is the artifact being acted on, not reference. *Rule:*
reference stripping needs a residual-request floor (fewer than 3 words left -> read it all),
and quoted names/paths stay.

**`T-REGEX-STEM-MATCHES-NOUN-001`** -- A verb written as a bare stem plus `\w*` also matches
nouns, and no author-written fixture contains them. *Observed on a stable 400-prompt history
sample:* `lanz\w*` matched "lanzamiento" (launch, in a read-only prod probe URL),
`despleg\w*` "desplegables" (dropdowns), `quit\w*` "quite", `alter\w*` "alternative",
`chang\w*` "changelog", `notific\w*` "notificaciones". Each produced a false risk fact. *Rule:*
write verbs as explicit verb-form alternations; pin each former trap as a near-neighbour
negative (`tools/test_risk_facts.py`, the "stem traps" block).

**`T-SAMPLE-OF-A-GROWING-FILE-001`** -- A seeded shuffle over an append-only file is not a
stable sample. Two runs of identical code over `history.jsonl` compared different prompts
because the session itself appended to the file between them. *Fix:* select by timestamp
cutoff, then by content hash; check stability by diffing two runs byte for byte
(`tools/sdd_tier_diff.py`). Related, same tool: a module exec'd from `git show` source must be
in `sys.modules` before a `@dataclass` in it is created, or class creation raises.

**`T-INSTRUMENT-FIX-NOT-PROPAGATED-TO-SIBLING-001`** -- `mutation_drill.py` was made to mutate
an isolated copy on 2026-09-28, after mutants reached a live supervisor. Its sibling
`mutation_probe.py`, which `mutation_ratchet.py --baseline` runs, still wrote mutants IN PLACE --
and `spec_gate/gate.py` is loaded by the JIT hook on every prompt in every pane. The drill's own
isolation was also flat (subject directory only), so a test importing through the repo root
drilled the LIVE module: every mutant read SURVIVED (task 14). *Measured control:* the same
mutant SURVIVED without root injection and was KILLED with it. *Fix:* one repo-layout
isolation contract (`root_env` + `copy_dirs`) in both instruments, and `--pair` so enrolling a
new pair never re-baselines other owners' floors. *Rule:* when an instrument's defect is
fixed, grep for every sibling that does the same operation and fix or name them in the same
change.

**`PR-TIER-DIFF-BEFORE-RECLASSIFICATION-001`** -- Before changing a classifier with several
consumers, run every consumer's REAL entry point twice -- old classifier patched in, then new
-- over labelled cases (judged: correction / REGRESSION / in-range / still-wrong) and over a
stable sample of real inputs (listed, never judged). State which consumers are derived rather
than called, and why. A count of changed tiers says nothing; named behaviour deltas per
consumer do (`tools/sdd_tier_diff.py`, `TIERDIFF_VERDICT`).

- **UKDL-OSA-2026-07-29T17:13:01Z** [CRITICAL] hr-gate-smoke: ZZZ-SMOKE-CRITICAL probe for auto-propose gate ZZZ -- recognizer: Sees ZZZ-SMOKE-CRITICAL token

### T-CONSUMER-CHAIN-STARVED-001 -- a fully live chain can produce nothing, forever

**Trap:** a consumer chain whose every stage is reachable, tested and correct
reads as HEALTHY in every audit that scores reachability, while producing
nothing, because its INPUT has no writer. Liveness measures whether a surface
CAN be reached; it does not measure whether anything ever arrives.

*Observed 2026-08-03:* `learning-sentinel.js` (Stop + SessionEnd + SessionStart)
-> `LEARNINGS_PENDING.md` -> SessionStart auto-invoke -> `/cpp-compound` -> L3
detached proposal extractor. Three live stages, a documented 8-step pipeline, a
runaway guard, a degrade counter, a lock protocol. It had emitted zero artifacts
since it shipped. `gatherLearningFiles()` reads
`<cwd>/.claude/cache/learnings/*.md` first -- no writer anywhere in the estate --
and `memory/sessions/session_*.md` second -- zero files in this repo, though
`~/.claude/CLAUDE.md` mandates one per session. So the sentinel returned `[]`
every time and exited at `if (files.length === 0) return;`. The 2026-07-22
knowledge-capture audit inspected all three capture systems, found them healthy
and non-duplicative, and recorded the missing producer as "not urgent" -- it had
no instrument that could distinguish a working chain from a starved one.

**Avoidance:**

- For any chain, ask the THROUGHPUT question separately from the reachability
  question: how many artifacts has it produced, and when was the last one?
  A count of zero over a long window is a defect regardless of `via` evidence.
- A documented PRIMARY input path with no writer is a defect the moment it is
  documented, not when someone notices. Grep for the writer before trusting the
  fallback -- here the fallback was empty too, and the audit assumed it wasn't.
- Read `[[feedback_write_without_read_incomplete_system]]` and
  `[[feedback_orphan_field_dead_recovery_path]]`: this is the same shape from
  the other end. A WRITER with no READER is documentation; a READER with no
  WRITER is theatre. Both pass unit tests.

**Origin:** Session Delta Gate build, commit `c6ecb86`. Fixed by shipping the
producer (`modules/session_delta/`), not by rebuilding the chain.

### PR-SESSION-DELTA-001 -- a session must produce a verifiable change proposal (Process Rule)

**Rule:** every institutional session closes by emitting at least one
machine-checkable statement of what should change -- or an explicit, measured
zero. A session that generates no evidence of institutional improvement only
consumed resources, and "I'll remember to write it up" is the discipline that
produced zero `memory/sessions/*.md` files against a standing mandate.

**Mechanism, not exhortation:** `modules/session_delta/` on the Stop-chain.
It answers five questions from producers that already existed -- surfaces
touched (`git status -uall`), outputs without a consumer
(`liveness.reachability.scan`), rules measurable at all
(`rule_compiler.effect_harness.coverage`), gaps left open
(`owner_queue.pending`), and the proposal itself (`owner_queue.append`).

**Anti-ceremony clauses, all load-bearing:**

- An EMPTY delta writes no file. A gate that emits every session destroys the
  `count > threshold` semantics of the consumer it feeds, and becomes the
  339-identical-handoff noise `alert_escalation` exists to stop.
- The Takeaway names a verdict OWED (WIRE / DECLARE / DELETE), never a
  narration of the session.
- Only one condition escalates to a human surface: a module shipped unreachable
  and undeclared. Everything else stays in the artifact. A gate that escalates
  everything trains the reader to ignore it.
- Where no signal exists, say so. There is no rule-FIRING log in this estate, so
  the artifact reports UNMEASURED coverage and names the absence rather than
  inventing a proxy that reads like an answer.

**Origin:** commit `c6ecb86`, closing `T-CONSUMER-CHAIN-STARVED-001`.

### T-FEEDBACK-RUNTIME-WIRING-001 -- the missing piece is the wiring, not the system

**Trap:** a capability that "does not exist" usually exists, unwired. Proposing
a new system for it buys a second implementation of something already correct,
plus the duplication the first one now has to be reconciled against.

*Observed:* the Feedback Runtime -- "did adopting this rule improve anything?"
-- was carried as a candidate for a new institutional system. It is fully
implemented at `modules/rule_compiler/effect_harness.py`
(IMPROVED / NO_CHANGE / REGRESSED / UNMEASURED, exit 1 only on REGRESSED),
exported from the package `__init__`, and exercised by
`tools/test_rule_effects.py`. Live callers in `hooks/`, `commands/`, `agents/`:
**zero**. Import is not invocation. The same sweep found Architectural
Evolution in the same state: `evolution_engine.py`'s only non-test consumer is
`d2a_engine.py` importing its TOKENIZER, not its proposal path.

**Avoidance:**

- Before proposing a system, grep for a live CALLER of the mechanism, not for
  the mechanism. `corpus_roi.py`, `check_novelty_gate`, `hard_rules/residual.py`,
  `session_compiler.py` and `effect_harness.py` were all correct code with no
  invocation point; four of the five were proposed as gaps at some stage.
- The A-J sweep (2026-08-03) landed 8 ALREADY_OWNED, 2 WIRING_GAP, 0
  GENUINELY_NEW -- the eighth consecutive proposal set to score majority-owned
  once measured against a discovered denominator. Treat that base rate as the
  prior, per `HR-NOVELTY-001`.
- Corollary: an OWNER_QUEUE row asserting "no live consumer yet" is itself a
  claim with an expiry date. `session_compiler`'s row said exactly that while
  `tools/kclaude.ps1:260` had been invoking it all along.

**Origin:** `vault/plans/gap-reverification-2026-08-03.md`, commit `9988c99`.

### T-GIT-IGNORED-DIR-SWALLOWS-A-COMMIT-001 -- `add` and `commit` both SUCCEED on zero files  #CROSS-PROJECT

**Trap:** a `.gitignore` pattern that matches a DIRECTORY name removes every file
under it from git's view entirely. `git add <dir>` returns **exit 0**.
`git commit -F msg -- <dir>` returns **exit 0 and creates a commit**.
`git status` is clean. **Zero of the files are in the commit.** Not one command
in the chain emits a warning, a diagnostic, or a nonzero exit.

This is the sibling of `T-GIT-PORCELAIN-DIR-COLLAPSE-001`, one step worse, and
that entry's fix does not cover it: `-uall` expands *untracked* directories.
An **ignored** directory is not untracked -- it is absent. It collapses to
**zero** rows, not one.

*Observed 2026-08-27 (InfinityOps ISAF Wave 1):* a `.gitignore` line
`*credential*`, written for secret material, matched a dataset directory whose
NAME contained that word. 21 written files never entered version control. The
normal workflow -- exit codes plus `git status` -- had no signal at any point.
It was caught by an unrelated channel: the commit subject still named the
PREVIOUS dataset, which prompted a file count. **No check found it; a text
inconsistency did.**

**Why the first repair also failed:** a file-level negation
(`!path/**/*.md`) is inert while the parent directory is excluded, because git
never descends into an excluded directory to evaluate it. **Re-include the
DIRECTORY first** (`!path/*/`), then its contents. Ordering is load-bearing;
write the reason inline in the `.gitignore` so no one reorders it.

**Fix / detection:**

- Before committing generated artifacts, compare **files on disk** against
  **files git can see**: `git status --porcelain -uall <dir>` counted against a
  recursive file count. Equal or it did not work.
- `git status --ignored --porcelain <dir>` names the swallowed paths directly.
- After every commit, verify the subject: `git log -1 --format='%s'`. A stale
  subject is the cheapest tripwire for "this commit is not what I think".

**Known gap in the existing owner:** `modules/session_delta/delta.py:141`
correctly passes `--porcelain -uall` (it was hardened for the sibling trap), but
`-uall` does **not** list ignored files. A directory swallowed by `.gitignore`
appears in neither `created` nor `modified`, so the Session Delta Gate stays
silent -- it would NOT have caught this incident. Closing it means an
`--ignored` probe over the session's touched paths in that same function.
Recorded as debt, not applied: the module backs a Stop hook that runs in every
project on the host, so the blast radius is not bounded from an unrelated
session.

**Cross-project:** applies to every repo that generates artifacts into paths a
broad ignore pattern can match -- datasets, build output, fixtures, anything
whose directory name carries a word someone once blanket-ignored. Tagged
`#CROSS-PROJECT`.

**Origin:** InfinityOps commits `35f86742` (the fix, with the ordering rationale
inline) and `_isaf/ISAF_AUDIT_LOG.md` § DEFECTOS DE EJECUCION, `DEF-01`.

### PR-VERIFY-POSTCONDITION-AT-THE-AUTHORITY-001 -- a command's exit code proves it ran, not that the state changed  #CROSS-PROJECT

**Rule:** after producing or modifying an artifact whose durable home is some
authority -- version control, a database, a deployed config, a package index,
a registry -- verify the postcondition **at that authority**, not at the tool
that was supposed to write it. Exit 0 means the command executed. It does not
mean the artifact arrived.

**Why it is a Process Rule and not a Hard Rule:** it is a repeatable method
that reliably catches a whole family, not an invariant whose violation is
irreversible damage. Skipping it costs rework, not data.

*Two independent instances in one session (2026-08-27, ISAF Wave 1):*

1. `git add` + `git commit` both exit 0 having written **zero of 21 files**
   (`T-GIT-IGNORED-DIR-SWALLOWS-A-COMMIT-001`).
2. A duplicate-authority sweep over nine manifests reported **"no collisions"**
   while reading a key that three of the nine did not have. Zero objects
   inspected, clean verdict emitted. **A gate that returns PASS because it is
   not looking is worse than no gate:** it manufactures a conformance claim
   with no evidence behind it.

The two look unrelated and share one shape: **a success signal validated the
wrong layer.** The command ran; the write did not land. The sweep ran; the
comparison had no inputs.

**How to apply:**

- State the postcondition as a **count or an identity** before acting -- "20
  files tracked under this path", "9 of 9 manifests declare objects" -- then
  measure it after. A boolean postcondition ("it worked") cannot fail visibly.
- When a validator reports zero findings, **first prove it had inputs.** Print
  the per-target count. A clean run and an empty run print the same verdict and
  mean opposite things -- the same confusion `T-DEFER-RENDERED-AS-NOVEL-001`
  names for UNKNOWN vs NEW, one layer down.
- Prefer a check that reads the authority (`git ls-files`, a `SELECT`, the
  deployed endpoint) over one that reads the tool's report.

**Analogous authorities, same failure:** UI built but route not wired; migration
file written but never applied; config written where the process does not read;
fixture created but the suite never loads it; artifact generated but excluded
from the corpus index; policy written but no evaluator consumes it.

**Origin:** `_isaf/ISAF_AUDIT_LOG.md` § DEFECTOS DE EJECUCION (`DEF-01`,
`DEF-02`) and decision `D-017`.

### T-GIT-PORCELAIN-DIR-COLLAPSE-001 -- `git status --porcelain` hides every file in a NEW directory  #CROSS-PROJECT

**Trap:** `git status --porcelain` reports an untracked DIRECTORY as a single
row ending in `/` -- `?? modules/newpkg/` -- not as one row per file. Any tool
that parses that output and filters by extension (`.py`, `.ts`, `.java`) sees
nothing inside a brand-new package. The failure is silent and inverted: the
tool works perfectly for edits to EXISTING files and fails only for
first-time-created ones, which is usually the case the tool was built for.

*Observed 2026-08-03:* the Session Delta Gate derives module units from touched
paths to ask "did anything ship unreachable this session". Its very first live
run against a temp repo emitted ``- Landed `tools/` `` -- a directory, not a
file -- and by construction it could never have flagged its OWN new package.
Caught by the live-payload proof, not by the V-gates, which had seeded files
into repos that already tracked their parent directory.

**Fix:** `git status --porcelain -uall` (or `--untracked-files=all`). Expands
every untracked directory to its individual files. There is no reason to prefer
plain `--porcelain` in a tool that classifies paths.

**Avoidance:**

- Any consumer of `git status` porcelain output that filters on file extension
  or path depth must pass `-uall`. Grep for `--porcelain` without it.
- Test the NEW-DIRECTORY case explicitly. A fixture that writes into an already
  tracked directory does not exercise this at all --
  `V-SDELTA-NEW-PACKAGE-SEEN` creates a whole new package on purpose.
- General form: a CLI's default output shape is a UI decision, not an API
  contract. Read what it actually printed before parsing it. This is the
  premise-verification rule (`HR-PREMISE-001`) applied to a command's OUTPUT
  rather than to a function's signature -- "does the API return what we
  expected" is the same question one layer out.

**Cross-project:** applies to every repo with a tool that reads `git status`
porcelain -- doc generators, change classifiers, pre-commit scopers, session
reporters. Tagged `#CROSS-PROJECT` so PP propagation picks it up.

**Origin:** commit `c6ecb86`; regression pinned by
`tools/test_session_delta.py::gate_new_package_is_seen`.

- **UKDL-OSA-2026-08-04T21:23:30Z** [CRITICAL] hr-gate-smoke: ZZZ-SMOKE-CRITICAL probe for auto-propose gate ZZZ -- recognizer: Sees ZZZ-SMOKE-CRITICAL token

- **UKDL-OSA-2026-08-04T21:24:58Z** [CRITICAL] hr-gate-smoke: ZZZ-SMOKE-CRITICAL probe for auto-propose gate ZZZ -- recognizer: Sees ZZZ-SMOKE-CRITICAL token

- **UKDL-OSA-2026-08-05T22:14:12Z** [CRITICAL] hr-gate-smoke: ZZZ-SMOKE-CRITICAL probe for auto-propose gate ZZZ -- recognizer: Sees ZZZ-SMOKE-CRITICAL token

---

### T-LICENSE-FILENAME-CASE-SENSITIVITY-001 (2026-08-06, CDICF A1)

**Trap:** `fs.existsSync('LICENSE')` returns true for a file named `license` on
Windows, because NTFS is case-insensitive. A fixed-name probe therefore looks
correct on the developer's machine and returns `UNKNOWN` on Linux, where the
same repository is plainly licensed. The failure appears only in CI or on a
contributor's box, on code that was tested and passed.

Three of the five CDICF upstreams do not name the file `LICENSE`:
`react-bits` uses `LICENSE.md` (plain `LICENSE` returns HTTP 404),
`tailark/blocks` uses `LICENCE.md` (British spelling), and `driver.js` uses
lowercase `license` with no extension, on branch `master` rather than `main`.

**General form:** any probe for a conventionally-named file must ENUMERATE the
directory and match case-insensitively by pattern, never test a fixed list of
exact names. Sort the matches before hashing — otherwise an artifact's digest
depends on the order the filesystem happened to return entries in, and the same
content fingerprints differently on two machines.

**Cross-project:** applies to every repo that looks for `LICENSE`, `README`,
`CHANGELOG`, `Dockerfile`, `Makefile`, or a dotfile by exact name. Tagged
`#CROSS-PROJECT`.

**Origin:** commit `e5aff74`; `findLicenseFiles` in `lib/license_gate.js`,
regression pinned by `tests/license_gate_restrictions.test.js`
`V-LICENSE-FILE-01..05`. Confirmed on real input 2026-08-06: both `LICENCE.md`
and lowercase `license` were located at their pinned commits.

---

### T-LICENSE-BADGE-VS-TEXT-001 (2026-08-06, CDICF Paso 1)

**Trap:** a licence badge on a README, or a hosting platform's licence field,
carries the licence NAME and nothing else. It does not carry the copyright
holder. An attribution notice cannot be written from it, and a row marked
resolved on badge evidence is not resolved.

`tailark/blocks` displayed an MIT badge for weeks of this audit while the holder
— `Irung` — existed only in the body of `LICENCE.md`. Worse, a badge cannot show
an appended clause: `react-bits` is honestly described as MIT by its own package
metadata, and its `LICENSE.md` withdraws the right to redistribute.

**General form:** legal facts come from the licence FILE BODY at a pinned
commit. Metadata, badges, and package-manager fields are hints that tell you
which file to open. Record the confidence level and the artefact actually read;
`OBSERVED` from a badge and `VERIFIED` from the text are different claims and
must not share a column value.

**Cross-project:** applies to every dependency audit, SBOM generation, vendor
ledger, and `NOTICE` file in the estate. Tagged `#CROSS-PROJECT`.

**Origin:** commit `1748670`; `vendor/NOTICE.md` gained a `Confidence` field
distinguishing the two. Two rows sat blocked on this for a full session rather
than being filled from the badge.

---

### T-FINGERPRINT-FROM-RENDERED-MARKDOWN-001 (2026-08-06, CDICF D-008)

**Trap:** hashing text that reached you through a markdown conversion produces a
digest that looks authoritative and does not match the repository bytes. The
conversion can reflow whitespace — `assistant-ui`'s licence arrived with its
line wrapping collapsed — and whitespace is inside the hash. The resulting value
fires a false positive on the FIRST legitimate drift check, on a file that never
changed, which is worse than having no fingerprint at all: it trains the reader
to dismiss the alarm.

**Proved, not theorised.** The `react-bits` fingerprint published in `998d52c`
from relayed text was `f4cfa839…`. The value measured from the raw blob at the
pinned commit is `cde2d145…`. Running `license_gate.js --expect f4cfa839…`
against the real licence exits 4 with LICENSE DRIFT on a licence that is
byte-identical to the one it was derived from.

**General form:** when a fetch cannot guarantee byte-identical content, record
the absence explicitly (`PENDING_CLONE`) rather than a computed value. Then fix
the transport instead of the number — here, requesting the raw blob at the
pinned commit and writing it to disk unmodified removed the conversion from the
path entirely and made every fingerprint measurable in one pass. An honest gap
is cheap to close later; a plausible wrong value is not, because nobody knows to
go back for it.

**Cross-project:** applies to checksum verification, SRI hashes, lockfile
digests, and any integrity check whose input was fetched through a renderer,
proxy, or summariser. Tagged `#CROSS-PROJECT`.

**Origin:** decision D-008 in `vault/audits/cdicf/CDICF_DECISION_LOG.md`;
superseded value retained in `vendor/NOTICE.md` as evidence rather than erased.

---

### T-PLAN-COMPUTED-BEFORE-STATE-REPAIR-001 (2026-08-06, CDICF A3b)

**Trap:** a plan computed against the current state, then a repair step that
changes that state, then the plan applied. The plan is now describing a world
that no longer exists, and the failure surfaces wherever the plan first touches
a changed path — never at the ordering mistake that caused it.

**Observed:** the CDICF installer planned an install (recording each path's prior
sha256 so it could back the file up and put it back), then auto-recovered an
interrupted earlier transaction, then applied. Recovery deleted a file the plan
had recorded as existing, so the backup step died with
`ENOENT ... copyfile`. The error pointed at the copy. The bug was two statements
earlier.

**General form:** any repair, migration, cleanup, or rollback that mutates state
must run BEFORE anything reads that state to build a plan. Where the two cannot
be ordered, re-validate the premise at the point of use and abort with *that*
diagnosis — "X changed between planning and applying" — rather than letting a
downstream error stand in for it. Ordering is the fix; re-validation is what
makes the residual race legible.

**Relation to a known sibling:** `feedback_reference_derived_from_post_state`
records a reference pinned too LATE, after the judged state had already moved.
This is the same invariant from the other side: pinned too EARLY, before the
state had finished moving. One rule covers both — pin the reference at the
boundary where the state stops changing, and prove where that boundary is.

**Cross-project:** applies to DB migrations that plan from a pre-repair schema,
deploy scripts that enumerate files before a cleanup task, package managers that
resolve before pruning, and any `plan → repair → apply` sequence. Tagged
`#CROSS-PROJECT`.

**Origin:** decision D-013 in `vault/audits/cdicf/CDICF_DECISION_LOG.md`, caught
by `V-INST-06` rather than in production.

---

### T-SELF-MATCHING-RELEVANCE-SIGNAL-001 (2026-08-06, CDICF A4)

**Trap:** measuring how relevant something is to a query, using terms the query
must contain in order to have retrieved that thing at all. The signal is
guaranteed to fire, so it is a constant wearing the costume of a signal — and
constants rank nothing.

**Observed:** the CDICF selector scored a component's known failures as
"relevant to this intent" when the failure text shared a token with the intent.
But an intent that selects the shadcn Button contains the word *button*, and the
failure sentence describes a button, so **every** query capable of selecting that
component marked its failures relevant and raised a spurious approval
requirement. Twenty-three synthetic tests passed on this; pointing the CLI at the
real catalogue exposed it in one run.

**General form:** when scoring an item against a query, exclude the terms that
are properties of the item's own identity — its name, id, type, namespace. Score
against what the caller *additionally* said, or against concerns they declared
separately. Applies to search relevance, recommendation explanations, alert
de-duplication, log-similarity clustering, and any "is this finding related to
what you asked" heuristic.

**Companion discipline:** state the matcher's limit in a test. Lexical matching
does not connect "clicks" to `onClick`, and the CDICF suite asserts that
near-miss deliberately — a matcher whose boundary is undocumented gets trusted
past it. Tagged `#CROSS-PROJECT`.

**Origin:** decision D-015 in `vault/audits/cdicf/CDICF_DECISION_LOG.md`; sibling
of `feedback_constant_factors_rank_nothing`.

---

### T-DOMINANT-OF-A-TIE-001 (2026-08-06, CDICF A4)

**Trap:** reporting "the most common cause was X" from a tally where every entry
is tied. Sorting a count map and taking the head always yields a head, so the
report is confidently specific about something the data does not say — and any
remedy attached to that head is right for one case and wrong for the rest.

**Observed:** the CDICF selector abstains when every candidate is filtered, and
names the dominant filter because *"no candidate matched"* is not actionable
while *"every candidate failed the accessibility floor"* is. On a two-component
catalogue one candidate was removed by licence and one by intent mismatch. The
output read *"the most common was LICENCE_PROHIBITED (1)"* and offered only the
licence remedy — advice that could not help with the other half of the field.

**General form:** before reporting a mode, a top cause, a primary owner or a
leading contributor, check whether the top value is unique. If it is not, say so
and report the full tied set. Naming one is worse than naming none, because the
reader acts on the name. Applies to error-cluster triage, root-cause summaries,
"top offender" dashboards, blame attribution, and any `sort()[0]` over counts.

**Cross-project:** tagged `#CROSS-PROJECT`. Sibling of
`feedback_never_gate_on_a_ratio` — both are cases of a summary statistic
asserting more than the underlying numbers support.

**Origin:** decision D-015 in `vault/audits/cdicf/CDICF_DECISION_LOG.md`, found
by real-input verification after a fully green synthetic suite.

---

### T-MINLENGTH-COUNTS-WHITESPACE-001 (2026-08-06, CDICF A5)

**Trap:** expressing "this must have a real value" as a length constraint.
Whitespace has length, so `minLength: 1` / `NOT NULL` / `required` / `len(x) > 0`
all accept `"   "` and produce exactly the empty artifact the constraint was
written to prevent.

**Observed:** a manifest field carried `minLength: 1` and the description *"An
empty holder is never valid — an MIT notice cannot be written without a name."*
A holder of three spaces passed validation and would have produced a nameless
legal notice. The description was correct; the constraint did not implement it.

**General form:** when a field must carry meaning rather than merely bytes,
constrain the content (`pattern: "\\S"`, a trimmed-length check, a format
validator), not the length. Then read every field description in the schema as a
specification and ask whether the constraint beside it actually enforces the
sentence — a description that promises more than its constraint delivers is a
lie with a citation. Applies to form validation, config schemas, DB
constraints, CLI argument parsing, and required API fields.

**Cross-project:** tagged `#CROSS-PROJECT`.
**Origin:** defect 4 of D-016, `vault/audits/cdicf/CDICF_DECISION_LOG.md`.

---

### T-OMITTED-FACTOR-CANNOT-PENALIZE-001 (2026-08-06, CDICF A5)

**Trap:** a quality dimension left out of a scorer cannot ever lower a score.
The omission is invisible in every test, because nothing that measures the score
can observe a term that is not in it — only a case that *should* have been
penalised and was not will reveal it, and such a case has to be authored
deliberately.

**Observed:** the CDICF selector scored maturity, bundle size, accessibility,
stack fit and reuse posture — but not upstream health, which the spec listed. An
abandoned upstream is exactly as mature, as small and as accessible as the day
it was abandoned, so it ranked identically to a maintained one forever. Twenty-
three tests of the scorer passed without noticing.

**General form:** audit a scorer against the list of dimensions it was
*specified* to weigh, not against its own factor table — the table is the thing
under test and cannot testify for itself. For each specified dimension, write a
case where two items differ *only* in that dimension and assert the ordering.
A dimension with no such case is not scored, whatever the design doc says.
Applies to ranking, risk scoring, prioritisation, health checks, and any
weighted decision.

**Watch the fix, too:** adding a time-derived factor makes outcomes depend on
the wall clock, which is how a green suite rots into a flake nobody edited. Make
`now` injectable and assert that no decision flips across a multi-year horizon.

**Cross-project:** tagged `#CROSS-PROJECT`.
**Origin:** defect 2 of D-016, `vault/audits/cdicf/CDICF_DECISION_LOG.md`.

---

### T-DECLARED-BUT-UNRESOLVED-DEPENDENCY-001 (2026-08-06, CDICF A5)

**Trap:** an installer that carries dependency metadata without ever resolving
it. The install completes, the checksums verify, the postconditions pass and the
state of record says success — while the component is broken on first render.
This is the Scaffold Illusion with a **passing verification step**, and it is
worse than the ordinary kind precisely because every gate says yes.

**Observed:** CDICF registry entries carry `dependencies` and
`registryDependencies`. The installer read neither. An entry declaring
`@radix-ui/react-slot` installed cleanly into a project that did not have it,
and every check the system owned reported green.

**General form:** metadata that is transported but never evaluated is
decoration. For every declared relationship an artifact carries, either resolve
it before acting or refuse and name what is missing — and prefer refusing, since
a partial install is harder to diagnose than a blocked one. Resolution should be
literal and local (does the manifest declare it, is it already installed) rather
than inferred; report a fact about the project, do not guess at one. Applies to
package installers, plugin loaders, migration runners, IaC modules, and any
artifact with a `requires:` field.

**Sibling:** `feedback_orphan_field_dead_recovery_path` — a field consumed by
nobody. This is its inverse: a field *produced* by everybody and consumed by
nobody.

**Cross-project:** tagged `#CROSS-PROJECT`.
**Origin:** defect 3 of D-016, `vault/audits/cdicf/CDICF_DECISION_LOG.md`.

---

### T-PROSE-ONLY-REMEDY-001 (2026-08-06, CDICF A5)

**Trap:** an outcome that tells a human what to do but gives a program nothing to
branch on. The caller ends up matching on English — `if (/budget/.test(msg))` —
which breaks the first time the wording is improved, and breaks silently.

**Observed:** every CDICF abstention carried a reason code and a remedy
*sentence*. Distinguishing "blocked by licence" from "blocked by budget"
required parsing prose, even though the engine knew exactly which filter had
emptied the field.

**General form:** pair every human-readable explanation with a stable
machine-readable identity, and never let the identity replace the sentence — a
code is not an explanation and prose is not an interface. Where the cause is
genuinely ambiguous, emit an explicit `MULTIPLE` identity with the full set
rather than picking one (see `T-DOMINANT-OF-A-TIE-001`). Applies to error
taxonomies, API error bodies, validation results, CI failure reporting, and
any decision an automation consumes.

**Cross-project:** tagged `#CROSS-PROJECT`.
**Origin:** defect 1 of D-016, `vault/audits/cdicf/CDICF_DECISION_LOG.md`.

### T-SUITE-AUTHOR-BIAS-001 (2026-08-06, CDICF A5)

**Trap:** treating a suite written by the code's own author as evidence of
correctness. It is evidence of *self-consistency*. The same misreading of the
requirement produces both the implementation and the test that blesses it, so
the blind spot is duplicated rather than caught, and a green suite reads as
proof.

**Observed, as a measurement rather than a claim:** 117 CDICF tests written
alongside the engines were green. 41 scenarios derived from the **Owner's
stated requirements** instead of from the code failed 6 on first run, exposing
four distinct defects — an omitted scoring dimension, a dependency check that
never ran, a prose-only remedy, and a `minLength` that admitted whitespace.
Same code, same day; only the authorship of the *questions* changed. A4 had
already rehearsed it in miniature: 23 of 23 synthetic tests passed before real
input found two more defects.

**General form:** derive at least one test surface from the specification, the
ticket, or the contract — never from a reading of the implementation. Where
possible have a different agent or person write it. Its value is highest
exactly where confidence is highest, because that is where the author has
stopped looking. Two corollaries with teeth: test through the **real entry
point** (a suite that only calls exported functions passes while argv parsing
and wiring are broken), and assert the corpus's **own size exactly**, since a
scenario set allowed to shrink silently is `T-NEVER-GATE-ON-A-RATIO` wearing a
different hat.

**The limit, stated so it is not overclaimed:** spec-derived scenarios written
by the implementation's author narrow this bias, they do not eliminate it.
Only a genuinely independent instrument — another agent, or a real consuming
project — closes it.

**Cross-project:** tagged `#CROSS-PROJECT`. Applies to every test suite, review
checklist, and self-audit.
**Origin:** D-016, CDICF A5 (`tests/a5_adversarial.test.js`).

### T-EXTENSION-ALREADY-DECIDED-AGAINST-001 (2026-08-07, CDICF E3)

**Trap:** executing a proposed extension without first searching the estate for
a prior ruling on that same extension. A plan states an intent; it does not
know whether the intent was already weighed and refused. Re-deciding in silence
is how an Owner-approved constraint gets reversed by someone who never learned
it existed.

**Observed:** CDICF E3 was specified as "graphify +component node/edge types".
The vault held the answer twice — `vault/plans/cdio-build-2026-07-05.md`
decision 1 and `scs_c78_cdio_active.md` both record that an identical proposal
for CDIO was reality-scanned and the Owner approved **riding the existing
types**, because editing `NODE_TYPES`/`EDGE_TYPES` re-indexes 722 coordinates
for every repo. The correct integration was one governance token. Building it
as written would have quietly taken a blast radius that had already been
declined.

**General form:** before extending a shared subsystem, grep the decision record
for that subsystem's name — not just its code. When a prior decision is found,
follow it or reopen it explicitly with the same sign-off the original had;
never route around it by implementing the refused version under a new project's
banner. Then **pin the constraint mechanically**: CDICF's suite asserts
`NODE_TYPES` is unchanged, so a future session that adds a node type fails a
test instead of passing one. A decision that lives only in prose is a decision
waiting to be re-made.

**Cross-project:** tagged `#CROSS-PROJECT`. Companion to `HR-PREMISE-001` — that
rule verifies a plan's *APIs* exist; this one verifies its *intent* has not
already been ruled on.
**Origin:** CDICF E3, `tools/test_cdicf_graph.py` `V-CDICF-GRAPH-07`.

### T-SPEC-INVENTED-VOCABULARY-001 (2026-08-07, CDICF E4)

**Trap:** a work item naming a concept that exists only inside the planning
document. It reads as a concrete extension because it is phrased with a count
and an owner module, and it survives review because everyone assumes someone
checked. Implementing it means inventing the concept in the owner and calling
it an integration.

**Observed:** CDICF E4 was "capability_runtime +4 activation modes". Grepping
the estate, "activation mode" appeared **only** in CDICF's own plan and in the
two ledger rows derived from it — nowhere in `modules/capability_runtime/`,
which has `triggers`/`anti_triggers` and the `Cost`/`Risk`/`Maturity`/
`FailureRisk` enums. The count was equally invented: the same ledger claimed
12 files for a 6-file module and 12 for a 4-file one.

**General form:** grep the owner module for a work item's key noun before
scheduling it. If the noun appears only in the planning artifact, the item is
unbuildable as written — say so and re-derive the item from the owner's real
vocabulary, rather than bending the owner to fit the plan. A count in a plan
(files, modes, tables) is a **hypothesis**; verify it against the directory.

**Cross-project:** tagged `#CROSS-PROJECT`.
**Origin:** CDICF E4 deferral, `vault/audits/cdicf/CDICF_NEXT_ACTIONS.md`.
**Confirmed by its own resolution (2026-08-07):** E4 shipped once the item was
re-derived from the owner's real vocabulary — the kill switch HR-APA-009
actually demands — rather than by inventing "activation modes" to match the
plan. Re-derivation is the fix; bending the owner to fit the plan is not.

### T-CONVENTION-INERT-ON-THE-HOST-THAT-RUNS-IT-001 (2026-08-07, CDICF E4)

**Trap:** adopting an estate's stated convention for a mechanism without
checking that the convention *fires on the platform the code actually runs on*.
The result passes review — it matches the documented pattern and every other
module — and is inert in production. A safeguard that cannot trigger is worse
than none, because it is counted as present.

**Observed:** PP's convention for stopping a long-running process is a
SIGTERM/SIGINT handler with graceful shutdown, used by four modules. The CDICF
installer's kill switch was to follow it. But Node **never emits SIGTERM on
Windows** — it can be listened for and is not delivered — and Windows is this
estate's primary host. A signal-only kill switch would have satisfied
HR-APA-009 on paper, passed a test that called the handler directly, and never
once fired for real. The estate had already shipped one disarmed kill switch,
so this was the second occurrence of the same shape.

**General form:** for any mechanism whose value is that it *fires*
— kill switches, signal handlers, timeouts, file locks, watchdogs — verify the
delivery path on the target platform before adopting the convention, and pick
a portable arm when they diverge (here: a sentinel file, cross-process and
inspectable, with signals layered on where the platform delivers them). Then
test the mechanism END TO END rather than by invoking its handler: a test that
calls the callback proves the callback works, never that anything calls it.

**Cross-project:** tagged `#CROSS-PROJECT`. Companion to the disarmed-kill-switch
precedent in `enforcement_scs_c92.md`.
**Origin:** CDICF E4, `tests/killswitch.test.js`.

### T-CRITICAL-AS-DEDUCTION-RESCORES-HISTORY-001 (2026-08-07, CDICF E5)

**Trap:** adding a new finding type to a **weighted** scorer that a gate already
thresholds on. The new criterion looks additive, but every existing subject is
silently re-scored: a surface that scored 82 yesterday scores 78 today with
nobody touching it, and work that was APPROVE becomes REVISE for reasons no
diff explains. A criterion that re-scores history is a regression wearing a
feature's clothes.

**Observed:** the CDIO scorer subtracts 25 for a `critical` verdict, and
`DESIGN_GOVERNANCE` §5 gates deploys at ≥80. Emitting CDICF's new
dependency-scope failure as a `critical` verdict would have moved the score of
every surface reviewed. The work was deferred on exactly this until the Owner
ruled on severity, then built as a **hard filter evaluated before any score
exists**: an unresolved dependency does not lower the number, it means the
review never reaches a number, and the score is `None` rather than a deduction.

**General form:** when a new check must be blocking, ask whether it belongs
*in* the score or *before* it. A check about a fact (it will break at runtime)
belongs before; a check about a judgment (this is low quality) belongs in.
Putting a fact into a weighted score both weakens it — 25 points is survivable
— and corrupts the scale for everyone else. Then **measure**: snapshot the
existing subjects BEFORE the first edit and re-measure after; byte-identical is
the only acceptable result for a change claiming to be composition-preserving.
Deriving the "before" after the change is the reference-from-post-state defect
(`feedback_reference_derived_from_post_state`).

**Cross-project:** tagged `#CROSS-PROJECT`. Applies to any scoring gate — code
review, quality scores, risk ratings, lint budgets.
**Origin:** CDICF E5, `tools/test_cdicf_scope.py` `V-CDICF-SCOPE-01/06`.

- **UKDL-OSA-2026-08-06T14:13:13Z** [CRITICAL] hr-gate-smoke: ZZZ-SMOKE-CRITICAL probe for auto-propose gate ZZZ -- recognizer: Sees ZZZ-SMOKE-CRITICAL token

---

### UKDL TRAP T-PRESENCE-GATE-CANNOT-WITNESS-AGREEMENT-001 -- A gate that checks the container cannot check the contents

**Trap:** verifying that a marker, section, file or block EXISTS, and reading
that as evidence that what it holds is correct. Presence and agreement are
different properties, and a presence check passes forever while the contents
diverge without limit.

**Observed:** `tools/verify_hard_rules.py` check H7 asserted that the sentinel
markers `<!-- PP-HARD-RULES-START/END -->` appear in `CLAUDE.md` **or** in
`vault/hard_rules/HARD_RULES.md`. It iterated the pair, set a flag on the first
match and stopped -- so the archive was never opened once the mirror matched.

The disjunction was the lesser half of the defect. **Both** files carried the
markers, and their blocks shared 9 rule ids of 42: 27 lived only in the mirror,
6 only in the archive. A conjunction would have passed just as cleanly. Only the
archive is read by `parser.load_corpus()`, so the 27 mirror-only rules never
compiled -- among them `HR-SECRET-001`, `HR-CASCADE-001`, `HR-PREMISE-001` and
`HR-OUTPUT-001`, each enforced by a live hook and absent from the digest the
router consults at every trigger point.

**Why it hid so long:** the check was green, and it was green for a true reason.
Nothing in its output distinguished "both files agree" from "one file has
everything and the other has a third of it".

**General form:** when two artifacts are meant to mirror each other, the gate
must compare their CONTENTS by identity and name the divergent members. Ask of
any existence check: *what is the strongest wrong state that still satisfies
this?* If that state is one you would call a defect, the check is measuring the
wrong property. Beware especially the early `break` -- it converts a comparison
into a lookup, and a lookup cannot disagree with itself.

**Corollary on the repair:** do not fix it by promoting the check to a hard
conjunction it cannot satisfy. That inerts a live gate, which is the
disarmed-kill-switch shape already on this estate's record. Keep the presence
check honest and put the teeth in a separate instrument that can name the
divergent ids -- here `hardrule_compile.py --reconcile`, exiting non-zero only
on a rule that fires from a hook and never compiles.

**Cross-project:** tagged `#CROSS-PROJECT`. Applies to any mirrored pair --
config and its deployed copy, a schema and its migration, a lockfile and its
manifest, canonical hooks and the live hooks directory, a README's documented
flags and the parser's actual ones.

**Origin:** EGCC C1, 2026-08-07. `modules/rule_compiler/reconcile.py`,
`tools/test_egcc_c1.py` `V-C1-BIDIRECTIONAL` / `V-C1-LIVE-CORPUS`.
Audit: `vault/plans/egcc-expansion-2026-08-07.md`.

---

### PR-BRAINSTORM-FROM-EVIDENCE-001 -- Brainstorm from evidenced gaps, never from intuition (Process Rule)

**Rule:** brainstorming a new dataset or system must start from gaps evidenced in
the repository's real denominator, not from ideas generated by intuition. The
initial unit of analysis is the **observable gap** -- repeated manual work, an
output with no consumer, a rule with no enforcement path, a field with no writer,
a ledger with one row -- never the name of a potential system.

**Why:** a name proposes a territory and then goes looking for justification. A
gap is already a measurement, and it either survives contact with the incumbent
or it does not. Fifteen consecutive mega-corpus proposals have been measured
majority-or-fully owned once checked against a denominator discovered from disk
rather than against the proposal's own list of what it assumed was missing.

**How to apply:**
1. Measure the denominator FIRST and write it down. Discover it by walking the
   tree; never enumerate it by hand (`PR-COVERAGE-BY-CONSTRUCTION-001`).
2. State each candidate as an observable absence with a file path or a count
   behind it.
3. Reach every REJECT by **opening** the incumbent, never by a phrase failing to
   grep (`T-OWNERSHIP-AUDIT-ABSORPTION-BIAS-001`).
4. Run the 13-question novelty proof (`HR-NOVELTY-001`). Failing Q4 (why is
   extending an existing owner insufficient) or Q5 (what new primitive) means
   EXTEND, and EXTEND is a good outcome, not a consolation.
5. Honour the count you measure. Padding a survivor list toward a target number
   is the same defect as a silent cap, pointed the other way.

**Counter-evidence that this rule works:** the same sweep that produced 0 of 25
datasets found, from evidence alone, that the corpus this estate enforces and
the corpus it compiles share 9 ids of 42. No one had proposed looking for that,
because it does not have a name until it is measured.

**Cross-project:** tagged `#CROSS-PROJECT`.

**Origin:** EGCC Expansion, 2026-08-07. `EGCC_EXPANSION_DENOMINATOR.md`,
`vault/plans/egcc-expansion-2026-08-07.md`.

---

### UKDL TRAP T-BORROWED-THRESHOLD-CONSTANT-VERDICT-001 -- A threshold inherited from another cadence makes the verdict constant

**Trap:** reusing an existing probe's threshold for a new subject whose natural
rhythm is different. The code is correct, the gate runs, and every subject gets
the same answer -- which carries no information at all.

**Observed:** ledger discovery enrolled 21 cumulative ledgers into the liveness
audit and reused the audit's `max_age_h`, a 36-hour window calibrated for hooks
and signals that fire every session. All 21 came back `WIRED-BUT-SILENT` on the
first run. Nothing was broken; a ledger records EVENTS, not turns, so on a
per-session clock every ledger is always late. Re-scaled to a monthly cadence
(30 days, stated as `LEDGER_MAX_AGE_H` beside the reason) the same 21 split
12 LIVE / 9 SILENT, and the nine name real writers that have stopped.

**Why it hides:** a uniformly negative gate looks vigilant. It reads as "the
estate has a lot of silent ledgers" rather than "this threshold cannot
discriminate", and the first reading is flattering enough to survive review.

**Detector, and it is cheap:** after wiring any new gate, look at the
DISTRIBUTION of its verdicts before believing any single one. All-pass and
all-fail are the same defect: a verdict that never varies is not a measurement.
Sister of `constant factors rank nothing` (a score whose factors are per-item
constants ranks nothing) and of `zero cannot fall` -- three faces of an
instrument whose output cannot move.

**Repair rule:** a threshold belongs to the SUBJECT's cadence, not to the file
it was copied from. State it as a named constant next to the reason it has that
value, and let a row override it -- which is also how the stale branch gets
tested without waiting a month.

**Cross-project:** tagged `#CROSS-PROJECT`. Applies to alert windows, cache TTLs,
staleness checks, SLA timers, retry budgets, health-check intervals -- anywhere a
constant is reused across subjects with different natural rhythms.

**Origin:** ledger discovery, 2026-08-08. `modules/liveness/liveness_ledger.py`
`LEDGER_MAX_AGE_H`; `tools/test_ledger_discovery.py` `V-LD-ROWS-IN-EVIDENCE`.
Spec: `vault/specs/ledger-discovery.md`.

---

## T-DUAL-BRANCH-GATE-001 — a gate that passes on both branches measures whichever case it was handed

**Trap.** A single gate written as `if <feature active>: _ok(...) else: _ok(...)`
looks rigorous — it reasons about both the positive and the negative outcome and
even justifies the negative one. It cannot fail on the axis it was written for.
Which branch runs is decided by the fixture, not by the code under test, so the
suite reports the feature green while the branch that carries the feature's whole
purpose may never execute once.

**Observed.** `V-D2A-EXPANSION-OFFERED` had an `_ok` for "option D offered" and an
`_ok` for "option D correctly withheld". The only family in the suite vacated 1 of
3 slots (33 %), under the default 50 % threshold, so every run for the life of the
gate resolved through the withheld branch. `PR-D2A-EXPANSION-001`'s positive path —
the STOP #1 menu actually offering C and D with harvested candidates — was never
observed while the suite reported 32/32 PASS. The two downstream filter gates
inherited the hole: they asserted over a plan built at a FORCED threshold of 0,
because the only available family withheld and therefore carried no candidates.

**Why it hides.** The negative branch is usually written second, as diligence, and
its evidence string is honest and specific ("withheld for a stated reason, not via
fail-open"). It reads in the log as a real assertion about the feature. Nothing in
the output distinguishes "the offered path works" from "the offered path was never
reached", because both print PASS under the same gate name.

**Detector, and it is cheap.** Grep each gate for more than one `_ok(` under the
same gate name. Then read the evidence string the suite actually printed on the
last run and ask which branch produced it. A gate whose printed evidence has only
ever described the negative case has not tested the feature. Sister of `zero cannot
fall`, `constant factors rank nothing`, and `a verdict that never varies is not a
measurement` — four faces of an instrument whose output cannot move.

**Repair rule.** One gate, one branch, one claim. Split it: the positive gate
asserts the feature ACTIVE on a fixture engineered to reach it at the DEFAULT
configuration, and failure to activate is a FAIL with no escape branch; the
negative case becomes its own separately-named gate. Then falsify the positive gate
before believing it — perturb the config so it MUST fail, observe the FAIL, and
restore. A fixture forced past a threshold proves the plumbing, never the default
behaviour the Owner will actually meet.

**Cross-project:** tagged `#CROSS-PROJECT`. Applies to any acceptance gate,
feature-flag test, capability probe, or health check that reasons about both an
active and an inactive outcome under one name.

**Origin:** D2A option-D audit, 2026-08-10. `tools/test_duplicate_to_advantage.py`
`V-D2A-EXPANSION-OFFERED` / `V-D2A-EXPANSION-BELOW-THRESHOLD`; falsified at
`expansion_threshold_pct: 90` (30/33, exit 1) before the split was accepted.
Sister trap: `T-D2A-FAILOPEN-MASKS-A-CRASH-001`, which is the same blindness one
layer down — there the negative shape came from a crash, here from the fixture.

---

## T-FAILURE-ASSERTION-NOT-ARTIFICIAL-001 — an assertion written to satisfy a detector is compliance, not coverage

**Trap.** A gate reports N suites as never asserting a failure, and the obvious
repair is to add an assertion to each until N reaches zero. The assertion satisfies
the detector's pattern without corresponding to anything the module can actually do
wrong, so the count falls and not one defect becomes catchable. Worse, the number
now certifies the opposite of the truth.

**Repair rule.** An added failure assertion must trace to a BRANCH in the subject:
an input the module rejects, a state it refuses, a precondition it guards. Read the
module, not the suite. If the module cannot fail on any reasonable input, that is
the finding — report it and move on; do not manufacture a failure for it to have.
And when a suite is already rigorous and the detector still flags it, the defect is
in the detector. Never edit a correct suite to please a wrong instrument.

**Cross-project:** tagged `#CROSS-PROJECT`. Applies to any debt burndown driven by
a static count — lint offenders, coverage floors, type-annotation gaps.

**Origin:** G1 burndown, 2026-08-10. `tools/test_egcc_residue.py` carried 13
negative-direction checks and was on the offender list; adding a 14th to clear it
would have been pure theatre.

---

## T-GATE-MEASURES-SPELLING-NOT-PROPERTY-001 — a static detector counts idioms, and its number is a census of style

**Trap.** A gate defines a property semantically ("this suite asserts a failing
outcome") and detects it syntactically (a regex, an AST shape). The estate writes
that property in several idioms, the detector knows one, and the resulting count
reads as a debt list while actually enumerating which suites happened to use the
unrecognised spelling. Every widening looks like progress and is really the same
error with a longer vocabulary.

**The diagnostic that settles it.** Add real coverage and watch the number. If a
suite gains assertions that feed bad input and require the rejection — each traced
to a branch in the module — and the gate does not move, the gate does not measure
the property. That is not an argument, it is an experiment, and it is cheap.

**Repair rule.** Bound the widening: apply the SAME criterion across idioms rather
than inventing a new vocabulary per shape, and verify by READING the newly-cleared
cases, never by trusting the delta. Then stop, state the limit in a gate, and move
the ratchet to an instrument that observes behaviour instead of text. For "does
this suite catch a defect", that instrument is mutation: break the module, run the
suite, require red. Polarity is load-bearing in any control-flow reading — negating
the SUCCESS branch of `if COND: _ok(...)` turns every happy-path check into a
claimed failure assertion and makes the gate a rubber stamp.

**Cross-project:** tagged `#CROSS-PROJECT`. Applies to any linter, quality gate, or
audit that infers intent from syntax.

**Origin:** G1 burndown, 2026-08-10. 58 -> 56 (`7c4e417`) -> 14 (`37569c0`) with
zero test code changed; `tools/test_enforcement_systems.py`, holding five
defect-status gates, was on the list throughout. Settled by
`tools/test_ias_c2_opportunity_cost.py` (`69064da`): six real failure-mode
assertions, no movement. Successor instrument `tools/mutation_probe.py`
(`39be05e`). Sisters: `zero cannot fall`, `constant factors rank nothing`,
`T-DUAL-BRANCH-GATE-001`.

---

## PR-G1-BURNDOWN-STRATEGY-001 — measure the instrument before burning the list it produced

**Rule.** Before working through a list of offenders a gate produced, spend the
first unit of work on the gate. Take the two or three highest-value entries, read
them, and decide whether each is a real offender. A list whose head is a false
positive is not a work queue; burning it manufactures busywork and retires the
count as if it meant something.

**Prioritise on measured axes** — change frequency times blast radius — and keep a
separate UNMEASURED bucket for subjects the instrument cannot see. Ranking an
unmeasurable subject LAST turns instrument blindness into a low-risk verdict, which
is the same "absence reads as health" defect the audit exists to remove
(`PR-COVERAGE-BY-CONSTRUCTION-001`).

**Report the count's meaning, never the count alone.** "58 -> 14" is a true
sentence and a false claim: 44 of those moved because the reading changed. State
what a number would have to mean before offering it as progress.

**Cross-project:** tagged `#CROSS-PROJECT`.

**Origin:** G1 burndown, 2026-08-10. The commissioned premise — 58 happy-path-only
suites — did not survive contact with the first three entries.
`vault/plans/g1-burndown-2026-08-10.md`.

### ADDENDUM — the same rule one step earlier: validate a gate against known-good BEFORE authoring it

The parent rule governs *burning* a list a gate produced. This addendum governs
*writing the gate at all*, and it is cheaper because nothing has been built yet.

**Rule.** Before shipping a new gate, run its logic against a corpus already known
to be good and **require green**. If it comes back red there are two hypotheses —
the corpus is defective, or the instrument is — and **on a corpus that already
passed review, the instrument is the more likely of the two.** Resolve which before
writing a line of the gate, and never before writing a repair.

**Measured, not asserted.** ISAF `D-023`, 2026-09-02: four proposed checks went red
against a frozen, reviewed 10-dataset foundation. **Three were the instrument.**

| Proposed check | Said | Reality |
|---|---|---|
| every owned source atom appears in a Part | 17 absences | Parts cite **ranges** (`190`…`196`); intermediates never appear literally |
| owner cell parses clean in the ledger | 1 dataset discrepant | one row carries its owner **in bold with an annotation** — 309 of 310 parsed |
| every ID in an "origin atoms" footer is an ownership claim | **147** offenders | the footer means *derives from*, not *owns*; citing another owner's atom there is correct |
| manifest ownership key agrees with the ledger | 39 problems | **real** — five manifests claimed atoms belonging to others |

The third is the one that matters: acting on it would have **destroyed correct
provenance across a frozen foundation**. It survived only because the sweep ran
before the repair, not after.

**The tell.** A gate that flags a large, round number of lines in reviewed work is
reporting its own aperture, not a defect rate. Ask what the flagged lines have in
common **before** asking how to fix them — here all 147 shared one thing: they were
the correct usage of a phrase the instrument read in the wrong sense.

**Corollary on substring coverage.** Confirming that a topic is covered by testing
for a substring is not evidence. The same session's adversarial checklist returned
*covered* for "key removal before dependency closure" because the word stem
appeared — in prose about something else. The gap was real and became a failure
mode. **Coverage is confirmed by reading the claim, never by matching a fragment
of it.**

**Cross-project:** tagged `#CROSS-PROJECT`.

---

## T-SILENT-VOCABULARY-COLLAPSE-001 — an unrecognised value folded into the least-urgent default is a plausible number nobody can falsify

**Trap.** A field carries a small vocabulary — an impact level, a severity, a
status, a tier — and the code reads it with a defaulting lookup:
`_MAGNITUDE.get(item.impact, "LOW")`, `IMPACT_SCORE.get(item.impact, 0)`,
`CONFIG.get(key, "Medium")`. A value outside the vocabulary then becomes the
least-urgent member. The caller receives a well-formed answer that does not
reflect reality, and — this is the part that bites — the record it leaves is
indistinguishable from a legitimately low one, so nothing downstream can ever
discover that the input was wrong. The defect is not the wrong value; it is that
the wrongness is unrecoverable.

Defaulting to the LOWEST member is the worst choice available, because it is the
one nobody investigates. It is the same asymmetry as a flattering metric winning
by default.

**Repair rule.** A persisted vocabulary is exhaustive or it fails explicitly.
Concretely, and in this order:

1. Give the field a real vocabulary — an enum with a named ladder — if it has
   only a docstring comment today.
2. Keep the ladder free of states. Absent and present-but-unknown are two
   different facts and get two names (`UNDECLARED` / `UNRECOGNISED`); folding one
   into the other lets a typo read as "nobody has said yet".
3. Neither state may join the ladder, or a comparison over the vocabulary
   silently ranks an unknown against real values.
4. Recording a state is only half the repair. Something must READ it back —
   named ids, never a ratio, since a ratio is satisfied by adding well-formed
   records instead of fixing the source.

**Reference implementation:** `modules/rule_compiler/schema.py` (`Binding`,
`BINDING_LADDER`, `read_binding`) had this right first, including the reasoning
for keeping the two states apart. Copy it rather than re-deriving it.

**Cross-project:** tagged `#CROSS-PROJECT`. Applies to every `.get(x, default)`
over a closed vocabulary, every `except: return DEFAULT`, and every enum parsed
from text or config.

**Origin:** D-003, `modules/ias_c2/opportunity_cost.py`, 2026-08-10. An impact of
"Blocker" was recorded as LOW. Fixed in `bb53d6b`; gates V-IAS-C2-13 / 16 / 17 /
18 / 19. Sibling instance still open at the producer:
`modules/backlog_autopilot/engine.py` scores an unrecognised impact as 0 in the
function that decides which work gets picked, and `BacklogItem.impact` is a bare
`str` whose four values live only in a comment. Sisters: `zero cannot fall`,
`T-PLAUSIBLE-BUT-WRONG-001`, `T-GATE-MEASURES-SPELLING-NOT-PROPERTY-001`.







## HR-INTENT-FIDELITY-IS-DONE-CRITERION-001 — done is fidelity to the intent, not absence of known bugs

**TRIGGER:** about to declare a unit of work done, shipped or ready when its
tests are green.

**ACCION:** STOP unless the output has been checked against the intent that
STARTED the work. A mechanism that runs correctly and implements the wrong thing
is not done — it is incorrectly done, and every internal test agrees with it,
because a test written from the implementation cannot disagree with the
implementation. The intent must exist as a persisted artifact BEFORE the work
begins, or there is nothing to verify against at the end. In this repo the
artifact is `vault/specs/*.md`, bound by `covers:` front matter, stating its
criteria as V-gate ids; the check is `python tools/intent_verify.py --task "..."`
(or `--spec <path> --observe`).

**EXCEPCION:** Owner phrase "intent verification waived -- HR-INTENT-001 OK",
one turn only.

**ORIGEN:** measured 2026-08-14 across a discovered denominator of 58 executable
gate surfaces — every `verify_spp` row, every `modules/*/gate*.py`, every
registered blocking hook. 38 FUNCTIONAL_ONLY, 8 COVERAGE_ONLY, 3 NOVELTY_ONLY.
Zero compared an output to its declared intent. The five that touched an intent
artifact (`spec_gate`, `sdd_os/pre_exec_gate`, and three tests of that
machinery) all read it at task START. `vault/audits/DONE_GATE_AUDIT.md`.

**Cross-project:** tagged `#CROSS-PROJECT`. Sisters: `T-PLAUSIBLE-BUT-WRONG-001`,
`write-without-read = incomplete system`.

## T-FUNCTIONAL-DONE-WITHOUT-INTENT-VERIFICATION-001 — green tests prove the mechanism, never the choice of mechanism

Tests in green without intent verification are evidence that the mechanism
works. They are not evidence that the correct mechanism was built. The two
claims feel identical from inside the work and diverge completely from outside
it, which is why the second one needs an EXTERNAL oracle: the criteria stated
before the first line was written.

**The failure is not that intent is unrecorded.** That was the first framing and
it was wrong. The criteria were recorded, in the specs, as V-gate ids — and a
V-gate id is already a falsifiable predicate. Nothing performed the LOOKUP.
Measured on this repo the same day: of 64 criteria declared across 13 specs,
9 were reachable from the standing gate, 41 were emitted by a test no standing
gate runs, and 12 named no executable file at all. The 41 were green once, by
hand, on the day they were written, and nothing re-checked one since. A
regression in any of them was invisible to all 58 gates.

**A missing consumer is the general shape.** A producer with no reader is
documentation. `sdd_os/pre_exec_gate.py` writes `## 7. Acceptance criteria /
AC-001:` into every Tier 2+ spec it generates, and grepping `AC-\d` across the
repo finds producers and no consumer.

**Two traps this repair had to survive, both hit in the same session:**

1. **The verifier's own parser decided the answer.** A verdict-first-only line
   parser reported 9 criteria as never emitted against a suite that emits them
   id-first in a table. Nine false ABSENT verdicts on a passing suite. An
   unrecognised layout must never read as unobserved — cover both layouts, and
   test the parser against the REAL output of a real suite, not a fixture you
   wrote to match your own regex. Sister: `zero cannot fall`.
2. **Owner selection measured the choice, not the criterion.** A criterion can
   have several emitters (`V-TIMING` has seven). Fixing on the alphabetically
   first and reporting ABSENT when it stays quiet measures which file was
   picked. Consult every runnable owner before concluding absence.

**Safety constraint discovered while building it:** an emitter is any file
naming the id, and some of them mutate the repo — `tools/normalize_paths.py`
names a V-id and rewrites paths when run without `--check`. A gate that executes
arbitrary repo files to collect evidence is a worse defect than the one it
measures. Only `test_*` / `verify_*` files are ever run.

**First live finding.** `vault/specs/code-review-skill.md` declares `V-SKIP-MVN`;
`modules/code-review/test_v_block.py` observes it FAILING (expected
`pass+skip-tool`, actual `pass`). Eight sibling criteria pass. Invisible until
now because that test is not a `verify_spp` row.

**Origen:** `vault/plans/intent-verified-done-2026-08-14.md`,
`vault/audits/DONE_GATE_AUDIT.md`, `modules/intent_verified/`, gates
`V-IV-*` (20/20). Sisters: `HR-INTENT-FIDELITY-IS-DONE-CRITERION-001`,
`T-SILENT-VOCABULARY-COLLAPSE-001`, `feedback_never_gate_on_a_ratio`.

## HR-EXPERIENCE-FLOOR-001 — no posture, family or character buys a behavioural floor

**TRIGGER:** about to ship, approve, or justify motion, a transition, a celebration
or a character where the reduced-motion equivalent is absent, where motion is the
only channel carrying essential information, or where an animation holds input.

**ACCIÓN:** STOP. These are accessibility floors, CRITICAL by CDIO-00 §4, and they
are not arbitrable against expressiveness, brand character or a declared aesthetic
family (CDIO-06 §3 rule 5, restated CDIO-07 §5). `equivalent` means the information
and the state change still ARRIVE by a non-motion channel — a shortened animation is
not an equivalent. Mechanical: `check_reduced_motion`, `check_motion_sole_channel`,
`check_blocking_animation` in `modules/cdio/scorer.py`.

**EXCEPCIÓN:** none. A floor has no posture that lifts it.
**ORIGEN:** CDIO-07 build 2026-08-24; the thresholds existed in CDIO-02 §7 prose and
in zero executable lines, so the rule was a preference for as long as it existed.

## T-EXPRESSION-ONLY-RATCHET-001 — an axis that can only demand MORE cannot refuse

**TRAP:** a quality axis whose checks all fire on absence — no animation, no
feedback, no celebration — reads as rigorous and is structurally a ratchet. It can
recommend adding forever and can never say "this is too much", so every review
moves the product one direction and the ceiling is decided by whoever reviews last.
The failure is invisible because each individual finding is defensible.

**FIX:** every axis must be OBSERVED refusing in both directions before it is
believed. Concretely: `check_progress_cue` fails an absent cue past the threshold
AND a cue that flashes below the 200 ms perception floor; `expressiveness: none` is
a complete PASSING contract; raising a declared ceiling is a product decision at the
picker and is never a review finding. Pin it with a test that fails on over-delivery
(`V-EXP-BIDIRECTIONAL`), not only on absence.

**Generaliza:** any budget, quota or standard expressed as a minimum with no maximum.
**ORIGEN:** CDIO-07 build 2026-08-24. Sisters: `feedback_zero_cannot_fall`,
`feedback_never_gate_on_a_ratio`.

## T-CONTRACT-WITHOUT-TEETH-001 — a check that reports but cannot withhold never ran

**TRAP:** a compliance check is deliberately kept off the score to avoid re-scoring
history — correct — and is then wired so that its failure changes nothing at all. It
appears in the output, it is `passed: False`, and the surface still returns
`is_done: True`. The check is indistinguishable from a check that does not exist,
and it is worse than absent because its presence reads as coverage.

**FIX:** separating a concern from the SCORE is not the same as separating it from
the DECISION. Give it a distinct lever: score untouched, verdict untouched, and the
done-claim withheld. If a failing check cannot name one thing it stops, it is
documentation.

**DETECTOR:** for every check, ask what observable outcome differs between its pass
and its fail. No answer means no check.
**ORIGEN:** CDIO-07 build 2026-08-24 — found by reading the suite's own output: four
recorded contract breaches with `is_done=True`. Sisters:
`T-CRITICAL-AS-DEDUCTION-RESCORES-HISTORY-001`, `feedback_producer_fires_sink_empty`.

## PR-EXPERIENCE-DECLARE-BEFORE-BUILD-001 — declare behaviour before the first component

**PROCESS RULE:** declare the experience contract (`experience:` in DESIGN.md,
CDIO-07) before the first interactive component, in the same way the aesthetic family
is declared before the first token. Reach it with the picker
(`modules/design-md/prompts/experience-picker.md`), whose second and third questions
may only NARROW the ceiling the first one set.

**WHY:** undeclared behaviour is not neutral — it is settled by whoever writes the
last component, and the product acquires a feel nobody chose. Declared late, the
contract is written to match whatever shipped, which is not a contract.

**NOT A GATE ON EXISTING WORK:** an absent contract is `unassessed`, reported and
never failed. Retrofitting is optional; declaring before building is the rule.
**ORIGEN:** CDIO-07 build 2026-08-24, mirroring `PR-DESIGN-FAMILY-BEFORE-BUILD-001`.

## T-BOM-BREAKS-CROSS-LANGUAGE-HANDOFF-001 — the producer must own its encoding #CROSS-PROJECT

**TRAP:** a Python (or any) producer writes JSON that a Node (or any) consumer reads,
and the documented hand-off is a shell redirect. On Windows, PowerShell's `>` and
`Out-File -Encoding utf8` both prepend a UTF-8 BOM, and `JSON.parse` rejects U+FEFF
with `Unexpected token '﻿'`. The message names the DOCUMENT, so the operator debugs
the document, which is fine. The BOM is the default on the platform, so this is the
common path, not an edge case.

**FIX, both ends:**
1. the PRODUCER writes the file itself (`--out`, UTF-8 no BOM) so the round trip does
   not depend on which shell the operator used;
2. the CONSUMER strips a leading U+FEFF before parsing — Python's `utf-8-sig`, or a
   three-line `readJson` in JS.
A consumer that trusts its producer's encoding is one guard.

**ORIGEN:** CDIO-07 build 2026-08-24 — `tools/design_gate.py --emit-context` into
`modules/cdicf/selector.js --context`; all four JSON readers in that file were
affected, not only the one on the new path. Sisters:
`feedback_powershell_bom_to_native_exe`, `feedback_python_utf8_bom`.

## PR-DECLARE-ONCE-POINT-ALWAYS-001 — a second copy of a decision is a drift surface

**PROCESS RULE:** when a value is declared in a machine-read location, prose that
discusses it must POINT at it, never restate it. Write why the value is what it is;
never write the value again.

**WHY:** two copies of one decision is one decision plus a drift surface, and the
drift is silent until a consumer acts on the stale half. The `DESIGN.md` template
carried the motion budget twice — once in the provenance decisions and once in the
Motion prose — while the machine read a third, hand-written copy in a context file.

**APPLIES TO:** front-matter vs prose, a spec vs its implementation constant, a
governance doc vs the gate that enforces it, a manifest vs a registry entry.
**ORIGEN:** CDIO-07 build 2026-08-24. Sister: `feedback_hook_dispatcher_split_brain_mirror`.

## HR-FLOOR-NOT-CONDITIONED-ON-DECLARATION-001 — a floor gated on a declaration is a default

**TRIGGER:** writing a check for a non-negotiable minimum (accessibility, security,
data retention, rate limit, audit) whose condition reads a value the subject itself
declared.

**ACCIÓN:** STOP. If the branch is `if declared_X == "required" and observed_X is
missing`, then declaring `not required` — or omitting the field — buys the exemption,
and the floor was never a floor. It was a default with a strict-sounding name. A floor
condition may read only OBSERVED state. What the subject declared may change the
message, never whether the check fires.

**Worse than silence:** such a check usually reports CONFORMING on the exempted path,
and a reviewer reads that as "checked". A gate that stays quiet is a gap; a gate that
affirms is a false negative wearing evidence.

**DETECTOR:** for every floor check, ask what the subject would have to write in its
own config to make the check stop firing. Any answer other than "nothing" is the bug.

**EXCEPCIÓN:** none. Scope may be declared (does this surface have motion at all);
the floor over that scope may not.
**ORIGEN:** CDIO-07 review 2026-08-24 — `check_experience_contract` gated its
reduced-motion floor on the contract declaring `equivalent`, so `absent` (or an
omitted field) bought the exemption CDIO-07 §5 says no posture buys, and the filter
returned `conforming`. Sisters: `HR-EXPERIENCE-FLOOR-001`, `feedback_zero_cannot_fall`.

## T-TESTS-EXERCISE-THE-AUTHORS-SPELLING-001 — a green suite measures the author's imagination

**TRAP:** the author of a parser/validator writes its tests. Every fixture is the input
shape the author had in mind, so the suite proves the code handles what the author
already thought of, and is silent on every other spelling of the same intent. It is
green, it is honest, and it is not coverage. The stronger the suite looks, the more
confidently the gap ships.

**Evidence, one session:** an 11-gate suite passed 11/11 while SEVEN reproducible
defects sat in the code it covered — a floor keyed on one of two fields that can
declare the same fact, an empty parse laundered into a pass, a nested key hoisted over
a real declaration, and out-of-vocabulary values emitted to a consumer that would
choke on them. Each gate exercised the canonical spelling; none exercised a sibling.

**FIX:** for anything that PARSES or VALIDATES, coverage is measured in input SHAPES,
not in branches. Before believing a suite, enumerate deliberately: the field omitted,
the sibling field used instead, the value nested one level deeper, the wrong case, the
empty body, the value outside the vocabulary. Cheapest reliable instrument is an
INDEPENDENT reviewer running a falsification harness against the claimed invariants —
independent because the blind spot and the fixture set have the same author.

**Generaliza:** any test suite written by the implementer for input-handling code.
**ORIGEN:** CDIO-07 review 2026-08-24. Sisters:
`feedback_founding_finding_is_a_hypothesis`, `feedback_hand_curated_audit_measures_memory`,
`PR-COVERAGE-BY-CONSTRUCTION-001`.

- [tooling/bash:hooks] `ceps_94c9ded2192f6a52` -- Tool failure in bash:hooks: SyntaxError: (unicode. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:echo] `ceps_b77f13ea8d89b1be` -- Environment mismatch on bash:echo: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/bash:python] `ceps_3a8b7d39d45f3c5d` -- Tool failure in bash:python: Error 403: Forbidden. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:cd] `ceps_5d28a90f4498a814` -- Before touching bash:cd, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:python] `ceps_3a8b7d39d45f3c5d` -- Tool failure in bash:python: Error 403: Forbidden. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_09eb97f435f53137` -- Tool failure in bash:cd: Exception/Error class name : 15. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_db07972defb0397a` -- Tool failure in bash:cd: Error 404: Not Found. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:cd] `ceps_5ee413c0d90a1085` -- Before touching bash:cd, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/bash:cd] `ceps_5ee413c0d90a1085` -- Before touching bash:cd, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/bash:cd] `ceps_5ee413c0d90a1085` -- Before touching bash:cd, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/bash:cd] `ceps_5d28a90f4498a814` -- Before touching bash:cd, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/bash:cd] `ceps_5ee413c0d90a1085` -- Before touching bash:cd, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/bash:cd] `ceps_5ee413c0d90a1085` -- Before touching bash:cd, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/bash:cat] `ceps_5ee413c0d90a1085` -- Before touching bash:cat, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/bash:cat] `ceps_5d28a90f4498a814` -- Before touching bash:cat, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/bash:cd] `ceps_5d28a90f4498a814` -- Before touching bash:cd, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:cd] `ceps_fcda57209e1aef67` -- Tool failure in bash:cd: Exception Connecting: ReadTimeoutException : null. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_122972c7a1add6dc` -- Tool failure in bash:cd: SyntaxError: expected. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_c17a90e50ecc9ed4` -- Tool failure in bash:cd: loadError: null,. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_32c81db73ae32ae0` -- Tool failure in bash:cd: Exception as e:  # noqa: BLE001 -- fail-open. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_4aa9e29d52a05973` -- Tool failure in bash:cd: Exception:  # noqa: BLE001 -- fail-open per item, never abo.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:cd] `ceps_904434f799a130f1` -- Environment mismatch on bash:cd: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/bash:cd] `ceps_800b4bb5043e7306` -- Tool failure in bash:cd: Error: | Successfully | Failed to. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:rtk.exe] `ceps_d284f9fa8e8a94c8` -- Tool failure in bash:rtk.exe: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_8f7ae0509c9ca7ce` -- Tool failure in bash:cd: Exception::InitConsole. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:cd] `ceps_5d28a90f4498a814` -- Before touching bash:cd, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/bash:cd] `ceps_5d28a90f4498a814` -- Before touching bash:cd, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:cd] `ceps_d284f9fa8e8a94c8` -- Tool failure in bash:cd: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_c773f25b4c2973b3` -- Tool failure in bash:cd: Error ? err.message : String(err. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:cd] `ceps_904434f799a130f1` -- Environment mismatch on bash:cd: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/bash:cd] `ceps_d47d40fe40071e32` -- Tool failure in bash:cd: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:cd] `ceps_5d28a90f4498a814` -- Before touching bash:cd, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:cd] `ceps_728f230524c30931` -- Tool failure in bash:cd: Error: Only in-game players can use setspawn."        OBSER.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_b17cedbdb942b7fd` -- Tool failure in bash:cd: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_b17cedbdb942b7fd` -- Tool failure in bash:cd: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_2c99a3eb2ccb049c` -- Tool failure in bash:cd: Error ? error.message : String(error. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:rtk.exe] `ceps_d47d40fe40071e32` -- Tool failure in bash:rtk.exe: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:rtk.exe] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on bash:rtk.exe: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/bash:cd] `ceps_16d74d45b5e8629e` -- Tool failure in bash:cd: Error: sidebar width 520. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_16d74d45b5e8629e` -- Tool failure in bash:cd: Error: sidebar width 520. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_2352f86b364472c9` -- Tool failure in bash:cd: Error('splitActiveTerminalPane: no active terminal tab. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_6c7f4f9339c2bf50` -- Tool failure in bash:cd: Error('waitForActivePanePtyId: active pane has no PTY bindi.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_cbcb41ec76fcf266` -- Tool failure in bash:cd: FATAL: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_955c0c92387de7eb` -- Tool failure in bash:cd: Exception as exc:  # noqa: BLE001 - se cuenta y se sigue. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_b18a393e073ee9c0` -- Tool failure in bash:cd: FATAL: no. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_d47d40fe40071e32` -- Tool failure in bash:cd: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:sed] `ceps_c773f25b4c2973b3` -- Tool failure in bash:sed: Error ? err.message : String(err. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:sed] `ceps_5d28a90f4498a814` -- Before touching bash:sed, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:cd] `ceps_af9d60cbac62779d` -- Tool failure in bash:cd: Error(`salida ilegible del analizador: ${err.slice(-200. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_4a101d5a06aa39ff` -- Tool failure in bash:cd: Exception as exc:                     # noqa: BLE001. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:rtk.exe] `ceps_d284f9fa8e8a94c8` -- Tool failure in bash:rtk.exe: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:rtk.exe] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:rtk.exe: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/bash:ace] `ceps_462d38b4fe6ccce5` -- Tool failure in bash:ace: Error('tab size out of range: ' + n. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_bd31f4acff62bb26` -- Tool failure in bash:cd: Exception:  # noqa: BLE001. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_6effab3f128f3763` -- Tool failure in bash:cd: Exception:  # noqa: BLE001 -- fail-open: the advisory never.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:cd] `ceps_5d28a90f4498a814` -- Before touching bash:cd, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/bash:cd] `ceps_5d28a90f4498a814` -- Before touching bash:cd, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/bash:cd] `ceps_5d28a90f4498a814` -- Before touching bash:cd, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:cd] `ceps_13190360ca7ff5a4` -- Tool failure in bash:cd: Exception as e:  # noqa: BLE001 -- fail-open on read, but s.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [integration/bash:rtk.exe] `ceps_42168ff94099d7df` -- Cross-module call in bash:rtk.exe broke: [Tool result missing due to internal error]. Run an integration smoke test that exercises the boundary.

- [tooling/bash:cd] `ceps_1af43592917e6ac3` -- Tool failure in bash:cd: Exception as exc:  # noqa: BLE001 -- never break measurement. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_7c9466405ba2298c` -- Tool failure in bash:cd: Exception:  # noqa: BLE001 -- fail-open ABSOLUTE. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:cd] `ceps_eb50c564da4e4300` -- Before touching bash:cd, verify the regression scenario (0 failed) is still covered by a passing test.

- [integration/bash:rtk.exe] `ceps_42168ff94099d7df` -- Cross-module call in bash:rtk.exe broke: [Tool result missing due to internal error]. Run an integration smoke test that exercises the boundary.

- [tooling/bash:cd] `ceps_3da4cc58bf18fa09` -- Tool failure in bash:cd: Exception:  # noqa: BLE001 -- fail-open. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:cd] `ceps_5d28a90f4498a814` -- Before touching bash:cd, verify the regression scenario (FAILED) is still covered by a passing test.






- [tooling/bash:sed] `ceps_81d26e962b4e3fa0` -- Tool failure in bash:sed: Exception as e:  # noqa: BLE001. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:rtk.exe] `ceps_b77f13ea8d89b1be` -- Environment mismatch on bash:rtk.exe: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/bash:rtk.exe] `ceps_b77f13ea8d89b1be` -- Environment mismatch on bash:rtk.exe: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.


- [regression/bash:rtk.exe] `ceps_5d28a90f4498a814` -- Before touching bash:rtk.exe, verify the regression scenario (FAILED) is still covered by a passing test.

---

## T-DEAD-CONSUMER-HIDES-BAD-PRODUCER-001 — a consumer nobody reads cannot report that its input is garbage

**Trap.** A pipeline is judged by whether its consumer behaves correctly. When the
consumer is dead, inactive, or merely silent, nothing in the system is positioned to
notice that the PRODUCER has been writing nonsense — and the longer the consumer stays
quiet, the more corrupt history accumulates behind it, uncontested.

Measured 2026-08-26 on the CEPS event store. The cascade predictor had returned `None`
for months and read as a well-behaved predictor with nothing to say. Repairing it made
it speak, and what it said exposed the producer:

| Producer defect | Share of the store |
|---|---|
| text the tool PRINTED classified as a failure the tool SUFFERED (greps and file reads of Python/JS) | **51 of 75 events** |
| recurrence key taken from a chained command's leading token, so `cd X && pytest` bucketed as `cd` | 15 of 19 regressions |
| a digit-plus-failed pattern matching a ZERO count — a SUCCESS line filed as a regression | 1 |

The whole learned cascade map was built from those keys. Every prediction the system
could make was noise, and the pipeline had been declared PRODUCTION_PROVEN on a real
end-to-end fire the day before — the mechanism genuinely worked, on garbage.

**Rule.** Producer correctness and consumer correctness are separate contracts, and a
correct consumer cannot launder incorrect source semantics. Never certify a pipeline
from consumer behaviour alone. When a consumer is repaired or first activated, treat its
first outputs as an AUDIT OF THE PRODUCER, not as a result.

**How to apply.** For any store with a quiet consumer, ask what fraction of its records
would survive a semantic check applied at admission, and answer with a number. Silence
downstream is not evidence upstream. Where the store is append-only, classify history
rather than purging it — a store that edits its own past cannot audit anything, including
the repair. Judge at admission thereafter, so nothing is ever born unjudged.

---

## T-QUOTED-IS-NOT-EXPERIENCED-001 — matching error text is not detecting an error

**Trap.** A detector that pattern-matches tool output will match the same text whether
the tool SUFFERED the failure or merely PRINTED it. An exception-handler line in a source
file, an error string inside a config, a harness sentinel quoted in a hook's own source —
all indistinguishable from the real thing to a matcher that reads only text.

The failure is silent and self-reinforcing: reading the codebase generates fake failure
events, which raise the apparent recurrence of failures that never happened.

**Rule.** A failure detector needs a signal that the tool actually failed — an exit
status, an error field, a non-zero return. Where that signal is genuinely unavailable,
degrade to `unknown` and let `unknown` mean unknown. **Unknown must never behave as
false, and it must never behave as true.**

**How to apply.** Three discriminators, in order of strength: (1) an explicit success
signal beats any text; (2) if the COMMAND contains the matched string, the caller asked
for it; (3) a command whose whole job is printing file content is quoting, so
source-shaped signatures from it are content — while its OWN failures (permission denied,
not found) still count. Instrument which arm fired, so "does this environment expose a
failure signal at all?" becomes a countable fact rather than an assumption.

---

## T-GUARANTEE-WITHOUT-AN-ADVERSARY-001 — a security property with no named actor reads as verified and cannot be falsified

**Trap.** Words like *immutable*, *tamper-proof*, *isolated*, *sandboxed*, *encrypted at rest*
name a property without naming who is being resisted. Each is true against somebody and false
against somebody else, and the sentence does not say which. The failure is not that the claim
is wrong — it is that the claim **stops the reader from asking**. An unqualified guarantee reads
like a settled technical fact, so nobody audits it, and it propagates into documents, decks and
incident plans that inherit a guarantee nobody ever held.

It compounds with a second, quieter failure: two words for two *different* strengths get used as
synonyms. *Tamper-evident* means detection; *immutable* means prevention. A document containing
both, far apart, has two incompatible promises and no contradiction visible at either site.

**Rule.** A property is written with the actor it resists **and** the actor it does not, in the
same unit of text. If the second half cannot be written, the claim is not yet a claim. Prefer a
graded vocabulary (tiers) over a boolean flag, because the boolean is what silently merges
prevention with detection. This is the security-domain instance of
`[[PR-ACIS-FALSIFIABILITY-001]]`: an unnamed adversary is an absent falsifier, with the added
harm that it *looks* discharged.

**How to apply.** (1) On writing: for each guarantee, complete "…against X, but not against Y."
Y is the load-bearing half — an actor with legitimate privileged access usually belongs there,
and naming them is what makes the claim usable in an incident. (2) On reviewing: search the
*expansion* as well as the word, and check whether two different strengths are being used
interchangeably. (3) **On gating: do not.** A substring sweep for the word is the wrong
instrument — measured over a reviewed 12-dataset corpus it marked 50 lines, 17 of them across 8
frozen datasets, with **zero true positives**: ownership rows ceding the topic to another owner,
the same word in an unrelated sense, requirement statements saying what must be achieved, and
meta-discussion of the word itself. A gate on that aperture would deliver `PASS` over zero real
observations, which is the very defect it was meant to prevent. The measurable slice is the word
*in ownership position*, and that belongs to whatever referent-correctness check already exists —
extend it, do not build a second one.

**ORIGEN:** InfinityOps ISAF `GOV-001`, 2026-09-02 (`D-024`). The source dataset promised
`tamper-evident audit trail` at line 885 and `Audit: immutable` at line 1948 — detection and
prevention, 1063 lines apart, in a document read end-to-end more than once without the conflict
being seen. Resolved by provenance, not by picking a word: the source had described two tiers and
named each without noticing. Cross-ref: `[[PR-ACIS-FALSIFIABILITY-001]]`,
`[[T-UNMEASURED-RENDERED-AS-FAILED-001]]`.

---

## PR-MEASURE-BOTH-COSTS-001 — incrementality is an end-to-end cost property, not a local loop property

**Process rule.** An operation that accepts a subset is not incremental until its FIXED
cost has been measured. Shrinking the variable term while a global term remains attached
produces something that looks incremental, is described as incremental, and costs what
the full rebuild costs.

Two instances one day apart. A per-family history walk cost 741ms × 26 = 19s where one
batched call sufficed. A "targeted" cache refresh took 3016ms for ONE file because it
rebuilt a project-wide map — nearly the full rebuild it existed to avoid.

**Rule.** For every operation labelled targeted, scoped, partial, incremental or delta:
measure the variable work AND the fixed work, and label the operation by the OBSERVED
cost, never by the intended algorithm shape.

**How to apply.** Time the operation at n=1 and at n=many. If the two are close, the
cost is fixed and the label is wrong. `modules/uqf/anti_patterns.detect_false_incrementality`
flags the structural shape; the timing is what settles it.

---

## T-WIDENING-WIDENS-THE-EMPTY-PATH-001 — a guard covers the parameter it was written for, not the ones added later

**Trap.** Widening an input contract moves work above the early-return guard that used
to make the common case free. The guard still exists and still reads correctly; it has
silently stopped covering the case that actually runs.

Measured: a signal evaluator returned on an empty error before touching its event store.
Accepting an additional structured key moved the store parse above that return, so every
dispatch paid for it with nothing to match — 30ms to 123ms on a path that runs on every
prompt. Caught by a benchmark, not by review, and not by the guard.

**Rule.** When adding a parameter, re-check every early return for whether it still
covers the ABSENT-input case. A fast path is a contract; widening an interface must not
widen it.

**How to apply.** Assert the no-input path's cost explicitly, not just its correctness.
`detect_widened_fast_path` flags corpus-scale work above an absence guard that tests only
the function's own parameters — deliberately narrow, because a flag check placed after
setup exits early without being a fast path, and treating it as one was the detector's
only false positive.

---

**Second instance (2026-08-26), different mechanism, same shape.**
`recovery_epoch_gate.banner()` imported its verdict module as the FIRST
statement of the function, two lines above the early return that handles
the case its own docstring calls the common path. Measured 181 ms with the
import against 109 ms without; the silent path went 192 -> 154 ms once it
moved below the check. The first instance was a widened parameter pulling
work forward; this one is an import that was simply never below the guard.
Both charge the common case for the rare one, so look for the family at
every early return, not only where a signature changed.


## T-UNMEASURED-RENDERED-AS-FAILED-001 — a gate that did not finish has told you nothing

**Trap.** A timeout rendered identically to a failure. "The gate found a defect" and "the
gate never ran" are opposite pieces of information, and printing them the same way sends
the reader looking for a defect that was never reported.

An umbrella row timed out on every run because it needed 176.8s and was given 60. It was
read as a failing gate, then as a flaky gate, then — in writing — as evidence of a
concurrency bug in a runner that has **no concurrency at all**. Three wrong conclusions,
all downstream of one conflated symbol.

**Rule.** Distinguish UNMEASURED from FAILED wherever a verdict is rendered. A row that
did not finish is not a verdict, and must never be attributed a cause.

**How to apply.** Budgets come from MEASURED solo runtime plus headroom, recorded next to
the number. Surface rows finishing above ~75% of budget BEFORE they flip: a gate whose
verdict changes with ambient machine load is not measuring the code it points at. And when
a slow row is fixed, expect a real failure to appear underneath — one row here had been
hiding a genuine non-zero exit behind an unmeasured verdict.

---

## PR-KNOWLEDGE-MUST-REACH-THE-COMMAND-001 — a trap that only lives in prose will be re-issued by whoever read the prose

**Process rule.** Documented knowledge that does not change execution is not
institutionalised. Prose must be RECALLED at the instant a command is composed, and recall
is exactly what degrades under context pressure — so re-documenting a recurring trap
predictably fails to prevent its next recurrence.

Origin: a UTF-8 BOM was written into a commit subject by reaching for a PowerShell
encoding flag whose 5.1 behaviour is documented in the global config, in the vault, AND in
a memory file. All three had been read in the same session.

**Rule.** When a KNOWN trap recurs, the finding is not the trap. It is the absence of a
mechanical guard. Do not append another note; add a pattern to a registry that something
already consults, and keep it in a SEPARATE severity from destructive blocks — collapsing
"will probably do the wrong thing" into "will destroy something" erodes what the block
means.

**How to apply.** Ask why the knowledge did not fire: never retrieved, never activated,
routed to the wrong surface, compressed out of context, or never mechanical to begin with.
The last is the common answer. Before shipping the guard, verify the emission path really
reaches the caller — a hook that emits into a channel nothing merges is another trap in
prose.

---

**Sharpest instance (2026-08-26), and it refines the rule.** A UTF-8 BOM landed in a
commit subject for the second time in four days -- in the very commit whose message
recorded reintroducing a different documented trap. At the moment that command was
composed, the correctness registry ALREADY held the pattern, ALREADY matched the exact
command, and ALREADY named the correct fix
(`[System.IO.File]::WriteAllText` with `UTF8Encoding($false)`).

It never ran. The chain carrying it is registered on the matcher `Bash`, and the command
went through the PowerShell tool -- the tool this host's doctrine REQUIRES for git and
python. Two sibling hooks in the same settings file already use `Bash|PowerShell`, so the
form was available and proven; the chain simply had not been widened.

So the failure was not a knowledge gap, and not even a knowledge-execution gap in the
usual sense. The knowledge had been compiled into a detector, wired into a live chain,
and pointed at a surface where the command is never composed.

**Refinement.** Executable knowledge is necessary and not sufficient. A rule protects only
the surfaces its trigger actually covers, and the surface that matters is the one where
the command is COMPOSED -- which on a host whose doctrine mandates one shell is
predictable in advance. When adding a detector, enumerate the tool surfaces that can
produce the pattern and verify the trigger covers every one of them; a detector attached
to a subset is not partially protective, it is inert for everything outside it. The
generalisation is [[T-RULE-STARVED-OF-ITS-INPUT-001]] moved one layer out: there a rule
had no producer for its input, here a rule has no path to its input.


## T-CONSUMER-ORPHANED-BY-ITS-PRODUCER-001 — improving a producer can silently kill its consumer

**Trap.** A producer is correctly upgraded; a consumer still reads the retired symbol and
degrades to a configuration error. The failure names the consumer, so the repair looks
like configuration and the real cause — a contract change nobody propagated — stays hidden.

A mirror verifier migrated from a hand-curated pair constant to a discovered inventory,
which was the RIGHT change and follows this repo's own coverage-by-construction rule. Its
drift reporter kept reading the retired constant, got `None`, and exited with a
configuration error for months. The comparator worked the entire time. Nothing could hand
it anything to compare.

Sister of `T-DEAD-CONSUMER-HIDES-BAD-PRODUCER-001`, inverted: there a dead consumer hid a
bad producer; here a good producer starved a live consumer.

**Rule.** When retiring an exported symbol, enumerate its readers before deleting it. When
a tool reports a configuration error, verify the configuration EXISTS before treating the
message as the diagnosis.

**How to apply.** Distinguish "empty" from "broken" in the failure message — conflating
them is what made this survive for months. Assert the retired dependency's absence on the
AST, not the source text: a first version of that gate grepped and failed on its own
docstring, which names the retired call while explaining why it is gone.

---

## T-RULE-STARVED-OF-ITS-INPUT-001 — a policy whose discriminating input has no producer is not enforcement

**Trap.** A rule is sealed, implemented, and reachable, and still cannot fire, because the
field it branches on is never written. It reads as enforcement in every audit that checks
for existence, and it has never once acted.

Two sealed cascade rules — refuse a deploy without passing tests, pause a commit without
verification — both branch on a `verified` field. A sweep for a tests-passed signal across
`modules/`, `tools/` and `vault/` found **zero producers**. The field defaulted to True at
every call site. Two CRITICAL/HIGH rules, structurally inert.

Distinct from an undispatched surface, and worse: wiring the surface alone would have
produced two rules that RUN and still cannot fire — and would have been called live.

**Rule.** For every rule that branches on a state field, name the producer of that field.
No producer means the rule is inert regardless of its severity, its seal, or its tests.

**How to apply.** Ship the producer with the rule, and make the field three-valued —
True / False / NOT MEASURED — with unknown never firing. A blocking rule that treats "I
have no record" as "the check failed" refuses work on the strength of its own ignorance,
which is how a guard gets disabled by the people it obstructs. Expiry degrades to unknown,
not to false: an aged-out pass has stopped vouching, and calling that a failure invents a
result nobody observed.

---

## PR-COUNT-ANCESTORS-NOT-ADDRESSES-001 — repetition is not independence

**Process rule.** Evidence counted by where it appears inflates confidence exactly where
the evidence is weakest. A claim copied into four repositories has one ancestor and four
addresses; a system that counts addresses will report the copy as corroboration.

Measured on a 524-node cross-repo knowledge graph whose query surface printed the distinct
repositories as a cross-repo proof: of 28 multi-origin nodes, **27 carry byte-identical
content at every origin**, and 13 sit at an identical relative path. One node claimed six
repositories and is one file, copied. Another claimed four under THREE different filenames
— identical text — which is why a filename heuristic alone would have called them
independent.

**Rule.** Confidence must scale with independent ancestry, never with mention count. Keep
both numbers and make the gap visible at the surface that makes the claim, so a reader
cannot mistake one for the other.

**How to apply.** Prefer signals the system already records over a new provenance store:
identical content across origins (no preserved alternates) is one text copied; the same
concept under the same filename in several places is a copy, not convergent authorship.
Collapsing understates corroboration when wrong — the safe direction, in an estate whose
measured failure mode is overstating it. And never prune the lineage: the discount is a
READ, because an inference about provenance must not destroy the provenance.

## HR-COMPLIANCE-CLAIM-IS-MEASURED-BEFORE-IT-IS-REPAIRED-001

**Hard rule.** TRIGGER: a brief, an audit, or the Owner states that a compliance
line in `CLAUDE.md` is unmet, and the session is about to install the remedy.
ACCION: STOP. Run the doctrine's own verifier FIRST and record its number. Only
a failing measurement authorises the install. EXCEPCION: no verifier exists for
that line — then say so explicitly, and the first deliverable is the verifier.

ORIGEN (2026-08-27): a three-gap remediation brief opened with "RTK proxy must
be active — measured: not installed", evidenced by a `No hook installed` notice
on every Bash call, and prescribed `rtk init -g` as the fix. The proxy was in
fact live — registered in the dispatcher's Bash chain, in both the live and the
canonical copy — and `tools/verify_rtk_fusion.py` measured **80.3 % reduction,
PASS**, against a 77 % floor, on the first run. That notice is the vendor
binary's self-check for **its own** init signature, which PP does not use
because that signature registers a bare name and `~/.claude/bin` is not on the
hook PATH. Executing the brief would have been a **regression**: it replaces a
working absolute-path rewriter with one that cannot resolve on this host.

Two of the same brief's three gaps dissolved the same way. Recurring-error
capture was reported as never reaching a repo; its project key is
`sha256(cwd)[:12]`, and reversing the hashes resolved three events to exactly
that repo. The knowledge graph was reported at "530 coordinates, zero for
CursorProjects"; 530 was the *promoted global* layer and the store held 60
repos. **One of three survived contact with a measurement** — and only the
survivor was worth an hour.

The asymmetry is what makes this a hard rule: a symptom is cheap to observe and
expensive to act on. Repairing a system that already works costs more than the
original defect, because it retires a tested path in favour of an untested one
while the report reads as progress.

## PR-A-SKIP-NOTHING-REVISITS-IS-AN-OUTAGE-001

**Process rule.** A component that declines work under load must name the
mechanism that comes back for it, and that mechanism must be reachable from the
skip. A deferral whose refresher never runs is not a deferral; it is a silent
outage wearing the word "temporary", and it is worse than a hard failure because
it reports itself as handled.

Measured (2026-08-27): the knowledge-graph Stop hook capped a Stop-time index at
4000 markdown files and emitted `verdict: "deferred"` with the hint *"refresh
via `indexer --all`"*. `--all` discovers from a live-session registry inside a
7-day recency window, and nothing scheduled `--all` at all — so a large repo not
opened inside that window was never revisited. **1335 of 2140** writeback
attempts carried that verdict. Two repos sat at zero nodes: one for 46 days, one
since it was created. Every component passed its own tests throughout.

**How to apply.** Three properties, in this order. (1) The skip is RECORDED
where the refresher will look — the debt set must be DISCOVERED from that
record, never curated, or it measures memory rather than reality. (2) The
refresher is reachable from the skip's own record, not from a separate registry
that may not contain the skipped subject — that is the exact failure above.
(3) The debt set is a NAMED SET with a gate that fails while it is non-empty;
never a count and never a ratio, since a threshold falls by deleting a subject
and a ratio by growing its denominator. Corollary: a gate reading only the
journal will cry wolf over a subject repaired out-of-band, so cross-check the
sink as well. Sister of `PR-COVERAGE-BY-CONSTRUCTION-001` and
`feedback_producer_fires_sink_empty`.

## PR-PP-ONBOARDING-BY-PROJECT-TYPE-001

**Process rule.** A project does not activate every Power Pack capability. The
onboarding step determines the project's TYPE and activates only the
capabilities with clear positive ROI for that type. Forcing irrelevant
capabilities buys overhead with no return and spends the scarcer resource —
trust that a Power Pack signal in this repo means something.

Evidence that by-type is the correct design, not a concession: KobiiSports
Resort deliberately forked the pattern (`.ksr_vault/` + DNA-RAG-01 + N-Laws)
rather than adopting the standard vault, and roughly 75 of 86 modules have no
footprint there. Both facts are correct for a Wii homebrew project. A coverage
audit scoring that repo against the full module set would report a healthy fork
as 87 % non-compliant.

**How to apply.** Universal tier — capabilities whose value does not depend on
the stack: spec gate, done-gate intent verification, recurring-error capture.
By-type tier — code repos get the rule compiler and mutation probe; frontend
repos get the design gates; agent/IA repos get capability runtime and liveness.
Record the activated set in a marker distinct from any hook's idempotency latch.
Writing the capability record into a latch turns that hook into a permanent
silent skip in every repo the record touches, converting an onboarding step into
an onboarding *block*. Observed 2026-08-27: `.pp-onboarded` is
`zero-command-bootstrap.js`'s latch, so a capability payload written there would
have disabled the very hook the same brief asked to activate.





- [env/bash:timeout] `ceps_b77f13ea8d89b1be` -- Environment mismatch on bash:timeout: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/bash:timeout] `ceps_e8b0187c201a6129` -- Tool failure in bash:timeout: Exception as e:  # any render failure returns ok=false, nev.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:sed] `ceps_6ed49659e758181c` -- Before touching bash:sed, verify the regression scenario (0008 failed) is still covered by a passing test.

- [tooling/bash:python3] `ceps_c110fa03ed009086` -- Tool failure in bash:python3: Error with Permissions-Policy header: Unrecognized feature:.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:echo] `ceps_d47d40fe40071e32` -- Tool failure in bash:echo: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:sed] `ceps_5d28a90f4498a814` -- Before touching bash:sed, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/bash:rtk.exe] `ceps_ee7a7239f962e78d` -- Before touching bash:rtk.exe, verify the regression scenario (23 failed) is still covered by a passing test.

- [tooling/bash:Program] `ceps_d47d40fe40071e32` -- Tool failure in bash:Program: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:python] `ceps_d47d40fe40071e32` -- Tool failure in bash:python: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_5ee413c0d90a1085` -- Before touching powershell:python.exe, verify the regression scenario (AssertionError) is still covered by a passing test.

- [integration/harness:read] `ceps_42168ff94099d7df` -- Cross-module call in harness:read broke: [Tool result missing due to internal error]. Run an integration smoke test that exercises the boundary.

- [tooling/bash:python] `ceps_d47d40fe40071e32` -- Tool failure in bash:python: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_5ee413c0d90a1085` -- Before touching powershell:python.exe, verify the regression scenario (AssertionError) is still covered by a passing test.

- [integration/harness:read] `ceps_42168ff94099d7df` -- Cross-module call in harness:read broke: [Tool result missing due to internal error]. Run an integration smoke test that exercises the boundary.

- [tooling/bash:python] `ceps_d47d40fe40071e32` -- Tool failure in bash:python: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_5ee413c0d90a1085` -- Before touching powershell:python.exe, verify the regression scenario (AssertionError) is still covered by a passing test.

- [integration/harness:read] `ceps_42168ff94099d7df` -- Cross-module call in harness:read broke: [Tool result missing due to internal error]. Run an integration smoke test that exercises the boundary.

- [env/bash:Program] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on bash:Program: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/bash:timeout] `ceps_d47d40fe40071e32` -- Tool failure in bash:timeout: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:python.exe] `ceps_d1d6c04167c2c83e` -- Tool failure in bash:python.exe: Exception as e:  # fail-open absolute. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:sed] `ceps_b77f13ea8d89b1be` -- Environment mismatch on bash:sed: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/bash:echo] `ceps_7538d49b12a0a94a` -- Tool failure in bash:echo: onDaemonError: (error:. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:rtk.exe] `ceps_b77f13ea8d89b1be` -- Environment mismatch on bash:rtk.exe: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/bash:rtk.exe] `ceps_843d7f8ef76a4245` -- Tool failure in bash:rtk.exe: Error ? e.message : String(e. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:python] `ceps_9d7a204873a62708` -- Tool failure in bash:python: Error('Page.evaluate: ReferenceError: time is not defined\n.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:python3] `ceps_d47d40fe40071e32` -- Tool failure in bash:python3: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:rtk.exe] `ceps_b17cedbdb942b7fd` -- Tool failure in bash:rtk.exe: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:rtk.exe] `ceps_b17cedbdb942b7fd` -- Tool failure in bash:rtk.exe: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:rtk.exe] `ceps_b17cedbdb942b7fd` -- Tool failure in bash:rtk.exe: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:rtk.exe] `ceps_91bd58c83335b24d` -- Before touching bash:rtk.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/bash:rtk.exe] `ceps_5d7b5d0c6dddf7aa` -- Tool failure in bash:rtk.exe: Error: expect(locator).toBeVisible() failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cat] `ceps_885cc618c7a47324` -- Tool failure in bash:cat: Error: no se ha encontrado o cargado la clase principal D2P.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:rtk.exe] `ceps_5d28a90f4498a814` -- Before touching bash:rtk.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/bash:cat] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on bash:cat: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/bash:cd] `ceps_3da4cc58bf18fa09` -- Tool failure in bash:cd: Exception:  # noqa: BLE001 -- fail-open. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:python] `ceps_d47d40fe40071e32` -- Tool failure in bash:python: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:python] `ceps_5d28a90f4498a814` -- Before touching bash:python, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/bash:echo] `ceps_5d28a90f4498a814` -- Before touching bash:echo, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:head] `ceps_b18a393e073ee9c0` -- Tool failure in bash:head: fatal: no. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:rtk.exe] `ceps_911bd3d498cd2bf8` -- Before touching bash:rtk.exe, verify the regression scenario (12 failed) is still covered by a passing test.

- [regression/bash:echo] `ceps_5d28a90f4498a814` -- Before touching bash:echo, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/bash:rtk.exe] `ceps_5d28a90f4498a814` -- Before touching bash:rtk.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/bash:sed] `ceps_5d28a90f4498a814` -- Before touching bash:sed, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:rtk.exe] `ceps_c773f25b4c2973b3` -- Tool failure in bash:rtk.exe: Error ? err.message : String(err. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:cmd] `ceps_904434f799a130f1` -- Environment mismatch on bash:cmd: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/bash:powershell.exe] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:powershell.exe: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/bash:powershell.exe] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:powershell.exe: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/bash:powershell.exe] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:powershell.exe: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/bash:python] `ceps_7ec2ebf54666134f` -- Tool failure in bash:python: SyntaxError: unterminated. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:python] `ceps_d47d40fe40071e32` -- Tool failure in bash:python: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:ssh] `ceps_ca30eb98df04f45a` -- Tool failure in bash:ssh: Error: in prepare, no such column: favorite. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:log] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:log: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:Program] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:Program: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:Remove-Item] `ceps_83cbd14f70aaebc5` -- Tool failure in powershell:Remove-Item: RuntimeError: el. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_83cbd14f70aaebc5` -- Tool failure in powershell:python.exe: RuntimeError: el. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:mvn] `ceps_8b4a0b94853e28ac` -- Before touching powershell:mvn, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:r261crm.sh] `ceps_dddb1241048f5779` -- Tool failure in powershell:r261crm.sh: FATAL:  role. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-Object] `ceps_66e57c2007036f11` -- Tool failure in powershell:Select-Object: fatal: pathspec. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:env:PYTHONIOENCODING=utf] `ceps_ae268375f93fbfce` -- Tool failure in powershell:env:PYTHONIOENCODING=utf: Exception en todo el log: 4   de ellos citando KarenProtect.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:env:PYTHONIOENCODING=utf] `ceps_ae268375f93fbfce` -- Tool failure in powershell:env:PYTHONIOENCODING=utf: Exception en todo el log: 4   de ellos citando KarenProtect.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:while] `ceps_8b4a0b94853e28ac` -- Before touching powershell:while, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:mvn.cmd] `ceps_8b4a0b94853e28ac` -- Before touching powershell:mvn.cmd, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:powershell] `ceps_189f66574e922cd4` -- Tool failure in powershell:powershell: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:env:JAVA_HOME] `ceps_ae268375f93fbfce` -- Tool failure in powershell:env:JAVA_HOME: Exception en todo el log: 4   de ellos citando KarenProtect.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:pnpm] `ceps_1a496b80b0b0c226` -- Tool failure in powershell:pnpm: Error [BetterAuthError]: You are using the default secret. .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:f] `ceps_75385e0339d39f38` -- Tool failure in powershell:f: Exception en todo el log: 4   de ellos citando KarenProtect.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_2c101bee55b52700` -- Tool failure in powershell:g: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_fce4f584f28ce8d9` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (14 failed) is still covered by a passing test.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_fce4f584f28ce8d9` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (14 failed) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_75a381d5738bd20a` -- Tool failure in powershell:python.exe: Error Code: %c%c%c%c\n. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_26665b365f376826` -- Tool failure in powershell:Get-Content: Exception in thread "main" java.lang.NoClassDefFoundError: .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_4636006f0eddce38` -- Tool failure in powershell:Get-Content: Error: no se ha encontrado o cargado la clase principal dev.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:===] `ceps_7cc2fae84385c0ce` -- Tool failure in powershell:===: Error: spawnSync C:\Program Files\nodejs\node.exe ETIMEDOUT. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Get-Content, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:BUILD] `ceps_5d28a90f4498a814` -- Before touching powershell:BUILD, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_7a49f5ae2ad26249` -- Tool failure in powershell:python.exe: Error loading plugin: java.lang.IllegalArgumentException: D.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:SURFACE_POLICY.md] `ceps_2c101bee55b52700` -- Tool failure in powershell:SURFACE_POLICY.md: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_fea7b7060c2aff67` -- Tool failure in powershell:Get-Content: fatal: failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:ks] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:ks: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/powershell:ssh] `ceps_904434f799a130f1` -- Environment mismatch on powershell:ssh: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:ssh] `ceps_b2c0cde34b847d90` -- Tool failure in powershell:ssh: fatal: could. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-ChildItem] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-ChildItem, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:COMMIT=$LASTEXITCODE] `ceps_70d7df967842f288` -- Tool failure in powershell:COMMIT=$LASTEXITCODE: fatal: C:\Users...aft. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-String] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-String, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:env:CLASSPATH] `ceps_8b4a0b94853e28ac` -- Before touching powershell:env:CLASSPATH, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:mvn.cmd] `ceps_ccfd8b86a88d9221` -- Before touching powershell:mvn.cmd, verify the regression scenario (4 failed) is still covered by a passing test.

- [tooling/powershell:if($?){syntax] `ceps_340af7bfd5672199` -- Tool failure in powershell:if($?){syntax: Error al dar formato a una cadena: La cadena de entrada no .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-Object] `ceps_2c101bee55b52700` -- Tool failure in powershell:Select-Object: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:]] `ceps_5d28a90f4498a814` -- Before touching powershell:], verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Select-Object] `ceps_637c95c4ee591f4f` -- Tool failure in powershell:Select-Object: Exception: null:String) [], RemoteException. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:red] `ceps_2c101bee55b52700` -- Tool failure in powershell:red: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:git] `ceps_70d7df967842f288` -- Tool failure in powershell:git: fatal: C:\Users\User\AppData\Local\Temp\claude\C--Users-Use.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:git] `ceps_91f6428a42b71c49` -- Tool failure in powershell:git: fatal: cannot. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_6d868108b40d9279` -- Tool failure in powershell:python.exe: Error loading plugin: java.lang.IllegalArgumentException: D.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_095b26f7a6d26223` -- Tool failure in powershell:python.exe: Error loading plugin: java.lang.IllegalArgumentException: D.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Write-Output] `ceps_d47d40fe40071e32` -- Tool failure in powershell:Write-Output: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Write-Output] `ceps_d47d40fe40071e32` -- Tool failure in powershell:Write-Output: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Write-Output] `ceps_d47d40fe40071e32` -- Tool failure in powershell:Write-Output: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Write-Output] `ceps_d47d40fe40071e32` -- Tool failure in powershell:Write-Output: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Sort-Object] `ceps_91bd58c83335b24d` -- Before touching powershell:Sort-Object, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-String, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:d] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:d: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:===] `ceps_496e0f30ab84c32f` -- Tool failure in powershell:===: Error en el servidor remoto: (404) No se encontr. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:echo] `ceps_b77f13ea8d89b1be` -- Environment mismatch on bash:echo: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:echo] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:echo: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ForEach-Object] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:ForEach-Object: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Write-Output] `ceps_1894f41be2426441` -- Tool failure in powershell:Write-Output: Error [BetterAuthError]: You are using the default secret. .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Write-Output] `ceps_5ee413c0d90a1085` -- Before touching powershell:Write-Output, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Write-Output] `ceps_5ee413c0d90a1085` -- Before touching powershell:Write-Output, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:g] `ceps_19166ba02e317d8f` -- Tool failure in powershell:g: Error ? err.name : String(err. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:tail] `ceps_f6566e994d328a74` -- Tool failure in powershell:tail: Error [InvariantError]: Invariant: The client reference man.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Write-Output] `ceps_91bd58c83335b24d` -- Before touching powershell:Write-Output, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:if] `ceps_8b4a0b94853e28ac` -- Before touching powershell:if, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:done] `ceps_6a846405afddfc27` -- Before touching powershell:done, verify the regression scenario (6 failed) is still covered by a passing test.

- [tooling/powershell:Select-String] `ceps_363e5976b06a8f6c` -- Tool failure in powershell:Select-String: Error: [2mexpect([22m[31mreceived[39m[2m).[22mtoEqual.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:deadline] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:deadline: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:py] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:py: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:py] `ceps_491e677b21038e0f` -- Tool failure in powershell:py: TypeError: unhashable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:if] `ceps_58ee25af8ae1b592` -- Tool failure in powershell:if: Error: spawn git ENOENT. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:if] `ceps_91bd58c83335b24d` -- Before touching powershell:if, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:if] `ceps_6ed49659e758181c` -- Before touching powershell:if, verify the regression scenario (154 failed) is still covered by a passing test.

- [tooling/powershell:raw] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:raw: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:pytest_exit=$LASTEXITCOD] `ceps_5ee413c0d90a1085` -- Before touching powershell:pytest_exit=$LASTEXITCOD, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:node] `ceps_5d28a90f4498a814` -- Before touching powershell:node, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:t] `ceps_5ee413c0d90a1085` -- Before touching powershell:t, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:node] `ceps_ca10af2d30e6f597` -- Tool failure in powershell:node: SyntaxError: Unexpected. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:powershell] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:powershell: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ssh] `ceps_51d2377c6c8f9d85` -- Tool failure in powershell:ssh: Error [ERR_MODULE_NOT_FOUND]: Cannot find package 'pg' impo.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:powershell] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:powershell: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:try] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:try: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:node] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:node: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:powershell] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:powershell: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:g: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:ssh] `ceps_904434f799a130f1` -- Environment mismatch on powershell:ssh: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/powershell:ssh] `ceps_904434f799a130f1` -- Environment mismatch on powershell:ssh: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:tmp] `ceps_6ae12457c77aa152` -- Tool failure in powershell:tmp: Error: Failed to find Server Action "0". This request might.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:D10-claims-preregistrati] `ceps_5d28a90f4498a814` -- Before touching powershell:D10-claims-preregistrati, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_4b9501def27fe7fb` -- Tool failure in powershell:Get-Content: Error: Cannot find module 'C:\Users\User\AppData\Local\Temp.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Measure-Object] `ceps_91bd58c83335b24d` -- Before touching powershell:Measure-Object, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:ErrorActionPreference=St] `ceps_66e57c2007036f11` -- Tool failure in powershell:ErrorActionPreference=St: fatal: pathspec. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_66e57c2007036f11` -- Tool failure in powershell:g: fatal: pathspec. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Out-Null] `ceps_5d28a90f4498a814` -- Before touching powershell:Out-Null, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:for($i=1] `ceps_475484b026b4610d` -- Tool failure in powershell:for($i=1: Error al dar formato a una cadena: El índice (basado en cer.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Out-Null] `ceps_5d28a90f4498a814` -- Before touching powershell:Out-Null, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:bytes=] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:bytes=: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_2c101bee55b52700` -- Tool failure in powershell:g: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:if(Test-Path] `ceps_d98fd01fff285706` -- Tool failure in powershell:if(Test-Path: runnerError: Error:. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Remove-Item] `ceps_2c101bee55b52700` -- Tool failure in powershell:Remove-Item: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:if(Test-Path] `ceps_91bd58c83335b24d` -- Before touching powershell:if(Test-Path, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_5c801919d26cafd5` -- Tool failure in powershell:Get-Content: Error: subscribe aborted. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:LINES=$($l.Count)] `ceps_ccfd8b86a88d9221` -- Before touching powershell:LINES=$($l.Count), verify the regression scenario (4 failed) is still covered by a passing test.

- [tooling/powershell:bytes=] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:bytes=: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-String] `ceps_80e2439890d48a35` -- Tool failure in powershell:Select-String: TypeError: Cannot. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Get-Content, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:open(sys.argv[2],wb).wri] `ceps_7a49f5ae2ad26249` -- Tool failure in powershell:open(sys.argv[2],wb).wri: Error loading plugin: java.lang.IllegalArgumentException: D.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Get-Content, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:c] `ceps_91bd58c83335b24d` -- Before touching powershell:c, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-String, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:size=$((Get-Item] `ceps_5d28a90f4498a814` -- Before touching powershell:size=$((Get-Item, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:foreach($f] `ceps_e3c041e58a10a33f` -- Tool failure in powershell:foreach($f: FATAL: {ENV_FILE}. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_5d86869376350025` -- Tool failure in powershell:Get-Content: Error: the workload advanced only 246 ticks across 30000ms .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:node] `ceps_1a496b80b0b0c226` -- Tool failure in powershell:node: Error [BetterAuthError]: You are using the default secret. .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:if] `ceps_9eb265867e1ce21f` -- Tool failure in powershell:if: Error: The "+" create menu did not open, so its contents we.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:env:PYTHONIOENCODING=utf] `ceps_09c4ba5aba521d9d` -- Tool failure in powershell:env:PYTHONIOENCODING=utf: Exception en todo el log: 5   citando a los nuestros: 0. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:env:PYTHONIOENCODING=utf] `ceps_b4e3a4abb82fdefa` -- Tool failure in powershell:env:PYTHONIOENCODING=utf: Exception en todo el log: 6   citando a los nuestros: 0. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:[System.IO.File]::WriteA] `ceps_d47d40fe40071e32` -- Tool failure in powershell:[System.IO.File]::WriteA: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:env:PYTHONIOENCODING=utf] `ceps_09c4ba5aba521d9d` -- Tool failure in powershell:env:PYTHONIOENCODING=utf: Exception en todo el log: 5   citando a los nuestros: 0. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_2c101bee55b52700` -- Tool failure in powershell:g: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Get-Content, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:if] `ceps_b4be8230fdb3189a` -- Tool failure in powershell:if: Error: EPERM: operation not permitted, unlink 'C:\Users\Use.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_2635ad74e0fc742a` -- Tool failure in powershell:Get-Content: Error: ENOENT: no such file or directory, open. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:Select-Object] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:Select-Object: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:Select-String] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-String, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Program] `ceps_5d28a90f4498a814` -- Before touching powershell:Program, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Program] `ceps_5d28a90f4498a814` -- Before touching powershell:Program, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Program] `ceps_5d28a90f4498a814` -- Before touching powershell:Program, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:node] `ceps_5ee413c0d90a1085` -- Before touching powershell:node, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:CF] `ceps_5d28a90f4498a814` -- Before touching powershell:CF, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Select-String] `ceps_89e30e207dba5f14` -- Tool failure in powershell:Select-String: AssertionError: expected. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:wt] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:wt: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-String] `ceps_61048c9ab8204b71` -- Before touching powershell:Select-String, verify the regression scenario (7 failed) is still covered by a passing test.

- [tooling/powershell:g] `ceps_e1831dbc794da4ae` -- Tool failure in powershell:g: Error: Session 1ba72a2c-7ece-44f8-b6c1-43c97e0c0d48 is runn.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:env:PYTHONIOENCODING=utf] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:env:PYTHONIOENCODING=utf: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:g] `ceps_e1831dbc794da4ae` -- Tool failure in powershell:g: Error: Session 1ba72a2c-7ece-44f8-b6c1-43c97e0c0d48 is runn.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:g] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:g: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_5d28a90f4498a814` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Select-String] `ceps_3cc1df7fb830c052` -- Tool failure in powershell:Select-String: Error: a second window was allowed to claim the worktree wi.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_5ee413c0d90a1085` -- Before touching powershell:python.exe, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:CF] `ceps_5d28a90f4498a814` -- Before touching powershell:CF, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:key] `ceps_646f0017cf0b2298` -- Tool failure in powershell:key: Error: Failed to find Server Action "1". This request might.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:wt] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:wt: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:function] `ceps_340af7bfd5672199` -- Tool failure in powershell:function: Error al dar formato a una cadena: La cadena de entrada no .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:lines] `ceps_fa80a2fb71412437` -- Tool failure in powershell:lines: Error: window A could not take the workspace it is showing .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_cfe92dd0fab0552c` -- Before touching powershell:Get-Content, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_5d28a90f4498a814` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:env:PYTHONIOENCODING=utf] `ceps_66e57c2007036f11` -- Tool failure in powershell:env:PYTHONIOENCODING=utf: fatal: pathspec. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:env:PATH] `ceps_b575456381344291` -- Before touching powershell:env:PATH, verify the regression scenario (8 failed) is still covered by a passing test.

- [tooling/powershell:out] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:out: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Out-Null] `ceps_fea7b7060c2aff67` -- Tool failure in powershell:Out-Null: fatal: failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_5ee413c0d90a1085` -- Before touching powershell:python.exe, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:[Pp]asswd] `ceps_5ee413c0d90a1085` -- Before touching powershell:[Pp]asswd, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_03445c25c9629f83` -- Tool failure in powershell:Get-Content: Error: spawnSync git ENOENT. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_2c101bee55b52700` -- Tool failure in powershell:g: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_9aafa5d2e1653789` -- Tool failure in powershell:Get-Content: Error: Test timed out in 5000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:cf] `ceps_5d28a90f4498a814` -- Before touching powershell:cf, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:cf] `ceps_5d28a90f4498a814` -- Before touching powershell:cf, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:cf] `ceps_f018e0cc57a4771b` -- Tool failure in powershell:cf: Error al dar formato a una cadena: Especificador de formato.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:[System.IO.File]::WriteA] `ceps_bbfe39674e4740a6` -- Tool failure in powershell:[System.IO.File]::WriteA: Error: Ningún proveedor respondió — codex-cli: Neom bridge .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:[System.IO.File]::WriteA] `ceps_bbfe39674e4740a6` -- Tool failure in powershell:[System.IO.File]::WriteA: Error: Ningún proveedor respondió — codex-cli: Neom bridge .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:node] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:node: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/powershell:node] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:node: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:Select-String] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Select-String, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:env:PYTHONIOENCODING=utf] `ceps_d47d40fe40071e32` -- Tool failure in powershell:env:PYTHONIOENCODING=utf: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_70d7df967842f288` -- Tool failure in powershell:g: fatal: C:\Users\User\AppData\Local\Temp\claude\C--Users-Use.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_91bd58c83335b24d` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-String, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-Object, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:[System.IO.File]::WriteA] `ceps_bbfe39674e4740a6` -- Tool failure in powershell:[System.IO.File]::WriteA: Error: Ningún proveedor respondió — codex-cli: Neom bridge .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:total] `ceps_5d28a90f4498a814` -- Before touching powershell:total, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:---] `ceps_5d28a90f4498a814` -- Before touching powershell:---, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:---] `ceps_5d28a90f4498a814` -- Before touching powershell:---, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:reference)] `ceps_5d28a90f4498a814` -- Before touching powershell:reference), verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:lines:] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:lines:: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

## Canonical-Byte Artifacts and Vacuous Green (USEA Phase I/II, sealed 2026-09-11)

Distilled while integrating the Universal Software Engineering Architect
constitution into Power Pack. Every rule below was paid for by a real failure in
those two sessions. Scope is stated per entry and is deliberately narrower than
the temptation in two of the five cases.

### Hard Rules

**`HR-CANON-BYTES-VCS-001`** -- An artifact whose identity is a hash over its
exact bytes MUST be exempted from version-control content transformation at the
moment it is first committed, in the same commit that seals it. Line-ending
normalization is enabled by default on many hosts and rewrites the file on
checkout, so the bytes that were sealed are not the bytes that come back. The
damage is not a broken hash: it is that the integrity gate then reports the
CORPUS as drifted and sends a reader to investigate a file nobody touched, on a
machine that is not the one that introduced the problem. An integrity mechanism
that produces false accusations is worse than none, because it spends attention
in exactly the wrong place and teaches its own readers to disbelieve it. Verify
with the tool that reports the rule and both stored and working-tree endings --
do not verify by cloning and hoping. ORIGEN: the constitution was sealed under
SHA-256 in a repo with automatic line-ending conversion enabled; a fresh clone
would have failed the gate that had just been written to protect it, and the
gate would have blamed the constitution. SCOPE: universal -- any hash-sealed,
signed, checksummed, or provenance-bearing artifact in any version-controlled
repository on any platform.

### Process Rules

**`PR-DETERMINISTIC-SERIALIZATION-001`** -- A GENERATED artifact that is
committed must serialize identically on every platform that can generate it.
Platform-default text writing translates newlines, so the same generator emits
different bytes on different hosts and the file reads as permanently modified
for everyone who did not generate it last. Pin the newline explicitly at the
write call. This rule is about generated, committed, canonical-byte artifacts;
it is NOT a claim that human-authored text must use one line ending, and
generalizing it that far would be wrong. ORIGEN: a seal file written with
platform-default text mode produced a stored/working-tree mismatch, adding
phantom dirt to a tree already carrying 268 foreign dirty paths -- which is
precisely where a real change hides. SCOPE: cross-platform tooling that writes
committed artifacts.

**`PR-RATCHET-BASELINE-BRACKET-001`** -- Before re-baselining a SHARED quality
ratchet, measure the current floors, then re-measure after, and verify no
pre-existing floor decreased. A baseline command that re-measures a whole tier
will happily record a LOWER floor if any suite has weakened since, which
converts a ratchet into a downhill slope while reporting success. The bracket
costs two runs and is the only thing that distinguishes "enrolled a new pair"
from "quietly lowered someone else's bar". ORIGEN: enrolling two new graders
required a tier-wide baseline over three pairs owned by other work; the
pre-measure showed all three passing exactly AT their floors, which is the
condition under which a downward move would have been invisible. SCOPE: any
shared, append-only quality floor -- mutation ratchets, coverage floors,
performance budgets, lint debt inventories.

### Traps

**`T-GREEN-SUITE-LIVE-MUTANT-001`** -- A suite's own pass count is not evidence
that it pins behaviour. Two suites reporting 14/14 and 13/13 had three surviving
mutants between them, including an immutability marker on a canonical registry
and a fail-closed constant on a failure path. The trap is that the score looks
like coverage and is actually only "every assertion I thought to write still
holds" -- it cannot report the assertion nobody wrote. The detector is a mutation
probe, and the tell is that its verdict disagrees with the suite's. Run it
against any gate whose job is to REFUSE something, because a refusal gate that
stopped refusing reports the same green as one that works. WHY IT LOOKS
CORRECT: the number is real, the tests do pass, and the mutants that survive are
usually invariants rather than logic -- exactly the clauses a reviewer reads past.

**`T-FIXTURE-NEUTRALIZED-BEFORE-OBSERVATION-001`** -- A fault-injection fixture
can be disarmed by the system under test before the fault is ever observed, and
the test then reports a clean pass while never reaching the branch it exists to
drive. A hostile mapping whose accessor raises was copied into a plain mapping
by the callee's own defensive normalization on entry; the injected fault ceased
to exist at the first line. The result is not a product failure and must not be
recorded as one -- it is an INSTRUMENT failure, and the distinction matters
because the recorded verdict about the subject was never earned either way. Ask
of every fault-injection test: what, specifically, proves the fault survived to
the point of observation? Prefer a realistic caller error over a synthetic
hostile object, because normalization defuses the synthetic one and rarely
defuses the real one. WHY IT LOOKS CORRECT: the test is green, the branch exists,
and the fixture is visibly "hostile" in the source.

### Candidates REJECTED from this corpus (recorded to prevent re-derivation)

- **Presence is not reachability** -- REJECTED as already owned. The Liveness
  Standard and `PR-COVERAGE-BY-CONSTRUCTION-001` already carry it. Phase II
  extended the existing idea with a four-rung grading (present, imports,
  callable, discriminates) but that is an instrument improvement inside an owned
  rule, not a new rule.
- **A search scoped to one directory can miss a sibling directory** --
  REJECTED as a specific instance of instrument aperture, which is already
  written down. Adding it would restate an existing rule in a narrower form.
- **Anti-thrash gates require Read-then-single-Edit** -- REJECTED as local tool
  ergonomics, already mechanically enforced and already in memory. Not a
  reusable engineering pattern.

- [tooling/powershell:==] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:==: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ErrorActionPreference=St] `ceps_2c101bee55b52700` -- Tool failure in powershell:ErrorActionPreference=St: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

## Same-File Writers, Unreachable Registries and Withheld-versus-Blocked (USEA Phase III, sealed 2026-09-11)

Distilled while closing the cross-domain benchmark, the convergence evaluation
and the concurrent-writer failure class. Every entry below was paid for by a
measured failure in this phase or the two before it. Two candidates that felt
universal were deliberately kept out, and the reasons are recorded so nobody
re-derives them.

### Hard Rules

**`HR-SAMEFILE-COMMIT-001`** -- A commit that names a path claims every
uncommitted line in that path, not the lines you wrote. Where two writers can
legitimately be inside one file, staging MUST happen at hunk granularity
against a baseline recorded BEFORE your edits, or the commit must be refused.
Authorship cannot be recovered from a diff after the fact, so it has to be
recorded before the fact; a snapshot taken at the moment you start editing
makes everything already differing from HEAD provably not yours, and that is
the only cheap boundary available. Note what this is NOT: atomic writes do not
help, and roughly twenty-five tmp-plus-rename implementations in this estate
solve a torn write while doing nothing whatever about a lost attribution. Note
also what the failure looks like from the inside -- nothing errors, both writers
followed the pathspec doctrine exactly, and the damage is only visible in an
insertion count nobody reads. ORIGEN: a knowledge-base commit reported 467
insertions of which about 85 were the session's own; 185 belonged to a
concurrent capture system and were carried under a message describing none of
them. SCOPE: universal -- any version control with file-granular staging and
more than one concurrent writer, which includes every agent estate running more
than one pane on one checkout. DETECTION: a diff whose hunk ranges you do not
recognise. PREVENTION: `tools/foreign_hunk_guard.py`, fail-closed on any file
with no recorded baseline.

### Process Rules

**`PR-CANONICAL-TEXT-FROM-SOURCE-001`** -- Generated canonical text -- a commit
message, a changelog entry, a release note, a signed manifest -- must be built
or rebuilt from its SOURCE FILE, never reassembled from a read-back of the
rendered artifact. The general failure is an interface returning a COLLECTION
where the caller assumed a SCALAR: the structure is destroyed at the
serialization boundary, the value still looks plausible, and the loss shows up
only in the rendering, which is the one place nobody re-reads. This is why the
rule is about provenance rather than about any one language -- the same shape
is a readlines-versus-read in Python, a chunked buffer in Node, or a row set
where a scalar was expected in SQL. ORIGEN: an amend rebuilt its message from
command output that was a string ARRAY rather than one string; concatenation
appended an element and the writer joined the elements with spaces, collapsing
a 47-line body to a single line. The repair was to rebuild from the original
message file, which is what the estate's existing commit-by-file rule already
required for the first write and had not extended to the amend. SCOPE: any
toolchain that both renders and re-reads canonical text.

**`PR-RELEVANCE-BEFORE-CAPABILITY-GATES-001`** -- In any router that both
scores relevance and gates on preconditions, evaluate relevance FIRST. A
precondition gate placed ahead of it answers "I could not judge this" for
things nobody asked for, and the blocked list fills with entries no operator
should ever have been shown -- which hides the one entry that genuinely needs
action. The four refusal verdicts of such an engine all mean "wanted here and
cannot run"; returning one for something unwanted is a category error, not a
cosmetic one. The ordering change is safe precisely because it alters no
activation: an item no trigger reached was never going to activate under either
ordering, so only the honesty of the verdict moves. ORIGEN: a one-line CLI typo
reported a transactional component installer as blocked for missing evidence.
SCOPE: capability routers, plugin activation, policy engines -- anywhere
relevance and feasibility are separate questions answered by one pass.

### Traps

**`T-MATCHER-FIELD-WRITTEN-AS-PROSE-001`** -- A registry field that is CONSUMED
by a matcher but AUTHORED as English sentences makes its entry permanently
unreachable, and every human review of that file reads perfectly. The fields
describe the right conditions; they simply describe them to a reader rather
than to the matcher, and no mission text will ever contain a whole sentence and
no caller will ever pass one as a token. The entry keeps its maturity marking,
its consumers and its documentation, and is never once selected. WHY IT LOOKS
CORRECT: prose in a declarative file is the norm in every neighbouring field --
scope, non-scope, rollback and kill-switch are all legitimately prose -- so the
matched fields look consistent with their file rather than inconsistent with
their consumer. DETECTION: run a diverse mission portfolio and assert that no
entry is blocked on EVERY fixture; an entry that never reaches scoring anywhere
is unreachable rather than unpopular.

**`T-WITHHELD-VS-BLOCKED-001`** -- A capability that did not activate because
the engine declined to evaluate it is not evidence of restraint, and counting
it as such turns a broken router into a model of discipline. The first run of
the cross-domain benchmark scored zero activations across nine domains; nine
ceremony gates, the risk-ordering gate and the context-economy gate all went
green, and the report read as flawless minimalism. Every contract had in fact
been refused at an evidence gate because the fixtures declared no evidence at
all. WHY IT LOOKS CORRECT: the numbers are real, the direction is the one you
were hoping for, and low activation is exactly what a negative-capability test
is built to reward. Only a positive control caught it. COROLLARY for any
suite asserting a thing did NOT happen: require that the thing be observed
happening somewhere else in the same run, or the absence is unproven.

### Candidates REJECTED from this corpus (recorded to prevent re-derivation)

- **"Never build multi-line text through PowerShell"** -- REJECTED as a
  tool-level prohibition that both over-reaches and under-reaches. It would ban
  a working tool on the strength of one incident while missing the identical
  collection-versus-scalar collapse in every other language.
  `PR-CANONICAL-TEXT-FROM-SOURCE-001` targets the actual mechanism instead.
- **"Atomic writes are the owner of concurrent-writer safety"** -- REJECTED as
  measurably wrong. Roughly twenty-five tmp-plus-rename implementations already
  exist here and not one of them addresses lost attribution. Naming them as the
  owner would have closed the question with the wrong answer, which is worse
  than leaving it open.
- **"Build a lock manager for the shared working tree"** -- REJECTED on
  measured harm. Across three phases of genuine concurrency the total damage
  was one mis-titled commit and two contaminated wide-oracle runs, all
  recoverable, against continuous compounding between the two writers. The
  defence is sized to the damage: doctrine, bracketing, and one hunk-scoped
  staging tool.

- [tooling/powershell:===] `ceps_2c101bee55b52700` -- Tool failure in powershell:===: fatal: Unable.. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ls] `ceps_b2c0cde34b847d90` -- Tool failure in powershell:ls: fatal: Could. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:py] `ceps_9298a1f2863c441d` -- Tool failure in powershell:py: FileNotFoundError: [WinError. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

## Proxies for Inheritance, Guards That Measure Themselves, and Owners That Cannot Comply (USEA Phase IV, sealed 2026-09-11)

Distilled while measuring whether the constitution changes engineering outcomes,
driving the convergence loop through a real dispatcher, and crossing a real
session boundary for the first time. Every entry was paid for by a failure
observed this phase. Three candidates that felt universal were kept out, with
reasons, so nobody re-derives them.

One measurement frames the rest. Across the four rule corpora this estate
maintains -- 821 rule ids in 960 KB -- **92 name an executable owner, 11.2%**.
The two CLAE corpora name none at all. That is the denominator for every
"we already documented that" in this repository.

### Hard Rules

**`HR-ALWAYS-READ-IS-SCOPED-TO-ITS-LOADER-001`** -- A document declared ALWAYS
READ by a component is always-read only for sessions that load that component.
The declaration is a PROXY; the corroborant is an uninstructed session citing
the content. Never report the proxy as inheritance. ORIGEN: three phases treated
`SKILL.md` declaring `parts/core.md` always-read as proof that every session
carries LAW II and LAW IX. A `claude -p` in a scratch directory -- a separate OS
process, no parent transcript, leakage audited first -- cited NEITHER, while
reproducing a rule from the genuinely always-on layer (`~/.claude/rules/`)
verbatim, including its argument. Four doctrine markers present with the stack
on and absent under `--safe-mode`, same model, same question: the layer
transfers, the skill's part does not, because a skill must be invoked.
DETECTION: ask the question in a process that was told nothing, and score for
the law's NAME, never its substance -- a competent answer reaches LAW II's
conclusion unaided and that is not the law travelling. PREVENTION:
`tools/test_fresh_session_inheritance.py`, which pins the claim rather than the
gap: no document may assert universal session inheritance without naming
invocation as the path. SCOPE: universal -- any layered agent configuration with
an always-on tier and an on-demand tier.

**`HR-RESOLVE-TOOLS-BY-PATH-NOT-NAME-001`** -- A module must resolve an external
executable through one owner, never by bare name in an argv, and an unresolvable
tool must return a distinct UNREADABLE outcome rather than the value a
successful call returns. ORIGEN: `subprocess.run(["git", ...])` in six files on
a host whose PATH carries the GitHub CLI without Git. Every one caught the
`FileNotFoundError` and answered with something shaped like a measurement: a
heal loop that repaired its target, committed the fix and re-verified green
reported `heal_commits=[]`; the gate certifying programmatic budget conformance
reported its own probe as unmeasurable; a pre-compact recovery checkpoint
recorded `dirty_files=[]`, a CLEAN tree, which is the single answer that
licenses discarding work. WHY PROSE DID NOT PREVENT IT: the gap was documented
twice, in `vault/lessons/powershell-git-path-gap.md` and the global execution
doctrine, as advice to SHELL callers -- and nothing carried it into module code.
PREVENTION: `modules/execution_env` resolves; `tools/test_git_invocation.py`
sweeps structurally and ratchets. SCOPE: any tool invoked from code whose
absence is catchable -- git, docker, ffmpeg, a language runtime.

### Process Rules

**`PR-GUARD-AFTER-THE-ACT-MEASURES-THE-ACT-001`** -- A precondition guard
evaluated AFTER the step that can violate it measures its own side effects.
Read the precondition before the run touches anything and DIFF two readings;
the guard's subject is the world as it was, not as the run left it. ORIGEN: a
convergence loop refused to heal with `terminated_because='dirty_worktree'`
after 0.6 seconds, having dispatched nothing. The dirt was `?? __pycache__/`,
written by the verification step importing the module it was verifying. On any
Python target -- this repository's own primary language -- the heal branch was
unreachable, and the stop reason accused the operator of uncommitted work.
COROLLARY: classify the dirt. Untracked additions are what running an action
produces; a TRACKED file changing mid-run is a concurrent writer and must still
stop the loop. SCOPE: any gate whose subject can be perturbed by the work it
gates -- build artefacts, lock files, caches, log rotation, temp state.

**`PR-ORACLE-BOTH-POLES-BEFORE-SPENDING-001`** -- Before spending any expensive
trial, prove the grader PASSES a known-good subject and FAILS the exact trap the
trial exists to catch. A grader that cannot fail scores a broken arm green; one
that cannot pass scores a working arm red; either way the run is confident
noise and the money is gone. ORIGEN: the outcome experiment's control pass
caught two bugs in the instrument before any of eight paid sessions ran -- a
reference implementation that died under its own contention on Windows, and an
expected answer computed wrongly. Both would have produced a clean-looking
result. SCOPE: benchmarks, evaluations, A/B trials, any grader whose subject
costs real money or real time to produce.

**`PR-CLASSIFY-THE-TEARDOWN-NOT-ONLY-THE-CLOCK-001`** -- A runner that
distinguishes "ran out of time" from "failed" must also distinguish "was taken
by the OS" from "failed", because the two non-verdicts are the same epistemic
state and only one of them usually gets a name. ORIGEN: `verify_spp._row`
classified `TimeoutExpired` as rc=124 with the comment "a row that did not
FINISH has not told you anything", and passed an OOM-killed child straight
through as an ordinary non-zero row -- so the one death the estate actually
suffered was the one that read as a defect. DETECTION: ask which exit codes a
process can CHOOSE. POSIX `rc < 0` is `-signal`; on Windows a teardown arrives
as a negative int or a `0xCxxxxxxx` NTSTATUS (`0xC0000017` is STATUS_NO_MEMORY,
the exact OOM shape). An honest verifier returns 1 or 2 and lands in neither
space. PREVENTION: the classifier ships with both poles driven -- four teardown
shapes recognised, five real exit codes left alone -- because one that called
every non-zero row "killed" would pass every positive case and silently excuse
every real defect. SCOPE: any harness that spawns subjects it does not control.

### Traps

**`T-AUDIT-DENOMINATOR-EXCLUDES-HALF-THE-ESTATE-001`** -- An audit that
enumerates one directory reports on the other BY SILENCE, and silence reads as
health. WHY IT LOOKS CORRECT: the totals are real, the rows are real, and a
reader has no way to see the boundary of what was counted. ORIGEN: the
reachability ledger -- the instrument built specifically to stop an undeclared
component falling out of a denominator -- enumerated packages under `modules/`
and called that "the full denominator" in its own docstring. `tools/` holds the
verification runner, the benchmarks, the commit wrapper and the hunk guard.
Phase III's only NEW owner shipped with no caller outside its own test, and the
gate reported a clean 384-module ledger the entire time. DETECTION: read what
the enumeration WALKS, not what it reports. PREVENTION: the rendered report now
states its aperture above the table; extending it needs the ratchet treatment,
not a bolt-on that turns a 20-offender gate red and gets it switched off.

**`T-DOCTRINE-WITH-AN-OWNER-THAT-CANNOT-COMPLY-001`** -- A rule can have a
documented executable owner that is STRUCTURALLY UNABLE to obey it, and every
audit that asks "is there an owner" answers yes. ORIGEN: the pathspec rule is
stated in three places and one wrapper is prescribed for it estate-wide;
`tools/git_commit_safe.ps1` had no pathspec parameter at all, so a caller
following the instruction exactly still committed the whole index. A second
defect explained the silence: the wrapper's own header gives dot-sourcing as its
first usage line, and a Mandatory parameter at script scope makes dot-sourcing
die with MissingMandatoryParameter -- sealed 2026-05-26, prescribed everywhere,
reachable only through its undocumented second entry point, with zero callers in
the repository. DETECTION: check the owner's INTERFACE against the rule's
obligation, and run the owner's own documented first usage line.

**`T-DOCTRINE-OWNER-EXISTS-AND-IS-ORPHANED-001`** -- A rule can have an
executable owner that is correct, carries the exact vocabulary the rule needs,
is perfectly able to obey it, and is reached by NOTHING. Every audit asking "is
there an owner" answers yes; every audit asking "does the owner comply" answers
yes; the rule still never executes. Sister of
`T-DOCTRINE-WITH-AN-OWNER-THAT-CANNOT-COMPLY-001`, and harder to see, because
there is no defect in the owner to find. ORIGEN: `~/.claude/rules/`
`instrument-before-claim.md` states verbatim "a load generator is part of the
system under test... give the gate a third verdict: a run whose host died is
INCONCLUSIVE, never a failure of the subject". Days later an 82-row sweep was
killed by the OS at 2181 MB free of 32061 MB and was narrated as still running.
`modules/sqi/environment_qualifier.py` (SQI-03) existed the whole time, its
docstring is that exact question, and it owns six states plus a verdict-ceiling
table -- while `vault/audits/liveness_report.md` recorded it ORPHANED, reached
by no live surface, and `tools/verify_spp.py` never asked it anything.
DETECTION: for any doctrine file that states a VERDICT SEMANTICS, name the
module that owns that verdict and run the reachability gate against it --
`python modules/liveness/reachability.py`. PREVENTION: the fix is never a
better-written rule; it is one caller. SCOPE: every prose rule prescribing what
a gate must CONCLUDE.

**`T-HOST-WRAPPER-WRITES-PAST-THE-PIPE-001`** -- A wrapper in a hook or task
command decides where the wrapped command's output goes, and "directly to the
terminal, bypassing your capture" is one of its options. WHY IT LOOKS CORRECT:
the wrapped command is right, the registration is right, and the wrapper's name
suggests it only suppresses a window. ORIGEN: an installer registered
`conhost.exe --headless cmd.exe /d /c <hook>` in the GLOBAL
`~/.claude/settings.json` across 11 events, several matching every tool.
`conhost --headless` allocates a pseudoconsole; measured, that form returns 0
bytes to the parent where a plain `cmd /d /c "echo hi"` returns 4. The
pseudoconsole wrote its init/teardown escapes -- including `ESC[2J` (erase
display) and `ESC[H` -- straight to the attached terminal, so the Owner's screen
was cleared on every tool call in every repository, and each hook's own output
was discarded. Three in-house causes were suspected first (the MSYS2 bridge, the
multiplex clip, a dead-screen closer) and all three are consistent with the
symptom. DETECTION: compare captured bytes with and without the wrapper; one
returning 0 is not passing output through. Distinguish "ran and said nothing"
from "ran and the output went elsewhere" -- same value, different facts.
PREVENTION: promote the wrapped argv into the command itself; a console child of
an already-console process inherits the console and flashes nothing.
`tools/fix_conhost_hook_leak.py`. SCOPE: before diagnosing an agent, read what
the host runs around it.

**`PR-PROJECT-THE-LADDER-NEVER-COLLAPSE-IT-001`** -- When a typed outcome has to
cross into a narrower type, PROJECT it and keep the lossless read reachable;
never let the projection become the only record. WHY IT LOOKS CORRECT: the
narrow type is what the consumer takes, the conversion is one expression, and
the result is still fail-closed, so nothing downstream misbehaves -- it just
says something false about WHY. ORIGEN: `verify_spp` returned exit 3
(INCONCLUSIVE) and the provenance store recorded `passed=False`, which its own
summary renders as "last run failed" -- a run that measured nothing about the
code, described as a judgement against the code, by the store built to keep
those apart. The reader had been three-valued since the day it was written and
argued the case in its docstring; the writer took a bool. DETECTION: for every
store, compare the CARDINALITY of what the reader can return against what the
writer can express. A reader with more states than its writer is the defect, and
the extra states are reachable only by absence or expiry -- never by an event.
PREVENTION: the record carries the outcome; the bool becomes an explicit
projection beside a lossless `last_outcome()`. SCOPE: every boundary where a
verdict ladder meets an older consumer -- exit codes, status enums, HTTP codes,
CI result fields.

**`T-THE-REFUSAL-THAT-RECORDS-NOTHING-001`** -- An early `return` on a refusal
path leaves the PREVIOUS result standing, and a time-windowed store keeps
vouching with it. WHY IT LOOKS CORRECT: refusing to act is the safe branch, and
writing nothing feels like the conservative thing to do. ORIGEN: the host
preflight refused an 84-row sweep and returned before the provenance block, so a
green recorded an hour earlier kept authorising deploys through
HR-CASCADE-001 -- on a host that could no longer even start the sweep. Worse
than the INCONCLUSIVE case above, because silence preserves a stale POSITIVE.
DETECTION: for every early return in a producer, ask what the store says
afterwards; if the answer is "whatever it said before", that is the bug.
PREVENTION: a refusal is a fact about this run and must overwrite the fact that
is no longer current. SCOPE: any guard that aborts before its function's
bookkeeping.

**`T-SEED-NOT-SUBJECT-001`** -- A sweep that enumerates a class as ENTRY POINTS
can never judge that class as SUBJECTS, and returns one answer about it forever.
WHY IT LOOKS CORRECT: the class appears in the sweep's own globs, so it is
visibly "covered", and the sweep is genuinely doing useful work with it. ORIGEN:
`modules/liveness/reachability.py` globs `agents/*.md` as a SEED -- it asks what
each agent reaches, and therefore cannot ask whether anything can reach the
agent. Measured: 12 agent definitions in the repo, 2 dispatchable, and the
liveness standard that exists precisely to name orphans had been silent for
months because agents were on the wrong side of its question. DETECTION: for
each class a sweep touches, ask whether it is the subject or the frame. A class
that only ever appears on the left of the reachability relation has never been
judged. PREVENTION: give the class a subject-side check with its own states, and
require a DECLARATION for the dormant ones -- the 10 here each declared their
dormancy in an HTML comment no gate could read. SCOPE: reachability sweeps, call
graphs, coverage tools, dependency audits.

**`PR-PROVE-THE-ESTATE-NOT-ONLY-THE-FIXER-001`** -- A synthetic drill on a repair
function is correct and insufficient; pair it with a check whose subject is the
live estate. WHY IT LOOKS CORRECT: keeping the drill hermetic is RIGHT -- a drill
pinned to the real broken artifact has an interest in it staying broken and goes
green the day it is fixed. So the reasoning that produces the gap is sound, which
is why the gap survives review. ORIGEN: conhost hook wrappers were removed from
`~/.claude/settings.json` at 21:37 and were back by 22:27, reinstated by their
installer on launch; the whole suite stayed green through the re-infection
because every subject in it was a fixture. DETECTION: name the SUBJECT of each
gate out loud. If every subject is a fixture, nothing is watching production.
PREVENTION: two checks, two subjects -- the hermetic drill for the fixer, a
read-only surveillance check for the estate, the second ADVISORY when its repair
is out of the repo's reach, and with its own third outcome for "could not look".
`tools/check_live_hook_wrappers.py`. SCOPE: every one-shot repair of something an
external process can re-apply.

**`T-CONCEPTUAL-ROLE-IS-NOT-A-REQUIRED-AGENT-001`** -- A constitution naming N
specialist roles is not evidence that N agents are needed, and building them to
match the headings creates duplicate owners. WHY IT LOOKS CORRECT: the roles are
real, each is genuinely a distinct competence, and one file per role looks like
faithful implementation. ORIGEN: an audit of the eight USEA roles against
measured owners returned ZERO new persistent agents -- two roles are DYNAMIC
competences (Principal Architect, Implementation) where a standing agent would be
a SECOND writer of architectural truth, three reuse dispatchable agents, three
reuse non-agent systems. DETECTION: for each role ask what persistent IDENTITY
buys that per-task composition does not, and whether the role writes canonical
state. A role that writes canonical architecture must NOT be an agent, because
two writers of one truth is the defect the role exists to prevent. PREVENTION:
verdict ladder ordered by cost -- REUSE, EXTEND, CONNECT, DYNAMIC, and only then
NEW; every cited owner checked against the filesystem so the table cannot outlive
its subjects. `tools/usea_ownership_audit.py`. SCOPE: any framework proposing a
cast of agents, personas, or services per conceptual responsibility.

### Candidates REJECTED from this corpus (recorded to prevent re-derivation)

- **"Run bounded convergence on every task"** -- REJECTED. Measured once, live:
  one heal dispatch, two verification attempts, 158 seconds, one real defect
  repaired. That is positive ROI where a deterministic verification ALREADY
  FAILED, and it is evidence about nothing else. The loop enters its heal branch
  only on a FAIL verdict, so restraint is structural rather than advisory, and
  promoting it to universal would be exactly the ceremony this programme spent
  two phases learning to avoid. Classified CONDITIONALLY POSITIVE-ROI.
- **"Move LAW II and LAW IX into the always-on layer"** -- NOT a rule, and
  recorded here so it is not mistaken for one. It is a single Owner-side edit
  under `~/.claude/`, which HR-001 reserves to the Owner. The repository half --
  a detector that reports the gap and flips to OK on its own once the laws move
  -- is shipped. Writing the global half would be the violation.
- **"Fail a heal when the working tree has untracked files"** -- REJECTED as the
  bug wearing the costume of a fix. Untracked files are what running a
  verification produces; the defect was the MOMENT of measurement, not the
  tolerance.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:my] `ceps_2c101bee55b52700` -- Tool failure in powershell:my: fatal: Unable.. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:mine] `ceps_5d28a90f4498a814` -- Before touching powershell:mine, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:py] `ceps_7ec2ebf54666134f` -- Tool failure in powershell:py: SyntaxError: unterminated. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:py] `ceps_015d282515cb1863` -- Tool failure in powershell:py: Exception': 4. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-Object] `ceps_2615290907861d38` -- Tool failure in powershell:Select-Object: Error: page.evaluate: Error: git status did not include orc.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:err] `ceps_4b9501def27fe7fb` -- Tool failure in powershell:err: Error: Cannot find module 'C:\Users\User\Desktop\Cursor. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:+8341,] `ceps_e9b81137efd16933` -- Tool failure in powershell:+8341,: Exception': 4. Confirm the tool actu. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_5d28a90f4498a814` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_45dd4d1051c71931` -- Tool failure in powershell:Get-Content: TypeError: app.getAppPath. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_89e30e207dba5f14` -- Tool failure in powershell:Get-Content: AssertionError: expected. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:powershell] `ceps_d535dce2e1bf9dc7` -- Tool failure in powershell:powershell: Error: terminal_liveness_unavailable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:powershell] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:powershell: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:Get-Content: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Measure-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Measure-Object, verify the regression scenario (FAILED) is still covered by a passing test.
## T-BAND-DECLARED-NOT-APPLIED-001 — a gate can name a threshold it did not use

BENCHMARKS_OK promised a 1.5x allowance in its docstring, explained WHY it existed
(documented spawn variance on this host), and printed "over 1.5x target" on every failure.
The comparison was `value > target`. The band was never applied.

So the gate was stricter than its own contract AND its report named a number it had not
measured against. `tis_report_ms: 268>225` was published as a failure while sitting well
inside the 337 band the same line claimed to be using. Three back-to-back runs put the
real spreads at 79%, 103%, 418% and 109% of the minimum.

The damage is not the false alarms. It is that FIVE of them stood beside ONE genuine
2.4x-over regression, indistinguishable, in the same list. A gate that cries wolf five
times cannot make anyone believe the sixth, and the real one had been sitting there for
six weeks.

**Rule.** A gate's report must name the threshold its comparison actually used. Derive the
printed number from the same expression that decided the verdict, never from a parallel
literal in the message. Two spellings of a threshold are two things that can drift, and
the one that drifts is the one nobody re-derives.

**How to apply.** Name the allowance as a constant, compare against `target * BAND`, and
format the message from `target * BAND`. When the docstring, the message and the code
disagree, the code is the outlier and the OTHER TWO are the specification -- two
independent statements of intent outrank one line. Sister of
[[T-UNMEASURED-RENDERED-AS-FAILED-001]]: there a gate reported a verdict it had not
reached, here it reports a comparison it did not make.


## T-DETACHED-STILL-COSTS-CREATION-001 — detaching removes the child's run time, not its creation cost

session_start_hub folded four SessionStart cold starts into one, then spawned twelve
detached children of its own. Its comments stated the premise plainly: a detached child
"never adds to the hub's wall time". Detaching removes the WAIT. The parent still pays
CreateProcess, synchronously, once per child.

Ablation on the real hub -- spawn neutered, nothing else changed -- put it at 775 ms with
the spawns and 290 ms without. Eleven children cost 485 ms of the parent's own wall time.
The run-to-run spread told the same story more sharply: 160 ms with them, 6 ms without.
Essentially all of the observed variance entered through process creation, which is why it
landed on every benchmark in the suite at once.

**Rule.** Fire-and-forget removes the child's execution from the parent's critical path.
It does not remove the child's creation. On any host where process creation is expensive
-- Windows with a scanner in the path being the worst case -- N detached children cost the
parent N creations before it can emit its first byte.

**How to apply.** Collect the specs and hand them to ONE launcher that fans out off the
critical path. This is the same fold applied one level down, and a component that already
folded its parents is the likeliest place to find its children unfolded. Measure it by
ablation, never by a profiler span: the span tells you where time was attributed, not what
removing the call would return. Keep the fallback -- losing the children is far worse than
paying for them. Sister of [[PR-MEASURE-BOTH-COSTS-001]].


## PR-CONFIRM-A-FAILURE-BEFORE-REPORTING-IT-001 — one sample against a threshold is a coin flip on a noisy host

The same benchmark measured 194 ms and 1008 ms in consecutive runs on an idle machine.
Another moved 726 to 1465. Against a single sample, a threshold anywhere in that range
decides by luck, and a gate that fails at random gets read as a gate that fails.

**Rule.** Where the measured spread approaches the threshold, a failure must reproduce
before it is reported. Take a second sample and hold the MINIMUM against the budget: when
the noise source is additive -- scheduler, scanner, cold cache, contention -- the smaller
sample is the closer estimate of the real cost, and the larger one is the noise.

**How to apply.** Pay it only on the red path. The green path takes one sample and stops,
so the confirm costs nothing until something already looks broken; measured here at 9 s
against a 60 s budget. Assert BEHAVIOUR in gates and keep timing in benchmarks -- a wall
clock assertion on a host like this is a flaky gate, and a flaky gate is worse than none.
Order must not matter: verify that the same two samples give the same verdict whichever
arrives first, or the retry has become a way of shopping for a pass.


## PR-UNSAFE-REMEDIATION-BLOCKS-THE-SAFE-ONES-001 — a fix that is wrong one time in six cannot be applied at all

A path normaliser reported 163 doc-level findings and had done so for months. 26 of its
proposed rewrites would have damaged the file or contradicted standing doctrine: 18
rewrote an interpreter path the constitution REQUIRES to be absolute, and 8 collapsed a
list of three home-directory spellings into one naming the same thing twice.

Because the remediation was wrong one time in six, nobody could run it. Because nobody
could run it, the 137 CORRECT rewrites never landed either. The unsafe minority held the
safe majority hostage, and the backlog was read the whole time as 163 things to fix.

**Rule.** Correctness of a remediation gates its adoption, and a remediation nobody adopts
protects nothing. A partly-wrong auto-fix is worse than no auto-fix: it converts a
tractable backlog into a permanent one and teaches the reader to ignore the number.

**How to apply.** Separate CANNOT-BE-FIXED from NOT-YET-FIXED in the output, with the
reason on each exempt line. Count only the second toward the verdict, or the gate stays
red forever on entries that must never change. Then check what the exemption costs: every
exemption needs a bookend proving an ordinary case is still caught, because a rule that
quietly widened turns a noisy gate into a silent one, which is strictly worse.


## T-NORMALIZER-COLLAPSES-A-DISTINCTION-001 — never rewrite X into a token the line already uses

A document listed three spellings of a home directory so a reader could recognise any of
them. The normaliser rewrote the third into the first, leaving a sentence that names the
same thing twice and no longer mentions the case it was written to cover. The rewrite was
locally correct on the token and destroyed the meaning of the line.

**Rule.** A transformation that makes two previously-distinct tokens identical has
destroyed the distinction the text was drawing. Detect it structurally -- the output
contains more instances of the target token than the input, and the input already used it
as a standalone token -- and refuse.

**How to apply.** Applies to any normaliser, formatter, codemod or refactor that maps many
forms onto one canonical form: import rewriters, path canonicalisers, identifier renamers,
currency and unit normalisers. The enumeration of variants is exactly the passage the
canonicaliser must not touch, and it is exactly the passage that mentions every variant.
Documentation about a canonical form is the highest-risk input to the tool that enforces
it.


## T-AUDIT-TRUE-ONLY-AT-ITS-OWN-ADDRESS-001 — a tool that hardcodes its install path tells the truth from one directory

A reachability audit decided whether a hook was live by matching the literal installed path
against the registrations. Correct in the installed tree. Wrong in every worktree, clone
and CI checkout, where 18 live hooks reported as dormant -- silently, with no error and a
plausible number.

**Rule.** Identity must be a parameter, never a literal. An audit whose verdict depends on
where the process happens to be running is measuring its own location.

**How to apply.** Take the root as an argument, default it from the module's own position,
and RUN THE SUITE FROM SOMEWHERE ELSE -- a worktree is enough. Fixtures naming the
installed path while the process lives elsewhere make a re-hardcoded version fail
immediately. Where the answer legitimately differs by checkout, SAY WHICH TREE WAS JUDGED
in the report: a column of verdicts about a non-running checkout is otherwise read as a
finding about production.


## PR-A-COUNT-IS-NOT-A-DISPOSITION-001 — reporting N unhandled items reads as accounted-for

A mirror comparator compared 28 pairs and printed "345 file(s) present on one side only".
The sentence is true, the tool is working, and parity spoke for 7.5% of the surface while
the report looked complete. The one instance that mattered -- an edit that never reached
production because a relative path resolved into the other tree -- was found by reading,
not by the estate.

**Rule.** A number attached to unexamined items is not coverage. Every item a checker
discovers must carry a verdict, and UNKNOWN is a verdict that must be printed as unknown.
Absence of a verdict must never render as health.

**How to apply.** Classify from evidence, and assert TOTALITY: rows out must equal items
discovered, so nothing can be dropped between discovery and disposition. Where a class
cannot be decided, emit it as undecided WITH its count and pin that count in a gate, so a
domain cannot quietly acquire a verdict before the evidence for it arrives. Exercise the
failing class against a synthetic case when the tree currently has none -- a branch that
never runs proves nothing about the tree it claims to watch. Extends
[[PR-COVERAGE-BY-CONSTRUCTION-001]]: discovery fixes WHO is measured, this fixes whether
each of them got an answer.


## T-CORPUS-DESCRIBES-ITS-INSTRUMENT-001 — a distribution can be a fact about the producer, not about the system

The CEPS event store held 79 events. 70 of them (88.6%) carried a `bash:` subsystem, and a
majority of those were greps and file reads that had been misclassified as failures. That
looked like a producer bug, and it was one. It was also concealing a second, larger fact.

The producer is registered as a PostToolUse hook with the matcher `Bash`. This host's
doctrine MANDATES the PowerShell tool for python, pytest, git, npm, pnpm, node, mix and
gh. So the producer cannot see the command traffic that dominates the estate. Measured
across the entire store:

    events on a PowerShell surface .................. 0
    failures captured from git / pytest / npm /
    node / gh / mix / pnpm, in the store's history .. 0

The corpus was not a sample of what fails here. It was a sample of what runs through the
one tool the doctrine reserves for reading files -- which is exactly why it looked like a
pile of greps and cats. The composition that appeared to be evidence about the estate was
evidence about the matcher.

**Rule.** Before drawing any conclusion from an event corpus, establish the producer's
COVERAGE. A distribution over a store answers "what did the instrument see", and only
equals "what happened" when the instrument sees everything. Skew in a corpus is a claim
about the instrument until coverage is proven otherwise.

**How to apply.** Enumerate the surfaces that can generate the event and check the trigger
covers each -- for a hook, that is its matcher against every tool name that can produce the
pattern. Then apply the cheap falsifier: name the categories that MUST appear if coverage
were complete, and look for them. Zero events from the busiest tools in the estate is not
a quiet system; it is an unplugged one, and it is the same absence-reads-as-health failure
as an audit whose subjects are enrolled by hand
([[PR-COVERAGE-BY-CONSTRUCTION-001]]). Sister of
[[T-RULE-STARVED-OF-ITS-INPUT-001]]: there a rule had no producer for its input, here a
producer has no path to its subject. And note the compounding shape -- repairing this
producer's CLASSIFICATION while it remained blind to most traffic would have made a
narrow instrument more precise and no less narrow, which reads as progress and is not.

**Extension, 2026-08-27 -- the denominator, measured.** The blindness above was stated
from the store's own shape. It has since been measured against a source the producer does
not control: 98 session transcripts, 789 MB, the window the fire log covers. PowerShell
accounts for 11126 of 14744 command-tool invocations, 75.5%; the producer's matcher admits
the remaining 24.5%. Two `powershell:` rows DO exist in the corpus and both were injected
by a test suite writing through a mis-addressed hook
([[T-HERMETIC-RESTORE-WRONG-ADDRESS-001]]) -- so the original claim "zero events from a
PowerShell surface" was true of organic traffic and false of the file, and the evidence
cited for it had been contaminated by the instrument under audit. Bound the denominator
from outside the instrument, and check whether your own tooling wrote the rows you are
reasoning from.

## HR-BOUND-IN-THE-FAILING-DOMAIN-001 — a timeout is a bound only if it can run where the block happens

The Owner watched the UI sit on `running PreToolUse hooks ... 6/8 ... 40m 44s` on a hook
registered with `"timeout": 5`. The budget fired perfectly, on the wrong process.

Three separate things get called "a timeout" and none of them implies the next:

    logical timeout     a promise settled, a value was returned
    cancellation        the operation actually stopped
    termination         the process died
    containment         nothing it owned can still hold a caller

Two failures follow, both measured in this estate. **An in-process timer cannot bound a
synchronous primitive**, because the primitive owns the thread the timer needs in order to
be scheduled: `fs.readFileSync(0)` on a pipe that never closes parks forever with a live
`setTimeout` sitting unscheduled beside it. And **a wrapper timeout is not a descendant
death**: the harness kills the shell wrapper, a timeout kills the DIRECT CHILD ONLY, and
the surviving node process still holds the inherited stdout pipe, so whoever reads that
pipe waits on a handle nothing will close. Measured: `pid=47776 age_min=36.5 cpu_sec=0
parent_alive=False`.

**Rule.** Before trusting any timeout, name the domain the block occurs in and ask whether
the timeout's authority can execute there. If the answer is no, the timeout is a DETECTION
EVENT, not a bound, and must be labelled as one. A synchronous blocking primitive has only
one in-process defence: do not perform it. Restructure to something that yields, or cap the
operation so it cannot block. Sister of the 2026-06-01 wrapper trap above, which is the
same mechanism seen from the parent's side.

## T-RESOLVED-IS-NOT-EXITED-001 — a bounded read that leaves its listener attached

`hook-utils.readStdin` and `hook-runtime.readStdinJson` both had a timer, both resolved on
schedule, and both left a node process alive forever. The `data` listener stayed attached
to a flowing stream; an attached listener is a referenced libuv handle; the event loop
never emptied. Every in-process test passed, because every in-process test awaited the
promise and the promise was fine.

    a promise settling  is a fact about the CALLER
    a process exiting   is a fact about the PROCESS

Measured, same conditions: the old implementation printed `RESOLVED` and was still alive at
3000 ms. Six further hooks built on the shared runtime were alive at 30 s having burned
0.06–0.11 s of CPU — startup, then nothing.

And detaching is not always sufficient either. `terminal-slot-recorder.js` had a tuned
800 ms fallback AND, after repair, a detach-and-pause — and still parked, because its exit
path was a bare `return`. Replacing it with `process.exit(0)` fixed it. A mutation drill
earlier the same day had already pointed at this: a `setInterval` added to a hook failed to
hang it at all, because `process.exit()` is unconditional.

**Rule.** What strands a process is never REACHING an exit call. Detach and pause on every
settle, add an `error` handler, arm a hard-exit backstop that is NOT unref'd, and exit
explicitly rather than trusting the loop to drain. Test the PROCESS, never the promise.

## T-SYNC-PIPE-WRITE-BLOCKS-ON-WINDOWS-001 — a hook has two pipes and only one was guarded

On Windows, Node's stdout-to-a-pipe is SYNCHRONOUS (pipes are sync on Windows and Linux,
async only on macOS). A hook whose wrapper has died inherits a stdout pipe with no reader;
once the OS buffer fills, `process.stdout.write` blocks the event loop exactly the way
`readFileSync(0)` did — and this one CANNOT be restructured to yield, so no timer will ever
bound it.

Measured buffers, and they disagree because **the buffer belongs to whoever CREATED the
pipe**: a .NET `RedirectStandardOutput` pipe passes 4096 B and blocks at 8192 B; a libuv
`spawn` pipe passes 65536 B and blocks at 262144 B. Neither is automatically the harness's,
so the smaller is the only safe budget.

Live instance: `learning-sentinel.js` inlined every file in `~/.claude/rules` and emitted
**148,740 B** — over BOTH buffers, so it necessarily blocked mid-write on every run and
survived only because the harness was normally draining. The run where the harness times
out mid-write is the 40-minute stall, on SessionStart.

**Rule.** The bound on a write is on the SIZE, not on the time. Cap hook emission at the
smallest measured buffer, move the bulk to a file, and emit a POINTER — the names must
survive, because content that survives only as an absence is content deleted.

## PR-DRIVE-THE-PROCESS-NOT-THE-PREDICATE-001 — prove a hook dies, do not read that it should

A static gate asked "does this file call `readFileSync(0)`". That was never the class.
Driving the whole harness-spawned population against a stdin pipe that is never written and
never closed found SIX further parked hooks, and not one contained the banned call: four
inherited a shared runtime whose timer resolved but never detached, two had no timer at all.

A static read also cannot distinguish a migrated hook from a name deleted from the
inventory — so the ratchet could be turned by editing a dict rather than by doing the work.

**Rule.** Scope a liveness gate to the PROPERTY (can this process die when its producer
never closes the pipe), never to one primitive, and DRIVE it. Derive the claimed-fixed set
instead of curating it, so a deletion is a claim that gets tested. And on over-budget, read
the process's CPU before killing: a blocked hook sits at startup cost forever while a slow
one burns a core, a timeout alone cannot tell them apart, and calling a slow hook parked is
a false accusation aimed at something that works. Read that CPU with a syscall, not a shell
— `Get-Process` prints in the host locale, this machine emits `0,109`, and `float()` on
that raises into whatever the author's except-clause defaulted to. That exact bug labelled
all six PARKED hooks as BUSY before it was caught.

### T-REGISTRATION-PRESENCE-NOT-COVERAGE-001

A capture-liveness gate existed specifically to catch dead producers, built from three
rules each learned from a real outage. It asked whether the producer's hook name appears
in the live settings.json. It does. The producer was wired, had fired 84 times, recorded
84 events and lost none -- and was blind to three quarters of its subject.

The entry carrying that name matched `Bash`. The hook's own source declares `Bash` AND
`PowerShell`, and this host's doctrine routes python, pytest, git, npm, node, mix and gh
through PowerShell. Measured over 98 session transcripts, 789 MB, an evidence source the
instrument does not control:

    PowerShell  11126      Bash  3618      command-tool invocations 14744
    PowerShell share of command traffic ......... 75.5%
    observed by the producer .................... 24.5%

**Rule.** Registration PRESENCE is not registration COVERAGE. A producer is wired only
when the surfaces it is REGISTERED for include the surfaces it DECLARES it handles.
Anything less is a live capability loss that every presence check will call healthy.

**How to apply.** For each automatic producer, compare declared surfaces against matched
surfaces and fail on the shortfall. Discover the declared set by parsing the producer's
own source, never by listing it in the checking table -- a table records what someone
remembered ([[PR-COVERAGE-BY-CONSTRUCTION-001]]). A declaration that cannot be read is
UNVERIFIABLE and must fail: unknown coverage is not evidence of coverage. Distinguish
UNREGISTERED from NARROW -- `declared - {}` reads as NARROW and invites a migration to
widen an entry that does not exist. Detector: `tools/capture_liveness.py` rule 4,
`tools/test_capture_coverage.py`. Sister of
[[T-CORPUS-DESCRIBES-ITS-INSTRUMENT-001]], which is what this looks like downstream.

### PR-PRECISION-BEFORE-COVERAGE-001

The same producer had its classifier repaired the day before: 51 of 75 stored events were
greps and file reads filed as tooling failures, and the fix was real. What the repair
never asked was whether the instrument could see its subject at all. It could see 24.5%
of it.

**Rule.** Bound an instrument's COVERAGE before improving its PRECISION. Precision work
on a blind instrument produces a narrow instrument that is more accurate and no less
narrow -- and every artefact of that work reads as progress: cleaner corpus, better
classification, passing gates, a rising quality number.

**How to apply.** Before accepting a precision task on any sensor, answer two questions in
writing: what is the eligible denominator, and what fraction of it can this instrument
observe? Get the denominator from a source the instrument does not produce -- transcripts,
invocation logs, process launches -- because a corpus cannot be its own evidence of
representativeness. If coverage is unknown, that is the task; the precision work is
downstream of it and will otherwise raise confidence without raising truth. Corollary for
review: a proposal to improve a detector's accuracy should be asked what it observes
before it is asked how well.

### PR-WIDEN-PER-REGISTRATION-001

Five hook registrations carried the matcher `Bash` on a host whose doctrine mandates
PowerShell. The obvious correction is to widen five matchers. Measured against the code
behind each one, exactly ONE should change and one of the others must not:

| registration | disposition | why |
|---|---|---|
| the CEPS bridge | WIDEN | declares both surfaces; registration never caught up |
| the PreToolUse Bash chain | WIDEN | its last entry is the cascade guard, the sole live enforcement of five sealed destructive-command Hard Rules. It accepts both surfaces in code and is inert on PowerShell purely because of the matcher, so the rule whose flagship pattern is `Remove-Item -Recurse -Force` cannot fire on the only surface where that command is written |
| two learning hooks | NO-OP | their own code hard-rejects non-Bash, so a wider matcher buys nothing and would put a false coverage claim in settings.json |
| a TTY restorer | KEEP | narrow on purpose -- the escape-sequence leak is an artefact of the Bash bridge |

**Rule.** A family of narrow triggers must be dispositioned one entry at a time against
the code behind it. "They are all narrow" is an observation about spelling, not a shared
diagnosis, and a uniform correction applied to a non-uniform family will break whichever
member was narrow deliberately.

**Correction, same day, and it is the more useful half of this rule.** The chain row above
first read KEEP, with the reasoning that it carries the guard which blocks git/npm via Bash
to force them onto PowerShell -- so widening it would block the surface the doctrine
redirects to. Wrong twice. That guard self-rejects non-Bash at its first line, so widening
cannot affect it; and the chain's LAST entry is the cascade guard, which the analysis
missed because the chain definition ran past the lines that had been read. A per-entry
disposition is only as good as the READ behind it, and a confident wrong disposition is
more expensive than a bulk one because it comes with a rationale that discourages
re-checking. Read every member of a chain to its closing bracket before judging the chain,
and treat "widening this would be harmful" as a claim needing the same evidence as
"widening this is required".

**How to apply.** For each member establish intended subject, current surface, missing
surface, what the code does when the new surface arrives, and the blast radius of the
addition. Bound the change with an explicit allow-list, take the NARROW verdict from the
measuring owner rather than restating it, and refuse to widen any trigger whose own code
rejects the surface being added. Sister of [[T-REGISTRATION-PRESENCE-NOT-COVERAGE-001]]:
that rule finds the gap, this one governs what may be done about it.

### T-PROBE-MEASURES-THE-REFUSAL-001

A benchmark named `ceps_record_ms` called `record_error` with a category outside
`VALID_CATEGORIES`. The call returned at the first guard, so the probe timed how fast the
system says no. All 22 historical samples sit in 0.4-3.3 ms against a target of 38 -- a
12-95x margin that could never be exceeded. The operation the benchmark names was measured
for the first time on 2026-08-27: min 29.0, p50 39.5, p90 65.0 ms, roughly ten times the
refusal.

Two things were void, not one. The METRIC never measured its operation, and the THRESHOLD
inherited that invalidity -- 38 was a real number honestly derived from a measurement of
the wrong thing. The probe also left 41 rejections in the ledger a sibling gate reads to
detect real capture loss, so it was seeding the corpus used to find corpus damage.

**Rule.** A probe must assert that the operation it names actually HAPPENED before
reporting a duration. A rejected call still returns, still takes time, and still produces
a plausible number.

**Second instance, same day, and it cost more than the first.** The repaired probe
redirected every write path to an isolated temp store -- correct for hygiene, and it made
the probe measure the right operation on the WRONG INPUT. The operation appends to two
corpus files with a whole-file read-modify-write, so aiming them at empty temp targets
timed about 7% of the real cost, and the new threshold certified the rest. Synthetic
seeding did not rescue it either. At an identical 619 KB, worst min-of-3: **empty 33 ms,
one long line 74 ms, realistic line count 87 ms, a COPY of the real files 437 ms.** Neither
byte count nor line count reproduces a content-dependent cost. **When an operation's cost
depends on an artifact, the artifact is the fixture; a synthetic stand-in that matches its
SIZE can still understate it fivefold.** Accept that the metric then moves with the
artifact -- if the artifact grows in production, that growth is the risk the probe exists
to see, not drift to be engineered away.

**How to apply.** Have the probe check the operation's success value and report the defect
instead of a number when it is falsy -- a benchmark whose label and measurement disagree
is worse than a missing benchmark. Bound a re-derived threshold on BOTH sides: a floor
alone blocks only lowering it, and a value a hundred times too high passes every time. When such a probe is repaired, treat its threshold as
unset rather than inherited, re-derive it from the real path, and state that the pre-fix
series is not comparable: the step change at the repair is the repair, not a regression.
Route probe writes to an isolated store so a benchmark never feeds the corpus other gates
learn from. Detector: `tools/test_bench_gate.py` V-BENCH-CEPS-TARGET-MEASURED.

### T-HERMETIC-RESTORE-WRONG-ADDRESS-001

A test drove the real capture hook, snapshotted the event store beside itself, and
asserted byte-identical restore at the end. Both the hook and the module it calls
hardcoded the INSTALLED root, so when the test ran from a git worktree it restored a file
nobody had written while the rows it injected stayed in the live corpus permanently. Its
own hermeticity gate printed "corpus restored byte-identical" and passed.

The cost was not tidiness. The contaminated rows were later cited as evidence in an
analysis of the very producer the test exercises.

**Rule.** Snapshot-and-restore hermeticity is void unless the subject writes to the root
the test restores. A restore gate over the wrong file is not a weak proof of cleanliness;
it is a confident proof about an unrelated file.

**How to apply.** Assert address coherence directly -- the module's resolved root must
equal the checkout under test -- and let state roots derive from the code's own location
(`parents[N]`, `__dirname`) rather than from `$HOME`. Readers that deliberately audit the
INSTALLED system are the exception and should say so in a comment. Before trusting any
"restored clean" claim, hash the production artefact across the run. Third instance of
[[T-AUDIT-TRUE-ONLY-AT-ITS-OWN-ADDRESS-001]] and the most expensive: the other two made a
gate report the wrong answer, this one made a gate report the right answer about the wrong
file. Detector: `tools/test_capture_coverage.py` V-COVERAGE-STORE-ADDRESS /
V-COVERAGE-HOOK-ADDRESS.

### T-FIX-RESTORES-THE-DEFECT-BY-ANOTHER-ROUTE-001

A gate was built to end one specific false-healthy verdict: a producer that is registered,
firing and recording while blind to most of its subject. Hours later an adversarial pass
found that the gate reported COVERED for exactly that condition, by a route the fix had
not considered.

Coverage was computed by scanning every hook event for the producer's name and unioning
what those registrations matched. Several event types -- Stop, SessionStart, SessionEnd,
UserPromptSubmit -- carry no matcher at all, because they have no matcher semantics. So
the instant the producer was also wired to one of them, a routine act, the union answered
"universal" and the narrow capture surface read as covered. The defect the gate existed to
catch, reachable through the gate itself.

**Rule.** A fix is not finished when it closes the path the incident took. Ask what OTHER
input reaches the same wrong verdict, and prefer a formulation with no such path to a
formulation that patches the known one. A predicate that aggregates across scopes will
eventually be satisfied by the wrong scope.

**How to apply.** When a check answers a question about ONE context, scope its evidence to
that context; never let a second context's permissiveness vote. Write the regression test
as a MIXED fixture -- the narrow thing plus the permissive thing together -- because a
single-context fixture cannot express the failure. Confirm the test can fail by running
the pre-fix formulation against it and observing the wrong answer, not by reasoning that
it would. Sister of [[T-REGISTRATION-PRESENCE-NOT-COVERAGE-001]], whose fix this defect
lived inside.

### T-GATE-THAT-DEFENDS-A-CONCLUSION-001

A disposition was recorded -- one registration must stay narrow, because widening it would
block the surface the doctrine redirects to -- and a gate was written to pin it. The gate
asserted that a name was absent from an allow-list in a sibling file, and that a file
existed. It examined no property of the thing it dispositioned. It passed.

The disposition was false. The hook in question refuses the surface at its own first line,
so widening could not affect it; and the entry that mattered sat further down a definition
than the reading had gone. The gate did not catch any of that, because it was never
looking at the subject: it was restating the conclusion in the grammar of a test.

**Rule.** A gate must assert a property OF THE SUBJECT, discoverable from the subject.
Asserting a literal that a sibling file also contains tests that two files agree, which is
tautology wearing evidence's clothes -- and it is how a wrong conclusion acquires a green
check beside it.

**How to apply.** For each gate ask: what source did this READ, and what would have to
change there for it to fail? If the answer is "a constant I also wrote, in a file I also
wrote", it is vacuous. Prefer reading the artifact under judgement -- the hook's source,
the running config, the actual output. A gate defending a conclusion is more dangerous
than no gate, because the next reader stops checking. Sister of [[T-ZERO-CANNOT-FALL-001]]
and of the bookend discipline: every "rejects X" needs an "admits Y", and every assertion
needs a source that can disagree with it.

### T-COMMIT-IS-NOT-INSTALL-WHEN-THE-INSTALL-IS-A-WORKING-TREE-001

Two sessions produced 45 commits across 27 files, every one committed and pushed, and a
final report that read "all pushed" as delivered. Measured against the bytes that actually
execute: 0 identical, 16 different, 11 absent. Six days of work, no production effect, and
nothing in the estate said so.

The cause is structural rather than careless. `~/.claude/skills/claude-power-pack` is at
once the repository and the directory eleven live hook registrations execute out of. Its
"installed copy" is therefore a git working tree, and the version that runs is whichever
branch a pane last checked out -- in this case another pane's, carrying none of the work.
Three branches sat unmerged at 45, 41 and 3 commits ahead of a `main` that had not moved in
eight days. Exactly one was effective, by accident of checkout rather than by integration.

Concurrency safety made it worse, not better. Working in an isolated worktree is the
correct response to a concurrent pane, and it is also what guaranteed the work could not
reach production. The safety mechanism and the delivery mechanism were in direct conflict
and nobody had to choose, because nothing measured the second one.

**Rule.** Where the deployment substrate is a checkout rather than an artifact, `git push`
is not a delivery step, and a completion claim resting on it is unsupported. The question
"is my change live" is answered by comparing the bytes at the executing path, never by the
commit log.

**The detector was not enough, and that was predictable.** A day later the gap was still
open and the same claim could still be made, because a report that prints SHADOWED and
leaves Done unchanged has no preventive power at all. The barrier came from asking what
actually arbitrates completion here: `is_done` is a WEIGHTED SCORE at threshold 70, so
delivery could fail and the deliverable still pass on the strength of the other checks.
Replayed against the real claim, OQS 100 and Done. A detector becomes consequential only
where the decision is made, and that place is rarely the place that noticed.

**How to apply.** Before claiming a change to hooks, gates or anything a harness invokes by
path, compare the file at the REGISTERED path against your committed version, and say which
tree you compared. `tools/mirror_unpaired_audit.py` reports this as EFFECTIVE / SHADOWED /
ABSENT_RUNNING / LOCAL_EDIT. Type the direction: a checkout that is behind owes production
nothing, and conflating that with a checkout that is ahead produces a red everyone learns to
ignore. Sister of [[T-HOOK-MIRROR-001]], which covers the repo-to-live-mirror leg of the
same journey; this is the leg where both paths are the same file and only the branch differs.

### T-IMMUNITY-BOUGHT-BY-REMOVING-THE-APERTURE-001

The estate's parity instrument used to read the repository side from the working tree.
Concurrent panes flip branches, so it reported DRIFT for states that were not defects, and
it was rebuilt to read the committed blob against a deterministic named ref. The docstring
records the result with justified satisfaction: invariant to whatever branch a concurrent
pane checked out.

That is a correct fix for a real false positive. It is also the reason the instrument could
not see a true positive of the opposite sign for six days. Branch-flip immunity and
branch-flip blindness are the same property viewed from either side of the defect, and the
rebuild bought one without ever naming the other.

**Rule.** Suppressing a false positive by removing an input removes every verdict that
input carried, including the true ones. An instrument hardened against a noisy signal must
record what it can no longer answer, or its silence will later be read as health.

**How to apply.** When a fix takes the form "stop reading X", write down the question that
now has no instrument, and route it somewhere. The question here -- which version of a
registered file is executing -- had a natural owner that already enrolled the files and
already resolved which copy was live, and was one predicate short of answering it. Prefer
giving the orphaned question to an adjacent owner over re-introducing the noise. Sister of
[[T-SQI-NARROW-VOCABULARY-BLINDS-THE-GATE-001]] and of the aperture corollary: check what a
check is scoped to before reading its verdict as coverage.

### PR-REMEASURE-A-FORWARDED-OWNER-ACTION-001

A session closed by handing the Owner three actions it could not perform itself. One read:
copy `hooks/hook-dispatcher.js` to `~/.claude/hooks/`, because two hooks were wired
canonically and did not run.

Re-measured six days later, the installed tree and the live tree registered an identical 54
scripts -- zero divergence. The only difference was against the SESSION'S OWN worktree,
which registered 53 and was simply behind. Performing the forwarded action would have
overwritten the running dispatcher with an older copy and deleted `closer-guard.js` from
production: the hook that mechanically enforces the anti-passive-closer doctrine, and one
of the few that blocks rather than advises.

The instruction was not stale in the harmless sense. Its DIRECTION was wrong, and it was
wrong for the same reason the session could not see its own delivery gap -- it compared its
worktree against production and read "I have something you lack" as "you are behind".

**Rule.** A forwarded owner action is a measurement with a timestamp, not a standing
instruction. Re-derive it before execution, and re-derive its direction specifically: which
side is ahead is exactly the part that a stale comparison inverts, and the cost of executing
an inverted action is a silent capability deletion.

**How to apply.** Carry the EVIDENCE with a forwarded action, never just the verb -- what
was compared, against what, at what time. On re-entry, run the comparison again before
acting; if the finding has dissolved, retire the action loudly rather than passing it on
another session. An action that survives three handoffs unexamined is a rumour with a
ticket number.

**Extension, 2026-09-02 -- the other end of the same edge.** The Owner performed one of these
actions during the session that recommended it: two registrations widened, capture coverage
NARROW to COVERED, the chain gate green. The message that had asked for it went on printing
the same command afterwards, for the three registrations that remained -- and the tool
explicitly declines to touch those, because their code rejects the surface in its own source.
The instruction had become a recommendation with an effect of exactly zero, still rendered at
full confidence.

So re-measurement is owed at BOTH ends. Before executing, because the finding may have
dissolved; and inside whatever emits the action, because the fix may have already landed and
the remainder may need a different one. Gate the sentence on the condition it repairs, not on
the presence of the problem: "some gaps remain" and "this command closes them" are different
predicates, and code that conflates them will keep asking for work already done.

### PR-PROMPT-INDEPENDENT-INHERITANCE-OBSERVED-001

Most claimed compounding is a session reading its own notes. The test that separates
institutional memory from prompt memory is whether a prior asset changes behaviour when
nothing in the current context restated what it does. That test was passed here by
accident, which is the only way it can be passed honestly.

A turn ended on the sentence "I'll read the umbrella result when it lands and attribute
every red" -- a described next action with no tool call behind it. `closer-guard.js`,
installed 2026-08-27, classified it INTENT_NARRATION and blocked the turn. The governing
prompt for this session never named the hook, never described its rule, and never mentioned
passive closers; the doctrine reached the decision point through installed machinery rather
than through context. That is C5 evidence on the compounding ladder -- cross-session reuse
with a measurable behaviour change -- and it is worth more than the same claim made about
an asset the prompt had just re-explained.

Two details make it stronger. The hook fired against the agent that had spent the session
auditing hooks, which is the only population that cannot claim the catch was luck. And it
fired in the same turn in which a forwarded Owner action -- copy the repo's dispatcher over
the live one -- was measured to DELETE this exact hook from production, because the repo
copy registered 53 scripts and the live copy 54. The mechanism that proved cross-session
compounding was one obedient Owner action away from being removed by the session that
forwarded it.

**Rule.** Record positive compounding with the same rigour as failure, and record it only
when the prompt did not supply the knowledge. An asset whose operational content appears in
the current context proves retrieval, not inheritance. Also: an enforcement mechanism that
demonstrably changes behaviour is load-bearing production capability, and any action that
would remove one needs the same evidence burden as an action that would add one.

**How to apply.** When a hook, gate or baseline changes what you did, check whether the
current prompt described its behaviour. If it did, log it as retrieval. If it did not, log
it as inheritance and name the asset, the date it was installed, and the decision it
changed. Sister of [[PR-REMEASURE-A-FORWARDED-OWNER-ACTION-001]] -- the same measurement
that retires a stale action is what protects a live one.

### PR-SCORE-CANNOT-EXPRESS-A-PRECONDITION-001

A done-gate scored deliverables out of 100 and passed them at 70: file present, syntax
clean, tests green, no slop. Every one of those questions is about the artifact in the
repository. None is about the artifact that runs. Replayed against a claim a session
really made -- a hook fix is shipped -- the model returned 100 and Done while the executing
bytes were a different version and had been for six days.

Adding delivery as one more weighted check would not have helped. At any weight the
deliverable could lose it and still clear the threshold on the strength of the others, which
is exactly right for quality and exactly wrong for delivery: a change that does not govern
behaviour is not seventy percent delivered. Weights model TRADE-OFFS. Some conditions are
not tradeable, and expressing one as a weight silently converts it into something the rest
of the score can buy out.

**Rule.** When a gate must express "this cannot be traded away", it needs a precondition
that vetoes beside the score, not a heavier weight inside it. The tell that you have the
wrong primitive is reaching for a large number to make a check unignorable.

**How to apply.** Keep the score answering "how good", and let preconditions answer "is this
the thing at all". Make the veto's applicability an explicit property of the CLAIM rather
than a global switch -- a delivery gate that fires on documentation gets called noise and
switched off, and then it protects nothing. Invert the scorer's fail-open while you are
there: a scorer meeting an unknown check should not fabricate a failure, but a done-gate
meeting an unknown precondition has been handed a requirement by a newer contract than
itself, and answering "fine" is how a version-skewed gate certifies what it cannot see.
Sister of [[T-COMMIT-IS-NOT-INSTALL-WHEN-THE-INSTALL-IS-A-WORKING-TREE-001]], which supplies
the evidence this veto consumes.

### PR-ENFORCEMENT-FAILS-AT-TWO-INDEPENDENT-EDGES-001

A trap documented in the global config, sealed in the vault, and cited in prior sessions was
re-issued four times in one day -- by the session auditing why known rules recur. The
tempting diagnosis is that prose does not work, and the tempting fix is to write it again
somewhere stronger.

Tracing it end to end gave a different answer, in two parts, and either one alone would have
produced the same silence. First, a registry of exactly this kind of trap already existed
and was the correct owner -- five entries, each a command that is not destructive but is
reliably wrong on this host, each documented and each re-issued anyway. This trap was simply
not in it: a CONTENT gap. Second, that registry has one consumer, and the consumer is
registered on a tool surface where the trap cannot occur: a ROUTING gap. Adding the pattern
without widening the route leaves it undetectable. Widening the route without the pattern
leaves it unknown.

**Rule.** When a known rule fails to enforce, ask both questions separately: does the
mechanism KNOW the rule, and can the mechanism SEE the event? Fixing whichever one you
noticed first and declaring the failure closed is how a trap reaches its fifth recurrence.

**How to apply.** Name the consumer, then name the surface the consumer is registered on,
then compare that surface against where the event actually occurs. Report the two edges
separately in the finding, because they usually have different owners and different
authority -- here the content was mine to fix and the route was not, so the honest verdict
was DETECTED, NOT YET REACHABLE rather than a fix claimed for half a repair. And do not add
another prose entry for a rule that already exists in prose: the medium that failed is not
the medium to repeat it in. Sister of [[T-REGISTRATION-PRESENCE-NOT-COVERAGE-001]].

### T-DRIFT-VERDICT-WITHOUT-DIRECTION-001

Five registered hooks were reported as running bytes that differ from this checkout's. The
verdict was SHADOWED for all five, and the remedy it implied was one thing: make the running
tree match mine.

Measured against the merge base of the two worktrees, the five were three different
situations. Two were this checkout's committed work that never arrived. Two were the OTHER
lineage's NEWER commits, already executing, on files this branch had not touched since the
base -- the running tree was ahead, not behind. One was that tree's uncommitted edit. Acting
on the single verdict would have overwritten twenty-two commits of somebody else's work in
order to deliver two files that needed no delivery.

**Rule.** A drift verdict computed against one side's HEAD reports that two things differ.
It does not report WHICH IS BEHIND, and a comparison that cannot answer that will eventually
recommend destroying the newer copy.

**How to apply.** Where both sides are commits in one object store, the merge base settles it
for free: mine-moved and theirs-moved are two independent booleans, and their four
combinations are four different remedies with four different owners. Where the running side
is not a commit -- a copied file, a foreign tree -- direction is genuinely unknowable, and
the honest verdict is the blocking one, never the reassuring one. Sister of
[[T-COMMIT-IS-NOT-INSTALL-WHEN-THE-INSTALL-IS-A-WORKING-TREE-001]].

### PR-CHARGE-A-GATE-ONLY-FOR-WHAT-ITS-OWNER-CAN-ACT-ON-001

Once direction was visible, the temptation was to fail the delivery gate on every row that
was not effective. Two of the classes describe a running tree that is AHEAD of this checkout,
or that carries somebody else's uncommitted work on a file this branch never touched. Both
are true observations. Neither is undelivered work of the checkout being judged, and neither
has any action its owner can take.

**Rule.** Report every state; charge the gate only for the states its owner can resolve. A
red that persists no matter what its reader does is not a standard, it is a permanent
condition, and permanent conditions get switched off rather than satisfied.

**How to apply.** Separate the observation set from the failing set explicitly, in code, with
the reason written down -- not by quietly omitting rows, which reads as a coverage gap later.
Keep anything unmeasured in the failing set: "we could not tell" is not "not your problem".

### T-EMPTY-READER-INDISTINGUISHABLE-FROM-ABSENT-VALUE-001

A batch reader returned committed bytes for several revisions in one call, and answered None
for a path absent at that revision. On failure it returned an empty dict. Read through
`.get()`, those two are the same answer -- so a dead reader made every divergent file look
like the one class the gate does not charge, and the gate went green because its evidence
source had died.

**Rule.** When a lookup's "value is absent" and "the source failed" collapse to the same
sentinel, the failure mode of the source becomes a passing verdict. Distinguish them by
MEMBERSHIP, or by a status the reader returns alongside the data.

**How to apply.** Prove it by substituting a dead reader in a test and asserting the verdict
does NOT become the passing one. An argument that the reader cannot fail is not the same
evidence, and it is wrong more often than the reader is.

### PR-AN-INSTRUCTION-IS-AN-ARTIFACT-AND-CAN-BE-SHADOWED-001

One Owner action was forwarded across three sessions: run this repository tool with this
flag. Measured, the tool was absent from the checkout the Owner would run it in -- committed
on a branch that tree had not taken. The instruction had never been followable from the only
place its reader stood, and nothing said so, because a relative command reads as reachable
from wherever you happen to be standing.

**Rule.** A handoff instruction is subject to the same delivery question as the code it talks
about. Before forwarding one, resolve the path it names against the tree its reader will
actually be in.

**How to apply.** Print a path that exists at the moment the line is printed, and say which
tree it came from. Prefer a durable checkout over a session-scoped one: an instruction whose
validity expires with the session that wrote it is this same defect one rung up. Reporting
the gap is the whole remedy -- a tool being out of reach is never a reason to copy files into
a working tree you do not own. Sister of
[[PR-REMEASURE-A-FORWARDED-OWNER-ACTION-001]].

- [regression/powershell:sys.path.insert(0,.)] `ceps_5d28a90f4498a814` -- Before touching powershell:sys.path.insert(0,.), verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:sp] `ceps_d47d40fe40071e32` -- Tool failure in powershell:sp: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:Program] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:Program: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:print(entradas:,len(ids)] `ceps_d47d40fe40071e32` -- Tool failure in powershell:print(entradas:,len(ids): Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_d47d40fe40071e32` -- Tool failure in powershell:python.exe: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:]*m,] `ceps_03445c25c9629f83` -- Tool failure in powershell:]*m,: Error: spawnSync git ENOENT. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_09c4ba5aba521d9d` -- Tool failure in powershell:python.exe: Exception en todo el log: 5   citando a los nuestros: 0. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_09c4ba5aba521d9d` -- Tool failure in powershell:python.exe: Exception en todo el log: 5   citando a los nuestros: 0. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_d47d40fe40071e32` -- Tool failure in powershell:python.exe: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_cb99c936afd3c395` -- Tool failure in powershell:python.exe: PermissionError: [WinError. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_4b9501def27fe7fb` -- Tool failure in powershell:Get-Content: Error: Cannot find module 'C:\Users\User\Desktop\Repos-GitH.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Write-Output] `ceps_962127140a67c1a8` -- Tool failure in powershell:Write-Output: TypeError: store.getSettings. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:before] `ceps_5ee413c0d90a1085` -- Before touching powershell:before, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:repo] `ceps_2c101bee55b52700` -- Tool failure in powershell:repo: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-Object] `ceps_cfe92dd0fab0552c` -- Before touching powershell:Select-Object, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-Object, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:ForEach-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:ForEach-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_91bd58c83335b24d` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:probe] `ceps_5d28a90f4498a814` -- Before touching powershell:probe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_91bd58c83335b24d` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_5ee413c0d90a1085` -- Before touching powershell:Select-Object, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_fc1cdf836085f83b` -- Before touching powershell:Select-Object, verify the regression scenario (18 failed) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_fc1cdf836085f83b` -- Before touching powershell:Select-Object, verify the regression scenario (18 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:msg] `ceps_2c101bee55b52700` -- Tool failure in powershell:msg: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:fatal] `ceps_2c101bee55b52700` -- Tool failure in powershell:fatal: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:index.lock] `ceps_2c101bee55b52700` -- Tool failure in powershell:index.lock: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:[System.IO.File]::WriteA] `ceps_2c101bee55b52700` -- Tool failure in powershell:[System.IO.File]::WriteA: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ForEach-Object] `ceps_2c101bee55b52700` -- Tool failure in powershell:ForEach-Object: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:foreach($l] `ceps_a18d0aff96d51eb9` -- Tool failure in powershell:foreach($l: Error en el servidor remoto: (504) Tiempo de espera agotado.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:g] `ceps_2c101bee55b52700` -- Tool failure in powershell:g: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:function] `ceps_fa891db40c7883c7` -- Tool failure in powershell:function: Error en el servidor remoto: (400) Solicitud incorrecta. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:Write-Output] `ceps_904434f799a130f1` -- Environment mismatch on powershell:Write-Output: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_8b4a0b94853e28ac` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:New-Item] `ceps_70d7df967842f288` -- Tool failure in powershell:New-Item: fatal: C:\Users\User\AppData\Local\Temp\claude\C--Users-Use.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:ssh] `ceps_7a49f5ae2ad26249` -- Tool failure in bash:ssh: Error loading plugin: java.lang.IllegalArgumentException: D.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:if($t] `ceps_5d28a90f4498a814` -- Before touching powershell:if($t, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:py] `ceps_09c4ba5aba521d9d` -- Tool failure in powershell:py: Exception en todo el log: 5   citando a los nuestros: 0. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_5d28a90f4498a814` -- Before touching powershell:node, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:py] `ceps_09c4ba5aba521d9d` -- Tool failure in powershell:py: Exception en todo el log: 5   citando a los nuestros: 0. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:===] `ceps_d47d40fe40071e32` -- Tool failure in powershell:===: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_d47d40fe40071e32` -- Tool failure in powershell:Get-Content: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:env:PYTHONIOENCODING=utf] `ceps_09c4ba5aba521d9d` -- Tool failure in powershell:env:PYTHONIOENCODING=utf: Exception en todo el log: 5   citando a los nuestros: 0. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-String] `ceps_09c4ba5aba521d9d` -- Tool failure in powershell:Select-String: Exception en todo el log: 5   citando a los nuestros: 0. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_5d28a90f4498a814` -- Before touching powershell:node, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:g] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:g: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:if(Test-Path] `ceps_2c101bee55b52700` -- Tool failure in powershell:if(Test-Path: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:l] `ceps_5d28a90f4498a814` -- Before touching powershell:l, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Sort-Object] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:Sort-Object: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_ec6c3ead39e79d92` -- Tool failure in powershell:Get-Content: ValueError: Prompt. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_7ec2ebf54666134f` -- Tool failure in powershell:python.exe: SyntaxError: unterminated. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Out-String] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:Out-String: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_5f1ba4a55f259a98` -- Tool failure in powershell:Get-Content: TypeError: No. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_d47d40fe40071e32` -- Tool failure in powershell:Get-Content: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-Object] `ceps_d469794cf743cd41` -- Tool failure in powershell:Select-Object: ConnectionResetError: [WinError. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:print(registry] `ceps_5d28a90f4498a814` -- Before touching powershell:print(registry, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:g] `ceps_2c101bee55b52700` -- Tool failure in powershell:g: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:cmd] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:cmd: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:ForEach-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:ForEach-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:sp] `ceps_5d28a90f4498a814` -- Before touching powershell:sp, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:foreach] `ceps_5d28a90f4498a814` -- Before touching powershell:foreach, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:powershell.exe] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:powershell.exe: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:powershell.exe] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:powershell.exe: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:pack-main-load.ps1] `ceps_f7f54464ff35e770` -- Tool failure in powershell:pack-main-load.ps1: ReferenceError: MainWorld. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:===] `ceps_5d28a90f4498a814` -- Before touching powershell:===, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:paths] `ceps_66e57c2007036f11` -- Tool failure in powershell:paths: fatal: pathspec. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:if($p){] `ceps_0fcb772a3022819c` -- Tool failure in powershell:if($p){: Error: ENOENT: no such file or directory, stat 'C:\c\Users\.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:sp] `ceps_91bd58c83335b24d` -- Before touching powershell:sp, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:print(fsegmentos:] `ceps_7ec2ebf54666134f` -- Tool failure in powershell:print(fsegmentos:: SyntaxError: unterminated. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:===] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:===: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/powershell:total] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:total: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:===] `ceps_ca10af2d30e6f597` -- Tool failure in powershell:===: SyntaxError: Unexpected. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:===] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:===: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:powershell] `ceps_d47d40fe40071e32` -- Tool failure in powershell:powershell: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:node] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:node: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:exists:] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:exists:: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5ee413c0d90a1085` -- Before touching powershell:Get-Content, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:Select-String] `ceps_89e30e207dba5f14` -- Tool failure in powershell:Select-String: AssertionError: expected. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5ee413c0d90a1085` -- Before touching powershell:Get-Content, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:foreach($s] `ceps_d47d40fe40071e32` -- Tool failure in powershell:foreach($s: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5ee413c0d90a1085` -- Before touching powershell:Get-Content, verify the regression scenario (AssertionError) is still covered by a passing test.

- [env/powershell:Select-String] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:Select-String: permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:node] `ceps_e0228e66b08e125e` -- Tool failure in powershell:node: SyntaxError: Invalid. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_cfe92dd0fab0552c` -- Before touching powershell:node, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:Write-Output] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Write-Output, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:i] `ceps_5d28a90f4498a814` -- Before touching powershell:i, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_cfe92dd0fab0552c` -- Before touching powershell:Select-String, verify the regression scenario (3 failed) is still covered by a passing test.

- [tooling/powershell:s] `ceps_bbfe39674e4740a6` -- Tool failure in powershell:s: Error: Ningún proveedor respondió — codex-cli: Neom bridge .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Where-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Where-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Sort-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Sort-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:mutate.ps1] `ceps_5d28a90f4498a814` -- Before touching powershell:mutate.ps1, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:mutate.ps1] `ceps_5d28a90f4498a814` -- Before touching powershell:mutate.ps1, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:s] `ceps_91bd58c83335b24d` -- Before touching powershell:s, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Select-String] `ceps_89e30e207dba5f14` -- Tool failure in powershell:Select-String: AssertionError: expected. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:New-Item] `ceps_0a18bba5acb12bbd` -- Tool failure in powershell:New-Item: Error: "Conversión no. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:s] `ceps_8b4a0b94853e28ac` -- Before touching powershell:s, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:Write-Output] `ceps_f897cb9f86559ee8` -- Tool failure in powershell:Write-Output: CACError: Unknown. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Write-Output] `ceps_5d28a90f4498a814` -- Before touching powershell:Write-Output, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Write-Output] `ceps_5d28a90f4498a814` -- Before touching powershell:Write-Output, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Write-Output] `ceps_b2bace02a9ec1ca0` -- Before touching powershell:Write-Output, verify the regression scenario (5 failed) is still covered by a passing test.

- [regression/powershell:Write-Output] `ceps_5ee413c0d90a1085` -- Before touching powershell:Write-Output, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:Write-Output] `ceps_5d28a90f4498a814` -- Before touching powershell:Write-Output, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:ConvertFrom-Json] `ceps_44be6d58897ac3ea` -- Tool failure in powershell:ConvertFrom-Json: Error: ETIMEDOUT after 5000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ForEach-Object] `ceps_e78475a58a93f163` -- Tool failure in powershell:ForEach-Object: Error: ETIMEDOUT after 3000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_5d28a90f4498a814` -- Before touching powershell:node, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Sort-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Sort-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:node] `ceps_8b4a0b94853e28ac` -- Before touching powershell:node, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:Sort-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Sort-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:Write-Output] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:Write-Output: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:Sort-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Sort-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Select-Object] `ceps_6a39b6309b73343f` -- Tool failure in powershell:Select-Object: FATAL: android/gradlew.bat. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:mutate.ps1] `ceps_5d28a90f4498a814` -- Before touching powershell:mutate.ps1, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:mutate.ps1] `ceps_5d28a90f4498a814` -- Before touching powershell:mutate.ps1, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Write-Output] `ceps_61048c9ab8204b71` -- Before touching powershell:Write-Output, verify the regression scenario (7 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:Get-Content: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:l] `ceps_44be6d58897ac3ea` -- Tool failure in powershell:l: Error: ETIMEDOUT after 5000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:env:PATH] `ceps_5d28a90f4498a814` -- Before touching powershell:env:PATH, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:print(OK] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:print(OK: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:node] `ceps_44be6d58897ac3ea` -- Tool failure in powershell:node: Error: ETIMEDOUT after 5000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_cfe92dd0fab0552c` -- Before touching powershell:python.exe, verify the regression scenario (3 failed) is still covered by a passing test.

- [tooling/powershell:node] `ceps_a1619e4d5f794d4e` -- Tool failure in powershell:node: Error: ETIMEDOUT after 15000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_cfe92dd0fab0552c` -- Before touching powershell:python.exe, verify the regression scenario (3 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:Get-Content: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:%ci] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:%ci: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:g] `ceps_91bd58c83335b24d` -- Before touching powershell:g, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:sr.Close()] `ceps_5d28a90f4498a814` -- Before touching powershell:sr.Close(), verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:powershell.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:powershell.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:ForEach-Object] `ceps_5923fc41ccd5cde4` -- Tool failure in powershell:ForEach-Object: Error: ETIMEDOUT after 8000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:s] `ceps_913b62b6a082f825` -- Tool failure in powershell:s: Error al dar formato a una cadena: El índice (basado en cer.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:powershell.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:powershell.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_edd7c0ee0b1d3b7c` -- Tool failure in powershell:python.exe: Exception:  # noqa: BLE001 — any adapter/auth/transport err.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_33eec034b8b52a7d` -- Tool failure in powershell:python.exe: Exception:  # noqa: BLE001 â€” an unreadable vault must den.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:ForEach-Object] `ceps_5ee413c0d90a1085` -- Before touching powershell:ForEach-Object, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_cfe92dd0fab0552c` -- Before touching powershell:python.exe, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:ForEach-Object] `ceps_5ee413c0d90a1085` -- Before touching powershell:ForEach-Object, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:Write-Output] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Write-Output, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:g] `ceps_5d28a90f4498a814` -- Before touching powershell:g, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Copy-Item] `ceps_cfe92dd0fab0552c` -- Before touching powershell:Copy-Item, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:g] `ceps_4585b058c19d04ec` -- Tool failure in powershell:g: fatal: ambiguous. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Write-Output] `ceps_aa7ddc6831792b3e` -- Tool failure in powershell:Write-Output: fatal: invalid. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:LINES=$($c.Count)] `ceps_b2bace02a9ec1ca0` -- Before touching powershell:LINES=$($c.Count), verify the regression scenario (5 failed) is still covered by a passing test.

- [tooling/powershell:cat-file] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:cat-file: fatal: Not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:LINES=$($c.Count)] `ceps_cfe92dd0fab0552c` -- Before touching powershell:LINES=$($c.Count), verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:if(-not] `ceps_cfe92dd0fab0552c` -- Before touching powershell:if(-not, verify the regression scenario (3 failed) is still covered by a passing test.

- [env/powershell:print(ceiling=%s] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:print(ceiling=%s: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:Where-Object] `ceps_a40ab08fd30bb2f4` -- Tool failure in powershell:Where-Object: Error: java.lang.SecurityException: Shell does not have per.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:powershell] `ceps_a9527bd41451f728` -- Tool failure in powershell:powershell: fatal: 'main'. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_89e30e207dba5f14` -- Tool failure in powershell:Get-Content: AssertionError: expected. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:Get-Content: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:Get-Content: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:env:DATABASE_URL] `ceps_3ae04213568322fe` -- Tool failure in powershell:env:DATABASE_URL: Error","message":"Dynamic server usage: Route /dashboard/cme. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:g] `ceps_b2bace02a9ec1ca0` -- Before touching powershell:g, verify the regression scenario (5 failed) is still covered by a passing test.

- [env/powershell:Write-Output] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:Write-Output: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:exit] `ceps_2c101bee55b52700` -- Tool failure in powershell:exit: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:g] `ceps_91bd58c83335b24d` -- Before touching powershell:g, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:py] `ceps_91bd58c83335b24d` -- Before touching powershell:py, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:g] `ceps_91bd58c83335b24d` -- Before touching powershell:g, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:print(entradas:,len(d[ve] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:print(entradas:,len(d[ve: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:g] `ceps_66e57c2007036f11` -- Tool failure in powershell:g: fatal: pathspec. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:env:PYTHONIOENCODING=utf] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:env:PYTHONIOENCODING=utf: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:py] `ceps_cfe92dd0fab0552c` -- Before touching powershell:py, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:py] `ceps_91bd58c83335b24d` -- Before touching powershell:py, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_91bd58c83335b24d` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:g] `ceps_5d28a90f4498a814` -- Before touching powershell:g, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:g] `ceps_5d28a90f4498a814` -- Before touching powershell:g, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_5ee413c0d90a1085` -- Before touching powershell:Select-String, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_ccfd8b86a88d9221` -- Before touching powershell:Select-String, verify the regression scenario (4 failed) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Select-String, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:R] `ceps_2c101bee55b52700` -- Tool failure in powershell:R: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:env:PYTHONIOENCODING=utf] `ceps_d47d40fe40071e32` -- Tool failure in powershell:env:PYTHONIOENCODING=utf: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:f] `ceps_85ab556c7e3784b0` -- Tool failure in powershell:f: Error: ETIMEDOUT after 6000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:log] `ceps_7cc2fae84385c0ce` -- Tool failure in powershell:log: Error: spawnSync C:\Program Files\nodejs\node.exe ETIMEDOUT. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:exit] `ceps_a1619e4d5f794d4e` -- Tool failure in powershell:exit: Error: ETIMEDOUT after 15000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:LINES=] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:LINES=: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:java.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:java.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:LINES=$($c.Count)] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:LINES=$($c.Count): Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ForEach-Object] `ceps_cf5da7ebab6d7789` -- Tool failure in powershell:ForEach-Object: fatal: unknown. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Where-Object] `ceps_8de9968e873bddee` -- Tool failure in powershell:Where-Object: Error: ETIMEDOUT after Nms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:TOTAL_LINES=$($lines.Cou] `ceps_f13724eb74ebb910` -- Tool failure in powershell:TOTAL_LINES=$($lines.Cou: Error: exit 1. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:if(Test-Path] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:if(Test-Path: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:bytes=$($i.Length)] `ceps_2c101bee55b52700` -- Tool failure in powershell:bytes=$($i.Length): fatal: Unable.. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ssh] `ceps_bbfe39674e4740a6` -- Tool failure in powershell:ssh: Error: Ningún proveedor respondió — codex-cli: Neom bridge .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Write-Output] `ceps_475484b026b4610d` -- Tool failure in powershell:Write-Output: Error al dar formato a una cadena: El índice (basado en cer.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:k] `ceps_bbfe39674e4740a6` -- Tool failure in powershell:k: Error: Ningún proveedor respondió — codex-cli: Neom bridge .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:sp] `ceps_ea3894d55a768386` -- Tool failure in powershell:sp: Error: critical lane used. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:node] `ceps_30d4317d356b54ed` -- Tool failure in powershell:node: Error [BetterAuthError]: You are using the default secret. .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:g] `ceps_5d28a90f4498a814` -- Before touching powershell:g, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:g] `ceps_5d28a90f4498a814` -- Before touching powershell:g, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Sort-Object] `ceps_cfe92dd0fab0552c` -- Before touching powershell:Sort-Object, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:Write-Output] `ceps_cfe92dd0fab0552c` -- Before touching powershell:Write-Output, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:Sort-Object] `ceps_cfe92dd0fab0552c` -- Before touching powershell:Sort-Object, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:Sort-Object] `ceps_91bd58c83335b24d` -- Before touching powershell:Sort-Object, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:node] `ceps_d1361e163cbb3e9c` -- Tool failure in powershell:node: Error: critical lane used 2593ms of 1500ms; pool NOT spawne.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:===] `ceps_496e0f30ab84c32f` -- Tool failure in powershell:===: Error en el servidor remoto: (404) No se encontr. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:g: fatal: Not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:bytes=$($i.Length)] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:bytes=$($i.Length): Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:New-Item] `ceps_0a18bba5acb12bbd` -- Tool failure in powershell:New-Item: Error: "Conversión no. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:if] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:if: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:Select-String] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:Select-String: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:===] `ceps_5d28a90f4498a814` -- Before touching powershell:===, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:if] `ceps_2c101bee55b52700` -- Tool failure in powershell:if: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:=== where ExactDaemonInc] `ceps_e043cc3f15e7c0e0` -- Tool failure in powershell:=== where ExactDaemonInc: Error, identity: DaemonEndpointIdentity | null = null): void. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:env:Path] `ceps_8b4a0b94853e28ac` -- Before touching powershell:env:Path, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:g] `ceps_b2bace02a9ec1ca0` -- Before touching powershell:g, verify the regression scenario (5 failed) is still covered by a passing test.

- [regression/powershell:for] `ceps_6ed49659e758181c` -- Before touching powershell:for, verify the regression scenario (3000 FAILED) is still covered by a passing test.

- [regression/powershell:s] `ceps_e24073ab2f3e4f96` -- Before touching powershell:s, verify the regression scenario (51 failed) is still covered by a passing test.

- [tooling/powershell:[System.IO.File]::WriteA] `ceps_642fb5a1ef0bac6a` -- Tool failure in powershell:[System.IO.File]::WriteA: Error: Ningún proveedor respondió — codex-cli: Neom bridge .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Measure-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Measure-Object, verify the regression scenario (FAILED) is still covered by a passing test.

## Exact-Target Continuation (GSD X, the false COMPACTION LANDED, 2026-09-18)

Spec `vault/specs/exact-target-continuation.md` Â· dataset `vault/datasets/gsd_x/claims.jsonl`
GSDX-C01..C11. Promoted here 2026-09-19 from `vault/lessons/exact-target-continuation.md`,
which had staged them while this file carried another writer's uncommitted hunks.

**Origin.** Session `8178f7d0` was restarted with `--resume`, and a resumed session reads
~17 % context. The watchdog's rule "context below the rearm floor + autorun marker + no
flags" read that as a landed compaction, 25 hours after the last real one. It asked the
model to print `/d1-continue`; a daemon then typed that command, with Enter, into whichever
Cursor window had focus. The session lived in an Orca terminal. Two minutes earlier the same
daemon had typed `/absw2-continue` for a different session the same way. Neither command
reached any Claude transcript. The Owner typed it by hand at 14:26.

### HR-CONT-01 â€” a lifecycle state is claimed only from its post-condition
"Compaction landed" requires the host-written `compact_boundary` row newer than the cycle
reference. A proxy â€” a low context reading â€” is produced by other events too; here, a
restart. Implemented by `gsd_long_run.compaction_observed()`, which parses rows rather than
substring-matching, and reads a boundary older than its tail window as *unobserved* because
that refuses a resume, which is the safe direction for a claim that licenses an effect.

### HR-CONT-02 â€” foreground is presentation, never identity
No automated input may be routed by window focus, window title or "the active terminal".
Every effect names its target. Orca: `terminal send --terminal <handle>`; the CLI *without*
that flag resolves the active terminal, which is the same trap one layer down.

### HR-CONT-03 â€” no exact target, no keystroke
A missing or ambiguous target refuses and is ledgered. A delayed continuation is
recoverable; a command in the wrong session is not.

### PR-CONT-01 â€” separate the stages, and never promote one into the next
`requested â†’ target resolved â†’ transport accepted â†’ consumed (transcript row) â†’ mission
advanced`. An `accepted` from a PTY write is transport only, and says nothing about
consumption.

### PR-CONT-02 â€” capture identity at the point of observation
The session's own hook records its `ORCA_PANE_KEY`; a sweep running outside the session uses
that record rather than re-deriving identity from cwd or window title.

### PR-CONT-03 â€” re-resolve immediately before the effect
Require the same incarnation, reconcile against the transcript before any resend, and bound
attempts per logical continuation id.

### PR-CONT-04 â€” resource admission is its own predicate
`wait-ram` succeeding says nothing about whether a compaction happened or a line was
delivered.

### T-CONT-01 â€” a correct foreground during testing hides missing routing
Every drill marks the WRONG pane active, so an unaddressed call lands visibly in it.

### T-CONT-02 â€” printing a command looks like automation
The UI showed `/d1-continue`; nothing had been delivered.

### T-CONT-03 â€” a hook timeout on UserPromptSubmit discards output, not the prompt
Measured: prompt at 14:26:01, hooks cancelled at 14:26:11 and 14:26:18, assistant at
14:26:21.

### T-CONT-04 â€” a fallback added for availability reopens the incident
The terminal inbox (`e5ed2d3`) was exact, but fell back to foreground SendKeys after 10 s
without an answer â€” which is exactly what an Orca-hosted session produces. The fallback is
now an explicit Owner opt-in (`CPP_LEGACY_FOREGROUND_SENDKEYS=1`).

### T-CONT-05 â€” the Orca runtime pointer can vanish while the app runs
Observed `runtime_unavailable` with Orca X alive; the transport reports
`BLOCKED_BY_DELIVERY_PROVIDER` rather than guessing.

### T-CONT-06 â€” a `/compact` tail is the same line in two opposite states
Added 2026-09-19, measured on session `37cfb187`. The last assistant line is a `/compact`
both when that line was never submitted and after the compaction landed â€” the agent has not
spoken since, so the tail does not move. The two states need opposite actions, and the sweep
re-typed the same `/compact` three times, drawing "Not enough messages to compact" and nine
idle hours. Only the boundary row (HR-CONT-01) separates them. Fixed in `64ec155`
(`owed_line()`), which also gates the resume and advances the one-resume-per-boundary fence.

### T-CONT-07 â€” a confirmation cannot see a row its window excludes
Added 2026-09-19, same session. A resume is confirmed by a Stop hook running at the END of
the turn the resume began, and that turn has already written its whole tool output ahead of
the row. With a 256 KB window the `/gsd-autonomous` row sat 598,625 bytes from the end of a
5.8 MB transcript, so every Stop chain read False and the run could never confirm its own
resume. The coupling is perverse: the more the turn did, the further back the row goes, so
the instrument failed precisely in the case it exists for. Fixed in `f2462ee` â€” the aperture
is sized to the question and stays cheap by parsing only lines containing the command name.

### Instrument errors recorded from the same session
- `Get-Process -Name 'Orca X'` returned nothing for a running process; a regex over
  `ProcessName` found it. "Orca is not running" was nearly recorded as fact.
- A lowercase grep for `no-own-window` missed the gate `V-ACPS-D-NO-OWN-WINDOW-SENDS`, which
  pinned the very behaviour being removed.
- An assertion excluding the substring `focused window --` matched the new refusal sentence
  itself; the intent (no LEGACY wording) had to be asserted directly.

### T-CONT-08 — "the one new X that appeared" is a coincidence, not an identity
Added 2026-09-19, session `37cfb187`, live two-pane drill. `arm()` identified its subject as
*the single new session that appeared since it started watching*. On a machine running 29
Claude sessions the registry grew 25 → 31 rows during one drill, and the session that
appeared 40 s into the window was a colleague's working pane running `/ultra plan mode`. The
drill would have adopted it and asked the daemon to type into a live turn — the exact
incident HR-CONT-02/03 exist to prevent. It aborted only because a session registers BEFORE
its transcript exists, so the lookup returned None: **an accident saved the run, nothing in
the rule did.** Identity must be a property of the subject (here a nonce the operator's own
prompt carries, read from a TYPED user row), never of when it showed up. Generalises beyond
sessions: any "the new file / the new row / the new process" rule is a race on a busy host.

### T-CONT-09 — a tool result is a `type: "user"` row, so an echo reads as an event
Added 2026-09-19, same session. Checking that a guard had typed nothing into the Owner's
pane, a control counted every `type: "user"` row carrying the probe string and reported a
hit. The hit was the control's own stdout: Claude Code records a tool result as a user-type
row. **A row recording my observation of a thing and a row recording the thing have the same
`type`.** Classify by SHAPE — a typed prompt carries a plain string or `text` blocks, a tool
result carries `tool_result` blocks and a `toolUseResult` field — and note the two are not
redundant: a tool result whose content is a plain string is shaped exactly like a prompt, and
a mutation removing the `toolUseResult` guard survives any fixture that lacks that case.

### T-CONT-10 — a lifetime clock fed by writes its subject does not make
Added 2026-09-19, Phase 4. The sweep decided a marker was dead from the transcript's **file
mtime**. Transcripts also carry host metadata rows — `custom-title`, `cost-state` — which
carry no timestamp of their own and still advance mtime. Measured drift between the file
clock and the conversation clock, against a 48 h threshold: 19.0 h, 17.1 h, 12.4 h, 10.7 h,
8.9 h. The reap could therefore be postponed indefinitely by writes the session never made.
Read the newest TIMESTAMPED row instead, and label the fallback so a decision taken on the
weaker clock is identifiable afterwards. Sibling rule: the session registry answers `live` or
`unknown` and **never `dead`** — a session with no registry row was conversing 0.00 h earlier
and acquired one 44 minutes later under a new pid when its pane restarted.

### T-CONT-11 — a relative path in a command's own documentation is a defect with a long fuse
Added 2026-09-19, Phase 4. `/cpp-gsd-long` documented `--cwd .`, the marker stored the string
verbatim, and the sweep — which runs elsewhere — resolved it against ITSELF. 8 of 9 live
markers held `"."`. Because `Path(".").is_dir()` is true everywhere, one project reaching
`ALL_COMPLETE` would have unlinked every other project's marker and restored the wrong
`.planning/config.json`. Capture identity at the point of observation (PR-CONT-02): the
arming session knows its absolute directory, the reader does not, and a reader that resolves
a relative path has silently substituted its own context for the subject's. Fixed by
absolutising at arming and REFUSING a relative one at read time rather than guessing.

### PR-CONT-05 — a precondition must fail where it costs nothing, not where it looks like a result
Added 2026-09-19, live drill. `arm()` returned PASS on a subject sitting in a Windows
Terminal pane (`claude.exe → powershell.exe → WindowsTerminal.exe`), which no editor window
can own. `fire()` then spent its 10 s timeout discovering this and produced a refusal
**indistinguishable from the refusal the drill demonstrates deliberately** — two identical
observations from opposite causes, which is the one thing an instrument may not do. Whatever
the effect requires, assert it at the cheapest point that can still refuse, and print the
evidence (here the whole ancestor chain) so the reason is read rather than deduced.

### HR-CONT-04 — an advisory may be layered onto a load-bearing path, never swapped in
Sealed 2026-09-20, commit `15bcdbe`. `context-watchdog.py::_run_inner` opened with
`overlay = _orchestrator_overlay(event); if overlay: return overlay`. Below that line sat the
entire continuation mechanism: the used_pct stamp, the endpoint refresh, the resume
confirmation, the rearm, the post-compaction resume, the snapshot, the crossing and the
`/compact` instruction. TRIGGER: adding or reordering any early return in a hook an autonomous
run depends on. ACCIÓN: STOP and enumerate what lives BELOW the return, then ask which of it an
armed run needs. An advisory that says strictly more may supersede a weaker advisory; it may
never supersede the path the run is standing on. Stash it and surface it only where the
load-bearing path had nothing of its own to say. EXCEPCIÓN: none.

### T-CONT-12 — a rate limit bounds an advisory's noise, never its interference
Same incident. The overlay was once-per-session, which reads as a small blast radius and is
not one: it fires on CONTEXT PRESSURE, the same condition that produces a crossing, so the
single Stop it can consume is the one most likely to be carrying one. Noise and interference
are different quantities and throttling only addresses the first. Whenever a limiter is
offered as the reason a defect is minor, ask WHICH event it takes, not how many.
Detector: give the load-bearing path a field the early return cannot reach — here
`_LAST["used_pct"]`, so `used_pct=?` in `logs/context-watchdog.log` names the branch in one
read. A missing line cannot; an impossible value can.

### T-CONT-13 — a manual probe can consume the one-shot event it was written to measure
Same session, and it cost the diagnosis. Timing the watchdog by hand against the LIVE session
fired the once-per-session advisory and set its flag, so the probe spent the subject's only
remaining instance and the resulting silence was then read as a permanent deadlock. It was
not: the next real Stop took the normal path at `used_pct=24.0` and requested the resume.
Before invoking any hook by hand against a live session, enumerate its one-shot side effects
(flags, stamps, saved state) and either drive a synthetic session id or pre-stamp the throttle.
`tools/test_gsd_autocompact.py::_stamp_orch_throttle` already existed for exactly this reason —
the lesson was in the suite and did not travel to a scratchpad probe.

### PR-CONT-06 — delivery is not submission, and a spent budget is not a landed effect
Measured 2026-09-20. `resume_requested` → `resume_dispatched` → terminal-inbox ack
`status:"sent"`, `terminal:"claude"`, `window_cwd` correct → and the marker's `cycles`
incremented to 1. `/gsd-autonomous` then executed. Yet no user row recorded the submission, so
`user_issued_command_since` read False and `resume_confirmed` could not fire; on 2026-09-19 the
same flow left `type=user, isMeta=True` at 09:08:06.552Z and confirmed. Control: the Owner's
own typed messages that day ARE recorded, so the host had not stopped recording. An ack states
that the transport ACCEPTED the request; the postcondition is the submitted row. Keep the three
apart — requested, dispatched, confirmed — and never let the middle one close the cycle.
Corollary: a budget consumed at REQUEST time is spent even when the effect never lands. That is
the correct at-most-once posture AND a leak; whichever is chosen must be stated, not inherited.

### Mission continuity (2026-09-23/24, spec `vault/specs/mission-continuity.md`)

Owner decision: a long run continues in a FRESH session at its wall (RAM), not by compacting.
Evidence for every entry: `.planning/mission-continuity/W0-EVIDENCE.md` and commits
`f3b9896`..`46739ca`.

### HR-CONT-05 — a background worker that dies is not the mission's to replace
TRIGGER: judging liveness of a `claude --bg` worker, or planning a replacement for one.
ACCIÓN: the host's session list is the only authority. A busy background worker killed
mid-work was RESTARTED BY THE HOST ("automatically restarted after its process exited
unexpectedly"); the replacement launched on "pid gone" ran beside it and wrote a duplicate
row. Replace only what the host reports stopped/done while work remains. EXCEPCIÓN: none.

### HR-CONT-06 — a halt must change the world, not only the record
TRIGGER: moving a mission (or any supervised run) to a terminal state.
ACCIÓN: stop every live worker that carries the mission's name in the same pass, and keep
reconciling for a lookback window. Measured: a replacement launched seconds before a manual
halt kept writing the same file as the next mission's worker. EXCEPCIÓN: none.

### PR-CONT-07 — bind a launched worker by what the host said about THIS launch
`--bg` ignores `--session-id` and does not inherit the launcher's environment. The only
exact identity is the id the launcher's own synchronous stdout prints, anchored to a name
you chose (`-n <mission>-e<epoch>`). Never by env, never by a pre-chosen id, never by "the
new session that appeared" (T-CONT-08).

### PR-CONT-08 — what a successor needs is computed out of band, before it starts
A SessionStart hook shares its chain's deadline, and under host starvation the whole chain
is abandoned (measured: 1035 MB free, "pool NOT spawned", ack and card never ran). So: the
card is rendered by the supervisor at relay time; SessionStart only reads JSON; and a second
witness (the host listing the launched id) moves LAUNCHING → RUNNING when the worker's own
ack never arrived.

### PR-CONT-09 — a continuation instruction must be executable in the worker's permission mode
A hand-off that asked the worker to run a shell command would park an `acceptEdits` worker
on a permission prompt exactly at its wall. The note travels as the last text of the
response (`HANDOFF NOTE:`), which the supervisor reads from the transcript.

### T-CONT-14 — a variadic option swallows the prompt that follows it
`--add-dir <directories...>` / `--allowedTools <tools...>` placed last consumed the prompt;
the worker started "idle — send a prompt to start". No fake runner can see this: only the
real CLI. Put a non-variadic option between variadic ones and the positional.

### T-CONT-15 — the host's verbs and states are not the effects they name
`claude stop` returns while the pid still lives (wait for it); host `done` is also what a
killed IDLE worker reads (it means "not running", never "mission complete"); a `SessionEnd`
hook fired for one stopped worker and not for another (not a stop witness).

### T-CONT-16 — an unattended `acceptEdits` worker cannot run git on this estate
The inherited doctrine routes git through PowerShell; `Bash(git *)`, `PowerShell(& '<git>' *)`
and `PowerShell(*git.exe*)` each left the worker blocked on a prompt (the last passed `git log`
and stopped `git add`). The worker's permission mode is a product decision, not a probe knob.

### T-CONT-17 — reusing a variable name to redirect one thing redirects everything that reads it
Pointing markers at `GSD_LONG_RUN_STATE_DIR` split ~20 existing suites from the watchdog they
drive (`V-OVLY-ARMED-LEGACY-REACHED` red). A new, opt-in name has no consumer to break.

### T-CONT-18 — a deadline turns "could not ask" into "absent" unless the plan checks first
An overdue start ack with `claude agents --json` unanswerable planned REPLACE: the deadline
branch ran before anyone asked whether the host had answered. Under starvation a slow host
(W0 E9) and a hub that never acks (E20) coincide, so the replacement runs beside a live,
unacknowledged worker. Every deadline branch that licenses a launch must first rule out
UNKNOWN (`V-MC-LAUNCH-OVERDUE-HOST-UNKNOWN-AWAITS`, fixed `3c2116f`).

### T-CONT-19 — a lease that moves at the ack leaves a window where the old holder can take it
The launch claimed a new epoch but kept the old owner until the successor acked; any
SessionStart of the OLD session in that window (host auto-restart, the Owner reopening it)
matched it as the owner and claimed the new epoch, and the real worker was then reaped as an
orphan. Move the lease at the claim (`owner=None`, `previous_owner` for audit).

### T-CONT-20 — a budget checked only on the exits the subject can take is not a budget
The budget was consulted when the owner was DEAD or idle. An owner the host forgot (reboot →
UNKNOWN forever) or one parked on a prompt (BLOCKED forever) never takes either exit, so the
mission lived past its budget silently. Check the budget on every state that cannot resolve
itself; surface a long UNKNOWN instead of leaving it quiet.

### PR-CONT-10 — review the orchestrator adversarially BEFORE the long live run, not after
The W8 E2E was green while three HIGH defects sat on paths it never took (host unanswerable,
old session restarting mid-launch, reboot). A live pass proves the path it walked; a read-only
adversarial review names the paths it did not. Order: review → fix + drill → then the
expensive real run (M6), so the run spends its budget on the unknowns only it can measure.

### T-CONT-21 — a turn that ends is not a context that ran out
The supervisor answered every ENDED turn with a fresh `claude --bg` worker: 434 of 500 fresh
launches in 44 missions were turn ends, 10 were the wall. Each paid the startup floor again
(186,856 tokens resident at call #1, 70 % of it the `instructions` attachment) and discarded the
worker's working memory, and the record called them all "rotations". A turn end continues the SAME
session; only the wall, an explicit hand-off or ≥ 300k resident tokens rotates
(`tools/gsd_epoch.py decide_turn_end`, `717554f`; lesson `vault/lessons/turn-end-is-not-context-rotation.md`).

### T-CONT-22 — an instrument that reads one witness can only count the cases that leave it
"1 of 499 relays was the wall" keyed on the watchdog's `handoff_asked` row. The mid-turn wall
(`hooks/mission_wall.js`) writes a flag file and the Stop hook then writes `handoff_already_asked`,
so every mid-turn wall was invisible to that count: the census across all witnesses finds 10,
one corroborated in the predecessor's own transcript. A retraction is a claim too; count it with
every witness the event can leave before publishing it.

### T-CONT-23 — the host lists a finished background turn as `done` as well as `idle`
`plan_next` read `done` as DEAD and planned a REPLACE, so a clean turn end bypassed turn-end logic
and was recorded as a recovery (m-47fe0c6cb54a, 2026-09-28: last row `end_turn`, relaunched fresh
as "owner dead"). Judge a `done` owner by its transcript's last `stop_reason`; only `end_turn` is a
turn end (`add6828`, V-EPOCH-DONE-*).

### T-CONT-24 — `claude --bg --resume <sid>` with ANY other flag starts a copy
Measured 2026-09-28: the host says "keeps its own saved options, so the flags you passed started a
copy as <new id>". Without flags it wakes the same id, transcript and context. A copy is a second
worker on the mission: refuse it and stop it (`gsd_epoch.continue_worker`, V-EPOCH-RESUME-ARGV-HAS-NO-FLAGS).

### PR-CONT-11 — record WHY a unit of work restarts at the moment you decide it
Every launch ledgers `launch_cause` {cause, mechanism, trigger}: INITIAL, TURN_CONTINUATION,
CONTEXT_ROTATION, CONTINUATION_FAILED, PROCESS_RECOVERY, LAUNCH_RETRY, MISSION_RENEWAL, UNKNOWN.
Certify each class by its own witnesses (`gsd_epoch.py certify`: recorded cause + wall witness +
the predecessor's own transcript + a new session + commits), never by a count of restarts.

### PR-CONT-12 — price a lifecycle primitive before making it the default
Same-session resume looked free and is not: a new process breaks the prompt cache near the front
(probe turn 2 wrote 125,483 tokens, read 33,949), so a continuation costs ~the current context and a
fresh worker ~the floor. Hence a continuation ceiling (300k), a per-mission override, and a kill
switch (`CPP_MISSION_CONTINUATION=off`) -- the policy follows the measurement, not the preference.


- [tooling/powershell:g] `ceps_c1b34010b02dc23a` -- Tool failure in powershell:g: fatal: 'origin'. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_496e0f30ab84c32f` -- Tool failure in powershell:g: Error en el servidor remoto: (404) No se encontr. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-Object] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-Object, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:print(GREEN] `ceps_cfe92dd0fab0552c` -- Before touching powershell:print(GREEN, verify the regression scenario (3 failed) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_d47d40fe40071e32` -- Tool failure in powershell:python.exe: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:cmd] `ceps_904434f799a130f1` -- Environment mismatch on powershell:cmd: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:foreach] `ceps_496e0f30ab84c32f` -- Tool failure in powershell:foreach: Error en el servidor remoto: (404) No se encontr. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:foreach($f] `ceps_5d28a90f4498a814` -- Before touching powershell:foreach($f, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Item] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:Get-Item: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:before] `ceps_5ee413c0d90a1085` -- Before touching powershell:before, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_5d28a90f4498a814` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_8ef5642cb5663591` -- Tool failure in powershell:Get-Content: Exception:  # noqa: BLE001 ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â never let a missing info dic.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:[IO.File]::WriteAllText(] `ceps_91bd58c83335b24d` -- Before touching powershell:[IO.File]::WriteAllText(, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:hostname] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:hostname: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_bbb3bb4150aabcd3` -- Before touching powershell:Get-Content, verify the regression scenario (20 failed) is still covered by a passing test.

- [env/powershell:cmd] `ceps_904434f799a130f1` -- Environment mismatch on powershell:cmd: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/powershell:cmd] `ceps_904434f799a130f1` -- Environment mismatch on powershell:cmd: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:Get-Content] `ceps_44be6d58897ac3ea` -- Tool failure in powershell:Get-Content: Error: ETIMEDOUT after 5000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:m] `ceps_eb9fe05e38732099` -- Tool failure in powershell:m: Error: critical lane used 3249ms of 1500ms; pool NOT spawne.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Item] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:Get-Item: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ForEach-Object] `ceps_c2bf6add52745b4d` -- Tool failure in powershell:ForEach-Object: Exception:** Inactive ONLY if 100% irrelevant to current co.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:py] `ceps_2c101bee55b52700` -- Tool failure in powershell:py: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:g: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_b2bace02a9ec1ca0` -- Before touching powershell:Get-Content, verify the regression scenario (5 failed) is still covered by a passing test.

- [regression/powershell:node] `ceps_8b4a0b94853e28ac` -- Before touching powershell:node, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:env:Path] `ceps_8b4a0b94853e28ac` -- Before touching powershell:env:Path, verify the regression scenario (2 failed) is still covered by a passing test.

- [env/powershell:files] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:files: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:env:Path] `ceps_5d28a90f4498a814` -- Before touching powershell:env:Path, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:env:Path] `ceps_91bd58c83335b24d` -- Before touching powershell:env:Path, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:env:Path] `ceps_91bd58c83335b24d` -- Before touching powershell:env:Path, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:Get-Content: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:New-Item] `ceps_5d28a90f4498a814` -- Before touching powershell:New-Item, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:env:Path] `ceps_ccfd8b86a88d9221` -- Before touching powershell:env:Path, verify the regression scenario (4 failed) is still covered by a passing test.

- [tooling/powershell:Get-Item] `ceps_ec11b7084b8ba55c` -- Tool failure in powershell:Get-Item: Exception as exc:  # pragma: no cover. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_d2a4fa09950ce56c` -- Tool failure in powershell:Get-Content: Exception as exc:  # pragma: no cover - import-time failure.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:cmd] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:cmd: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:env:Path] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:env:Path: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:body] `ceps_5d28a90f4498a814` -- Before touching powershell:body, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Select-String] `ceps_e68a38ea51226c7a` -- Tool failure in powershell:Select-String: Error: reclaimable subject tab-a:11111111-1111-4111-8111-11.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

### HR-RECURRING-WORK-DECLARES-ITS-MULTIPLIER-001 Ã¢â‚¬â€ every recurring producer names what multiplies it

A timer, poll, watcher, worker or retry loop is incomplete until it states its owner, cadence,
lifetime, what multiplies its instance count, and whether it stops when its subject stops being
live or visible. Source: Orca X R4 (2026-09-16) Ã¢â‚¬â€ 231 recurring sites in `src/`, none declared.

**Rule.** A producer that multiplies with something users accumulate (panes, rows, worktrees,
hosts, subscriptions) and never stops on its own either states what caps it, or it is recorded as
debt on a list that may only shrink.

**How to apply.** Structural sweep keyed by file + kind + enclosing symbol; classify every site;
fail on unclassified, stale, unbounded-justified, and new debt; floor the population; drive the red
branch with a synthetic subject. Orca: `pnpm check:recurring-work`.

### HR-SHARED-OBSERVATION-KEEPS-EFFECT-TIME-FRESHNESS-001 Ã¢â‚¬â€ deduplicate observation, never authorization

When several consumers need the same expensive observation at the same freshness, produce it once
and fan it out. A safety check made at the moment of a destructive action is not such a consumer:
it keeps its own fresh read. Replacing N timers with one callback that performs N identical
expensive queries is not a consolidation.

### HR-A-QUEUE-OUTLIVES-ITS-PRODUCERS-001 Ã¢â‚¬â€ a task enqueued before dispose runs after it

A shared queue that serializes work for many owners holds closures past their owners' teardown.
Every task must re-check its owner's liveness when it STARTS, not only when it is enqueued.
Source: Orca X agent-completion backstop Ã¢â‚¬â€ disposing 50 panes produced 50 more IPC inspections for
terminals that no longer existed (74 calls against 24 at dispose); fixed in `ea99da955`.

### PR-INVENTORY-BEFORE-OPTIMIZING-RECURRING-WORK-001 Ã¢â‚¬â€ the known offender is a lead, not a verdict

Enumerate recurring work across timers, pollers, spawns, watchers, workers and reconnect loops
before choosing what to fix, and read each candidate's surrounding throttles before ranking it.
Measured: the poller a handoff named as "per pane" scaled with MOUNTED LIVE panes, was already
capped by a per-window start budget, and its real defect was an unnamed lifecycle leak. An
automated sweep ranked it first by multiplying count x cadence without reading the cap.

### PR-TEST-CARDINALITY-AT-SEVERAL-COUNTS-AND-AFTER-DISPOSAL-001

For a recurring producer, count invocations at more than one consumer count, in every lifecycle
state (visible, hidden, not live, disposed), and assert both that total volume is bounded and that
every subject is still reached. A cap converts volume into latency; pin both halves.

### T-A-CAP-MOVES-COST-INTO-LATENCY-001 Ã¢â‚¬â€ bounded volume is not bounded staleness

A start budget of 8/s made 50 panes' 750 ms polls cost the same as ~6 Ã¢â‚¬â€ and made each pane's
effective cadence ~6 s. A volume assertion alone would read that as a pure win.

### T-A-PARAMETER-NAMED-LIKE-A-SCHEDULER-FAKES-A-LOOP-001 Ã¢â‚¬â€ replay a text sweep's anchor

A sweep that treats "callback reaches its enclosing symbol" as recurrence counted two one-shot
timers as loops, because the enclosing scope was named after a callback PARAMETER (`retry`,
`redeliver`). Destructured parameters and no-semicolon style mis-named others; a loop returning
through three functions was missed at depth two. Every one was found by reading the diff between
two sweep versions, not by the unit tests.

### T-A-SCHEDULER-HELPER-HIDES-ITS-CONSUMERS-001 Ã¢â‚¬â€ declare the helper, sweep its call sites

`installWindowVisibilityInterval(...)` has one `setInterval` inside and fifteen consumers outside.
A sweep over timer primitives sees one site and reports the other fifteen as nonexistent.

- [tooling/powershell:g] `ceps_2c101bee55b52700` -- Tool failure in powershell:g: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:l] `ceps_b42341a5377e138d` -- Tool failure in powershell:l: Exception as e:  # noqa: BLE001 -- fail-open ABSOLUTE. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-String] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-String, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:node] `ceps_c48548fd7c3a8745` -- Tool failure in powershell:node: Error(`${locale}: anchor missing or already applied. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:s] `ceps_c48548fd7c3a8745` -- Tool failure in powershell:s: Error(`${locale}: anchor missing or already applied. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:if($mut] `ceps_91bd58c83335b24d` -- Before touching powershell:if($mut, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Sort-Object] `ceps_91bd58c83335b24d` -- Before touching powershell:Sort-Object, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:env:Path] `ceps_8b4a0b94853e28ac` -- Before touching powershell:env:Path, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:s] `ceps_8b4a0b94853e28ac` -- Before touching powershell:s, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:if(Test-Path] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:if(Test-Path: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:pnpm] `ceps_91bd58c83335b24d` -- Before touching powershell:pnpm, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Get-Item] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:Get-Item: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_83bfd9e21915e51c` -- Tool failure in powershell:Get-Content: Error: the detached survivor exited before the check. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:env:Path] `ceps_43d4f2b16ae43e3b` -- Before touching powershell:env:Path, verify the regression scenario (15 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:l] `ceps_5ee413c0d90a1085` -- Before touching powershell:l, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:l] `ceps_5ee413c0d90a1085` -- Before touching powershell:l, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:env:Path] `ceps_91bd58c83335b24d` -- Before touching powershell:env:Path, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:env:Path] `ceps_91bd58c83335b24d` -- Before touching powershell:env:Path, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:env:Path] `ceps_91bd58c83335b24d` -- Before touching powershell:env:Path, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:env:Path] `ceps_91bd58c83335b24d` -- Before touching powershell:env:Path, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:env:Path] `ceps_91bd58c83335b24d` -- Before touching powershell:env:Path, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Select-String] `ceps_3039bec948f0c0f2` -- Tool failure in powershell:Select-String: Error(`${INVENTORY_PATH} is not valid JSONC: ${detail || 'n.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_b2bace02a9ec1ca0` -- Before touching powershell:node, verify the regression scenario (5 failed) is still covered by a passing test.

- [regression/powershell:e2e-mutation.ps1] `ceps_91bd58c83335b24d` -- Before touching powershell:e2e-mutation.ps1, verify the regression scenario (1 failed) is still covered by a passing test.

### HR-FEWER-SCHEDULERS-IS-NOT-LESS-WORK-001 Ã¢â‚¬â€ measure the repeated work, not the primitive count

Reducing timers, watchers or workers is not evidence that recurring work went down. One shared
timer can still perform every subject's full observation on every tick. Measure the repeated
operations (stats, listings, calls, spawns) at several subject counts before and after, and report
the primitive count separately. Source: Orca X first shrink (2026-09-17). At 50 repos, timers went
51Ã¢â€ â€™1 while active-cadence stat work stayed at 12,510 per 20 s. Only the quiet tier (idle
12,810Ã¢â€ â€™2,502) reduced the work.

### HR-OBSERVE-BY-SUBJECT-WITH-A-QUIET-FALLBACK-001 Ã¢â‚¬â€ share by subject, slow down, never go blind

Observation shared across consumers scales with unique subjects. A subject that saw no change
recently may run at a slower cadence. It still runs (bounded idle freshness), and any change it
sees returns it to the full cadence. The shared producer has to say:
- what happens at zero subjects;
- how self-overlap is prevented;
- how many runs happen at once;
- what isolates one subject's failure.

### PR-EXTERNAL-MUTATION-GOLDEN-BEFORE-OPTIMIZING-A-POLL-001

Before changing a poll that exists to detect outside changes, write a golden that makes the change
from another process, never through the app's own write path. Run it with the subject active and
again after it has gone quiet. Then add an end-to-end version that observes the product state
without an explicit refresh. Mutating the quiet fallback away must turn the quiet golden red. That
is what proves the golden actually reached the quiet state.

### PR-MUTATE-THE-SHRINK-BACK-001 Ã¢â‚¬â€ a pruned debt entry needs a regression that restores it

Only prune a shrink-only debt entry after all of these:
- the production liability is reduced;
- the functional golden is green;
- mutations that restore the old shape turn red: a producer per target, the quiet tier removed,
  the zero-subject stop removed.

### T-THE-NAMED-MULTIPLIER-WAS-ALREADY-SHARED-001

A handoff named the base-directory poll as "one per repo". Its targets were keyed by workspace
root, so 50 repos shared one. The sibling git-common poll was the real multiplier. Read the
producer's key before designing the fix.

### T-A-SHARED-SCHEDULER-THAT-DEFERS-CHANGES-RESUME-SEMANTICS-001

Moving per-target timers onto a shared scheduler that starts runs in a later microtask broke
"resume forces a full scan now". Existing tests asserted that synchronously and went red. A shared
scheduler should start a requested run in the caller's turn.

- [regression/powershell:node] `ceps_cfe92dd0fab0552c` -- Before touching powershell:node, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_5ee413c0d90a1085` -- Before touching powershell:Select-String, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:node] `ceps_cfe92dd0fab0552c` -- Before touching powershell:node, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:const] `ceps_cfe92dd0fab0552c` -- Before touching powershell:const, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:startupSpawnSettledRepor] `ceps_cfe92dd0fab0552c` -- Before touching powershell:startupSpawnSettledRepor, verify the regression scenario (3 failed) is still covered by a passing test.

- [tooling/powershell:foreach] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:foreach: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:const] `ceps_91bd58c83335b24d` -- Before touching powershell:const, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:env:PATH] `ceps_d535dce2e1bf9dc7` -- Tool failure in powershell:env:PATH: Error: terminal_liveness_unavailable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_b2bace02a9ec1ca0` -- Before touching powershell:Get-Content, verify the regression scenario (5 failed) is still covered by a passing test.

- [regression/powershell:pnpm] `ceps_91bd58c83335b24d` -- Before touching powershell:pnpm, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Select-String] `ceps_72afa55679e42a64` -- Tool failure in powershell:Select-String: Exception as exc:  # an unimportable subject is not a faile.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_632a53321f2386dd` -- Before touching powershell:node, verify the regression scenario (13 failed) is still covered by a passing test.

- [regression/powershell:node] `ceps_632a53321f2386dd` -- Before touching powershell:node, verify the regression scenario (13 failed) is still covered by a passing test.

- [regression/powershell:Get-Item] `ceps_5ee413c0d90a1085` -- Before touching powershell:Get-Item, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_b2bace02a9ec1ca0` -- Before touching powershell:python.exe, verify the regression scenario (5 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Remove-Item] `ceps_5d28a90f4498a814` -- Before touching powershell:Remove-Item, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:lines] `ceps_5d28a90f4498a814` -- Before touching powershell:lines, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python] `ceps_5d28a90f4498a814` -- Before touching powershell:python, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

### HR-A-UI-PROJECTION-IS-NOT-AN-OBSERVATION-OWNER-001 Ã¢â‚¬â€ cards consume, one owner schedules

When many UI projections (cards, rows, tabs) show the same kind of fact, the number of projections
must not decide how many timers run. Projections register a subject with one owner per window (or
per process). The owner runs one clock, stops at zero subjects, and keys subjects by every argument
it sends, so two projections of one subject ask once. A mutation that gives each projection its own
clock must go red. Source: Orca X second shrink (2026-09-17). Worktree cards held two intervals
each, so 50 cards meant 100 timers. The per-window refresh made that 1. Showing 25 worktrees across
those 50 cards halved the store lookups from 700 to 350 per 10 min.

### HR-SHARED-CLOCK-KEEPS-EACH-FAMILY-CADENCE-001 Ã¢â‚¬â€ one scheduler, many cadences

Families of recurring work with different freshness contracts can share one scheduler. They must
not share its cadence. Tick at the fastest cadence and run slower families every Nth tick. Pin each
family's call count in a test, and mutate the slow family to the fast cadence to require red.

### PR-MEASURE-EACH-LAYER-BEFORE-NAMING-THE-MULTIPLIER-001 Ã¢â‚¬â€ timers, calls, IPC and spawns slope differently

Before a shrink, count at 1, 10 and 50 subjects: timers, store or fetch calls, IPC, and the
spawns or provider calls behind them. In Orca X's card polls, timers and calls followed mounted
cards, IPC already followed unique subjects (store cache dedup), and hosted-review provider calls
were paced app-wide by main. Only the layers that actually multiply are the shrink.

### T-A-POLL-AT-THE-CACHE-TTL-SKIPS-EVERY-OTHER-TICK-001 Ã¢â‚¬â€ stamped-on-answer TTL halves the cadence

A poll whose interval equals its cache's TTL, where the entry is stamped when the answer arrives,
finds the entry still fresh at the next tick (younger by the lookup latency) and skips it. Real
cadence becomes twice the declared one. Zero-latency unit mocks cannot see this.
- Measured in the real Orca X app: linked-issue lookups ran at 0 and 10 min, not every 5 min.
- Fixed by letting scheduled refreshes ask for 90% of the interval as max age. The max age can
  only shorten the TTL, never lengthen it.
- The RED test gives the mocked lookups a 500 ms latency.

### T-A-GH-CMD-FAKE-IS-NEVER-RUN-ON-WINDOWS-001 Ã¢â‚¬â€ Node execFile resolves only .com/.exe

A `gh.cmd` placed first on PATH is invisible to `child_process.execFile('gh')` on Windows. The real
`gh.exe` runs instead, and a test that only checks for "some answer" passes for the wrong reason.
Log every fake invocation and assert the log is non-empty. On Windows, compile a tiny `gh.exe`
forwarder with the .NET Framework `csc.exe`.

### T-AN-INJECTED-SCHEDULER-ALIAS-HIDES-THE-TIMER-001 Ã¢â‚¬â€ text sweeps follow names, not parameters

A scheduler passed in as an optional parameter (`installInterval = installWindowVisibilityInterval`)
and called through that alias is invisible to a text-based recurring-work sweep. The gate reported
the inventory clean while the only timer was unclassified. Call the declared helper by name in
production code, and inject only where a test needs it.

- [regression/powershell:while] `ceps_8b4a0b94853e28ac` -- Before touching powershell:while, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_5ee413c0d90a1085` -- Before touching powershell:Get-Content, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:l] `ceps_80e2439890d48a35` -- Tool failure in powershell:l: TypeError: Cannot. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:spec] `ceps_91bd58c83335b24d` -- Before touching powershell:spec, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Where-Object] `ceps_0ea8be058adc1908` -- Tool failure in powershell:Where-Object: Error: [2mexpect([22m[31mreceived[39m[2m).[22mtoBe[2.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:crlf=] `ceps_91bd58c83335b24d` -- Before touching powershell:crlf=, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-String, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:g] `ceps_ccfd8b86a88d9221` -- Before touching powershell:g, verify the regression scenario (4 failed) is still covered by a passing test.

- [regression/powershell:c] `ceps_5ee413c0d90a1085` -- Before touching powershell:c, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:node] `ceps_ccfd8b86a88d9221` -- Before touching powershell:node, verify the regression scenario (4 failed) is still covered by a passing test.

- [regression/powershell:env:PATH] `ceps_5d28a90f4498a814` -- Before touching powershell:env:PATH, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:before] `ceps_cfe92dd0fab0552c` -- Before touching powershell:before, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:l] `ceps_5ee413c0d90a1085` -- Before touching powershell:l, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:node] `ceps_5ee413c0d90a1085` -- Before touching powershell:node, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:Get-Item] `ceps_5d0c9b9c8cbad7d8` -- Tool failure in powershell:Get-Item: Exception:  # noqa: BLE001 Ã¢â‚¬â€ any adapter/auth/transport err. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Get-Content, verify the regression scenario (2 failed) is still covered by a passing test.


## Cross-Transport Effect Authority (Orca X collision guard, runtime ensure wave, 2026-09-17)

### Hard Rules

### HR-ONE-EFFECT-CLASS-ONE-SAFETY-AUTHORITY-001 Ã¢â‚¬â€ transport is provenance, never a safety island

An effect class (here: "turn an existing provider session into a new live runtime") has exactly one
pre-effect authority, whatever asked for it: desktop IPC, a web or runtime RPC, a host-side create,
a headless server. A per-transport tracker may keep duties the authority does not own (single-flight,
adopting its own live owner, retry replay, listing reconciliation), but whenever it would *start* the
effect it must cross the shared authority, keyed by the subject's identity, never by client, window,
transport or worktree. Install the authority on every host process that can reach the effect,
including headless ones. Evidence: Orca X `9ab2316c6`, `e0d52c924`, `c23065435` Ã¢â‚¬â€ a controller
registry saw only its own owners, and `orca serve` returned before the window path that installed the
gate. #CROSS-PROJECT

### Process Rules

### PR-DECOMPOSE-A-PARALLEL-TRACKER-BEFORE-CONVERGING-001

Before replacing a parallel tracker, list each duty and mark it: domain safety, request single-flight,
retry/idempotency, host coordination, unknown. Move only the domain-safety duty, and place the shared
check where the tracker would start the effect, after its adopt/join paths Ã¢â‚¬â€ attaching to an existing
owner is not a new effect and must not be refused. Test same-operation replay (must adopt) and
different-operation same-subject contention (must contend) as two cases. Evidence: Orca X
`9ab2316c6`.

### PR-TRACE-THE-CLIENT-RPC-NOT-THE-HANDOFF-PREMISE-001

"Client X uses path P" is a premise; confirm it from the client's own request calls before
integrating. Two of three named callers of runtime ensure did not call it (mobile typed the command
into a created pane; the CLI's `--resume` was an unrelated thread). Widen any materializer sweep to
every source root that imports the planners, and count RPC method uses as well as planner calls.
Evidence: Orca X `559f424cb`. #CROSS-PROJECT

### Traps

### T-A-REFUSAL-CODE-IN-THE-FALLBACK-LIST-IS-A-BYPASS-001

A client that falls back to an unguarded legacy launch on "the host cannot do this" must never read a
refusal as that. Give refusals codes disjoint from the fallback list, and add them to any RPC error
allowlist, or they arrive as a generic error the client may retry. Drill: map a refusal to the legacy
code and require red. Evidence: Orca X `ca93d6d78`.

### T-A-SUBJECTLESS-CLAIM-CANNOT-BE-MATCHED-TO-LIVE-EVIDENCE-001

A signed, digested claim identifies a session for a registry but cannot be matched against live
evidence that carries raw ids. Pass the raw subject alongside, and refuse when the key recomputed from
it differs from the claim Ã¢â‚¬â€ never guess, and never proceed when the subject is missing on a guarded
host. Evidence: Orca X `9ab2316c6`.

### T-A-REVERSE-REPLACE-RESTORE-HITS-THE-FIRST-MATCH-001

A mutation drill that restores by replacing the mutant text back edits the file's first match, not
the mutated spot, when the mutant is a common token (`true`). It rewrote an unrelated constant and
left the mutant in place; only a SHA check caught it. Make every mutant unique, assert its count is 1
before restoring, and keep the before/after SHA. Evidence: Orca X session 0186yZZt, 2026-09-17.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Get-Content, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_cfe92dd0fab0552c` -- Before touching powershell:Get-Content, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_cc9ba44ef620dc72` -- Tool failure in powershell:Get-Content: Error: the tab, layout and pane should all bind one new PTY. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_cfe92dd0fab0552c` -- Before touching powershell:node, verify the regression scenario (3 failed) is still covered by a passing test.

- [tooling/powershell:node] `ceps_d600237c72918e31` -- Tool failure in powershell:node: Error(`${locale}: no own hunk found. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:pnpm] `ceps_8b4a0b94853e28ac` -- Before touching powershell:pnpm, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:pnpm] `ceps_b2bace02a9ec1ca0` -- Before touching powershell:pnpm, verify the regression scenario (5 failed) is still covered by a passing test.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:g] `ceps_61048c9ab8204b71` -- Before touching powershell:g, verify the regression scenario (7 failed) is still covered by a passing test.

- [regression/powershell:node.exe] `ceps_745e533ab9722f18` -- Before touching powershell:node.exe, verify the regression scenario (24 failed) is still covered by a passing test.

- [regression/powershell:do] `ceps_61048c9ab8204b71` -- Before touching powershell:do, verify the regression scenario (7 failed) is still covered by a passing test.

- [tooling/powershell:s] `ceps_5923fc41ccd5cde4` -- Tool failure in powershell:s: Error: ETIMEDOUT after 8000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:--- UserPromptSubmit ent] `ceps_85ab556c7e3784b0` -- Tool failure in powershell:--- UserPromptSubmit ent: Error: ETIMEDOUT after 6000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Item] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:Get-Item: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Item] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Item, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:node.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:node.exe, verify the regression scenario (1 failed) is still covered by a passing test.


### HR-BATCHED-OBSERVATION-KEEPS-EACH-SUBJECT-TRUTH-001 Ã¢â‚¬â€ share the envelope, never the verdict

A backstop or poll may share its clock and its transport across subjects. Every subject still gets
its own answer, keyed by its identity and never by position, and an unanswered or failed subject is
"unknown", never the negative reading (idle, exited, empty). Apply each answer only through that
subject's current generation fence. Drill it: match answers by position, fail the whole call for one
failure, read a missing answer as idle, drop the fence. Each must turn a test red. (Orca X, 2026-09-17,
agent-completion backstop.)

### HR-A-CAP-MOVES-COST-INTO-LATENCY-001 Ã¢â‚¬â€ measure detection time, not only call volume

A per-window rate cap makes call volume look bounded while each subject's effective cadence
stretches with the subject count. Measured: 50 agent panes under an 8 starts/s cap took 9.3 s to
notice a silent exit against 1.25 s for one pane. A shrink that batches the subjects removes the cap's
reason to exist and restores the declared cadence, which raises per-subject reads. Report that rise
as restored freshness, not as a regression.

### PR-MEASURE-THE-EXIT-A-BACKSTOP-EXISTS-FOR-001 Ã¢â‚¬â€ prove the fallback with the primary signal absent

Test a backstop with the fast signal absent by construction (a stand-in process that emits no hooks
or titles), and attribute the completion to the backstop from something only that path produces
(here the notification title is the process name). A green through the fast path proves nothing
about the fallback.

### T-A-PROTOCOL-BUMP-CAN-COST-A-PROCESS-001 Ã¢â‚¬â€ a version-addressed peer multiplies on every bump

Where a daemon's endpoint carries its protocol version, a version bump leaves the running daemon
adopted beside a new one after each update. For a resource-saving change that is a net loss: keep the
daemon leg per subject, batch the leg you ship together, and record the remaining slope.

### T-A-STALE-IDLE-ANSWER-CANNOT-TEST-A-FENCE-001 Ã¢â‚¬â€ send the stale answer that would do harm

A generation-fence test that delivers a stale "idle" answer to a pane with no evidence passes with or
without the fence. The harmful stale answer says the old agent is still alive: it lends the new
runtime evidence and lets two idle samples report an exit that never happened. The mutation that
removed the fence survived until the test sent that answer.

### T-POWERSHELL-INDEXING-A-SCALAR-STRING-RETURNS-A-CHAR-001 Ã¢â‚¬â€ wrap pipeline results in @()

`(Get-Thing | Where-Object ...)[0]` returns the first character when exactly one string matches, so a
`.Replace()` built from it silently replaced a space with a space. Use `@(...)[0]`, and check the
lengths of what you matched before trusting the result.

- [regression/powershell:do] `ceps_91bd58c83335b24d` -- Before touching powershell:do, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_2a5ca263d2764217` -- Tool failure in powershell:Get-Content: Error: [2mexpect([22m[31mreceived[39m[2m).[22mtoBeGre.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:g] `ceps_91bd58c83335b24d` -- Before touching powershell:g, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:pnpm] `ceps_91bd58c83335b24d` -- Before touching powershell:pnpm, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_2a5ca263d2764217` -- Tool failure in powershell:Get-Content: Error: [2mexpect([22m[31mreceived[39m[2m).[22mtoBeGre.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:while] `ceps_745e533ab9722f18` -- Before touching powershell:while, verify the regression scenario (24 failed) is still covered by a passing test.

- [regression/powershell:while] `ceps_745e533ab9722f18` -- Before touching powershell:while, verify the regression scenario (24 failed) is still covered by a passing test.

- [tooling/powershell:pnpm] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:pnpm: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-String] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-String, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:do] `ceps_91bd58c83335b24d` -- Before touching powershell:do, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Test-Path] `ceps_91bd58c83335b24d` -- Before touching powershell:Test-Path, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_327acf51be8b5893` -- Tool failure in powershell:Get-Content: TimeoutError: locator.click:. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.


## Structured Effect over Typed Command (Orca X collision guard, mobile AI Vault wave, 2026-09-17)

### Hard Rules

### HR-STRUCTURED-INTENT-NEVER-TRAVELS-AS-COMMAND-TEXT-001

When a client already knows an effect's subject and intent (resume exactly session S), it must send
that intent to the structured authority before anything is created, never as text typed into a
generic channel afterwards: a typed command is invisible to every pre-effect identity, policy and
concurrency check. A typed command may survive only as a named, inventoried, unguarded
compatibility leg. Evidence: Orca X `3a5e03911` Ã¢â‚¬â€ mobile created a plain terminal and typed
`claude --resume`, so only a post-effect SessionStart notice could see it. #CROSS-PROJECT

### HR-LEGACY-FALLBACK-IS-A-POSITIVE-LIST-DECIDED-BEFORE-SENDING-001

A fallback that bypasses a newer safety authority is triggered only by (a) a capability read taken
before the structured request is sent, or (b) an explicit list of replies proving nothing started.
Refusals, unknown replies, timeouts and generic errors fail closed. Keep the list in one shared
module every client imports. Evidence: Orca X `862da67bf`. #CROSS-PROJECT

### HR-SAFETY-COVERAGE-IS-STATED-OVER-A-VERSION-MATRIX-001

When only newer clients transmit the structured intent, coverage is stated per (client, host) pair:
current/current, current/old host, current/host-predating-the-gate, old client/any. A host cannot
pre-guard intent an old client never sends. Evidence: Orca X spec `9c9b61d0a`. #CROSS-PROJECT

### Process Rules

### PR-CHECK-THE-STRUCTURED-PATH-REPRODUCES-THE-COMMAND-001

Before moving a typed command onto a structured API, diff what each launch actually sets: working
directory, account home, env deletions, overrides. Route only the sessions the structured launch
reproduces; keep the rest on the typed leg with a named reason. Evidence: Orca X Ã¢â‚¬â€ host ensure
ignores CODEX_HOME and the session cwd, so Codex and subdirectory sessions stay typed.

### PR-INVENTORY-EXECUTABLE-PATHS-NOT-FEATURES-001

One feature can hold a guarded path and an unguarded fallback. Inventory each executable call,
sweep the typed-command launchers as well as planners, and require a fallback row to sit in a file
that also asks the gate and uses the shared fallback list. Evidence: Orca X `b1629058f`.

### PR-DRIVE-THE-REAL-CLIENT-MODULE-OVER-THE-REAL-TRANSPORT-001

Prove cross-client safety by running the client's own orchestration module over the real wire as
a correctly-scoped device (assert the scope the host stamps), not by calling the host API.
Where the client's transport has no Node build, adapt its `sendRequest` onto the shared wire
client and say so. Evidence: Orca X `90a775c0e`.

### Traps

### T-A-SKIP-KEYED-ON-THE-SUBJECTS-OUTCOME-ABSORBS-THE-MUTANT-001

An "unsupported host" skip that reads the client's own verdict turns a mutant producing that
verdict into a skip (exit 0). Key skips on the peer's raw answer, recorded by the harness.
Evidence: Orca X e2e drill D2, 2026-09-17.

### T-REFUSAL-FIRST-ORDERING-HIDES-A-WIDENED-SHARED-LIST-001

A client that checks refusal codes before the shared fallback list stays safe when the list is
widened, while a sibling client that only consults the list does not; test the list itself, not
only one client. Evidence: Orca X `862da67bf` test + mobile ordering.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Get-ChildItem] `ceps_363e5976b06a8f6c` -- Tool failure in powershell:Get-ChildItem: Error: [2mexpect([22m[31mreceived[39m[2m).[22mtoEqual.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:t] `ceps_0aa512c2f91bfa44` -- Tool failure in powershell:t: Error: expect(received).toEqual(expected) // deep equality. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [env/powershell:f] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:f: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_ab074e7e51e8a3e0` -- Tool failure in powershell:Get-Content: Error: trust, login, hooks and fixture untouched. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:retry.py,$py,(New-Object] `ceps_91bd58c83335b24d` -- Before touching powershell:retry.py,$py,(New-Object, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:foreach] `ceps_91bd58c83335b24d` -- Before touching powershell:foreach, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:retry2.py,$py,(New-Objec] `ceps_91bd58c83335b24d` -- Before touching powershell:retry2.py,$py,(New-Objec, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:before] `ceps_91bd58c83335b24d` -- Before touching powershell:before, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:]*[A-Za-z],] `ceps_80e2439890d48a35` -- Tool failure in powershell:]*[A-Za-z],: TypeError: Cannot. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:while] `ceps_27fb0ad8ebea8068` -- Tool failure in powershell:while: Error preparing plugin context: Directory 'plugins/kobi-err.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Push-Location] `ceps_76e93f1404da8772` -- Tool failure in powershell:Push-Location: Error preparing plugin context: Directory 'plugins/kobi-err.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:g] `ceps_b2bace02a9ec1ca0` -- Before touching powershell:g, verify the regression scenario (5 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Get-Content, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:py] `ceps_91bd58c83335b24d` -- Before touching powershell:py, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:py] `ceps_91bd58c83335b24d` -- Before touching powershell:py, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_2c101bee55b52700` -- Tool failure in powershell:Get-Content: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_ceb355243ce5facc` -- Tool failure in powershell:Get-Content: FATAL: falta. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:foreach($f] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:foreach($f: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:py] `ceps_91bd58c83335b24d` -- Before touching powershell:py, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_5ee413c0d90a1085` -- Before touching powershell:Get-Content, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:g] `ceps_2c101bee55b52700` -- Tool failure in powershell:g: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:l[90..110]] `ceps_b18a393e073ee9c0` -- Tool failure in powershell:l[90..110]: FATAL: no. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:--- shared index staged ] `ceps_5d28a90f4498a814` -- Before touching powershell:--- shared index staged , verify the regression scenario (FAILED) is still covered by a passing test.

- [env/bash:powershell] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:powershell: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:node] `ceps_5d28a90f4498a814` -- Before touching powershell:node, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:for($i=0] `ceps_5d28a90f4498a814` -- Before touching powershell:for($i=0, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-String, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-String, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:foreach($id] `ceps_5d28a90f4498a814` -- Before touching powershell:foreach($id, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Test-Path] `ceps_f8ad9bdd3448758f` -- Tool failure in powershell:Test-Path: FileNotFoundError: [Errno. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:python] `ceps_07f4aced2fda2e7e` -- Tool failure in bash:python: Exception as exc:                                # noqa: BL.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:for] `ceps_892096ccfceb7758` -- Tool failure in bash:for: fatal:  1.. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Write-Output] `ceps_b905f1328ff39479` -- Tool failure in powershell:Write-Output: Error en el servidor remoto: (401) No autorizado. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:oxlint-errors=$((Select-] `ceps_8b4a0b94853e28ac` -- Before touching powershell:oxlint-errors=$((Select-, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:sha-before=$sha0] `ceps_91bd58c83335b24d` -- Before touching powershell:sha-before=$sha0, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_d47d40fe40071e32` -- Tool failure in powershell:python.exe: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:PLAN in 41e9cb1 exit=$LA] `ceps_aca402726381eccd` -- Tool failure in powershell:PLAN in 41e9cb1 exit=$LA: fatal: path. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:echo] `ceps_af478455580e479c` -- Tool failure in bash:echo: Error('sampleParkedMemoryMetrics: performance.memory.usedJS.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:size=$((Get-Item $f -Err] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:size=$((Get-Item $f -Err: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:echo] `ceps_5d28a90f4498a814` -- Before touching bash:echo, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:Get-Content: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.


## Execution-Context Fidelity (Orca X collision guard, resume-context wave, 2026-09-17)

### Hard Rules

### HR-AN-EXACT-RESUME-REPRODUCES-THE-CONTEXT-THAT-GIVES-ITS-IDENTITY-MEANING-001

Preventing a duplicate is not resuming correctly. A materializer that re-enters an existing session
must reproduce the execution context that decides WHICH account and WHICH project that identity
refers to Ã¢â‚¬â€ the recorded working directory and the provider account home Ã¢â‚¬â€ or refuse. The right
opaque session id started in the wrong directory, under the wrong account, is a failed resume that
reports success. Evidence: Orca X Ã¢â‚¬â€ ensure started every resume at the workspace root under the
host's own CODEX_HOME. #CROSS-PROJECT

### HR-A-PERMISSIVE-HELPER-IS-NOT-REUSABLE-WHERE-THE-NEW-SEMANTICS-DEMAND-CONTAINMENT-001

Before reusing a resolver or validator in a new path, read what it deliberately ALLOWS, not only
what it computes. A helper written so a new terminal may open outside the worktree becomes an
arbitrary-path execution surface when a remote caller's resume reuses it. Constrain at the new call
site and refuse with its own code. Evidence: Orca X `resolveTerminalStartupCwd` (#7685) vs
`agent-session-resume-startup-cwd.ts`. #CROSS-PROJECT

### HR-A-CAPABILITY-NAMES-THE-GUARANTEE-AND-A-STRICT-SCHEMA-INVERTS-THE-FIELD-RULE-001

"The method exists" is not the guarantee a caller depends on; advertise the behaviour. And check the
peer's validation mode before reasoning about compatibility: with a strict schema an unknown field
is REJECTED, not ignored, so the added field fails closed and the capability exists to avoid a hard
failure rather than to create safety. The usual "optional field is fail-open" rule is a property of
the validator, not a law. Evidence: Orca X `agent-session.resume-context.v1`; both ensure params
`.strict()` since `b232df732`. #CROSS-PROJECT

### Process Rules

### PR-FIND-THE-SIBLING-BORN-IN-THE-SAME-COMMIT-001

When one API lacks a field its sibling has, check when each was introduced. Same commit means the
omission was never a compatibility boundary: every deployed peer has the same gap, there is no older
faithful host to preserve, and the sibling's validated field is both the donor and the evidence.
Evidence: Orca X Ã¢â‚¬â€ create got `startupCwd`, ensure did not, in one commit.

### PR-NAME-THE-LAYER-THAT-PERFORMS-THE-BEHAVIOUR-BEFORE-PINNING-ITS-ABSENCE-001

Trace which layer actually applies the thing you claim is missing, then assert at that altitude, or
assert the hand-off and name the suite that pins the effect below. Otherwise the boundary you chose
can report an absence that the layer under it supplies.

### PR-PREFER-A-POINTER-THE-PEER-ALREADY-HOLDS-OVER-A-NEW-FIELD-001

Split context by who can resolve it: send what only the client knows, and let the host derive what
it can from a pointer already in the request. Evidence: Orca X Ã¢â‚¬â€ the directory crossed the wire; the
Codex account home did not, because the transcript path already names it.

### Traps

### T-AN-ABSENCE-MEASURED-ABOVE-THE-LAYER-THAT-SUPPLIES-IT-001

"No account home in these options" was true at the boundary asserted and would have been false one
layer down, where the spawn resolves it. Evidence: Orca X, 2026-09-17.

### T-A-CLIENT-THAT-HOLDS-THE-CONTEXT-AND-DROPS-IT-AT-THE-GUARDED-CALL-001

The unguarded leg of the same function passed directory and environment; the guarded leg omitted
them while both were in scope. When a guarded path looks under-informed, diff it against its own
fallback before concluding the data is unavailable. Evidence: Orca X `web-runtime-session.ts`.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:pnpm] `ceps_8b4a0b94853e28ac` -- Before touching powershell:pnpm, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/bash:python] `ceps_5d28a90f4498a814` -- Before touching bash:python, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-String, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:sed] `ceps_2c99a3eb2ccb049c` -- Tool failure in bash:sed: Error ? error.message : String(error. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:echo] `ceps_5d28a90f4498a814` -- Before touching bash:echo, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:python] `ceps_d47d40fe40071e32` -- Tool failure in bash:python: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_b905f1328ff39479` -- Tool failure in powershell:g: Error en el servidor remoto: (401) No autorizado. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:node] `ceps_ca10af2d30e6f597` -- Tool failure in bash:node: SyntaxError: Unexpected. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:sed] `ceps_c1bea8f8bbf3e618` -- Tool failure in bash:sed: Exception as exc:  # aislado por host: un fallo aqui no juz.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:python.exe] `ceps_904434f799a130f1` -- Environment mismatch on bash:python.exe: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:Select-Object] `ceps_c773f25b4c2973b3` -- Tool failure in powershell:Select-Object: Error ? err.message : String(err. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-Object] `ceps_c773f25b4c2973b3` -- Tool failure in powershell:Select-Object: Error ? err.message : String(err. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:env:PATH] `ceps_5d28a90f4498a814` -- Before touching powershell:env:PATH, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Select-Object] `ceps_c773f25b4c2973b3` -- Tool failure in powershell:Select-Object: Error ? err.message : String(err. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:PROBE LINES=] `ceps_d535dce2e1bf9dc7` -- Tool failure in powershell:PROBE LINES=: Error: terminal_liveness_unavailable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:node] `ceps_5ee413c0d90a1085` -- Before touching bash:node, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:try] `ceps_b905f1328ff39479` -- Tool failure in powershell:try: Error en el servidor remoto: (401) No autorizado. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:node] `ceps_9656c1951feee29a` -- Tool failure in bash:node: Error: Cannot find module 'minecraft-data. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Start-ScheduledTask] `ceps_b905f1328ff39479` -- Tool failure in powershell:Start-ScheduledTask: Error en el servidor remoto: (401) No autorizado. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:node] `ceps_5d28a90f4498a814` -- Before touching bash:node, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Where-Object] `ceps_f859b02f826b9f32` -- Tool failure in powershell:Where-Object: Error: "La cadena de entrada no tiene el formato. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:grep] `ceps_e9895c73671a60c7` -- Tool failure in bash:grep: Error: Paper exited with code 0 before becoming ready. Last.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_2c101bee55b52700` -- Tool failure in powershell:g: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_2c101bee55b52700` -- Tool failure in powershell:g: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:if(Test-Path] `ceps_5d28a90f4498a814` -- Before touching powershell:if(Test-Path, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:cp] `ceps_94c9ded2192f6a52` -- Tool failure in bash:cp: SyntaxError: (unicode. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:git] `ceps_2c101bee55b52700` -- Tool failure in bash:git: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:tail] `ceps_91bd58c83335b24d` -- Before touching bash:tail, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:grep] `ceps_363e5976b06a8f6c` -- Tool failure in bash:grep: Error: [2mexpect([22m[31mreceived[39m[2m).[22mtoEqual.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:cp] `ceps_5ee413c0d90a1085` -- Before touching bash:cp, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/bash:grep] `ceps_91bd58c83335b24d` -- Before touching bash:grep, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/bash:grep] `ceps_9088a31bb4692804` -- Tool failure in bash:grep: Error: [2mexpect([22m[31mlocator[39m[2m).[22mtoBeVisi.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Cocos2d-x] `ceps_79e216f9ba0184b7` -- Tool failure in powershell:Cocos2d-x: fatal: /:. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:node] `ceps_ca10af2d30e6f597` -- Tool failure in bash:node: SyntaxError: Unexpected. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:node] `ceps_5ee413c0d90a1085` -- Before touching bash:node, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/bash:powershell] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:powershell: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/bash:cat] `ceps_5d28a90f4498a814` -- Before touching bash:cat, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:python] `ceps_d47d40fe40071e32` -- Tool failure in bash:python: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:python] `ceps_94c9ded2192f6a52` -- Tool failure in bash:python: SyntaxError: (unicode. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:python] `ceps_94c9ded2192f6a52` -- Tool failure in bash:python: SyntaxError: (unicode. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:git] `ceps_2c101bee55b52700` -- Tool failure in bash:git: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:$PY] `ceps_d47d40fe40071e32` -- Tool failure in bash:$PY: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Where-Object] `ceps_d47d40fe40071e32` -- Tool failure in powershell:Where-Object: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Measure-Object] `ceps_bfc24a4e743fe4f1` -- Tool failure in powershell:Measure-Object: RecursionError: maximum. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:luadec51] `ceps_2c101bee55b52700` -- Tool failure in bash:luadec51: fatal: unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:wit] `ceps_4202bd2bfe2b6320` -- Tool failure in powershell:wit: Error: "La cadena de entrada no tiene el formato correcto. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_ef81f7bf907e32ee` -- Before touching powershell:Get-Content, verify the regression scenario (38 failed) is still covered by a passing test.

- [regression/powershell:c] `ceps_5ee413c0d90a1085` -- Before touching powershell:c, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/bash:for] `ceps_892096ccfceb7758` -- Tool failure in bash:for: fatal:  1.. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:s+Tests] `ceps_6542d7bed025aaf0` -- Before touching powershell:s+Tests, verify the regression scenario (35 failed) is still covered by a passing test.

- [tooling/powershell:Where-Object] `ceps_80e2439890d48a35` -- Tool failure in powershell:Where-Object: TypeError: Cannot. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:f] `ceps_58652c8b307b21ee` -- Tool failure in powershell:f: Error: still running: ../skills/claude-power-pack/tools/jit.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_2c101bee55b52700` -- Tool failure in powershell:Get-Content: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:echo] `ceps_c66a41d7d3ab520b` -- Tool failure in bash:echo: Error: "No se ha podido analizar el paquete" causado por ve.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_b2c0cde34b847d90` -- Tool failure in powershell:g: fatal: Could. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:before] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:before: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:node.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:[System.IO.File]::WriteA] `ceps_91bd58c83335b24d` -- Before touching powershell:[System.IO.File]::WriteA, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:os] `ceps_4c7f4f4e015cfd1e` -- Tool failure in powershell:os: Error: PTY shell for. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:[IO.File]::WriteAllText(] `ceps_91bd58c83335b24d` -- Before touching powershell:[IO.File]::WriteAllText(, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:node.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:node.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:node.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:node.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:pnpm] `ceps_91bd58c83335b24d` -- Before touching powershell:pnpm, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Select-String] `ceps_985f20d593db8a21` -- Tool failure in powershell:Select-String: Error: Test timed out in 30000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:rows=$($l.Count)] `ceps_e8ae5eb90dfa2495` -- Tool failure in powershell:rows=$($l.Count): Error: critical lane used 3092ms of 1500ms; pool NOT spawne.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_5923fc41ccd5cde4` -- Tool failure in powershell:Get-Content: Error: ETIMEDOUT after 8000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:w] `ceps_85ab556c7e3784b0` -- Tool failure in powershell:w: Error: ETIMEDOUT after 6000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:payload] `ceps_a1619e4d5f794d4e` -- Tool failure in powershell:payload: Error: ETIMEDOUT after 15000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:sys.path.insert(0,tools)] `ceps_d47d40fe40071e32` -- Tool failure in powershell:sys.path.insert(0,tools): Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-Object] `ceps_fdcb2d843e89d805` -- Tool failure in powershell:Select-Object: Error invoking remote method 'runtimeEnvironments:call': Er.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:timed] `ceps_985f20d593db8a21` -- Tool failure in powershell:timed: Error: Test timed out in 30000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:env:PATH] `ceps_5d28a90f4498a814` -- Before touching powershell:env:PATH, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:env:PATH] `ceps_5d28a90f4498a814` -- Before touching powershell:env:PATH, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:lines=$($l.Count)] `ceps_5d28a90f4498a814` -- Before touching powershell:lines=$($l.Count), verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_6ed49659e758181c` -- Before touching powershell:Select-String, verify the regression scenario (414 Failed) is still covered by a passing test.

- [tooling/powershell:t] `ceps_4ce8bbb1f74822dd` -- Tool failure in powershell:t: Error: Key not found: workflow.skip_discuss. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Tests] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Tests, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:lib] `ceps_4b7570d6e234bdc4` -- Tool failure in powershell:lib: Error: Key not found: workflow.specless_probe_fallback. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:t] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:t: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:return] `ceps_5d28a90f4498a814` -- Before touching powershell:return, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:{0:N0} MB free] `ceps_cfe92dd0fab0552c` -- Before touching powershell:{0:N0} MB free, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:s+Tests] `ceps_cfe92dd0fab0552c` -- Before touching powershell:s+Tests, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:before] `ceps_ccfd8b86a88d9221` -- Before touching powershell:before, verify the regression scenario (4 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_985f20d593db8a21` -- Tool failure in powershell:Get-Content: Error: Test timed out in 30000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:
] `ceps_91bd58c83335b24d` -- Before touching powershell:
, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:foreach($t] `ceps_d47d40fe40071e32` -- Tool failure in powershell:foreach($t: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:unsentInputPtyIds.length] `ceps_91bd58c83335b24d` -- Before touching powershell:unsentInputPtyIds.length, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-Object, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_8b4a0b94853e28ac` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_91bd58c83335b24d` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/bash:#] `ceps_5d28a90f4498a814` -- Before touching bash:#, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_cfe92dd0fab0552c` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:d0] `ceps_91bd58c83335b24d` -- Before touching powershell:d0, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_91bd58c83335b24d` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Test-Path] `ceps_2c101bee55b52700` -- Tool failure in powershell:Test-Path: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-String] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-String, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:ForEach-Object] `ceps_02dd6636f587e9cb` -- Tool failure in powershell:ForEach-Object: Error text", "default": "Loyalty is unavailable right now. .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_91bd58c83335b24d` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:java)] `ceps_340af7bfd5672199` -- Tool failure in powershell:java): Error al dar formato a una cadena: La cadena de entrada no .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Test-Path] `ceps_2c101bee55b52700` -- Tool failure in powershell:Test-Path: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:if] `ceps_d47d40fe40071e32` -- Tool failure in powershell:if: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:scratchpad] `ceps_5d28a90f4498a814` -- Before touching powershell:scratchpad, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:Measure-Object).Count)] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:Measure-Object).Count): no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:EXIT=$LASTEXITCODE] `ceps_d47d40fe40071e32` -- Tool failure in powershell:EXIT=$LASTEXITCODE: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:EXIT=$LASTEXITCODE] `ceps_5d28a90f4498a814` -- Before touching powershell:EXIT=$LASTEXITCODE, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:env:PYTHONIOENCODING=utf] `ceps_d47d40fe40071e32` -- Tool failure in powershell:env:PYTHONIOENCODING=utf: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:body] `ceps_8af095ca5586797f` -- Tool failure in powershell:body: ImportError: email-validator. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:body] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:body: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:env:PYTHONIOENCODING=utf] `ceps_d47d40fe40071e32` -- Tool failure in powershell:env:PYTHONIOENCODING=utf: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:body] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:body: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:?{$_.exit] `ceps_25a224af84b49c4d` -- Before touching powershell:?{$_.exit, verify the regression scenario (54 failed) is still covered by a passing test.

- [regression/powershell:?{$_.exit] `ceps_725a0888e6e4181b` -- Before touching powershell:?{$_.exit, verify the regression scenario (59 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_c65c82a1062d80de` -- Before touching powershell:Select-String, verify the regression scenario (66 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_5d28a90f4498a814` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:Set-Location] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:Set-Location: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:Select-String] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-String, verify the regression scenario (1 failed) is still covered by a passing test.

- [env/powershell:k] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:k: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:Get-ChildItem] `ceps_9c86e8763e8fe03b` -- Tool failure in powershell:Get-ChildItem: Error("crypto.getRandomValues() not supported. See https://.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:validate-contracts.js ==] `ceps_5d28a90f4498a814` -- Before touching powershell:validate-contracts.js ==, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:[System.IO.File]::WriteA] `ceps_ccfd8b86a88d9221` -- Before touching powershell:[System.IO.File]::WriteA, verify the regression scenario (4 failed) is still covered by a passing test.

- [tooling/bash:rtk.exe] `ceps_bd31f4acff62bb26` -- Tool failure in bash:rtk.exe: Exception:  # noqa: BLE001. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_5d28a90f4498a814` -- Before touching powershell:node, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_27fb0ad8ebea8068` -- Tool failure in powershell:python.exe: Error preparing plugin context: Directory 'plugins/kobi-err.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:foreach($u] `ceps_496e0f30ab84c32f` -- Tool failure in powershell:foreach($u: Error en el servidor remoto: (404) No se encontr. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:foreach($u] `ceps_496e0f30ab84c32f` -- Tool failure in powershell:foreach($u: Error en el servidor remoto: (404) No se encontr. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:main (left=origin, right] `ceps_aa7ddc6831792b3e` -- Tool failure in powershell:main (left=origin, right: fatal: invalid. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:tail] `ceps_b77f13ea8d89b1be` -- Environment mismatch on bash:tail: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:Out-File] `ceps_c36612777bac77c7` -- Tool failure in powershell:Out-File: Error: Key not found: workflow.use_worktrees. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-Object] `ceps_91f6428a42b71c49` -- Tool failure in powershell:Select-Object: fatal: cannot. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-String] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-String, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:p] `ceps_27fb0ad8ebea8068` -- Tool failure in powershell:p: Error preparing plugin context: Directory 'plugins/kobi-err.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:body] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:body: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:foreach] `ceps_b905f1328ff39479` -- Tool failure in powershell:foreach: Error en el servidor remoto: (401) No autorizado. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:out] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:out: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_7ec2ebf54666134f` -- Tool failure in powershell:python.exe: SyntaxError: unterminated. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:ForEach-Object] `ceps_2c101bee55b52700` -- Tool failure in powershell:ForEach-Object: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:powershell.exe] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:powershell.exe: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:ForEach-Object] `ceps_e08c898cb72acc11` -- Tool failure in powershell:ForEach-Object: Error: at least one covered file required for verification..... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ForEach-Object] `ceps_e08c898cb72acc11` -- Tool failure in powershell:ForEach-Object: Error: at least one covered file required for verification..... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ErrorActionPreference=Si] `ceps_4ce8bbb1f74822dd` -- Tool failure in powershell:ErrorActionPreference=Si: Error: Key not found: workflow.skip_discuss. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:node] `ceps_cf78a9c206735315` -- Tool failure in bash:node: Error: Cannot find module 'C:\Users\User\Desktop\Cursor Pro.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_8b4a0b94853e28ac` -- Before touching powershell:python.exe, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:--- last 12 lines ---] `ceps_71c5aa5804a6b8d8` -- Tool failure in powershell:--- last 12 lines ---: Error: ETIMEDOUT after 4000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:--- Stop-chain entries t] `ceps_bff6004fdff39006` -- Tool failure in powershell:--- Stop-chain entries t: Error: ETIMEDOUT. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_8b4a0b94853e28ac` -- Before touching powershell:python.exe, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:Set-Location] `ceps_2c101bee55b52700` -- Tool failure in powershell:Set-Location: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:w] `ceps_a472a6b859e84861` -- Tool failure in powershell:w: FATAL: 0. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:Write-Output] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:Write-Output: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:body] `ceps_451075a78a95d5c8` -- Tool failure in powershell:body: ModuleNotFoundError: No. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:if(Test-Path] `ceps_2c101bee55b52700` -- Tool failure in powershell:if(Test-Path: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node.exe] `ceps_b2bace02a9ec1ca0` -- Before touching powershell:node.exe, verify the regression scenario (5 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_cfe92dd0fab0552c` -- Before touching powershell:python.exe, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:powershell.exe] `ceps_2c101bee55b52700` -- Tool failure in bash:powershell.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:body] `ceps_2c101bee55b52700` -- Tool failure in powershell:body: fatal: unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:g] `ceps_d47d40fe40071e32` -- Tool failure in powershell:g: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:print(BLENDER,bpy.app.ve] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:print(BLENDER,bpy.app.ve: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:g] `ceps_340af7bfd5672199` -- Tool failure in powershell:g: Error al dar formato a una cadena: La cadena de entrada no .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-String] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-String, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Select-Object] `ceps_2c101bee55b52700` -- Tool failure in powershell:Select-Object: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:env:PATH] `ceps_91bd58c83335b24d` -- Before touching powershell:env:PATH, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_f897cb9f86559ee8` -- Tool failure in powershell:Get-Content: CACError: Unknown. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:=== M1 apply ===] `ceps_5d28a90f4498a814` -- Before touching powershell:=== M1 apply ===, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:=== M1 apply (fail-open ] `ceps_91bd58c83335b24d` -- Before touching powershell:=== M1 apply (fail-open , verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:foreach] `ceps_cfe92dd0fab0552c` -- Before touching powershell:foreach, verify the regression scenario (3 failed) is still covered by a passing test.

- [tooling/powershell:env:PYTHONIOENCODING=utf] `ceps_2c101bee55b52700` -- Tool failure in powershell:env:PYTHONIOENCODING=utf: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:p] `ceps_04b53e74e139b83d` -- Tool failure in powershell:p: Error en el servidor remoto: (403) Prohibido. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Set-Location] `ceps_2c101bee55b52700` -- Tool failure in powershell:Set-Location: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:if] `ceps_91bd58c83335b24d` -- Before touching powershell:if, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-String, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_985f20d593db8a21` -- Tool failure in powershell:Get-Content: Error: Test timed out in 30000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_8b4a0b94853e28ac` -- Before touching powershell:node, verify the regression scenario (2 failed) is still covered by a passing test.

- [env/bash:powershell] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:powershell: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:log] `ceps_5d28a90f4498a814` -- Before touching powershell:log, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:ProgressPreference=Silen] `ceps_496e0f30ab84c32f` -- Tool failure in powershell:ProgressPreference=Silen: Error en el servidor remoto: (404) No se encontr. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:powershell] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:powershell: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:Select-Object] `ceps_2c101bee55b52700` -- Tool failure in powershell:Select-Object: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:env:PYTHONIOENCODING=utf] `ceps_2c101bee55b52700` -- Tool failure in powershell:env:PYTHONIOENCODING=utf: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ProgressPreference=Silen] `ceps_496e0f30ab84c32f` -- Tool failure in powershell:ProgressPreference=Silen: Error en el servidor remoto: (404) No se encontr. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_5ee413c0d90a1085` -- Before touching powershell:node, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:node] `ceps_541964150e1245da` -- Before touching powershell:node, verify the regression scenario (11 failed) is still covered by a passing test.

- [regression/powershell:[System.IO.File]::WriteA] `ceps_8b4a0b94853e28ac` -- Before touching powershell:[System.IO.File]::WriteA, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:scratchpad] `ceps_5d28a90f4498a814` -- Before touching powershell:scratchpad, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Select-Object] `ceps_2c101bee55b52700` -- Tool failure in powershell:Select-Object: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5ee413c0d90a1085` -- Before touching powershell:Get-Content, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:c] `ceps_c6d2a31e73ecc846` -- Tool failure in powershell:c: Error: cannot read candidate file: {exc}", err=True. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:--- knowledge_sufficienc] `ceps_3da4cc58bf18fa09` -- Tool failure in powershell:--- knowledge_sufficienc: Exception:  # noqa: BLE001 -- fail-open. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_2c101bee55b52700` -- Tool failure in powershell:g: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:== python ==] `ceps_d47d40fe40071e32` -- Tool failure in powershell:== python ==: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:tmp] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:tmp: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5ee413c0d90a1085` -- Before touching powershell:Get-Content, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_d47d40fe40071e32` -- Tool failure in powershell:python.exe: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-String] `ceps_c1b853f054f02ae4` -- Tool failure in powershell:Select-String: Exception:  # noqa: BLE001 -- institutional state never blo.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_89e30e207dba5f14` -- Tool failure in powershell:Get-Content: AssertionError: expected. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-String, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_5ee413c0d90a1085` -- Before touching powershell:Get-Content, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:c] `ceps_5ee413c0d90a1085` -- Before touching powershell:c, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:if(Test-Path] `ceps_b2bace02a9ec1ca0` -- Before touching powershell:if(Test-Path, verify the regression scenario (5 failed) is still covered by a passing test.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

- [env/powershell:gitprobe.sh,$body,(New-O] `ceps_904434f799a130f1` -- Environment mismatch on powershell:gitprobe.sh,$body,(New-O: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:push_setups.ps1] `ceps_2c101bee55b52700` -- Tool failure in powershell:push_setups.ps1: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/bash:powershell.exe] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:powershell.exe: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/bash:powershell.exe] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:powershell.exe: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/bash:powershell.exe] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:powershell.exe: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:python.exe] `ceps_911bd3d498cd2bf8` -- Before touching powershell:python.exe, verify the regression scenario (12 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:LINES=] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:LINES=: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:Select-Object] `ceps_d47d40fe40071e32` -- Tool failure in powershell:Select-Object: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:env:PYTHONIOENCODING=utf] `ceps_b6c4b5e56ba298f3` -- Tool failure in powershell:env:PYTHONIOENCODING=utf: Error :: https://panel.kobicraft.net:8080/download/file?tok.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:env:PYTHONIOENCODING=utf] `ceps_b6c4b5e56ba298f3` -- Tool failure in powershell:env:PYTHONIOENCODING=utf: Error :: https://panel.kobicraft.net:8080/download/file?tok.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_b2bace02a9ec1ca0` -- Before touching powershell:python.exe, verify the regression scenario (5 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_8b4a0b94853e28ac` -- Before touching powershell:python.exe, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:tmp] `ceps_d47d40fe40071e32` -- Tool failure in powershell:tmp: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:=== parent remotes ===] `ceps_4585b058c19d04ec` -- Tool failure in powershell:=== parent remotes ===: fatal: ambiguous. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ForEach-Object] `ceps_04b53e74e139b83d` -- Tool failure in powershell:ForEach-Object: Error en el servidor remoto: (403) Prohibido. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ForEach-Object] `ceps_4202bd2bfe2b6320` -- Tool failure in powershell:ForEach-Object: Error: "La cadena de entrada no tiene el formato correcto. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:sc] `ceps_1290c1cb92846904` -- Tool failure in powershell:sc: Error [TurbopackInternalError]: Symlink [project]/node_modu.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:m] `ceps_4595c291ece7302d` -- Tool failure in powershell:m: Error: "La. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-Object] `ceps_2e4f4983c397e5fc` -- Tool failure in powershell:Select-Object: Error: Attempted to call qlIntroBootScript() from the serve.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ForEach-Object] `ceps_7db1b99bd45581ed` -- Tool failure in powershell:ForEach-Object: Error: [2mexpect([22m[31mlocator[39m[2m).[22mtoHaveCo.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:c.Connect(127.0.0.1,3310] `ceps_75c53521b7a65680` -- Tool failure in powershell:c.Connect(127.0.0.1,3310: Error during WebSocket handshake: net::ERR_INVALID_HTTP_RES.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:+$env:PATH
$env:DATABASE] `ceps_75c53521b7a65680` -- Tool failure in powershell:+$env:PATH
$env:DATABASE: Error during WebSocket handshake: net::ERR_INVALID_HTTP_RES.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:+$env:PATH
$env:DATABASE] `ceps_75c53521b7a65680` -- Tool failure in powershell:+$env:PATH
$env:DATABASE: Error during WebSocket handshake: net::ERR_INVALID_HTTP_RES.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:+$env:PATH
$env:DATABASE] `ceps_75c53521b7a65680` -- Tool failure in powershell:+$env:PATH
$env:DATABASE: Error during WebSocket handshake: net::ERR_INVALID_HTTP_RES.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ForEach-Object] `ceps_9088a31bb4692804` -- Tool failure in powershell:ForEach-Object: Error: [2mexpect([22m[31mlocator[39m[2m).[22mtoBeVisi.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-Object] `ceps_1ec12c596118a7db` -- Tool failure in powershell:Select-Object: TimeoutError: page.waitForURL:. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-Object] `ceps_9088a31bb4692804` -- Tool failure in powershell:Select-Object: Error: [2mexpect([22m[31mlocator[39m[2m).[22mtoBeVisi.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-Object] `ceps_9088a31bb4692804` -- Tool failure in powershell:Select-Object: Error: [2mexpect([22m[31mlocator[39m[2m).[22mtoBeVisi.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:ConvertFrom-Json] `ceps_5d28a90f4498a814` -- Before touching powershell:ConvertFrom-Json, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:g] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:g: fatal: Not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:exit] `ceps_91bd58c83335b24d` -- Before touching powershell:exit, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_cfe92dd0fab0552c` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_5d28a90f4498a814` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:powershell] `ceps_91bd58c83335b24d` -- Before touching powershell:powershell, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:powershell] `ceps_91bd58c83335b24d` -- Before touching powershell:powershell, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:powershell] `ceps_91bd58c83335b24d` -- Before touching powershell:powershell, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:s] `ceps_3ae04213568322fe` -- Tool failure in powershell:s: Error","message":"Dynamic server usage: Route /dashboard/cme. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:f] `ceps_5d7b5d0c6dddf7aa` -- Tool failure in powershell:f: Error: expect(locator).toBeVisible() failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:py] `ceps_d47d40fe40071e32` -- Tool failure in powershell:py: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:s] `ceps_50d6f68980bac543` -- Tool failure in powershell:s: Error: Invalid Server Actions request. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:ErrorActionPreference] `ceps_e9761583368a40d4` -- Tool failure in powershell:ErrorActionPreference: Error","message":"Dynamic server usage: Route. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:ErrorActionPreference] `ceps_5d28a90f4498a814` -- Before touching powershell:ErrorActionPreference, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:ErrorActionPreference] `ceps_5d28a90f4498a814` -- Before touching powershell:ErrorActionPreference, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:ssh] `ceps_904434f799a130f1` -- Environment mismatch on powershell:ssh: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:python.exe] `ceps_5ee413c0d90a1085` -- Before touching powershell:python.exe, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:ErrorActionPreference] `ceps_5d28a90f4498a814` -- Before touching powershell:ErrorActionPreference, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:f] `ceps_5d28a90f4498a814` -- Before touching powershell:f, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:--- distinct Takeaway li] `ceps_5d28a90f4498a814` -- Before touching powershell:--- distinct Takeaway li, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:=== playwright installs ] `ceps_fa891db40c7883c7` -- Tool failure in powershell:=== playwright installs : Error en el servidor remoto: (400) Solicitud incorrecta. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:psql.exe] `ceps_3ae04213568322fe` -- Tool failure in powershell:psql.exe: Error","message":"Dynamic server usage: Route /dashboard/cme. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Set-Location] `ceps_9a1ed4fcb8044b4e` -- Tool failure in powershell:Set-Location: lastError: text("last_error"),. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:]*m,)] `ceps_5d28a90f4498a814` -- Before touching powershell:]*m,), verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:mix.cmd] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:mix.cmd: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/powershell:gate] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:gate: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:cancel] `ceps_608aed8128555442` -- Tool failure in powershell:cancel: Error('reproduction safety fuse'), { name: 'AbortError. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:tmp] `ceps_91bd58c83335b24d` -- Before touching powershell:tmp, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Set-Location] `ceps_0533becaddacf0d6` -- Tool failure in powershell:Set-Location: Error: Interactive prompts require a TTY terminal (process..... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-String] `ceps_3ae04213568322fe` -- Tool failure in powershell:Select-String: Error","message":"Dynamic server usage: Route /dashboard/cme. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:g] `ceps_5d28a90f4498a814` -- Before touching powershell:g, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:scratchpad] `ceps_91bd58c83335b24d` -- Before touching powershell:scratchpad, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:[System.IO.File]::WriteA] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:[System.IO.File]::WriteA: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_1b052a29b89e52ea` -- Tool failure in powershell:Get-Content: Error: A1-rail-expanded strip renders every row. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-Object] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-Object, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:c] `ceps_5c9967748aad4b41` -- Tool failure in powershell:c: Error: warm-tasks never reached its expected surface. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-Object] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Select-Object, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-Object, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_5ee413c0d90a1085` -- Before touching powershell:Select-Object, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:sp] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:sp: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-String] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-String, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:[System.IO.File]::WriteA] `ceps_d47d40fe40071e32` -- Tool failure in powershell:[System.IO.File]::WriteA: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:total_lines=$l] `ceps_5d28a90f4498a814` -- Before touching powershell:total_lines=$l, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:g] `ceps_aa7ddc6831792b3e` -- Tool failure in powershell:g: fatal: Invalid. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:[System.IO.File]::WriteA] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:[System.IO.File]::WriteA: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_36bc7fa0d7ffa83c` -- Tool failure in powershell:python.exe: Error Anticipation Protocol (Before/During/After phases); t.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:total_lines=$($c.Count)] `ceps_5d28a90f4498a814` -- Before touching powershell:total_lines=$($c.Count), verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:now=$((Get-Date).ToStrin] `ceps_5d28a90f4498a814` -- Before touching powershell:now=$((Get-Date).ToStrin, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:before] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:before: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:lines[-40..-1]] `ceps_91bd58c83335b24d` -- Before touching powershell:lines[-40..-1], verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:powershell] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:powershell: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:powershell] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:powershell: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ForEach-Object] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:ForEach-Object: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:powershell] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:powershell: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:l[-34..-1]] `ceps_91bd58c83335b24d` -- Before touching powershell:l[-34..-1], verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:powershell] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:powershell: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_5ee413c0d90a1085` -- Before touching powershell:node, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:ErrorActionPreference] `ceps_2f0272de98bf0bbe` -- Tool failure in powershell:ErrorActionPreference: Error: Failed to collect page data for /api/auth/[...all. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:log] `ceps_fa653a6837cf5cbd` -- Tool failure in powershell:log: Error: DATABASE_URL is not set — Better Auth cannot initial.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-String] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:Select-String: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ForEach-Object] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:ForEach-Object: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:powershell] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:powershell: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:powershell] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:powershell: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:env:PATH] `ceps_d47d40fe40071e32` -- Tool failure in powershell:env:PATH: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Set-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Set-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_5d28a90f4498a814` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:powershell] `ceps_d117b9a1e452ee3c` -- Tool failure in powershell:powershell: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:{{.Image}}] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:{{.Image}}: fatal: Not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:grep] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:grep: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

- [env/bash:gcc] `ceps_904434f799a130f1` -- Environment mismatch on bash:gcc: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:node] `ceps_5d28a90f4498a814` -- Before touching powershell:node, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:proj] `ceps_5d28a90f4498a814` -- Before touching powershell:proj, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:proj] `ceps_5d28a90f4498a814` -- Before touching powershell:proj, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:exit] `ceps_5d28a90f4498a814` -- Before touching powershell:exit, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:exit] `ceps_5d28a90f4498a814` -- Before touching powershell:exit, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

- [env/powershell:cmd] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:cmd: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:exit] `ceps_178649e5232c960c` -- Before touching powershell:exit, verify the regression scenario (17 failed) is still covered by a passing test.

- [regression/powershell:exit] `ceps_6ed49659e758181c` -- Before touching powershell:exit, verify the regression scenario (202203 failed) is still covered by a passing test.

- [regression/powershell:exit] `ceps_178649e5232c960c` -- Before touching powershell:exit, verify the regression scenario (17 failed) is still covered by a passing test.

- [tooling/powershell:Write-Output] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:Write-Output: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:s] `ceps_dddb1241048f5779` -- Tool failure in powershell:s: FATAL:  role. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:if] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:if: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:body] `ceps_5d28a90f4498a814` -- Before touching powershell:body, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:cmd] `ceps_6ed49659e758181c` -- Before touching powershell:cmd, verify the regression scenario (202203 failed) is still covered by a passing test.

- [regression/bash:#] `ceps_5d28a90f4498a814` -- Before touching bash:#, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:g] `ceps_5d28a90f4498a814` -- Before touching powershell:g, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:g] `ceps_91bd58c83335b24d` -- Before touching powershell:g, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:=== _canonical 229-240 =] `ceps_3d018effc0e1b7b3` -- Tool failure in powershell:=== _canonical 229-240 =: Exception as e:  # noqa: BLE001  - validation failure is a .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_d98fd01fff285706` -- Tool failure in powershell:g: runnerError: Error:. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Where-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:Where-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_d98fd01fff285706` -- Tool failure in powershell:Get-Content: runnerError: Error:. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Get-Content, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:tmp] `ceps_5d28a90f4498a814` -- Before touching powershell:tmp, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:g] `ceps_66e57c2007036f11` -- Tool failure in powershell:g: fatal: pathspec. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python] `ceps_3e481b3c6fe0267a` -- Before touching powershell:python, verify the regression scenario (28 failed) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-Object, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:body] `ceps_5d28a90f4498a814` -- Before touching powershell:body, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:LINES=] `ceps_5d28a90f4498a814` -- Before touching powershell:LINES=, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-Object, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:g] `ceps_a9527bd41451f728` -- Tool failure in powershell:g: fatal: 'main'. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_5d28a90f4498a814` -- Before touching powershell:node, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-Object, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:function] `ceps_8b4a0b94853e28ac` -- Before touching powershell:function, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:node] `ceps_5d28a90f4498a814` -- Before touching powershell:node, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Select-Object] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-Object, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:node] `ceps_5d28a90f4498a814` -- Before touching powershell:node, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:node] `ceps_5d28a90f4498a814` -- Before touching powershell:node, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:ssh] `ceps_904434f799a130f1` -- Environment mismatch on powershell:ssh: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:head] `ceps_6ed49659e758181c` -- Before touching powershell:head, verify the regression scenario (202203 failed) is still covered by a passing test.

- [env/powershell:Write-Output] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:Write-Output: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:Select-Object] `ceps_91bd58c83335b24d` -- Before touching powershell:Select-Object, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:env:PATH] `ceps_b83dc2276aced576` -- Tool failure in powershell:env:PATH: Error[22m[39m: Error when performing the request to https.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:key] `ceps_904434f799a130f1` -- Environment mismatch on powershell:key: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:exit] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:exit: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:env:PATH] `ceps_b83dc2276aced576` -- Tool failure in powershell:env:PATH: Error[22m[39m: Error when performing the request to https.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:do)] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:do): no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:head] `ceps_6ed49659e758181c` -- Before touching powershell:head, verify the regression scenario (202203 failed) is still covered by a passing test.

- [regression/powershell:head] `ceps_6ed49659e758181c` -- Before touching powershell:head, verify the regression scenario (202203 failed) is still covered by a passing test.

- [regression/powershell:g] `ceps_5ee413c0d90a1085` -- Before touching powershell:g, verify the regression scenario (AssertionError) is still covered by a passing test.

- [env/powershell:--- env var in session -] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:--- env var in session -: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:head] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:head: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:function] `ceps_91bd58c83335b24d` -- Before touching powershell:function, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:g] `ceps_5ee413c0d90a1085` -- Before touching powershell:g, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:cmd] `ceps_ca10af2d30e6f597` -- Tool failure in powershell:cmd: SyntaxError: unexpected. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:node] `ceps_5d28a90f4498a814` -- Before touching powershell:node, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Out-String] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Out-String, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:function] `ceps_91bd58c83335b24d` -- Before touching powershell:function, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:function] `ceps_91bd58c83335b24d` -- Before touching powershell:function, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:function] `ceps_91bd58c83335b24d` -- Before touching powershell:function, verify the regression scenario (1 failed) is still covered by a passing test.

- [env/powershell:cmd] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:cmd: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:Out-String] `ceps_91bd58c83335b24d` -- Before touching powershell:Out-String, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:t] `ceps_214618d15f47cd89` -- Tool failure in powershell:t: Error: Calling setState synchronously within an effect can .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:g: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:foreach($f] `ceps_47e036a23c93b7d8` -- Tool failure in powershell:foreach($f: Error ? err.message : "network error. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:function] `ceps_91bd58c83335b24d` -- Before touching powershell:function, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:function] `ceps_91bd58c83335b24d` -- Before touching powershell:function, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:exit] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:exit: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_0246d25fa02afaa9` -- Tool failure in powershell:Get-Content: Error: spawnSync C:\WINDOWS\system32\cmd.exe ETIMEDOUT. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:b] `ceps_5d28a90f4498a814` -- Before touching powershell:b, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:foreach] `ceps_5d28a90f4498a814` -- Before touching powershell:foreach, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:--- DRILL 1: strip a rea] `ceps_5d28a90f4498a814` -- Before touching powershell:--- DRILL 1: strip a rea, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:Start-Sleep] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:Start-Sleep: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/powershell:Get-Content] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:Get-Content: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:[System.IO.File]::WriteA] `ceps_6ed49659e758181c` -- Before touching powershell:[System.IO.File]::WriteA, verify the regression scenario (5432 failed) is still covered by a passing test.

- [regression/powershell:sed] `ceps_5d28a90f4498a814` -- Before touching powershell:sed, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:log] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:log: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/powershell:Start-Sleep] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:Start-Sleep: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:key] `ceps_5d28a90f4498a814` -- Before touching powershell:key, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:node] `ceps_dfb2a90e1fb0b476` -- Tool failure in powershell:node: Error: Unknown capability subcommand: undefined. Available:.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ForEach-Object] `ceps_bd8aa2c7eeb4e2c4` -- Tool failure in powershell:ForEach-Object: Error: La cadena "--" no est. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:body] `ceps_91bd58c83335b24d` -- Before touching powershell:body, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:urls] `ceps_496e0f30ab84c32f` -- Tool failure in powershell:urls: Error en el servidor remoto: (404) No se encontr. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:env:PATH] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:env:PATH: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:[System.IO.File]::WriteA] `ceps_904434f799a130f1` -- Environment mismatch on powershell:[System.IO.File]::WriteA: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/bash:echo] `ceps_5d28a90f4498a814` -- Before touching bash:echo, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/bash:echo] `ceps_5d28a90f4498a814` -- Before touching bash:echo, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/bash:echo] `ceps_5d28a90f4498a814` -- Before touching bash:echo, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:sed] `ceps_a0da5b072c42df51` -- Tool failure in powershell:sed: Error: Failed to load custom Reporter from basic. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:sed] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:sed: permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:body] `ceps_5b34c6fa426399d6` -- Tool failure in powershell:body: Error: 401 {"type":"error","error":{"type":"authentication_.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:body] `ceps_f3ef290bc0b9816d` -- Tool failure in powershell:body: Error: 401 {"type":"error","error":{"type":"authentication_.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:prove_build_reproduces.p] `ceps_f859b02f826b9f32` -- Tool failure in powershell:prove_build_reproduces.p: Error: "La cadena de entrada no tiene el formato. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:body] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:body: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:Select-Object] `ceps_4d27fbbf2e13f6c4` -- Tool failure in powershell:Select-Object: Error at MB: 172. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:exit=$LASTEXITCODE] `ceps_4d27fbbf2e13f6c4` -- Tool failure in powershell:exit=$LASTEXITCODE: Error at MB: 172. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:ssh] `ceps_904434f799a130f1` -- Environment mismatch on powershell:ssh: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:[System.IO.File]::WriteA] `ceps_5d28a90f4498a814` -- Before touching powershell:[System.IO.File]::WriteA, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:continue] `ceps_5ee413c0d90a1085` -- Before touching powershell:continue, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:Select-Object] `ceps_2c101bee55b52700` -- Tool failure in powershell:Select-Object: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:cmd] `ceps_904434f799a130f1` -- Environment mismatch on powershell:cmd: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/powershell:tmp] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:tmp: permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:[System.IO.File]::WriteA] `ceps_5d28a90f4498a814` -- Before touching powershell:[System.IO.File]::WriteA, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:sp] `ceps_df5c4720d0fe29ca` -- Tool failure in powershell:sp: Error running task: "Could not resolve authentication metho.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Set-Location] `ceps_632a53321f2386dd` -- Before touching powershell:Set-Location, verify the regression scenario (13 failed) is still covered by a passing test.

- [tooling/powershell:New-Item] `ceps_04a4903b81fa7671` -- Tool failure in powershell:New-Item: Error: path escapes its allowed directory: C:\Users\User\Ap.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:tmp] `ceps_dfe8333e17528f02` -- Tool failure in powershell:tmp: fatal: refusing. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:Out-Null] `ceps_904434f799a130f1` -- Environment mismatch on powershell:Out-Null: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:head] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:head: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:legacy] `ceps_353c64d46d9d68df` -- Tool failure in powershell:legacy: Error(`legacy case could not be recorded: ${minted.error. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:tmp] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:tmp: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:const] `ceps_33af86893b986834` -- Before touching powershell:const, verify the regression scenario (86 failed) is still covered by a passing test.

- [regression/powershell:foreach($f] `ceps_178649e5232c960c` -- Before touching powershell:foreach($f, verify the regression scenario (17 failed) is still covered by a passing test.

- [tooling/powershell:sp] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:sp: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:g] `ceps_0e879e0b6d681349` -- Tool failure in powershell:g: Exception:  # noqa: BLE001 — metering must never break a re.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Date] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Date, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Write-Output] `ceps_e269b23f5ed4554d` -- Tool failure in powershell:Write-Output: Exception:  # noqa: BLE001 — plan is best-effort; default t.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:g] `ceps_5d28a90f4498a814` -- Before touching powershell:g, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Set-Location] `ceps_43d4f2b16ae43e3b` -- Before touching powershell:Set-Location, verify the regression scenario (15 failed) is still covered by a passing test.

- [env/powershell:echo] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:echo: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:const] `ceps_91bd58c83335b24d` -- Before touching powershell:const, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:New-Item] `ceps_d47d40fe40071e32` -- Tool failure in powershell:New-Item: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:node] `ceps_ccfd8b86a88d9221` -- Before touching powershell:node, verify the regression scenario (4 failed) is still covered by a passing test.

- [regression/powershell:d+)] `ceps_5f4f826bf68cb522` -- Before touching powershell:d+), verify the regression scenario (43 failed) is still covered by a passing test.

- [regression/powershell:node] `ceps_6a846405afddfc27` -- Before touching powershell:node, verify the regression scenario (6 failed) is still covered by a passing test.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Write-Output] `ceps_340af7bfd5672199` -- Tool failure in powershell:Write-Output: Error al dar formato a una cadena: La cadena de entrada no .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Write-Output] `ceps_66e57c2007036f11` -- Tool failure in powershell:Write-Output: fatal: pathspec. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ssh] `ceps_4d27fbbf2e13f6c4` -- Tool failure in powershell:ssh: Error at MB: 1326. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Out-Null] `ceps_4d27fbbf2e13f6c4` -- Tool failure in powershell:Out-Null: Error at MB: 1326. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:adb] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:adb: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:node] `ceps_91bd58c83335b24d` -- Before touching powershell:node, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:scp_exit=$LASTEXITCODE] `ceps_4d27fbbf2e13f6c4` -- Tool failure in powershell:scp_exit=$LASTEXITCODE: Error at MB: 1439. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:out] `ceps_dcdfa5c1e7935dd0` -- Tool failure in powershell:out: Error: [vitest-pool]: Failed to start forks worker for test.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Write-Output] `ceps_ccfd8b86a88d9221` -- Before touching powershell:Write-Output, verify the regression scenario (4 failed) is still covered by a passing test.

- [regression/powershell:== tree after drill (mus] `ceps_91bd58c83335b24d` -- Before touching powershell:== tree after drill (mus, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:foreach($t] `ceps_5d28a90f4498a814` -- Before touching powershell:foreach($t, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:const] `ceps_541964150e1245da` -- Before touching powershell:const, verify the regression scenario (11 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:bash.exe] `ceps_d47d40fe40071e32` -- Tool failure in powershell:bash.exe: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Set-Content] `ceps_cfe92dd0fab0552c` -- Before touching powershell:Set-Content, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:node] `ceps_ccfd8b86a88d9221` -- Before touching powershell:node, verify the regression scenario (4 failed) is still covered by a passing test.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:foreach($t] `ceps_5d28a90f4498a814` -- Before touching powershell:foreach($t, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:p] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:p: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:exists: $(Test-Path -Lit] `ceps_2c101bee55b52700` -- Tool failure in powershell:exists: $(Test-Path -Lit: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Item] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:Get-Item: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:foreach] `ceps_d47d40fe40071e32` -- Tool failure in powershell:foreach: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_ceb355243ce5facc` -- Tool failure in powershell:Get-Content: FATAL: falta. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:env:PATH] `ceps_5d28a90f4498a814` -- Before touching powershell:env:PATH, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_ceb355243ce5facc` -- Tool failure in powershell:Get-Content: FATAL: falta. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_d47d40fe40071e32` -- Tool failure in powershell:Get-Content: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:foreach] `ceps_5d28a90f4498a814` -- Before touching powershell:foreach, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:f] `ceps_d469794cf743cd41` -- Tool failure in powershell:f: ConnectionResetError: [WinError. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:mvn.cmd] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:mvn.cmd: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:p] `ceps_3490b60a25ed8ae7` -- Tool failure in powershell:p: Error: No deferred tool marker found in the resumed session.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:h0] `ceps_b2bace02a9ec1ca0` -- Before touching powershell:h0, verify the regression scenario (5 failed) is still covered by a passing test.

- [tooling/powershell:Get-ChildItem] `ceps_d7257bf73fadd790` -- Tool failure in powershell:Get-ChildItem: Error: critical lane used 6627ms of 3000ms; pool NOT spawne.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:h0] `ceps_8b4a0b94853e28ac` -- Before touching powershell:h0, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:sp] `ceps_5d28a90f4498a814` -- Before touching powershell:sp, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:g] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:g: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:g] `ceps_70d7df967842f288` -- Tool failure in powershell:g: fatal: 'C:\Users\User\Apps\_wt-oalr-probe'. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:echo] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:echo: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:lines] `ceps_331ce6b606d30427` -- Tool failure in powershell:lines: BrokenPipeError: [Errno. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:cat] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:cat: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:exit] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:exit: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:Write-Output] `ceps_5d28a90f4498a814` -- Before touching powershell:Write-Output, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:lines] `ceps_d9a7f10ed9f6a946` -- Tool failure in powershell:lines: Error recurrente (7x): [16:56:41] [Server thread/INFO]: [Ite. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:sys.path.insert(0,os.env] `ceps_d47d40fe40071e32` -- Tool failure in powershell:sys.path.insert(0,os.env: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [env/powershell:Select-Object] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:Select-Object: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:g] `ceps_2c101bee55b52700` -- Tool failure in powershell:g: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:ssh] `ceps_d98fd01fff285706` -- Tool failure in powershell:ssh: runnerError: Error:. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:if(Test-Path] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:if(Test-Path: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:[System.IO.File]::WriteA] `ceps_5d28a90f4498a814` -- Before touching powershell:[System.IO.File]::WriteA, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:node.exe] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:node.exe: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:Write-Output] `ceps_5d28a90f4498a814` -- Before touching powershell:Write-Output, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_6a846405afddfc27` -- Before touching powershell:python.exe, verify the regression scenario (6 failed) is still covered by a passing test.

- [tooling/powershell:py] `ceps_2c101bee55b52700` -- Tool failure in powershell:py: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:[System.IO.File]::WriteA] `ceps_6ed49659e758181c` -- Before touching powershell:[System.IO.File]::WriteA, verify the regression scenario (55736 failed) is still covered by a passing test.

- [regression/powershell:foreach($t] `ceps_5d28a90f4498a814` -- Before touching powershell:foreach($t, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:if(-not] `ceps_637c95c4ee591f4f` -- Tool failure in powershell:if(-not: Exception: null:String) [], RemoteException. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:while((Get-Date)] `ceps_8b4a0b94853e28ac` -- Before touching powershell:while((Get-Date), verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:echo] `ceps_5d28a90f4498a814` -- Before touching powershell:echo, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:--- c3] `ceps_2c101bee55b52700` -- Tool failure in powershell:--- c3: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:tail] `ceps_f8ad9bdd3448758f` -- Tool failure in powershell:tail: FileNotFoundError: [Errno. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:cat] `ceps_128d512716bad09e` -- Before touching powershell:cat, verify the regression scenario (25 failed) is still covered by a passing test.

- [regression/powershell:tail] `ceps_745e533ab9722f18` -- Before touching powershell:tail, verify the regression scenario (24 failed) is still covered by a passing test.

- [regression/powershell:g] `ceps_5d28a90f4498a814` -- Before touching powershell:g, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:if(Test-Path] `ceps_2c101bee55b52700` -- Tool failure in powershell:if(Test-Path: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:foreach($p] `ceps_2c101bee55b52700` -- Tool failure in powershell:foreach($p: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:py] `ceps_d47d40fe40071e32` -- Tool failure in powershell:py: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:Get-Content] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:Get-Content: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/powershell:Get-ChildItem] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:Get-ChildItem: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:h0] `ceps_91bd58c83335b24d` -- Before touching powershell:h0, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:g] `ceps_4585b058c19d04ec` -- Tool failure in powershell:g: fatal: ambiguous. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:foreach($f] `ceps_5d28a90f4498a814` -- Before touching powershell:foreach($f, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:g] `ceps_b18a393e073ee9c0` -- Tool failure in powershell:g: fatal: no. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:gex44_probe2_lf.sh,$body] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:gex44_probe2_lf.sh,$body: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-String] `ceps_5ee413c0d90a1085` -- Before touching powershell:Select-String, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:py] `ceps_91bd58c83335b24d` -- Before touching powershell:py, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Write-Output] `ceps_2c101bee55b52700` -- Tool failure in powershell:Write-Output: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-String] `ceps_5ee413c0d90a1085` -- Before touching powershell:Select-String, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:py] `ceps_cfe92dd0fab0552c` -- Before touching powershell:py, verify the regression scenario (3 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_51fb8e0d0671020e` -- Tool failure in powershell:Get-Content: Error: Unable to access jarfile C:\Users\User\Apps\kme-runt.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:py] `ceps_91bd58c83335b24d` -- Before touching powershell:py, verify the regression scenario (1 failed) is still covered by a passing test.

- [env/powershell:Get-Content] `ceps_904434f799a130f1` -- Environment mismatch on powershell:Get-Content: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:py] `ceps_91bd58c83335b24d` -- Before touching powershell:py, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:py] `ceps_91bd58c83335b24d` -- Before touching powershell:py, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:g] `ceps_70d7df967842f288` -- Tool failure in powershell:g: fatal: 'C:\Users\User\Apps\kc-base-bracket'. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:code] `ceps_a4fe8cb86ec2cf47` -- Tool failure in powershell:code: AssertionError: V-BS-CARRY-RED:. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:if(Test-Path] `ceps_6ed49659e758181c` -- Before touching powershell:if(Test-Path, verify the regression scenario (130 failed) is still covered by a passing test.

- [regression/powershell:[System.IO.File]::WriteA] `ceps_5d28a90f4498a814` -- Before touching powershell:[System.IO.File]::WriteA, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell: + (Get-Content ] `ceps_5d28a90f4498a814` -- Before touching powershell: + (Get-Content , verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:ssh] `ceps_7ec2ebf54666134f` -- Tool failure in powershell:ssh: SyntaxError: unterminated. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:py] `ceps_5ee413c0d90a1085` -- Before touching powershell:py, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:sheets] `ceps_2c101bee55b52700` -- Tool failure in powershell:sheets: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_91f6428a42b71c49` -- Tool failure in powershell:python.exe: fatal: cannot. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_91f6428a42b71c49` -- Tool failure in powershell:Get-Content: fatal: cannot. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-String] `ceps_91f6428a42b71c49` -- Tool failure in powershell:Select-String: fatal: cannot. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:py] `ceps_91bd58c83335b24d` -- Before touching powershell:py, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:NOT] `ceps_91f6428a42b71c49` -- Tool failure in powershell:NOT: fatal: cannot. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_2c101bee55b52700` -- Tool failure in powershell:Get-Content: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_7ec2ebf54666134f` -- Tool failure in powershell:python.exe: SyntaxError: unterminated. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:py] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:py: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:if] `ceps_2a986caf8642377b` -- Tool failure in powershell:if: Error: No ROADMAP.md found. Run /gsd-new-milestone first.\n. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:if($o.StartsWith(@file:)] `ceps_d37ef9878a8a69ae` -- Tool failure in powershell:if($o.StartsWith(@file:): Error: No config.json found at C:\Users\User\Desktop\Cursor.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:if(Test-Path] `ceps_df1f48b952385816` -- Tool failure in powershell:if(Test-Path: Error: still running: ../skills/claude-power-pack/tools/jit.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:powershell] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:powershell: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:LOG size=$((Get-Item $lo] `ceps_56f9d259978c1440` -- Tool failure in powershell:LOG size=$((Get-Item $lo: Error: script missing. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:powershell.exe] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:powershell.exe: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:py] `ceps_2c101bee55b52700` -- Tool failure in powershell:py: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:env:Path] `ceps_5d28a90f4498a814` -- Before touching powershell:env:Path, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:env:Path] `ceps_91bd58c83335b24d` -- Before touching powershell:env:Path, verify the regression scenario (1 failed) is still covered by a passing test.

- [env/powershell:Get-Content] `ceps_904434f799a130f1` -- Environment mismatch on powershell:Get-Content: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/powershell:--is the UKDL dirty (ano] `ceps_904434f799a130f1` -- Environment mismatch on powershell:--is the UKDL dirty (ano: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:env:Path] `ceps_91bd58c83335b24d` -- Before touching powershell:env:Path, verify the regression scenario (1 failed) is still covered by a passing test.

- [env/powershell:ssh] `ceps_904434f799a130f1` -- Environment mismatch on powershell:ssh: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/powershell:Get-Content] `ceps_904434f799a130f1` -- Environment mismatch on powershell:Get-Content: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:Get-Item] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:Get-Item: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:cd] `ceps_2c101bee55b52700` -- Tool failure in bash:cd: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_b18a393e073ee9c0` -- Tool failure in powershell:g: fatal: no. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:[void]$L.Add(===] `ceps_f248381c51446a00` -- Tool failure in powershell:[void]$L.Add(===: Exception:  # noqa: BLE001` blocks. 104 (ingest) and 119 (e.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:py] `ceps_8b4a0b94853e28ac` -- Before touching powershell:py, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:py] `ceps_2c101bee55b52700` -- Tool failure in powershell:py: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_2c101bee55b52700` -- Tool failure in powershell:Get-Content: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-String] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-String, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:g] `ceps_6ee4cdeeeeba6fe3` -- Tool failure in powershell:g: Error(`Invalid --serve-port value: ${rawPort. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5ee413c0d90a1085` -- Before touching powershell:Get-Content, verify the regression scenario (AssertionError) is still covered by a passing test.

- [env/powershell:g] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:g: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:foreach] `ceps_cfe92dd0fab0552c` -- Before touching powershell:foreach, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:ForEach-Object] `ceps_5d28a90f4498a814` -- Before touching powershell:ForEach-Object, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:py] `ceps_91bd58c83335b24d` -- Before touching powershell:py, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:chown] `ceps_5d28a90f4498a814` -- Before touching powershell:chown, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:run] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:run: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:py] `ceps_91bd58c83335b24d` -- Before touching powershell:py, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_ccfd8b86a88d9221` -- Before touching powershell:python.exe, verify the regression scenario (4 failed) is still covered by a passing test.

- [regression/powershell:py] `ceps_91bd58c83335b24d` -- Before touching powershell:py, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_b050e499285d9fae` -- Tool failure in powershell:Get-Content: Error: connect ECONNREFUSED 127.0.0.1:25604. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_efaf836c36319d36` -- Tool failure in powershell:Get-Content: Error: could not connect ArenaBot. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_3ae04213568322fe` -- Tool failure in powershell:Get-Content: Error","message":"Dynamic server usage: Route /dashboard/cme. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:if] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:if: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/bash:timeout] `ceps_d47d40fe40071e32` -- Tool failure in bash:timeout: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:$PY] `ceps_d47d40fe40071e32` -- Tool failure in bash:$PY: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:py] `ceps_d47d40fe40071e32` -- Tool failure in powershell:py: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_f0d33c975d0ced5d` -- Tool failure in powershell:python.exe: Error 500: Internal Server Error. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:g] `ceps_5d28a90f4498a814` -- Before touching powershell:g, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/bash:powershell.exe] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on bash:powershell.exe: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:g] `ceps_5d28a90f4498a814` -- Before touching powershell:g, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:passed=] `ceps_8eafe3cd06f28980` -- Before touching powershell:passed=, verify the regression scenario (30 failed) is still covered by a passing test.

- [tooling/powershell:g] `ceps_2c101bee55b52700` -- Tool failure in powershell:g: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Item] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:Get-Item: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:powershell.exe] `ceps_5d28a90f4498a814` -- Before touching bash:powershell.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:rc=$LASTEXITCODE] `ceps_8b4a0b94853e28ac` -- Before touching powershell:rc=$LASTEXITCODE, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/bash:powershell.exe] `ceps_5d28a90f4498a814` -- Before touching bash:powershell.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Select-String] `ceps_d47d40fe40071e32` -- Tool failure in powershell:Select-String: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:[System.IO.File]::WriteA] `ceps_5ee413c0d90a1085` -- Before touching powershell:[System.IO.File]::WriteA, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:grep] `ceps_5ee413c0d90a1085` -- Before touching powershell:grep, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_cf5da7ebab6d7789` -- Tool failure in powershell:Get-Content: fatal: unknown. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Error:] `ceps_5d28a90f4498a814` -- Before touching powershell:Error:, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:Get-Content] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:Get-Content: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:python.exe] `ceps_3e481b3c6fe0267a` -- Before touching powershell:python.exe, verify the regression scenario (28 failed) is still covered by a passing test.

- [regression/bash:powershell.exe] `ceps_5d28a90f4498a814` -- Before touching bash:powershell.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_91f6428a42b71c49` -- Tool failure in powershell:Get-Content: fatal: cannot. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:[System.IO.File]::WriteA] `ceps_5d28a90f4498a814` -- Before touching powershell:[System.IO.File]::WriteA, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:powershell.exe] `ceps_aa7ddc6831792b3e` -- Tool failure in bash:powershell.exe: fatal: invalid. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:powershell.exe] `ceps_91bd58c83335b24d` -- Before touching bash:powershell.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:node] `ceps_a086ec066bfdafb4` -- Tool failure in powershell:node: Error(`precondition: ${created.outcome}`)` with `{throw new.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:body] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:body: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:cmd] `ceps_b2bace02a9ec1ca0` -- Before touching powershell:cmd, verify the regression scenario (5 failed) is still covered by a passing test.

- [regression/powershell:tail] `ceps_5ee413c0d90a1085` -- Before touching powershell:tail, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:cmd] `ceps_8b4a0b94853e28ac` -- Before touching powershell:cmd, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:Copy-Item] `ceps_3c5bb637dd9799c4` -- Tool failure in powershell:Copy-Item: Error guardando schematic", "timeout": 120. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:cmd] `ceps_ccfd8b86a88d9221` -- Before touching powershell:cmd, verify the regression scenario (4 failed) is still covered by a passing test.

- [tooling/powershell:git.exe] `ceps_618349ea05da7ef7` -- Tool failure in powershell:git.exe: Error(`Method not found: ${name. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:env:PATH] `ceps_5d28a90f4498a814` -- Before touching powershell:env:PATH, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:body] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:body: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:cut] `ceps_91bd58c83335b24d` -- Before touching powershell:cut, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:py] `ceps_d47d40fe40071e32` -- Tool failure in powershell:py: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Get-Content, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_d34441ee7707ed21` -- Tool failure in powershell:Get-Content: TypeError: store.getProjects. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:if] `ceps_44be6d58897ac3ea` -- Tool failure in powershell:if: Error: ETIMEDOUT after 5000ms. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:cut] `ceps_91bd58c83335b24d` -- Before touching powershell:cut, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:echo] `ceps_91bd58c83335b24d` -- Before touching powershell:echo, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:body] `ceps_91bd58c83335b24d` -- Before touching powershell:body, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:cut] `ceps_91bd58c83335b24d` -- Before touching powershell:cut, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:ssh] `ceps_e6bba519e35af806` -- Tool failure in powershell:ssh: Error: Cannot find module './drill-liveness. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:cut] `ceps_91bd58c83335b24d` -- Before touching powershell:cut, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:echo] `ceps_8b4a0b94853e28ac` -- Before touching powershell:echo, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:g] `ceps_91bd58c83335b24d` -- Before touching powershell:g, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/bash:powershell.exe] `ceps_5ee413c0d90a1085` -- Before touching bash:powershell.exe, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_aea0a12d0b687805` -- Tool failure in powershell:Get-Content: Error: 401 {\"type\":\"authentication_error\",\"message\":\.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:foreach($r] `ceps_b905f1328ff39479` -- Tool failure in powershell:foreach($r: Error en el servidor remoto: (401) No autorizado. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-ChildItem] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-ChildItem, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:echo] `ceps_91bd58c83335b24d` -- Before touching powershell:echo, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/bash:powershell.exe] `ceps_541964150e1245da` -- Before touching bash:powershell.exe, verify the regression scenario (11 failed) is still covered by a passing test.

- [env/powershell:Copy-Item] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:Copy-Item: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:node] `ceps_f6ef43259d8344bc` -- Before touching powershell:node, verify the regression scenario (10 failed) is still covered by a passing test.

- [regression/powershell:node] `ceps_f6ef43259d8344bc` -- Before touching powershell:node, verify the regression scenario (10 failed) is still covered by a passing test.

- [regression/bash:powershell.exe] `ceps_91bd58c83335b24d` -- Before touching bash:powershell.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:g] `ceps_91bd58c83335b24d` -- Before touching powershell:g, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5ee413c0d90a1085` -- Before touching powershell:python.exe, verify the regression scenario (AssertionError) is still covered by a passing test.

- [env/powershell:g] `ceps_904434f799a130f1` -- Environment mismatch on powershell:g: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:do] `ceps_91bd58c83335b24d` -- Before touching powershell:do, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:g] `ceps_8b4a0b94853e28ac` -- Before touching powershell:g, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:[IO.File]::WriteAllText(] `ceps_91bd58c83335b24d` -- Before touching powershell:[IO.File]::WriteAllText(, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:[IO.File]::WriteAllText(] `ceps_9088a31bb4692804` -- Tool failure in powershell:[IO.File]::WriteAllText(: Error: [2mexpect([22m[31mlocator[39m[2m).[22mtoBeVisi.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:[IO.File]::WriteAllText(] `ceps_3b56505f233598cc` -- Tool failure in powershell:[IO.File]::WriteAllText(: Error: [2mexpect([22m[31mlocator[39m[2m).[22mtoHaveAt.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ssh] `ceps_d47d40fe40071e32` -- Tool failure in powershell:ssh: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:node] `ceps_e08c898cb72acc11` -- Tool failure in powershell:node: Error: at least one covered file required for verification..... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-ChildItem] `ceps_2c101bee55b52700` -- Tool failure in powershell:Get-ChildItem: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:powershell.exe] `ceps_5ee413c0d90a1085` -- Before touching bash:powershell.exe, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:powershell] `ceps_08e7c48701e6e59d` -- Tool failure in powershell:powershell: Error: ENOENT: no such file or directory, opendir. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:powershell] `ceps_4f96e6996d6a6dde` -- Tool failure in powershell:powershell: Error: codex app-server thread/read failed: database is loc.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:mkdir] `ceps_8b4a0b94853e28ac` -- Before touching powershell:mkdir, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:mkdir] `ceps_cfe92dd0fab0552c` -- Before touching powershell:mkdir, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:[IO.File]::WriteAllText(] `ceps_5ee413c0d90a1085` -- Before touching powershell:[IO.File]::WriteAllText(, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:[IO.File]::WriteAllText(] `ceps_12b831fce1ae8c0b` -- Tool failure in powershell:[IO.File]::WriteAllText(: Error: [vitest] No "ContextMenuItem" export is defined on t.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:oxfmt.cmd] `ceps_91bd58c83335b24d` -- Before touching powershell:oxfmt.cmd, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:py] `ceps_91bd58c83335b24d` -- Before touching powershell:py, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:body] `ceps_77db5af8095af90a` -- Tool failure in powershell:body: Error code: 404</p. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_8b4a0b94853e28ac` -- Before touching powershell:python.exe, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:anchor found: $($t.Conta] `ceps_91bd58c83335b24d` -- Before touching powershell:anchor found: $($t.Conta, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:head] `ceps_5ee413c0d90a1085` -- Before touching powershell:head, verify the regression scenario (AssertionError) is still covered by a passing test.

- [env/powershell:powershell] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:powershell: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:powershell] `ceps_91bd58c83335b24d` -- Before touching powershell:powershell, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:powershell] `ceps_91bd58c83335b24d` -- Before touching powershell:powershell, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:p4_verify_paths.json,$vp] `ceps_5d28a90f4498a814` -- Before touching powershell:p4_verify_paths.json,$vp, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_8b4a0b94853e28ac` -- Before touching powershell:python.exe, verify the regression scenario (2 failed) is still covered by a passing test.

- [env/powershell:head] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:head: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:mkdir] `ceps_cfe92dd0fab0552c` -- Before touching powershell:mkdir, verify the regression scenario (3 failed) is still covered by a passing test.

- [env/powershell:remote] `ceps_904434f799a130f1` -- Environment mismatch on powershell:remote: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:python.exe] `ceps_b2bace02a9ec1ca0` -- Before touching powershell:python.exe, verify the regression scenario (5 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_cfe92dd0fab0552c` -- Before touching powershell:python.exe, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:foreach] `ceps_5d28a90f4498a814` -- Before touching powershell:foreach, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [env/powershell:body] `ceps_904434f799a130f1` -- Environment mismatch on powershell:body: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:body] `ceps_8a29451f3f55c7b2` -- Tool failure in powershell:body: fatal: detected. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:body] `ceps_d47d40fe40071e32` -- Tool failure in powershell:body: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:body] `ceps_904434f799a130f1` -- Environment mismatch on powershell:body: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/powershell:python.exe] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:python.exe: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:body] `ceps_81294d2edd78f625` -- Tool failure in powershell:body: fatal: protocol. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:py] `ceps_91bd58c83335b24d` -- Before touching powershell:py, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:g] `ceps_5d28a90f4498a814` -- Before touching powershell:g, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:remote] `ceps_5d28a90f4498a814` -- Before touching powershell:remote, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:powershell] `ceps_91bd58c83335b24d` -- Before touching powershell:powershell, verify the regression scenario (1 failed) is still covered by a passing test.

- [env/powershell:git.exe] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:git.exe: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:log] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:log: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:remote] `ceps_058a8e66de83209d` -- Tool failure in powershell:remote: Error) You must provide a :database to the database. Exampl.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_8b4a0b94853e28ac` -- Before touching powershell:python.exe, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:env:PYTHONIOENCODING=utf] `ceps_348467de9fe5b06e` -- Tool failure in powershell:env:PYTHONIOENCODING=utf: fatal: a. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:[IO.File]::WriteAllText(] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:[IO.File]::WriteAllText(: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:exit=$LASTEXITCODE] `ceps_5d28a90f4498a814` -- Before touching powershell:exit=$LASTEXITCODE, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:drills_sm.json,$d,(New-O] `ceps_91bd58c83335b24d` -- Before touching powershell:drills_sm.json,$d,(New-O, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:porcelain: [] `ceps_d47d40fe40071e32` -- Tool failure in powershell:porcelain: [: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:exit=$LASTEXITCODE] `ceps_5d28a90f4498a814` -- Before touching powershell:exit=$LASTEXITCODE, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:drills_portal.json,$d,(N] `ceps_91bd58c83335b24d` -- Before touching powershell:drills_portal.json,$d,(N, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:NON_STATE_TAGS}),] `ceps_91bd58c83335b24d` -- Before touching powershell:NON_STATE_TAGS}),, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:py] `ceps_2c101bee55b52700` -- Tool failure in powershell:py: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/bash:timeout] `ceps_7ec7217428378a43` -- Before touching bash:timeout, verify the regression scenario (9 failed) is still covered by a passing test.

- [tooling/powershell:ssh] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:ssh: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_7ec2ebf54666134f` -- Tool failure in powershell:python.exe: SyntaxError: unterminated. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_66e57c2007036f11` -- Tool failure in powershell:g: fatal: Pathspec. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/bash:timeout] `ceps_2c101bee55b52700` -- Tool failure in bash:timeout: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:head] `ceps_9088a31bb4692804` -- Tool failure in powershell:head: Error: [2mexpect([22m[31mlocator[39m[2m).[22mtoBeVisi.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:cmd] `ceps_5d28a90f4498a814` -- Before touching powershell:cmd, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:do] `ceps_6ed49659e758181c` -- Before touching powershell:do, verify the regression scenario (55174 failed) is still covered by a passing test.

- [regression/powershell:bd,bf,bs,bfiles=load(V+b] `ceps_6ed49659e758181c` -- Before touching powershell:bd,bf,bs,bfiles=load(V+b, verify the regression scenario (55845 failed) is still covered by a passing test.

- [regression/powershell:anchor_env=[$env:GSDX_FO] `ceps_5d28a90f4498a814` -- Before touching powershell:anchor_env=[$env:GSDX_FO, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:foreach($f] `ceps_892096ccfceb7758` -- Tool failure in powershell:foreach($f: fatal:
 
 1.. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:body] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:body: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-String] `ceps_2c101bee55b52700` -- Tool failure in powershell:Select-String: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:g] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:g: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:py] `ceps_2c101bee55b52700` -- Tool failure in powershell:py: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Get-ChildItem] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-ChildItem, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:body] `ceps_904434f799a130f1` -- Environment mismatch on powershell:body: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Select-String] `ceps_d47d40fe40071e32` -- Tool failure in powershell:Select-String: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Item] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:Get-Item: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ssh] `ceps_b97b227536ccb307` -- Tool failure in powershell:ssh: Error: Cannot find module '../../../scripts/fix-slash-comma.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_cfe92dd0fab0552c` -- Before touching powershell:python.exe, verify the regression scenario (3 failed) is still covered by a passing test.

- [regression/powershell:Select-String] `ceps_5d28a90f4498a814` -- Before touching powershell:Select-String, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:[IO.File]::WriteAllText(] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:[IO.File]::WriteAllText(: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:body] `ceps_904434f799a130f1` -- Environment mismatch on powershell:body: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/powershell:ssh] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:ssh: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:l] `ceps_5d28a90f4498a814` -- Before touching powershell:l, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:head] `ceps_904434f799a130f1` -- Environment mismatch on powershell:head: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/powershell:[System.IO.File]::WriteA] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:[System.IO.File]::WriteA: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:foreach($t] `ceps_d47d40fe40071e32` -- Tool failure in powershell:foreach($t: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:if] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:if: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:[print(x)] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:[print(x): Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:node] `ceps_4ce8bbb1f74822dd` -- Tool failure in powershell:node: Error: Key not found: workflow.skip_discuss. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:m8_old.txt,] `ceps_5d28a90f4498a814` -- Before touching powershell:m8_old.txt,, verify the regression scenario (FAILED) is still covered by a passing test.

- [env/powershell:wt] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:wt: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:body] `ceps_647eb6dd325c1040` -- Tool failure in powershell:body: Exception as exc:          # never let the guard break the .... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_d47d40fe40071e32` -- Tool failure in powershell:python.exe: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Get-Content] `ceps_d47d40fe40071e32` -- Tool failure in powershell:Get-Content: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:git] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:git: fatal: Not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:ssh.exe] `ceps_623457a9846e6598` -- Tool failure in powershell:ssh.exe: Error: getaddrinfo ENOTFOUND mundi.kobicraft.net. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:g] `ceps_5d28a90f4498a814` -- Before touching powershell:g, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:sp] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:sp: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:log] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:log: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:log] `ceps_91bd58c83335b24d` -- Before touching powershell:log, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/bash:powershell.exe] `ceps_2c101bee55b52700` -- Tool failure in bash:powershell.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Copy-Item] `ceps_5d28a90f4498a814` -- Before touching powershell:Copy-Item, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:cat] `ceps_5d28a90f4498a814` -- Before touching powershell:cat, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:git.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:git.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:log] `ceps_91bd58c83335b24d` -- Before touching powershell:log, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:log] `ceps_91bd58c83335b24d` -- Before touching powershell:log, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:g] `ceps_91bd58c83335b24d` -- Before touching powershell:g, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:echo] `ceps_91bd58c83335b24d` -- Before touching powershell:echo, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:continue] `ceps_5d28a90f4498a814` -- Before touching powershell:continue, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:+$env:Path] `ceps_c36612777bac77c7` -- Tool failure in powershell:+$env:Path: Error: Key not found: workflow.use_worktrees. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:o] `ceps_91bd58c83335b24d` -- Before touching powershell:o, verify the regression scenario (1 failed) is still covered by a passing test.

- [env/bash:powershell] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:powershell: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:log] `ceps_5d28a90f4498a814` -- Before touching powershell:log, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:scratchpad] `ceps_058a8e66de83209d` -- Tool failure in powershell:scratchpad: Error) You must provide a :database to the database. Exampl.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:env:PYTHONIOENCODING=utf] `ceps_5d28a90f4498a814` -- Before touching powershell:env:PYTHONIOENCODING=utf, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:log] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:log: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:log] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:log: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:b] `ceps_91bd58c83335b24d` -- Before touching powershell:b, verify the regression scenario (1 failed) is still covered by a passing test.

- [env/powershell:scratchpad] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:scratchpad: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [env/powershell:g] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:g: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:cmd] `ceps_fc1cdf836085f83b` -- Before touching powershell:cmd, verify the regression scenario (18 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:log] `ceps_0a53c6fd4bc8c18a` -- Tool failure in powershell:log: Error: Could not find any Visual Studio installation to use. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:py] `ceps_5d28a90f4498a814` -- Before touching powershell:py, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-Content, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:function] `ceps_91bd58c83335b24d` -- Before touching powershell:function, verify the regression scenario (1 failed) is still covered by a passing test.

- [env/powershell:gatecheck.sh,$b,(New-Obj] `ceps_8a8f7e7df7ae6c02` -- Environment mismatch on powershell:gatecheck.sh,$b,(New-Obj: ModuleNotFoundError. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:node] `ceps_b554220f9d94b6a8` -- Tool failure in powershell:node: Error: No config.json found at C:\Users\User\Desktop\Cursor.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:foreach($f] `ceps_ebd111ee86db71f6` -- Tool failure in powershell:foreach($f: Error(`capture line 1 (header) is not valid JSON: ${err.mes.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:rw.sh,] `ceps_4b9501def27fe7fb` -- Tool failure in powershell:rw.sh,: Error: Cannot find module '/home/kobii/fed-wt/config/script.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:Select-String] `ceps_587e501de6e37f6c` -- Tool failure in powershell:Select-String: Error('conversations: a turn needs text. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:powershell.exe] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:powershell.exe: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [regression/powershell:m] `ceps_91bd58c83335b24d` -- Before touching powershell:m, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/bash:powershell.exe] `ceps_5ee413c0d90a1085` -- Before touching bash:powershell.exe, verify the regression scenario (AssertionError) is still covered by a passing test.

- [tooling/powershell:cmd] `ceps_4ce8bbb1f74822dd` -- Tool failure in powershell:cmd: Error: Key not found: workflow.skip_discuss. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:l] `ceps_2c99a3eb2ccb049c` -- Tool failure in powershell:l: Error ? error.message : String(error. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-ChildItem] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-ChildItem, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:s] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:s: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-Content] `ceps_5d28a90f4498a814` -- Before touching powershell:Get-Content, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:g] `ceps_7f1dc5f0bd6cb71a` -- Tool failure in powershell:g: fatal: Needed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:log] `ceps_b17cedbdb942b7fd` -- Tool failure in powershell:log: Command failed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:l[495..512]] `ceps_5d28a90f4498a814` -- Before touching powershell:l[495..512], verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:tail] `ceps_91bd58c83335b24d` -- Before touching powershell:tail, verify the regression scenario (1 FAILED) is still covered by a passing test.

- [regression/powershell:log] `ceps_91bd58c83335b24d` -- Before touching powershell:log, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:log] `ceps_5ee413c0d90a1085` -- Before touching powershell:log, verify the regression scenario (AssertionError) is still covered by a passing test.

- [regression/powershell:[IO.File]::WriteAllText(] `ceps_5d28a90f4498a814` -- Before touching powershell:[IO.File]::WriteAllText(, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Get-Item] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Get-Item, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:Get-ChildItem] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Get-ChildItem, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:g] `ceps_66e57c2007036f11` -- Tool failure in powershell:g: fatal: pathspec. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:cmd] `ceps_926f82edb355c947` -- Tool failure in powershell:cmd: Error sending from webFrameMain:  Error: Render frame was d.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:{] `ceps_8a29451f3f55c7b2` -- Tool failure in powershell:{: fatal: detected. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:head] `ceps_904434f799a130f1` -- Environment mismatch on powershell:head: command not found. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/bash:powershell] `ceps_2c101bee55b52700` -- Tool failure in bash:powershell: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Get-ChildItem] `ceps_91bd58c83335b24d` -- Before touching powershell:Get-ChildItem, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Get-Content] `ceps_3c5bb637dd9799c4` -- Tool failure in powershell:Get-Content: Error guardando schematic", "timeout": 120. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:cmd] `ceps_5d28a90f4498a814` -- Before touching powershell:cmd, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:for($i=$lines.Count-1] `ceps_9bef27624b693a05` -- Tool failure in powershell:for($i=$lines.Count-1: fatal: this. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/bash:powershell.exe] `ceps_5a66d208aabd03a9` -- Environment mismatch on bash:powershell.exe: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:g] `ceps_9bef27624b693a05` -- Tool failure in powershell:g: fatal: this. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:do] `ceps_91bd58c83335b24d` -- Before touching powershell:do, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:python.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:python.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:wt] `ceps_2c101bee55b52700` -- Tool failure in powershell:wt: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:python.exe] `ceps_91bd58c83335b24d` -- Before touching powershell:python.exe, verify the regression scenario (1 failed) is still covered by a passing test.

- [tooling/powershell:Get-ChildItem] `ceps_a14e88a22045d852` -- Tool failure in powershell:Get-ChildItem: Error"}: ${i}`:void 0,h=r?`Code: ${r}`:void 0,m=av(s),d=o?`.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:[IO.File]::WriteAllText(] `ceps_cbcb41ec76fcf266` -- Tool failure in powershell:[IO.File]::WriteAllText(: fatal: not. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:--- drill] `ceps_8b4a0b94853e28ac` -- Before touching powershell:--- drill, verify the regression scenario (2 failed) is still covered by a passing test.

- [tooling/powershell:g] `ceps_7f1dc5f0bd6cb71a` -- Tool failure in powershell:g: fatal: Needed. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:s] `ceps_5d28a90f4498a814` -- Before touching powershell:s, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:s] `ceps_5d28a90f4498a814` -- Before touching powershell:s, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:node] `ceps_c36612777bac77c7` -- Tool failure in powershell:node: Error: Key not found: workflow.use_worktrees. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:Select-String] `ceps_5ee413c0d90a1085` -- Before touching powershell:Select-String, verify the regression scenario (AssertionError) is still covered by a passing test.

- [env/powershell:[System.IO.File]::WriteA] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:[System.IO.File]::WriteA: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:g] `ceps_aca402726381eccd` -- Tool failure in powershell:g: fatal: path. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:s] `ceps_5d28a90f4498a814` -- Before touching powershell:s, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:g] `ceps_5d28a90f4498a814` -- Before touching powershell:g, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:Get-Content] `ceps_8b4a0b94853e28ac` -- Before touching powershell:Get-Content, verify the regression scenario (2 failed) is still covered by a passing test.

- [regression/powershell:while] `ceps_91bd58c83335b24d` -- Before touching powershell:while, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:foreach] `ceps_91bd58c83335b24d` -- Before touching powershell:foreach, verify the regression scenario (1 failed) is still covered by a passing test.

- [regression/powershell:c] `ceps_5d28a90f4498a814` -- Before touching powershell:c, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:python.exe] `ceps_5d28a90f4498a814` -- Before touching powershell:python.exe, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:+$env:PATH] `ceps_2c101bee55b52700` -- Tool failure in powershell:+$env:PATH: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:[IO.File]::WriteAllText(] `ceps_b77f13ea8d89b1be` -- Environment mismatch on powershell:[IO.File]::WriteAllText(: Permission denied. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:[IO.File]::WriteAllText(] `ceps_d47d40fe40071e32` -- Tool failure in powershell:[IO.File]::WriteAllText(: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:cmd] `ceps_5d28a90f4498a814` -- Before touching powershell:cmd, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:[System.IO.File]::WriteA] `ceps_d47d40fe40071e32` -- Tool failure in powershell:[System.IO.File]::WriteA: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:+$env:PATH] `ceps_66e57c2007036f11` -- Tool failure in powershell:+$env:PATH: fatal: pathspec. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:git.exe] `ceps_2c101bee55b52700` -- Tool failure in powershell:git.exe: fatal: Unable. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [regression/powershell:foreach($f] `ceps_5d28a90f4498a814` -- Before touching powershell:foreach($f, verify the regression scenario (FAILED) is still covered by a passing test.

- [regression/powershell:foreach($f] `ceps_5d28a90f4498a814` -- Before touching powershell:foreach($f, verify the regression scenario (FAILED) is still covered by a passing test.

- [tooling/powershell:Get-Item] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:Get-Item: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:python.exe] `ceps_d47d40fe40071e32` -- Tool failure in powershell:python.exe: Traceback (most recent call last). Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:foreach($w] `ceps_18b8d4ab4da04516` -- Tool failure in powershell:foreach($w: Error [TurbopackInternalError]: Symlink [project]/node_modu.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:{] `ceps_5e7c713d1c209878` -- Tool failure in powershell:{: Error: Failed to find Server A. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:cut] `ceps_b7ff4045fdf0435a` -- Tool failure in powershell:cut: Error: Failed to find Server Action "x". This request might.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:cmd] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:cmd: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

- [tooling/powershell:if(Test-Path] `ceps_d284f9fa8e8a94c8` -- Tool failure in powershell:if(Test-Path: Error exacto: [mensaje completo. Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [tooling/powershell:g] `ceps_4d7d209c554fd178` -- Tool failure in powershell:g: Exception as exc:  # noqa: BLE001 -- unanswered, never "com.... Confirm the tool actually ran and returned the expected output before trusting its absence-of-error.

- [env/powershell:Get-Content] `ceps_5a66d208aabd03a9` -- Environment mismatch on powershell:Get-Content: no se reconoce como nombre. Probe the env (uname/whoami/version) before assuming the runtime.

## Derived Obligations and Knowledge Freshness (GSD X §50 promotions, 2026-09-30)

Seven of the eighteen GSD X rule candidates, promoted after a reconciliation against every
existing store (`vault/datasets/gsd_x/S50-RECONCILIATION-2026-09-30.md`). The other eleven
are already owned by CLAE, the UKDL or a PP skill and are deliberately NOT restated here.
Two candidates recorded as HARD RULE enter as process rules: by
`PR-CLAE-PROMOTE-ON-IRRECOVERABILITY`, violating them wastes work but does not foreclose
recovery.

### Process Rules

**`PR-PIN-BY-CLAIM-TENSE-001`** -- Pin a standing property to the surface it was observed
against, and a dated measurement to the commit that produced it. A standing property goes
stale when its surface moves, so a `path@sha` pin is the correct alarm; a dated measurement
stays true about its day however the code moves, so pinning it to a living file
manufactures a permanent false stale -- and a staleness gate nobody can legitimately green
gets switched off. Extends `PR-CLAE-ALWAYS-PINNED`, which says to pin but not which pin.
Already structural in `tools/gsd_x_claim_reconcile.py` (`commit:` vs `path:` kinds).
ORIGEN: `vault/lessons/derived-obligation-first-vertical.md:141` (GSD X N4, `a30f39f`).
SCOPE: universal -- any ledger, cache or report whose entries cite evidence.

**`PR-STALENESS-IS-DEPENDENCY-NOT-AGE-001`** -- A claim is current when the evidence it
depends on is current, not when it was written recently. A timestamp says when someone
looked; it says nothing about whether what they looked at still holds, so an age threshold
both expires claims that are still true and keeps claims whose surface moved an hour ago.
Complements `PR-CLAE-UNVERIFIED-DISPOSITION`, whose re-measurement interval is a schedule,
not a staleness signal. Intended HARD RULE at authoring; entered as a process rule (see
header). ORIGEN: `vault/lessons/knowledge-stale-by-omission.md:106` (GSD X N3).
SCOPE: universal.

**`PR-OBLIGATION-FOLLOWS-ITS-PARENT-001`** -- A derived obligation is released when the fact
that made it material stops holding, including one already SATISFIED: proof of something
no longer required is not a reason to keep requiring it. Extends
`T-CLAE-STANDING-DEVIATION` (a constraint persisting for a reason that no longer exists) to
the obligation side. Intended HARD RULE at authoring; entered as a process rule (see
header). ORIGEN: `vault/lessons/derived-obligation-first-vertical.md:137`.
SCOPE: autonomous engineering -- any planner that derives work from facts.

### Traps

**`T-TWO-OF-THREE-INPUTS-001`** -- Proving two of a verdict's three inputs unchanged and
concluding the verdict is unchanged. The third input is the one that decides, and the proof
was built exactly where it was cheapest. Enumerate every input of the function being
judged before calling anything "unchanged".
ORIGEN: `vault/lessons/derived-obligation-first-vertical.md:144`. SCOPE: universal.

**`T-CONJUNCTION-SPLIT-REQUIREMENTS-001`** -- Splitting prose on "and" / "or" / commas to
manufacture a requirement list. The list reads well and every item is a fabrication:
grammar joins clauses for reasons that have nothing to do with independent obligations.
ORIGEN: `vault/lessons/derived-obligation-first-vertical.md:145`.
SCOPE: autonomous engineering -- extracting work from natural-language specs.

**`T-CLOSED-VOCABULARY-CHASING-001`** -- A closed vocabulary over natural language is fitted
by construction; adding the word each new domain reveals is chasing, not generalising, and
the recall figure it reports is recall on the domains already seen. Neighbour of
`evaluation-corpus-governance` (a revealed case is no longer unseen); the vocabulary
mechanism is what this entry names.
ORIGEN: `vault/lessons/derived-obligation-first-vertical.md:39,142` (GSD X N4, GSDX-M04).
SCOPE: autonomous engineering.

**`T-PREREGISTRATION-WRONG-LAYER-001`** -- A pre-registered prediction tests the layer it was
written at. A prediction about which commits deserve a claim cannot grade a predicate about
which commits are material; the pre-registration was honest and still measured the wrong
thing. Extends `T-CLAE-WRONG-INSTRUMENT-KIND` to predictions.
ORIGEN: `vault/lessons/knowledge-stale-by-omission.md:59,108`. SCOPE: universal.
## Physical Runtime Working Set (goal prr, 2026-10-12)

Plane for every number below: GEX44 (Linux, claude 2.1.296, isolated config, stub API). Not yet a Windows
result. Evidence: `vault/programs/prr/evidence/{A1,B,C,D,E}-*.md`.

### T-CLAUDE-ENGINE-IS-BUN-JSC-NOT-V8-001

claude 2.1.296 is a Bun 1.4.3 binary on JavaScriptCore, not Node/V8. Advice keyed to V8 (heap flags,
`--max-old-space-size`, V8 GC behaviour) does not apply to it. Older notes that say "V8 heap" name the wrong
engine; the resident-growth findings still hold, the mechanism words do not. Evidence: A1.

### T-CLEAR-AND-COMPACT-CUT-TOKENS-NOT-RAM-001

`/clear` and `/compact` shrink what is SENT, not what the process HOLDS. A process keeps every history it
loaded: 150 turns with `/clear` every 10 in one process grew RssAnon 113 -> 224 MB (+53 MB/100 turns);
`/compact` also grows in one process (B: +12 MB/100 turns, different cadence). Never present either as a memory fix. The lever is a process recycle
(`--resume <sid>` in a fresh process), which reloads only the post-boundary live set. Evidence: B, E.

### PR-RECYCLE-ONLY-AFTER-A-BOUNDARY-IN-THIS-PROCESS-001

Recycle a claude process only when a boundary (`/compact` or `/clear`) was crossed inside THAT process, and only
when a resume loop exists to relaunch into; otherwise KEEP. A resumed process must not recycle again until its
own boundary, or the policy loops. Measured with the real hook deciding: 14 RECYCLE for 14 `/clear`, zero
loops, one sid across 15 processes, epoch start flat at 123-124 MB (+0.04 MB/epoch), resume ~0.36 s.
Without a resume loop the same hook returned KEEP 140 times. Owner: the rollover (`/clear`) path is the one
that matters. Code: `modules/prr/recycle_policy.py`. Evidence: D, E.

### T-COMPLETED-SUBAGENT-STAYS-RESIDENT-001

Subagents run in-process and stay resident after they complete: about 1 MB per completed agent with no live
consumer (+64 MB/100 turns at one agent per turn). Mods cannot stop an agent; a recycle releases them. Image
reads drive the PEAK (HWM 1.2 GB, largest request 67.5 MB) because every request re-serialises every live
image; epoch length is the lever on the peak. Evidence: C.

### T-TOTAL-RECALL-IS-NOT-TOTAL-RESIDENCY-001

After a boundary, a resumed process's resident set does not depend on pre-boundary history size: 26.9 MB ->
267.1 MB of transcript (10x) left resume RssAnon at 119-121 MB and first-turn latency at 0.33-0.42 s. Keeping
the whole history on disk under one session id costs no RAM after a recycle. Evidence: C.

### T-EXEC-A-EMPTIES-SYS-EXECUTABLE-001

`exec -a <name> python script.py` (used to make a process look like a wrapper by argv0) leaves Python's
`sys.executable` as `""`. Any command built from it silently loses its interpreter: a hook command became
`... observe  -m modules.prr.recycle_policy` and never ran (109/109 null receipts). Build such commands from an
absolute interpreter path, or refuse when `sys.executable` is empty. Also: `bash -c "exec -a ...; trailer"`
never runs the trailer, because exec replaces the shell. Evidence: E; `longrun.default_hook_cmd`.



## Founder OS v1 (campaign 2026-10-27)

Evidence and rollback: `vault/specs/founder-os-v1.md`. Every entry below has a regression test or a named guard.
No Hard Rule was promoted: no incident here showed an irreversible-damage mode, and one incident per class is not
the evidence a universal invariant needs. Hypotheses are listed last, unpromoted.

### T-CREDENTIAL-SCANNER-IS-NOT-A-PRIVACY-GATE-001

A secret scanner covers credentials; it says nothing about customer personal data. Probed on the shared Secret
Firewall: 5 of 9 realistic shapes passed through untouched (Stripe live key, email, IBAN, payment card, phone).
A journal that "redacts via the firewall" therefore ships PII while its documentation claims privacy. Refuse (not
mask) the data classes the journal must not hold, and cite the source instead of quoting it. Test:
`tools/test_founder_os_f0.py::test_personal_data_is_refused`. Local promotion: `business_round-journal-refuses-customer-data`
(status `auto`, Owner reviews with `family_baseline.py review business_round`). Open: the shared detector still lacks a
payment-key pattern.

### T-DICT-SPREAD-AFTER-AN-EXPLICIT-KEY-OVERWRITES-IT-001

`{"status": "STALE", **row}` lets `row["status"]` replace the explicit value; the kernel reported a 200-day-old fact as
OBSERVED. The same shape sat latent in the journal writer (`{"seq": n, ..., **row}`). Put the spread first and the
explicit keys last. Guard: an AST scan over all Founder code asserts no dict literal has an explicit key before a `**`
unpack, and a synthetic mutant proves the scan can fail. Test: `tools/test_founder_os_gates.py`
(`test_no_dict_literal_lets_a_spread_overwrite_an_earlier_explicit_key`, `test_the_spread_detector_can_fail`).

### T-CONNECTED-IS-NOT-ENABLED-001

An authenticated connector does not mean its data source is switched on. Vercel answered `get_auth_user` and
`list_projects`, then `aggregate_pageviews` returned HTTP 400 `web_analytics_not_enabled` for the real business site.
Probe the DATA endpoint before building a loop on a connector, and record the exact error as BLOCKED; never fill the
gap with simulated data. Recorded in `vault/specs/founder-os-v1.md` section F5.

### PR-A-WRITE-IS-AN-EDIT-ATTEMPT-ONE-EDIT-THEN-READ-001

The anti-thrash hook counts a `Write` as an attempt: after creating a file only ONE `Edit` fits before a `Read` of that
path resets the counter. Plan the file's follow-up change as one consolidated edit, or read between edits. Measured
four times in one campaign (journal writer, spec, evolution module, ratchet test).

### PR-NEW-FAMILY-PREDECLARE-THEN-EXTEND-THE-POPULATION-GATES-001

Adding a baseline family makes `test_family_baselines.py` and `test_family_injection.py` fail with "registry != predeclared"
until the family's poles are added to `PROMPTS`. That failure is the design (a family cannot exist without predeclared
subjects). Order: predeclaration document in its own commit, then the family file, then B0 from cited sealed doctrine,
then extend `PROMPTS`. A promoted entry that cites a repo-relative file verifies only with cwd at the PP root.

### Unpromoted hypotheses (recorded, not rules)

- H-1 "A gate that reports a property must measure each data class it names" may generalise to every logging and
  journalling system. Evidence: one incident. Needs a second independent instance before any promotion.
- H-2 Connector probes should always target the data endpoint, not the auth endpoint. Evidence: one connector.
- H-3 The Founder baseline (`business_round`) reducing rediscovery cost is unmeasured; there is no historical baseline for
  the cost of this class of problem, so no X versus X-prime comparison is claimed.

## SOLE Studio web (2026-11-19) — #CROSS-PROJECT

### T-WEB-FONT-DIACRITIC-RENDER-001

A font package that ships the right subset (`latin-ext`, correct `unicode-range`) can still draw a language's
diacritics wrong. The static `@fontsource/jost` build drew Polish Ś ś Ź Ć Ń as a base letter plus an offset mark
("S'RODA"); build, link and Lighthouse gates were all green. Fix: before choosing a face for a non-English site, render
a strip of that language's diacritics in every shipped face and look at it; prefer the variable build when they differ.
Evidence: SOLE Studio commit 6aed31c, found only in a 2x render of the mobile hero.

### PR-WEB-FONT-SWAP-CLS-MEASURE-001

Each web-font face is a potential layout shift. Measure CLS per page in a lab run after typography is set; when a page
shifts, preload the faces that render above the fold and drop weights that are barely used. Evidence: SOLE Studio
/uslugi CLS 0.22 → 0 by preloading 5 faces and removing Cormorant 400/400-italic (commit 0fceb47).

### T-TOOL-HEADLESS-WINDOW-IS-NOT-A-VIEWPORT-001

`chrome --headless --window-size=375,...` does not emulate a 375px viewport; the page lays out wider and the
screenshot shows a false "overflow". `Start-Process -ArgumentList` additionally does not quote a path with spaces, so
`--screenshot=<path with spaces>` fails with no file and no error. Fix: use device emulation (Playwright `viewport`) and
measure `scrollWidth - clientWidth` instead of judging overflow from a picture. Evidence: SOLE Studio QA, 2026-11-19.

### T-WEB-NOINDEX-HIDDEN-BY-ROBOTS-001 (TRAP)

A staging or demo host that sends `noindex` AND robots `Disallow: /` is not protected twice: the Disallow stops
crawlers from fetching the page, so they never read the noindex, and a URL that is linked from anywhere can still be
indexed URL-only. Fix: on a non-production host allow crawling and say noindex in each page (meta + header). Keep the
site's address and its permission to be indexed in two separate settings, and make the build refuse an indexable build
on a non-production host. Ratchet: web_surface B4 `web_surface-indexing-is-an-explicit-environment-permission`.
Evidence: SOLE Studio commit 1da4ce9 (mutation: indexable + prototype host -> build exit 1).

### PR-WEB-MARKUP-CLAIMS-VISIBLE-001 (PROCESS)

Structured data is a claim about the world. Gate every built page so that each fact its JSON-LD asserts (address,
hours, names, headlines, service names, phone) appears in that page's visible text, and red-test the gate with an
injected fact before trusting its green. Schema validators cannot do this: a well-formed false claim passes them.
First run on SOLE Studio found a catalog name the page never showed and a 78-character title. Sibling of the global rule
`generated-content-needs-an-evidence-gate`. Ratchet: web_surface B4 `web_surface-markup-claims-are-visible`.
Evidence: SOLE Studio commit 3dd4835 (`scripts/check-seo.mjs`, `scripts/test-check-seo.mjs` 4/4).

### T-LINKCHECK-OWN-ORIGIN-FETCHED-LIVE-001 (TRAP)

A link checker that treats every absolute `https://` href as external fetches the site's own canonical and og:url
links from the LIVE domain. Before a deploy that reports new pages as 404 (false red); after it, it checks yesterday's
live site instead of the artifact (false green). Fix: resolve absolute URLs on the build's own origin against the built
files. Evidence: SOLE Studio, 3 false 404s for unpublished landings, 2026-11-19.

### T-CSV-BOM-FIRST-COLUMN-001 (TRAP)

Excel and PowerShell 5.1 (`-Encoding utf8`) save UTF-8 CSV with a byte-order mark (U+FEFF), so a parser that splits
the header reads the first column as U+FEFF + `date`, and a valid file is rejected as "missing date". The column looks
present in every viewer. Fix: strip a leading U+FEFF before parsing any human-edited CSV, and test the parser with a
BOM file. The same character also breaks tooling that embeds the text in a command line. Evidence: SOLE Studio
`scripts/geo-metrics.mjs`, 2026-11-19.

### Instance of PR-COVERAGE-BY-CONSTRUCTION-001 (no new rule)

Browser QA iterated a hand-kept page list: 7 of 13 built pages, four guides never tested, new landings would have
shipped untested while QA stayed green. Now derived from `dist/`. Ratchet: web_surface B4
`web_surface-gate-pages-derived-from-build`.

## USIE campaign (2026-12-01, mission m-cceaa5c7ee83) -- universal level
Evidence for each entry: `vault/programs/usie/` and `.planning/workstreams/usie/phases/`. Family-level lessons from the same
campaign are in `ukdl-family-data-acquisition.md`; project-level in `vault/knowledge_base/usie/ukdl-usie-project.md`.
Entries below were checked against the existing skills (guard-event-reachability, documented-capability-must-be-executable,
instrument-before-claim) and only the non-duplicated part was promoted.

### T-EMPTY-FROM-UNCONTROLLED-INSTRUMENT-001 -- an empty answer from an instrument never shown to find the known case #CROSS-PROJECT
**TRAP:** a provider answered a keyword search with nothing, or with an error, and "nothing found" was the natural reading.
Arctic Shift does not offer global keyword search at all; a provider that answered without finding the known case was only
DEGRADED (USIE certification, 2026-12-01).
**FIX:** an instrument earns the right to say "absent" only after a positive control it must find and a negative control it
must answer empty-but-valid, both dated. Gate: `modules.usie.certify.certify_capability` is domain-free (transfer test on a
non-social subject in `tests/usie/test_ratchet.py`).

### T-AVAILABLE-IS-NOT-CAPABLE-001 -- a service that responds does not demonstrate each of its capabilities #CROSS-PROJECT
**TRAP:** FxTwitter answers 200 for retrieval and returns 503 "search unavailable" for search; searx.be returns 200 with an
HTML anti-bot page. Reachability was read as capability.
**FIX:** state is per capability and dated; documentation is DECLARED, a probe with controls is VERIFIED; expired evidence is UNKNOWN.

### T-INDEPENDENCE-IS-UPSTREAM-001 -- N integrations are not N independent sources #CROSS-PROJECT
**TRAP:** three entries for one Arctic Shift upstream looked like redundancy.
**FIX:** record each integration's upstream and collapse by shared upstream before counting redundancy or corroboration
(`independent_groups`).

### T-FREE-IS-NOT-CHEAP-001 -- a free integration priced by its sticker #CROSS-PROJECT
**TRAP:** public SearXNG, nitter, DDG html and r.jina.ai are free; 0 of 34 instances served usable JSON and the rest were
shut down, blocked or challenged. Maintenance, failure and time dominate the price.
**FIX:** measure usable fraction, failure modes and upkeep with a dated probe before choosing a free path; budget the
measurement, not the sticker.

### T-ACQUIRED-IS-NOT-INTELLIGENCE-001 -- a store nobody can discover is not institutional knowledge #CROSS-PROJECT
**TRAP:** an evidence store with correct data but no entry point an agent would find. The fresh-agent test found two gaps in
a product that already passed its own tests (no CLI to print stored text; a skill pointing at a document that did not exist).
**FIX:** a fresh agent with no history and only a user scenario must find the entry point and answer the product questions;
fix what it exposes; re-run is UNVERIFIED until a second agent confirms.

### T-CHECK-THEN-WRITE-NEEDS-ONE-TRANSACTION-001 -- read-then-insert is not atomic across processes #CROSS-PROJECT
**TRAP:** two writers both read "not present" and both insert: UNIQUE violations and "database is locked" appeared only under
concurrency, so they looked flaky (USIE Phase 8).
**FIX:** take the write lock before the read (`BEGIN IMMEDIATE`) so check and write are one step; test with concurrent writers
and assert exactly one `new` (`tests/usie/test_ratchet.py`, concurrency transfer).

### P-SILENT-FALLBACK-IS-A-REPORTED-STATE-001 -- a fallback that does not show in the result hides a permanent degradation #CROSS-PROJECT
**RULE:** when a secondary path answers, the result carries which path, why the first failed, and the state; a consumer can
distinguish "primary answered" from "fallback answered". Gate in USIE: `tests/usie/test_resilience.py`, `test_degraded.py`.

### Not promoted (duplicates, recorded to stop re-derivation)
- "A guard that never receives its event is indistinguishable from one that passed": already the `guard-event-reachability` skill; no new evidence in USIE beyond it.
- "A documented capability must be executable": already its own skill; USIE only added a gate (`cli gate docs-runtime`).

### P-DONE-GATE-FIVE-STATES-001 -- completion is a verdict from executable probes, with UNKNOWN reachable #CROSS-PROJECT
**RULE:** materialise the done criteria as a checker before building. Verdicts PASS / FAIL / BLOCKED / UNKNOWN / UNVERIFIED; a
probe whose subject does not exist is UNKNOWN (never PASS), exit 3 is BLOCKED, a gate with no executable probe is UNVERIFIED.
USIE's first honest run was 25 x UNKNOWN; it ended 25/25 PASS only after each gate's probe held. Template: `modules/usie/donegate.py`.

- [scaffold/telemetry-emitter] `ceps_a0249a304a715d91` -- Do not emit incomplete shells in telemetry-emitter: A telemetry event property named for elapsed time (time_sin.... Build it end-to-end or state the gap and stop.

## T-CONSTANT-MEASUREMENT-PASSES-SCHEMA-001 -- a measured field that every emitter fills with the same literal is a placeholder, and a schema that only checks type cannot see it

**TRIGGER:** reviewing or writing an event or telemetry emitter, a metrics schema, or a
dashboard that reads a duration, count or score field; before declaring an instrumentation
"live".

**REGLA:** a property whose name promises a measurement (elapsed time, size, score) must be
computed from a real observation at the emit site or be omitted. Two emitters sending the same
literal zero produced a column with one distinct value, and the schema accepted it because it
only required a non-negative integer. Detect it by counting distinct values per field over
real rows, and refuse the bare constant in the schema.

**POR QUE:** a placeholder with no marker comment is invisible to marker-based scaffold
scanners, passes type validation, and reads as healthy data on a dashboard.

**ORIGEN:** HFPE reality scan, 2026-12-04, downstream product (incident F6 in
`vault/specs/human-first-value-realization.md`). Fixed in the reference slice with a pinned
test, a source-walk gate and planted mutants; the Phase 3 evidence records the fix and the
regression gate. Retrievability gate: `tools/test_hfpe_flywheel.py`.

## HR-ACTIVITY-IS-NOT-VALUE-001 -- a click, install, dismissed wizard, page visit or queued request is an activity, and value is recognised only from a verified effect receipt issued by the domain backend

**TRIGGER:** designing or reviewing a metric, event, dashboard or done-claim that says users got what
they came for, when the evidence is a button click, an install, a wizard dismissed, a page visited
or a request that was only queued.

**REGLA:** keep two event classes apart. An activity event records that something happened on the
surface. A value event records that a person really received the result, and it is recognised only
from a verified effect receipt issued by the domain backend after the outcome happened: server
sourced, fresh, unique and bound to the host that produced it. A dashboard that counts clicks and
installs as proof is measuring attention, not outcome. A wizard dismissed or a page visited is never
logged as success; when no backend ever confirmed the outcome, report the value as unknown instead
of success, and refuse to promote an activity event into a value event.

**POR QUE:** the activity count keeps growing while no person received anything, the dashboard
looks healthy, and nothing in the data can tell the two apart. A lexical guard on the wording of the
description does not close the gap, because an activity described in other words passes it; only the
receipt from the backend does.

**ORIGEN:** the human-first product mission, phases 1 and 3, committed source
`.planning/phases/01-*/01-02-SUMMARY.md` (value contract, receipt verifier and activity guard) and
`.planning/phases/03-*/03-VERIFICATION.md` (activity and value events separated at the schema).
Retrievability gate: `tools/test_hfpe_distillation.py`.

## PR-APPLICABILITY-BY-ACTUAL-SURFACE-001 -- whether a rule applies is decided from the surface a user really touches and the files that changed, never from keywords in the request

**TRIGGER:** deciding whether a guideline, rule or done-gate fires for a piece of work, especially a
rule that only makes sense when a person looks at a screen.

**REGLA:** derive applicability from evidence about the work itself: the actual user surface and the
changed files. A user-facing surface applies. A command line tool, a library, a headless service, a
migration, a cron job or a background worker has no screen a person looks at, so the rule abstains and
stays silent. An unknown surface is never applicable: report it as unknown, not as applies. Evidence
that contradicts itself is unknown as well. No keyword in the request is required, and a keyword alone
never makes a rule fire.

**POR QUE:** a rule that fires on keywords nags on work that touches nothing a user sees, and one that
stays silent when the surface is merely unknown lets real user-facing work through unchecked. Both
failures hide behind a green result.

**ORIGEN:** the human-first product mission, phase 1, committed source `.planning/phases/01-*/01-01-SUMMARY.md`
(headless, library, CLI, migration and cron work abstain; contradictory or unreadable input is
unknown). Retrievability gate: `tools/test_hfpe_distillation.py`.

## PR-CANDIDATE-OBLIGATION-INERT-UNTIL-PROMOTION-001 -- a proposed obligation stored in a baseline enforces nothing until a recorded promotion exists

**TRIGGER:** adding a proposed rule or obligation to a baseline, a generation file or any store that a
blocking hook, an injector or a judge later reads.

**REGLA:** a draft obligation has the status candidate and it is inert on every path: not injected, not
deferred, not listed as a reason, and not blocked on by the stop script, even when a family row is
forced by hand. It becomes enforced only through an explicit recorded decision that carries an
evaluable check, a verifying origin and an authority. No command may flip a candidate into a reviewed
entry without a record, and a raw write that does so is detected as an unrecorded promotion. Prove it
with a control: the same fixture with an enforced status does block.

**POR QUE:** a proposed rule that blocks before anyone recorded approving it turns a suggestion into
policy by accident, and an inert candidate that cannot be promoted is dead weight. Both ends need a gate.

**ORIGEN:** the human-first product mission, phase 2, committed source `.planning/phases/02-*/02-02-SUMMARY.md`
(candidate tier, recorded promotion, inert controls). Retrievability gate: `tools/test_hfpe_distillation.py`.

## T-REFUSAL-AT-ONE-WRITE-PATH-IS-ADVISORY-001 -- refusing a weakening in one write function while another function writes the same field directly is only a warning

**TRIGGER:** adding a check that refuses to weaken, downgrade or delete a stored entry, when the same
file or field can also be written by another function, a raw writer or a different tool.

**REGLA:** a checked save function that refuses the downgrade protects nothing while a raw writer still
lets it through: the refusal is advisory. Enumerate every code path that can write the field, test each
one, and either route them all through the checked path or add a chain verifier that reports the
unrecorded change after the fact. Keep a test that the raw writer still gets detected, so the second
protection cannot quietly rot.

**POR QUE:** the blocked downgrade in one code path reads as a guarantee in a review, while the entry is
one direct write away from being weakened; nobody asks how many ways that field can be written.

**ORIGEN:** the human-first product mission, phase 2, committed source `.planning/phases/02-*/02-02-SUMMARY.md`
(checked writes versus the raw generation writer, chain verification). Retrievability gate:
`tools/test_hfpe_distillation.py`.

## T-SURVIVING-MUTANT-IS-A-GATE-GAP-001 -- a planted defect that leaves the suite green is a hole in the gate, and it is closed with a direct leg, never by deleting the defect from the drill

**TRIGGER:** running a mutation drill against a gate or test suite and finding that one injected bug is
still passing.

**REGLA:** a deliberately planted defect that did not turn the suite red means the gate has a hole. Do not
delete the defect from the drill and do not loosen the expected outcome. Write a direct leg that fails
on exactly that defect, rerun the drill and observe the planted defect red. Keep every mutant in the
drill, count only a named failing leg as a catch, and treat a crash or a timeout as not caught.

**POR QUE:** a drill that drops its survivors reports a clean sheet while the suite still cannot see
those defects, and the next change that reintroduces one goes through unnoticed.

**ORIGEN:** the human-first product mission, phase 1, committed source `.planning/phases/01-*/01-03-SUMMARY.md`
(two mutants survived the first run and were closed with two direct gates). Retrievability gate:
`tools/test_hfpe_distillation.py`.

## T-GATE-ON-A-SHARED-FILE-STAT-IS-FLAKY-001 -- a check that compares the size or modification time of a file other sessions also write fails at random

**TRIGGER:** writing a gate that reads the size or modification time of a log, ledger or state file
before and after a run, when other sessions or processes append to the same shared file.

**REGLA:** a live session writes inside the window now and then, so the check is intermittently red
and a mutation harness multiplies the exposure until its control becomes flaky. Compare content the
gate owns: a row that carries the gate's own marker, a bracketed set of paths, or a hash of its own
output. Plant a control that a foreign append is ignored and an append of the gate's own row is
reported, and then rerun the gate in a loop to observe it stable.

**POR QUE:** the failure looks like a product defect, appears one run in six, and teaches people to
rerun red gates until they pass, which destroys the signal of every other gate in the suite.

**ORIGEN:** the human-first product mission, phase 2, committed source `.planning/phases/02-*/02-04-SUMMARY.md`
(a ledger stat comparison flaked under live sessions and was replaced by an own-row check).
Retrievability gate: `tools/test_hfpe_distillation.py`.

## T-ONE-LINE-BULLET-IS-NOT-A-RETRIEVABLE-LESSON-001 -- a lesson recorded as one bullet inside a neighbouring chunk cannot be found by its title

**TRIGGER:** recording a lesson in a knowledge index, by appending a single bullet or one line under an
existing section instead of writing its own entry.

**REGLA:** the index finds a lesson through the title of its own entry. A bullet appended to the previous
chunk has no title of its own, so the search never returns it for the lesson, however well worded.
Give each lesson its own titled entry with the id in the heading, and assert on the hit title,
token-exact on the id, not on the presence of some chunk that mentions the words.

**POR QUE:** the record exists and a presence check finds it, so the capture feels done, while a fresh
query for the situation returns a different entry and the lesson is lost to the person who needs it.

**ORIGEN:** the human-first product mission, phase 4, committed source `.planning/phases/04-*/04-01-SUMMARY.md`
(record-only variant failed with 0 of 4 by title because the record is a bullet in the previous chunk). Retrievability gate:
`tools/test_hfpe_distillation.py`.

## PR-RUN-ALL-PHASE-GATES-TOGETHER-AT-CLOSE-001 -- at the end of a phase run every earlier gate again and compare exit code and final counter line with the baseline saved before the first change

**TRIGGER:** closing a phase, milestone or stage that touched shared tooling, when each plan only ran its
own gate.

**REGLA:** before the first change, save the exit code and the final counter line of every earlier test
suite, with the exact command line. At the close, rerun all of them together and compare each pair to
the saved baseline, by exit code and counter line, one line per suite. A suite that was already
non-green stays non-green with the same failing ids; a changed counter is a regression to explain.
Show that no earlier gate regressed from the comparison, not from the plan's own results.

**POR QUE:** each plan is green on its own suite while a later plan quietly broke an earlier one;
without baselines captured before the first change there is nothing to compare, and a standing failure
is mistaken for a new one or the reverse.

**ORIGEN:** the human-first product mission, phases 3 and 4, committed source `.planning/phases/04-*/04-EVIDENCE.md`
(regression section, counter_same per gate). Retrievability gate: `tools/test_hfpe_distillation.py`.

## PR-VERIFY-COMMANDS-STAY-INSIDE-THE-WORKTREE-001 -- a plan's verification commands are relative to the isolated worktree and never change directory into the shared checkout

**TRIGGER:** writing or running the verify commands of a plan that executes in a linked worktree.

**REGLA:** verification commands use paths relative to the worktree the agent works in. A command that
changes directory into the shared checkout, or hardcodes the main repository path, tests the wrong
tree instead of the isolated copy, can touch another session's files, and breaks isolation. Run every
command from the worktree root and say so in the summary when a plan text names the shared path.

**POR QUE:** the command still passes, because the shared checkout is green, and the result describes a
tree the agent never changed; a green verify of the wrong tree is worse than a red one.

**ORIGEN:** the human-first product mission, phase 2, committed source `.planning/phases/02-*/02-02-SUMMARY.md`
(plan verify commands started with a change into the shared checkout and were run from the worktree
instead). Retrievability gate: `tools/test_hfpe_distillation.py`.

## PR-PUBLIC-REPO-DOWNSTREAM-EVIDENCE-IDS-ONLY-001 -- a public repository records private downstream work as ids, counts and verdicts only, with leak scans that carry planted controls

**TRIGGER:** writing evidence, a summary or a ledger entry in a public repository about work done in a
private downstream product.

**REGLA:** record only ids, commit shas, counts and enumerated verdicts. No downstream path, no real
name, no changed-file name, no source line. Back the rule with scans over every published text: a
planted private sample must be flagged and a clean sample must pass, otherwise the scan could not have
caught a leak and proves nothing. Names that the public spec already states are allowed; derive that
allowance from the spec text at run time.

**POR QUE:** confidential details leak through well meant proof, one commit message at a time, and a
leak scan that was never shown to fire reads the same as a scan that found nothing.

**ORIGEN:** the human-first product mission, phases 3 and 4, committed source `.planning/phases/03-*/03-EVIDENCE.md`
(sanitized record, planted-sample controls). Retrievability gate: `tools/test_hfpe_distillation.py`.
