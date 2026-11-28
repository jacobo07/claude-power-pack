# UI Motion, Vestibular Safety, and WCAG 2.2: Evidence Report

## 1. Bottom line

**The research collected covers only a narrow slice of your question.** It addresses vestibular risk and how WCAG treats motion. It contains **no evidence** on:

- the measured effect of animation, transitions or microinteractions on usability, perceived performance or comprehension
- `prefers-reduced-motion` adoption rates
- findings that failed to replicate

Those are gaps, not null results. I have not filled them with recalled studies, because I cannot give you sample sizes, dates or DOIs for them that I could stand behind.

**Source quality is also weaker than you asked for.** The ledger cites sources only as S1 to S12, and S3, S8 and S11 are not attributed to any claim. Only S1 (Vestibular Disorders Association, 2023) and S10 (an audit provider) are named. Most others are described as health-information pages, WCAG explainers, or audit commentary. The only experimental evidence is S2 (vection induces nausea), and its design and sample size were not captured. **Not one claim below is backed by a primary peer-reviewed study or the WCAG text itself.** All of them rest on secondary sources, and I mark each as measured, vendor-asserted or opinion where the ledger allows.

## 2. Coverage against your questions

| Your question | Evidence collected | Status |
|---|---|---|
| Effect of animation on usability | None | **Gap** |
| Effect on perceived performance | None | **Gap** |
| Effect on comprehension | None | **Gap** |
| Vestibular disorders: mechanism and affected groups | Yes, secondary sources | Partial |
| `prefers-reduced-motion` adoption | None | **Gap** |
| WCAG 2.2 motion criteria | Yes, explainers only, with a level conflict | Partial |
| Failed replications | None | **Gap** |
| Primary sources with sample sizes | Not captured, except that S2 is experimental | **Gap** |

## 3. Vestibular and visually induced symptoms

### 3.1 Mechanism: sensory conflict
- **[VERIFIED][MEDIUM]** Dizziness and nausea arise when visual, inner-ear and body signals disagree. The conflict runs in both directions:
  - Reading in a moving car: the body moves while the eyes see a still page.
  - Sitting still while watching fast scrolling, video, VR or passing traffic: the eyes see motion while the body does not.
- Content that makes a seated user feel they are moving is therefore a risk, whether or not the user has a diagnosed condition.
- Basis: S4 and S5 describe the same mechanism and list scrolling, fast video, games and VR as triggers. S2 shows experimentally that illusory self-motion (vection) induces nausea.
- **Measurement type:** S2 is experimental (**measured**). S4 and S5 are explanatory health content. Sample size and effect size for S2 were **not captured**, and the experiment was not about UI animation specifically.

### 3.2 Who is most affected
- **[VERIFIED][MEDIUM]** Sensitivity concentrates in people with:
  - migraine or vestibular migraine
  - persistent postural-perceptual dizziness (PPPD)
  - prior concussion
  - inner-ear disorders
  - uncorrected eye-alignment problems
- Visually busy settings hit these people hardest: patterned floors, crowds, grocery aisles, rapid scene changes.
- The affected group is hard to identify by sight alone.
- Basis: S4 and S5 independently list these conditions and triggers.
- **Thin evidence:** no prevalence figures were captured. "Sizeable segment" is an inference, not a measured number.

### 3.3 Specific UI patterns
- **[DERIVED][LOW]** The Vestibular Disorders Association (VDA, 2023) says parallax is very unsettling for people with balance disorders. It also says autoplay can push sudden bright or flashing images at users as they scroll.
- The VDA advises users to enable the phone's reduce-motion setting and disable autoplay on social platforms. Sites that ignore those preferences force the symptoms.
- **Source quality:** one patient-advocacy source. It gives **no prevalence or outcome figures**. This is **advocacy/opinion with clinical plausibility**, not measured UI evidence.

## 4. WCAG and motion

### 4.1 What the standard requires, and at which level
- **[VERIFIED][MEDIUM]** The requirement to let users disable motion triggered by their own actions (the basis for reduced-motion support) is **Level AAA**.
- Pause/stop/hide and the three-flash limit are the motion rules needed for a standard compliance claim.
- A site can therefore claim AA conformance and still ship parallax and sliding transitions that make vestibular-sensitive users ill, unless the AAA behavior is written into the contract.
- Basis: S6 and S9 both place animation-from-interactions at AAA and note that most projects target AA.

