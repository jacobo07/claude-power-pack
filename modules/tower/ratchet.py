"""Anti-downgrade for constitutive baselines: changing a rule is allowed only on the record.

Generations are immutable, but a new generation may say anything, so without
this module "make the gate pass" is one raw `write_generation` away. Same idea
as `modules/intent_verified/ratchet.py`: standing debt is a named set, and a
change to it must be named.

Between two consecutive generations, a change to an entry that was ACTIVE in
the parent is a regression unless the child's `changes[<id>]` records it with a
non-empty `reason` and `authority`:

  WITHDRAWN      the entry is gone
  REVERTED       its status became `reverted`
  WEAKENED       its check dropped a rung: evaluable -> delegated -> prose/empty
  CHECK_CHANGED  its check string changed at the same or a higher rung
  REWORDED       its requirement text changed
  DEMOTED        its status became `candidate` (it stopped being enforced)
  PROMOTED       its status left `candidate` (it started being enforced; HF-23:
                 nobody authorised-by-silence a promotion, so it is recorded
                 like a weakening although it strengthens)

`candidate` entries (HF-23) are stored and diffed like any other entry, so a
weakened candidate is still a regression; they are only inert to the judge, the
injector and the Stop script (baselines.active_entries). `promote_candidate`
is the recorded path from candidate to enforced and `write_checked` the path
that refuses any unrecorded change. `baselines.write_generation` stays a raw,
unchecked write on purpose (existing drills need it); `verify_chain` is what
detects an unrecorded change written through it.

CHECK_CHANGED exists because a rung is a KIND, not a strength: swapping
`regex:gate.py::must_refuse_stale` for `regex:gate.py::.` stays at rung 0 and
passes on any file (code review 2026-09-25, HIGH). The same holds for "raising"
prose to `glob:**` -- a new green nobody earned. So every change to a check,
upward included, carries a reason and an authority; only ADDING an entry is
free. A generation holding two entries with one id is DUPLICATE_ID: the dicts
below would silently keep one and hide a withdrawal of the other.

Each child anchors its parent's exact bytes (`parent_sha256`), so an older
generation edited after the fact reads TAMPERED at the child. The newest
generation has no child to anchor it; its integrity is the repo's history.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

from . import baselines as bl
from . import checks as ck

WITHDRAWN = "WITHDRAWN"
REVERTED = "REVERTED"
WEAKENED = "WEAKENED"
CHECK_CHANGED = "CHECK_CHANGED"
REWORDED = "REWORDED"
DUPLICATE_ID = "DUPLICATE_ID"
DEMOTED = "DEMOTED"
PROMOTED = "PROMOTED"


class RatchetRefusal(ValueError):
    """A promote/revert that cannot be justified; nothing was written."""


def check_rung(check: str) -> int:
    """0 = evaluable, 1 = delegated, 2 = prose or empty. Lower is stronger."""
    kind, _arg = ck.parse(check or "")
    if kind in ck.STATIC_KINDS:
        return 0
    if kind in ck.DELEGATED_KINDS:
        return 1
    return 2


def _squash(s) -> str:
    return " ".join(str(s or "").split())


def duplicate_ids(entries: list) -> list:
    return sorted(i for i, n in Counter(e.get("id") for e in entries).items() if n > 1)


def _active(entries: list) -> dict:
    return {e["id"]: e for e in entries if e.get("status") != "reverted"}


def diff(parent: dict, child: dict) -> list:
    """[(id, kind)] for every change to a parent-active entry in the child."""
    before = _active(parent.get("entries", []))
    after = {e["id"]: e for e in child.get("entries", [])}
    out = []
    for ident, old in before.items():
        new = after.get(ident)
        if new is None:
            out.append((ident, WITHDRAWN))
            continue
        if new.get("status") == "reverted":
            out.append((ident, REVERTED))
            continue
        was, now = old.get("status"), new.get("status")
        if was != bl.CANDIDATE and now == bl.CANDIDATE:
            out.append((ident, DEMOTED))
        elif was == bl.CANDIDATE and now != bl.CANDIDATE:
            out.append((ident, PROMOTED))
        if check_rung(new.get("check")) > check_rung(old.get("check")):
            out.append((ident, WEAKENED))
        elif _squash(new.get("check")) != _squash(old.get("check")):
            out.append((ident, CHECK_CHANGED))
        if _squash(new.get("requirement")) != _squash(old.get("requirement")):
            out.append((ident, REWORDED))
    return out


def _recorded(child: dict, ident: str, kind: str) -> bool:
    rec = (child.get("changes") or {}).get(ident) or {}
    kinds = rec.get("kind")
    kinds = kinds if isinstance(kinds, list) else [kinds]
    return (kind in kinds and str(rec.get("reason") or "").strip() != ""
            and str(rec.get("authority") or "").strip() != "")


@dataclass
class ChainReport:
    family: str
    generations: list = field(default_factory=list)
    regressions: list = field(default_factory=list)   # {generation, id, kind}
    tampered: list = field(default_factory=list)      # child generations
    unanchored: list = field(default_factory=list)    # children with no parent hash

    @property
    def ok(self) -> bool:
        return not self.regressions and not self.tampered

    def as_dict(self) -> dict:
        return {"family": self.family, "generations": self.generations,
                "regressions": self.regressions, "tampered": self.tampered,
                "unanchored": self.unanchored, "ok": self.ok}


def verify_chain(family: str, root: str | None = None) -> ChainReport:
    rep = ChainReport(family, bl.generations(family, root))
    docs = {n: bl.load_generation(family, n, root) for n in rep.generations}
    for n, doc in docs.items():
        for ident in duplicate_ids(doc.get("entries", [])):
            rep.regressions.append({"generation": n, "id": ident, "kind": DUPLICATE_ID})
    for prev, cur in zip(rep.generations, rep.generations[1:]):
        parent, child = docs[prev], docs[cur]
        anchor = child.get("parent_sha256")
        if not anchor:
            rep.unanchored.append(cur)
        elif anchor not in bl.generation_anchors(family, prev, root):
            rep.tampered.append(cur)
        for ident, kind in diff(parent, child):
            if not _recorded(child, ident, kind):
                rep.regressions.append({"generation": cur, "id": ident, "kind": kind})
    return rep


def _need(reason: str, authority: str) -> None:
    if not str(reason or "").strip():
        raise RatchetRefusal("a reason is required")
    if not str(authority or "").strip():
        raise RatchetRefusal("an authority is required")


def revert(family: str, entry_id: str, reason: str, authority: str,
           root: str | None = None) -> str:
    """Write B<n+1> with `entry_id` reverted and the change on the record."""
    _need(reason, authority)
    cur = bl.latest(family, root)
    if not cur:
        raise RatchetRefusal("%s has no generation to revert from" % family)
    if entry_id not in _active(cur["entries"]):
        raise RatchetRefusal("%s is not an active entry of %s B%d"
                             % (entry_id, family, cur["generation"]))
    entries = [dict(e, status="reverted") if e["id"] == entry_id else e
               for e in cur["entries"]]
    return bl.write_generation(
        family, entries, "revert %s: %s" % (entry_id, reason), root=root,
        extra={"changes": {entry_id: {"kind": REVERTED, "reason": reason,
                                      "authority": authority}}})


def evidence_problems(ev) -> list:
    """Why `ev` cannot back a promotion (empty = it can). EVO 2026-11-12 (Owner "y", ascension EVO-PLAN E6): a mechanism
    enters a baseline only when it (1) improved a REAL execution (a measured before != after, named run), (2) survived
    negative controls that really fail (each planted mutant / control rc != 0, at least one), and (3) was REUSED by a
    later, different run. A field-complete entry without these is a claim, not a baseline."""
    if not isinstance(ev, dict):
        return ["evidence must be an object with improvement, negative_controls, reuse"]
    out = []
    imp = ev.get("improvement") or {}
    if not (isinstance(imp, dict) and str(imp.get("run") or "").strip() and str(imp.get("measure") or "").strip()
            and imp.get("before") is not None and imp.get("after") is not None and imp.get("before") != imp.get("after")):
        out.append("improvement needs run, measure and a before != after measured on a real execution")
    neg = ev.get("negative_controls")
    if not (isinstance(neg, list) and neg and all(isinstance(c, dict) and str(c.get("name") or "").strip()
                                                  and type(c.get("rc")) is int and c["rc"] != 0 for c in neg)):
        out.append("negative_controls needs at least one named control whose rc is a non-zero int (it really failed)")
    reuse = ev.get("reuse") or {}
    if not (isinstance(reuse, dict) and str(reuse.get("run") or "").strip() and str(reuse.get("pointer") or "").strip()
            and str(reuse.get("run")).strip() != str(imp.get("run") or "").strip()):
        out.append("reuse needs a later run (different from the improving run) and a pointer to where it used the mechanism")
    return out


def promote_with_evidence(family: str, new_entries: list, reason: str, authority: str, evidence: dict,
                          root: str | None = None) -> str:
    """promote(), refused unless `evidence` passes evidence_problems(); the evidence is written into each entry."""
    bad = evidence_problems(evidence)
    if bad:
        raise RatchetRefusal("promotion refused: " + "; ".join(bad))
    return promote(family, [dict(e, evidence=evidence) for e in new_entries], reason, authority, root)


def promote(family: str, new_entries: list, reason: str, authority: str,
            root: str | None = None) -> str:
    """Write B<n+1> = current entries + `new_entries` (status default `auto`)."""
    _need(reason, authority)
    cur = bl.latest(family, root)
    existing = {e["id"] for e in (cur or {}).get("entries", [])}
    added = []
    for e in new_entries:
        missing = [k for k in bl.REQUIRED if k not in e]
        if missing:
            raise RatchetRefusal("entry %s lacks %s" % (e.get("id", "?"), missing))
        if e["id"] in existing or e["id"] in {a["id"] for a in added}:
            raise RatchetRefusal("entry id %s already exists" % e["id"])
        added.append(dict({"status": "auto", "check": ""}, **e))
    if not added:
        raise RatchetRefusal("nothing to promote")
    return bl.write_generation(
        family, list((cur or {}).get("entries", [])) + added,
        "promote %s: %s" % (", ".join(a["id"] for a in added), reason), root=root,
        extra={"promoted_by": authority})


def write_checked(family: str, entries: list, reason: str, authority: str,
                  changes: dict | None = None, root: str | None = None) -> str:
    """Write B<n+1> = `entries`, refusing any change to the latest generation that is not on the record.

    The checked counterpart of the raw `bl.write_generation`: the child is built in memory, diffed against
    the latest generation with the same `diff` that `verify_chain` uses, and every (id, kind) that
    `changes[id]` does not record with a kind, a non-empty reason and a non-empty authority raises
    RatchetRefusal naming them. Nothing is written on refusal. The first generation has nothing to diff.
    `authority` is a recorded string, not an authenticated identity.
    """
    _need(reason, authority)
    if any(not isinstance(e, dict) or not str(e.get("id") or "").strip() for e in entries):
        raise RatchetRefusal("every entry needs an id")
    dupes = duplicate_ids(entries)
    if dupes:
        raise RatchetRefusal("duplicate entry ids: %s" % dupes)
    cur = bl.latest(family, root)
    if cur:
        child = {"entries": entries, "changes": dict(changes or {})}
        unrecorded = [(i, k) for i, k in diff(cur, child) if not _recorded(child, i, k)]
        if unrecorded:
            raise RatchetRefusal(
                "unrecorded change%s to %s B%d (each needs kind, reason and authority under changes[id]): %s"
                % ("s" if len(unrecorded) > 1 else "", family, cur["generation"],
                   ", ".join("%s %s" % (i, k) for i, k in unrecorded)))
    extra = {"written_by": authority}
    if changes:
        extra["changes"] = dict(changes)
    return bl.write_generation(family, list(entries), reason, root=root, extra=extra)


def promote_candidate(family: str, entry_id: str, reason: str, authority: str,
                      root: str | None = None) -> str:
    """Write B<n+1> in which candidate `entry_id` is enforced (status `auto`), on the record.

    HF-23: a candidate is promoted only with a reason, an authority, an evaluable (rung 0) check and an origin
    that re-verifies; a promotion from a self-assessment alone has none of these. The new generation records
    changes[entry_id] kind PROMOTED and goes through `write_checked`. Status becomes `auto`, not `reviewed`:
    review stays a separate Owner step, as for `promote`. `authority` is a recorded string, not an authenticated
    identity (same as `revert` and `promote`). `bl.verify_origin` resolves a relative origin.file against the
    current working directory, so run this from the repository root.
    """
    _need(reason, authority)
    cur = bl.latest(family, root)
    if not cur:
        raise RatchetRefusal("%s has no generation to promote from" % family)
    entry = next((e for e in cur["entries"] if e.get("id") == entry_id), None)
    if entry is None:
        raise RatchetRefusal("%s is not an entry of %s B%d" % (entry_id, family, cur["generation"]))
    if entry.get("status") != bl.CANDIDATE:
        raise RatchetRefusal("%s is not a candidate (status %r)" % (entry_id, entry.get("status")))
    rung = check_rung(entry.get("check"))
    if rung != 0:
        raise RatchetRefusal("%s has no evaluable check (rung %d); a candidate is promoted only with a "
                             "file:/glob:/regex: check" % (entry_id, rung))
    origin = bl.verify_origin(entry)
    if origin != bl.VERIFIED:
        raise RatchetRefusal("%s origin is %s, not %s" % (entry_id, origin, bl.VERIFIED))
    entries = [dict(e, status="auto") if e.get("id") == entry_id else e for e in cur["entries"]]
    return write_checked(
        family, entries, "promote candidate %s: %s" % (entry_id, reason), authority,
        changes={entry_id: {"kind": PROMOTED, "reason": reason, "authority": authority}}, root=root)
