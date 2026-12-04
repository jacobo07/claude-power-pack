"""Source classifier: what is this reference, which owners handle it, and what can it NOT give us.

Never guesses: an input it cannot place is kind=None with a reason (absent is not a default).
"""
from __future__ import annotations

import os
import re
from pathlib import Path

VIDEO_EXT = {".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
COMPONENT_EXT = {".html", ".htm", ".css", ".jsx", ".tsx", ".vue", ".svelte"}
_URL = re.compile(r"^https?://[^\s/]+", re.I)

# kind -> ordered owners (adapter names) and the honest limit of that source.
STRATEGY = {
    "url": (["playwright", "anydesign", "visual_residual", "design_gate"],
            "DOM, computed styles and screenshots are observable; server-side logic and private backends are not."),
    "video": (["video-reverse-engineering", "image-calco", "visual_residual", "design_gate"],
              "Motion timing is observable per frame; DOM, copy structure and responsive behaviour are inferred only. "
              "A filmed screen adds perspective and blur: report geometry deltas, never 'identical'."),
    "screenshots": (["image-calco", "anydesign", "visual_residual", "design_gate"],
                    "Static pixels only: no motion, no behaviour, no breakpoints beyond the shots given."),
    "component": (["playwright", "anydesign", "visual_residual", "design_gate"],
                  "One component in isolation: page context, siblings and global tokens are unknown."),
    "project": (["playwright", "anydesign", "reverse-engineer-anything", "design_gate"],
                "Local source is authoritative for structure; runtime behaviour still needs a browser run."),
}


def classify(ref: str, hint: str | None = None) -> dict:
    ref = (ref or "").strip()
    if hint is not None and hint not in STRATEGY:
        return {"kind": None, "ref": ref, "reason": "unknown hint %r (valid: %s)" % (hint, sorted(STRATEGY))}
    if _URL.match(ref):
        return _ok("url" if hint in (None, "url") else hint, ref, "http(s) URL")
    p = Path(os.path.expanduser(ref))
    if not p.exists():
        return {"kind": None, "ref": ref, "reason": "not a URL and path does not exist"}
    if p.is_file():
        ext = p.suffix.lower()
        if ext in VIDEO_EXT:
            return _ok("video", ref, "video extension %s" % ext)
        if ext in IMAGE_EXT:
            return _ok("screenshots", ref, "image extension %s" % ext)
        if ext in COMPONENT_EXT:
            return _ok(hint or "component", ref, "web source file %s" % ext)
        return {"kind": None, "ref": ref, "reason": "unrecognised file type %r" % ext}
    files = [f for f in p.iterdir() if f.is_file()]
    imgs = [f for f in files if f.suffix.lower() in IMAGE_EXT]
    if imgs and len(imgs) >= max(1, len(files) // 2) and not (p / "package.json").exists() and not (p / "index.html").exists():
        return _ok("screenshots", ref, "%d images in folder" % len(imgs))
    if (p / "package.json").exists() or (p / "index.html").exists():
        return _ok("project", ref, "folder with package.json or index.html")
    return {"kind": None, "ref": ref, "reason": "folder is neither an image set nor a web project"}


def _ok(kind: str, ref: str, why: str) -> dict:
    owners, limit = STRATEGY[kind]
    return {"kind": kind, "ref": ref, "reason": why, "owners": list(owners), "limit": limit}
