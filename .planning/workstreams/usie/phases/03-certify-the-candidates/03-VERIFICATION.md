---
phase: 03-certify-the-candidates
status: passed
verified: 2026-12-01
---

# Phase 3 Verification

| Criterion | Evidence | Result |
|---|---|---|
| Per-capability verdict with positive control | certs/*.json; `cli certify --check` exit 0 | PASS |
| Account-free discovery+acquisition path per platform, or BLOCKED | `cli gate path-per-platform` exit 0 (reddit, x); X limits stated | PASS |
| Paid providers BLOCKED:payment-not-authorised | certs/x_api_paid.json; test_paid_provider_makes_no_request | PASS |

Residual: wrappers/xview/weir DECLARED only; certs expire after 7 days (re-run `cli certify`).
