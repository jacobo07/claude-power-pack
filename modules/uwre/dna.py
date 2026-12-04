"""Universal Web DNA v1: construction helpers and the validator. Stdlib only. Spec: vault/specs/uwre-web-dna.md.

Hardened after the ULTRA audit (10 gaps, 3 BLOCKER): measured-vs-derived evidence, locators, scalar values only,
silence-is-not-coverage, contradiction, rights tied to evidence, provenance rows, version warnings.
"""
from __future__ import annotations

import os
import re

DNA_MAJOR = 1
DNA_MINOR = 0
DNA_VERSION = "%d.%d" % (DNA_MAJOR, DNA_MINOR)
STATUSES = ("observed", "inferred", "unknown")
SECTIONS = ("layout", "tokens", "typography", "assets", "motion", "behaviour", "breakpoints", "content")
COVERAGE_STATES = ("covered", "partial", "not_attempted", "blocked")
SOURCE_KINDS = ("url", "video", "screenshots", "component", "project")
FILE_SOURCES = ("video", "screenshots", "component", "project")
RIGHTS_FIELDS = ("licence_observed", "robots", "terms_ref", "allowed_use")
RIGHTS_STATUS = ("checked", "not_checked", "not_applicable")
ALLOWED_USE = ("owned", "licensed", "public_reference_study", "authorised_clone", "unknown")
MEASURED_KINDS = ("dom", "computed_style", "screenshot", "frame", "network", "file", "measurement", "source_code", "recording")
DERIVED_KINDS = ("llm", "vision_model", "heuristic")
EVIDENCE_KINDS = MEASURED_KINDS + DERIVED_KINDS
WHEN_KEYS = ("viewport_px", "breakpoint_id", "state", "t_ms")
ORIGINS = ("reference", "original", "unknown")
INFERRED_CAP = 0.8
TOP_KEYS = {"dna_version", "run_id", "source", "provenance", "evidence", "coverage", *SECTIONS}
# Minimum node keys a consumer may rely on (each key's value is a Fact). Enforced by validate_shapes().
SHAPES = {"motion": ("target", "property", "from", "to", "duration_ms", "delay_ms", "easing", "trigger"),
          "breakpoints": ("min_px", "max_px")}
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_SCALAR = (str, int, float, bool)


def ev(id_, locator):
    return {"id": id_, "locator": locator}


def fact(value, status, confidence, evidence=(), basis=None, **extra):
    f = {"value": value, "status": status, "confidence": confidence, "evidence": list(evidence)}
    if basis is not None:
        f["basis"] = basis
    f.update(extra)
    return f


def observed(value, confidence, evidence, **extra):
    return fact(value, "observed", confidence, evidence, **extra)


def inferred(value, confidence, evidence, basis, **extra):
    return fact(value, "inferred", confidence, evidence, basis, **extra)


def unknown(reason=None):
    return fact(None, "unknown", 0, **({"reason": reason} if reason else {}))


def is_fact(node) -> bool:
    return isinstance(node, dict) and "status" in node and "value" in node and "confidence" in node


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _scalar_ok(v):
    return isinstance(v, _SCALAR) and v != ""


