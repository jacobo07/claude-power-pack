"""Rebuild a website from an acquired run into the config-driven template pattern.

Output (the same shape as the golden-path-1 template): content/site.js (window.SITE: tokens, head, the node tree with all
text/links/images), css/main.css (generated: one class per distinct computed-style signature, min-width overrides per captured
viewport), js/render.js (builds the DOM from window.SITE), index.html (a shell with no content), assets/ (fonts, images).

Rights gate (Owner decision D-UWRE-FILLER, 2026-12-01): reference text, photos and fonts are copied ONLY when the DNA's
allowed_use is owned, licensed or authorised_clone. Otherwise every text run becomes a block of the same character length made
of the full-block character (whitespace kept so wrapping is preserved), every image becomes a neutral box of the same size
labelled "image withheld for rights", fonts are not shipped, and each withheld item is counted and recorded in the report and
the DNA as "text withheld for rights" / "image withheld for rights". No fake-language filler is ever used. Such a result is
geometry-only and the report says so; it is never a finished site.
Phase 3 scope: structure, geometry, colour, type, assets. Motion is not rebuilt (Phase 5); behaviour is not rebuilt.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import store

OWNED_LIKE = ("owned", "licensed", "authorised_clone")
BLOCK = "█"
WITHHELD_TEXT = "text withheld for rights"
WITHHELD_IMAGE = "image withheld for rights"
INHERITED = {"color", "font-family", "font-size", "font-weight", "font-style", "line-height", "letter-spacing", "word-spacing",
             "text-transform", "text-align", "text-indent", "white-space", "visibility", "cursor", "list-style-type",
             "text-shadow", "pointer-events"}
INITIAL = {
    "position": "static", "top": "auto", "right": "auto", "bottom": "auto", "left": "auto", "z-index": "auto", "float": "none",
    "clear": "none", "box-sizing": "content-box", "min-width": "auto", "min-height": "auto", "max-width": "none", "max-height": "none",
    "margin-top": "0px", "margin-right": "0px", "margin-bottom": "0px", "margin-left": "0px",
    "padding-top": "0px", "padding-right": "0px", "padding-bottom": "0px", "padding-left": "0px",
    "border-top-width": "0px", "border-right-width": "0px", "border-bottom-width": "0px", "border-left-width": "0px",
    "border-top-style": "none", "border-right-style": "none", "border-bottom-style": "none", "border-left-style": "none",
    "border-top-left-radius": "0px", "border-top-right-radius": "0px", "border-bottom-right-radius": "0px", "border-bottom-left-radius": "0px",
    "background-color": "rgba(0, 0, 0, 0)", "background-image": "none", "background-size": "auto", "background-position": "0% 0%",
    "background-repeat": "repeat", "text-decoration-line": "none", "vertical-align": "baseline", "opacity": "1", "transform": "none",
    "clip-path": "none", "filter": "none", "backdrop-filter": "none", "mix-blend-mode": "normal", "box-shadow": "none",
    "overflow-x": "visible", "overflow-y": "visible", "object-fit": "fill", "object-position": "50% 50%", "aspect-ratio": "auto",
    "flex-direction": "row", "flex-wrap": "nowrap", "flex-grow": "0", "flex-shrink": "1", "flex-basis": "auto", "justify-content": "normal",
    "align-items": "normal", "align-self": "auto", "justify-self": "auto", "order": "0", "row-gap": "normal", "column-gap": "normal",
    "grid-template-columns": "none", "grid-template-rows": "none", "grid-column-start": "auto", "grid-column-end": "auto",
    "grid-row-start": "auto", "grid-row-end": "auto", "text-overflow": "clip", "will-change": "auto", "writing-mode": "horizontal-tb",
    "outline-style": "none", "outline-width": "0px", "width": "auto", "height": "auto",
}
POSITIONED = {"top", "right", "bottom", "left"}
SKIP_PROPS = {"outline-color", "transform-origin"}


class RebuildRefused(Exception):
    pass


def _load(run, evidence, eid):
    return json.loads((run.dir / evidence[eid]["path"]).read_text(encoding="utf-8"))


def _flat(node, parent=None, out=None):
    out = [] if out is None else out
    node["_parent"] = parent
    out.append(node)
    for k in node["kids"]:
        if isinstance(k, dict):
            _flat(k, node, out)
    return out


def _decl(node):
    """Properties this node needs given `all: unset` as the base rule (inherited props inherit, the rest start initial)."""
    par = node["_parent"]["styles"] if node["_parent"] else None
    st, out = node["styles"], {}
    pos = st.get("position", "static")
    for p, v in st.items():
        if v in (None, "") or p in SKIP_PROPS:
            continue
        if p in POSITIONED and pos == "static":
            continue
        if p == "width" and node.get("autoW"):
            continue
        if p == "height" and node.get("autoH"):
            continue
        if p in INHERITED:
            if par is None or par.get(p) != v:
                out[p] = v
        elif p == "display" or INITIAL.get(p) != v:
            out[p] = v
    return out


def _sig(d):
    return json.dumps(sorted(d.items()))


def _block(sel, d):
    return "%s{%s}" % (sel, ";".join("%s:%s" % (k, v) for k, v in sorted(d.items())))


def mask(text):
    """Same character length, whitespace kept so line breaks stay where they were, every other character a full block."""
    return "".join(c if c.isspace() else BLOCK for c in text)


def withhold_urls(d):
    """Rights gate for CSS (review 2026-12-03): any declaration whose value loads a resource through url(...), e.g.
    background-image, mask-image, list-style-image, border-image-source or cursor, would make a geometry-only rebuild paint
    the reference's own image straight from its server. Replace each with its no-resource value; return the names replaced."""
    gone = sorted(p for p, v in d.items() if isinstance(v, str) and "url(" in v.lower())
    for p in gone:
        d[p] = "auto" if p == "cursor" else "none"
    return gone


