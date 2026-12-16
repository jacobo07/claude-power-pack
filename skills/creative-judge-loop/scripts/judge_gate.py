#!/usr/bin/env python3
"""creative-judge-loop: the deterministic half of the loop.

    python judge_gate.py gate CLIP.mp4 [--hook-s 0.8] [--max-static 0.5]
    python judge_gate.py sheets CLIP.mp4 --out DIR
    python judge_gate.py page URL|FILE.html [--width 390] [--min-target 24] [--min-cta-font 14]
    python judge_gate.py copy COPY.txt --brief BRIEF.json
    python judge_gate.py record LOG.jsonl --round N --judge ID --scores motion=3,craft=6 [--gate pass|fail] [--cost X] [--note T]
                         [--brief FILE] [--artifact FILE] [--control]
    python judge_gate.py verdict LOG.jsonl [--judges 2] [--plateau 3] [--deliver FILE]
    python judge_gate.py compare CLIP.mp4 --refs A.mp4 B.mp4 C.mp4
    python judge_gate.py images --key KEY.json --answers JUDGE.json

gate    exit 0 PASS, 1 FAIL, 3 INSTRUMENT_FAILURE (no ffmpeg, or a negative control did not fire).
page    exit 0 PASS, 1 FAIL, 3 INSTRUMENT_FAILURE (no browser, page did not load, or a control did not fire).
copy    exit 0 PASS, 1 FAIL (brief incomplete, or no fact from the brief in the copy),
        3 INSTRUMENT_FAILURE (unreadable files, or a control built from the brief did not behave).
verdict exit 0 DONE, 1 CONTINUE, 2 PLATEAU.
compare exit 0 IN_RANGE, 1 OUT_OF_RANGE, 3 INSTRUMENT_FAILURE.
images  exit 0 PASS, 1 FAIL, 3 INSTRUMENT_FAILURE (the judge missed a control picture or left one out).

The gate proves its own detectors first: a frozen control must report a freeze, a black control must
report black, and a moving control must not report a static opening. Otherwise no verdict is given.
ffmpeg: $CJL_FFMPEG, else ffmpeg on PATH, else imageio-ffmpeg.
"""
from __future__ import annotations

import argparse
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

EXIT_PASS, EXIT_FAIL, EXIT_INSTRUMENT = 0, 1, 3
FREEZE_NOISE, FREEZE_MIN_S = 0.003, 0.5


class InstrumentFailure(Exception):
    pass


def ffmpeg_exe() -> str:
    env = os.environ.get("CJL_FFMPEG")
    if env:
        if not Path(env).is_file():
            raise InstrumentFailure(f"CJL_FFMPEG={env} does not exist")
        return env
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg  # type: ignore
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:  # noqa: BLE001 - any import/lookup failure means no instrument
        raise InstrumentFailure(f"no ffmpeg found ({exc})") from exc


def _run(args: list[str]) -> str:
    proc = subprocess.run(args, capture_output=True, text=True, errors="replace")
    return proc.stdout + proc.stderr


def probe(ff: str, clip: Path) -> dict:
    """Freeze spans, black spans and duration of one clip."""
    if not clip.is_file():
        raise InstrumentFailure(f"clip not found: {clip}")
    vf = f"freezedetect=n={FREEZE_NOISE}:d={FREEZE_MIN_S},blackdetect=d=0.2:pix_th=0.10"
    out = _run([ff, "-hide_banner", "-i", str(clip), "-vf", vf, "-an", "-f", "null", "-"])
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", out)
    if not m:
        raise InstrumentFailure(f"ffmpeg could not read {clip.name}: {out.strip().splitlines()[-1:] }")
    duration = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    starts = [float(x) for x in re.findall(r"freeze_start:\s*([\d.]+)", out)]
    ends = [float(x) for x in re.findall(r"freeze_end:\s*([\d.]+)", out)]
    if len(ends) < len(starts):  # a freeze that lasts to the end of the clip has no freeze_end
        ends.append(duration)
    freezes = _merge(list(zip(starts, ends)))
    blacks = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+)\s+black_end:([\d.]+)", out)]
    return {"duration": round(duration, 3), "freezes": freezes, "blacks": blacks}


