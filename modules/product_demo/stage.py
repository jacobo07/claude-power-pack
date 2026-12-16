"""Stage: compose captured product frames into a presentation, as an HTML page
that implements the motion-promo film contract (window.__ready, window.__meta,
async window.__renderFrame(i)). skills/motion-promo/scripts/render_film.py then
renders it unchanged -- one encoder, one frame-stepping harness, no fork.

Layout (screen rect, frame chrome, callout rects) is computed HERE, in Python, so
the validator can check it without a browser: a callout must sit inside the
screen and its pointer must land inside the element it names.
"""
from __future__ import annotations

import json
from pathlib import Path

ASSET = Path(__file__).with_name("assets") / "stage.template.html"

# Output canvas per stage; the product screen is fitted inside with its own aspect.
CANVAS = {"laptop": (1920, 1080), "browser": (1920, 1080), "raw": (1920, 1080), "phone": (1080, 1920),
          "vertical": (1080, 1640)}
SCREEN_BOX = {   # max area the product screen may occupy, as (x, y, w, h) fractions of the canvas
    "laptop": (0.13, 0.07, 0.74, 0.76),
    "browser": (0.08, 0.12, 0.84, 0.80),
    "raw": (0.0, 0.0, 1.0, 1.0),
    "phone": (0.12, 0.08, 0.76, 0.84),
}
BAND_PX, BAND_FONT_PX = 200, 50     # vertical: notes live in a fixed band above the product, never over it
CALLOUT_FONT_PX = 26
CAMERA_FONT_PX = 32          # camera films are watched in small embeds: the notes carry the story
CALLOUT_PAD, CALLOUT_GAP = 18, 16
CAMERA_MOVE_MS, CAMERA_DRIFT, CAMERA_OPEN, CAMERA_MARGIN = 800, 1.04, 1.12, 24


def screen_rect(stage: str, vp_w: int, vp_h: int, crop_top: int = 0) -> dict:
    cw, ch = CANVAS[stage]
    if stage == "vertical":     # full width; the top crop_top CSS px slide under the caption band
        scale = cw / vp_w
        return {"x": 0.0, "y": round(BAND_PX - crop_top * scale, 2), "w": float(cw),
                "h": round(vp_h * scale, 2), "scale": scale}
    fx, fy, fw, fh = SCREEN_BOX[stage]
    bx, by, bw, bh = fx * cw, fy * ch, fw * cw, fh * ch
    scale = min(bw / vp_w, bh / vp_h)
    w, h = vp_w * scale, vp_h * scale
    return {"x": round(bx + (bw - w) / 2, 2), "y": round(by + (bh - h) / 2, 2),
            "w": round(w, 2), "h": round(h, 2), "scale": scale}


def _overlap(a: tuple, b: tuple) -> float:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return max(0.0, min(ax + aw, bx + bw) - max(ax, bx)) * max(0.0, min(ay + ah, by + bh) - max(ay, by))


def _text_px(text: str, px: int = CAMERA_FONT_PX) -> float:
    """Rendered width of a callout's text in the stage font; a safe estimate where that font is absent."""
    try:
        from PIL import ImageFont
        return ImageFont.truetype("seguisb.ttf", px).getlength(text) + 6
    except (ImportError, OSError):
        return len(text) * px * 0.56


def ring_radius(box: dict, radius: float, scale: float) -> float:
    """The ring follows the element's own corners (a pill gets a pill); never sharper than 10 px."""
    r = min(radius, box["width"] / 2, box["height"] / 2) * scale
    return round(max(10.0, r + 6), 1)      # 6 = gap the stage leaves between element and ring


def band_rect(box: dict, text: str, n: int, scr: dict) -> dict:
    """Vertical stage: the note sits in the band, the ring alone marks the target."""
    s, cw = scr["scale"], CANVAS["vertical"][0]
    px = BAND_FONT_PX
    while px > 34 and _text_px(text, px) + 132 > cw - 40:
        px -= 1
    w, h = min(cw - 40, _text_px(text, px) + 132), 116
    tx, ty = scr["x"] + box["x"] * s, scr["y"] + box["y"] * s
    target = {"x": round(tx, 1), "y": round(ty, 1), "w": round(box["width"] * s, 1), "h": round(box["height"] * s, 1)}
    anchor = {"x": round(tx + target["w"] / 2, 1), "y": round(ty, 1)}
    return {"n": n, "x": round((cw - w) / 2, 1), "y": (BAND_PX - h) / 2, "w": round(w, 1), "h": h, "side": "band",
            "px": px, "pointer": anchor, "anchor": anchor, "hidden_text_px": 0.0, "target": target}


