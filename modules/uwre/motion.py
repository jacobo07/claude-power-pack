"""Measured motion (Phase 5, plan 05-03): samplers, row builder, replay error and the one row-label function.

Observable animations are MEASURED, never guessed. A load-triggered animation is sampled with a requestAnimationFrame loop that
starts at document start (an init script registered before navigation); a scroll-driven one with scripted scrolling. Every element
is addressed by its tree ordinal: its position in the preorder walk of <body> that skips script/style/link/meta/template and does
not descend into <svg> (the same walk acquisition uses for the DOM tree), so the original and a rebuild resolve to the same node
although their <script> tags differ.

Progress is normalised 0..1 against the ORIGINAL row's measured from and to values, both curves are aligned on the interpolated
time at which progress first crosses ALIGN_P (a sub-frame estimate of the first moving sample) and compared by RMSE on a grid.
Label rules live in `label_row` and are used by the gates and by the outcome classifier alike.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import tempfile
from pathlib import Path

import numpy as np

from . import dna as D

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "skills" / "video-reverse-engineering"))
from vre.easing import NAMED, bezier, fit_segment, split_motion  # noqa: E402

BOUND = 0.03                 # VRE OBSERVED cutoff, normalised progress
ALIGN_P = 0.02
GAP_MS = 60.0     # a frame gap above this inside a measured window is a stall: that pair cannot resolve the curve and is not used
COVER = 0.9     # share of the measured window both samplings must resolve (frame gap within GAP_MS) for a pair to count
MIN_PAIRS = 2     # usable pairs a row needs before an error is reported for it
STAMP = "ts"   # frame stamp: "ts" rAF frame time, "tcb" performance.now() at the callback (when the animation libraries run)
LOAD_MS = 4000
WIDTH, HEIGHT = 1280, 900
CLOSED_CODES = ("VILLA_ACQUISITION_FAILED", "VILLA_RIGHTS_NOT_OWNED", "GSAP_ASSET_MISSING", "SCROLLTRIGGER_ASSET_MISSING")
LABELS = ("REPRODUCED", "OBSERVED_NOT_REPRODUCED", "UNSUPPORTED_NATIVE", "UNMEASURED", "INCONCLUSIVE")
PHASE_DIR = REPO / ".planning/workstreams/uwre/phases/05-video-screenshot-and-component"
RESULTS = PHASE_DIR / "motion-results.json"
ORDERED_JS = r"""
function uwreOrdered(){
  var SKIP={SCRIPT:1,STYLE:1,NOSCRIPT:1,LINK:1,META:1,TEMPLATE:1,TITLE:1,HEAD:1}, out=[];
  (function w(el){
    for (var i=0;i<el.children.length;i++){
      var c=el.children[i];
      if (SKIP[c.tagName.toUpperCase()]) continue;
      out.push(c);
      if (!(c.namespaceURI==='http://www.w3.org/2000/svg' && c.tagName.toLowerCase()==='svg')) w(c);
    }
  })(document.body);
  return out;
}
"""

LOAD_INIT_JS = "(function(){" + ORDERED_JS + r"""
  var rec = window.__uwreLoad = {frames: [], tcb: [], events: [], last: [], t0: null, done: false, n: 0};
  var mc = new MessageChannel();
  var pending = [];
  mc.port1.onmessage = function () {
    var fi = pending.shift();
    if (fi === undefined) return;
    if (document.body) {
      var els = uwreOrdered(); rec.n = Math.max(rec.n, els.length);
      for (var i = 0; i < els.length; i++) {
        var cs = getComputedStyle(els[i]), o = cs.opacity, t = cs.transform, l = rec.last[i];
        if (!l || l[0] !== o || l[1] !== t) { rec.last[i] = [o, t]; rec.events.push([fi, i, o, t]); }
      }
    }
  };
  function tick(ts){
    var tcb = performance.now();
    if (rec.t0 === null) rec.t0 = ts;
    if (ts - rec.t0 > %d) { rec.done = true; return; }
    var fi = rec.frames.length; rec.frames.push(ts); rec.tcb.push(tcb);
    pending.push(fi); mc.port2.postMessage(0);
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
})();
""" % LOAD_MS

SCROLL_JS = "(function(){" + ORDERED_JS + r"""
  window.__uwreOrdered = uwreOrdered;
})();
"""


# ------------------------------------------------------------------ results file
def load_results(path=None) -> dict:
    p = Path(path or RESULTS)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"schema": 1, "noise": {"method": 1, "method_changes": [], "aa_rmse": None, "threshold": BOUND},
            "villa": None, "library_assets": None, "rows": {}, "gates": {}}


def save_results(doc, path=None) -> None:
    p = Path(path or RESULTS)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp-%d" % os.getpid())
    tmp.write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


# ------------------------------------------------------------------ transform and series helpers
_NUM = re.compile(r"-?\d+(?:\.\d+)?(?:e-?\d+)?", re.I)


def parse_tr(s):
    """Computed transform string to (a, b, c, d, e, f)."""
    if not s or s == "none":
        return (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    v = [float(x) for x in _NUM.findall(s)]
    if s.startswith("matrix3d") and len(v) == 16:
        return (v[0], v[1], v[4], v[5], v[12], v[13])
    if s.startswith("matrix") and len(v) == 6:
        return tuple(v)
    return (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def channels(m):
    a, b, c, d, e, f = m
    det = a * d - b * c
    return {"tx": e, "ty": f, "scale": math.sqrt(abs(det)), "rot": math.degrees(math.atan2(b, a))}


CH_WEIGHT = {"tx": 1.0, "ty": 1.0, "scale": 100.0, "rot": 1.0}


def fmt_matrix(m) -> str:
    return "matrix(%s)" % ", ".join(("%.6g" % x) for x in m)


def reconstruct(raw: dict) -> dict:
    """Raw sampler output to {ordinal: {"t": ndarray, "opacity": ndarray, "tr": [str]}}; NaN / None before an element is first seen."""
    t = np.array(raw["frames"] if STAMP == "ts" else raw["tcb"], dtype=float)
    by = {}
    for fi, i, o, tr in raw["events"]:
        by.setdefault(i, []).append((fi, o, tr))
    out = {}
    for i, evs in by.items():
        op = np.full(len(t), np.nan)
        trs = [None] * len(t)
        k = 0
        cur_o, cur_t = np.nan, None
        for fi in range(len(t)):
            while k < len(evs) and evs[k][0] == fi:
                cur_o, cur_t = float(evs[k][1]), evs[k][2]
                k += 1
            op[fi] = cur_o
            trs[fi] = cur_t
        out[i] = {"t": t, "opacity": op, "tr": trs}
    return out


def channel_series(ser, prop):
    """Scalar channel candidates of one element property: {name: ndarray}."""
    if prop == "opacity":
        return {"opacity": ser["opacity"]}
    cache, cols = {}, {k: np.full(len(ser["tr"]), np.nan) for k in CH_WEIGHT}
    for i, s in enumerate(ser["tr"]):
        if s is None:
            continue
        if s not in cache:
            cache[s] = channels(parse_tr(s))
        for k in cols:
            cols[k][i] = cache[s][k]
    return cols


def dominant(cols, prop):
    if prop == "opacity":
        return "opacity"
    best, name = -1.0, None
    for k, v in cols.items():
        ok = v[~np.isnan(v)]
        if not len(ok):
            continue
        sc = float(ok.max() - ok.min()) * CH_WEIGHT[k]
        if sc > best:
            best, name = sc, k
    return name


def min_range(prop):
    return 0.02 if prop == "opacity" else 0.5


# ------------------------------------------------------------------ samplers
def sample_load(browser, url, width=WIDTH, height=HEIGHT):
    """One load sample of every element's opacity and transform from document start. Returns the raw sampler record."""
    ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
    try:
        ctx.add_init_script(LOAD_INIT_JS)
        page = ctx.new_page()
        page.goto(url, wait_until="load", timeout=45000)
        page.wait_for_function("window.__uwreLoad && window.__uwreLoad.done", timeout=LOAD_MS + 8000)
        return page.evaluate("({frames: __uwreLoad.frames, tcb: __uwreLoad.tcb, events: __uwreLoad.events, n: __uwreLoad.n})")
    finally:
        ctx.close()


