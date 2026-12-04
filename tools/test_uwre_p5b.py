#!/usr/bin/env python3
"""V-UWRE-P5B gates (Phase 5, plan 05-02). Needs Playwright: python3 tools/uwre_pw_shim.py tools/test_uwre_p5b.py [--only PREFIX]
Lines `PASS|FAIL name :: detail`, final `N/M`, exit 1 on any failure (or when --only selects nothing).
SS : screenshot mode (UWRE-10).   CP : single-component mode (UWRE-11).   DOC : documented commands and claim wording."""
import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
from modules.uwre import bandjudge as B, judge as J, rebuild as RB, shots as S, store  # noqa: E402

PHASE = Path(REPO) / ".planning/workstreams/uwre/phases/05-video-screenshot-and-component"
DATA = Path(os.path.expanduser("~/missions/uwre-data"))
TRUTH_ROOT = Path(os.environ.get("UWRE_RUNS", str(DATA / "runs")))
TRUTH = store.Run.open("fx2", TRUTH_ROOT)
SHOTS = DATA / "shots" / "fx2"
SHIM = os.path.join(HERE, "uwre_pw_shim.py")
TMP = Path(tempfile.mkdtemp(prefix="uwre-t5b-"))
WIDTHS = (375, 768, 1280, 1440)
_C = {}


def ensure_shots():
    """The caller's step: copy the fixture's own full-page PNGs (from the fx2 evidence) outside git. The engine reads only these files."""
    SHOTS.mkdir(parents=True, exist_ok=True)
    ev = TRUTH.load_dna()["evidence"]
    for w in WIDTHS:
        dst = SHOTS / ("%d.png" % w)
        if not dst.exists():
            shutil.copy(TRUTH.dir / ev["e_shot_full_%d" % w]["path"], dst)
    return {w: SHOTS / ("%d.png" % w) for w in WIDTHS}


