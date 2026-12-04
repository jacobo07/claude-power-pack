"""Residual instrument (Phase 5, plan 05-01): where does the pixel residual of a rebuild come from, and is the baseline intact.

`decompose` captures the original twice (A/A control), the original under reduced motion (motion state) and the rebuild, at
one width and with the fixed capture protocol (viewport height 900, settle 3500 ms by default, full-page PNG), then splits the
page MAD into row bands. A band is classified MOTION (the original already differs from itself with motion off), STATIC (it
does not) or MIXED. A non-zero A/A makes the instrument INCONCLUSIVE and nothing is classified. A per-node pseudo-element
computed-style differential tests the static-loss hypotheses; none is pre-set.

`pin` / `verify_pin` freeze a byte-identical copy of the unrepaired rebuild with a sha256 manifest and the frozen judge's
per-width numbers, so a before/after comparison never reads a live rebuild. Numbers and hashes only, no page text.

The difference definition is `judge.pixel_mad` (same crop, same int16 absolute difference, mean over all channels).
"""
from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import time
from pathlib import Path

from . import acquire as A
from . import judge as J
from . import store

BAND_PX = 100
HOT_MAD = 2.0
MATERIAL = 2.0  # C-band must exceed B-band by this much to be called "materially above" (diagnostic, never a pass threshold)
CONSISTENCY_TOL = 0.01
PSEUDO_PROPS = ("position", "display", "content", "width", "height", "top", "bottom", "left", "right",
                "background-image", "background-color", "opacity", "transform", "filter")
GEOMETRY_PROPS = ("width", "height", "top", "bottom", "left", "right")
OK, INCONCLUSIVE, BLOCKED, ERROR = "OK", "INCONCLUSIVE", "BLOCKED", "ERROR"

WALK_JS = r"""
(props) => {
  const SKIP = new Set(['SCRIPT','STYLE','NOSCRIPT','LINK','META','TEMPLATE','TITLE','HEAD']);
  const out = [];
  function ps(el, which) {
    const cs = getComputedStyle(el, which), c = cs.getPropertyValue('content');
    if (!c || c === 'none' || c === 'normal') return null;
    const o = {}; for (const p of props) o[p] = cs.getPropertyValue(p); return o;
  }
  function walk(el) {
    const r = el.getBoundingClientRect(), tag = el.tagName.toLowerCase();
    out.push({tag, rect: [r.x + scrollX, r.y + scrollY, r.width, r.height], before: ps(el, '::before'), after: ps(el, '::after')});
    if (tag === 'svg') return;
    for (const c of el.children) if (!SKIP.has(c.tagName.toUpperCase())) walk(c);
  }
  walk(document.body);
  return out;
}
"""


def _sha(path) -> str:
    return store.sha256_file(path)


def manifest(directory) -> dict:
    d = Path(directory)
    return {str(p.relative_to(d)): _sha(p) for p in sorted(d.rglob("*")) if p.is_file()}


def manifest_hash(m: dict) -> str:
    return hashlib.sha256(json.dumps(sorted(m.items())).encode()).hexdigest()


def band_profile(ref_png, new_png, band_px=BAND_PX):
    """Row-band MADs with the same crop and difference as judge.pixel_mad. Returns (bands, page_mad) or (None, None)."""
    import cv2
    import numpy as np
    ref, new = cv2.imread(str(ref_png)), cv2.imread(str(new_png))
    if ref is None or new is None:
        return None, None
    hh, ww = min(ref.shape[0], new.shape[0]), min(ref.shape[1], new.shape[1])
    d = np.abs(ref[:hh, :ww].astype(np.int16) - new[:hh, :ww].astype(np.int16))
    rows = d.reshape(hh, -1).sum(axis=1, dtype=np.float64)
    per = ww * 3
    bands = []
    for y in range(0, hh, band_px):
        y1 = min(hh, y + band_px)
        bands.append({"y0": y, "y1": y1, "mad": float(rows[y:y1].sum() / ((y1 - y) * per))})
    return bands, float(rows.sum() / (hh * per))


