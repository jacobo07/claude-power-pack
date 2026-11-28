#!/usr/bin/env python3
"""Extract the CANONICAL Bukkit rule text from the vault, verbatim, with provenance.

The rule-placement experiment must inject the rule the estate already paid for,
not a paraphrase of it. A paraphrase would make the result a fact about my
wording rather than about the institutional knowledge, and if it worked we would
promote a sentence nobody else has.

So the text is read out of the vault files and shipped with:
  * the source path,
  * the source file's sha256 at extraction time,
  * the line number,
  * the line VERBATIM.

The runner then asserts the sha256 before spending a single call. If the vault
moved under us, the run refuses rather than testing an unknown string.

Two wordings exist for #21 and that is an asset, not a duplication: the
compressed one is what an always-on router would carry, the verbose one is what a
domain-triggered retrieval would fetch. Their token cost differs, so the
experiment can price the placement rather than guess it.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

VAULT = Path.home() / ".claude" / "knowledge_vault" / "minecraft"
COMPRESSED = VAULT / "bukkit-mistakes.md"
VERBOSE = VAULT / "_details" / "bukkit-mistakes-verbose.md"

# Which rules, and why each is in the experiment.
WANTED = {
    "21": "the tick-deferral rule the 3/3 baseline failure violates",
    "24": "the click-cancellation rule the SAME answers also violate",
    # The IRRELEVANT-RULE control. A real rule from the same vault, same shape,
    # same provenance, and incapable of helping with an inventory transition. It
    # controls for "any rule-shaped text in the system prompt improves the
    # answer", which random prose would not: random prose also changes the
    # register of the context, so a win over it would be uninterpretable.
    "42": "irrelevant-rule control -- real, same shape, cannot help this task",
}


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def find_rule(path: Path, number: str) -> tuple[int, str]:
    """Return (line_number, verbatim_line) for a numbered rule.

    Anchored at line start so `#21` appearing inside another rule's prose cannot
    match. A rule that is not found RAISES: silently shipping an empty string
    would make the no-rule arm and the rule arm identical, and the experiment
    would measure nothing while looking like it worked.
    """
    pat = re.compile(rf"^{re.escape(number)}\.\s+(.*)$")
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        m = pat.match(line.strip())
        if m:
            return i, line.strip()
    raise LookupError(f"rule {number} not found in {path}")


def main() -> int:
    out = Path(__file__).resolve().parent / "rules.json"
    payload: dict = {"extracted_by": "modules/keos_qwen/experiments/extract_rules.py",
                     "sources": {}, "rules": {}}

    for label, path in (("compressed", COMPRESSED), ("verbose", VERBOSE)):
        if not path.exists():
            print(f"REFUSED: no vault file at {path}")
            return 2
        payload["sources"][label] = {"path": str(path), "sha256": sha256_file(path)}

    for number, why in WANTED.items():
        for label, path in (("compressed", COMPRESSED), ("verbose", VERBOSE)):
            try:
                ln, text = find_rule(path, number)
            except LookupError as exc:
                print(f"REFUSED: {exc}")
                return 2
            payload["rules"][f"{number}_{label}"] = {
                "source": label, "line": ln, "text": text, "why_in_experiment": why,
                "chars": len(text),
            }

    out.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"wrote {out}")
    for k, v in payload["rules"].items():
        print(f"  {k:<16} L{v['line']:<4} {v['chars']:>4} chars  {v['text'][:96]}")
    print("\nsource hashes (the runner asserts these before spending a call):")
    for k, v in payload["sources"].items():
        print(f"  {k:<12} {v['sha256'][:16]}  {v['path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
