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

## 6. Which Eased component covers which need

The catalogue below is read from upstream's own `docs/components/` at the pinned commit (60 component pages),
grouped by the need a product brings rather than by upstream's order. It exists so that an agent in a fitting
project reaches for the existing piece before writing a new one. It is a routing aid, not an endorsement: each
component is still read with `https://eased.dev/components/<slug>.md` before use, because its README says when to
pick it over a similar one, and that sentence is upstream's, not this dataset's.

**Forms and input.** `field` (label, hint and error wiring), `input`, `textarea`, `select`, `combobox`,
`checkbox`, `radio-group`, `switch`, `slider`, `number-field`, `otp-field`, `date-picker`, `file-upload`,
`rating`. A form built in a fitting project uses these, so the focus treatment, the inline error and the
first-invalid-field focus that CDIO-02 asks for come with them instead of being rebuilt per screen.

**Overlays and transient feedback.** `dialog`, `sheet`, `popover`, `tooltip`, `dropdown-menu`, `context-menu`,
`command-palette`, `toast`, `undo-pill`. The last one matters most for review: Eased's own rule is that a
destructive action is either undoable for five seconds or confirmed, never immediate, which is the same posture
CDIO-03 asks of anything that removes a user's data.

**Navigation and selection.** `tabs`, `segmented`, `toggle-group`, `breadcrumb`, `pagination`, `accordion`,
`tree`. Their indicators glide with shared layout while the items under them never scale or change weight, which
is the rule CDIO-01 states about hover and selection not shifting layout.

**Data display and state.** `table`, `cells`, `sparkline`, `number-roll`, `progress`, `skeleton`, `spinner`,
`badge`, `avatar`, `kbd`, `card`, `alert`, `scroll-area`, `progressive-blur`, `image-compare`, `carousel`. The
waiting components (`skeleton`, `spinner`, `progress`) are the concrete form of the CDIO-07 `waiting` and
`progress_language` declarations: a contract that says `waiting: skeleton` is served by `skeleton`, not by a
hand-made shimmer.

**AI and conversational surfaces.** `composer`, `message`, `attachment`, `thinking-bar`, `agent-orb`,
`shimmer-text`, `code-block`, `code-tabs`, `snippet`. These are the closest thing in any absorbed library to the
conversational-surface style that the CDIO backlog still lists as open (saas-styles item 2). They are not that
dataset: they are parts, and the criteria for a conversational surface remain unwritten.

**Text and number motion.** `text-swap`, `number-roll`, `shimmer-text`. Each carries a reduced branch. They are
product motion (a value changed, a label swapped), not decoration, and they stay inside a `restrained` contract.

**Layout and framing.** `concentric-frame`, plus the `eased-layout` helpers (`rowGrid`, `rowGridRow`). They
implement the concentric-radius rule and the shared-column rule of section 7.

**Platform pastiche.** `mac-hud` and `mac-menu-popover` imitate an operating system's chrome. They suit a demo or
a desktop-feeling tool and nothing else; on a marketing page they are a stand-in identity in the CDIO-06 sense.

## 7. How Eased's rules meet the CDIO criteria

Eased's skill states each rule as a number, and most of those numbers already exist in CDIO under another name.
Reading them side by side keeps a review from double-counting, and shows where Eased is stricter.

| Eased rule | CDIO home | Relation |
|---|---|---|
| 4 px spacing scale, 1:2 ratio between groups and inside them | CDIO-01 spacing system, grouping | Eased is stricter: it fixes the ratio, CDIO only asks for a system |
| One leading edge per column; grid where rows repeat | CDIO-01 alignment | Same rule, Eased gives the mechanism (`rowGrid`, subgrid) |
| Concentric radii, inner = outer minus padding minus border | none | New to CDIO; a nested-radius mismatch is a visual finding in fitting projects |
| Hit area 44×44, visual target 24×24 | CDIO-00 tap target floor | Identical floor |
| Body text 4.5:1 in both themes | CDIO-00 contrast floor | Identical floor; the token check (B57) reads `on-*` pairs |
| One focus treatment, focus-visible only | CDIO-02 focus | Same intent; Eased names the three forms (ring, glow, highlight) |
| Interaction feedback within 200 ms | CDIO-07 `feedback_latency_ms` | CDIO-07 wins: the declared value is the ceiling, Eased's 200 ms is a default |
| Three springs; exits never overshoot; nothing scales from 0 | CDIO-07 motion budget | Eased is narrower; it never raises a declared budget |
| Reduced branch for every animation | CDIO-07 reduced motion floor | Identical floor |
| Loops pause off-screen; autoplay over 5 s gets a pause control | CDIO-00 / WCAG 2.2.2 | Identical |
| At most two text sizes per card, three per block | CDIO-01 type levels (3 per viewport) | Compatible; measured per rendered region, never from tokens |
| One brand fill per region | CDIO-04 single primary action | Same rule from the visual side |

