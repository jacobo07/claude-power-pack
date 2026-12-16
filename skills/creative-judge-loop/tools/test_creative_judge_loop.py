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

        refs = [str(make(ff, t / f"ref{n}.mp4", f"testsrc2=s=320x240:d={n}:r=24")) for n in (5, 6, 7)]
        rc, out = run("compare", refs[1], "--refs", *refs)
        check("V-CJL-17 clip like its references", rc == 0 and "IN_RANGE" in out, f"rc={rc}")
        rc, out = run("compare", str(make(ff, t / "long.mp4", "testsrc2=s=320x240:d=14:r=24")), "--refs", *refs)
        check("V-CJL-18 twice as long is named", rc == 1 and "duration_s" in out and "cuts_per_10s 0" not in out, f"rc={rc}")
        flash = make(ff, t / "flash.mp4", *["color=c=black:s=320x240:d=0.5:r=24", "color=c=white:s=320x240:d=0.5:r=24"] * 6, concat=True)
        rc, out = run("compare", str(flash), "--refs", *refs)
        check("V-CJL-19 far more cuts is named", rc == 1 and "cuts_per_10s" in out.split("reasons")[-1], f"rc={rc}")

        dlog = t / "deliver.jsonl"
        for j in ("a", "b"):
            run("record", str(dlog), "--round", "1", "--judge", j, "--scores", "craft=10", "--gate", "pass", "--artifact", refs[0])
        rc, out = run("verdict", str(dlog), "--deliver", refs[0])
        rc2, out2 = run("verdict", str(dlog), "--deliver", refs[1])
        check("V-CJL-20 verdict belongs to the judged file", rc == 0 and rc2 == 1 and "did not see" in out2, f"rc={rc},{rc2}")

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

    # Copy check (idea: Pablo Pascual): generic copy fails, copy with the brief's facts passes.
    brief = {"reader": "parents in Sotogrande looking for weekend swimming lessons",
             "message": "small groups, so your child is never one of twenty",
             "action": "book a free trial lesson",
             "specifics": ["Sotogrande", "groups of 4", "free trial lesson"],
             "reader_words": ["scared of the water"]}
    generic = "We offer high quality swimming lessons for all ages. Our friendly team is here for you. Contact us today!"
    specific = ("Your child is scared of the water? In Sotogrande we teach in groups of 4, so nobody gets lost "
                "in a crowd. Book a free trial lesson this Saturday.")
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "brief.json").write_text(json.dumps(brief), encoding="utf-8")
        (t / "generic.txt").write_text(generic, encoding="utf-8")
        (t / "specific.txt").write_text(specific, encoding="utf-8")
        rc, out = run("copy", str(t / "generic.txt"), "--brief", str(t / "brief.json"))
        check("V-CJL-17 generic copy fails", rc == 1 and "competitor could sign" in out, f"rc={rc}")
        rc, out = run("copy", str(t / "specific.txt"), "--brief", str(t / "brief.json"))
        check("V-CJL-18 copy with the brief's facts passes", rc == 0 and '"PASS"' in out and "groups of 4" in out,
              f"rc={rc} {out[-200:] if rc else ''}")
        thin = {"message": "small groups", "specifics": ["Sotogrande"]}
        (t / "thin.json").write_text(json.dumps(thin), encoding="utf-8")
        rc, out = run("copy", str(t / "specific.txt"), "--brief", str(t / "thin.json"))
        check("V-CJL-19 brief without reader/action fails", rc == 1 and "missing: reader, action (" in out,
              f"rc={rc}")
        leaky = dict(brief, specifics=["quality", "Sotogrande"])
        (t / "leaky.json").write_text(json.dumps(leaky), encoding="utf-8")
        rc, out = run("copy", str(t / "specific.txt"), "--brief", str(t / "leaky.json"))
        check("V-CJL-20 a generic 'specific' = instrument fail", rc == 3 and "quality" in out, f"rc={rc}")
        (t / "noword.txt").write_text(specific.replace("Your child is scared of the water? ", ""), encoding="utf-8")
        rc, out = run("copy", str(t / "noword.txt"), "--brief", str(t / "brief.json"))
        check("V-CJL-21 reader's words missing = note, not fail", rc == 0 and "reader's own words" in out, f"rc={rc}")
        rc, out = run("copy", str(t / "missing.txt"), "--brief", str(t / "brief.json"))
        check("V-CJL-22 unreadable copy = instrument fail", rc == 3 and "INSTRUMENT_FAILURE" in out, f"rc={rc}")
        acc = dict(brief, specifics=["Cádiz centro"])
        (t / "acc.json").write_text(json.dumps(acc, ensure_ascii=False), encoding="utf-8")
        (t / "acc.txt").write_text("Clases en CADIZ CENTRO, grupos pequenos. Reserva tu clase de prueba.", encoding="utf-8")
        rc, out = run("copy", str(t / "acc.txt"), "--brief", str(t / "acc.json"))
        check("V-CJL-23 accents and case do not hide a fact", rc == 0 and '"PASS"' in out, f"rc={rc}")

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

    moved = [{"round": n, "judge": "a", "scores": {"craft": 4 + n}, "gate": "pass", "brief": f"b{n}"} for n in range(1, 5)]
    check("V-CJL-21 a new brief each round is no progress", v(moved) == "PLATEAU"
          and v([dict(r, brief="same") for r in moved]) == "CONTINUE", "")
    ctl = {"round": 0, "judge": "c", "scores": {"motion": 6, "craft": 10}, "control": True}
    why, bare = jg.verdict([ctl] + flat, 2, 3)[1], jg.verdict(flat, 2, 3)[1]
    check("V-CJL-22 reference that fails is reported", "'motion': 6" in why and "'craft': 10}: do" not in why
          and "NOT calibrated" in bare and "NOT calibrated" not in why, "")
    # Real history: Tenant A AH-01..AH-10, last preview verdict per video (NO defect = 10, defect = 1).
    hist = [(1, 1), (1, 1), (10, 1), (10, 1), (1, 1), (1, 10), (10, 10), (10, 1), (10, 1), (10, 1)]
    ah = [{"round": n, "judge": "p", "scores": {"mockup": m, "same": s}, "gate": "pass"} for n, (m, s) in enumerate(hist, 1)]
    first = next((n for n in range(1, len(ah) + 1) if v(ah[:n]) == "PLATEAU"), None)
    check("V-CJL-23 AH series would have stopped", first == 9 and "best so far is round 7" in jg.verdict(ah, 2, 3)[1],
          f"first PLATEAU at video {first}")

    key = {"pictures": {"A": 1, "B": 2, "C": 3}, "controls": ["A"]}
    good = {"matches": {"A": 1, "B": 2, "C": 3}}
    with tempfile.TemporaryDirectory() as tmp:
        k, g = Path(tmp) / "k.json", Path(tmp) / "g.json"

        def im(ans, kk=key):
            k.write_text(json.dumps(kk), encoding="utf-8"); g.write_text(json.dumps(ans), encoding="utf-8")
            return run("images", "--key", str(k), "--answers", str(g))
        rc, _ = im(good)
        check("V-CJL-24 every picture recognised passes", rc == 0, f"rc={rc}")
        rc, out = im({"matches": {"A": 1, "B": None, "C": 2}, "contradicts": {"C": "deal closed"}, "reused": [["B", "C"]]})
        check("V-CJL-25 wrong, contradicting and repeated pictures fail", rc == 1 and "says none" in out
              and "deal closed" in out and "B+C" in out, f"rc={rc}")
        rc1, _ = im({"matches": {"A": 2, "B": 2, "C": 3}})
        rc2, _ = im({"matches": {"A": 1, "B": 2}})
        rc3, _ = im(good, {"pictures": key["pictures"]})
        check("V-CJL-26 missed control, missing answer or no control = no verdict", (rc1, rc2, rc3) == (3, 3, 3), f"rc={rc1},{rc2},{rc3}")

    print(f"\n{'ALL PASS' if not _fails else 'FAILED: ' + ', '.join(_fails)}")
    return 0 if not _fails else 1


if __name__ == "__main__":
    sys.exit(main())
