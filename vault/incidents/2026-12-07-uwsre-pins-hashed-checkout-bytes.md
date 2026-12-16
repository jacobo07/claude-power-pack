# 2026-12-07: UWSRE pins hashed checkout bytes, so every pin failed on the laptop

**Where:** `tools/test_uwsre.py` (W-06, first laptop run after the GEX44 patch series landed on `uwsre/land`).

**What happened.** The gate exited 1 on the laptop with an unchanged tree. Two checks failed:
`V-UWSRE-ADR-AUDITED` reported "contract_sha256 does not match the contract file; audit_raw_sha256 does not match",
and `V-UWSRE-CHAIN-REACHABILITY` reported INCONCLUSIVE because "frozen offender file does not match the contract pin".
`policy_version` also differed between planes (`+4466173d760b` laptop vs `+0447a76e125b` GEX44).

**Cause.** The pins were written on GEX44 over raw file bytes (LF). On the laptop `core.autocrlf=true` checks the
same blobs out as CRLF, so a raw-byte sha256 of an identical file differs. The gate could not tell "file changed"
from "file checked out on another OS".

**Fix.** `_sha_text` folds CRLF to LF before hashing; `_sha_file`, the contract `_sha256` (policy version) and the
ADR contract pin use it. After the fix the laptop gate gives PASS=20 BLOCKED=1 (EXT-REACH-BASE) exit 10, and the
policy hash equals GEX44's (`0447a76e125b`): the same content gives the same pin on both planes.

**Class (UKDL seed).** T-PIN-HASHES-THE-CHECKOUT-NOT-THE-CONTENT: a digest pinned on one plane and checked on another
must hash the content git stores, not the bytes one checkout wrote. The GEX44 lab could not see this: it has one
plane. Detection needs a run on the second plane, which is why W-06 exists.

**Also found in the relay.** The GEX44 base snapshot was a Windows `git archive` with CRLF text, so the patch
series carried CRLF context against an LF index; the patches had to be CR-stripped before `git am`
(no laptop file in the series is CRLF in the index, checked with `git ls-files --eol`).
