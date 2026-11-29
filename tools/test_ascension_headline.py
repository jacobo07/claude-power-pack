#!/usr/bin/env python3
"""Gate for tools/ascension_headline.py (spec vault/specs/ascension-lane-headline.md). Every rule is driven from both
poles: a row that must count, and a row that must not. Prints ASCENSION_HEADLINE_PASS on success."""
import json, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ascension_headline as H  # noqa: E402


def _w(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        for r in rows:
            f.write((r if isinstance(r, str) else json.dumps(r)) + "\n")


def _fixture():
    t = tempfile.mkdtemp()
    prod = os.path.join(t, "prod")
    led = os.path.join(t, "ledger.jsonl")
    g = lambda n: "evidence/ascension/%s" % n  # noqa: E731
    _w(os.path.join(prod, g("s1"), "receipts.jsonl"), [
        {"key": "fa0f39d8:801BD640", "verdict": "CERTIFIED"},
        {"key": "fa0f39d8:801bd640", "verdict": "CERTIFIED"},          # same id, other case: counted once
        {"key": "855e4ffe:80000000", "verdict": "CERTIFIED"},          # foreign DOL: excluded
        {"fn": "fn_80100000", "dol_sha256": "fa0f39d8aaaa", "verdict": "CERTIFIED"},  # no key, Sports DOL: counts
        {"fn": "fn_80100004", "verdict": "CERTIFIED"},                 # no key, no DOL: excluded
        {"key": "fa0f39d8:80100008", "verdict": "REFUSED"},             # not certified
        "not json \"CERTIFIED\"",
    ])
    _w(os.path.join(prod, g("s1"), "sub", "rows.jsonl"), [{"key": "fa0f39d8:801BD640", "verdict": "CERTIFIED"}])
    _w(os.path.join(prod, g("s2"), "receipts.jsonl"), [{"key": "fa0f39d8:8010000C", "verdict": "CERTIFIED"}])  # INCONCLUSIVE
    _w(os.path.join(prod, g("s3"), "receipts.jsonl"), [{"key": "fa0f39d8:80100010", "verdict": "CERTIFIED"}])  # AGREE then DISAGREE
    _w(os.path.join(prod, g("s4"), "receipts.jsonl"), [{"key": "fa0f39d8:80100014", "verdict": "CERTIFIED"}])  # DISAGREE then AGREE
    _w(os.path.join(prod, "evidence/ascension", "wide.jsonl"), [{"key": "fa0f39d8:80100018", "verdict": "CERTIFIED"}])
    _w(os.path.join(t, "other", "evidence/ascension/s9", "receipts.jsonl"), [{"key": "fa0f39d8:8010001C", "verdict": "CERTIFIED"}])
    J = lambda cp, v, lane="TENNIS": {"kind": "judge", "lane": lane, "checkpoint": cp, "verdict": v}  # noqa: E731
    _w(led, [
        J(g("s1") + "/checkpoint_s1.md@abc", "AGREE"),
        J(g("s2") + "/checkpoint_s2.md", "INCONCLUSIVE"),
        J(g("s3") + "/checkpoint_s3.md", "AGREE"), J(g("s3") + "/checkpoint_s3.md", "DISAGREE"),
        J(g("s4") + "/checkpoint_s4.md", "DISAGREE"), J(g("s4") + "/checkpoint_s4.md", "AGREE"),
        J("evidence/ascension/checkpoint_top.md", "AGREE"),
        J(os.path.join(t, "other", "evidence/ascension/s9/checkpoint.md"), "AGREE"),
        J(g("s1") + "/checkpoint_s1.md", "AGREE", lane="KSR"),
        "garbage",
    ])
    return prod, led


def check(name, cond, fails):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


def main():
    fails = []
    prod, led = _fixture()
    r = H.count_lane("TENNIS", prod, led, denominator=100)
    check("headline counts s1 (2 distinct) + s4 (1) = 3", r["headline"] == 3, fails)
    check("dedupe across case and across files", r["headline"] == 3 and r["files_with_certs"] == 3, fails)
    check("foreign DOL and unattributed rows excluded (2)", r["excluded_rows"] == 2, fails)
    check("INCONCLUSIVE generation not scanned", r["dirs_scanned"] == 2, fails)
    reasons = sorted(x[1] for x in r["refused_dirs"])
    check("too-wide and outside-product dirs refused", reasons == ["DIR_TOO_WIDE", "OUTSIDE_PRODUCT"], fails)
    check("pct = 3.0", r["pct"] == 3.0, fails)
    r2 = H.count_lane("TENNIS", prod, led, base={"801BD640", "AAAAAAAA"}, denominator=100)
    check("base unioned, not double counted", r2["headline"] == 4 and r2["from_agree"] == 2, fails)
    try:
        H.count_lane("TENNIS", prod, led, denominator=2)
        check("headline > denominator refused", False, fails)
    except H.HeadlineRefused:
        check("headline > denominator refused", True, fails)
    check("KSR norm main:/bare/other", (H.norm_ksr({"id": "main:801029f4"}), H.norm_ksr({"id": "8010C9C0"}),
                                         H.norm_ksr({"id": "sports:80000000"}), H.norm_ksr({"id": "zz"}))
          == ("801029F4", "8010C9C0", None, None), fails)
    check("FIFATC norm module 1 only", (H.norm_fifatc({"id": "1:00055840"}), H.norm_fifatc({"id": "2:00055840"}))
          == ("1:00055840", None), fails)
    c = H.count_lane("FIFATC", prod, led, denominator=10, cohort=set())
    check("FIFATC reads status, not verdict (0 here)", c["headline"] == 0, fails)
    # FIFA module: a synthetic RSO with a data section (bigger, no blr) and a code section (blr words)
    import struct
    t = os.path.dirname(prod)
    fp = os.path.join(t, "fifa")
    os.makedirs(os.path.join(fp, "orig"))
    os.makedirs(os.path.join(fp, "build", "fifa"))
    hdr = struct.pack(">4I", 0, 0, 3, 0x20) + b"\0" * 16
    table = struct.pack(">6I", 0, 0, 0x40, 400, 0x40 + 400, 800)
    code = struct.pack(">100I", *([0x4E800020] * 10 + [0x9421FFF0] * 90))
    data = struct.pack(">200I", *([0x12345678] * 200))
    with open(os.path.join(fp, "orig", "fifaf.code.rso"), "wb") as f:
        f.write(hdr + table + b"\0" * (0x40 - len(hdr) - len(table)) + code + data)
    rep = os.path.join(fp, "build", "fifa", "report.json")
    json.dump({"measures": {"matched_code": "40", "total_code": "100", "matched_code_percent": 40.0}}, open(rep, "w"))
    m = H.fifa_module(fp)
    check("FIFA code section chosen by blr, not by size", m["denominator"] == 400, fails)
    check("FIFA pct = matched / module code (10.0), not report's own 40", m["pct"] == 10.0 and m["report_own_pct"] == 40.0, fails)
    json.dump({"measures": {"matched_code": "500", "total_code": "500", "matched_code_percent": 100.0}}, open(rep, "w"))
    try:
        H.fifa_module(fp)
        check("FIFA report larger than module refused", False, fails)
    except H.HeadlineRefused:
        check("FIFA report larger than module refused", True, fails)
    print("ASCENSION_HEADLINE_PASS" if not fails else "ASCENSION_HEADLINE_FAIL %s" % fails)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
