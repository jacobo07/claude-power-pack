#!/usr/bin/env python3
"""UWRE Phase 1: read-only due-diligence metadata for the contract's external repos.

Queries the public GitHub REST API (no auth, no cloning, nothing executed) and records
licence, activity and a README excerpt per repo. README text is UNTRUSTED DATA: it is
stored as an excerpt for a human/agent to read, never interpreted as instructions.
Usage: python tools/uwre_repo_diligence.py OUT.json
Exit 0 only when every repo returned metadata; 1 when any failed (failures are recorded).
"""
import base64
import json
import sys
import urllib.error
import urllib.request

REPOS = [
    "morluto/rea", "uxKero/anydesign", "byte271/mirrorframe", "idonafraid-create/GCW",
    "voidmatcha/ui-clone-skills", "jongko54/webEmbedding", "Mahanaicoach/ai-site-cloner",
    "rubenhassid1/remake", "Manish-Tamang/dittu", "mikulgohil/Morph", "mmohajer9/video-to-ui",
    "KumarSashank/motiscope", "lovisdotio/motion2code", "abi/screenshot-to-code",
    "Filtar2000/match-reference", "viniciuscffreitas/site-deep-clone", "cnkolongo/copycat-skill",
    "webrecorder/browsertrix-crawler", "microsoft/playwright", "opencv/opencv",
    "FFmpeg/FFmpeg", "mapbox/pixelmatch", "NoviScl/Design2Code",
]


def get(path):
    req = urllib.request.Request("https://api.github.com" + path,
                                 headers={"User-Agent": "uwre-diligence", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def one(repo):
    try:
        m = get("/repos/" + repo)
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        return {"repo": repo, "ok": False, "error": repr(e)}
    row = {
        "repo": repo, "ok": True, "description": m.get("description"),
        "license": (m.get("license") or {}).get("spdx_id"), "license_name": (m.get("license") or {}).get("name"),
        "stars": m.get("stargazers_count"), "pushed_at": m.get("pushed_at"), "created_at": m.get("created_at"),
        "archived": m.get("archived"), "size_kb": m.get("size"), "language": m.get("language"),
        "default_branch": m.get("default_branch"), "open_issues": m.get("open_issues_count"),
    }
    try:
        c = get("/repos/%s/commits/%s" % (repo, m.get("default_branch")))
        row["head_sha"] = c.get("sha")
    except Exception as e:  # recorded, not swallowed
        row["head_sha_error"] = repr(e)
    try:
        rd = get("/repos/%s/readme" % repo)
        row["readme_excerpt"] = base64.b64decode(rd["content"]).decode("utf-8", "replace")[:2500]
    except Exception as e:
        row["readme_error"] = repr(e)
    return row


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    # Resumable: the unauthenticated API allows 60 calls/hour (3 per repo), so keep rows already obtained.
    done = {}
    try:
        with open(sys.argv[1], encoding="utf-8") as f:
            done = {r["repo"]: r for r in json.load(f) if r.get("ok")}
    except (OSError, ValueError) as e:
        print("no usable resume file (%r); starting from scratch" % (e,), file=sys.stderr)
    rows = [done[r] if r in done else one(r) for r in REPOS]
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1, ensure_ascii=False)
    bad = [r["repo"] for r in rows if not r["ok"]]
    print("repos=%d ok=%d failed=%s" % (len(rows), len(rows) - len(bad), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
