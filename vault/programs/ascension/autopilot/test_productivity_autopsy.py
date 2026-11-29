"""V-PA-*: productivity_autopsy (Ascension addendum R1, 2026-11-29). Run: python test_productivity_autopsy.py (exit 0).
Each gate is driven from both poles on a synthetic ledger shaped like the live one (field names read from GEX44)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import productivity_autopsy as pa  # noqa: E402

passes = fails = 0


def check(gate, cond, ev=""):
    global passes, fails
    passes, fails = (passes + 1, fails) if cond else (passes, fails + 1)
    print(f"{'PASS' if cond else 'FAIL'} {gate} {ev}")


def gen(lane, g, ts, lever, cls, spend, ck=None, plan=100, judge=50, verdict="AGREE"):
    ck = ck or f"evidence/ascension/{g.lower()}/checkpoint_{g.lower()}.md"
    return [{"kind": "generation_armed", "lane": lane, "gen": g, "mission": f"m-{g}", "authority": 10, "ts": ts},
            {"kind": "evo_arm", "lane": lane, "gen": g, "lever": lever, "mode": "EXPLOIT", "ts": ts + 0.1},
            {"kind": "plan", "lane": lane, "gen": g, "tokens": plan, "ts": ts + 0.2},
            {"kind": "generation_closed", "lane": lane, "mission": f"m-{g}", "spend": spend, "ts": ts + 5},
            {"kind": "judge", "lane": lane, "checkpoint": ck, "tokens": judge, "verdict": verdict, "ts": ts + 6},
            {"kind": "evo_decision", "lane": lane, "cls": cls, "instruments": [], "lever": "NEXT-" + lever,
             "ts": ts + 6.1}]


def main() -> int:
    # checkpoint parse: both live path shapes; a non-gen token is not a generation
    check("V-PA-CKPT-DIR", pa.checkpoint_gen("evidence/ascension/s685t/checkpoint_s685t.md") == "S685T")
    check("V-PA-CKPT-FILE-ONLY", pa.checkpoint_gen("evidence/f59/checkpoint_s392f.md") == "S392F")
    check("V-PA-CKPT-NONE", pa.checkpoint_gen("evidence/f59/residual_pivot1.md") is None)

    rows = (gen("L", "S1A", 0, "x_escape_1", "NONE", 1000) + gen("L", "S2A", 10, "x_escape_2", "NONE", 2000)
            + gen("L", "S3A", 20, "y_lift", "CERT", 3000) + gen("L", "S4A", 30, "z_probe", "INSTRUMENT_FAIL", 4000))
    g = {x["gen"]: x for x in pa.generations(rows)}
    check("V-PA-JOIN-BY-CHECKPOINT", [g[k]["cls"] for k in ("S1A", "S2A", "S3A", "S4A")]
          == ["NONE", "NONE", "CERT", "INSTRUMENT_FAIL"], str([g[k]["cls"] for k in g]))
    check("V-PA-OWN-LEVER-NOT-NEXT", g["S3A"]["lever"] == "y_lift" and g["S3A"]["next_lever"] == "NEXT-y_lift")
    check("V-PA-TOTAL-COST", g["S2A"]["total"] == 2000 + 100 + 50, str(g["S2A"]["total"]))

    # a judgment that lands after the NEXT generation armed still belongs to its checkpoint's generation
    late = gen("M", "S1B", 0, "a", "CERT", 10) + gen("M", "S2B", 10, "b", "NONE", 10)
    for r in late:
        if r["kind"] in ("judge", "evo_decision") and r.get("checkpoint", "s1b").find("s1b") >= 0 and r["ts"] < 10:
            r["ts"] += 12          # S1B judged at t=18, after S2B armed at t=10
    late.sort(key=lambda r: r["ts"])
    gl = {x["gen"]: x for x in pa.generations(late)}
    check("V-PA-LATE-JUDGMENT", gl["S1B"]["cls"] == "CERT" and gl["S2B"]["cls"] == "NONE",
          f"S1B={gl['S1B']['cls']} S2B={gl['S2B']['cls']}")

    s = pa.summarize(list(g.values()))
    check("V-PA-RENAMED-REPEAT", s["repeat_no_product_gens"] == 1 and s["top_repeated_families"][0][0] == "x_escape",
          str(s["top_repeated_families"]))
    check("V-PA-INSTRUMENT-NOT-REFUTATION", s["not_science_gens"] == 1 and s["classes"].get("NONE") == 2
          and s["instrument_fail_cost_M"] == round(4150 / 1e6, 1))
    check("V-PA-CLASSES-SEPARATE", s["classes"].get("CERT") == 1 and "cert_rate" in s and "match_rate" in s
          and s["M_per_match"] is None)
    lo, hi = pa.wilson(1, 4)
    check("V-PA-WILSON", lo is not None and lo < 0.25 < hi and pa.wilson(0, 0) == (None, None), f"{lo},{hi}")
    check("V-PA-SMALL-SAMPLE-FLAG", s["small_sample"] is True)
    # red pole: a different lever family between two same-family gens breaks the run
    check("V-PA-REPEAT-RED-POLE", pa.lever_family("x_escape_2") == "x_escape" and pa.lever_family("y_lift") != "x_escape")
    print(f"\n{passes} passed, {fails} failed")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
