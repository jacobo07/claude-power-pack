#!/usr/bin/env python3
"""creative-judge-loop: the deterministic half of the loop.

    python judge_gate.py gate CLIP.mp4 [--hook-s 0.8] [--max-static 0.5]
    python judge_gate.py sheets CLIP.mp4 --out DIR
    python judge_gate.py record LOG.jsonl --round N --judge ID --scores motion=3,craft=6 [--gate pass|fail] [--cost X] [--note T]
    python judge_gate.py verdict LOG.jsonl [--judges 2] [--plateau 3]

gate    exit 0 PASS, 1 FAIL, 3 INSTRUMENT_FAILURE (no ffmpeg, or a negative control did not fire).
verdict exit 0 DONE, 1 CONTINUE, 2 PLATEAU.

The gate proves its own detectors first: a frozen control must report a freeze, a black control must
report black, and a moving control must not report a static opening. Otherwise no verdict is given.
ffmpeg: $CJL_FFMPEG, else ffmpeg on PATH, else imageio-ffmpeg.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

EXIT_PASS, EXIT_FAIL, EXIT_INSTRUMENT = 0, 1, 3
FREEZE_NOISE, FREEZE_MIN_S = 0.003, 0.5


class InstrumentFailure(Exception):
    pass


def ffmpeg_exe() -> str:
    env = os.environ.get("CJL_FFMPEG")
    if env:
        if not Path(env).is_file():
            raise InstrumentFailure(f"CJL_FFMPEG={env} does not exist")
        return env
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg  # type: ignore
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:  # noqa: BLE001 - any import/lookup failure means no instrument
        raise InstrumentFailure(f"no ffmpeg found ({exc})") from exc


def _run(args: list[str]) -> str:
    proc = subprocess.run(args, capture_output=True, text=True, errors="replace")
    return proc.stdout + proc.stderr


def probe(ff: str, clip: Path) -> dict:
    """Freeze spans, black spans and duration of one clip."""
    if not clip.is_file():
        raise InstrumentFailure(f"clip not found: {clip}")
    vf = f"freezedetect=n={FREEZE_NOISE}:d={FREEZE_MIN_S},blackdetect=d=0.2:pix_th=0.10"
    out = _run([ff, "-hide_banner", "-i", str(clip), "-vf", vf, "-an", "-f", "null", "-"])
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", out)
    if not m:
        raise InstrumentFailure(f"ffmpeg could not read {clip.name}: {out.strip().splitlines()[-1:] }")
    duration = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    starts = [float(x) for x in re.findall(r"freeze_start:\s*([\d.]+)", out)]
    ends = [float(x) for x in re.findall(r"freeze_end:\s*([\d.]+)", out)]
    if len(ends) < len(starts):  # a freeze that lasts to the end of the clip has no freeze_end
        ends.append(duration)
    freezes = _merge(list(zip(starts, ends)))
    blacks = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+)\s+black_end:([\d.]+)", out)]
    return {"duration": round(duration, 3), "freezes": freezes, "blacks": blacks}


def _merge(spans: list[tuple[float, float]]) -> list[tuple[float, float]]:
    merged: list[list[float]] = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1] + 0.05:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return [(round(a, 3), round(b, 3)) for a, b in merged]


def judge_probe(p: dict, hook_s: float, max_static: float) -> dict:
    opening = next((b for a, b in p["freezes"] if a <= 0.05), 0.0)
    static = sum(b - a for a, b in p["freezes"])
    static_frac = static / p["duration"] if p["duration"] else 1.0
    reasons = []
    if opening > hook_s:
        reasons.append(f"opening_static {opening:.2f}s > hook {hook_s}s (nothing visibly changes before the hook)")
    if static_frac > max_static:
        reasons.append(f"static {static_frac:.0%} of the clip > {max_static:.0%}")
    if p["blacks"]:
        reasons.append(f"black frames at {p['blacks']}")
    return {"opening_static_s": round(opening, 3), "static_fraction": round(static_frac, 3), "reasons": reasons}


def _make(ff: str, out: Path, lavfi: str) -> Path:
    _run([ff, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", lavfi, "-pix_fmt", "yuv420p", str(out)])
    if not out.is_file() or out.stat().st_size == 0:
        raise InstrumentFailure(f"could not synthesize control {out.name}")
    return out


def controls(ff: str, hook_s: float, max_static: float) -> list[str]:
    """Run the three negative/positive controls. Returns failures (empty = instrument trusted)."""
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        frozen = judge_probe(probe(ff, _make(ff, t / "frozen.mp4", "color=c=gray:s=320x240:d=2:r=24")), hook_s, max_static)
        if not any("opening_static" in r for r in frozen["reasons"]):
            bad.append("frozen control did not report a static opening")
        black = probe(ff, _make(ff, t / "black.mp4", "color=c=black:s=320x240:d=1:r=24"))
        if not black["blacks"]:
            bad.append("black control did not report black frames")
        moving = judge_probe(probe(ff, _make(ff, t / "moving.mp4", "testsrc2=s=320x240:d=2:r=24")), hook_s, max_static)
        if moving["reasons"]:
            bad.append(f"moving control was flagged: {moving['reasons']}")
    return bad


def cmd_gate(a) -> int:
    try:
        ff = ffmpeg_exe()
        bad = controls(ff, a.hook_s, a.max_static)
        if bad:
            raise InstrumentFailure("; ".join(bad))
        p = probe(ff, Path(a.clip))
    except InstrumentFailure as exc:
        print(json.dumps({"result": "INSTRUMENT_FAILURE", "detail": str(exc)}, indent=1))
        return EXIT_INSTRUMENT
    j = judge_probe(p, a.hook_s, a.max_static)
    res = {"result": "FAIL" if j["reasons"] else "PASS", "clip": str(a.clip), **p, **j, "controls": "fired"}
    print(json.dumps(res, indent=1))
    return EXIT_FAIL if j["reasons"] else EXIT_PASS


def cmd_sheets(a) -> int:
    try:
        ff = ffmpeg_exe()
        p = probe(ff, Path(a.clip))
    except InstrumentFailure as exc:
        print(f"INSTRUMENT_FAILURE {exc}")
        return EXIT_INSTRUMENT
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    made = []
    for fps, name in ((3, "motion-strip-3fps.png"), (1, "static-sheet-1fps.png")):
        n = max(1, math.ceil(p["duration"] * fps))
        rows = math.ceil(n / 5)
        dst = out / name
        _run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(a.clip), "-vf",
              f"fps={fps},scale=384:-1,tile=5x{rows}:padding=4", "-frames:v", "1", str(dst)])
        if not dst.is_file() or dst.stat().st_size == 0:
            print(f"FAIL could not write {dst}")
            return EXIT_FAIL
        made.append(str(dst))
    print("\n".join(made))
    return EXIT_PASS


def _parse_scores(text: str) -> dict:
    scores = {}
    for part in text.split(","):
        k, _, v = part.partition("=")
        k, v = k.strip(), v.strip()
        if not k or not v.isdigit() or not 1 <= int(v) <= 10:
            raise ValueError(f"bad score '{part}': use dim=1..10")
        scores[k] = int(v)
    if not scores:
        raise ValueError("no scores")
    return scores


def cmd_record(a) -> int:
    try:
        scores = _parse_scores(a.scores)
    except ValueError as exc:
        print(f"REFUSED {exc}")
        return EXIT_FAIL
    row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "round": a.round, "judge": a.judge,
           "scores": scores, "gate": a.gate, "cost": a.cost, "note": a.note}
    with open(a.log, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"RECORDED round {a.round} judge {a.judge} {scores}")
    return EXIT_PASS


def verdict(rows: list[dict], judges: int, plateau: int) -> tuple[str, str]:
    if not rows:
        return "CONTINUE", "no rounds recorded"
    by_round: dict[int, list[dict]] = {}
    for r in rows:
        by_round.setdefault(int(r["round"]), []).append(r)
    order = sorted(by_round)
    last = by_round[order[-1]]
    distinct = {r["judge"] for r in last}
    all_ten = all(v == 10 for r in last for v in r["scores"].values())
    gate_ok = all(r.get("gate") == "pass" for r in last)
    if len(distinct) >= judges and all_ten and gate_ok:
        return "DONE", f"round {order[-1]}: {len(distinct)} judges, every dimension 10, gate pass"
    # conservative round vector: the lowest score any judge gave each dimension
    vectors = []
    for rnd in order:
        vec: dict[str, int] = {}
        for r in by_round[rnd]:
            for k, v in r["scores"].items():
                vec[k] = min(vec.get(k, 10), v)
        vectors.append(vec)
    flat = 0
    best: dict[str, int] = {}
    for vec in vectors:
        improved = any(v > best.get(k, 0) for k, v in vec.items())
        flat = 0 if improved else flat + 1
        for k, v in vec.items():
            best[k] = max(best.get(k, 0), v)
    why = (f"round {order[-1]}: judges {len(distinct)}/{judges}, all 10 {all_ten}, gate {'pass' if gate_ok else 'fail'}; "
           f"lowest {vectors[-1]}; flat rounds {flat}/{plateau}")
    return ("PLATEAU" if flat >= plateau else "CONTINUE"), why


def cmd_verdict(a) -> int:
    path = Path(a.log)
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()] if path.is_file() else []
    v, why = verdict(rows, a.judges, a.plateau)
    print(f"{v} {why}")
    return {"DONE": 0, "CONTINUE": 1, "PLATEAU": 2}[v]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gate"); g.add_argument("clip"); g.add_argument("--hook-s", type=float, default=0.8)
    g.add_argument("--max-static", type=float, default=0.5); g.set_defaults(fn=cmd_gate)
    s = sub.add_parser("sheets"); s.add_argument("clip"); s.add_argument("--out", required=True); s.set_defaults(fn=cmd_sheets)
    r = sub.add_parser("record"); r.add_argument("log"); r.add_argument("--round", type=int, required=True)
    r.add_argument("--judge", required=True); r.add_argument("--scores", required=True)
    r.add_argument("--gate", choices=["pass", "fail", "n/a"], default="n/a"); r.add_argument("--cost", type=float, default=0.0)
    r.add_argument("--note", default=""); r.set_defaults(fn=cmd_record)
    v = sub.add_parser("verdict"); v.add_argument("log"); v.add_argument("--judges", type=int, default=2)
    v.add_argument("--plateau", type=int, default=3); v.set_defaults(fn=cmd_verdict)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
