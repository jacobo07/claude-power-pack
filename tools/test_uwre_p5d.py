#!/usr/bin/env python3
"""V-UWRE-P5D gates (Phase 5, plans 05-04 and 05-05, video mode UWRE-09: VID-01..14, CLM-01, DOC-01..02, CLOSE-01 = 18 gates). python3 tools/uwre_pw_shim.py tools/test_uwre_p5d.py [--only PREFIX[,PREFIX]]
Lines `PASS|FAIL|BLOCKED name :: detail`, final `P/T passed, B blocked`. Exit 0 when P equals T, 3 when no FAIL and every BLOCKED has the closed
code MOTION_INSTRUMENT_NOISY, 1 on any FAIL (or when --only selects nothing). Results merge into video-gates.json in the phase directory.
Fixture: owned Inmobiliaria template recorded at 1280x900 (uwre-data/video/t2, outside git). A gate fails when the measurement misses its bound;
no bound was widened to make a gate pass."""
import argparse
import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
from modules.uwre import judge as J, motion as M, video as V, store  # noqa: E402

DATA = Path(os.path.expanduser("~/missions/uwre-data"))
ROOT = Path(os.environ.get("UWRE_RUNS", str(DATA / "runs")))
T2 = DATA / "video" / "t2"
GATES_FILE = V.PHASE_DIR / "video-gates.json"
TMP = Path(tempfile.mkdtemp(prefix="uwre-t5d-"))
TOL = 2.0
GATES, CACHE = [], {}
BLOCK = "█"
FAKE = ("lorem", "ipsum", "dolor", "amet", "consectetur")


def gate(name):
    def deco(fn):
        GATES.append((name, fn)); return fn
    return deco


def truth(tag="plain"):
    return json.loads((T2 / "truth.json").read_text(encoding="utf-8"))


def analysis(tag="plain"):
    if tag not in CACHE:
        # the variants are re-renderings of the same frames, so the rest-window start frame measured on the plain recording applies to them
        # (the burnt-in counter does not survive a perspective warp and is not read there)
        st = None if tag == "plain" else analysis()["start_frame"]
        CACHE[tag] = V.analyze_video(str(T2 / (tag + ".mp4")), truth(), start=st)
    return CACHE[tag]


def fx2():
    return store.Run.open("fx2", ROOT)


def truth_steps():
    s = [x["scroll_y"] for x in truth()["scroll_schedule"]]
    return [b - a for a, b in zip(s, s[1:])]


def site_text_ok(d):
    import re
    txt = ""
    for p in Path(d).rglob("*.html"):
        txt += re.sub(r"<[^>]+>", "", p.read_text(encoding="utf-8"))
    body = txt.replace("&nbsp;", " ")
    stray = {c for c in body if not c.isspace() and c != BLOCK and c not in "«»"}
    low = body.lower()
    return not stray and not any(w in low for w in FAKE), len(stray)


@gate("V-UWRE-P5D-VID-01")
def vid01():
    t = truth()
    r = V.motion_route()
    bad = []
    for tag in ("plain", "plain-perspective", "plain-sway", "plain-crf30"):
        p = V.probe(T2 / (tag + ".mp4"))
        if abs(p["fps"] - 30) > 0.01 or not p["packets_equal_decoded"]:
            bad.append(tag)
    need = ("motion_class", "route", "sampler", "element_rects", "truth_rows", "timecode", "scroll_schedule", "mp4_sha256", "full_page_height")
    miss = [k for k in need if k not in t]
    tracked = subprocess.run(["git", "ls-files", "--", str(T2)], capture_output=True, text=True, cwd=V.REPO).stdout.strip()
    ok = not bad and not miss and t["motion_class"] == r["class"] and t["route"] == r["route"] and not tracked
    return ("PASS" if ok else "FAIL"), "class %s route %s (stored %s/%s); 4 videos 30 fps decoded==packets, bad %s; truth.json missing %s; media tracked by git: %s" % (
        r["class"], r["route"], t["motion_class"], t["route"], bad, miss, bool(tracked))


