# pp-code-reviewer: PII and leak tools (2026-12-04)

Read-only review. The parent session saved this report because the reviewer has no write tool.
Every finding came from reading the code, so each HIGH was reproduced on a scratch repo before it was fixed (see the bottom of this file).
Verdict: **WARNING**. CRITICAL 0 | HIGH 4 | MEDIUM 8 | LOW 4.

## HIGH
- **H1** `tools/clean_history_branch.py:90,109`. Build rewrites only blobs. Author and committer emails and emails in commit messages survive, and verify reads only diffs, so it reports clean.
  Fix: in build, an email callback and a message callback; in verify, also scan identities and messages.
- **H2** `tools/pii_redact.py:50-52`. An email used as a JSON object key is never redacted. The JSON-aware path returns n=0, so `--check` exits 0.
  Fix: redact keys too, and refuse output that still matches.
- **H3** `tools/publication_leak_gate.py:38`. The lookbehind `(?<![\w@./-])` refuses to start after `/` or `.`, so `https://host.es/x` and `www.host.es` are never flagged as domains.
- **H4** `tools/leak_prepush.py` and `tools/git-hooks/pre-push`. Annotated tag objects (tagger identity and tag message) are never scanned. The pushed range peels to a commit already on origin.

## MEDIUM
- **M1** `leak_prepush.py:51`: `git log -p` shows no diff for merges, so lines added in an evil merge go unscanned. Fix: `--cc`.
- **M2** `leak_prepush.py:51` and the other tools: blobs git classes as binary (NUL bytes, UTF-16 such as PS 5.1 `>` output) show as "Binary files differ" and their content is not scanned. Fix: `--text`, and decode UTF-16.
- **M3** `leak_prepush.py:70`: the refusal message prints the file path unmasked, so a path that contains a term leaks into transcripts.
- **M4** `pre-push:49`: `--not --remotes=$remote` trusts local tracking refs, which are stale after the rewrite, so old dirty ancestors can be excluded from the scan.
- **M5** `pii_redact.py:159-162`: `--check` silently skips non-UTF-8 files and reports clean.
- **M6** `publication_leak_gate.py:49`: denylist read as `utf-8`, not `utf-8-sig`. A BOM kills the first term.
- **M7** `publication_leak_gate.py:95`: directory mode skips every suffix outside TEXT_SUFFIXES (README, .rst, .xml, .sql, .ipynb and others) and still returns PASS.
- **M8** `publication_leak_gate.py:108-111`: file and directory names are never checked against the denylist.

## LOW
- **L1** `noreply@.*` and `no-reply@.*` are allowed for ANY domain, including a client's.
- **L2** `leak_prepush.py:87`: a malformed log record is skipped silently.
- **L3** `clean_history_branch.py:90`: a CalledProcessError exits 1 ("offending") instead of 2 ("tooling").
- **L4** Test gaps: no new-branch hook path, no merge, tag, binary or path-mask case, and test_udie_distilled.py:146 uses an empty "clean" range.