def weighted_mean(bands) -> float:
    tot = sum(b["y1"] - b["y0"] for b in bands)
    return sum(b["mad"] * (b["y1"] - b["y0"]) for b in bands) / tot


def _shoot(browser, url, width, png, reduced=False, settle_ms=A.SETTLE_MS, walk=False):
    ctx = browser.new_context(viewport={"width": width, "height": A.VIEWPORT_H}, device_scale_factor=1, user_agent=A.UA,
                              reduced_motion="reduce" if reduced else "no-preference")
    try:
        page = ctx.new_page()
        page.goto(url, wait_until="networkidle", timeout=45000)
        page.wait_for_timeout(settle_ms)
        page.screenshot(path=str(png), full_page=True)
        return page.evaluate(WALK_JS, list(PSEUDO_PROPS)) if walk else None
    finally:
        ctx.close()


def _serve_checked(directory):
    import urllib.request
    srv, port = J.serve(directory)
    url = "http://127.0.0.1:%d/index.html" % port
    with urllib.request.urlopen(url, timeout=10) as r:  # the Phase 3 wrong-port lesson: look at what answers before capturing
        if r.status != 200:
            srv.shutdown()
            raise RuntimeError("served page answered %s" % r.status)
    return srv, url


def classify(c_mad, b_mad, hot_mad=HOT_MAD, material=MATERIAL):
    if c_mad < hot_mad:
        return None
    if b_mad < hot_mad:
        return "STATIC"
    return "MOTION" if c_mad <= b_mad + material else "MIXED"


def _intersects(rect, y0, y1):
    return rect[1] < y1 and rect[1] + rect[3] > y0


def _pseudo_deltas(orig, reb, hot_static):
    deltas = []
    for i, (a, b) in enumerate(zip(orig, reb)):
        inband = any(_intersects(a["rect"], y0, y1) for y0, y1 in hot_static)
        for which in ("before", "after"):
            pa, pb = a[which], b[which]
            if pa is None and pb is None:
                continue
            if (pa is None) != (pb is None):
                deltas.append({"node": i, "tag": a["tag"], "which": which, "prop": "<exists>", "original": pa is not None,
                               "rebuilt": pb is not None, "in_hot_band": inband})
                continue
            for p in PSEUDO_PROPS:
                if pa[p] != pb[p]:
                    keep = p != "content"
                    deltas.append({"node": i, "tag": a["tag"], "which": which, "prop": p,
                                   "original": pa[p] if keep else len(pa[p]), "rebuilt": pb[p] if keep else len(pb[p]),
                                   "in_hot_band": inband})
    return deltas


def _tally(deltas):
    t = {}
    for d in deltas:
        t[d["prop"]] = t.get(d["prop"], 0) + 1
    return dict(sorted(t.items(), key=lambda kv: -kv[1]))


def _captured_375(truth_dir):
    """Pseudo styles of the 375 px capture in document order of the captured tree (None when the run has no 375 capture)."""
    try:
        run = store.Run.open(Path(truth_dir).name, Path(truth_dir).parent)
        ev = run.load_dna()["evidence"]
        doc = json.loads((run.dir / ev["e_dom_375"]["path"]).read_text())
    except (FileNotFoundError, KeyError, ValueError):
        return None
    out = []

    def w(n):
        out.append({k: (n[k]["styles"] if n.get(k) else None) for k in ("before", "after")})
        for k in n["kids"]:
            if isinstance(k, dict) and not n.get("svg"):
                w(k)
    w(doc["tree"])
    return out