def _merge(spans: list[tuple[float, float]]) -> list[tuple[float, float]]:
    merged: list[list[float]] = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1] + 0.05:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return [(round(a, 3), round(b, 3)) for a, b in merged]


def judge_probe(p: dict, hook_s: float, max_static: float) -> dict:
    opening = next((b for a, b in p["freezes"] if a <= 0.05), 0.0)
    static = sum(b - a for a, b in p["freezes"])
    static_frac = static / p["duration"] if p["duration"] else 1.0
    reasons = []
    if opening > hook_s:
        reasons.append(f"opening_static {opening:.2f}s > hook {hook_s}s (nothing visibly changes before the hook)")
    if static_frac > max_static:
        reasons.append(f"static {static_frac:.0%} of the clip > {max_static:.0%}")
    if p["blacks"]:
        reasons.append(f"black frames at {p['blacks']}")
    return {"opening_static_s": round(opening, 3), "static_fraction": round(static_frac, 3), "reasons": reasons}


def _make(ff: str, out: Path, lavfi: str) -> Path:
    _run([ff, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", lavfi, "-pix_fmt", "yuv420p", str(out)])
    if not out.is_file() or out.stat().st_size == 0:
        raise InstrumentFailure(f"could not synthesize control {out.name}")
    return out


def controls(ff: str, hook_s: float, max_static: float) -> list[str]:
    """Run the three negative/positive controls. Returns failures (empty = instrument trusted)."""
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        frozen = judge_probe(probe(ff, _make(ff, t / "frozen.mp4", "color=c=gray:s=320x240:d=2:r=24")), hook_s, max_static)
        if not any("opening_static" in r for r in frozen["reasons"]):
            bad.append("frozen control did not report a static opening")
        black = probe(ff, _make(ff, t / "black.mp4", "color=c=black:s=320x240:d=1:r=24"))
        if not black["blacks"]:
            bad.append("black control did not report black frames")
        moving = judge_probe(probe(ff, _make(ff, t / "moving.mp4", "testsrc2=s=320x240:d=2:r=24")), hook_s, max_static)
        if moving["reasons"]:
            bad.append(f"moving control was flagged: {moving['reasons']}")
    return bad


def cmd_gate(a) -> int:
    try:
        ff = ffmpeg_exe()
        bad = controls(ff, a.hook_s, a.max_static)
        if bad:
            raise InstrumentFailure("; ".join(bad))
        p = probe(ff, Path(a.clip))
    except InstrumentFailure as exc:
        print(json.dumps({"result": "INSTRUMENT_FAILURE", "detail": str(exc)}, indent=1))
        return EXIT_INSTRUMENT
    j = judge_probe(p, a.hook_s, a.max_static)
    res = {"result": "FAIL" if j["reasons"] else "PASS", "clip": str(a.clip), **p, **j, "controls": "fired"}
    print(json.dumps(res, indent=1))
    return EXIT_FAIL if j["reasons"] else EXIT_PASS


def cmd_sheets(a) -> int:
    try:
        ff = ffmpeg_exe()
        p = probe(ff, Path(a.clip))
    except InstrumentFailure as exc:
        print(f"INSTRUMENT_FAILURE {exc}")
        return EXIT_INSTRUMENT
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    made = []
    for fps, name in ((3, "motion-strip-3fps.png"), (1, "static-sheet-1fps.png")):
        n = max(1, math.ceil(p["duration"] * fps))
        rows = math.ceil(n / 5)
        dst = out / name
        _run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(a.clip), "-vf",
              f"fps={fps},scale=384:-1,tile=5x{rows}:padding=4", "-frames:v", "1", str(dst)])
        if not dst.is_file() or dst.stat().st_size == 0:
            print(f"FAIL could not write {dst}")
            return EXIT_FAIL
        made.append(str(dst))
    print("\n".join(made))
    return EXIT_PASS


