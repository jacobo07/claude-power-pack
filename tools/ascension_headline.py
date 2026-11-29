#!/usr/bin/env python3
"""Ascension lane headline: % reconstructed for the certificate lanes (KSR, TENNIS, FIFATC), derived from the
autopilot judge ledger. Spec: vault/specs/ascension-lane-headline.md.

Read-only on every product, the ledger and the receipts. It writes only --out (default headline.json next to this
file). usage: ascension_headline.py [--autopilot DIR] [--out FILE] [--lane L ...]"""
import argparse, glob, importlib.util, json, os, re, sys

AUTOPILOT = "/home/kobii/agora/ascension-autopilot"
HEX = re.compile(r"^[0-9A-Fa-f]{8}$")
SPORTS_DOL = "fa0f39d8"
REFUSED_DIRS = ("", "evidence", "evidence/ascension")


class HeadlineRefused(Exception):
    pass


def _addr(s):
    return s.upper() if isinstance(s, str) and HEX.match(s) else None


def norm_ksr(r):
    i = r.get("id")
    if not isinstance(i, str):
        return None
    if ":" in i:
        pre, a = i.split(":", 1)
        return _addr(a) if pre == "main" else None
    return _addr(i)


def norm_tennis(r):
    k = r.get("key")
    if isinstance(k, str) and ":" in k:
        pre, a = k.split(":", 1)
        return _addr(a) if pre == SPORTS_DOL else None
    if str(r.get("dol_sha256", "")).startswith(SPORTS_DOL):
        a = r.get("address") or r.get("fn", "")
        return _addr(a[3:] if isinstance(a, str) and a.startswith("fn_") else a)
    return None


def norm_fifatc(r):
    i = r.get("id")
    if isinstance(i, str) and i.startswith("1:"):
        a = _addr(i[2:])
        return "1:" + a if a else None
    return None


