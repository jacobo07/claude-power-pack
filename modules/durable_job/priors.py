"""UAEF W6: learned duration priors for the router, with provenance, a temporal held-out test and rollback.

Telemetry (07-CONTEXT D1), both real:
  * transcript calls -- Bash / PowerShell tool calls mined from Claude Code session transcripts through
    tools/transcript_events.py. Duration = tool_result timestamp minus the assistant tool_use timestamp.
    Backgrounded, interrupted or rejected, unpaired and negative-duration calls are excluded and counted.
  * store attempts -- finished durable-job attempts (lease_expired excluded and counted).
Only commands that classify into a configured class contribute; `unknown` never gets a prior.
Privacy: only class, a sha256 of the reader's REDACTED command text, value, timestamp and a source id (a
transcript basename or a job id, never a path) are stored. No command text is stored or reported.

Held-out test (D4): per class, samples sorted by time; the oldest 70% train, the newest 30% test, ties at the
boundary go to train, so every test timestamp is later than every train timestamp. The prior is the train
median, the baseline is the class `default_s`. BETTER = lower mean |ln(1+est) - ln(1+actual)| AND no lower
modality agreement; fewer than MIN_TEST test samples = INSUFFICIENT. The router uses BETTER priors only.

Versions (D2) are immutable rows in the durable-job store; exactly one is active; rollback re-activates the
version that was active before. `python tools/job.py priors build|show|eval|rollback`.
"""
from __future__ import annotations

import hashlib
import math
import random
import re
import statistics
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from . import router
from .store import DurableJobError

ESTIMATOR = "w6-median-temporal70-log1p/1"
TRAIN_FRACTION = 0.7
MIN_TEST = 5
DEFAULT_SINCE_DAYS = 30
TOOL_NAMES = ("Bash", "PowerShell")
BETTER, NOT_BETTER, INSUFFICIENT = "BETTER", "NOT_BETTER", "INSUFFICIENT"
VERDICTS = (BETTER, NOT_BETTER, INSUFFICIENT)
REPORT_SCHEMA = "uaef.priors.heldout/1"
SPLIT_TEXT = "temporal 70/30, ties to train"
METRICS = ["mae_log1p_s", "modality_agreement"]
DURATION, RESOURCE = "duration", "resource"
SOURCE_KINDS = ("transcript", "store")
EXCLUSION_KEYS = ("background", "interrupted", "unpaired", "unknown_class", "negative_duration", "lease_expired")
RESOURCE_MIN_N = 5
SUFFICIENT = "SUFFICIENT"
RESOURCE_VERDICTS = (SUFFICIENT, INSUFFICIENT)
REPORT_TEXT = {
    "better": "better: at least one class beat the static default on the held-out set",
    "not_better": "not better: no class beat the static default on the held-out set",
    "latency": "durations include permission and hook latency",
    "redacted": "classification ran on the reader's redacted command text, bounded to 300 characters",
    "sidechain": "subagent transcripts are excluded",
}

_TEMPORAL_SPLIT = True  # drill V-DJ-PRIOR-MUT-SHUFFLE: False shuffles before the cut (leakage)


@dataclass(frozen=True)
class Sample:
    key: str
    kind: str
    source_kind: str
    source_id: str
    cls: str
    cmd_sha256: str | None
    value: float
    at: float

    def row(self) -> dict:
        return {"sample_key": self.key, "kind": self.kind, "source_kind": self.source_kind,
                "source_id": self.source_id, "cls": self.cls, "cmd_sha256": self.cmd_sha256,
                "value": self.value, "at": self.at}


def sample_key(kind: str, source_kind: str, source_id: str, item_id: str) -> str:
    raw = "\x1f".join((kind, source_kind, source_id, item_id))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def _from_row(r: dict) -> Sample:
    return Sample(r["sample_key"], r["kind"], r["source_kind"], r["source_id"], r["cls"], r.get("cmd_sha256"),
                  float(r["value"]), float(r["at"]))


