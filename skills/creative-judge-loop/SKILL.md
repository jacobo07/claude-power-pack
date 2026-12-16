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

## Before round 1

A loop can only improve what its starting point allows. Settle these first; each one takes minutes.

1. **Collect 3 or more finished pieces that show what good looks like** for this format, and measure the
   first draft against them: `python scripts/judge_gate.py compare CLIP.mp4 --refs A.mp4 B.mp4 C.mp4`
   (length, hard cuts, stillness). OUT_OF_RANGE is a question for the user, not an automatic failure:
   either the difference is wanted, or fixing it comes before any polish.
2. **Check the judge on a finished reference.** Give one the exact judge brief and record it with
   `--round 0 --control`. If the reference does not get a 10 on a dimension, that dimension cannot tell
   good from bad here. Say so and do not chase it.
3. **List the fixed constraints** (script, length, legal text, licences, tools) and ask of each whether a
   10 is reachable with it in place. When one blocks the target, tell the user now, with the options.
   Their constraint stays until they change it, but they need to know what it costs.
4. **Open one log for the whole piece of work**, not one per version. Video 12 of a series is round 12.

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
   **Pictures that sit with words** (video, ad, slide, page) get their own check before the render: cut each
   picture out WITHOUT its text, shuffle the on-screen and spoken lines, and have a fresh judge match them
   (prompt: second half of `references/judge-prompt.md`). Then `python scripts/judge_gate.py images --key KEY.json
   --answers JUDGE.json` fails every picture a stranger does not connect with its line, that contradicts the
   message, or that repeats. With the text visible the judge reads the answer instead of testing the picture.
3. **Blind judge**: a FRESH subagent that generated nothing and has not seen your opinion or earlier scores
   (prompt: `references/judge-prompt.md`). If a reference exists (current live version, competitor, a
   benchmark piece), judge PAIRWISE with sides keyed A/B and the key withheld.
4. **Verify the judge** on the images before acting: each claim is a hypothesis; record where it was wrong.
5. **Record** each judge: `python scripts/judge_gate.py record LOG.jsonl --round N --judge ID
   --scores motion=3,craft=6,brand=3,mobile=7 --gate pass|fail --cost X --brief BRIEF.md --artifact CLIP.mp4`.
   Keep the same brief across rounds: scores under a changed brief do not count as progress. For yes/no
   questions record 10 for "no defect" and 1 for "defect".
6. **Decide**: `python scripts/judge_gate.py verdict LOG.jsonl` -> DONE (exit 0) / CONTINUE (1) / PLATEAU (2).
   Before delivery add `--deliver FILE`: DONE is refused if the judges saw a different file.
   CONTINUE -> fix the top of the ranked list (deterministic code/CSS before paid generation), go to 1.
   Start from the best round so far (the verdict names it), which is not always the latest.

## Stop rules

- **DONE** = two independent fresh judges in the same round give 10 on every dimension, gate pass, and
  the project's own done-gates. Nothing below that is called done or final.
- **PLATEAU** = 3 consecutive rounds where no dimension beats its best (lowest-judge score per dimension).
  Stop and bring the user the scores and a method pivot. Never lower the bar, never loop silently.
  A request for N more versions does not switch this off: say the series is flat before making the next one.
- **Complaints that move**: when each fix makes the judge name a new fault of the same kind, the cause is
  upstream (format, medium, script, a constraint). Go back to "Before round 1" instead of patching.
- **An experiment ends with a decision.** When a test of one option comes back negative, return to the user with
  the other options before making another version of the same thing.
- **A rule learned from one complaint is a hypothesis.** Check it against the references before it goes
  into the next brief. "No stillness over 2 s" looked right until the references were still up to 44% of the time.
- **Budget**: every paid generation is priced first and stays inside the user's approved cap; a round
  that would exceed it stops and asks.
- A review checkpoint the project defines still happens: show the latest scores and judge report WITH
  the deliverable, never the deliverable alone.

## Where the last sections come from

Tenant A AH series, 2026-12-10 to 12-15: fifteen delivered explainers, none accepted. The judging was
busy and the loop was broken. The verdict log was never used, so the plateau rule never ran; replayed on
the recorded verdicts it stops at video 9. Video 7 had cleared both questions at its preview and was
forgotten, and video 14 was reported as the first to do half of that. On 12-13 the references were
measured (34-42 s, 0-3 cuts) and the user was told the fixed 79 s script could not reach that look. The
first option, changing only the visuals, was tried in video 11 and drew the same two complaints. Nobody went
back to the user with the remaining options; four more videos followed, and the fixes pushed cuts from 6 to 56.
Judge briefs changed between versions, and one verdict was for a cut that was not the one delivered.

Video 18 (2026-12-16) was the first one published. The user then said its pictures were not always
representative: towels under a community vote, a kitchen under "Municipality: reply not yet received". The judges
had compared pictures with the spoken sentences only, text in view, and passed it 7 to 2. Hence the picture check.

## Done-gate of this skill

`python skills/creative-judge-loop/tools/test_creative_judge_loop.py` exit 0 (26 V-CJL-* gates, real
ffmpeg on synthesized clips, real Chromium on synthesized pages, the copy check on written briefs). Needs ffmpeg on PATH, `CJL_FFMPEG`, or
`pip install imageio-ffmpeg`, and `pip install playwright && playwright install chromium`.

## Ideas from the community

The two page checks came from people who read the post about this loop on Skool: Md Jahid Hasan
(tap targets on mobile) and Ken Derwael (small text on buttons). The copy check came from Pablo Pascual
(Via Metanoia CLUB): Claude's copy goes generic unless it is told who reads it and what it must do.
New ideas go in with the person's name.
