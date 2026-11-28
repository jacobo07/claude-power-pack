# How Restaurant Websites and Online Channels Influence Reservation and Visit Decisions: Evidence Review

**Date:** 2026-11-12

## Reading the tags

Every claim carries `[EPISTEMIC][SOURCE-QUALITY]` tags as supplied by the research stage.

- **[VERIFIED]** means the claim was checked against a source stating it.
- **[DERIVED]** means the claim was inferred or computed from sources. It is weaker than observed data.
- **[HIGH] / [MEDIUM] / [LOW]** is the quality of the underlying source.

I also classify each claim by evidence type, as you asked:

- **Measured:** observed data or an experiment.
- **Vendor-asserted:** a commercial party's own figure.
- **Opinion/inference:** reasoning without data.

## Bottom line

- **Evidence is thin overall.** No claim in this body of research is both [VERIFIED] and [HIGH]. The one [HIGH] source-quality item (AI fake reviews) is [DERIVED].
- **The strongest causal evidence is about ratings.** It is the Luca rounding-discontinuity result [VERIFIED][MEDIUM].
- **The photo-lift figures are the weakest.** They are headline platform numbers, not controlled experiments.
- **Coverage gaps.** The research returned nothing usable on several things you asked about:
  - WCAG and accessibility
  - TheFork
  - Consumer-side direct-vs-third-party booking behavior
  - Any failed replication

  These are listed in the gaps section rather than filled with unsourced statements.

## 1. Evidence scorecard

| # | Claim | Tags | Evidence type | Primary source status |
|---|---|---|---|---|
| C1 | Photo-lift headlines (DoorDash up to 44%) are confounded and not causal | [VERIFIED][MEDIUM] | Platform-internal observational data | Primary study not obtained; secondary sources only |
| C2 | Deliveroo: 18.1% → 24.4% conversion by photo coverage | [DERIVED][MEDIUM] | Measured, cross-sectional, platform data | Secondary source |
| C3 | Photos help plain-named dishes, can hurt vague-named ones | [DERIVED][MEDIUM] | Measured (lab experiments), stated intent | Hou, Yang & Sun 2017, via secondary sources |
| C4 | Hidden prices cost mid-range venues bookings | [DERIVED][LOW] | Opinion/inference, practitioner sources | None |
| C5 | Vendor lifts (35%, 25%, 44%) and planning range | [DERIVED][LOW] | Vendor-asserted | 600-consumer survey by a photo vendor |
| C7 | OpenTable fee structure by plan | [DERIVED][LOW] | Vendor pricing plus arithmetic | Secondary source; current pricing unverified |
| C8 | "60–80% of bookings are known guests" | [DERIVED][LOW] | Unsourced assertion | None |
| C10 | Read covers, average check and turn time together | [DERIVED][MEDIUM] | Opinion/inference | Practitioner sources; the marketplace-exit application is my inference |
| C11 | Repeat-visit rate is the key recovery metric | [DERIVED][MEDIUM] | Opinion/inference | Practitioner sources |
| C12 | Guest identity must be unified to attribute marketplace guests | [DERIVED][MEDIUM] | Opinion/inference | Practitioner source |
| C13 | AI-written fake reviews can be believed over real ones | [DERIVED][HIGH] | Measured (survey n=351 plus choice experiment) | arXiv study (Berry, 2024); peer-review status unconfirmed |
| C15 | +1 star → +5–9% revenue, independents only | [DERIVED][MEDIUM] | Measured, observational with quasi-experimental design | Luca (HBS) abstract |
| C16 | Effect identified at Yelp's rounding cutoffs | [VERIFIED][MEDIUM] | Measured, regression-discontinuity-style design | Luca abstract plus a secondary explainer |
| C17 | Response grows with review count behind the rating | [DERIVED][MEDIUM] | Measured (Luca); the 50–100 threshold is vendor-asserted | Luca plus a vendor blog |

The ledger numbering skips C6, C9 and C14. No learnings were supplied for those entries, so the review has nothing on them.

## 2. Food photography

### 2.1 Platform headline numbers [VERIFIED][MEDIUM]

Platforms report large lifts:

- DoorDash: up to 44% higher monthly sales across 15,000+ merchants.
- Uber Eats: $330/week.
- Just Eat: 16% more orders.

These are platform-internal comparisons with little published method. Treat them as vendor-asserted.

- Restaurants with fuller photo coverage may simply be better run, so confounding is likely.
- One source lists price, cuisine, ratings and brand awareness as confounders.
- One source concedes that no independent controlled study establishes a specific percentage.
- After adjustment the true effect is probably smaller than the headline. That is my inference [DERIVED]; the direction is plausible, but the size is unknown.