# ---------------------------------------------------------------------------------------------------
# page: the deterministic mobile checks for web pages, at phone width.
#   tap targets smaller than 24x24 CSS px (WCAG 2.2 SC 2.5.8, with its inline-link and spacing
#     exceptions)                                            idea: Md Jahid Hasan (AI Automation Agency Hub)
#   button/CTA text smaller than 14 CSS px                   idea: Ken Derwael (AI SEO Rainmakers)
# Like the video gate, it proves itself first on two synthesized pages: one with tiny buttons and a
# CTA in 11 px text must fail both checks, a clean look-alike must fail neither.

_PAGE_JS = r"""
({minTarget, minFont}) => {
  const SEL = 'a[href],button,input:not([type=hidden]),select,textarea,summary,[role=button],[role=link],[onclick]';
  const shown = (e) => { const s = getComputedStyle(e); const r = e.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && Number(s.opacity) > 0; };
  const label = (e) => ((e.innerText || e.value || e.getAttribute('aria-label') || e.getAttribute('title') || e.tagName)
    .replace(/\s+/g, ' ').trim().slice(0, 50));
  const targets = [...document.querySelectorAll(SEL)].filter(shown).filter((e) => !e.parentElement.closest(SEL));
  const rects = targets.map((e) => e.getBoundingClientRect());
  const inlineLink = (e) => {
    if (e.tagName !== 'A' || getComputedStyle(e).display !== 'inline') return false;
    const p = e.parentElement; const own = (e.textContent || '').trim().length;
    return (p.textContent || '').trim().length > own + 10;  // sits inside a sentence
  };
  // WCAG 2.5.8 spacing exception: a 24 px circle centred on the target intersects no other target,
  // and no other undersized target's circle (so two small targets need centres >= 24 px apart).
  const under = rects.map((r) => r.width < minTarget || r.height < minTarget);
  const spaced = (i) => {
    const r = rects[i], cx = r.left + r.width / 2, cy = r.top + r.height / 2, rad = minTarget / 2;
    return rects.every((o, j) => {
      if (j === i) return true;
      const dx = Math.max(o.left - cx, 0, cx - o.right), dy = Math.max(o.top - cy, 0, cy - o.bottom);
      if (Math.hypot(dx, dy) < rad) return false;
      if (!under[j]) return true;
      return Math.hypot(o.left + o.width / 2 - cx, o.top + o.height / 2 - cy) >= minTarget;
    });
  };
  const small = [];
  targets.forEach((e, i) => {
    const r = rects[i];
    if (r.width >= minTarget && r.height >= minTarget) return;
    if (inlineLink(e) || spaced(i)) return;
    small.push({tag: e.tagName.toLowerCase(), text: label(e), w: Math.round(r.width), h: Math.round(r.height)});
  });
  const isCta = (e) => {
    const t = e.tagName, type = (e.getAttribute('type') || '').toLowerCase();
    if (t === 'BUTTON' || e.getAttribute('role') === 'button') return true;
    if (t === 'INPUT' && ['submit', 'button'].includes(type)) return true;
    if (t !== 'A') return false;
    const s = getComputedStyle(e);
    if (s.display === 'inline') return false;
    const bg = s.backgroundColor, border = parseFloat(s.borderTopWidth) > 0 && s.borderTopStyle !== 'none';
    return (bg && bg !== 'transparent' && !/rgba\(.*,\s*0\)$/.test(bg)) || border;
  };
  const tiny = [];
  targets.filter(isCta).forEach((e) => {
    const sizes = [];
    const walk = (n) => { for (const c of n.childNodes) {
      if (c.nodeType === 3 && c.textContent.trim()) sizes.push(parseFloat(getComputedStyle(c.parentElement).fontSize));
      else if (c.nodeType === 1 && shown(c)) walk(c); } };
    walk(e);
    if (e.tagName === 'INPUT' && e.value) sizes.push(parseFloat(getComputedStyle(e).fontSize));
    if (!sizes.length) return;
    const px = Math.min(...sizes);
    if (px < minFont) tiny.push({tag: e.tagName.toLowerCase(), text: label(e), font_px: px});
  });
  return {targets: targets.length, small_targets: small, small_cta_text: tiny};
}
"""