def _hypotheses(width, bands, deltas, orig, reb, truth_dir):
    hot_static = [b for b in bands if b.get("label") in ("STATIC", "MIXED")]
    h = {}
    scope_inband = [d for d in deltas if d["in_hot_band"]]
    use = scope_inband or deltas
    scope = "nodes in STATIC/MIXED hot bands" if scope_inband else "all nodes (no pseudo delta inside a hot band)"
    geo = [d for d in use if d["prop"] in GEOMETRY_PROPS]
    cap375 = _captured_375(truth_dir) if truth_dir else None
    match = None
    if geo and cap375 and len(cap375) == len(reb):
        m = sum(1 for d in geo if cap375[d["node"]][d["which"]] and cap375[d["node"]][d["which"]].get(d["prop"]) == d["rebuilt"])
        match = round(m / len(geo), 3)
    if not use:
        h["H1"] = {"verdict": "falsified", "evidence": "no pseudo-element computed-style delta between original and rebuild at %d px" % width}
    elif not geo or match is None:
        h["H1"] = {"verdict": "undetermined", "evidence": "pseudo deltas exist (%d, %s) but no px-geometry delta could be compared to the 375 capture" % (len(use), scope)}
    elif len(geo) / len(use) > 0.5 and match >= 0.9:
        h["H1"] = {"verdict": "confirmed", "evidence": "%d of %d pseudo deltas (%s) are px geometry; %.1f%% of them equal the 375 px captured value"
                   % (len(geo), len(use), scope, 100 * match)}
    elif match < 0.1:
        h["H1"] = {"verdict": "falsified", "evidence": "px-geometry pseudo deltas exist but only %.1f%% equal the 375 px captured values" % (100 * match)}
    else:
        h["H1"] = {"verdict": "undetermined", "evidence": "%d of %d deltas geometry, %.1f%% equal 375 values" % (len(geo), len(use), 100 * match)}
    h["H1"]["pseudo_deltas_considered"] = len(use)
    h["H1"]["geometry_match_share_375"] = match

    imgs = [(i, a, b) for i, (a, b) in enumerate(zip(orig, reb)) if a["tag"] == "img" and any(_intersects(a["rect"], x["y0"], x["y1"]) for x in hot_static)]
    moved = [i for i, a, b in imgs if any(abs(p - q) > J.TOL for p, q in zip(a["rect"], b["rect"]))]
    if not imgs:
        h["H2"] = {"verdict": "undetermined", "evidence": "no image element intersects a STATIC/MIXED hot band"}
    elif moved:
        h["H2"] = {"verdict": "confirmed", "evidence": "%d of %d image elements in hot bands have a rect differing by more than %.0f px" % (len(moved), len(imgs), J.TOL)}
    else:
        h["H2"] = {"verdict": "falsified", "evidence": "%d image elements intersect hot STATIC/MIXED bands and every rect is within %.0f px of the original" % (len(imgs), J.TOL)}

    early = [b for b in bands if b["y0"] >= 100 and b["y1"] <= 800 and b.get("label")]
    if not early:
        h["H3"] = {"verdict": "undetermined", "evidence": "no hot band inside rows 100-800"}
    elif all(b["label"] == "MOTION" for b in early):
        h["H3"] = {"verdict": "confirmed", "evidence": "all %d hot bands inside rows 100-800 are MOTION" % len(early)}
    elif all(b["label"] == "STATIC" for b in early):
        h["H3"] = {"verdict": "falsified", "evidence": "all %d hot bands inside rows 100-800 are STATIC" % len(early)}
    else:
        h["H3"] = {"verdict": "undetermined", "evidence": "hot bands inside rows 100-800 are mixed: %s" % [b["label"] for b in early]}
    return h


