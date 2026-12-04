"""Acquire a URL into a run: evidence files + a validated Web DNA. Needs playwright (via tools/uwre_pw_shim.py)."""
from __future__ import annotations

import collections
import json
import re
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from . import acquire as A
from . import dna as D
from . import provenance as PV
from . import store

TOOL = "uwre.acquire"
TOOL_V = "1"
OWNED_LIKE = ("owned", "licensed", "authorised_clone")


class RobotsRefusal(Exception):
    pass


def _now():
    return store._now()


def _put_json(run, obj, kind, tmpdir, name):
    p = Path(tmpdir) / name
    p.write_text(A.dumps(obj), encoding="utf-8")
    return run.put_asset(p, kind, TOOL, TOOL_V)


def _flatten(node, out=None):
    out = [] if out is None else out
    out.append(node)
    for k in node.get("kids", []):
        if isinstance(k, dict):
            _flatten(k, out)
    return out


def _usable_color(c):
    return bool(c) and c not in ("rgba(0, 0, 0, 0)", "transparent")


def fetch_gate(url: str, allowed_use: str | None) -> dict:
    """The one pre-fetch gate every live URL load goes through (acquire, component --url, motion --url): http(s) only,
    and robots.txt is obeyed unless the source is declared owned. Returns the robots record; raises on refusal."""
    if urlparse(url).scheme not in ("http", "https"):
        raise ValueError("UWRE fetches http(s) URLs only: %r" % url)
    if allowed_use is not None and allowed_use not in D.ALLOWED_USE:
        raise ValueError("allowed_use must be one of %s" % (D.ALLOWED_USE,))
    robots = A.robots_record(url)
    if not robots["allowed"] and allowed_use != "owned":
        raise RobotsRefusal("robots.txt verdict %s for %s and the source is not declared owned: refusing to fetch"
                            % (robots["verdict"], url))
    return robots


