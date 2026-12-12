#!/usr/bin/env python3
"""Build the `eased` skill from the vendored upstream file and mirror it live.

Source (verbatim, MIT, never edited): vault/knowledge_base/cdio/eased/upstream/SKILL.md.
Output: skills/eased/SKILL.md in this repo and ~/.claude/skills/eased/SKILL.md (where Claude Code finds it).

The only change to upstream is the front matter: upstream's description says "use when building or changing any
UI", which would load it in a Vue page or a React 18 app where its install command fails. The Power Pack's
description narrows it to projects where modules/cdio/eased_fit.py says fit or in_use, and a short preamble names
that check. The body below the preamble is upstream's, byte for byte.

Run: python tools/install_eased_skill.py           (write both)
     python tools/install_eased_skill.py --check   (exit 1 if either copy drifted; writes nothing)
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "vault" / "knowledge_base" / "cdio" / "eased" / "upstream" / "SKILL.md"
REPO_COPY = ROOT / "skills" / "eased" / "SKILL.md"
LIVE_COPY = Path.home() / ".claude" / "skills" / "eased" / "SKILL.md"

FRONT = """---
name: eased
description: Eased (eased.dev, MIT) motion-first React components for shadcn, and the design rules they were built with (alignment, 1:2 spacing, concentric radii, three springs, focus, reduced motion). Load it when the Power Pack design route names it, which it does by itself for web/app UI work in a project with React 19 + Tailwind v4 + a shadcn components.json, or one that already has components/eased/; or when the user asks for Eased. Not for Vue, Svelte or plain HTML, React 18 or older, Tailwind v3, or a project standardised on another component library.
---

> Power Pack wrapper (CDIO-14). Check fit first: `python -m modules.cdio.eased_fit <project>` from the Power Pack
> root (exit 0 = fit or in_use). On "no", do not install Eased or init shadcn to make it fit; say why and build
> without it. The declared CDIO-07 experience contract decides how much moves, never the component. Upstream text
> follows unchanged (easedui/ui @ cc34c83, MIT, notice in vault/knowledge_base/cdio/eased/upstream/LICENSE).

"""


def body() -> str:
    text = UPSTREAM.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise SystemExit("upstream SKILL.md lost its front matter: re-vendor it, do not patch it")
    end = text.index("\n---", 3)
    return text[end + len("\n---"):].lstrip("\n")


def build() -> str:
    return FRONT + body()


def main(argv: list) -> int:
    want = build().encode("utf-8")
    if "--check" in argv:
        # Line endings are not drift: a Windows checkout with autocrlf holds the repo copy as CRLF.
        bad = [str(p) for p in (REPO_COPY, LIVE_COPY)
               if not p.is_file() or p.read_bytes().replace(b"\r\n", b"\n") != want]
        for p in bad:
            print("DRIFT " + p)
        return 1 if bad else 0
    for p in (REPO_COPY, LIVE_COPY):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(want)
        print("wrote %s (%d bytes)" % (p, len(want)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
