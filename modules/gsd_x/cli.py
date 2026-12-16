#!/usr/bin/env python3
"""The seam the hook calls: a UserPromptSubmit payload in, an advisory out.

Reads the harness payload as JSON on stdin, classifies, records the judgement,
and prints the advisory to stdout. Prints NOTHING when the answer adds nothing
to what the constant string already says -- a hook that speaks on every prompt
to say "LIGHT, same as the default" is noise, and noise is what gets a gate
switched off.

Exit codes are about THIS process, never about the prompt:
    0  ran; stdout is the advisory (possibly empty)
    0  ran; could not judge -- still 0, because a tier engine must never cost
       the user their prompt

There is deliberately no non-zero path. Fail-open is the whole contract.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

_PP_ROOT = Path(__file__).resolve().parents[2]
if str(_PP_ROOT) not in sys.path:
    sys.path.insert(0, str(_PP_ROOT))

from modules.gsd_x import heartbeat, tier  # noqa: E402

# THE TOWER'S HAND-OVER. Until 2026-09-24 the capsule reached the prompt path as
# one evidence token, so 215 inherited lessons changed nothing the model could
# read. This hands the bounded lessons over as text, through the owner that
# already injects on this event (spec §7: one effect, one owner).
#
# Offered on the first MAX_OFFERS prompts of a session, not once: this chain
# runs under a deadline that abandons stdout (G-3), and a child cannot observe
# whether its text arrived. Marking "delivered" after one attempt would let one
# abandoned run cost the whole session its inheritance.
MAX_OFFERS = 3

# T3-CT W4(b): the child CAN observe arrival after the fact. The host writes every delivered block into the session
# transcript as a `hook_additional_context` attachment, and the payload names that file. So a later offer checks the
# transcript first, and stops once an earlier copy is on record. Measured 2026-11-24 (14 d, 2,043 transcripts): the Tower
# block averaged 3,152 chars, was re-sent identical up to 3x per session, and ranked first in UserPromptSubmit rent
# (~6.4M tok/day, chars/3.6). Only a real attachment row counts: a tool result quoting the same text is NOT delivery.
# No transcript, or an unreadable one, is UNKNOWN and keeps the MAX_OFFERS behaviour. Kill switch CPP_OFFER_DEDUPE=0.
TOWER_MARK = "Tower baseline -- lessons INHERITED"
DEDUPE_SWITCH = "CPP_OFFER_DEDUPE"
DEDUPE_SCAN_BYTES = 8 * 1024 * 1024  # offers happen on a session's first prompts, so the record sits near the head


def _delivered(payload: dict, marker: str):
    """True if an earlier copy of `marker` was delivered into this session, False if the transcript has none,
    None when that cannot be observed (switch off, no transcript, unreadable). Never raises."""
    try:
        import os
        if os.environ.get(DEDUPE_SWITCH, "").strip().lower() in ("0", "off", "false"):
            return None
        tp = str(payload.get("transcript_path") or payload.get("transcriptPath") or "")
        if not tp or not os.path.isfile(tp):
            return None
        read = 0
        with open(tp, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                read += len(line)
                if marker in line and "hook_additional_context" in line:
                    try:
                        a = (json.loads(line).get("attachment") or {})
                    except ValueError:
                        a = {}
                    if a.get("type") == "hook_additional_context" and any(
                            marker in str(c) for c in (a.get("content") or [])):
                        return True
                if read >= DEDUPE_SCAN_BYTES:
                    return None  # did not see the whole region: cannot claim absence
        return False
    except Exception:                                   # noqa: BLE001
        return None


def _tower_dir() -> Path:
    # Honours CPP_TOWER_STATE_DIR like its reader tools/family_donegate_stop.py: a writer and reader that disagree on
    # the directory let a test write the live ledger while asserting on a private one (review of bb4db9f4, L1).
    import os
    d = Path(os.environ.get("CPP_TOWER_STATE_DIR") or (Path.home() / ".claude" / "state" / "tower"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def _record_offer(sid: str, repo: str, state: str, offered: int) -> None:
    """Spec §8 consumption telemetry, the `offered` rung. Symmetric on purpose:
    an offer of zero is recorded too, or this ledger could only ever answer yes."""
    try:
        import time as _t
        with (_tower_dir() / "consumption.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": _t.time(), "sid": sid, "repo": repo,
                                 "capsule_state": state, "offered": offered}) + "\n")
    except Exception:                                   # noqa: BLE001
        pass


def inherited_block(payload: dict) -> str:
    """The Tower lessons for this repo, or "" -- never raises."""
    try:
        import os
        from modules.tower import capsule
        sid = str(payload.get("session_id") or payload.get("sessionId") or "")
        repo = str(payload.get("cwd") or os.getcwd())
        if not sid:
            return ""
        counter = _tower_dir() / "offers" / ("%s.count" % "".join(
            c if c.isalnum() or c == "-" else "_" for c in sid))
        counter.parent.mkdir(parents=True, exist_ok=True)
        done = int(counter.read_text().strip() or 0) if counter.exists() else 0
        if done >= MAX_OFFERS or _delivered(payload, TOWER_MARK):
            return ""
        state = capsule.read(repo).get("state", "UNKNOWN")
        items = capsule.lessons(repo)
        counter.write_text(str(done + 1))
        _record_offer(sid, repo, state, len(items))
        if not items:
            return ""
        lines = ["Tower baseline -- lessons INHERITED from across the estate "
                 "(unverified; ranked by kind, NOT by relevance to this prompt). "
                 "Apply where they fit; ignore where they do not:"]
        for it in items:
            lines.append("- [%s/%s] %s" % (it.get("origin"), it.get("destination"),
                                          it.get("claim")))
        return "\n".join(lines)
    except Exception:                                   # noqa: BLE001
        return ""


FAMILY_SWITCH = "CPP_FAMILY_BASELINES"


def _offer_counter(sid: str, key: str) -> Path:
    safe = "".join(c if c.isalnum() or c == "-" else "_" for c in "%s.%s" % (sid, key))
    return _tower_dir() / "offers" / ("%s.count" % safe)


def family_block(prompt: str, payload: dict, families=None, root=None) -> str:
    """Family baselines, spec 2026-09-24 slice S4 -- the constitutive rules of every family
    this prompt BUILDS, to be implemented without being asked. "" when no family matches,
    when the switch is off, or on any error -- never raises.

    The selection is `select.select_for_injection`, the same compiler `donegate.judge`
    re-runs, so what the gate calls "injected" is what was shown here. Each family is
    stamped `<family>/B<n>` + the generation's SHA-256: a later, stronger generation must
    not rewrite what this mission was told. Offered on the first MAX_OFFERS prompts of a
    session per family, for the same abandoned-stdout reason as `inherited_block`.
    """
    try:
        import os
        if os.environ.get(FAMILY_SWITCH, "").strip().lower() in ("off", "0", "false"):
            return ""
        from modules.tower import baselines as bl, families as fm, select as sel
        sid = str(payload.get("session_id") or payload.get("sessionId") or "")
        blocks = []
        fams = families if families is not None else fm.load_families()
        skills_of = {f.id: list(getattr(f, "skills", []) or []) for f in fams}
        fmap = {f.id: f for f in fams}
        matched = list(fm.classify_prompt(prompt, fams))
        # UWSRE Phase 5: repo-EVIDENCE activation. A neutral prompt in a repo proven to be a family
        # ("continue with the next task" in a Next.js tree) still builds that family, so its baseline --
        # security entries included -- reaches the agent without the prompt naming it. Prompt triggers
        # keep precedence; an anti-trigger in the prompt vetoes the repo route as well.
        cwd = str(payload.get("cwd") or "")
        if cwd and os.path.isdir(cwd):
            try:
                seen = {m[0] for m in matched}
                vetoed = {f.id for f in fams if fm._match(prompt, f.anti_triggers)}
                for fid, ev in fm.repo_families(cwd, fams).items():
                    if fid not in seen and fid not in vetoed:
                        matched.append((fid, ["repo:%s" % str(ev[0] if ev else fid)[:60]]))
                # A repo with only index.html, or flask + a login, has no family marker file but IS a web
                # surface: join web_surface when the evidence-derived security profiles say so.
                if "web_surface" not in {m[0] for m in matched} and "web_surface" not in vetoed \
                        and any(f.id == "web_surface" for f in fams):
                    sp = fm.repo_security_profiles(cwd)
                    if "web_surface" in (sp.get("profiles") or []):
                        evp = (sp.get("evidence") or {}).get("web_surface") or ["web_surface"]
                        matched.append(("web_surface", ["repo:%s" % str(evp[0])[:60]]))
            except Exception:                           # noqa: BLE001
                pass
        for fid, hits in matched:
            gens = bl.generations(fid, root)
            active = bl.active_entries(fid, root)
            if not gens or not active:
                continue
            # HF-11: a family that names a surface_gate is enforced only for prompts the classifier calls
            # applicable. The verdict rides the kind family row (the Stop script's applicability input); an
            # abstention is ledgered under a DIFFERENT kind, which the byte-identical Stop script never reads.
            surface = None
            if getattr(fmap.get(fid), "surface_gate", ""):
                surface = fm.surface_of(fmap[fid], prompt)
                if surface["state"] != "applicable":
                    if sid:
                        acounter = _offer_counter(sid, "family-abstain-" + fid)
                        acounter.parent.mkdir(parents=True, exist_ok=True)
                        adone = int(acounter.read_text().strip() or 0) if acounter.exists() else 0
                        if adone >= MAX_OFFERS:
                            continue
                        acounter.write_text(str(adone + 1))
                    try:
                        import time as _t
                        with (_tower_dir() / "consumption.jsonl").open("a", encoding="utf-8") as fh:
                            fh.write(json.dumps({"ts": _t.time(), "sid": sid, "kind": "family_abstained",
                                                 "family": fid, "surface": surface}) + "\n")
                    except Exception:                   # noqa: BLE001
                        pass
                    continue
            if sid:
                counter = _offer_counter(sid, "family-" + fid)
                counter.parent.mkdir(parents=True, exist_ok=True)
                done = int(counter.read_text().strip() or 0) if counter.exists() else 0
                if done >= MAX_OFFERS or _delivered(payload, "Family baseline %s/B" % fid):
                    continue
                counter.write_text(str(done + 1))
            n = gens[-1]
            stamp = "%s/B%d" % (fid, n)
            sha = bl.generation_sha256(fid, n, root)
            s = sel.select_for_injection(active)
            try:
                import time as _t
                with (_tower_dir() / "consumption.jsonl").open("a", encoding="utf-8") as fh:
                    row = {"ts": _t.time(), "sid": sid, "kind": "family",
                           "family": fid, "judged_under": stamp,
                           "generation_sha256": sha, "hits": list(hits),
                           **s.as_dict()}
                    if surface is not None:
                        row["surface"] = surface
                    fh.write(json.dumps(row) + "\n")
            except Exception:                           # noqa: BLE001
                pass
            lines = ["Family baseline %s (sha256 %s) -- this prompt builds a %s (matched: %s). "
                     "Implement each rule WITHOUT being asked, or state `NO APLICA: <reason>` "
                     "for it. Before calling it done, run `/family-done-gate` (python "
                     "tools/family_baseline.py judge %s --repo .): it judges every active "
                     "entry of this generation, shown here or not:"
                     % (stamp, sha[:12], fid, ", ".join(hits), fid)]
            lines += ["- [%s] %s" % (e.get("id"), e.get("requirement")) for e in s.injected]
            if s.deferred:
                # spec baseline-rule-content-reachability: a deferred NAME is not its content -- say how to read it.
                fb = Path(__file__).resolve().parents[2] / "tools" / "family_baseline.py"
                lines.append("Not shown (prompt ceiling), judged anyway -- READ them before building: "
                             "`python \"%s\" rule %s --deferred` (ids: %s). Until read, the done-gate reports each "
                             "as KNOWLEDGE UNMET." % (fb.as_posix(), fid, ", ".join(str(e.get("id")) for e in s.deferred)))
            if skills_of.get(fid):
                # A family's skills are named here so the prompt that needs them gets them unasked (2026-11-16).
                # The enforcement claim is computed, never asserted: until an ACTIVE entry carries a `taste:` check
                # (web_surface B7+, promoted 2026-11-16) the done-gate does not lint, and saying it does told the model a
                # gate existed that never ran (review of bb4db9f4, M1).
                gated = any(str(e.get("check") or "").startswith("taste:") for e in active)
                lines.append("Skills for a %s -- load BEFORE building (Skill tool): %s. For a web page that means: state "
                             "the one-line Design Read first, then build to the skill's Pre-Flight; %s"
                             % (fid, ", ".join("`%s`" % k for k in skills_of[fid]),
                                "its static half is judged by the done-gate (`taste:` checks)." if gated else
                                "its static half is NOT in this generation's done-gate yet -- run `python -m "
                                "modules.cdio.taste <page>` yourself and fix every critical before calling it done."))
            lines.append("At turn end the Stop hook runs this done-gate on the session's repo and BLOCKS the turn on any "
                         "VIOLATED entry; to declare one inapplicable write `NO APLICA: <entry-id>: <reason>` in your reply.")
            blocks.append("\n".join(lines))
        return "\n\n".join(blocks)
    except Exception:                                   # noqa: BLE001
        return ""


# T3-CT W5c: the tier note recurs on every non-floor prompt (~300 chars, census 14 d: ~3.4M tok/day of UPS rent).
# When the LATEST tier note already delivered into this session (a hook_additional_context row in the transcript,
# after the last compact boundary) states the same verdict, a one-line form replaces the full note. A changed
# verdict, a compact since, or a transcript that cannot be read (UNKNOWN) gets the full note as before. The tier
# recurs late in long sessions, so this reads the transcript TAIL. Kill switch: CPP_OFFER_DEDUPE=0 (shared).
TIER_PREFIX = "ExecutionOS Lite tier: "
TIER_TAIL_BYTES = 4 * 1024 * 1024


TIER_KEYS = ("LIGHT", "STANDARD", "DEEP", "FORENSIC", "NOT MEASURED")


def _tier_key(text: str) -> str:
    """'DEEP' from 'ExecutionOS Lite tier: DEEP — ...', 'NOT MEASURED' from the abstain form; '' if absent.
    The LAST occurrence holding a real verdict wins. Other text shares the prefix: power-pack-reminder.js spells the
    ladder as 'ExecutionOS Lite tier: LIGHT (lookup/fix) | ...' (found on real transcripts), which is not a verdict."""
    key, i = "", text.find(TIER_PREFIX)
    while i >= 0:
        rest = text[i + len(TIER_PREFIX):]
        for stop in (" —", ".", "\n"):
            j = rest.find(stop)
            if j >= 0:
                rest = rest[:j]
        if rest.strip() in TIER_KEYS:
            key = rest.strip()
        i = text.find(TIER_PREFIX, i + 1)
    return key


def _last_tier_on_record(payload: dict):
    """The verdict key of the latest tier note delivered since the last compact; '' if none is on record;
    None when that cannot be observed. Never raises."""
    try:
        import os
        if os.environ.get(DEDUPE_SWITCH, "").strip().lower() in ("0", "off", "false"):
            return None
        tp = str(payload.get("transcript_path") or payload.get("transcriptPath") or "")
        if not tp or not os.path.isfile(tp):
            return None
        size = os.path.getsize(tp)
        with open(tp, "rb") as fh:
            if size > TIER_TAIL_BYTES:
                fh.seek(size - TIER_TAIL_BYTES)
            data = fh.read().decode("utf-8", errors="replace")
        lines = data.splitlines()
        whole = size <= TIER_TAIL_BYTES
        if not whole and lines:
            lines = lines[1:]                           # first line is cut by the seek
        key, seen = "", False
        for line in lines:
            if '"compact_boundary"' in line:
                key, seen = "", True
            elif TIER_PREFIX in line and "hook_additional_context" in line:
                try:
                    a = (json.loads(line).get("attachment") or {})
                except ValueError:
                    continue
                if a.get("type") != "hook_additional_context":
                    continue
                for c in (a.get("content") or []):
                    k = _tier_key(str(c))
                    if k:
                        key, seen = k, True
        if not seen and not whole:
            return None                                 # did not see the whole session: cannot claim absence
        return key
    except Exception:                                   # noqa: BLE001
        return None


def advisory(v: "tier.TierVerdict", payload: dict | None = None) -> str:
    """The text the model sees. Empty when there is nothing worth saying."""
    if not v.by_floor and payload:
        key = "NOT MEASURED" if v.abstained else str(v.tier)
        if _last_tier_on_record(payload) == key:
            # Same TIER, possibly other drivers (review LOW-1): name this prompt's drivers so none is hidden.
            now = ", ".join(cid for cid, _ in v.drivers[:4])
            return (f"{TIER_PREFIX}{key} — same tier as stated earlier in this session"
                    + (f" (drivers now: {now})" if now else "") + "; that note applies to this prompt.")
    if v.abstained:
        return (
            "ExecutionOS Lite tier: NOT MEASURED. Capability contracts matched "
            "this prompt but could not be evaluated from a prompt alone — "
            + "; ".join(v.missing)
            + ". Treat the tier as unestablished rather than LIGHT; gather the "
              "named facts or classify it yourself, and say which you did."
        )
    if v.by_floor:
        return ""          # identical to the standing default; say nothing
    drivers = ", ".join(f"{cid} ({verd})" for cid, verd in v.drivers[:4])
    return (
        f"ExecutionOS Lite tier: {v.tier} — MEASURED, not self-assessed. "
        f"Driven by: {drivers}. "
        "This overrides the 'Default LIGHT' in the standing reminder for this "
        "prompt. Source: modules.gsd_x.tier over capability_runtime."
    )


def subagent_block(payload: dict) -> str:
    """UWSRE OWNER-2: the family baseline for a DELEGATED agent, from SubagentStart.

    A subagent gets no UserPromptSubmit of its own, so it inherited only what its parent pasted into its
    prompt. SubagentStart carries the cwd but no prompt; the repo-evidence route of `family_block` needs
    only the cwd. The parent's session_id is dropped on purpose: the per-session offer counter and the
    transcript "already delivered" check belong to the PARENT, and every subagent starts with an empty
    context, so either would wrongly suppress the block. "" on any error -- never raises.
    """
    try:
        pl = {"cwd": str((payload or {}).get("cwd") or "")}
        return family_block("", pl)
    except Exception:                                   # noqa: BLE001
        return ""


def main() -> int:
    raw = ""
    try:
        raw = sys.stdin.read()
    except Exception:                                   # noqa: BLE001
        pass

    if "--subagent" in sys.argv[1:]:
        try:
            pl = json.loads(raw.lstrip("﻿")) if raw.strip() else {}
        except Exception:                               # noqa: BLE001
            pl = {}
        text = subagent_block(pl if isinstance(pl, dict) else {})
        if text:
            sys.stdout.write(json.dumps({"hookSpecificOutput": {
                "hookEventName": "SubagentStart", "additionalContext": text}}))
        return 0

    prompt = ""
    payload: dict = {}
    try:
        # A UTF-8 BOM (PowerShell 5.1 pipes add one) made json.loads fail and the run record NO_PROMPT with empty
        # stdout -- indistinguishable from "nothing to say" (measured 2026-11-16, campaign 1 laptop step 3).
        raw = raw.lstrip("﻿")
        payload = json.loads(raw) if raw.strip() else {}
        # The harness spells it `prompt`; accept the two other spellings seen
        # across hosts rather than returning silence on a rename.
        for key in ("prompt", "user_prompt", "userPrompt"):
            if isinstance(payload.get(key), str) and payload[key].strip():
                prompt = payload[key]
                break
    except Exception:                                   # noqa: BLE001
        prompt = ""

    if not prompt.strip():
        # Nothing to judge. Recorded anyway: a run that saw no prompt is a fact
        # about delivery, and it must be distinguishable from a run that judged
        # and found nothing.
        heartbeat.record("NO_PROMPT", by_floor=True, abstained=False,
                         informative=False, reason="empty or unparsable payload")
        return 0

    v = tier.classify_prompt(prompt)
    heartbeat.record(v.tier, by_floor=v.by_floor, abstained=v.abstained,
                     informative=v.informative, reason=v.reason)

    # Independent of the tier: a floor-LIGHT prompt still inherits the estate,
    # and a prompt that builds a known family still inherits that family's law.
    pl = payload if isinstance(payload, dict) else {}
    # Recall (vault/specs/prompt-recall.md): the entries relevant to THIS prompt, on every
    # prompt, deduped per session. Its own fail-open; "" when nothing earns a place. Its cost
    # is bounded inside recall.py (WAL + 0.2 s reader timeout), because stdout is written once
    # at exit and gsd_x_tier.js drops the stdout of a killed child: ordering here protects nothing.
    # A family baseline arms a turn-end done-gate, so it is chosen from the Owner's words only: a subagent hand-back
    # that said "hero" armed the web_surface gate on a tooling repo (2026-11-22). Advisory blocks keep the full text.
    from modules.gsd_x.prompt_origin import owner_text
    owner = owner_text(prompt)
    parts = [advisory(v, pl), inherited_block(pl), family_block(owner, pl) if owner else ""]
    try:
        from modules.gsd_x.recall import recall_block
        parts.append(recall_block(prompt, pl))
    except Exception:                                   # noqa: BLE001
        pass
    parts = [p for p in parts if p]
    if parts:
        sys.stdout.write("\n\n".join(parts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
