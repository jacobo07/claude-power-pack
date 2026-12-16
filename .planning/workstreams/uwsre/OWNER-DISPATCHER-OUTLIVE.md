# Owner action: let the family-baseline step outlive the UserPromptSubmit deadline (W-07 part 1)

Status: PREPARED, NOT APPLIED. The auto-mode classifier refused the edit to the global dispatcher on 2026-12-07,
so it waits for the Owner. File: `~/.claude/hooks/hook-dispatcher.js` (backup of the untouched file:
`~/.claude/backups/hook-dispatcher.js.pre-uwsre-outlive-20261207T125214`).

## Why

Live W-07, 2026-12-07, two fresh headless sessions in an empty folder, prompt "una web para un restaurante":
both got NO family baseline. `~/.claude/logs/hook-chain-stats.jsonl` (sessions 3cecd2f4, 4c2c905c):
`prd-keyword-sentinel.js` 6442 ms, `gsd_x_tier.js` **abandoned** at the 3000 ms `UserPromptSubmit-chain`
deadline (host 1.9 GB free). Fed the same payload directly, the installed `gsd_x_tier.js` returns the block
(6,564 chars). A neutral prompt in a folder with `index.html` (session 1859e1c0) and a subagent from it
(fd8d8166, via the new SubagentStart hook) both received `Family baseline web_surface/B11`.

`gsd_x_tier.js` is registered as advisory ("its absence is not the harm"). Since the family baselines carry
security entries, its absence IS the harm: a site starts with no inherited security law exactly on the prompt
that creates it.

## The change (three edits)

1. Near `CHAIN_DEADLINE_MS`, add:
   ```js
   // A pool member flagged `outlive` is awaited past the chain deadline, up to this many ms from chain start
   // (under the 15 s settings.json ceiling). See the OUTLIVE block in runChain.
   const OUTLIVE_CAP_MS = 9000;
   ```
2. In the `UserPromptSubmit-chain` entry, flag the step:
   ```js
   { exe: NODE_EXE, script: '../skills/claude-power-pack/hooks/gsd_x_tier.js', timeoutMs: 8000, outlive: true },
   ```
3. In `runChain`, keep each pool member's promise and, when the deadline expires, wait for started `outlive`
   members before reaping:
   ```js
   const stepPromises = {};
   poolDone = runPool(restSteps, limit, (step) => {
     const orig = restIdx[restSteps.indexOf(step)];
     const p = timedStep(orig).then((r) => { settled[orig] = r; return r; });
     stepPromises[orig] = p;
     return p;
   });
   // ... inside `if (!finished) {`, before computing `lost`:
   const outl = restIdx.filter((i) => runnable[i].outlive && !settled[i] && stepPromises[i]);
   if (outl.length) {
     const cap = Math.max(0, OUTLIVE_CAP_MS - (Date.now() - chainStart));
     let t2;
     const exp2 = new Promise((res) => { t2 = setTimeout(res, cap); });
     await Promise.race([Promise.all(outl.map((i) => stepPromises[i])), exp2]);
     clearTimeout(t2);
   }
   ```

Cost: only when the pool overruns the 3 s deadline AND `gsd_x_tier` is still running, the prompt waits up to
9 s from chain start instead of 3 s. Every other advisory is abandoned exactly as today.

## Verify after applying

1. `node ~/.claude/hooks/tests/test-chain-deadline.js` still passes.
2. Re-run W-07 part 1: an empty folder, `claude -p "una web para un restaurante. ..." --model haiku`, then
   `hook-chain-stats.jsonl` shows `gsd_x_tier.js` `ok` and the transcript contains `Family baseline web_surface/B`.
3. Rollback: copy the backup above over `~/.claude/hooks/hook-dispatcher.js`.
