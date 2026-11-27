#!/usr/bin/env python3
"""Stop: a session that wrote visual files is not done until Taste, the routed skills and a recorded cdio-reviewer
APPROVE of the current bytes all hold (spec vault/specs/design-surface-router.md).

Contract shared with tools/family_donegate_stop.py: judges only a session that wrote a visual file inside its cwd;
blocks at most once per (session, problem set) and never when stop_hook_active, except that a set with an open
design-review (unreviewed, or recorded and refused) blocks up to MAX_RECORDED_BLOCKS times, stop_hook_active or not.
`NO APLICA: design-taste|design-skills: <reason>` in the final message waives that check; design-review is waived only
by the Owner's own words in the session (owner_review_waiver). Every judgement is a row in donegate.jsonl.
Fail-open: any error prints nothing (ledgered). Kill switch: CPP_DESIGN_DONEGATE=off.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

_PP_ROOT = Path(__file__).resolve().parents[1]
if str(_PP_ROOT) not in sys.path:
    sys.path.insert(0, str(_PP_ROOT))

MAX_RECORDED_BLOCKS = 3  # first block + 2 re-blocks while a recorded review of the file is not done

FIX = {
    "design-taste": "fix the page (python -m modules.cdio.taste <page> lists each hit)",
    "design-skills": "load them with the Skill tool and apply them to the files",
    "design-review": "dispatch the cdio-reviewer agent on the rendered surface; it renders and records with "
                     "tools/design_review_record.py, and only an APPROVE of these exact bytes counts",
}


def decide(payload: dict) -> dict | None:
    from modules.cdio import design_route as dr
    sid = str(payload.get("session_id") or payload.get("sessionId") or "")
    cwd = str(payload.get("cwd") or "")
    if not sid or not cwd or not os.path.isdir(cwd):
        return None
    routes = dr.load_routes()
    transcript = str(payload.get("transcript_path") or "")
    st = dr.scan_transcript(transcript, dr.load_session(sid))
    dr.save_session(sid, st)
    na = dr.not_applicable(dr.last_assistant_text(transcript))
    # The review is waived by the Owner's words only (gate 11, 2026-11-27); the agent's own review waiver is refused.
    refused_waiver = na.pop("design-review", None)
    owner = dr.owner_review_waiver(transcript)
    if owner:
        na["design-review"] = "Owner: " + owner
    res = dr.judge(st, cwd, routes, na=na)
    if not res["files"]:
        return None
    row = {"sid": sid, "cwd": cwd, "kinds": res["kinds"], "files": len(res["files"]),
           "problems": [[p["check"], os.path.basename(p["file"])] for p in res["problems"]], "waived": res["waived"]}
    if refused_waiver and not owner:
        row["refused_waiver"] = refused_waiver[:200]
    if not res["problems"]:
        dr.append_row("donegate.jsonl", dict(row, decision="pass"))
        return None
    # The key names WHAT is wrong (check, file, criterion), never the bytes: keyed on the sha, every turn that edited
    # the file again blocked again until the agent wrote NO APLICA (review of a9db1d43, F2). One chance per problem.
    recorded = any(p["check"] == "design-review" for p in res["problems"])
    # While a review is open the bound counts the REVIEW, not the whole set: keyed on the set, an agent that alternated
    # waiving design-taste/skills made a new key each turn and got 6 blocks instead of 3 (gate 12, portfolio 853be4d0).
    keyed = [p for p in res["problems"] if p["check"] == "design-review"] if recorded else res["problems"]
    key = hashlib.sha256(json.dumps(sorted([p["check"], p["file"], p.get("key", "")]
                                           for p in keyed)).encode()).hexdigest()[:16]
    blocked = st.setdefault("blocked", [])
    # A review that was recorded and refused may block again (spec: Re-block on a recorded non-APPROVE review): GEX44
    # SaaS run, BLOCK 11 recorded, one block, the resume ended without re-reviewing. In a live session the Stop after a
    # block always has stop_hook_active, so these re-blocks ignore it; MAX_RECORDED_BLOCKS is the loop bound.
    # Gate 11 (2026-11-27): an UNREVIEWED page re-blocks the same way. With one block, a session that answered the block
    # with a closing message and nothing else went silent on its second Stop and shipped a page nobody reviewed.
    limit = MAX_RECORDED_BLOCKS if recorded else 1
    times = blocked.count(key)
    why = ("stop_hook_active" if payload.get("stop_hook_active") and not recorded
           else "already blocked %d time(s)" % times if times >= limit else "")
    if why:
        dr.append_row("donegate.jsonl", dict(row, decision="not_blocked", key=key, why=why))
        return None
    blocked.append(key)
    dr.save_session(sid, st)
    dr.append_row("donegate.jsonl", dict(row, decision="block", key=key))
    lines = ["Design done-gate (kind %s): visual work in %s is not done yet." % ("+".join(res["kinds"]), cwd)]
    for check in dr.CHECKS:
        hits = [p for p in res["problems"] if p["check"] == check]
        if hits:
            lines.append("%s -> %s:" % (check, FIX[check]))
            lines += ["  - %s%s" % (os.path.basename(p["file"]) + ": " if p["file"] else "", p["detail"]) for p in hits[:12]]
    if row.get("refused_waiver"):
        lines.append("Your `NO APLICA: design-review` was refused: only the Owner's own words in this session waive the "
                     "review. Run the cdio-reviewer, or ask the Owner.")
    lines.append("A check that genuinely does not apply: `NO APLICA: design-taste|design-skills: <reason>` in the final "
                 "message. design-review is waived only by the Owner.")
    return {"decision": "block", "reason": "\n".join(lines)}


def main() -> int:
    if os.environ.get("CPP_DESIGN_DONEGATE", "").strip().lower() in ("off", "0", "false"):
        return 0
    try:
        raw = sys.stdin.read().lstrip("﻿")
        payload = json.loads(raw) if raw.strip() else {}
        out = decide(payload if isinstance(payload, dict) else {})
        if out:
            # ASCII JSON (\u escapes decode to the same text). With ensure_ascii=False a reason naming a non-cp1252
            # character crashed here on Windows AFTER decide() had already counted the block, so every later Stop said
            # "already blocked" and the page shipped with the gate never shown (errors.jsonl x2, V-DSR-STOP-ASCII).
            sys.stdout.write(json.dumps(out, ensure_ascii=True))
    except Exception as exc:  # noqa: BLE001 -- fail-open, never silently
        try:
            from modules.cdio import design_route as dr
            dr.append_row("errors.jsonl", {"hook": "stop", "error": "%s: %s" % (type(exc).__name__, exc)})
        except Exception:  # noqa: BLE001
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