@gate("V-UWRE-P5D-VID-02")
def vid02():
    src = (T2 / "plain.mp4").read_bytes()
    cases = {"truncated": src[: len(src) // 2], "text": b"not a video at all\n" * 50, "empty": b""}
    got, bad = {}, []
    for k, b in cases.items():
        p = TMP / (k + ".mp4"); p.write_bytes(b)
        try:
            V.probe(p); bad.append(k + ":accepted")
        except V.VideoRejected as e:
            got[k] = str(e)[:50]
    try:
        V.probe(T2 / "plain.mp4")
    except V.VideoRejected as e:
        bad.append("control-rejected:" + str(e)[:40])
    return ("FAIL" if bad else "PASS"), "truncated, text and empty rejected with VideoRejected, valid control accepted; problems %s" % bad


def _raw_frame(tag, k):
    import cv2
    cap = cv2.VideoCapture(str(T2 / (tag + ".mp4"))); cap.set(cv2.CAP_PROP_POS_FRAMES, k); ok, f = cap.read(); cap.release()
    return f


@gate("V-UWRE-P5D-VID-03")
def vid03():
    a, p = analysis(), analysis("plain-perspective")
    k = p["plateaus"][1][1]
    ref = a["_frames"][a["plateaus"][1][1]].astype(np.float32)
    got = p["_frames"][k].astype(np.float32)
    good = float(np.abs(ref - got).mean())
    raw = _raw_frame("plain-perspective", k)
    # the pipeline's quad: per-frame candidates fused and refined on the edge profile (same recorded quad, same tolerance)
    q = {"quad": p.get("median_quad"), "kind": p["quad_kind"]}
    if q["quad"] is None:
        return "FAIL", "no quad found in the perspective variant (kind %s)" % q["kind"]
    wrong = np.array(q["quad"], float) + np.array([[40, 0], [40, 0], [-40, 0], [-40, 0]])
    wimg = V.rectify(raw, wrong.tolist(), (V.VIEW_W, V.VIEW_H)).astype(np.float32)
    bad = float(np.abs(ref - wimg).mean())
    known = np.array(truth()["variants"]["perspective"]["quad"], float)
    qerr = float(np.abs(np.array(q["quad"], float) - known).max())
    ok = q["kind"] == "quad" and qerr <= TOL and good < 8.0 and bad > 2 * good
    return ("PASS" if ok else "FAIL"), "perspective quad found (kind %s, refined %s over %s frames), max corner error vs the recorded quad %.2f px (tol %.1f); rectified-vs-plain MAD %.2f; wrong-quad control MAD %.2f (must exceed 2x and the good one stay under 8)" % (q["kind"], p.get("quad_refined"), p.get("refined_frames"), qerr, TOL, good, bad)


@gate("V-UWRE-P5D-VID-04")
def vid04():
    a = analysis()
    n, want = len(a["plateaus"]), len(truth()["scroll_schedule"])
    return ("PASS" if n == want else "FAIL"), "%d plateaus found, truth schedule has %d stops; groups %s" % (n, want, a["plateaus"])


@gate("V-UWRE-P5D-VID-05")
def vid05():
    a = analysis()
    want = truth_steps()
    got = a["offsets_used"]
    dec = [o["status"] for o in a["offsets"]]
    err = [None if g is None else abs(g - w) for g, w in zip(got, want)]
    ok = len(got) == len(want) and all(e is not None and e <= TOL for e in err)
    return ("PASS" if ok else "FAIL"), "offsets %s, truth %s, abs error %s (tol %.1f px), status %s" % (
        [None if g is None else round(g, 1) for g in got], want, [None if e is None else round(e, 1) for e in err], TOL, dec)


def _header_pages():
    """Synthetic control from the real stitched page: viewport windows at known offsets with a drawn header band, and a copy without."""
    page = analysis()["_page"]
    H = V.VIEW_H
    offs = [0, 500, 1000, 1500]
    wins = [page[o:o + H].copy() for o in offs if o + H <= page.shape[0]]
    hdr = [w.copy() for w in wins]
    for w in hdr:
        cols = (40 + (np.arange(w.shape[1]) * 37 % 160)).astype(w.dtype)   # a textured bar (a flat one carries no fixed-overlay evidence)
        w[:64] = cols[None, :, None]
        w[10:20, 100:400] = (230, 230, 230)
    return [V.to_gray(w) for w in wins], [V.to_gray(w) for w in hdr]


@gate("V-UWRE-P5D-VID-06")
def vid06():
    a = analysis()
    fh = float(truth()["full_page_height"])
    tol = J.assert_frozen(fx2().dir)["thresholds"]["height_delta_px_max"]
    delta = abs(a["stitched_height"] - fh)
    plain, hdr = _header_pages()
    fl = a["noise_floor"]
    pos = V.fixed_bands(hdr, fl)
    neg = V.fixed_bands(plain, fl)
    ctl = pos["top"] >= 48 and neg["top"] == 0 and neg["bottom"] == 0
    ok = delta <= tol and ctl
    return ("PASS" if ok else "FAIL"), "stitched height %d vs truth %d, delta %d (frozen tol %.1f); real fixed bands top %d bottom %d; synthetic header found top %d (positive control), no-fixed control top %d bottom %d, controls %s" % (
        a["stitched_height"], fh, delta, tol, a["fixed"]["top"], a["fixed"]["bottom"], pos["top"], neg["top"], neg["bottom"], "fired" if ctl else "DID NOT FIRE")


@gate("V-UWRE-P5D-VID-07")
def vid07():
    from modules.uwre import shots as S  # noqa: F401
    r = V.video_to_site(str(T2 / "plain.mp4"), truth(), TMP / "site", "vid07-" + TMP.name[-6:], truth_run=fx2(), root=ROOT, analysis=analysis(), work=TMP / "w", allowed_use="owned")
    sc = r["score"]["per_width"][str(V.VIEW_W)] if str(V.VIEW_W) in r["score"]["per_width"] else r["score"]["per_width"][V.VIEW_W]
    cand, blank = sc["candidate"], sc["blank"]
    CACHE["score"] = sc
    clean, stray = site_text_ok(TMP / "site")
    mad = cand["pixel_mad"] < blank["pixel_mad"]
    ts = cand["tolerance_share"] > blank["tolerance_share"]
    valid = sc.get("validity", {}).get("ok", sc.get("valid", None))
    ok = mad and ts and clean and valid is not False
    return ("PASS" if ok else "FAIL"), "pixel MAD cand %.2f blank %.2f (%s); tolerance_share cand %.4f blank %.4f (%s); validity %s; site text only U+2588/space %s (stray %d, no fake tokens)" % (
        cand["pixel_mad"], blank["pixel_mad"], "beats" if mad else "DOES NOT BEAT", cand["tolerance_share"], blank["tolerance_share"], "beats" if ts else "DOES NOT BEAT", valid, clean, stray)


@gate("V-UWRE-P5D-VID-08")
def vid08():
    a, s = analysis(), analysis("plain-sway")
    amp = s["camera_amplitude_px"]
    err = [abs(amp[i] - V.SWAY_AMP[i]) for i in (0, 1)]
    plain_amp = a["camera_amplitude_px"]
    off = [None if x is None or y is None else abs(x - y) for x, y in zip(a["offsets_used"], s["offsets_used"])]
    ok = all(e <= TOL for e in err) and all(o is not None and o <= TOL for o in off)
    return ("PASS" if ok else "FAIL"), "camera amplitude %s vs known %s (err %s), no-sway recording reads %s (control, should be near 0); scroll offsets vs no-sway abs diff %s (tol %.1f); channels separate: camera, scroll, ui" % (
        [round(x, 2) for x in amp], list(V.SWAY_AMP), [round(e, 2) for e in err], [round(x, 2) for x in plain_amp], [None if o is None else round(o, 1) for o in off], TOL)


@gate("V-UWRE-P5D-VID-09")
def vid09():
    t = truth()
    if t["route"] == "BLOCKED_NOISY":
        return "BLOCKED", ("noisy motion instrument, no row recovered or emitted", "MOTION_INSTRUMENT_NOISY")
    from playwright.sync_api import sync_playwright
    a = analysis()
    frames = a["_frames"]
    rf = V.read_frames(str(T2 / "plain.mp4"))
    raw = rf[0] if isinstance(rf, tuple) else rf
    rec = V.recover_ui_rows(raw, t, start=a["start_frame"])
    rows = rec["rows"]
    truth_rows = {r["ord"]: r for r in t["truth_rows"] if r.get("property") == "opacity"}
    fps_ms = 1000.0 / V.FPS
    det = []
    for r in rows:
        best = min(truth_rows.values(), key=lambda x: abs(x["delay_ms"] - r["delay_ms"]), default=None)
        det.append((r["ord"], round(r["delay_ms"]), round(r["duration_ms"]), best and best["ord"], best and round(best["delay_ms"]), best and round(best["duration_ms"])))
    matched = [d for d in det if d[3] is not None and abs(d[1] - d[4]) <= 2 * fps_ms and abs(d[2] - d[5]) <= 2 * fps_ms]
    V.video_to_site(str(T2 / "plain.mp4"), t, TMP / "site09", "vid09-" + TMP.name[-6:], truth_run=None, root=ROOT, analysis=a, work=TMP / "w09", allowed_use="owned")
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        try:
            em = V.emit_ui_rows(TMP / "site09", rows, rec["boxes"], TMP / "emitted", br)
            replayed = bool(em["report"])
        finally:
            br.close()
    ok = bool(rows) and len(matched) == len(rows) and replayed
    return ("PASS" if ok else "FAIL"), "%d frame-recovered rows, %d within 2 frame periods (%.1f ms) of truth (start,duration); recovered/nearest-truth %s; emitted %s, listed unemitted %d; boxes from entrance change %d" % (
        len(rows), len(matched), 2 * fps_ms, det[:6], replayed, len(em["listed"]), len(rec["boxes"]))


def _classes():
    base = None
    from test_uwre_p5c import _fixture_results
    base = _fixture_results()
    onr = {"trigger": "scroll", "replay_error": 0.2, "attempts": [{"method": "a", "error": 0.3}, {"method": "b", "error": 0.2}]}
    d = {"O1": base}
    o2 = copy.deepcopy(base); o2["rows"]["m3_opacity"] = onr; d["O2"] = o2
    o3 = copy.deepcopy(base)
    o3["villa"] = {"status": "FAILED", "code": "VILLA_ACQUISITION_FAILED", "first_error": "x"}
    for g in ("V-UWRE-P5C-MO-06", "V-UWRE-P5C-MO-07", "V-UWRE-P5C-MO-08"):
        o3["gates"][g] = {"result": "BLOCKED", "detail": "x", "code": "VILLA_ACQUISITION_FAILED"}
    o3["rows"]["m2_opacity"] = {"trigger": "scroll", "unmeasured": True, "reason_code": "VILLA_ACQUISITION_FAILED"}
    d["O3"] = o3
    o4 = copy.deepcopy(base)
    o4["gates"]["V-UWRE-P5C-MO-08"] = {"result": "BLOCKED", "detail": "x", "code": "GSAP_ASSET_MISSING"}
    o4["rows"]["m4_transform"] = {"trigger": "scroll", "unsupported_native": True, "replay_error": None, "reason_code": "GSAP_ASSET_MISSING", "attempts": []}
    d["O4"] = o4
    o5 = copy.deepcopy(base)
    o5["noise"].update(aa_rmse=0.09, method_changes=[{"n": 1, "text": "x"}])
    o5["gates"]["V-UWRE-P5C-MO-01"] = {"result": "FAIL", "detail": "A/A above 0.03 INCONCLUSIVE"}
    for k in o5["rows"]:
        o5["rows"][k] = {"trigger": o5["rows"][k]["trigger"], "replay_error": 0.01, "attempts": []}
    d["O5"] = o5
    u = copy.deepcopy(base); u["rows"]["m2_opacity"]["label"] = "REPRODUCED"; u["rows"]["m2_opacity"]["replay_error"] = 0.2
    d["UNCLASSIFIED"] = u
    return d


@gate("V-UWRE-P5D-VID-10")
def vid10():
    want = {"O1": "MEASURE", "O2": "MEASURE", "O3": "MEASURE", "O4": "MEASURE", "O5": "BLOCKED_NOISY", "UNCLASSIFIED": "STOP"}
    got, bad = {}, []
    for k, doc in _classes().items():
        p = TMP / ("fx-%s.json" % k); p.write_text(json.dumps(doc), encoding="utf-8")
        try:
            r = V.motion_route(p); got[k] = r["route"]
        except V.PreconditionError:
            got[k] = "STOP"
        if got[k] != want[k]:
            bad.append((k, got[k]))
    return ("FAIL" if bad else "PASS"), "real 05-03 classifier on crafted fixtures: %s; wrong %s" % (got, bad)


@gate("V-UWRE-P5D-VID-11")
def vid11():
    from playwright.sync_api import sync_playwright
    if "score" not in CACHE:
        vid07()
    r = V.video_to_site(str(T2 / "plain.mp4"), truth(), TMP / "site11", "vid11-" + TMP.name[-6:], truth_run=None, root=ROOT, analysis=analysis(), work=TMP / "w11", allowed_use="owned")
    m = V.infer_mobile(r["_boxes"], TMP / "mobile", fx2())
    clean, stray = site_text_ok(TMP / "mobile")
    cli = subprocess.run([sys.executable, "-I", os.path.join(HERE, "uwre_video.py"), "run", "--help"], capture_output=True, text=True, timeout=60).stdout
    inferred = all(f["status"] == "inferred" for f in m["facts"].values()) and not m["observed_widths"] and not m["merged_into_observed"]
    ok = inferred and "mobile inferred" in m["statement"] and "--infer-mobile" in cli and clean and "score_inferred" in m
    return ("PASS" if ok else "FAIL"), "widths %s all status inferred %s, statement says mobile inferred, scored in separate field score_inferred, option --infer-mobile only, text only U+2588 %s (stray %d)" % (list(m["facts"]), inferred, clean, stray)


# ------------------------------------------------------------------ plan 05-05 gates
def _banned_hits(text):
    low = text.lower()
    return [b for b in V.BANNED if b in low]


@gate("V-UWRE-P5D-VID-12")
def vid12():
    doc = V.variants_run(truth(), T2, fx2(), ROOT, TMP / "v12w", TMP / "v12s")
    V.VARIANTS_JSON.write_text(json.dumps(doc, indent=1, default=str), encoding="utf-8")
    bad = []
    for tag in ("plain-perspective", "plain-crf30"):
        v = doc["variants"].get(tag)
        if not v:
            bad.append(tag + ":missing"); continue
        for k in ("candidate", "blank", "uncertainty", "claim_sentence", "ui_motion", "thresholds_met"):
            if k not in v:
                bad.append("%s:no %s" % (tag, k))
        if not isinstance(v.get("beats_blank"), bool):
            bad.append(tag + ":beats_blank not measured")
        if v.get("match_level") not in (None, "LOOKS-SAME"):
            bad.append(tag + ":match_level " + str(v.get("match_level")))
        if v["ui_motion"]["status"] not in ("MEASURED", "UNMEASURED", "INCONCLUSIVE"):
            bad.append(tag + ":ui status")
        clean, stray = site_text_ok(v["site_dir"])
        if not clean:
            bad.append("%s:site text stray %d" % (tag, stray))
    txt = V.VARIANTS_JSON.read_text(encoding="utf-8") + (V.VIDEO_JSON.read_text(encoding="utf-8") if V.VIDEO_JSON.is_file() else "")
    bad += ["banned:" + b for b in _banned_hits(txt)]
    summ = {t: (v["beats_blank"], v["ui_motion"]["status"]) for t, v in doc["variants"].items()}
    return ("FAIL" if bad else "PASS"), "variants recorded with their own blank baselines (beats_blank, ui status): %s; problems %s" % (summ, bad)


@gate("V-UWRE-P5D-VID-13")
def vid13():
    d = json.loads(V.VIDEO_JSON.read_text(encoding="utf-8"))
    w = d["score"]["per_width"][str(V.VIEW_W)]
    bad = []
    if d.get("blank_baseline") != V.blank_numbers(w):
        bad.append("blank_baseline differs from the scored blank")
    if d.get("claim_sentence") != V.claim_sentence(w) or w.get("claim_sentence") != d.get("claim_sentence"):
        bad.append("claim sentence not the tool's")
    both = w["beats_blank"] is True and w["below_threshold"] is True
    if (V.SENT_BEATS in d["claim_sentence"]) != both:
        bad.append("exact phrase present=%s but both booleans=%s" % (V.SENT_BEATS in d["claim_sentence"], both))
    cand = {"pixel_mad": 1.0, "tolerance_share": 0.5}; blk = {"pixel_mad": 2.0, "tolerance_share": 0.1}
    c1 = V.claim_sentence({"candidate": cand, "blank": blk, "beats_blank": False, "below_threshold": True, "thresholds_met": {"a": False}})
    c2 = V.claim_sentence({"candidate": cand, "blank": blk, "beats_blank": True, "below_threshold": True, "thresholds_met": {"a": False}})
    c3 = V.claim_sentence({"candidate": cand, "blank": blk, "beats_blank": True, "below_threshold": False, "thresholds_met": {"a": True}})
    if V.SENT_BEATS in c1 or V.SENT_BEATS not in c2 or "meets" not in c3 or V.SENT_BEATS in c3:
        bad.append("controls: %r | %r | %r" % (c1[:40], c2[:40], c3[:40]))
    return ("FAIL" if bad else "PASS"), "blank tolerance_share %s pixel MAD %s beside the candidate; sentence: %s; problems %s" % (
        d["blank_baseline"]["tolerance_share"], d["blank_baseline"]["pixel_mad"], d["claim_sentence"][:150], bad)


@gate("V-UWRE-P5D-VID-14")
def vid14():
    bad = []
    un = V.real_sample(env={})
    if un["status"] != "UNVERIFIED" or un["reason"] != V.REAL_MISSING or un["status"] in ("PASS", "VERIFIED"):
        bad.append("unset not UNVERIFIED with the exact reason")
    url = V.real_sample(env={V.REAL_ENV: "https://example.com/x.mp4"})
    if url["status"] != "REFUSED":
        bad.append("URL not refused")
    fileurl = V.real_sample(env={V.REAL_ENV: "file:///etc/passwd"})
    if fileurl["status"] != "REFUSED":
        bad.append("file: URL not refused")
    ph = V.real_sample(env={}, phone=TMP / "no-such.mp4")
    if ph["phone_recording_info_only"] != "absent" or ph["status"] != "UNVERIFIED":
        bad.append("absent phone recording not recorded absent")
    st = V.real_sample(env={V.REAL_ENV: str(T2 / "plain.mp4")})
    if st["status"] != "UNVERIFIED" or "sha256" not in st.get("sample", {}):
        bad.append("supplied file not recorded by path and sha256 as UNVERIFIED")
    return ("FAIL" if bad else "PASS"), "labelling check only: unset -> %s '%s'; URL refused; phone recording (information only, never lifts the label) %s; problems %s" % (
        un["status"], un["reason"], un["phone_recording_info_only"], bad)


def _crafted_gates(overrides=None, sha=None):
    g = {"V-UWRE-P5D-VID-%02d" % i: {"result": "PASS", "detail": "x", "sha": sha or V.code_hashes()} for i in range(1, 15)}
    for k, v in (overrides or {}).items():
        g[k] = dict(g[k], **v)
    return {"gates": g}


def _clm_cases():
    v1280 = json.loads(V.VIDEO_JSON.read_text(encoding="utf-8"))
    var = json.loads(V.VARIANTS_JSON.read_text(encoding="utf-8")) if V.VARIANTS_JSON.is_file() else {"variants": {}}
    v_ok = copy.deepcopy(v1280); v_ok["ui_motion"] = {"replay_error": 0.012}
    done = {"UWRE-12": {"status": "EXPERIMENTAL"}}
    return v1280, v_ok, var, done


def _d(exp, gdoc, v, var, ev, done, cls, route, **kw):
    return V.derive_claim(exp, gdoc, v, var, ev, done, cls, route, aa=0.014, **kw)


@gate("V-UWRE-P5D-CLM-01")
def clm01():
    v1280, v_ok, var, done = _clm_cases()
    bad, got = [], {}
    def expect(name, fn, status=None, raises=False):
        try:
            r = fn()
        except V.Unclassified as e:
            got[name] = "UNCLASSIFIED"
            if not raises:
                bad.append("%s raised %s" % (name, e))
            return None
        got[name] = r["status"]
        if raises:
            bad.append("%s should be UNCLASSIFIED, got %s" % (name, r["status"]))
        elif status and r["status"] != status:
            bad.append("%s status %s != %s" % (name, r["status"], status))
        return r
    r1 = expect("allpass-O1", lambda: _d(0, _crafted_gates(), v_ok, var, "", done, "O1", "MEASURE"), "DONE-WITH-LIMITS")
    r5 = expect("noisy-O5", lambda: _d(3, _crafted_gates({"V-UWRE-P5D-VID-09": {"result": "BLOCKED", "code": "MOTION_INSTRUMENT_NOISY"}}), v1280, var, "", done, "O5", "BLOCKED_NOISY"), "EXPERIMENTAL")
    if r5 and ("INCONCLUSIVE" not in r5["note"] or "MOTION_INSTRUMENT_NOISY" not in r5["note"] or "0.014" not in r5["note"] or "MOVES" + "-SAME" in r5["note"] or "replay" in r5["note"].lower()):
        bad.append("O5 note wording")
    ev = "\n".join("%s V-UWRE-P5D-VID-%02d: tried another method" % (V.MC_MARK, i) for i in (3, 5))
    gf = _crafted_gates({"V-UWRE-P5D-VID-03": {"result": "FAIL", "detail": "corner 17.8"}, "V-UWRE-P5D-VID-05": {"result": "FAIL", "detail": "492 vs 600"}})
    rf = expect("fail-with-method-change", lambda: _d(1, gf, v1280, var, ev, done, "O4", "MEASURE"), "EXPERIMENTAL")
    if rf and ("VID-03" not in rf["note"] or "VID-05" not in rf["note"]):
        bad.append("failing gates not named")
    expect("fail-no-method-change", lambda: _d(1, gf, v1280, var, "", done, "O4", "MEASURE"), raises=True)
    expect("fail-no-metrics", lambda: _d(1, gf, {"score": {"per_width": {}}}, var, ev, done, "O4", "MEASURE"), "BLOCKED")
    expect("exit0-O5", lambda: _d(0, _crafted_gates(), v_ok, var, "", done, "O5", "BLOCKED_NOISY"), raises=True)
    expect("exit3-O3", lambda: _d(3, _crafted_gates({"V-UWRE-P5D-VID-09": {"result": "BLOCKED", "code": "MOTION_INSTRUMENT_NOISY"}}), v1280, var, "", done, "O3", "MEASURE"), raises=True)
    expect("unlisted-code", lambda: _d(3, _crafted_gates({"V-UWRE-P5D-VID-09": {"result": "BLOCKED", "code": "SOMETHING_ELSE"}}), v1280, var, "", done, "O5", "BLOCKED_NOISY"), raises=True)
    expect("stale-hash", lambda: _d(0, _crafted_gates(sha={"video.py": "0", "uwre_video.py": "0"}), v_ok, var, "", done, "O1", "MEASURE"), raises=True)
    expect("classifier-exit1", lambda: _d(0, _crafted_gates(), v_ok, var, "", done, None, None, cls_error="exit 1"), raises=True)
    expect("expect-exit-mismatch", lambda: _d(0, gf, v1280, var, ev, done, "O4", "MEASURE"), raises=True)
    # --write leaves done_status.json byte-identical for UNCLASSIFIED, through the real CLI
    before = V.DONE_STATUS.read_bytes()
    stale = TMP / "stale-gates.json"; stale.write_text(json.dumps(_crafted_gates(sha={"video.py": "0", "uwre_video.py": "0"})), encoding="utf-8")
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "uwre_video.py"), "--claim", "UWRE-09", "--expect-exit", "0", "--results", str(stale), "--write"], capture_output=True, text=True, timeout=120)
    if p.returncode != 1 or V.DONE_STATUS.read_bytes() != before:
        bad.append("UNCLASSIFIED CLI rc %d or file changed" % p.returncode)
    # real data: the entry in done_status equals what the tool derives now
    try:
        gd = json.loads(GATES_FILE.read_text(encoding="utf-8"))
        r = V.motion_route()
        real = V.derive_claim(V.results_rc({"gates": V._gate_entries(gd)}), gd, json.loads(V.VIDEO_JSON.read_text(encoding="utf-8")), json.loads(V.VARIANTS_JSON.read_text(encoding="utf-8")),
                              V.EVIDENCE_MD.read_text(encoding="utf-8"), json.loads(V.DONE_STATUS.read_text(encoding="utf-8")), r["class"], r["route"], aa=r["aa_rmse"])
        have = json.loads(V.DONE_STATUS.read_text(encoding="utf-8")).get("UWRE-09")
        if have != V.claim_entry(real):
            bad.append("done_status UWRE-09 differs from the derivation (status %s)" % real["status"])
        if real["status"] == "VERIFIED":
            bad.append("VERIFIED")
        got["real"] = real["status"]
    except V.Unclassified as e:
        bad.append("real data UNCLASSIFIED: %s" % e)
    return ("FAIL" if bad else "PASS"), "table rows on crafted inputs %s; problems %s" % (got, bad)


