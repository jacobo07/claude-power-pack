"""USIE command line: certify | capabilities | gate | discover | search | community | historical | retrieve | thread | enrich | plan | ledger.

  Consumer operations print one JSON object (status, degraded, reason, attempts, requests, cost_eur, plan, + candidates|evidence_ids):
  discover [--query Q]              X status URLs linked from Hacker News (candidates only)
  search --query Q [--platform P]   global keyword search: no certified free provider today, so it answers UNAVAILABLE, never a guess
  community --subreddit S [--query Q]   search inside one subreddit (candidates only)
  historical --subreddit S --after D --before D   archive window (candidates only)
  retrieve ID                       ID is a canonical id (reddit:post:1ya1a1g, x:post:20); fetches and stores the full record
  thread ID                         comment tree of a stored/known Reddit post id
  forum --forum HOST --query Q      search one Discourse forum (any niche community on Discourse; candidates only)
  forum_thread --forum HOST TOPIC_ID   read one Discourse topic (first page of posts) into the store
  enrich ID...                      store only, zero requests
  plan OP [--platform P]            show provider selection and why others were left out; makes no request
  ledger                            requests and EUR cost recorded so far
  status                            one-call operational state: certificates, store, ledger health, 10 GB cap (exit 1 if not operational)
  show ID...                        print stored records as inert untrusted-content blocks (store only, zero requests)
  bench                             derive the measured baseline and targets from the last `gate production-reality` run
  export udie|copy                  consumer exports (UDIE SignalItem JSON; aggregate author-free copy themes)
  queries --intent I --topic T [--lang en|es] [--place P]   intent-specific strategies (promoted first); no network
  flywheel run --cycle NAME [--intents a,b] [--topics FILE]   run one evaluated learning cycle live (rule must be committed first)
  flywheel report                   summary of the yield ledger
  Flags for network ops: --allow-degraded  --investigation NAME  --no-cache  --limit N

  certify [--provider ID] [--json] [--check]   run probes and save dated certs; --check only verifies certs exist and are fresh
  capabilities [--json]                         effective per-capability state (TTL aware) from saved certs
  gate [NAME]                                   no NAME: run the 25-gate checker; NAME: a single machine check
                                                (path-per-platform op-separation selection adversarial mutation docs-runtime production-reality microcommits)
Exit codes: 0 ok, 1 failed check, 2 usage, 3 blocked. Gates not built yet print `unknown command` (donegate reads it as UNKNOWN).
"""
from __future__ import annotations

import json
import subprocess
import sys

from . import certify as C
from . import donegate
from . import providers as P

# Platform -> (capability pairs that count as an authorised account-free path). Both discover AND acquire are needed.
PLATFORMS = {
    "reddit": {"acquire": [("arctic_shift", "search_subreddit"), ("arctic_shift", "retrieve_by_id")],
               "discover": [("arctic_shift", "search_subreddit")]},
    "x": {"acquire": [("fxtwitter", "retrieve_by_id")], "discover": [("hn_algolia_x_discovery", "discover_linked_posts")]},
    "forum": {"acquire": [("discourse", "forum_thread")], "discover": [("discourse", "forum_search")]},
}


def _states() -> dict:
    out = {}
    for pid in P.registry():
        cert = C.load(pid)
        out[pid] = {cap: C.effective_state(cert, cap) for cap in (cert or {}).get("capabilities", {})}
    return out


def cmd_certify(argv: list[str]) -> int:
    reg = P.registry()
    if "--check" in argv:
        missing = [pid for pid in reg if C.load(pid) is None]
        stale = [(pid, cap) for pid, caps in _states().items() for cap, (s, _) in caps.items() if s == C.UNKNOWN]
        print(f"certs: {len(reg) - len(missing)}/{len(reg)} present; missing={missing}; stale_or_unknown={stale}")
        return 0 if not missing and not stale else 1
    only = argv[argv.index("--provider") + 1] if "--provider" in argv else None
    if only and only not in reg:
        print(f"unknown provider {only!r}; known: {sorted(reg)}", file=sys.stderr)
        return 2
    summary = {}
    for pid, spec in reg.items():
        if only and pid != only:
            continue
        cert = C.certify_provider(spec)
        cert["repo_meta"] = P.repo_meta(spec)
        C.save(cert)
        summary[pid] = {cap: rec["state"] for cap, rec in cert["capabilities"].items()}
    if "--json" in argv:
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        for pid, caps in summary.items():
            print(f"{pid:34s} " + "  ".join(f"{c}={s}" for c, s in sorted(caps.items())))
    return 0