Where a row says "CDIO-07 wins", the reason is the CDIO-00 ordering: a declared contract is the product's
decision, and a library's default is only a default.

## 8. Review criteria (what CDIO-14 can fail)

These apply only in a project where `eased_fit` says `fit` or `in_use`. In any other project the criteria do not
exist, and a reviewer who raises them has misread the scope.

1. **Second implementation of a role.** A hand-built button, avatar, spinner, kbd or segmented control beside the
   installed Eased one. Major: two components for one role drift apart in focus, press and disabled states.
2. **Extra animation around an Eased component.** A Framer or GSAP transition wrapped around a component whose
   motion is already tuned. Major: the two springs fight, and the reduced branch of the inner one no longer governs
   what moves.
3. **Raw values inside Eased component code.** A hex colour, a literal radius or an arbitrary pixel value where a
   token exists. Minor per occurrence, major when it breaks dark mode (more than two `dark:` classes on one
   component means the token is wrong).
4. **Source copied instead of installed.** Component files present without `eased-tokens` merged into the global
   stylesheet. Major: the component renders without the tokens it was built against.
5. **Customised file inside `components/eased/`.** A project's own component written inside the vendored
   directory, where the next `shadcn add` overwrites it. Minor, with the fix of moving it outside.
6. **Pro component without the Owner's token.** Any Pro slug installed or requested in a session where the Owner
   gave no token. Critical as a process finding: it means a paid resource was reached without authority.
7. **Eased in a project that does not fit.** shadcn initialised or React upgraded in order to use Eased, without a
   recorded decision by a person. Critical as a process finding, for the same reason.

## 9. Traps that transfer

- **Unknown is not a pass.** A dependency written as `workspace:*`, a git URL or `*` says nothing about its major
  version. The first version of the fit check would have needed a choice here; it reads such a spec as "not 19"
  because the alternative installs a React 19 library into a project that may be on 18.
- **Tailwind v4 hides behind its plugins.** A v4 project can list only `@tailwindcss/postcss` or
  `@tailwindcss/vite` and no `tailwindcss` entry at all. Those packages exist only for v4, so their presence is
  read as v4.
- **The upstream description loads everywhere.** Upstream's skill says to use it "when building or changing any
  UI". Installed as written it would load in a Vue page or a React 18 app, where its install command fails. The
  Power Pack copy differs from upstream only in that description, and the drift check (`install_eased_skill.py
  --check`) keeps the two copies equal to what the build produces.
- **Line endings move hashes.** A Windows checkout with `autocrlf` writes the vendored files with CRLF. Pins hash
  the LF form; measured on a fresh worktree on 2026-12-12, where the byte-exact pins failed.
- **A substring is not a mention.** The first version of the "no Eased in a project that does not fit" test
  searched the route text for `eased` and matched both "increased" and a checkout path named `wt-eased`. The test
  now looks for the route's own Eased line and for `eased` as an item in the load list.
- **A monorepo's package may sit below the working directory.** The fit check walks up from the cwd, never down,
  so a session started at a monorepo root with the app in `apps/web/` reads as "no". The cost is a missed
  opportunity, never a wrong install, which is the direction the check is meant to err in.

## 10. Common false positives (what CDIO-14 does not flag)

- A project that fits but whose task needs no component Eased has. Fit makes the skill required; it does not make
  installing something required. A copy-only or logic-only change in a fitting project still loads the skill and
  may install nothing.
- An Eased component on its reduced branch in an `expressiveness: none` surface. That is the intended use, not
  motion over budget.
- `mac-hud` in a desktop-style tool demo. The stand-in-identity concern applies to marketing surfaces, not to a
  tool imitating its own platform.
- A missing Eased component built from Base UI primitives outside `components/eased/`, following the rules. That
  is upstream's own instruction for a gap.

## 11. Evidence and limits

- The fit rule is checked in 28 V-EASED gates from both poles, through the real UserPromptSubmit entrypoint, and a
  mutation that disables the route fails four of them. The skill itself has not been observed changing an agent's
  output in a fresh session; that would need a paid headless run, and it is recorded as open rather than assumed.
- The component grouping in section 6 is read from upstream's docs listing, not from rendering each component.
  Whether a given component meets the CDIO floors in a browser is a review question for the surface that uses it.
- Eased is young (repository created 2026-10-18, four stars when absorbed). A re-vendor is expected; the pins
  in the test name exactly which bytes this dataset describes.

## 12. Provenance

`vault/knowledge_base/cdio/eased/upstream/`: `SKILL.md` (sha256 `b0ce3144…6258`, the `content` of
`public/r/eased-skill.json` at `cc34c83`) and `LICENSE` (MIT, Copyright (c) 2026 Eased, sha256 `f1680cec…2e44`).
Never edit them; re-vendor at a new commit, update the pins in `tools/test_cdio_eased.py`, then run
`python tools/install_eased_skill.py`.

Gate: `python tools/test_cdio_eased.py` exit 0 (28 V-EASED gates, both poles; a mutation that disables the route
fails 06a-d).
