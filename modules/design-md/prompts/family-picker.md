# Prompt Pack — `family-picker`

**Objective.** Turn a product description into exactly one declared CDIO-06 aesthetic
family (F1–F10), with the reasoning shown, so the DESIGN.md `aesthetic_family` field can
be filled with a decision instead of a guess.

**When to use.** Before any token is written for a new product or a redesign. This is
the first design action, not a later refinement: `check_family_declared` BLOCKs a
surface with no family, and every token below the family is downstream of it.

**Do not use** to justify a family already chosen. The picker is a decision procedure;
running it backwards to rationalize a preference is how a default becomes a "choice".

## The prompt

> Read `vault/knowledge_base/cdio/CDIO-06-aesthetic-families.md`.
>
> Product: `<one paragraph: what it does, who uses it, what the user's core task is>`
>
> Run the picker in CDIO-06 sec. 2, in order. Questions 1–3 always; question 4 only if
> they left a real choice — say so explicitly when it does not fire, because "form factor
> did not discriminate" is a finding. For each question, state the answer AND the evidence
> from the product description that forces it — not a preference, an inference. Then:
>
> 1. Name the recommended family (F1–F10) and the runner-up.
> 2. State what the runner-up would have bought you and what it would have cost. If you
>    cannot articulate a real cost, you have not actually compared them.
> 3. From CDIO-06 sec. 5, name the specific floor this family will collide with, and
>    the concrete guard against it.
> 4. From CDIO-06 sec. 6, state the mismatch this family would represent if the product
>    description is wrong in one specific way — i.e. what would have to be true about
>    the product for this to be the wrong call. This is the falsifier.
> 5. Emit the `aesthetic_family` line, ready to paste into DESIGN.md.
> 6. Pick the token source (CDIO-06 sec. 11): run
>    `python tools/cdio_reference_systems.py pick --family F<n> --query "<product words>"`.
>    If it returns systems, take the top one unless its `avoid_when` matches the product,
>    apply every entry in `floor_patches` (the colour that carries the brand stays, the
>    other moves), and emit `reference_system: <id>` beside `aesthetic_family`. If it
>    returns none, say so: the tokens come from CDIO-06 directly.
>
> Do not propose a remix at this stage. One family. A remix is a later, deliberate act
> (CDIO-06 sec. 3), never a way to avoid choosing.

## Expected output shape

- Q1/Q2/Q3, each with an answer and the phrase from the product description that forces it
- **Recommended:** F<n> — <name>; **Runner-up:** F<m> — <name>, with the real trade
- **Floor collision:** the CDIO-06 sec. 5 hazard for this family + the guard
- **Falsifier:** the fact about the product that would make this the wrong family
- **`aesthetic_family: F<n>`**

## Gate

The output is not done until the falsifier is stated. A family recommendation with no
condition under which it would be wrong is a preference wearing a decision's clothes.