def cmd_compare(argv: list[str]) -> int:
    """Write vault/programs/usie/provider_comparison.json from saved certs (evidence-derived, no hand edits)."""
    reg = P.registry()
    rows, groups = [], C.independent_groups(list(reg), {i: s.upstream for i, s in reg.items()})
    for pid, spec in reg.items():
        cert = C.load(pid) or {}
        meta = cert.get("repo_meta", {})
        rows.append({"provider": pid, "kind": spec.kind, "upstream": spec.upstream, "terms_url": spec.terms_url,
                     "license": meta.get("license", spec.license), "pushed_at": meta.get("pushed_at"), "archived": meta.get("archived"),
                     "account_required": spec.account_required, "cost_eur_per_request": spec.cost_eur_per_request,
                     "capabilities": {c: {"state": r["state"], "at": r["at"], "reason": r["reason"]}
                                      for c, r in cert.get("capabilities", {}).items()}})
    st = _states()
    platforms = {}
    for plat, need in PLATFORMS.items():
        platforms[plat] = {role: [{"provider": p, "capability": c, "state": st.get(p, {}).get(c, (C.UNKNOWN, ""))[0]} for p, c in pairs]
                           for role, pairs in need.items()}
    out = {"generated": C._now().isoformat(timespec="seconds"), "independent_groups": groups, "platforms": platforms,
           "limits": {"x_global_search": "no certified free legitimate path; paid X API BLOCKED:payment-not-authorised",
                      "reddit_global_keyword": "Arctic Shift requires subreddit or author"}, "providers": rows}
    path = C.ROOT / "vault" / "programs" / "usie" / "provider_comparison.json"
    path.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {path.relative_to(C.ROOT)}: {len(rows)} providers, {len(groups)} independent upstream groups")
    return 0


def cmd_capabilities(argv: list[str]) -> int:
    st = _states()
    if not any(st.values()):
        print("no certificates yet: run `certify` first", file=sys.stderr)
        return 1
    if "--json" in argv:
        print(json.dumps({p: {c: {"state": s, "reason": r} for c, (s, r) in caps.items()} for p, caps in st.items()}, indent=2, sort_keys=True))
    else:
        for pid, caps in sorted(st.items()):
            for cap, (s, r) in sorted(caps.items()):
                print(f"{pid:34s} {cap:24s} {s:22s} {r[:80]}")
    return 0


def _path_per_platform() -> int:
    st = _states()
    ok = True
    for plat, need in PLATFORMS.items():
        verdict = {}
        for role in ("discover", "acquire"):
            verdict[role] = all(st.get(p, {}).get(c, (C.UNKNOWN, ""))[0] == C.VERIFIED for p, c in need[role])
        print(f"{plat}: discover={'VERIFIED' if verdict['discover'] else 'NOT-VERIFIED'} acquire={'VERIFIED' if verdict['acquire'] else 'NOT-VERIFIED'}")
        ok = ok and all(verdict.values())
    return 0 if ok else 1


def _microcommits() -> int:
    r = subprocess.run(["git", "log", "--format=%s", "-n", "400"], capture_output=True, text=True, cwd=donegate.ROOT)
    n = sum(1 for s in r.stdout.splitlines() if "(usie)" in s or s.startswith(("feat(usie)", "docs(usie)", "test(usie)", "fix(usie)")))
    print(f"usie micro-commits in recent history: {n}")
    return 0 if n >= 8 else 1


