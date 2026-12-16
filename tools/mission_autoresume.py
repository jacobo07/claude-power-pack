"""Auto-resume of stopped missions (spec vault/specs/mission-autoresume.md).

One more pass of the existing 5-minute sweep (`gsd_mission.supervise`). A mission HALTED for at least DELAY_S on a
plane mechanism (the iteration cap) is renewed under the Owner's unchanged ceilings; every other stop is ledgered and
notified, never resumed. Kill switch CPP_MISSION_AUTORESUME=off.

Measured origin (2026-11-10, GEX44 m-f27c61b9e75c): an iteration-cap halt was refused renewal against the AUTO envelope
(23.2M) while the Owner had granted 160M, the refusal reached no ledger and no person, and the mission sat 3 h 46 min.
"""
from __future__ import annotations

import os
import re
import time

DELAY_S = 300              # the Owner's "5 minutos"
MAX_AGE_S = 24 * 3600      # older halts are history, not stops to resume
MIN_WALL_LEFT_S = 15 * 60  # a successor with less wall than this cannot do a unit of work
_ITER_RE = re.compile(r"budget: iterations \d+ >= max \d+")
# spec mission-autoresume-v2 (Owner 2026-12-10 "haz que ... no vuelva a pasar nunca"): plane-made stops that durable
# state answers. Measured on the HAPE lineage: a unit-lease DEFER halt (~1 h) and an EXECUTOR_STALL hold (13 h).
LEASE_MARK = "the unit lease cannot fund another epoch"
STALL_MARK = "autoresume: stall hold"
_STALL_BOUNDARY_RE = re.compile(r"no materially different strategy known for EXECUTOR_(STALL|OVERRUN)")
HALT_EVENTS = ("mission_halted", "unit_lease_exhausted")
MECH_PER_DAY = 3           # R5: mechanical auto-renewals per lineage per 24 h
# refusals that say an instrument did not answer, not that the mission may not continue
_TRANSIENT_RE = re.compile(r"GSD answered (UNAVAILABLE|None)|goal check failed")


def enabled() -> bool:
    return (os.environ.get("CPP_MISSION_AUTORESUME") or "").strip().lower() != "off"


def classify(reason: str) -> str | None:
    """None when the halt is resumable by the plane; else why it belongs to the Owner."""
    r = reason or ""
    if r.startswith("owner:") or r.startswith("Owner"):
        return f"the Owner stopped it: {r[:200]}"
    if "older than" in r:
        return f"the wall clock is spent (Owner ceiling): {r[:200]}"
    if LEASE_MARK in r or r.startswith(STALL_MARK):
        return None   # v2 R2/R3: the plane's own lease or stall breaker, with Owner authority left
    if "owner BLOCKED" in r and not _ITER_RE.search(r):
        return f"the worker was waiting on a human: {r[:200]}"
    # "owner BLOCKED and budget: iterations N >= max N" resumes (2026-11-13, S30T m-2e14179c5b6a): the cap halted the
    # mission BEFORE the Owner Escalation Gate could judge the worker's question. The successor re-asks it there, and
    # an Owner-class question parks it nonterminal (surface_blocked) instead of leaving it terminal.
    if _ITER_RE.search(r):
        return None
    return f"not a plane-mechanism stop: {r[:200]}"


def _last_halt(events: list[dict]) -> dict | None:
    rows = [e for e in events if e.get("event") in HALT_EVENTS]
    return rows[-1] if rows else None


def _ts(row: dict) -> float | None:
    from datetime import datetime
    try:
        return datetime.fromisoformat(str(row["ts"]).replace("Z", "+00:00")).timestamp()
    except Exception:  # noqa: BLE001 -- an unreadable time is not "old enough"
        return None


def wall_left_s(rec: dict, now: float, default_hours: float) -> float:
    mh = float(rec.get("max_hours") or default_hours)
    used = now - float(rec.get("created_at") or now) - int(rec.get("waited_s") or 0)
    return mh * 3600 - used


