# P0-000: Auth Continuity on the laptop (Windows gate, then a renewal through the portal)

**Created:** 2026-12-15 · **Priority:** P0, first item of the whole Claude Power Pack (Owner, 2026-12-15:
"P0 pero absoluta primera opcion de todo el claude power pack, prioridad máxima") · **Effort:** M ·
**When:** as soon as the laptop is available with free RAM. Nothing else in the PP backlog goes before it.

Machine-readable row: `vault/backlog.json`, id `P0-000-AUTH-WINDOWS`. Set `done` to true there when this closes.

## Why it waits for the laptop

Both steps need Windows and the Owner's real `cswap` store, so GEX44 cannot do them. On 2026-12-14 the laptop had
0.8-2.3 GB free of 31 GB, and several failures were timeouts of the starved host. Close spare panes first, and check
free RAM before starting.

## Starting point

- Code: branch `mission/auth-continuity` at `cf1582edb` (laptop ref and GEX44 mission worktree). Not pushed, no PR.
- Linux gate on that commit: 22/22 (GEX44).
- Windows gate: 13/22, measured on `4a0423848`, before the fix in `cf1582edb`. Not re-run since.
- Specs: `vault/specs/auth-continuity.md` and `vault/specs/auth-continuity-windows.md`, on that branch.
- The old scratch worktree lives under Temp and can disappear. If it has, create one from the branch:
  `git worktree add --detach <dir> mission/auth-continuity`.

## Step 1: Windows gate

1. In the worktree: `python tools/test_auth_continuity.py`.
2. Failing on 2026-12-14: CAS-KILL9, ADAPTER-CSWAP, SECRET-SCAN, KILLSWITCH-BOUNDARIES, UNITS, PORTAL-REFUSALS,
   PORTAL-SUCCESS-NEEDS-PROBE, PORTAL-NO-SECRET, PORTAL-MEASURE. SECRET-SCAN was fixed afterwards (its self-check exits
   0), and KILLSWITCH-BOUNDARIES passes on Linux since `cf1582edb`.
3. ADAPTER-CSWAP fails with `PackageNotFoundError`: the laptop interpreter has no claude-swap metadata. That is not a
   RAM problem and will fail again until it is fixed.
4. Also run `tests/auth_continuity/test_store.py`: the kill -9 loop managed 1 of 15 trials in its 55 s budget, and one
   process missed the barrier in the 8-process race.

## Step 2: a real renewal through the portal

`CswapLoginLauncher` has never run against the provider. The renewal of 2026-12-14 used `cswap login 1` directly.

1. `python tools/auth_continuity.py portal serve --launcher cswap-login` (loopback, port 8765).
2. `python tools/auth_continuity.py portal link --subject <slot>` for one of the Owner's own accounts.
3. The Owner opens the link, signs in, and pastes the code in the terminal that runs the server (decision D4). The
   password, MFA and code never pass through the agent. No public tunnel.
4. Read it back with `cswap list`, and record the result next to `06-REAL-RENEWAL-2026-12-14.md`.

## Done when

- The Windows gate passes 22/22, or each remaining failure has a cause that is written down and accepted by the Owner.
- One renewal through the portal is recorded, and the slot shows live readings afterwards.

## After this, not part of the P0

- E-09 (revoke on reuse, 8 h lifetime), untested.
- R1: thread interleave of ledger appends on Windows, UNVERIFIED.
- Resume mission `m-72c112d40eb0` on GEX44 to close phases 1-6 and 8.
- Push `mission/auth-continuity` and open its PR (Owner's yes). Upstream PRs need a yes each.
- Remove the throwaway worktrees `winport-check` (GEX44) and `pp-auth` (laptop Temp).
