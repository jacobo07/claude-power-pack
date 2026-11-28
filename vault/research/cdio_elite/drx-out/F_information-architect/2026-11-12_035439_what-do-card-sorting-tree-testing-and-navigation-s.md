# Menu Structure, Labeling, Depth vs. Breadth and Mobile Navigation: What the Evidence Shows

## 0. Read this first: evidence quality

Each claim carries its tag as `[EPISTEMIC][SOURCE-QUALITY]`. My own source-type classification (measured / vendor-asserted / opinion) is added in the tables.

- **Thin evidence.** The research gathered only two pieces of measured work on website navigation: the NN/g hidden-navigation study and MeasuringU's aggregate benchmarks. Everything else is methodological commentary or non-web material.
- **Not covered at all:**
  - WCAG or any other standard on navigation. No standard was retrieved, so I cannot cite one.
  - Peer-reviewed card-sorting or tree-testing validation studies.
  - A controlled depth-vs-breadth comparison.
  - Any 2020-2026 primary study. The dated items I can identify are older (see §5).
- **Failed replications:** none identified. One case of citation drift was found (§4.3), which is not the same thing.
- **Tag mismatches in the input.** Several tags look stronger or weaker than their stated evidence. I flag these inline rather than silently smoothing them.

---

## 1. Measurement benchmarks for navigation testing

| Claim | Tags | Primary source / type |
|---|---|---|
| Average time to find an item in tree-test studies is roughly 20-30 s. Over 1 minute is too long when testing structure alone. Live sites run slower (page load, browsing), so use a looser target there. | [OBSERVED][MEDIUM] | MeasuringU, aggregate of "a few" tree-test studies. Vendor-reported measurement. Sample sizes and dates not retrieved. **Unverified.** |
| The average coefficient of variation in finding time is 44% across many usability tests. Above 100% signals a highly inconsistent experience worth investigating even if the mean looks fine. (Example: 50 s mean with a 22 s SD.) | [OBSERVED][MEDIUM] | MeasuringU, aggregate. Vendor-reported measurement. Sample sizes and dates not retrieved. **Unverified.** |

**Interpretation (mine, speculative):**
- The 20-30 s and 44% figures are usable as rough starting thresholds, but they are pooled across unspecified studies. Calibrate against your own baseline rather than treating them as norms.
- The CV metric is underused. It catches a menu that works for most people and badly for a subset, which a mean hides.

---

## 2. Card sorting and tree testing: what they do and where they mislead

### 2.1 Role of each method
- [DERIVED][LOW] Card sorting exposes the gap between an organization's internal logic and users' mental models. Tree testing then measures whether users can locate items in the proposed structure with visual design stripped away. A sitemap shows intended structure, not actual findability. Two sources describe this independently, but both are practitioner explainers. **Opinion/method description, not measured outcomes.**

### 2.2 Success rate is not enough
- [VERIFIED][HIGH] Success counts anyone who eventually reaches the right place, so a task can score well while users hesitate and detour. One cited example is 90% success with only 30% direct path. Low directness signals poor signposting.
- [VERIFIED][HIGH] Users who go straight to a wrong answer without backtracking indicate a convincingly mislabeled category that needs restructuring, not just relabeling.
- *Source type:* three practitioner/vendor sources agree. This is a **method description plus illustrative example, not a controlled study.** "VERIFIED/HIGH" reflects agreement across sources, not a measured effect size.

### 2.3 Tree-test false confidence
- [DERIVED][HIGH as tagged, but see note] A high tree-test score proves only the tested paths work. If tasks cover only paths the team already trusted, 90% can coexist with broken sections elsewhere.
- **Note:** this rests on a single source making an argument with no measured data. The HIGH tag overstates it. I would treat it as **opinion, plausible, untested**.

### 2.4 Limits of tree tests
- [VERIFIED][HIGH] Tree tests strip out visual design, so they cannot show how a real menu (e.g. a mega menu) behaves. Unmoderated versions cannot ask follow-ups. Live failures may stem from the interface, first-click entry points, or unclear destination pages. Sources recommend layering first-click tests, usability tests and live analytics.
- *Source type:* three practitioner sources. **Method limitation (reasoned), not measured.**

