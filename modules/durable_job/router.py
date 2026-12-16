"""UAEF W4: the async router. A deterministic modality choice that explains itself.

decide() answers SYNC, BACKGROUND or DURABLE for one unit of work and names the single rule that
fired (05-CONTEXT A1/A2). Rules, first match wins:

  off                 CPP_DURABLE_JOB=off             -> SYNC   (the pre-UAEF behaviour)
  durable-required    effectful / has dependents / must outlive the session -> DURABLE
  durable-duration    expected duration >= durable_s (600 s default)        -> DURABLE
  background-duration expected duration >= background_s (30 s default)     -> BACKGROUND
  sync-default        anything else                                         -> SYNC

Expected duration (A3, W6 D3), first source that applies:
  1. the median of measured attempt durations for the class in this store, with >= _MIN_SAMPLES samples;
  2. the active learned prior for the class (modules/durable_job/priors.py), only when its temporal
     held-out verdict is BETTER than the static default; CPP_DURABLE_JOB_PRIORS=off ignores priors;
  3. the class's static default.
A prior changes only the expected duration: the off switch, durable-required and the thresholds
never move. The source is always reported, and an absent history is never read as 0 s. An unknown command is
class `unknown` and always uses `unknown_default_s` (A4): it is never guessed long.

The raw command text never leaves this module: inputs carry its sha256 only (it can hold secrets).
Class patterns stay in the regex subset shared by Python `re` and JavaScript, because the
PreToolUse hook (05-03) pre-filters with the same file. They match only at a command segment head
(start, `&&`, `||`, `;`, `|`, newline -- see SEGMENT_HEAD), so a tool named inside another command
(echo, grep, a commit message) is `unknown` (W6 D0). An argv list is classified through
subprocess.list2cmdline so a spaced interpreter path stays one quoted head token.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import statistics
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from .store import EFFECTFUL, PURE

# --- mutation-drill switches (tests only) -----------------------------------------------
_HONOR_OFF_SWITCH = True
_MIN_SAMPLES = 3

SYNC, BACKGROUND, DURABLE = "SYNC", "BACKGROUND", "DURABLE"
MODALITIES = (SYNC, BACKGROUND, DURABLE)
RULES = ("off", "durable-required", "durable-duration", "background-duration", "sync-default")
UNKNOWN = "unknown"
CONFIG_SCHEMA = "durable-job-router/1"
CONFIG_ENV = "CPP_DURABLE_JOB_ROUTER_CONFIG"
REPO = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = REPO / "vault" / "config" / "durable-job-router.json"
MEDIAN_WINDOW = 50

# W6 D0 (05-VERIFICATION warning 1): a class matches only at a command SEGMENT HEAD -- the string start, `&&`,
# `;`, `|` (both characters of `||`) or a newline -- after optional whitespace, a PowerShell call operator `&`,
# NAME=value assignments, a runner wrapper (npx / uv run / poetry run) and a head-token path (quoted with spaces,
# a bare opening quote, or unquoted, ending in \ or /). So `echo npm audit`, `grep pytest x` or a commit message
# that names a tool is `unknown`. Known limit: a separator INSIDE a quoted string still counts as a segment start
# (`git commit -m "x; make"` reads as build). No lookbehind, named groups or inline flags: the PreToolUse hook
# compiles the same strings with `new RegExp(p, 'i')`.
SEGMENT_HEAD = (r"(^|&&|[;|\n])\s*(&\s*)?([A-Za-z_][A-Za-z0-9_]*=\S*\s+)*((npx|uv\s+run|poetry\s+run)\s+)?"
                r"([\"'][^\"'\n]*[\\/]|[\"']|[^\s\"'|;&]*[\\/])?")

DEFAULTS: dict = {
    "schema": CONFIG_SCHEMA,
    "background_s": 30,
    "durable_s": 600,
    "per_job_mb": 1500,
    "admitted_ttl_s": 300,
    "unknown_default_s": 0,
    "classes": [
        {"name": "test-suite", "default_s": 120,
         "pattern": SEGMENT_HEAD + r"(pytest|py\.test|python[0-9.]*(\.exe)?[\"']?\s+(-m\s+pytest|tools[\\/]+test_\S+\.py)"
                    r"|(npm|pnpm|yarn)\s+(run\s+)?test|cargo\s+test|go\s+test|mix\s+test|jest|vitest)(\s|$)"},
        {"name": "build", "default_s": 180,
         "pattern": SEGMENT_HEAD + r"((npm|pnpm|yarn)\s+(run\s+)?build|cargo\s+build|go\s+build|mix\s+compile"
                    r"|gradlew?(\.bat)?\s+\S*(build|assemble)|mvn\s+\S*(package|install)|next\s+build"
                    r"|vite\s+build|docker\s+build|tsc|make)(\s|$)"},
        {"name": "audit", "default_s": 60,
         "pattern": SEGMENT_HEAD + r"((npm|pnpm)\s+audit|pip-audit|semgrep|bandit"
                    r"|python[0-9.]*(\.exe)?[\"']?\s+(tools[\\/]+\S*audit\S*\.py|modules[\\/]+liveness[\\/]+reachability\.py))(\s|$)"},
        {"name": "install", "default_s": 120,
         "pattern": SEGMENT_HEAD + r"((npm|pnpm)\s+(install|ci|i)|yarn\s+install|pip[0-9.]*\s+install"
                    r"|python[0-9.]*(\.exe)?[\"']?\s+-m\s+pip\s+install|uv\s+(sync|pip\s+install)|cargo\s+install"
                    r"|apt(-get)?\s+install|choco\s+install|winget\s+install)(\s|$)"},
    ],
}
_NUMERIC = ("background_s", "durable_s", "per_job_mb", "admitted_ttl_s", "unknown_default_s")


@dataclass(frozen=True)
class Route:
    modality: str
    rule: str
    reasons: list = field(default_factory=list)
    inputs: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"modality": self.modality, "rule": self.rule, "reasons": list(self.reasons),
                "inputs": json.loads(json.dumps(self.inputs, default=str))}


def _off(env) -> bool:
    raw = (env if env is not None else os.environ).get("CPP_DURABLE_JOB") or ""
    return raw.strip().lower() in ("off", "0", "false")


def _compile_classes(raw_classes, reasons: list) -> list[dict]:
    out = []
    for i, c in enumerate(raw_classes or []):
        name = c.get("name") if isinstance(c, dict) else None
        if not isinstance(name, str) or not name or not isinstance(c.get("pattern"), str):
            reasons.append(f"config class #{i} dropped: needs a name and a pattern")
            continue
        try:
            rx = re.compile(c["pattern"], re.IGNORECASE)
        except re.error as exc:
            reasons.append(f"config class {name!r} dropped: pattern does not compile ({exc})")
            continue
        entry = {"name": name, "pattern": c["pattern"], "regex": rx,
                 "default_s": c.get("default_s", DEFAULTS["background_s"])}
        for k in ("background_s", "durable_s"):
            if isinstance(c.get(k), (int, float)) and not isinstance(c.get(k), bool):
                entry[k] = c[k]
        if not isinstance(entry["default_s"], (int, float)) or isinstance(entry["default_s"], bool):
            reasons.append(f"config class {name!r}: default_s not a number, used {DEFAULTS['background_s']}")
            entry["default_s"] = DEFAULTS["background_s"]
        out.append(entry)
    return out


def load_config(path=None) -> tuple[dict, list]:
    """(cfg, reasons). Path argument > CPP_DURABLE_JOB_ROUTER_CONFIG > vault/config/durable-job-router.json.
    A missing, unreadable, malformed or wrong-schema file falls back to the in-code defaults and says so."""
    reasons: list = []
    p = Path(path) if path else Path(os.environ[CONFIG_ENV]) if os.environ.get(CONFIG_ENV) else DEFAULT_CONFIG_PATH
    raw = None
    try:
        raw = json.loads(p.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        reasons.append(f"config missing at {p.name}: in-code defaults used")
    except (OSError, ValueError) as exc:
        reasons.append(f"config unreadable or invalid JSON ({exc.__class__.__name__}): in-code defaults used")
    if raw is not None and (not isinstance(raw, dict) or raw.get("schema") != CONFIG_SCHEMA):
        reasons.append(f"config schema is not {CONFIG_SCHEMA}: in-code defaults used")
        raw = None
    source = "config" if raw is not None else "defaults"
    base = raw if raw is not None else DEFAULTS
    cfg = {"schema": CONFIG_SCHEMA, "source": source, "path": str(p)}
    for k in _NUMERIC:
        v = base.get(k, DEFAULTS[k])
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            reasons.append(f"config {k} not a number: default {DEFAULTS[k]} used")
            v = DEFAULTS[k]
        cfg[k] = v
    cfg["classes"] = _compile_classes(base.get("classes", DEFAULTS["classes"]), reasons)
    return cfg, reasons


def classify(command: str, cfg: dict) -> str:
    for c in cfg["classes"]:
        if c["regex"].search(command or ""):
            return c["name"]
    return UNKNOWN


def _class_entry(cls: str, cfg: dict) -> dict | None:
    return next((c for c in cfg["classes"] if c["name"] == cls), None)


def _job_class_of(payload_text: str, cfg: dict) -> str:
    try:
        payload = json.loads(payload_text or "{}")
    except ValueError:
        return UNKNOWN
    if isinstance(payload, dict) and isinstance(payload.get("route_class"), str):
        return payload["route_class"]
    argv = payload.get("argv") if isinstance(payload, dict) else None
    if isinstance(argv, list) and argv:
        return classify(subprocess.list2cmdline([str(x) for x in argv]), cfg)
    return UNKNOWN


def thresholds_for(cls: str, cfg: dict) -> dict:
    """The class's own background_s / durable_s override, else the config globals."""
    entry = _class_entry(cls, cfg) or {}
    return {"background_s": entry.get("background_s", cfg["background_s"]),
            "durable_s": entry.get("durable_s", cfg["durable_s"])}