def _clean_svg(svg):
    svg = re.sub(r"<script.*?</script>", "", svg, flags=re.S | re.I)
    return re.sub(r"\son\w+\s*=\s*(\"[^\"]*\"|'[^']*')", "", svg)


def rebuild(run, out_dir, motion_engine="native", motion_easing_override=None, motion_options=None) -> dict:
    dna = run.load_dna()
    ev = dna["evidence"]
    allowed = dna["source"]["rights"].get("allowed_use", {}).get("value")
    ship = allowed in OWNED_LIKE
    widths = sorted(int(k.split("_")[-1]) for k in ev if k.startswith("e_dom_"))
    if not widths:
        raise RebuildRefused("run has no DOM evidence; acquire first")
    doms = {w: _load(run, ev, "e_dom_%d" % w) for w in widths}
    flats = {w: _flat(doms[w]["tree"]) for w in widths}
    base_w = widths[0]
    base = flats[base_w]
    tags = [n["tag"] for n in base]
    aligned = [w for w in widths if [n["tag"] for n in flats[w]] == tags]
    unaligned = [w for w in widths if w not in aligned]

    out = Path(out_dir)
    for sub in ("css", "content", "js", "assets"):
        (out / sub).mkdir(parents=True, exist_ok=True)

    tok = {k: f["value"] for k, f in dna["tokens"].items()
           if isinstance(f, dict) and f.get("status") == "observed" and isinstance(f.get("value"), str) and f["value"].startswith("rgb")}
    by_value = {}
    for k in sorted(tok):
        by_value.setdefault(tok[k], k)

    net = _load(run, ev, "e_net")
    url_to_rel, copied = {}, 0
    for row in net:
        eid = row.get("evidence_id")
        if not eid or not ship:
            continue
        ext = (re.search(r"\.([A-Za-z0-9]{2,5})(?:\?|$)", row["url"]) or [None, "bin"])[1].lower()
        rel = "assets/%s.%s" % (row["sha256"][:16], ext)
        (out / rel).write_bytes((run.dir / ev[eid]["path"]).read_bytes())
        url_to_rel[row["url"]] = rel
        copied += 1

    withheld = []  # {"kind": WITHHELD_TEXT|WITHHELD_IMAGE, "node": index, "chars": n | "box": [w,h]}
    seen_css_img = set()  # (node, where): a withheld CSS image is counted once, not once per width

    def css_rights(i, where, d, n):
        if not ship:
            gone = withhold_urls(d)
            if gone and (i, where) not in seen_css_img:
                seen_css_img.add((i, where))
                r = n.get("rect") or [0, 0, 0, 0]
                withheld.append({"kind": WITHHELD_IMAGE, "node": i, "box": [round(r[2]), round(r[3])],
                                 "what": "css %s%s" % (",".join(gone), where)})
        return d

    classes, class_of, rules = {}, [], []
    for i, n in enumerate(base):
        d = css_rights(i, "", _decl(n), n)
        s = _sig(d)
        if s not in classes:
            classes[s] = "s%d" % len(classes)
            rules.append(_block("." + classes[s], d))
        class_of.append([classes[s]])
    decl = {w: [css_rights(i, "", _decl(n), n) for i, n in enumerate(flats[w])] for w in aligned}
    media = {}
    for j, w in enumerate(aligned[1:], 1):
        ocl = {}
        for i in range(len(base)):
            now, prev = decl[w][i], decl[aligned[j - 1]][i]
            diff = {p: v for p, v in now.items() if prev.get(p) != v}
            for p in prev:
                if p not in now:
                    diff[p] = "inherit" if p in INHERITED else INITIAL.get(p, "initial")
            if not diff:
                continue
            s = _sig(diff)
            if s not in ocl:
                ocl[s] = "o%d_%d" % (w, len(ocl))
                media.setdefault(w, []).append(_block("." + ocl[s], diff))
            class_of[i].append(ocl[s])

    pseudo = []
    seen_masked = set()  # (node, which): a withheld pseudo text is counted once per node and pseudo-element, not once per width

    def pdecl(i, which, ps):
        """Declarations of one captured pseudo-element; its text is masked (D-UWRE-FILLER) at every width when rights do not allow it."""
        d = {k: v for k, v in ps["styles"].items() if v not in (None, "") and k not in SKIP_PROPS and (k == "display" or INITIAL.get(k) != v)}
        css_rights(i, "::" + which, d, base[i])
        if ship:
            d["content"] = ps["content"]
        else:
            raw = ps["content"].strip("\"'")
            d["content"] = '"%s"' % mask(raw) if raw else '""'
            if raw and (i, which) not in seen_masked:
                seen_masked.add((i, which))
                withheld.append({"kind": WITHHELD_TEXT, "node": i, "where": "::" + which, "chars": len(raw)})
        return d

    pseudo_now = {}  # (node, which) -> declaration set at the previous aligned width (None = pseudo absent)
    for i, n in enumerate(base):
        for which in ("before", "after"):
            ps = n.get(which)
            if ps:
                d = pdecl(i, which, ps)
                pseudo_now[(i, which)] = d
                pseudo.append(_block(".p%d::%s" % (i, which), d))
                if "p%d" % i not in class_of[i]:
                    class_of[i].append("p%d" % i)
            else:
                pseudo_now[(i, which)] = None
    # Per-viewport pseudo-element overrides: the same aligned-width diff that element rules receive. Without this the base-width
    # (375 px) geometry of every pseudo-element, e.g. a px height or bottom, leaks to every wider viewport.
    pseudo_media = {}
    for w in aligned[1:]:
        pcl = {}
        for i, n in enumerate(base):
            for which in ("before", "after"):
                ps = flats[w][i].get(which)
                prev = pseudo_now[(i, which)]
                now = pdecl(i, which, ps) if ps else None
                if now is None and prev is None:
                    continue
                if now is None:
                    diff = {"content": "none"}
                elif prev is None:
                    diff = dict(now)
                else:
                    diff = {p: v for p, v in now.items() if prev.get(p) != v}
                    for p in prev:
                        if p not in now:
                            diff[p] = "inherit" if p in INHERITED else INITIAL.get(p, "initial")
                pseudo_now[(i, which)] = now
                if not diff:
                    continue
                sg = which + _sig(diff)
                if sg not in pcl:
                    pcl[sg] = "q%s%d_%d" % (which[0], w, len(pcl))
                    pseudo_media.setdefault(w, []).append(_block(".%s::%s" % (pcl[sg], which), diff))
                class_of[i].append(pcl[sg])

    fonts = _load(run, ev, "e_fonts")
    font_css = []
    for face in fonts["faces"]:
        rel = next((url_to_rel[u] for u in face.get("urls", []) if u in url_to_rel), None)
        if rel:
            font_css.append("@font-face{font-family:%s;font-weight:%s;font-style:%s;font-display:swap;src:url(../%s)}"
                            % (face["family"], face["weight"] or "400", face["style"] or "normal", rel))

    css = "\n".join(font_css) + "\nbody,body *,body *::before,body *::after{all:unset}\nbody script,body style,body link,body template{display:none}\n"
    css += "img[data-withheld]{background-color:#cfcfcf;outline:1px dashed #6b6b6b;outline-offset:-1px}\n"
    css += "\n".join(rules) + "\n" + "\n".join(pseudo) + "\n"
    for w in sorted(set(media) | set(pseudo_media)):
        css += "@media (min-width:%dpx){\n%s\n}\n" % (w, "\n".join(media.get(w, []) + pseudo_media.get(w, [])))
    for val, name in by_value.items():
        css = css.replace(val, "var(--%s)" % name.replace("_", "-"))

    counter = iter(range(len(base)))

    def cfg_of(n):
        i = next(counter)
        c = {"t": n["tag"], "c": " ".join(class_of[i])}
        a = {k: v for k, v in n["attrs"].items() if k in ("href", "alt", "aria-label", "role", "type", "name", "placeholder", "target", "rel", "title", "for", "value")}
        if "href" in a and (not ship or a["href"].startswith(("http://127.0.0.1", "http://localhost"))):
            a["href"] = "#"
        if not ship:
            for k in ("aria-label", "title", "placeholder", "value"):
                if k in a:
                    withheld.append({"kind": WITHHELD_TEXT, "node": i, "where": "attr:" + k, "chars": len(a[k])})
                    a[k] = mask(a[k])
            a.pop("alt", None)
        if n["tag"] == "img":
            if ship:
                a["src"] = url_to_rel.get(n["attrs"].get("src", ""), "")
            else:
                a["data-withheld"] = WITHHELD_IMAGE
                a["alt"] = WITHHELD_IMAGE
                a["title"] = WITHHELD_IMAGE
                withheld.append({"kind": WITHHELD_IMAGE, "node": i, "box": [round(n["rect"][2]), round(n["rect"][3])]})
        if a:
            c["a"] = a
        if n.get("svg"):
            if ship:
                c["svg"] = _clean_svg(n["svg"])
            else:
                c["svg"] = ""
                withheld.append({"kind": WITHHELD_IMAGE, "node": i, "box": [round(n["rect"][2]), round(n["rect"][3])], "what": "inline svg"})
            return c
        kids = []
        for k in n["kids"]:
            if isinstance(k, dict):
                kids.append(cfg_of(k))
            elif ship or not k.strip():
                kids.append(k)
            else:
                withheld.append({"kind": WITHHELD_TEXT, "node": i, "where": "text", "chars": len(k)})
                kids.append(mask(k))
        if kids:
            c["k"] = kids
        return c

    head = doms[base_w]["head"]
    html_bg = by_value.get(head["htmlBg"])
    tree_cfg = cfg_of(doms[base_w]["tree"])
    n_text = sum(1 for w in withheld if w["kind"] == WITHHELD_TEXT)
    n_img = sum(1 for w in withheld if w["kind"] == WITHHELD_IMAGE)
    cfg = {"rights": {"allowed_use": allowed, "reference_content_shipped": ship,
                      "geometry_only": not ship, "withheld_text_runs": n_text, "withheld_images": n_img},
           "head": {"title": head["title"] if ship else BLOCK * 8, "lang": head["lang"] or "en"},
           "tokens": {k.replace("_", "-"): v for k, v in tok.items()},
           "htmlBackground": ("var(--%s)" % html_bg.replace("_", "-")) if html_bg else head["htmlBg"],
           "tree": tree_cfg}
    (out / "content" / "site.js").write_text("/* Generated by uwre.rebuild from run %s. Edit tokens and text here. */\nwindow.SITE = %s;\n"
                                             % (run.id, json.dumps(cfg, ensure_ascii=False, indent=1)), encoding="utf-8")
    (out / "css" / "main.css").write_text(css, encoding="utf-8")
    (out / "js" / "render.js").write_text(RENDER_JS, encoding="utf-8")
    html = INDEX_HTML
    motion = None
    from . import motion_emit
    if motion_emit.has_motion(dna):  # only when some row has measured timing or a measured scroll easing: otherwise this output is byte-identical to a rebuild without motion
        motion = motion_emit.emit(run, out, dna, motion_engine, motion_easing_override, motion_options)
    if motion:
        html = html.replace('  <link rel="stylesheet" href="css/main.css">\n', '  <link rel="stylesheet" href="css/main.css">\n' + "".join(
            '  <link rel="stylesheet" href="%s">\n' % c for c in motion["styles"]))
        html = html.replace('  <script src="js/render.js"></script>\n', '  <script src="js/render.js"></script>\n' + "".join(
            '  <script src="%s" defer></script>\n' % j for j in motion["scripts"]))
    (out / "index.html").write_text(html, encoding="utf-8")
    report = {"out_dir": str(out), "allowed_use": allowed, "reference_content_shipped": ship,
              "geometry_only": not ship,
              "status": ("rebuilt with the reference's own content (rights allow it)" if ship else
                         "GEOMETRY-ONLY: reference text and images withheld for rights; this is not a finished site"),
              "withheld_text_runs": n_text, "withheld_images": n_img, "withheld_items": len(withheld),
              "nodes": len(base), "style_classes": len(classes), "media_widths": sorted(set(media) | set(pseudo_media)), "pseudo_overrides": sum(len(v) for v in pseudo_media.values()), "widths_unaligned": unaligned,
              "assets_copied": copied, "font_faces": len(font_css), "tokens": len(tok), "css_bytes": len(css.encode())}
    if motion:
        report["motion"] = motion
    (out / "rebuild-report.json").write_text(json.dumps({**report, "withheld": withheld}, indent=1, ensure_ascii=False), encoding="utf-8")
    # DNA record: every withheld item, labelled as the Owner decision requires
    dna["rebuild"] = {"status": report["status"], "withheld_text_runs": n_text, "withheld_images": n_img,
                      "withheld": [{**w, "label": w["kind"]} for w in withheld]}
    dna.setdefault("provenance", {}).setdefault("produced_by", []).append(
        {"stage": "rebuild", "tool": "uwre.rebuild", "version": "1", "at": store._now()})
    run.save_dna(dna)
    return report