def check_fact(f: dict, path: str, evidence: dict, errs: list, produced_stages=None) -> None:
    st = f.get("status")
    if st not in STATUSES:
        errs.append((path, "BAD_STATUS", repr(st)))
        return
    c, refs, val = f.get("confidence"), f.get("evidence"), f.get("value")
    if not _num(c) or not (0 <= c <= 1):
        errs.append((path, "BAD_CONFIDENCE", repr(c)))
        return
    if not isinstance(refs, list):
        errs.append((path, "BAD_EVIDENCE_LIST", repr(refs)))
        return
    if "when" in f:
        w = f["when"]
        if not (isinstance(w, dict) and w and set(w) <= set(WHEN_KEYS)):
            errs.append((path, "BAD_WHEN", "keys must be a non-empty subset of %s" % (WHEN_KEYS,)))
    if "origin" in f and f["origin"] not in ORIGINS:
        errs.append((path, "BAD_ORIGIN", repr(f["origin"])))
    if "stage" in f and produced_stages is not None and f["stage"] not in produced_stages:
        errs.append((path, "STAGE_NOT_IN_PROVENANCE", repr(f["stage"])))
    contra = f.get("contradicted_by", [])
    if not isinstance(contra, list):
        errs.append((path, "BAD_CONTRADICTION", repr(contra)))
        contra = []
    if st == "unknown":
        if val is not None:
            errs.append((path, "UNKNOWN_HAS_VALUE", repr(val)))
        if c != 0:
            errs.append((path, "UNKNOWN_HAS_CONFIDENCE", repr(c)))
        if contra:
            errs.append((path, "UNKNOWN_CONTRADICTED", ""))
        return
    if val is None:
        errs.append((path, "NULL_VALUE_NOT_UNKNOWN", st))
    elif isinstance(val, list):
        if not val or not all(_scalar_ok(x) for x in val):
            errs.append((path, "BAD_LIST_VALUE", "non-empty list of non-empty scalars; records are nodes of Facts"))
    elif not _scalar_ok(val):
        errs.append((path, "NON_SCALAR_OR_EMPTY_VALUE", repr(val)[:40]))
    if c <= 0:
        errs.append((path, "ZERO_CONFIDENCE_NOT_UNKNOWN", st))
    if not refs:
        errs.append((path, "NO_EVIDENCE", st))
    kinds = []
    for r in refs:
        if not (isinstance(r, dict) and r.get("id") and isinstance(r.get("locator"), str) and r["locator"].strip()):
            errs.append((path, "BAD_EVIDENCE_REF", "each ref is {id, locator} with a non-empty locator"))
            continue
        if r["id"] not in evidence:
            errs.append((path, "DANGLING_EVIDENCE", str(r["id"])))
        else:
            kinds.append(evidence[r["id"]].get("kind"))
    if st == "observed":
        if "basis" in f:
            errs.append((path, "OBSERVED_HAS_BASIS", "reasoning belongs to inferred"))
        if refs and not any(k in MEASURED_KINDS for k in kinds):
            errs.append((path, "OBSERVED_WITHOUT_MEASURED_EVIDENCE", "kinds=%s" % kinds))
        if contra:
            errs.append((path, "OBSERVED_CONTRADICTED", "a contradicted fact is inferred"))
    if st == "inferred":
        if not (isinstance(f.get("basis"), str) and f["basis"].strip()):
            errs.append((path, "INFERRED_NO_BASIS", ""))
        if c > INFERRED_CAP:
            errs.append((path, "INFERRED_ABOVE_CAP", repr(c)))


def _walk(node, path, evidence, errs, counts, stages):
    if is_fact(node):
        counts[node.get("status")] = counts.get(node.get("status"), 0) + 1
        check_fact(node, path, evidence, errs, stages)
    elif isinstance(node, dict):
        for k, v in node.items():
            _walk(v, "%s.%s" % (path, k), evidence, errs, counts, stages)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _walk(v, "%s[%d]" % (path, i), evidence, errs, counts, stages)
    else:
        errs.append((path, "BARE_VALUE", "a leaf must be a Fact, got %s" % type(node).__name__))


def _facts(node):
    if is_fact(node):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from _facts(v)
    elif isinstance(node, list):
        for v in node:
            yield from _facts(v)


def _check_shapes(dna, errs):
    for sec, keys in SHAPES.items():
        node = dna.get(sec)
        rows = node if isinstance(node, list) else (list(node.values()) if isinstance(node, dict) else [])
        for i, row in enumerate(rows):
            if isinstance(row, dict) and not is_fact(row):
                miss = [k for k in keys if k not in row]
                if miss:
                    errs.append(("%s[%d]" % (sec, i), "NODE_MISSING_KEYS", ",".join(miss)))