**Unresolved conflict in the sources:**
- One source classifies 2.2.2 (pause/stop/hide) and 2.3.1 (three flashes) as Level A. Another calls them AA.
- **Check the WCAG text before contracting.**
- *My background knowledge, outside the research ledger and unverified here:* the published WCAG puts both 2.2.2 and 2.3.1 at Level A, and animation from interactions (2.3.3) at AAA. WCAG 2.2 added no new motion criteria beyond WCAG 2.1. Treat this as a lead to verify against w3.org, not as a finding.

### 4.2 Reduced-motion handling is not a substitute for baseline controls
- **[DERIVED][MEDIUM]** The pause/stop/hide rule applies regardless of a user's motion preference. An auto-advancing carousel still needs a visible pause button even when reduced-motion handling is built.
- Flashing above three times per second is a seizure hazard that no preference setting excuses.
- Reduced-motion support is an extra layer.
- Basis: S9 states this explicitly. S7 and S6 independently list pause/stop/hide and the three-flash rule as separate required items.

### 4.3 Recurring failure patterns
- **[DERIVED][MEDIUM]** A small set of patterns accounts for most motion problems:
  - auto-advancing carousels without pause controls
  - parallax
  - full-screen slide or zoom transitions
  - autoplaying background video
  - looping GIFs
- The most common failure is ignoring the reduced-motion setting entirely.
- A review that checks these items with the setting turned on should catch most issues.
- **Thin evidence:** the sources give **no audit statistics** on how often sites claiming compliance still fail. The checklist inference is mine, not a measured result.

## 5. Why passing an audit is not enough

- **[DERIVED][MEDIUM]** The audit sources say a passed checklist or scanner does not prove a real person can complete a task, and that a perfect Lighthouse score does not mean the page is usable.
- None of them mention vestibular disorders, dizziness, nausea or migraine. A site could pass every item they describe and still harm those users.
- Extending this to vestibular harm is **my inference**. The sources do not state it. Basis: S12 and related audit content. This is **opinion/commentary**, not measured.
- **[DERIVED][MEDIUM]** One audit provider (S10) lists as an explicit purpose of its audits the recognition of issues that may not block WCAG conformance but adversely affect user experience.
  - Requesting this category in scope is a plausible route to capture vestibular-type harm that passes AA.
  - The source does not name vestibular cases. The link is inferred.
  - This is **vendor-asserted**.

## 6. What this evidence does not support
- No claim here quantifies the **benefit** of animation. The ledger holds nothing for or against claims that transitions improve comprehension, reduce perceived wait time, or aid usability. Any such claim from me would be unsourced.
- No claim states how many users enable reduced-motion settings.
- No claim names a failed replication. I cannot say whether the animation-usability literature has replication problems, only that I have no evidence on it.

## 7. Suggested next steps

**Close the gaps (research tasks):**
1. Retrieve the WCAG 2.2 text directly (SC 2.2.2, 2.3.1, 2.3.2, 2.3.3) to settle the A/AA conflict and record the exact definitions.
2. Search for controlled studies on animation and usability, perceived performance and comprehension. Record sample size, task and date for each.
3. Look for any survey or telemetry data on `prefers-reduced-motion` adoption. Expect weak coverage, since browsers do not report it by default. **[HYPOTHESIS]** Adoption is probably low in absolute terms but nonzero and concentrated in affected groups.
4. Find the primary study behind S2 (vection and nausea) and capture its sample size.

**Practical measures (my suggestions, not research findings):**
- **[HYPOTHESIS]** Contract for AAA-style motion behavior (2.3.3) explicitly, and require a visible pause control independent of OS settings.
- **[HYPOTHESIS]** Test with the OS reduce-motion setting on, and include at least some participants with vestibular migraine or PPPD in task-level testing.
- **[HYPOTHESIS]** Treat parallax, autoplay video and full-screen transitions as opt-in rather than opt-out, since they are the most commonly named triggers.
- **[HYPOTHESIS]** Replace large-scale motion with opacity or color changes under reduced motion, rather than removing all feedback. Note that this is a design judgment I have not supported with evidence.