**Implication:** don't justify a photo budget with a single "photos lift sales X%" figure. Plan around a range.

### 2.2 Coverage thresholds [DERIVED][MEDIUM]

| Source | Measure | Result |
|---|---|---|
| Deliveroo | Visitor-to-order conversion, 10–20% of menu photographed | 18.1% |
| Deliveroo | Same, 30–40% photographed | 24.4% (+6.3 points, about +35% relative) |
| DoorDash | Average sales lift at 50% coverage | 13% |

- The 35% relative gain is my arithmetic: 6.3 / 18.1 ≈ 34.8%.
- These are cross-restaurant comparisons, so confounding by restaurant quality is possible.
- DoorDash's 13% at half coverage and its "up to 44%" at full coverage are not reconcilable from the supplied text. The 44% is a best case ("up to"), not an average.
- **Working target:** about half the menu photographed before polishing hero shots. This rests on measured order-rate differences, not an experiment.

### 2.3 Lab evidence: photos and dish names [DERIVED][MEDIUM]

- Hou, Yang & Sun (2017) is a peer-reviewed lab study. Photos raised liking, willingness to pay and purchase intent for plainly named dishes. With vague names, pictures put off some readers.
- It measures stated intent, not bookings or sales.
- It predates your 2020–2026 window.
- I did not read the paper itself. Both supplying sources describe it, and my account relies on them.
- No source adjusts platform lift for restaurant type or price level.
- **Implication:** pair photos with plain dish names, and expect weaker or negative effects on ambiguous or novel items.

### 2.4 Vendor ROI sizing [DERIVED][LOW]

- Snappr cites about 35% more delivery-app orders and about 25% better menu conversion.
- The 35% traces to a photography seller's Google-commissioned survey of 600 consumers. That is vendor-asserted, and the survey measures reported behavior.
- The source's planning heuristic is a mid-teens to mid-thirties percent lift. That range is a rule of thumb, **not a measured estimate**.
- Worked example: 15% on $12,000 monthly online orders is about $1,800 a month. Shoot top sellers and high-margin items first.
- All of this concerns delivery-app menus. No source here covers photos on a restaurant's own reservation website, so transfer to that setting is **unverified**.

## 3. Menu presentation and online prices [DERIVED][LOW]

- **Mid-range, casual and neighbourhood venues:**
  - Omitting prices creates friction and distrust.
  - Budget-conscious diners read a missing price as "too expensive" and leave.
  - Publishing prices pre-qualifies customers and cuts inquiries from people who won't convert.
- **High-end or tasting-menu venues:** leaving prices off may suit them, because price-shopping clashes with their prestige positioning.
- **Evidence type:** opinion/inference from practitioner sources (three independently saying the same thing). I found no measured study of price visibility and booking conversion in the supplied material. This is a real gap.
- **Speculation, flagged:** hidden prices may also act as a self-selection filter. That is a reasonable hypothesis, untested here.

## 4. Online reviews and ratings

### 4.1 Ratings and revenue (Luca) [DERIVED][MEDIUM]

- Luca's Harvard study combined Yelp data with Washington State revenue data.
- A one-star increase raises revenue by 5–9%.
- The effect is driven by independent restaurants. Chain-affiliated restaurants show no ratings effect and lost market share as Yelp use grew.
- Interpretation [DERIVED]: for a chain, the brand already provides the reassurance that reviews provide for independents, so rating-chasing spend is likely wasted.
- **Evidence type:** measured, observational with a quasi-experimental design.
- **Caveats:**
  - The sources are the HBS abstract and one explainer.
  - Publication status and data period are not in the supplied learnings.
  - To my recollection the work predates 2020. That recollection is unverified.
  - Single platform (Yelp), single US state.

### 4.2 Identification: the rounding cutoff [VERIFIED][MEDIUM]

- The causal estimate comes from comparing restaurants just either side of Yelp's rounding threshold. A true 3.24 displays as 3 stars and a 3.25 displays as 3.5, despite near-identical quality.
- Demand responds to the displayed rounded number.
- A tiny real improvement that crosses a cutoff is therefore worth far more than the same improvement that does not.
- This is the most methodologically credible causal result in the review.
- **Idea you may not have considered:** if you can see your unrounded average, compute how many additional five-star reviews push you across the next display threshold. That is where the measured demand effect sits. Whether the thresholds are unchanged on the platform's current interface is **unverified**.

