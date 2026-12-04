"""Single-component mode (UWRE-11): one element of an acquired run -> a self-contained, scoped fragment.
Reads the run's DOM evidence (never the network), reuses rebuild's masking and declaration helpers (one implementation), and writes
component/{fragment.html, component.css, component.json}. Every selector is prefixed with a per-component class, so the CSS cannot
leak into a host page. D-UWRE-FILLER applies: when rights do not allow the reference text, every text run becomes same-length U+2588
and images become labelled neutral boxes; the result is then geometry-only. States one capture cannot show are listed unknown."""
import hashlib
import html as H
import json
import re
from pathlib import Path

from . import judge as J, rebuild as RB

VOID = {"img", "br", "hr", "input", "meta", "link", "source", "wbr"}
STATE_PROPS = ("color", "background-color", "border-top-color", "box-shadow", "opacity", "text-decoration-line", "transform", "outline-style", "outline-color")
UNKNOWN_STATES = ["hover", "focus", "focus-visible", "active", "disabled", "dark colour scheme", "reduced motion"]


class ComponentRefused(Exception):
    pass


def match(root, selector):
    """Selectors the DOM evidence can answer: tag, #id, tag#id, each with an optional :nth(k) (0-based, document order).
    Classes are not captured by acquire, so a class selector is refused rather than guessed."""
    m = re.fullmatch(r"([a-z][a-z0-9]*)?(?:#([\w-]+))?(?::nth\((\d+)\))?", selector.strip())
    if not m or not (m.group(1) or m.group(2)):
        raise ComponentRefused("selector %r not answerable from DOM evidence (use tag, #id, tag#id, optional :nth(k); classes are not captured)" % selector)
    tag, ident, nth = m.group(1), m.group(2), int(m.group(3) or 0)
    hits = [n for n in RB._flat(root) if (not tag or n["tag"] == tag) and (not ident or n["attrs"].get("id") == ident)]
    if nth >= len(hits):
        raise ComponentRefused("selector %r matched %d element(s); :nth(%d) does not exist" % (selector, len(hits), nth))
    return hits[nth], len(hits)


def _subtree(node):
    out, stack = [], [node]
    while stack:
        n = stack.pop(0)
        out.append(n)
        stack = [k for k in n["kids"] if isinstance(k, dict)] + stack
    return out


def _index_path(root, node):
    flat = RB._flat(root)
    return next(i for i, n in enumerate(flat) if n is node)