def build_load_rows(raw: dict, eps_frac: float = 0.002) -> list:
    """Rows for every element property that moves for at least three frames. Each row carries its measured segment."""
    sers = reconstruct(raw)
    rows = []
    for o in sorted(sers):
        for prop in ("opacity", "transform"):
            cols = channel_series(sers[o], prop)
            ch = dominant(cols, prop)
            if ch is None:
                continue
            v = cols[ch]
            ok = ~np.isnan(v)
            if ok.sum() < 10:
                continue
            rng = float(np.nanmax(v) - np.nanmin(v))
            if rng * (CH_WEIGHT.get(ch, 1.0) if prop == "transform" else 1.0) < min_range(prop):
                continue
            t = sers[o]["t"]
            idx = np.nonzero(ok)[0]
            tt, vv = t[idx], v[idx]
            eps = eps_frac * rng
            segs = [(a, b) for a, b in split_motion(tt, vv, eps) if tt[b] - tt[a] >= 3 * 16.0]
            if not segs:
                continue
            a, b = max(segs, key=lambda s: tt[s[1]] - tt[s[0]])
            if b > a + 2 and abs(vv[a + 1] - vv[a]) > 0.25 * rng:  # a one-frame jump to the from value (immediate render), not motion
                a += 1
                while a + 1 < b and abs(vv[a + 1] - vv[a]) <= eps:  # then the last still sample of the hold before the motion
                    a += 1
            tail = np.nonzero(np.abs(vv[b:] - vv[-1]) <= 0.001 * rng)[0]  # run on to the settled value
            if len(tail) and tt[b + int(tail[0])] - tt[b] <= 1000.0:
                b += int(tail[0])
            fit = fit_segment(tt[a:b + 1], vv[a:b + 1], 1000.0)
            if fit is None:
                continue
            raw_a, raw_b = idx[a], idx[b]
            pick = (lambda i: ("%.6g" % sers[o]["opacity"][i])) if prop == "opacity" else (lambda i: fmt_matrix(parse_tr(sers[o]["tr"][i])))
            rows.append({"ord": int(o), "property": prop, "channel": ch, "eps": eps,
                         "from": pick(raw_a), "to": pick(raw_b), "from_matrix": None if prop == "opacity" else list(parse_tr(sers[o]["tr"][raw_a])),
                         "to_matrix": None if prop == "opacity" else list(parse_tr(sers[o]["tr"][raw_b])),
                         "delay_ms": round(float(tt[a]), 1), "duration_ms": round(float(tt[b] - tt[a]), 1),
                         "fit": fit.to_dict(), "segment_t": [round(float(x), 2) for x in tt[a:b + 1]],
                         "segment_v": [round(float(x), 5) for x in vv[a:b + 1]], "samples": int(b - a + 1)})
    return rows


def easing_of(fit: dict, n_points: int = 24):
    """Row easing value: a cubic-bezier string for bezier and named families; the measured curve resampled to n_points otherwise."""
    if fit["family"] in NAMED or fit["family"] == "bezier":
        bz = fit["bezier"] or NAMED["linear"]
        return "cubic-bezier(%s)" % ",".join(("%g" % x) for x in bz)
    return None


def curve_of(row) -> tuple:
    """(normalised time 0..1, progress) of a row's measured segment."""
    t = np.array(row["segment_t"], dtype=float)
    v = np.array(row["segment_v"], dtype=float)
    return (t - t[0]) / (t[-1] - t[0]), (v - v[0]) / (v[-1] - v[0])