### 4.3 Review volume [DERIVED][MEDIUM]

- Luca finds consumer response depends on the number of reviews behind a rating. More information produces a stronger response.
- One practitioner source puts the trust threshold at roughly 50–100 reviews. That figure is **vendor-asserted with no cited data** and is not a research result.
- **Implication:** a thinly reviewed restaurant should chase volume before chasing a higher average.

### 4.4 Fake and AI-generated reviews [DERIVED][HIGH]

- A 2024 economics study by Shawn Berry (arXiv) surveyed 351 respondents and ran a restaurant-choice experiment with varying mixes of AI-written and real Google reviews.
- Consumers can believe AI-generated reviews over real ones.
- **Evidence type:** measured (survey plus choice experiment).
- **Caveats:**
  - No effect sizes appear in the supplied text.
  - arXiv is a preprint server, and peer-review status was not confirmed.
  - The sample is 351 respondents.
  - The outcome is stated choice in an experiment, not real bookings.
- **Implication:** a visible star rating isn't a clean signal of quality, for you or your competitors.

## 5. Direct booking versus third-party platforms

### 5.1 Cost structure (OpenTable) [DERIVED][LOW]

| Plan | What is billed (as supplied) |
|---|---|
| Basic | Widget covers are billed too: $0.25 per cover, or $49/month flat |
| Core | $299/month; marketplace ("network") covers billed, own-website widget covers included |
| Pro | $499/month; the same network-cover logic |

- The supplied source gives plan prices of $149/$299/$499 per month and per-network-cover fees of $1.50/$1.00. The exact mapping of each fee to each plan is not clear in the learning (it says $1.00 for Core and Pro). **Verify against OpenTable's current published pricing before relying on it.**
- Worked example from the source: 500 covers/month on Core is $6,000 + $3,588 = $9,588/year. I checked the arithmetic: $1 × 500 × 12 = $6,000 and $299 × 12 = $3,588.
- The saving from pushing guests to your own site depends on your plan and on how many covers truly arrive via the marketplace.
- Direct-system vendors' savings tables (for example $14,640/year at 1,000 covers) assume every cover comes through the marketplace. That makes them **vendor-asserted and overstated**.
- **TheFork:** nothing was found in the research. Its fee model is a gap.

### 5.2 Does the marketplace provide discovery? [DERIVED][LOW]

- The claim that 60–80% of bookings come from guests who already know you is **unsourced**. The sources themselves recommend verifying it.
- Suggested test: run both channels for 4–8 weeks. Track new versus returning guests, cost and no-shows per channel. Watch new-guest acquisition after leaving.
- If new guests dip, redirect part of the savings to Google or local search. Don't assume the discovery loss is zero.
- New restaurants with no customer base may still need marketplaces.
- Absent from the research: any measured study of direct-site conversion versus marketplace conversion, of no-show rates by channel, or of diner preference.

### 5.3 Measuring an exit

All of this is [DERIVED][MEDIUM], from practitioner sources that do not discuss marketplace exits. The application to exits is my inference.

- **Read covers, average check and turn time together.** A rising average check with falling covers usually means the price-sensitive half of the guests has stopped coming. An operator leaving a marketplace could misread that as a win.
- **Track repeat-visit rate by cohort, quarterly.**
  - One source's illustration: a restaurant retaining 30% of first-time guests has a very different economic model from one retaining 15%.
  - Marketplace-acquired guests who return directly show whether lost reservations are recoverable.
  - Weekly readings are too noisy.
- **Unify guest identity first.**
  - A walk-in, phone booking, OpenTable booking and DoorDash order from one person look like four anonymous transactions unless POS, reservations, delivery and loyalty data feed one profile.
  - Without that, the guest volume a marketplace sent you can't be separated out, and the impact of leaving can't be measured.
  - Fix this *before* any exit.

## 6. Replication and failed findings

- **No failed replication was identified in the research.** I'm not reporting this as "no replication failures exist". It means none were found.
- Findings with weak or no replication evidence:
  - The platform photo-lift headlines are unreplicated and unpublished in method.
  - Hou et al. is a lab result that has not been tested against real sales in the supplied material.
  - Luca's result is one platform and one state. I found no replication or extension in other markets or after the 2020s.
  - Berry's AI-review result is one preprint.
- **Internal tension to note:** the 44% best case versus 13% at 50% coverage shows that the headline is a ceiling.

## 7. Gaps

