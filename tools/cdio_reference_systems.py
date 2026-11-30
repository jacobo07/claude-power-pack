"""CDIO reference systems: token sources for a family the CDIO-06 picker already chose.

    python tools/cdio_reference_systems.py list
    python tools/cdio_reference_systems.py pick --family F3 [--query "research consultancy"]
    python tools/cdio_reference_systems.py audit [--write]
    python tools/cdio_reference_systems.py show <id>

`audit` measures every colour pair a system declares (Backgrounds table + primary button)
against the CDIO floors with the scorer's own WCAG function, and proposes the nearest
same-hue patch for each failing foreground. `pick` returns candidates for a family with
those patches attached, so a system is never used with a floor breach unpatched.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from modules.cdio.scorer import contrast_ratio  # noqa: E402

DIR = ROOT / "vault" / "knowledge_base" / "cdio" / "reference-systems"
REGISTRY = DIR / "registry.json"
AUDIT = DIR / "floor-audit.json"
BODY_MIN, UI_MIN = 4.5, 3.0
HEX = r"`(#[0-9a-fA-F]{6})`"
ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*" + HEX + r"\s*\|\s*" + HEX + r"\s*\|\s*" + HEX
                 + r"\s*\|\s*(?:" + HEX + r"|-)\s*\|", re.M)
BUTTON = re.compile(r"Primary button:\s*" + HEX + r" background,\s*" + HEX + r" text")


def system_files() -> dict[str, Path]:
    """Discovered from disk, never curated: every .md in the folder is a system."""
    return {p.stem: p for p in sorted(DIR.glob("*.md"))}


def load_registry() -> dict:
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def pairs(text: str) -> list[dict]:
    """Every declared fg/bg pair with the floor it must clear."""
    out = []
    for name, bg, fg, soft, accent in ROW.findall(text):
        out.append({"where": name, "role": "text", "fg": fg, "bg": bg, "min": BODY_MIN})
        out.append({"where": name, "role": "soft text", "fg": soft, "bg": bg, "min": BODY_MIN})
        if accent:
            out.append({"where": name, "role": "accent (UI/large)", "fg": accent, "bg": bg, "min": UI_MIN})
    m = BUTTON.search(text)
    if m:
        out.append({"where": "primary button", "role": "label", "fg": m.group(2), "bg": m.group(1),
                    "min": BODY_MIN})
    return out


def _mix(hex_: str, toward: tuple[int, int, int], t: float) -> str:
    rgb = [int(hex_[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c + (o - c) * t):02x}" for c, o in zip(rgb, toward))


def patch(fg: str, bg: str, minimum: float, *, move: str = "fg") -> str | None:
    """Nearest same-hue colour that clears the floor, moving `fg` (or `bg`) toward
    black or white. Returns the patched value of the colour that moved."""
    candidates = []
    for target in ((0, 0, 0), (255, 255, 255)):
        for step in range(1, 101):
            c = _mix(fg if move == "fg" else bg, target, step / 100)
            ratio = contrast_ratio(c, bg) if move == "fg" else contrast_ratio(fg, c)
            if ratio >= minimum:
                candidates.append((step, c))
                break
    return min(candidates)[1] if candidates else None


def audit() -> dict:
    report = {}
    for sid, path in system_files().items():
        found = pairs(path.read_text(encoding="utf-8"))
        fails = []
        for p in found:
            ratio = contrast_ratio(p["fg"], p["bg"])
            if ratio < p["min"]:
                # Keep the colour that carries the brand: a white label on a brand-coloured
                # button keeps its white and the button darkens (patch_bg); muted text on
                # paper keeps the paper and the text darkens (patch).
                fails.append({**p, "ratio": ratio,
                              "patch": patch(p["fg"], p["bg"], p["min"]),
                              "patch_bg": patch(p["fg"], p["bg"], p["min"], move="bg")})
        report[sid] = {"pairs_checked": len(found), "failures": fails}
    return report


def pick(family: str, query: str = "") -> list[dict]:
    reg = load_registry()["systems"]
    floors = audit()
    words = {w for w in re.findall(r"\w+", query.lower()) if len(w) > 2}
    out = []
    for sid, meta in reg.items():
        if meta["family"] != family.upper():
            continue
        text = " ".join(meta["use_when"]).lower()
        out.append({"id": sid, "file": str((DIR / f"{sid}.md").relative_to(ROOT)),
                    "score": sum(w in text for w in words), **meta,
                    "floor_patches": floors[sid]["failures"]})
    return sorted(out, key=lambda r: -r["score"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    p = sub.add_parser("pick"); p.add_argument("--family", required=True); p.add_argument("--query", default="")
    a = sub.add_parser("audit"); a.add_argument("--write", action="store_true")
    s = sub.add_parser("show"); s.add_argument("id")
    args = ap.parse_args(argv)

    if args.cmd == "list":
        for sid, meta in load_registry()["systems"].items():
            print(f"{sid:10} {meta['family']:4} {meta.get('variant', ''):22} {'; '.join(meta['use_when'])}")
    elif args.cmd == "pick":
        res = pick(args.family, args.query)
        if not res:
            print(f"no reference system for {args.family}; build tokens from CDIO-06 directly")
            return 1
        print(json.dumps(res, indent=2, ensure_ascii=False))
    elif args.cmd == "audit":
        rep = audit()
        for sid, r in rep.items():
            print(f"{sid:10} pairs={r['pairs_checked']:2} failures={len(r['failures'])}")
            for f in r["failures"]:
                print(f"    {f['where']} / {f['role']}: {f['fg']} on {f['bg']} = {f['ratio']}:1 "
                      f"< {f['min']} -> fg {f['patch']} | or bg {f['patch_bg']}")
        if args.write:
            AUDIT.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
            print(f"wrote {AUDIT.relative_to(ROOT)}")
    elif args.cmd == "show":
        path = system_files().get(args.id)
        if not path:
            print(f"unknown system {args.id}; known: {', '.join(system_files())}")
            return 1
        sys.stdout.reconfigure(encoding="utf-8")
        print(path.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