def _te():
    from tools import transcript_events
    return transcript_events


def _new_exclusions() -> dict:
    return {k: 0 for k in EXCLUSION_KEYS}


# ------------------------------------------------------------------------------- telemetry (D1)
def transcript_samples(files, cfg: dict, *, since=None) -> tuple[list[Sample], dict]:
    te = _te()
    samples: list[Sample] = []
    excl = _new_exclusions()
    for fp in files:
        fp = Path(fp)
        pending: dict = {}
        for ev in te.events_from_file(fp, te.ReadStats(), since=since):
            if ev.authority == te.ASSISTANT and ev.ts is not None:
                for tu in ev.tool_uses:
                    if tu.get("name") in TOOL_NAMES and tu.get("id"):
                        pending[tu["id"]] = (ev.ts, tu.get("command") or "", bool(tu.get("background")))
            elif ev.authority == te.TOOL_RESULT:
                for tr in ev.tool_results:
                    hit = pending.pop(tr.get("tool_use_id"), None)
                    if hit is None:
                        continue
                    ts, command, background = hit
                    if background or tr.get("backgrounded"):
                        excl["background"] += 1
                        continue
                    if tr.get("interrupted"):
                        excl["interrupted"] += 1
                        continue
                    if ev.ts is None:
                        excl["unpaired"] += 1
                        continue
                    cls = router.classify(command, cfg)
                    if cls == router.UNKNOWN:
                        excl["unknown_class"] += 1
                        continue
                    secs = (ev.ts - ts).total_seconds()
                    if secs < 0:
                        excl["negative_duration"] += 1
                        continue
                    samples.append(Sample(sample_key(DURATION, "transcript", fp.name, str(tr["tool_use_id"])),
                                          DURATION, "transcript", fp.name, cls,
                                          hashlib.sha256(command.encode("utf-8")).hexdigest(), secs,
                                          ts.timestamp()))
        excl["unpaired"] += len(pending)
    return samples, excl


def store_samples(store, cfg: dict) -> tuple[list[Sample], dict]:
    excl = _new_exclusions()
    out: list[Sample] = []
    rows = store.con.execute(
        "SELECT a.job_id, a.fence, a.started_at, a.ended_at, a.outcome, a.peak_rss_mb, j.payload FROM attempt a"
        " JOIN job j USING (job_id) WHERE a.ended_at IS NOT NULL ORDER BY a.started_at").fetchall()
    for r in rows:
        if (r["outcome"] or "") == "lease_expired":
            excl["lease_expired"] += 1
            continue
        cls = router._job_class_of(r["payload"], cfg)
        if cls == router.UNKNOWN or router._class_entry(cls, cfg) is None:
            excl["unknown_class"] += 1
            continue
        item = f"{r['job_id']}:{r['fence']}"
        peak = r["peak_rss_mb"]
        if isinstance(peak, (int, float)) and not isinstance(peak, bool) and peak > 0:  # D5: absent is never 0
            out.append(Sample(sample_key(RESOURCE, "store", r["job_id"], item), RESOURCE, "store", r["job_id"], cls,
                              None, float(peak), float(r["started_at"])))
        secs = float(r["ended_at"]) - float(r["started_at"])
        if secs < 0:
            excl["negative_duration"] += 1
            continue
        out.append(Sample(sample_key(DURATION, "store", r["job_id"], item), DURATION,
                          "store", r["job_id"], cls, None, secs, float(r["started_at"])))
    return out, excl


# ------------------------------------------------------------------------------ evaluation (D4)
def temporal_split(samples) -> tuple[list[Sample], list[Sample]]:
    """Oldest 70% train, newest 30% test; ties at the boundary go to train."""
    s = list(samples)
    k = int(len(s) * TRAIN_FRACTION + 1e-9)
    if not _TEMPORAL_SPLIT:  # drill only: a shuffle before the cut leaks the future into train
        random.Random(0).shuffle(s)
        return s[:k], s[k:]
    s.sort(key=lambda x: (x.at, x.key))
    train, test = s[:k], s[k:]
    while train and test and test[0].at <= train[-1].at:
        train.append(test.pop(0))
    return train, test


