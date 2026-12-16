#!/usr/bin/env python
"""uaef_router_chooser.py -- the W7 chooser for tools/uaef_baseline.py (08-CONTEXT D3, benchmark X-prime).

The W0 instrument spawns an operator-named chooser with one JSON object on stdin,
{workload, median_ms, side_effect, idempotent}, and scores the single word it prints: sync, background or
durable_job. This chooser asks the durable-job router (modules/durable_job/router.py) and nothing else:

  1. router.decide(cls=router.UNKNOWN, job_class=<from the payload>, env=env) settles the two rules that do not
     depend on duration: the off switch (CPP_DURABLE_JOB=off -> sync) and durable-required (an effectful job class
     -> durable_job);
  2. otherwise the router's own duration rule, router.modality_for(median_ms / 1000, router.thresholds_for(
     router.UNKNOWN, cfg)) with cfg from router.load_config(), is applied to the MEASURED median. This is the same
     rule decide() applies to measured history; the measurement here is the instrument's own median.

Job class from the payload: side_effect "none" -> pure; otherwise idempotent true -> effectful-idempotent;
otherwise effectful-unsafe.

It never opens a job store: decide() gets no store, so neither measured history nor W6 learned priors play any part,
and the live store ~/.claude/state/durable_jobs.sqlite3 is out of reach. Importing the store module opens nothing.

CLI (the instrument's contract): JSON on stdin; prints only the word on stdout and the reasons on stderr; exit 0.
Malformed stdin or an invalid median exits 2 with nothing on stdout.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from modules.durable_job import router  # noqa: E402
from modules.durable_job.store import EFFECTFUL_IDEMPOTENT, EFFECTFUL_UNSAFE, PURE  # noqa: E402

WORDS = {router.SYNC: "sync", router.BACKGROUND: "background", router.DURABLE: "durable_job"}


def _job_class(payload: dict) -> str:
    if payload.get("side_effect") == "none":
        return PURE
    if payload.get("idempotent") is True:
        return EFFECTFUL_IDEMPOTENT
    return EFFECTFUL_UNSAFE


def choose(payload: dict, env=None) -> tuple[str, list[str]]:
    """(word, reasons). word is one of sync | background | durable_job. Raises ValueError on a bad payload."""
    if not isinstance(payload, dict):
        raise ValueError("payload is not a JSON object")
    med = payload.get("median_ms")
    if (not isinstance(med, (int, float)) or isinstance(med, bool) or not math.isfinite(med) or med < 0):
        raise ValueError(f"median_ms must be a real number >= 0, got {med!r}")
    job_class = _job_class(payload)
    route = router.decide(cls=router.UNKNOWN, job_class=job_class, env=env)
    reasons = [f"job_class {job_class} (side_effect={payload.get('side_effect')!r}, "
               f"idempotent={payload.get('idempotent')!r})"]
    if route.rule in ("off", "durable-required"):
        reasons += [f"router rule {route.rule}"] + list(route.reasons)
        return WORDS[route.modality], reasons
    cfg, cfg_reasons = router.load_config()
    th = router.thresholds_for(router.UNKNOWN, cfg)
    secs = med / 1000.0
    modality = router.modality_for(secs, th)
    reasons += cfg_reasons
    reasons.append(f"router duration rule on the measured median {secs:g} s: background_s {th['background_s']:g} s, "
                   f"durable_s {th['durable_s']:g} s (config {cfg['source']}) -> {modality}; no job store opened")
    return WORDS[modality], reasons


def main(argv=None) -> int:
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw)
        word, reasons = choose(payload)
    except (ValueError, TypeError) as exc:
        print(f"uaef_router_chooser: refused: {exc.__class__.__name__}: {str(exc)[:200]}", file=sys.stderr)
        return 2
    for r in reasons:
        print(r, file=sys.stderr)
    print(word)
    return 0


if __name__ == "__main__":
    sys.exit(main())