def modality_for(secs: float, thresholds: dict) -> str:
    """The duration rule alone (no off / durable-required): routing and the W6 held-out eval share it."""
    if secs >= thresholds["durable_s"]:
        return DURABLE
    if secs >= thresholds["background_s"]:
        return BACKGROUND
    return SYNC


# --- W6 learned priors (07-CONTEXT D2/D3) --------------------------------------------------
PRIORS_ENV = "CPP_DURABLE_JOB_PRIORS"
_REQUIRE_PROMOTED = True  # drill V-DJ-PRIOR-MUT-PROMOTION: False lets a NOT_BETTER prior route


def priors_off(env=None) -> bool:
    raw = (env if env is not None else os.environ).get(PRIORS_ENV) or ""
    return raw.strip().lower() in ("off", "0", "false")


def _real_positive(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and v > 0


def expected_duration(cls: str, cfg: dict, store=None, *, reasons: list | None = None,
                      env=None) -> tuple[float, str]:
    """(seconds, source). source is `measured n=K`, `prior v<N> n=K` or `static` (precedence in that order)."""
    notes = reasons if reasons is not None else []
    entry = _class_entry(cls, cfg)
    if cls == UNKNOWN or entry is None:
        notes.append(f"class {cls!r} has no history rule: unknown_default_s {cfg['unknown_default_s']} s (never guessed long)")
        return float(cfg["unknown_default_s"]), "static"
    static = float(entry["default_s"])
    if store is None:
        notes.append(f"no job store: static default {static:g} s for {cls}")
        return static, "static"
    samples: list[float] = []
    try:
        rows = store.con.execute(
            "SELECT a.started_at, a.ended_at, j.payload FROM attempt a JOIN job j USING (job_id)"
            " WHERE a.ended_at IS NOT NULL AND COALESCE(a.outcome, '') <> 'lease_expired'"
            " ORDER BY a.ended_at DESC").fetchall()
    except Exception as exc:  # noqa: BLE001 -- an unreadable store is reported as static, not as 0 s
        notes.append(f"job store unreadable ({exc.__class__.__name__}): static default {static:g} s for {cls}")
        return static, "static"
    for r in rows:
        if _job_class_of(r["payload"], cfg) == cls:
            samples.append(float(r["ended_at"]) - float(r["started_at"]))
            if len(samples) >= MEDIAN_WINDOW:
                break
    if len(samples) >= _MIN_SAMPLES:
        med = float(statistics.median(samples))
        notes.append(f"measured median {med:g} s over n={len(samples)} finished attempts of {cls}")
        return med, f"measured n={len(samples)}"
    if priors_off(env):
        notes.append(f"{PRIORS_ENV}=off: priors ignored")
    else:
        try:
            p = store.active_prior(cls, "duration", verdicts=("BETTER",) if _REQUIRE_PROMOTED else None)
        except Exception as exc:  # noqa: BLE001 -- an unreadable prior table falls through to static, never 0 s
            p = None
            notes.append(f"prior table unreadable ({exc.__class__.__name__}): not used")
        if p is not None and _real_positive(p.get("value")):
            notes.append(f"prior v{p['version']} median {p['value']:g} s over n={p['n']} train samples"
                         f" (held-out {p['verdict']})")
            return float(p["value"]), f"prior v{p['version']} n={p['n']}"
    notes.append(f"{len(samples)} finished attempts of {cls} (< {_MIN_SAMPLES}) and no promoted prior:"
                 f" static default {static:g} s")
    return static, "static"


def decide(command=None, *, cls: str | None = None, job_class: str = PURE, has_dependents: bool = False,
           outlive_session: bool = False, store=None, config_path=None, env=None) -> Route:
    is_list = isinstance(command, (list, tuple))
    cmd = " ".join(str(x) for x in command) if is_list else (command or "")  # command_sha256 input, unchanged
    cls_text = subprocess.list2cmdline([str(x) for x in command]) if is_list else cmd
    cfg, reasons = load_config(config_path)
    klass = cls or classify(cls_text, cfg)
    thresholds = thresholds_for(klass, cfg)
    inputs = {"class": klass, "job_class": job_class, "has_dependents": bool(has_dependents),
              "outlive_session": bool(outlive_session), "thresholds": thresholds,
              "config_source": cfg["source"], "command_sha256": hashlib.sha256(cmd.encode("utf-8")).hexdigest(),
              "expected_s": None, "expected_source": None}

    if _HONOR_OFF_SWITCH and _off(env):
        reasons.append("CPP_DURABLE_JOB=off: durable routing disabled, work runs as before")
        return Route(SYNC, "off", reasons, inputs)

    why = [w for w, hit in (("job class " + job_class + " is effectful", job_class in EFFECTFUL),
                            ("other jobs depend on it", has_dependents),
                            ("it must outlive the session", outlive_session)) if hit]
    if why:
        reasons.append("durable required: " + "; ".join(why))
        return Route(DURABLE, "durable-required", reasons, inputs)

    secs, source = expected_duration(klass, cfg, store, reasons=reasons, env=env)
    inputs["expected_s"], inputs["expected_source"] = secs, source
    modality = modality_for(secs, thresholds)
    if modality == DURABLE:
        reasons.append(f"expected {secs:g} s >= durable_s {thresholds['durable_s']:g} s ({source})")
        return Route(DURABLE, "durable-duration", reasons, inputs)
    if modality == BACKGROUND:
        reasons.append(f"expected {secs:g} s >= background_s {thresholds['background_s']:g} s ({source})")
        return Route(BACKGROUND, "background-duration", reasons, inputs)
    reasons.append(f"expected {secs:g} s < background_s {thresholds['background_s']:g} s ({source}): run it inline")
    return Route(SYNC, "sync-default", reasons, inputs)


# --- PreToolUse advisory (W4 D1/D2) --------------------------------------------------------
_RECORD_ADVICE = True  # drill V-DJ-ROUTE-MUT-ADVICE: False drops the non-action record


def advise(payload: dict, *, store=None, config_path=None, env=None) -> dict:
    """Advice for one Bash call: {route, advice_seq, text}. The hook cannot force anything, so every
    advised call is recorded (class, cmd sha256, modality, rule, already_background): non-action is data.
    The text never quotes the command."""
    payload = payload if isinstance(payload, dict) else {}
    cmd = payload.get("command") if isinstance(payload.get("command"), str) else ""
    already_bg = bool(payload.get("run_in_background"))
    route = decide(cmd, store=store, config_path=config_path, env=env)
    i = route.inputs
    seq = None
    if _RECORD_ADVICE and store is not None:
        seq = store.record_advice(cls=i["class"], cmd_sha256=i["command_sha256"], modality=route.modality,
                                  rule=route.rule, already_background=already_bg, expected_s=i["expected_s"],
                                  expected_source=i["expected_source"])
    text = ""
    if route.modality != SYNC:
        exp = (f"{i['expected_s']:g} s ({i['expected_source']})" if i["expected_s"] is not None
               else "not estimated")
        recorded = f"advice recorded (seq {seq})" if seq is not None else "advice not recorded (store unavailable)"
        if already_bg:
            text = (f"[durable-job router] class {i['class']}, expected {exp}: {route.modality} advised "
                    f"(rule {route.rule}); this call is already backgrounded. {recorded}.")
        else:
            text = (f"[durable-job router] This Bash call is class {i['class']}, expected {exp}. The router advises "
                    f"{route.modality} (rule {route.rule}): run_in_background, or `python tools/job.py enqueue ...` "
                    f"for work that must outlive the session. This hook cannot force it; {recorded}.")
    return {"route": route.to_dict(), "advice_seq": seq, "text": text}


def main(argv=None) -> int:
    """`python -m modules.durable_job.router --advise --json`: hook payload JSON on stdin, advice JSON out.
    Fail-open: a broken store still yields the route (advice_seq null + a reason); exit is always 0."""
    import argparse
    import sys

    from .store import DurableJobStore
    ap = argparse.ArgumentParser(prog="router")
    ap.add_argument("--advise", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not a.advise:
        ap.print_help()
        return 0
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        payload = {}
    try:
        with DurableJobStore(None, busy_timeout_s=2) as st:
            out = advise(payload, store=st)
    except Exception as exc:  # noqa: BLE001 -- the advisory must answer even when the store cannot
        out = advise(payload, store=None)
        out["route"]["reasons"].append(f"advice store unavailable ({exc.__class__.__name__}): not recorded")
    print(json.dumps(out, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