## 8. Confidence summary

| Claim | Tag | Basis | Measurement type |
|---|---|---|---|
| Sensory-conflict mechanism | [VERIFIED][MEDIUM] | S2, S4, S5 | Experimental plus explanatory |
| Affected groups | [VERIFIED][MEDIUM] | S4, S5 | Explanatory |
| Parallax and autoplay as triggers | [DERIVED][LOW] | S1 (VDA 2023) | Advocacy/opinion |
| Reduced-motion criterion is AAA | [VERIFIED][MEDIUM] | S6, S9 | Standard explainers |
| Pause/stop/hide independent of preference | [DERIVED][MEDIUM] | S9, S7, S6 | Explainers |
| Common failure patterns | [DERIVED][MEDIUM] | S9, S6, S8 | Explainers, no audit data |
| Audits do not prove vestibular safety | [DERIVED][MEDIUM] | S12 | Opinion plus inference |
| Audit scope can include non-conformance issues | [DERIVED][MEDIUM] | S10 | Vendor-asserted |

## Contradicciones detectadas (1)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [3] afirma: Pause/stop/hide and the three-flash limit are required baseline rules that apply regardless of motion preference, and are separate required items from reduced-motion support. · Fuente [4] afirma: Pause/stop/hide (2.2.2) and three-flash (2.3.1) are the motion rules needed for a standard compliance claim, but the sources disagree on whether they are Level A or Level AA.
El conflicto NO está resuelto. Explicación probable: causa no identificada (UNKNOWN).
Para el operador: The substance (separate pause controls and flash avoidance are required) is consistent, but the conformance tier is stated inconsistently across sources and cannot be resolved here; confirm against the WCAG standard before contracting.

## Sources

- <https://vestibular.org/article/coping-support/living-with-a-vestibular-disorder/digital-devices/>
- <https://pmc.ncbi.nlm.nih.gov/articles/PMC4358679/>
- <https://pmc.ncbi.nlm.nih.gov/articles/PMC7359147/>
- <https://specialty.vision/article/managing-visual-motion-sensitivity-relief-from-dizziness-and-nausea/>
- <https://danielcameronmd.com/why-does-motion-make-me-feel-dizzy-or-sick-2/>
- <https://css-tricks.com/accessible-web-animation-the-wcag-on-animation-explained/>
- <https://dequeuniversity.com/checklists/web/animation-motion-timed>
- <https://www.atomica11y.com/accessible-design/animation/>
- <https://a11ypath.com/guides/motion-and-animation/>
- <https://www.continualengine.com/blog/wcag-audit/>
- <https://www.adacompliancepros.com/blog/manual-vs-automated-accessibility-testing>
- <https://fuselabcreative.com/accessibility-audit-guide/>

## Run metadata