def decide(rec: dict, halt: dict, now: float, *, why_not, default_hours: float, reserve) -> tuple[dict | None, str | None]:
    """(basis for renew_mission, None) to resume, or (None, refusal reason)."""
    why = classify(halt.get("reason") or "")
    if why:
        return None, why
    if rec.get("owner_hold"):
        return None, f"owner hold: {(rec['owner_hold'] or {}).get('reason')}"
    left = wall_left_s(rec, now, default_hours)
    if left < MIN_WALL_LEFT_S:
        return None, f"wall nearly spent: {max(0, int(left))} s of the Owner's {rec.get('max_hours')} h left"
    basis = dict(rec, max_hours=round(left / 3600, 2))
    auth = rec.get("lineage_authority_tokens") or rec.get("authority_tokens")
    if rec.get("token_estimate_src") in ("auto", "amr") and auth:
        budget = int(auth) - int(reserve(rec))
        basis.update(token_estimate=budget, lineage_token_budget=budget, token_estimate_src="authority")
    refusal = why_not(basis, halt.get("reason") or "")
    if refusal:
        return None, refusal
    return basis, None


def autoresume_pass(now: float | None = None, *, gm=None, lr=None, gsd_status=None, notify=None) -> list[dict]:
    """Decide every recent HALTED mission once. Returns sweep rows. Never raises."""
    if not enabled():
        return []
    now = time.time() if now is None else now
    if gm is None:
        import gsd_mission as gm  # noqa: PLC0415
    if lr is None:
        import gsd_long_run as lr  # noqa: PLC0415
    import mission_spend as ms  # noqa: PLC0415
    if notify is None:
        import mission_remedies as mr  # noqa: PLC0415
        notify = mr.notify_incident
    rows: list[dict] = []
    try:
        missions = gm.all_missions()
    except Exception as exc:  # noqa: BLE001
        lr.ledger_append("autoresume", "autoresume_error", why=f"{type(exc).__name__}: {exc}"[:300])
        return [{"mission_id": "autoresume", "action": "autoresume", "status": "ERROR"}]
    succeeded = {m.get("renewed_from") for m in missions if m.get("renewed_from")}
    # v2 perf: one ledger parse per pass. Measured 2026-12-10 on GEX44: 69 MB ledger, 1.2 s per ledger_events(mid),
    # 711 HALTED records -> ~14 min per pass when every record re-read the whole file.
    index = events_index(lr)
    for rec in missions:
        mid = rec.get("mission_id")
        if rec.get("state") != gm.HALTED or mid in succeeded:
            continue
        try:
            events = index.get(mid, []) if index is not None else lr.ledger_events(mid)
            halt = _last_halt(events)
            at = _ts(halt) if halt else None
            if at is None or not (DELAY_S <= now - at <= MAX_AGE_S):
                continue
            key = f"autoresume:{halt.get('seq')}"
            if any(e.get("event") in ("autoresume_renewed", "autoresume_refused") and e.get("key") == key
                   for e in events):
                # refused once: keep trying to deliver the notice (bounded inside notify_incident), decide nothing anew
                prior = next((e for e in events if e.get("event") == "autoresume_refused" and e.get("key") == key), None)
                if prior and prior.get("notified") is not False:
                    notify(mid, key, f"stopped and NOT auto-resumed: {prior.get('reason')}")
                continue
            wd = gm.live_root(rec)

            def why_not(basis, reason, _wd=wd, _rec=rec):
                st = (gsd_status or gm._supervise_gsd_status)(_wd, workstream=_rec.get("workstream"))
                return gm._renewal_why_not(basis, reason, st, _wd)

            basis, refusal = decide(rec, halt, now, why_not=why_not,
                                    default_hours=float(getattr(gm.lr, "DEFAULT_MAX_HOURS", 24)),
                                    reserve=ms.closeout_reserve)
            if refusal is None and is_mechanical(halt.get("reason") or ""):
                refusal = mech_cap_refusal(rec, now, gm=gm, lr=lr, missions=missions, index=index)
            # capsule-v2: only the key the halt itself decided to hand on (continuity), never the record's own key,
            # which belongs to the predecessor and may be retired (review 2026-11-10, HIGH). Checked and used as one value.
            ck = (rec.get("continuity") or {}).get("capsule_key") if rec.get("rollover_protocol") else None
            if refusal is None and rec.get("rollover_protocol") and not ck:
                refusal = "capsule-v2 mission whose halt handed on no capsule: a renewal would be silently legacy"
            if refusal and _TRANSIENT_RE.search(refusal):
                # an instrument that did not answer decides nothing: re-decided on the next pass until MAX_AGE_S
                rows.append({"mission_id": mid, "action": "autoresume", "status": "retry", "why": refusal[:200]})
                continue
            if refusal and refusal.startswith("singleflight:"):
                # another live mission already carries this goal: the work is not stopped, so no notice (field dry
                # run 2026-11-10: m-9444639a3c78 was superseded by m-ea861dcb4d2e)
                lr.ledger_append(mid, "autoresume_refused", mission_id=mid, key=key, reason=refusal[:400],
                                 notified=False)
                rows.append({"mission_id": mid, "action": "autoresume", "status": "superseded"})
                continue
            if refusal:
                lr.ledger_append(mid, "autoresume_refused", mission_id=mid, key=key, reason=refusal[:400])
                notify(mid, key, f"stopped and NOT auto-resumed: {refusal[:400]}")
                rows.append({"mission_id": mid, "action": "autoresume", "status": "refused", "why": refusal[:200]})
                continue
            ck = (rec.get("continuity") or {}).get("capsule_key") if rec.get("rollover_protocol") else None
            new = gm.renew_mission(basis, now=now, capsule_key=ck,
                                   continuity_from={"mission_id": mid, "kind": "autoresume"})
            lr.ledger_append(mid, "autoresume_renewed", mission_id=mid, key=key, successor=new["mission_id"],
                             max_hours=basis.get("max_hours"), lineage_token_budget=new.get("lineage_token_budget"),
                             reason=(halt.get("reason") or "")[:200])
            rows.append({"mission_id": mid, "action": "autoresume", "status": "renewed",
                         "successor": new["mission_id"]})
            succeeded.add(mid)
            if is_mechanical(halt.get("reason") or ""):
                notify(mid, key, f"auto-resumed as {new['mission_id']} (plane stop, Owner ceilings unchanged): "
                                 f"{(halt.get('reason') or '')[:300]}")
        except Exception as exc:  # noqa: BLE001 -- one bad record never stops the pass
            lr.ledger_append(mid, "autoresume_error", mission_id=mid, why=f"{type(exc).__name__}: {exc}"[:300])
            rows.append({"mission_id": mid, "action": "autoresume", "status": "ERROR"})
    if holds_enabled():
        rows = rows + stall_hold_pass(now, missions=missions, succeeded=succeeded, gm=gm, lr=lr, ms=ms,
                                      gsd_status=gsd_status, notify=notify, index=index)
    return rows


