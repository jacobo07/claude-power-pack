"""Template factory (UWRE-19): content/structure split check and the re-skin operation.

A rebuild (`rebuild.rebuild`) writes content/site.js (tokens, head, node tree with all text) and the STRUCTURE files css/main.css,
js/render.js, index.html. A re-skin edits only content/site.js: design tokens and text runs. The structure files must stay
byte-identical; `reskin` refuses to finish otherwise, and `structure_hashes` is the instrument that notices a change (a drill in
tools/test_uwre_p6.py edits main.css and expects the instrument to say CHANGED).
No fake-language filler: a text swap needs a replacement string from the caller for every run it touches.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

STRUCTURE = ("index.html", "css/main.css", "js/render.js")
SITE_RE = re.compile(r"^(/\*.*?\*/\s*)?window\.SITE = (.*);\s*$", re.S)


class TemplateRefused(Exception):
    pass


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def structure_hashes(out_dir) -> dict:
    out = Path(out_dir)
    return {rel: _sha(out / rel) for rel in STRUCTURE if (out / rel).exists()}


def load_site(out_dir) -> dict:
    txt = (Path(out_dir) / "content" / "site.js").read_text(encoding="utf-8")
    m = SITE_RE.match(txt)
    if not m:
        raise TemplateRefused("content/site.js is not in the generated `window.SITE = {...};` shape")
    return json.loads(m.group(2))


def _texts(node, acc):
    for k in node.get("k", []):
        if isinstance(k, str):
            acc.append(k)
        else:
            _texts(k, acc)
    return acc


def split_report(out_dir) -> dict:
    """Is the HTML a content-free shell, and does every visible text run live in content/site.js?"""
    out = Path(out_dir)
    html = (out / "index.html").read_text(encoding="utf-8")
    body = re.search(r"<body[^>]*>(.*)</body>", html, re.S)
    inner = re.sub(r"<script\b[^>]*>.*?</script>", "", body.group(1) if body else "", flags=re.S)
    html_text = re.sub(r"<[^>]+>", "", inner).strip()
    site = load_site(out)
    runs = [t for t in _texts(site["tree"], []) if t.strip()]
    css = (out / "css" / "main.css").read_text(encoding="utf-8")
    render = (out / "js" / "render.js").read_text(encoding="utf-8")
    leaked_css = [t for t in runs if len(t) >= 6 and t in css]
    leaked_js = [t for t in runs if len(t) >= 6 and t in render]
    return {"html_shell_has_no_text": html_text == "", "html_text": html_text[:80], "text_runs_in_site_js": len(runs),
            "text_leaked_into_css": len(leaked_css), "text_leaked_into_render_js": len(leaked_js),
            "ok": html_text == "" and not leaked_css and not leaked_js and len(runs) > 0}


def _swap(node, mapping, hits):
    ks = node.get("k")
    if ks:
        for i, k in enumerate(ks):
            if isinstance(k, str):
                if k in mapping:
                    ks[i] = mapping[k]
                    hits[k] = hits.get(k, 0) + 1
            else:
                _swap(k, mapping, hits)


def reskin(src_dir, dest_dir, tokens=None, text_map=None, title=None) -> dict:
    """Copy a rebuilt site and change only content/site.js. tokens: {css-var-name: value} (names as in site.tokens, no leading --);
    text_map: {existing text run: replacement}. Unknown tokens and text runs that match nothing are refused, not ignored."""
    src, dest = Path(src_dir), Path(dest_dir)
    if dest.exists() and any(dest.iterdir()):
        raise TemplateRefused("destination %s is not empty" % dest)
    site = load_site(src)
    before = structure_hashes(src)
    tokens, text_map = tokens or {}, text_map or {}
    unknown = sorted(set(tokens) - set(site["tokens"]))
    if unknown:
        raise TemplateRefused("tokens not in the template: %s (known: %s)" % (unknown, sorted(site["tokens"])))
    for k, v in text_map.items():
        if not isinstance(v, str) or not v.strip():
            raise TemplateRefused("replacement for %r must be a non-empty string" % k)
    shutil.copytree(src, dest)
    site["tokens"].update(tokens)
    hits = {}
    _swap(site["tree"], text_map, hits)
    missing = sorted(set(text_map) - set(hits))
    if missing:
        shutil.rmtree(dest)
        raise TemplateRefused("text runs not found in the template: %s" % missing)
    if title is not None:
        site["head"]["title"] = title
    txt = (dest / "content" / "site.js").read_text(encoding="utf-8")
    head = re.match(r"^(/\*.*?\*/\s*)", txt, re.S)
    (dest / "content" / "site.js").write_text((head.group(1) if head else "") + "window.SITE = %s;\n" % json.dumps(site, ensure_ascii=False, indent=1), encoding="utf-8")
    after = structure_hashes(dest)
    if after != before:
        raise TemplateRefused("structure files changed during re-skin: %s" % sorted(k for k in before if before[k] != after.get(k)))
    return {"dest": str(dest), "structure_unchanged": True, "structure_sha256": after, "tokens_changed": sorted(tokens),
            "text_runs_replaced": sum(hits.values()), "title_changed": title is not None}
