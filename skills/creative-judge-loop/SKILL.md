---
name: creative-judge-loop
description: "Use for ANY visual, motion or creative deliverable in ANY project (video, reel, hero clip, landing page, ad, image, logo/icon, brand symbol, slide, UI look) BEFORE showing it to the user and BEFORE calling it done. Loops a deterministic technical gate + a fresh blind judge + fixes until two independent judges score every dimension 10/10, with a plateau stop rule that surfaces instead of shipping below 10. Triggers: judge, critique, 10/10, look review, video review, hero, reel, ad creative, brand symbol, icon, aesthetic, animation, render, deliver, park for review."
---

# Creative Judge Loop

**Why.** The generator's self-review is not a judgment. Measured case (2026-12-02): a 5 s hero clip went
to the client's review unjudged; a fresh blind judge then scored it motion 3/10, brand 3/10, and the
gate below showed nothing visibly changed for its first 1.33 s. The brief itself ("nothing moves") was
wrong, and only an outside judge could say so. Method origin: a reels studio's blind pairwise judge
(images only, sides keyed A/B, key withheld) plus a technical gate.

## One round

1. **Technical gate** (deterministic; it proves its own detectors on frozen, black and moving controls
   before judging, exit 3 if they do not fire):
   `python scripts/judge_gate.py gate CLIP.mp4` -> PASS / FAIL (static opening past the 0.8 s hook,
   >50% static, black frames) / INSTRUMENT_FAILURE.
   Pages: `python scripts/judge_gate.py page URL` at 390 px (self-proving on a planted-defect page and a
   clean look-alike, exit 3 if they do not fire) -> FAIL on tap targets under 24x24 px (WCAG 2.2
   SC 2.5.8, inline links and well-spaced targets exempt; idea: Md Jahid Hasan) and on button/CTA text
   under 14 px (idea: Ken Derwael). Plus contrast/a11y, desktop + 390 px mobile + full-page captures,
   looked at for gaps and overlaps.
   Copy (ads, landing text, emails, posts): `python scripts/judge_gate.py copy COPY.txt --brief BRIEF.json`
   (idea: Pablo Pascual). The brief is JSON with `reader` (who reads it), `message` (the one thing it says),
   `action` (the one thing they should do), `specifics` (facts only this business has: place, price, a
   number, a name) and optional `reader_words` (the reader's own phrases, e.g. from USIE). FAIL when the
   brief lacks reader/message/action/specifics, or when no specific appears in the copy (the swap test:
   a competitor could sign it unchanged). Controls built from the same brief must behave first: a generic
   text must fail and the brief's own facts must pass; a "specific" that also appears in generic text is
   INSTRUMENT_FAILURE (exit 3), because it proves nothing. Missing reader words are a note, not a fail.
   Write the brief BEFORE asking Claude for the copy: that is what keeps it from going generic.
2. **Evidence**: `python scripts/judge_gate.py sheets CLIP.mp4 --out DIR` (3 fps strip + 1 fps sheet).
   Images only; state what was not observed (audio, real playback, real browsers).
3. **Blind judge**: a FRESH subagent that generated nothing and has not seen your opinion or earlier scores
   (prompt: `references/judge-prompt.md`). If a reference exists (current live version, competitor, a
   benchmark piece), judge PAIRWISE with sides keyed A/B and the key withheld.
4. **Verify the judge** on the images before acting: each claim is a hypothesis; record where it was wrong.
5. **Record** each judge: `python scripts/judge_gate.py record LOG.jsonl --round N --judge ID
   --scores motion=3,craft=6,brand=3,mobile=7 --gate pass|fail --cost X`.
6. **Decide**: `python scripts/judge_gate.py verdict LOG.jsonl` -> DONE (exit 0) / CONTINUE (1) / PLATEAU (2).
   CONTINUE -> fix the top of the ranked list (deterministic code/CSS before paid generation), go to 1.

## Stop rules

- **DONE** = two independent fresh judges in the same round give 10 on every dimension, gate pass, and
  the project's own done-gates. Nothing below that is called done or final.
- **PLATEAU** = 3 consecutive rounds where no dimension beats its best (lowest-judge score per dimension).
  Stop and bring the user the scores and a method pivot. Never lower the bar, never loop silently.
- **Budget**: every paid generation is priced first and stays inside the user's approved cap; a round
  that would exceed it stops and asks.
- A review checkpoint the project defines still happens: show the latest scores and judge report WITH
  the deliverable, never the deliverable alone.

## Done-gate of this skill

`python skills/creative-judge-loop/tools/test_creative_judge_loop.py` exit 0 (23 V-CJL-* gates, real
ffmpeg on synthesized clips, real Chromium on synthesized pages, the copy check on written briefs). Needs ffmpeg on PATH, `CJL_FFMPEG`, or
`pip install imageio-ffmpeg`, and `pip install playwright && playwright install chromium`.

## Ideas from the community

The two page checks came from people who read the post about this loop on Skool: Md Jahid Hasan
(tap targets on mobile) and Ken Derwael (small text on buttons). The copy check came from Pablo Pascual
(Via Metanoia CLUB): Claude's copy goes generic unless it is told who reads it and what it must do.
New ideas go in with the person's name.