def _r6(x):
    return None if x is None else round(float(x), 6)


def _mae_log1p(est: float, actual: list[float]) -> float:
    return statistics.fmean(abs(math.log1p(est) - math.log1p(a)) for a in actual)


def _agreement(est: float, actual: list[float], th: dict) -> float:
    m = router.modality_for(est, th)
    return statistics.fmean(1.0 if router.modality_for(a, th) == m else 0.0 for a in actual)


def evaluate_class(cls: str, samples, cfg: dict) -> dict:
    entry = router._class_entry(cls, cfg)
    static = float(entry["default_s"]) if entry else float(cfg["unknown_default_s"])
    th = router.thresholds_for(cls, cfg)
    train, test = temporal_split(samples)
    value = float(statistics.median([x.value for x in train])) if train else None
    row = {"class": cls, "n_train": len(train), "n_test": len(test),
           "train_window": [min(x.at for x in train), max(x.at for x in train)] if train else None,
           "test_window": [min(x.at for x in test), max(x.at for x in test)] if test else None,
           "prior_s": _r6(value), "static_s": _r6(static),
           "mae_log1p_prior": None, "mae_log1p_static": None, "agree_prior": None, "agree_static": None,
           "verdict": INSUFFICIENT}
    if len(test) < MIN_TEST or not train:
        return row
    actual = [x.value for x in test]
    row["mae_log1p_prior"] = _r6(_mae_log1p(value, actual))
    row["mae_log1p_static"] = _r6(_mae_log1p(static, actual))
    row["agree_prior"] = _r6(_agreement(value, actual, th))
    row["agree_static"] = _r6(_agreement(static, actual, th))
    better = row["mae_log1p_prior"] < row["mae_log1p_static"] and row["agree_prior"] >= row["agree_static"]
    row["verdict"] = BETTER if better else NOT_BETTER
    return row


def _sources(samples) -> dict:
    ids = sorted({s.source_id for s in samples})
    return {"kinds": sorted({s.source_kind for s in samples}), "count": len(ids),
            "sha256": hashlib.sha256("\n".join(ids).encode("utf-8")).hexdigest()}


def _merge(a: dict, b: dict) -> dict:
    return {k: a.get(k, 0) + b.get(k, 0) for k in EXCLUSION_KEYS}


def _class_names(cfg) -> list[str]:
    return [c["name"] for c in cfg["classes"]]


