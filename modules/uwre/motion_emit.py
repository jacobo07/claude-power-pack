"""Emit measured motion rows (plan 05-03): the native engine (Web Animations for load rows, a CSS scroll-driven timeline for scroll
rows) and, in a later task, the gsap engine. Everything emitted derives from measured numbers in the run DNA; this module generates
no text (Owner decision D-UWRE-FILLER) and never subscribes to scroll events.

Target elements are addressed by tree ordinal: the position in the preorder walk of <body> that skips script, style, noscript, link,
meta, template, title and head and does not descend into <svg>. It is the walk acquisition uses for the DOM tree, so it resolves to
the same node in the original and in a rebuild even though their <script> tags differ.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

OWNED_LIKE = ("owned", "licensed", "authorised_clone")
_NUM = re.compile(r"-?\d+(?:\.\d+)?(?:e-?\d+)?", re.I)
KNOWN = ("observed", "inferred")
ENGINES = ("native", "gsap")
ORDERED_JS = """  var SKIP = {SCRIPT: 1, STYLE: 1, NOSCRIPT: 1, LINK: 1, META: 1, TEMPLATE: 1, TITLE: 1, HEAD: 1};
  function ordered() {
    var out = [];
    (function walk(el) {
      for (var i = 0; i < el.children.length; i++) {
        var c = el.children[i];
        if (SKIP[c.tagName.toUpperCase()]) continue;
        out.push(c);
        if (!(c.namespaceURI === "http://www.w3.org/2000/svg" && c.tagName.toLowerCase() === "svg")) walk(c);
      }
    })(document.body);
    return out;
  }