INDEX_HTML = """<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title></title>
  <link rel="stylesheet" href="css/main.css">
</head>
<body>
  <script src="content/site.js"></script>
  <script src="js/render.js"></script>
</body>
</html>
"""

RENDER_JS = r"""/* Builds the page from window.SITE (content/site.js). No content lives in the HTML file. */
(function () {
  "use strict";
  var S = window.SITE;
  if (!S) { document.body.textContent = "content/site.js did not load."; return; }
  var root = document.documentElement;
  Object.keys(S.tokens || {}).forEach(function (k) { root.style.setProperty("--" + k, S.tokens[k]); });
  if (S.htmlBackground) root.style.background = S.htmlBackground;
  if (S.head.lang) root.lang = S.head.lang;
  document.title = S.head.title || "";
  function build(n) {
    var el;
    if (n.svg !== undefined) {
      if (n.svg) {
        var t = document.createElement("template"); t.innerHTML = n.svg.trim();
        el = t.content.firstChild;
      }
      if (!el) { el = document.createElementNS("http://www.w3.org/2000/svg", "svg"); el.setAttribute("data-withheld", "image withheld for rights"); }
      el.setAttribute("class", n.c); return el;
    }
    el = document.createElement(n.t);
    el.className = n.c;
    var a = n.a || {};
    Object.keys(a).forEach(function (k) { if (a[k] !== "") el.setAttribute(k, a[k]); });
    (n.k || []).forEach(function (k) { el.appendChild(typeof k === "string" ? document.createTextNode(k) : build(k)); });
    return el;
  }
  var tree = S.tree;
  document.body.className = tree.c;
  (tree.k || []).forEach(function (k) { document.body.appendChild(typeof k === "string" ? document.createTextNode(k) : build(k)); });
})();
"""