# --------------------------------------------------------------------------------- versions (D2)
def build(store, *, files, cfg=None, since=None, window_days=None) -> dict:
    cfg = cfg or router.load_config()[0]
    files = list(files)
    t_samples, t_excl = transcript_samples(files, cfg, since=since)
    s_samples, s_excl = store_samples(store, cfg)
    excl = _merge(t_excl, s_excl)
    store.insert_prior_samples([s.row() for s in t_samples + s_samples])
    names = set(_class_names(cfg))
    persisted = [_from_row(r) for r in store.prior_samples(DURATION) if r["cls"] in names]
    rows, used = [], []
    for cls in _class_names(cfg):
        mine = [s for s in persisted if s.cls == cls]
        ev = evaluate_class(cls, mine, cfg)
        src = _sources(mine)
        rows.append({"cls": cls, "kind": DURATION, "value": ev["prior_s"], "n": ev["n_train"], "statistic": "median",
                     "train_from": ev["train_window"][0] if ev["train_window"] else None,
                     "train_to": ev["train_window"][1] if ev["train_window"] else None, "verdict": ev["verdict"],
                     "provenance": {"source_kinds": src["kinds"], "source_count": src["count"],
                                    "sources_sha256": src["sha256"], "estimator": ESTIMATOR, "heldout": ev}})
        used += [s.key for s in mine]
    resource = [_from_row(r) for r in store.prior_samples(RESOURCE) if r["cls"] in names]
    for cls in _class_names(cfg):  # D5: per-class nearest-rank p90 of peak RSS; only-tighten is admission's job
        mine = [s for s in resource if s.cls == cls]
        src = _sources(mine)
        val = p90(mine) if len(mine) >= RESOURCE_MIN_N else None
        rows.append({"cls": cls, "kind": RESOURCE, "value": val, "n": len(mine), "statistic": "p90",
                     "train_from": min((s.at for s in mine), default=None),
                     "train_to": max((s.at for s in mine), default=None),
                     "verdict": SUFFICIENT if val is not None else INSUFFICIENT,
                     "provenance": {"source_kinds": src["kinds"], "source_count": src["count"],
                                    "sources_sha256": src["sha256"], "estimator": ESTIMATOR, "heldout": None}})
        used += [s.key for s in mine]
    by_kind = {k: sum(1 for s in persisted if s.source_kind == k) for k in SOURCE_KINDS}
    info = {"exclusions": excl, "files_scanned": len(files), "samples_by_source_kind": by_kind}
    version = store.write_prior_version(estimator=ESTIMATOR, window_days=window_days, build_info=info, rows=rows,
                                        sample_keys=used)
    return {"version": version, "rows": [{k: r[k] for k in ("cls", "kind", "value", "n", "verdict")} for r in rows],
            "exclusions": excl, "samples_by_source_kind": by_kind, "files_scanned": info["files_scanned"]}


def p90(samples) -> float | None:
    """Nearest-rank p90: the sorted value at index ceil(0.9 n) - 1. None for no samples (absent is never 0)."""
    vals = sorted(s.value for s in samples)
    if not vals:
        return None
    return round(float(vals[math.ceil(0.9 * len(vals)) - 1]), 1)


def _version_or_active(store, version) -> int:
    if version is not None:
        if not any(v["version"] == int(version) for v in store.prior_versions()):
            raise DurableJobError(f"no prior version {version}")
        return int(version)
    act = [v["version"] for v in store.prior_versions() if v["active"]]
    if not act:
        raise DurableJobError("no active prior version; run `job.py priors build` first")
    return act[0]


def show(store, version=None) -> dict:
    versions = store.prior_versions()
    v = _version_or_active(store, version) if versions else None
    rows = store.prior_rows(v) if v is not None else []
    return {"versions": [{"version": x["version"], "active": bool(x["active"]), "estimator": x["estimator"],
                          "created_at": x["created_at"], "window_days": x["window_days"],
                          "build_info": x["build_info"]} for x in versions],
            "version": v,
            "rows": [{k: r[k] for k in ("cls", "kind", "value", "n", "statistic", "train_from", "train_to",
                                        "verdict", "provenance")} for r in rows]}


def evaluate_version(store, version=None, cfg=None) -> dict:
    """Recompute every duration row from the version's recorded samples; `reproduced` only when all match."""
    cfg = cfg or router.load_config()[0]
    v = _version_or_active(store, version)
    samples = [_from_row(r) for r in store.version_samples(v)]
    out, ok = [], True
    for r in store.prior_rows(v):
        if r["kind"] != DURATION:
            continue
        ev = evaluate_class(r["cls"], [s for s in samples if s.cls == r["cls"] and s.kind == DURATION], cfg)
        stored = r["provenance"].get("heldout")
        same = stored == ev
        ok = ok and same
        out.append({**ev, "reproduced": same})
    return {"version": v, "rows": out, "reproduced": ok}


def rollback(store) -> dict:
    return store.rollback_prior()


# ------------------------------------------------------------------------------------ report (D4)
_ROW_KEYS = ("class", "n_train", "n_test", "train_window", "test_window", "prior_s", "static_s", "mae_log1p_prior",
             "mae_log1p_static", "agree_prior", "agree_static", "verdict")