"""


def _val(row, key):
    f = row.get(key)
    return f.get("value") if isinstance(f, dict) else None


def _known(row, key):
    f = row.get(key)
    return isinstance(f, dict) and f.get("status") in KNOWN and f.get("value") is not None


def known_rows(dna: dict) -> dict:
    """Motion rows whose timing is known: duration, delay and easing all observed or inferred, plus from, to, target, property."""
    out = {}
    for k, r in (dna.get("motion") or {}).items():
        if isinstance(r, dict) and all(_known(r, x) for x in ("target", "property", "from", "to", "duration_ms", "delay_ms", "easing", "trigger")):
            out[k] = r
    return out


def qi_to_ordinal(run, dna) -> dict:
    ev = dna["evidence"]
    widths = sorted(int(k.split("_")[-1]) for k in ev if k.startswith("e_dom_"))
    w = 1280 if 1280 in widths else widths[-1]
    tree = json.loads((run.dir / ev["e_dom_%d" % w]["path"]).read_text(encoding="utf-8"))["tree"]
    out, k = {}, [0]

    def go(n, root=False):
        if not root:
            out[n["qi"]] = k[0]
            k[0] += 1
        for c in n["kids"]:
            if isinstance(c, dict):
                go(c)
    go(tree, True)
    return out


def _matrix(s):
    v = [float(x) for x in _NUM.findall(s or "")]
    if s and s.startswith("matrix3d") and len(v) == 16:
        return [v[0], v[1], v[4], v[5], v[12], v[13]]
    if s and s.startswith("matrix(") and len(v) == 6:
        return v
    return [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]


def _fmt(m):
    return "matrix(%s)" % ", ".join(("%.6g" % x) for x in m)


def _keyframes(prop, f, t, easing):
    """Web Animations keyframes: two keyframes plus the easing as an option for a bezier, or 24 resampled keyframes for a curve."""
    if isinstance(easing, list):
        n = len(easing)
        out = []
        for i, p in enumerate(easing):
            if prop == "opacity":
                v = "%.6g" % (float(f) + p * (float(t) - float(f)))
            else:
                a, b = _matrix(f), _matrix(t)
                v = _fmt([x + p * (y - x) for x, y in zip(a, b)])
            out.append({"offset": round(i / (n - 1), 6), prop: v})
        return out, "linear"
    return [{prop: f}, {prop: t}], easing


def scroll_rows_doc(run, dna) -> dict:
    """Measured scroll rows ({dna row id: row}) of a run: DNA scroll rows whose easing is known and that the scroll evidence holds."""
    ev = (dna.get("evidence") or {}).get("e_motion_scroll_rows")
    if not ev:
        return {}
    doc = json.loads((run.dir / ev["path"]).read_text(encoding="utf-8"))["rows"]
    out = {}
    for k, r in (dna.get("motion") or {}).items():
        if isinstance(r, dict) and _val(r, "trigger") == "scroll" and _known(r, "easing") and k in doc and not doc[k].get("unmeasured"):
            out[k] = doc[k]
    return out


def has_motion(dna) -> bool:
    """True when some DNA row carries measured timing (load rows) or a measured scroll easing."""
    for r in (dna.get("motion") or {}).values():
        if not isinstance(r, dict):
            continue
        if (r.get("duration_ms") or {}).get("value") is not None:
            return True
        if _val(r, "trigger") == "scroll" and (r.get("easing") or {}).get("value") is not None:
            return True
    return False


def element_paths(run, dna) -> dict:
    """Tree ordinal to the list of 1-based element-child indices from <body> (the rebuilt DOM holds exactly the dict kids of the tree)."""
    ev = dna["evidence"]
    widths = sorted(int(k.split("_")[-1]) for k in ev if k.startswith("e_dom_"))
    w = 1280 if 1280 in widths else widths[-1]
    tree = json.loads((run.dir / ev["e_dom_%d" % w]["path"]).read_text(encoding="utf-8"))["tree"]
    out, k = {}, [0]

    def go(n, path, root=False):
        if not root:
            out[k[0]] = path
            k[0] += 1
        idx = 0
        for c in n["kids"]:
            if isinstance(c, dict):
                idx += 1
                go(c, path + [idx])
    go(tree, [], True)
    return out


def _selector(path, offset):
    parts = ["body"]
    for d, i in enumerate(path):
        parts.append(":nth-child(%d)" % (i + (offset if d == 0 else 0)))
    return " > ".join(parts)


def _inset(s):
    v = [float(x) for x in _NUM.findall(str(s).split("round")[0])]
    t = v[0]; r = v[1] if len(v) > 1 else t; b = v[2] if len(v) > 2 else t; l = v[3] if len(v) > 3 else r
    return [t, r, b, l], ("%" if "%" in str(s) else "px")


def _scroll_value(r, p):
    """CSS value of a scroll row at progress p."""
    prop = r["property"]
    if prop == "opacity":
        f, t = float(r["from"]), float(r["to"])
        return "%.5g" % (f + p * (t - f))
    if prop == "transform":
        a, b = r["from_matrix"], r["to_matrix"]
        return _fmt([x + p * (y - x) for x, y in zip(a, b)])
    (a, ua), (b, ub) = _inset(r["from"]), _inset(r["to"])
    return "inset(%s)" % " ".join(("%.5g%s" % (x + p * (y - x), ua)) for x, y in zip(a, b))


def _scroll_expressible(r):
    if r["property"] == "clip-path":
        try:
            (_, ua), (_, ub) = _inset(r["from"]), _inset(r["to"])
        except (ValueError, IndexError):
            return False
        return ua == ub
    return True


def _keyframe_css(name, r, mode):
    """@keyframes block sampled from the measured settled curve. mode 'step': hold the from value until the middle of the active range."""
    pos, p = r["curve_pos"], r["curve_p"]
    a, b = pos[0], pos[-1]
    if mode == "step":
        return "@keyframes %s{0%%,49.999%%{%s:%s}50%%,100%%{%s:%s}}" % (
            name, r["property"], _scroll_value(r, 0.0), r["property"], _scroll_value(r, 1.0))
    if mode == "linear":  # negative control only: the measured curve is ignored
        return "@keyframes %s{0%%{%s:%s}100%%{%s:%s}}" % (name, r["property"], _scroll_value(r, 0.0), r["property"], _scroll_value(r, 1.0))
    frames = []
    for x, q in zip(pos, p):
        frames.append("%.4f%%{%s:%s}" % (100.0 * (x - a) / (b - a), r["property"], _scroll_value(r, q)))
    return "@keyframes %s{%s}" % (name, "".join(frames))


def library_assets(run, dna=None, browser=None) -> dict:
    """gsap and ScrollTrigger in the run's evidence store: present, sha256, whether loading the stored file in a blank page defines the
    global (checked only when a Playwright browser is given and a file exists) and whether allowed_use permits shipping. `codes` lists
    the closed BLOCKED reason codes that apply."""
    dna = dna or run.load_dna()
    allowed = (((dna.get("source") or {}).get("rights") or {}).get("allowed_use") or {}).get("value")
    out = {"allowed_use": allowed, "shippable_by_rights": allowed in OWNED_LIKE, "codes": []}
    for key, pat, glob_, code in (("gsap", re.compile(r"(^|/)gsap(\.min)?\.js", re.I), "gsap", "GSAP_ASSET_MISSING"),
                                  ("scrolltrigger", re.compile(r"(^|/)ScrollTrigger(\.min)?\.js", re.I), "ScrollTrigger", "SCROLLTRIGGER_ASSET_MISSING")):
        hit = next(((k, v) for k, v in sorted(dna["evidence"].items()) if pat.search(str(v.get("url") or v.get("origin") or ""))), None)
        rec = {"present": bool(hit), "evidence_id": hit[0] if hit else None, "sha256": hit[1].get("sha256") if hit else None,
               "defines_global": None, "reason": None}
        if not hit:
            rec["reason"] = "no evidence-store file whose url matches %s" % pat.pattern
        elif not (run.dir / hit[1]["path"]).exists():
            rec["present"] = False
            rec["reason"] = "evidence file %s missing on disk" % hit[1]["path"]
        elif browser is not None:
            pg = browser.new_page()
            try:
                pg.set_content("<!doctype html><html><body></body></html>")
                pg.add_script_tag(content=(run.dir / hit[1]["path"]).read_text(encoding="utf-8", errors="replace"))
                rec["defines_global"] = bool(pg.evaluate("typeof window.%s !== 'undefined'" % glob_))
            except Exception as e:  # a stored file that does not load is not an asset
                rec["defines_global"] = False
                rec["reason"] = "load in a blank page failed: %s" % str(e).splitlines()[0][:120]
            finally:
                pg.close()
            if not rec["defines_global"] and not rec["reason"]:
                rec["reason"] = "stored file does not define window.%s in a blank page" % glob_
        usable = rec["present"] and rec["defines_global"] is not False and out["shippable_by_rights"]
        if rec["present"] and not out["shippable_by_rights"]:
            rec["reason"] = "allowed_use %s does not permit shipping" % allowed
        rec["usable"] = bool(usable and (rec["defines_global"] is True))
        if not rec["usable"]:
            out["codes"].append(code)
        out[key] = rec
    return out


def _gsap_js(rows, order):
    """js/motion.js for the gsap engine: ScrollTrigger tweens from measured numbers only. Never copies library code."""
    spec = []
    for k in order:
        r = rows[k]
        lag = (r.get("lag") or {}).get("lag_ms")
        spec.append({"n": r["_n"], "prop": r["property"], "ch": r.get("channel"), "from": r["from"], "to": r["to"],
                     "fm": r.get("from_matrix"), "tm": r.get("to_matrix"), "s": r["start_px"], "e": r["end_px"],
                     "cp": r["curve_pos"], "c": r["curve_p"], "scrub": (round(lag / 1000.0, 3) if lag else True),
                     "pin": bool(r.get("pin"))})
    return ("/* Generated by uwre.motion_emit from measured scroll rows. gsap engine: the vendor library registers its own scroll handling;\n"
            " * that belongs to the replicated original, not to this generated file, which adds no scroll listener. */\n"
            "(function () {\n  \"use strict\";\n" + ORDERED_JS +
            "  var ROWS = " + json.dumps(spec, separators=(",", ":")) + ";\n"
            "  if (!window.gsap || !window.ScrollTrigger) return;\n"
            "  gsap.registerPlugin(ScrollTrigger);\n"
            "  var els = ordered();\n"
            "  function curve(r) { return function (u) {\n"
            "    var a = r.cp[0], b = r.cp[r.cp.length - 1], x = a + u * (b - a), i = 1;\n"
            "    while (i < r.cp.length - 1 && r.cp[i] < x) i++;\n"
            "    var x0 = r.cp[i - 1], x1 = r.cp[i], t = x1 === x0 ? 1 : (x - x0) / (x1 - x0);\n"
            "    return r.c[i - 1] + t * (r.c[i] - r.c[i - 1]); }; }\n"
            "  var CH = {tx: 'x', ty: 'y', scale: 'scale', rot: 'rotation'};\n"
            "  function chan(m, ch) {\n"
            "    var a = m[0], b = m[1], c = m[2], d = m[3];\n"
            "    return ch === 'tx' ? m[4] : ch === 'ty' ? m[5] : ch === 'scale' ? Math.sqrt(Math.abs(a * d - b * c)) : Math.atan2(b, a) * 180 / Math.PI; }\n"
            "  ROWS.forEach(function (r) {\n"
            "    var el = els[r.n]; if (!el) return;\n"
            "    var f = {}, t = {};\n"
            "    if (r.prop === 'opacity') { f.opacity = parseFloat(r.from); t.opacity = parseFloat(r.to); }\n"
            "    else if (r.prop === 'transform') { f[CH[r.ch]] = chan(r.fm, r.ch); t[CH[r.ch]] = chan(r.tm, r.ch); }\n"
            "    else { f.clipPath = r.from; t.clipPath = r.to; }\n"
            "    t.ease = curve(r);\n"
            "    t.scrollTrigger = {trigger: el, start: r.s, end: r.e, scrub: r.scrub};\n"
            "    if (r.pin) t.scrollTrigger.pin = true;\n"
            "    gsap.fromTo(el, f, t);\n"
            "  });\n})();\n")


def emit(run, out_dir, dna: dict, engine: str = "native", easing_override=None, options=None):
    """Write js/motion.js (load rows) and css/motion.css (scroll rows, native engine) next to a rebuilt site. Returns the motion report, or
    None when no row has measured timing or a measured scroll easing (the rebuild is then byte-identical to one made without this module).
    easing_override: None, "linear" (every load row) or {row_id: "linear"}, used only by the negative control.
    options: {"scroll_step_rows": [ids]} emits those scroll rows as a step at the middle of their active range (a second, different method)."""
    if engine not in ENGINES:
        raise ValueError("unknown motion engine %r" % (engine,))
    options = options or {}
    rows = known_rows(dna)
    srows = scroll_rows_doc(run, dna)
    if not rows and not srows:
        return None
    ordinal = qi_to_ordinal(run, dna)
    out = Path(out_dir)
    anims, listed, emitted = [], [], []
    for k in sorted(rows):
        r = rows[k]
        trig = _val(r, "trigger")
        prop = _val(r, "property")
        m = re.match(r"^body \*\[(\d+)\]$", str(_val(r, "target")))
        if trig != "load":
            if k not in srows:
                listed.append({"row": k, "reason": "trigger %s is emitted by the scroll engine" % trig})
            continue
        if prop not in ("opacity", "transform") or not m or int(m.group(1)) not in ordinal:
            listed.append({"row": k, "reason": "UNSUPPORTED_NATIVE: property %s or target not expressible" % prop})
            continue
        ez = _val(r, "easing")
        if easing_override == "linear" or (isinstance(easing_override, dict) and easing_override.get(k) == "linear"):
            ez = "linear"
        kf, ease = _keyframes(prop, _val(r, "from"), _val(r, "to"), ez)
        anims.append({"n": ordinal[int(m.group(1))], "k": kf, "d": float(_val(r, "duration_ms")), "s": float(_val(r, "delay_ms")), "e": ease})
        emitted.append(k)
    scripts, styles = [], []
    if anims:
        js = ("/* Generated by uwre.motion_emit from measured motion rows. Web Animations only: no scroll listener, no library. */\n"
              "(function () {\n  \"use strict\";\n" + ORDERED_JS +
              "  var ROWS = " + json.dumps(anims, separators=(",", ":")) + ";\n"
              "  if (!document.body || !document.body.animate) return;\n"
              "  var els = ordered(), now = performance.now();\n"
              "  ROWS.forEach(function (r) {\n"
              "    var el = els[r.n];\n"
              "    if (!el) return;\n"
              "    el.animate(r.k, {duration: r.d, delay: Math.max(0, r.s - now), easing: r.e, fill: \"backwards\"});\n"
              "  });\n})();\n")
        (out / "js").mkdir(parents=True, exist_ok=True)
        (out / "js" / "motion.js").write_text(js, encoding="utf-8")
        scripts.append("js/motion.js")
    # ---- scroll rows
    s_emitted, s_listed, lag_not_reproduced, asset_blocked = [], [], [], []
    if srows:
        paths = element_paths(run, dna)
        step_rows = set(options.get("scroll_step_rows") or [])
        if engine == "native":
            offset = 2 + len(scripts)  # the two shell <script> tags (and the deferred load script) precede the built nodes in <body>
            by_el, blocks = {}, []
            for k in sorted(srows):
                r = srows[k]
                if r.get("pin"):
                    s_listed.append({"row": k, "reason": "UNSUPPORTED_NATIVE: pinned (rect top constant within %s px over scroll %d to %d); "
                                     "a CSS scroll timeline cannot hold the element" % (r["pin"]["tol_px"], r["pin"]["start_px"], r["pin"]["end_px"])})
                    continue
                if r["ord"] not in paths or not _scroll_expressible(r):
                    s_listed.append({"row": k, "reason": "UNSUPPORTED_NATIVE: property %s or target not expressible" % r["property"]})
                    continue
                name = "uwre-sc-%s" % re.sub(r"[^0-9A-Za-z]+", "-", k)
                blocks.append(_keyframe_css(name, r, "linear" if options.get("scroll_linear") else ("step" if k in step_rows else "curve")))
                by_el.setdefault(r["ord"], []).append((name, r))
                s_emitted.append(k)
                if (r.get("lag") or {}).get("lag_ms"):
                    lag_not_reproduced.append({"row": k, "lag_ms": r["lag"]["lag_ms"], "spread_ms": r["lag"].get("spread_ms")})
            decl = []
            for o in sorted(by_el):
                items = by_el[o]
                decl.append("%s{animation-name:%s;animation-timing-function:%s;animation-fill-mode:%s;animation-timeline:%s;animation-range:%s}" % (
                    _selector(paths[o], offset), ",".join(n for n, _ in items), ",".join("linear" for _ in items), ",".join("both" for _ in items),
                    ",".join("scroll(root)" for _ in items), ",".join("%dpx %dpx" % (r["start_px"], r["end_px"]) for _, r in items)))
            if blocks:
                css = ("/* Generated by uwre.motion_emit from measured scroll rows. CSS scroll-driven animation: no JavaScript, no scroll listener. */\n"
                       "@supports (animation-timeline: scroll()) {\n" + "\n".join(blocks) + "\n" + "\n".join(decl) + "\n}\n")
                (out / "css").mkdir(parents=True, exist_ok=True)
                (out / "css" / "motion.css").write_text(css, encoding="utf-8")
                styles.append("css/motion.css")
        else:
            la = library_assets(run, dna)
            for k in sorted(srows):
                if la["codes"]:
                    asset_blocked.append({"row": k, "code": la["codes"][0], "reason": (la["gsap"] if la["codes"][0] == "GSAP_ASSET_MISSING" else la["scrolltrigger"]).get("reason")})
                    s_listed.append({"row": k, "reason": "%s: %s" % (la["codes"][0], "library not loadable from the evidence store"), "code": la["codes"][0]})
            if not la["codes"]:
                rr = {}
                for k in sorted(srows):
                    r = dict(srows[k])
                    if r["ord"] not in ordinal.values():
                        s_listed.append({"row": k, "reason": "UNSUPPORTED_NATIVE: target not expressible"})
                        continue
                    r["_n"] = r["ord"]
                    rr[k] = r
                    s_emitted.append(k)
                    if (r.get("lag") or {}).get("lag_ms"):
                        lag_not_reproduced.append({"row": k, "lag_ms": r["lag"]["lag_ms"], "spread_ms": r["lag"].get("spread_ms")})
                (out / "js" / "vendor").mkdir(parents=True, exist_ok=True)
                vendor = {}
                for key, nm in (("gsap", "gsap.min.js"), ("scrolltrigger", "ScrollTrigger.min.js")):
                    src = run.dir / dna["evidence"][la[key]["evidence_id"]]["path"]
                    (out / "js" / "vendor" / nm).write_bytes(src.read_bytes())
                    vendor["js/vendor/" + nm] = hashlib.sha256(src.read_bytes()).hexdigest()
                (out / "js").mkdir(parents=True, exist_ok=True)
                (out / "js" / "gsap-motion.js").write_text(_gsap_js(rr, sorted(rr)), encoding="utf-8")
                scripts[:0] = ["js/vendor/gsap.min.js", "js/vendor/ScrollTrigger.min.js"]
                scripts.append("js/gsap-motion.js")
                options["_vendor"] = vendor
    report = {"engine": engine, "rows_in": len(rows) + len(srows), "rows_emitted": len(emitted) + len(s_emitted), "emitted": emitted,
              "emitted_scroll": s_emitted, "listed": listed + s_listed, "scripts": scripts, "styles": styles,
              "scroll_subscription": False, "scroll_rows_in": len(srows), "scroll_rows_emitted": len(s_emitted),
              "scroll_rows_listed": len(s_listed), "unsupported_native": [x["row"] for x in s_listed if x["reason"].startswith("UNSUPPORTED_NATIVE")],
              "lag_not_reproduced": lag_not_reproduced, "step_rows": sorted(options.get("scroll_step_rows") or []),
              "asset_blocked": asset_blocked}
    if options.get("_vendor"):
        report["vendor_files_sha256"] = options["_vendor"]
        report["vendor_licence_note"] = "gsap and ScrollTrigger are the fixture's own library files copied from the evidence store; their licence is that of GreenSock and belongs to the replicated original"
    if engine == "gsap":
        report["gsap_note"] = "the vendor library registers its own scroll handling; that belongs to the replicated original, not to generated code"
    if engine == "native" and srows:
        report["lag_note"] = "scrub lag cannot be expressed by a CSS scroll timeline and is not reproduced in this rebuild"
    return report
