"""Component library (UWRE-20): extracted components with provenance and licence, and a compose step that builds a page from the
library ALONE (it reads only the library directory: no run, no network, no reference site).

register(): copies component/{fragment.html, component.css, component.json, assets/} into <lib>/<component_class>/ and appends an entry
to <lib>/index.json with provenance (source run, selector, rights.allowed_use, geometry_only flag, withheld counts, sha256 of every file).
compose(): spec = {"brand": {"name", "palette": {old colour: new colour}, "page_background", "page_color"},
                   "sections": [{"component": id, "texts": [replacement per text slot, in document order]}]}
Every text slot of a section needs a caller-supplied string; a count mismatch is refused. Slots left unfilled would still show the
withheld block characters, so compose refuses rather than shipping a geometry-only block as if it were brand copy (D-UWRE-FILLER:
never fake-language filler). The output manifest repeats each component's provenance and licence.
"""
from __future__ import annotations

import hashlib
import html as H
import json
import re
import shutil
from pathlib import Path

from . import store

FILES = ("fragment.html", "component.css", "component.json")
SLOT_RE = re.compile(r">([^<>]+)<")


class LibraryRefused(Exception):
    pass


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _index(lib: Path) -> dict:
    p = lib / "index.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"entries": {}}


def slots(fragment: str) -> list:
    """Text runs of a fragment in document order (whitespace-only runs are layout, not slots)."""
    return [m.group(1) for m in SLOT_RE.finditer(fragment) if m.group(1).strip()]


def register(lib_dir, component_dir) -> dict:
    lib, src = Path(lib_dir), Path(component_dir)
    if src.name != "component" and (src / "component").is_dir():
        src = src / "component"
    for f in FILES:
        if not (src / f).exists():
            raise LibraryRefused("component directory %s lacks %s" % (src, f))
    meta = json.loads((src / "component.json").read_text(encoding="utf-8"))
    cid = meta["component_class"]
    rights = meta["rights"]
    if rights.get("allowed_use") in (None, "", "unknown"):
        raise LibraryRefused("component %s has no recorded rights decision; refused" % cid)
    dest = lib / cid
    (dest / "assets").mkdir(parents=True, exist_ok=True)
    for f in FILES:
        shutil.copyfile(src / f, dest / f)
    for a in (src / "assets").glob("*") if (src / "assets").is_dir() else []:
        shutil.copyfile(a, dest / "assets" / a.name)
    frag = (dest / "fragment.html").read_text(encoding="utf-8")
    entry = {"id": cid, "tag": meta["tag"], "nodes": meta["nodes"], "text_slots": len(slots(frag)),
             "provenance": {"source_run": meta["run"], "selector": meta["selector"], "widths_aligned": meta["widths_aligned"],
                            "registered_at": store._now()},
             "licence": {"allowed_use": rights["allowed_use"], "reference_content_shipped": rights["reference_content_shipped"]},
             "geometry_only": rights["geometry_only"], "withheld_text_runs": rights["withheld_text_runs"], "withheld_images": rights["withheld_images"],
             "sha256": {f: _sha(dest / f) for f in FILES}}
    idx = _index(lib)
    idx["entries"][cid] = entry
    lib.mkdir(parents=True, exist_ok=True)
    (lib / "index.json").write_text(json.dumps(idx, indent=1, ensure_ascii=False), encoding="utf-8")
    return entry


def verify(lib_dir) -> list:
    """Entries whose files no longer match the recorded hash (empty list = library intact)."""
    lib = Path(lib_dir)
    bad = []
    for cid, e in _index(lib)["entries"].items():
        for f, h in e["sha256"].items():
            p = lib / cid / f
            if not p.exists() or _sha(p) != h:
                bad.append("%s/%s" % (cid, f))
    return bad


def compose(lib_dir, spec, out_dir) -> dict:
    lib, out = Path(lib_dir), Path(out_dir)
    idx = _index(lib)["entries"]
    damaged = verify(lib)
    if damaged:
        raise LibraryRefused("library integrity check failed: %s" % damaged)
    brand = spec.get("brand") or {}
    if not brand.get("name"):
        raise LibraryRefused("brand.name is required")
    sections = spec.get("sections") or []
    if not sections:
        raise LibraryRefused("no sections")
    palette = brand.get("palette") or {}
    parts, css_parts, manifest, used = [], [], [], set()
    for si, sec in enumerate(sections):
        cid = sec.get("component")
        if cid not in idx:
            raise LibraryRefused("component %r is not in the library" % cid)
        frag = (lib / cid / "fragment.html").read_text(encoding="utf-8")
        have = slots(frag)
        texts = sec.get("texts") or []
        if len(texts) != len(have) or any(not isinstance(t, str) or not t.strip() for t in texts):
            raise LibraryRefused("section %d (%s) has %d text slots; %d non-empty replacement strings supplied" % (si, cid, len(have), len(texts)))
        it = iter(texts)
        frag = SLOT_RE.sub(lambda m: ">%s<" % (H.escape(next(it)) if m.group(1).strip() else m.group(1)), frag)
        parts.append(frag)
        if cid not in used:
            css = (lib / cid / "component.css").read_text(encoding="utf-8")
            for old, new in palette.items():
                css = css.replace(old, new)
            css_parts.append(css)
            used.add(cid)
        e = idx[cid]
        manifest.append({"section": si, "component": cid, "source_run": e["provenance"]["source_run"], "licence": e["licence"],
                         "geometry_only_source": e["geometry_only"], "texts_supplied": len(texts)})
        for a in (lib / cid / "assets").glob("*") if (lib / cid / "assets").is_dir() else []:
            (out / "assets").mkdir(parents=True, exist_ok=True)
            shutil.copyfile(a, out / "assets" / a.name)
    out.mkdir(parents=True, exist_ok=True)
    (out / "components.css").write_text("\n".join(css_parts), encoding="utf-8")
    page_css = "html,body{margin:0;background:%s;color:%s}\n" % (brand.get("page_background", "#ffffff"), brand.get("page_color", "#000000"))
    (out / "brand.css").write_text(page_css, encoding="utf-8")
    html = ('<!doctype html>\n<html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>%s</title><link rel="stylesheet" href="brand.css"><link rel="stylesheet" href="components.css"></head>\n<body>\n%s</body></html>\n'
            % (H.escape(brand.get("lang", "en")), H.escape(brand["name"]), "".join(parts)))
    (out / "index.html").write_text(html, encoding="utf-8")
    geo = any(m["geometry_only_source"] for m in manifest)
    report = {"brand": brand["name"], "library": str(lib), "components_used": sorted(used), "sections": len(sections),
              "reads_only_library": True, "palette_swaps": len(palette), "sources": manifest,
              "note": ("some components were extracted geometry-only (reference content withheld for rights); all text here is the caller's own copy"
                       if geo else "components carry licensed reference markup; text is the caller's own copy")}
    (out / "compose-report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    return report
