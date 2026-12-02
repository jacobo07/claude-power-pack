"""Yield measurement and the evaluated learning cycle (contract s12, s15).

Yield is relevant, novel, traceable, author-distinct evidence per request, with fractional credit when several strategies find
the same item (so order of execution cannot decide a winner). A strategy is promoted only by the rule in
vault/programs/usie/flywheel/RULE.json, which must be committed and unmodified before the cycle runs; confirmation is on topics
held out of strategy selection. The ledger (yield.jsonl) keeps every trial, so reuse and novelty are measured against history.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import time
from pathlib import Path

from . import http as H
from . import queries as Q

ROOT = Path(__file__).resolve().parents[2]
FLY = ROOT / "vault" / "programs" / "usie" / "flywheel"
RULE = FLY / "RULE.json"


def ledger_path() -> Path:
    return H.data_dir() / "yield.jsonl"


def seen_ids() -> set:
    p = ledger_path()
    out: set = set()
    if p.is_file():
        for line in p.read_text(errors="replace").splitlines():
            try:
                out.update(json.loads(line).get("item_ids", []))
            except ValueError:
                continue
    return out


def score_trials(trials: list[dict], seen_before: set) -> list[dict]:
    """trials: {topic, intent, strategy, query, requests, status, candidates:[{evidence_id, snippet, author_hash, traceable}]} -> same + yield fields.
    Fractional credit: an item counts 1/k for each of the k strategies (same topic+intent) that returned it."""
    holders: dict = {}
    for t in trials:
        for ev in {c["evidence_id"] for c in t["candidates"]}:
            holders.setdefault((t["topic"], t["intent"], ev), set()).add(t["strategy"])
    out = []
    for t in trials:
        topic_terms = t["terms"]
        credit, rel_items, authors = 0.0, [], set()
        for c in t["candidates"]:
            if c["evidence_id"] in seen_before or not c.get("traceable") or c["evidence_id"] in rel_items:
                continue
            if not Q.relevant(t["intent"], topic_terms, c["snippet"]):
                continue
            ah = c.get("author_hash") or c["evidence_id"]
            if ah in authors:
                continue
            authors.add(ah)
            rel_items.append(c["evidence_id"])
            credit += 1.0 / len(holders[(t["topic"], t["intent"], c["evidence_id"])])
        reqs = max(t["requests"], 1)
        out.append({**t, "n_returned": len(t["candidates"]), "n_credited": len(rel_items), "credit": round(credit, 4),
                    "yield": round(credit / reqs, 4) if t["status"] in ("OK", "DEGRADED") else 0.0, "item_ids": rel_items})
    return out


def split_topics(topic_ids: list[str], n_heldout: int = 3) -> tuple[list[str], list[str]]:
    ranked = sorted(topic_ids, key=lambda t: hashlib.sha256(t.encode()).hexdigest())
    held = ranked[:n_heldout]
    return [t for t in topic_ids if t not in held], held


def decide(scored: list[dict], train: list[str], held: list[str], rule: dict) -> dict:
    """Apply the committed rule. Pure: same inputs, same decision."""
    out: dict = {}
    for intent in sorted({s["intent"] for s in scored}):
        rows = [s for s in scored if s["intent"] == intent]
        relevant_total = sum(r["n_credited"] for r in rows)

        def mean(sel):
            v = [r["yield"] for r in sel]
            return sum(v) / len(v) if v else 0.0
        tr, he = [r for r in rows if r["topic"] in train], [r for r in rows if r["topic"] in held]
        base_tr, base_he = mean(tr), mean(he)
        res = {"relevant_items": relevant_total, "train_mean": round(base_tr, 4), "heldout_mean": round(base_he, 4), "strategies": {}, "promoted": []}
        for sid in sorted({r["strategy"] for r in rows}):
            s_tr = [r for r in tr if r["strategy"] == sid]
            s_he = [r for r in he if r["strategy"] == sid]
            m_tr, m_he = mean(s_tr), mean(s_he)
            enough = len(s_tr) >= rule["min_trials_per_strategy_train"] and len(s_he) >= rule["min_trials_per_strategy_heldout"]
            if relevant_total < 5 or not enough:
                verdict = "INCONCLUSIVE"
            elif m_tr >= 1.25 * base_tr and m_he >= 1.00 * base_he and base_he > 0:
                verdict = "PROMOTE"
                res["promoted"].append(sid)
            else:
                verdict = "KEEP_DEFAULT"
            res["strategies"][sid] = {"train_mean": round(m_tr, 4), "heldout_mean": round(m_he, 4), "trials": [len(s_tr), len(s_he)], "verdict": verdict}
        out[intent] = res
    return out


def rule_committed() -> tuple[bool, str]:
    """The rule file must be tracked and unmodified, so it provably predates the result."""
    rel = str(RULE.relative_to(ROOT))
    log = subprocess.run(["git", "log", "-1", "--format=%H %cI", "--", rel], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", rel], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    if not log:
        return False, "RULE.json is not committed"
    if dirty:
        return False, "RULE.json has uncommitted changes"
    return True, log


def append_ledger(scored: list[dict], cycle: str) -> None:
    with open(ledger_path(), "a", encoding="utf-8") as f:
        for s in scored:
            f.write(json.dumps({**{k: v for k, v in s.items() if k != "candidates"}, "cycle": cycle, "ts": time.time()}, sort_keys=True) + "\n")


def run_cycle(topics: list[dict], intents: list[str], run_query, cycle: str, *, rule: dict | None = None, require_committed_rule: bool = True) -> dict:
    """topics: [{id, subreddit, terms:[...]}]. run_query(topic, intent, strategy_dict) -> router result. Returns the cycle record."""
    rule = rule or json.loads(RULE.read_text(encoding="utf-8"))
    ok, why = rule_committed() if require_committed_rule else (True, "not required (test)")
    if not ok:
        raise RuntimeError(f"refusing to run: {why}")
    train, held = split_topics([t["id"] for t in topics])
    seen = seen_ids()
    # Resumable: every finished trial is checkpointed, so a killed cycle re-run under the same name asks the network only
    # for the trials it had not finished (no re-spend, no duplicated trial). The checkpoint is dropped once the cycle is scored.
    ckpt = H.data_dir() / f"cycle-{cycle}.partial.jsonl"
    done: dict = {}
    if ckpt.is_file():
        for line in ckpt.read_text(errors="replace").splitlines():
            try:
                t = json.loads(line)
                done[(t["topic"], t["intent"], t["strategy"], t["query"])] = t
            except (ValueError, KeyError):
                continue   # a torn last line from the crash is simply a trial to redo
    trials = []
    for tp in topics:
        for intent in intents:
            for st in Q.generate(intent, tp["terms"][0]):
                key = (tp["id"], intent, st["strategy"], st["query"])
                if key in done:
                    trials.append(done[key])
                    continue
                res = run_query(tp, intent, st)
                t = {"topic": tp["id"], "terms": tp["terms"], "intent": intent, "strategy": st["strategy"], "query": st["query"],
                     "requests": res.get("requests", 0), "status": res.get("status"), "candidates": res.get("candidates", [])}
                with open(ckpt, "a", encoding="utf-8") as f:
                    f.write(json.dumps(t, sort_keys=True, default=str) + "\n")
                trials.append(t)
    scored = score_trials(trials, seen)
    append_ledger(scored, cycle)
    ckpt.unlink(missing_ok=True)
    decision = decide(scored, train, held, rule)
    return {"cycle": cycle, "rule_sha256": hashlib.sha256(RULE.read_bytes()).hexdigest() if RULE.is_file() else None, "rule_commit": why,
            "train": train, "heldout": held, "trials": len(scored), "requests": sum(s["requests"] for s in scored),
            "decision": decision, "promoted": {i: d["promoted"] for i, d in decision.items() if d["promoted"]},
            "scored": [{k: v for k, v in s.items() if k not in ("candidates",)} for s in scored],
            "samples": [{"strategy": s["strategy"], "intent": s["intent"], "topic": s["topic"], "snippets": [c["snippet"] for c in s["candidates"][:3]]}
                        for s in scored]}
