#!/usr/bin/env python
"""V-TOPUP-* gates for tools/mission_topup.py (spec vault/specs/mission-auto-topup.md).

Hermetic: state goes to a temp dir before import; progress is judged on a real throw-away git repo; the worker
wake and the notification are injected. Every refusal has a paired control that grants.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="mission-topup-test-")
os.environ["GSD_LONG_RUN_STATE_DIR"] = TMP
os.environ["GSD_LONG_RUN_SESSIONS_DIR"] = str(Path(TMP) / "sessions")
os.environ["GSD_AUTORUN_MARKER_DIR"] = TMP
os.environ["CPP_CLAUDE_JOBS_DIR"] = str(Path(TMP) / "jobs")
os.environ["GSD_LONG_RUN_PROJECTS_DIR"] = str(Path(TMP) / "projects")
os.environ["CPP_RESOURCE_ADMISSION"] = "off"
os.environ["CPP_MISSION_ACCOUNT_ADMISSION"] = "off"  # account quota: covered by test_mission_account_admission
os.environ.pop("CPP_MISSION_AUTO_TOPUP", None)
os.environ.pop("TELEGRAM_BOT_TOKEN", None)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gsd_mission as gm  # noqa: E402
import mission_topup as mt  # noqa: E402

passes = fails = 0
NOW = 1_800_000_000.0
TRIP = "cost breaker (mission authority): processed 119,000,000 >= authority 120,000,000 minus closeout reserve"


def check(gate, cond, ev=""):
    global passes, fails
    if cond:
        passes += 1
        print(f"PASS {gate} {ev}")
    else:
        fails += 1
        print(f"FAIL {gate} {ev}")


GIT = gm.resolve_exe("git") or "git"


def git(repo, *args):
    subprocess.run([GIT, "-C", repo, *args], check=True, capture_output=True)


def new_repo(name):
    repo = Path(TMP) / name
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.email", "t@t")
    git(repo, "config", "user.name", "t")
    commit(repo, "README.md", "x")
    return str(repo)


def commit(repo, rel, text):
    p = Path(repo) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", f"edit {rel}")


woken = []


def decide(mid, text, decision_id=None):
    woken.append((mid, decision_id, text))
    return {"woke": True}


sent = []


def sender(text):
    sent.append(text)
    return "sent"


def mission(name, hold_reason=TRIP, kind="cost"):
    repo = new_repo(name)
    mid = f"m-{name}"
    gm.create(repo, "/gsd-autonomous", mission_id=mid, now=NOW)
    mt.budget(mid, "120M", 3, "40M", reason="test", now=NOW)
    return mid, repo


def trip(mid, reason=TRIP, kind="cost", at=None):
    gm.set_owner_hold(mid, reason, now=at or NOW + len(woken) + len(sent) + 10, kind=kind)


def main() -> int:
    # parse
    check("V-TOPUP-PARSE", mt.parse_tokens("40M") == 40_000_000 and mt.parse_tokens("1.5m") == 1_500_000
          and mt.parse_tokens("800K") == 800_000, "40M/1.5m/800K")
    try:
        mt.parse_tokens("lots")
        check("V-TOPUP-PARSE-REFUSE", False, "accepted 'lots'")
    except ValueError:
        check("V-TOPUP-PARSE-REFUSE", True)

    # budget sets the Owner authority and the policy
    mid, repo = mission("grant")
    rec = gm.load(mid)
    pol = mt.load_policy(mid)
    check("V-TOPUP-BUDGET", rec.get("authority_tokens") == 120_000_000 and pol["max_topups"] == 3
          and pol["step"] == 40_000_000 and pol["last_head"], f"auth={rec.get('authority_tokens')}")

    # control: progress since base -> grant, release, wake
    commit(repo, "src/a.ts", "a")
    trip(mid)
    r = mt.sweep_one(mid, now=NOW + 100, decide_fn=decide, sender=sender)
    rec = gm.load(mid)
    check("V-TOPUP-GRANT", r["action"] == "grant" and rec.get("authority_tokens") == 160_000_000
          and not rec.get("owner_hold") and woken and woken[-1][1] == "TOPUP1", f"{r} auth={rec.get('authority_tokens')}")

    # refusal: tripped again with no commit since the grant -> held, notified once
    trip(mid)
    n_woken = len(woken)
    r = mt.sweep_one(mid, now=NOW + 200, decide_fn=decide, sender=sender)
    rec = gm.load(mid)
    check("V-TOPUP-NO-PROGRESS", r["action"] == "refuse" and rec.get("owner_hold")
          and rec.get("authority_tokens") == 160_000_000 and len(woken) == n_woken and len(sent) == 1, r["why"])
    mt.sweep_one(mid, now=NOW + 300, decide_fn=decide, sender=sender)
    check("V-TOPUP-NOTIFY-ONCE", len(sent) == 1, f"sent={len(sent)}")

    # refusal: bookkeeping-only commit is not progress
    commit(repo, ".planning/STATE.md", "moved")
    r = mt.sweep_one(mid, now=NOW + 400, decide_fn=decide, sender=sender)
    check("V-TOPUP-BOOKKEEPING", r["action"] == "refuse" and gm.load(mid).get("owner_hold"), r["why"])

    # control for the same hold: real work now -> grant 2
    commit(repo, "src/b.ts", "b")
    r = mt.sweep_one(mid, now=NOW + 500, decide_fn=decide, sender=sender)
    check("V-TOPUP-GRANT-2", r["action"] == "grant" and gm.load(mid).get("authority_tokens") == 200_000_000, r["why"])

    # exhaustion: grant 3, then a 4th trip with progress is refused
    commit(repo, "src/c.ts", "c")
    trip(mid)
    mt.sweep_one(mid, now=NOW + 600, decide_fn=decide, sender=sender)
    commit(repo, "src/d.ts", "d")
    trip(mid)
    r = mt.sweep_one(mid, now=NOW + 700, decide_fn=decide, sender=sender)
    check("V-TOPUP-EXHAUSTED", r["action"] == "refuse" and "exhausted" in r["why"]
          and gm.load(mid).get("authority_tokens") == 240_000_000, r["why"])

    # holds this module does not own are untouched, even with progress
    for gate, reason, kind in (
            ("V-TOPUP-IGNORE-DEFAULT-CEILING", "cost breaker: processed 17,058,129 > default policy ceiling", "cost"),
            ("V-TOPUP-IGNORE-STALL", "cost breaker: 9,000,000 processed since the work tree last changed", "cost"),
            ("V-TOPUP-IGNORE-OWNER-PAUSE", TRIP, "owner_stop")):
        m2, repo2 = mission(gate.lower().replace("_", "-")[8:])
        commit(repo2, "src/x.ts", "x")
        trip(m2, reason, kind)
        r = mt.sweep_one(m2, now=NOW + 800, decide_fn=decide, sender=sender)
        check(gate, r["action"] == "none" and gm.load(m2).get("owner_hold")
              and gm.load(m2).get("authority_tokens") == 120_000_000, r["why"])

    # no double grant: a pass that died after writing the grant is completed, never re-granted
    m3, repo3 = mission("crash")
    commit(repo3, "src/y.ts", "y")
    trip(m3)
    real_complete = mt._complete
    mt._complete = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("died mid-effect"))
    try:
        mt.sweep_one(m3, now=NOW + 900, decide_fn=decide, sender=sender)
    except RuntimeError:
        pass
    mt._complete = real_complete
    commit(repo3, "src/y2.ts", "work landed between the dead pass and the next one")
    r = mt.sweep_one(m3, now=NOW + 950, decide_fn=decide, sender=sender)
    pol3 = mt.load_policy(m3)
    check("V-TOPUP-NO-DOUBLE-GRANT", r["action"] == "resume" and len(pol3["grants"]) == 1
          and gm.load(m3).get("authority_tokens") == 160_000_000 and not gm.load(m3).get("owner_hold"), r["why"])

    # kill switch
    m4, repo4 = mission("kill")
    commit(repo4, "src/z.ts", "z")
    trip(m4)
    os.environ["CPP_MISSION_AUTO_TOPUP"] = "off"
    res = mt.sweep(now=NOW + 1000, decide_fn=decide, sender=sender)
    os.environ.pop("CPP_MISSION_AUTO_TOPUP")
    check("V-TOPUP-KILL-SWITCH", res[0]["why"] == "CPP_MISSION_AUTO_TOPUP=off" and gm.load(m4).get("owner_hold"))
    res = mt.sweep(now=NOW + 1100, decide_fn=decide, sender=sender)
    check("V-TOPUP-KILL-SWITCH-CONTROL", any(x.get("mission") == m4 and x["action"] == "grant" for x in res),
          str([x.get("action") for x in res]))

    # no channel: refusal says so instead of pretending (a test run never toasts: the state dir is redirected)
    check("V-TOPUP-NO-CHANNEL", mt.notify("x") == "no channel configured")
    # spec mission-unattended-continuity B: no Telegram -> the Windows toast; switch off -> no channel again
    shown = []
    got = mt.notify("hola", toaster=lambda t: shown.append(t) or "toast shown")
    check("V-TOPUP-TOAST-FALLBACK", got == "toast shown" and shown == ["hola"], f"{got} {shown}")
    saved_sd = os.environ.pop("GSD_LONG_RUN_STATE_DIR")
    try:
        os.environ["CPP_MISSION_NOTIFY_TOAST"] = "off"
        off = mt.toast_enabled()
        os.environ.pop("CPP_MISSION_NOTIFY_TOAST")
        on = mt.toast_enabled()
    finally:
        os.environ["GSD_LONG_RUN_STATE_DIR"] = saved_sd
    check("V-TOPUP-TOAST-SWITCH", off is False and on is (os.name == "nt") and mt.toast_enabled() is False,
          f"off={off} live={on} test-run={mt.toast_enabled()}")
    os.environ["TELEGRAM_BOT_TOKEN"], os.environ["TELEGRAM_CHAT_ID"] = "t", "c"
    try:
        tel = mt.notify("x", sender=lambda t: "telegram 200", toaster=lambda t: "toast shown")
    finally:
        os.environ.pop("TELEGRAM_BOT_TOKEN"), os.environ.pop("TELEGRAM_CHAT_ID")
    check("V-TOPUP-TELEGRAM-FIRST", tel == "telegram 200", tel)

    # suggest: open phases x rate
    sr = Path(TMP) / "sugg"
    (sr / ".planning").mkdir(parents=True)
    (sr / ".planning" / "ROADMAP.md").write_text(
        "- [x] **Phase 5: drift**\n- [ ] **Phase 6: history**\n- [ ] **Phase 7: quality**\n- [ ] Phase 8: crc\n",
        encoding="utf-8")
    s = mt.suggest(str(sr))
    check("V-TOPUP-SUGGEST", s["phases"] == 3 and s["authority"] == 120_000_000, str(s))
    s2 = mt.suggest(str(Path(TMP) / "nowhere"))
    check("V-TOPUP-SUGGEST-NO-ROADMAP", s2["phases"] == 3 and "assumed" in s2["basis"], s2["basis"])

    # addendum 2026-11-16: ceiling by default, commits-gated; 3x since Owner 2026-11-21 "x3" (was 2x)
    def bare(name, auth=None):
        repo = new_repo(name)
        mid = f"m-{name}"
        gm.create(repo, "/gsd-autonomous", mission_id=mid, now=NOW)
        if auth:
            gm.set_authority(mid, tokens=auth, now=NOW, reason="test")
        return mid, repo

    m5, _ = bare("derived")
    p5 = mt.budget(m5, "100M", None, "40M", reason="test", now=NOW)
    check("V-TOPUP-CEILING-DERIVED", p5["ceiling"] == 300_000_000 and p5["max_topups"] == 5
          and p5["step"] == 40_000_000, f"ceiling={p5['ceiling']} topups={p5['max_topups']}")
    t10 = mt.default_terms(10_000_000)
    check("V-TOPUP-CEILING-3X", t10["ceiling"] == 30_000_000, str(t10))

    m6, repo6 = bare("clip")
    mt.budget(m6, "100M", 5, "40M", reason="test", now=NOW, ceiling="150M")
    commit(repo6, "src/c1.ts", "1")
    trip(m6)
    mt.sweep_one(m6, now=NOW + 1200, decide_fn=decide, sender=sender)
    commit(repo6, "src/c2.ts", "2")
    trip(m6)
    r = mt.sweep_one(m6, now=NOW + 1300, decide_fn=decide, sender=sender)
    check("V-TOPUP-CEILING-CLIP", r["action"] == "grant" and gm.load(m6).get("authority_tokens") == 150_000_000,
          f"{r['action']} auth={gm.load(m6).get('authority_tokens')}")
    commit(repo6, "src/c3.ts", "3")
    trip(m6)
    r = mt.sweep_one(m6, now=NOW + 1400, decide_fn=decide, sender=sender)
    check("V-TOPUP-CEILING-REFUSE", r["action"] == "refuse" and "ceiling" in r["why"]
          and gm.load(m6).get("authority_tokens") == 150_000_000 and gm.load(m6).get("owner_hold"), r["why"])

    m7, repo7 = bare("adopt", auth=50_000_000)
    gm.bind_mission(m7, repo7, now=NOW)   # what arm/AMCR records: the root and its head at that moment
    commit(repo7, "src/w.ts", "work since arm")
    trip(m7)
    res = mt.sweep(now=NOW + 1500, decide_fn=decide, sender=sender)
    p7 = mt.load_policy(m7) or {}
    check("V-TOPUP-DEFAULT-ADOPT", p7.get("default") and p7.get("ceiling") == 150_000_000
          and gm.load(m7).get("authority_tokens") == 90_000_000 and not gm.load(m7).get("owner_hold"),
          f"policy={ {k: p7.get(k) for k in ('ceiling', 'step', 'max_topups', 'last_head')} } "
          f"res={[x for x in res if x.get('mission') == m7]}")

    m8, repo8 = bare("adopt-off", auth=50_000_000)
    commit(repo8, "src/w.ts", "work")
    trip(m8)
    os.environ["CPP_MISSION_TOPUP_DEFAULT"] = "off"
    mt.sweep(now=NOW + 1600, decide_fn=decide, sender=sender)
    os.environ.pop("CPP_MISSION_TOPUP_DEFAULT")
    check("V-TOPUP-DEFAULT-OFF", mt.load_policy(m8) is None and gm.load(m8).get("owner_hold")
          and gm.load(m8).get("authority_tokens") == 50_000_000, "kill switch kept it parked, no policy")

    # V-TOPUP-PREJUDGE (AMH R1, 2026-11-28): sweep_one runs git only when prejudge abstains. prejudge must never
    # contradict judge under ANY progress, must never grant, and must abstain on a grantable mission (else git, and
    # with it every grant, would be skipped). Pure: no repo, no ledger.
    hold = {"kind": "cost", "reason": TRIP, "set_at": 5.0}
    recs = [None, {"state": gm.COMPLETED}, {"state": gm.RUNNING},
            {"state": gm.RUNNING, "owner_hold": {"kind": "cost", "reason": "stall budget"}},
            {"state": gm.RUNNING, "owner_hold": hold, "authority_tokens": 10},
            {"state": gm.RUNNING, "owner_hold": hold, "authority_tokens": 999}]
    pols = [{"max_topups": 3, "grants": []}, {"max_topups": 1, "grants": [{"hold_set_at": 1.0}]},
            {"max_topups": 3, "grants": [{"hold_set_at": 5.0}]}, {"max_topups": 3, "grants": [], "ceiling": 500}]
    progs = [{"measured": False, "why": "x"}, {"measured": True, "progress": False, "commits": 0, "paths": 0},
             {"measured": True, "progress": True, "commits": 2, "paths": 3, "head": "h"}]
    bad = [(r, p, pr) for r in recs for p in pols for pr in progs
           if (v := mt.prejudge(r, p)) is not None and (v != mt.judge(r, p, pr) or v["action"] == "grant")]
    grantable = mt.prejudge(recs[4], pols[0])
    check("V-TOPUP-PREJUDGE", not bad and grantable is None
          and mt.judge(recs[4], pols[0], progs[2])["action"] == "grant", f"bad={bad[:2]} grantable={grantable}")

    print(f"TOPUP_PASS={passes}/{passes + fails}")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
