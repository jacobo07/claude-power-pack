---
name: agentic-controls
description: Deterministic agentic security controls (tool boundary, approval bound to exact arguments, egress allowlist, denial-of-wallet budgets) in agent-governance, with an attack matrix. UWSRE phase 8.
---

# /agentic-controls

Library: `modules/agent-governance/agentic_controls.py` (`Gate`, `mint_approval`, `BudgetGuard`). The decision code takes no model text: identity and tenant come from the `Principal`, resource ownership from the host's resolver, and a sensitive action needs an HMAC approval minted by the human channel for those exact arguments.

Prove it: `python3 tools/uwsre_agentic.py` (exit 0 = every legitimate call passes, every attack refused) and `python3 -m pytest -q tests/test_uwsre_agentic.py`.