@gate("V-UWRE-P5D-DOC-01")
def doc01():
    cli = os.path.join(HERE, "uwre_video.py")
    bad = []
    for sc in ("record", "probe", "crop", "run", "score", "variants"):
        p = subprocess.run([sys.executable, "-I", cli, sc, "--help"], capture_output=True, text=True, timeout=60)
        if p.returncode != 0:
            bad.append("%s rc %d" % (sc, p.returncode))
    main = subprocess.run([sys.executable, "-I", cli, "--help"], capture_output=True, text=True, timeout=60)
    run = subprocess.run([sys.executable, "-I", cli, "run", "--help"], capture_output=True, text=True, timeout=60).stdout
    for opt in ("--check-exit", "--claim", "--expect-exit", "--write"):
        if opt not in main.stdout:
            bad.append("main help lacks " + opt)
    if main.returncode != 0 or "--infer-mobile" not in run:
        bad.append("--infer-mobile")
    return ("FAIL" if bad else "PASS"), "every documented video command answers --help with exit 0; problems %s" % bad


def check_note(note, v1280, variants, route, cls, uwre12, aa=None):
    """Problems in a UWRE-09 note against the measured files (empty list = clean)."""
    bad = []
    w = v1280["score"]["per_width"][str(V.VIEW_W)]
    bl = w["blank"]
    ents = [w] + list((variants or {}).get("variants", {}).values())
    any_beats = any(e.get("beats_blank") is True and e.get("below_threshold") is True for e in ents)
    if (V.SENT_BEATS in note) != any_beats:
        bad.append("beats-blank phrase present=%s but measured both-true=%s" % (V.SENT_BEATS in note, any_beats))
    if str(bl["tolerance_share"]) not in note or str(bl["pixel_mad"]) not in note:
        bad.append("blank baseline numbers not quoted")
    for need in ("UNVERIFIED", "mobile inferred", "no ocr", "match level %s" % v1280.get("match_level"), "class %s" % cls, "uwre-12 status %s" % uwre12):
        if need.lower() not in note.lower():
            bad.append("missing: " + need)
    if route == "MEASURE":
        if "NOT CLAIMED" not in note and "load rows only" not in note:
            bad.append("no load-rows-only scope")
        re_ = (v1280.get("ui_motion") or {}).get("replay_error")
        if re_ is not None and str(re_) not in note:
            bad.append("replay error not quoted")
    elif route == "BLOCKED_NOISY":
        if "INCONCLUSIVE" not in note or "MOTION_INSTRUMENT_NOISY" not in note or (aa is not None and str(aa) not in note):
            bad.append("noisy route wording")
        if "MOVES" + "-SAME" in note or "replay" in note.lower():
            bad.append("noisy route claims replay or MOVES-SAME")
    bad += ["banned phrase: " + b for b in _banned_hits(note)]
    return bad


