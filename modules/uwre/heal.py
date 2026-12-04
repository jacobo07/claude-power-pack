"""Self-healing fidelity loop (Phase 4): compare -> diagnose -> repair -> independent re-verify -> regression check.

Each round: (1) capture the candidate and compare it per node with the original (the judge's own comparison), (2) diagnose the
ROOT-CAUSE mismatches (a node whose offset is not explained by its parent's offset) into a repair packet, (3) apply at most one
repair per root-cause node from a closed rule set, writing only `css/repairs.css` and class names in `content/site.js`,
(4) re-verify in a SEPARATE process (`tools/uwre_judge.py`, fresh browser, fresh server) under the frozen judge,
(5) regression check: any (width, node) that matched before and no longer does reverts the round and bans those repairs.
Rounds are capped (MAX_ROUNDS) and the loop stops after STALL_LIMIT rounds without fewer unmatched boxes.

Repair rules are hypotheses with a stated cause, never silent patches:
  R-CENTER  the node sits where `margin-inline:auto` inside its parent's content box would put it (computed margin of an
            auto margin on a grid/flex item reads 0px, so acquisition cannot see it) -> margin-left/right:auto.
  R-SIZE    the node's size differs and it is a block-level box -> the original computed width/height.
  R-OFFSET  last resort, labelled "compensation": position:relative with the measured offset. It hides the cause, so it is
            only used when no cause rule fits, and it is recorded as such.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

from . import judge as J

MAX_ROUNDS = 5
STALL_LIMIT = 2
BLOCKISH = {"block", "flex", "grid", "inline-block", "inline-flex", "table", "list-item", "flow-root"}
REPAIRS_LINK = '  <link rel="stylesheet" href="css/repairs.css">\n'


def _px(v):
    try:
        return float(str(v).replace("px", ""))
    except (TypeError, ValueError):
        return 0.0


def diagnose(orig, cand):
    """Repair packet: root-cause mismatches with measured deltas. Pure function of two captured DOM documents."""
    fo, fn = J.flat(orig["tree"]), J.flat(cand["tree"])
    if [x["node"]["tag"] for x in fo] != [x["node"]["tag"] for x in fn]:
        return {"comparable": False, "reason": "tag sequences differ", "items": []}
    delta = []
    for a, b in zip(fo, fn):
        ra, rb = a["node"]["rect"], b["node"]["rect"]
        delta.append((ra[0] - rb[0], ra[1] - rb[1], ra[2] - rb[2], ra[3] - rb[3]))
    items = []
    for i, (a, b) in enumerate(zip(fo, fn)):
        if J.within(a["node"], b["node"]):
            continue
        p = a["parent"]
        dx, dy, dw, dh = delta[i]
        pdx, pdy = (delta[p][0], delta[p][1]) if p >= 0 else (0.0, 0.0)
        # explained by the parent's own displacement -> a symptom, not a cause
        if abs(dx - pdx) <= J.TOL and abs(dy - pdy) <= J.TOL and abs(dw) <= J.TOL and abs(dh) <= J.TOL:
            continue
        item = {"node": i, "tag": a["node"]["tag"], "parent": p, "dx": round(dx - pdx, 2), "dy": round(dy - pdy, 2),
                "dw": round(dw, 2), "dh": round(dh, 2), "display": a["node"]["styles"].get("display"), "rules": []}
        if p >= 0 and abs(dw) <= J.TOL and abs(dh) <= J.TOL and abs(item["dx"]) > J.TOL and abs(item["dy"]) <= J.TOL:
            pn = fo[p]["node"]
            ps = pn["styles"]
            left = pn["rect"][0] + _px(ps.get("border-left-width")) + _px(ps.get("padding-left"))
            inner = pn["rect"][2] - _px(ps.get("border-left-width")) - _px(ps.get("border-right-width")) \
                - _px(ps.get("padding-left")) - _px(ps.get("padding-right"))
            centred = left + (inner - a["node"]["rect"][2]) / 2
            if abs(centred - a["node"]["rect"][0]) <= 1.5 and inner > a["node"]["rect"][2] + J.TOL:
                item["rules"].append("R-CENTER")
        if (abs(dw) > J.TOL or abs(dh) > J.TOL) and item["display"] in BLOCKISH:
            item["rules"].append("R-SIZE")
        if abs(item["dx"]) > J.TOL or abs(item["dy"]) > J.TOL:
            item["rules"].append("R-OFFSET")
        items.append(item)
    return {"comparable": True, "unmatched": sum(1 for a, b in zip(fo, fn) if not J.within(a["node"], b["node"])),
            "nodes": len(fo), "items": items}


def _rule_css(rule, item, orig_styles):
    if rule == "R-CENTER":
        return "margin-left:auto;margin-right:auto"
    if rule == "R-SIZE":
        d = []
        if abs(item["dw"]) > J.TOL and orig_styles.get("width"):
            d.append("width:%s" % orig_styles["width"])
        if abs(item["dh"]) > J.TOL and orig_styles.get("height"):
            d.append("height:%s" % orig_styles["height"])
        return ";".join(d)
    if rule == "R-OFFSET":
        return "position:relative;left:%spx;top:%spx" % (item["dx"], item["dy"])
    return ""


def _site_nodes(site_tree, cand_tree):
    """Index -> site.js node, walking the config and the captured rebuild together. SVG subtrees are opaque in the config."""
    out, pos = {}, [0]

    def walk(cfg, cap):
        out[pos[0]] = cfg
        pos[0] += 1
        if "svg" in cfg:
            pos[0] += len(J.flat(cap)) - 1
            return
        kids = [x for x in cfg.get("k", []) if not isinstance(x, str)]
        for cfg_k, cap_k in zip(kids, [k for k in cap["kids"] if isinstance(k, dict)]):
            walk(cfg_k, cap_k)
    walk(site_tree, cand_tree)
    return out


def _load_site(path):
    txt = Path(path).read_text(encoding="utf-8")
    m = re.search(r"window\.SITE = (.*);\s*$", txt, re.S)
    return txt[:m.start(1)], json.loads(m.group(1))


def _save_site(path, head, cfg):
    Path(path).write_text(head + json.dumps(cfg, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")


def apply_repairs(out_dir, map_tree, origs, widths, chosen, round_no):
    """Write the repairs for `chosen` [(width, item, rule)] into css/repairs.css and site.js. Each repair is scoped to the band of
    the captured width where the defect was measured (min-width of that width up to just below the next captured width), with the
    values measured at that width, so a repair for 1280 cannot touch 375 or 1440. Returns the applied records."""
    out = Path(out_dir)
    head, cfg = _load_site(out / "content" / "site.js")
    nodes = _site_nodes(cfg["tree"], map_tree)
    css_p = out / "css" / "repairs.css"
    css = css_p.read_text(encoding="utf-8") if css_p.exists() else ""
    applied, classed = [], set()
    ws = sorted(widths)
    for w, item, rule in sorted(chosen, key=lambda c: c[0]):
        i = item["node"]
        decl = _rule_css(rule, item, J.flat(origs[w]["tree"])[i]["node"]["styles"])
        if not decl or i not in nodes:
            continue
        cls = "rp%d_%d" % (round_no, i)
        nxt = next((x for x in ws if x > w), None)
        band = "(min-width:%dpx)" % w + (" and (max-width:%dpx)" % (nxt - 1) if nxt else "")
        css += "@media %s{.%s{%s}}\n" % (band, cls, ";".join(d + " !important" for d in decl.split(";")))
        if i not in classed:
            nodes[i]["c"] = (nodes[i].get("c", "") + " " + cls).strip()
            classed.add(i)
        applied.append({"round": round_no, "node": i, "tag": item["tag"], "rule": rule, "width": w, "class": cls, "css": decl,
                        "kind": "compensation" if rule == "R-OFFSET" else "cause"})
    css_p.parent.mkdir(parents=True, exist_ok=True)
    css_p.write_text(css, encoding="utf-8")
    _save_site(out / "content" / "site.js", head, cfg)
    idx = out / "index.html"
    html = idx.read_text(encoding="utf-8")
    if "css/repairs.css" not in html:
        idx.write_text(html.replace('  <link rel="stylesheet" href="css/main.css">\n',
                                    '  <link rel="stylesheet" href="css/main.css">\n' + REPAIRS_LINK), encoding="utf-8")
    return applied


def snapshot(out_dir):
    out = Path(out_dir)
    return {p: (out / p).read_bytes() if (out / p).exists() else None for p in ("content/site.js", "css/repairs.css", "index.html")}


def restore(out_dir, snap):
    for p, b in snap.items():
        f = Path(out_dir) / p
        if b is None:
            f.unlink(missing_ok=True)
        else:
            f.write_bytes(b)


def independent_judge(run, out_dir, root=None):
    """Judge in a separate process with a fresh browser and server; only the frozen judge's own output is trusted."""
    here = Path(__file__).resolve().parents[2]
    env = dict(os.environ)
    if root:
        env["UWRE_RUNS"] = str(root)
    cmd = [sys.executable, str(here / "tools" / "uwre_pw_shim.py"), str(here / "tools" / "uwre_judge.py"), run.id, str(out_dir)]
    p = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=600)
    m = re.search(r"^JUDGEMENT (.*)$", p.stdout, re.M)
    if not m:
        raise RuntimeError("independent judge produced no judgement (exit %s): %s" % (p.returncode, (p.stderr or p.stdout)[-400:]))
    return json.loads(m.group(1))


