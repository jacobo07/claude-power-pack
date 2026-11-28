# Measured UX Effects on Multi-Page Service Sites (Mobile Focus): Evidence Report

## 1. Bottom line

The research found **little primary, controlled, 2020-2026 evidence** for the specific questions asked. Most findings below are [DERIVED] from secondary sources (vendor blogs, CRO guides, practitioner summaries), not peer-reviewed or randomised studies. The strongest items are methodological: they tell you how much to discount UX claims, not which UX practice works.

| Area | Evidence strength found | Main limitation |
|---|---|---|
| Evaluating UX claims (randomisation, replication) | Best | Not UX-specific; Page 2016, OSC 2015 and Kohavi 2013 fall outside the 2020-2026 window |
| Forms: mobile vs desktop, field drop-off | Weak-moderate | Vendor analytics, sample sizes and dates not captured |
| Forms: label placement | Weak-moderate | Baymard (a vendor); 18 sites; date not captured |
| Multi-step forms and progress bars | Weak | CRO analyses and one company case; none is a controlled replication |
| Error recovery | Weak | Secondhand statistics; original study unnamed |
| Loading/waiting | Weak | Mostly 1985 theory, restated by practitioner sources |
| Empty states | **None found** | A gap |
| Cognitive load (direct measurement) | **None found** | A gap; only a memory-lapse inference |
| WCAG success criteria | **None captured** | A gap; not covered by the research |

## 2. How much to trust any UX effect claim

### 2.1 Randomisation and allocation concealment
- [OBSERVED][MEDIUM] Trials lacking proper randomisation exaggerated effects by roughly 7%, and those lacking allocation concealment by roughly 10%, on average.
- Source: Page et al. (2016), pooling 24 meta-epidemiological studies.
- Type: **measured**, but from clinical-trial methodology, not UX.
- Implication: a before-and-after comparison of a redesigned mobile form deserves heavy discounting. Credit an effect to the change only if visitors were randomly assigned against an unchanged control.
- Kohavi et al. (2013) describe thousands of randomised online experiments per year, so the method is feasible in web contexts.
- **Caveat:** the 7% and 10% figures are medical-trial averages. Transfer to web A/B tests is my inference [HYPOTHESIS], not demonstrated.

### 2.2 Replication
- [VERIFIED][MEDIUM] Open Science Collaboration (2015) replicated 100 psychology studies. About a third held up (36%, or 35 of 97 by one report), and average effects were about half the original size.
- Type: **measured**, peer-reviewed, but in psychology, not UX.
- Implication [DERIVED]: plan on a smaller real gain than any headline form-redesign win, and re-run tests before wide rollout.
- **Failed replications specific to UX/HCI:** none were found. The only replication evidence is the general psychology result above. This is a gap, not evidence that UX findings replicate.

## 3. Forms

### 3.1 Mobile vs desktop completion
- [DERIVED][LOW] Onboarding form completion is 35.33% on mobile vs 50.8% on desktop (Zuko), about 15 points lower.
- [DERIVED][LOW] Only 3% prefer filling forms on mobile, while 84% prefer a laptop or desktop (The Manifest).
- Type: **vendor-reported analytics** and a survey. Sample sizes, dates and device-mix confounds were not captured.
- Confound [HYPOTHESIS]: mobile traffic differs in intent and context, so the gap may not be caused by form design alone.
- Implication [DERIVED]: budget for a structurally lower mobile completion rate and set mobile-specific targets.

### 3.2 Why people abandon, and where
| Metric | Value | Tag |
|---|---|---|
| Stated top reason: security/privacy | 29% | [DERIVED][LOW] |
| Form length | 27% | [DERIVED][LOW] |
| Upselling | 11% | [DERIVED][LOW] |
| Unnecessary questions | 10% | [DERIVED][LOW] |
| Password field mean abandonment | 10.5% | [DERIVED][LOW] |
| Email field | 6.4% | [DERIVED][LOW] |
| Phone field | 6.3% | [DERIVED][LOW] |
| Users abandoning a phone request unless optional | 37% | [DERIVED][LOW] |

- Type: stated reasons are **self-report** (not behavioural); field rates are **vendor analytics** (Zuko, S6).
- Claim that making phone optional "can almost double submissions": [DERIVED][LOW], vendor-asserted, with no controlled test captured.
- Implication [DERIVED]: field-level cuts or deferrals may beat shortening the whole form. Stated reasons and observed behaviour can diverge, so treat the ranking of 29% vs 27% as weak.

