"""UAEF W4 backpressure: how many durable jobs may run at once on this host (05-CONTEXT C1-C4).

  cap = max(0, min(cpu_count - 1, floor((available_mb - floor_mb) / per_job_mb)))

RAM is read only through tools/resource_admission.read_available_mb (looked up at call time so a test can
patch it; there is no second RAM reader here). An unreadable reading or an unknown cpu_count gives cap 0:
an instrument that cannot see never admits. CPP_RESOURCE_ADMISSION=off skips the RAM term only; the CPU cap
still holds (C4).

admit() first releases ADMITTED reservations older than admitted_ttl_s (measured from the job's latest event
into ADMITTED), so a claimer that died cannot pin a slot, then moves QUEUED jobs to ADMITTED in created
order while RUNNING + ADMITTED < cap, asking resource_admission.refusal() per admission. A refusal leaves the
job QUEUED with an event naming the verdict; it is never silent (C2).
"""
from __future__ import annotations

import math
import os

from . import router
from .store import ADMITTED, QUEUED, RUNNING

# --- mutation-drill switches (tests only) --------------------------------------------------
_ENFORCE_CAP = True    # False ignores the cap
_ONLY_TIGHTEN = True   # W6 drill V-DJ-PRIOR-MUT-LOOSEN: False lets a learned per_job_mb LOWER the configured one
_NOTE_GLOBAL_DEFERRAL = True  # W7 D0 (05 W3) drill V-DJ-ROUTE-MUT-GLOBAL-DEFERRAL: False leaves a global deferral silent
_REFUSE_ON_RAM = True  # W7 fault 11 drill V-DJ-ADV-MUT-RAM-REFUSAL: False never asks for a RAM refusal (no event)

ESCAPE_HINT = "CPP_RESOURCE_ADMISSION=off skips the RAM term (the CPU cap still holds)"
REMOTE_WORKER_PREFIX = "remote:"  # RemoteAdapter's claim worker (adapters/remote.py); never a local slot


def is_remote_worker(worker) -> bool:
    """True for a `remote:<host>` claim worker. admit() skips these when counting local slots, and
    tools/job.py refuses them on the inline path, through this one predicate so the two rules cannot drift."""
    return str(worker or "").startswith(REMOTE_WORKER_PREFIX)


def _ra():
    from tools import resource_admission
    return resource_admission


def _number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v


def _learned_per_job(store, env, reasons: list) -> tuple[float | None, str | None]:
    """(learned MB, source) from the active SUFFICIENT resource prior (W6 D5), or (None, None)."""
    if store is None:
        return None, None
    if router.priors_off(env):
        reasons.append(f"{router.PRIORS_ENV}=off: resource prior ignored")
        return None, None
    try:
        p = store.active_resource_prior()
    except Exception as exc:  # noqa: BLE001 -- an unreadable prior table is a reason, never a crash
        reasons.append(f"resource prior unreadable ({exc.__class__.__name__}): configured per_job_mb used")
        return None, None
    if p is None or not _number(p.get("value")) or p["value"] <= 0:
        return None, None
    return float(p["value"]), f"prior v{p['version']} n={p['n']} ({p['cls']})"


def cap(*, reader=None, cpu_count=None, profile=None, config=None, store=None, env=None) -> dict:
    ra = _ra()
    cfg = config if config is not None else router.load_config()[0]
    configured = cfg.get("per_job_mb", router.DEFAULTS["per_job_mb"])
    cpus = cpu_count if cpu_count is not None else os.cpu_count()
    floor = ra.floor_mb(profile)
    reasons: list[str] = []
    learned, learned_src = _learned_per_job(store, env, reasons)
    # W6 D5 monotone-safe: a learned footprint may only TIGHTEN admission (raise per_job_mb), never loosen it.
    if learned is not None and _ONLY_TIGHTEN:
        per_job = max(configured, learned)
    elif learned is not None:  # drill V-DJ-PRIOR-MUT-LOOSEN only
        per_job = learned
    else:
        per_job = configured
    source = learned_src if (learned is not None and per_job == learned and per_job != configured) else "config"
    if learned is not None:
        reasons.append(f"per_job_mb = max(configured {configured}, learned {learned:g}) = {per_job:g} ({source})")
    info = {"cap": 0, "cpu_count": cpus, "available_mb": None, "floor_mb": floor, "per_job_mb": per_job,
            "per_job_mb_configured": configured, "per_job_mb_learned": learned, "per_job_source": source,
            "ram_term": None, "ram_source": None, "reasons": reasons}
    if not isinstance(cpus, int) or cpus < 1:
        reasons.append("cpu_count unknown: cap 0")
        return info
    if ra.switch_off():
        info["cap"] = max(0, cpus - 1)
        reasons.append(f"CPP_RESOURCE_ADMISSION=off: RAM term skipped; cap = cpu {cpus} - 1 = {info['cap']}")
        return info
    try:
        reading = (reader or ra.read_available_mb)()
    except Exception as exc:  # noqa: BLE001 -- a reader that raises is an unreadable reading, cap 0
        reading = {"available_mb": None, "source": f"reader raised {exc.__class__.__name__}"}
    mb = reading.get("available_mb") if isinstance(reading, dict) else None
    info["ram_source"] = reading.get("source") if isinstance(reading, dict) else "unreadable"
    if not _number(mb) or mb < 0:
        reasons.append(f"available RAM unreadable ({info['ram_source']}): cap 0")
        return info
    info["available_mb"] = round(float(mb), 1)
    info["ram_term"] = math.floor((mb - floor) / per_job)
    info["cap"] = max(0, min(cpus - 1, info["ram_term"]))
    reasons.append(f"cap = max(0, min(cpu {cpus} - 1, floor(({mb:.0f} - {floor}) / {per_job}))) = {info['cap']}"
                   f" ({info['ram_source']})")
    return info