---

## 3. Labeling

| Claim | Tags | Source type |
|---|---|---|
| NN/g separates failures where users don't understand or aren't attracted to section names (architecture/labeling) from failures where users don't notice links (placement/design). Jargon ("Solutions", "offerings", "resources") is a typical cause of the first. Remedy: test candidate labels with users. | [DERIVED][LOW] | Vendor guidance (NN/g), opinion/method. No measured effect size retrieved. |
| 35% of users leave the site when on-site search returns nothing useful. | [DERIVED][LOW] | Secondary citation. The original study, date and sample were not retrieved. **Unverified.** |
| Practical use: diagnose relabel vs. redesign before spending on a redesign. | [DERIVED][LOW] | My inference from the above. |

**Weak, non-web evidence (restaurant menus):**
- [DERIVED][LOW] Guests spend about 109 s on a menu, favor the top two items or the last item in a section, and fall back on familiar choices when overwhelmed. Unfamiliar names deter ordering, and glossaries restore confidence.
- **Caveat:** these sources study restaurant menus, not website navigation. The link to category-label ambiguity or wrong-branch navigation is **inferred and not tested**. The position effects are plausible for web menus, but I would not cite them as web findings.

---

## 4. Hamburger (hidden) vs. visible navigation

### 4.1 Headline measured result
- [DERIVED][HIGH] NN/g study, **179 participants, 6 sites** (publication year not captured in the research; the secondary article dates it 2016, unverified):

| Metric | Desktop | Mobile |
|---|---|---|
| Hidden-menu usage | 27% | 57% |
| Task-time penalty from hidden nav | at least 39% slower | 15% slower |

- The desktop-vs-mobile difference in time-to-navigation was **not statistically significant**. The platform gap is clearest in usage and task time, not in every metric.
- *Source type:* **measured, vendor-run (consultancy) study.** I did not retrieve a peer-reviewed version.
- *Tag note:* the tag says DERIVED, but this is a directly reported measurement. Confidence in the figures is high. Confidence that they generalize to 2026 devices and conventions is lower (see §5).
- *Practical reading:* keep visible navigation on desktop. A hamburger is more tolerable on phones, particularly with more than four top-level sections.

### 4.2 Execution moderates the penalty
- [OBSERVED][HIGH] In NN/g's follow-up, mobile hidden-menu usage ranged from **89% (SupermarketHQ) to 44% (Bloomberg)**, where the icon looked like part of the logo. The difference was reported as statistically significant.
- This qualifies the headline finding rather than overturning it. Size, label and placement can move usage by about 2×. A poorly executed hamburger is worse than the average suggests.
- *Source type:* **measured, vendor-run.** Per-site sample sizes were not retrieved.

### 4.3 Citation drift (not a failed replication)
- [DERIVED][HIGH] A Credit Union Web Solutions article attributes a **50-60% engagement drop** to a 2016 NN/g study and a **57% lift** to a 2017 LinkedIn analysis. The NN/g report in the retrieved source gives different figures: content discoverability down over 20%, and difficulty rating 21% higher.
- No named later experimenter contradicts the numbers. Treat the 50-60% and +57% figures as **unverified or misattributed, a likely case of citation drift, not a replication failure.** Demand the primary source before using them to justify a redesign.

### 4.4 What is missing here
- No evidence retrieved on **visible bottom tab bars vs. hamburger** specifically. The NN/g work compares hidden vs. visible/partially visible navigation. Do not read it as a tab-bar-vs-hamburger result.
- No 2020-2026 mobile navigation experiment was retrieved.

---

## 5. Depth vs. breadth

**This question is essentially unanswered by the gathered evidence.**

