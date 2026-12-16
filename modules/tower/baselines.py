"""Constitutive baseline generations per system family.

Spec: docs/superpowers/specs/2026-09-24-family-baselines-design.md §3.2-§3.4.

A generation is `vault/tower/baselines/<family>/B<n>.json`, IMMUTABLE once
written: a promotion writes B<n+1>, a revert writes B<n+2>. Nothing is edited
in place, so "what did the baseline say when this mission ran" always has an
answer -- the same reason the Tower supersedes instead of overwriting.

Every entry carries an origin (file + line). `verify_origin` re-reads that line:
an entry whose citation does not exist is not evidence of anything, and B0 is
built only from entries that verify.

Entry status: `reviewed` (Owner-sealed), `auto` (promoted, awaiting review),
`reverted` (kept for the record, no longer in force) and `candidate` (HF-23: an
obligation that is STORED in a generation and diffed by the ratchet, but never
judged, injected or enforced until `ratchet.promote_candidate` records its
promotion). `active_entries` excludes both `reverted` and `candidate`;
`candidate_entries` lists the latter.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import tempfile
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_PP_ROOT = os.path.normpath(os.path.join(_HERE, "..", ".."))
BASELINES_DIR = os.path.join(_PP_ROOT, "vault", "tower", "baselines")

VERIFIED = "VERIFIED"            # file exists, line exists, shares vocabulary
WEAK = "WEAK"                    # line exists, but little shared vocabulary
LINE_MISSING = "LINE_MISSING"    # file shorter than the cited line
FILE_MISSING = "FILE_MISSING"
MALFORMED = "MALFORMED"          # entry lacks the fields a citation needs

CANDIDATE = "candidate"          # entry status: stored and diffed, never judged or injected

REQUIRED = ("id", "requirement", "why", "origin", "class")
_GEN = re.compile(r"^B(\d+)\.json$")
_STOP = {"that", "this", "with", "from", "must", "every", "have", "before",
         "never", "when", "into", "than", "then", "they", "their", "what", "which"}


def _tokens(s: str) -> set:
    return {w for w in re.findall(r"[a-z0-9]{4,}", (s or "").lower()) if w not in _STOP}


MOVED = "MOVED"                  # quoted text exists, at another line
QUOTE_MISSING = "QUOTE_MISSING"  # quoted text no longer in the file


def _squash(s: str) -> str:
    return " ".join(str(s or "").split())


def locate_quote(path: str, quote: str) -> int:
    """1-indexed line holding `quote` (whitespace-insensitive), or 0."""
    q = _squash(quote)
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for n, text in enumerate(fh.read().splitlines(), 1):
            if q and q in _squash(text):
                return n
    return 0


def verify_origin(entry: dict, window: int = 3) -> str:
    """Re-read the cited line.

    WITH `origin.quote` the answer is exact: the quote on the cited line is
    VERIFIED, elsewhere in the file MOVED, nowhere QUOTE_MISSING.

    WITHOUT a quote (a candidate not yet anchored) it falls back to shared
    vocabulary within `window` lines -- and that fallback is weak by
    construction: measured 2026-09-24, CLAUDE.md gained a section above a cited
    line and an entry about motion FLOORS passed as VERIFIED against a line about
    DECLARING, because the window found shared words. So B0 stores the quote,
    and the fallback is only ever used to admit a candidate, never to re-verify
    a stored entry.
    """
    try:
        if any(k not in entry for k in REQUIRED):
            return MALFORMED
        o = entry["origin"] or {}
        path, line = o.get("file"), int(o.get("line") or 0)
        if not path or line < 1:
            return MALFORMED
        if not os.path.isabs(path) and not os.path.isfile(path):
            path = os.path.join(_PP_ROOT, path)   # repo-relative citation (UWSRE P4); host paths stay absolute
        if not os.path.isfile(path):
            return FILE_MISSING
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()
        if o.get("quote"):
            if line <= len(lines) and _squash(o["quote"]) in _squash(lines[line - 1]):
                return VERIFIED
            return MOVED if locate_quote(path, o["quote"]) else QUOTE_MISSING
        if line > len(lines):
            return LINE_MISSING
        ctx = " ".join(lines[max(0, line - 1 - window): line + window])
        shared = _tokens(entry["requirement"] + " " + entry["why"]) & _tokens(ctx)
        return VERIFIED if len(shared) >= 2 else WEAK
    except Exception:  # noqa: BLE001
        return MALFORMED


def _family_dir(family: str, root: str | None = None) -> str:
    return os.path.join(root or BASELINES_DIR, family)


def generations(family: str, root: str | None = None) -> list:
    d = _family_dir(family, root)
    if not os.path.isdir(d):
        return []
    return sorted(int(m.group(1)) for m in (_GEN.match(f) for f in os.listdir(d)) if m)


def load_generation(family: str, n: int, root: str | None = None) -> dict:
    with open(os.path.join(_family_dir(family, root), "B%d.json" % n), "r",
              encoding="utf-8") as fh:
        return json.load(fh)


def latest(family: str, root: str | None = None) -> dict | None:
    gens = generations(family, root)
    return load_generation(family, gens[-1], root) if gens else None


def active_entries(family: str, root: str | None = None) -> list:
    """Entries of the newest generation that are in force: neither reverted nor candidate.

    A candidate is stored but inert -- it is never judged by the done-gate, never
    injected into a prompt, never enforced by the Stop script. The ratchet still
    tracks it (ratchet._active keeps candidates), so weakening one is a regression.
    """
    g = latest(family, root)
    if not g:
        return []
    return [e for e in g.get("entries", []) if e.get("status") not in ("reverted", CANDIDATE)]


def candidate_entries(family: str, root: str | None = None) -> list:
    """Entries of the newest generation whose status is CANDIDATE ([] when no generation)."""
    g = latest(family, root)
    if not g:
        return []
    return [e for e in g.get("entries", []) if e.get("status") == CANDIDATE]


def _generation_bytes(family: str, n: int, root: str | None = None) -> bytes:
    with open(os.path.join(_family_dir(family, root), "B%d.json" % n), "rb") as fh:
        return fh.read()


def generation_sha256(family: str, n: int, root: str | None = None) -> str:
    """SHA-256 of a generation file's bytes with LF line endings.

    Line endings are the checkout's, not the record's: git stores LF, and a
    Windows checkout with core.autocrlf=true hands the same file over as CRLF.
    Hashing raw bytes made the chain verdict depend on how the reader checked
    the repo out (measured 2026-10-08: web_surface B2 had anchored B1's CRLF
    bytes, so B2 read TAMPERED on every LF checkout and B1 on every CRLF one).
    """
    return hashlib.sha256(_generation_bytes(family, n, root).replace(b"\r\n", b"\n")).hexdigest()


# --------------------------------------------------------------------------- rule-content reachability
# spec vault/specs/baseline-rule-content-reachability.md (S15 brief XXIX). Measured 2026-11-06: binary_reconstruction/B1
# deferred 5 of 12 rules at the 1,400-char ceiling and a fresh agent saw only their NAMES. A deferred rule is now
# retrievable by command, and each retrieval is ledgered beside the injection rows family_block writes.
RULE_RETRIEVED = "rule_retrieved"


def consumption_ledger() -> str:
    """The tower consumption ledger (the same file modules.gsd_x.cli.family_block appends to)."""
    d = os.environ.get("CPP_TOWER_STATE_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "state", "tower")
    return os.path.join(d, "consumption.jsonl")


def record_retrieval(family: str, ids: list, root: str | None = None, sid: str = "") -> dict | None:
    """Ledger that these entries' CONTENT was read for the newest generation. None when nothing could be recorded."""
    gens = generations(family, root)
    if not gens or not ids:
        return None
    n = gens[-1]
    row = {"ts": time.time(), "kind": RULE_RETRIEVED, "sid": sid, "family": family,
           "judged_under": "%s/B%d" % (family, n), "generation_sha256": generation_sha256(family, n, root),
           "ids": sorted(str(i) for i in ids)}
    path = consumption_ledger()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
    except OSError:
        return None
    return row


