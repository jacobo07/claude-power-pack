"""`python -m modules.uwre.cli` : the executable body of /uwre. Subcommands: classify, init, status, resume, adapters, validate.

Phase 2 scope: classification, run creation, ledger/status, resume bookkeeping, DNA validation. Acquisition and rebuild stages
arrive in Phases 3-5 and register here; until then `resume` reports which stages exist and refuses to invent others.
"""
from __future__ import annotations

import argparse
import json
import sys

from . import adapters, classifier, dna as dnamod, store


def _print(obj) -> None:
    print(json.dumps(obj, indent=1, sort_keys=True, default=str))


def cmd_classify(a) -> int:
    r = classifier.classify(a.ref, a.kind)
    _print(r)
    return 0 if r["kind"] else 2


def _source_sha(ref: str) -> str:
    import hashlib, os
    p = os.path.expanduser(ref)
    if os.path.isfile(p):
        return store.sha256_file(p)
    lines = []
    for dp, dn, fn in os.walk(p):
        dn.sort()
        for f in sorted(fn):
            fp = os.path.join(dp, f)
            lines.append("%s  %s" % (store.sha256_file(fp), os.path.relpath(fp, p)))
    return hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest()


def cmd_init(a) -> int:
    c = classifier.classify(a.ref, a.kind)
    if not c["kind"]:
        _print(c)
        return 2
    run = store.Run.create(a.run_id, {"kind": c["kind"], "ref": a.ref}, a.root)
    source = {"kind": c["kind"], "ref": a.ref}
    if c["kind"] in dnamod.FILE_SOURCES:
        source["sha256"] = _source_sha(a.ref)
    source["rights"] = {k: {"status": "not_checked", "value": None} for k in dnamod.RIGHTS_FIELDS}
    d = dnamod.new_dna(run.id, source, [{"stage": "init", "tool": "uwre.cli", "version": dnamod.DNA_VERSION, "at": store._now()}])
    v = dnamod.validate(d)
    if not v["ok"]:  # a fresh document must be valid by construction; if not, the code is wrong, say so loudly
        _print(v)
        return 3
    run.save_dna(d)
    _print({"run": run.id, "dir": str(run.dir), "classification": c})
    return 0


def cmd_status(a) -> int:
    _print(store.Run.open(a.run_id, a.root).status())
    return 0


def cmd_resume(a) -> int:
    run = store.Run.open(a.run_id, a.root)
    st = run.stage_states()
    todo = {k: v["state"] for k, v in st.items() if v["state"] != "done"}
    _print({"run": run.id, "stages_done": [k for k, v in st.items() if v["state"] == "done"], "to_rerun": todo,
            "note": "stages register from Phase 3; nothing else is invented here"})
    return 0


def cmd_adapters(a) -> int:
    r = adapters.check_all()
    _print(r)
    return 0 if all(v["state"] == "found" for v in r.values()) else 1


def cmd_validate(a) -> int:
    with open(a.path, encoding="utf-8") as fh:
        v = dnamod.validate(json.load(fh))
    _print(v)
    return 0 if v["ok"] else 1


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="uwre")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("classify"); s.add_argument("ref"); s.add_argument("--kind"); s.set_defaults(f=cmd_classify)
    s = sub.add_parser("init"); s.add_argument("run_id"); s.add_argument("ref"); s.add_argument("--kind"); s.add_argument("--root"); s.set_defaults(f=cmd_init)
    s = sub.add_parser("status"); s.add_argument("run_id"); s.add_argument("--root"); s.set_defaults(f=cmd_status)
    s = sub.add_parser("resume"); s.add_argument("run_id"); s.add_argument("--root"); s.set_defaults(f=cmd_resume)
    s = sub.add_parser("adapters"); s.set_defaults(f=cmd_adapters)
    s = sub.add_parser("validate"); s.add_argument("path"); s.set_defaults(f=cmd_validate)
    a = p.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