| Requested | Status |
|---|---|
| WCAG and accessibility effects on bookings | No learnings. I won't assert anything here. |
| TheFork specifics | No learnings. |
| Controlled experiments on website booking widgets or conversion | None found. |
| Peer-reviewed 2020–2026 studies on menu pricing display | None found. Hou et al. (2017) and Luca fall outside or at the edge of the window. |
| Primary documents for platform figures (DoorDash 2022 study, Deliveroo data) | Not obtained. Only secondary reports. |
| Measured vs vendor-asserted for the 60–80% repeat share | Neither. Unsourced. |

## 8. Practical implications

1. **Photos:** aim for roughly half the menu covered. Photograph best sellers and high-margin items first. Use plain dish names. Budget against a range, not 44%.
2. **Prices:** publish them unless you are a prestige or tasting-menu venue. The support is practitioner opinion.
3. **Ratings:** independents benefit most. Build review volume first, then target display-rounding thresholds. Chains should likely not spend on rating-chasing.
4. **Reviews integrity:** assume fake or AI reviews exist in your competitive set. Monitor your own listing.
5. **Marketplace decisions:**
   - Compute your real bill by plan tier and cover mix.
   - Instrument guest identity.
   - Run a 4–8 week parallel test.
   - Read cohort retention quarterly.
6. **Speculative [HYPOTHESIS], not from the research:** a restaurant could run its own small A/B test on photo coverage or price visibility on its own site. That would produce the controlled evidence the literature lacks.

## 9. What to do next

The highest-value follow-ups are:

- Retrieve the primary Luca paper and check its data period and publication status.
- Retrieve the Berry arXiv paper for effect sizes.
- Obtain OpenTable and TheFork current fee schedules.
- Search for peer-reviewed hospitality studies on price display and on WCAG conformance and booking completion.

I can run those searches if you want.

## Contradicciones detectadas

Ninguna. Las fuentes procesadas no se contradicen entre sí en los puntos extraídos. Esto no significa consenso del campo: significa que las fuentes que este run alcanzó coinciden.

## Sources

- <https://www.duck-hub.com/blog/menu-engineering-statistics>
- <https://get.beyondmenu.com/blog/better-menu-photos-increase-online-orders>
- <https://foodshot.ai/blog/menu-psychology>
- <https://www.foodyfocus.com/en/blog/do-food-photos-increase-restaurant-orders-research-2026>
- <https://www.snappr.com/blog/high-quality-food-photos-can-increase-orders-on-restaurant-delivery-apps-by-35>
- <https://rocketpages.io/blog/why-diners-leave-if-they-cant-find-your-menu-online>
- <https://www.manfredk.com/restaurant-menus-with-prices-online-pros-cons/>
- <https://tabres.com/articles/menu-photos-for-online-ordering>
- <https://www.mashed.com/1290712/reason-some-restaurants-dont-menus-prices-online/>
- <https://restaurantbookingsystem.com/academy/direct-vs-third-party-booking/>
- <https://sevenrooms.com/blog/how-to-shift-from-third-party-reservation-apps-to-direct-booking/>
- <https://www.reservation.tools/blog/direct-reservations-vs-rented-customers/>
- <https://webopen.ai/blog/owning-restaurant-bookings-vs-marketplace-renting>
- <https://www.reservation.tools/blog/why-smart-restaurants-manage-their-own-bookings/>
- <https://theforkinggroup.com/insights/growth-revenue/restaurant-kpis/>
- <https://www.klaviyo.com/es/solutions/analytics/analytics-for-restaurants>
- <https://support.opentable.com/s/article/How-to-Access-GuestCenter-Reporting?language=en_US>
- <https://staycore.io/insights/restaurant-analytics-that-actually-matter/>
- <https://altametrics.com/restaurant-forecasting/forecast-restaurant-revenue.html>
- <https://arxiv.org/abs/2401.11345>
- <https://arxiv.org/pdf/2401.11345>
- <https://www.hbs.edu/faculty/Pages/item.aspx?num=41233>
- <https://www.katalystos.com/blog/restaurant-online-reputation-and-reviews>
- <https://www.hbs.edu/ris/Publication%20Files/12-016_a7e4a5a2-03f9-490d-b093-8f951238dba2.pdf>
- <https://review-manager.org/blog/star-rating-revenue-impact>
- <https://loman.ai/blog/the-impact-of-reviews-on-restaurant-success>

## Run metadata

