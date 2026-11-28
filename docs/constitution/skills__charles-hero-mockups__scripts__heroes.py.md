# Constitution -- `skills/charles-hero-mockups/scripts/heroes.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `colours_line(c)`
- `light_line(c)`
- `swipe_prompt(c, variation)`
- `written_prompt(c, variation)`
- `ref_path(c, project)`
- `openai_key(project)`
- `load(project)`
- `variant_files(project, key)`
- `claim(project, key, count)`
- `call(project, key, text, dest, src=None, meta=None, tries=2)`
- `log(project, entry)`
- `oklab(rgb)`
- `lch(hexcode)`
- `max_chroma(L, h)`
- `small(path)`
- `hue_dist(a, b)`
- `circular_mean(hues)`
- `accent_share(arr, hexcode)`
- `norm(s)`
- `read_text(paths)`
- `found(target, text)`
- `apca(text, surface)`
- `palette_formula(palette, route=None)`
- `crowded_hues(rows, width=30, most=2)`
- `cmd_review(project, a)`
- `webp(src, dest, width=1400)`
- `write_board(out, title, lead, sections, files, css='', script='')`
- `take_of(p)`
- `cmd_swipe(project, a)`
- `cmd_fix(project, a)`
- `expected_copy(c)`
- `cmd_check(project, a)`
- `cmd_board(project, a)`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