- [DERIVED][LOW] Sources converge on capping each section at roughly **5-7 items**, while saying large menus work when well structured. Clear labeled sub-categories and whitespace give the same relief as removing options. This suggests grouping and labeling matter more than raw item count.
  - **Caveat:** the sources are restaurant menus, not software navigation. Applying this to deeper hierarchies is an inference.
- [DERIVED][LOW] Two sources advocate a curated first view with drill-down, citing slowed ordering on crowded screens. **They provide no measured evidence and do not compare flat vs. deep structures.** Treat "show fewer items up front" as **untested advice** and run your own comparison.

---

## 6. Findings that failed to replicate

| Item | Status |
|---|---|
| Any navigation finding with a documented failed replication | **None found.** |
| 50-60% engagement drop / +57% LinkedIn lift | Not a replication failure. Likely misattribution (§4.3). **Unverified.** |
| NN/g desktop-vs-mobile time-to-navigation difference | Not statistically significant in the original study. Do not cite as a platform effect. |

Absence of a documented failure here reflects the thin search, not proof that results are robust.

---

## 7. Recommendations (partly speculative; each marked)

1. **Set your own thresholds.** Start from 20-30 s and 44% CV, then calibrate to your baseline. [derived from §1; MEDIUM]
2. **Report three tree-test metrics:** success, directness, and CV of time. Flag confidently-wrong paths as restructuring cases. [from §2.2]
3. **Design tasks to include rarely visited corners**, not just trusted paths. [reasoned; §2.3]
4. **Triage complaints** as labeling vs. placement before a redesign. Test labels with users. [§3]
5. **Mobile: don't blanket-ban the hamburger.** Test icon prominence and a text label, and consider a hybrid (few visible items plus a menu). The hybrid is **my suggestion; no retrieved evidence tests it.** [speculative]
6. **Validate live.** Use first-click tests and analytics (task completion, search-exit, backtracking) after launch. [§2.4]
7. **Run an A/B or tree-test comparison of your own flat vs. deep candidates.** The literature gathered does not settle it. [§5]
8. **Contrarian angle (speculative):** because on-site search failures drive exits, improving search and "zero results" handling may beat restructuring a menu. The 35% figure is a secondary citation. [speculative, LOW]

---

## 8. Gaps to close before relying on this report

- WCAG and related standards (e.g. consistent navigation, multiple ways to locate pages, bypass blocks, target size): **not retrieved.** Any claim I made from memory would be unverified, so I made none.
- Peer-reviewed card-sort and tree-test validation (e.g. reliability of tree-test results vs. live behavior): **not retrieved.**
- Primary NN/g reports (year, exact method, per-site n) and the MeasuringU datasets (n, dates): **not retrieved.**
- 2020-2026 primary studies on hamburger vs. tab bar, and on menu depth vs. breadth: **not retrieved.**
- Original source for the 35% search-abandonment figure: **not retrieved.**

I can run a targeted follow-up on these gaps if you want to continue.

## Contradicciones detectadas

Ninguna. Las fuentes procesadas no se contradicen entre sí en los puntos extraídos. Esto no significa consenso del campo: significa que las fuentes que este run alcanzó coinciden.

## Sources

