"""Query intelligence and flywheel (Phase 6): yield is relevance x novelty x traceability per cost, never volume; the rule is applied as committed."""
import json

import pytest

from modules.usie import queries as Q
from modules.usie import yieldlab as Y
from .test_store_common import _data  # noqa: F401


def cand(i, text, author="a", traceable=True):
    return {"evidence_id": f"reddit:post:{i}", "snippet": text, "author_hash": author + str(i), "traceable": traceable}


def trial(strategy, cands, topic="t1", intent="problems", requests=1, status="OK"):
    return {"topic": topic, "terms": ["invoice"], "intent": intent, "strategy": strategy, "query": strategy, "requests": requests,
            "status": status, "candidates": cands}


def test_volume_does_not_beat_relevance():
    noisy = trial("p1", [cand(i, "totally unrelated chatter") for i in range(25)])
    sharp = trial("p2", [cand(100, "invoice problem again"), cand(101, "invoice issue with tax")])
    s = {r["strategy"]: r for r in Y.score_trials([noisy, sharp], set())}
    assert s["p1"]["n_returned"] == 25 and s["p1"]["yield"] == 0.0 and s["p2"]["yield"] == 2.0


def test_relevance_needs_topic_and_intent_cue():
    assert Q.relevant("problems", ["invoice"], "my invoice problem") is True
    assert Q.relevant("problems", ["invoice"], "invoice templates") is False        # topic but wrong register
    assert Q.relevant("problems", ["invoice"], "a problem with taxes") is False     # register but wrong topic


def test_novelty_traceability_and_author_diversity():
    rows = Y.score_trials([trial("p1", [cand(1, "invoice problem"), cand(2, "invoice problem", traceable=False),
                                         {"evidence_id": "reddit:post:3", "snippet": "invoice issue", "author_hash": "same", "traceable": True},
                                         {"evidence_id": "reddit:post:4", "snippet": "invoice issue", "author_hash": "same", "traceable": True}])],
                          seen_before={"reddit:post:1"})
    assert rows[0]["n_credited"] == 1 and rows[0]["item_ids"] == ["reddit:post:3"]  # 1 seen, 2 untraceable, 4 same author as 3


def test_fractional_credit_makes_order_irrelevant():
    a = trial("p1", [cand(1, "invoice problem")])
    b = trial("p2", [cand(1, "invoice problem")])
    fwd = {r["strategy"]: r["credit"] for r in Y.score_trials([a, b], set())}
    rev = {r["strategy"]: r["credit"] for r in Y.score_trials([b, a], set())}
    assert fwd == rev == {"p1": 0.5, "p2": 0.5}


def test_failed_query_scores_zero_even_with_stale_candidates():
    assert Y.score_trials([trial("p1", [cand(1, "invoice problem")], status="UNAVAILABLE")], set())[0]["yield"] == 0.0


def test_split_is_deterministic_and_holds_out_three():
    ids = [f"topic{i}" for i in range(6)]
    t1, h1 = Y.split_topics(ids)
    t2, h2 = Y.split_topics(list(reversed(ids)))
    assert sorted(h1) == sorted(h2) and len(h1) == 3 and not set(t1) & set(h1)


RULE = json.loads(Y.RULE.read_text())


def _scored(strategy_yields):
    rows = []
    for sid, (tr, he) in strategy_yields.items():
        for topic, y in [("tr1", tr), ("tr2", tr), ("tr3", tr), ("he1", he), ("he2", he), ("he3", he)]:
            rows.append({"topic": topic, "intent": "problems", "strategy": sid, "yield": y, "n_credited": 2})
    return rows


def test_promote_requires_train_win_and_heldout_confirmation():
    train, held = ["tr1", "tr2", "tr3"], ["he1", "he2", "he3"]
    d = Y.decide(_scored({"p1": (2.0, 2.0), "p2": (0.5, 0.5), "p3": (0.5, 0.5)}), train, held, RULE)["problems"]
    assert d["promoted"] == ["p1"]
    overfit = Y.decide(_scored({"p1": (2.0, 0.1), "p2": (0.5, 1.0), "p3": (0.5, 1.0)}), train, held, RULE)["problems"]
    assert overfit["promoted"] == [] and overfit["strategies"]["p1"]["verdict"] == "KEEP_DEFAULT"   # wins train, fails held-out


def test_no_data_is_inconclusive_not_promotion():
    rows = _scored({"p1": (0.0, 0.0), "p2": (0.0, 0.0), "p3": (0.0, 0.0)})
    for r in rows:
        r["n_credited"] = 0
    d = Y.decide(rows, ["tr1", "tr2", "tr3"], ["he1", "he2", "he3"], RULE)["problems"]
    assert d["promoted"] == [] and {v["verdict"] for v in d["strategies"].values()} == {"INCONCLUSIVE"}


def test_cycle_refuses_when_rule_is_not_committed(monkeypatch):
    monkeypatch.setattr(Y, "rule_committed", lambda: (False, "RULE.json has uncommitted changes"))
    with pytest.raises(RuntimeError, match="refusing to run"):
        Y.run_cycle([{"id": "t", "subreddit": "x", "terms": ["invoice"]}], ["problems"], lambda *a: {}, "c")


def test_cycle_writes_ledger_and_promotion_changes_future_queries(tmp_path):
    topics = [{"id": f"t{i}", "subreddit": "s", "terms": ["invoice"]} for i in range(6)]

    def rq(tp, intent, st):
        good = st["strategy"] == "p2"
        return {"requests": 1, "status": "OK", "candidates": [cand(f"{tp['id']}{st['strategy']}{k}", "invoice problem", author=f"{tp['id']}{k}") for k in range(3 if good else 1)]}
    rec = Y.run_cycle(topics, ["problems"], rq, "test-cycle", require_committed_rule=False)
    assert rec["promoted"] == {"problems": ["p2"]} and rec["trials"] == 18
    assert Y.ledger_path().is_file() and len(Y.seen_ids()) > 0
    assert Q.generate("problems", "invoice", promo=rec["promoted"])[0]["strategy"] == "p2"      # learned order is used
    assert Q.generate("problems", "invoice", promo={})[0]["strategy"] == "p1"


def test_generate_refuses_geography_without_place_and_covers_all_intents():
    with pytest.raises(ValueError):
        Q.generate("geography", "invoice")
    assert len(Q.INTENTS) == 14 and all(Q.generate(i, "x", place="Spain") for i in Q.INTENTS)
    assert Q.generate("problems", "factura", lang="es")[0]["query"] == "problema con factura"
