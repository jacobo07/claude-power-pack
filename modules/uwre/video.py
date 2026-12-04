"""Video mode (Phase 5, plan 05-04, UWRE-09): a known-truth screen recording to a geometry-only site.

Stages: route (reads the 05-03 outcome class, never recomputes it), record (CDP screencast of the owned fixture, constant 30 fps,
three deterministic variants), probe and ingest (ffprobe first, caps, timeouts), screen quad and camera channel, plateau stills,
scroll offsets, fixed overlays, stitching, the 05-02 screenshot pipeline, channel separation, UI motion rows recovered from
frames and replayed through the 05-03 emitter and sampler, mobile inference on request.

Stated limits (fixed before measuring): pixels cannot recover inline DOM boxes or text, so the frozen box and pixel thresholds are
expected to be missed; OCR is unavailable on this host and text tracking is not attempted; the match level is null, LOOKS-SAME or
MOVES-SAME only by its stated rule and never reads as identity. Media live outside git under ~/missions/uwre-data/video.
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from . import judge as J, motion as M, store

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "skills" / "video-reverse-engineering"))
from vre import media as VM  # noqa: E402
from vre.easing import fit_segment  # noqa: E402

DATA = Path(os.path.expanduser("~/missions/uwre-data"))
MEDIA = DATA / "video"
FIXTURE = DATA / "gp1" / "Inmobiliaria Lujo Template #1"
PHASE_DIR = M.PHASE_DIR
FPS = 30
VIEW_W, VIEW_H = 1280, 900   # deviation from the plan text (1280x720): the truth run fx2 was captured at height 900 and the page has viewport-height sections, so only a 900-high recording is comparable (a 720 recording gave a 497 px page-height difference, recorded in EVIDENCE)
SETTLE_MS = 3500
REST_MS = 1000
HOLD_MS = 1200
SCROLL_STOPS = (600, 1200, 1800, None)       # None = page bottom
MAX_FRAMES = 1800
MAX_DURATION_S = 120.0
PROBE_TIMEOUT = 30
CANVAS = (14, 22, 30)                          # BGR-agnostic dark canvas of the filmed-screen variants (distinct from the fixture's colours)
CANVAS_W, CANVAS_H = 1920, 1080
BLOCKED_CODES = ("MOTION_INSTRUMENT_NOISY",)
ROUTES = {"O1": "MEASURE", "O2": "MEASURE", "O3": "MEASURE", "O4": "MEASURE", "O5": "BLOCKED_NOISY"}
SWAY_AMP = (6.0, 4.0)                          # known camera sway amplitude in px (x, y)
SWAY_HZ = (0.55, 0.8)
PERSPECTIVE_QUAD = [(300.0, 150.0), (1530.0, 210.0), (1470.0, 905.0), (250.0, 830.0)]   # base quad on the 1920x1080 canvas, before scale/rotation
PERSPECTIVE_SCALE, PERSPECTIVE_ROT_DEG = 0.94, 2.5


TC_CELLS, TC_CELL_PX = 16, 6
TC_REGION = (0, 0, TC_CELLS * TC_CELL_PX, TC_CELL_PX)   # x, y, w, h of the burnt-in frame counter (recorder instrumentation, outside <body>)
TC_JS = r"""(function(){
  var N=%d, W=%d, box=document.createElement('div'), cells=[];
  box.id='__uwre_tc'; box.setAttribute('aria-hidden','true');
  box.style.cssText='position:fixed;left:0;top:0;width:'+(N*W)+'px;height:'+W+'px;z-index:2147483647;pointer-events:none;display:flex;background:#000';
  for (var i=0;i<N;i++){var c=document.createElement('i');c.style.cssText='flex:0 0 '+W+'px;height:'+W+'px;background:#000';box.appendChild(c);cells.push(c);}
  window.__tc={ts:[],n:0};
  function tick(ts){
    if(!box.parentNode && document.documentElement) document.documentElement.appendChild(box);
    var n=window.__tc.n++; window.__tc.ts.push(ts);
    for (var i=0;i<N-1;i++) cells[i].style.background=((n>>i)&1)?'#fff':'#000';
    cells[N-1].style.background='#fff';
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
})();""" % (TC_CELLS, TC_CELL_PX)


class PreconditionError(Exception):
    """The 05-03 classifier could not classify: this plan stops, nothing is recorded."""


class VideoRejected(Exception):
    """A non-video, truncated or over-cap input: reported as BLOCKED with the ffprobe message."""


def sha256_file(p) -> str:
    return store.sha256_file(p)


# ------------------------------------------------------------------ route
def results_rc(res: dict) -> int:
    """Gate-file exit derived from stored per-gate results by the 05-03 rule: 0 all PASS, 1 any FAIL, else 3."""
    vals = [g.get("result") for g in (res.get("gates") or {}).values()]
    if any(v == "FAIL" for v in vals):
        return 1
    return 0 if vals and all(v == "PASS" for v in vals) else 3


def motion_route(results_path=None, timeout=60) -> dict:
    """Read the 05-03 class through the real classifier subprocess and map it to a route. Never recomputes a class, never writes the
    results file, never reruns a 05-03 gate. Raises PreconditionError when the classifier exits non-zero or the stored results contradict MEASURE."""
    path = Path(results_path) if results_path else M.RESULTS
    res = json.loads(path.read_text(encoding="utf-8"))
    rc = results_rc(res)
    cmd = [sys.executable, "-I", str(REPO / "tools" / "uwre_motion.py"), "--outcome", "UWRE-12", "--results", str(path), "--expect-exit", str(rc)]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=str(REPO))
    if p.returncode != 0:
        raise PreconditionError("05-03 classifier exited %d: %s" % (p.returncode, (p.stdout + p.stderr).strip()[:300]))
    first = p.stdout.strip().splitlines()[0].split()
    cls, status = first[0], (first[1] if len(first) > 1 else "")
    if cls not in ROUTES:
        raise PreconditionError("classifier printed an unknown class %r" % cls)
    route = ROUTES[cls]
    gates = res.get("gates") or {}
    if route == "MEASURE":
        bad = [g for g in ("V-UWRE-P5C-MO-0%d" % i for i in range(1, 6)) if (gates.get(g) or {}).get("result") != "PASS"]
        if bad:
            raise PreconditionError("class %s routes MEASURE but %s are not PASS in the stored results" % (cls, bad))
    return {"class": cls, "status": status, "route": route, "aa_rmse": (res.get("noise") or {}).get("aa_rmse"),
            "classifier_rc": p.returncode, "expect_exit": rc, "results": str(path)}


# ------------------------------------------------------------------ probe and ingest
def probe(path, timeout=PROBE_TIMEOUT) -> dict:
    """ffprobe first, caps on frames and duration, bounded by a timeout. Returns the probe dict plus the decoded frame count."""
    p = Path(path)
    if not p.is_file() or p.stat().st_size == 0:
        raise VideoRejected("no such file or empty: %s" % p.name)
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(p)], capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise VideoRejected("ffprobe timed out after %ds" % timeout)
    if r.returncode != 0:
        raise VideoRejected("ffprobe: " + r.stderr.decode(errors="replace").strip()[-300:])
    try:
        pr = VM.probe(p)
    except VM.MediaError as e:
        raise VideoRejected(str(e)[-300:])
    if pr.packets > MAX_FRAMES or pr.duration_s > MAX_DURATION_S:
        raise VideoRejected("over cap: %d packets, %.1f s (caps %d frames, %.0f s)" % (pr.packets, pr.duration_s, MAX_FRAMES, MAX_DURATION_S))
    frames = decode_count(p, timeout)
    try:
        declared = int(json.loads(r.stdout.decode() or "{}")["streams"][0].get("nb_frames") or 0)
    except (ValueError, KeyError, IndexError):
        declared = 0
    if declared and declared != frames:   # a truncated file with its index intact declares more frames than it can decode
        raise VideoRejected("truncated or damaged: container declares %d frames, %d decode" % (declared, frames))
    d = pr.to_dict()
    d["decoded_frames"] = frames
    d["packets_equal_decoded"] = frames == pr.packets
    return d


def decode_count(path, timeout=PROBE_TIMEOUT * 4) -> int:
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(path)],
                           capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise VideoRejected("frame count timed out")
    s = r.stdout.decode().strip().strip(",")
    if r.returncode != 0 or not s.isdigit():
        raise VideoRejected("frame count failed: " + r.stderr.decode(errors="replace").strip()[-200:])
    return int(s)


def read_frames(path, cap=MAX_FRAMES, timeout=240):
    """Decode every frame as BGR uint8 (cv2). The cap is checked first by probe(); here a hard stop at cap frames."""
    import cv2
    cap_ = cv2.VideoCapture(str(path))
    out = []
    t0 = time.time()
    try:
        while len(out) < cap:
            ok, f = cap_.read()
            if not ok:
                break
            out.append(f)
            if time.time() - t0 > timeout:
                raise VideoRejected("decode timed out")
    finally:
        cap_.release()
    return out


# ------------------------------------------------------------------ recording
def _encode(frames, path, crf, fps=FPS):
    """frames: list of BGR uint8 of identical size. H.264, yuv420p, constant frame rate."""
    h, w = frames[0].shape[:2]
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (w, h), "-r", str(fps), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-r", str(fps), "-vsync", "cfr", "-movflags", "+faststart", str(path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for f in frames:
            p.stdin.write(np.ascontiguousarray(f).tobytes())
        p.stdin.close()
        err = p.stderr.read().decode(errors="replace")
        rc = p.wait(timeout=300)
    finally:
        if p.poll() is None:
            p.kill()
    if rc != 0:
        raise RuntimeError("ffmpeg encode failed: " + err[-300:])


def resample_constant(ts_ms, frames, fps=FPS, t_start=None, t_end=None):
    """Nearest-preceding-frame resample of timestamped frames to a constant frame rate. Returns (grid_ms, frames)."""
    ts = np.asarray(ts_ms, float)
    t0 = ts[0] if t_start is None else t_start
    t1 = ts[-1] if t_end is None else t_end
    n = int(math.floor((t1 - t0) * fps / 1000.0)) + 1
    grid = t0 + np.arange(n) * 1000.0 / fps
    idx = np.clip(np.searchsorted(ts, grid, side="right") - 1, 0, len(ts) - 1)
    return grid, [frames[i] for i in idx]


def similarity_quad(quad, scale, rot_deg, cx=CANVAS_W / 2, cy=CANVAS_H / 2):
    q = np.array(quad, float)
    c = np.array([cx, cy])
    a = math.radians(rot_deg)
    R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    return ((q - c) * scale) @ R.T + c


def warp_onto_canvas(frame, quad, canvas=(CANVAS_W, CANVAS_H)):
    import cv2
    h, w = frame.shape[:2]
    src = np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float32)
    H = cv2.getPerspectiveTransform(src, np.array(quad, np.float32))
    bg = np.empty((canvas[1], canvas[0], 3), np.uint8)
    bg[:] = CANVAS
    return cv2.warpPerspective(frame, H, canvas, dst=bg, flags=cv2.INTER_AREA if False else cv2.INTER_LINEAR, borderMode=cv2.BORDER_TRANSPARENT)


def sway_offset(t_s):
    return (SWAY_AMP[0] * math.sin(2 * math.pi * SWAY_HZ[0] * t_s), SWAY_AMP[1] * math.sin(2 * math.pi * SWAY_HZ[1] * t_s + 0.7))


def make_variants(frames, out_dir, tag):
    """Deterministic variants of one constant-fps frame list: perspective, camera sway, crf30."""
    out = {}
    q0 = similarity_quad(PERSPECTIVE_QUAD, PERSPECTIVE_SCALE, PERSPECTIVE_ROT_DEG)
    persp = [warp_onto_canvas(f, q0) for f in frames]
    p = Path(out_dir) / ("%s-perspective.mp4" % tag)
    _encode(persp, p, 12)
    out["perspective"] = {"path": str(p), "sha256": sha256_file(p), "quad": q0.tolist(), "canvas": [CANVAS_W, CANVAS_H], "canvas_bgr": list(CANVAS),
                          "scale": PERSPECTIVE_SCALE, "rotation_deg": PERSPECTIVE_ROT_DEG, "base_quad": [list(x) for x in PERSPECTIVE_QUAD]}
    sway, offs = [], []
    for k, f in enumerate(frames):
        dx, dy = sway_offset(k / FPS)
        offs.append([dx, dy])
        sway.append(warp_onto_canvas(f, q0 + np.array([dx, dy])))
    p = Path(out_dir) / ("%s-sway.mp4" % tag)
    _encode(sway, p, 12)
    out["sway"] = {"path": str(p), "sha256": sha256_file(p), "quad": q0.tolist(), "canvas": [CANVAS_W, CANVAS_H], "amplitude_px": list(SWAY_AMP), "hz": list(SWAY_HZ),
                   "per_frame_offset_px": offs, "canvas_bgr": list(CANVAS)}
    p = Path(out_dir) / ("%s-crf30.mp4" % tag)
    _encode(frames, p, 30)
    out["crf30"] = {"path": str(p), "sha256": sha256_file(p), "crf": 30}
    return out


def record(out_dir, route=None, site_dir=None, scroll=True, variants=True, tag="plain", results_path=None, settle_ms=SETTLE_MS, rest_ms=REST_MS, hold_ms=HOLD_MS) -> dict:
    """Record the owned fixture (or a synthetic page outside the repository, for controls) as a constant-30-fps H.264 mp4 plus variants.
    Returns the truth dict (also written to out_dir/truth.json)."""
    import cv2
    from playwright.sync_api import sync_playwright
    route = route or motion_route(results_path)
    site_dir = Path(site_dir) if site_dir else FIXTURE
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    measure = route["route"] == "MEASURE"
    srv, port = J.serve(site_dir)
    shots, t_nav, ack_errors = [], {}, []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            try:
                ctx = br.new_context(viewport={"width": VIEW_W, "height": VIEW_H}, device_scale_factor=1)
                ctx.add_init_script(TC_JS)
                if measure:
                    ctx.add_init_script(M.LOAD_INIT_JS)
                page = ctx.new_page()
                cdp = ctx.new_cdp_session(page)

                def on_frame(ev):
                    shots.append((float(ev["metadata"]["timestamp"]) * 1000.0, ev["data"]))
                    try:
                        cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
                    except Exception as e:  # a lost ack only stops the stream early; counted and reported to stderr
                        ack_errors.append(repr(e))
                cdp.on("Page.screencastFrame", on_frame)
                cdp.send("Page.startScreencast", {"format": "png", "everyNthFrame": 1})
                page.goto("http://127.0.0.1:%d/index.html" % port, wait_until="load", timeout=45000)
                origin = page.evaluate("performance.timeOrigin")
                t_nav["origin_ms"] = origin
                page.wait_for_function("performance.now() >= %d" % settle_ms, timeout=settle_ms + 10000)
                settle_epoch = origin + settle_ms
                page.wait_for_timeout(rest_ms)
                rest_end = page.evaluate("Date.now()")
                height = page.evaluate("document.documentElement.scrollHeight")
                rects = None
                if measure:
                    page.add_script_tag(content=M.ORDERED_JS)
                    rects = page.evaluate("uwreOrdered().map(function(e,i){var r=e.getBoundingClientRect();return [i,e.tagName,[r.left,r.top+window.scrollY,r.width,r.height]]})")
                schedule = [{"stop": 0, "scroll_y": 0, "at_ms": float(settle_epoch + rest_ms - rest_ms), "hold_ms": rest_ms}]
                if scroll:
                    mx = height - VIEW_H
                    for s in SCROLL_STOPS:
                        y = mx if s is None else min(s, mx)
                        at = page.evaluate("(y)=>{window.scrollTo({top:y,behavior:'instant'});return Date.now()}", y)
                        sy = page.evaluate("window.scrollY")
                        page.wait_for_timeout(hold_ms)
                        schedule.append({"stop": len(schedule), "scroll_y": sy, "at_ms": float(at), "hold_ms": hold_ms})
                end_epoch = page.evaluate("Date.now()")
                tc_ts = page.evaluate("window.__tc.ts")
                sampler = None
                if measure:
                    page.wait_for_function("window.__uwreLoad && window.__uwreLoad.done", timeout=M.LOAD_MS + 8000)
                    sampler = page.evaluate("({frames: __uwreLoad.frames, tcb: __uwreLoad.tcb, events: __uwreLoad.events, n: __uwreLoad.n})")
                    pass
                cdp.send("Page.stopScreencast")
            finally:
                br.close()
    finally:
        srv.shutdown()
    if ack_errors:
        print("screencast ack errors: %d (first: %s)" % (len(ack_errors), ack_errors[0]), file=sys.stderr)
    if len(shots) < 10:
        raise RuntimeError("screencast delivered %d frames" % len(shots))
    ts = [s[0] for s in shots]
    imgs = [cv2.imdecode(np.frombuffer(base64.b64decode(s[1]), np.uint8), cv2.IMREAD_COLOR) for s in shots]
    grid, frames = resample_constant(ts, imgs, FPS, t_start=ts[0], t_end=max(ts[-1], end_epoch))
    if len(frames) > MAX_FRAMES:
        raise RuntimeError("recording over the frame cap")
    mp4 = out / ("%s.mp4" % tag)
    _encode(frames, mp4, 10)
    truth = {"tag": tag, "motion_class": route["class"], "route": route["route"], "class_status": route["status"], "fps": FPS,
             "screencast_clock": "epoch ms (CDP Page.screencastFrame metadata.timestamp)", "t0_ms": float(grid[0]), "frames": len(frames),
             "raw_screencast_frames": len(shots), "viewport": [VIEW_W, VIEW_H], "full_page_height": height, "time_origin_ms": t_nav["origin_ms"],
             "entrance_window_ms": [t_nav["origin_ms"], t_nav["origin_ms"] + settle_ms], "rest_window_ms": [t_nav["origin_ms"] + settle_ms, t_nav["origin_ms"] + settle_ms + rest_ms],
             "timecode": {"region": list(TC_REGION), "cells": TC_CELLS, "cell_px": TC_CELL_PX, "ts": tc_ts, "note": "recorder instrumentation: rAF frame counter burnt into the top-left corner (outside <body>); the pipeline masks the region before any analysis"},
             "scroll_schedule": schedule, "hold_ms": hold_ms, "scroll": bool(scroll), "mp4": str(mp4), "mp4_sha256": sha256_file(mp4), "site": site_dir.name}
    if measure:
        rows = M.build_load_rows(sampler)
        truth.update(sampler_registered=True, sampler=sampler, element_rects=rects, truth_rows=[{k: v for k, v in r.items()} for r in rows],
                     truth_row_status="MEASURED", sampler_stamp=M.STAMP)
        truth["truth_row"] = None   # chosen by the caller per element (see ui_motion); the full row list is above
    else:
        truth.update(sampler_registered=False, truth_row=None, truth_row_status="INCONCLUSIVE", reason_code="MOTION_INSTRUMENT_NOISY", aa_rmse=route["aa_rmse"])
    if variants:
        _, frames_v = grid, frames
        truth["variants"] = make_variants(frames_v, out, tag)
    (out / ("%s-truth.json" % tag if tag != "plain" else "truth.json")).write_text(json.dumps(truth), encoding="utf-8")
    return truth


# ------------------------------------------------------------------ screen quad and camera channel
def _order_quad(pts):
    pts = np.array(pts, float).reshape(-1, 2)
    s, d = pts.sum(axis=1), pts[:, 0] - pts[:, 1]
    return np.array([pts[np.argmin(s)], pts[np.argmax(d)], pts[np.argmax(s)], pts[np.argmin(d)]])   # TL, TR, BR, BL


def _canvas_colour(frame, patch=10, uniform=3.0, agree=8.0):
    """The canvas colour when all four corner patches are uniform and agree; None when the frame already is the screen."""
    h, w = frame.shape[:2]
    cols = []
    for ys, xs in ((slice(0, patch), slice(0, patch)), (slice(0, patch), slice(w - patch, w)), (slice(h - patch, h), slice(0, patch)), (slice(h - patch, h), slice(w - patch, w))):
        p = frame[ys, xs].reshape(-1, 3).astype(float)
        if p.std(axis=0).max() > uniform:
            return None
        cols.append(p.mean(axis=0))
    cols = np.array(cols)
    return np.median(cols, axis=0) if np.abs(cols - cols.mean(axis=0)).max() <= agree else None


def find_quad(frame, min_cover=0.20, edge_trim=12):
    """Largest convex four-point contour of the non-canvas region covering at least min_cover of the frame (threshold, contours, polygon
    approximation, corner refinement by line fits). Returns {"quad": 4x2 list or None, "kind": "quad"|"full"}; a frame that already is the screen is "full"."""
    import cv2
    h, w = frame.shape[:2]
    col = _canvas_colour(frame)
    if col is None:
        return {"quad": None, "kind": "full"}
    dist = np.abs(frame.astype(np.float32) - col.astype(np.float32)).max(axis=2)
    mask = (dist > 24).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    # page content as dark as the canvas (a dark hero) opens holes at the border; closing then the convex hull recovers the screen outline
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
    cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cs = [cv2.convexHull(c) for c in cs]
    best = None
    for c in sorted(cs, key=cv2.contourArea, reverse=True)[:3]:
        if cv2.contourArea(c) < min_cover * h * w:
            break
        ap = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
        if len(ap) == 4 and cv2.isContourConvex(ap):
            best = (c, ap)
            break
    if best is None:
        return {"quad": None, "kind": "none"}
    c, ap = best
    q = _order_quad(ap.reshape(4, 2))
    pts = c.reshape(-1, 2).astype(float)
    lines = []
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        ab = b - a
        L = np.linalg.norm(ab)
        t = ((pts - a) @ ab) / (L * L)
        dd = np.abs(np.cross(ab, pts - a)) / L
        sel = pts[(dd < 4.0) & (t * L > edge_trim) & (t * L < L - edge_trim)]
        if len(sel) < 10:
            return {"quad": q.tolist(), "kind": "quad", "refined": False}
        vx, vy, x0, y0 = cv2.fitLine(sel.astype(np.float32), cv2.DIST_L2, 0, 0.01, 0.01).ravel()
        lines.append((np.array([x0, y0], float), np.array([vx, vy], float)))
    out = []
    for i in range(4):
        (p1, d1), (p2, d2) = lines[(i - 1) % 4], lines[i]
        A = np.array([d1, -d2]).T
        if abs(np.linalg.det(A)) < 1e-9:
            out.append(q[i])
            continue
        s = np.linalg.solve(A, p2 - p1)
        out.append(p1 + s[0] * d1)
    return {"quad": np.array(out).tolist(), "kind": "quad", "refined": True}


def refine_quad(frame, seed, half=10.0, n=40, trim=0.1, min_pts=10, min_contrast=30.0):
    """Sub-pixel corner refinement seeded with a coarse quad (the fused per-frame quads). Each edge is sampled along its normal at 0.5 px
    steps from the distance-to-canvas image, the crossing of the half level between the two plateaus is interpolated linearly, a Huber line is
    fitted to the crossings and the corners are the line intersections. Returns a 4x2 array, or None when an edge has too few decided samples
    (the frame is counted, never filled)."""
    import cv2
    col = _canvas_colour(frame)
    if col is None:
        return None
    seed = np.asarray(seed, float)
    d = np.abs(frame.astype(np.float32) - col.astype(np.float32)).max(axis=2)
    d = cv2.GaussianBlur(d, (0, 0), 0.8)
    offs = np.arange(-half, half + 0.01, 0.5)
    lines = []
    for i in range(4):
        a, b = seed[i], seed[(i + 1) % 4]
        ab = b - a
        u = ab / np.linalg.norm(ab)
        nrm = np.array([-u[1], u[0]])
        pts = []
        for t in np.linspace(trim, 1 - trim, n):
            p = a + t * ab
            xy = (p[None] + offs[:, None] * nrm[None]).astype(np.float32)
            vals = cv2.remap(d, xy[:, 0].reshape(-1, 1), xy[:, 1].reshape(-1, 1), cv2.INTER_LINEAR).ravel()
            hi, lo = vals.max(), vals.min()
            if hi - lo < min_contrast:
                continue
            k = int(np.argmax(np.abs(np.diff(vals))))
            v0, v1 = vals[k], vals[k + 1]
            f = min(max((((hi + lo) / 2) - v0) / (v1 - v0), 0.0), 1.0) if v1 != v0 else 0.5
            pts.append(p + (offs[k] + f * 0.5) * nrm)
        if len(pts) < min_pts:
            return None
        vx, vy, x0, y0 = cv2.fitLine(np.array(pts, np.float32), cv2.DIST_HUBER, 0, 0.01, 0.01).ravel()
        lines.append((np.array([x0, y0], float), np.array([vx, vy], float)))
    out = []
    for i in range(4):
        (p1, d1), (p2, d2) = lines[(i - 1) % 4], lines[i]
        A = np.array([d1, -d2]).T
        if abs(np.linalg.det(A)) < 1e-9:
            return None
        out.append(p1 + np.linalg.solve(A, p2 - p1)[0] * d1)
    return np.array(out)


def screen_size(quad, width=VIEW_W, height=VIEW_H):
    """Size the screen is rectified to. A filmed quad's edge ratio is not the page's aspect (a screen can be filmed with its aspect distorted,
    and the perspective fixture is), so the declared viewport is used; the edge-derived height is returned only when height is None."""
    if height:
        return width, height
    q = np.array(quad, float)
    w = (np.linalg.norm(q[1] - q[0]) + np.linalg.norm(q[2] - q[3])) / 2
    h = (np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1])) / 2
    return width, int(round(width * h / w / 2.0)) * 2


def rectify(frame, quad, size):
    import cv2
    if quad is None:
        return frame
    W, H = size
    Hm = cv2.getPerspectiveTransform(np.array(quad, np.float32), np.array([[0, 0], [W, 0], [W, H], [0, H]], np.float32))
    return cv2.warpPerspective(frame, Hm, (W, H), flags=cv2.INTER_LINEAR)


def quad_series(frames, every=1):
    """Per-frame quad (None for a full-frame screen). The median quad is taken over all frames; the camera channel is each frame's
    corner displacement relative to it."""
    qs = []
    for k, f in enumerate(frames):
        r = find_quad(f) if k % every == 0 else qs[-1]
        qs.append(r)
    kinds = {r["kind"] for r in qs}
    unresolved = sum(1 for r in qs if r["kind"] == "none")
    if "quad" not in kinds:
        # a screen that fills the frame: frames where the canvas test was inconclusive (uniform dark corners, no quad) are counted, not hidden
        return {"kind": "full", "median_quad": None, "per_frame": [None] * len(frames), "camera": np.zeros((len(frames), 2)),
                "size": (frames[0].shape[1], frames[0].shape[0]), "unresolved_frames": unresolved}
    # entrance frames whose dark hero merges with the canvas stay unresolved and take the previous quad below; the count is returned, never hidden
    if "full" in kinds or unresolved > 0.05 * len(frames):
        raise ValueError("no stable screen quad (kinds %s, %d unresolved of %d)" % (sorted(kinds), unresolved, len(frames)))
    last = None
    for i, r in enumerate(qs):
        if r["kind"] == "none":
            qs[i] = last
        else:
            last = r
    qs = [r or next(x for x in qs if x) for r in qs]
    Q = np.array([r["quad"] for r in qs])
    med = np.median(Q, axis=0)
    cam = Q.mean(axis=1) - med.mean(axis=0)          # per-frame centroid displacement in px
    # the coarse fused quad carries a systematic edge bias (a median cannot remove it) and its per-frame candidates are unstable on dark frames.
    # The quad is therefore tracked: each frame is refined on the edge profile seeded with the previous frame's refined quad (the first seed is
    # the coarse fused quad). A frame that cannot be refined keeps the previous quad and is counted in lost_frames, never hidden. Below 25%
    # refined frames the coarse result stays.
    coarse, prev, trk, lost = med, med, [], 0
    for f in frames:
        r = refine_quad(f, prev, half=8.0)
        if r is None:
            lost += 1
            r = prev
        trk.append(r)
        prev = r
    refined = (len(frames) - lost) >= 0.25 * len(frames)
    if refined:
        T = np.array(trk)
        med = np.median(T, axis=0)
        cam = T.mean(axis=1) - np.median(T.mean(axis=1), axis=0)
        Q = T
    return {"kind": "quad", "median_quad": med.tolist(), "coarse_quad": coarse.tolist(), "refined_frames": len(frames) - lost, "lost_frames": lost, "refined": refined, "per_frame": Q.tolist(), "camera": cam, "size": screen_size(med), "unresolved_frames": unresolved, "corner_dev": np.abs(Q - med).max(axis=(1, 2))}


def camera_amplitude(camera):
    """Per-axis amplitude of the camera channel: half the 5th to 95th percentile range of the centroid displacement."""
    c = np.asarray(camera, float)
    return [float((np.percentile(c[:, i], 95) - np.percentile(c[:, i], 5)) / 2.0) for i in (0, 1)]


# ------------------------------------------------------------------ plateaus, scroll offsets, fixed overlays, stitching
def to_gray(f):
    import cv2
    return cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32)


def frame_of(truth, ms):
    return int(round((ms - truth["t0_ms"]) * FPS / 1000.0))


def noise_floor(gray, k0, k1):
    """Largest mean absolute difference from the window's first frame over frames k0..k1 (the rest window, after the entrance)."""
    ref = gray[k0]
    return float(max(np.abs(g - ref).mean() for g in gray[k0 + 1:k1 + 1])) if k1 > k0 else 0.0


def find_plateaus(gray, floor, min_run=5):
    """Maximal runs of at least min_run frames whose difference from the run's first frame stays at or below the floor.
    Returns [(first, last)] sorted by time."""
    n, i, runs = len(gray), 0, []
    while i < n:
        j = i + 1
        while j < n and float(np.abs(gray[j] - gray[i]).mean()) <= floor:
            j += 1
        if j - i >= min_run:
            runs.append((i, j - 1))
            i = j
        else:
            i += 1
    return runs


def _strip_rows(img, fixed_top, hs, limit):
    """Row index of the most textured strip of height hs inside rows [fixed_top, limit)."""
    best, at = -1.0, fixed_top
    for y in range(fixed_top, max(fixed_top + 1, limit - hs + 1), 4):
        sc = float(img[y:y + hs].std())
        if sc > best:
            best, at = sc, y
    return at, best


def scroll_offset(prev, new, fixed_top=0, fixed_bottom=0, hs=40, min_score=0.9, margin=0.02):
    """Vertical scroll offset between two grayscale stills: coarse template match of a strip of `new` inside `prev` (fixed bands excluded),
    refined by phase correlation of the aligned overlap. Returns {"dy", "score", "ambiguous"} or {"dy": None, ...} when the match is not decisive."""
    import cv2
    H = prev.shape[0]
    # candidate strips of `new` (most textured first, spaced apart). Each strip votes for the offset at which it matches `prev` decisively;
    # strips matching at offset ~0 are fixed overlays (they do not move with the page) and do not vote; a strip below the overlap of the
    # two views, or on content that moves on its own (a parallax hero), has no rigid counterpart and either fails or votes alone. The
    # offset is the largest cluster of agreeing votes (within 1 px), needing at least two strips and a strict lead; otherwise none.
    lim = H // 2
    cand = sorted(((float(new[y:y + hs].std()), y) for y in range(fixed_top, max(fixed_top + 1, lim - hs + 1), 4)), reverse=True)
    picked, votes, tested, fixed_votes = [], [], 0, 0
    for tex, a in cand:
        if tex < 2.0 or tested >= 24:
            break
        if any(abs(a - q) < hs for q in picked):
            continue
        picked.append(a)
        tested += 1
        res = cv2.matchTemplate(prev[:H - fixed_bottom], new[a:a + hs], cv2.TM_CCOEFF_NORMED)[:, 0]
        k = int(np.argmax(res))
        sc = float(res[k])
        other = res.copy()
        other[max(0, k - 6):k + 7] = -1
        if sc >= min_score and sc - float(other.max()) >= margin:
            if k - a == 0:
                fixed_votes += 1
            elif k - a > 0:
                votes.append((k - a, sc))
    clusters = []
    for d, sc in sorted(votes):
        if clusters and d - clusters[-1][-1][0] <= 1:
            clusters[-1].append((d, sc))
        else:
            clusters.append([(d, sc)])
    clusters.sort(key=len, reverse=True)
    if not clusters or len(clusters[0]) < 2 or (len(clusters) > 1 and len(clusters[1]) >= len(clusters[0])):
        return {"dy": None, "score": None, "reason": "match not decisive", "strips_tested": tested, "votes": [d for d, _ in votes], "fixed_strips": fixed_votes}
    dy = int(round(float(np.median([d for d, _ in clusters[0]]))))
    sc = float(np.mean([c for _, c in clusters[0]]))
    second = 0.0
    sub = 0.0
    ov = H - dy
    if ov >= 64:
        A = prev[dy + fixed_top:H - fixed_bottom] if dy + fixed_top < H - fixed_bottom else None
        B = new[fixed_top:ov - fixed_bottom] if ov - fixed_bottom > fixed_top else None
        if A is not None and B is not None and A.shape == B.shape and A.shape[0] >= 32:
            (sx, sy), resp = cv2.phaseCorrelate(A.astype(np.float64), B.astype(np.float64), cv2.createHanningWindow((A.shape[1], A.shape[0]), cv2.CV_64F))
            if abs(sy) < 1.5 and resp > 0.05:
                sub = float(sy)
    return {"dy": float(dy) + sub, "score": round(sc, 4), "agreeing_strips": len(clusters[0]), "strips_tested": tested, "fixed_strips": fixed_votes, "phase_residual": round(sub, 3), "status": "measured"}


def fixed_bands(stills, floor, min_height=8, min_plateaus=3, texture=3.0):
    """Bands touching the top or bottom edge of the screen that are identical in screen position across at least min_plateaus consecutive
    plateaus while the content moved. Returns {"top": px, "bottom": px, "facts": [...]}."""
    n = len(stills)
    H = stills[0].shape[0]
    if n < min_plateaus:
        return {"top": 0, "bottom": 0, "facts": []}
    rowdiff = [np.abs(stills[i] - stills[i + 1]).mean(axis=1) for i in range(n - 1)]
    moved = [float(np.abs(stills[i] - stills[i + 1]).mean()) > floor for i in range(n - 1)]
    fixed = np.zeros(H, bool)
    for y in range(H):
        run = best = 0
        for i in range(n - 1):
            if moved[i] and rowdiff[i][y] <= floor and float(stills[i][y].std()) >= texture:
                run += 1
                best = max(best, run)
            else:
                run = 0
        fixed[y] = best >= min_plateaus - 1
    top = 0
    while top < H and fixed[top]:
        top += 1
    bot = 0
    while bot < H and fixed[H - 1 - bot]:
        bot += 1
    top = top if top >= min_height else 0
    bot = bot if bot >= min_height else 0
    facts = ([{"region": "top", "rows": [0, top], "status": "observed", "plateaus": n}] if top else []) + \
            ([{"region": "bottom", "rows": [H - bot, H], "status": "observed", "plateaus": n}] if bot else [])
    return {"top": top, "bottom": bot, "facts": facts}


def stitch(stills_bgr, offsets):
    """Place plateau stills at the accumulated offsets. Each page row comes from the still in which it lies farthest from the viewport
    edges, so a fixed overlay at the edge of every still is not drawn over content (it survives only where it is the page's own first or
    last rows). Returns (page BGR, seam report)."""
    H, W = stills_bgr[0].shape[:2]
    pos = np.concatenate([[0.0], np.cumsum(offsets)])
    total = int(round(pos[-1])) + H
    page = np.zeros((total, W, 3), np.uint8)
    best = np.full(total, -1.0)
    for s, y0 in zip(stills_bgr, pos):
        y0 = int(round(y0))
        for r in range(H):
            y = y0 + r
            if y >= total:
                break
            clear = min(r, H - 1 - r) + (1e6 if (y0 == 0 and r < H // 2) or (y0 == int(round(pos[-1])) and r >= H // 2) else 0)   # first/last viewport keep their own page edge
            if clear > best[y]:
                best[y] = clear
                page[y] = s[r]
    seams = []
    for i in range(len(stills_bgr) - 1):
        y0, y1 = int(round(pos[i])), int(round(pos[i + 1]))
        ov = H - (y1 - y0)
        if ov > 0:
            a = stills_bgr[i][y1 - y0:H].astype(np.float32)
            b = stills_bgr[i + 1][:ov].astype(np.float32)
            seams.append({"between": [i, i + 1], "overlap_px": int(ov), "mean_abs_diff": round(float(np.abs(a - b).mean()), 4)})
        else:
            seams.append({"between": [i, i + 1], "overlap_px": 0, "mean_abs_diff": None})
    return page, seams


JUMP_MIN = 20.0   # mean absolute gray-level change between two consecutive frames that marks a scroll jump (observed: jumps 95..140, reveal animations at most 4, noise floor 0.02)


def merge_plateaus(gray, runs, max_shift=0.5, min_resp=0.5, jump_min=JUMP_MIN):
    """Adjacent stable runs belong to one plateau (one scroll position) when no scroll jump lies between them: a jump is a consecutive-frame
    difference of at least jump_min; reveal animations that stall and resume after a scroll never reach it. Runs with a jump between them
    are kept apart even if a phase correlation would call them aligned only when that correlation shows a real shift (> max_shift px or a
    weak peak). Returns [(first, last)] of merged groups."""
    import cv2
    out = []
    for r in runs:
        if out:
            a = out[-1]
            jump = max(float(np.abs(gray[i + 1] - gray[i]).mean()) for i in range(a[1], r[0])) >= jump_min
            if not jump:
                out[-1] = (a[0], r[1])
                continue
            (sx, sy), resp = cv2.phaseCorrelate(gray[a[1]].astype(np.float64), gray[r[0]].astype(np.float64))
            if abs(sx) <= max_shift and abs(sy) <= max_shift and resp >= min_resp:
                out[-1] = (a[0], r[1])     # a jump that left the picture where it was (a repeated scroll to the same position)
                continue
        out.append(r)
    return out


def analyze_video(mp4, truth, frames=None, quad_every=1, start=None):
    """Frames only (the truth dict supplies the entrance and rest windows, never a page fact): screen quad and camera channel, plateaus
    (stable runs merged by scroll position), one still per plateau (the last frame of the group, after reveal animations settled), scroll
    offsets, fixed bands, stitched page. Returns a dict with arrays under private keys prefixed `_`."""
    frames = frames if frames is not None else read_frames(mp4)
    raw_frames = frames
    qs = quad_series(frames, every=quad_every)
    if qs["kind"] == "quad":
        med = np.array(qs["median_quad"], np.float32)
        size = qs["size"]
        frames = [rectify(f, med, size) for f in frames]
    frames = [mask_timecode(f) for f in frames]
    gray = [to_gray(f) for f in frames]
    # first frame of the rest window: the first video frame whose burnt-in page time is at or after the end of the entrance (the screencast
    # lags the page by -56..+593 ms under load, so a wall-clock cut would land inside the entrance). `start` passes a value found on the
    # unwarped recording for variants whose counter is no longer readable; frames are shared index for index.
    if start is None:
        ax = page_time_axis(raw_frames, truth)
        entrance_ms = truth["entrance_window_ms"][1] - truth["entrance_window_ms"][0]
        start = next((i for i, o in enumerate(ax["page_ms"]) if o is not None and o >= entrance_ms), None)
        if start is None:
            raise ValueError("no frame at or after the end of the entrance window (counter unreadable)")
    rest_n = int(round(truth["rest_window_ms"][1] - truth["rest_window_ms"][0]) * FPS / 1000.0)
    k0 = start + 1
    fl = noise_floor(gray, k0, min(len(gray) - 1, start + rest_n - 1))
    runs = [[a + start, b + start] for a, b in find_plateaus(gray[start:], fl)]
    groups = merge_plateaus(gray, [tuple(r) for r in runs])
    stills = [gray[b] for a, b in groups]
    offs, fixed = [], None
    fb = fixed_bands(stills, fl) if len(stills) >= 3 else {"top": 0, "bottom": 0, "facts": []}
    # The offset is measured between the last frame of a plateau and the first frame after the scroll jump (the largest consecutive-frame
    # difference between the two plateaus): reveal animations and parallax start after the jump, so the overlap is still rigid there.
    jumps = []
    for (a0, a1), (b0, b1) in zip(groups, groups[1:]):
        j = a1 + int(np.argmax([float(np.abs(gray[i + 1] - gray[i]).mean()) for i in range(a1, b0)]))
        jumps.append(j + 1)
        offs.append(scroll_offset(gray[a1], gray[j + 1], fb["top"], fb["bottom"]))
    # an offset that no strip decides (e.g. a parallax hero as the only overlap) is filled with the median of the decided offsets and labelled an
    # estimate; with no decided offset at all there is nothing to fill from and no stitch
    decided = [o["dy"] for o in offs if o["dy"] is not None]
    dys, page, seams = [], None, None
    for o in offs:
        if o["dy"] is None and decided:
            o["dy_estimate"], o["status"] = float(np.median(decided)), "estimated_equal_step_prior"
        dys.append(o["dy"] if o["dy"] is not None else o.get("dy_estimate"))
    if dys and all(d is not None for d in dys):
        page, seams = stitch([frames[b] for a, b in groups], dys)
    elif not dys:
        page = frames[groups[0][1]] if groups else None
    return {"quad_kind": qs["kind"], "median_quad": qs.get("median_quad"), "quad_refined": qs.get("refined"), "refined_frames": qs.get("refined_frames"), "camera_amplitude_px": camera_amplitude(qs["camera"]), "start_frame": start, "jump_frames": jumps, "noise_floor": fl, "runs": [list(r) for r in runs], "plateaus": [list(g) for g in groups],
            "offsets": offs, "offsets_used": dys, "fixed": fb, "seams": seams, "stitched_height": None if page is None else int(page.shape[0]),
            "_page": page, "_camera": qs["camera"], "_frames": frames, "_gray": gray, "_groups": groups}


# ------------------------------------------------------------------ burnt-in timecode (recorder instrumentation)
def decode_timecode(frame):
    """Frame counter n of the rAF frame whose content this video frame shows, or None when the sentinel cell is not white."""
    x, y, w, h = TC_REGION
    cell = TC_CELL_PX
    lum = frame[y:y + h, x:x + w].astype(np.float32).mean(axis=2)
    bits = [float(lum[1:h - 1, i * cell + 1:(i + 1) * cell - 1].mean()) > 127.5 for i in range(TC_CELLS)]
    if not bits[TC_CELLS - 1]:
        return None
    return int(sum(1 << i for i in range(TC_CELLS - 1) if bits[i]))


def mask_timecode(frame):
    """Replace the timecode strip with the row just below it so that no analysis sees the counter."""
    x, y, w, h = TC_REGION
    f = frame.copy()
    f[y:y + h, x:x + w] = f[y + h:y + h + 1, x:x + w]
    return f


def page_time_axis(frames, truth):
    """Per video frame: page time in ms since the navigation origin of the rAF frame whose content it shows (from the decoded counter and
    the page's own rAF stamps), the decoded counter, and the screencast-to-page latency. Frames whose counter cannot be decoded are None."""
    ts = truth["timecode"]["ts"]
    out, ns = [], []
    for f in frames:
        n = decode_timecode(f)
        ns.append(n)
    # the screencast also shows the document that preceded the navigation (its own counter): the counter of the final document starts
    # at its last decrease, so everything before that frame has no page time
    last_reset = 0
    for i in range(1, len(ns)):
        if ns[i] is not None and ns[i - 1] is not None and ns[i] < ns[i - 1]:
            last_reset = i
    ns = [None if i < last_reset else n for i, n in enumerate(ns)]
    for n in ns:
        out.append(float(ts[n]) if n is not None and n < len(ts) else None)
    t_epoch = truth["t0_ms"] + np.arange(len(frames)) * 1000.0 / FPS
    lag = [None if o is None else float(t_epoch[i] - (truth["time_origin_ms"] + o)) for i, o in enumerate(out)]
    return {"page_ms": out, "counter": ns, "lag_ms": lag}


# ------------------------------------------------------------------ video -> site through the 05-02 screenshot pipeline, scored
def video_to_site(mp4, truth, out_dir, run_id, truth_run=None, root=None, analysis=None, work=None, allowed_use="unknown"):
    """Stitched page -> shots.build at declared width 1280 with source kind video (path-free ref, sha256 of the mp4) -> geometry-only site;
    scored with shots.score against `truth_run` (never read by the pipeline) next to the blank page. Returns a dict (no arrays)."""
    import cv2
    from . import shots as S
    a = analysis or analyze_video(mp4, truth)
    if a["_page"] is None:
        raise ValueError("no stitched page (no plateau)")
    work = Path(work or tempfile.mkdtemp(prefix="uwre-vid-"))
    work.mkdir(parents=True, exist_ok=True)
    png = work / "1280.png"
    cv2.imwrite(str(png), a["_page"])
    src = {"kind": "video", "ref": "video:%s" % sha256_file(mp4)[:16], "sha256": sha256_file(mp4)}
    out = S.build({VIEW_W: png}, run_id, out_dir, allowed_use, root=root, source=src)
    rep = out["report"]
    res = {"run_id": run_id, "out_dir": str(out_dir), "_boxes": out["per_width"][VIEW_W]["analysis"]["boxes"], "_per_width": out["per_width"], "stitched_png": str(png), "stitched_size": [int(a["_page"].shape[1]), int(a["_page"].shape[0])], "build": {
        "counts": rep["counts"], "text_not_recovered": rep["text_not_recovered"], "text_withheld_for_rights": rep["text_withheld_for_rights"],
        "images_withheld_for_rights": rep["images_withheld_for_rights"], "geometry_only": True, "statement": rep["status"],
        "scale_decisions": rep["scale_decisions"], "source_sha256": rep["source_sha256"]}}
    if truth_run is not None:
        scales = {w: pw["scale"] for w, pw in out["per_width"].items()}
        res["score"] = S.score(truth_run, out_dir, [VIEW_W], out["run"], {VIEW_W: png}, scales, work=work / "score")
    return res


# ------------------------------------------------------------------ UI motion rows recovered from frames
UI_MASK_MIN = 25.0        # high-pass gray level above which a pixel of the settled frame counts as glyph/edge for a box
UI_MIN_PX = 150           # mask pixels a box needs before a progress can be read from it
UI_MIN_W, UI_MIN_H = 40, 8


def _hp(frame, r):
    import cv2
    x, y, w, h = r
    g = cv2.cvtColor(frame[y:y + h, x:x + w], cv2.COLOR_BGR2GRAY)
    return g.astype(np.float32) - cv2.medianBlur(g, 31).astype(np.float32)


def ui_progress_series(frames_raw, page_ms, start, box):
    """Opacity-like progress of one box: projection of each frame's high-pass image onto the settled frame's high-pass image inside the mask
    of strong edges of the settled frame (sign-agnostic: light text on dark and dark on light). 1 = the settled look, 0 = no edge content.
    Frames are visited once per distinct page time; returns (page_ms list, progress list) or None when the box has too few edge pixels."""
    x0, y0, x1, y1 = [int(round(v)) for v in (box["x0"], box["y0"], box["x1"], box["y1"])]
    H, W = frames_raw[0].shape[:2]
    x0, y0, x1, y1 = max(0, x0 - 2), max(0, y0 - 2), min(W, x1 + 2), min(H, y1 + 2)
    if x1 - x0 < UI_MIN_W or y1 - y0 < UI_MIN_H:
        return None
    r = (x0, y0, x1 - x0, y1 - y0)
    F = _hp(frames_raw[start], r)
    mask = np.abs(F) > UI_MASK_MIN
    if int(mask.sum()) < UI_MIN_PX:
        return None
    den = float((F[mask] ** 2).sum())
    seen, ts, ps = set(), [], []
    for k in range(start + 1):
        if page_ms[k] is None or page_ms[k] in seen:
            continue
        seen.add(page_ms[k])
        ts.append(float(page_ms[k]))
        ps.append(float((F[mask] * _hp(frames_raw[k], r)[mask]).sum() / den))
    order = np.argsort(ts)
    return [ts[i] for i in order], [ps[i] for i in order]


def motion_boxes(frames_raw, page_ms, start, first_ms=350.0):
    """Boxes of what changes during the entrance, from frames only: the frame (at or after first_ms, which skips the pre-script paint that
    already looks settled) whose high-pass image differs most from the settled frame is compared with it; edge pixels that differ are closed
    horizontally into line boxes. This is how text laid over an image (invisible to the screenshot geometry stage as a separate box) is found."""
    import cv2
    H, W = frames_raw[0].shape[:2]
    g_end = cv2.cvtColor(frames_raw[start], cv2.COLOR_BGR2GRAY)
    hp_end = g_end.astype(np.float32) - cv2.medianBlur(g_end, 31).astype(np.float32)
    best, bk = -1.0, None
    for k in range(start):
        if page_ms[k] is None or page_ms[k] < first_ms:
            continue
        g = cv2.cvtColor(frames_raw[k], cv2.COLOR_BGR2GRAY)
        d = float(np.abs((g.astype(np.float32) - cv2.medianBlur(g, 31).astype(np.float32)) - hp_end).mean())
        if d > best:
            best, bk = d, k
    if bk is None:
        return []
    g = cv2.cvtColor(frames_raw[bk], cv2.COLOR_BGR2GRAY)
    diff = np.abs((g.astype(np.float32) - cv2.medianBlur(g, 31).astype(np.float32)) - hp_end) > UI_MASK_MIN
    diff[:TC_REGION[3] + 1, :TC_REGION[2] + 1] = False
    m = cv2.morphologyEx(diff.astype(np.uint8) * 255, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (41, 9)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    out = []
    for i in range(1, n):
        x, y, w, h, a = [int(v) for v in st[i]]
        if w >= UI_MIN_W and h >= UI_MIN_H and a >= UI_MIN_PX:
            out.append({"type": "text", "x0": x, "y0": y, "x1": x + w, "y1": y + h, "section": None, "origin": "entrance_change", "ref_frame": bk})
    return sorted(out, key=lambda b: (b["y0"], b["x0"]))


def recover_ui_rows(frames_raw, truth, boxes=None, start=None):
    """Load-trigger UI motion rows from frames only. Each box with a readable progress series becomes one raw-sampler-shaped opacity series
    (frames = distinct page times from the burnt-in counter) and goes through the SAME row builder (motion.build_load_rows) as the truth
    rows, so segment, duration and easing fit are defined identically. Returns {"rows", "boxes", "frames", "limits"}."""
    ax = page_time_axis(frames_raw, truth)
    pm = ax["page_ms"]
    if start is None:
        entrance_ms = truth["entrance_window_ms"][1] - truth["entrance_window_ms"][0]
        start = next(i for i, o in enumerate(pm) if o is not None and o >= entrance_ms)
    boxes = list(boxes) if boxes is not None else motion_boxes(frames_raw, pm, start)
    series = {}
    for i, b in enumerate(boxes):
        if b.get("type") != "text" or b["y0"] >= VIEW_H:
            continue
        r = ui_progress_series(frames_raw, pm, start, b)
        if r is not None:
            series[i] = r
    times = sorted({t for ts, _ in series.values() for t in ts})
    idx = {t: j for j, t in enumerate(times)}
    events = []
    for i, (ts, ps) in series.items():
        last = None
        for t, p in zip(ts, ps):
            v = "%.6g" % p
            if v != last:
                events.append([idx[t], i, v, "none"])
                last = v
    raw = {"frames": times, "tcb": times, "events": events, "n": len(boxes)}
    rows = M.build_load_rows(raw) if events else []
    return {"rows": rows, "boxes": boxes, "boxes_with_series": sorted(series), "n_frames": len(times), "raw": raw, "start_frame": start,
            "limits": ["opacity-like progress only: translate and scale of the same element are not separated", "text recovery by OCR unavailable (no OCR on this host)"]}


# ------------------------------------------------------------------ emission and replay of UI rows through the 05-03 emitter and sampler
class _ShimRun:
    """The part of a store.Run that motion_emit reads for load rows: a directory holding the DOM tree document named in dna evidence."""
    def __init__(self, d):
        self.dir = Path(d)


def _iou(a, b):
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    iw, ih = min(ax1, bx1) - max(ax0, bx0), min(ay1, by1) - max(ay0, by0)
    if iw <= 0 or ih <= 0:
        return 0.0
    i = iw * ih
    return i / ((ax1 - ax0) * (ay1 - ay0) + (bx1 - bx0) * (by1 - by0) - i)


def dom_elements(browser, url, width=VIEW_W, height=VIEW_H):
    """Ordered elements of a page (motion.ORDERED_JS order): rects in page coordinates and parent ordinals."""
    ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
    try:
        page = ctx.new_page()
        page.goto(url, wait_until="load", timeout=45000)
        page.add_script_tag(content=M.ORDERED_JS)
        return page.evaluate("(function(){var e=uwreOrdered();return e.map(function(x,i){var r=x.getBoundingClientRect();return {rect:[r.left,r.top+window.scrollY,r.right,r.bottom+window.scrollY],parent:e.indexOf(x.parentElement)}})})()")
    finally:
        ctx.close()


def emit_ui_rows(site_dir, rows, boxes, out_dir, browser, iou_min=0.5):
    """Emit frame-recovered load rows onto an emitted geometry-only site with the 05-03 load emitter. A row's target is the emitted element with
    the best overlap with the row's box (at least iou_min), never the page container; a row with no such element is listed, not emitted.
    Returns {"report", "targets": {ord: ordinal}, "listed", "dir"} or report None when nothing is emittable."""
    from . import motion_emit as ME
    out = Path(out_dir)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(site_dir, out)
    srv, port = J.serve(out)
    try:
        els = dom_elements(browser, "http://127.0.0.1:%d/index.html" % port)
    finally:
        srv.shutdown()
    targets, listed = {}, []
    for r in rows:
        b = boxes[r["ord"]]
        bb = (b["x0"], b["y0"], b["x1"], b["y1"])
        cand = [(_iou(bb, e["rect"]), n) for n, e in enumerate(els) if e["parent"] >= 0 and e["rect"][2] > e["rect"][0]]
        best = max(cand, default=(0.0, None))
        if best[0] >= iou_min:
            targets[r["ord"]] = best[1]
        else:
            listed.append({"ord": r["ord"], "reason": "no emitted element overlaps this box (best IoU %.2f); the text lies inside a larger block of the geometry stage" % best[0]})
    use = [r for r in rows if r["ord"] in targets]
    if not use:
        return {"report": None, "targets": targets, "listed": listed, "dir": str(out), "elements": len(els)}
    kids = {}
    for n, e in enumerate(els):
        kids.setdefault(e["parent"], []).append(n)

    def node(n):
        return {"qi": n, "kids": [node(c) for c in kids.get(n, [])]}
    tree = {"qi": -1, "kids": [node(n) for n in kids.get(-1, [])]}
    (out / "dom1280.json").write_text(json.dumps({"tree": tree}), encoding="utf-8")
    shim = _ShimRun(out)
    dna_rows = M.dna_rows(use, targets, "e_dom_1280", "load", VIEW_W)
    dna = {"evidence": {"e_dom_1280": {"path": "dom1280.json"}}, "motion": dna_rows}
    rep = ME.emit(shim, out, dna)
    (out / "dom1280.json").unlink()
    if rep and rep["scripts"]:
        html = (out / "index.html").read_text(encoding="utf-8")
        html = html.replace("</body>", "".join('<script src="%s" defer></script>\n' % sc for sc in rep["scripts"]) + "</body>")
        (out / "index.html").write_text(html, encoding="utf-8")
    return {"report": rep, "targets": targets, "listed": listed, "dir": str(out), "elements": len(els)}


def replay_load(browser, site_dir, n=1):
    """n load samplings of an emitted page with the 05-03 sampler. Returns the raw records."""
    srv, port = J.serve(Path(site_dir))
    try:
        return [M.sample_load(browser, "http://127.0.0.1:%d/index.html" % port, VIEW_W, VIEW_H) for _ in range(n)]
    finally:
        srv.shutdown()


# ------------------------------------------------------------------ mobile widths inferred from the measured 1280 boxes (only on request)
MOBILE_WIDTHS = (375, 768)
MOBILE_PAD = {375: 16, 768: 32}
MOBILE_GAP = 8


def infer_mobile(boxes_1280, out_dir, truth_run=None, widths=MOBILE_WIDTHS, adv=None):
    """A desktop-only video says nothing about mobile layout. This derives a single-column stack for each width from the measured 1280 boxes in
    order of vertical position (boxes keep their order, are scaled down when wider than the column and are placed under each other), emits
    it as neutral boxes (no image content) and, when a truth run is given, scores it in a field labelled inferred. Every fact is status
    inferred; nothing here is merged into the observed result."""
    from . import shots as S
    adv = adv or S.measure_advance()
    per, facts = {}, {}
    order = sorted(range(len(boxes_1280)), key=lambda i: (boxes_1280[i]["y0"], boxes_1280[i]["x0"]))
    for W in widths:
        pad, col = MOBILE_PAD[W], W - 2 * MOBILE_PAD[W]
        y, out_boxes, secs = 0.0, [], []
        for i in order:
            b = boxes_1280[i]
            w, h = b["x1"] - b["x0"], b["y1"] - b["y0"]
            if b["type"] in ("section", "image") and w >= 1200:
                nb = dict(b, x0=0, x1=W, y0=y, y1=y + (h * W / w if b["type"] == "image" else h))
            else:
                k = min(1.0, col / max(1.0, w))
                nb = dict(b, x0=pad, x1=pad + w * k, y0=y, y1=y + h * (k if b["type"] == "image" else 1.0))
                if b["type"] == "text":
                    nb["words"] = [((a - b["x0"]) * k + pad, (c - b["x0"]) * k + pad) for a, c in b["words"]]
            y = nb["y1"] + MOBILE_GAP
            out_boxes.append(nb)
        H = int(math.ceil(y))
        secs = [{"kind": "flat", "y0": 0, "y1": H, "bg": [242, 241, 234]}]
        per[W] = {"arr": None, "analysis": {"width_px": W, "height_px": H, "scale": 1.0, "sections": secs, "boxes": out_boxes}, "scale": 1.0}
        facts[str(W)] = {"status": "inferred", "basis": "single-column stack of the measured 1280 boxes in vertical order", "boxes": len(out_boxes), "height_px": H,
                         "breakpoint": {"min_width_px": W, "status": "inferred"}}
    rep = S.emit_site(per, out_dir, False, adv)
    res = {"mobile": "inferred", "statement": "mobile inferred: a desktop-only video carries no observation of mobile layout; every fact below is a guess from the 1280 boxes",
           "facts": facts, "counts": rep["counts"], "out_dir": str(out_dir), "observed_widths": [], "merged_into_observed": False}
    if truth_run is not None:
        sc = S.score(truth_run, out_dir, list(widths))
        res["score_inferred"] = {"label": "inferred", "per_width": {k: {kk: v.get(kk) for kk in ("status", "candidate", "blank", "beats_blank", "below_threshold", "reason")} for k, v in sc["per_width"].items()}}
    return res


# ------------------------------------------------------------------ plan 05-05: variants, claim sentence, real sample, claim derivation
DONE_STATUS = REPO / "vault" / "programs" / "uwre" / "done_status.json"
GATES_FILE = PHASE_DIR / "video-gates.json"
VIDEO_JSON = PHASE_DIR / "video-1280.json"
VARIANTS_JSON = PHASE_DIR / "video-variants.json"
EVIDENCE_MD = PHASE_DIR / "EVIDENCE.md"
REAL_ENV = "UWRE_REAL_VIDEO"
REAL_MISSING = "no filmed-screen sample supplied through UWRE_REAL_VIDEO"
PHONE_REF = FIXTURE / "reference" / "Screen_Recording_20261201_103257_Instagram.mp4"
SENT_BEATS = "beats a blank baseline, below threshold"
MC_MARK = "METHOD-CHANGE"   # EVIDENCE.md line: `METHOD-CHANGE <gate id>: ...` one per failing gate before a failing-gate claim is written
BANNED = ("identity", "pixel-perfect", "faithful", "matches the original")


def code_hashes() -> dict:
    return {"video.py": sha256_file(REPO / "modules" / "uwre" / "video.py"), "uwre_video.py": sha256_file(REPO / "tools" / "uwre_video.py")}


def blank_numbers(sc: dict) -> dict:
    b = sc["blank"]
    return {"tolerance_share": b["tolerance_share"], "pixel_mad": b["pixel_mad"], "matched": b.get("matched"), "counted": b.get("counted")}


def claim_sentence(w: dict) -> str:
    """One sentence from the measured booleans only. 'meets' when every frozen threshold is met; the exact phrase only when beats_blank and
    below_threshold are both true; otherwise the measured fact in other words (box metric labelled tolerance_share (not tag-aligned))."""
    c, b = w["candidate"], w["blank"]
    nums = "pixel MAD %.3f against blank %.3f; tolerance_share (not tag-aligned) %.4f against blank %.4f" % (c["pixel_mad"], b["pixel_mad"], c["tolerance_share"], b["tolerance_share"])
    met = w.get("thresholds_met") or {}
    if met and all(met.values()):
        return "meets the frozen thresholds (%s)" % nums
    if w.get("beats_blank") is True and w.get("below_threshold") is True:
        return "%s (%s)" % (SENT_BEATS, nums)
    if w.get("beats_blank") is False:
        return "does not beat a blank baseline on every measure (%s); frozen thresholds not met" % nums
    return "no claim: result not decided (beats_blank %r, below_threshold %r; %s)" % (w.get("beats_blank"), w.get("below_threshold"), nums)


def real_sample(env=None, phone=None) -> dict:
    """UWRE_REAL_VIDEO is a file path only; a URL is refused. Unset -> UNVERIFIED with the exact reason. The phone recording is information only."""
    env = os.environ if env is None else env
    phone = Path(phone) if phone is not None else PHONE_REF
    info = {"path": str(phone), "sha256": sha256_file(phone)} if phone.is_file() else "absent"
    v = (env.get(REAL_ENV) or "").strip()
    out = {"status": None, "reason": None, "phone_recording_info_only": info}
    if not v:
        out.update(status="UNVERIFIED", reason=REAL_MISSING)
        return out
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", v) or v.lower().startswith(("data:", "file:")):
        out.update(status="REFUSED", reason="UWRE_REAL_VIDEO is a file path, never a URL")
        return out
    p = Path(v)
    if not p.is_file():
        out.update(status="UNVERIFIED", reason="UWRE_REAL_VIDEO names no existing file: %s" % REAL_MISSING)
        return out
    probe(p)
    out.update(status="UNVERIFIED", reason="a real sample has no truth: pipeline run recorded by path and sha256 only", sample={"path": str(p), "sha256": sha256_file(p)})
    return out


def variant_record(tag, mp4, truth, truth_run, root, plain_analysis, work, out_dir, ui_truth_rows=None) -> dict:
    """Full pipeline on one variant (shares the plain recording's truth and rest-window start) beside the variant's own blank baseline."""
    a = analyze_video(str(mp4), truth, start=None if tag == "plain" else plain_analysis["start_frame"])
    r = video_to_site(str(mp4), truth, out_dir, "var-%s-%s-%d" % (tag, sha256_file(mp4)[:6], int(time.time())), truth_run=truth_run, root=root, analysis=a, work=work, allowed_use="owned")
    w = r["score"]["per_width"][str(VIEW_W)] if str(VIEW_W) in r["score"]["per_width"] else r["score"]["per_width"][VIEW_W]
    ui = {"status": "INCONCLUSIVE", "reason": "route %s" % truth.get("route")}
    if truth.get("route") == "MEASURE":
        try:
            rf = read_frames(str(mp4)); rf = rf[0] if isinstance(rf, tuple) else rf
            rec = recover_ui_rows(rf, truth, start=a["start_frame"])
            tr = [x for x in truth["truth_rows"] if x.get("property") == "opacity"]
            ui = {"status": "MEASURED", "rows": [{"start_ms": x["delay_ms"], "duration_ms": x["duration_ms"]} for x in rec["rows"]],
                  "truth_rows": [{"start_ms": x["delay_ms"], "duration_ms": x["duration_ms"]} for x in tr]}
        except Exception as e:  # not recoverable on this variant (e.g. the burnt-in counter does not survive a perspective warp): recorded, not hidden
            ui = {"status": "UNMEASURED", "reason": "%s: %s" % (type(e).__name__, str(e)[:160])}
    amp = a["camera_amplitude_px"]
    return {"tag": tag, "candidate": w["candidate"], "blank": w["blank"], "beats_blank": w["beats_blank"], "below_threshold": w["below_threshold"],
            "thresholds_met": w["thresholds_met"], "claim_sentence": claim_sentence(w), "match_level": None, "ui_motion": ui,
            "uncertainty": {"quad_kind": a["quad_kind"], "camera_amplitude_px": amp, "compression": "crf30" if "crf30" in tag else ("none" if "perspective" not in tag else "default"),
                            "stitched_height": a["stitched_height"], "plateaus": len(a["plateaus"]), "fixed_bands": a["fixed"]},
            "site_dir": str(out_dir)}


def variants_run(truth, t2dir, truth_run, root, work, sites) -> dict:
    t2dir, work, sites = Path(t2dir), Path(work), Path(sites)
    plain = analyze_video(str(t2dir / "plain.mp4"), truth)
    doc = {"schema": 1, "plain_start_frame": plain["start_frame"], "variants": {}}
    for tag in ("plain-perspective", "plain-crf30"):
        doc["variants"][tag] = variant_record(tag, t2dir / (tag + ".mp4"), truth, truth_run, root, plain, work / tag, sites / tag)
    return doc


def _gate_entries(gdoc) -> dict:
    return {k: v for k, v in (gdoc.get("gates") or {}).items() if k.startswith("V-UWRE-P5D-VID-")}


def _status_note(status, v1280, variants, cls, route, uwre12, real, failing, ui_claim) -> str:
    w = v1280["score"]["per_width"][str(VIEW_W)]
    bl = w["blank"]
    parts = ["Video of a known-truth owned recording to a GEOMETRY-ONLY site (class %s, route %s)." % (cls, route)]
    parts.append("At %d: %s." % (VIEW_W, w.get("claim_sentence") or claim_sentence(w)))
    parts.append("Blank page measured tolerance_share %s and pixel MAD %s (box metric is tolerance_share (not tag-aligned))." % (bl["tolerance_share"], bl["pixel_mad"]))
    for tag, v in sorted((variants or {}).get("variants", {}).items()):
        if v.get("beats_blank") and v.get("below_threshold"):
            parts.append("Variant %s: %s." % (tag, v["claim_sentence"]))
        elif v.get("thresholds_met") and all(v["thresholds_met"].values()):
            parts.append("Variant %s meets the frozen thresholds." % tag)
        else:
            parts.append("Variant %s does not beat a blank baseline (tolerance_share %s vs %s, pixel MAD %s vs %s)." % (
                tag, v["candidate"]["tolerance_share"], v["blank"]["tolerance_share"], v["candidate"]["pixel_mad"], v["blank"]["pixel_mad"]))
    parts.append("Real filmed-screen sample UNVERIFIED (%s). Mobile inferred only on request. No OCR on this host. Match level %s." % (real["reason"], v1280.get("match_level")))
    parts.append("Upstream 05-03 class %s; UWRE-12 status %s." % (cls, uwre12))
    if failing:
        parts.append("Failing gates: " + "; ".join("%s (%s)" % (g, d) for g, d in failing) + ".")
    parts.append(ui_claim)
    return " ".join(parts)


class Unclassified(Exception):
    pass


def derive_claim(expect_exit, gates_doc, v1280, variants, evidence_text, done, cls, route, aa=None, hashes=None, cls_error=None) -> dict:
    """UWRE-09 status from stored VID gate results and the 05-03 class, per the plan-05-05 table. Raises Unclassified (nothing is written) on any
    row not in the table. VERIFIED is never produced."""
    if cls_error:
        raise Unclassified("05-03 classifier failed: %s" % cls_error)
    ents = _gate_entries(gates_doc)
    if not ents:
        raise Unclassified("no VID gate entries")
    cur = hashes or code_hashes()
    stale = [k for k, v in ents.items() if v.get("sha") != cur]
    if stale:
        raise Unclassified("stale or missing code hashes on %s" % sorted(stale))
    rc = results_rc({"gates": ents})
    if any(v.get("result") not in ("PASS", "BLOCKED", "FAIL") for v in ents.values()):
        raise Unclassified("unknown result value")
    bl = {k: v for k, v in ents.items() if v.get("result") == "BLOCKED"}
    if any(v.get("code") not in BLOCKED_CODES for v in bl.values()):
        raise Unclassified("BLOCKED code not on the list")
    if rc != expect_exit:
        raise Unclassified("--expect-exit %d disagrees with stored gate results (%d)" % (expect_exit, rc))
    real = real_sample(env={})
    uwre12 = (done.get("UWRE-12") or {}).get("status", "ABSENT")
    failing = [(k, v["detail"][:200]) for k, v in sorted(ents.items()) if v.get("result") == "FAIL"]
    if rc == 0:
        if route != "MEASURE":
            raise Unclassified("exit 0 with class %s (route %s)" % (cls, route))
        status, short = "DONE-WITH-LIMITS", "LOAD-ROWS-ONLY"
        rep = ((v1280 or {}).get("ui_motion") or {}).get("replay_error")
        if rep is None or not 0 <= rep <= 0.03:
            raise Unclassified("exit 0 but no measured UI replay error within 0.03 in video-1280.json")
        ui = "UI motion: one load-triggered UI row, start and duration within two frame periods of the truth row, replay error %s; scope is load rows only; upstream class %s, UWRE-12 %s." % (rep, cls, uwre12)
    elif rc == 3:
        if route != "BLOCKED_NOISY" or set(bl) != {"V-UWRE-P5D-VID-09"} or bl["V-UWRE-P5D-VID-09"].get("code") != "MOTION_INSTRUMENT_NOISY":
            raise Unclassified("exit 3 with class %s / blocked %s" % (cls, sorted(bl)))
        status, short = "EXPERIMENTAL", "INCONCLUSIVE"
        ui = "UI motion INCONCLUSIVE because the motion instrument was noisy (MOTION_INSTRUMENT_NOISY, A/A %s)." % aa
    else:
        miss = [g for g, _ in failing if not re.search(r"^%s %s:" % (MC_MARK, re.escape(g)), evidence_text, re.M)]
        if miss:
            raise Unclassified("failing gates without a recorded change of method in EVIDENCE.md: %s" % miss)
        has_metrics = bool(v1280 and (v1280.get("score") or {}).get("per_width"))
        status, short = ("EXPERIMENTAL" if has_metrics else "BLOCKED"), "NOT-CLAIMED"
        passing = sorted(k.rsplit("-", 1)[1] for k, v in ents.items() if v["result"] == "PASS")
        ui = "UI motion NOT CLAIMED (VID-09 %s); only what the passing gates VID-%s support." % (ents.get("V-UWRE-P5D-VID-09", {}).get("result", "absent"), ",".join(passing))
    if not has_note_inputs(v1280):
        if status != "BLOCKED":
            raise Unclassified("video-1280.json has no per-width score")
        return {"status": status, "ui_motion_claim": short, "ui_motion_text": ui, "rc": rc, "failing": [g for g, _ in failing],
                "note": "No measured metrics in video-1280.json (class %s, UWRE-12 %s). Failing gates: %s. Real filmed-screen sample UNVERIFIED (%s). Mobile inferred only on request. No OCR on this host. Match level None. %s" % (
                    cls, uwre12, "; ".join("%s (%s)" % f for f in failing), real["reason"], ui)}
    note = _status_note(status, v1280, variants, cls, route, uwre12, real, failing, ui)
    return {"status": status, "ui_motion_claim": short, "ui_motion_text": ui, "note": note, "rc": rc, "failing": [g for g, _ in failing]}


def has_note_inputs(v1280) -> bool:
    try:
        return bool(v1280["score"]["per_width"][str(VIEW_W)]["blank"])
    except (KeyError, TypeError):
        return False


PROBE_P5D = ["python3", "-I", "-c", "import subprocess,sys,re;o=subprocess.run(['python3','tools/uwre_pw_shim.py','tools/test_uwre_p5d.py'],capture_output=True,text=True).stdout;m=re.findall(r'(\\d+)/(\\d+) passed, (\\d+) blocked',o);sys.exit(0 if m and m[-1][0]==m[-1][1] and m[-1][2]=='0' and not re.search(r'^FAIL',o,re.M) else 1)"]


def claim_entry(d: dict) -> dict:
    ent = {"status": d["status"], "evidence": ".planning/workstreams/uwre/phases/05-video-screenshot-and-component/EVIDENCE.md", "note": d["note"]}
    if d["status"] == "DONE-WITH-LIMITS":
        ent["probe"] = PROBE_P5D
    return ent


def write_claim(ent: dict, path=None, key="UWRE-09") -> None:
    p = Path(path or DONE_STATUS)
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc[key] = ent
    p.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