_BAD_PAGE = """<!doctype html><meta name=viewport content="width=device-width">
<body style="font:16px sans-serif"><button style="width:16px;height:16px;padding:0">x</button>
<button style="width:16px;height:16px;padding:0">y</button>
<a href="/book" style="display:inline-block;background:#06c;color:#fff;padding:14px 20px;font-size:11px">Book now</a></body>"""
_CLEAN_PAGE = """<!doctype html><meta name=viewport content="width=device-width">
<body style="font:16px sans-serif"><button style="min-width:48px;min-height:48px;font-size:16px">Menu</button>
<p>Read the <a href="/terms">full terms here</a> before you book, they are short.</p>
<a href="/book" style="display:inline-block;background:#06c;color:#fff;padding:14px 20px;font-size:16px">Book now</a>
<button style="display:none;width:8px;height:8px">hidden</button></body>"""


def page_probe(target: str, width: int, min_target: int, min_font: float) -> dict:
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except Exception as exc:  # noqa: BLE001 - no playwright means no instrument
        raise InstrumentFailure(f"playwright not installed ({exc}); pip install playwright && playwright install chromium") from exc
    p = Path(target)
    url = p.resolve().as_uri() if p.is_file() else target
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                ctx = browser.new_context(viewport={"width": width, "height": 844}, device_scale_factor=2,
                                          is_mobile=True, has_touch=True)
                page = ctx.new_page()
                resp = page.goto(url, wait_until="load", timeout=45000)
                if resp is not None and resp.status >= 400:
                    raise InstrumentFailure(f"{url} answered HTTP {resp.status}")
                page.wait_for_timeout(1500)
                return page.evaluate(_PAGE_JS, {"minTarget": min_target, "minFont": min_font})
            finally:
                browser.close()
    except InstrumentFailure:
        raise
    except Exception as exc:  # noqa: BLE001 - a browser that cannot load the page gives no verdict
        raise InstrumentFailure(f"could not load {url}: {str(exc).splitlines()[0]}") from exc


def page_reasons(r: dict, min_target: int, min_font: float) -> list[str]:
    out = []
    if r["small_targets"]:
        out.append(f"{len(r['small_targets'])} tap target(s) under {min_target}x{min_target}px on mobile: "
                   + "; ".join(f"{x['tag']} '{x['text']}' {x['w']}x{x['h']}" for x in r["small_targets"][:8]))
    if r["small_cta_text"]:
        out.append(f"{len(r['small_cta_text'])} button/CTA text(s) under {min_font:g}px on mobile: "
                   + "; ".join(f"{x['tag']} '{x['text']}' {x['font_px']:g}px" for x in r["small_cta_text"][:8]))
    return out


def page_controls(width: int, min_target: int, min_font: float) -> list[str]:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        b, c = Path(tmp) / "bad.html", Path(tmp) / "clean.html"
        b.write_text(_BAD_PAGE, encoding="utf-8")
        c.write_text(_CLEAN_PAGE, encoding="utf-8")
        rb = page_probe(str(b), width, min_target, min_font)
        if not rb["small_targets"]:
            bad.append("tiny-button control was not flagged")
        if not rb["small_cta_text"]:
            bad.append("11px CTA control was not flagged")
        rc = page_probe(str(c), width, min_target, min_font)
        if page_reasons(rc, min_target, min_font):
            bad.append(f"clean control was flagged: {page_reasons(rc, min_target, min_font)}")
    return bad


