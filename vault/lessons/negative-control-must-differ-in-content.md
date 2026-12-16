# A negative control must differ in content, not only in file

Measured 2026-12-11 on HAPE D38 (GEX44 `~/missions/hape-ops`), while calibrating the PDNA lip-sync instrument on v10d.

## What happened
The first calibration used the audio of another take (v10b) as its "unrelated" negative control. v10b speaks the
same line with similar timing. It correlated with v10d's mouth more strongly (0.50) than v10d's own audio did (0.42),
and the run read 0/4. That would have been reported as "instrument broken". On the delivered file, the second pass
used content-free negatives built from the subject itself: the audio reversed (same spectrum) and the audio rotated
by half its length. It read 4/4. The ±0.2 s shifts read exactly own ±0.2, and both negatives were INCONCLUSIVE.
It also found a real defect: the delivered mux is 0.12 s off (`lipsync_calib2_v10d.json`).

## Pattern
A control is defined by what it varies. "A different file" is not "different content". When the subject and the
control share the signal the instrument measures, the negative is secretly positive, and the calibration measures
the control's design, not the instrument.

## Same session, same family
The North Star gate in `hfx` compared contract reference paths by name (realpath), not by existence. A contract
naming a sheet and a headshot that had not been made yet passed. It was caught by a dry run with a recorder CLI, and
is now `contract.refs not on disk` (test 15/15; the new case fails on the pre-fix copy).

## Rule candidate
Before trusting a calibration verdict, state what each negative shares with the subject. Prefer negatives derived
from the subject by a content-destroying transform (reverse, rotate, shuffle). HAPE FP-103 / FP-104 (hape-phase4
`4c518aa`). One project: a PROCESS RULE candidate, not a hard rule.