def resampled(row, n=24):
    u, p = curve_of(row)
    g = np.linspace(0, 1, n)
    return [round(float(x), 4) for x in np.interp(g, u, p)]


def linear_deviation(row) -> float:
    u, p = curve_of(row)
    return float(np.sqrt(np.mean((p - u) ** 2)))


# ------------------------------------------------------------------ replay error
def progress(series, row):
    """Progress of one element's tracked channel against the ROW's measured from and to: (t, p). NaN before first seen."""
    cols = channel_series(series, row["property"])
    ch = row["channel"]
    v = cols[ch]
    if row["property"] == "opacity":
        v0, v1 = float(row["from"]), float(row["to"])
    else:
        v0 = channels(tuple(row["from_matrix"]))[ch]
        v1 = channels(tuple(row["to_matrix"]))[ch]
    ok = ~np.isnan(v)
    return series["t"][ok], (v[ok] - v0) / (v1 - v0)


def align_time(t, p):
    """Interpolated time at which p first crosses ALIGN_P going up, after the last sample at or below it. None when it never does."""
    low = np.nonzero(p <= ALIGN_P)[0]
    if not len(low):
        return None
    k = int(low[-1])
    if k + 1 >= len(p):
        return None
    p0, p1 = p[k], p[k + 1]
    if p1 <= p0:
        return float(t[k + 1])
    return float(t[k] + (ALIGN_P - p0) / (p1 - p0) * (t[k + 1] - t[k]))


def replay_error(ser_a, ser_b, row, grid=80):
    """RMSE of normalised progress between two samplings of one row, aligned at ALIGN_P, over the row's measured duration."""
    if ser_a is None or ser_b is None:
        return None
    ta, pa = progress(ser_a, row)
    tb, pb = progress(ser_b, row)
    if len(ta) < 3 or len(tb) < 3:
        return None
    a0, b0 = align_time(ta, pa), align_time(tb, pb)
    if a0 is None or b0 is None:
        return None
    tau = np.linspace(0.0, float(row["duration_ms"]), grid)

    def gap_at(tt_, at):
        k = np.clip(np.searchsorted(tt_, at + tau), 1, len(tt_) - 1)
        return tt_[k] - tt_[k - 1]
    valid = (gap_at(ta, a0) <= GAP_MS) & (gap_at(tb, b0) <= GAP_MS)  # pointwise: a stall hides the curve there, it is not scored
    if float(valid.mean()) < COVER or gap_at(ta, a0)[0] > GAP_MS or gap_at(tb, b0)[0] > GAP_MS:
        return None
    ya = np.interp(a0 + tau, ta, pa)
    yb = np.interp(b0 + tau, tb, pb)
    return float(np.sqrt(np.mean((ya[valid] - yb[valid]) ** 2)))


def sample_many(browser, url, n, width=WIDTH, height=HEIGHT):
    return [sample_load(browser, url, width, height) for _ in range(n)]