def cmd_gate(argv: list[str]) -> int:
    if not argv or argv[0].startswith("--"):
        return donegate.main(argv)
    name = argv[0]
    if name == "path-per-platform":
        return _path_per_platform()
    if name == "microcommits":
        return _microcommits()
    if name in ("adversarial", "mutation", "docs-runtime", "production-reality"):
        from . import reality
        return {"adversarial": reality.adversarial, "mutation": reality.mutation, "docs-runtime": reality.docs_runtime,
                "production-reality": lambda: reality.production()[0]}[name]()
    if name == "ratchet":
        from . import ratchet
        return ratchet.check()
    if name in ("op-separation", "selection"):
        from . import selfcheck
        return selfcheck.op_separation() if name == "op-separation" else selfcheck.selection()
    print(f"unknown command: gate {name} (not built yet)", file=sys.stderr)
    return 1


def _opt(argv: list[str], name: str, default=None):
    return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else default


def cmd_op(op: str, argv: list[str]) -> int:
    from . import router as R
    pos = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or not argv[i - 1].startswith("--") or argv[i - 1] in ("--allow-degraded", "--no-cache"))]
    args = {k: _opt(argv, "--" + k) for k in ("query", "subreddit", "after", "before", "limit", "forum") if _opt(argv, "--" + k)}
    if "limit" in args:
        args["limit"] = int(args["limit"])
    platform = _opt(argv, "--platform")
    if op == "forum_thread":
        if not pos:
            print("forum_thread needs --forum HOST and a numeric topic id", file=sys.stderr)
            return 2
        args["native_id"] = pos[0]
    if op in ("retrieve", "thread"):
        if not pos:
            print(f"{op} needs an id such as reddit:post:1ya1a1g", file=sys.stderr)
            return 2
        parts = pos[0].split(":")
        args["native_id"] = parts[-1]
        platform = platform or (parts[0] if len(parts) == 3 else None)
    if op == "enrich":
        args = {"ids": pos}
    kw = {"min_interval": float(_opt(argv, "--min-interval"))} if _opt(argv, "--min-interval") else {}
    res = R.run(op, args, platform=platform, allow_degraded="--allow-degraded" in argv,
                investigation=_opt(argv, "--investigation"), use_cache="--no-cache" not in argv, **kw)
    print(json.dumps(res, indent=2, sort_keys=True, default=str))
    return {"OK": 0, "DEGRADED": 0, "REFUSED": 2}.get(res["status"], 1)


def cmd_plan(argv: list[str]) -> int:
    from . import router as R
    if not argv or argv[0] not in R.CAPABILITY:
        print(f"plan OP [--platform P]; OP in {sorted(R.CAPABILITY)}", file=sys.stderr)
        return 2
    pl = R.select(argv[0], _opt(argv, "--platform"), allow_degraded="--allow-degraded" in argv)
    print(json.dumps({"op": pl.op, "capability": pl.capability, "chosen": pl.chosen, "rejected": pl.rejected}, indent=2, default=str))
    return 0 if pl.chosen else 1


DEFAULT_TOPICS = [
    {"id": "invoicing", "subreddit": "smallbusiness", "terms": ["invoice", "invoicing"]},
    {"id": "pricing", "subreddit": "Entrepreneur", "terms": ["pricing", "price"]},
    {"id": "budgeting", "subreddit": "personalfinance", "terms": ["budget", "budgeting"]},
    {"id": "contractors", "subreddit": "homeowners", "terms": ["contractor"]},
    {"id": "clients", "subreddit": "freelance", "terms": ["client", "clients"]},
    {"id": "bookkeeping", "subreddit": "accounting", "terms": ["bookkeeping", "books"]},
]


def cmd_queries(argv: list[str]) -> int:
    from . import queries as Q
    intent, topic = _opt(argv, "--intent"), _opt(argv, "--topic")
    if not intent or not topic:
        print(f"queries --intent I --topic T; intents: {sorted(Q.INTENTS)}", file=sys.stderr)
        return 2
    try:
        out = Q.generate(intent, topic, lang=_opt(argv, "--lang", "en"), place=_opt(argv, "--place"))
    except (KeyError, ValueError) as e:
        print(str(e), file=sys.stderr)
        return 2
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


