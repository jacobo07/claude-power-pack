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


# --- 2026-12-04 pp-code-reviewer findings (vault/audits/review_privacy_tools_2026-12-04.md), each red before its fix ---

@gate("V-UDD-PII-JSON-KEY")  # H2
def _():
    out, n = P.redact_text('{"ana@client-mail.test": {"visits": 3}}')
    assert n == 1 and "ana@" not in out and json.loads(out) == {"[email]": {"visits": 3}}, out


@gate("V-UDD-PII-KEY-COLLISION-REFUSED")  # H2: two keys collapsing into one would silently drop a value
def _():
    try:
        P.redact_text('{"a@x-mail.test": 1, "b@y-mail.test": 2}')
    except ValueError:
        return None
    raise AssertionError("key collision was not refused")


@gate("V-UDD-PII-NON-UTF8-CHECKED")  # M5
def _():
    d = Path(tempfile.mkdtemp())
    try:
        f = d / "c.csv"
        f.write_bytes("José;jose@client-mail.test\n".encode("cp1252"))
        assert P.main(["--check", str(d)]) == 1, "--check skipped a non-UTF-8 file"
        assert P.main(["--apply", str(d)]) == 0 and P.main(["--check", str(d)]) == 0, "--apply did not clean it"
        assert f.read_bytes() == "José;[email]\n".encode("cp1252"), f.read_bytes()
    finally:
        shutil.rmtree(d, ignore_errors=True)


@gate("V-UDD-LEAK-URL-AND-WWW-DOMAIN")  # H3
def _():
    for text in ("see https://acme-leasing.es/pricing", "or www.acme-leasing.es today"):
        v, hits = _leak(text, [])
        assert v == "FAIL" and any(h["category"] == "domain" for h in hits), (text, hits)
    v, hits = _leak("code at https://github.com/x/y", [])
    assert v == "PASS", hits


@gate("V-UDD-LEAK-DENYLIST-BOM")  # M6
def _():
    d = Path(tempfile.mkdtemp())
    try:
        (d / "doc.md").write_text("the Acmelease run\n", encoding="utf-8")
        (d / "deny.txt").write_text("Acmelease\n", encoding="utf-8-sig")
        v, hits = L.run([str(d / "doc.md")], str(d / "deny.txt"))
        assert v == "FAIL", (v, hits)
    finally:
        shutil.rmtree(d, ignore_errors=True)


@gate("V-UDD-LEAK-DIR-READS-ANY-TEXT-AND-PATHS")  # M7, M8, and UTF-16 content
def _():
    d = Path(tempfile.mkdtemp())
    try:
        (d / "deny.txt").write_text("Acmelease\n", encoding="utf-8")
        pub = d / "pub"
        pub.mkdir()
        (pub / "ok.md").write_text("fine\n", encoding="utf-8")
        assert L.run([str(pub)], str(d / "deny.txt"))[0] == "PASS", "clean dir did not pass"
        for name, data in (("notes.rst", "about Acmelease\n".encode()), ("README", b"Acmelease\n"),
                           ("u.txt", "﻿Acmelease\r\n".encode("utf-16-le")), ("acmelease-notes.md", b"clean\n")):
            (pub / name).write_bytes(data)
            v, hits = L.run([str(pub)], str(d / "deny.txt"))
            assert v == "FAIL", (name, hits)
            assert "acmelease" not in json.dumps(hits).lower(), f"gate output leaks the term for {name}"
            (pub / name).unlink()
    finally:
        shutil.rmtree(d, ignore_errors=True)


@gate("V-UDD-LEAK-NOREPLY-ONLY-PUBLIC")  # L1
def _():
    v, hits = _leak("sent by noreply@acme-leasing.es", [])
    assert v == "FAIL", hits
    v, hits = _leak("Co-Authored-By: Claude <noreply@anthropic.com>, noreply@github.com", [])
    assert v == "PASS", hits


def _repo_with(author_email: str, msg: str, body: str = "clean\n"):
    d = Path(tempfile.mkdtemp())
    _git("init", "-q", "-b", "main", cwd=d)
    for k, v in (("user.name", "t"), ("user.email", "t@example.com")):
        _git("config", k, v, cwd=d)
    (d / "a.txt").write_text("base\n")
    _git("add", ".", cwd=d)
    _git("commit", "-qm", "base", cwd=d)
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=d, capture_output=True, text=True).stdout.strip()
    (d / "a.txt").write_text("base\n" + body)
    _git("-c", f"user.email={author_email}", "commit", "-qam", msg, cwd=d)
    return d, base


@gate("V-UDD-CLEAN-VERIFY-IDENTITY-AND-MESSAGE")  # H1 verify, and L4 (a NON-empty clean range)
def _():
    if not shutil.which("git"):
        return "git not on PATH"
    for email, msg, want in (("person@real-mail.test", "plain", 1), ("t@example.com", "ping person@real-mail.test", 1),
                             ("t@example.com", "plain", 0)):
        d, base = _repo_with(email, msg)
        try:
            got = C.verify(d, "main", base, None, C.DEFAULT_ALLOW)
            assert got == want, (email, msg, got)
        finally:
            shutil.rmtree(d, ignore_errors=True)


@gate("V-UDD-CLEAN-BUILD-SCRUBS-IDENTITY-AND-MESSAGE")  # H1 build
def _():
    if C.filter_repo_cmd() is None:
        return "git-filter-repo not installed (pip install git-filter-repo)"
    d, _base = _repo_with("person@real-mail.test", "ping person@real-mail.test")
    try:
        assert C.build(d, "main", "clean", (), C.DEFAULT_ALLOW) == 0, "build failed or tip tree mismatch"
        assert C.verify(d, "clean", None, "main", C.DEFAULT_ALLOW) == 0, "built branch still carries the identity/message address"
    finally:
        shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    w = max(len(n) for n, _s, _d in RESULTS)
    for n, s, d in RESULTS:
        print(f"{n:<{w}}  {s:<4}  {d}")
    fails = [n for n, s, _d in RESULTS if s == "FAIL"]
    print(f"{len(RESULTS) - len(fails)}/{len(RESULTS)} not failing; FAIL={len(fails)}")
    sys.exit(1 if fails else 0)