@gate("V-UWRE-P5D-DOC-02")
def doc02():
    v1280, v_ok, var, done = _clm_cases()
    bad = []
    have = json.loads(V.DONE_STATUS.read_text(encoding="utf-8")).get("UWRE-09")
    if not have:
        return "FAIL", "no UWRE-09 entry in done_status.json"
    r = V.motion_route()
    bad += ["real note: " + b for b in check_note(have["note"], v1280, var, r["route"], r["class"], done.get("UWRE-12", {}).get("status") or json.loads(V.DONE_STATUS.read_text(encoding="utf-8"))["UWRE-12"]["status"], r["aa_rmse"])]
    # generated MEASURE and BLOCKED_NOISY notes pass the checker; controls are flagged
    d12 = json.loads(V.DONE_STATUS.read_text(encoding="utf-8"))["UWRE-12"]["status"]
    m = V.derive_claim(0, _crafted_gates(), v_ok, var, "", {"UWRE-12": {"status": d12}}, "O1", "MEASURE", aa=0.014)
    n = V.derive_claim(3, _crafted_gates({"V-UWRE-P5D-VID-09": {"result": "BLOCKED", "code": "MOTION_INSTRUMENT_NOISY"}}), v1280, var, "", {"UWRE-12": {"status": d12}}, "O5", "BLOCKED_NOISY", aa=0.014)
    bad += ["generated MEASURE: " + b for b in check_note(m["note"], v_ok, var, "MEASURE", "O1", d12)]
    bad += ["generated NOISY: " + b for b in check_note(n["note"], v1280, var, "BLOCKED_NOISY", "O5", d12, 0.014)]
    ctl = {
        "banned phrase": (m["note"] + " This is " + "pixel" + "-perfect.", v_ok, "MEASURE", "O1"),
        "omits blank numbers": (m["note"].replace(str(v1280["score"]["per_width"][str(V.VIEW_W)]["blank"]["pixel_mad"]), "?"), v_ok, "MEASURE", "O1"),
        "noisy note with MOVES-SAME": (n["note"] + " MOVES" + "-SAME.", v1280, "BLOCKED_NOISY", "O5"),
        "measure omits class": (m["note"].replace("class O1", "class ?"), v_ok, "MEASURE", "O1"),
    }
    for k, (txt, vv, rt, cl) in ctl.items():
        if not check_note(txt, vv, var, rt, cl, d12, 0.014):
            bad.append("control not flagged: " + k)
    return ("FAIL" if bad else "PASS"), "UWRE-09 note quotes the blank page numbers, UNVERIFIED sample, class and UWRE-12 status, no banned wording; 4 controls flagged; problems %s" % bad[:6]