### 3.3 Label placement on mobile
- [DERIVED][LOW] Baymard's usability study of 18 mobile e-commerce sites (1000+ checkout fields) found labels above fields work best on phones. Left labels truncate input, so users miss typos and retype whole entries.
- Exception: in landscape the keyboard leaves only 33% of an iPhone 4S screen (18% on a Samsung Galaxy S Plus), so left-aligned labels become preferable.
- Type: **measured** (moderated usability study) by a vendor. The date is not captured, and the devices cited (iPhone 4S) suggest **old data**, which conflicts with your 2020-2026 preference. The screen-share figures are almost certainly obsolete [HYPOTHESIS]. Whether the label-above conclusion survives on modern screens is **unverified**.

### 3.4 Multi-step forms and progress bars
- [DERIVED][MEDIUM] One guide claims an 86% conversion lift for multi-step forms with progress bars (Foundry CRO analysis), and Empire Flippers reported +51.6% in 47 days.
- The same guide's table shows single-page forms with 1-3 fields converting at 50-60% against 28-35% for multi-step. This **contradicts** the headline and suggests the effect depends on field count.
- A separate source warns that uneven progress bars undermine trust.
- Type: **vendor-asserted / CRO case**, not a controlled replication. Randomisation is unconfirmed, so apply the section 2.1 discount.
- Implication: run your own randomised test, segmented by field count and device.

## 4. Error recovery

- [DERIVED][LOW] Reported: 61% of users rate clear recovery instructions as essential, and 75% feel fixing functional errors matters as much as usability issues (cited in S9).
- Type: **secondhand self-report**. The original study is not named, so treat it as **unverified**.
- [DERIVED][LOW] Bare codes ("Error 403") fail. Plain-language messages with a next step may raise trust. This is practitioner opinion with no measured effect size.
- Suggested metrics [DERIVED]: task abandonment after errors, time to recovery, retry-vs-abandon split.
- **Not found:** any controlled experiment of error-message wording on error rate or completion, and any WCAG success criterion mapping (for example, WCAG 2.2 error identification and suggestion criteria). Checking those against the standard text is a recommended next step.

## 5. Loading, waiting and interruption

### 5.1 Uncertainty
- [DERIVED][LOW] Not knowing the wait length hurts more than the delay itself. An unknown ten minutes feels worse than a known twenty.
- Source: Maister (1985) and Osuna (1985), via S13/S14.
- Type: **1980s theory and lab/service-queue work**, restated by practitioners. Not measured on mobile web.
- Implication [HYPOTHESIS]: honest progress indicators may matter more than raw speed-ups. This is untested here.

### 5.2 Occupied time
- [DERIVED][LOW] Occupied waits feel shorter. S13 gives a 36% overestimate for unoccupied waits and a five-vs-fifteen-minute comparison.
- Implication [HYPOTHESIS]: partial content or background preloading may help, but no web-specific measurement was found.

### 5.3 Abandonment thresholds
- [DERIVED][LOW] Irritation at about 4 seconds and most users gone by 10 seconds (S11).
- [DERIVED][LOW] A claim of 53% leaving after 3 seconds, attributed to a 2023 Google study (S14). I recall a similar 53% figure circulating from earlier Google work, so the date attribution is **unverified**.
- Low switching cost is offered as the mechanism (S13). This is explanation, not test.
- **Unsupported here:** whether lost in-progress work drives abandonment. No source tested it.

### 5.4 Interruption and state loss
- [DERIVED][LOW] Interruptions, delays, fatigue and stress cause memory lapses in multi-step processes. State preservation is the suggested fix.
- The link from blank screens or errors to these lapses is **my inference** [HYPOTHESIS]. No source measures it on small screens.

## 6. Empty states and cognitive load
- **Empty states:** no learnings captured. Nothing measured or asserted can be reported.
- **Cognitive load:** no direct measurement (such as NASA-TLX, eye-tracking or dual-task studies) was found. The only related item is the memory-lapse inference in 5.4.

## 7. Claims by evidence type

