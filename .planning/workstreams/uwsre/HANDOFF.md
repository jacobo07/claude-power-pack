# UWSRE handoff

## LAYER ONE - Resumen para el Owner (español)
**Qué puede hacer ahora Claude Power Pack.** Cuando un agente nuevo empieza un sitio web (incluso desde una carpeta vacía con "una web para un restaurante"), recibe automáticamente el baseline de seguridad: 3 reglas con una página estática, 7 con un portal con login y facturación, 10 si hay agente de IA, 12 con datos de salud. Funciona también con un "continúa con la siguiente tarea", porque se detecta por los archivos del repo, no por lo que diga el prompt.
**¿Hay que invocar algo a mano?** No en el uso normal. **Acción única pendiente:** OWNER-2, añadir el hook `SubagentStart` en `~/.claude/settings.json` (los subagentes solo heredan por el texto que se les pasa); rellenar `vault/security/owner_domains.json` para sondear dominios reales; decidir la política para los 65 módulos inalcanzables congelados.
**Verificado:** 68 tests UWSRE; escáneres reales (semgrep 1.188.0, osv-scanner 2.7.1) con fixtures vulnerable/corregido/mutante; evidencia ligada al árbol de git; matriz de ataque del agente (13 ataques, 5 mutantes detectados); revisión independiente que encontró 5 fallos reales, ya corregidos.
**Post-cuántico verificado:** inventario CBOM estático, estados de TLS sobre salida simulada del cliente y migración de claves con inyección de fallos. **No verificado:** ningún handshake híbrido real (openssl 3.0.13 del host no tiene ML-KEM).
**No soportado / incierto:** inyección de prompt con un modelo real; la prueba en el runtime instalado de Windows (filas W-01..W-07 PENDING-WINDOWS); el registro de evidencia es un JSON sin firma (quien escribe en el repo puede falsificarlo).
**Riesgos:** los 65 módulos inalcanzables siguen congelados; la cadena de baselines B3..B7 de web_surface figura TAMPERED de antes de esta campaña.
**Siguiente tarea de mayor ROI:** aplicar la serie de parches en el portátil (W-01) y ejecutar W-06/W-07.

## LAYER TWO - Engineering handoff
PANE: uwsre mission m-848e4f72d742, worker epoch 7. Branch `worktree-uwsre-w1` (worktree `.claude/worktrees/uwsre-w1`), base d8e8b94. Campaign UWSRE, milestone auto-2026-12-06, phases 1-9.
Done-gate: `python tools/test_uwsre.py` -> PASS=17 FAIL=0 BLOCKED=1 (reachability, EXT-REACH-BASE) UNKNOWN=3 (anchors, Windows-bound), exit 10.
Tests: `python3 -m pytest -q tests/test_uwsre*.py` 68 passed. Lab: `python3 tools/uwsre_inherit_lab.py` exit 0 (needs SEMGREP_BIN/OSV_SCANNER_BIN only for scan proofs).
Ratchet: web_surface B8 (8 security entries), B9 (scan-backed checks), B10 (3 PQ), B11 (2 agentic), promoted with authority "Owner go 2026-12-06 (UWSRE campaign, ADR-001 D-01)".
Activation: repo-evidence route in `modules/gsd_x/cli.py::family_block` (marker families + evidence-derived `web_surface`). Hook-to-host boundary proven in-process; installed-runtime proof = W-07.
Overhead: median ~13.5 ms, p95 ~36 ms per UserPromptSubmit family_block (in-process, 40 samples).
Confirmed findings fixed: dirty_digest content-binding, empty approval key, identity spelling, budget hold double-settle/overshoot. Retracted: none. PLAUSIBLE unfixed: see 09-01-SUMMARY.md.
Known unknowns: live model-driven injection; real hybrid TLS; B3..B7 TAMPERED (pre-existing).
Authorization requirements (Owner-only): OWNER-2 SubagentStart hook; delta policy for 65 frozen offenders; owner_domains.json; applying patches to the laptop.
Knowledge vault: vault/incidents/2026-12-06-uwsre-activation-needed-a-marker-file.md; UKDL HR-SECURITY-EVIDENCE-BOUND-TO-THE-TREE-001, T-DERIVED-IS-NOT-ACTIVATED-001, T-SCANNER-DEFAULTS-SKIP-THE-FIXTURE-001, P-STAGED-FRESH-AGENT-LAB-001.
Meta-analysis: wrong assumption - that a tested derivation (phase 3) and a tested activation (phase 5) compose; evidence changed it: only the staged lab with a neutral prompt exposed the gap. Leverage: the Tower ratchet and the existing donegate judge. Misleading confidence: unit tests whose fixtures carried the marker file; a PASS built on porcelain text. Delegation that worked: a read-only reviewer given code without conclusions (5 real defects in 8 tool calls). Becomes deterministic: activation (now evidence-derived). Next comparable security build should cost less: baselines B8-B11 reach new repos with no prompt text.
Next: W-01 patch application, then W-06/W-07 on Windows.