def decompose(truth_run_dir, rebuild_dir, width, band_px=BAND_PX, hot_mad=HOT_MAD, source_dir=None, settle_ms=A.SETTLE_MS,
              material=MATERIAL):
    """Residual decomposition at one width. `source_dir` is the directory the ORIGINAL page is served from."""
    if source_dir is None:
        return {"status": ERROR, "reason": "source_dir (where the original page is served from) is required"}
    report = {"width": width, "constants": {"band_px": band_px, "hot_mad": hot_mad, "material": material, "settle_ms": settle_ms,
                                            "viewport_height": A.VIEWPORT_H, "role": "diagnostic only, never pass thresholds"}}
    report["pinned_manifest_sha256"] = manifest_hash(manifest(rebuild_dir))  # hash of the rebuild bytes actually measured
    tmp = Path(tempfile.mkdtemp(prefix="uwre-resid-"))
    from playwright.sync_api import sync_playwright
    s_o = s_r = None
    try:
        s_o, u_o = _serve_checked(source_dir)
        s_r, u_r = _serve_checked(rebuild_dir)
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            try:
                a1 = _shoot(br, u_o, width, tmp / "a1.png", settle_ms=settle_ms, walk=True)
                _shoot(br, u_o, width, tmp / "a2.png", settle_ms=settle_ms)
                _shoot(br, u_o, width, tmp / "b.png", reduced=True, settle_ms=settle_ms)
                c = _shoot(br, u_r, width, tmp / "c.png", settle_ms=settle_ms, walk=True)
            finally:
                br.close()
        aa = J.pixel_mad(tmp / "a1.png", tmp / "a2.png")
        report["aa_mad"] = aa
        report["motion_mad"] = J.pixel_mad(tmp / "a1.png", tmp / "b.png")
        report["total_mad"] = J.pixel_mad(tmp / "a1.png", tmp / "c.png")
        report["reference_currency_mad"] = None
        if truth_run_dir:
            tr = Path(truth_run_dir)
            try:
                run = store.Run.open(tr.name, tr.parent)
                ev = run.load_dna()["evidence"]
                report["reference_currency_mad"] = J.pixel_mad(run.dir / ev["e_shot_full_%d" % width]["path"], tmp / "a1.png")
            except (FileNotFoundError, KeyError):
                report["reference_currency_mad"] = None
        if aa != 0.0:
            report.update(status=INCONCLUSIVE, reason="A/A MAD is %s, not exactly 0.0: the instrument is not deterministic, nothing is attributed" % aa,
                          bands=[], pseudo_deltas=[], hypotheses={})
            return report
        bc, pc = band_profile(tmp / "a1.png", tmp / "c.png", band_px)
        bb, pb = band_profile(tmp / "a1.png", tmp / "b.png", band_px)
        if bc is None or bb is None:
            report.update(status=ERROR, reason="a capture could not be read")
            return report
        report["band_consistency"] = {"total_vs_weighted_delta": abs(weighted_mean(bc) - pc), "motion_vs_weighted_delta": abs(weighted_mean(bb) - pb),
                                      "total_vs_judge_delta": abs(pc - report["total_mad"]), "tol": CONSISTENCY_TOL}
        if max(report["band_consistency"][k] for k in ("total_vs_weighted_delta", "motion_vs_weighted_delta")) > CONSISTENCY_TOL or \
                abs(pc - report["total_mad"]) > CONSISTENCY_TOL:
            report.update(status=INCONCLUSIVE, reason="band profile disagrees with judge.pixel_mad beyond %.2f" % CONSISTENCY_TOL, bands=[],
                          pseudo_deltas=[], hypotheses={})
            return report
        bands = []
        for x, y in zip(bc, bb):
            row = {"y0": x["y0"], "y1": x["y1"], "c_mad": round(x["mad"], 3), "b_mad": round(y["mad"], 3)}
            row["label"] = classify(x["mad"], y["mad"], hot_mad, material)
            bands.append(row)
        report["bands"] = bands
        hot = [b for b in bands if b["label"]]
        report["hot_bands"] = len(hot)
        if any(b["label"] not in ("MOTION", "STATIC", "MIXED") for b in hot):
            report.update(status=ERROR, reason="a hot band is unlabeled")
            return report
        hot_static = [(b["y0"], b["y1"]) for b in hot if b["label"] in ("STATIC", "MIXED")]
        if [n["tag"] for n in a1] != [n["tag"] for n in c]:
            report["alignment"] = "FAILED: tag sequences differ (%d vs %d nodes); pseudo differential not computed" % (len(a1), len(c))
            deltas = []
            report["hypotheses"] = {k: {"verdict": "undetermined", "evidence": report["alignment"]} for k in ("H1", "H2", "H3")}
        else:
            report["alignment"] = "ok, %d nodes" % len(a1)
            deltas = _pseudo_deltas(a1, c, hot_static)
            bands_for_h = [{"y0": b["y0"], "y1": b["y1"], "label": b["label"]} for b in bands]
            report["hypotheses"] = _hypotheses(width, bands_for_h, deltas, a1, c, truth_run_dir)
        report["pseudo_delta_tally_all"] = _tally(deltas)
        report["pseudo_delta_tally_hot_static"] = _tally([d for d in deltas if d["in_hot_band"]])
        report["pseudo_deltas"] = deltas[:300]
        report["pseudo_deltas_total"] = len(deltas)
        c_hot = sum(b["c_mad"] for b in hot) or 0.0
        mot = sum(b["c_mad"] for b in hot if b["label"] == "MOTION")
        report["motion_share_of_hot_residual"] = round(mot / c_hot, 3) if c_hot else None
        report["pinned_gallery_lead"] = {
            "verdict": ("unsupported" if (c_hot and mot / c_hot <= 0.5) else "supported") if c_hot else "no residual",
            "evidence": "MOTION-labeled hot bands carry %.1f%% of the summed hot-band C MAD; motion-off vs motion-on page MAD %.3f vs total %.3f"
                        % (100 * mot / c_hot if c_hot else 0.0, report["motion_mad"], report["total_mad"]),
            "note": "the pinned scroll-driven gallery belongs to villa.html, which was never acquired; index.html is the acquired page"}
        report["status"] = OK
        return report
    finally:
        for s in (s_o, s_r):
            if s:
                s.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)