| Type | Items |
|---|---|
| Measured, peer-reviewed (non-UX) | Page 2016; OSC 2015 |
| Measured, vendor usability study | Baymard label placement (date unknown, old devices) |
| Vendor analytics / CRO case | Zuko completion and field abandonment; Foundry 86%; Empire Flippers |
| Self-report / survey | The Manifest preferences; stated abandonment reasons; 61%/75% error figures (secondhand) |
| Theory / opinion restated | Maister/Osuna waiting; error-message guidance; occupied-time advice |
| Unverified | 53% Google claim date; 61%/75% origin; phone-optional "almost double" |

## 8. Gaps and next steps
1. **Recency:** the foundational sources are 1985-2016, and the Baymard data appears older still. Little 2020-2026 primary evidence was captured.
2. **No WCAG mapping.** Retrieve WCAG 2.2 criteria on error identification, error suggestion and error prevention, redundant entry, accessible authentication, and target size, and cite the exact text. This was not done.
3. **No UX-specific failed replications** were found. Searching HCI replication work (for example RepliCHI-style efforts) is a suggested lead, though I have not verified what it contains.
4. **Suggestions you may not have considered** [HYPOTHESIS]:
   - Instrument your own funnel with server-side field-level analytics and randomised holdouts. This sidesteps vendor benchmarks that may not match your audience.
   - Segment by connection quality. Waiting findings and abandonment may be confounded by network conditions.
   - Test save-and-resume on long service flows. It is the only fix here aimed at the interruption mechanism.
5. **Retrieve primary documents** for Baymard (date, sample), Zuko (sample, period) and the Google 3-second claim before relying on any figure above.

## Contradicciones detectadas (1)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [0] afirma: Before-and-after comparisons of a redesigned form deserve heavy discounting, and a claimed lift should be trusted only if it came from randomly assigned visitors compared against an unchanged control. · Fuente [9] afirma: Because vendor-published lifts are unreliable, the operator should instead run their own before-and-after test to decide whether to fund a form rebuild.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: A before-and-after test is the very design [0] says to discount, so [9]'s advice only fits if the test uses randomised concurrent control; if it is sequential, [0] says its result cannot be trusted.

## Sources

- <https://www.simplypsychology.org/controlled-experiment.html>
- <https://en.wikipedia.org/wiki/Field_experiment>
- <https://www.simplypsychology.org/experimental-designs.html>
- <https://www.platoforms.com/blog/form-design-science-completion-rates/>
- <https://www.fraem-creatives.com/blog/form-fatigue-why-your-users-abandon-before-submitting>
- <https://formstory.io/learn/form-abandonment-statistics/>
- <https://www.uxpin.com/studio/blog/user-error/>
- <https://ixdf.org/literature/article/human-error>
- <https://www.humanstandards.org/decision-making-errors/error-types/>
- <https://www.stellarinfo.com/article/psychology-of-human-error.php>
- <https://www.psychologytoday.com/us/blog/story-over-spreadsheet/202501/the-death-of-patience>
- <https://techstackgame.com/>
- <https://neurolaunch.com/the-psychology-of-waiting/>
- <https://www.linkedin.com/pulse/psychology-waiting-how-improve-perceived-loading-time-islam-mqqyc>
- <https://www.nngroup.com/articles/web-form-design/>
- <https://fomr.io/blog/form-ux-best-practices>
- <https://ivyforms.com/blog/form-ux-design/>
- <https://baymard.com/research-articles/mobile-form-usability-label-position>
- <https://subux.pro/guides/article/label-placement-in-forms>
- <https://www.formsite.com/blog/field-labels-positions/>

## Run metadata