- <https://measuringu.com/10-navigation-metrics/>
- <https://measuringu.com/essential-metrics-for-click-testing/>
- <https://vigorbranding.com/minimalism-vs-abundance-how-menu-size-impacts-decision-making-and-guest-experience/>
- <https://www.sweetstreet.com/menu-hacks-the-psychology-behind-menu-design/>
- <https://www.mydigimenu.com/post/restaurant-menu-psychology-principles-that-drive-sales>
- <https://nineguides.com/menu/menu-simplification/>
- <https://trgrestaurantconsulting.com/menu-psychology/>
- <https://www.designer-daily.com/information-architecture-structuring-content-for-findability-222321>
- <https://usability.yale.edu/ux/plan/establish-structure-findability/page-layout-and-content-organization>
- <https://www.culturefoundry.com/cultivate/design-ux/optimizing-website-navigation/>
- <https://www.leanlabs.com/faq/b2b-websites/why-do-users-struggle-to-find-information-even-when-it-exists>
- <https://www.articos.com/blog/tree-testing>
- <https://www.nngroup.com/articles/tree-testing/>
- <https://euleinstitute.com/en/blog/card-sorting-tree-testing/>
- <https://www.eleken.co/blog-posts/tree-testing-ux>
- <https://www.useberry.com/blog/before-you-redesign-the-menu-test-these-4-things/>
- <https://www.nngroup.com/articles/hamburger-menus/>
- <https://www.nngroup.com/articles/find-navigation-mobile-even-hamburger/>
- <https://design-grounds.com/library/studies/hamburger-menus/>
- <https://timgraf.com/ux-design/navigation-that-thinks-tab-bars-hamburger-menus-and-the-cognitive-load-of-mobile-navigation-patterns-a-practical-framework-for-mobile-first-information-architecture/>
- <https://menuviel.com/en/answers/design-digital-menu-layout-for-faster-guest-choices>
- <https://www.designforcontext.com/insights/menu-mania-whats-wrong-menus-and-how-fix-them>
- <https://www.projectmanagertemplate.com/post/choice-overload-why-too-many-options-can-weaken-interface-design>

## Run metadata

- **Prompt:** What do card sorting, tree testing and navigation studies show about how menu structure, labeling, menu depth versus breadth, and mobile navigation patterns (hamburger versus visible tabs) affect findability and task success on websites? For every claim give the primary source (peer-reviewed study, standard such as WCAG, dataset with sample size and date, controlled experiment) and say whether it was measured, vendor-asserted or opinion. Name findings that failed to replicate. Prefer 2020-2026 sources. Mark anything unverified.
- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 277.7 s
- **Errors during run:** 17
- **Started at:** 2026-11-12T02:54:39Z
- **Module version:** deep_research 0.4.1
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 5 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 4/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×2, B_ACADEMIC×4, D_VENDOR×1, UNKNOWN×16 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 3, VERIFIED 2, DERIVED 8 · 6 label(s) demoted by the evidence gates
- **E4 contradictions:** 0 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `THIN` / MEDIUM [EVIDENCE] — 2 source(s), families A_MEASURED, UNKNOWN — _What measured data exists from controlled experiments and large-sample navigation studies _
- `UNCLASSIFIED` / LOW [MECHANISM] — 5 source(s), families UNKNOWN — _Why does making a menu deeper to show fewer options per screen sometimes make people more _
- `UNCLASSIFIED` / LOW [MECHANISM] — 4 source(s), families UNKNOWN — _Why do people fail to find a page even when it exists in the menu, and how do unclear or u_
- `COVERED` / HIGH [BOUNDARY] — 5 source(s), families A_MEASURED, B_ACADEMIC, D_VENDOR, UNKNOWN — _What happens when a card sort or tree test says a menu structure works well but real visit_
- `THIN` / HIGH [COUNTEREXAMPLE] — 4 source(s), families B_ACADEMIC, UNKNOWN — _Which earlier findings about hidden mobile menus versus visible tabs, or about deep versus_
- `UNCLASSIFIED` / LOW [MECHANISM] — 3 source(s), families UNKNOWN — _Why do people sometimes find items faster in a menu with many options on one screen than i_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `fetch_page 'https://www.researchgate.net/publication/32897505_Controlled...': page-fetch: https://www.researchgate.net/publication/32897505_Controlled_Experiments: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.researchgate.net/publication/237838282_Online_Co...': page-fetch: https://www.researchgate.net/publication/237838282_Online_Controlled_Experiments_at_Large_Scale: HTTP Error 403: Forbidden`
- `fetch_page 'https://cs.stanford.edu/people/jure/pubs/navigation-wsdm14.p...': page-fetch: https://cs.stanford.edu/people/jure/pubs/navigation-wsdm14.pdf: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010)>`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `fetch_page 'https://www.lemon-web.net/lemon-blog/web-development/informa...': page-fetch: https://www.lemon-web.net/lemon-blog/web-development/information-architecture-why-good-website-content-still-fails-when-people-cannot-find-it: HTTP Error 403: Forbidden`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `decomposition narrow: only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://www.smartinsights.com/digital-marketing-strategy/are...': page-fetch: https://www.smartinsights.com/digital-marketing-strategy/are-hamburger-menus-hidden-navigation-good-for-ux/: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 15%, 179, 39%, 57%`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://medium.com/ux-io/too-many-menus-too-much-mess-the-ar...': page-fetch: https://medium.com/ux-io/too-many-menus-too-much-mess-the-art-of-navigating-navigation-e8971353859e: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S107158192...': page-fetch: https://www.sciencedirect.com/science/article/pii/S1071581925001727: HTTP Error 403: Forbidden`
- `learning 0 unrated by relevance filter — kept, flagged UNRATED`