def run_cli(*args, timeout=600):
    p = subprocess.run([sys.executable, SHIM, os.path.join(HERE, "uwre_shots.py"), *args], capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout + p.stderr


def pipeline(widths, tag, allowed_use="owned"):
    """Build the site from the fixture's own screenshots and score it against the truth run. Cached per (widths, use)."""
    key = (tuple(widths), allowed_use)
    if key not in _C:
        files = {w: p for w, p in ensure_shots().items() if w in widths}
        out = TMP / ("site-" + tag)
        b = S.build(files, "r-" + tag, out, allowed_use, root=TMP / "runs")
        scales = {w: pw["scale"] for w, pw in b["per_width"].items()}
        res = S.score(TRUTH, out, list(widths), b["run"], files, scales, work=TMP / ("work-" + tag))
        _C[key] = (b, res, out)
    return _C[key]


# ---------------------------------------------------------------- SS: screenshot mode
def png_header(w, h):
    """A PNG whose IHDR declares w x h and nothing else: the decoder must refuse on the header, before any pixel work."""
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IEND", b"")


def ss_01():
    d = TMP / "ss01"
    d.mkdir()
    fake, huge, trunc = d / "1280.png", d / "huge.png", d / "trunc.png"
    fake.write_text("this is plain text renamed .png, not an image")
    huge.write_bytes(png_header(100000, 100000))
    good = ensure_shots()[1280].read_bytes()
    trunc.write_bytes(good[:4000])
    seen = {}
    t0 = time.time()
    for name, p in (("text", fake), ("huge", huge), ("truncated", trunc)):
        try:
            S.ingest({1280: p}, "bad-" + name, "owned", TMP / "runs-ss01")
            seen[name] = "ACCEPTED"
        except S.IngestRefused as e:
            seen[name] = "refused"
        except Exception as e:
            seen[name] = "CRASH %s" % type(e).__name__
    dt = time.time() - t0
    code, out = run_cli("--shots", str(d), "--run-id", "bad-cli", "--root", str(TMP / "runs-ss01"), "--out", str(TMP / "ss01out"), timeout=120)
    left = [p.name for p in (TMP / "runs-ss01").glob("*")] if (TMP / "runs-ss01").exists() else []
    ok = all(v == "refused" for v in seen.values()) and dt < 30 and code == 1 and "REFUSED" in out and not left
    return ok, "ingest %s in %.1fs; CLI exit=%s %r; runs left behind=%s" % (seen, dt, code, out.strip().splitlines()[-1][:70] if out.strip() else "", left)


def ss_02():
    p = ensure_shots()[1280]
    runs = []
    for i in (1, 2):
        r = S.ingest({1280: p}, "stab%d" % i, "owned", TMP / ("runs-ss02-%d" % i))
        runs.append(r)
    fsha = hashlib.sha256(p.read_bytes()).hexdigest()
    hand = hashlib.sha256(("%s  %s" % (fsha, "1280.png")).encode()).hexdigest()
    s1, s2 = (r.meta()["source"]["sha256"] for r in runs)
    e1, e2 = (r.load_dna()["evidence"]["e_shot_1280"] for r in runs)
    stored = [store.sha256_file(r.dir / e["path"]) for r, e in zip(runs, (e1, e2))]
    froze = all((r.dir / J.FREEZE_NAME).exists() and (r.dir / B.FREEZE_NAME).exists() for r in runs)
    ok = s1 == s2 == hand and e1["sha256"] == e2["sha256"] == fsha and stored == [fsha, fsha] and e1["kind"] == "screenshot" and froze
    return ok, "manifest sha %s.. stable and equal to the hand-computed one=%s; evidence row e_shot_1280 sha stable=%s and re-hashes=%s; judge+band judge frozen in the new run=%s" % (
        s1[:12], s1 == hand, e1["sha256"] == e2["sha256"], stored == [fsha, fsha], froze)


def shifted(tree, dy):
    import copy
    t = copy.deepcopy(tree)
    def go(n):
        n["rect"][1] += dy
        for k in n["kids"]:
            if isinstance(k, dict):
                go(k)
    go(t)
    return t


def ss_03():
    b, res, out = pipeline((1280,), "1280")
    r = res["per_width"]["1280"]
    cand, blank = r["candidate"], r["blank"]
    ev = TRUTH.load_dna()["evidence"]
    tdoc = json.loads((TRUTH.dir / ev["e_dom_1280"]["path"]).read_text())
    ttree = tdoc["tree"]
    # controls on the instrument itself
    ident = S.tolerance_share(ttree, ttree)["value"]
    cap = J.capture_candidate(TRUTH, out, widths=[1280])[1280][0]
    own = S.tolerance_share(ttree, cap["tree"])["value"]
    shift20 = S.tolerance_share(ttree, shifted(cap["tree"], 20))["value"]
    # the blank page's share recomputed by hand from the truth boxes that coincide with its body
    bcap = J.capture_candidate(TRUTH, S.blank_site(TMP / "ss03-blank", tdoc["head"]["scrollH"]), widths=[1280])[1280][0]
    bx = bcap["tree"]["rect"]
    flat = J.flat(ttree)
    hand = sum(1 for n in flat if n["node"]["rect"][2] >= 1 and n["node"]["rect"][3] >= 1 and all(abs(a - c) <= 2.0 for a, c in zip(n["node"]["rect"], bx)))
    # a deliberately broken candidate: every emitted box shifted 20 px down
    broken = TMP / "ss03-broken"
    shutil.copytree(out, broken)
    css = (broken / "site.css").read_text()
    css = re.sub(r"(\.[a-z]\d+_\d+\{[^}]*?top:)([\d.]+)px", lambda m: "%s%gpx" % (m.group(1), float(m.group(2)) + 20), css)
    (broken / "site.css").write_text(css)
    rb = S.score(TRUTH, broken, [1280], b["run"], {1280: SHOTS / "1280.png"}, {1280: 1.0}, work=TMP / "ss03-bw")["per_width"]["1280"]
    ok = (r["status"] == "OK" and r["beats_blank"] and cand["pixel_mad"] < blank["pixel_mad"] and cand["tolerance_share"] > blank["tolerance_share"]
          and ident == 1.0 and shift20 < own and abs(own - cand["tolerance_share"]) < 1e-9
          and blank["matched"] == hand and rb["beats_blank"] is False)
    return ok, ("1280 candidate MAD %s share %s (%s/%s) vs blank MAD %s share %s (%s/%s); controls: identical boxes %s, own boxes %s shifted 20px %s; "
                "blank matched %s = hand-listed %s; broken (all boxes +20px) share %s beats_blank=%s; frozen thresholds met=%s") % (
        cand["pixel_mad"], cand["tolerance_share"], cand["matched"], cand["counted"], blank["pixel_mad"], blank["tolerance_share"], blank["matched"], blank["counted"],
        ident, own, shift20, blank["matched"], hand, rb["candidate"]["tolerance_share"], rb["beats_blank"], r["thresholds_met"])


def texts(html):
    from html.parser import HTMLParser
    out = []
    class P(HTMLParser):
        skip = 0
        def handle_starttag(self, t, a):
            self.skip += t in ("style", "script", "title")
        def handle_endtag(self, t):
            self.skip -= t in ("style", "script", "title")
        def handle_data(self, d):
            if not self.skip:
                out.append(d)
    P().feed(html)
    return "".join(out)


def ss_04():
    b, res, out = pipeline(WIDTHS, "all")
    html = (out / "index.html").read_text(encoding="utf-8")
    vis = texts(html)
    stray = sorted({c for c in vis if not (c.isspace() or c == RB.BLOCK)})
    files = [p for p in out.rglob("*") if p.suffix in (".html", ".css", ".json")]
    blob = "\n".join(p.read_text(encoding="utf-8", errors="replace").lower() for p in files)
    fake = [t for t in S.fake_tokens() if t in blob]
    lines = sum(1 for pw in b["per_width"].values() for x in pw["analysis"]["boxes"] if x["type"] == "text")
    rep = b["report"]
    t_elems = len(re.findall(r'class="e t ', html))
    ok = (not stray and bool(vis.strip()) and not fake and rep["counts"]["text_runs_masked"] == lines == t_elems == rep["text_not_recovered"]
          and rep["text_withheld_for_rights"] == 0 and lines > 0)
    return ok, "visible text chars=%d, stray characters=%s; fake-language tokens found=%s; text lines %d = masked runs %d = .t elements %d = not_recovered %d; rights-withheld text %d (pixels yield no text to withhold)" % (
        len(vis.replace("\n", "").replace(" ", "")), stray, fake, lines, rep["counts"]["text_runs_masked"], t_elems, rep["text_not_recovered"], rep["text_withheld_for_rights"])


def dpr2_shot():
    p = SHOTS / "dpr2" / "1280.png"
    if not p.exists():
        from playwright.sync_api import sync_playwright
        p.parent.mkdir(parents=True, exist_ok=True)
        fixture = DATA / "gp1" / "Inmobiliaria Lujo Template #1"
        srv, port = J.serve(fixture)
        try:
            with sync_playwright() as pw:
                br = pw.chromium.launch()
                ctx = br.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=2)
                pg = ctx.new_page()
                pg.goto("http://127.0.0.1:%d/index.html" % port, wait_until="networkidle", timeout=45000)
                pg.wait_for_timeout(3500)
                pg.screenshot(path=str(p), full_page=True)
                br.close()
        finally:
            srv.shutdown()
    return p