def callout_rect(box: dict, text: str, n: int, scr: dict, avoid: list | None = None,
                 camera: bool = False) -> dict:
    """Place a numbered callout next to its target, clamped to the screen, choosing
    among above / below / right / left the spot that hides the least REAL product
    text (avoid = text boxes measured at capture). A spot covering the target
    itself is never chosen. Returns the rect plus the pointer, which must land on
    the target."""
    s = scr["scale"]
    tx, ty = scr["x"] + box["x"] * s, scr["y"] + box["y"] * s
    tw, th = box["width"] * s, box["height"] * s
    # Width estimate: ~0.56 em per glyph + badge + padding; the stage JS renders at
    # this exact width, so Python and the render agree on geometry.
    text_w = _text_px(text) if camera else len(text) * CALLOUT_FONT_PX * 0.56
    w = min(scr["w"] - 16, text_w + 2 * CALLOUT_PAD + 44)
    h = (CAMERA_FONT_PX if camera else CALLOUT_FONT_PX) + 2 * CALLOUT_PAD - 4
    lo_x, hi_x = scr["x"] + 8, scr["x"] + scr["w"] - 8 - w
    lo_y, hi_y = scr["y"] + 8, scr["y"] + scr["h"] - 8 - h
    clamp = lambda v, lo, hi: max(lo, min(v, hi))  # noqa: E731
    cx = clamp(tx + tw / 2 - w / 2, lo_x, hi_x)
    cands = [("right", tx + tw + CALLOUT_GAP, clamp(ty + th / 2 - h / 2, lo_y, hi_y), 0.0),
             ("left", tx - CALLOUT_GAP - w, clamp(ty + th / 2 - h / 2, lo_y, hi_y), 0.0)]
    # Above/below may step away in half-height increments (joined to the target by a
    # leader line) until they stop covering real product text.
    for k in range(5):
        off = k * h * 0.6
        cands.append(("above", cx, ty - CALLOUT_GAP - h - off, off))
        cands.append(("below", cx, ty + th + CALLOUT_GAP + off, off))
    if camera:      # up close, a spot touching the target beats a long leader line across the UI
        for ax in (tx + tw - w / 2, tx + tw - w, tx):     # half past the right end, right edge, left edge
            cands.append(("above", clamp(ax, lo_x, hi_x), ty - CALLOUT_GAP - h, h * 0.9))
            cands.append(("below", clamp(ax, lo_x, hi_x), ty + th + CALLOUT_GAP, h * 0.9))
    texts = [(scr["x"] + b["x"] * s, scr["y"] + b["y"] * s, b["width"] * s, b["height"] * s)
             for b in (avoid or [])]
    target = (tx, ty, tw, th)
    best = None
    for order, (side, x, y, off) in enumerate(cands):
        fits = lo_x <= x <= hi_x and lo_y <= y <= hi_y
        rect = (x, y, w, h)
        if not fits or _overlap(rect, target) > 0:
            continue
        hidden = sum(_overlap(rect, t) for t in texts)
        key = (round(hidden), off, order)
        if best is None or key < best[0]:
            best = (key, side, x, y, hidden)
    if best is None:   # nothing fits cleanly: fall back to a clamped spot above, and say so
        side, x, y, hidden = "above", cx, clamp(ty - CALLOUT_GAP - h, lo_y, hi_y), None
    else:
        _, side, x, y, hidden = best
    if side in ("above", "below"):
        ptr = {"x": round(max(x + 22, min(tx + tw / 2, x + w - 22)), 1),
               "y": round(y + h if side == "above" else y, 1)}
    else:
        ptr = {"x": round(x if side == "right" else x + w, 1),
               "y": round(max(y + 14, min(ty + th / 2, y + h - 14)), 1)}
    anchor = {"above": {"x": ptr["x"], "y": round(ty, 1)}, "below": {"x": ptr["x"], "y": round(ty + th, 1)},
              "right": {"x": round(tx + tw, 1), "y": ptr["y"]}, "left": {"x": round(tx, 1), "y": ptr["y"]}}[side]
    return {"n": n, "x": round(x, 1), "y": round(y, 1), "w": round(w, 1), "h": round(h, 1),
            "side": side, "pointer": ptr, "anchor": anchor,
            "hidden_text_px": None if hidden is None else round(hidden, 1),
            "target": {"x": round(tx, 1), "y": round(ty, 1), "w": round(tw, 1), "h": round(th, 1)}}


def _cam(box: tuple, zoom: float, cw: int, ch: int, top: int = 0) -> dict:
    """Camera centred on box (x, y, w, h), never zoomed so far that box is cut, never past the canvas edge."""
    x, y, w, h = box
    ch -= top      # the product is only visible below the band
    z = max(1.0, min(zoom, cw / (w + 2 * CAMERA_MARGIN), ch / (h + 2 * CAMERA_MARGIN)))
    hw, hh = cw / z / 2, ch / z / 2
    return {"z": round(z, 4), "x": round(max(hw, min(x + w / 2, cw - hw)), 1),
            "y": round(max(top + hh, min(y + h / 2, top + ch - hh)), 1)}