def cmd_page(a) -> int:
    try:
        bad = page_controls(a.width, a.min_target, a.min_cta_font)
        if bad:
            raise InstrumentFailure("; ".join(bad))
        r = page_probe(a.target, a.width, a.min_target, a.min_cta_font)
    except InstrumentFailure as exc:
        print(json.dumps({"result": "INSTRUMENT_FAILURE", "detail": str(exc)}, indent=1))
        return EXIT_INSTRUMENT
    reasons = page_reasons(r, a.min_target, a.min_cta_font)
    print(json.dumps({"result": "FAIL" if reasons else "PASS", "page": a.target, "width": a.width,
                      "targets_checked": r["targets"], "reasons": reasons, "controls": "fired"}, indent=1, ensure_ascii=False))
    return EXIT_FAIL if reasons else EXIT_PASS


def count_cuts(ff: str, clip: Path) -> int:
    """Hard cuts: frames whose ffmpeg scene score is above 0.30."""
    out = _run([ff, "-hide_banner", "-i", str(clip), "-vf", "select='gt(scene,0.30)',showinfo", "-an", "-f", "null", "-"])
    return len(re.findall(r"pts_time:", out))


def shape(ff: str, clip: Path) -> dict:
    p = probe(ff, clip)
    d = p["duration"] or 1.0
    return {"duration_s": round(p["duration"], 1), "cuts_per_10s": round(count_cuts(ff, clip) / d * 10, 2),
            "static_fraction": round(sum(b - a for a, b in p["freezes"]) / d, 3)}


def out_of_range(mine: dict, refs: list[dict]) -> list[str]:
    """Where the clip falls outside the references' own min..max, widened a little."""
    slack = {"duration_s": 2.0, "cuts_per_10s": 0.5, "static_fraction": 0.1}
    res = []
    for k, pad in slack.items():
        lo, hi = min(r[k] for r in refs), max(r[k] for r in refs)
        if not lo - pad <= mine[k] <= hi + pad:
            res.append(f"{k} {mine[k]} vs references {lo}..{hi}")
    return res


def cmd_compare(a) -> int:
    try:
        ff = ffmpeg_exe()
        with tempfile.TemporaryDirectory() as tmp:
            two = _make(ff, Path(tmp) / "cut.mp4", "color=c=black:s=320x240:d=1:r=24,drawbox=c=white:t=fill:enable='gte(t,0.5)'")
            if count_cuts(ff, two) != 1:
                raise InstrumentFailure("one-cut control was not counted as one cut")
        mine, refs = shape(ff, Path(a.clip)), [shape(ff, Path(r)) for r in a.refs]
    except InstrumentFailure as exc:
        print(json.dumps({"result": "INSTRUMENT_FAILURE", "detail": str(exc)}, indent=1))
        return EXIT_INSTRUMENT
    reasons = out_of_range(mine, refs)
    print(json.dumps({"result": "OUT_OF_RANGE" if reasons else "IN_RANGE", "clip": mine, "references": refs,
                      "reasons": reasons}, indent=1))
    return EXIT_FAIL if reasons else EXIT_PASS