def ss_05():
    p = dpr2_shot()
    import numpy as np
    w2 = S.load_image(p).shape[1]
    dec = S.detect_scale(w2, 1280)
    b = S.build({1280: p}, "dpr2", TMP / "site-dpr2", "owned", root=TMP / "runs", scale=None)
    sc = b["report"]["scale_decisions"]["1280"]["scale"]
    lines = b["report"]["counts"]["text_lines"]
    # mismatched declared width: the image is 1280 px wide, the caller declares 1000 (ratio 1.28, not a device scale)
    one = ensure_shots()[1280]
    mis = S.detect_scale(S.load_image(one).shape[1], 1000)
    try:
        S.build({1000: one}, "mis", TMP / "site-mis", "owned", root=TMP / "runs")
        refused = False
    except S.ScaleUnknown:
        refused = True
    d = TMP / "mis-shots"
    d.mkdir()
    shutil.copy(one, d / "1000.png")
    code, out = run_cli("--shots", str(d), "--run-id", "mis-cli", "--root", str(TMP / "runs"), "--out", str(TMP / "site-mis-cli"))
    code2, out2 = run_cli("--shots", str(d), "--run-id", "mis-cli2", "--root", str(TMP / "runs"), "--out", str(TMP / "site-mis-cli2"), "--scale", "1.0")
    ok = (w2 == 2560 and abs(sc - 2.0) <= 0.05 and dec["scale"] == 2.0 and mis["scale"] is None and refused and code == 1 and "--scale" in out
          and code2 == 0 and lines > 0)
    return ok, "DPR-2 capture %d px wide, declared 1280: scale %s (cross-check %s), %d text lines segmented; declared 1000 on a 1280 px image: scale %s, build refused=%s, CLI exit=%s; explicit --scale 1.0 runs (exit %s)" % (
        w2, sc, dec["cross_check"].get("state"), lines, mis["scale"], refused, code, code2)