def _check_rights(src, errs, warns):
    rights = src.get("rights")
    if not isinstance(rights, dict):
        errs.append(("source.rights", "MISSING_RIGHTS", ""))
        return
    for k in RIGHTS_FIELDS:
        r = rights.get(k)
        p = "source.rights.%s" % k
        if not (isinstance(r, dict) and r.get("status") in RIGHTS_STATUS):
            errs.append((p, "BAD_RIGHTS_FIELD", "status in %s" % (RIGHTS_STATUS,)))
            continue
        if r["status"] == "checked":
            if r.get("value") in (None, ""):
                errs.append((p, "CHECKED_WITHOUT_VALUE", ""))
            if not r.get("checked_at") or not r.get("evidence"):
                errs.append((p, "CHECKED_WITHOUT_TIME_OR_EVIDENCE", ""))
        elif r.get("value") is not None:
            errs.append((p, "VALUE_WITHOUT_CHECK", r["status"]))
        if k == "allowed_use" and r["status"] == "checked" and r.get("value") not in ALLOWED_USE:
            errs.append((p, "BAD_ALLOWED_USE", "closed list %s" % (ALLOWED_USE,)))
        if k == "robots" and src.get("kind") == "url" and r["status"] == "not_applicable":
            errs.append((p, "ROBOTS_NA_ON_URL", ""))


def validate(dna: dict) -> dict:
    """Return {ok, errors:[(path, code, detail)], warnings, counts, fact_total}. Errors fail; warnings are reported."""
    errs, warns, counts = [], [], {}
    if not isinstance(dna, dict):
        return {"ok": False, "errors": [("$", "NOT_OBJECT", "")], "warnings": [], "counts": {}, "fact_total": 0}
    ver = dna.get("dna_version")
    m = re.match(r"^(\d+)\.(\d+)$", ver) if isinstance(ver, str) else None
    if not m:
        errs.append(("dna_version", "BAD_VERSION", repr(ver)))
    elif int(m.group(1)) != DNA_MAJOR:
        errs.append(("dna_version", "UNSUPPORTED_MAJOR", ver))
    elif int(m.group(2)) > DNA_MINOR:
        warns.append(("dna_version", "NEWER_MINOR", "%s read as %s; unknown fields ignored" % (ver, DNA_VERSION)))
    for k in dna:
        if k not in TOP_KEYS:
            warns.append((k, "UNKNOWN_TOP_KEY", "ignored"))
    if not (isinstance(dna.get("run_id"), str) and dna["run_id"]):
        errs.append(("run_id", "MISSING_RUN_ID", ""))
    table = dna.get("evidence")
    if not isinstance(table, dict):
        errs.append(("evidence", "MISSING_EVIDENCE_TABLE", ""))
        table = {}
    prov = dna.get("provenance")
    stages, tools = set(), set()
    rows = prov.get("produced_by") if isinstance(prov, dict) else None
    if not (isinstance(rows, list) and rows):
        errs.append(("provenance.produced_by", "MISSING_PROVENANCE", ""))
    else:
        for i, r in enumerate(rows):
            if not (isinstance(r, dict) and all(r.get(x) for x in ("stage", "tool", "version", "at"))):
                errs.append(("provenance.produced_by[%d]" % i, "BAD_PROVENANCE_ROW", "needs stage, tool, version, at"))
            else:
                stages.add(r["stage"]); tools.add(r["tool"])
    for eid, rec in table.items():
        p = "evidence.%s" % eid
        if not isinstance(rec, dict) or rec.get("kind") not in EVIDENCE_KINDS or not rec.get("path"):
            errs.append((p, "BAD_EVIDENCE_RECORD", "kind in %s and path" % (EVIDENCE_KINDS,)))
            continue
        if not _HEX64.match(str(rec.get("sha256", ""))):
            errs.append((p, "BAD_SHA256", repr(rec.get("sha256"))))
        for x in ("captured_at", "tool", "tool_version"):
            if not rec.get(x):
                errs.append((p, "EVIDENCE_MISSING_" + x.upper(), ""))
        if rec.get("tool") and tools and rec["tool"] not in tools:
            errs.append((p, "EVIDENCE_TOOL_NOT_IN_PROVENANCE", rec["tool"]))
    src = dna.get("source")
    if not isinstance(src, dict) or src.get("kind") not in SOURCE_KINDS or not src.get("ref"):
        errs.append(("source", "BAD_SOURCE", "needs kind in %s and ref" % (SOURCE_KINDS,)))
    else:
        if src["kind"] in FILE_SOURCES and not _HEX64.match(str(src.get("sha256", ""))):
            errs.append(("source.sha256", "FILE_SOURCE_WITHOUT_SHA256", src["kind"]))
        _check_rights(src, errs, warns)
    cov = dna.get("coverage")
    if not isinstance(cov, dict):
        errs.append(("coverage", "MISSING_COVERAGE", ""))
        cov = {}
    for s in SECTIONS:
        sec = dna.get(s)
        if sec is None:
            errs.append((s, "MISSING_SECTION", ""))
            continue
        _walk(sec, s, table, errs, counts, stages or None)
        c = cov.get(s)
        if not (isinstance(c, dict) and c.get("state") in COVERAGE_STATES and str(c.get("reason", "")).strip()):
            errs.append(("coverage.%s" % s, "BAD_COVERAGE", "needs state in %s and a reason" % (COVERAGE_STATES,)))
            continue
        real = any(f.get("status") in ("observed", "inferred") for f in _facts(sec))
        if c["state"] in ("covered", "partial") and not real:
            errs.append(("coverage.%s" % s, "COVERED_WITHOUT_EVIDENCE", c["state"]))
        if c["state"] in ("not_attempted", "blocked") and real:
            errs.append(("coverage.%s" % s, "UNATTEMPTED_BUT_HAS_FACTS", c["state"]))
    _check_shapes(dna, errs)
    return {"ok": not errs, "errors": errs, "warnings": warns, "counts": counts, "fact_total": sum(counts.values())}