# ---------------------------------------------------------------- spec mission-autoresume-v2 (R2, R3, R5)


def holds_enabled() -> bool:
    """R3 alone can be switched off; CPP_MISSION_AUTORESUME=off (enabled()) still stops everything."""
    return (os.environ.get("CPP_AUTORESUME_HOLDS") or "").strip().lower() != "off"


def is_mechanical(reason: str) -> bool:
    r = reason or ""
    return LEASE_MARK in r or r.startswith(STALL_MARK)


def _lineage_members(rec: dict, missions: list[dict]) -> list[str]:
    lid = rec.get("lineage_id") or rec.get("mission_id")
    return [m.get("mission_id") for m in missions if (m.get("lineage_id") or m.get("mission_id")) == lid]


def events_index(lr) -> dict | None:
    """{mission_id: [rows]} from ONE ledger read; None when the ledger cannot be read whole (callers fall back)."""
    try:
        idx: dict = {}
        for row in lr.ledger_events(None):
            idx.setdefault(row.get("session_id"), []).append(row)
        return idx
    except Exception:  # noqa: BLE001
        return None


def mech_cap_refusal(rec: dict, now: float, *, gm, lr, missions: list[dict] | None = None,
                     index: dict | None = None) -> str | None:
    """R5: at most MECH_PER_DAY mechanical auto-renewals per lineage in 24 h; the next one is a person's."""
    if missions is None:
        missions = gm.all_missions()
    n = 0
    for mid in _lineage_members(rec, missions):
        for e in (index.get(mid, []) if index is not None else lr.ledger_events(mid)):
            if e.get("event") == "autoresume_renewed" and is_mechanical(str(e.get("reason") or "")):
                at = _ts(e)
                if at is not None and now - at <= 24 * 3600:
                    n += 1
    if n >= MECH_PER_DAY:
        return (f"mechanical auto-renewal cap {MECH_PER_DAY}/24 h reached for lineage "
                f"{rec.get('lineage_id') or rec.get('mission_id')}: the stop recurs, it needs a person")
    return None