def _ksr_base(prod):
    """CERTIFIED ids of every component pinned in t1-campaign tools/ksr_headline.py (Owner-approved)."""
    p = os.path.join(prod, "tools", "ksr_headline.py")
    spec = importlib.util.spec_from_file_location("ksr_headline_ro", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    ids = set()
    for comp in m.COMPONENTS:
        for line in open(os.path.join(prod, comp[2]), errors="replace"):
            if line.strip():
                r = json.loads(line)
                if r.get("verdict") == "CERTIFIED":
                    a = norm_ksr(r)
                    if a:
                        ids.add(a)
    return ids


def _sports_fns(prod):
    c = json.load(open(os.path.join(prod, "evidence/ascension/s428t/census_s428t.json")))
    st = c["stats"]
    if not str(st.get("sports_dol_sha256", "")).startswith(SPORTS_DOL):
        raise HeadlineRefused("TENNIS census is not the Sports DOL")
    return int(st["sports_fn_symbols"])


def _f41(prod):
    return set(json.load(open(os.path.join(prod, "build/f41/census_cohort.json")))["cohort_ids"])


BLR = 0x4E800020


def rso_code_section(path):
    """(index, size) of the code section of a Wii RSO: the section with the most `blr` words. RSO files here leave
    the exec bit clear, so code is recognised by content, never by flag. Refused when no section holds a blr."""
    import struct  # noqa: PLC0415
    d = open(path, "rb").read()
    n, off = struct.unpack(">II", d[8:16])
    best = None
    for i in range(n):
        o, s = struct.unpack(">II", d[off + 8 * i:off + 8 * i + 8])
        o &= ~1
        if not s or not o or o + s > len(d):
            continue
        blr = sum(1 for (w,) in struct.iter_unpack(">I", d[o:o + s // 4 * 4]) if w == BLR)
        if blr and (best is None or blr > best[2]):
            best = (i, s, blr)
    if best is None:
        raise HeadlineRefused("no code section (no blr) in " + path)
    return best[0], best[1]


def fifa_module(prod, rso="orig/fifaf.code.rso", report="build/fifa/report.json"):
    """FIFA whole-module code %: objdiff matched_code bytes over the RSO code section size. The objdiff report alone
    covers only the units configured in it (36 KB of a 6.4 MB module on 2026-11-29), so its own % is not the game's."""
    sec, size = rso_code_section(os.path.join(prod, rso))
    m = json.load(open(os.path.join(prod, report)))["measures"]
    matched, covered = int(m["matched_code"]), int(m["total_code"])
    if matched > size or covered > size:
        raise HeadlineRefused("FIFA report bytes %d/%d exceed the module code section %d" % (matched, covered, size))
    return {"lane": "FIFA", "unit": "code bytes", "headline": matched, "denominator": size,
            "pct": round(100.0 * matched / size, 2), "report_covers_bytes": covered,
            "report_covers_pct": round(100.0 * covered / size, 2), "report_own_pct": float(m["matched_code_percent"]),
            "denominator_source": "%s section %d (most blr words)" % (rso, sec)}


LANES = {
    "KSR": {"field": "verdict", "norm": norm_ksr},
    "TENNIS": {"field": "verdict", "norm": norm_tennis},
    "FIFATC": {"field": "status", "norm": norm_fifatc},
}


def agree_dirs(ledger_path, lane, prod):
    """Last verdict per checkpoint; admitted generation dirs and the refused ones (with reasons)."""
    last = {}
    for line in open(ledger_path, errors="replace"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("kind") == "judge" and r.get("lane") == lane and r.get("checkpoint"):
            last[r["checkpoint"].split("@")[0]] = r.get("verdict")
    prod = os.path.realpath(prod)
    ok, refused = set(), []
    for cp, v in last.items():
        if v != "AGREE":
            continue
        p = os.path.realpath(cp if os.path.isabs(cp) else os.path.join(prod, cp))
        d = os.path.dirname(p)
        rel = os.path.relpath(d, prod).replace(os.sep, "/")
        if rel.startswith("..") or os.path.isabs(rel):
            refused.append((cp, "OUTSIDE_PRODUCT"))
        elif rel in REFUSED_DIRS or rel == ".":
            refused.append((cp, "DIR_TOO_WIDE"))
        else:
            ok.add(d)
    return sorted(ok), refused, sum(1 for v in last.values() if v == "AGREE")


def count_lane(lane, prod, ledger_path, base=frozenset(), denominator=None, cohort=None):
    cfg = LANES[lane]
    dirs, refused, n_agree = agree_dirs(ledger_path, lane, prod)
    ids, excluded, files = set(base), 0, 0
    for d in dirs:
        for f in glob.glob(os.path.join(d, "**", "*.jsonl"), recursive=True):
            hit = False
            for line in open(f, errors="replace"):
                if '"CERTIFIED"' not in line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(r, dict) or r.get(cfg["field"]) != "CERTIFIED":
                    continue
                hit = True
                a = cfg["norm"](r)
                if a is None:
                    excluded += 1
                else:
                    ids.add(a)
            files += hit
    out = {"lane": lane, "headline": len(ids), "base": len(base), "from_agree": len(ids - set(base)),
           "agree_checkpoints": n_agree, "dirs_scanned": len(dirs), "files_with_certs": files,
           "excluded_rows": excluded, "refused_dirs": refused, "denominator": denominator}
    if cohort is not None:
        out["outside_cohort"] = len(ids - cohort)
    if denominator:
        if len(ids) > denominator:
            raise HeadlineRefused("%s headline %d > denominator %d" % (lane, len(ids), denominator))
        out["pct"] = round(100.0 * len(ids) / denominator, 2)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--autopilot", default=AUTOPILOT)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "headline.json"))
    ap.add_argument("--lane", action="append")
    a = ap.parse_args(argv)
    lanes = {(l.get("name") or l.get("lane")): l for l in json.load(open(os.path.join(a.autopilot, "lanes.json")))}
    ledger = os.path.join(a.autopilot, "ledger.jsonl")
    res = []
    for lane in a.lane or ["KSR", "TENNIS", "FIFATC", "FIFA"]:
        prod = lanes[lane]["product"]
        try:
            if lane == "FIFA":
                r = fifa_module(prod)
                r.update(base=0, from_agree=0, excluded_rows=0, refused_dirs=[])
            elif lane == "KSR":
                c = json.load(open(os.path.join(prod, "evidence/ksr-frontier/counters.json")))
                r = count_lane(lane, prod, ledger, base=_ksr_base(prod), denominator=int(c["n"]))
                r["denominator_source"] = "evidence/ksr-frontier/counters.json n (main DOL)"
            elif lane == "TENNIS":
                r = count_lane(lane, prod, ledger, denominator=_sports_fns(prod))
                fc = json.load(open(os.path.join(prod, "evidence/frontier/counters.json")))
                r["denominator_source"] = "census S428T sports_fn_symbols (Sports DOL fa0f39d8)"
                r["legacy_t1_frontier_not_counted"] = {"CERTIFIED": fc["states"]["CERTIFIED"], "n": fc["n"]}
            else:
                coh = _f41(prod)
                r = count_lane(lane, prod, ledger, denominator=len(coh), cohort=coh)
                r["denominator_source"] = "universe = cohort f41, not verified as the full module"
        except (HeadlineRefused, OSError, KeyError, ValueError) as e:
            r = {"lane": lane, "REFUSED": "%s: %s" % (type(e).__name__, e)}
        res.append(r)
        if "REFUSED" in r:
            print("HEADLINE %s REFUSED %s" % (lane, r["REFUSED"]))
        else:
            print("HEADLINE %s %d / %d (%.2f%%) base %d +agree %d excluded %d refused_dirs %d" % (
                lane, r["headline"], r["denominator"], r["pct"], r["base"], r["from_agree"], r["excluded_rows"],
                len(r["refused_dirs"])))
    with open(a.out, "w") as fh:
        json.dump({"schema": "ascension-headline/1", "lanes": res}, fh, indent=1, sort_keys=True)
        fh.write("\n")
    return 1 if any("REFUSED" in r for r in res) else 0


if __name__ == "__main__":
    sys.exit(main())