- **Prompt:** Which UX practices have measured effects on task completion, error rate and comprehension on multi-page service websites, especially on mobile? What do usability studies show about forms, error recovery, empty and loading states, and cognitive load? For every claim give the primary source (peer-reviewed study, standard such as WCAG, dataset with sample size and date, controlled experiment) and say whether it was measured, vendor-asserted or opinion. Name findings that failed to replicate. Prefer 2020-2026 sources. Mark anything unverified.
- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 272.7 s
- **Errors during run:** 22
- **Started at:** 2026-11-12T02:32:19Z
- **Module version:** deep_research 0.4.1
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 7 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 3/5 axes searched (COUNTEREXAMPLE, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY
- **E2 landscape:** B_ACADEMIC×1, C_PRACTITIONER×1, D_VENDOR×1, UNKNOWN×18 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 1, VERIFIED 1, DERIVED 9 · 10 label(s) demoted by the evidence gates
- **E4 contradictions:** 1 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `THIN` / MEDIUM [EVIDENCE] — 3 source(s), families C_PRACTITIONER, UNKNOWN — _What do controlled experiments and large-sample field studies actually measure about how o_
- `UNCLASSIFIED` / LOW [MECHANISM] — 3 source(s), families UNKNOWN — _Why do people give up partway through a form on a phone screen, and what do they say or do_
- `UNCLASSIFIED` / LOW [MECHANISM] — 4 source(s), families D_VENDOR, UNKNOWN — _Why do people make mistakes or give up when an error message, a blank screen or a long wai_
- `UNCLASSIFIED` / LOW [MECHANISM] — 4 source(s), families UNKNOWN — _Why do people give up after a slow load or blank screen on a phone instead of waiting, and_
- `THIN` / MEDIUM [COUNTEREXAMPLE] — 3 source(s), families B_ACADEMIC, UNKNOWN — _Which widely repeated usability findings about forms, loading indicators and simplified la_
- `UNCLASSIFIED` / LOW [COUNTEREXAMPLE] — 4 source(s), families UNKNOWN — _Which independent studies tested the claim that labels placed above form fields are comple_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `fetch_page 'https://www.researchgate.net/publication/32897505_Controlled...': page-fetch: https://www.researchgate.net/publication/32897505_Controlled_Experiments: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.researchgate.net/publication/304183948_Field_Exp...': page-fetch: https://www.researchgate.net/publication/304183948_Field_Experiments: HTTP Error 403: Forbidden`
- `epistemic demoted DERIVED -> HYPOTHESIS: ledger: no quote verified in any snapshot`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://contentsnare.com/form-abandonment/...': page-fetch: https://contentsnare.com/form-abandonment/: HTTP Error 403: Forbidden`
- `fetch_page 'https://medium.com/uxcentury/why-do-users-abandon-forms-the-...': page-fetch: https://medium.com/uxcentury/why-do-users-abandon-forms-the-ux-mistakes-costing-you-conversions-d3d1dd398fef: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `fetch_page 'https://medium.com/@jerag/the-psychology-of-error-messages-h...': page-fetch: https://medium.com/@jerag/the-psychology-of-error-messages-how-to-say-you-screwed-up-without-making-users-cry-6b8a1073e029: HTTP Error 403: Forbidden`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://medium.com/design-bootcamp/the-psychology-of-waiting...': page-fetch: https://medium.com/design-bootcamp/the-psychology-of-waiting-in-ux-0f0b24cdeb8f: HTTP Error 403: Forbidden`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S016412122...': page-fetch: https://www.sciencedirect.com/science/article/pii/S0164121223002765: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.researchgate.net/publication/373487143_USABILITY...': page-fetch: https://www.researchgate.net/publication/373487143_USABILITY_AND_USER_EXPERIENCE_DESIGN_AND_EVALUATION: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 28, 35%, 47, 50, 51.6%, 60%`
- `decomposition narrow: only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY`

</details>


## Evidence ledger

- **Claims:** 18 · with a verified quote: 17 (rate 0.944)
- **Quotes:** 38 offered, 1 rejected (not verbatim / unknown source / length)
- **Sources:** 21 snapshots in 20 independent lineage(s); 0 URL(s) were byte-identical copies
- **Labels lowered by the ledger:** 2
- **Sources with instruction-like text (treated as data):** 0

**C1** [OBSERVED] Trials lacking proper randomisation exaggerated effects by roughly 7% and those lacking allocation concealment by roughly 10% on average. Random assignment to an 'as before' control is what lets a company credit an outcome difference to the change rather than to who happened to visit when, so before-and-after comparisons of a redesigned mobile form deserve heavy discounting.
  - S1 <https://www.simplypsychology.org/controlled-experiment.html> chars 15297-15449: "Trials with inadequate randomisation exaggerated effects by roughly 7% on average. Inadequate allocation concealment exaggerated effects by roughly 10%."
  - S1 <https://www.simplypsychology.org/controlled-experiment.html> chars 8952-9082: "Random allocation removes selection bias between visitors. A genuine “as before” control arm supplies the baseline for comparison."

**C2** [VERIFIED] A large project replicating 100 published psychology studies found only about a third held up, with the average effect roughly half its original size. A one-off positive result on form abandonment is likely overstated, so plan on a smaller real gain than the headline and re-run the test before committing budget.
  - S1 <https://www.simplypsychology.org/controlled-experiment.html> chars 15983-16141: "Only 36% reproduced a significant effect in the original direction, with the average effect roughly half its original size (Open Science Collaboration, 2015)."
  - S3 <https://www.simplypsychology.org/experimental-designs.html> chars 13095-13267: "Only 35 of the 97 original significant findings replicated with a significant result in the same direction. The average replication effect was about half the original size."

**C3** [HYPOTHESIS] The retrieved material covers only experimental methodology and contains no figures on mobile form abandonment rates or on which design changes reduced errors. Field experiments in real settings trade tighter control for external validity but need larger samples because data is noisier, so your own live-traffic tests are the credible source of answers.
  - _no verified quote_
  - _ledger: no quote verified in any snapshot_

**C4** [DERIVED] On onboarding forms, mobile completion runs 35.33% versus 50.8% on desktop, a gap of about 15 points. Only 3% of people say they prefer filling out forms on a mobile device, while 84% prefer a laptop or desktop, so mobile forms should be treated as the high-risk channel and mobile-specific targets should be set.
  - S6 <https://formstory.io/learn/form-abandonment-statistics/> chars 14560-14719: "Completing onboarding forms on mobile devices is more challenging than on desktops, with a completion rate of 35.33% on mobile and **50.8% on desktop.** [Zuko]"
  - S6 <https://formstory.io/learn/form-abandonment-statistics/> chars 11935-12006: "84% of people prefer to fill out forms on a laptop or desktop computer."

**C5** [DERIVED] Security and privacy concerns are the top stated reason for abandonment at 29%, ahead of form length at 27%. Specific fields are measurable exit points: the password field has a mean abandonment of 10.5%, email 6.4% and phone 6.3%, and 37% of users abandon a phone request unless it is optional. Making phone optional can almost double submissions, so field-level cuts often beat shortening the whole form.
  - S6 <https://formstory.io/learn/form-abandonment-statistics/> chars 4283-4441: "People abandon online forms due to security concerns (29%), form length (27%), advertisements or upselling (11%), and unnecessary questions (10%) [Convertica]"
  - S6 <https://formstory.io/learn/form-abandonment-statistics/> chars 6644-6751: "The **abandonment rate of the password field is significantly higher than the rest**, with a mean of 10.5%."
  - S6 <https://formstory.io/learn/form-abandonment-statistics/> chars 4536-4650: "37% of users will abandon a form** that **asks for their phone numbers** unless filling out the field is optional."

**C6** [HYPOTHESIS] One source cites Baymard data that opening with hard questions produced 68.7% abandonment versus 23.1% with logical grouping, and that saving sensitive questions for last gave 41% higher completion. This is a vendor blog's secondary citation of the study, so treat the magnitudes as unverified and test on your own forms before betting on them.
  - S4 <https://www.platoforms.com/blog/form-design-science-completion-rates/> chars 5221-5413: "Start with hard stuff**: 68.7% abandonment rate (yikes)**Logical grouping**: 23.1% abandonment rate (much better)**Save sensitive questions for last**: 41% higher completion vs. asking upfront"

**C7** [DERIVED] Interruptions, long delays between related actions, fatigue and stress cause memory lapses, where people lose their place in a multi-step process or forget to finish it. A slow load, blank screen or error is exactly such an interruption, so flows that don't save progress force the customer to rebuild from memory and many will abandon instead. Saving state automatically and showing where the person left off is the remedy the sources point to.
  - S9 <https://www.humanstandards.org/decision-making-errors/error-types/> chars 2361-2468: "Lapses occur when attention is not focused on the task, often due to interruption, fatigue, or distraction."
  - S9 <https://www.humanstandards.org/decision-making-errors/error-types/> chars 16805-16975: "Whenever possible, remove conditions that require users to keep information in their own memory while they move from one step to another in complex, multistep procedures."

**C8** [DERIVED] Slips (right goal, wrong action) come from small or closely spaced touch targets, adjacent buttons and distraction, so they call for interface mechanics and generous undo. Mistakes (wrong goal) come from unclear labels, hidden system state and poor feedback, so they call for clearer messages and system status. An error or blank screen with no explanation pushes people into mistakes, while cramped small-screen controls produce slips, and each needs a different fix.
  - S8 <https://ixdf.org/literature/article/human-error> chars 1725-1887: "For slips, designers should focus on low-level interface solutions, whereas for mistakes, designers should improve the system's underlying structure and feedback."
  - S9 <https://www.humanstandards.org/decision-making-errors/error-types/> chars 1597-1634: "Small or closely-spaced touch targets"

**C9** [DERIVED] Reported research cited in S9 says 61% of users rate clear recovery instructions as essential and 75% feel fixing functional errors matters as much as usability issues. Bare codes like 'Error 403' fail, while plain-language messages that explain the problem and offer a next step can raise trust. The metrics worth watching are task abandonment after errors, time to recovery and the retry-versus-abandon split.
  - S9 <https://www.humanstandards.org/decision-making-errors/error-types/> chars 13215-13392: "Research shows **61% of users** rate clear instructions for recovery as essential for good UX, and **75%** feel addressing functional errors is as important as usability issues."
  - S9 <https://www.humanstandards.org/decision-making-errors/error-types/> chars 14829-14858: "Task abandonment after errors"

**C10** [DERIVED] Waiting research indicates that not knowing how long a wait will be hurts more than the delay itself: an unknown ten minutes feels worse than a known twenty. Progress bars work because they convert an uncertain wait into a known one, so a blank screen with no signal is likely more damaging than a slower but visibly progressing load.
  - S13 <https://neurolaunch.com/the-psychology-of-waiting/> chars 6930-7182: "Work on how people evaluate risk and uncertainty found that people respond more strongly to the ambiguity of an outcome than to its actual probability or magnitude, and waiting works the same way: an unknown ten minutes feels worse than a known twenty."
  - S13 <https://neurolaunch.com/the-psychology-of-waiting/> chars 13899-14051: "Progress bars work because they convert an uncertain wait into a known one, applying the same principle that makes flight delay announcements effective."
  - S14 <https://www.linkedin.com/pulse/psychology-waiting-how-improve-perceived-loading-time-islam-mqqyc> chars 911-974: "Not knowing how long a wait will be makes users more impatient."

**C11** [DERIVED] Occupied waits feel shorter than unoccupied ones, and an objectively longer wait with something to do can beat a shorter wait with nothing. Showing partial content early or preloading in the background is a way to occupy users while the rest loads.
  - S13 <https://neurolaunch.com/the-psychology-of-waiting/> chars 4998-5149: "Here’s the part most businesses get backwards: an objectively longer wait with something to do can beat an objectively shorter wait with nothing to do."
  - S14 <https://www.linkedin.com/pulse/psychology-waiting-how-improve-perceived-loading-time-islam-mqqyc> chars 663-742: "When users have something to do during a wait, time feels like it moves faster."
  - S14 <https://www.linkedin.com/pulse/psychology-waiting-how-improve-perceived-loading-time-islam-mqqyc> chars 1850-1911: "Delivering partial content early reduces perceived wait time."

**C12** [DERIVED] Digital abandonment is driven by low switching cost: leaving means tapping another app, not driving elsewhere. Cited thresholds put irritation at about four seconds and most users gone by ten, with a separate claim that 53% leave after three seconds. The sources do not test whether lost in-progress work causes abandonment, so that third explanation in the question is unsupported here.
  - S13 <https://neurolaunch.com/the-psychology-of-waiting/> chars 13750-13897: "When leaving a queue means walking out the door and driving somewhere else, people stick around. When it means tapping a different app, they don’t."
  - S14 <https://www.linkedin.com/pulse/psychology-waiting-how-improve-perceived-loading-time-islam-mqqyc> chars 364-463: "A 2023 Google study found that 53% of users abandon a site if it takes more than 3 seconds to load."
  - S11 <https://www.psychologytoday.com/us/blog/story-over-spreadsheet/202501/the-death-of-patience> chars 1456-1594: "Four seconds**. That's how long we'll wait for a website to load before irritation sets in. By 10 seconds, most of us have already bailed."

**C13** [DERIVED] The contents do not contain any failed replications of form findings; they restate the same guidelines (top-aligned labels, single column, no placeholder-only labels) and cite a few studies as confirmation. The one rule that gets qualified is label placement: left-aligned labels are acceptable on short forms, and one source argues they suit complex forms where slowing users down is intended. So the question of what failed to replicate is not answered by these sources, and their confident tone should not be read as proof of replication.
  - S16 <https://fomr.io/blog/form-ux-best-practices> chars 1375-1585: "The Nielsen Norman Group confirmed this in their own testing and added a nuance: left-aligned labels work acceptably when the form is short (three to four fields) and the labels are all roughly the same length."
  - S17 <https://ivyforms.com/blog/form-ux-design/> chars 5874-6043: "Left-aligned labels have one legitimate use case: complex forms on large screens where slowing the user down is intentional (tax forms, legal documents, medical intake)."

**C14** [DERIVED] One guide claims multi-step forms with a progress bar give an 86% conversion lift over long single-page forms, while its own table shows single-page forms with 1-3 fields converting at 50-60% against 28-35% for multi-step. Another source warns that progress bars can backfire when they move unevenly and make users feel tricked. The numbers come from CRO analyses and one company case (Empire Flippers, +51.6% in 47 days), not controlled replications, so expect your lift to be smaller and context-dependent.
  - S17 <https://ivyforms.com/blog/form-ux-design/> chars 4250-4426: "Multi-step forms with a progress bar produce an **86% conversion lift** compared to long single-page forms containing the same fields, according to Foundry CRO analysis (2026)."
  - S16 <https://fomr.io/blog/form-ux-best-practices> chars 11821-11918: "The key is honesty. If you say “3 steps” and then add a surprise fourth step, users feel tricked."
  - _ledger: OBSERVED number(s) absent from verified spans: 28, 35%, 47, 50, 51.6%, 60%_

**C15** [HYPOTHESIS] One source says teams test button copy and color repeatedly while field count and label placement rarely get tested, though those two tend to have far larger impacts. Another cites a vendor claim that specific button text beats generic labels by 30% or more, which is a cross-site average and not evidence it will hold for your users. Treat the ranking of impact as a claim to test, not a finding.
  - S17 <https://ivyforms.com/blog/form-ux-design/> chars 23968-24145: "Most teams test the wrong things first. Button copy and color get tested repeatedly. Field count and label placement rarely do. Those latter two tend to have far larger impacts."
  - S16 <https://fomr.io/blog/form-ux-best-practices> chars 9930-10044: "Research from Unbounce found that specific, value-oriented button text outperformed generic labels by 30% or more."

**C16** [DERIVED] Baymard's usability study of 18 mobile e-commerce sites (over a thousand checkout fields) found labels above the field work best on phones because left labels truncate input, so users miss typos and retype whole entries. The exception is landscape, where the keyboard leaves only 33% of an iPhone 4S screen (18% on a Samsung Galaxy S Plus) for the page, so left-aligned labels become preferable there.
  - S19 <https://baymard.com/research-articles/mobile-form-usability-label-position> chars 76-287: "After completing a large-scale usability study of 18 mobile e-commerce sites, which included test subjects completing more than a thousand mobile checkout form fields, the answer is: *above, with one exception*."
  - S19 <https://baymard.com/research-articles/mobile-form-usability-label-position> chars 3877-4020: "For instance, when in landscape mode on an iPhone 4S, only 33% of the screen displays the actual webpage with the form the user is filling out."

**C17** [DERIVED] The sources qualify the top-label advantage rather than contradicting it: Nielsen Norman Group reportedly found left-aligned labels acceptable for three to four fields with similar label lengths. Beyond that the uneven gutter adds visual noise. A second source agrees left labels are tolerable only for very short forms. No source here reports a study where left labels actually won on speed or errors, so the opposite result is not documented in this material.
  - S18 <https://fomr.io/blog/form-ux-best-practices> chars 1375-1585: "The Nielsen Norman Group confirmed this in their own testing and added a nuance: left-aligned labels work acceptably when the form is short (three to four fields) and the labels are all roughly the same length."
  - S20 <https://subux.pro/guides/article/label-placement-in-forms> chars 1100-1186: "For compact desktop forms with very few fields, left-aligned labels can be acceptable."

**C18** [DERIVED] The headline figure traces to Wroblewski's 2008 eye-tracking study, and the vendor articles repeat it without independent replication data. None of the supplied contents reports tests across age groups or languages, and the only language note is that right-aligned labels suit right-to-left scripts. Evidence of no difference or a reversal is therefore absent here, which is not the same as showing the effect is universal.
  - S18 <https://fomr.io/blog/form-ux-best-practices> chars 0-152: "In 2008, Luke Wroblewski published eye-tracking data showing that top-aligned labels let users complete forms nearly twice as fast as left-aligned ones."
  - S21 <https://www.formsite.com/blog/field-labels-positions/> chars 897-1062: "Right labels appear mostly with rtl (right-to-left) languages and when [setting the form alignment to the right](https://formsite.com/blog/align-left-right-center/)."