def _matched(j):
    return {(int(w), n) for w, r in j["per_width"].items() for n in r["matched"]}


def _unmatched_total(j):
    return sum(r["nodes_original"] - len(r["matched"]) for r in j["per_width"].values())


def heal(run, out_dir, max_rounds=MAX_ROUNDS, judge_fn=None, capture_fn=None):
    """Run the loop on a rebuilt directory. Returns the healing report (also written to <out_dir>/heal-report.json)."""
    J.freeze(run.dir)
    judge_fn = judge_fn or (lambda: independent_judge(run, out_dir))
    capture_fn = capture_fn or (lambda: J.capture_candidate(run, out_dir))
    ev = run.load_dna()["evidence"]
    origs = {w: json.loads((run.dir / ev["e_dom_%d" % w]["path"]).read_text()) for w in J.run_widths(run.load_dna())}
    base = judge_fn()
    rounds, banned, stall, single = [], set(), 0, False
    current = base
    stop = "max_rounds"
    for n in range(1, max_rounds + 1):
        if current["verdict"] == "PASS":
            stop = "judge_pass"
            break
        caps = capture_fn()
        # diagnose at every width. The rule for a node is chosen from the widest width that shows it; the repair is then written
        # for every width that diagnosed that node with that rule (each in its own band).
        packets = {w: diagnose(origs[w], caps[w][0]) for w in origs}
        picked = {}
        for w in sorted(packets, reverse=True):
            for item in packets[w]["items"]:
                if item["node"] in picked:
                    continue
                for rule in item["rules"]:
                    if (item["node"], rule) not in banned:
                        picked[item["node"]] = rule
                        break
        chosen = [(w, it, picked[it["node"]]) for w in sorted(packets) for it in packets[w]["items"]
                  if picked.get(it["node"]) in it["rules"]]
        if single and picked:
            first = sorted(picked)[0]
            chosen = [c for c in chosen if c[1]["node"] == first]
        rec = {"round": n, "diagnosed_roots": {str(w): len(p["items"]) for w, p in packets.items()},
               "unmatched_before": _unmatched_total(current), "applied": [], "mode": "single" if single else "batch"}
        if not chosen:
            rec["note"] = "no applicable repair rule"
            rounds.append(rec)
            stop = "no_repair_available"
            break
        snap = snapshot(out_dir)
        wmax = max(caps)
        rec["applied"] = apply_repairs(out_dir, caps[wmax][0]["tree"], origs, list(origs), chosen, n)
        after = judge_fn()
        lost = _matched(current) - _matched(after)
        rec.update(unmatched_after=_unmatched_total(after), regressions=len(lost), verdict_after=after["verdict"])
        if lost:
            restore(out_dir, snap)
            if single:
                for c in chosen:
                    banned.add((c[1]["node"], c[2]))
                rec["action"] = "REVERTED: %d previously matching (width,node) pairs regressed; repair banned" % len(lost)
            else:
                single = True
                rec["action"] = "REVERTED: %d previously matching (width,node) pairs regressed; retrying one repair at a time" % len(lost)
        else:
            improved = rec["unmatched_after"] < rec["unmatched_before"]
            rec["action"] = "kept" if improved else "kept-no-gain"
            stall = 0 if improved else stall + 1
            current = after
        rounds.append(rec)
        if stall >= STALL_LIMIT:
            stop = "stalled"
            break
    else:
        stop = "judge_pass" if current["verdict"] == "PASS" else "max_rounds"
    if current["verdict"] == "PASS":
        stop = "judge_pass"
    report = {"stop_reason": stop, "rounds_run": len(rounds), "max_rounds": max_rounds,
              "verdict_before": base["verdict"], "verdict_after": current["verdict"],
              "reasons_before": base["reasons"], "reasons_after": current["reasons"],
              "unmatched_before": _unmatched_total(base), "unmatched_after": _unmatched_total(current),
              "per_width_before": {w: {k: v for k, v in r.items() if k != "matched"} for w, r in base["per_width"].items()},
              "per_width_after": {w: {k: v for k, v in r.items() if k != "matched"} for w, r in current["per_width"].items()},
              "ship": base["ship"], "judge_frozen": base["frozen"], "rounds": rounds}
    if not base["ship"]:
        report["note"] = "geometry-only rebuild: reference content withheld for rights; pixel metric not applicable; not a finished site"
    (Path(out_dir) / "heal-report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    return report
