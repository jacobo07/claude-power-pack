#!/usr/bin/env python3
"""V-UDD-*: gates for the UDIE distillation (tools/pii_redact.py, tools/publication_leak_gate.py,
tools/clean_history_branch.py, vault/programs/udie-distilled/). Every detector is driven from both poles.

  python tools/test_udie_distilled.py        # exit 0 = all PASS; a gate that cannot run says SKIP and why
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import pii_redact as P  # noqa: E402
import publication_leak_gate as L  # noqa: E402
import clean_history_branch as C  # noqa: E402

RESULTS: list[tuple[str, str, str]] = []


def gate(name):
    def deco(fn):
        try:
            r = fn()
            RESULTS.append((name, "SKIP" if isinstance(r, str) else "PASS", r if isinstance(r, str) else ""))
        except AssertionError as e:
            RESULTS.append((name, "FAIL", str(e)[:200]))
        except Exception as e:  # noqa: BLE001 - a crash is a failure, reported with its type
            RESULTS.append((name, "FAIL", f"{type(e).__name__}: {e}"[:200]))
        return fn
    return deco


@gate("V-UDD-PII-JSON-ESCAPE")
def _():
    # an address right after a \\u escape: a plain regex pass would eat the escape tail and break the JSON
    doc = json.dumps({"t": "caf\u00e9 write to ana.p@mail.test now", "n": 1})
    out, n = P.redact_text(doc)
    assert n == 1 and "[email]" in out and "ana.p@" not in out, out
    assert json.loads(out)["t"].startswith("caf\u00e9"), "JSON no longer valid or escape lost"


@gate("V-UDD-PII-IDEMPOTENT-AND-BYTE-IDENTICAL")
def _():
    s = "line one\ncontact: bob@corp.test\n"
    once = P.redact(s)
    assert P.redact(once) == once, "second pass changed the text"
    clean = b'{"a": "no address here"}'
    assert P.redact_bytes(clean) is clean, "clean payload not returned as the same bytes"


@gate("V-UDD-PII-JSONL")
def _():
    lines = "\n".join(json.dumps({"i": i, "who": f"u{i}@x-mail.test"}) for i in range(3)) + "\n"
    out, n = P.redact_text(lines)
    assert n == 3 and all(json.loads(l)["who"] == "[email]" for l in out.splitlines()), out


@gate("V-UDD-PII-ALLOW")
def _():
    out, n = P.redact_text("a@example.com b@real.test", re.compile(r"^[^@]*@example\.com$"))
    assert out == "a@example.com [email]" and n == 1, out


@gate("V-UDD-PII-CLI-BOTH-POLES")
def _():
    d = Path(tempfile.mkdtemp())
    try:
        (d / "clean.json").write_text('{"x": 1}')
        assert P.main(["--check", str(d)]) == 0, "clean dir did not pass --check"
        (d / "dirty.jsonl").write_text(json.dumps({"m": "z@q-mail.test"}) + "\n")
        assert P.main(["--check", str(d)]) == 1, "--check missed a planted address"
        assert P.main(["--apply", str(d)]) == 0 and P.main(["--check", str(d)]) == 0, "--apply did not clean"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _leak(text: str, deny_terms: list[str] | None, **kw):
    d = Path(tempfile.mkdtemp())
    try:
        (d / "doc.md").write_text(text, encoding="utf-8")
        dl = None
        if deny_terms is not None:
            dl = d / "deny.txt"
            dl.write_text("\n".join(deny_terms), encoding="utf-8")
        return L.run([str(d / "doc.md")], str(dl) if dl else None, **kw)
    finally:
        shutil.rmtree(d, ignore_errors=True)


@gate("V-UDD-LEAK-DENYLIST-BOTH-POLES")
def _():
    v, hits = _leak("Tenant A ran 12 queries.", ["Acmelease"])
    assert v == "PASS" and not hits, hits
    v, hits = _leak("The acmelease run cost 3 EUR.", ["Acmelease"])
    assert v == "FAIL" and hits[0]["category"] == "denylist", hits
    assert "acmelease" not in json.dumps(hits).lower(), "gate output leaks the denylisted term"


@gate("V-UDD-LEAK-NO-DENYLIST-IS-UNKNOWN")
def _():
    v, _h = _leak("nothing to see", None)
    assert v == "UNKNOWN", f"no denylist must be UNKNOWN, got {v}"


@gate("V-UDD-LEAK-EMAIL-PHONE-DOMAIN-HOME")
def _():
    for text, cat in (("mail ana@corp-real.test", "email"), ("call +34 612 345 678", "phone"),
                      ("see acme-leasing.es for prices", "domain"), (r"saved in C:\Users\someone\notes.md", "home_path")):
        v, hits = _leak(text, [])
        assert v == "FAIL" and any(h["category"] == cat for h in hits), (text, hits)
    for text in ("source: reddit.com and news.ycombinator.com", "fixture a@example.com", "file results.json", "run 20261201T101500"):
        v, hits = _leak(text, [])
        assert v == "PASS", (text, hits)


def _git(*a, cwd):
    subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True)


@gate("V-UDD-CLEAN-VERIFY-BOTH-POLES")
def _():
    if not shutil.which("git"):
        return "git not on PATH"
    d = Path(tempfile.mkdtemp())
    try:
        _git("init", "-q", "-b", "main", cwd=d)
        for k, v in (("user.name", "t"), ("user.email", "t@example.com")):
            _git("config", k, v, cwd=d)
        (d / "a.txt").write_text("base\n")
        _git("add", ".", cwd=d)
        _git("commit", "-qm", "base", cwd=d)
        base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=d, capture_output=True, text=True).stdout.strip()
        (d / "a.txt").write_text("base\nreach me: person@real-mail.test\n")
        _git("commit", "-qam", "leak", cwd=d)
        assert C.verify(d, "main", base, None, C.DEFAULT_ALLOW) == 1, "verify missed an added address"
        (d / "a.txt").write_text("base\nreach me: [email]\n")
        _git("commit", "-qam", "fix", cwd=d)
        _git("branch", "clean", base, cwd=d)
        assert C.verify(d, "clean", base, None, C.DEFAULT_ALLOW) == 0, "empty range should be clean"
        assert C.verify(d, "clean", base, "main", C.DEFAULT_ALLOW) == 1, "tip mismatch with --src not caught"
    finally:
        shutil.rmtree(d, ignore_errors=True)


@gate("V-UDD-CLEAN-BUILD")
def _():
    if C.filter_repo_cmd() is None:
        return "git-filter-repo not installed (pip install git-filter-repo)"
    d = Path(tempfile.mkdtemp())
    try:
        _git("init", "-q", "-b", "main", cwd=d)
        for k, v in (("user.name", "t"), ("user.email", "t@example.com")):
            _git("config", k, v, cwd=d)
        (d / "s.json").write_text(json.dumps({"who": "p@real-mail.test"}) + "\n")
        _git("add", ".", cwd=d)
        _git("commit", "-qm", "leak", cwd=d)
        (d / "s.json").write_text(json.dumps({"who": "[email]"}) + "\n")
        _git("commit", "-qam", "redacted tip", cwd=d)
        assert C.build(d, "main", "clean", (), C.DEFAULT_ALLOW) == 0, "build failed or tip tree mismatch"
        assert C.verify(d, "clean", None, "main", C.DEFAULT_ALLOW) == 0, "built branch still carries the address"
        assert C.verify(d, "main", None, None, C.DEFAULT_ALLOW) == 1, "source history should still be dirty (never rewritten)"
    finally:
        shutil.rmtree(d, ignore_errors=True)


@gate("V-UDD-DISTILLED-PASSES-LEAK-GATE")
def _():
    target = ROOT / "vault" / "programs" / "udie-distilled"
    if not target.is_dir():
        raise AssertionError("vault/programs/udie-distilled missing")
    deny = os.environ.get("PP_LEAK_DENYLIST") or str(Path.home() / ".config" / "claude-power-pack" / "leak-denylist.txt")
    if not Path(deny).is_file():
        return "no local denylist: client names cannot be checked here (verdict would be UNKNOWN, never PASS)"
    v, hits = L.run([str(target), str(ROOT / "vault" / "knowledge_base" / "udie")], deny)
    assert v == "PASS", f"{len(hits)} hits: {hits[:5]}"


if __name__ == "__main__":
    w = max(len(n) for n, _s, _d in RESULTS)
    for n, s, d in RESULTS:
        print(f"{n:<{w}}  {s:<4}  {d}")
    fails = [n for n, s, _d in RESULTS if s == "FAIL"]
    print(f"{len(RESULTS) - len(fails)}/{len(RESULTS)} not failing; FAIL={len(fails)}")
    sys.exit(1 if fails else 0)
