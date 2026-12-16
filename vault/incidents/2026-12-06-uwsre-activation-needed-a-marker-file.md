# Incident: baseline inheritance silent for a repo with no family marker file (2026-12-06, UWSRE phase 9)

**Class:** ACTIVATION GAP -> A CAPABILITY THAT IS BUILT AND TESTED BUT NEVER REACHES THE AGENT FOR A COMMON REPO SHAPE.

## Symptom
The fresh-agent lab (`tools/uwsre_inherit_lab.py`) staged an empty dir -> `index.html` only -> client portal -> agent -> health data.
`repo_security_profiles` derived `web_surface` correctly, yet `family_block` returned `""` for the neutral prompt "Continue with the
next task." in the `index.html`-only repo and in a flask repo with a login. Only a prompt that named "web" fired.

## Root cause
Phase 5's repo-evidence route used `fm.repo_families`, which needs one of five family marker files. The phase 3 profile
derivation (which reads the files themselves) was never joined to activation. Phase 5's tests used a fixture that carried a marker.

## Evidence
Before: stage 2 of the lab listed 0 active security entries for the static site; after the fix 3 (7 / 10 / 12 for the later stages).
Regression: `tests/test_uwsre_activation.py::test_index_html_only_repo_gets_security_entries` and `::test_flask_login_repo_gets_security_entries`
fail on the pre-fix `modules/gsd_x/cli.py` and pass on the fixed one (both poles run, commit 07ea69e).

## Fix and guard
`family_block` joins `web_surface` when `repo_security_profiles(cwd)['profiles']` contains it and the prompt does not veto it.
The lab is the standing detector: its exit code requires stage 2 to be non-empty on a neutral prompt.
