# Memory-Feature Build Patterns (Ola 2 consolidation)

Derived from Neom's Ola 2 build (weekly synthesis, memory search, decision
journal, knowledge-graph substrate, personal ontology — 2026-07-30,
`jacobo-portfolio` repo, branch `hermes-phase-a`, commit `a538c05`). These
four patterns generalize past that one build: any project layering
derived/inferred features on top of a user's raw personal data should apply
them.

## Pattern 1 — Grep for existing substrate before designing a new one

The build plan for the knowledge-graph feature (DS-10) assumed a brand-new
`neom_entity`/`neom_connection` schema was needed. A targeted grep for the
domain vocabulary ("entidades", "hechos", "relaciones" — visible in this
project's own pm2 logs) surfaced `vault_entity`/`vault_fact`/`vault_relation`:
a fully-built, already-migrated, already-wired substrate built earlier for a
different feature in the same app, complete with a code comment explicitly
anticipating the exact task at hand ("this same block serves the journaling
loop when [the next feature] wires it in"). The correct build shrank from "new
schema + new extraction pipeline" to "wire an existing extraction function
into one more call site."

**Ruling:** before scaffolding a new table/store for a "extract structured data
from user content" feature, grep the codebase for the domain nouns the
feature would produce (entity/fact/relation, or whatever the domain's
equivalent is) and for adjacent personas/features that might already do
something structurally identical. A comment left by a prior build
anticipating your task is a signal the substrate was designed to be shared,
not duplicated — reuse it before reinventing it. This is the concrete,
repeatable form of Ley 26 / anti-monolith's "don't scaffold what already
exists" for the specific case of cross-feature data substrates.

## Pattern 2 — Additive-layer schema shape enforces its own law

The synthesis and search features both had a hard requirement ("never modify
the original") that could have been enforced only by code discipline (a rule
a future edit could silently violate). Instead, the schema itself makes the
violation structurally impossible: the synthesis table has no foreign-key
write path back into the raw-entry table, and the migration script's
self-test explicitly re-reads the raw content before and after synthesis
generation to assert byte-for-byte equality.

**Ruling:** when a feature's contract includes "never mutates X", express
that as an absence in the schema (no column, no write grant, no code path)
rather than as a comment or a runtime check, and add a self-test that
positively re-verifies X is unchanged after the operation — not just that the
operation succeeded.

## Pattern 3 — "Law enforced by absence" for anti-scoring/anti-judgment features

The Decision Journal's hardest requirement (never judge a decision as
good/bad by its outcome) was verified by a migration self-test that queries
`information_schema.columns` for the table and asserts none of
`score/rating/good/bad/success/verdict/grade` appears anywhere — a schema-
shape assertion, not a data assertion. A future edit that tried to add a
"was this a good decision?" column would fail this gate immediately, before
any application code shipped.

**Ruling:** for any feature with a "must never present a value judgment"
requirement, add an automated schema-shape check (grep
`information_schema.columns`, or the equivalent for the store in use) to the
gate, in addition to the data-level self-test. This catches the regression
at the schema layer, which is cheaper to fix and impossible to route around
accidentally in application code.

## Pattern 4 — Disclose infra-tier gaps in the UI itself, not just the docs

Memory search was scoped to Postgres full-text search + trigram similarity
instead of embedding-based vector search, because the production database
runs a vanilla image with no vector extension installed. Rather than naming
the search box something that implies more ("Semantic search") and burying
the caveat in a doc no user reads, the UI's own helper text states the tier
plainly ("text search with stemming, not yet search by meaning") next to the
input box.

**Ruling:** when a feature ships at a lower capability tier than its ideal
because of a real, named infrastructure constraint (missing extension,
missing service, cost), the disclosure belongs in the surface the user
actually sees at the moment of use — not only in a resumption file or a
commit message. A gap declared only in docs is a gap most users never learn
about until they're confused by a result that undersells or oversells what
the system actually did.

## Cross-reference

Applies alongside `KNOWLEDGE_CAPTURE_GOVERNANCE.md`'s dedup/ownership
discipline (Pattern 1 here is the same "grep before you build a fourth
system" instinct, applied to app-level data substrates rather than
cross-repo governance systems) and the Reality Contract's no-stub-code
mandate (Pattern 2/3 are the schema-level version of "don't scaffold a shell
you can't wire end-to-end").
