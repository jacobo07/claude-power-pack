---
name: higgsfield-cinematic
description: Use when generating stills or video for a cinematic web page through the Higgsfield CLI on the Owner's account credits. Enforces a still cap before look review, a video gate bound to an Owner decision file, and an append-only cost ledger. Never the pay-per-call API.
---
# higgsfield-cinematic

Sibling of `image-to-video` (which routes RunComfy). This owner is for Higgsfield via its CLI only.

## Rules (each is enforced by `tools/higgsfield_gen.py`, not by prose)
1. Account credits only: `account status` must show a plan and balance. No API keys. Never read `~/.config/higgsfield`.
2. Stills cap (`HF_STILL_CAP`, default 24) before the look review.
3. No video/audio/3d job until the file named by `HF_DECISION_FILE` says `LOOK: APPROVED` and `VIDEO BUDGET: <credits>`. The model cannot write that file for the Owner.
4. Every generation is an append-only ledger row (`HF_LEDGER`); verdicts are further rows.

## Use
`HF_LEDGER=... HF_DECISION_FILE=... python tools/higgsfield_gen.py cost|create|verdict|summary`
Check: `python tools/higgsfield_gen.py --selftest` (includes the refusal branches: cap exceeded, video without decision).

## Measured limits (cw-cinematic 2026-12-01)
Capabilities were measured in the mission file `vault/cw-cinematic/HIGGSFIELD.md`, not assumed. Re-measure per account.
