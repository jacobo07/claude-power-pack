"""Eased fit: does using Eased (eased.dev, MIT) beat not using it in THIS project?

Dataset: vault/knowledge_base/cdio/CDIO-14-eased-component-system.md. Gates: tools/test_cdio_eased.py (V-EASED-*).
Caller: tools/design_route_prompt.py (UserPromptSubmit). When a prompt is web/app UI work and the project fits, the
route makes the `eased` skill required for the session, so nobody has to ask for it; when it does not fit, the route
says nothing about Eased.

Eased states its own requirements (upstream SKILL.md, "Install"): React 19, Tailwind CSS v4 and a shadcn
`components.json`. Those are the fit rules, read from the project's files, never guessed:

  in_use  the project already has components/eased/ (or src/components/eased/): keep using it, one implementation
          per role.
  fit     React >= 19, Tailwind >= 4 and components.json, and no other component library the project standardised on.
  no      anything else, with the reason. Adopting shadcn, upgrading React or Tailwind, or replacing a design system
          is a decision for a person, so a missing requirement is a "no", never a plan to add it.

A version that cannot be read (a workspace or git spec) is not >= 19: unknown is not a pass.
CLI: python -m modules.cdio.eased_fit [dir] [--json]   (exit 0 = fit or in_use, 1 = no)
Pins of the vendored upstream files hash their LF form, so a CRLF checkout still matches.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROUTE_KINDS = ("web", "app_ui")
SKILL = "eased"
EASED_DIRS = ("components/eased", "src/components/eased")
# Component libraries that, once a project standardises on them, make a second set of controls worse, not better
# (upstream: "One implementation per role").
COMPETING = ("@mui/material", "@chakra-ui/react", "@mantine/core", "antd", "@radix-ui/themes", "@heroui/react",
             "@nextui-org/react", "@fluentui/react-components", "primereact", "react-bootstrap", "@arco-design/web-react")
TAILWIND_V4_ONLY = ("@tailwindcss/postcss", "@tailwindcss/vite", "@tailwindcss/cli")
NEWEST_TAGS = ("latest", "next", "canary", "rc", "beta")
MAX_UP = 6
_MAJOR_RX = re.compile(r"(\d+)")
_EXPRESSIVENESS_RX = re.compile(r"^\s*expressiveness\s*:\s*['\"]?(\w+)", re.M)


def _major(spec) -> int | None:
    """Major version a dependency spec admits at least, or None when it cannot be read."""
    s = str(spec or "").strip().lower()
    if not s or s.startswith(("workspace:", "file:", "link:", "git", "http", "github:", "npm:")) or s in ("*", "x"):
        return None
    if s in NEWEST_TAGS:
        return 99
    m = _MAJOR_RX.search(s)
    return int(m.group(1)) if m else None


def find_root(start: str | os.PathLike) -> Path | None:
    """The nearest directory at or above `start` holding a package.json."""
    p = Path(start).resolve()
    for _ in range(MAX_UP + 1):
        if (p / "package.json").is_file():
            return p
        if p.parent == p:
            break
        p = p.parent
    return None


def _deps(pkg: dict) -> dict:
    out: dict = {}
    for key in ("dependencies", "devDependencies", "peerDependencies"):
        v = pkg.get(key)
        if isinstance(v, dict):
            out.update(v)
    return out


def _expressiveness(root: Path) -> str | None:
    for name in ("DESIGN.md", "design.md"):
        f = root / name
        if f.is_file():
            try:
                head = f.read_text(encoding="utf-8", errors="replace")[:8000]
            except OSError:
                return None
            m = _EXPRESSIVENESS_RX.search(head)
            return m.group(1).lower() if m else None
    return None


def assess(start: str | os.PathLike) -> dict:
    """{verdict: in_use|fit|no, reasons: [...], root, facts: {...}, caveats: [...]} for the project at/above start."""
    root = find_root(start)
    if root is None:
        return {"verdict": "no", "reasons": ["no package.json at or above %s: not a JS project" % start],
                "root": None, "facts": {}, "caveats": []}
    try:
        pkg = json.loads((root / "package.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        return {"verdict": "no", "reasons": ["package.json unreadable: %s" % type(exc).__name__],
                "root": str(root), "facts": {}, "caveats": []}
    deps = _deps(pkg if isinstance(pkg, dict) else {})
    react = _major(deps.get("react"))
    tw = _major(deps.get("tailwindcss"))
    tw_v4_pkg = [p for p in TAILWIND_V4_ONLY if p in deps]
    tailwind = 4 if tw_v4_pkg and (tw is None or tw >= 4) else tw
    shadcn = (root / "components.json").is_file()
    in_use = [d for d in EASED_DIRS if (root / d).is_dir()]
    competing = [c for c in COMPETING if c in deps]
    expr = _expressiveness(root)
    facts = {"react": deps.get("react"), "tailwindcss": deps.get("tailwindcss") or (tw_v4_pkg[0] if tw_v4_pkg else None),
             "components_json": shadcn, "eased_dirs": in_use, "competing": competing, "expressiveness": expr}
    caveats = []
    if expr == "none":
        caveats.append("DESIGN.md declares expressiveness: none: use Eased's tokens and layout rules, keep its "
                       "components on their reduced branch (CDIO-07 decides, never the component)")
    if in_use:
        return {"verdict": "in_use", "reasons": ["the project already has %s" % in_use[0]], "root": str(root),
                "facts": facts, "caveats": caveats}
    reasons = []
    if react is None or react < 19:
        reasons.append("React %s (Eased needs 19)" % (deps.get("react") or "absent"))
    if tailwind is None or tailwind < 4:
        reasons.append("Tailwind %s (Eased needs v4)" % (deps.get("tailwindcss") or "absent"))
    if not shadcn:
        reasons.append("no components.json (not a shadcn project)")
    if competing:
        reasons.append("standardised on %s" % ", ".join(competing))
    if reasons:
        return {"verdict": "no", "reasons": reasons, "root": str(root), "facts": facts, "caveats": caveats}
    return {"verdict": "fit", "reasons": ["React %s, Tailwind %s, shadcn components.json" % (facts["react"],
                                                                                            facts["tailwindcss"])],
            "root": str(root), "facts": facts, "caveats": caveats}


def applies(kinds: list, fit: dict) -> bool:
    return bool(set(kinds or []) & set(ROUTE_KINDS)) and fit.get("verdict") in ("fit", "in_use")


def advice(fit: dict) -> str:
    """The route line for a project where Eased fits."""
    head = ("Eased is already in this project (%s)" if fit["verdict"] == "in_use" else
            "Eased fits this project (%s)") % "; ".join(fit["reasons"])
    line = (head + ": load the `eased` skill and, where an Eased component covers the need, use it instead of "
            "hand-building one. Find it in https://eased.dev/llms.txt or https://eased.dev/components/<slug>.md, "
            "install with `npx shadcn add https://eased.dev/r/<slug>.json`, never by copying source. Free components "
            "only unless the Owner gives a Pro token. CDIO-14 has the rules; the declared CDIO-07 contract still "
            "decides how much moves.")
    if fit.get("caveats"):
        line += " Caveat: " + "; ".join(fit["caveats"]) + "."
    return line


def main(argv: list | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in args
    args = [a for a in args if a != "--json"]
    res = assess(args[0] if args else os.getcwd())
    if as_json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print("%s: %s" % (res["verdict"].upper(), "; ".join(res["reasons"])))
        for c in res["caveats"]:
            print("  caveat: " + c)
    return 0 if res["verdict"] in ("fit", "in_use") else 1


if __name__ == "__main__":
    raise SystemExit(main())