def _stall_boundary(events: list[dict]) -> dict | None:
    """The last EXECUTOR_STALL/OVERRUN owner boundary with no hold release after it, else None."""
    last = None
    for e in events:
        ev = e.get("event")
        text = str(e.get("reason") or e.get("why") or "")
        if ev == "recovery_boundary" and _STALL_BOUNDARY_RE.search(text):
            last = e
        elif ev == "owner_hold_released":
            last = None
    return last


def _committed_since(wd, since: float, counts_as_work=None) -> bool | None:
    """Did a commit at or after `since` change WORK (gsd_mission._counts_as_work: not STATE, RESUMPTION, progress or
    hand-off logs)? None = could not be asked. Plan B: hand-off-only commits are not progress."""
    import subprocess  # noqa: PLC0415
    if counts_as_work is None:
        import gsd_mission as _g  # noqa: PLC0415
        counts_as_work = _g._counts_as_work
    try:
        r = subprocess.run(["git", "-C", str(wd), "log", f"--since=@{int(since)}", "--name-only", "--format="],
                           capture_output=True, text=True, timeout=30)
        if r.returncode != 0:
            return None
        return any(counts_as_work(p) for p in r.stdout.splitlines() if p.strip())
    except Exception:  # noqa: BLE001
        return None


def stall_hold_pass(now: float, *, missions: list[dict], succeeded: set, gm, lr, ms, gsd_status=None,
                    notify=None, sessions=None, index: dict | None = None) -> list[dict]:
    """R3: a RUNNING mission parked on the cost breaker's EXECUTOR_STALL/OVERRUN owner boundary, worker dead, renews
    ONCE per boundary when this attempt committed something (real progress the stall budget could not see, e.g. a model
    download outside the work tree). An attempt with no commit stays parked and is notified. Never raises."""
    rows: list[dict] = []
    for rec in missions:
        mid = rec.get("mission_id")
        hold = rec.get("owner_hold") or {}
        if rec.get("state") != "RUNNING" or mid in succeeded or not hold:
            continue
        if not str(hold.get("reason") or "").startswith("cost breaker"):
            continue   # only holds the breaker made; an Owner's hold is never touched
        try:
            events = index.get(mid, []) if index is not None else lr.ledger_events(mid)
            b = _stall_boundary(events)
            at = _ts(b) if b else None
            if at is None or not (DELAY_S <= now - at <= MAX_AGE_S):
                continue
            key = f"autoresume-stall:{b.get('seq') or b.get('ts')}"
            if any(e.get("event") in ("autoresume_renewed", "autoresume_refused") and e.get("key") == key
                   for e in events):
                continue
            if sessions is None:
                sessions = gm.host_sessions()
            verdict, evidence = gm.liveness(rec.get("owner"), sessions)
            if verdict != "DEAD":
                rows.append({"mission_id": mid, "action": "autoresume", "status": "retry",
                             "why": f"stall hold, worker {verdict}: {evidence}"[:200]})
                continue
            wd = gm.live_root(rec)
            reason = (f"{STALL_MARK}: {str(b.get('reason') or b.get('why') or '')[:160]}; "
                      f"breaker: {str(hold.get('reason'))[:160]}")
            basis_rec = dict(rec, owner_hold=None)

            def why_not(basis, why, _wd=wd, _rec=rec):
                st = (gsd_status or gm._supervise_gsd_status)(_wd, workstream=_rec.get("workstream"))
                return gm._renewal_why_not(basis, why, st, _wd)

            basis, refusal = decide(basis_rec, {"reason": reason}, now, why_not=why_not,
                                    default_hours=float(getattr(gm.lr, "DEFAULT_MAX_HOURS", 24)),
                                    reserve=ms.closeout_reserve)
            if refusal is None and rec.get("rollover_protocol") and not (rec.get("continuity") or {}).get("capsule_key"):
                refusal = "capsule-v2 mission whose stop handed on no capsule: a renewal would be silently legacy"
            if refusal is None:
                moved = _committed_since(wd, float(rec.get("created_at") or 0))
                if moved is None:
                    rows.append({"mission_id": mid, "action": "autoresume", "status": "retry",
                                 "why": "stall hold: the work tree's last commit could not be read"})
                    continue
                if not moved:
                    refusal = ("stall with no commit in this attempt: a fresh stall budget would buy the same stall "
                               "(it needs a person or a different strategy)")
            if refusal is None:
                refusal = mech_cap_refusal(rec, now, gm=gm, lr=lr, missions=missions)
            if refusal and _TRANSIENT_RE.search(refusal):
                rows.append({"mission_id": mid, "action": "autoresume", "status": "retry", "why": refusal[:200]})
                continue
            if refusal:
                lr.ledger_append(mid, "autoresume_refused", mission_id=mid, key=key, reason=refusal[:400])
                if notify:
                    notify(mid, key, f"held and NOT auto-resumed: {refusal[:400]}")
                rows.append({"mission_id": mid, "action": "autoresume", "status": "refused", "why": refusal[:200]})
                continue
            new = gm.renew_mission(basis, now=now, continuity_from={"mission_id": mid, "kind": "autoresume-stall"})
            lr.ledger_append(mid, "autoresume_renewed", mission_id=mid, key=key, successor=new["mission_id"],
                             max_hours=basis.get("max_hours"), lineage_token_budget=new.get("lineage_token_budget"),
                             reason=reason[:200])
            gm.transition(mid, expect_epoch=rec["epoch"], expect_state=rec["state"], event="autoresume_superseded",
                          now=now, state=gm.HALTED, pending=None,
                          reason=f"{STALL_MARK}: superseded by {new['mission_id']}")
            succeeded.add(mid)
            if notify:
                notify(mid, key, f"auto-resumed as {new['mission_id']} after a stall hold (this attempt committed "
                                 f"work; Owner ceilings unchanged): {reason[:300]}")
            rows.append({"mission_id": mid, "action": "autoresume", "status": "renewed", "successor": new["mission_id"],
                         "class": "stall_hold"})
        except Exception as exc:  # noqa: BLE001 -- one bad record never stops the pass
            lr.ledger_append(mid, "autoresume_error", mission_id=mid, why=f"stall: {type(exc).__name__}: {exc}"[:300])
            rows.append({"mission_id": mid, "action": "autoresume", "status": "ERROR"})
    return rows

