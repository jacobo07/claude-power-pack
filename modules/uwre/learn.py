"""UWRE Phase 7 accumulated intelligence: a knowledge file of lessons, each promoted or REJECTED by a rule fixed before any result.

`learning_rule.json` is hashed when pre-registered; `check_rule_unchanged` refuses a cycle if the file moved (no edit after seeing results).
A lesson is only advised when it is PROMOTED and the case class matches. A rejected lesson stays in the file as rejected.
"""
import hashlib
import json
from pathlib import Path


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_rule_unchanged(rule_path, expected_prefix):
    h = sha256(rule_path)
    if not h.startswith(expected_prefix):
        raise ValueError("learning_rule.json changed after registration: %s does not start with %s" % (h[:12], expected_prefix))
    return h


def evaluate_training(rule, cases):
    """cases: list of arm metrics from the HEAL arm of each training case. Returns (promote, per-condition detail)."""
    detail = []
    ok = True
    for c in cases:
        ub, ua = c["unmatched_before"], c["unmatched_after"]
        gain = (ub - ua) / ub if ub else 0.0
        conds = {"fails": c["verdict_after"] == "FAIL", "gain<=10%": gain <= 0.10, "rounds>=2": c["rounds"] >= 2}
        ok = ok and all(conds.values())
        detail.append({"case": c["case"], "gain": round(gain, 4), "rounds": c["rounds"], "verdict_after": c["verdict_after"], **conds})
    return ok, detail


def evaluate_h1(heal, skip):
    ub = heal["unmatched_before"]
    return {"same_verdict": heal["verdict_after"] == skip["verdict_after"],
            "delta_ok": (skip["unmatched_after"] - heal["unmatched_after"]) <= 0.10 * ub,
            "fewer_rounds": skip["rounds"] < heal["rounds"]}


def evaluate_h2(heal, class_fires):
    order = {"PASS": 0, "FAIL": 1}
    return {"lesson_not_fired": not class_fires,
            "heal_ran": heal["rounds"] >= 1 or heal["verdict_before"] == "PASS",
            "not_worse": order.get(heal["verdict_after"], 9) <= order.get(heal["verdict_before"], 9)}


def lesson_applies(rule, geometry_only):
    return bool(geometry_only)


def advise(knowledge, geometry_only):
    """Advice for a new case: only promoted lessons whose class matches; rejected lessons never advise."""
    out = []
    for l in knowledge.get("lessons", []):
        if l.get("status") == "PROMOTED" and lesson_applies(l, geometry_only):
            out.append({"lesson": l["rule_id"], "action": "skip_heal"})
    return out


def record(knowledge_path, rule, status, evidence):
    p = Path(knowledge_path)
    k = json.loads(p.read_text()) if p.exists() else {"lessons": []}
    k["lessons"] = [l for l in k["lessons"] if l["rule_id"] != rule["rule_id"]]
    k["lessons"].append({"rule_id": rule["rule_id"], "lesson": rule["lesson"], "status": status, "evidence": evidence,
                         "rule_sha256": sha256(p.parent / "learning_rule.json")})
    p.write_text(json.dumps(k, indent=1), encoding="utf-8")
    return k