- **Prompt:** What does research show about how restaurant and hospitality websites influence reservation and visit decisions: menu presentation and prices online, food photography, online reviews and ratings, and direct booking versus third-party platforms such as TheFork or OpenTable? For every claim give the primary source (peer-reviewed study, standard such as WCAG, dataset with sample size and date, controlled experiment) and say whether it was measured, vendor-asserted or opinion. Name findings that failed to replicate. Prefer 2020-2026 sources. Mark anything unverified.
- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: bs4-strip, readability, trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 321.5 s
- **Errors during run:** 16
- **Started at:** 2026-11-12T03:04:56Z
- **Module version:** deep_research 0.4.1
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 3 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 4/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** B_ACADEMIC×4, C_PRACTITIONER×1, D_VENDOR×3, UNKNOWN×19 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** VERIFIED 2, DERIVED 12 · 10 label(s) demoted by the evidence gates
- **E4 contradictions:** 0 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `THIN` / MEDIUM [EVIDENCE] — 5 source(s), families C_PRACTITIONER, UNKNOWN — _What measured evidence exists, from field experiments or large booking datasets, on whethe_
- `UNCLASSIFIED` / LOW [MECHANISM] — 5 source(s), families UNKNOWN — _Why might a restaurant that publishes its prices and photos online attract fewer or differ_
- `UNCLASSIFIED` / LOW [BOUNDARY] — 5 source(s), families D_VENDOR, UNKNOWN — _What happens to a restaurant's bookings and revenue when it pushes guests toward its own w_
- `THIN` / MEDIUM [BOUNDARY] — 5 source(s), families B_ACADEMIC, D_VENDOR, UNKNOWN — _What happens to a restaurant's new-guest volume, covers and revenue in the months after it_
- `THIN` / HIGH [COUNTEREXAMPLE] — 2 source(s), families B_ACADEMIC — _Which findings about online ratings and reviews driving restaurant visits have failed to r_
- `THIN` / MEDIUM [MECHANISM] — 5 source(s), families B_ACADEMIC, UNKNOWN — _Why would a one-star rise in a restaurant's online rating change how many diners choose it_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 35%, 6.3`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims a measured datum but neither the learning nor its evidence carries a quantity — demoted to DERIVED`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `decomposition narrow: only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: spans carry no figure`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S027843192...': page-fetch: https://www.sciencedirect.com/science/article/pii/S0278431923001792: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S027843192...': page-fetch: https://www.sciencedirect.com/science/article/pii/S0278431923000579: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.researchgate.net/publication/354007850_The_effec...': page-fetch: https://www.researchgate.net/publication/354007850_The_effect_of_online_reviews_on_restaurant_visit_intentions_applying_signaling_and_involvement_theories: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 2024`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `epistemic demoted VERIFIED -> DERIVED: ledger: VERIFIED needs 2 independent lineages, verified spans cover 1`

</details>


## Evidence ledger

- **Claims:** 17 · with a verified quote: 17 (rate 1.0)
- **Quotes:** 33 offered, 0 rejected (not verbatim / unknown source / length)
- **Sources:** 26 snapshots in 26 independent lineage(s); 0 URL(s) were byte-identical copies
- **Labels lowered by the ledger:** 4
- **Sources with instruction-like text (treated as data):** 0

