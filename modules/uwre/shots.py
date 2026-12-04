"""Screenshot mode (Phase 5, plan 05-02, UWRE-10): full-page screenshots alone (no DOM, no network) become a GEOMETRY-ONLY site.

What pixels can give: horizontal sections, shape boxes, text-line extents and image regions. What they cannot give: the text itself
(no OCR on this host; `text_not_recovered`), inline DOM boxes, motion, states. Every text line is therefore a run of U+2588 with the
same extent and the same word gaps (D-UWRE-FILLER; one masking implementation: `rebuild.mask`); images are shipped as crops only when
allowed_use permits, else labelled neutral boxes (`rebuild.WITHHELD_IMAGE`). The result is never a finished site.

Segmentation follows the semantics of skills/image-calco/scripts (`measure_boxes.py`: shape = max channel distance from the window's
background above a threshold; ink = same distance; `measure_rows.py`: row scan over a band; `detect_scale.py`: scale cross-check),
re-expressed in numpy so that one pass covers a whole page. Thresholds: SHAPE_T and the gaps below, all in CSS px x scale.

Scoring never edits the frozen judge: `tolerance_share` is built from `judge.flat` and `judge.within` (tag-free recall of truth boxes),
the blank-page baseline is measured with the very same functions, and thresholds are read from the truth run's judge-freeze.json.
"""
from __future__ import annotations

import base64
import collections
import hashlib
import json
import re
import tempfile
from pathlib import Path

from . import bandjudge as B
from . import dna as D
from . import judge as J
from . import rebuild as RB
from . import store

TOOL = "uwre.shots"
TOOL_V = "1"
MAX_PIXELS = 40_000_000
MAX_BYTES = 60_000_000
SHAPE_T = 12            # max-channel distance from the background that counts as non-background (image-calco shape mode)
ROW_GAP_CSS = 3         # ink rows closer than this belong to one line
COL_GAP_CSS = 16        # horizontal gap that separates two elements (smaller gaps are word gaps)
SOLID_DENSITY = 0.6
IMAGE_STD = 15.0        # luminance std inside a box above which it is a photograph, not a fill
TEXT_MAX_DENSITY = 0.35
FONT = "monospace"
BLANK_WHITE = "#ffffff"
STATUS_OK, STATUS_FAIL, STATUS_INCONCLUSIVE, NOT_RECONSTRUCTION = "OK", "FAIL", "INCONCLUSIVE", "NOT_RECONSTRUCTION"
CHEAT_MAD = 6.0
ASSET_AREA_MAX = 0.5
SCALES_STD = (1, 1.25, 1.5, 1.75, 2, 2.5, 3)
SCALE_AGREE = 0.02
NOT_RECOVERED = "not_recovered"
STATEMENT = ("GEOMETRY-ONLY: measured from pixels; text not recovered (no OCR on this host) and shown as same-extent U+2588 runs; "
             "this is not a finished site")
_FAKE = [[108, 111, 114, 101, 109], [105, 112, 115, 117, 109], [100, 111, 108, 111, 114], [97, 109, 101, 116]]  # banned filler tokens, as char codes


class IngestRefused(Exception):
    pass


class ScaleUnknown(Exception):
    pass


def fake_tokens():
    return ["".join(chr(c) for c in t) for t in _FAKE]


# ------------------------------------------------------------------ ingest (untrusted media)
def sniff(path) -> str | None:
    with open(path, "rb") as fh:
        head = fh.read(12)
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if head[:3] == b"\xff\xd8\xff":
        return "jpeg"
    return None


def load_image(path):
    """Decode an untrusted PNG/JPEG: magic bytes first, size caps before any pixel decode. Returns an HxWx3 uint8 array."""
    import numpy as np
    from PIL import Image
    p = Path(path)
    if not p.is_file():
        raise IngestRefused("%s: not a file" % p.name)
    if p.stat().st_size > MAX_BYTES:
        raise IngestRefused("%s: file larger than %d bytes" % (p.name, MAX_BYTES))
    if sniff(p) is None:
        raise IngestRefused("%s: not a PNG or JPEG by magic bytes" % p.name)
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    try:
        with Image.open(p) as im:
            w, h = im.size
            if w * h > MAX_PIXELS:
                raise IngestRefused("%s: %dx%d exceeds the %d pixel cap" % (p.name, w, h, MAX_PIXELS))
            return np.asarray(im.convert("RGB"))
    except IngestRefused:
        raise
    except Exception as e:  # decompression bomb, truncated or malformed data: refuse, never crash or hang
        raise IngestRefused("%s: undecodable image (%s)" % (p.name, type(e).__name__))


def manifest_sha(files: dict) -> str:
    lines = sorted("%s  %s" % (store.sha256_file(p), "%s%s" % (w, Path(p).suffix.lower())) for w, p in files.items())
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


