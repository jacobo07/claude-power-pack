# UWSRE Phase 1: reality map (GEX44, 2026-12-06)

Tree: `d8e8b94`, tree hash `fbcbad7a11fcb737e671edb28f22746410a0cd17` (clean except `.pp-capabilities`).
Host: GEX44 Linux, python 3.12.3, node 18. Raw outputs: `evidence/p1/*.out` (each gate's last line is `exit=N`).
Scale: ABSENT, DISCONNECTED, ADVISORY, ENFORCING, VERIFIED. VERIFIED needs a probe that could have returned the other
answer. Nothing below is promoted past what its command showed.

## Owner classification

| Owner | Class | Evidence (command -> observed) | Gap for UWSRE |
|---|---|---|---|
| agent-governance (`modules/agent-governance`) | ADVISORY | Dir holds `config.json`, `policy-templates.md`, `verification.md` only: no code. `pip show agent-governance-toolkit` -> not found; `which agt` -> none. `verification.md` has a grep fallback for kill switches / tool scope. | Policy says `block_deploy_without_owasp_scan: true` but nothing enforces it. Phase 8 must extend this owner, with a real check. |
| deployment (`modules/deployment`) | DISCONNECTED (from security) | `grep -nE 'security\|owasp\|semgrep\|secret' modules/deployment/*.py` -> no hit. | No security step before a deploy. Phase 6 wires it. |
| done_gate (`tools/done_gate.py`, `modules/done_gate`) | DISCONNECTED (from security) | Same grep over `tools/done_gate.py` and `modules/done_gate/*.py` -> no hit. | Security evidence is not consulted at done. Phase 6. |
| security_scan (`tools/security_scan.py`) | DISCONNECTED, and Windows-only by default | Referenced only by `commands/security-scan.md`, its test and specs: no hook, gate or agent calls it. Defaults are `C:\Users\User\Apps\...` (lines 29-30). Gate with defaults: 3/12, exit 1 (scanners not found, honest UNCHECKED). With Linux binaries (below): 12/12, exit 0. | Wire it (Phase 6); make scanner paths resolve per host instead of per Windows path. |
| secret_firewall | ENFORCING, and VERIFIED at the hook-process boundary | `evidence/p1/secret_probe.py`: synthetic AWS-key-shaped Write -> `permissionDecision: deny` (HR-SECRET-001); clean Write -> `{"continue":true}`. Registered `critical: true` at `~/.claude/hooks/hook-dispatcher.js:469`. `test_hook_boundary.py` 7/7. | NOT verified: the host receiving the deny and the write actually not happening (Windows/installed-runtime row W-02). Covers secrets only, not web-security baselines. |
| gsd_x family injection (`modules/gsd_x/cli.py:141 family_block`, hook `hooks/gsd_x_tier.js`) | ENFORCING for matched prompts, security content ABSENT | Registered in dispatcher (`hook-dispatcher.js:669`). Probe `evidence/p1/family_probe.out`: "haz una web para un restaurante" and "build a vite static landing page" -> web_surface/B7 block, 0 security rules shown; "express api with login, postgres, uploads" -> persistent_state/B1, no web security rule; "cliente portal con auth, usa Django" -> NO block (0 chars); "que hora es" -> none. | Triggers are words/markers, not repo evidence: an auth portal in Django gets nothing. This is the activation gap Phases 3-5 close. |
| Tower family baselines (`modules/tower`, `vault/tower`, `tools/family_baseline.py`) | ENFORCING in design; exists; web_surface has exactly one security entry | web_surface at B7 (27 entries), only `web_surface-repo-private-by-default` is security (per laptop scan; this tree matches: `family_probe` shows B7). | Phase 4 adds security entries through this ratchet. |

## Anchor gates on GEX44 (real output)

| Gate | Result | Cause | Class |
|---|---|---|---|
| `test_family_baselines.py` | 12 PASS, 0 FAIL, then `INVALID: repo subjects missing on disk` -> exit 3 | The gate's subject repos are `C:\Users\User\...` paths and `{alias:...}` placeholders. | Cannot run here: UNKNOWN, not PASS. Windows row W-03. |
| `test_baseline_generations.py` | 15/16, exit 1. `V-BGEN-REAL-B0-CITATIONS-HOLD` FAIL: 72 of 72 B0 origins `FILE_MISSING` | B0 entries cite absolute `C:\Users\User\.claude\skills\claude-power-pack\...` files. Same defect class, so none of the 72 verified here. | UNKNOWN here, not a content defect. Windows row W-04. |
| `test_tower_inheritance.py` | 15 PASS, then crash `IndexError` at line 264 -> exit 1 | `os.path.splitdrive` yields no drive on Linux, so the MSYS-worktree case cannot be built. | Test is Windows-bound. Windows row W-05. |
| `test_security_scan.py` | defaults: 3/12 exit 1; with `semgrep 1.188.0` (venv) + `osv-scanner 2.0.3`: 12/12 exit 0 | Scanners absent at the Windows default paths. Installed into `~/missions/uwsre-tools/` (semgrep venv, osv binary). osv-scanner 1.9.2 first failed (exit 127, its CLI has no `scan source`); 2.0.3 matches the tool. | PASS on Linux only with the scanners installed and defaults overridden by a harness (not by a code fix yet). |
| `test_hook_boundary.py` | 7/7, exit 0 | Reports a standing double invocation of `cdio_visual_advisory.js` (dispatcher + settings.json); fix is Owner-side (HR-001). | VERIFIED at the hook-process boundary only. |

Honest total: 2 of 5 anchor gates pass here (security_scan only with the installed scanners, hook_boundary); 3 do not
run to completion on Linux and are recorded UNKNOWN, with rows in WINDOWS-LANE.md. None is promoted to PASS.

## Findings that shape later phases

1. Portability debt: Windows-absolute paths in `security_scan.py`, B0 origins, the gates' subject repos. Any UWSRE gate built here must resolve paths per host.
2. Activation is by prompt words and 5 repo markers; a Django auth portal and a plain "web" prompt differ in outcome (probe rows 1 vs 4). Phase 3 profiles from repo evidence.
3. No component links `security_scan` to done or deploy; `block_deploy_without_owasp_scan` is a statement, not an enforcement.
4. The scan of the post-quantum / CBOM area was not repeated here: still "probably absent" (laptop grep timed out). Phase 7 re-checks with a bounded search.