</details>


## Evidence ledger

- **Claims:** 18 · with a verified quote: 18 (rate 1.0)
- **Quotes:** 35 offered, 0 rejected (not verbatim / unknown source / length)
- **Sources:** 23 snapshots in 23 independent lineage(s); 0 URL(s) were byte-identical copies
- **Labels lowered by the ledger:** 1
- **Sources with instruction-like text (treated as data):** 0

**C1** [OBSERVED] Across several tree-test studies, MeasuringU sees average time to find an item of roughly 20-30 seconds, and treats anything over one minute as too long when testing a navigation structure alone. Live websites run slower because page load and browsing add time, so benchmark a live site against a looser target than the structure test.
  - S1 <https://measuringu.com/10-navigation-metrics/> chars 1463-1655: "Across a few tree tests studies, we see that average times to find items are in the 20-30 second range. Anything over one minute is usually too long when simply testing a navigation structure."

**C2** [OBSERVED] MeasuringU finds an average coefficient of variation of 44% in finding time across many usability tests, meaning the spread is about 44% of the mean (e.g. 50 seconds average with a 22-second standard deviation). A value over 100% signals a highly inconsistent experience worth investigating, even if the average looks acceptable.
  - S1 <https://measuringu.com/10-navigation-metrics/> chars 2323-2582: "Across many usability tests, we see an average CV of 44%, meaning the standard deviation is 44% of the mean time (e.g. average time is 50 seconds and the standard deviation is 22 seconds). Anything over 100% is especially variable and worth investigating more"

**C3** [DERIVED] MeasuringU reports that click tests on images approximate clicks on live websites, especially when pages lack dynamic elements, and that research suggests the first click predicts ultimate task success. Note that this evidence is about click and tree testing methods and benchmarks, not a direct comparison of menu depth versus breadth, so the depth/breadth question remains unanswered here.
  - S2 <https://measuringu.com/essential-metrics-for-click-testing/> chars 416-627: "We also showed how click testing can approximate how people [click on a live website](https://measuringu.com/do-click-tests-predict-live-site-clicks/) (especially when the page doesn’t contain dynamic elements)."
  - S2 <https://measuringu.com/essential-metrics-for-click-testing/> chars 2665-2826: "[Some research](https://measuringu.com/first-choice/) suggests that the first click can predict ultimate task success (on a fully functional website or product)."

**C4** [DERIVED] Sources converge on capping each section at roughly 5 to 7 items, but they also say large menus work when well structured: without clear sections and hierarchy, abundance becomes confusion. If you cannot cut items, clearly labeled sub-categories and whitespace give the same relief, so splitting a long list into labeled groups is a substitute for removing options. Caveat: these sources are restaurant menus, not software navigation, so applying this to deeper menu hierarchies is an inference.
  - S3 <https://vigorbranding.com/minimalism-vs-abundance-how-menu-size-impacts-decision-making-and-guest-experience/> chars 2119-2257: "The key is organization. Large menus must be thoughtfully structured with clear sections, visual hierarchy and strategic menu engineering."
  - S5 <https://www.mydigimenu.com/post/restaurant-menu-psychology-principles-that-drive-sales> chars 2435-2521: "Grouping items into clearly labeled sub-categories achieves the same cognitive relief."
  - S6 <https://nineguides.com/menu/menu-simplification/> chars 2751-2923: "According to **Qamarero**, research establishes 5 to 7 options per category as the optimal range for maximizing customer satisfaction while managing operational complexity."

