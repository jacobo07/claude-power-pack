# Phase 4 verification
Goal-backward: compare (judge, 4 metrics) YES; diagnose YES (box level); repair YES bounded; independent re-verify YES (separate process); regression detection YES (HEAL-05); capped rounds + stall YES; judge frozen and fails negative control YES (HEAL-01..04); first benchmark YES for URL mode only.
Status: DONE-WITH-LIMITS. Evidence: EVIDENCE.md. Gate: `python3 tools/uwre_pw_shim.py tools/test_uwre_p4.py` 12/12.