def _judge_numbers(truth_run_dir, rebuild_dir):
    tr = Path(truth_run_dir)
    run = store.Run.open(tr.name, tr.parent)
    res = J.measure(run, rebuild_dir)
    return {w: {k: r.get(k) for k in ("pixel_mad", "boxes_within_tol", "height_delta_px")} for w, r in res["per_width"].items()}


def pin(truth_run_dir, rebuild_dir, pinned_dir, out_json):
    """Copy the unrepaired rebuild byte for byte and record manifest, hashes and frozen-judge numbers. Refuses to overwrite."""
    pinned, out = Path(pinned_dir), Path(out_json)
    if pinned.exists() or out.exists():
        return {"status": ERROR, "reason": "pinned dir or pin file already exists; re-pinning would erase the baseline", "written": False}
    shutil.copytree(rebuild_dir, pinned)
    m = manifest(pinned)
    here = Path(__file__).resolve().parent
    doc = {"pinned_dir": str(pinned), "manifest": m, "manifest_sha256": manifest_hash(m),
           "judge_py_sha256": _sha(here / "judge.py"), "rebuild_py_sha256_at_pin": _sha(here / "rebuild.py"),
           "pinned_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "frozen_judge_per_width": _judge_numbers(truth_run_dir, pinned)}
    out.write_text(json.dumps(doc, indent=1, sort_keys=True))
    return {"status": OK, "written": True, "manifest_sha256": doc["manifest_sha256"], "files": len(m)}


def verify_pin(pinned_dir, pin_json):
    """OK, or BLOCKED (missing pinned dir / pin file), or ERROR naming the first mismatching path."""
    pinned, pj = Path(pinned_dir), Path(pin_json)
    if not pinned.is_dir() or not pj.is_file():
        return {"status": BLOCKED, "reason": "pinned dir or pin file missing"}
    want = json.loads(pj.read_text())["manifest"]
    got = manifest(pinned)
    for p in sorted(set(want) | set(got)):
        if want.get(p) != got.get(p):
            return {"status": ERROR, "reason": "manifest mismatch", "path": p}
    return {"status": OK, "files": len(got), "manifest_sha256": manifest_hash(got)}


def compare_to_pin(report, truth_run_dir, rebuild_dir, pin_json):
    """Add the frozen judge's per-width numbers of `rebuild_dir` beside the pinned pre-repair numbers (copied from the pin file)."""
    pin = json.loads(Path(pin_json).read_text())
    after = _judge_numbers(truth_run_dir, rebuild_dir)
    report["pinned_pre_repair_per_width"] = pin["frozen_judge_per_width"]
    report["pinned_manifest_sha256_pre_repair"] = pin["manifest_sha256"]
    report["frozen_judge_per_width_after"] = after
    report["pixel_mad_delta_per_width"] = {w: round(after[w]["pixel_mad"] - pin["frozen_judge_per_width"][w]["pixel_mad"], 3) for w in after}
    return report