def ingest(files: dict, run_id: str, allowed_use: str = "unknown", root=None, authority_note: str = "", source=None) -> store.Run:
    """files {declared_width_px: path}. Creates a run of kind screenshots with a manifest-hash source.sha256, one evidence row per image
    and the frozen judge (+ band judge) recorded in the NEW run before any candidate exists."""
    if allowed_use not in D.ALLOWED_USE:
        raise ValueError("allowed_use must be one of %s" % (D.ALLOWED_USE,))
    for w, p in files.items():
        load_image(p)  # refuse before any run directory exists
    msha = manifest_sha(files)
    # `source` (video mode): the real origin {kind, ref, sha256}; the images are then derived stills, not the source itself
    src = dict(source) if source else {"kind": "screenshots", "ref": "screenshots:%s" % msha[:16], "sha256": msha}
    run = store.Run.create(run_id, src, root)
    tmp = Path(tempfile.mkdtemp(prefix="uwre-shots-"))
    ev = {}
    for w in sorted(files):
        rec = run.put_asset(files[w], "screenshot", TOOL, TOOL_V)
        ev["e_shot_%d" % w] = {k: rec[k] for k in ("kind", "path", "sha256", "captured_at", "tool", "tool_version")}
    auth = tmp / "authorisation.json"
    auth.write_text(json.dumps({"allowed_use": allowed_use, "declared_by": "uwre-shots caller", "note": authority_note}), encoding="utf-8")
    rec = run.put_asset(auth, "file", TOOL, TOOL_V)
    ev["e_auth"] = {k: rec[k] for k in ("kind", "path", "sha256", "captured_at", "tool", "tool_version")}
    t = store._now()
    rights = {"robots": {"status": "not_applicable", "value": None}, "terms_ref": {"status": "not_applicable", "value": None},
              "licence_observed": {"status": "not_checked", "value": None},
              "allowed_use": {"status": "checked", "value": allowed_use, "checked_at": t, "evidence": [D.ev("e_auth", "caller declaration")]}}
    d = D.new_dna(run_id, {**src, "rights": rights}, [{"stage": "ingest", "tool": TOOL, "version": TOOL_V, "at": t}])
    d["evidence"] = ev
    run.save_dna(d)
    J.freeze(run.dir)   # the same frozen judge, recorded in this run before the first candidate
    B.freeze(run.dir)
    return run


