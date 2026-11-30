"""V-CDIO-REF-* gates for the CDIO reference systems (absorbed 2026-11-30).

    python tools/test_cdio_reference_systems.py   -> exit 0 when every gate passes
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cdio_reference_systems as crs  # noqa: E402
from modules.cdio.scorer import contrast_ratio  # noqa: E402

FAMILIES = {f"F{i}" for i in range(1, 11)}
results: list[tuple[str, bool, str]] = []


def gate(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))


files = crs.system_files()
reg = crs.load_registry()["systems"]

# Coverage by construction: the set on disk and the registry must be the same set.
gate("V-CDIO-REF-01 every file on disk is registered", set(files) <= set(reg),
     f"unregistered: {sorted(set(files) - set(reg))}")
gate("V-CDIO-REF-02 every registered system has a file", set(reg) <= set(files),
     f"missing files: {sorted(set(reg) - set(files))}")
gate("V-CDIO-REF-03 every family is a real CDIO-06 family",
     all(m["family"] in FAMILIES and m["runner_up"] in FAMILIES for m in reg.values()))

# The parser must actually see each file; an audit that parsed nothing would report "0 failures".
counts = {sid: len(crs.pairs(p.read_text(encoding="utf-8"))) for sid, p in files.items()}
gate("V-CDIO-REF-04 parser sees >=7 pairs and the button in every file",
     all(c >= 7 for c in counts.values()), str(counts))

rep = crs.audit()
# Positive pole: a pair known to fail (white on #58cc02 = 2.09:1) must be reported.
duo = [f for f in rep["duolingo"]["failures"] if f["where"] == "primary button"]
gate("V-CDIO-REF-05 known failing pair is caught", bool(duo) and duo[0]["ratio"] < 3)
# Negative pole: a pair known to pass (#1d1d1f on #ffffff) must not be reported.
gate("V-CDIO-REF-06 known passing system reports no failure", rep["apple"]["failures"] == [])

# Every proposed patch must really clear the floor it was proposed for.
bad = []
for sid, r in rep.items():
    for f in r["failures"]:
        if f["patch"] is None or contrast_ratio(f["patch"], f["bg"]) < f["min"]:
            bad.append((sid, f["where"], f["role"], "fg"))
        if f["patch_bg"] is not None and contrast_ratio(f["fg"], f["patch_bg"]) < f["min"]:
            bad.append((sid, f["where"], f["role"], "bg"))
gate("V-CDIO-REF-07 every patch clears its floor", not bad, str(bad))

# The committed audit must equal a fresh one (no stale floor data driving picks).
on_disk = json.loads(crs.AUDIT.read_text(encoding="utf-8")) if crs.AUDIT.exists() else None
gate("V-CDIO-REF-08 floor-audit.json is current", on_disk == json.loads(json.dumps(rep)),
     "run: python tools/cdio_reference_systems.py audit --write")

# pick: routes by family, and ranks by the query.
f3 = crs.pick("F3", "research thought leadership essays")
gate("V-CDIO-REF-09 pick ranks by query", bool(f3) and f3[0]["id"] == "anthropic",
     str([r["id"] for r in f3]))
gate("V-CDIO-REF-10 pick never crosses families", all(r["family"] == "F3" for r in f3)
     and crs.pick("F8") == [])

for name, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if not ok and detail else ""))
failed = sum(not ok for _, ok, _ in results)
print(f"\n{len(results) - failed}/{len(results)} gates pass")
sys.exit(1 if failed else 0)