PH = Path(V.PHASE_DIR)
ROOT_WS = PH.parent.parent


def close_problems(evidence, requirements, roadmap, state, resumption, done, verification):
    import re
    bad = []
    pos = [evidence.find("## 05-0%d" % i) for i in range(1, 6)]
    if min(pos) < 0 or pos != sorted(pos):
        bad.append("EVIDENCE sections 05-01..05-05 missing or out of order")
    else:
        for i in range(5):
            end = pos[i + 1] if i < 4 else evidence.find("## Phase 5 summary")
            if len(evidence[pos[i]:end if end > 0 else None].strip().splitlines()) < 2:
                bad.append("EVIDENCE section 05-0%d empty" % (i + 1))
    k = evidence.find("## Phase 5 summary")
    if k < 0 or (pos[-1] >= 0 and k < pos[-1]):
        bad.append("no phase summary block after 05-05")
    summ = evidence[k:] if k >= 0 else ""
    ids = ("UWRE-09", "UWRE-10", "UWRE-11", "UWRE-12")
    def stat(text, i):
        m = re.search(r"%s[^\n]*?\b(DONE-WITH-LIMITS|VERIFIED|EXPERIMENTAL|BLOCKED)\b" % i, text)
        return m.group(1) if m else None
    for i in ids:
        want = done[i]["status"]
        for nm, txt in (("EVIDENCE summary", summ), ("ROADMAP", roadmap_phase5(roadmap)), ("STATE", state_phase5(state)), ("RESUMPTION", resumption)):
            if stat(txt, i) != want:
                bad.append("%s %s status %s != %s" % (nm, i, stat(txt, i), want))
        line = next((l for l in requirements.splitlines() if "**%s**" % i in l), "")
        ticked = line.lstrip().startswith("- [x]")
        if ticked != (want in ("DONE-WITH-LIMITS", "VERIFIED")):
            bad.append("REQUIREMENTS %s tick %s but status %s" % (i, ticked, want))
    rp = roadmap_phase5(roadmap)
    for pl in ("05-01", "05-02", "05-03", "05-04", "05-05"):
        if pl not in rp:
            bad.append("ROADMAP lacks plan " + pl)
    if resumption.count("\n") and len(resumption.split()) >= 400:
        bad.append("RESUMPTION %d words" % len(resumption.split()))
    if len(re.findall(r"^\s*[1-5]\. ", resumption, re.M)) < 5:
        bad.append("RESUMPTION lacks five numbered blocks")
    vs = re.search(r"^status:\s*(\S+)", verification or "", re.M)
    if not vs or vs.group(1) not in ("passed", "gaps_found"):
        bad.append("VERIFICATION status missing")
    return bad