**C1** [VERIFIED] The big photo-lift figures (DoorDash's up to 44% higher monthly sales across 15,000+ merchants, Uber Eats' $330/week, Just Eat's 16% more orders) are platform-internal comparisons with little published method. Restaurants with fuller photo coverage may simply be better run, so the causal lift is unknown and, after accounting for cuisine, price level and operations, probably smaller than the headline. One source concedes no independent controlled study establishes a specific percentage.
  - S4 <https://www.foodyfocus.com/en/blog/do-food-photos-increase-restaurant-orders-research-2026> chars 4036-4132: "They come from DoorDash's internal marketplace data rather than controlled academic experiments."
  - S1 <https://www.duck-hub.com/blog/menu-engineering-statistics> chars 7549-7662: "No independent controlled study has ever established a specific “photos = +X% sales” figure for restaurant menus."
  - S3 <https://foodshot.ai/blog/menu-psychology> chars 15529-15696: "All three are platform data with little published method, so we graded them in our [food photography statistics](https://foodshot.ai/blog/food-photography-statistics)."

**C2** [DERIVED] Deliveroo data show visitor-to-order conversion of 18.1% for restaurants with 10 to 20% of the menu photographed versus 24.4% at 30 to 40% coverage, a 6.3-point (35%) increase. DoorDash reports an average 13% sales lift at 50% coverage. These are cross-restaurant comparisons, so confounding by restaurant quality is possible.
  - S5 <https://www.snappr.com/blog/high-quality-food-photos-can-increase-orders-on-restaurant-delivery-apps-by-35> chars 1519-1641: "Restaurants with 10 to 20% of the menu photographed converted 18.1% of visitors. At 30 to 40% coverage that rose to 24.4%."
  - S5 <https://www.snappr.com/blog/high-quality-food-photos-can-increase-orders-on-restaurant-delivery-apps-by-35> chars 2002-2208: "DoorDash's 2026 trends report, drawn from a Dynata survey of 3,001 US consumers and more than 500 restaurant operators, found that restaurants reaching 50% menu photo coverage saw an average 13% sales lift."
  - _ledger: OBSERVED number(s) absent from verified spans: 35%, 6.3_

**C3** [DERIVED] Peer-reviewed lab work (Hou, Yang & Sun 2017) finds photos raise liking, willingness to pay and purchase intent for plainly named dishes, but with vague names pictures put off some readers. The evidence measures stated intent, not bookings or sales, and no source adjusts platform lift for restaurant type or price level.
  - S3 <https://foodshot.ai/blog/menu-psychology> chars 12482-12662: "Hou, Yang and Sun's 2017 experiments found pictures raised liking, willingness to pay and purchase intent for plainly named dishes; with vague names, pictures put off some readers."
  - S1 <https://www.duck-hub.com/blog/menu-engineering-statistics> chars 7799-8030: "The peer-reviewed evidence says something narrower: photos reliably increase attention, liking, and stated willingness to pay for clearly named dishes, with the effect weakest (sometimes negative) for ambiguous or novel dish names."

**C4** [DERIVED] For casual, mid-range and neighbourhood restaurants, omitting prices creates friction and distrust that costs bookings, because budget-conscious diners treat a missing price as a signal it is too expensive and move on. Only high-end or tasting-menu venues plausibly benefit from leaving prices off, since price-shopping clashes with their prestige positioning. Publishing prices also pre-qualifies customers, cutting inquiries from people who won't convert.
  - S7 <https://www.manfredk.com/restaurant-menus-with-prices-online-pros-cons/> chars 1967-2167: "Display prices if**you are a casual, mid-range, fast casual, family, or neighbourhood restaurant. Your customers expect it, and hiding prices creates friction and distrust that will cost you bookings."
  - S9 <https://www.mashed.com/1290712/reason-some-restaurants-dont-menus-prices-online/> chars 1853-2065: "As one Redditor [wrote](https://www.reddit.com/r/TrueOffMyChest/comments/g7ba5u/restaurants_having_menus_without_prices/), "When shopping with my daughter I tend to say, 'If there's no price it's too expensive.'""

**C5** [DERIVED] Vendor and platform figures claim large lifts: Snappr cites roughly 35% more delivery-app orders and about 25% better menu conversion, and DoorDash's 2022 study of 15,000+ small merchants found menus with a photo on every item earned up to 44% more monthly sales. The 35% figure comes from a photography seller's Google-commissioned survey of 600 consumers, so plan on a mid-teens to mid-thirties lift. On $12,000 monthly online orders, 15% is about $1,800 a month, so shoot top sellers and high-margin items first.
  - S2 <https://get.beyondmenu.com/blog/better-menu-photos-increase-online-orders> chars 2496-2703: "DoorDash's own merchant data, drawn from a 2022 study of more than 15,000 small-business merchants, found that menus with a photo on every item earned up to 44% more in monthly sales than menus without them."
  - S2 <https://get.beyondmenu.com/blog/better-menu-photos-increase-online-orders> chars 3411-3532: "It comes from Snappr, a company that sells food photography, based on a Google-commissioned survey of 600 U.S. consumers."

**C6** [DERIVED] Dark, blurry, misleading or AI-generated food photos are reported to hurt conversion more than having no photos, because they set expectations the dish can't meet or signal that quality is being hidden. Photos matter most for new visitors and unfamiliar dishes, while regulars and well-known items like fries need them less. This is the main way publishing photos can attract fewer customers than leaving them off.
  - S2 <https://get.beyondmenu.com/blog/better-menu-photos-increase-online-orders> chars 8983-9154: "A dark, blurry, or misleading photo does more damage than no photo at all, because it sets an expectation the dish can't meet — or simply makes the food look unappetizing."
  - S8 <https://tabres.com/articles/menu-photos-for-online-ordering> chars 3075-3192: "Poorly lit photos taken on a messy kitchen counter will actually scare customers away and hurt your conversion rates."

**C7** [DERIVED] On OpenTable's Core and Pro plans, only marketplace ('network') covers are billed at $1.00 each while covers booked through your own website widget are included, whereas Basic bills widget covers too ($0.25 each, or $49/month flat). A 500-cover/month restaurant on Core pays about $9,588/year, so the saving from pushing guests to your site depends heavily on your plan and on how many covers truly arrive via the marketplace. Direct-system vendors' savings tables (e.g. $14,640/year at 1,000 covers) assume every cover comes through the marketplace and so overstate savings.
  - S10 <https://restaurantbookingsystem.com/academy/direct-vs-third-party-booking/> chars 1948-2162: "Network covers are guests seated from a booking made in OpenTable’s own marketplace. Widget covers come through your own site. The distinction matters, because on Core and Pro you only pay for the marketplace ones."
  - S10 <https://restaurantbookingsystem.com/academy/direct-vs-third-party-booking/> chars 2721-2794: "For a restaurant averaging 500 covers per month on OpenTable’s Core plan:"

**C8** [DERIVED] The claim that most bookings come from guests who already know you (60-80%) is asserted without a cited study, and the sources themselves recommend verifying it: run both channels for 4-8 weeks, track new versus returning guests, cost and no-shows per channel, and watch new-guest acquisition after leaving. If new guests dip, part of the savings should be redirected to Google or local search rather than assuming the discovery loss is zero.
  - S10 <https://restaurantbookingsystem.com/academy/direct-vs-third-party-booking/> chars 11188-11238: "Run both systems in parallel for 4-8 weeks. Track:"
  - S10 <https://restaurantbookingsystem.com/academy/direct-vs-third-party-booking/> chars 13431-13544: "If new guest acquisition dips after leaving a platform, invest some of your savings into Google Ads or local SEO."
  - S11 <https://sevenrooms.com/blog/how-to-shift-from-third-party-reservation-apps-to-direct-booking/> chars 6972-7138: "However, there can be a case for incorporating them into your marketing strategy if you haven’t yet established a customer base or need help drumming up new business."

**C9** [DERIVED] Rather than a full exit, operators can close or reduce marketplace inventory on days or shifts that are already full, add a 'book on our website' note to the listing, and route Google Maps traffic to their own booking engine. SevenRooms reports that Altamarea Group, an established restaurant, cut third-party cover fees by 50% after switching to direct booking.
  - S11 <https://sevenrooms.com/blog/how-to-shift-from-third-party-reservation-apps-to-direct-booking/> chars 7162-7369: "When [Altamarea Group](https://www.altamareagroup.com/) (a restaurant with a strong customer base) switched to SevenRooms to leverage direct booking, they reduced third-party cover fees by an impressive 50%."
  - S11 <https://sevenrooms.com/blog/how-to-shift-from-third-party-reservation-apps-to-direct-booking/> chars 10016-10149: "you should turn off or reduce your marketplace listings for online booking during these periods in order to leverage direct channels."

**C10** [DERIVED] Covers by daypart, average check and table turn time must be read together. A rising average check alongside falling covers usually means the price-sensitive half of the guest base has quietly stopped coming, which is the pattern an operator leaving a marketplace could misread as a win.
  - S15 <https://theforkinggroup.com/insights/growth-revenue/restaurant-kpis/> chars 2495-2796: "A rising average check alongside falling covers is not a win — it usually means the price-sensitive half of the guest base has quietly stopped coming, a problem that compounds and that [ menu pricing strategy](https://a2zrestaurantconsulting.com/restaurant-menu-pricing/) eithe..."
  - S18 <https://staycore.io/insights/restaurant-analytics-that-actually-matter/> chars 4295-4370: "A restaurant can grow covers and still lose quality if average spend falls."

**C11** [DERIVED] Repeat visit rate is the number most operators cannot produce and most need. A restaurant retaining thirty percent of first-time guests has a fundamentally different economic model from one retaining fifteen. Marketplace-acquired guests who return directly would therefore be the measure of whether lost reservations are recoverable, but this needs quarterly cohort tracking, not weekly readings.
  - S15 <https://theforkinggroup.com/insights/growth-revenue/restaurant-kpis/> chars 4005-4191: "A restaurant that retains thirty percent of first-time guests has a fundamentally different economic model from one retaining fifteen, and no amount of acquisition spend closes that gap."
  - S15 <https://theforkinggroup.com/insights/growth-revenue/restaurant-kpis/> chars 7424-7601: "Marketing KPIs such as repeat visit rate and cost per acquired guest are better read quarterly, because they move slowly and weekly readings produce noise rather than decisions."
  - _ledger: OBSERVED number(s) absent from verified spans: spans carry no figure_

**C12** [DERIVED] A walk-in, a phone booking, an OpenTable booking and a DoorDash order from one person appear as four anonymous transactions unless POS, reservations, delivery and loyalty data feed one guest profile. Without that, the new-guest volume attributable to a marketplace cannot be separated, so the impact of leaving it cannot be measured, let alone the recovery time.
  - S16 <https://www.klaviyo.com/es/solutions/analytics/analytics-for-restaurants> chars 8134-8366: "Esto es complicado para los restaurantes, donde un cliente sin reserva, una reserva por teléfono, una reserva en OpenTable y un pedido de DoorDash aparecen como 4 transacciones anónimas aunque en realidad proceden del mismo cliente."

**C13** [DERIVED] A 2024 economics study by Shawn Berry surveyed 351 respondents and ran a restaurant-choice experiment with varying mixes of fake (AI-written) and real Google reviews. It found that consumers can believe AI-generated reviews over real ones, which confuses diners and has consequences for restaurants. Ratings therefore can't be taken at face value as a signal of quality, for you or for your competitors.
  - S20 <https://arxiv.org/abs/2401.11345> chars 614-964: "This study examines the effects of fake online reviews written by artificial intelligence (AI) on consumer decision making. Respondents were surveyed about their attitudes and habits concerning online reviews using an online questionnaire (n=351), and participated in a restaur..."
  - S20 <https://arxiv.org/abs/2401.11345> chars 965-1162: "While the findings confirm prior studies, new insights are gained about the confusion for consumers and consequences for businesses when reviews written by AI are believed rather than real reviews."
  - _ledger: OBSERVED number(s) absent from verified spans: 2024_

**C14** [HYPOTHESIS] The same study proposes a fake-review detection model based on logistic regression that scores and flags reviews, which suggests that flagging suspect reviews is feasible with fairly simple statistical methods. This is the authors' proposal, and the supplied text gives no accuracy figures, so how well it works is unproven.
  - S20 <https://arxiv.org/abs/2401.11345> chars 1163-1287: "The study presents a fake review detection model using logistic regression modeling to score and flag reviews as a solution."

**C15** [DERIVED] Luca's Harvard study of Yelp and Washington State revenue data found a one-star increase raises revenue 5-9%, but the effect is driven by independent restaurants; chain-affiliated restaurants show no ratings effect and lost market share as Yelp use grew. For a chain, the brand already does the reassurance work reviews do for independents, so rating-chasing spend there is likely wasted.
  - S22 <https://www.hbs.edu/faculty/Pages/item.aspx?num=41233> chars 674-959: "(1) a one-star increase in Yelp rating leads to a 5-9 percent increase in revenue, (2) this effect is driven by independent restaurants; ratings do not affect restaurants with chain affiliation, and (3) chain restaurants have declined in market share as Yelp penetration has in..."
  - _ledger: VERIFIED needs 2 independent lineages, verified spans cover 1_

**C16** [VERIFIED] The causal estimate comes from comparing restaurants just either side of Yelp's rounding cutoff, so a true 3.24 shows as 3 stars and a 3.25 shows as 3.5 despite near-identical quality. Demand responds to the displayed rounded number, so a tiny real improvement that crosses a cutoff is worth far more than the same improvement that does not.
  - S23 <https://www.katalystos.com/blog/restaurant-online-reputation-and-reviews> chars 621-831: "He established causation cleverly, using Yelp's rounding cutoff — a true 3.24 average displays as 3 stars, a 3.25 displays as 3.5 — to compare restaurants of nearly identical quality on either side of the line."
  - S22 <https://www.hbs.edu/faculty/Pages/item.aspx?num=41233> chars 368-583: "Because Yelp prominently displays a restaurant's rounded average rating, I can identify the causal impact of Yelp ratings on demand with a regression discontinuity framework that exploits Yelp’s rounding thresholds."

**C17** [DERIVED] Luca finds consumer response to an average rating depends on how many reviews sit behind it, with a rating containing more information drawing a stronger response. One practitioner source puts the trust threshold at roughly 50-100 reviews, but that figure is the vendor's own claim, not a measured result in the research.
  - S22 <https://www.hbs.edu/faculty/Pages/item.aspx?num=41233> chars 1395-1612: "Consumer response to a restaurant’s average rating is affected by the number of reviews and whether the reviewers are certified as “elite” by Yelp, but is unaffected by the size of the reviewers’ Yelp friends network."
  - S25 <https://review-manager.org/blog/star-rating-revenue-impact> chars 8235-8305: "The volume threshold sits around 50 to 100 reviews in most industries."