def extract(run, selector, out_dir):
    dna = run.load_dna()
    ev = dna["evidence"]
    allowed = dna["source"]["rights"].get("allowed_use", {}).get("value")
    ship = allowed in RB.OWNED_LIKE
    widths = sorted(int(k.split("_")[-1]) for k in ev if k.startswith("e_dom_"))
    if not widths:
        raise ComponentRefused("run has no DOM evidence; acquire first")
    doms = {w: RB._load(run, ev, "e_dom_%d" % w) for w in widths}
    base_w = widths[0]
    node0, nhits = match(doms[base_w]["tree"], selector)
    ordinal = RB._flat(doms[base_w]["tree"]).index(node0)
    # the same element at every width: identical position in document order, accepted only while the subtree's tag sequence is identical
    per = {}
    for w in widths:
        flat = RB._flat(doms[w]["tree"])
        if ordinal < len(flat):
            per[w] = flat[ordinal]
    sub = {w: _subtree(n) for w, n in per.items()}
    tags0 = [n["tag"] for n in sub[base_w]]
    aligned = [w for w in widths if w in sub and [n["tag"] for n in sub[w]] == tags0]
    unaligned = [w for w in widths if w not in aligned]
    cid = "uwre-c-" + hashlib.sha256(("%s|%s|%s" % (run.id, selector, ordinal)).encode()).hexdigest()[:8]

    out = Path(out_dir) / "component"
    (out / "assets").mkdir(parents=True, exist_ok=True)
    net = RB._load(run, ev, "e_net")
    url_to_rel = {}
    if ship:
        for row in net:
            eid = row.get("evidence_id")
            if not eid:
                continue
            ext = (re.search(r"\.([A-Za-z0-9]{2,5})(?:\?|$)", row["url"]) or [None, "bin"])[1].lower()
            rel = "assets/%s.%s" % (row["sha256"][:16], ext)
            url_to_rel[row["url"]] = rel
    # inheritance is cut at the component root: its parent is detached so every inherited property it needs is declared
    for w in aligned:
        sub[w][0]["_parent"] = None
    withheld, seen_css_img = [], set()

    def css_rights(i, where, d, n):
        """CSS url(...) values are reference images too (review 2026-12-03); withheld when rights do not allow them."""
        if not ship:
            gone = RB.withhold_urls(d)
            if gone and (i, where) not in seen_css_img:
                seen_css_img.add((i, where))
                r = n.get("rect") or [0, 0, 0, 0]
                withheld.append({"kind": RB.WITHHELD_IMAGE, "node": i, "box": [round(r[2]), round(r[3])],
                                 "what": "css %s%s" % (",".join(gone), where)})
        return d

    decl = {w: [css_rights(i, "", RB._decl(n), n) for i, n in enumerate(sub[w])] for w in aligned}
    classes, rules, class_of = {}, [], []
    for i, d in enumerate(decl[base_w]):
        s = RB._sig(d)
        if s not in classes:
            classes[s] = "s%d" % len(classes)
            rules.append(RB._block(".%s .%s" % (cid, classes[s]), d))
        class_of.append([classes[s]])
    media = {}
    for j, w in enumerate(aligned[1:], 1):
        ocl = {}
        for i in range(len(tags0)):
            now, prev = decl[w][i], decl[aligned[j - 1]][i]
            diff = {p: v for p, v in now.items() if prev.get(p) != v}
            for p in prev:
                if p not in now:
                    diff[p] = "inherit" if p in RB.INHERITED else RB.INITIAL.get(p, "initial")
            if not diff:
                continue
            s = RB._sig(diff)
            if s not in ocl:
                ocl[s] = "o%d_%d" % (w, len(ocl))
                media.setdefault(w, []).append(RB._block(".%s .%s" % (cid, ocl[s]), diff))
            class_of[i].append(ocl[s])
    pseudo = []
    for i, n in enumerate(sub[base_w]):
        for which in ("before", "after"):
            ps = n.get(which)
            if not ps:
                continue
            d = {k: v for k, v in ps["styles"].items() if v not in (None, "") and k not in RB.SKIP_PROPS and (k == "display" or RB.INITIAL.get(k) != v)}
            css_rights(i, "::" + which, d, n)
            raw = ps["content"].strip("\"'")
            if ship:
                d["content"] = ps["content"]
            else:
                d["content"] = '"%s"' % RB.mask(raw) if raw else '""'
                if raw:
                    withheld.append({"kind": RB.WITHHELD_TEXT, "node": i, "where": "::" + which, "chars": len(raw)})
            pseudo.append(RB._block(".%s .p%d::%s" % (cid, i, which), d))
            class_of[i].append("p%d" % i)

    counter = iter(range(len(tags0)))

    def emit(n):
        i = next(counter)
        attrs = {k: v for k, v in n["attrs"].items() if k in ("href", "alt", "aria-label", "role", "type", "name", "placeholder", "target", "rel", "title", "for", "value")}
        if "href" in attrs:
            attrs["href"] = "#"
        if not ship:
            for k in ("aria-label", "title", "placeholder", "value"):
                if k in attrs:
                    withheld.append({"kind": RB.WITHHELD_TEXT, "node": i, "where": "attr:" + k, "chars": len(attrs[k])})
                    attrs[k] = RB.mask(attrs[k])
            attrs.pop("alt", None)
        if n["tag"] == "img":
            if ship:
                attrs["src"] = url_to_rel.get(n["attrs"].get("src", ""), "")
            else:
                attrs.update({"data-withheld": RB.WITHHELD_IMAGE, "alt": RB.WITHHELD_IMAGE, "title": RB.WITHHELD_IMAGE})
                withheld.append({"kind": RB.WITHHELD_IMAGE, "node": i, "box": [round(n["rect"][2]), round(n["rect"][3])]})
        if n.get("svg"):
            if ship:
                inner = RB._clean_svg(n["svg"])
            else:
                inner = ""
                withheld.append({"kind": RB.WITHHELD_IMAGE, "node": i, "box": [round(n["rect"][2]), round(n["rect"][3])], "what": "inline svg"})
            return '<%s class="%s">%s</%s>' % (n["tag"], " ".join(class_of[i]), inner, n["tag"])
        a = "".join(' %s="%s"' % (k, H.escape(str(v), quote=True)) for k, v in attrs.items())
        open_ = '<%s class="%s"%s>' % (n["tag"], " ".join(class_of[i]), a)
        if n["tag"] in VOID:
            for k in n["kids"]:
                if isinstance(k, dict):
                    emit(k)
            return open_
        inner = []
        for k in n["kids"]:
            if isinstance(k, dict):
                inner.append(emit(k))
            elif ship or not k.strip():
                inner.append(H.escape(k))
            else:
                withheld.append({"kind": RB.WITHHELD_TEXT, "node": i, "where": "text", "chars": len(k)})
                inner.append(H.escape(RB.mask(k)))
        return open_ + "".join(inner) + "</%s>" % n["tag"]

    body = emit(sub[base_w][0])
    frag = '<div class="%s">%s</div>\n' % (cid, body)
    css = ".%s,.%s *,.%s *::before,.%s *::after{all:unset}\n.%s{display:block}\n" % ((cid,) * 5)
    css += ".%s script,.%s style{display:none}\n.%s img[data-withheld]{background-color:#cfcfcf;outline:1px dashed #6b6b6b;outline-offset:-1px}\n" % ((cid,) * 3)
    css += "\n".join(rules) + "\n" + "\n".join(pseudo) + "\n"
    for w in sorted(media):
        css += "@media (min-width:%dpx){\n%s\n}\n" % (w, "\n".join(media[w]))
    if ship:
        for rel_url, rel in url_to_rel.items():
            if rel_url in frag or rel in frag:
                src = next(r for r in net if r["url"] == rel_url)
                (out / rel).write_bytes((run.dir / ev[src["evidence_id"]]["path"]).read_bytes())
    (out / "fragment.html").write_text(frag, encoding="utf-8")
    (out / "component.css").write_text(css, encoding="utf-8")
    n_text = sum(1 for x in withheld if x["kind"] == RB.WITHHELD_TEXT)
    n_img = sum(1 for x in withheld if x["kind"] == RB.WITHHELD_IMAGE)
    root_rect = {w: [round(v, 2) for v in per[w]["rect"]] for w in per}
    meta = {"component_class": cid, "run": run.id, "selector": selector, "selector_matches": nhits, "document_order_index": ordinal,
            "tag": node0["tag"], "nodes": len(tags0), "widths_aligned": aligned, "widths_unaligned": unaligned, "root_rect": root_rect,
            "rights": {"allowed_use": allowed, "reference_content_shipped": ship, "geometry_only": not ship,
                       "withheld_text_runs": n_text, "withheld_images": n_img},
            "withheld": withheld,
            "statement": ("component carries the reference's own text and images (rights: %s)" % allowed) if ship else
                         "GEOMETRY-ONLY: reference text withheld for rights as same-length U+2588 runs, images as labelled neutral boxes; not a finished component",
            "scoped": "every selector starts with .%s" % cid, "states": {"measured": {}, "unknown": list(UNKNOWN_STATES),
                                                                         "reason": "one DOM capture holds the rest state only"}}
    (out / "component.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    return meta


def measure_states(meta, url, css_selector, out_dir):
    """Hover and focus through a live browser against url (Playwright). Only properties that really changed are recorded;
    states a browser cannot reach for this element stay listed unknown. Needs the Playwright shim."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1280, "height": 900})
        pg.goto(url, wait_until="networkidle", timeout=45000)
        el = pg.query_selector(css_selector)
        if el is None:
            br.close()
            return meta
        read = "(e)=>{const s=getComputedStyle(e);return Object.fromEntries(%s.map(p=>[p,s.getPropertyValue(p)]))}" % json.dumps(list(STATE_PROPS))
        rest = el.evaluate(read)
        measured = {}
        el.scroll_into_view_if_needed()
        el.hover()
        pg.wait_for_timeout(600)
        h = el.evaluate(read)
        measured["hover"] = {p: [rest[p], h[p]] for p in STATE_PROPS if rest[p] != h[p]}
        pg.mouse.move(0, 0)
        pg.wait_for_timeout(300)
        try:
            el.focus()
            pg.wait_for_timeout(300)
            f = el.evaluate(read)
            measured["focus"] = {p: [rest[p], f[p]] for p in STATE_PROPS if rest[p] != f[p]}
        except Exception as ex:  # the focus state stays unmeasured and says why, never silently absent
            measured["focus_error"] = "%s: %s" % (type(ex).__name__, str(ex)[:200])
        br.close()
    meta["states"]["measured"] = measured
    meta["states"]["unknown"] = [s for s in UNKNOWN_STATES if s not in measured]
    (Path(out_dir) / "component" / "component.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    return meta


def render_and_score(run, meta, out_dir, work, blank_site):
    """Render the fragment at each aligned width, compare its boxes and pixels with the truth crop (frozen judge functions), next to a
    blank component of the same size. Boxes: every subtree node of the truth rect-matched within judge tolerance, in document order."""
    from playwright.sync_api import sync_playwright
    from PIL import Image
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    out = Path(out_dir) / "component"
    ev = run.load_dna()["evidence"]
    frag = (out / "fragment.html").read_text(encoding="utf-8")
    page = ('<!doctype html><html><head><meta charset="utf-8"><title></title><link rel="stylesheet" href="component.css">'
            '<style>html,body{margin:0;background:#fff}</style></head><body>%s</body></html>' % frag)
    prev = work / "page"
    if prev.exists():
        import shutil
        shutil.rmtree(prev)
    import shutil
    shutil.copytree(out, prev)
    (prev / "index.html").write_text(page, encoding="utf-8")
    results = {}
    srv, port = J.serve(prev)
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            for w in meta["widths_aligned"]:
                tdoc = RB._load(run, ev, "e_dom_%d" % w)
                flat = RB._flat(tdoc["tree"])
                tnode = flat[meta["document_order_index"]]
                rx, ry, rw, rh = tnode["rect"]
                truth_boxes = [(n["rect"][0] - rx, n["rect"][1] - ry, n["rect"][2], n["rect"][3]) for n in _subtree(tnode)]
                pg = br.new_page(viewport={"width": w, "height": 900})
                pg.goto("http://127.0.0.1:%d/index.html" % port, wait_until="networkidle")
                pg.wait_for_timeout(500)
                root = pg.query_selector(".%s > *" % meta["component_class"])
                got = pg.evaluate("""(sel)=>{const r=document.querySelector(sel);const b=r.getBoundingClientRect();
                    const out=[];const walk=e=>{const x=e.getBoundingClientRect();out.push([x.left-b.left,x.top-b.top,x.width,x.height]);for(const k of e.children)walk(k)};walk(r);
                    return {boxes:out,rect:[b.left,b.top,b.width,b.height]}}""", ".%s > *" % meta["component_class"])
                shot = work / ("cand-%d.png" % w)
                root.screenshot(path=str(shot))
                crop = work / ("truth-%d.png" % w)
                full = Image.open(run.dir / ev["e_shot_full_%d" % w]["path"]).convert("RGB")
                full.crop((int(round(rx)), int(round(ry)), int(round(rx + rw)), int(round(ry + rh)))).save(crop)
                blank_png = work / ("blank-%d.png" % w)
                Image.new("RGB", (int(round(rw)), int(round(rh))), (255, 255, 255)).save(blank_png)
                m = lambda a, b: all(abs(p - q) <= J.TOL for p, q in zip(a, b))
                # element boxes are only comparable when both sides expose the same number of boxes; text nodes are not boxes
                cand_boxes = got["boxes"]
                matched = sum(1 for t in truth_boxes if t[2] >= 1 and t[3] >= 1 and any(m(t, c) for c in cand_boxes))
                counted = sum(1 for t in truth_boxes if t[2] >= 1 and t[3] >= 1)
                blank_box = (0.0, 0.0, rw, rh)
                bmatched = sum(1 for t in truth_boxes if t[2] >= 1 and t[3] >= 1 and m(t, blank_box))
                cm, bm = J.pixel_mad(crop, shot), J.pixel_mad(crop, blank_png)
                results[str(w)] = {"truth_rect": [round(v, 2) for v in tnode["rect"]], "candidate_rect": [round(v, 2) for v in got["rect"]],
                                   "candidate": {"pixel_mad": cm, "tolerance_share": round(matched / counted, 4) if counted else None, "matched": matched, "counted": counted},
                                   "blank": {"pixel_mad": bm, "tolerance_share": round(bmatched / counted, 4) if counted else None, "matched": bmatched, "counted": counted},
                                   "beats_blank": bool(cm is not None and bm is not None and cm < bm and matched > bmatched)}
                pg.close()
            br.close()
    finally:
        srv.shutdown()
    return results