def _release_stale(store, ttl: float, actor: str) -> list[str]:
    now = store.clock()
    released = []
    for job in store.list(states=[ADMITTED]):
        row = store.con.execute("SELECT at FROM event WHERE job_id=? AND to_state=? ORDER BY seq DESC LIMIT 1",
                                (job["job_id"], ADMITTED)).fetchone()
        if row is not None and now - row["at"] > ttl:
            store.transition(job["job_id"], QUEUED, actor=actor,
                             reason=f"admission reservation older than {ttl:g} s released")
            released.append(job["job_id"])
    return released


def admit(store, *, job_ids=None, reader=None, cpu_count=None, profile=None, actor: str = "admission",
          config=None, env=None) -> dict:
    ra = _ra()
    cfg = config if config is not None else router.load_config()[0]
    released = _release_stale(store, float(cfg.get("admitted_ttl_s", router.DEFAULTS["admitted_ttl_s"])), actor)
    info = cap(reader=reader, cpu_count=cpu_count, profile=profile, config=cfg, store=store, env=env)
    # A job running on a remote host (worker `remote:<host>`, UAEF W5) uses none of the local RAM/CPU this cap
    # protects, so it never holds a local slot (06-PLAN-CHECK W1).
    local_running = [j for j in store.list(states=[RUNNING]) if not is_remote_worker(j.get("worker"))]
    busy = len(local_running) + len(store.list(states=[ADMITTED]))
    queued = store.list(states=[QUEUED])
    if job_ids is not None:
        wanted = set(job_ids)
        queued = [j for j in queued if j["job_id"] in wanted]
    admitted, refused, deferred = [], [], []
    for i, job in enumerate(queued):
        jid = job["job_id"]
        if _ENFORCE_CAP and busy >= info["cap"]:
            verdict = ra.refusal(profile, reader=reader) if _REFUSE_ON_RAM else None
            if verdict is not None:  # the RAM floor is what closed the cap: name that verdict, never a bare "full"
                store.note(jid, actor, f"admission refused: {verdict['verdict']} available_mb {verdict['available_mb']}"
                                       f" floor_mb {verdict['floor_mb']}; " + "; ".join(info["reasons"]))
                refused.append({"job_id": jid, **verdict})
                break
            deferred = [j["job_id"] for j in queued[i:]]
            if job_ids is not None:
                for d in deferred:
                    store.note(d, actor, f"admission deferred: cap {info['cap']} full (running + admitted = {busy}); "
                                         + "; ".join(info["reasons"]))
            elif _NOTE_GLOBAL_DEFERRAL and deferred:
                # 05-VERIFICATION W3: a global admit names the deferral too, on the FIRST deferred job only (one
                # event per admit, never one per queued job).
                store.note(deferred[0], actor, f"admission deferred: cap {info['cap']} full (running + admitted = "
                                               f"{busy}); {len(deferred)} queued job(s) deferred; "
                                               + "; ".join(info["reasons"]))
            break
        verdict = ra.refusal(profile, reader=reader) if _REFUSE_ON_RAM else None
        if verdict is not None:
            store.note(jid, actor, f"admission refused: {verdict['verdict']} available_mb {verdict['available_mb']}"
                                   f" floor_mb {verdict['floor_mb']}")
            refused.append({"job_id": jid, **verdict})
            break
        store.transition(jid, ADMITTED, actor=actor, reason=f"admitted under cap {info['cap']}")
        admitted.append(jid)
        busy += 1
    return {**info, "busy": busy, "admitted": admitted, "refused": refused, "deferred": deferred,
            "released": released}
