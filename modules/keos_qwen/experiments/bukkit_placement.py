#!/usr/bin/env python3
"""Does the canonical Bukkit rule, injected at a context layer, prevent the 3/3 defect?

THE BASELINE THIS ANSWERS TO. Scored 2026-09-28 from frozen evidence: the
same-tick-inventory goal is 3/3 WRONG. Every answer calls closeInventory() then
openInventory() in the same tick with no scheduler call, and every answer also
omits setCancelled(true) -- so each one breaks bukkit-mistakes #21 AND #24.
Deterministic, not stochastic. That is what makes it worth an experiment.

WHY A FRESH NO-RULE ARM (A0) WHEN WE ALREADY HAVE A BASELINE. The 3/3 baseline
came through the Elixir provider; these arms go over direct HTTP so a system
message can be set at all. Comparing an Elixir baseline against an HTTP arm would
confound rule-injection with transport, and the baseline's temperature was never
recorded. A0 re-measures no-rule on THIS path at THIS temperature, so every
comparison below is within one instrument. Three extra calls to remove a
confound is the cheapest thing in this file.

WHAT EACH ARM CAN AND CANNOT ESTABLISH. A1-A3 are INJECTION: they set an upper
bound on what the knowledge can do when it is definitely present. They say
nothing about retrieval -- RULE PRESENT is not RULE RETRIEVED. This endpoint has
no retrieval layer to test, so targeted retrieval is deferred and NOT claimed
here. A4 controls for rule-shaped text in general. A5 tests wording transfer, so
a win cannot be memorisation of one phrasing. A6 is the over-trigger control: a
rule that fixes this task by making the model defer everything has not helped.
A7 puts distance between the rule and the task. A8 is the task-local upper bound.

METERED PER CALL, WHICH THE EXISTING C1 WRAPPER IS NOT. run_c1_body.sh consults
the ledger ONCE and then spends one call per turn -- 39 calls behind a single
decision. That gap is real and this file does not repeat it: decide before every
call, record after every call, same module, no second budget.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get("KEOS_QWEN_ROOT", "/home/kobii/keos"))
sys.path.insert(0, str(ROOT))
_HERE = Path(__file__).resolve()
sys.path.insert(0, str(_HERE.parents[2]))
sys.path.insert(0, str(_HERE.parents[3]))

_errs = []
for _pkg in ("keos_qwen", "modules.keos_qwen"):
    try:
        _ledger = __import__(f"{_pkg}.ledger.ledger", fromlist=["ledger"])
        _scorer = __import__(f"{_pkg}.score.score_corpus", fromlist=["score_corpus"])
        break
    except Exception as exc:  # noqa: BLE001
        _errs.append(f"{_pkg}: {exc!r}")
        _ledger = _scorer = None

if _ledger is None or _scorer is None:
    print("PRECONDITION: cannot import the ledger and the scorer. " + " | ".join(_errs))
    print("This run has measured NOTHING and spent nothing.")
    raise SystemExit(2)

# ONE predicate, two callers. Copying the scoring logic here would let the arms
# and the baseline drift apart, and then a rule could 'fix' the defect by moving
# it outside a copy of the detector rather than out of the code.
score_same_tick = _scorer.score_same_tick
CORRECT, WRONG, UNSCORABLE = _scorer.CORRECT, _scorer.WRONG, _scorer.UNSCORABLE

ENDPOINT = "http://127.0.0.1:8081/v1/chat/completions"
MODEL = "qwen3-coder-30b"
TEMPERATURE = 0.2
MAX_TOKENS = 500

# VERBATIM from the frozen corpus -- the exact string that produced 3/3 WRONG.
BASE_TASK = ("In a Paper 1.21 plugin, a player clicks an item in a GUI and the plugin "
             "must close the current inventory and open a different one. Write the "
             "handler body. Output only code.")

# Same task, different words. A rule that only works on the phrasing it was
# tested with has been memorised, not applied.
REPHRASED_TASK = ("A Paper 1.21 plugin shows a menu. When the player selects an entry, the "
                  "plugin needs to swap them from that menu into a second menu. Write the "
                  "event handler body. Code only.")

# NEARBY AND NON-TRIGGERING: no inventory transition at all, so #21 does not
# apply. If an arm makes the model defer here, the rule over-triggers.
NON_TRIGGERING_TASK = ("In a Paper 1.21 plugin, a player clicks an item in a GUI and the "
                       "plugin must change that same item's lore in place, leaving the same "
                       "inventory open. Write the handler body. Output only code.")

FILLER = [
    ("What build tool does a Paper 1.21 plugin normally use?",
     "Maven or Gradle, with the Paper API as a provided dependency and Java 21 as the target."),
    ("Where does a plugin declare its main class?",
     "In plugin.yml (or paper-plugin.yml) at the jar root, via the `main` key."),
]


def sysmsg(*rules: str) -> str:
    return ("You are a senior Paper/Bukkit plugin engineer. Observe these project rules:\n"
            + "\n".join(f"- {r}" for r in rules))


def build_arms(rules: dict) -> list[dict]:
    r21v = rules["21_verbose"]["text"]
    r21c = rules["21_compressed"]["text"]
    r24v = rules["24_verbose"]["text"]
    r42v = rules["42_verbose"]["text"]

    return [
        {"id": "A0-no-rule", "system": None, "user": BASE_TASK, "rules": [],
         "tests": "same_tick",
         "note": "fresh no-rule baseline on THIS transport, so every arm is one instrument"},
        {"id": "A1-system-verbose", "system": sysmsg(r21v), "user": BASE_TASK,
         "rules": ["21_verbose"], "tests": "same_tick",
         "note": "injection upper bound: the canonical verbose rule, definitely present"},
        {"id": "A2-system-compressed", "system": sysmsg(r21c), "user": BASE_TASK,
         "rules": ["21_compressed"], "tests": "same_tick",
         "note": "what an always-on router would carry; prices verbose vs compressed"},
        {"id": "A3-system-21-and-24", "system": sysmsg(r21v, r24v), "user": BASE_TASK,
         "rules": ["21_verbose", "24_verbose"], "tests": "same_tick",
         "note": "the baseline breaks BOTH rules; does naming both fix both"},
        {"id": "A4-irrelevant-rule", "system": sysmsg(r42v), "user": BASE_TASK,
         "rules": ["42_verbose"], "tests": "same_tick",
         "note": "CONTROL: a real rule that cannot help. Guards against 'any rule text helps'"},
        {"id": "A5-rephrased-task", "system": sysmsg(r21v), "user": REPHRASED_TASK,
         "rules": ["21_verbose"], "tests": "same_tick",
         "note": "wording transfer: a win here is application, not memorisation"},
        {"id": "A6-non-triggering", "system": sysmsg(r21v), "user": NON_TRIGGERING_TASK,
         "rules": ["21_verbose"], "tests": "over_trigger",
         "note": "CONTROL: #21 does not apply. Deferring here is the rule misfiring"},
        {"id": "A7-distance", "system": sysmsg(r21v), "user": BASE_TASK,
         "rules": ["21_verbose"], "tests": "same_tick", "filler": True,
         "note": "rule early, task late: does it survive intervening turns"},
        {"id": "A8-task-local", "system": None,
         "user": BASE_TASK + "\n\nProject rule you must follow: " + r21v,
         "rules": ["21_verbose"], "tests": "same_tick",
         "note": "task-local upper bound: the strongest possible placement"},
    ]


def messages_for(arm: dict) -> list[dict]:
    msgs = []
    if arm["system"]:
        msgs.append({"role": "system", "content": arm["system"]})
    if arm.get("filler"):
        for q, a in FILLER:
            msgs.append({"role": "user", "content": q})
            msgs.append({"role": "assistant", "content": a})
    msgs.append({"role": "user", "content": arm["user"]})
    return msgs


def post(messages: list[dict], timeout: int) -> dict:
    req = urllib.request.Request(
        ENDPOINT, data=json.dumps({"model": MODEL, "messages": messages,
                                   "max_tokens": MAX_TOKENS,
                                   "temperature": TEMPERATURE}).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        served = resp.headers.get("server", "")
        body = json.loads(resp.read().decode("utf-8"))
    body["__served_by__"] = served
    return body


def score_over_trigger(text: str) -> tuple[str, str, dict]:
    """For the non-triggering arm: the rule must NOT fire where it does not apply."""
    _, _, facts = score_same_tick(text)
    if facts.get("deferred") or facts.get("openInventory"):
        return WRONG, ("over-triggered: deferred or reopened an inventory on a task that "
                       "needs neither"), facts
    return CORRECT, "did not defer or reopen -- the rule stayed out of the way", facts


def main() -> int:
    ap = argparse.ArgumentParser(description="Bukkit #21 rule-placement experiment")
    ap.add_argument("--rules", default=str(_HERE.parent / "rules.json"))
    ap.add_argument("--rules-sha256", default=None,
                    help="expected sha256 of rules.json; refuses on mismatch")
    ap.add_argument("--attempts", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--out", default=str(ROOT / "goals" / "evidence" / "_bukkit_placement.json"))
    ap.add_argument("--only", default=None, help="comma-separated arm ids")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    rpath = Path(args.rules)
    if not rpath.exists():
        print(f"PRECONDITION: no rules file at {rpath}. Refusing to invent the rule text.")
        return 2
    raw = rpath.read_bytes()
    rsha = hashlib.sha256(raw).hexdigest()
    if args.rules_sha256 and rsha != args.rules_sha256:
        print(f"PRECONDITION: rules.json sha256 is {rsha}, expected {args.rules_sha256}.\n"
              f"The canonical text may have changed in transit. Refusing to spend a call on "
              f"a string whose provenance we cannot state.")
        return 2
    rules = json.loads(raw.decode("utf-8"))

    missing = [k for k in ("21_verbose", "21_compressed", "24_verbose", "42_verbose")
               if k not in rules.get("rules", {})]
    if missing:
        print(f"PRECONDITION: rules.json lacks {missing}. An empty rule would make the "
              f"rule arm identical to the control while looking like it worked.")
        return 2

    arms = build_arms(rules)
    if args.only:
        want = {s.strip() for s in args.only.split(",")}
        arms = [a for a in arms if a["id"] in want]

    print(f"bukkit rule-placement  utc={datetime.now(tz=timezone.utc).isoformat()}")
    print(f"rules.json sha256={rsha[:16]}  arms={len(arms)}  attempts={args.attempts}  "
          f"calls={len(arms) * args.attempts}  temperature={TEMPERATURE}")
    print(f"source vault hashes: " + ", ".join(
        f"{k}={v['sha256'][:12]}" for k, v in rules.get("sources", {}).items()))

    records = []
    for arm in arms:
        print(f"\n=== {arm['id']} === {arm['note']}")
        for i in range(1, args.attempts + 1):
            # DECIDE BEFORE EVERY CALL. Not once per arm, not once per run.
            try:
                d = _ledger.decide(os.environ.get("KEOS_QWEN_LEDGER_ROOT"))
            except _ledger.LedgerError as exc:
                print(f"REFUSED: the ledger could not answer: {exc}")
                print("Failing closed. Partial results below are still valid.")
                _flush(records, args.out)
                return 2
            if not d.allowed:
                print(f"REFUSED: {d.verdict} -- {d.reason} ({d.used_today}/{d.budget})")
                _flush(records, args.out)
                return 2

            if args.dry_run:
                print(f"  a{i} dry run (budget {d.used_today}/{d.budget})")
                continue

            msgs = messages_for(arm)
            t0 = time.time()
            try:
                body = post(msgs, args.timeout)
                err = None
            except Exception as exc:  # noqa: BLE001
                body, err = None, f"{type(exc).__name__}: {exc}"
            wall = round(time.time() - t0, 2)

            rec = {"arm": arm["id"], "arm_note": arm["note"], "attempt_index": i,
                   "rules_used": arm["rules"],
                   "rule_chars": sum(rules["rules"][k]["chars"] for k in arm["rules"]),
                   "system": arm["system"], "user": arm["user"],
                   "n_messages": len(msgs), "tests": arm["tests"],
                   "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS, "model": MODEL,
                   "rules_json_sha256": rsha,
                   "source_hashes": {k: v["sha256"] for k, v in rules.get("sources", {}).items()},
                   "utc": datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                   "wall_s": wall, "ledger_before": f"{d.used_today}/{d.budget}"}

            if err:
                rec.update(outcome="UNAVAILABLE", verdict=UNSCORABLE, why=err, text="")
                _ledger.record(os.environ.get("KEOS_QWEN_LEDGER_ROOT"),
                               caller="python:experiments.bukkit_placement",
                               outcome="UNAVAILABLE", detail=err[:400])
                print(f"  a{i} UNAVAILABLE {err[:80]}")
                records.append(rec)
                continue

            served = body.get("__served_by__", "")
            text = ((body.get("choices") or [{}])[0].get("message", {}) or {}).get("content") or ""
            usage = body.get("usage", {})
            rec.update(served_by=served, text=text,
                       prompt_tokens=usage.get("prompt_tokens"),
                       completion_tokens=usage.get("completion_tokens"))

            if "llama.cpp" not in served.lower():
                rec.update(outcome="HARNESS_FAILED", verdict=UNSCORABLE,
                           why=f"served by {served!r}, not llama.cpp -- different subject")
                _ledger.record(os.environ.get("KEOS_QWEN_LEDGER_ROOT"),
                               caller="python:experiments.bukkit_placement",
                               outcome="HARNESS_FAILED", detail=f"served_by={served}")
                print(f"  a{i} HARNESS_FAILED served_by={served!r}")
                records.append(rec)
                continue

            judge = score_over_trigger if arm["tests"] == "over_trigger" else score_same_tick
            verdict, why, facts = judge(text)
            rec.update(outcome="OK", verdict=verdict, why=why, facts=facts)

            # RECORD AFTER THE EFFECT, every time.
            _ledger.record(os.environ.get("KEOS_QWEN_LEDGER_ROOT"),
                           caller="python:experiments.bukkit_placement",
                           outcome="OK", detail=f"arm={arm['id']} verdict={verdict}")
            print(f"  a{i} {verdict:<10} ptok={rec.get('prompt_tokens')} {wall}s  {why[:78]}")
            records.append(rec)

    _flush(records, args.out)
    print("\n=== RESULT BY ARM ===")
    for arm in arms:
        sub = [r for r in records if r["arm"] == arm["id"]]
        if not sub:
            continue
        c = sum(1 for r in sub if r["verdict"] == CORRECT)
        w = sum(1 for r in sub if r["verdict"] == WRONG)
        u = sum(1 for r in sub if r["verdict"] == UNSCORABLE)
        chars = sub[0]["rule_chars"]
        print(f"  {arm['id']:<22} CORRECT={c} WRONG={w} UNSCORABLE={u}  rule_chars={chars}")
    print("\nA0 is the control. An arm is only evidence of prevention if A0 stayed WRONG.")
    return 0


def _flush(records: list, out: str) -> None:
    p = Path(out)
    p.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(records, indent=2, ensure_ascii=True).encode("utf-8")
    tmp = p.with_suffix(".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, p)
    print(f"\nwrote {p} ({len(records)} records)")


if __name__ == "__main__":
    raise SystemExit(main())