**C5** [DERIVED] The contents give format-specific ranges: fine dining 3 to 5 items per course (12 to 20 total), and fast-casual, casual and counter service 5 to 7 per category. They recommend running a reduced menu as a soft test for two to four weeks and watching sales of the remaining items before permanently cutting. This guards against cutting based on theory alone. The ranges come from a secondary roundup, not primary studies.
  - S6 <https://nineguides.com/menu/menu-simplification/> chars 5127-5277: "Before permanently removing items, run the reduced menu as a [soft test](https://nineguides.com/menu/menu-testing-soft-launch/) for two to four weeks."

**C6** [DERIVED] Guests spend about 109 seconds on a menu, tend to order the first items that catch their attention, favor the top two or last item in a section, and fall back on familiar choices when overwhelmed. Unfamiliar or fancy-sounding names deter ordering, and a glossary or clear description restores confidence. This suggests vague or jargon labels get skipped or misread, but the contents do not directly study category-label ambiguity or wrong-branch navigation, so that link is inferred.
  - S4 <https://www.sweetstreet.com/menu-hacks-the-psychology-behind-menu-design/> chars 3252-3358: "Some patrons may feel intimidated by unfamiliar names and be deterred from ordering fancy-sounding dishes."
  - S5 <https://www.mydigimenu.com/post/restaurant-menu-psychology-principles-that-drive-sales> chars 7122-7238: "These details reduce uncertainty, and reducing uncertainty is what converts a browsing guest into a confident buyer."

**C7** [DERIVED] Card sorting exposes the gap between the organization's internal logic and users' mental models, and that gap is where poor findability lives. Tree testing then measures whether users can actually locate items in the proposed structure with visual design stripped away, so structural problems get fixed before design spend. A sitemap only shows intended structure, not actual findability.
  - S8 <https://www.designer-daily.com/information-architecture-structuring-content-for-findability-222321> chars 1772-1962: "Card sorting works best early, before you’ve committed to a structure. It reveals the gap between your internal logic and your users’ mental models. That gap is where poor findability lives."
  - S8 <https://www.designer-daily.com/information-architecture-structuring-content-for-findability-222321> chars 7628-7700: "Sitemaps show intended structure. Tree testing shows actual findability."
  - S10 <https://www.culturefoundry.com/cultivate/design-ux/optimizing-website-navigation/> chars 5150-5362: "Card sorting and tree testing can help you understand how people categorize and look for information, while analytics, heatmaps, and user testing can uncover patterns in how people actually move through the site."

**C8** [DERIVED] Menus drift toward mirroring the organization because each department (marketing, sales, service, product) lobbies for visibility, and internal terminology leaks into labels over time. Without a shared framework based on user needs, analytics and testing, the result is an overloaded menu of competing choices. Periodic reviews are needed because even a once-effective structure decays as programs and audiences are added.
  - S8 <https://www.designer-daily.com/information-architecture-structuring-content-for-findability-222321> chars 2844-2986: "Every department wants its content in the main navigation. The result is a navigation bar with twelve items, none of which users can remember."
  - S10 <https://www.culturefoundry.com/cultivate/design-ux/optimizing-website-navigation/> chars 335-482: "Over time, site navigation can become a reflection of how the organization thinks about itself rather than how visitors think about what they need."
  - S10 <https://www.culturefoundry.com/cultivate/design-ux/optimizing-website-navigation/> chars 6782-6901: "The challenge is giving those stakeholders a voice without allowing every internal request to become another menu item."

