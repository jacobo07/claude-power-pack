"""Mission autorecover: the autopilot clears the stalls that are not the Owner's (Owner 2026-12-10: "esto no deberia
haber esperado, el autopilot deberia haberlo hecho por mi").

Four classes, each bounded, each through the mission's designed paths (never by editing gates or configs):
  A GATE    HALTED no_progress while the work tree holds a fresh BLOCKED_DELIVERY.md (a Stop gate the worker could not
            pass): arm a successor whose first decision is that gate's exact error.
  B STALL   HALTED no_progress, no Owner-required blocker, GSD still has work: one diagnostic successor per chain.
  C CLEAR   BLOCKED on a host ask to run /clear: stop the worker and release, so the supervisor launches a fresh one.
  D PLAN    BLOCKED on a permission prompt to write inside the mission's own .planning/: deliver the approval
            (the boundary the Owner accepted 2026-09-26: a mission's own bookkeeping).
Left alone: every Owner-required blocker (credentials, deploys, product scope, authority), a mission a newer one
supersedes, and any successor the remaining authority cannot fund.
Kill switch CPP_MISSION_AUTORECOVER=off. Ledger ~/.claude/state/autorecover.jsonl. Gate: tools/test_mission_autorecover.py.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
STATE = Path(os.environ.get("CPP_MISSION_STATE_DIR") or Path.home() / ".claude" / "state")
MEMO = STATE / "autorecover" / "memo.json"
LEDGER = STATE / "autorecover.jsonl"
MIN_ROOM = 20_000_000          # below this a successor cannot do a useful epoch
CHAIN_CAP = 2                  # A/B successors per chain per 24 h
PROMPT_CAP = 2                 # D approvals per (mission, path)
GATE_FRESH_S = 6 * 3600        # a BLOCKED_DELIVERY.md older than this describes another session
HALT_FRESH_S = 24 * 3600       # A/B act on a halt as it happens; an older halt is the Owner's archive, not a stall
FORBIDDEN = re.compile(r"(^|/)(\.git|\.env[^/]*|hooks|settings(\.local)?\.json)(/|$)")


def _now() -> float:
    return time.time()


def _load(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 -- absent or torn memo = empty, never a crash of the sweep
        return default


def _save(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
    tmp.replace(p)


def _log(row: dict) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": _now(), **row}) + "\n")


def run_cli(argv: list[str], cwd: str | None = None, timeout: int = 400) -> tuple[int, str]:
    p = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    return p.returncode, ((p.stdout or "") + (p.stderr or "")).strip()


def records() -> list[dict]:
    out = []
    for f in glob.glob(str(STATE / "gsd-mission-m-*.json")):
        d = _load(Path(f), None)
        if isinstance(d, dict) and d.get("mission_id"):
            out.append(d)
    return out


def latest_only(recs: list[dict]) -> list[dict]:
    """A mission acts only if no newer mission shares its cwd and workstream."""
    best: dict = {}
    for d in recs:
        k = (d.get("cwd"), d.get("workstream"))
        if k not in best or (d.get("created_at") or 0) > (best[k].get("created_at") or 0):
            best[k] = d
    return list(best.values())


def work_dir(rec: dict) -> str:
    return (rec.get("binding") or {}).get("root") or rec.get("work_dir") or rec["cwd"]


def gate_failure(rec: dict, now: float) -> str | None:
    p = Path(work_dir(rec)) / "BLOCKED_DELIVERY.md"
    try:
        st = p.stat()
    except OSError:
        return None
    if now - st.st_mtime > GATE_FRESH_S or st.st_mtime < float(rec.get("created_at") or 0) - 60:
        return None
    text = p.read_text(encoding="utf-8", errors="replace")
    gate = re.search(r"Gate that failed:\s*(.+)", text)
    err = re.search(r"Exact error output:\s*```(.*?)```", text, re.S)
    return f"gate {gate.group(1).strip() if gate else '?'}: {(err.group(1).strip() if err else text[:400])[:500]}"


def room(rec: dict, spend_fn) -> tuple[int, int, int]:
    """(authority left, top-ups left, step) the successor inherits; 0 left when unmeasurable."""
    auth = int(rec.get("authority_tokens") or 0)
    try:
        spent = int(spend_fn(rec))
    except Exception:  # noqa: BLE001 -- unmeasured spend is never a free budget
        return 0, 0, 0
    pol = _load(STATE / f"mission-topup-{rec['mission_id']}.json", {})
    left_topups = max(0, int(pol.get("max_topups") or 0) - len(pol.get("grants") or []))
    return max(0, auth - spent), left_topups, int(pol.get("step") or 0)


def _spend(rec: dict) -> int:
    sys.path.insert(0, str(TOOLS))
    import mission_spend as ms
    sp = ms.lineage_spend(rec["mission_id"], extra=rec)
    if sp.get("unmeasured") or sp.get("processed") is None:
        raise RuntimeError("unmeasured")
    return int(sp["processed"])


def _gsd_ok(rec: dict) -> bool:
    sys.path.insert(0, str(TOOLS))
    import gsd_long_run as lr
    return (lr.gsd_status(work_dir(rec), workstream=rec.get("workstream")) or {}).get("outcome") == "OK"


def plan(recs: list[dict], memo: dict, now: float, spend_fn=_spend, gsd_fn=_gsd_ok) -> list[dict]:
    acts = []
    chains = memo.setdefault("chains", {})
    for rec in latest_only(recs):
        mid, state, reason = rec["mission_id"], rec.get("state"), str(rec.get("reason") or "")
        if state == "HALTED" and reason.startswith("no_progress") and rec.get("authority_tokens") \
                and now - float(rec.get("updated_at") or 0) < HALT_FRESH_S:
            root = memo.setdefault("root_of", {}).get(mid, mid)
            recent = [t for t in chains.get(root, []) if now - t < 86400]
            if recent and len(recent) >= CHAIN_CAP:
                continue
            b = rec.get("blocker")
            if isinstance(b, dict) and b.get("owner_required") and b.get("class") not in ("UNKNOWN",):
                continue                                   # the worker named an Owner ask: that is the Owner's
            gate = gate_failure(rec, now)
            if not gate and memo.get("stall_done", {}).get(root):
                continue                                   # B runs once per chain
            if not gsd_fn(rec):
                continue
            left, topups, step = room(rec, spend_fn)
            if left < MIN_ROOM and not topups:
                continue
            acts.append({"kind": "A_GATE" if gate else "B_STALL", "mission": mid, "root": root, "gate": gate,
                         "authority": max(left, MIN_ROOM) if left >= MIN_ROOM else step, "topups": topups if left >= MIN_ROOM else topups - 1,
                         "step": step})
        elif state == "BLOCKED" and re.search(r"run /clear\b", reason, re.I):
            key = f"C:{mid}:{rec.get('epoch')}"
            if key not in memo.setdefault("done", {}):
                acts.append({"kind": "C_CLEAR", "mission": mid, "key": key})
        elif state == "BLOCKED" and "permission prompt" in reason:
            m = re.search(r"approve (?:Write|Edit|MultiEdit):\s*(\S+)", reason)
            if not m:
                continue
            path = os.path.normpath(m.group(1))
            roots = {os.path.normpath(rec["cwd"]), os.path.normpath(work_dir(rec))}
            inside = any(path.startswith(r + os.sep) for r in roots)
            rel = next((os.path.relpath(path, r) for r in roots if path.startswith(r + os.sep)), "")
            if not inside or not (rel.startswith(".planning" + os.sep) or (os.sep + ".planning" + os.sep) in os.sep + rel) \
                    or FORBIDDEN.search(rel.replace(os.sep, "/")):
                continue
            key = f"D:{mid}:{path}"
            if memo.setdefault("done", {}).get(key, 0) >= PROMPT_CAP:
                continue
            acts.append({"kind": "D_PLAN", "mission": mid, "path": path, "key": key})
    return acts


def execute(act: dict, memo: dict, now: float, runner=run_cli) -> dict:
    gm, tu = str(TOOLS / "gsd_mission.py"), str(TOOLS / "mission_topup.py")
    py = sys.executable or "python3"
    mid = act["mission"]
    if act["kind"] in ("A_GATE", "B_STALL"):
        rec = _load(STATE / f"gsd-mission-{mid}.json", {})
        argv = [py, gm, "arm", "--no-launch", "--cwd", rec["cwd"], "--command", rec["resume_command"],
                "--max-cycles", "60", "--max-hours", "168", "--permission-mode", rec.get("permission_mode") or "auto"]
        if rec.get("workstream"):
            argv += ["--workstream", rec["workstream"]]
        if rec.get("rollover_protocol"):
            argv += ["--rollover-protocol", rec["rollover_protocol"]]
        rc, out = runner(argv, rec["cwd"])
        m = re.search(r'"mission_id": "(m-[0-9a-f]+)"', out)
        new = m.group(1) if m and m.group(1) != mid else None
        if not new:
            return {"ok": False, "why": f"arm rc={rc}: {out[-200:]}"}
        runner([py, tu, "budget", "--mission", new, "--authority", str(int(act["authority"])), "--topups",
                str(max(0, int(act["topups"]))), "--step", str(int(act["step"] or 40_000_000)), "--reason",
                f"autorecover {act['kind']}: remaining authority of {mid} carried, no new money"], rec["cwd"])
        for line in rec.get("directives") or []:
            runner([py, gm, "directive", "--mission", new, "--text", line[:3000]], rec["cwd"])
        why = (f"The predecessor {mid} halted no_progress because a Stop gate failed and the worker could not pass it: "
               f"{act['gate']}. Fix that error first (a real fix; never disable or quiet the gate), commit, delete the "
               f"stale BLOCKED_DELIVERY.md, then continue the roadmap.") if act["kind"] == "A_GATE" else \
              (f"The predecessor {mid} ended 3 epochs with no commit and named no Owner ask. First find why (read its "
               f"STATE.md tail, BLOCKED_* files, the last failing command). If it is fixable inside the approved scope, "
               f"fix it and continue. If it truly needs the Owner, write the exact ask in STATE.md as an OWNER_BOUNDARY line.")
        runner([py, gm, "decide", "--no-wake", "--mission", new, "--text", f"Autopilot (autorecover): {why}"[:990]],
               rec["cwd"])
        memo.setdefault("root_of", {})[new] = act["root"]
        memo.setdefault("chains", {}).setdefault(act["root"], []).append(now)
        if act["kind"] == "B_STALL":
            memo.setdefault("stall_done", {})[act["root"]] = now
        return {"ok": True, "successor": new}
    if act["kind"] == "C_CLEAR":
        rc1, o1 = runner([py, gm, "hold", "--mission", mid, "--stop", "--reason", "autorecover: worker asked for /clear"])
        rc2, o2 = runner([py, gm, "release", "--mission", mid])
        memo.setdefault("done", {})[act["key"]] = now
        return {"ok": rc1 == 0 and rc2 == 0, "why": (o1 + " | " + o2)[-200:]}
    if act["kind"] == "D_PLAN":
        rc, out = runner([py, gm, "decide", "--mission", mid, "--text",
                          f"Autopilot (autorecover): approved -- write {act['path']} and any file under this "
                          f"mission's own .planning/ directory (its bookkeeping); continue."])
        memo.setdefault("done", {})[act["key"]] = memo["done"].get(act["key"], 0) + 1
        return {"ok": rc == 0, "why": out[-200:]}
    return {"ok": False, "why": "unknown kind"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if os.environ.get("CPP_MISSION_AUTORECOVER", "").strip().lower() == "off":
        print("autorecover: off (CPP_MISSION_AUTORECOVER=off)")
        return 0
    now, memo = _now(), _load(MEMO, {})
    acts = plan(records(), memo, now)
    for act in acts:
        if a.dry_run:
            print("DRY", json.dumps(act))
            continue
        try:
            res = execute(act, memo, now)
        except Exception as exc:  # noqa: BLE001 -- one mission's failure must not stop the others
            res = {"ok": False, "why": f"{type(exc).__name__}: {exc}"}
        _log({**act, **res})
        print(act["kind"], act["mission"], json.dumps(res))
    if not a.dry_run:
        _save(MEMO, memo)
    if not acts:
        print("autorecover: nothing to do")
    return 0


if __name__ == "__main__":
    sys.exit(main())
