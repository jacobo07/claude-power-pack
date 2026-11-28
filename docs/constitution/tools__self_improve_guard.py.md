# Constitution -- `tools/self_improve_guard.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `killed(state_dir: Path)`
- `sha256_of(path: Path)`
- `integrity(pin_path: Path=PIN_PATH, repo: Path=REPO)`
- `pin(pin_path: Path=PIN_PATH, repo: Path=REPO)`
- `fingerprint(pin_path: Path, repo: Path, watched=WATCHED_OUTSIDE)`
- `tamper(before: dict, after: dict)`
- `free_ram_pct()`
- `ram_refusal(ram_pct: float | None)`
- `admission(spend_refusal: str | None, ram_pct: float | None, claude_state_dir: Path)`
- `path_refusal(path: str, old_text: str | None=None, new_text: str | None=None)`
- `dangerous_refusal(path: str, old_text: str | None, new_text: str | None)`
- `diff_refusal(changes: list)`
- `git_refusal(args: list)`
- `clamp(name: str, value: float)`
- `clamp_params(p: dict)`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