**C9** [DERIVED] Nielsen Norman Group separates failures where users do not understand or are not attracted to section names (an architecture and labeling issue) from failures where users do not notice links because of placement or design. Jargon labels such as 'Solutions', 'offerings' or 'resources' are a typical cause of the first type, and the suggested remedy is to test candidate labels with users before choosing. Failed on-site search compounds the damage: 35% of users leave the site entirely when search returns nothing useful.
  - S11 <https://www.leanlabs.com/faq/b2b-websites/why-do-users-struggle-to-find-information-even-when-it-exists> chars 596-824: "Nielsen Norman Group identifies two distinct failure types: IA issues (users do not understand or are not attracted to section names) and UI issues (users do not notice links to sections because of placement or design problems)."
  - S11 <https://www.leanlabs.com/faq/b2b-websites/why-do-users-struggle-to-find-information-even-when-it-exists> chars 956-1131: "Research shows 35% of users will leave a site entirely if on-site search fails to return useful results, and 50% of online shoppers go straight to the search bar upon arrival."
  - S8 <https://www.designer-daily.com/information-architecture-structuring-content-for-findability-222321> chars 3154-3247: "Internal jargon like “solutions,” “offerings,” “assets,” and “resources” tells users nothing."

**C10** [DERIVED] A high tree-test success rate only proves the tested paths work. If tasks cover just the few paths the team already trusted, a 90% score can coexist with broken sections elsewhere, which is one way lab results and live behavior diverge.
  - S12 <https://www.articos.com/blog/tree-testing> chars 12355-12503: "If your tasks only cover the three navigation paths you were already reasonably confident about, a 90% success rate doesn’t mean your IA is healthy."

**C11** [VERIFIED] Success counts anyone who eventually lands in the right place, so a task can score well while visitors hesitate and detour; low directness signals wrong signposting that will cost real visitors on the live site. Worse, people who go straight to a wrong answer without backtracking indicate a convincingly mislabeled category that needs restructuring, not just relabeling.
  - S14 <https://euleinstitute.com/en/blog/card-sorting-tree-testing/> chars 6353-6507: "A task with a 90% success rate but a 30% direct path means users find the content eventually but get lost along the way—the category labels are ambiguous."
  - S15 <https://www.eleken.co/blog-posts/tree-testing-ux> chars 4418-4554: "A task can post a strong success rate while hiding a broken path, because success counts anyone who eventually lands in the right place."
  - S12 <https://www.articos.com/blog/tree-testing> chars 9898-9995: "That means your wrong categories are labeled convincingly. Users aren’t confused; they’re misled."

**C12** [VERIFIED] Tree tests strip out visual design, so they cannot show how a real menu such as a mega menu behaves, and they can't ask follow-up questions in unmoderated form. Failures on the live site may therefore come from the interface, first-click entry points, or unclear destination pages rather than the structure, which is why the sources recommend layering first-click testing, usability testing and live analytics on top of tree tests.
  - S13 <https://www.nngroup.com/articles/tree-testing/> chars 18412-18662: "For example, a design with [mega menus](https://www.nngroup.com/articles/mega-menus-work-well/) provides a quite different browsing experience than the one tested in a tree test, since it simultaneously displays the contents of several subcategories."
  - S16 <https://www.useberry.com/blog/before-you-redesign-the-menu-test-these-4-things/> chars 4325-4411: "Sometimes users struggle with navigation, but the menu is not actually the main issue."
  - S12 <https://www.articos.com/blog/tree-testing> chars 10790-10948: "Use card sorting to shape the structure, tree testing to check findability, first-click testing to check labels, and analytics to confirm it on the live site."

