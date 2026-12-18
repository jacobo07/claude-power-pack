#!/usr/bin/env python3
"""V-RCREDACT-*: the compiled hard-rule artifacts tracked in the public repo carry no denylisted name.

Runs the real compile over the real corpus (read only) with every output path redirected to a temp dir
and PP_PUSH_DENYLIST pointed at a synthetic list, so neither the live artifacts nor the Owner's denylist
are touched. The term is an id that is certainly in the corpus, so "0 matches" cannot come from an empty
subject.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.rule_compiler import compiler, redact  # noqa: E402

TERM = "HR-001"
DIGEST_TERM = "PROD-WRITE"
REJ_TERM = "schema gate"
fails: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"{'PASS' if ok else 'FAIL'} {name}{(' -- ' + detail) if detail and not ok else ''}")
    if not ok:
        fails.append(name)


def run(tmp: Path, denylist: Path) -> tuple[str, str, str]:
    os.environ["PP_PUSH_DENYLIST"] = str(denylist)
    old = (compiler.COMPILED_DIR, compiler.DB_PATH, compiler.REJECTIONS_PATH, compiler.DIGEST_PATH)
    compiler.COMPILED_DIR = tmp
    compiler.DB_PATH = tmp / "rules_db.json"
    compiler.REJECTIONS_PATH = tmp / "rejections.md"
    compiler.DIGEST_PATH = tmp / "digest.md"
    try:
        compiler.write_artifacts(compiler.compile_rules())
        return tuple(p.read_text(encoding="utf-8") for p in
                     (compiler.DB_PATH, compiler.REJECTIONS_PATH, compiler.DIGEST_PATH))
    finally:
        compiler.COMPILED_DIR, compiler.DB_PATH, compiler.REJECTIONS_PATH, compiler.DIGEST_PATH = old


def main() -> int:
    saved = os.environ.get("PP_PUSH_DENYLIST")
    try:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            dl = tmp / "denylist.txt"
            # DIGEST_TERM is a class name the digest always prints; listing it proves the digest is not redacted.
            # REJ_TERM is boilerplate rejections.md always carries, so its absence there is a measurement.
            dl.write_text("# synthetic\n" + "\n".join((TERM, DIGEST_TERM, REJ_TERM)) + "\n", encoding="utf-8")

            db, rej, dig = run(tmp, dl)
            check("V-RCREDACT-01 term absent from rules_db.json", TERM not in db)
            check("V-RCREDACT-02 rules_db.json carries the mark", redact.REDACTED_MARK in db)
            check("V-RCREDACT-03 rules_db.json still parses", bool(json.loads(db)["rules"]))
            check("V-RCREDACT-04 term absent from rejections.md",
                  REJ_TERM not in rej and redact.REDACTED_MARK in rej)
            check("V-RCREDACT-05 local digest keeps a listed term", DIGEST_TERM in dig)

            db2, _, _ = run(tmp, tmp / "no-such-denylist.txt")
            check("V-RCREDACT-06 no denylist: term kept (subject non-empty)", TERM in db2)

            t, n = redact.redact("Zorblax met zorblax; Zorblaxi stays", redact._leak_module().load_terms(
                (lambda p: (p.write_text("Zorblax\n", encoding="utf-8"), p)[1])(tmp / "z.txt")))
            check("V-RCREDACT-07 word boundary, case-insensitive", n == 2 and "Zorblaxi" in t, repr(t))
    finally:
        if saved is None:
            os.environ.pop("PP_PUSH_DENYLIST", None)
        else:
            os.environ["PP_PUSH_DENYLIST"] = saved
    print("ALL PASS" if not fails else f"{len(fails)} FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
