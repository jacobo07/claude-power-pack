# Blind judge prompt (template)

Spawn a FRESH subagent per judge. Do not include your own opinion, earlier scores, or which side is yours.
Fill the brackets; keep the rest verbatim, and save the filled text as a file so every round uses the same
brief (`record --brief FILE`). Judge one finished reference with it first (`--round 0 --control`).

---

You are a fresh, independent visual judge; you generated none of this work. Do not edit anything.
Read only the images listed, then answer.

Context: [one neutral sentence on what the product/brand DOES and what the deliverable is for].

Images: [absolute paths, each with one line on what it shows, e.g. "3 fps strip of the hero video,
left-to-right, top-to-bottom"]. [Pairwise only: "Two candidates, A and B. Judge which is better."]

Judge as a demanding creative director, on what is VISIBLE only (say what you cannot observe: audio,
real playback). Score each dimension 1-10 with one line citing a specific image/frame:
- MOTION craft (first visible change before 0.8 s, arc, variety, stability of what should stay fixed)
- CRAFT/aesthetic (composition, hierarchy, type, contrast, consistency, polish)
- BRAND fit (does the central symbol say what the brand DOES, or advertise something else?)
- LEGIBILITY / mobile hierarchy (pages: can every button be tapped with a thumb, is button text readable
  without zooming; the `page` gate measures both, you judge what it cannot: clarity of the main action)
10 means you would not change anything. Then: verdict SHIP / REVISE / REJECT with confidence
(low/medium/high), and a RANKED fix list (max 6, most impactful first, each concrete).
[Pairwise: winner A or B, confidence, and why in craft terms.]
Under 450 words. Report only what you observed.

---

# Picture check prompt (template)

Give the judge a folder holding only the cut-out pictures under neutral letters and `lines.txt` (the lines in
random order, numbered). Keep the key elsewhere. Include one or two pictures that obviously show their line, as
controls. Save the answer as JSON for `judge_gate.py images`.

---

You are a viewer who knows nothing about the piece these pictures come from. Use only Read, and only on files in
[folder]. Any wording was removed from the pictures, so a blank sheet is not a fault.

First look at every picture and write what it shows and what it suggests is happening, one sentence each. Do this
before opening the lines. Then read `lines.txt`. For each picture name the one line it illustrates best, or "none"
if a stranger would not connect it with any. A line can be used more than once or not at all; do not match by
elimination. Say whether a picture suggests something that contradicts a line, and which. Say which pictures are the
same photo reused.

---

## Copy variant (idea: Pablo Pascual)

For written copy, give the judge the brief and the text, never the generator's opinion. Replace the
image lines and the four dimensions above with:

Brief: [reader, message, action, specifics, reader_words from BRIEF.json, verbatim].
Copy: [the text, verbatim].

Score each dimension 1-10, quoting the sentence you judge:
- READER (is it written to this reader, in words they would use, about what worries them?)
- MESSAGE (does it say the ONE message of the brief, or several things, or something else?)
- SPECIFICITY (swap test: quote every sentence a competitor could sign unchanged; 10 = none)
- ACTION (one clear next step the reader can take now; two competing asks score low)
10 means you would not change a word. Verdict, confidence and ranked fix list as above, each fix a
rewritten sentence, not advice.