def judge_images(key: dict, answers: dict) -> tuple[str, list[str]]:
    """Compare a blind judge's picture-to-sentence matches with the key.

    key      {"pictures": {"A": 7, ...}, "controls": ["C"]}
    answers  {"matches": {"A": 7, "B": null, ...}, "contradicts": {"D": "why"}, "reused": [["B", "G"]]}
    A control is a picture that obviously shows its sentence; a judge who misses one gives no verdict.
    """
    pics, got = key.get("pictures") or {}, answers.get("matches") or {}
    ctl = key.get("controls") or []
    if not pics or not ctl or set(ctl) - set(pics):
        raise InstrumentFailure("the key needs pictures and at least one control picture among them")
    if set(got) != set(pics):
        raise InstrumentFailure(f"pictures without an answer or unknown: {sorted(set(got) ^ set(pics))}")
    missed = [c for c in ctl if got[c] != pics[c]]
    if missed:
        raise InstrumentFailure(f"the judge missed control picture(s) {missed}")
    bad = [f"{p}: belongs to sentence {pics[p]}, a stranger says {got[p] if got[p] is not None else 'none'}"
           for p in sorted(pics) if got[p] != pics[p]]
    bad += [f"{p}: contradicts its video: {why}" for p, why in sorted((answers.get("contradicts") or {}).items())]
    bad += [f"{'+'.join(g)}: same photo used {len(g)} times" for g in answers.get("reused") or [] if len(g) > 1]
    return ("FAIL" if bad else "PASS"), bad


def cmd_images(a) -> int:
    try:
        key = json.loads(Path(a.key).read_text(encoding="utf-8"))
        res, reasons = judge_images(key, json.loads(Path(a.answers).read_text(encoding="utf-8")))
    except (InstrumentFailure, OSError, ValueError) as exc:
        print(json.dumps({"result": "INSTRUMENT_FAILURE", "detail": str(exc)}, indent=1, ensure_ascii=False))
        return EXIT_INSTRUMENT
    print(json.dumps({"result": res, "pictures": len(key["pictures"]), "reasons": reasons}, indent=1, ensure_ascii=False))
    return EXIT_PASS if res == "PASS" else EXIT_FAIL


def file_id(path: str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16] if path else ""


# --- copy: the deterministic half of judging written copy (idea: Pablo Pascual) -----------------
# Claude's copy goes generic unless the brief says who reads it and what it must do. The gate checks
# the two things a script can check; the blind judge scores the rest (references/judge-prompt.md).
COPY_FIELDS = ("reader", "message", "action")
_GENERIC_CONTROL = (
    "We offer high quality services tailored to your needs. Our team is here to help you grow and reach "
    "your goals. Contact us today to find out more. Ofrecemos servicios de calidad adaptados a tus "
    "necesidades. Nuestro equipo te ayuda a crecer y a conseguir tus objetivos. Contáctanos hoy."
)


