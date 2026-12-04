# PRD (Tier 1 -- Standard Task) -- `tools/test_uwre_p5d.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-UWRE-P5D gates (Phase 5, plans 05-04 and 05-05, video mode UWRE-09: VID-01..14, CLM-01, DOC-01..02, CLOSE-01 = 18 gates). python3 tools/uwre_pw_shim.py tools/test_uwre_p5d.py [--only PREFIX[,PREFIX]]

**Files:** 1  ·  **LOC:** 662  ·  **Public symbols:** 29

### Public interface
- `gate(name)` (function, `tools/test_uwre_p5d.py`)
- `truth(tag='plain')` (function, `tools/test_uwre_p5d.py`)
- `analysis(tag='plain')` (function, `tools/test_uwre_p5d.py`)
- `fx2()` (function, `tools/test_uwre_p5d.py`)
- `truth_steps()` (function, `tools/test_uwre_p5d.py`)
- `site_text_ok(d)` (function, `tools/test_uwre_p5d.py`)
- `vid01()` (function, `tools/test_uwre_p5d.py`)
- `vid02()` (function, `tools/test_uwre_p5d.py`)
- `vid03()` (function, `tools/test_uwre_p5d.py`)
- `vid04()` (function, `tools/test_uwre_p5d.py`)
- `vid05()` (function, `tools/test_uwre_p5d.py`)
- `vid06()` (function, `tools/test_uwre_p5d.py`)
- `vid07()` (function, `tools/test_uwre_p5d.py`)
- `vid08()` (function, `tools/test_uwre_p5d.py`)
- `vid09()` (function, `tools/test_uwre_p5d.py`)
- `vid10()` (function, `tools/test_uwre_p5d.py`)
- `vid11()` (function, `tools/test_uwre_p5d.py`)
- `vid12()` (function, `tools/test_uwre_p5d.py`)
- `vid13()` (function, `tools/test_uwre_p5d.py`)
- `vid14()` (function, `tools/test_uwre_p5d.py`)
- `clm01()` (function, `tools/test_uwre_p5d.py`)
- `doc01()` (function, `tools/test_uwre_p5d.py`)
- `check_note(note, v1280, variants, route, cls, uwre12, aa=None)` (function, `tools/test_uwre_p5d.py`)
- `doc02()` (function, `tools/test_uwre_p5d.py`)
- `close_problems(evidence, requirements, roadmap, state, resumption, done, verification)` (function, `tools/test_uwre_p5d.py`)
- `roadmap_phase5(t)` (function, `tools/test_uwre_p5d.py`)
- `state_phase5(t)` (function, `tools/test_uwre_p5d.py`)
- `close01()` (function, `tools/test_uwre_p5d.py`)
- `main()` (function, `tools/test_uwre_p5d.py`)

### Dependencies
`argparse`, `copy`, `json`, `os`, `subprocess`, `sys`, `tempfile`, `pathlib`, `numpy`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