def camera_path(timeline: dict, callouts: list, scr: dict, canvas: tuple, zoom: float) -> list:
    """Keyframes {t_ms, x, y, z}. Each callout (and each click without one) gets a move that
    frames its target plus its callout, then a slow push until the next. Opens a little
    wider than the first beat. Presentation only: it enlarges captured pixels and never hides the thing named."""
    if zoom <= 1.0:
        return []
    cw, ch = canvas
    top = BAND_PX if any(c["side"] == "band" for c in callouts) else 0
    beats = []
    for c in callouts:
        g = c["target"]
        note = g if top else c      # a band note is fixed: only the target has to stay in shot
        x0, y0 = min(note["x"], g["x"]), min(note["y"], g["y"])
        x1, y1 = max(note["x"] + note["w"], g["x"] + g["w"]), max(note["y"] + note["h"], g["y"] + g["h"])
        f = c.get("frame")
        if f:      # the spec asked for this region to stay in shot too
            s = scr["scale"]
            fx, fy = scr["x"] + f["x"] * s, scr["y"] + f["y"] * s
            x0, y0 = min(x0, fx), min(y0, fy)
            x1, y1 = max(x1, fx + f["width"] * s), max(y1, fy + f["height"] * s)
        beats.append((c["start_ms"], c["end_ms"], (x0, y0, x1 - x0, y1 - y0)))
    for k in timeline["cursor"]:
        if k["click"] and not any(a <= k["t_ms"] <= b for a, b, _ in beats):
            px, py = scr["x"] + k["x"] * scr["scale"], scr["y"] + k["y"] * scr["scale"]
            prev = [b for b in beats if b[1] < k["t_ms"]]
            if prev:       # already in shot: a camera move would only be noise
                v = _cam(max(prev, key=lambda b: b[1])[2], zoom, cw, ch, top)
                edge = 40 if top else 80       # below the band the product fills the width: its tabs sit near the edge
                if abs(px - v["x"]) < cw / v["z"] / 2 - edge and abs(py - v["y"]) < (ch - top) / v["z"] / 2 - edge:
                    continue
            beats.append((max(0, k["t_ms"] - CAMERA_MOVE_MS), k["t_ms"] + 60, (px - 150, py - 60, 300, 120)))
    beats.sort(key=lambda b: b[0])
    if not beats:
        return []
    first = _cam(beats[0][2], zoom, cw, ch, top)
    keys = [{"t_ms": 0, **_cam(beats[0][2], first["z"] / CAMERA_OPEN, cw, ch, top)}]
    for i, (start, _, box) in enumerate(beats):
        nxt = beats[i + 1][0] if i + 1 < len(beats) else timeline["duration_ms"]
        far = _cam(box, zoom, cw, ch, top)
        near = _cam(box, far["z"] / CAMERA_DRIFT, cw, ch, top)   # from the fitted zoom, so the drift survives a fit
        if i % 2:
            near, far = far, near      # drift in, then out: two beats with one framing meet without a jump
        if start > keys[-1]["t_ms"]:
            keys.append({**keys[-1], "t_ms": start})
        keys.append({"t_ms": min(start + CAMERA_MOVE_MS, nxt), **near})
        if nxt > keys[-1]["t_ms"]:
            keys.append({"t_ms": nxt, **far})
    return keys


def compose(timeline: dict, capture_dir: Path, *, stage: str, fps: int, title: str,
            accent: str, host: str = "") -> Path:
    """Write <capture_dir>/stage_<viewport>.html next to its frames/ and return it."""
    vp = timeline["viewport"]
    scr = screen_rect(stage, vp["width"], vp["height"], int(vp.get("crop_top", 0)))
    cw, ch = CANVAS[stage]
    callouts = []
    for c in timeline["callouts"]:
        r = (band_rect(c["box"], c["text"], c["n"], scr) if stage == "vertical" else
             callout_rect(c["box"], c["text"], c["n"], scr, c.get("avoid"), float(vp.get("camera", 1.0)) > 1.0))
        r.update(ring_px=ring_radius(c["box"], c.get("radius", 0), scr["scale"]), dim=c.get("dim", True), frame=c.get("frame"), text=c["text"], start_ms=c["start_ms"], end_ms=c["end_ms"], step=c["step"])
        callouts.append(r)
    camera = camera_path(timeline, callouts, scr, (cw, ch), float(vp.get("camera", 1.0)))
    frames = int(round(timeline["duration_ms"] / 1000 * fps))
    data = {
        "title": title, "stage": stage, "w": cw, "h": ch, "fps": fps, "frames": frames,
        "duration": timeline["duration_ms"] / 1000, "screen": scr, "accent": accent, "host": host,
        "segments": timeline["segments"], "cursor": timeline["cursor"], "callouts": callouts,
        "dsf": vp.get("dsf", 1), "camera": camera, "band": BAND_PX if stage == "vertical" else 0,
        "callout_px": CAMERA_FONT_PX if camera else CALLOUT_FONT_PX,
    }
    html = ASSET.read_text(encoding="utf-8").replace("/*__DATA__*/null", json.dumps(data))
    out = capture_dir / f"stage_{vp['name']}.html"
    out.write_text(html, encoding="utf-8")
    (capture_dir / f"stage_{vp['name']}.layout.json").write_text(
        json.dumps({"screen": scr, "canvas": [cw, ch], "callouts": callouts, "camera": camera,
                    "band": BAND_PX if stage == "vertical" else 0}, indent=2), encoding="utf-8")
    return out