def ss_06():
    import numpy as np
    from PIL import Image
    b, res, out = pipeline((1280,), "1280")
    ref = ensure_shots()[1280]
    cheat = TMP / "cheat"
    cheat.mkdir()
    shutil.copy(ref, cheat / "ref.png")
    (cheat / "index.html").write_text('<!doctype html><html><head><meta charset="utf-8"><title></title><style>html,body{margin:0}</style></head><body><img src="ref.png" style="display:block;width:1280px"></body></html>')
    r = S.score(TRUTH, cheat, [1280], b["run"], {1280: ref}, {1280: 1.0}, work=TMP / "cheat-w")["per_width"]["1280"]
    # a downscaled copy of the page embedded as a data: URI background
    import io, base64
    im = Image.open(ref).convert("RGB")
    im = im.resize((im.width // 2, im.height // 2))
    buf = io.BytesIO(); im.save(buf, "PNG")
    cheat2 = TMP / "cheat2"
    cheat2.mkdir()
    (cheat2 / "index.html").write_text('<!doctype html><html><head><meta charset="utf-8"><title></title><style>body{margin:0;background:url(data:image/png;base64,%s);background-size:100%% 100%%}</style></head><body></body></html>' % base64.b64encode(buf.getvalue()).decode())
    v2 = S.validity(cheat2, S.load_image(ref), 1.0, (1280, 3410), 1280)
    good = res["per_width"]["1280"]
    ok = (r["status"] == S.NOT_RECONSTRUCTION and r["candidate"]["pixel_mad"] < 1.0 and r["beats_blank"] is False and v2["status"] == S.NOT_RECONSTRUCTION
          and good["validity"]["status"] == "OK")
    return ok, "pixel-copy page: pixel MAD %s but status %s (%s); downscaled data-URI copy: %s; legitimate candidate validity %s (pixel MAD %s)" % (
        r["candidate"]["pixel_mad"], r["status"], r["validity"]["reasons"][:1], v2["status"], good["validity"]["status"], good["candidate"]["pixel_mad"])


def ss_07():
    b, res, out = pipeline(WIDTHS, "all")
    rows, bad = {}, []
    for w in WIDTHS:
        r = res["per_width"][str(w)]
        c, bl = r["candidate"], r["blank"]
        again = bool(c["pixel_mad"] < bl["pixel_mad"] and c["tolerance_share"] > bl["tolerance_share"])
        if r["beats_blank"] != again or r["status"] != ("OK" if again else "FAIL") or "max_band_mad" not in r["band_judge"] or r["blank"]["tolerance_share"] is None:
            bad.append(w)
        rows[w] = "cand MAD %s share %s | blank MAD %s share %s | %s" % (c["pixel_mad"], c["tolerance_share"], bl["pixel_mad"], bl["tolerance_share"], r["status"])
    b1, r1, o1 = pipeline((1280,), "1280")
    part = S.score(TRUTH, o1, [1280, 375, 1920], b1["run"], {1280: SHOTS / "1280.png"}, {1280: 1.0}, work=TMP / "ss07-w")["per_width"]
    inc = {k: part[k]["status"] for k in ("375", "1920")}
    wf = PHASE / "shots-widths.json"
    filed = json.loads(wf.read_text())["per_width"] if wf.exists() else {}
    match = all(filed.get(str(w), {}).get("candidate", {}).get("pixel_mad") == res["per_width"][str(w)]["candidate"]["pixel_mad"]
                and filed.get(str(w), {}).get("blank", {}).get("tolerance_share") == res["per_width"][str(w)]["blank"]["tolerance_share"] for w in WIDTHS)
    ok = not bad and set(inc.values()) == {S.STATUS_INCONCLUSIVE} and part["375"]["reason"] and match
    return ok, "%s; width without screenshot / without truth evidence: %s; shots-widths.json present=%s and equal to this run=%s; inconsistent widths=%s" % (
        "; ".join("%s: %s" % kv for kv in rows.items()), inc, wf.exists(), match, bad)


def ss_08():
    b, res, out = pipeline((1280,), "unk", "unknown")
    pngs = [p.name for p in out.rglob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg")]
    html = (out / "index.html").read_text(encoding="utf-8")
    regions = sum(1 for x in b["per_width"][1280]["analysis"]["boxes"] if x["type"] == "image")
    neutral = html.count('data-withheld="%s"' % RB.WITHHELD_IMAGE)
    rep = b["report"]
    dna_status = b["run"].load_dna()["shots"]["status"]
    ok = (not pngs and regions > 0 and neutral == regions == rep["counts"]["images_withheld"] == rep["images_withheld_for_rights"] and rep["counts"]["images_shipped"] == 0
          and "GEOMETRY-ONLY" in rep["status"] and "GEOMETRY-ONLY" in dna_status and not rep["reference_content_shipped"])
    return ok, "allowed_use unknown: image files emitted=%s; image regions %d = labelled neutral boxes %d = withheld count %d; report and DNA say geometry-only=%s" % (
        pngs, regions, neutral, rep["images_withheld_for_rights"], "GEOMETRY-ONLY" in rep["status"] and "GEOMETRY-ONLY" in dna_status)


def ss_09():
    ev = TRUTH.load_dna()["evidence"]
    tdoc = json.loads((TRUTH.dir / ev["e_dom_1280"]["path"]).read_text())
    node = next(x["node"] for x in J.flat(tdoc["tree"]) if x["node"]["tag"] == "footer")
    x, y, w, h = (int(round(v)) for v in node["rect"])
    from PIL import Image
    crop = TMP / "footer-crop.png"
    Image.open(TRUTH.dir / ev["e_shot_full_1280"]["path"]).convert("RGB").crop((x, y, x + w, y + h)).save(crop)
    meta = S.component_from_crop(crop, TMP / "comp-out", "owned", 1.0)
    cd = TMP / "comp-out" / "component"
    css = (cd / "component.css").read_text()
    sels = [m.group(1).strip() for m in re.finditer(r"(^|\})\s*([^{}]+)\{", css, re.M) for m in [re.match(r"(.*)", m.group(2))]]
    prefixed = all(s.startswith("." + meta["component_class"]) for s in sels)
    names = sorted(p.name for p in cd.iterdir() if p.is_file())
    # render the fragment standalone and score it on the crop, next to a blank component of the same size
    from playwright.sync_api import sync_playwright
    prev = TMP / "comp-prev"
    shutil.copytree(cd, prev)
    (prev / "index.html").write_text('<!doctype html><html><head><meta charset="utf-8"><title></title><link rel="stylesheet" href="component.css"><style>body{margin:0}</style></head><body>%s</body></html>' % (cd / "fragment.html").read_text())
    blank = blank_dir = S.blank_site(TMP / "comp-blank", h)
    srv, port = J.serve(prev)
    srv2, port2 = J.serve(blank)
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            for pn, pt in ((port, "comp.png"), (port2, "blank.png")):
                pg = br.new_page(viewport={"width": w, "height": h})
                pg.goto("http://127.0.0.1:%d/index.html" % pn, wait_until="networkidle")
                pg.screenshot(path=str(TMP / pt), clip={"x": 0, "y": 0, "width": w, "height": h})
            br.close()
    finally:
        srv.shutdown(); srv2.shutdown()
    mad, bmad = J.pixel_mad(crop, TMP / "comp.png"), J.pixel_mad(crop, TMP / "blank.png")
    ok = (names == ["component.css", "component.json", "fragment.html"] and meta["counts"]["sections"] == 0 and prefixed and bool(sels)
          and mad is not None and bmad is not None and mad < bmad and meta["counts"]["text_lines"] > 0 and "hover" in meta["unknown_states"])
    return ok, "footer crop %dx%d (truth box from DOM evidence): files %s, section boxes %d, text lines %d, selectors prefixed=%s (%d); crop-scored pixel MAD %s vs blank component %s; unknown states listed %s" % (
        w, h, names, meta["counts"]["sections"], meta["counts"]["text_lines"], prefixed, len(sels), mad, bmad, meta["unknown_states"][:3])


# ---------------------------------------------------------------- CP: single-component mode (DOM based)
from modules.uwre import component as C  # noqa: E402


def comp_cli(*args, timeout=300):
    p = subprocess.run([sys.executable, SHIM, os.path.join(HERE, "uwre_component.py"), *args], capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout + p.stderr


def file_shas(d):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((Path(d) / "component").iterdir()) if p.is_file()}


def cp_01():
    seen = {}
    for name, sel in (("class selector", ".hero"), ("no such id", "#nope"), ("nth out of range", "footer:nth(5)"), ("junk", "div > p")):
        code, out = comp_cli("--run", "fx2", "--selector", sel, "--out", str(TMP / ("cp01-" + name.replace(" ", "_"))))
        seen[name] = (code, "REFUSED" in out)
    code, out = comp_cli("--run", "no-such-run", "--selector", "footer", "--out", str(TMP / "cp01-run"))
    seen["missing run"] = (code, "REFUSED" in out)
    r = S.ingest({1280: ensure_shots()[1280]}, "cp01-shots", "owned", TMP / "runs-cp01")  # a screenshots run has no DOM evidence
    try:
        C.extract(r, "footer", TMP / "cp01-nodom")
        seen["no DOM evidence"] = (0, False)
    except C.ComponentRefused:
        seen["no DOM evidence"] = (1, True)
    made = [p.name for p in TMP.glob("cp01-*") if (p / "component").exists()]
    ok = all(v == (1, True) for v in seen.values()) and not made
    return ok, "refusals (exit, REFUSED printed): %s; output directories created by refused calls: %s" % (seen, made)


def cp_02():
    a, b = TMP / "cp02a", TMP / "cp02b"
    ma = C.extract(TRUTH, "footer", a)
    mb = C.extract(TRUTH, "footer", b)
    mc = C.extract(TRUTH, "header", TMP / "cp02c")
    ok = file_shas(a) == file_shas(b) and ma["component_class"] == mb["component_class"] != mc["component_class"] and ma["nodes"] == 9
    return ok, "two extractions byte-identical=%s (%s files); class %s differs from the header component %s; footer subtree nodes=%d, widths aligned=%s" % (
        file_shas(a) == file_shas(b), len(file_shas(a)), ma["component_class"], mc["component_class"], ma["nodes"], ma["widths_aligned"])


def computed(port, extra_html, selector_props):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1280, "height": 900})
        pg.goto("http://127.0.0.1:%d/index.html" % port, wait_until="networkidle")
        v = pg.evaluate("""(props)=>{const out={};for(const [sel,ps] of props){const e=document.querySelector(sel);const s=getComputedStyle(e);const r=e.getBoundingClientRect();
            out[sel]=Object.assign({box:[r.x,r.y,r.width,r.height].map(n=>Math.round(n*100)/100)},Object.fromEntries(ps.map(p=>[p,s.getPropertyValue(p)])))}return out}""", selector_props)
        br.close()
    return v


def cp_03():
    meta = C.extract(TRUTH, "footer", TMP / "cp03")
    cd = TMP / "cp03" / "component"
    css = (cd / "component.css").read_text()
    sels = [x.strip() for blk in re.findall(r"(?:^|\})\s*([^{}@]+)\{", css) for x in blk.split(",")]
    cid = "." + meta["component_class"]
    scoped = all(x.startswith(cid) for x in sels)
    host_css = "body{margin:0;font:16px serif;color:#123456}p{color:#654321;margin:7px}a{color:#0a0}"
    host = '<p id="h1">host paragraph</p><a id="h2" href="#">host link</a>'
    props = [("#h1", ["color", "margin-top", "font-size"]), ("#h2", ["color", "text-decoration-line"])]
    before = TMP / "cp03-before"; before.mkdir()
    (before / "index.html").write_text("<!doctype html><html><head><meta charset=utf-8><title></title><style>%s</style></head><body>%s</body></html>" % (host_css, host))
    after = TMP / "cp03-after"; shutil.copytree(cd, after)
    (after / "index.html").write_text('<!doctype html><html><head><meta charset=utf-8><title></title><link rel=stylesheet href=component.css><style>%s</style></head><body>%s%s</body></html>' % (
        host_css, host, (cd / "fragment.html").read_text()))
    s1, p1 = J.serve(before); s2, p2 = J.serve(after)
    try:
        a, b = computed(p1, "", props), computed(p2, "", props)
    finally:
        s1.shutdown(); s2.shutdown()
    # the instrument can say NO: the same host page with an UNSCOPED rule must change a host element
    leak = TMP / "cp03-leak"; shutil.copytree(cd, leak)
    (leak / "component.css").write_text(css + "\np{color:#ff0000!important;margin:99px!important}\n")
    (leak / "index.html").write_text((after / "index.html").read_text())
    s3, p3 = J.serve(leak)
    try:
        c = computed(p3, "", props)
    finally:
        s3.shutdown()
    ok = scoped and bool(sels) and a == b and c != a
    return ok, "%d selectors all start with %s=%s; host paragraph and link computed styles identical with and without the component=%s; control: an unscoped `p{}` rule changes the host=%s" % (
        len(sels), cid, scoped, a == b, c != a)


def comp_scores():
    if "cp" not in _C:
        meta = C.extract(TRUTH, "footer", TMP / "cp-footer")
        _C["cp"] = (meta, C.render_and_score(TRUTH, meta, TMP / "cp-footer", TMP / "cp-footer-w", S.blank_site))
    return _C["cp"]


def cp_04():
    meta, res = comp_scores()
    bad, hand_bad = [], []
    ev = TRUTH.load_dna()["evidence"]
    for w in WIDTHS:
        r = res[str(w)]
        if not (r["beats_blank"] and r["candidate"]["pixel_mad"] < r["blank"]["pixel_mad"] and r["candidate"]["matched"] > r["blank"]["matched"]):
            bad.append(w)
        # blank matched count recomputed by hand: truth subtree boxes that coincide with a box of the whole component's size
        tdoc = json.loads((TRUTH.dir / ev["e_dom_%d" % w]["path"]).read_text())
        node = RB._flat(tdoc["tree"])[meta["document_order_index"]]
        rx, ry, rw, rh = node["rect"]
        hand = sum(1 for n in C._subtree(node) if n["rect"][2] >= 1 and n["rect"][3] >= 1
                   and all(abs(a - b) <= 2.0 for a, b in zip((n["rect"][0] - rx, n["rect"][1] - ry, n["rect"][2], n["rect"][3]), (0, 0, rw, rh))))
        if hand != r["blank"]["matched"]:
            hand_bad.append((w, hand, r["blank"]["matched"]))
    # control: the component stripped of its stylesheet must score worse than the real one
    broken = TMP / "cp04-broken"; shutil.copytree(TMP / "cp-footer", broken)
    (broken / "component" / "component.css").write_text("")
    rb = C.render_and_score(TRUTH, meta, broken, TMP / "cp04-bw", S.blank_site)["1280"]
    good = res["1280"]
    ok = not bad and not hand_bad and rb["candidate"]["pixel_mad"] > good["candidate"]["pixel_mad"] and rb["candidate"]["matched"] < good["candidate"]["matched"]
    return ok, "; ".join("%d: cand MAD %s share %s vs blank MAD %s share %s" % (w, res[str(w)]["candidate"]["pixel_mad"], res[str(w)]["candidate"]["tolerance_share"],
                                                                                  res[str(w)]["blank"]["pixel_mad"], res[str(w)]["blank"]["tolerance_share"]) for w in WIDTHS) + \
        "; blank matched equals hand recount at every width=%s; control (stylesheet emptied): MAD %s > %s, matched %s < %s" % (
            not hand_bad, rb["candidate"]["pixel_mad"], good["candidate"]["pixel_mad"], rb["candidate"]["matched"], good["candidate"]["matched"])


def cp_05():
    root = TMP / "cp05-runs"
    root.mkdir()
    shutil.copytree(TRUTH.dir, root / "fx2-norights")
    dp = root / "fx2-norights" / "dna.json"
    d = json.loads(dp.read_text())
    d["source"]["rights"]["allowed_use"]["value"] = "unknown"
    dp.write_text(json.dumps(d))
    run = store.Run.open("fx2-norights", root)
    meta = C.extract(run, "#villas", TMP / "cp05")
    html = (TMP / "cp05" / "component" / "fragment.html").read_text()
    vis = texts(html)
    stray = sorted({c for c in vis if not (c.isspace() or c == RB.BLOCK)})
    blob = "\n".join(p.read_text(errors="replace").lower() for p in (TMP / "cp05" / "component").iterdir() if p.is_file())
    fake = [t for t in S.fake_tokens() if t in blob]
    imgs = list((TMP / "cp05" / "component" / "assets").glob("*"))
    srcs = re.findall(r'<img[^>]*src="([^"]+)"', html)
    neutral = html.count('data-withheld="%s"' % RB.WITHHELD_IMAGE)
    r = meta["rights"]
    texts_w = sum(1 for x in meta["withheld"] if x["kind"] == RB.WITHHELD_TEXT)
    chars = sum(x["chars"] for x in meta["withheld"] if x.get("where") == "text")
    blocks = vis.count(RB.BLOCK)
    # the same selector on the owned run keeps the real text, so the masking above is the rights gate and not an accident of the section
    own = C.extract(TRUTH, "#villas", TMP / "cp05-own")
    own_vis = texts((TMP / "cp05-own" / "component" / "fragment.html").read_text())
    own_nonspace = sum(1 for c in own_vis if not c.isspace())
    ok = (not stray and not fake and bool(vis.strip()) and not imgs and not srcs and neutral == r["withheld_images"] > 0 and r["geometry_only"] is True
          and "GEOMETRY-ONLY" in meta["statement"] and texts_w == r["withheld_text_runs"] > 0 and blocks == own_nonspace
          and any(c.isalpha() for c in own_vis) and own["rights"]["withheld_text_runs"] == 0)
    return ok, "no rights: stray visible chars=%s, fake tokens=%s, image files=%d, img src attrs=%d, neutral boxes %d = withheld images %d, withheld text runs %d, U+2588 count %d = non-space characters of the real text %d (withheld chars incl. spaces %d), geometry-only=%s; control (owned run, same selector) keeps real text=%s" % (
        stray, fake, len(imgs), len(srcs), neutral, r["withheld_images"], texts_w, blocks, own_nonspace, chars, r["geometry_only"], any(c.isalpha() for c in own_vis))


def cp_06():
    from playwright.sync_api import sync_playwright
    fixture = DATA / "gp1" / "Inmobiliaria Lujo Template #1"
    srv, port = J.serve(fixture)
    url = "http://127.0.0.1:%d/index.html" % port
    css_sel = "header nav a"
    try:
        meta = C.extract(TRUTH, "footer", TMP / "cp06")
        got = C.measure_states(json.loads(json.dumps(meta)), url, css_sel, TMP / "cp06")
        miss = C.measure_states(json.loads(json.dumps(meta)), url, "#does-not-exist", TMP / "cp06b") if (TMP / "cp06b").exists() or (TMP / "cp06b" / "component").mkdir(parents=True) is None else None
        with sync_playwright() as pw:  # an independent hand read of the same element
            br = pw.chromium.launch()
            pg = br.new_page(viewport={"width": 1280, "height": 900})
            pg.goto(url, wait_until="networkidle")
            el = pg.query_selector(css_sel)
            read = "(e)=>getComputedStyle(e).getPropertyValue('color')"
            rest = el.evaluate(read)
            el.hover(); pg.wait_for_timeout(600)
            hov = el.evaluate(read)
            br.close()
    finally:
        srv.shutdown()
    m = got["states"]["measured"]
    rec = m.get("hover", {}).get("color")
    consistent = (rec == [rest, hov]) if rec else (rest == hov)
    ok = ("hover" in m and "focus" in m and "hover" not in got["states"]["unknown"] and "active" in got["states"]["unknown"]
          and consistent and miss["states"]["measured"] == {} and set(miss["states"]["unknown"]) == set(C.UNKNOWN_STATES))
    return ok, "live hover/focus on %r: measured %s; unknown left %s; independent read rest=%s hover=%s matches the recorded colour change=%s; selector matching nothing leaves every state unknown=%s" % (
        css_sel, {k: v for k, v in m.items()}, got["states"]["unknown"], rest, hov, consistent, miss["states"]["measured"] == {})


def cp_07():
    out = TMP / "cp07"
    resf = TMP / "cp07.json"
    code, txt = comp_cli("--run", "fx2", "--selector", "footer", "--out", str(out), "--score", "--result", str(resf))
    meta, res = comp_scores()
    f = json.loads(resf.read_text())
    same = all(f["per_width"][str(w)]["candidate"]["pixel_mad"] == res[str(w)]["candidate"]["pixel_mad"] and f["per_width"][str(w)]["blank"]["pixel_mad"] == res[str(w)]["blank"]["pixel_mad"] for w in WIDTHS)
    code2, txt2 = comp_cli("--run", "fx2", "--selector", "main", "--out", str(TMP / "cp07-main"), "--score", "--result", str(TMP / "cp07-main.json"))
    big = json.loads((TMP / "cp07-main.json").read_text())["per_width"]["1280"] if code2 == 0 else {}
    wf = PHASE / "component-footer.json"
    filed = json.loads(wf.read_text())["per_width"] if wf.exists() else {}
    match = all(filed.get(str(w), {}).get("candidate", {}).get("pixel_mad") == res[str(w)]["candidate"]["pixel_mad"] and filed.get(str(w), {}).get("blank", {}).get("tolerance_share") == res[str(w)]["blank"]["tolerance_share"] for w in WIDTHS)
    ok = code == 0 and same and code2 == 0 and big.get("beats_blank") is True and match
    return ok, "CLI exit=%s and its scores equal the module's at all four widths=%s; whole <main> (%s nodes) exit=%s beats blank=%s (cand MAD %s share %s vs blank MAD %s share %s); component-footer.json present=%s and equal to this run=%s" % (
        code, same, "n/a", code2, big.get("beats_blank"), big.get("candidate", {}).get("pixel_mad"), big.get("candidate", {}).get("tolerance_share"),
        big.get("blank", {}).get("pixel_mad"), big.get("blank", {}).get("tolerance_share"), wf.exists(), match)


# ---------------------------------------------------------------- DOC: documented commands and claim wording
def documented_commands():
    cmds = []
    for rel in ("skills/uwre/SKILL.md", "commands/uwre.md"):
        for m in re.finditer(r"`(python3 (?:-I )?tools/[^`\n]+)`", (Path(REPO) / rel).read_text()):
            cmds.append((rel, m.group(1)))
    return cmds


def doc_01():
    cmds = [(r, c) for r, c in documented_commands() if "uwre_shots.py" in c or "uwre_component.py" in c]
    tools = sorted({re.search(r"tools/(uwre_(?:shots|component)\.py)", c).group(1) for _, c in cmds})
    fails, flags_missing = [], []
    for t in tools:
        p = subprocess.run([sys.executable, SHIM, os.path.join(HERE, t), "--help"], capture_output=True, text=True, timeout=120)
        if p.returncode != 0:
            fails.append((t, p.returncode))
        for rel, c in cmds:
            if t in c:
                for fl in re.findall(r"(--[a-z][a-z-]*)", c):
                    if fl not in p.stdout:
                        flags_missing.append((t, fl))
    # every flag documented in a card is a flag the tool really has, and the one real call a card shows runs
    real = subprocess.run([sys.executable, SHIM, os.path.join(HERE, "uwre_component.py"), "--run", "fx2", "--selector", "footer", "--out", str(TMP / "doc01")], capture_output=True, text=True, timeout=200)
    ok = len(tools) == 2 and not fails and not flags_missing and real.returncode == 0 and (TMP / "doc01" / "component" / "fragment.html").exists()
    return ok, "%d documented commands over tools %s; --help exit failures=%s; documented flags missing from --help=%s; documented component call exit=%s" % (len(cmds), tools, fails, flags_missing, real.returncode)


CLAIM_WORDS = "beats a blank baseline, below threshold"


def doc_02():
    claims = json.loads((Path(REPO) / "vault/programs/uwre/done_status.json").read_text())
    sw = json.loads((PHASE / "shots-widths.json").read_text())["per_width"]
    cf = json.loads((PHASE / "component-footer.json").read_text())["per_width"]
    bad = []
    for cid, src, probe_has in (("UWRE-10", sw, "V-UWRE-P5B-SS"), ("UWRE-11", cf, "V-UWRE-P5B-CP")):
        c = claims.get(cid)
        if not c:
            bad.append("%s missing" % cid)
            continue
        note = c.get("note", "")
        w = src["1280"]
        if c.get("status") not in ("DONE-WITH-LIMITS", "EXPERIMENTAL"):
            bad.append("%s status %s" % (cid, c.get("status")))
        if CLAIM_WORDS not in note:
            bad.append("%s note lacks the claim wording" % cid)
        for k in (w["blank"]["tolerance_share"], w["blank"]["pixel_mad"]):
            if str(k) not in note:
                bad.append("%s note does not quote measured blank value %s" % (cid, k))
        if probe_has not in " ".join(c.get("probe", [])) or not (Path(REPO) / c.get("evidence", "none")).exists():
            bad.append("%s probe or evidence" % cid)
        if "VERIFIED" == c.get("status"):
            bad.append("%s overclaims" % cid)
    below = all(not r["thresholds_met"]["boxes_within_tol"] for r in sw.values() if r.get("thresholds_met"))
    ev = (PHASE / "EVIDENCE.md").read_text()
    sect = "05-02" in ev and "shots-widths.json" in ev
    ok = not bad and below and sect
    return ok, "UWRE-10 and UWRE-11 claims checked against shots-widths.json and component-footer.json: problems=%s; every width below the frozen box threshold=%s; EVIDENCE.md has a 05-02 section=%s" % (bad, below, sect)


GATES = [("V-UWRE-P5B-SS-01 non-image renamed .png, a huge-header PNG and a truncated PNG are refused without crash or hang", ss_01),
         ("V-UWRE-P5B-SS-02 manifest sha256 and per-image evidence row are stable across two ingests", ss_02),
         ("V-UWRE-P5B-SS-03 1280 candidate beats the measured blank baseline; controls pinned", ss_03),
         ("V-UWRE-P5B-SS-04 visible text is only U+2588 and whitespace, no fake-language token, withheld counts equal text lines", ss_04),
         ("V-UWRE-P5B-SS-05 DPR-2 capture gives scale 2.0; a mismatched declared width records unknown and refuses", ss_05),
         ("V-UWRE-P5B-SS-06 a page embedding the reference screenshot is NOT_RECONSTRUCTION despite near-zero MAD", ss_06),
         ("V-UWRE-P5B-SS-07 all four widths scored with blank baselines; a width with no capture is INCONCLUSIVE", ss_07),
         ("V-UWRE-P5B-SS-08 allowed_use unknown ships zero images, labelled neutral boxes, geometry-only stated", ss_08),
         ("V-UWRE-P5B-SS-09 scope component on a footer crop emits one component directory and beats a blank component", ss_09),
         ("V-UWRE-P5B-CP-01 bad selector, missing run, run without DOM evidence refuse and leave nothing behind", cp_01),
         ("V-UWRE-P5B-CP-02 extraction is deterministic and the component class is derived from run, selector and position", cp_02),
         ("V-UWRE-P5B-CP-03 every selector is scoped and a host page is unchanged by the component", cp_03),
         ("V-UWRE-P5B-CP-04 footer component beats a blank component at all four widths; controls pinned", cp_04),
         ("V-UWRE-P5B-CP-05 without rights text is U+2588 runs, images neutral boxes, geometry-only stated", cp_05),
         ("V-UWRE-P5B-CP-06 hover and focus measured live, unreachable states listed unknown", cp_06),
         ("V-UWRE-P5B-CP-07 CLI scoring equals the module and a whole-main component also beats blank", cp_07),
         ("V-UWRE-P5B-DOC-01 documented commands and flags exist and a documented call runs", doc_01),
         ("V-UWRE-P5B-DOC-02 UWRE-10 and UWRE-11 claims carry the measured blank values and the exact limit wording", doc_02)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    sel = [(n, f) for n, f in GATES if n.startswith(a.only)]
    if not sel:
        print("FAIL no gate selected by --only %r" % a.only)
        return 1
    passed = 0
    for n, f in sel:
        try:
            ok, d = f()
        except Exception as e:  # a crashing gate is a failing gate, never a skip
            ok, d = False, "crashed: %s: %s" % (type(e).__name__, e)
        passed += bool(ok)
        print("%s %s :: %s" % ("PASS" if ok else "FAIL", n.split(" ")[0], d if d else ""), flush=True)
    print("%d/%d" % (passed, len(sel)))
    shutil.rmtree(TMP, ignore_errors=True)
    return 0 if passed == len(sel) else 1


if __name__ == "__main__":
    sys.exit(main())