def retrieved_ids(family: str, sha: str) -> set:
    """Entry ids whose content a rule_retrieved row records for exactly this generation's sha. Unreadable -> empty
    (unknown is never read as retrieved)."""
    out: set = set()
    try:
        with open(consumption_ledger(), "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if RULE_RETRIEVED not in line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("kind") == RULE_RETRIEVED and r.get("family") == family and r.get("generation_sha256") == sha:
                    out.update(str(i) for i in (r.get("ids") or []))
    except OSError:
        return set()
    return out


def generation_anchors(family: str, n: int, root: str | None = None) -> set:
    """Every anchor a child may legitimately hold for generation n.

    The LF hash (what write_generation records) and the CRLF hash (what a child
    written from a CRLF checkout before 2026-10-08 recorded). Both are computed
    from the content, so any edit to the content still matches neither.
    """
    lf = _generation_bytes(family, n, root).replace(b"\r\n", b"\n")
    return {hashlib.sha256(lf).hexdigest(),
            hashlib.sha256(lf.replace(b"\n", b"\r\n")).hexdigest()}


# Fields write_generation owns; `extra` may add keys but never override these.
_CORE = ("family", "generation", "parent", "parent_sha256", "created_at", "reason",
         "entries")


def write_generation(family: str, entries: list, reason: str,
                     root: str | None = None, extra: dict | None = None) -> str:
    """Write B<n+1>. Refuses to overwrite: a generation is a record.

    Publication is create-if-absent in ONE step. The earlier shape checked that
    B<n> did not exist, wrote a shared `B<n>.json.tmp`, then `os.replace`d it:
    two writers that both passed the check both reported success and the later
    one silently replaced the earlier (measured 2026-09-25, positioned race,
    V-BGEN-RACE-ONE-WINNER). Each writer now owns a private temp file and
    publishes with a hard link, which the OS refuses when the target exists, so
    the loser gets FileExistsError and the winner's bytes are never touched.
    """
    d = _family_dir(family, root)
    os.makedirs(d, exist_ok=True)
    gens = generations(family, root)
    n = gens[-1] + 1 if gens else 0
    path = os.path.join(d, "B%d.json" % n)
    # The parent's exact bytes are anchored, so an older generation edited after
    # a child was written is detectable (ratchet.verify_chain -> TAMPERED).
    doc = {"family": family, "generation": n, "parent": gens[-1] if gens else None,
           "parent_sha256": generation_sha256(family, gens[-1], root) if gens else None,
           "created_at": time.time(), "reason": reason, "entries": entries}
    clash = sorted(set(extra or {}) & set(_CORE))
    if clash:
        raise ValueError("extra may not override core generation fields: %s" % clash)
    # Two entries with one id would let every id-keyed reader keep one and
    # silently lose the other (code review 2026-09-25, MEDIUM).
    seen, dupes = set(), set()
    for e in entries:
        ident = e.get("id") if isinstance(e, dict) else None
        (dupes if ident in seen else seen).add(ident)
    if dupes:
        raise ValueError("duplicate entry ids in one generation: %s"
                         % sorted(map(str, dupes)))
    doc.update(extra or {})
    fd, tmp = tempfile.mkstemp(prefix=".B%d." % n, suffix=".tmp", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(doc, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        try:
            os.link(tmp, path)
        except FileExistsError:
            raise
        except OSError:
            # A filesystem without hard links: fall back to an exclusive create.
            # Still refuses an existing target; loses only atomicity of content.
            # O_BINARY: without it the Windows CRT opens in text mode and turns
            # every LF into CRLF, so the published bytes would not be the ones
            # serialized (code review 2026-09-25, LOW).
            flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0)
            with open(tmp, "rb") as src, os.fdopen(os.open(path, flags), "wb") as dst:
                dst.write(src.read())
    finally:
        # Only "already gone" is benign; any other failure leaves residue that
        # V-BGEN-RACE-ONE-WINNER reports, so it must stay loud.
        with contextlib.suppress(FileNotFoundError):
            os.unlink(tmp)
    return path


# UWSRE Phase 4: security entries are ordinary ratchet entries carrying a `security` object; which of them bind a
# given repo is decided by its derived profiles (modules.tower.families.repo_security_profiles), never by a second store.
SEC_PREFIX = "web_surface-sec-"


def security_entries_for(profiles: list, family: str = "web_surface", root: str | None = None) -> list:
    """Active security entries whose `security.applicability` names "all" or one of `profiles`.

    Profile ids may be facet ids ("web_surface:auth"); an entry names either form. No profile -> no entries: a repo
    without evidence of a web surface is not handed web controls."""
    have = set()
    for p in profiles or []:
        have.add(p)
        have.add(p.split(":", 1)[-1])
    if not any(p == "web_surface" or p.startswith("web_surface:") for p in have):
        return []
    out = []
    for e in active_entries(family, root):
        if not str(e.get("id", "")).startswith(SEC_PREFIX):
            continue
        app = (e.get("security") or {}).get("applicability") or []
        app = [app] if isinstance(app, str) else app
        if "all" in app or have & set(app):
            out.append(e)
    return out