def cmd_flywheel(argv: list[str]) -> int:
    from . import router as R
    from . import yieldlab as Y
    if argv[:1] == ["report"]:
        p = Y.ledger_path()
        rows = [json.loads(x) for x in p.read_text().splitlines()] if p.is_file() else []
        print(json.dumps({"trials": len(rows), "cycles": sorted({r["cycle"] for r in rows}), "items_seen": len(Y.seen_ids())}, indent=2))
        return 0
    if argv[:1] != ["run"] or not _opt(argv, "--cycle"):
        print("flywheel run --cycle NAME [--intents a,b] [--topics FILE.json] | flywheel report", file=sys.stderr)
        return 2
    topics = json.loads(open(_opt(argv, "--topics")).read()) if _opt(argv, "--topics") else DEFAULT_TOPICS
    intents = _opt(argv, "--intents", "problems,alternatives,frustrations").split(",")

    def rq(tp, intent, st):
        return R.run("community", {"subreddit": tp["subreddit"], "query": st["query"], "limit": 25}, investigation="flywheel:" + _opt(argv, "--cycle"), min_interval=float(_opt(argv, "--min-interval", "6")))
    try:
        rec = Y.run_cycle(topics, intents, rq, _opt(argv, "--cycle"))
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        return 3
    out = Y.FLY / f"cycle-{rec['cycle']}.json"
    out.write_text(json.dumps(rec, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(Y.ROOT)}: {rec['trials']} trials, {rec['requests']} requests, promoted={rec['promoted']}")
    return 0


def cmd_export(argv: list[str]) -> int:
    from . import demand as D
    from .store import Store
    target = argv[0] if argv else ""
    if target not in ("udie", "copy"):
        print("export udie --tenant T [--investigation NAME] | export copy [--investigation NAME]", file=sys.stderr)
        return 2
    st = Store()
    try:
        if target == "udie":
            if not _opt(argv, "--tenant"):
                print("export udie needs --tenant", file=sys.stderr)
                return 2
            out = D.export_udie(st, _opt(argv, "--tenant"), _opt(argv, "--investigation"))
        else:
            out = D.export_copy(st, _opt(argv, "--investigation"))
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    finally:
        st.close()
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0 if out["status"] == "OK" else 1


def cmd_ledger(argv: list[str]) -> int:
    from . import router as R
    print(json.dumps(R.ledger_summary(), indent=2, sort_keys=True))
    return 0


def cmd_status(argv: list[str]) -> int:
    from . import reality
    st = reality.status()
    print(json.dumps(st, indent=2, sort_keys=True, default=str))
    return 0 if st["operational"] else 1


def cmd_show(argv: list[str]) -> int:
    from .store import Store
    st = Store()
    try:
        for i in argv:
            print(st.for_prompt(i) if st.get(i) else f"not in store: {i}")
    finally:
        st.close()
    return 0 if argv else 2


def cmd_bench(argv: list[str]) -> int:
    from . import reality
    return reality.bench()


def cmd_help(argv: list[str]) -> int:
    print(__doc__)
    return 0


COMMANDS = ["discover", "search", "community", "historical", "retrieve", "thread", "forum", "forum_thread", "enrich", "plan", "ledger", "queries",
            "flywheel", "export", "certify", "capabilities", "compare", "gate", "status", "bench", "help", "show"]


def main(argv: list[str]) -> int:
    if argv and argv[0] in ("--help", "-h"):
        argv = ["help"]
    if not argv:
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "export":
        return cmd_export(rest)
    if cmd in ("discover", "search", "community", "historical", "retrieve", "thread", "forum", "forum_thread", "enrich"):
        return cmd_op(cmd, rest)
    fn = {"queries": cmd_queries, "flywheel": cmd_flywheel, "plan": cmd_plan, "ledger": cmd_ledger, "certify": cmd_certify, "capabilities": cmd_capabilities, "compare": cmd_compare, "gate": cmd_gate, "status": cmd_status, "bench": cmd_bench, "show": cmd_show, "help": cmd_help}.get(cmd)
    if fn is None:
        print(f"unknown command: {cmd}", file=sys.stderr)
        return 2
    return fn(rest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