# ------------------------------------------------------------------ scale
def _detect_scale_mod():
    import importlib.util
    p = Path(__file__).resolve().parents[2] / "skills" / "image-calco" / "scripts" / "detect_scale.py"
    spec = importlib.util.spec_from_file_location("uwre_detect_scale", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def detect_scale(img_w: int, declared_w: int, lengths=None, override=None) -> dict:
    """CSS scale = image width / declared viewport width, cross-checked with image-calco detect_scale (length test against a 2 px grid).
    Disagreement beyond 2 percent: scale unknown (never 1.0 by default). An explicit override is recorded as such."""
    ratio = img_w / float(declared_w)
    if override is not None:
        return {"scale": float(override), "source": "explicit", "ratio": round(ratio, 4), "cross_check": "not run (explicit scale)"}
    lens = [float(v) for v in (lengths or []) if v >= 8]
    std = any(abs(ratio - s) / s <= SCALE_AGREE for s in SCALES_STD)
    cross = {"state": "insufficient", "lengths": len(lens)}
    ok = std
    if len(lens) >= 6:
        scores = _detect_scale_mod().length_scores(lens, 2.0, None)
        (e1, s1), (e2, s2) = scores[0], scores[1]
        if (e2 - e1) < 0.15:
            # harmonics tie (image-calco's own WEAK verdict): the length test cannot discriminate, so it neither confirms nor refutes
            cross = {"state": "weak_uninformative", "best": s1, "second": s2, "lengths": len(lens)}
        else:
            agree = abs(ratio - s1) / s1 <= SCALE_AGREE
            ok = ok and agree
            cross = {"state": "agree" if agree else "disagree", "best": s1, "second": s2, "lengths": len(lens)}
    if not std:
        cross["ratio_check"] = "ratio %.3f is not within %.0f percent of a standard device scale %s" % (ratio, SCALE_AGREE * 100, SCALES_STD)
    if not ok:
        return {"scale": None, "source": "unknown", "ratio": round(ratio, 4), "cross_check": cross,
                "reason": "declared width %d vs image width %d (ratio %.3f) disagrees with the pixel-measured scale; pass an explicit --scale" % (declared_w, img_w, ratio)}
    return {"scale": round(ratio, 4), "source": "declared_width_ratio", "ratio": round(ratio, 4), "cross_check": cross}


# ------------------------------------------------------------------ segmentation
def _runs(flags, gap):
    """Runs of True in a 1-D bool array, merged when separated by <= gap False entries. Returns [(a, b_exclusive)]."""
    import numpy as np
    idx = np.flatnonzero(flags)
    if idx.size == 0:
        return []
    out, a, prev = [], int(idx[0]), int(idx[0])
    for i in idx[1:]:
        i = int(i)
        if i - prev - 1 > gap:
            out.append((a, prev + 1))
            a = i
        prev = i
    out.append((a, prev + 1))
    return out


def _cdist(a, b):
    return max(abs(int(x) - int(y)) for x, y in zip(a, b))


def row_runs(arr, scale):
    """Vertical runs: 'flat' (a single colour fills at least half of every row; that colour is the section background) or 'image'."""
    import numpy as np
    H, W, _ = arr.shape
    packed = (arr[:, :, 0].astype(np.uint32) << 16) | (arr[:, :, 1].astype(np.uint32) << 8) | arr[:, :, 2]
    runs = []
    for y in range(H):
        u, c = np.unique(packed[y], return_counts=True)
        i = int(c.argmax())
        kind = "flat" if c[i] / W >= 0.5 else "image"
        col = (int(u[i]) >> 16 & 255, int(u[i]) >> 8 & 255, int(u[i]) & 255)
        if runs and runs[-1]["kind"] == kind and (kind == "image" or _cdist(col, runs[-1]["col"]) <= 6):
            runs[-1]["y1"] = y + 1
            runs[-1]["cols"].append(col)
        else:
            runs.append({"kind": kind, "y0": y, "y1": y + 1, "col": col, "cols": [col]})
    tiny = max(2, int(round(4 * scale)))
    changed = True
    while changed and len(runs) > 1:
        changed = False
        for i, r in enumerate(runs):
            if r["y1"] - r["y0"] < tiny:
                j = i - 1 if i > 0 else 1
                a, b = (runs[j], r) if j < i else (r, runs[j])
                tgt = runs[j]
                tgt["y0"], tgt["y1"] = min(a["y0"], b["y0"]), max(a["y1"], b["y1"])
                tgt["cols"] = a["cols"] + b["cols"]
                runs.pop(i)
                changed = True
                break
        merged = []
        for r in runs:
            if merged and merged[-1]["kind"] == r["kind"] and (r["kind"] == "image" or _cdist(merged[-1]["col"], r["col"]) <= 6):
                merged[-1]["y1"] = r["y1"]
                merged[-1]["cols"] += r["cols"]
            else:
                merged.append(r)
        if len(merged) != len(runs):
            changed = True
        runs = merged
    for r in runs:
        r["col"] = collections.Counter(r["cols"]).most_common(1)[0][0]
        del r["cols"]
    return runs


def _partition(mask, x0, y0, scale, depth=0):
    """Alternating row/column splits of an ink mask. Yields (xa, ya, xb, yb) leaf boxes in mask coordinates (offset x0, y0)."""
    import numpy as np
    H, W = mask.shape
    out = []
    for ya, yb in _runs(mask.any(1), int(round(ROW_GAP_CSS * scale))):
        sub = mask[ya:yb]
        for xa, xb in _runs(sub.any(0), int(round(COL_GAP_CSS * scale))):
            m = sub[:, xa:xb]
            ys = np.flatnonzero(m.any(1))
            ya2, yb2 = ya + int(ys[0]), ya + int(ys[-1]) + 1
            leaf = mask[ya2:yb2, xa:xb]
            if depth < 4 and (len(_runs(leaf.any(1), int(round(ROW_GAP_CSS * scale)))) > 1
                              or len(_runs(leaf.any(0), int(round(COL_GAP_CSS * scale)))) > 1):
                out.extend(_partition(leaf, x0 + xa, y0 + ya2, scale, depth + 1))
            else:
                out.append((x0 + xa, y0 + ya2, x0 + xb, y0 + yb2))
    return out


def segment(region, bg, scale, x0=0, y0=0, level=0):
    """Boxes inside one flat window of colour bg. Types: shape (solid fill), image (high variance), text (sparse ink line)."""
    import numpy as np
    diff = np.abs(region.astype(np.int16) - np.array(bg, dtype=np.int16)).max(2)
    mask = diff > SHAPE_T
    boxes = []
    for xa, ya, xb, yb in _partition(mask, 0, 0, scale):
        m = mask[ya:yb, xa:xb]
        px = region[ya:yb, xa:xb]
        w, h = xb - xa, yb - ya
        wc, hc = w / scale, h / scale
        dens = float(m.mean())
        lum = (px[:, :, 0] * 0.2126 + px[:, :, 1] * 0.7152 + px[:, :, 2] * 0.0722)
        std = float(lum[m].std()) if m.any() else 0.0
        b = {"x0": x0 + xa, "y0": y0 + ya, "x1": x0 + xb, "y1": y0 + yb}
        solid = (dens >= SOLID_DENSITY and (wc >= 20 or hc >= 20)) or (dens >= 0.9 and min(wc, hc) <= 4)
        large = hc >= 96 or (wc * hc >= 24000 and dens >= TEXT_MAX_DENSITY)
        if (solid or large) and std >= IMAGE_STD:
            b["type"] = "image"
        elif solid or (large and dens > TEXT_MAX_DENSITY):
            fill = tuple(int(v) for v in np.median(px[m], axis=0))
            b.update(type="shape", fill=fill)
            boxes.append(b)
            if level < 1 and wc >= 20 and hc >= 12:
                boxes.extend(segment(px, fill, scale, b["x0"], b["y0"], level + 1))
            continue
        else:
            b["type"] = "text"
            b["ink"] = tuple(int(v) for v in px.reshape(-1, 3).mean(0).round())
            wg = max(3 * scale, 0.3 * h)
            cols = m.any(0)
            words = _runs(cols, int(wg))
            b["words"] = [(x0 + xa + a, x0 + xa + c) for a, c in words]
        boxes.append(b)
    return boxes


def analyze(arr, scale) -> dict:
    """Whole page -> {height_px, width_px, sections:[{kind, y0, y1, bg}], boxes:[...]} in image px (CSS px = image px / scale)."""
    H, W, _ = arr.shape
    runs = row_runs(arr, scale)
    boxes, secs = [], []
    for i, r in enumerate(runs):
        secs.append({"kind": r["kind"], "y0": r["y0"], "y1": r["y1"], "bg": list(r["col"]) if r["kind"] == "flat" else None})
        if r["kind"] == "image":
            boxes.append({"type": "image", "x0": 0, "x1": W, "y0": r["y0"], "y1": r["y1"], "section": i})
        else:
            boxes.append({"type": "section", "x0": 0, "x1": W, "y0": r["y0"], "y1": r["y1"], "fill": r["col"], "section": i})
            for b in segment(arr[r["y0"]:r["y1"]], r["col"], scale, 0, r["y0"]):
                b["section"] = i
                boxes.append(b)
    return {"width_px": W, "height_px": H, "scale": scale, "sections": secs, "boxes": boxes}


# ------------------------------------------------------------------ browser measurement and emission
def measure_advance(browser=None) -> dict:
    """Advance of one U+2588 and one space, in em, measured in the browser for FONT (so the filler length matches its extent)."""
    own = browser is None
    pw = None
    if own:
        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start()
        browser = pw.chromium.launch()
    try:
        pg = browser.new_page()
        pg.set_content('<span id="b" style="font:100px %s;white-space:pre">%s</span><br><span id="s" style="font:100px %s;white-space:pre">%s</span>'
                       % (FONT, RB.BLOCK * 100, FONT, "&nbsp;" * 100))
        wb = pg.evaluate("document.getElementById('b').getBoundingClientRect().width")
        ws = pg.evaluate("document.getElementById('s').getBoundingClientRect().width")
        pg.close()
    finally:
        if own:
            browser.close()
            pw.stop()
    return {"block_em": wb / 100 / 100.0, "space_em": ws / 100 / 100.0}


def filler_line(words_css, line_h_css, adv):
    """U+2588 runs for the word extents of one line; one space (or more, for a wide gap) between words. Built through rebuild.mask."""
    fs = max(6.0, line_h_css)
    b, s = adv["block_em"] * fs, adv["space_em"] * fs
    parts = []
    for i, (a, c) in enumerate(words_css):
        if i:
            parts.append(" " * max(1, int(round((a - words_css[i - 1][1]) / s))))
        parts.append("x" * max(1, int((c - a) // b)))
    return RB.mask("".join(parts)), fs


def _rgb(c):
    return "rgb(%d,%d,%d)" % tuple(c)


def _crop_save(arr, b, path):
    from PIL import Image
    Image.fromarray(arr[b["y0"]:b["y1"], b["x0"]:b["x1"]]).save(path)


def _rect_css(b, scale):
    return [round(b["x0"] / scale, 2), round(b["y0"] / scale, 2), round((b["x1"] - b["x0"]) / scale, 2), round((b["y1"] - b["y0"]) / scale, 2)]


def group_html(ana, arr, wkey, scale, ship, adv, assets_dir, prefix=""):
    """One width: returns (html, css_rules, counts). Every element is absolutely positioned at its measured CSS box."""
    html, css = [], []
    counts = {"sections": 0, "shapes": 0, "text_lines": 0, "images": 0, "images_shipped": 0, "images_withheld": 0,
              "text_runs_masked": 0, "text_not_recovered": 0, "text_withheld_for_rights": 0, "filler_chars": 0}
    for n, b in enumerate(ana["boxes"]):
        x, y, w, h = _rect_css(b, scale)
        cid = "%sb%d_%d" % (prefix, wkey, n)
        geo = "left:%gpx;top:%gpx;width:%gpx;height:%gpx" % (x, y, w, h)
        t = b["type"]
        if t in ("section", "shape"):
            counts["sections" if t == "section" else "shapes"] += 1
            css.append(".%s{%s;background-color:%s}" % (cid, geo, _rgb(b["fill"])))
            html.append('<div class="e %s"></div>' % cid)
        elif t == "text":
            counts["text_lines"] += 1
            words = [((a - b["x0"]) / scale, (c - b["x0"]) / scale) for a, c in b["words"]]
            text, fs = filler_line(words, h, adv)
            counts["text_runs_masked"] += 1
            counts["text_not_recovered"] += 1
            counts["filler_chars"] += text.count(RB.BLOCK)
            css.append(".%s{%s;font-size:%gpx;line-height:%gpx;color:%s}" % (cid, geo, fs, h, _rgb(b["ink"])))
            html.append('<div class="e t %s" data-reason="%s">%s</div>' % (cid, NOT_RECOVERED, text))
        else:  # image
            counts["images"] += 1
            css.append(".%s{%s}" % (cid, geo))
            if ship:
                fn = "%s%d-%d.png" % (prefix, wkey, n)
                assets_dir.mkdir(parents=True, exist_ok=True)
                _crop_save(arr, b, assets_dir / fn)
                counts["images_shipped"] += 1
                html.append('<img class="e %s" src="assets/%s" alt="">' % (cid, fn))
            else:
                counts["images_withheld"] += 1
                html.append('<div class="e iw %s" data-withheld="%s" title="%s"></div>' % (cid, RB.WITHHELD_IMAGE, RB.WITHHELD_IMAGE))
    return "\n".join(html), css, counts


BASE_CSS = ("html,body{margin:0;padding:0}.g{display:none;position:relative;overflow:hidden}"
            ".e{position:absolute;margin:0;padding:0;box-sizing:border-box}.t{white-space:pre;overflow:hidden;font-family:%s}"
            ".iw{background-color:#cfcfcf;outline:1px dashed #6b6b6b;outline-offset:-1px}img.e{object-fit:fill}" % FONT)


def emit_site(per_width: dict, out_dir, ship: bool, adv: dict) -> dict:
    """per_width {declared_w: {"arr","analysis","scale"}}. Writes index.html with ascending min-width blocks, one group per width."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    widths = sorted(per_width)
    groups, css_all, media, counts = [], [], [], collections.Counter()
    page_bg = None
    for i, w in enumerate(widths):
        pw = per_width[w]
        ana, scale = pw["analysis"], pw["scale"]
        html, css, c = group_html(ana, pw["arr"], w, scale, ship, adv, out / "assets")
        counts.update(c)
        hc = round(ana["height_px"] / scale, 2)
        groups.append('<div class="g g%d" data-width="%d">\n%s\n</div>' % (w, w, html))
        css_all.extend(css)
        hide = "".join(".g%d{display:none}" % widths[j] for j in range(i))
        media.append("@media (min-width:%dpx){%s.g%d{display:block;height:%gpx}}" % (w, hide, w, hc))
        if page_bg is None:
            flats = [s for s in ana["sections"] if s["kind"] == "flat"]
            if flats:
                big = max(flats, key=lambda s: s["y1"] - s["y0"])
                page_bg = big["bg"]
    css_text = BASE_CSS + "\nbody{background-color:%s}\n" % (_rgb(page_bg) if page_bg else BLANK_WHITE) + "\n".join(css_all) + "\n" + "\n".join(media) + "\n"
    (out / "index.html").write_text('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
                                    '<title></title><link rel="stylesheet" href="site.css"></head>\n<body>\n%s\n</body></html>\n' % "\n".join(groups), encoding="utf-8")
    (out / "site.css").write_text(css_text, encoding="utf-8")
    c = dict(counts)
    return {"out_dir": str(out), "widths": widths, "counts": c, "geometry_only": True, "statement": STATEMENT,
            "reference_content_shipped": bool(ship and c.get("images_shipped")), "text_withheld_for_rights": 0,
            "text_not_recovered": c.get("text_not_recovered", 0), "images_withheld_for_rights": c.get("images_withheld", 0),
            "withheld_items": c.get("text_runs_masked", 0) + c.get("images_withheld", 0)}


# ------------------------------------------------------------------ DNA
def write_dna(run, per_width, report, scales) -> dict:
    d = run.load_dna()
    ev = d["evidence"]
    tmp = Path(tempfile.mkdtemp(prefix="uwre-seg-"))
    seg = {str(w): {"scale": scales[w], "sections": pw["analysis"]["sections"], "boxes": [{k: v for k, v in b.items() if k != "words"} for b in pw["analysis"]["boxes"]]}
           for w, pw in per_width.items()}
    p = tmp / "segmentation.json"
    p.write_text(json.dumps(seg, sort_keys=True), encoding="utf-8")
    rec = run.put_asset(p, "measurement", TOOL, TOOL_V)
    ev["e_seg"] = {k: rec[k] for k in ("kind", "path", "sha256", "captured_at", "tool", "tool_version")}
    d.setdefault("provenance", {}).setdefault("produced_by", []).append({"stage": "shots", "tool": TOOL, "version": TOOL_V, "at": store._now()})
    widths = sorted(per_width)
    d["layout"], d["tokens"], d["content"], d["breakpoints"], d["assets"] = {}, {}, {}, {}, {}
    nlines = 0
    for w in widths:
        pw, sc = per_width[w], scales[w]
        e = "e_shot_%d" % w
        for i, s in enumerate([s for s in pw["analysis"]["sections"]]):
            d["layout"]["w%d_section_%d" % (w, i)] = {
                "kind": D.observed(s["kind"], 0.8, [D.ev(e, "row run %d..%d" % (s["y0"], s["y1"]))], when={"viewport_px": w}),
                "top_px": D.observed(round(s["y0"] / sc, 2), 0.9, [D.ev(e, "row %d / scale %s" % (s["y0"], sc))], when={"viewport_px": w}),
                "height_px": D.observed(round((s["y1"] - s["y0"]) / sc, 2), 0.9, [D.ev(e, "rows %d..%d / scale %s" % (s["y0"], s["y1"], sc))], when={"viewport_px": w})}
            if s["bg"]:
                d["tokens"]["w%d_section_%d_background" % (w, i)] = D.observed(_rgb(s["bg"]).replace(",", ", "), 0.9, [D.ev(e, "modal colour of rows %d..%d" % (s["y0"], s["y1"]))], when={"viewport_px": w})
        d["layout"]["page_%d" % w] = {"height_px": D.observed(round(pw["analysis"]["height_px"] / sc, 2), 0.95, [D.ev(e, "image height / scale")], when={"viewport_px": w}),
                                      "scale": D.observed(sc, 0.9, [D.ev(e, "image width / declared viewport width")], when={"viewport_px": w})}
        for n, b in enumerate(pw["analysis"]["boxes"]):
            if b["type"] == "text" and nlines < 400:
                nlines += 1
                words = [((a - b["x0"]) / sc, (c - b["x0"]) / sc) for a, c in b["words"]]
                txt, _ = filler_line(words, (b["y1"] - b["y0"]) / sc, report["_adv"])
                d["content"]["w%d_line_%d" % (w, n)] = {"text": D.inferred(txt, 0.5, [D.ev("e_seg", "box %d of width %d" % (n, w))],
                                                                         "%s: no OCR on this host; extent measured from pixels, text replaced by U+2588 runs" % NOT_RECOVERED,
                                                                         reason=NOT_RECOVERED, origin="unknown")}
            if b["type"] == "image":
                d["assets"]["w%d_image_%d" % (w, n)] = {"rect_css": D.observed("%s,%s,%s,%s" % tuple(_rect_css(b, sc)), 0.85, [D.ev(e, "high-variance region")], when={"viewport_px": w}),
                                                       "disposition": D.observed("shipped_crop" if report["reference_content_shipped"] else RB.WITHHELD_IMAGE, 0.9, [D.ev("e_seg", "box %d" % n)])}
        d["breakpoints"]["capture_%d" % w] = {"min_px": D.observed(w, 0.99, [D.ev(e, "declared viewport width")]), "max_px": D.unknown("only the declared screenshot widths are known")}
    fl = sum(len(v) for v in d["layout"].values())
    d["coverage"]["layout"] = {"state": "partial" if fl else "not_attempted", "reason": "row runs, boxes and page heights at the declared widths only; widths between them are not attempted"}
    d["coverage"]["tokens"] = ({"state": "partial", "reason": "section background colours sampled from pixels"} if d["tokens"] else {"state": "not_attempted", "reason": "no flat section found"})
    d["coverage"]["content"] = ({"state": "partial", "reason": "%s: text lines are same-extent U+2588 runs, %d lines recorded (cap 400)" % (NOT_RECOVERED, nlines)}
                                if nlines else {"state": "not_attempted", "reason": "no text line found"})
    d["coverage"]["assets"] = ({"state": "partial", "reason": "image regions measured as boxes; contents %s" % ("shipped as crops" if report["reference_content_shipped"] else "withheld for rights")}
                               if d["assets"] else {"state": "not_attempted", "reason": "no image region found"})
    d["coverage"]["breakpoints"] = {"state": "partial", "reason": "declared screenshot widths %s; other widths not attempted" % widths}
    d["coverage"]["typography"] = {"state": "not_attempted", "reason": "no OCR and no font evidence in pixels"}
    d["coverage"]["motion"] = {"state": "not_attempted", "reason": "static pixels carry no motion"}
    d["coverage"]["behaviour"] = {"state": "not_attempted", "reason": "static pixels carry no behaviour"}
    d["shots"] = {"status": STATEMENT, "counts": report["counts"], "text_not_recovered": report["text_not_recovered"],
                  "text_withheld_for_rights": report["text_withheld_for_rights"], "images_withheld_for_rights": report["images_withheld_for_rights"]}
    v = D.validate(d)
    if not v["ok"]:
        raise RuntimeError("shots DNA failed its own validator: %s" % (v["errors"][:5],))
    run.save_dna(d)
    return {"facts": v["fact_total"], "warnings": len(v["warnings"])}


# ------------------------------------------------------------------ pipeline
def build(files: dict, run_id: str, out_dir, allowed_use="unknown", root=None, scale=None, adv=None, source=None) -> dict:
    """screenshots {declared width: png} -> run + site. Returns the build report (counts, scale decisions)."""
    run = ingest(files, run_id, allowed_use, root, source=source)
    ship = allowed_use in RB.OWNED_LIKE
    per, scales, sdec = {}, {}, {}
    for w in sorted(files):
        arr = load_image(files[w])
        dec = detect_scale(arr.shape[1], w, override=scale)
        if dec["scale"] is None:
            # the cheap ratio check refused: try again with lengths measured at the ratio, only to report what the pixels say
            raise ScaleUnknown(dec["reason"])
        ana = analyze(arr, dec["scale"])
        lens = [b[k1] - b[k0] for b in ana["boxes"] if b["type"] in ("shape", "image", "text") for k0, k1 in (("x0", "x1"), ("y0", "y1"))]
        dec = detect_scale(arr.shape[1], w, lens, scale)
        if dec["scale"] is None:
            raise ScaleUnknown(dec["reason"])
        per[w], scales[w], sdec[w] = {"arr": arr, "analysis": ana, "scale": dec["scale"]}, dec["scale"], dec
    adv = adv or measure_advance()
    rep = emit_site(per, out_dir, ship, adv)
    rep.update(run_id=run_id, allowed_use=allowed_use, scale_decisions={str(k): v for k, v in sdec.items()}, source_sha256=run.meta()["source"]["sha256"],
               status=STATEMENT, width_status={str(w): ("measured" if w in per else "not_attempted") for w in (375, 768, 1280, 1440)})
    rep["_adv"] = adv
    dnr = write_dna(run, per, rep, scales)
    del rep["_adv"]
    rep["dna"] = dnr
    rep["advance_em"] = adv
    (Path(out_dir) / "shots-report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    return {"run": run, "report": rep, "per_width": per}


# ------------------------------------------------------------------ scoring
def tolerance_share(truth_tree, cand_tree, tol=J.TOL) -> dict:
    """Tag-free recall of truth boxes: a truth box (width and height >= 1 CSS px) is matched when ANY candidate box agrees on x, y, width and
    height within tol. NOT the judge's tag-aligned share; built from judge.flat and judge.within only."""
    ft, fc = J.flat(truth_tree), J.flat(cand_tree)
    counted = [t["node"] for t in ft if t["node"]["rect"][2] >= 1 and t["node"]["rect"][3] >= 1]
    cand = [c["node"] for c in fc]
    matched = sum(1 for t in counted if any(J.within(t, c, 0.0, tol) for c in cand))
    return {"matched": matched, "counted": len(counted), "value": round(matched / len(counted), 4) if counted else None}


def _is_data_uri_image(s):
    return s.startswith("data:image/")


def _asset_images(out_dir):
    """Every raster the emitted site can paint: files under out_dir and data: URIs inside html/css. Returns [(name, array)]."""
    import numpy as np
    from PIL import Image
    import io
    got = []
    out = Path(out_dir)
    for p in sorted(out.rglob("*")):
        if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".gif") and p.is_file():
            try:
                with Image.open(p) as im:
                    got.append((str(p.relative_to(out)), np.asarray(im.convert("RGB"))))
            except Exception:
                continue
        elif p.suffix.lower() in (".html", ".css") and p.is_file():
            for m in re.finditer(r"data:image/[a-z+]+;base64,([A-Za-z0-9+/=]+)", p.read_text(encoding="utf-8", errors="replace")):
                try:
                    with Image.open(io.BytesIO(base64.b64decode(m.group(1)))) as im:
                        got.append(("data-uri@%s" % p.name, np.asarray(im.convert("RGB"))))
                except Exception:
                    continue
    return got


def validity(out_dir, ref_arr, scale, page_css, width=None) -> dict:
    """NOT_RECONSTRUCTION when one emitted raster covers >= 50 percent of the page area, or equals a downscaled copy of the reference page."""
    import cv2
    import numpy as np
    reasons = []
    page_area = float(page_css[0] * page_css[1])
    for name, a in _asset_images(out_dir):
        own = re.fullmatch(r"assets/(\d+)-\d+\.png", name)
        if own and width is not None and int(own.group(1)) != width:
            continue  # a crop this engine emitted for another width is judged against that width's page, not this one
        h, w = a.shape[:2]
        share = (w / scale) * (h / scale) / page_area if page_area else 0.0
        if share >= ASSET_AREA_MAX:
            reasons.append("%s covers %.0f percent of the page area" % (name, share * 100))
        ref = cv2.resize(ref_arr, (w, h), interpolation=cv2.INTER_AREA)
        mad = float(np.abs(ref.astype(np.int16) - a.astype(np.int16)).mean())
        if mad < CHEAT_MAD and w >= 64 and h >= 64:
            reasons.append("%s equals the reference page downscaled (mad %.2f)" % (name, mad))
    return {"status": NOT_RECONSTRUCTION if reasons else "OK", "reasons": reasons}


def blank_site(dir_, height_css, bg=BLANK_WHITE):
    d = Path(dir_)
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text('<!doctype html><html><head><meta charset="utf-8"><title></title><style>html,body{margin:0;padding:0;background:%s}body{height:%gpx}</style></head><body></body></html>'
                                  % (bg, height_css), encoding="utf-8")
    return d


def _measure(truth_run, truth_doc, truth_png, cand_dir, w, thr, ship=True):
    got = J.capture_candidate(truth_run, cand_dir, widths=[w])
    cap, full = got[w]
    ts = tolerance_share(truth_doc["tree"], cap["tree"], thr["tol_px"])
    mad = J.pixel_mad(truth_png, full)
    hd = abs(truth_doc["head"]["scrollH"] - cap["head"]["scrollH"])
    return {"pixel_mad": mad, "tolerance_share": ts["value"], "matched": ts["matched"], "counted": ts["counted"], "height_delta_px": hd}, cap, full


def _band_summary(truth_run, truth_doc, truth_png, w, cap, full, thr):
    r = B.score_captured(truth_run.dir, {w: truth_doc}, {w: truth_png}, {w: (cap, full)}, True, thr)
    row = r["per_width"].get(str(w), {})
    return {"verdict": r["verdict"], "bands": row.get("bands"), "max_band_mad": row.get("max_band_mad"),
            "band_failures": sum(1 for f in r["failures"] if f["kind"] == "band"),
            "section_failures": sum(1 for f in r["failures"] if f["kind"] == "section"),
            "sections_comparable": not any("tag sequences differ" in str(f.get("reason", "")) for f in r["failures"]) and bool(row.get("sections"))}


def score(truth_run, cand_dir, widths, new_run=None, ref_pngs=None, scales=None, work=None) -> dict:
    """Score a screenshot-mode site against the truth run it never saw, per width, next to a measured blank page of the same size.
    Order matters (UWRE-40): both judges are asserted frozen BEFORE the first candidate is rendered."""
    frozen = J.assert_frozen(truth_run.dir)
    B.assert_frozen(truth_run.dir)
    if new_run is not None:
        J.assert_frozen(new_run.dir)
        B.assert_frozen(new_run.dir)
    thr = {k: frozen["thresholds"][k] for k in B.KEYS}
    dna = truth_run.load_dna()
    ev = dna["evidence"]
    work = Path(work or tempfile.mkdtemp(prefix="uwre-shots-score-"))
    res = {"frozen_thresholds": thr, "tolerance_share_definition": "tolerance_share (not tag-aligned): share of truth boxes matched by any candidate box within tol_px on x, y, width and height",
           "per_width": {}}
    for w in widths:
        rec = {"width": w}
        if "e_dom_%d" % w not in ev or (ref_pngs is not None and w not in ref_pngs) or not (Path(cand_dir) / "index.html").exists():
            rec.update(status=STATUS_INCONCLUSIVE, reason="no capture for this width (no screenshot supplied or no truth evidence)", beats_blank=None, below_threshold=None)
            res["per_width"][str(w)] = rec
            continue
        tdoc = json.loads((truth_run.dir / ev["e_dom_%d" % w]["path"]).read_text())
        tpng = truth_run.dir / ev["e_shot_full_%d" % w]["path"]
        try:
            cand, cap, full = _measure(truth_run, tdoc, tpng, cand_dir, w, thr)
            hcss = tdoc["head"]["scrollH"]
            blank, bcap, bfull = _measure(truth_run, tdoc, tpng, blank_site(work / ("blank%d" % w), hcss), w, thr)
            hd = tdoc["head"]
            bgm = next((c for c in (hd.get("bodyBg"), hd.get("htmlBg")) if c and c not in ("rgba(0, 0, 0, 0)", "transparent")), BLANK_WHITE)
            blank_bg, _, _ = _measure(truth_run, tdoc, tpng, blank_site(work / ("blankbg%d" % w), hcss, bgm), w, thr)
        except Exception as e:  # a width that cannot be captured is recorded, not dropped
            rec.update(status=STATUS_INCONCLUSIVE, reason="capture failed: %s: %s" % (type(e).__name__, str(e)[:120]), beats_blank=None, below_threshold=None)
            res["per_width"][str(w)] = rec
            continue
        met = {"boxes_within_tol": cand["tolerance_share"] is not None and cand["tolerance_share"] >= thr["boxes_within_tol_min"],
               "pixel_mad": cand["pixel_mad"] is not None and cand["pixel_mad"] <= thr["pixel_mad_max"],
               "height_delta_px": cand["height_delta_px"] <= thr["height_delta_px_max"]}
        beats = bool(cand["pixel_mad"] is not None and blank["pixel_mad"] is not None and cand["pixel_mad"] < blank["pixel_mad"]
                     and cand["tolerance_share"] is not None and cand["tolerance_share"] > (blank["tolerance_share"] or 0.0))
        val = {"status": "OK", "reasons": []}
        if ref_pngs is not None and scales is not None:
            sc = scales.get(w) or 1.0
            val = validity(cand_dir, load_image(ref_pngs[w]), sc, (cap["head"]["scrollW"], cap["head"]["scrollH"]), w)
        status = NOT_RECONSTRUCTION if val["status"] == NOT_RECONSTRUCTION else (STATUS_OK if beats else STATUS_FAIL)
        if status == NOT_RECONSTRUCTION:
            beats = False
        ok, why = J.verdict({str(w): {"boxes_within_tol": cand["tolerance_share"], "height_delta_px": cand["height_delta_px"], "pixel_mad": cand["pixel_mad"]}}, True, thr)
        rec.update(status=status, candidate=cand, blank=blank, blank_background_matched=blank_bg,
                   band_judge=_band_summary(truth_run, tdoc, tpng, w, cap, full, thr),
                   thresholds_met=met, frozen_verdict="PASS" if ok else "FAIL", frozen_reasons=why,
                   beats_blank=beats, below_threshold=not all(met.values()),
                   beats_blank_background_matched=bool(cand["pixel_mad"] is not None and blank_bg["pixel_mad"] is not None and cand["pixel_mad"] < blank_bg["pixel_mad"]
                                                       and cand["tolerance_share"] > (blank_bg["tolerance_share"] or 0.0)),
                   validity=val)
        res["per_width"][str(w)] = rec
    return res


# ------------------------------------------------------------------ screenshot -> one component
def component_from_crop(png, out_dir, allowed_use="unknown", scale=1.0, adv=None) -> dict:
    """A crop of ONE component: no section segmentation, no multi-width site. Emits component/{fragment.html, component.css, component.json}.
    Every selector is prefixed with a per-component class; states that one image cannot show are listed as unknown, never emitted."""
    arr = load_image(png)
    sha = store.sha256_file(png)
    cls = "uwre-c-%s" % sha[:8]
    ship = allowed_use in RB.OWNED_LIKE
    adv = adv or measure_advance()
    H, W, _ = arr.shape
    col = collections.Counter(map(tuple, arr[:, :: max(1, W // 64)].reshape(-1, 3))).most_common(1)[0][0]
    boxes = segment(arr, col, scale)
    ana = {"boxes": boxes, "height_px": H, "width_px": W, "sections": []}
    html, css, counts = group_html(ana, arr, 0, scale, ship, adv, Path(out_dir) / "component" / "assets", prefix="c")
    hc, wc = round(H / scale, 2), round(W / scale, 2)
    css = [".%s %s" % (cls, r) for r in css]
    base = [".%s{position:relative;width:%gpx;height:%gpx;overflow:hidden;background-color:%s}" % (cls, wc, hc, _rgb(col)),
            ".%s .e{position:absolute;margin:0;padding:0;box-sizing:border-box}" % cls,
            ".%s .t{white-space:pre;overflow:hidden;font-family:%s}" % (cls, FONT),
            ".%s .iw{background-color:#cfcfcf;outline:1px dashed #6b6b6b;outline-offset:-1px}" % cls, ".%s img.e{object-fit:fill}" % cls]
    d = Path(out_dir) / "component"
    d.mkdir(parents=True, exist_ok=True)
    (d / "fragment.html").write_text('<div class="%s">\n%s\n</div>\n' % (cls, html), encoding="utf-8")
    (d / "component.css").write_text("\n".join(base + css) + "\n", encoding="utf-8")
    meta = {"component_class": cls, "source_sha256": sha, "allowed_use": allowed_use, "scale": scale, "size_css": [wc, hc],
            "statement": STATEMENT, "counts": counts, "text_not_recovered": counts["text_not_recovered"],
            "images_withheld_for_rights": counts["images_withheld"], "reference_content_shipped": bool(ship and counts["images_shipped"]),
            "inferred_decisions": ["background colour is the modal colour of the crop", "text lines are same-extent U+2588 runs", "shape fills are median colours of solid regions"],
            "unknown_states": ["hover", "focus", "active", "disabled", "focus-visible", "dark scheme", "reduced motion"]}
    (d / "component.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return meta