- **Prompt:** What is the measured effect of UI animation, transitions and microinteractions on usability, perceived performance and comprehension? What does the evidence say about vestibular disorders, prefers-reduced-motion adoption, and WCAG 2.2 criteria on motion and animation? For every claim give the primary source (peer-reviewed study, standard such as WCAG, dataset with sample size and date, controlled experiment) and say whether it was measured, vendor-asserted or opinion. Name findings that failed to replicate. Prefer 2020-2026 sources. Mark anything unverified.
- **Depth / breadth:** 2 / 3
- **Queries used:** 5 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: bs4-strip, trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 201.4 s
- **Errors during run:** 18
- **Started at:** 2026-11-12T02:50:00Z
- **Module version:** deep_research 0.4.1
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 3 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 4/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY
- **E2 landscape:** B_ACADEMIC×1, C_PRACTITIONER×2, D_VENDOR×1, UNKNOWN×8 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** VERIFIED 3, DERIVED 5 · 2 label(s) demoted by the evidence gates
- **E4 contradictions:** 1 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `VENDOR_ONLY` / LOW [EVIDENCE] — 0 source(s), families none — _What do controlled experiments with measured task times, error rates and perceived waiting_
- `UNCLASSIFIED` / LOW [BOUNDARY] — 1 source(s), families UNKNOWN — _When does motion on screen trigger dizziness, nausea or disorientation in people with vest_
- `THIN` / MEDIUM [MECHANISM] — 4 source(s), families B_ACADEMIC, UNKNOWN — _Why do some kinds of on-screen movement trigger dizziness or nausea in people with balance_
- `THIN` / MEDIUM [COUNTEREXAMPLE] — 4 source(s), families C_PRACTITIONER, UNKNOWN — _What do the current accessibility standards actually require for animation and motion, how_
- `THIN` / MEDIUM [COUNTEREXAMPLE] — 3 source(s), families C_PRACTITIONER, D_VENDOR, UNKNOWN — _What happens to sites that pass an automated or manual WCAG AA audit but still cause dizzi_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S014193822...': page-fetch: https://www.sciencedirect.com/science/article/pii/S0141938226000995: HTTP Error 403: Forbidden`
- `fetch_page 'https://academic.oup.com/jcr/article/53/1/136/8165440...': page-fetch: https://academic.oup.com/jcr/article/53/1/136/8165440: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.mdpi.com/0718-1876/20/4/306...': page-fetch: https://www.mdpi.com/0718-1876/20/4/306: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S016981412...': page-fetch: https://www.sciencedirect.com/science/article/pii/S0169814126000843: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.researchgate.net/publication/393105512_Optimizin...': page-fetch: https://www.researchgate.net/publication/393105512_Optimizing_Animation_Speed_Convex_Effects_on_Perceived_Waiting_Time_and_Digital_Customer_Experience: HTTP Error 403: Forbidden`
- `no markdowns extracted for 'What do controlled experiments with meas'`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S003193842...': page-fetch: https://www.sciencedirect.com/science/article/pii/S0031938422003201: HTTP Error 403: Forbidden`
- `fetch_page 'https://teamdynamix.umich.edu/TDClient/30/Portal/KB/PrintArt...': page-fetch: https://teamdynamix.umich.edu/TDClient/30/Portal/KB/PrintArticle?ID=14019: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: self-signed certificate in certificate chain (_ssl.c:1010)>`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S147159532...': page-fetch: https://www.sciencedirect.com/science/article/pii/S1471595325001325: HTTP Error 403: Forbidden`
- `fetch_page 'https://balanceanddizziness.org/disorders/vestibular-disorde...': page-fetch: https://balanceanddizziness.org/disorders/vestibular-disorders/motion-and-cyber-sickness/: Remote end closed connection without response`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S096663622...': page-fetch: https://www.sciencedirect.com/science/article/pii/S0966636222000364: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims a measured datum but neither the learning nor its evidence carries a quantity — demoted to DERIVED`
- `fetch_page 'https://www.w3.org/WAI/WCAG21/Understanding/animation-from-i...': page-fetch: https://www.w3.org/WAI/WCAG21/Understanding/animation-from-interactions.html: HTTP Error 403: Forbidden`
- `epistemic demoted VERIFIED -> DERIVED: ledger: VERIFIED needs 2 independent lineages, verified spans cover 1`
- `decomposition narrow: only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY`
- `fetch_page 'https://www.w3.org/WAI/WCAG21/Understanding/animation-from-i...': page-fetch: https://www.w3.org/WAI/WCAG21/Understanding/animation-from-interactions.html: HTTP Error 403: Forbidden`
- `fetch_page 'https://titleii.org/accessibility-audit...': page-fetch: https://titleii.org/accessibility-audit: HTTP Error 403: Forbidden`

</details>


## Evidence ledger

- **Claims:** 11 · with a verified quote: 11 (rate 1.0)
- **Quotes:** 20 offered, 0 rejected (not verbatim / unknown source / length)
- **Sources:** 12 snapshots in 12 independent lineage(s); 0 URL(s) were byte-identical copies
- **Labels lowered by the ledger:** 1
- **Sources with instruction-like text (treated as data):** 0

