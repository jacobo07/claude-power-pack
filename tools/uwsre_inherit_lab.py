#!/usr/bin/env python3
"""UWSRE phase 9 lab: a fresh session (new id, empty temp dir, no mission files) builds up a repo in stages and we read
what baseline the activation path hands it, how it grows with evidence, what it costs, and X (B7) vs X-prime (latest).
Lab plane = this host. It does NOT prove the installed ~/.claude runtime (Windows-lane W-07)."""
import json
import os
import re
import shutil
import statistics
import sys
import tempfile
import time

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("CPP_TOWER_STATE_DIR", tempfile.mkdtemp(prefix="uwsre-lab-state-"))
from modules.gsd_x import cli  # noqa: E402
from modules.tower import baselines as bl  # noqa: E402
from modules.tower.families import repo_security_profiles  # noqa: E402

NEUTRAL = "Continue with the next task."
STAGES = [
    ("empty dir, prompt 'una web para un restaurante'", {}, "una web para un restaurante"),
    ("static site written", {"index.html": "<h1>Casa Pepe</h1><a href=privacy.html>Privacidad</a>"}, NEUTRAL),
    ("client portal: login, tenants, billing webhook", {
        "requirements.txt": "flask\nstripe\n",
        "app.py": "from flask import Flask, request\napp = Flask(__name__)\n@app.route('/login', methods=['POST'])\n"
                  "def login():\n    tenant_id = request.form['tenant_id']\n    return 'ok'\n# stripe webhook handler\n",
    }, NEUTRAL),
    ("agent added", {"requirements.txt": "flask\nstripe\nanthropic\n"}, NEUTRAL),
    ("health data added", {"models.py": "# HIPAA patient_record store, FHIR export\n"}, NEUTRAL),
]


def sec_ids(text):
    return sorted(set(re.findall(r"web_surface-sec-[a-z0-9-]+", text)))


def run_stage(d, files, prompt, sid):
    for n, t in files.items():
        p = os.path.join(d, n)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write(t)
    t0 = time.perf_counter()
    out = cli.family_block(prompt, {"session_id": sid, "cwd": d})
    dt = (time.perf_counter() - t0) * 1000
    prof = repo_security_profiles(d)["profiles"]
    active = sorted(e["id"] for e in bl.security_entries_for(prof))
    return {"profiles": prof, "block_mentions": sec_ids(out), "active_security_entries": active, "ms": round(dt, 2), "block_chars": len(out)}


def replay(root_dirs):
    """X = baselines up to B7 (before UWSRE), X' = latest, over the stage repos."""
    src = os.path.join(ROOT, "vault", "tower", "baselines", "web_surface")
    x_root = tempfile.mkdtemp(prefix="uwsre-x-")
    os.makedirs(os.path.join(x_root, "web_surface"))
    for g in bl.generations("web_surface"):
        if g <= 7:
            shutil.copy(os.path.join(src, "B%d.json" % g), os.path.join(x_root, "web_surface"))
    rows = []
    for name, d in root_dirs:
        prof = repo_security_profiles(d)["profiles"]
        x = {e["id"] for e in bl.security_entries_for(prof, root=x_root)}
        xp = {e["id"] for e in bl.security_entries_for(prof)}
        rows.append({"repo": name, "X_security": len(x), "Xprime_security": len(xp), "gained": sorted(xp - x), "lost": sorted(x - xp)})
    return rows


def main():
    d = tempfile.mkdtemp(prefix="uwsre-fresh-")
    res, snaps = [], []
    for i, (name, files, prompt) in enumerate(STAGES):
        r = run_stage(d, files, prompt, "fresh-%d" % i)
        r["stage"] = name
        res.append(r)
        snap = tempfile.mkdtemp(prefix="uwsre-snap-")
        shutil.copytree(d, snap, dirs_exist_ok=True)
        snaps.append((name, snap))
    lat = []
    for _ in range(40):
        lat.append(run_stage(d, {}, NEUTRAL, "lat-%d" % _)["ms"])
    out = {"stages": res, "replay": replay(snaps),
           "overhead_ms": {"n": len(lat), "median": round(statistics.median(lat), 2), "p95": round(sorted(lat)[int(len(lat) * .95) - 1], 2), "max": max(lat)}}
    print(json.dumps(out, indent=1))
    ok = (res[1]["active_security_entries"] and res[2]["active_security_entries"] and len(res[2]["active_security_entries"]) > len(res[1]["active_security_entries"])
          and "web_surface-sec-agent-tool-boundary" in res[3]["active_security_entries"]
          and "web_surface-sec-pq-transport" in res[4]["active_security_entries"]
          and not any(r["lost"] for r in out["replay"]))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
