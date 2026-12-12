---
id: CDIO-14
name: Eased — a motion-first component system, used only where it fits
type: dataset
domain: cdio
status: sealed
governs: [cdio-core, cdio-reviewer]
governed_by: CDIO-00
source: eased.dev (MIT, github.com/easedui/ui @ cc34c83), absorbed 2026-12-12
evidence: upstream SKILL.md vendored byte-identical; fit rules gated by tools/test_cdio_eased.py (V-EASED-*)
---

# CDIO-14 — Eased, used only where it fits

## 1. What it is, and how it differs from CDIO-11

Eased is a library of React components for shadcn (buttons, fields, menus, dialogs, toasts, tables, a command
palette, an undo pill, number rolls and more) installed with the shadcn CLI, plus the design skill its authors build
with: one leading edge per column, a 1:2 spacing ratio, concentric radii, three named springs, enter/exit timing,
one focus treatment and a reduced branch for every animation.

CDIO-11 (componentry) is a catalogue of expressive moments with no tokens and no form controls. Eased is the
opposite kind of thing: a **design system** with semantic tokens, control heights, states and the controls a real
product needs. That is why it is not catalogued as motion patterns. It is adopted as a whole or not at all,
because its own first composition rule is "one implementation per role".

## 2. When using it beats not using it (the fit rule)

The rule is Eased's own install requirements, read from the project's files by `modules/cdio/eased_fit.py`:

| Verdict | When | Route behaviour |
|---|---|---|
| `in_use` | `components/eased/` or `src/components/eased/` exists | `eased` skill required; keep one implementation per role |
| `fit` | React >= 19, Tailwind >= 4, a shadcn `components.json`, and no other component library the project standardised on (MUI, Chakra, Mantine, antd, Radix Themes, HeroUI/NextUI, Fluent, Prime, React-Bootstrap, Arco) | `eased` skill required; use a component where one covers the need |
| `no` | anything else, with the reason | silent: Eased is never mentioned |

A "no" is never turned into a plan to make the project fit. Initialising shadcn, upgrading React or Tailwind, or
replacing a design system is a person's decision. A dependency version that cannot be read (`workspace:*`, a git
URL) is not >= 19: unknown is not a pass.

## 3. How it runs without being asked

- `tools/design_route_prompt.py` (UserPromptSubmit, in `hooks/hook-dispatcher.js`) classifies the prompt. For kind
  `web` or `app_ui` it calls `eased_fit.assess(cwd)`. On fit/in_use it adds `eased` to the skills to load now and a
  line with the catalogue (`https://eased.dev/llms.txt`, `https://eased.dev/components/<slug>.md`) and the install
  command (`npx shadcn add https://eased.dev/r/<slug>.json`). It stores `extra_required: ["eased"]` in the session.
- `modules/cdio/design_route.py::judge` (the Stop gate) adds the session's `extra_required` to the required skills,
  so a fit project's UI turn cannot end as done without the skill loaded. The latest visual prompt decides: moving to
  a project that does not fit clears it.
- The skill itself lives at `~/.claude/skills/eased/SKILL.md`, built by `tools/install_eased_skill.py` from the
  vendored upstream file. Only its front matter differs: upstream says "use when building or changing any UI", which
  would load it in a Vue page; the Power Pack description narrows it to fitting projects.

## 4. Where it meets the floors

- CDIO-07 decides how much moves. Eased's springs and presses are product motion, but a surface declared
  `expressiveness: none` keeps Eased components on their reduced branch; `eased_fit` carries that as a caveat.
  A component is never a reason to raise a contract.
- Eased's numbers (44×44 hit area, 4.5:1 body contrast, 200 ms feedback ceiling, focus-visible ring) agree with
  CDIO-00/02 floors. Where a CDIO floor is stricter, CDIO decides.
- Its rule "don't wrap an Eased component in another animation" is binding in fitting projects: a second
  transition on top is a review finding.

## 5. Not absorbed, and why

- **The Eased MCP server** (`https://eased.dev/api/mcp`): adding a global MCP changes every session's tool list
  for a capability the public `llms.txt` and `.md` pages already give. A project that wants it runs
  `claude mcp add --transport http eased https://eased.dev/api/mcp` itself.
- **Pro components**: need the Owner's token and a paid plan. Never requested, never worked around.
- **Component source**: not vendored. Upstream's rule is "install with the CLI, not by copying source", because the
  CLI brings `eased-tokens` and `eased-motion` with it.

## 6. Provenance

`vault/knowledge_base/cdio/eased/upstream/`: `SKILL.md` (sha256 `b0ce3144…6258`, the `content` of
`public/r/eased-skill.json` at `cc34c83`) and `LICENSE` (MIT, Copyright (c) 2026 Eased, sha256 `f1680cec…2e44`).
Never edit them; re-vendor at a new commit, update the pins in `tools/test_cdio_eased.py`, then run
`python tools/install_eased_skill.py`.

Gate: `python tools/test_cdio_eased.py` exit 0 (28 V-EASED gates, both poles; a mutation that disables the route
fails 06a-d).