**C1** [DERIVED] The Vestibular Disorders Association says parallax (background moving slower than foreground) is very unsettling for people with balance disorders, and autoplay can push sudden bright or flashing images at them as they scroll. Users are told to turn on the phone's reduce-motion setting and disable autoplay on social platforms, so sites that ignore these preferences are the ones forcing the symptoms.
  - S1 <https://vestibular.org/article/coping-support/living-with-a-vestibular-disorder/digital-devices/> chars 2693-2773: "This motion difference can be very unsettling for people with balance disorders."
  - S1 <https://vestibular.org/article/coping-support/living-with-a-vestibular-disorder/digital-devices/> chars 3085-3235: "If you enjoy social media, be aware of a controversial setting called Autoplay, which allows sudden bright or flashing images as you scroll past them."

**C2** [DERIVED] The source lists triggers beyond scrolling motion: gallery-view video meetings that force constant eye scanning, animated or gimmicky backgrounds, and flickering fluorescent light. Meeting and collaboration features can therefore cause symptoms even when OS-level motion reduction is on, and giving users a fixed single-speaker view is the suggested mitigation.
  - S1 <https://vestibular.org/article/coping-support/living-with-a-vestibular-disorder/digital-devices/> chars 7666-7743: "Having only the person speaking on the screen will help reduce eye movements."
  - S1 <https://vestibular.org/article/coping-support/living-with-a-vestibular-disorder/digital-devices/> chars 7864-7904: "Avoid animated and gimmicky backgrounds."

**C3** [VERIFIED] Dizziness and nausea arise when visual, inner-ear and body signals disagree. This works in both directions: reading in a moving car (body moves, eyes see a still page) and sitting still while watching fast scrolling, video, VR or passing traffic (eyes see motion, body does not). Content that makes a seated user feel they are moving is therefore a risk, regardless of whether the user has a diagnosed condition.
  - S5 <https://danielcameronmd.com/why-does-motion-make-me-feel-dizzy-or-sick-2/> chars 1825-2095: "A person may be physically still while watching rapidly moving images, scrolling on a screen, using virtual reality, or looking at passing traffic. The eyes signal substantial movement even though the vestibular system detects little or no corresponding physical motion."
  - S2 <https://pmc.ncbi.nlm.nih.gov/articles/PMC4358679/> chars 7594-7684: "Motion sickness, induced by vection, is a form of visually induced motion sickness (VIMS)."

**C4** [VERIFIED] Sensitivity is concentrated in people with migraine or vestibular migraine, persistent postural-perceptual dizziness, prior concussion, inner-ear disorders and uncorrected eye-alignment problems. Visually busy settings (patterned floors, crowds, grocery aisles, rapid scene changes) hit these people hardest, so the audience for motion-heavy experiences is not uniform and the affected group is hard to spot by sight alone.
  - S4 <https://specialty.vision/article/managing-visual-motion-sensitivity-relief-from-dizziness-and-nausea/> chars 6831-7027: "Persistent postural perceptual dizziness is a common condition characterized by chronic dizziness and unsteadiness that worsens in visually busy environments like grocery stores or shopping malls."
  - S5 <https://danielcameronmd.com/why-does-motion-make-me-feel-dizzy-or-sick-2/> chars 5131-5333: "Grocery aisles, patterned floors, crowds, traffic, large screens, scrolling text, and rapidly changing visual scenes require the brain to process substantial amounts of movement and spatial information."

**C5** [DERIVED] In a 98-person study using a 10-minute video rotating 360 degrees at 0.2 Hz on a tilted 18-degree axis, people split sharply: only those in the top quartile of reported nausea counted as nausea-sensitive, and the bottom quartile reported none. The reaction was also visible in measurable body signals (heart-rate nervous-system balance, stomach rhythm, hormones), so it is a real physiological response and not mere exaggeration. Testing on small samples can easily miss sensitive users.
  - S2 <https://pmc.ncbi.nlm.nih.gov/articles/PMC4358679/> chars 13583-13712: "The point of view rotated, panning the scene through 360 deg at a rate of 0.2 Hz about an axis tilted 18 deg from earth vertical."
  - S2 <https://pmc.ncbi.nlm.nih.gov/articles/PMC4358679/> chars 1866-1920: "Nausea is a highly individual and variable experience."