def rights_ok(dna: dict) -> tuple:
    """Gate a rebuild calls before using the reference: (ok, reason). Absent or unchecked rights are NOT ok."""
    r = (dna.get("source") or {}).get("rights") or {}
    au = r.get("allowed_use") or {}
    if au.get("status") != "checked" or au.get("value") not in ALLOWED_USE or au.get("value") == "unknown":
        return False, "allowed_use not established"
    if (dna.get("source") or {}).get("kind") == "url" and (r.get("robots") or {}).get("status") != "checked":
        return False, "robots not checked for a URL source"
    return True, au["value"]


def migrate(doc: dict) -> dict:
    """Bring an older document to DNA_VERSION. Only 1.0 exists, so this is identity for it and refuses anything else."""
    if doc.get("dna_version") == DNA_VERSION:
        return doc
    raise ValueError("no migration path from %r to %s" % (doc.get("dna_version"), DNA_VERSION))


def verify_assets(dna: dict, root) -> list:
    """Re-hash every evidence file under root: [(id, code)] for missing or tampered files."""
    import hashlib
    bad = []
    for eid, rec in (dna.get("evidence") or {}).items():
        p = os.path.join(root, rec["path"])
        if not os.path.isfile(p):
            bad.append((eid, "MISSING_ASSET"))
        elif hashlib.sha256(open(p, "rb").read()).hexdigest() != rec["sha256"]:
            bad.append((eid, "HASH_MISMATCH"))
    return bad


def new_dna(run_id: str, source: dict, produced_by: list) -> dict:
    """An empty, honest document: every section present and declared not_attempted. Valid by construction."""
    return {
        "dna_version": DNA_VERSION, "run_id": run_id, "source": source,
        "provenance": {"produced_by": produced_by}, "evidence": {},
        **{s: {} for s in SECTIONS},
        "coverage": {s: {"state": "not_attempted", "reason": "no stage has run yet"} for s in SECTIONS},
    }
