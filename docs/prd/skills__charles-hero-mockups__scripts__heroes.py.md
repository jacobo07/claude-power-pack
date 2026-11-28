# PRD (Tier 1 -- Standard Task) -- `skills/charles-hero-mockups/scripts/heroes.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Hero mockups: landing-page hero images made with GPT Image as close variations of reference screenshots, or from a written

**Files:** 1  ·  **LOC:** 611  ·  **Public symbols:** 34

### Public interface
- `colours_line(c)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `light_line(c)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `swipe_prompt(c, variation)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `written_prompt(c, variation)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `ref_path(c, project)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `openai_key(project)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `load(project)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `variant_files(project, key)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `claim(project, key, count)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `call(project, key, text, dest, src=None, meta=None, tries=2)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `log(project, entry)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `oklab(rgb)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `lch(hexcode)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `max_chroma(L, h)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `small(path)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `hue_dist(a, b)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `circular_mean(hues)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `accent_share(arr, hexcode)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `norm(s)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `read_text(paths)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `found(target, text)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `apca(text, surface)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `palette_formula(palette, route=None)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `crowded_hues(rows, width=30, most=2)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `cmd_review(project, a)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `webp(src, dest, width=1400)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `write_board(out, title, lead, sections, files, css='', script='')` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `take_of(p)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `cmd_swipe(project, a)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `cmd_fix(project, a)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `expected_copy(c)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `cmd_check(project, a)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `cmd_board(project, a)` (function, `skills/charles-hero-mockups/scripts/heroes.py`)
- `main()` (function, `skills/charles-hero-mockups/scripts/heroes.py`)

### Dependencies
`argparse`, `base64`, `html`, `json`, `os`, `re`, `subprocess`, `sys`, `time`, `collections`, `concurrent`, `difflib`, `pathlib`, `numpy`, `requests`, `PIL`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