def _norm(text: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", text.casefold())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " ".join(t.split())


def copy_check(copy_text: str, brief: dict) -> dict:
    missing = [f for f in COPY_FIELDS if not str(brief.get(f) or "").strip()]
    specifics = [str(x).strip() for x in (brief.get("specifics") or []) if str(x).strip()]
    short = [x for x in specifics if len(_norm(x)) < 3]
    if not specifics:
        missing.append("specifics")
    body = _norm(copy_text)
    used = [x for x in specifics if _norm(x) in body]
    words = [str(x).strip() for x in (brief.get("reader_words") or []) if str(x).strip()]
    used_words = [x for x in words if _norm(x) in body]
    reasons = []
    if missing:
        reasons.append("brief incomplete, missing: " + ", ".join(missing)
                       + " (without them the copy is written for anyone)")
    if short:
        reasons.append("specifics too short to mean anything: " + ", ".join(repr(x) for x in short))
    if specifics and not used:
        reasons.append("no fact from the brief appears in the copy: a competitor could sign it unchanged")
    notes = []
    if words and not used_words:
        notes.append("none of the reader's own words appear; fine if paraphrased, the judge decides")
    return {"reasons": reasons, "specifics_used": used, "specifics_total": len(specifics),
            "reader_words_used": used_words, "notes": notes}


def copy_controls(brief: dict) -> list[str]:
    """Controls built from THIS brief: generic text must fail, the brief's own facts must pass."""
    bad = []
    specifics = [str(x).strip() for x in (brief.get("specifics") or []) if str(x).strip()]
    leaked = [x for x in specifics if _norm(x) in _norm(_GENERIC_CONTROL)]
    if leaked:
        bad.append("these specifics also appear in a generic text, so they prove nothing: "
                   + ", ".join(repr(x) for x in leaked))
    if specifics and not copy_check(_GENERIC_CONTROL, brief)["reasons"]:
        bad.append("generic control was not flagged")
    if specifics and not leaked:
        own = " ".join([str(brief.get("message") or "")] + specifics)
        r = copy_check(own, brief)
        if not r["specifics_used"]:
            bad.append("control made of the brief's own facts was flagged")
    return bad


def cmd_copy(a) -> int:
    try:
        copy_text = Path(a.copy).read_text(encoding="utf-8")
        brief = json.loads(Path(a.brief).read_text(encoding="utf-8-sig"))
        if not isinstance(brief, dict):
            raise InstrumentFailure("brief must be a JSON object")
        bad = copy_controls(brief)
        if bad:
            raise InstrumentFailure("; ".join(bad))
    except (OSError, ValueError, InstrumentFailure) as exc:
        print(json.dumps({"result": "INSTRUMENT_FAILURE", "detail": str(exc)}, indent=1, ensure_ascii=False))
        return EXIT_INSTRUMENT
    r = copy_check(copy_text, brief)
    out = {"result": "FAIL" if r["reasons"] else "PASS", "copy": a.copy, **r, "controls": "fired",
           "not_checked": "whether it says ONE message, answers the reader's worry, and asks for one clear action: the blind judge scores those"}
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return EXIT_FAIL if r["reasons"] else EXIT_PASS


def _parse_scores(text: str) -> dict:
    scores = {}
    for part in text.split(","):
        k, _, v = part.partition("=")
        k, v = k.strip(), v.strip()
        if not k or not v.isdigit() or not 1 <= int(v) <= 10:
            raise ValueError(f"bad score '{part}': use dim=1..10")
        scores[k] = int(v)
    if not scores:
        raise ValueError("no scores")
    return scores


def cmd_record(a) -> int:
    try:
        scores = _parse_scores(a.scores)
        brief, artifact = file_id(a.brief), file_id(a.artifact)
    except (ValueError, OSError) as exc:
        print(f"REFUSED {exc}")
        return EXIT_FAIL
    row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "round": a.round, "judge": a.judge,
           "scores": scores, "gate": a.gate, "cost": a.cost, "note": a.note,
           "brief": brief, "artifact": artifact, "control": a.control}
    with open(a.log, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"RECORDED round {a.round} judge {a.judge} {scores}")
    return EXIT_PASS


