#!/usr/bin/env python3
"""V-EASED-* -- Eased (CDIO-14) fit check and its autonomous route, both poles.

Hermetic: project dirs and design-route state are temp. The prompt hook runs as a subprocess through its real
entrypoint, the same one hooks/hook-dispatcher.js calls.
Run: python tools/test_cdio_eased.py   (exit 0 = all gates pass)
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
_TMP = tempfile.mkdtemp(prefix="v-eased-")
STATE = os.path.join(_TMP, "state")
os.environ["CPP_DESIGN_STATE_DIR"] = STATE
from modules.cdio import design_route as dr  # noqa: E402
from modules.cdio import eased_fit as ef  # noqa: E402

PROMPT_HOOK = ROOT / "tools" / "design_route_prompt.py"
UPSTREAM = ROOT / "vault" / "knowledge_base" / "cdio" / "eased" / "upstream"
SKILL_SHA = "b0ce314424f44eddaf32df8fe6d03afd2c5aec0238b916c01b92661913126258"
LICENSE_SHA = "f1680cece40c6e22f114e5fa47fcd6c91a92659d3abdc71826afe9ee8b052e44"
WEB_PROMPT = "build a landing page for the product launch"
APP_PROMPT = "make the dashboard for the billing app"
PLAIN_PROMPT = "fix the failing unit test in the parser"
RESULTS: list = []


def ok(name: str, cond: bool, detail="") -> None:
    RESULTS.append((name, bool(cond)))
    print("  %s %-34s %s" % ("PASS" if cond else "FAIL", name, "" if cond else str(detail)[:400]))


def project(name: str, deps: dict, shadcn: bool = True, eased_dir: bool = False, design: str = "") -> str:
    d = Path(_TMP) / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "package.json").write_text(json.dumps({"name": name, "dependencies": deps}), encoding="utf-8")
    if shadcn:
        (d / "components.json").write_text("{}", encoding="utf-8")
    if eased_dir:
        (d / "components" / "eased").mkdir(parents=True, exist_ok=True)
    if design:
        (d / "DESIGN.md").write_text(design, encoding="utf-8")
    return str(d)


def hook(prompt: str, cwd: str, sid: str) -> dict:
    r = subprocess.run([sys.executable, str(PROMPT_HOOK)],
                       input=json.dumps({"prompt": prompt, "session_id": sid, "cwd": cwd}),
                       capture_output=True, text=True, encoding="utf-8", timeout=120,
                       env=dict(os.environ, CPP_DESIGN_STATE_DIR=STATE, PYTHONIOENCODING="utf-8"))
    out = r.stdout.strip()
    return json.loads(out) if out else {}


def ctx(res: dict) -> str:
    return ((res.get("hookSpecificOutput") or {}).get("additionalContext")) or ""


def sha(p: Path) -> str:
    """Pins hash the LF form: a Windows checkout with autocrlf writes CRLF (seen on a fresh worktree, 2026-12-12)."""
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def names_eased(text: str) -> bool:
    """The route speaks about Eased: its advice line, or `eased` among the skills to load. Not any substring:
    "increased" in route text and a checkout path like wt-eased both matched a bare search (2026-12-12)."""
    load = next((ln for ln in (text or "").splitlines() if ln.startswith("- Load NOW")), "")
    return ("Eased fits this project" in (text or "") or "Eased is already in this project" in (text or "")
            or re.search(r"(?:^|[\s,:])eased(?:[,.]|$)", load) is not None)


def main() -> int:
    good = {"react": "^19.1.0", "react-dom": "^19.1.0", "tailwindcss": "^4.1.0"}
    fit_dir = project("fit", good)

    print("V-EASED-01 vendored upstream is the pinned bytes")
    ok("V-EASED-01a SKILL.md sha", sha(UPSTREAM / "SKILL.md") == SKILL_SHA)
    ok("V-EASED-01b LICENSE is MIT, pinned", sha(UPSTREAM / "LICENSE") == LICENSE_SHA
       and (UPSTREAM / "LICENSE").read_text(encoding="utf-8").startswith("MIT License"))

    print("V-EASED-02 fit pole")
    ok("V-EASED-02a React19+TW4+shadcn = fit", ef.assess(fit_dir)["verdict"] == "fit", ef.assess(fit_dir))
    v4 = project("tw-postcss", {"react": "19.0.0", "@tailwindcss/postcss": "^4.0.0"})
    ok("V-EASED-02b TW4 via @tailwindcss/postcss", ef.assess(v4)["verdict"] == "fit", ef.assess(v4))
    sub = Path(fit_dir) / "app" / "routes"
    sub.mkdir(parents=True, exist_ok=True)
    ok("V-EASED-02c fit found from a subdir", ef.assess(str(sub))["verdict"] == "fit")

    print("V-EASED-03 no pole, each requirement alone")
    cases = {
        "react18": (dict(good, react="^18.3.1"), True, "React"),
        "tw3": (dict(good, tailwindcss="^3.4.0"), True, "Tailwind"),
        "noshadcn": (good, False, "components.json"),
        "mui": (dict(good, **{"@mui/material": "^6.0.0"}), True, "@mui/material"),
        "workspace": (dict(good, react="workspace:*"), True, "React"),
        "noreact": ({"vue": "^3.5.0", "tailwindcss": "^4.0.0"}, True, "React"),
    }
    for name, (deps, shadcn, why) in cases.items():
        res = ef.assess(project(name, deps, shadcn=shadcn))
        ok("V-EASED-03 %s = no" % name, res["verdict"] == "no" and any(why in r for r in res["reasons"]), res)
    nojs = Path(_TMP) / "nojs"
    nojs.mkdir()
    ok("V-EASED-03 no package.json = no", ef.assess(str(nojs))["verdict"] in ("no",))

    print("V-EASED-04 in_use wins over requirements")
    used = project("used", {"react": "^18.2.0"}, shadcn=False, eased_dir=True)
    ok("V-EASED-04 components/eased = in_use", ef.assess(used)["verdict"] == "in_use", ef.assess(used))

    print("V-EASED-05 a still contract is carried as a caveat")
    still = project("still", good, design="---\nexperience:\n  expressiveness: none\n---\n# x\n")
    ok("V-EASED-05 expressiveness none caveat", any("CDIO-07" in c for c in ef.assess(still)["caveats"]))

    print("V-EASED-06 prompt hook: fit project, visual prompt -> eased required")
    out = ctx(hook(WEB_PROMPT, fit_dir, "s-fit"))
    load = next((ln for ln in out.splitlines() if ln.startswith("- Load NOW")), "")
    ok("V-EASED-06a eased in Load NOW line", "eased" in load, out)
    ok("V-EASED-06b advice names the install", "npx shadcn add https://eased.dev/r/" in out, out)
    ok("V-EASED-06c session carries it", dr.load_session("s-fit").get("extra_required") == ["eased"])
    out_app = ctx(hook(APP_PROMPT, fit_dir, "s-app"))
    ok("V-EASED-06d app_ui kind too", "Eased fits this project" in out_app, out_app)

    print("V-EASED-07 prompt hook: other poles stay silent about Eased")
    out_no = ctx(hook(WEB_PROMPT, project("hook-no", dict(good, react="^18.0.0")), "s-no"))
    ok("V-EASED-07a no-fit project: no Eased", out_no and not names_eased(out_no), out_no)
    ok("V-EASED-07b no-fit session: none required", dr.load_session("s-no").get("extra_required") == [])
    ok("V-EASED-07c non-visual prompt: silent", hook(PLAIN_PROMPT, fit_dir, "s-plain") == {})

    print("V-EASED-08 latest visual prompt decides")
    hook(WEB_PROMPT, project("later-no", {"react": "^18.0.0"}), "s-fit")
    ok("V-EASED-08 moving to a no-fit project clears it", dr.load_session("s-fit").get("extra_required") == [])

    print("V-EASED-09 Stop gate enforces the skill where it was required")
    page = Path(fit_dir) / "app" / "page.tsx"
    page.write_text("export default function Page() { return <main /> }\n", encoding="utf-8")
    routes = dr.load_routes()
    st = {"kinds": ["web"], "writes": [str(page)], "skills": ["design-md", "design-taste-frontend", "frontend-design"],
          "extra_required": ["eased"], "shell_writes": [], "write_kinds": {}}
    miss = [p for p in dr.judge(st, fit_dir, routes)["problems"] if p["check"] == "design-skills"]
    ok("V-EASED-09a not loaded -> design-skills names eased", miss and "eased" in miss[0]["key"], miss)
    st["skills"].append("eased")
    miss = [p for p in dr.judge(st, fit_dir, routes)["problems"] if p["check"] == "design-skills"]
    ok("V-EASED-09b loaded -> no design-skills problem", not miss, miss)
    st["skills"].remove("eased")
    st["extra_required"] = []
    miss = [p for p in dr.judge(st, fit_dir, routes)["problems"] if p["check"] == "design-skills"]
    ok("V-EASED-09c not required -> not demanded", not miss, miss)

    print("V-EASED-10 the skill the route names is loadable and current")
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "install_eased_skill.py"), "--check"],
                       capture_output=True, text=True)
    ok("V-EASED-10a repo + live copies match build", r.returncode == 0, r.stdout + r.stderr)
    ok("V-EASED-10b resolve_skill(eased)", dr.resolve_skill("eased") is not None)
    built = (ROOT / "skills" / "eased" / "SKILL.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    upstream_body = (UPSTREAM / "SKILL.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n---", 1)[1].lstrip("\n")
    ok("V-EASED-10c body is upstream verbatim", built.endswith(upstream_body))

    shutil.rmtree(_TMP, ignore_errors=True)
    failed = [n for n, c in RESULTS if not c]
    print("\n%d/%d V-EASED gates pass" % (len(RESULTS) - len(failed), len(RESULTS)))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
