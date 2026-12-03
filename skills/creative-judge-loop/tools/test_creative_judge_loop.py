#!/usr/bin/env python3
"""Done-gate for the creative-judge-loop skill.  V-CJL-*

Every gate drives the real script (subprocess) on real synthesized clips, so a gate can fail.

    python skills/creative-judge-loop/tools/test_creative_judge_loop.py

Exit 0 = every gate passed.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SCRIPT = SKILL / "scripts" / "judge_gate.py"
sys.path.insert(0, str(SCRIPT.parent))
import judge_gate as jg  # noqa: E402

_fails: list[str] = []


def check(gate: str, ok: bool, evidence: str) -> None:
    print(f"{'PASS' if ok else 'FAIL'}  {gate:<32} {evidence}")
    if not ok:
        _fails.append(gate)


def run(*args: str, env: dict | None = None) -> tuple[int, str]:
    p = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                       env={**os.environ, **(env or {})})
    return p.returncode, p.stdout + p.stderr


def make(ff: str, out: Path, *lavfi: str, concat: bool = False) -> Path:
    args = [ff, "-hide_banner", "-loglevel", "error", "-y"]
    for src in lavfi:
        args += ["-f", "lavfi", "-i", src]
    if concat:
        args += ["-filter_complex", f"concat=n={len(lavfi)}:v=1:a=0,format=yuv420p"]
    else:
        args += ["-pix_fmt", "yuv420p"]
    subprocess.run(args + [str(out)], capture_output=True)
    return out


def main() -> int:
    ff = jg.ffmpeg_exe()
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        moving = make(ff, t / "moving.mp4", "testsrc2=s=320x240:d=3:r=24")
        late = make(ff, t / "late.mp4", "color=c=gray:s=320x240:d=1.5:r=24", "testsrc2=s=320x240:d=2:r=24", concat=True)
        black = make(ff, t / "black.mp4", "testsrc2=s=320x240:d=1:r=24", "color=c=black:s=320x240:d=1:r=24",
                     "testsrc2=s=320x240:d=1:r=24", concat=True)

        rc, out = run("gate", str(moving))
        check("V-CJL-01 moving clip passes", rc == 0 and '"PASS"' in out, f"rc={rc}")
        rc, out = run("gate", str(late))
        check("V-CJL-02 late-hook clip fails", rc == 1 and "opening_static" in out, f"rc={rc}")
        rc, out = run("gate", str(black))
        check("V-CJL-03 black frames fail", rc == 1 and "black frames" in out, f"rc={rc}")
        rc, out = run("gate", str(moving), env={"CJL_FFMPEG": str(t / "nope.exe")})
        check("V-CJL-04 no ffmpeg = instrument fail", rc == 3 and "INSTRUMENT_FAILURE" in out, f"rc={rc}")
        rc, out = run("sheets", str(moving), "--out", str(t / "sheets"))
        pngs = list((t / "sheets").glob("*.png"))
        check("V-CJL-05 sheets written", rc == 0 and len(pngs) == 2 and all(p.stat().st_size > 0 for p in pngs),
              f"rc={rc} files={len(pngs)}")

        log = t / "log.jsonl"
        rc, out = run("record", str(log), "--round", "1", "--judge", "a", "--scores", "motion=11")
        check("V-CJL-06 score 11 refused", rc == 1 and "REFUSED" in out and not log.exists(), f"rc={rc}")

    # Page checks (ideas: Md Jahid Hasan = tap targets, Ken Derwael = small CTA text). Real Chromium.
    head = '<!doctype html><meta name=viewport content="width=device-width"><body style="font:16px sans-serif">'
    pages = {
        "tiny.html": head + '<nav><a href="/a" style="display:inline-block;width:18px;height:18px">1</a>'
                     '<a href="/b" style="display:inline-block;width:18px;height:18px">2</a>'
                     '<a href="/c" style="display:inline-block;width:18px;height:18px">3</a></nav>'
                     '<button style="padding:14px 24px;font-size:16px">Call us</button></body>',
        "smallcta.html": head + '<button style="padding:16px 28px;font-size:12px">Reserve a table</button>'
                         '<input type="submit" value="Send" style="padding:16px;font-size:16px"></body>',
        "clean.html": head + '<p>See the <a href="/menu">full menu with prices</a> before you come in.</p>'
                      '<a href="/top" style="display:inline-block;width:20px;height:20px;margin:60px">^</a>'
                      '<a href="/book" style="display:block;background:#222;color:#fff;padding:16px;font-size:16px">'
                      'Book a table</a><button style="display:none;width:6px;height:6px">x</button>'
                      '<button style="opacity:0;width:6px;height:6px;font-size:16px;display:block">skip</button></body>',
    }
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        for name, html in pages.items():
            (t / name).write_text(html, encoding="utf-8")
        rc, out = run("page", str(t / "tiny.html"))
        check("V-CJL-13 crowded tiny links fail", rc == 1 and "tap target" in out and "Call us" not in out, f"rc={rc}")
        rc, out = run("page", str(t / "smallcta.html"))
        check("V-CJL-14 12px button text fails", rc == 1 and "Reserve a table" in out and "Send" not in out, f"rc={rc}")
        rc, out = run("page", str(t / "clean.html"))
        check("V-CJL-15 inline link + spaced icon + 16px CTA pass", rc == 0 and '"PASS"' in out, f"rc={rc} {out[-300:] if rc else ''}")
        rc, out = run("page", "http://127.0.0.1:9/nothing-listens-here")
        check("V-CJL-16 unreachable page = instrument fail", rc == 3 and "INSTRUMENT_FAILURE" in out, f"rc={rc}")

    def v(rows, judges=2, plateau=3):
        return jg.verdict(rows, judges, plateau)[0]

    ten = {"motion": 10, "craft": 10}
    check("V-CJL-07 one judge at 10 = continue",
          v([{"round": 1, "judge": "a", "scores": ten, "gate": "pass"}]) == "CONTINUE", "needs 2 judges")
    two = [{"round": 1, "judge": j, "scores": ten, "gate": "pass"} for j in ("a", "b")]
    check("V-CJL-08 two judges at 10 + gate = done", v(two) == "DONE", "")
    check("V-CJL-09 gate fail blocks done", v([dict(r, gate="fail") for r in two]) == "CONTINUE", "")
    flat = [{"round": n, "judge": "a", "scores": {"motion": 5, "craft": 6}, "gate": "pass"} for n in range(1, 5)]
    check("V-CJL-10 three flat rounds = plateau", v(flat) == "PLATEAU", "")
    rising = [{"round": n, "judge": "a", "scores": {"motion": 3 + n, "craft": 6}, "gate": "pass"} for n in range(1, 5)]
    check("V-CJL-11 improving rounds continue", v(rising) == "CONTINUE", "")
    mixed = [{"round": 1, "judge": "a", "scores": ten, "gate": "pass"},
             {"round": 1, "judge": "b", "scores": {"motion": 9, "craft": 10}, "gate": "pass"}]
    check("V-CJL-12 one judge below 10 = continue", v(mixed) == "CONTINUE", "")

    print(f"\n{'ALL PASS' if not _fails else 'FAILED: ' + ', '.join(_fails)}")
    return 0 if not _fails else 1


if __name__ == "__main__":
    sys.exit(main())