def verdict(rows: list[dict], judges: int, plateau: int, deliver: str = "") -> tuple[str, str]:
    ctl: dict[str, int] = {}
    for r in rows:
        if r.get("control"):
            for k, v in r["scores"].items():
                ctl[k] = min(ctl.get(k, 10), v)
    rows = [r for r in rows if not r.get("control")]
    if not rows:
        return "CONTINUE", "no rounds recorded"
    missed = {k: v for k, v in ctl.items() if v < 10}
    cal = ("; judge NOT calibrated (no control: a finished reference was never judged)" if not ctl else
           f"; the finished reference itself missed 10 on {missed}: do not chase those" if missed else "")
    by_round: dict[int, list[dict]] = {}
    for r in rows:
        by_round.setdefault(int(r["round"]), []).append(r)
    order = sorted(by_round)
    last = by_round[order[-1]]
    distinct = {r["judge"] for r in last}
    all_ten = all(v == 10 for r in last for v in r["scores"].values())
    gate_ok = all(r.get("gate") == "pass" for r in last)
    seen = {r.get("artifact", "") for r in last}
    wrong_file = len(seen) > 1 or bool(deliver and seen != {deliver})
    if len(distinct) >= judges and all_ten and gate_ok and not wrong_file:
        return "DONE", f"round {order[-1]}: {len(distinct)} judges, every dimension 10, gate pass{cal}"
    # conservative round vector: the lowest score any judge gave each dimension
    vectors = []
    for rnd in order:
        vec: dict[str, int] = {}
        for r in by_round[rnd]:
            for k, v in r["scores"].items():
                vec[k] = min(vec.get(k, 10), v)
        vectors.append(vec)
    flat = 0
    # A score only counts as progress against the same judge brief: new questions are a new ruler.
    best_by_brief: dict[str, dict[str, int]] = {}
    for rnd, vec in zip(order, vectors):
        brief = "+".join(sorted({r.get("brief", "") for r in by_round[rnd]}))
        new_ruler = bool(best_by_brief) and brief not in best_by_brief
        best = best_by_brief.setdefault(brief, {})
        improved = not new_ruler and any(v > best.get(k, 0) for k, v in vec.items())
        flat = 0 if improved else flat + 1
        for k, v in vec.items():
            best[k] = max(best.get(k, 0), v)
    top = max(range(len(order)), key=lambda i: sum(vectors[i].values()) / len(vectors[i]))
    why = (f"round {order[-1]}: judges {len(distinct)}/{judges}, all 10 {all_ten}, gate {'pass' if gate_ok else 'fail'}; "
           f"lowest {vectors[-1]}; flat rounds {flat}/{plateau}; best so far is round {order[top]} {vectors[top]}"
           f"{'; the judges did not see the file being delivered' if wrong_file else ''}"
           f"{'; more than one judge brief, scores not comparable across them' if len(best_by_brief) > 1 else ''}{cal}")
    return ("PLATEAU" if flat >= plateau else "CONTINUE"), why


def cmd_verdict(a) -> int:
    path = Path(a.log)
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()] if path.is_file() else []
    v, why = verdict(rows, a.judges, a.plateau, file_id(a.deliver))
    print(f"{v} {why}")
    return {"DONE": 0, "CONTINUE": 1, "PLATEAU": 2}[v]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gate"); g.add_argument("clip"); g.add_argument("--hook-s", type=float, default=0.8)
    g.add_argument("--max-static", type=float, default=0.5); g.set_defaults(fn=cmd_gate)
    pg = sub.add_parser("page"); pg.add_argument("target"); pg.add_argument("--width", type=int, default=390)
    pg.add_argument("--min-target", type=int, default=24); pg.add_argument("--min-cta-font", type=float, default=14.0)
    pg.set_defaults(fn=cmd_page)
    cp = sub.add_parser("copy"); cp.add_argument("copy"); cp.add_argument("--brief", required=True)
    cp.set_defaults(fn=cmd_copy)
    s = sub.add_parser("sheets"); s.add_argument("clip"); s.add_argument("--out", required=True); s.set_defaults(fn=cmd_sheets)
    r = sub.add_parser("record"); r.add_argument("log"); r.add_argument("--round", type=int, required=True)
    r.add_argument("--judge", required=True); r.add_argument("--scores", required=True)
    r.add_argument("--gate", choices=["pass", "fail", "n/a"], default="n/a"); r.add_argument("--cost", type=float, default=0.0)
    r.add_argument("--note", default=""); r.add_argument("--brief", default=""); r.add_argument("--artifact", default="")
    r.add_argument("--control", action="store_true", help="this row judged a finished reference, not our work")
    r.set_defaults(fn=cmd_record)
    v = sub.add_parser("verdict"); v.add_argument("log"); v.add_argument("--judges", type=int, default=2)
    v.add_argument("--plateau", type=int, default=3); v.add_argument("--deliver", default=""); v.set_defaults(fn=cmd_verdict)
    c = sub.add_parser("compare"); c.add_argument("clip"); c.add_argument("--refs", nargs="+", required=True)
    c.set_defaults(fn=cmd_compare)
    im = sub.add_parser("images"); im.add_argument("--key", required=True); im.add_argument("--answers", required=True)
    im.set_defaults(fn=cmd_images)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