_RESOURCE_KEYS = ("class", "n", "p90_mb", "verdict")
REPORT_KEYS = frozenset((
    "schema", "generated_at", "version", "estimator", "split", "metrics", "min_test", "window_days", "reproduced",
    "sources", "kinds", "count", "sha256", "samples_by_source_kind", "exclusions", "duration", "resource",
    "overall", "better_classes", "summary", "notes", *_ROW_KEYS, *_RESOURCE_KEYS, *EXCLUSION_KEYS, *SOURCE_KINDS))
_ISO_RX = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|\+00:00)$")
_HEX64_RX = re.compile(r"^[0-9a-f]{64}$")
_DRIVE_RX = re.compile(r"[A-Za-z]:[\\/]")


def build_report(store, version=None, cfg=None) -> dict:
    cfg = cfg or router.load_config()[0]
    ev = evaluate_version(store, version, cfg)
    v = ev["version"]
    info = next(x for x in store.prior_versions() if x["version"] == v)
    samples = [_from_row(r) for r in store.version_samples(v)]
    src = _sources(samples)
    duration = [{k: r[k] for k in _ROW_KEYS} for r in ev["rows"]]
    better = sorted(r["class"] for r in duration if r["verdict"] == BETTER)
    resource = [{"class": r["cls"], "n": r["n"], "p90_mb": r["value"], "verdict": r["verdict"]}
                for r in store.prior_rows(v) if r["kind"] == RESOURCE]
    return {"schema": REPORT_SCHEMA,
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "version": v, "estimator": info["estimator"], "split": SPLIT_TEXT, "metrics": list(METRICS),
            "min_test": MIN_TEST, "window_days": info["window_days"], "reproduced": ev["reproduced"],
            "sources": src,
            "samples_by_source_kind": {k: int(info["build_info"].get("samples_by_source_kind", {}).get(k, 0))
                                       for k in SOURCE_KINDS},
            "exclusions": {k: int(info["build_info"].get("exclusions", {}).get(k, 0)) for k in EXCLUSION_KEYS},
            "duration": duration, "resource": resource,
            "overall": BETTER if better else NOT_BETTER, "better_classes": better,
            "summary": REPORT_TEXT["better"] if better else REPORT_TEXT["not_better"],
            "notes": [REPORT_TEXT["latency"], REPORT_TEXT["redacted"], REPORT_TEXT["sidechain"]]}


def scrub_violations(report, cfg=None) -> list[str]:
    """JSON paths of every disallowed key or string. Never returns the offending value itself."""
    cfg = cfg or router.load_config()[0]
    home = str(Path.home())
    homes = {home.lower(), home.replace("\\", "/").lower()}
    allowed = {REPORT_SCHEMA, ESTIMATOR, SPLIT_TEXT, *METRICS, *VERDICTS, *RESOURCE_VERDICTS, *_class_names(cfg),
               *SOURCE_KINDS, DURATION, RESOURCE, "median", "p90", *REPORT_TEXT.values()}
    out: list[str] = []

    def walk(node, path):
        if isinstance(node, dict):
            for k, val in node.items():
                if k not in REPORT_KEYS:
                    out.append(f"{path}.<key>")
                    continue
                walk(val, f"{path}.{k}")
        elif isinstance(node, list):
            for i, val in enumerate(node):
                walk(val, f"{path}[{i}]")
        elif isinstance(node, str):
            low = node.lower()
            if any(h in low for h in homes) or _DRIVE_RX.search(node):
                out.append(path)
            elif node not in allowed and not _ISO_RX.match(node) and not _HEX64_RX.match(node):
                out.append(path)
        elif node is None or isinstance(node, (bool, int, float)):
            return
        else:
            out.append(path)

    walk(report, "$")
    return out


def write_report(path, report, cfg=None) -> Path:
    import json
    bad = scrub_violations(report, cfg)
    if bad:
        raise DurableJobError("held-out report refused: scrub violations at " + ", ".join(bad[:20]))
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(report, sort_keys=True, indent=2) + "\n").encode("utf-8"))
    return p
