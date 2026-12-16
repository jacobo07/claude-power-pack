#!/usr/bin/env python3
"""UWSRE phase 7 CLI. cbom: CycloneDX CBOM of a repo. probe: TLS key-exchange group of an Owner domain or localhost.
agility-check: crash-injection matrix over the migration. Spec: commands/pq-readiness.md"""
import argparse
import json
import os
import sys
import tempfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ROOT)
from modules.pqc import agility, cbom, tls_probe  # noqa: E402


def agility_check() -> dict:
    results = []
    for step in agility.STEPS:
        for idx in range(3):
            d = tempfile.mkdtemp()
            old = agility.Key("old", 1, agility.RETIRED, os.urandom(16))
            new = agility.Key("new", 2, agility.ACTIVE, os.urandom(32))
            ring = agility.MemoryKeyring([old, new])
            legacy = agility.Policy(min_rank=2, legacy_decrypt_ranks=(1,))
            plain = {}
            ring_old = agility.MemoryKeyring([agility.Key("old", 1, agility.ACTIVE, old.material)])
            for i in range(3):
                n = "r%d.rec" % i
                plain[n] = b"payload-%d" % i
                open(os.path.join(d, n), "wb").write(agility.encrypt(ring_old, agility.Policy(1), plain[n], n.encode()))
            seen = {"n": 0}

            def crash(s, name, step=step, idx=idx, seen=seen):
                if s == step:
                    if seen["n"] == idx:
                        seen["n"] += 1
                        raise agility.Crash(s)
                    seen["n"] += 1
            try:
                agility.migrate_dir(d, ring, legacy, crash)
                crashed = False
            except agility.Crash:
                crashed = True
            readable = all(agility.decrypt(ring, legacy, open(os.path.join(d, n), "rb").read(), n.encode()) == p
                           for n, p in plain.items())
            agility.migrate_dir(d, ring, legacy)
            final = all(not agility.needs_migration(ring, open(os.path.join(d, n), "rb").read()) for n in plain)
            results.append({"step": step, "record": idx, "crashed": crashed, "readable_after_crash": readable, "complete_after_resume": final})
    ok = all(r["readable_after_crash"] and r["complete_after_resume"] for r in results) and all(r["crashed"] for r in results)
    return {"ok": ok, "cases": len(results), "results": results}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="uwsre_pq")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("cbom"); c.add_argument("--repo", default="."); c.add_argument("--out")
    p = sub.add_parser("probe"); p.add_argument("--host", required=True); p.add_argument("--port", type=int, default=443)
    p.add_argument("--ca"); p.add_argument("--allowlist", default=tls_probe.ALLOWLIST)
    sub.add_parser("agility-check")
    a = ap.parse_args(argv)
    if a.cmd == "cbom":
        doc = cbom.build_cbom(a.repo)
        if a.out:
            json.dump(doc, open(a.out, "w"), indent=1)
        print(json.dumps(cbom.summarize(doc), indent=1))
        return 0
    if a.cmd == "probe":
        r = tls_probe.probe(a.host, a.port, a.ca, allowlist_path=a.allowlist)
        print(json.dumps(r, indent=1))
        return 0 if r["state"] in (tls_probe.HYBRID_VERIFIED, tls_probe.CLASSICAL) else 3
    r = agility_check()
    print(json.dumps({k: v for k, v in r.items() if k != "results"}))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