**C6** [DERIVED] The pause/stop/hide rule applies regardless of a user's motion preference, so an auto-advancing carousel still needs a visible pause button even when reduced-motion handling is built. Flashing above three times per second is a seizure hazard that no preference setting excuses. Reduced-motion support is an extra layer, not a substitute for the baseline controls.
  - S9 <https://a11ypath.com/guides/motion-and-animation/> chars 6141-6281: "2.2.2 applies regardless of the user's motion preference — a carousel still needs a pause button even for users who have not reduced motion."
  - S9 <https://a11ypath.com/guides/motion-and-animation/> chars 8161-8267: "Any content flashing more than three times per second — a seizure risk that no preference setting excuses."
  - _ledger: VERIFIED needs 2 independent lineages, verified spans cover 1_

**C7** [VERIFIED] The requirement to let users disable motion triggered by their own actions (the criterion behind reduced-motion support) is Level AAA, while pause/stop/hide and the three-flash limit are the motion rules needed for a standard compliance claim. A site can therefore claim AA conformance and still ship parallax and sliding transitions that make vestibular-sensitive users ill, unless you ask for the AAA behavior in the contract. One source classifies the first two criteria as Level A and another calls them AA, so the exact tier should be confirmed against the standard before contracting.
  - S9 <https://a11ypath.com/guides/motion-and-animation/> chars 2219-2354: "2.3.3 Animation from Interactions | AAA | Let users disable non-essential motion triggered by their own actions (scroll, hover, click)."
  - S6 <https://css-tricks.com/accessible-web-animation-the-wcag-on-animation-explained/> chars 7503-7614: "In general, most people are aiming for level AA compliance when they say they are making an accessible website."

**C8** [DERIVED] A small set of patterns accounts for most motion problems: auto-advancing carousels without pause controls, parallax, full-screen slide or zoom transitions, autoplaying background video, and looping GIFs. The most common failure is ignoring the reduced-motion setting entirely. A review that checks these few items, with the setting turned on, catches most issues. The sources give no audit statistics on how often sites claiming compliance still fail.
  - S9 <https://a11ypath.com/guides/motion-and-animation/> chars 5077-5161: "A few patterns cause most motion-related complaints. Each has an accessible version."
  - S9 <https://a11ypath.com/guides/motion-and-animation/> chars 7626-7716: "The most common failure — animations play the same for everyone regardless of the setting."

**C9** [DERIVED] The audit sources say outright that passing a checklist or scanner does not prove a real person can complete a task, and that a perfect Lighthouse score does not mean the page is usable. None of them mention vestibular disorders, motion-triggered dizziness, nausea or migraine, so a site can pass every item they describe and still harm those users without any of the audit frameworks flagging it.
  - S12 <https://fuselabcreative.com/accessibility-audit-guide/> chars 7849-8032: "Passing every item still does not prove a real person can complete a task, which is why the checklist runs alongside manual testing on assistive technology rather than in place of it."
  - S12 <https://fuselabcreative.com/accessibility-audit-guide/> chars 10350-10461: "None of these replaces a person, and a perfect Lighthouse accessibility score does not mean the page is usable."

**C10** [DERIVED] One audit provider lists as an explicit purpose of its audits the recognition of accessibility issues that may not impede WCAG conformance but adversely affect user experiences. Asking for this category in the scope is the route by which vestibular-type harm that passes AA could be captured and prioritized, though the source does not name vestibular cases.
  - S10 <https://www.continualengine.com/blog/wcag-audit/> chars 946-1052: "Recognize accessibility issues that may not impede WCAG conformance but adversely affect user experiences."

**C11** [DERIVED] The three audit guides focus on legal exposure, screen readers, keyboard use, contrast and documents, and none documents cases of compliant sites causing dizziness, nausea or migraine. Their typical failure stories are lawsuits, demand letters and procurement reviews, so the documentation of vestibular harm on AA-passing sites sits elsewhere.
  - S12 <https://fuselabcreative.com/accessibility-audit-guide/> chars 11390-11535: "Teams that rely on a scan alone tend to find these during a procurement review or a legal demand letter, the most expensive moment to learn them."
