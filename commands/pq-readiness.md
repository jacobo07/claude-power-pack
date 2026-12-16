---
name: pq-readiness
description: Post-quantum readiness evidence for the current repo -- CycloneDX CBOM from dependencies and code, a TLS key-exchange probe (localhost and Owner domains only), and the crypto-agility crash-injection check. Never reports "quantum-safe" from configuration. UWSRE phase 7.
---

# /pq-readiness

Runs `tools/uwsre_pq.py`:

- `python3 tools/uwsre_pq.py cbom --repo . --out cbom.json` -- CycloneDX 1.6 CBOM. Static detection only; each component carries file:line and a quantum class. A listing is not a protection claim.
- `python3 tools/uwsre_pq.py probe --host <host> [--port 443] [--ca ca.pem]` -- reports the negotiated key-exchange group. Hosts must be `localhost` or listed in `vault/security/owner_domains.json` (Owner fills it); any other host is `REFUSED` and nothing is sent. States: `HYBRID_VERIFIED`, `CLASSICAL`, `UNKNOWN_CLIENT_CANNOT_OFFER` (this client cannot offer ML-KEM, so a classical result says nothing about the server), `UNKNOWN`, `REFUSED`, `UNREACHABLE`.
- `python3 tools/uwsre_pq.py agility-check` -- crash injection at every migration step; exit 0 only if every record stays readable and a re-run completes.

Pattern (inherited by `long_lived_confidential` only): `modules/pqc/agility.py`. Tests: `python3 -m pytest -q tests/test_uwsre_pq.py`.