def roadmap_phase5(t):
    import re
    m = re.search(r"- \[[ x]\] \*\*Phase 5:.*?(?=\n- \[[ x]\] \*\*Phase 6|\Z)", t, re.S)
    d = re.search(r"### Phase 5:.*?(?=\n### Phase 6)", t, re.S)
    return (m.group(0) if m else "") + (d.group(0) if d else "")


def state_phase5(t):
    import re
    m = re.search(r"## Phase 5 close.*?(?=\n## |\Z)", t, re.S)
    return m.group(0) if m else ""


@gate("V-UWRE-P5D-CLOSE-01")
def close01():
    rd = lambda p: Path(p).read_text(encoding="utf-8") if Path(p).is_file() else ""
    done = json.loads(V.DONE_STATUS.read_text(encoding="utf-8"))
    files = (PH / "EVIDENCE.md", ROOT_WS / "REQUIREMENTS.md", ROOT_WS / "ROADMAP.md", ROOT_WS / "STATE.md", V.REPO / "vault/programs/uwre/RESUMPTION.md", PH / "VERIFICATION.md")
    t = [rd(f) for f in files]
    bad = close_problems(*t[:5], done, t[5])
    # the verification status must agree with the gate store: gaps_found when any gate in the store FAILs
    gd = json.loads(GATES_FILE.read_text(encoding="utf-8"))
    anyfail = any(v.get("result") == "FAIL" for k, v in gd["gates"].items() if k != "V-UWRE-P5D-CLOSE-01")
    import re
    vs = re.search(r"^status:\s*(\S+)", t[5], re.M)
    if vs and (vs.group(1) == "passed") == anyfail:
        bad.append("VERIFICATION status %s but gate store anyfail=%s" % (vs.group(1), anyfail))
    rp = roadmap_phase5(t[2]).splitlines()[0:1]
    ticked = bool(rp and rp[0].startswith("- [x]"))
    if vs and ticked != (vs.group(1) == "passed"):
        bad.append("ROADMAP tick %s disagrees with VERIFICATION status" % ticked)
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True, cwd=V.REPO).stdout
    media = [l for l in git("status", "--porcelain").splitlines() if l.lower().rstrip().endswith((".mp4", ".png", ".jpg", ".jpeg"))]
    if media or any(l.lower().endswith(".mp4") and "uwre" in l.lower() for l in git("ls-files").splitlines()):
        bad.append("media in git: %s" % media[:3])
    if git("diff", "--stat", "--", "modules/uwre/judge.py").strip() or git("diff", "--cached", "--stat", "--", "modules/uwre/judge.py").strip():
        bad.append("judge.py changed")
    # controls (the checker could return the other answer)
    ok_ev = "\n".join("## 05-0%d x\nbody\n" % i for i in range(1, 6)) + "\n## Phase 5 summary\nUWRE-09: EXPERIMENTAL\nUWRE-10: DONE-WITH-LIMITS\nUWRE-11: DONE-WITH-LIMITS\nUWRE-12: EXPERIMENTAL\n"
    dn = {"UWRE-09": {"status": "EXPERIMENTAL"}, "UWRE-10": {"status": "DONE-WITH-LIMITS"}, "UWRE-11": {"status": "DONE-WITH-LIMITS"}, "UWRE-12": {"status": "EXPERIMENTAL"}}
    req = "- [ ] **UWRE-09** a\n- [x] **UWRE-10** b\n- [x] **UWRE-11** c\n- [ ] **UWRE-12** d\n"
    rm = "- [ ] **Phase 5: x** 05-01 05-02 05-03 05-04 05-05 UWRE-09: EXPERIMENTAL UWRE-10: DONE-WITH-LIMITS UWRE-11: DONE-WITH-LIMITS UWRE-12: EXPERIMENTAL\n- [ ] **Phase 6: y**\n"
    st = "## Phase 5 close\nUWRE-09: EXPERIMENTAL UWRE-10: DONE-WITH-LIMITS UWRE-11: DONE-WITH-LIMITS UWRE-12: EXPERIMENTAL\n"
    rs = "1. a\n2. b\n3. c\n4. d\n5. e\nUWRE-09: EXPERIMENTAL UWRE-10: DONE-WITH-LIMITS UWRE-11: DONE-WITH-LIMITS UWRE-12: EXPERIMENTAL\n"
    vf = "status: gaps_found\n"
    ctl = {
        "clean set": (close_problems(ok_ev, req, rm, st, rs, dn, vf), False),
        "no 05-04": (close_problems(ok_ev.replace("## 05-04 x\nbody\n", ""), req, rm, st, rs, dn, vf), True),
        "wrong summary status": (close_problems(ok_ev.replace("UWRE-09: EXPERIMENTAL", "UWRE-09: VERIFIED"), req, rm, st, rs, dn, vf), True),
        "wrong tick": (close_problems(ok_ev, req.replace("- [ ] **UWRE-09**", "- [x] **UWRE-09**"), rm, st, rs, dn, vf), True),
    }
    for k, (probs, should) in ctl.items():
        if bool(probs) != should:
            bad.append("control %s: problems %s" % (k, probs[:2]))
    return ("FAIL" if bad else "PASS"), "close files agree with done_status (09 %s, 10 %s, 11 %s, 12 %s); problems %s" % (
        done["UWRE-09"]["status"] if "UWRE-09" in done else "ABSENT", done["UWRE-10"]["status"], done["UWRE-11"]["status"], done["UWRE-12"]["status"], bad)



