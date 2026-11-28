# Constitution -- `skills/android-reverse-engineering/core/lookup_name.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `load(mapping_dir: str)`
- `search(reverse: dict[str, list[str]], query: str)`
- `by_obf(mapping: dict[str, str], reverse: dict[str, list[str]], obf: str)`
- `by_pkg(reverse: dict[str, list[str]], pkg: str)`
- `grep_annotated(mapping: dict[str, str], pattern: str, sources: str)`
- `main(argv: list[str] | None=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
