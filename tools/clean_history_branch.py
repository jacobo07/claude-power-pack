#!/usr/bin/env python3
"""Build and verify a NEW branch whose history carries no email address, without rewriting any existing ref.

Distilled from UDIE FX-05 (a mission had committed people's addresses into history; the Owner asked for a clean hand-back).
`build` works in a scratch clone: git-filter-repo redacts every blob under the scoped paths with tools/pii_redact.py, then one
final commit sets the tree to the SOURCE TIP tree exactly, so the clean branch tip is byte-identical to the verified work.
`verify` scans the added lines of the history (optionally only `base..branch`) and, with `--src`, also fails when the branch
tip no longer matches the source tip: in UDIE the branch was built before the worker's last three commits and nobody noticed.

  python tools/clean_history_branch.py build  --repo R --src REF --branch NAME [--scope PATH ...] [--allow REGEX]
  python tools/clean_history_branch.py verify --repo R --branch NAME [--base REV] [--src REF] [--allow REGEX]

Exit: 0 clean, 1 offending lines or tip mismatch, 2 usage/tooling error. Never deletes or rewrites existing refs: deleting the
old refs (and `git reflog expire --expire=now --all && git gc --prune=now`) is a separate, authorised, human-checked step.
The source tip must itself be clean (redact the working tree first with tools/pii_redact.py --apply). Needs git-filter-repo.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import pii_redact  # noqa: E402

# noreply senders only at public domains: `noreply@.*` also allowed noreply@<client-domain>.
DEFAULT_ALLOW = (r"^(?:\[email\]|[^@]*@example\.(?:com|org|net)|(?:noreply|no-reply)@(?:[\w-]+\.)*(?:github\.com|anthropic\.com)"
                 r"|.*@users\.noreply\.github\.com)$")
# What a non-allowed author/committer email becomes in a built branch (git needs SOME address in the identity).
SCRUBBED_IDENTITY_EMAIL = "noreply@example.com"


def _git(*a: str, cwd: Path) -> str:
    r = subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(f"git {' '.join(a)} failed: {r.stderr.strip()}")
    return r.stdout


def _scoped_blobs(clone: Path, scopes: tuple[str, ...]) -> set[str]:
    out = set()
    for line in _git("rev-list", "--objects", "--all", cwd=clone).splitlines():
        if " " in line:
            oid, path = line.split(" ", 1)
            if not scopes or path.startswith(scopes):
                out.add(oid)
    return out


def filter_repo_cmd() -> list[str] | None:
    """git-filter-repo on PATH, next to this interpreter, or as the pip-installed module (Windows user installs land in a
    Scripts dir that is often not on PATH)."""
    exe = shutil.which("git-filter-repo")
    if exe:
        return [exe]
    sib = Path(sys.executable).with_name("git-filter-repo")
    if sib.exists():
        return [str(sib)]
    r = subprocess.run([sys.executable, "-c", "import git_filter_repo"], capture_output=True)
    return [sys.executable, "-m", "git_filter_repo"] if r.returncode == 0 else None


def build(repo: Path, src: str, branch: str, scopes: tuple[str, ...], allow: str) -> int:
    fr = filter_repo_cmd()
    if fr is None:
        print("git-filter-repo not found (pip install git-filter-repo)")
        return 2
    tmp = Path(tempfile.mkdtemp(prefix="clean-branch-"))
    try:
        clone = tmp / "c"
        _git("clone", "--no-local", "--branch", src, str(repo), str(clone), cwd=tmp)
        mapfile = tmp / "scoped.txt"
        mapfile.write_text("\n".join(sorted(_scoped_blobs(clone, scopes))))
        cb = (
            "import sys,re\n"
            f"sys.path.insert(0,{str(TOOLS)!r})\n"
            "import pii_redact as P\n"
            f"S=set(open({str(mapfile)!r}).read().split())\n"
            f"A=re.compile({allow!r},re.I)\n"
            "oid=blob.original_id.decode() if isinstance(blob.original_id,bytes) else blob.original_id\n"
            "if oid in S:\n"
            "    try: s=blob.data.decode('utf-8')\n"
            "    except UnicodeDecodeError: s=None\n"
            "    if s is not None and P.EMAIL_RX.search(s):\n"
            "        try: out=P.redact_text(s, A)[0]\n"
            "        except ValueError: out=P._sub(s, A)[0]   # historical JSON that cannot round-trip: PII removal wins over validity\n"
            "        blob.data=out.encode('utf-8')\n"
        )
        # Blobs alone left every author/committer email and every address in commit messages in the "clean" history
        # (and verify could not see them). Identities and messages are rewritten too.
        email_cb = (
            "import re\n"
            f"A=re.compile({allow!r},re.I)\n"
            "e=email.decode('utf-8','replace')\n"
            f"return email if A.match(e) else {SCRUBBED_IDENTITY_EMAIL!r}.encode()\n"
        )
        msg_cb = (
            "import sys,re\n"
            f"sys.path.insert(0,{str(TOOLS)!r})\n"
            "import pii_redact as P\n"
            f"A=re.compile({allow!r},re.I)\n"
            "return P._sub(message.decode('utf-8','replace'), A)[0].encode('utf-8')\n"
        )
        r = subprocess.run([*fr, "--force", "--blob-callback", cb, "--email-callback", email_cb,
                            "--message-callback", msg_cb], cwd=clone, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"git-filter-repo failed (rc={r.returncode}): {r.stderr.strip()[-300:]}")
        _git("checkout", "-q", "-B", branch, cwd=clone)
        src_tree = _git("rev-parse", f"{src}^{{tree}}", cwd=repo).strip()
        _git("fetch", "-q", str(repo), src, cwd=clone)
        _git("read-tree", "--reset", "-u", "FETCH_HEAD", cwd=clone)
        _git("-c", "user.name=clean-branch", "-c", "user.email=noreply@example.com", "commit", "-q", "--allow-empty", "-m",
             f"chore: clean branch tip == source tip tree ({src})", cwd=clone)
        _git("fetch", "-q", str(clone), f"+{branch}:refs/heads/{branch}", cwd=repo)
        tip_tree = _git("rev-parse", f"{branch}^{{tree}}", cwd=repo).strip()
        print(f"built {branch} tip={_git('rev-parse', branch, cwd=repo).strip()} tree_matches_src={tip_tree == src_tree}")
        return 0 if tip_tree == src_tree else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)   # the scratch clone still holds the ORIGINAL history


def verify(repo: Path, branch: str, base: str | None, src: str | None, allow: str) -> int:
    rx = re.compile(allow, re.I)
    rng = f"{base}..{branch}" if base else branch
    cur, bad = None, []
    # --cc: lines an evil merge adds; --text: blobs git classes as binary (UTF-16 etc.) are read, NULs stripped below
    for line in _git("log", "-p", "--cc", "--text", "--no-color", "--format=commit %H", rng, cwd=repo).splitlines():
        if line.startswith("commit "):
            cur = line[7:15]
        elif line.startswith("+") and not line.startswith("+++"):
            bad += [cur for m in pii_redact.EMAIL_RX.findall(line[1:].replace("\x00", "")) if not rx.match(m)]
    # Identities and messages: a diff-only scan reported clean while every author email still named the client.
    meta = _git("log", "--no-color", "--format=%H%x00%ae%x00%ce%x00%B%x1e", rng, cwd=repo)
    for rec in meta.split("\x1e"):
        if not rec.strip():
            continue
        sha, _, rest = rec.strip("\n").partition("\x00")
        bad += [sha[:8] for m in pii_redact.EMAIL_RX.findall(rest) if not rx.match(m)]
    print(f"offending email occurrences (added lines, identities, messages): {len(bad)} in {len(set(bad))} commits ({rng})")
    rc = 1 if bad else 0
    if src:
        same = _git("rev-parse", f"{branch}^{{tree}}", cwd=repo).strip() == _git("rev-parse", f"{src}^{{tree}}", cwd=repo).strip()
        print(f"tip tree matches {src}: {same}")
        rc = rc or (0 if same else 1)
    return rc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="clean-history hand-back branch")
    ap.add_argument("cmd", choices=["build", "verify"])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--src")
    ap.add_argument("--branch", required=True)
    ap.add_argument("--base")
    ap.add_argument("--scope", action="append", default=[])
    ap.add_argument("--allow", default=DEFAULT_ALLOW)
    a = ap.parse_args(argv)
    repo = Path(a.repo).resolve()
    try:
        if a.cmd == "build":
            if not a.src:
                ap.error("build needs --src")
            return build(repo, a.src, a.branch, tuple(a.scope), a.allow)
        return verify(repo, a.branch, a.base, a.src, a.allow)
    except RuntimeError as e:
        print(str(e))
        return 2


if __name__ == "__main__":
    sys.exit(main())