def construct_rows(raws: list) -> list:
    """Rows from several independent samplings of the original: per (ordinal, property) the row whose duration is the median
    (ties: lowest fit rmse), so one main-thread stall inside a tween cannot define a row. Rows seen in fewer than two runs are dropped."""
    groups = {}
    for raw in raws:
        for r in build_load_rows(raw):
            groups.setdefault((r["ord"], r["property"]), []).append(r)
    rows = []
    for key in sorted(groups):
        g = groups[key]
        if len(g) < 2:
            continue
        g = sorted(g, key=lambda r: (r["duration_ms"], r["fit"]["rmse"]))
        r = dict(g[(len(g) - 1) // 2])
        r["runs_seen"] = len(g)
        r["durations_seen"] = [x["duration_ms"] for x in g]
        rows.append(r)
    return rows


def replay_rows(rebuilt_raws, holdout_raws, rows):
    """Replay errors of a rebuilt page against the original's holdout samplings (median over pairs, per row)."""
    return summarise(pair_errors(rebuilt_raws, holdout_raws, rows))


def pair_errors(raws_a, raws_b, rows, same_runs=False):
    """Per row, the replay error of every pair (a in A, b in B); with same_runs only the pairs i < j of one list."""
    sa = [reconstruct(r) for r in raws_a]
    sb = sa if same_runs else [reconstruct(r) for r in raws_b]
    out = {}
    for r in rows:
        errs = []
        for i, x in enumerate(sa):
            for j, y in enumerate(sb):
                if same_runs and j <= i:
                    continue
                e = replay_error(x.get(r["ord"]), y.get(r["ord"]), r)
                if e is not None:
                    errs.append(e)
        out[(r["ord"], r["property"])] = errs
    return out


def summarise(errs: dict) -> dict:
    """Median pair error per row; max and mean over rows. A row with no comparable pair is listed as None."""
    per, used = {}, {}
    for k, v in errs.items():
        per["%d_%s" % k] = round(float(np.median(v)), 5) if len(v) >= MIN_PAIRS else None
        used["%d_%s" % k] = len(v)
    vals = [x for x in per.values() if x is not None]
    return {"max": round(max(vals), 5) if vals else None, "mean": round(sum(vals) / len(vals), 5) if vals else None,
            "rows": len(per), "rows_compared": len(vals), "per_row": per, "pairs_used": used}


def aa_noise(holdout_raws, rows):
    """A/A: the same statistic as the replay error, between independent samplings of the SAME page."""
    return summarise(pair_errors(holdout_raws, holdout_raws, rows, same_runs=True))


# ------------------------------------------------------------------ DNA rows
def row_id(r) -> str:
    return "l%d_%s" % (r["qi"], r["property"])


def qi_of_ordinals(dna_tree_doc) -> dict:
    """Tree ordinal (preorder, root excluded) to the acquisition `qi` of the node."""
    out, k = {}, [0]

    def go(n, root=False):
        if not root:
            out[k[0]] = n["qi"]
            k[0] += 1
        for c in n["kids"]:
            if isinstance(c, dict):
                go(c)
    go(dna_tree_doc["tree"], True)
    return out


def ordinal_of_qi(dna_tree_doc) -> dict:
    return {v: k for k, v in qi_of_ordinals(dna_tree_doc).items()}


def dna_rows(rows, qi_map, ev_id, trigger="load", viewport=WIDTH):
    """DNA motion facts for measured rows (status observed only when the fit evidence is OBSERVED)."""
    out = {}
    when = {"viewport_px": viewport}
    for r in rows:
        qi = qi_map[r["ord"]]
        fit = r["fit"]
        ob = fit["evidence"] == "OBSERVED"
        loc = "load sample, ordinal %d, %s, %d samples, fit rmse %.4f" % (r["ord"], r["property"], r["samples"], fit["rmse"])
        ez = easing_of(fit)
        ev = [D.ev(ev_id, loc)]
        mk = (lambda val, conf: D.observed(val, conf, ev, when=dict(when)))
        inf = (lambda val, conf, why: D.inferred(val, min(conf, 0.8), ev, why, when=dict(when)))
        easing_f = (mk(ez, 0.9) if ob else inf(ez, 0.7, "fit rmse %.4f above 0.03 or fewer than 8 samples" % fit["rmse"])) if ez else \
            inf(resampled(r), 0.7, "measured curve resampled to 24 points (family %s, fit rmse %.4f)" % (fit["family"], fit["rmse"]))
        out["l%d_%s" % (qi, r["property"])] = {
            "target": D.observed("body *[%d]" % qi, 0.95, [D.ev(ev_id, "ordinal %d" % r["ord"])]),
            "property": D.observed(r["property"], 0.95, ev),
            "from": mk(r["from"], 0.9), "to": mk(r["to"], 0.9),
            "duration_ms": mk(r["duration_ms"], 0.85), "delay_ms": mk(r["delay_ms"], 0.85),
            "easing": easing_f,
            "trigger": D.observed(trigger, 0.9, [D.ev(ev_id, "animation starts without scrolling")])}
    return out


# ------------------------------------------------------------------ labels
def label_row(row: dict, noise: dict | None = None):
    """The one label function. Returns a label from LABELS, or None when the row has no valid label yet (error above the bound
    with fewer than two recorded attempts of different method). `row` fields: replay_error, attempts [{method, error}], unmeasured,
    unsupported_native, reason_code."""
    if noise is not None and noise.get("aa_rmse") is not None and noise["aa_rmse"] > noise.get("threshold", BOUND):
        return "INCONCLUSIVE"
    if row.get("unmeasured"):
        return "UNMEASURED"
    err = row.get("replay_error")
    if err is None and row.get("reason_code") in CLOSED_CODES:
        return "OBSERVED_NOT_REPRODUCED"  # an engine asset that cannot be loaded: the row was measured and could not be tried (code stored)
    if row.get("unsupported_native") and err is None:
        return "UNSUPPORTED_NATIVE"
    if err is None:
        return None
    if err <= BOUND:
        return "REPRODUCED"
    methods = {a.get("method") for a in row.get("attempts", []) if a.get("method")}
    if len(methods) >= 2:
        return "OBSERVED_NOT_REPRODUCED"
    return None


# =================================================================== scroll-driven rows (plan 05-03, task 2)
SCROLL_STEPS = 48
SETTLE_CAP_MS = 3000
LAG_CAP_MS = 4000
EPS_FLOOR = 0.005            # normalised progress: smallest departure from from/to counted as movement
LAG_MIN_DELTA = 0.2          # a row needs this much progress change in the step response to have a lag
NOISE_SKIP = "SCROLL_NOISY"  # reason code of a row whose own repeat noise exceeds the bound (never a closed BLOCKED code)

SCROLL_RUN_JS = r"""
async (cfg) => {
  const els = window.__uwreOrdered();
  const T = cfg.rows.map(r => ({el: els[r.ord] || null, prop: r.property}));
  const nf = () => new Promise(r => requestAnimationFrame(r));
  const root = document.documentElement; root.style.scrollBehavior = 'auto'; document.body.style.scrollBehavior = 'auto';
  const val = (t) => { if (!t.el) return null; const cs = getComputedStyle(t.el);
    return t.prop === 'opacity' ? cs.opacity : (t.prop === 'transform' ? cs.transform : cs.clipPath); };
  const read = () => T.map(val);
  const tops = () => T.map(t => t.el ? t.el.getBoundingClientRect().top : null);
  const max = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
  const out = [];
  async function settle(cap) {
    let prev = null, same = 0; const t0 = performance.now(); let capped = false;
    for (;;) {
      await nf(); const cur = read().join('|');
      if (cur === prev) same++; else { same = 0; prev = cur; }
      if (same >= 3) break;
      if (performance.now() - t0 > cap) { capped = true; break; }
    }
    return {ms: performance.now() - t0, capped};
  }
  const positions = cfg.positions || Array.from({length: cfg.steps}, (_, i) => Math.round(i * max / (cfg.steps - 1)));
  for (const pos of positions) {
    window.scrollTo({top: pos, left: 0, behavior: 'instant'});
    const s = await settle(cfg.cap);
    out.push({pos: pos, y: window.scrollY, vals: read(), tops: tops(), settle_ms: s.ms, capped: s.capped});
  }
  return {max: max, n_els: els.length, steps: out};
}
"""

LAG_RUN_JS = r"""
async (cfg) => {
  const els = window.__uwreOrdered();
  const T = cfg.rows.map(r => ({el: els[r.ord] || null, prop: r.property}));
  const nf = () => new Promise(r => requestAnimationFrame(r));
  document.documentElement.style.scrollBehavior = 'auto'; document.body.style.scrollBehavior = 'auto';
  const val = (t) => { if (!t.el) return null; const cs = getComputedStyle(t.el);
    return t.prop === 'opacity' ? cs.opacity : (t.prop === 'transform' ? cs.transform : cs.clipPath); };
  const read = () => T.map(val);
  async function still(cap) {
    let prev = null, same = 0; const t0 = performance.now();
    for (;;) { await nf(); const cur = read().join('|'); if (cur === prev) same++; else { same = 0; prev = cur; }
      if (same >= 3 || performance.now() - t0 > cap) return; }
  }
  window.scrollTo({top: 0, left: 0, behavior: 'instant'}); await still(cfg.cap);
  const before = read();
  const t0 = performance.now(); window.scrollTo({top: cfg.pos, left: 0, behavior: 'instant'});
  const frames = [];
  let prev = null, same = 0;
  for (;;) {
    const ts = await nf(); const cur = read(); const key = cur.join('|');
    frames.push([performance.now() - t0, cur]);
    if (key === prev) same++; else { same = 0; prev = key; }
    if ((same >= 12 && performance.now() - t0 > 300) || performance.now() - t0 > cfg.cap) break;
  }
  return {pos: cfg.pos, before: before, frames: frames, ms: performance.now() - t0};
}
"""


def _row_defs(rows_meta):
    return [{"ord": r["ord"], "property": r["property"]} for r in rows_meta]


def sample_scroll(browser, url, rows_meta, positions=None, steps=SCROLL_STEPS, width=WIDTH, height=HEIGHT, settle_ms=3500):
    """One scripted scroll sweep of the tracked rows. positions None: `steps` evenly spaced positions from 0 to the maximum scroll."""
    ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
    try:
        ctx.add_init_script(SCROLL_JS)
        page = ctx.new_page()
        page.goto(url, wait_until="load", timeout=60000)
        page.wait_for_timeout(settle_ms)
        return page.evaluate(SCROLL_RUN_JS, {"rows": _row_defs(rows_meta), "positions": positions, "steps": steps, "cap": SETTLE_CAP_MS})
    finally:
        ctx.close()


def sample_lag(browser, url, rows_meta, pos, width=WIDTH, height=HEIGHT, settle_ms=3500):
    """Step response: jump from scroll 0 to `pos` and record every frame until the tracked values stop changing."""
    ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
    try:
        ctx.add_init_script(SCROLL_JS)
        page = ctx.new_page()
        page.goto(url, wait_until="load", timeout=60000)
        page.wait_for_timeout(settle_ms)
        return page.evaluate(LAG_RUN_JS, {"rows": _row_defs(rows_meta), "pos": int(pos), "cap": LAG_CAP_MS})
    finally:
        ctx.close()


def _nums(s):
    return [float(x) for x in _NUM.findall(s)] if s else []


def _inset4(s):
    """clip-path inset(...) to its four numbers (top right bottom left), expanding the one, two and three value shorthands; None otherwise."""
    if not s or not str(s).startswith("inset("):
        return None
    v = _nums(str(s).split("round")[0])
    if not 1 <= len(v) <= 4:
        return None
    t = v[0]; r = v[1] if len(v) > 1 else t; b = v[2] if len(v) > 2 else t; l = v[3] if len(v) > 3 else r
    return [t, r, b, l]


def scalar_values(prop, vals, channel=None):
    """Raw computed strings of one tracked property to (channel, ndarray with NaN where missing)."""
    n = len(vals)
    if prop == "opacity":
        return "opacity", np.array([float(v) if v not in (None, "") else np.nan for v in vals], dtype=float)
    if prop == "transform":
        cols = {k: np.full(n, np.nan) for k in CH_WEIGHT}
        for i, s in enumerate(vals):
            if s is None:
                continue
            c = channels(parse_tr(s))
            for k in cols:
                cols[k][i] = c[k]
        ch = channel or dominant(cols, "transform")
        return ch, cols[ch]
    vecs = [_inset4(v) for v in vals]
    width = max((len(v) for v in vecs if v), default=0)
    cols = {"c%d" % j: np.array([v[j] if v and len(v) > j else np.nan for v in vecs], dtype=float) for j in range(width)}
    if not cols:
        return None, np.full(n, np.nan)
    ch = channel or max(cols, key=lambda k: float(np.nanmax(cols[k]) - np.nanmin(cols[k])) if np.isfinite(cols[k]).any() else -1.0)
    return ch, cols[ch]


def _matrix_of(prop, ch, v_raw):
    return list(parse_tr(v_raw)) if prop == "transform" else None


def _pin_range(tops, pos, tol_px):
    """Longest run of adjacent steps where the element's rect top stays within tol_px while scroll advances, as
    (first_pos, last_pos, steps) or None. Requires at least one step where the top moved, so an element fixed all along is not 'pinned'."""
    t = np.array([x if x is not None else np.nan for x in tops], dtype=float)
    if np.isnan(t).any() or len(t) < 3:
        return None
    moved = np.abs(np.diff(t)) > tol_px
    if not moved.any():
        return None
    best, i = None, 0
    n = len(t)
    while i < n - 1:
        if abs(t[i + 1] - t[i]) <= tol_px and pos[i + 1] > pos[i]:
            j = i
            while j + 1 < n and abs(t[j + 1] - t[i]) <= tol_px and pos[j + 1] > pos[j]:
                j += 1
            if j - i >= 2 and (best is None or j - i > best[2]):
                best = (int(pos[i]), int(pos[j]), j - i)
            i = j + 1
        else:
            i += 1
    return best


def build_scroll_rows(raw1, raw2, meta, tol_px=2.0):
    """Scroll rows from one sweep (raw1) and its repeat on the same positions (raw2, the noise)."""
    pos = np.array([s["pos"] for s in raw1["steps"]], dtype=float)
    out = []
    for j, m in enumerate(meta):
        prop = m["property"]
        v1raw = [s["vals"][j] for s in raw1["steps"]]
        v2raw = [s["vals"][j] for s in raw2["steps"]]
        base = {"ord": m["ord"], "qi": m["qi"], "property": prop, "row_id": m["row_id"]}
        ch, v1 = scalar_values(prop, v1raw)
        if ch is None or np.isnan(v1).any():
            out.append({**base, "unmeasured": True, "reason_code": "ELEMENT_ABSENT", "reason": "element or value missing in the sweep"})
            continue
        _, v2 = scalar_values(prop, v2raw, ch)
        v0, v9 = float(v1[0]), float(v1[-1])
        rng = v9 - v0
        if abs(rng) * (CH_WEIGHT.get(ch, 1.0) if prop == "transform" else 1.0) < min_range(prop):
            out.append({**base, "unmeasured": True, "reason_code": "NO_NET_CHANGE", "reason": "first and last scroll position give the same value (|delta| %.4g)" % abs(rng)})
            continue
        p1, p2 = (v1 - v0) / rng, (v2 - v0) / rng
        eps = max(EPS_FLOOR, float(np.nanmax(np.abs(p1 - p2))))
        dep = np.nonzero(np.abs(p1) > eps)[0]
        arr = np.nonzero(np.abs(p1 - 1.0) > eps)[0]
        if not len(dep):
            out.append({**base, "unmeasured": True, "reason_code": "NO_MOVEMENT", "reason": "never leaves its from value by more than eps %.4f" % eps})
            continue
        a = max(0, int(dep[0]) - 1)
        b = min(len(pos) - 1, int(arr[-1]) + 1) if len(arr) else a + 1
        if b <= a:
            b = min(len(pos) - 1, a + 1)
        seg_p = p1[a:b + 1]
        fit = fit_segment(pos[a:b + 1], v1[a:b + 1], 1000.0) if (b - a) >= 2 else None
        pin = _pin_range([s["tops"][j] for s in raw1["steps"]], pos, tol_px)
        out.append({**base, "channel": ch, "eps": eps, "noise": float(np.nanmax(np.abs(p1 - p2))),
                    "from": v1raw[0], "to": v1raw[-1],
                    "from_matrix": _matrix_of(prop, ch, v1raw[0]), "to_matrix": _matrix_of(prop, ch, v1raw[-1]),
                    "start_px": int(pos[a]), "end_px": int(pos[b]), "start_idx": a, "end_idx": b,
                    "curve_pos": [int(x) for x in pos[a:b + 1]], "curve_p": [round(float(x), 5) for x in seg_p],
                    "fit": fit.to_dict() if fit else None, "samples": int(b - a + 1),
                    "unsettled_steps": int(sum(1 for s in raw1["steps"] if s["capped"])),
                    "pin": ({"start_px": pin[0], "end_px": pin[1], "steps": pin[2], "tol_px": tol_px} if pin else None)})
    return out


def scroll_progress(raw, row):
    """(positions, progress) of a measured row in another sweep, progress against the ROW's from and to values."""
    j = row["_j"]
    vals = [s["vals"][j] for s in raw["steps"]]
    prop = row["property"]
    ch, v = scalar_values(prop, vals, row["channel"])
    if prop == "opacity":
        v0, v1 = float(row["from"]), float(row["to"])
    elif prop == "transform":
        v0 = channels(tuple(row["from_matrix"]))[ch]
        v1 = channels(tuple(row["to_matrix"]))[ch]
    else:
        _, fv = scalar_values(prop, [row["from"], row["to"]], ch)
        v0, v1 = float(fv[0]), float(fv[1])
    return np.array([s["pos"] for s in raw["steps"]], dtype=float), (v - v0) / (v1 - v0)


def scroll_error(raw_a, raw_b, row):
    """RMSE of settled progress between two sweeps over the holdout positions inside the row's active range; on a range holding
    fewer than 2 positions, over every position."""
    pa, ya = scroll_progress(raw_a, row)
    pb, yb = scroll_progress(raw_b, row)
    pos = np.union1d(pa, pb)
    lo, hi = row["start_px"], row["end_px"]
    sel = pos[(pos >= lo) & (pos <= hi)]
    if len(sel) < 2:
        sel = pos
    ia = np.interp(sel, pa, ya)
    ib = np.interp(sel, pb, yb)
    if np.isnan(ia).any() or np.isnan(ib).any():
        return None
    return float(np.sqrt(np.mean((ia - ib) ** 2)))


def scroll_pairs(raws_a, raws_b, rows, same=False):
    out = {}
    for r in rows:
        errs = []
        for i, a in enumerate(raws_a):
            for j, b in enumerate(raws_b):
                if same and j <= i:
                    continue
                e = scroll_error(a, b, r)
                if e is not None:
                    errs.append(e)
        out[r["row_id"]] = errs
    return out


def scroll_summary(errs):
    per = {k: (round(float(np.median(v)), 5) if v else None) for k, v in errs.items()}
    vals = [x for x in per.values() if x is not None]
    return {"max": round(max(vals), 5) if vals else None, "mean": round(sum(vals) / len(vals), 5) if vals else None,
            "rows": len(per), "rows_compared": len(vals), "per_row": per, "pairs_used": {k: len(v) for k, v in errs.items()}}


def lag_of(lagraw, row):
    """Time (ms) the row needs to reach 95 percent of its final value after the jump; None when the jump moved it by less than
    LAG_MIN_DELTA of its progress range."""
    j = row["_j"]
    prop = row["property"]
    frames = lagraw["frames"]
    t = np.array([f[0] for f in frames])
    ch, v = scalar_values(prop, [f[1][j] for f in frames], row["channel"])
    _, b = scalar_values(prop, [lagraw["before"][j]], row["channel"])
    if np.isnan(v).any() or np.isnan(b).any():
        return None
    v_before, v_final = float(b[0]), float(v[-1])
    if prop == "opacity":
        span = abs(float(row["to"]) - float(row["from"]))
    elif prop == "transform":
        span = abs(channels(tuple(row["to_matrix"]))[ch] - channels(tuple(row["from_matrix"]))[ch])
    else:
        _, fv = scalar_values(prop, [row["from"], row["to"]], ch)
        span = abs(float(fv[1]) - float(fv[0]))
    delta = v_final - v_before
    if span <= 0 or abs(delta) < LAG_MIN_DELTA * span:
        return None
    reached = np.nonzero(np.abs(v - v_before) >= 0.95 * abs(delta))[0]
    # the frame sequence is monotonic towards the final value for tweened rows; take the first frame from which it stays within 5 percent
    off = np.nonzero(np.abs(v - v_final) > 0.05 * abs(delta))[0]
    k = int(off[-1]) + 1 if len(off) else 0
    if k >= len(t):
        return None
    return float(t[k])


def lag_rows(lagraws, rows):
    """Per row: median lag over repeats, the largest spread between repeats and the repeats themselves (None = row did not move enough)."""
    out = {}
    for r in rows:
        vals = [lag_of(x, r) for x in lagraws]
        got = [x for x in vals if x is not None]
        out[r["row_id"]] = {"repeats_ms": [None if x is None else round(x, 1) for x in vals],
                            "lag_ms": round(float(np.median(got)), 1) if len(got) == len(vals) and got else None,
                            "spread_ms": round(max(got) - min(got), 1) if len(got) >= 2 else None}
    return out


def scroll_meta(dna, tree_doc):
    """Tracked scroll rows of a run DNA: [{row_id, qi, ord, property}] for rows whose target is a node of the 1280 tree."""
    qmap = ordinal_of_qi(tree_doc)
    out = []
    for k in sorted(dna.get("motion") or {}):
        r = dna["motion"][k]
        if not isinstance(r, dict) or (r.get("trigger") or {}).get("value") != "scroll":
            continue
        m = re.match(r"^body \*\[(\d+)\]$", str((r.get("target") or {}).get("value")))
        prop = (r.get("property") or {}).get("value")
        if not m or int(m.group(1)) not in qmap or prop not in ("opacity", "transform", "clip-path"):
            continue
        out.append({"row_id": k, "qi": int(m.group(1)), "ord": qmap[int(m.group(1))], "property": prop})
    return out


def scroll_easing(row):
    """Easing value of a scroll row: cubic-bezier string for a fitted bezier or named family, else the measured curve resampled."""
    f = row.get("fit")
    if f and (f["family"] in NAMED or f["family"] == "bezier"):
        return easing_of(f), f["evidence"] == "OBSERVED"
    pos = np.array(row["curve_pos"], dtype=float)
    p = np.array(row["curve_p"], dtype=float)
    u = (pos - pos[0]) / (pos[-1] - pos[0])
    g = np.linspace(0, 1, 24)
    return [round(float(x), 4) for x in np.interp(g, u, p)], False


def apply_scroll_dna(dna, rows, ev_samples, ev_rows, viewport=WIDTH):
    """Write the measured easing of scroll rows into the run DNA (timing in ms stays unknown: scroll rows have no time base).
    Returns the ids updated."""
    done = []
    when = {"viewport_px": viewport}
    for r in rows:
        if r.get("unmeasured"):
            continue
        row = dna["motion"][r["row_id"]]
        ez, obs = scroll_easing(r)
        loc = "scroll sweep, ordinal %d, %s, %d samples between scroll %d and %d px%s" % (
            r["ord"], r["property"], r["samples"], r["start_px"], r["end_px"],
            ", fit rmse %.4f" % r["fit"]["rmse"] if r.get("fit") else ", no fit (fewer than 3 samples)")
        ev = [D.ev(ev_samples, loc), D.ev(ev_rows, r["row_id"])]
        row["easing"] = D.observed(ez, 0.85, ev, when=dict(when)) if obs else D.inferred(
            ez, 0.7, ev, "fit rmse %.4f above 0.03, fewer than 8 samples or no named family; curve is the measured settled progress" % (
                r["fit"]["rmse"] if r.get("fit") else float("nan")) if r.get("fit") else "measured settled progress, fewer than 3 samples in the active range", when=dict(when))
        row["trigger"] = D.observed("scroll", 0.9, [D.ev(ev_samples, "scripted scroll sweep")], when=dict(when))
        done.append(r["row_id"])
    return done


# =================================================================== outcome classifier (UWRE-12)
GATE_NAMES = tuple("V-UWRE-P5C-MO-%02d" % i for i in range(1, 11)) + ("V-UWRE-P5C-DOC-01",)
CLASSES = {"O1": ("REPRODUCED", "DONE-WITH-LIMITS", 0), "O2": ("MEASURED_PARTIAL", "DONE-WITH-LIMITS", 0),
           "O3": ("VILLA_BLOCKED", "EXPERIMENTAL", 3), "O4": ("ENGINE_ASSET_BLOCKED", "EXPERIMENTAL", 3),
           "O5": ("INSTRUMENT_NOISY", "BLOCKED", 1)}
VILLA_CODES = ("VILLA_ACQUISITION_FAILED", "VILLA_RIGHTS_NOT_OWNED")
ENGINE_CODES = ("GSAP_ASSET_MISSING", "SCROLLTRIGGER_ASSET_MISSING")


def recomputed_labels(res):
    """({row id: label}, [problems]) with every label recomputed from the stored numbers by `label_row`; a stored label that
    disagrees, or a row without a valid label, is a problem."""
    labels, problems = {}, []
    for rid, e in sorted((res.get("rows") or {}).items()):
        noise = res.get("scroll_noise") if e.get("trigger") == "scroll" else res.get("noise")
        lab = label_row(e, noise)
        labels[rid] = lab
        if lab is None:
            problems.append("%s: no valid label (replay error %s with %d recorded attempts)" % (rid, e.get("replay_error"), len(e.get("attempts", []))))
        elif "label" in e and e["label"] != lab:
            problems.append("%s: stored label %s disagrees with the recomputed %s" % (rid, e["label"], lab))
    return labels, problems


def classify(res, expect_exit=None):
    """(class or "UNCLASSIFIED", detail dict). Priority O5, O3, O4, O2, O1."""
    gates = res.get("gates") or {}
    labels, problems = recomputed_labels(res)
    if problems:
        return "UNCLASSIFIED", {"why": "; ".join(problems[:4])}
    fails = sorted(n for n, g in gates.items() if g.get("result") == "FAIL")
    blocked = {n: g for n, g in gates.items() if g.get("result") == "BLOCKED"}
    for nz, gname in ((res.get("noise") or {}, "V-UWRE-P5C-MO-01"), (res.get("scroll_noise") or {}, "V-UWRE-P5C-MO-06")):
        aa = nz.get("aa_rmse")
        if aa is not None and aa > nz.get("threshold", BOUND):
            g = gates.get(gname, {})
            if len(nz.get("method_changes", [])) == 1 and g.get("result") == "FAIL" and "INCONCLUSIVE" in str(g.get("detail", "")):
                return _expect("O5", expect_exit, {"noise": aa, "gate": gname, "method_change": nz["method_changes"][0]["text"]})
            return "UNCLASSIFIED", {"why": "A/A %.5f above the bound without exactly one recorded method change and an INCONCLUSIVE gate FAIL" % aa}
    if fails:
        return "UNCLASSIFIED", {"why": "gate FAIL outside O5: %s" % fails}
    bad = {n: g.get("code") for n, g in blocked.items() if g.get("code") not in CLOSED_CODES}
    if bad:
        return "UNCLASSIFIED", {"why": "BLOCKED with an unlisted code: %s" % bad}
    missing = [n for n in GATE_NAMES if n not in gates]
    if missing:
        return "UNCLASSIFIED", {"why": "gates not recorded: %s" % missing}
    villa = res.get("villa") or {}
    codes = {n: g["code"] for n, g in blocked.items()}
    if villa.get("status") == "FAILED" and villa.get("code") in VILLA_CODES:
        want = {"V-UWRE-P5C-MO-06", "V-UWRE-P5C-MO-07", "V-UWRE-P5C-MO-08"}
        if set(codes) == want and set(codes.values()) == {villa["code"]}:
            return _expect("O3", expect_exit, {"code": villa["code"], "first_error": villa.get("first_error")})
        return "UNCLASSIFIED", {"why": "villa failed but BLOCKED set is %s" % sorted(codes)}
    if villa.get("status") != "OK":
        return "UNCLASSIFIED", {"why": "villa record missing or neither OK nor FAILED with a villa code"}
    if codes:
        if set(codes) == {"V-UWRE-P5C-MO-08"} and codes["V-UWRE-P5C-MO-08"] in ENGINE_CODES:
            coded = sorted(r for r, e in res["rows"].items() if e.get("reason_code") in ENGINE_CODES)
            if not coded:
                return "UNCLASSIFIED", {"why": "MO-08 BLOCKED but no row carries the engine reason code"}
            return _expect("O4", expect_exit, {"code": codes["V-UWRE-P5C-MO-08"], "rows_with_code": coded})
        return "UNCLASSIFIED", {"why": "BLOCKED set %s matches no class" % codes}
    vals = set(labels.values())
    if not vals or "INCONCLUSIVE" in vals:
        return "UNCLASSIFIED", {"why": "no rows or inconclusive rows outside O5"}
    partial = sorted(r for r, l in labels.items() if l in ("OBSERVED_NOT_REPRODUCED", "UNSUPPORTED_NATIVE"))
    if "UNSUPPORTED_NATIVE" in vals and res.get("library_assets") is None:
        return "UNCLASSIFIED", {"why": "UNSUPPORTED_NATIVE rows without the gsap attempt recorded"}
    if partial:
        return _expect("O2", expect_exit, {"rows": partial})
    if vals <= {"REPRODUCED", "UNMEASURED"} and "REPRODUCED" in vals:
        return _expect("O1", expect_exit, {"rows": sorted(r for r, l in labels.items() if l == "REPRODUCED")})
    return "UNCLASSIFIED", {"why": "labels %s match no class" % sorted(vals)}


def _expect(cls, expect_exit, detail):
    want = CLASSES[cls][2]
    if expect_exit is not None and expect_exit != want:
        return "UNCLASSIFIED", {"why": "--expect-exit %d disagrees with class %s (gate-file exit %d)" % (expect_exit, cls, want)}
    return cls, detail


def outcome_cli(target, results_path=None, expect_exit=None) -> int:
    if target != "UWRE-12":
        print("UNCLASSIFIED unknown claim %r" % target)
        return 1
    p = Path(results_path) if results_path else RESULTS
    if not p.exists():
        print("UNCLASSIFIED no results file at %s" % p)
        return 1
    try:
        res = load_results(p)
        cls, detail = classify(res, expect_exit)
    except (ValueError, KeyError, TypeError) as e:
        print("UNCLASSIFIED results file unreadable: %s: %s" % (type(e).__name__, e))
        return 1
    if cls == "UNCLASSIFIED":
        print("UNCLASSIFIED %s" % detail.get("why"))
        return 1
    name, status, _ = CLASSES[cls]
    print("%s %s" % (cls, status))
    print("# %s %s" % (name, json.dumps(detail, sort_keys=True)))
    return 0