def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    sel = [x for x in a.only.split(",") if x]
    chosen = [(n, f) for n, f in GATES if not sel or any(n.startswith(s) for s in sel)]
    if not chosen:
        print("0/0 no gate selected"); return 1
    P = B = F = 0
    try:
        doc = json.loads(GATES_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        doc = {"schema": 1, "gates": {}}
    for n, f in chosen:
        try:
            st, d = f()
        except Exception as e:  # a crashing gate is a failing gate, never a pass
            st, d = "FAIL", "crash %s: %s" % (type(e).__name__, e)
        P += st == "PASS"; B += st == "BLOCKED"; F += st not in ("PASS", "BLOCKED")
        ent = {"result": st, "detail": d[0] if isinstance(d, tuple) else d, "sha": V.code_hashes()}
        if st == "BLOCKED":
            ent["code"] = d[1]
        doc["gates"][n] = ent
        GATES_FILE.write_text(json.dumps(doc, indent=1, sort_keys=True), encoding="utf-8")
        print("%s %s :: %s" % (st, n, ent["detail"] + (" [%s]" % ent["code"] if st == "BLOCKED" else "")), flush=True)
    print("%d/%d passed, %d blocked" % (P, len(chosen), B))
    return 1 if F else (0 if P == len(chosen) else 3)


if __name__ == "__main__":
    sys.exit(main())