def acquire(url: str, run, allowed_use: str | None = None, authority_note: str = "", viewports=A.VIEWPORTS,
            settle_ms: int = A.SETTLE_MS) -> dict:
    """Run the whole acquisition for one URL. Returns a JSON-able summary (also the stage output)."""
    robots = fetch_gate(url, allowed_use)
    from playwright.sync_api import sync_playwright  # lazy: the module imports on hosts without playwright

    tmp = Path(tempfile.mkdtemp(prefix="uwre-acq-"))
    caps, shots, probe, collected = {}, {}, None, {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            for w in viewports:
                cap, top, full, pr = A.capture_viewport(browser, url, w, tmp / "shots", collected, settle_ms,
                                                        on_redirect=lambda final: fetch_gate(final, allowed_use))
                caps[w], shots[w] = cap, (top, full)
                probe = pr or probe
        finally:
            browser.close()
    ev = {}

    def add(eid, rec, **extra):
        ev[eid] = {k: rec[k] for k in ("kind", "path", "sha256", "captured_at", "tool", "tool_version")}
        ev[eid].update(extra)

    add("e_robots", _put_json(run, robots, "network", tmp, "robots.json"))
    base = caps[viewports[-1]]
    terms = A.terms_candidates(base["links"], url)
    add("e_terms", _put_json(run, {"candidates": terms, "scanned_links": len(base["links"])}, "measurement", tmp, "terms.json"))
    auth = {"allowed_use": allowed_use, "declared_by": "uwre-acquire caller", "note": authority_note}
    add("e_auth", _put_json(run, auth, "file", tmp, "authorisation.json"))
    for w in viewports:
        rec = _put_json(run, caps[w], "dom", tmp, "dom-%d.json" % w)
        add("e_dom_%d" % w, rec)
        add("e_cs_%d" % w, {**rec, "kind": "computed_style"})
        add("e_shot_top_%d" % w, run.put_asset(shots[w][0], "screenshot", TOOL, TOOL_V))
        add("e_shot_full_%d" % w, run.put_asset(shots[w][1], "screenshot", TOOL, TOOL_V))
    # network: list (no bodies) + each binary asset kept content-addressed
    net, assets = [], []
    css_text = []
    self_declared = {}
    for i, (u, r) in enumerate(sorted(collected.items())):
        body = r.pop("body", None)
        row = {"url": u, "type": r["type"], "content_type": r["content_type"], "status": r["status"], "bytes": len(body) if body is not None else None}
        if body is not None:
            row["sha256"] = A.sha_bytes(body)
            if r["type"] == "image":
                self_declared[u] = PV.image_rights(body)
            if r["type"] in ("image", "font", "media"):
                p = tmp / ("asset-%d.bin" % i)
                p.write_bytes(body)
                eid = "e_asset_%d" % len(assets)
                add(eid, run.put_asset(p, "file", TOOL, TOOL_V), url=u)
                row["evidence_id"] = eid
                assets.append((eid, row))
            elif r["type"] == "stylesheet":
                css_text.append(body.decode("utf-8", "replace"))
        net.append(row)
    add("e_net", _put_json(run, net, "network", tmp, "network.json"))
    add("e_motion", _put_json(run, probe or {}, "measurement", tmp, "scroll-probe.json"))
    # fonts the page faces resolve to
    faces = []
    for f in base["faces"]:
        faces.append({**f, "urls": A.parse_font_src(f["src"], f["base"])})
    add("e_fonts", _put_json(run, {"faces": faces, "loaded": base["used"]}, "measurement", tmp, "fonts.json"))
    # rights evidence beyond robots.txt (idea: Mohammad Jahid Hasan): asset origins, self-declared image rights,
    # terms-page clauses. Evidence and warnings only: rights_ok() and the geometry-only rule are unchanged.
    fetched = [{"url": row["url"], "type": row["type"], "rights": self_declared.get(row["url"], {})}
               for row in net if row["type"] in ("image", "font", "media")]
    terms_pages = PV.read_terms(terms, lambda u: fetch_gate(u, allowed_use), A.fetch_text)
    ownership = PV.report(url, allowed_use, fetched, terms_pages)
    add("e_provenance", _put_json(run, ownership, "measurement", tmp, "provenance.json"))

    rights = _rights(url, robots, terms, base, allowed_use)
    prov = [{"stage": "acquire", "tool": TOOL, "version": TOOL_V, "at": _now()}]
    d = D.new_dna(run.id, {"kind": "url", "ref": url, "rights": rights}, prov)
    d["evidence"] = ev
    _facts(d, url, viewports, caps, assets, faces, base, probe or {}, css_text)
    v = D.validate(d)
    if not v["ok"]:
        raise RuntimeError("acquired DNA failed its own validator: %s" % (v["errors"][:5],))
    run.save_dna(d)
    return {"evidence": len(ev), "facts": v["fact_total"], "warnings": len(v["warnings"]), "assets": len(assets),
            "viewports": list(viewports), "robots": robots["verdict"], "allowed_use": allowed_use or "not_checked",
            "page_heights": {str(w): caps[w]["head"]["scrollH"] for w in viewports},
            "page_errors": {str(w): caps[w]["errors"] for w in viewports if caps[w]["errors"]},
            "asset_origins": ownership["origins"], "ownership_warnings": ownership["warnings"],
            "ownership_notes": ownership["notes"]}


def _rights(url, robots, terms, base, allowed_use):
    t = _now()
    r = {
        "robots": {"status": "checked", "value": robots["verdict"], "checked_at": t, "evidence": [D.ev("e_robots", robots["url"])]},
        "terms_ref": ({"status": "checked", "value": ",".join(terms), "checked_at": t, "evidence": [D.ev("e_terms", "page links")]}
                      if terms else {"status": "checked", "value": "no-terms-link-found-in-page-links", "checked_at": t,
                                     "evidence": [D.ev("e_terms", "page links")]}),
        "licence_observed": ({"status": "checked", "value": base["head"]["license_meta"], "checked_at": t,
                              "evidence": [D.ev("e_dom_%d" % base["viewport"][0], "meta license")]}
                             if base["head"].get("license_meta") else {"status": "not_checked", "value": None}),
        "allowed_use": ({"status": "checked", "value": allowed_use, "checked_at": t, "evidence": [D.ev("e_auth", "caller declaration")]}
                        if allowed_use else {"status": "not_checked", "value": None}),
    }
    return r


def _facts(d, url, viewports, caps, assets, faces, base, probe, css_text):
    w = viewports[-1]
    tree = base["tree"]
    nodes = _flatten(tree)
    e_cs = "e_cs_%d" % w
    # tokens: backgrounds by painted area, text colours by text length
    area, tlen = collections.Counter(), collections.Counter()
    for n in nodes:
        st = n.get("styles", {})
        if _usable_color(st.get("background-color")):
            area[st["background-color"]] += int(n["rect"][2] * n["rect"][3])
        txt = sum(len(k.strip()) for k in n.get("kids", []) if isinstance(k, str))
        if txt and st.get("color"):
            tlen[st["color"]] += txt
    d["tokens"]["page_background"] = D.observed(base["head"]["bodyBg"] if _usable_color(base["head"]["bodyBg"]) else base["head"]["htmlBg"] or "rgb(255, 255, 255)", 0.95,
                                                [D.ev(e_cs, "body background-color")])
    for i, (c, a) in enumerate(area.most_common(8)):
        d["tokens"]["background_%d" % (i + 1)] = D.observed(c, 0.95, [D.ev(e_cs, "background-color over %d px2 of painted boxes" % a)])
    for i, (c, a) in enumerate(tlen.most_common(6)):
        d["tokens"]["text_color_%d" % (i + 1)] = D.observed(c, 0.95, [D.ev(e_cs, "color over %d characters of text" % a)])
    d["coverage"]["tokens"] = {"state": "covered", "reason": "colours by painted area and text length at %d px" % w}
    # typography
    first = {}
    for n in nodes:
        if n["tag"] in ("h1", "h2", "h3", "p", "a", "li", "button") and any(isinstance(k, str) and k.strip() for k in n["kids"]):
            first.setdefault(n["tag"], n)
    for tag, n in first.items():
        st = n["styles"]
        d["typography"][tag] = {k: D.observed(st[p], 0.95, [D.ev(e_cs, "<%s> %s" % (tag, p))])
                                for k, p in (("font_family", "font-family"), ("font_size", "font-size"), ("font_weight", "font-weight"),
                                             ("line_height", "line-height"), ("letter_spacing", "letter-spacing"), ("text_transform", "text-transform"))
                                if st.get(p) not in (None, "")}
    loaded = sorted({"%s|%s|%s" % (u["family"].strip("\"'"), u["weight"], u["style"]) for u in base["used"]})
    if loaded:
        d["typography"]["fonts_loaded"] = D.observed(loaded, 0.95, [D.ev("e_fonts", "document.fonts status=loaded")])
    d["coverage"]["typography"] = {"state": "covered" if first else "not_attempted", "reason": "first text node of each tag at %d px; loaded faces from document.fonts" % w}
    if not first:
        d["coverage"]["typography"] = {"state": "not_attempted", "reason": "no text nodes found"}
    # layout
    main = next((n for n in nodes if n["tag"] == "main"), tree)
    secs = [k for k in main["kids"] if isinstance(k, dict)]
    for i, s in enumerate(secs[:40]):
        d["layout"]["section_%d" % i] = {
            "tag": D.observed(s["tag"], 0.95, [D.ev("e_dom_%d" % w, "body>main child %d" % i)]),
            "top_px": D.observed(round(s["rect"][1]), 0.95, [D.ev("e_dom_%d" % w, "rect.y")]),
            "height_px": D.observed(round(s["rect"][3]), 0.95, [D.ev("e_dom_%d" % w, "rect.height")]),
            "display": D.observed(s["styles"].get("display") or "block", 0.95, [D.ev(e_cs, "display")])}
    d["layout"]["page"] = {"dom_nodes": D.observed(len(nodes), 0.95, [D.ev("e_dom_%d" % w, "node count")])}
    for vw in viewports:
        d["layout"]["page"]["height_at_%d" % vw] = D.observed(caps[vw]["head"]["scrollH"], 0.95, [D.ev("e_dom_%d" % vw, "scrollHeight")])
    d["coverage"]["layout"] = {"state": "covered" if secs else "partial", "reason": "top-level sections of main and page heights at every captured width; full tree is in the dom evidence"}
    # assets
    for i, (eid, row) in enumerate(assets):
        d["assets"]["a%d" % i] = {
            "url": D.observed(row["url"], 0.99, [D.ev("e_net", "response url")]),
            "type": D.observed(row["type"], 0.99, [D.ev("e_net", "resource_type")]),
            "bytes": D.observed(row["bytes"], 0.99, [D.ev(eid, "body length")]) if row["bytes"] else D.unknown("zero-length body"),
            "evidence_id": D.observed(eid, 0.99, [D.ev("e_net", "evidence_id")])}
    d["coverage"]["assets"] = ({"state": "covered", "reason": "images, fonts and media the page fetched; CSS is read for breakpoints only"} if assets
                          else {"state": "not_attempted", "reason": "capture ran and the page fetched no image, font or media file; absence is the measurement, no asset fact exists"})
    # breakpoints: capture widths (measured) and authored media-query widths (read from the served CSS)
    for i, vw in enumerate(viewports):
        nxt = viewports[i + 1] - 1 if i + 1 < len(viewports) else None
        d["breakpoints"]["capture_%d" % vw] = {
            "min_px": D.observed(vw, 0.99, [D.ev("e_shot_top_%d" % vw, "viewport width")]),
            "max_px": D.observed(nxt, 0.99, [D.ev("e_shot_top_%d" % vw, "next capture width - 1")]) if nxt else D.unknown("last capture width is open-ended")}
    mins = sorted({int(m) for css in css_text for m in re.findall(r"min-width:\s*(\d+)px", css)})
    maxs = sorted({int(m) for css in css_text for m in re.findall(r"max-width:\s*(\d+)px", css)})
    for m in mins:
        d["breakpoints"]["authored_min_%d" % m] = {"min_px": D.observed(m, 0.9, [D.ev("e_net", "stylesheet @media min-width")]), "max_px": D.unknown("only the lower bound is stated by this rule")}
    for m in maxs:
        d["breakpoints"]["authored_max_%d" % m] = {"min_px": D.unknown("only the upper bound is stated by this rule"), "max_px": D.observed(m, 0.9, [D.ev("e_net", "stylesheet @media max-width")])}
    d["coverage"]["breakpoints"] = {"state": "covered", "reason": "capture widths %s plus media-query widths found in stylesheets (min %s, max %s)" % (list(viewports), mins, maxs)}
    # motion (scroll probe endpoints only)
    changed = probe.get("changed", {})
    n = 0
    for k, c in sorted(changed.items(), key=lambda kv: int(kv[0])):
        for j, prop in enumerate(("opacity", "transform", "clip-path")):
            if c["from"][j] != c["final"][j]:
                n += 1
                if n > 120:
                    break
                d["motion"]["m%s_%s" % (k, prop.replace("-", ""))] = {
                    "target": D.observed("body *[%s]" % k, 0.95, [D.ev("e_motion", "qi=%s" % k)]),
                    "property": D.observed(prop, 0.95, [D.ev("e_motion", "from/final differ")]),
                    "from": D.observed(c["from"][j], 0.95, [D.ev("e_motion", "value at scrollY=0")]),
                    "to": D.observed(c["final"][j], 0.95, [D.ev("e_motion", "value after scrolling to the end")]),
                    "duration_ms": D.unknown("probe samples scroll stops, not time"),
                    "delay_ms": D.unknown("probe samples scroll stops, not time"),
                    "easing": D.unknown("not measurable from endpoints"),
                    "trigger": D.observed("scroll", 0.9, [D.ev("e_motion", "first changed at scrollY=%s" % c["at_scroll_y"])])}
    d["coverage"]["motion"] = ({"state": "partial", "reason": "endpoint values at scrollY 0 and after a full scroll for opacity, transform and clip-path; timing, easing and scrub curves unmeasured (Phase 5)"}
                               if n else {"state": "not_attempted", "reason": "scroll probe ran and found no element whose opacity, transform or clip-path changed; no motion fact exists"})
    # content: reference text (origin reference, never reusable unless rights say so)
    i = 0
    for nd in nodes:
        for kd in nd.get("kids", []):
            if isinstance(kd, str) and kd.strip() and nd["tag"] not in ("script", "style") and i < 400:
                d["content"]["t%d" % i] = {"text": D.observed(kd.strip()[:500], 0.95, [D.ev("e_dom_%d" % w, "text of <%s>" % nd["tag"])], origin="reference")}
                i += 1
    d["content"]["page_title"] = {"text": D.observed(base["head"]["title"], 0.95, [D.ev("e_dom_%d" % w, "document.title")], origin="reference")} if base["head"]["title"] else {}
    if not d["content"]["page_title"]:
        del d["content"]["page_title"]
    d["coverage"]["content"] = {"state": "covered" if i else "not_attempted", "reason": "visible text nodes at %d px, marked origin reference" % w}
    d["coverage"]["behaviour"] = {"state": "not_attempted", "reason": "no hover, focus or click recording in Phase 3"}
