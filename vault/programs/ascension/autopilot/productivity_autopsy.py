"""Ascension productivity autopsy (addendum 2026-11-29, R1). Read only, deterministic, no model calls.

Joins every generation in the autopilot ledger: generation_armed (gen -> mission), evo_arm (lever, mode),
plan rows (planner tokens, replans), judge rows (judge tokens, verdict; keyed by the checkpoint path), the worker
spend (generation_closed by mission / generation_settled by gen) and the evo_decision that classified it (the first
one on the lane after the generation armed and before the next one armed).

Why it exists: the first lane comparison (46/80 -> 47/80) lumped CERT+MATCH+CAPABILITY over the last 20
`lever_history` entries. That count cannot separate an instrument failure from a refutation, a judge that could not
decide from a generation that learnt nothing, or cheap generations from expensive ones. Every class stays separate;
cost is worker + planner + judge; rates carry Wilson 95% intervals; small samples are labelled, never promoted.

Run: python productivity_autopsy.py <ledger.jsonl> [--recent N] [--json out.json]
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import re
import sys

PRODUCT = ("CERT", "MATCH", "CAPABILITY")          # kept separate in every table; never summed into one score
NOT_SCIENCE = ("INSTRUMENT_FAIL", "JUDGE_INCONCLUSIVE", "JUDGE_DISAGREE", "PLANNER_STOP")
SMALL_N = 15


def wilson(k: int, n: int, z: float = 1.96) -> tuple:
    if n == 0:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round((c - h) / d, 3), round((c + h) / d, 3))


def lever_family(lever: str | None) -> str | None:
    """Strip version/ordinal suffixes, so a renamed retry of the same lever (strategy_escape_1 -> _2, x_v4 -> x_v5)
    is still counted as the same strategy."""
    if not lever:
        return None
    s = re.sub(r"(_v\d+|_\d+)+$", "", lever.lower())
    return s


def load(path: str) -> list:
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    return out


_GEN_RE = re.compile(r"(?<![a-z0-9])(s\d{1,4}[a-z])(?![a-z0-9])")


def checkpoint_gen(path) -> str | None:
    """The generation a checkpoint path names, as its LAST sNNNx token: evidence/ascension/s685t/checkpoint_s685t.md
    and evidence/f59/checkpoint_s392f.md (FIFA keeps the gen only in the file name; a directory-only parse missed
    every FIFA/FIFATC judgment)."""
    m = _GEN_RE.findall(str(path or "").lower())
    return m[-1].upper() if m else None


def generations(rows: list) -> list:
    """One dict per armed generation, in arm order, with every cost and its classifying decision."""
    rows = sorted(rows, key=lambda r: float(r.get("ts") or 0))
    gens, by_gen, by_mission = [], {}, {}
    for r in rows:
        if r.get("kind") == "generation_armed" and r.get("gen"):
            g = {"gen": r["gen"], "lane": r.get("lane"), "mission": r.get("mission"), "armed_at": float(r["ts"]),
                 "authority": int(r.get("authority") or 0), "lever": None, "mode": None, "worker": None,
                 "planner": 0, "plans": 0, "replans": 0, "judge": 0, "judges": 0, "verdicts": [], "cls": None,
                 "instruments": [], "why": None, "next_lever": None}
            gens.append(g)
            by_gen[r["gen"]] = g
            if g["mission"]:
                by_mission[g["mission"]] = g
    for r in rows:
        k = r.get("kind")
        if k == "evo_arm" and r.get("gen") in by_gen:
            by_gen[r["gen"]].update(lever=r.get("lever"), mode=r.get("mode"))
        elif k == "plan" and r.get("gen") in by_gen:
            g = by_gen[r["gen"]]
            g["planner"] += int(r.get("tokens") or 0)
            g["plans"] += 1
            g["replans"] += 1 if r.get("replan") else 0
        elif k == "judge":
            g = by_gen.get(checkpoint_gen(r.get("checkpoint")))
            if g:
                g["judge"] += int(r.get("tokens") or 0)
                g["judges"] += 1
                g["verdicts"].append(r.get("verdict"))
        elif k == "generation_closed" and r.get("mission") in by_mission:
            by_mission[r["mission"]]["worker"] = int(r.get("spend") or 0)
        elif k == "generation_settled" and r.get("gen") in by_gen and by_gen[r["gen"]]["worker"] is None:
            by_gen[r["gen"]]["worker"] = int(r.get("spend") or 0)
    # classify: an evo_decision is written right after the judge row of the checkpoint it classifies (autopilot.py:
    # JUDGE_* in design_before_park when the verdict is not AGREE, classify_progress' class after AGREE), so its
    # generation is the one named by the latest judge checkpoint on that lane. NOT the time window of the next arm: a
    # first version keyed it that way and agreed with lever_history on 32/80. evo_decision.lever is the NEXT lever.
    last_judged: dict = {}
    for r in rows:
        k = r.get("kind")
        if k in ("judge", "replan_resume"):
            cg = checkpoint_gen(r.get("checkpoint"))
            if cg:
                last_judged[r.get("lane")] = cg
        elif k == "evo_decision":
            g = by_gen.get(last_judged.get(r.get("lane")))
            if g and g["cls"] is None:
                g.update(cls=r.get("cls"), instruments=r.get("instruments") or [], why=r.get("why"),
                         next_lever=r.get("lever"))
    for g in gens:
        g["total"] = (g["worker"] or 0) + g["planner"] + g["judge"]
    return gens


def summarize(gl: list) -> dict:
    n = len(gl)
    cls = collections.Counter(g["cls"] or "UNCLASSIFIED" for g in gl)
    worker = sum(g["worker"] or 0 for g in gl)
    planner = sum(g["planner"] for g in gl)
    judge = sum(g["judge"] for g in gl)
    total = worker + planner + judge
    out = {"n": n, "small_sample": n < SMALL_N, "classes": dict(cls), "cost_M": round(total / 1e6, 1),
           "worker_M": round(worker / 1e6, 1), "planner_M": round(planner / 1e6, 1), "judge_M": round(judge / 1e6, 1),
           "coordination_share": round((planner + judge) / total, 3) if total else None,
           "plans_per_gen": round(sum(g["plans"] for g in gl) / n, 2) if n else None,
           "replans": sum(g["replans"] for g in gl), "unmeasured_worker": sum(1 for g in gl if g["worker"] is None)}
    for c in PRODUCT:
        k = cls.get(c, 0)
        out[f"{c.lower()}_rate"] = (round(k / n, 3) if n else None, wilson(k, n))
        out[f"M_per_{c.lower()}"] = round(total / 1e6 / k, 1) if k else None
    nonsci = [g for g in gl if g["cls"] in NOT_SCIENCE]
    out["not_science_gens"] = len(nonsci)
    out["not_science_cost_M"] = round(sum(g["total"] for g in nonsci) / 1e6, 1)
    out["instrument_fail_cost_M"] = round(sum(g["total"] for g in gl if g["cls"] == "INSTRUMENT_FAIL") / 1e6, 1)
    # repeats: consecutive generations of the same lever FAMILY with no product class between them
    rep_n, rep_cost, runs = 0, 0, collections.Counter()
    prev = None
    for g in gl:
        fam = lever_family(g["lever"])
        if fam and prev and fam == prev[0] and prev[1] not in PRODUCT and g["cls"] not in PRODUCT:
            rep_n += 1
            rep_cost += g["total"]
            runs[fam] += 1
        prev = (fam, g["cls"])
    out["repeat_no_product_gens"] = rep_n
    out["repeat_no_product_cost_M"] = round(rep_cost / 1e6, 1)
    out["top_repeated_families"] = runs.most_common(3)
    out["instruments"] = collections.Counter(i.split(" ", 1)[1][:60] if " " in i else i
                                             for g in gl if g["cls"] == "INSTRUMENT_FAIL"
                                             for i in g["instruments"]).most_common(4)
    return out


def autopsy(rows: list, recent: int = 20) -> dict:
    gens = generations(rows)
    lanes = collections.defaultdict(list)
    for g in gens:
        lanes[g["lane"]].append(g)
    res = {}
    for lane, gl in sorted(lanes.items()):
        classified = [g for g in gl if g["cls"]]
        res[lane] = {"all": summarize(classified), "recent": summarize(classified[-recent:]),
                     "earlier": summarize(classified[-2 * recent:-recent]),
                     "unclassified_gens": len(gl) - len(classified)}
    return {"lanes": res, "generations": len(gens), "recent_window": recent}


def _row(lane, w, s):
    return (f"{lane:9s} {w:7s} n={s['n']:3d}{'*' if s['small_sample'] else ' '} cost={s['cost_M']:7.1f}M "
            f"coord={s['coordination_share'] or 0:.2f} plans/g={s['plans_per_gen'] or 0:.2f} "
            f"CERT={s['classes'].get('CERT', 0):2d} MATCH={s['classes'].get('MATCH', 0):2d} "
            f"CAP={s['classes'].get('CAPABILITY', 0):2d} INFO={s['classes'].get('INFORMATION', 0):2d} "
            f"NONE={s['classes'].get('NONE', 0):2d} notSci={s['not_science_gens']:2d}({s['not_science_cost_M']}M) "
            f"M/CERT={s['M_per_cert']} rep={s['repeat_no_product_gens']}({s['repeat_no_product_cost_M']}M)")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("ledger")
    ap.add_argument("--recent", type=int, default=20)
    ap.add_argument("--json", default=None)
    a = ap.parse_args(argv)
    out = autopsy(load(a.ledger), a.recent)
    for lane, r in out["lanes"].items():
        for w in ("earlier", "recent", "all"):
            print(_row(lane, w, r[w]))
        print(f"{'':9s} instruments={r['recent']['instruments']} repeated={r['recent']['top_repeated_families']} "
              f"unclassified={r['unclassified_gens']}")
    print("* = n < %d: a small sample, not a trend" % SMALL_N)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