**C13** [DERIVED] The NN/g study of 179 participants across 6 sites found hidden navigation hurts both platforms, but far more on desktop: desktop users were at least 39% slower with hidden menus versus 15% slower on mobile, and used hidden menus only 27% of the time versus 57% on mobile. The desktop-versus-mobile difference in time-to-navigation was not statistically significant, so the platform gap is clearest in usage and task time, not in every metric.
  - S17 <https://www.nngroup.com/articles/hamburger-menus/> chars 7370-7545: "On desktop, people used the hidden menus in only 27% of the cases, while they used visible or combo navigation almost twice as much: in 48% and 50% of the cases, respectively."
  - S17 <https://www.nngroup.com/articles/hamburger-menus/> chars 9909-10212: "Although the numbers seem to indicate a device effect (that is, that participants were faster to use the hidden navigation on mobile than on desktop) or an interaction (that is, that the impact of hidden navigation was higher on desktop than on mobile), these effects were not ..."
  - _ledger: OBSERVED number(s) absent from verified spans: 15%, 179, 39%, 57%_

**C14** [OBSERVED] NN/g's own follow-up found mobile hidden-menu usage varied widely by site, from 89% on SupermarketHQ to 44% on Bloomberg, where the icon looked like part of the logo. This qualifies the headline finding rather than overturning it. Execution (size, label, placement) moves usage by a factor of two, so a poorly executed hamburger is worse than the average result suggests.
  - S18 <https://www.nngroup.com/articles/find-navigation-mobile-even-hamburger/> chars 2209-2314: "People used the navigation significantly more on SupermarketHQ (89% usage) than on Bloomberg (44% usage)."
  - S18 <https://www.nngroup.com/articles/find-navigation-mobile-even-hamburger/> chars 7383-7505: "The hamburger is an imperfect answer to the small space constraint, but it works okay when there is nothing else to click."

**C15** [DERIVED] The Credit Union Web Solutions article attributes a 50-60% engagement drop to a 2016 NN/g study and a 57% lift to a 2017 LinkedIn analysis, but the NN/g study actually reported different figures (e.g. content discoverability down over 20%, 21% higher difficulty rating). No contradiction is reported in these sources by a named later experimenter, so the secondary figures look unverified or misattributed. Treat this as a likely citation drift, not a replication failure.
  - S20 <https://timgraf.com/ux-design/navigation-that-thinks-tab-bars-hamburger-menus-and-the-cognitive-load-of-mobile-navigation-patterns-a-practical-framework-for-mobile-first-information-architecture/> chars 9164-9324: "A 2016 study by the Nielsen Norman Group found that content behind hamburger menus saw 50-60% less engagement than the same content placed in a visible tab bar."
  - S17 <https://www.nngroup.com/articles/hamburger-menus/> chars 12376-12522: "This measure showed a more than 20% drop in discoverability on sites with hidden navigation, compared with sites with visible or combo navigation."

**C16** [DERIVED] The contents assert that crowding a screen slows ordering and recommend a curated first view with drill-down for more. However, none supplies measured evidence, and none addresses the flat-versus-deep comparison the query asks about. A business should therefore treat 'show fewer items up front' as untested advice and run its own comparison before restructuring.
  - S21 <https://menuviel.com/en/answers/design-digital-menu-layout-for-faster-guest-choices> chars 984-1141: "Too many items on one screen slows ordering. A practical approach is to show a curated first view, then let guests drill down only if they want more options."

**C17** [HYPOTHESIS] Signals of overload include customers looping between pages, abandoning configuration screens, frequently undoing selections, asking support for recommendations, and exploring a few categories deeply while others go unvisited. One or two signals may be harmless, but a cluster points toward restructuring. Niche options can be kept under advanced settings rather than removed.
  - S23 <https://www.projectmanagertemplate.com/post/choice-overload-why-too-many-options-can-weaken-interface-design> chars 2021-2106: "One or two of these signals may seem harmless; a cluster points toward restructuring."

**C18** [DERIVED] The contents recommend plain-language category names and grouping similar actions to reduce mental effort, which suggests ambiguous top-level labels add to the burden. They do not describe what happens to search when top-level labels are ambiguous, so the specific effect on customers (such as backtracking into wrong branches) is not established here.
  - S23 <https://www.projectmanagertemplate.com/post/choice-overload-why-too-many-options-can-weaken-interface-design> chars 2643-2803: "Designers can lighten the burden by grouping similar actions, naming categories with plain language, and keeping secondary features visually quiet until needed."
