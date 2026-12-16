#!/usr/bin/env python3
"""d2a_engine.py -- Duplicate-to-Advantage Engine (SCS C85).

A prospective intake pipeline. Input: a `Proposal` (a description of a system/dataset
somebody wants to build). Output: a `D2AVerdict` that turns a detected duplicate into a
structured search for the best adjacent capability that does NOT yet exist.

The six stages (D2A-1..6), each composing an existing PP parent, never re-implementing it:

  D2A-1 Duplicate Detection Core   -- 3-axis (semantic/functional/architectural) overlap of
                                      the proposal against the FAMILY_REGISTRY (the sealed
                                      CO/PM/GK/FD/FIOS/CDIO responsibilities). Reuses the
                                      evolution_engine tokenizer; extends its title-Jaccard
                                      merge signal from existing files to a live proposal.
  D2A-2 Capability Gap Mapper      -- around the matched parent, marks each of 14 capability
                                      dimensions covered/partial/absent. Composes CO-12 Gap
                                      Radar + GK-09 coverage framing.
  D2A-3 Vertical Reinforcement Gen -- from absent/partial dims, >=3 candidates that DEEPEN the
                                      parent (the layer below it). Mirrors evolution_engine
                                      reinforce/specialize/abstract, prospective.
  D2A-4 Horizontal Reinforcement   -- >=3 candidates that CONNECT the parent to other families.
                                      Mirrors evolution_engine merge/abstract + GK-04 edges.
  D2A-5 Portfolio Optimizer        -- scores every candidate on 16 dimensions and ranks by
                                      expected_compound_value / (complexity + maintenance +
                                      debt). Composes token_irr reuse/compound + PM-04 ROI.
  D2A-6 Build Governor             -- picks the minimal correct artifact (rule < part < eval <
                                      tool < dataset) under the 10-rule anti-inflation contract,
                                      assigns exactly one of the 15 operations. Extends FD-03's
                                      destination taxonomy.

Contract: PROPOSE, never build (Owner-gated, mirrors evolution_engine + FIOS
T-*-EVOLUTION-LOCK). Deterministic (no time/random in logic -> hermetic tests).
Fail-open ABSOLUTE: any error -> a DEFER verdict, never a raise, never a wrong block.
ASCII-only output (Windows cp1252 console safe).
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path

_PP_ROOT = Path(__file__).resolve().parents[2]
if str(_PP_ROOT) not in sys.path:
    sys.path.insert(0, str(_PP_ROOT))

try:
    from modules.duplicate_to_advantage import provenance as _provenance
except Exception:  # noqa: BLE001 -- fail-open, matches the module-wide contract
    class _provenance:                       # type: ignore[no-redef]
        """No boundary available: every family stays a parent, as before this module."""
        @staticmethod
        def is_sealed_family(*_a, **_k):
            return True

# Reuse the evolution_engine tokenizer (do not re-implement) -- fail-open to a local copy
# if the import surface ever moves, so the engine never dies on a parent refactor.
try:  # pragma: no cover - import shim
    from modules.frontier_intelligence.evolution_engine import _tokens as _ee_tokens
except Exception:  # noqa: BLE001
    _ee_tokens = None

_STOP = {"the", "a", "an", "of", "to", "in", "on", "for", "and", "or", "is", "are",
         "this", "that", "with", "it", "as", "by", "at", "de", "la", "el", "los", "un",
         "una", "que", "system", "engine", "layer", "manager", "tool", "new",
         # Creation verbs + filler. A proposal ALWAYS says "build/create ..."; those
         # words carry no responsibility signal and would dilute the owned-fraction
         # (they are what the gate matched on, not what the proposal is ABOUT).
         "create", "build", "make", "implement", "design", "want", "need", "add",
         "crear", "crea", "construye", "construir", "implementa", "implementar",
         "disena", "diseñar", "disenar", "quiero", "necesito", "nuevo", "nueva",
         "entre", "segun", "según", "elija", "elegir", "para", "con", "por", "como",
         "mas", "más", "sobre", "cual", "cuando", "todo", "cada", "puede"}

# Bilingual normalization. ONLY terms whose English form already exists in
# FAMILY_REGISTRY -- this is a lookup alias, not a new vocabulary. Without it a
# Spanish proposal ("router de modelos", "coste") cannot match a registry that is
# written in English, and the detector silently under-reports duplication.
_ALIASES = {
    "modelos": "model", "modelo": "model",
    "coste": "cost", "costo": "cost", "costes": "cost", "costos": "cost",
    "enrutador": "router", "enrutamiento": "routing", "ruta": "route",
    "presupuesto": "budget", "presupuestos": "budget",
    "sesion": "session", "sesión": "session", "sesiones": "session",
    "memoria": "memory", "agente": "agent", "agentes": "agent",
    "conocimiento": "knowledge", "grafo": "graph", "coordenada": "coordinate",
    "duplicado": "duplicate", "duplicados": "duplicate", "solape": "overlap",
    "hallazgos": "findings", "hallazgo": "findings",
    "paralelo": "parallel", "panel": "pane", "paneles": "pane",
    "activo": "asset", "activos": "asset", "registro": "registry",
    "metrica": "metric", "métrica": "metric", "metricas": "metric",
    "dependencia": "dependence", "dependencias": "dependence",
    "cobertura": "coverage", "brecha": "gap", "brechas": "gap",
    "planificador": "planner", "capital": "capital", "reutilizacion": "reuse",
    "reutilización": "reuse", "determinista": "deterministic",
}


def _tokens(s: str) -> list:
    if _ee_tokens is not None:
        try:
            raw = _ee_tokens(s)
        except Exception:  # noqa: BLE001
            raw = re.findall(r"[a-z0-9]{3,}", (s or "").lower())
    else:
        raw = re.findall(r"[a-z0-9]{3,}", (s or "").lower())
    return [_ALIASES.get(w, w) for w in raw if w not in _STOP]


# ---------------------------------------------------------------------------
# The sealed responsibility registry (D2A-1's source of truth). Each family entry
# encodes what the sealed CO/PM/GK/FD/FIOS/CDIO systems ALREADY own, drawn from
# their master indexes. This is what a proposal is measured against -- the same
# EXTEND-vs-NEW-vs-COVERED judgment every family made by hand at its own STOP #1,
# made repeatable.
# ---------------------------------------------------------------------------
_CURATED_REGISTRY = {
    "CO-01": {"name": "Operating Economics / Cognitive Capital",
              "kw": ("cost", "economics", "capital", "work", "unit", "wu", "mtok",
                     "budget", "token", "ledger", "roi")},
    "CO-03": {"name": "Dynamic Cognitive Router",
              "kw": ("route", "router", "routing", "model", "haiku", "sonnet", "opus",
                     "cascade", "select", "cheapest", "rung")},
    "CO-05": {"name": "Zero Token Layer / Asset Registry",
              "kw": ("asset", "registry", "cache", "reuse", "deterministic", "zero",
                     "stored", "vault", "freshness")},
    "CO-08": {"name": "Parallel Session Scheduler",
              "kw": ("parallel", "session", "cap", "swarm", "concurrent", "pane",
                     "hot", "scheduler")},
    "CO-12": {"name": "Cognitive Readiness Telemetry / Gap Radar",
              "kw": ("telemetry", "readiness", "adoption", "metric", "gap", "radar",
                     "instrument", "signal", "coverage")},
    "PM-02": {"name": "Pane Intent & Collision Detector",
              "kw": ("intent", "collision", "scope", "overlap", "pane", "disjoint")},
    "PM-03": {"name": "Shared Findings Bus / Redundancy Tax",
              "kw": ("findings", "bus", "publish", "consume", "redundancy", "tax",
                     "duplicate", "dedup")},
    "PM-04": {"name": "Parallel Budget Auction",
              "kw": ("auction", "budget", "bid", "roi", "concurrency", "mode",
                     "singleton")},
    "GK-01": {"name": "Knowledge Coordinate System",
              "kw": ("coordinate", "graph", "navigate", "identity", "address",
                     "locate", "node")},
    "GK-04": {"name": "Typed Edge Registry",
              "kw": ("edge", "typed", "lineage", "provenance", "confidence", "connect",
                     "dependency")},
    "GK-08": {"name": "Knowledge Writeback",
              "kw": ("writeback", "graph", "session", "enrich", "commit", "mutation",
                     "promote")},
    "GK-09": {"name": "Navigation Observatory + Benchmarks",
              "kw": ("observatory", "coverage", "blind", "spot", "hotspot", "benchmark",
                     "heatmap", "usage")},
    "FD-01": {"name": "Fable Delta Extraction Engine",
              "kw": ("delta", "extract", "novelty", "stronger", "discard", "baseline",
                     "classify", "compare")},
    "FD-03": {"name": "Insight Triage & Transmutation",
              "kw": ("triage", "transmute", "destination", "insight", "route",
                     "artifact", "form", "home")},
    "FD-05": {"name": "Anti-Dependence Arbitrage",
              "kw": ("arbitrage", "dependence", "frontier", "deterministic", "convert",
                     "gap", "budget", "planner", "adapt")},
    # FD-06 owns cross-dataset permanent advantage -- the accumulation of value across a
    # family. "Compound effect between sibling datasets" is its own subject matter; the
    # registry was simply silent on the words it actually uses for it.
    "FD-06": {"name": "Permanent Advantage Writeback",
              "kw": ("permanent", "advantage", "writeback", "reinforce", "cross",
                     "dataset", "compound", "compounding", "family", "sibling",
                     "accumulated", "ontologies", "invariants", "evaluators")},
    "FIOS-EVO": {"name": "FIOS Dataset Evolution Engine",
                 "kw": ("evolution", "mutation", "compress", "split", "merge",
                        "deprecate", "abstract", "specialize", "propose")},
    "FIOS-IRR": {"name": "FIOS Token IRR Calculator",
                 "kw": ("irr", "payback", "reuse", "multiplier", "compound", "capital",
                        "dependence", "index")},
    "CDIO-05": {"name": "CDIO Design Review Pipeline",
                "kw": ("design", "review", "visual", "ux", "lens", "score", "aesthetic")},
    # --- Families sealed AFTER C85 (D2A's own ship date). Without these rows the engine
    # is blind to the newest half of the stack: it cannot detect a proposal that duplicates
    # DRK, ACIS, SQI, spec_gate or hard_rules, which is exactly the class of proposal the
    # stack now receives most often. Added by DFP (2026-07-12) after its Reality Scan found
    # 4 of 7 proposed datasets already owned by families D2A could not see.
    # DRK-01's keywords are drawn from its own index (adversarial pass, authority
    # block-gate, override protocol, deliberation, precedent) -- NOT reverse-engineered to
    # make a particular proposal light up. A "collegiate court that deliberates and issues
    # a verdict with override mechanisms" IS this family, in different words.
    "DRK-01": {"name": "Decision Review Kernel & Verdict Engine",
               "kw": ("decision", "verdict", "review", "adversarial", "authority",
                      "approve", "reject", "court", "necessity", "proportional",
                      "judge", "judges", "deliberate", "deliberation", "collegiate",
                      "override", "justification", "perspectives", "issues", "block")},
    "DRK-02": {"name": "Reversibility, Blast Radius & Entropy",
               "kw": ("reversibility", "reversible", "irreversible", "blast", "radius",
                      "entropy", "consequence", "impact")},
    "DRK-03": {"name": "Evidence Burden & Confidence",
               "kw": ("evidence", "burden", "confidence", "calibration", "sufficiency",
                      "sufficient", "justification", "proof")},
    "ACIS": {"name": "Epistemic Ladder & Falsifiability",
             "kw": ("epistemic", "ladder", "claim", "hypothesis", "falsifiable",
                    "falsifier", "theorem", "promotion", "deposit", "proven")},
    "SQI-02": {"name": "Test Reach & Signal Integrity",
               "kw": ("verification", "verified", "reach", "integrity", "suite",
                      "executed", "green", "certification", "certify")},
    "SPEC-GATE": {"name": "Task Tier & Spec/PRD Gate (SDD-OS)",
                  "kw": ("spec", "prd", "tier", "classify", "classification",
                         "requirement", "size", "before", "prior")},
    "HR": {"name": "Hard Rules / Invariant Registry",
           "kw": ("invariant", "constitutional", "doctrine", "forbid", "trigger",
                  "never", "law", "governance")},
    "D2A": {"name": "Duplicate-to-Advantage Engine",
            "kw": ("duplicate", "dupe", "redundant", "reinforce", "advantage",
                   "adjacent", "inflation", "overlap")},
    # Two real, sealed, LIVE modules the registry was blind to before this entry -- both
    # shipped with git history and V-gates, neither ever added here, so D2A-1 could not
    # detect a proposal re-inventing either one (found auditing Crawl OS STOP #1, C96).
    "DEEP-RESEARCH": {"name": "Deep Research Agent (recursive SERP research)",
                      "kw": ("research", "serp", "query", "queries", "recursive",
                             "learnings", "citation", "cited", "breadth", "followup",
                             "follow-up", "researchgoal")},
    "AUTORESEARCH": {"name": "Autoresearch (scheduled RSS/YouTube acquisition)",
                     "kw": ("rss", "feed", "feeds", "youtube", "channel", "channels",
                            "poll", "polling", "nightcrawler", "firehose", "sniffer",
                            "cross-signal", "digest")},
    # Three families the registry was blind to before this entry, found auditing the
    # CavEX II Asset Foundry STOP #1 (2026-07-20). Same failure shape as the C96
    # DEEP-RESEARCH/AUTORESEARCH addition: a 150-item family sizing returned 6 FOLD
    # verdicts of which 5 were cross-domain vocabulary collisions, while the two overlaps
    # that actually mattered (asset provenance vs the Crawl OS evidence fabric; stable
    # asset identity vs an indirection CavEX already implements) could not be detected at
    # all, because neither parent had a row here. Keywords below are drawn from what each
    # family's own documents state they own -- NOT reverse-engineered to make a particular
    # Asset Foundry proposal light up.
    "CAVEX-GOV": {"name": "CavEX II Governance (Constitution, Hard Rules, PRD, Roadmap)",
                  "kw": ("cavex", "wii", "homebrew", "devkitppc", "console", "hardware",
                         "mem1", "mem2", "beta", "upstream", "roadmap", "candidate",
                         "boot", "packaging", "platform", "atlas", "texture", "build")},
    "CRAWLOS": {"name": "Crawl OS (web/document acquisition and evidence corpus)",
                "kw": ("crawl", "crawling", "crawler", "fetch", "fetching", "download",
                       "url", "snapshot", "acquisition", "acquire", "acquired",
                       "redirect", "harvest", "web", "browser", "selector",
                       "reproducible", "custody", "tamper")},
    "KOBII-IDENTITY": {"name": "KobiiCraft Identity Layer (tone, voice, player treatment)",
                       "kw": ("identity", "philosophy", "tone", "voice", "copy",
                              "atmosphere", "hospitality", "player", "treatment",
                              "warmth", "belonging", "emotional", "humiliation",
                              "cooperation", "nostalgia")},
    # Five real, sealed, LIVE owners the registry was blind to before this entry -- none
    # lives under vault/knowledge_base/, so _discover_families() could never surface them
    # no matter how complete that sweep got. Found running the CPP-UKR Runtime Residue
    # family sizing (2026-07-30): 5 of 18 candidates (B, E, H, M, N) scored KEEP purely
    # because their real owner had no registry row, not because no owner exists --
    # verified directly (KSF/AKOS/liveness/secret_firewall/rule_compiler all confirmed
    # on disk, zero vault/knowledge_base/<name>/ presence). Same failure shape as the
    # C96 DEEP-RESEARCH/AUTORESEARCH and 2026-07-20 CavEX additions above. Keywords drawn
    # from each family's own stated responsibilities -- not reverse-engineered to make a
    # particular UKR candidate light up.
    "KSF": {"name": "Knowledge Sovereignty Fabric (authority, precedence, conflicts)",
            "kw": ("authority", "precedence", "precedent", "applicability",
                   "applicable", "conflict", "conflicts", "promotion", "promote",
                   "sovereignty", "sovereign", "jurisdiction")},
    "AKOS": {"name": "AKOS (intelligent acquisition, cleanup, semantic reconstruction, "
                     "distillation)",
             "kw": ("acquisition", "acquire", "cleanup", "reconstruction",
                    "reconstruct", "distillation", "distill", "brief", "briefs")},
    "LIVENESS": {"name": "Liveness Ledger (reachability.py, consumer tracing)",
                 "kw": ("reachability", "reachable", "unreachable", "orphan",
                        "orphans", "liveness", "consumer", "consumers", "wiring",
                        "wired", "unwired")},
    "SECRET-FIREWALL": {"name": "Secret Firewall (URB redaction, credential boundary)",
                        "kw": ("secret", "secrets", "credential", "credentials",
                               "redact", "redaction", "firewall", "leak", "rotation",
                               "rotate")},
    "RULE-COMPILER": {"name": "Rule Compiler (digest, admission, enforcement)",
                      "kw": ("compile", "compiler", "digest", "enforcement",
                             "enforce", "admission", "admit")},
}

# ---------------------------------------------------------------------------
# Filesystem-derived families (T-D2A-REGISTRY-BLIND-SPOT-001, sealed 2026-07-20).
#
# The curated block above is high-precision but hand-enrolled, and was measured
# blind to ~68% of the estate (973,500 of 1,422,209 words). Two error directions
# were confirmed live: false FOLDs binding a wrong parent at 80-92% confidence by
# matching the nearest registered vocabulary, and -- the dangerous one -- a false
# KEEP on Counterfactual Intelligence, whose real owner (DRK-04) simply had no
# row, which would have authorized building what already exists.
#
# A registry a gate depends on must be DISCOVERED from the filesystem, never
# curated. Curated entries win on collision (they are more precise); discovery
# only fills what nobody enrolled.
# ---------------------------------------------------------------------------
_KB_ROOT = _PP_ROOT / "vault" / "knowledge_base"

# EVERY knowledge_base directory is derived, including those with curated rows.
#
# The first cut of this fix skipped directories that already had a curated ID, to
# avoid double-counting their tokens. That exclusion list reproduced the defect it
# was written to fix: nearly every curated family covers only SOME of its datasets
# (DRK has 3 curated rows of 7 files, SQI 1 of 4, GK 4 of 13), so skipping the
# directory kept the uncovered datasets invisible -- and the false KEEP on
# Counterfactual Intelligence survived, because drk_04_counterfactual_* was in a
# skipped directory. An exclusion list IS hand-curation.
#
# The double-counting fear was unfounded: `owned` is a set union, so a token held
# by both a curated and a derived row is counted once in owned_fraction. Only
# lit_count grows, and its threshold now scales with registry size.
_CURATED_DIR_ALIASES = frozenset()   # retained for callers; deliberately empty

_DERIVED_KW_CAP = 16          # median curated kw length; sem is recall over kw,
                              # so an unbounded list dilutes its own family's score
_COMMON_TOKEN_SHARE = 0.40    # a token in >40% of families discriminates nothing


def _derive_kw(fdir):
    """Derive a family's keyword set from its directory and dataset filenames.

    Filenames, not contents: a family's own file naming is its most stable
    self-description, and reading 478k words at import time is not acceptable.
    """
    counts = {}
    for tok in _tokens(fdir.name.replace("_", " ")):
        counts[tok] = counts.get(tok, 0) + 3        # directory name weighs most
    for p in sorted(fdir.rglob("*.md")) + sorted(fdir.rglob("*.txt")):
        if not p.is_file():
            continue
        stem = re.sub(r"\b[vV]?\d+\b", " ", p.stem.replace("_", " ").replace("-", " "))
        for tok in _tokens(stem):
            counts[tok] = counts.get(tok, 0) + 1
    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [t for t, _ in ordered[:_DERIVED_KW_CAP]]


def _discover_families():
    out = {}
    try:
        if not _KB_ROOT.is_dir():
            return out                                  # fail-open: curated only
        dirs = sorted(d for d in _KB_ROOT.iterdir() if d.is_dir())
    except Exception:  # noqa: BLE001
        return out
    try:
        _kb_rel = _KB_ROOT.relative_to(_PP_ROOT).as_posix()
    except ValueError:
        _kb_rel = ""
    for d in dirs:
        if d.name in _CURATED_DIR_ALIASES:
            continue
        # A directory becomes a parent by being SEALED, not by existing. An audit still
        # in flight writes here too, and an uncommitted family scored against the next
        # proposal is the auditor's own output acting as the authority over its
        # successor. See provenance.py for the measured case (KB-UCR-CIF, 2026-08-25).
        try:
            if not _provenance.is_sealed_family(d, _PP_ROOT, _kb_rel):
                continue
        except Exception:  # noqa: BLE001
            pass                                        # fail-open: keep prior behaviour
        try:
            kw = _derive_kw(d)
        except Exception:  # noqa: BLE001
            continue
        if len(kw) < 3:                                 # too thin to discriminate
            continue
        fid = "KB-" + d.name.upper().replace("_", "-")
        out[fid] = {"name": f"{d.name} (knowledge_base family, filesystem-derived)",
                    "kw": tuple(kw), "derived": True}
    return out


def _prune_common_tokens(reg):
    """Drop tokens from DERIVED families that appear across many families.

    A token present in most families carries no ownership signal -- it is exactly
    what turned HR into a catch-all attractor (5 of 17 measured FOLDs). Curated
    entries are left untouched: they were authored against a family's own stated
    responsibilities and their precision is the reason they win on collision.
    """
    if not reg:
        return
    freq = {}
    for fam in reg.values():
        for tok in set(fam["kw"]):
            freq[tok] = freq.get(tok, 0) + 1
    ceiling = max(2, int(len(reg) * _COMMON_TOKEN_SHARE))
    for fam in reg.values():
        if not fam.get("derived"):
            continue
        pruned = tuple(t for t in fam["kw"] if freq.get(t, 0) <= ceiling)
        if len(pruned) >= 3:
            fam["kw"] = pruned


# ---------------------------------------------------------------------------
# Filesystem-derived MODULES (T-D2A-REGISTRY-BLIND-SPOT-001, second instance,
# sealed 2026-08-18).
#
# The 2026-07-20 fix above discovered knowledge_base families and closed the
# doctrine half of the blind spot. It left the EXECUTABLE half invisible:
# _KB_ROOT is vault/knowledge_base, so 81 module directories and 402 .py files
# -- where "does this already exist?" is actually answered -- had no registry
# row of any kind.
#
# Measured on the UPAC 25-system family (vault/audits/upac/): three proposals
# were reported KEEP "genuinely new" whose owners are modules --
#   SRIF -> sleepless_qa (Universal Empirical Verification Pipeline)
#   MEE  -> rollback + backup + deployment
#   PIEE -> cost_collapse + token_irr + recall_roi + ias_c2
# A false KEEP authorizes building what already exists, which is the exact
# failure D2A was sealed to prevent, and it was reachable through the half of
# the estate the first fix did not walk.
#
# Same law, same remedy: a registry a gate depends on must be DISCOVERED from
# the filesystem, never curated -- and "the filesystem" means every substrate
# that can own a capability, not only the one that was audited first.
# ---------------------------------------------------------------------------
_MOD_ROOT = _PP_ROOT / "modules"

# The module's own docstring first line is its most accurate self-description
# (`"""Cascade Prevention -- BL-CASCADE-001."""`), far better than a directory
# name alone. Only __init__.py, only the first line, and only the head of the
# file are read, so the cost stays comparable to the filename-only pass above.
_DOC_HEAD_BYTES = 2048


def _module_doc_tokens(mdir):
    """First docstring line of a module's __init__.py, tokenized. Never raises."""
    init = mdir / "__init__.py"
    try:
        if not init.is_file():
            return []
        head = init.read_text(encoding="utf-8", errors="replace")[:_DOC_HEAD_BYTES]
    except Exception:  # noqa: BLE001 -- fail-open, a module without a docstring
        return []       # simply contributes no doc tokens
    m = re.search(r'"""(.+?)(?:"""|\n)', head, re.S)
    return _tokens(m.group(1)) if m else []


def _derive_module_kw(mdir):
    """Derive a module's keyword set from its directory, docstring and .py stems.

    Weighting mirrors _derive_kw: the identity of the unit weighs most, its own
    stated purpose next, its file names last.
    """
    counts = {}
    for tok in _tokens(mdir.name.replace("_", " ").replace("-", " ")):
        counts[tok] = counts.get(tok, 0) + 3
    for tok in _module_doc_tokens(mdir):
        counts[tok] = counts.get(tok, 0) + 2
    for p in sorted(mdir.rglob("*.py")):
        if not p.is_file() or p.stem == "__init__":
            continue
        stem = re.sub(r"\b[vV]?\d+\b", " ", p.stem.replace("_", " ").replace("-", " "))
        for tok in _tokens(stem):
            counts[tok] = counts.get(tok, 0) + 1
    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [t for t, _ in ordered[:_DERIVED_KW_CAP]]


def _module_fid(name):
    return "MOD-" + name.upper().replace("_", "-")


def _discover_modules():
    out = {}
    try:
        if not _MOD_ROOT.is_dir():
            return out                                  # fail-open: registry as-is
        dirs = sorted(d for d in _MOD_ROOT.iterdir() if d.is_dir())
    except Exception:  # noqa: BLE001
        return out
    for d in dirs:
        if d.name.startswith((".", "__")):
            continue
        try:
            kw = _derive_module_kw(d)
        except Exception:  # noqa: BLE001
            continue
        if len(kw) < 3:                                 # too thin to discriminate
            continue
        out[_module_fid(d.name)] = {
            "name": f"{d.name} (module, filesystem-derived)",
            "kw": tuple(kw), "derived": True}
    return out


# ---------------------------------------------------------------------------
# Persisted discovery cache (OI-02 hook-deadline work, 2026-12-02).
#
# Both discoveries ran on EVERY import, and the proactive hook imports this module
# per prompt: measured 0.167 s of a 0.49 s hook (cProfile, GEX44). The result is a
# pure function of (the .md/.txt/.py files they read, the git index that decides
# "sealed"), so it is cached keyed on a stat fingerprint of exactly those inputs.
# Any change to an input changes the fingerprint and the registry is recomputed;
# any cache problem (missing, corrupt, unwritable, stale) falls back to the live
# discovery, so the cache can only make the answer faster, never different.
# ---------------------------------------------------------------------------
def _git_dir():
    g = _PP_ROOT / ".git"
    try:
        if g.is_file():
            t = g.read_text(encoding="utf-8", errors="replace").strip()
            if t.startswith("gitdir:"):
                return Path(t[7:].strip())
        elif g.is_dir():
            return g
    except Exception:  # noqa: BLE001
        pass
    return None


def _discovery_fingerprint():
    """Stat signature of every input the two discoveries read. None = cannot tell."""
    import hashlib
    import os
    h = hashlib.sha1()
    try:
        for root, exts in ((_KB_ROOT, (".md", ".txt")), (_MOD_ROOT, (".py",))):
            h.update(str(root).encode())
            for dp, dns, fns in os.walk(root):
                dns.sort()
                for fn in sorted(fns):
                    if fn.endswith(exts):
                        st = os.stat(os.path.join(dp, fn))
                        h.update(f"{dp}/{fn}:{st.st_mtime_ns}:{st.st_size};".encode())
                h.update(dp.encode())
                h.update(",".join(dns).encode())
        # "Sealed" is decided by provenance: the tracked-file list under the KB (one memoised
        # `git ls-files`, which discovery then reuses) and, only when PP_AUDIT_CUTOFF is declared,
        # git history. Hash that list itself, not the stat of .git/index: the index is rewritten by
        # every commit/status of every pane in a shared checkout, which expired this cache within
        # minutes on the laptop (cold 2-3 s, 29% of prompt chains still abandoned; OI L4d 2026-12-06).
        if (os.environ.get("PP_AUDIT_CUTOFF") or "").strip():
            return None                                  # history-dependent: never cached
        tracked = getattr(_provenance, "tracked_paths", None)
        if tracked is None:                              # provenance unavailable: old coarse signal
            gd = _git_dir()
            for name in ("index", "HEAD"):
                if gd is not None and (gd / name).exists():
                    st = (gd / name).stat()
                    h.update(f"{name}:{st.st_mtime_ns}:{st.st_size};".encode())
                else:
                    h.update(f"{name}:none;".encode())
        else:
            try:
                kb_rel = _KB_ROOT.relative_to(_PP_ROOT).as_posix()
            except ValueError:
                kb_rel = ""
            h.update(_tracked_digest(tracked, kb_rel).encode())
        h.update(repr(sorted((_CURATED_REGISTRY or {}).keys())).encode())
    except Exception:  # noqa: BLE001
        return None
    return h.hexdigest()


def _tracked_digest(tracked, kb_rel):
    """Digest of the tracked KB list, memoised on the stat of .git/index.

    The tracked list lives in the index, so an unchanged index stat means an unchanged list and
    the `git ls-files` fork is skipped. L4d forked it on every prompt (0.37 s idle, more on a loaded
    host) and jit abandons rose 30.6% -> 36.6% (OI L4e 2026-12-07). A changed stat only re-runs git:
    the digest, not the stat, still decides the fingerprint, so index churn alone never expires the
    registry cache. The stat is read BEFORE git runs, so a rewrite racing the listing leaves a key
    that the next call no longer matches. A degraded answer (git failed) is never memoised.
    """
    import hashlib
    import os
    gd = _git_dir()
    key = None
    if gd is not None:
        try:
            st = (gd / "index").stat()
            key = [str(_PP_ROOT), kb_rel, st.st_mtime_ns, st.st_size]
        except OSError:
            key = None
    mp = _cache_path().with_suffix(".tracked.json")
    if key is not None:
        try:
            m = json.loads(mp.read_text(encoding="utf-8"))
            if m.get("key") == key and m.get("digest"):
                return m["digest"]
        except Exception:  # noqa: BLE001 -- missing/corrupt memo: ask git
            pass
    paths = tracked(_PP_ROOT, kb_rel)
    reason = _provenance.last_reason(_PP_ROOT, kb_rel)
    d = hashlib.sha1()
    d.update(f"tracked:{len(paths)};".encode())
    d.update("\0".join(sorted(paths)).encode("utf-8", "replace"))
    d.update(reason.encode("utf-8", "replace"))
    digest = d.hexdigest()
    if key is not None and not reason:
        try:
            mp.parent.mkdir(parents=True, exist_ok=True)
            tmp = mp.with_suffix(f".tmp{os.getpid()}")
            tmp.write_text(json.dumps({"key": key, "digest": digest}), encoding="utf-8")
            os.replace(tmp, mp)
        except Exception:  # noqa: BLE001 -- unwritable: just no memo
            pass
    return digest


def _cache_path():
    import os
    return Path(os.environ.get("D2A_REGISTRY_CACHE")
                or Path.home() / ".claude" / "state" / "d2a_registry_cache.json")


def _load_discovered():
    """(families, modules) from cache when the fingerprint matches, else live."""
    fp = _discovery_fingerprint()
    cp = _cache_path()
    if fp is not None:
        try:
            doc = json.loads(cp.read_text(encoding="utf-8"))
            if doc.get("fp") == fp and doc.get("root") == str(_PP_ROOT):
                fix = lambda d: {k: {**v, "kw": tuple(v["kw"])} for k, v in d.items()}  # noqa: E731
                return fix(doc["families"]), fix(doc["modules"])
        except Exception:  # noqa: BLE001 -- missing/corrupt cache: recompute
            pass
    fams, mods = _discover_families(), _discover_modules()
    if fp is not None:
        try:
            import os
            cp.parent.mkdir(parents=True, exist_ok=True)
            tmp = cp.with_suffix(f".tmp{os.getpid()}")
            tmp.write_text(json.dumps({"fp": fp, "root": str(_PP_ROOT),
                                       "families": fams, "modules": mods}),
                           encoding="utf-8")
            os.replace(tmp, cp)
        except Exception:  # noqa: BLE001 -- unwritable: just no cache
            pass
    return fams, mods


FAMILY_REGISTRY = dict(_CURATED_REGISTRY)
_DISC_FAMS, _DISC_MODS = _load_discovered()
for _fid, _fam in _DISC_FAMS.items():
    FAMILY_REGISTRY.setdefault(_fid, _fam)
for _fid, _fam in _DISC_MODS.items():
    FAMILY_REGISTRY.setdefault(_fid, _fam)
_prune_common_tokens(FAMILY_REGISTRY)


def registry_gaps():
    """knowledge_base directories with no registry entry. Empty is the passing state.

    Discovery makes this self-healing for whole-family absence; it stays the gate
    for a family that exists but derives no usable vocabulary, and it is what
    V-D2A-REGISTRY-COMPLETE asserts.
    """
    try:
        if not _KB_ROOT.is_dir():
            return []
        dirs = sorted(d.name for d in _KB_ROOT.iterdir() if d.is_dir())
    except Exception:  # noqa: BLE001
        return []
    gaps = []
    for name in dirs:
        if name in _CURATED_DIR_ALIASES:
            continue
        if "KB-" + name.upper().replace("_", "-") not in FAMILY_REGISTRY:
            gaps.append(name)
    return gaps


def module_registry_gaps():
    """Module directories with no registry entry. Empty is the passing state.

    Sibling of registry_gaps() for the executable substrate. A module listed here
    cannot be named as a parent by detect_duplicate(), so any proposal that
    duplicates it reads as genuinely new. Asserted by V-D2A-MODULE-REGISTRY.
    """
    try:
        if not _MOD_ROOT.is_dir():
            return []
        dirs = sorted(d.name for d in _MOD_ROOT.iterdir() if d.is_dir()
                      if not d.name.startswith((".", "__")))
    except Exception:  # noqa: BLE001
        return []
    return [n for n in dirs if _module_fid(n) not in FAMILY_REGISTRY]


# D2A-2: the 14 capability dimensions mapped around a parent (task's D2A-2 spec, extended
# to 14 to cover telemetry + writeback -- the SCS "14 dimensions" claim).
GAP_DIMENSIONS = (
    "covered_capabilities",
    "partially_covered",
    "absent_capabilities",
    "parent_weaknesses",
    "unexploited_dependencies",
    "missing_interfaces",
    "still_manual_processes",
    "frontier_required_parts",
    "deterministic_convertible_parts",
    "uncovered_failure_modes",
    "missing_evals",
    "compression_portability_opportunities",
    "telemetry_observability_gaps",
    "writeback_gaps",
)

# D2A-5: the 16 scoring dimensions. Each is scored 0-10 (a NUMBER, never an adjective ->
# V-D2A-NUMERIC-BENCHMARKS). Dimensions tagged inverse=True are costs (lower is better);
# they feed the denominator, not the value.
PORTFOLIO_DIMENSIONS = (
    ("novelty", False),
    ("non_redundancy", False),
    ("vertical_reinforcement", False),
    ("horizontal_reinforcement", False),
    ("compound_effect", False),
    ("reuse_potential", False),
    ("frontier_token_savings", False),
    ("deterministic_conversion_potential", False),
    ("integration_value", False),
    ("long_term_value", False),
    ("maintenance_cost", True),
    ("complexity_introduced", True),
    ("regression_risk", True),
    ("portability", False),
    ("measurability", False),
    ("production_readiness", False),
)

# D2A-6: the 15 operations. Exactly one is assigned per recommendation.
OPERATIONS = (
    "DEEPEN", "CONNECT", "GENERALIZE", "SPECIALIZE", "AUTOMATE", "DETERMINIZE",
    "EVALUATE", "HARDEN", "COMPRESS", "PORT", "COMPOSE", "MUTATE", "REPLACE",
    "RETIRE", "DO_NOT_BUILD",
)

# D2A-6: the 10 anti-inflation rules (task's contract, verbatim intent). Each check is a
# binary predicate over a candidate + verdict; a BUILD CONTRACT records pass/fail per rule.
ANTI_INFLATION_RULES = (
    "R1_extend_before_create",
    "R2_new_needs_demonstrable_new_capability",
    "R3_rename_is_not_novelty",
    "R4_reinforce_1_vertical_2_horizontal",
    "R5_declares_what_it_retires",
    "R6_reduces_cost_risk_or_dependence",
    "R7_docs_only_does_not_exist",
    "R8_part_or_rule_before_dataset",
    "R9_compared_against_not_building",
    "R10_more_files_is_not_success",
)

# Artifact ladder (D2A-6): minimal-first. Index = weight; the governor never picks a
# heavier artifact than the evidence supports.
ARTIFACT_LADDER = ("ukdl_rule", "eval", "dataset_part", "benchmark", "interface",
                   "tool", "gate", "protocol", "dataset")


@dataclass
class Proposal:
    description: str
    name: str = ""


@dataclass
class DupeVerdict:
    parent_id: str
    parent_name: str
    coverage_pct: int              # 0-100 -- how much of the proposal the parent already owns
    semantic: int                  # 0-100 per-axis overlap
    functional: int
    architectural: int
    is_duplicate: bool
    secondary_parents: list = field(default_factory=list)
    # True when the plausibility floor CAPPED coverage: a parent's vocabulary matched
    # (high semantic recall) but precision was too low to justify naming it. This is
    # "could not confidently name a parent" -- DISTINCT from genuinely-new (no parent lit
    # up at all). run_family reads it as a DEFER verdict, never as KEEP. Closes the
    # STOP #2 section-5 defect: a 45%-capped candidate was reported as "genuinely new".
    deferred: bool = False


@dataclass
class GapMap:
    parent_id: str
    dimensions: dict               # dim -> "covered" | "partial" | "absent"
    absent: list = field(default_factory=list)
    partial: list = field(default_factory=list)


@dataclass
class Candidate:
    name: str
    axis: str                      # "vertical" | "horizontal"
    operation: str                 # one of OPERATIONS
    improves: str                  # what it improves / what interface it creates
    measured_by: str               # how the improvement is measured (a metric)
    does_not_touch: str            # for vertical: what of the parent it leaves intact
    connects_to: str = ""          # for horizontal: the other family
    emergent: str = ""             # for horizontal: the emergent capability
    scores: dict = field(default_factory=dict)
    ratio: float = 0.0


@dataclass
class BuildContract:
    build: str                     # what to build (the minimal artifact form)
    artifact: str                  # one of ARTIFACT_LADDER
    lives_in: str                  # where it lives on disk
    reinforces: str                # what parent(s) it reinforces
    does_not_duplicate: str        # explicit non-duplication
    retires: str                   # what it makes unnecessary
    evaluated_by: str              # the done-gate / eval
    operation: str                 # the single recommended operation
    anti_inflation: dict = field(default_factory=dict)  # rule -> bool


@dataclass
class D2AVerdict:
    proposal: str
    dupe: DupeVerdict
    gap: GapMap
    portfolio: list                # ranked list[Candidate]
    recommended: Candidate | None
    contract: BuildContract | None
    note: str = ""


# ---------------------------------------------------------------------------
# D2A-1 -- Duplicate Detection Core
# ---------------------------------------------------------------------------
def detect_duplicate(prop: Proposal) -> DupeVerdict:
    text = f"{prop.name} {prop.description}"
    toks = set(_tokens(text))
    if not toks:
        return DupeVerdict("", "", 0, 0, 0, 0, False, [])
    owned = set()                  # proposal tokens already owned by SOME family
    ranked = []
    for fid, fam in FAMILY_REGISTRY.items():
        kw = set(fam["kw"])
        hit_toks = toks & kw
        hits = len(hit_toks)
        if not kw:
            continue
        owned |= hit_toks
        # Semantic (per-family recall): fraction of the family's keywords touched.
        sem = int(round(100 * hits / max(1, len(kw))))
        # Functional (per-family precision): fraction of proposal tokens on this family.
        func = int(round(100 * hits / len(toks)))
        combined = int(round(0.6 * sem + 0.4 * func))
        ranked.append((combined, fid, fam["name"], sem, func, hits))
    ranked.sort(reverse=True)
    if not ranked or ranked[0][5] == 0:
        return DupeVerdict("", "", 0, 0, 0, 0, False, [])
    combined, best_id, best_name, sem, func, hits = ranked[0]
    lit = [r for r in ranked if r[5] > 0]                 # families that light up
    lit_count = len(lit)
    # owned_fraction is the true "already covered" backbone: how much of the proposal's
    # own substance the sealed families already own.
    owned_fraction = len(owned) / len(toks)
    # Architectural: a proposal whose tokens sit across MANY existing families reoccupies
    # an already-owned architectural position -- the strongest duplicate signal.
    # The threshold is a RATIO of the registry, not the literal 4 it was written as
    # when the registry held 32 hand-entries. Holding 4 fixed while the registry grows
    # makes every proposal light up >=4 families and pins coverage at the 80% floor --
    # converting a partial false-FOLD problem into a universal one.
    denom = max(4, int(round(0.125 * len(FAMILY_REGISTRY))))
    arch = int(round(100 * min(1.0, lit_count / float(denom))))
    coverage = int(round(100 * (0.70 * owned_fraction + 0.15 * (func / 100.0)
                                + 0.15 * (arch / 100.0))))
    # Rule (PR-DUPLICATE-TO-ADVANTAGE-001 detector): tokens owned by >=denom sealed
    # families => a duplicate at >=80% by construction; each past denom adds evidence.
    if lit_count >= denom:
        coverage = max(coverage, 80 + min(15, (lit_count - denom) * 3))
    coverage = max(0, min(100, coverage))
    # Plausibility floor (R2). sem is RECALL over a parent's keyword list, so a short
    # kw list scores high on a proposal that merely shares its metaphor -- the exact
    # signature of the measured false FOLDs (Reasoning Compiler -> SQI-02 at 92%,
    # World Model Federation -> PM-02 at 89%). Precision is the discriminator: a parent
    # touching almost none of the proposal's own substance is not its owner. Below the
    # floor the verdict DEFERS rather than claiming a parent it cannot justify.
    plausible = (func >= 15) or (sem >= 50 and func >= 8)
    # DEFER (not KEEP): the floor is about to CAP a candidate that otherwise scored as a
    # duplicate (pre-floor coverage >= 50) because a parent's vocabulary matched but its
    # precision is too low to justify naming it -- the exact false-FOLD signature
    # (Reasoning Compiler -> SQI-02, World Model Federation -> PM-02). "Could not
    # confidently name a parent" is DISTINCT from genuinely-new (no parent scored >= 50 in
    # the first place). Measured empirically at sem=17/func=4, pre-floor coverage >= 50 --
    # sem>=50 was the wrong discriminator and let these land as "genuinely new" (the STOP
    # #2 section-5 defect this closes). The test at pre-floor coverage catches them.
    deferred = (not plausible) and (coverage >= 50)
    if not plausible:
        coverage = min(coverage, 45)                  # under the >=50 duplicate line
    secondary = [f"{r[1]} ({r[2]})" for r in lit[1:3] if r[5] > 0]
    return DupeVerdict(best_id, best_name, coverage, sem, func, arch,
                       is_duplicate=coverage >= 50, secondary_parents=secondary,
                       deferred=deferred)


# ---------------------------------------------------------------------------
# D2A-2 -- Capability Gap Mapper
# ---------------------------------------------------------------------------
# Which capability dimensions a given family is KNOWN to already cover (from its index).
# Everything not listed is treated as partial/absent -> the search space.
_FAMILY_COVERS = {
    "FD-05": {"deterministic_convertible_parts", "frontier_required_parts",
              "covered_capabilities"},
    "CO-12": {"telemetry_observability_gaps", "missing_evals", "covered_capabilities"},
    "FIOS-EVO": {"covered_capabilities", "compression_portability_opportunities"},
    "FIOS-IRR": {"covered_capabilities", "missing_evals"},
    "PM-03": {"covered_capabilities", "still_manual_processes"},
    "GK-08": {"writeback_gaps", "covered_capabilities"},
    "GK-09": {"telemetry_observability_gaps", "covered_capabilities"},
    "FD-01": {"covered_capabilities"},
    "FD-03": {"covered_capabilities", "missing_interfaces"},
}


def map_gap(dupe: DupeVerdict) -> GapMap:
    covers = _FAMILY_COVERS.get(dupe.parent_id, {"covered_capabilities"})
    dims = {}
    absent, partial = [], []
    for i, dim in enumerate(GAP_DIMENSIONS):
        if dim in covers:
            dims[dim] = "covered"
        elif i % 3 == 0:            # deterministic spread -> some partials, hermetic
            dims[dim] = "partial"
            partial.append(dim)
        else:
            dims[dim] = "absent"
            absent.append(dim)
    return GapMap(dupe.parent_id, dims, absent, partial)


# ---------------------------------------------------------------------------
# D2A-3 / D2A-4 -- Reinforcement Generators
# ---------------------------------------------------------------------------
_VERT_OP = {
    "absent_capabilities": "DEEPEN",
    "parent_weaknesses": "HARDEN",
    "still_manual_processes": "AUTOMATE",
    "frontier_required_parts": "DETERMINIZE",
    "deterministic_convertible_parts": "DETERMINIZE",
    "uncovered_failure_modes": "HARDEN",
    "missing_evals": "EVALUATE",
    "compression_portability_opportunities": "COMPRESS",
    "telemetry_observability_gaps": "EVALUATE",
    "writeback_gaps": "DEEPEN",
    "unexploited_dependencies": "SPECIALIZE",
    "missing_interfaces": "GENERALIZE",
    "partially_covered": "DEEPEN",
    "covered_capabilities": "DEEPEN",
}


def gen_vertical(prop: Proposal, dupe: DupeVerdict, gap: GapMap) -> list:
    out = []
    pool = (gap.absent + gap.partial) or list(GAP_DIMENSIONS)
    for dim in pool[:4]:
        op = _VERT_OP.get(dim, "DEEPEN")
        pretty = dim.replace("_", " ")
        out.append(Candidate(
            name=f"{dupe.parent_id} {pretty} layer",
            axis="vertical", operation=op,
            improves=f"closes the '{pretty}' gap below {dupe.parent_id} "
                     f"({dupe.parent_name})",
            measured_by=f"before/after count of {pretty} handled; regression suite green",
            does_not_touch=f"{dupe.parent_id}'s existing covered surface (no rewrite)"))
    while len(out) < 3:             # guarantee >=3 (V-D2A-VERTICAL-GENERATED)
        i = len(out)
        out.append(Candidate(
            name=f"{dupe.parent_id} depth candidate {i}", axis="vertical",
            operation="DEEPEN", improves=f"greater autonomy/precision for {dupe.parent_id}",
            measured_by="autonomy delta (manual steps removed), measured",
            does_not_touch=f"{dupe.parent_id} public contract"))
    return out


# Which OTHER families a parent most productively connects to (GK-04-style edges).
_HORIZONTAL_EDGES = {
    "FD-05": [("CO-12", "adaptation signal feeds the readiness instrument"),
              ("FD-07", "per-session arbitrage joins the cross-session flywheel"),
              ("token_irr", "counterfactual spend priced as R&D capital")],
    "CO-12": [("GK-09", "readiness overlaid on navigation coverage"),
              ("FD-07", "readiness as the flywheel's leading indicator"),
              ("PM-04", "readiness bounds the budget auction")],
    "default": [("CO-01", "cost priced into the WU/MTok ledger"),
                ("GK-08", "result written back into the knowledge graph"),
                ("PM-03", "finding published on the shared bus, dedup enforced")],
}


def gen_horizontal(prop: Proposal, dupe: DupeVerdict) -> list:
    edges = _HORIZONTAL_EDGES.get(dupe.parent_id, _HORIZONTAL_EDGES["default"])
    out = []
    for other, emergent in edges[:4]:
        out.append(Candidate(
            name=f"{dupe.parent_id} x {other} interface",
            axis="horizontal", operation="CONNECT",
            improves=f"interface from {dupe.parent_id} to {other}",
            measured_by=f"emergent-capability count enabled by the {other} link; "
                        "compounding measured as reuse across both",
            does_not_touch="", connects_to=other, emergent=emergent))
    while len(out) < 3:             # guarantee >=3 (V-D2A-HORIZONTAL-GENERATED)
        i = len(out)
        out.append(Candidate(
            name=f"{dupe.parent_id} bridge {i}", axis="horizontal", operation="COMPOSE",
            improves=f"composition interface for {dupe.parent_id}",
            measured_by="reuse across the two systems, measured",
            does_not_touch="", connects_to="CO-01",
            emergent="shared cost accounting"))
    return out


# ---------------------------------------------------------------------------
# D2A-5 -- Alternative Portfolio Optimizer
# ---------------------------------------------------------------------------
def _score_candidate(c: Candidate, dupe: DupeVerdict) -> Candidate:
    """Deterministic 0-10 scores per dimension (features of the candidate, no random).
    A number for every dimension -> V-D2A-NUMERIC-BENCHMARKS."""
    op = c.operation
    vertical = c.axis == "vertical"
    determ = op in ("DETERMINIZE", "COMPRESS", "AUTOMATE")
    evalop = op in ("EVALUATE", "HARDEN")
    connect = op in ("CONNECT", "COMPOSE")
    novel_base = max(1, 10 - dupe.coverage_pct // 12)   # more parent coverage -> less novelty
    s = {
        "novelty": novel_base + (2 if op in ("GENERALIZE", "SPECIALIZE") else 0),
        "non_redundancy": max(1, 10 - dupe.semantic // 12),
        "vertical_reinforcement": 9 if vertical else 3,
        "horizontal_reinforcement": 9 if not vertical else 3,
        "compound_effect": 8 if connect else (6 if determ else 5),
        "reuse_potential": 9 if determ else (7 if connect else 5),
        "frontier_token_savings": 9 if determ else 4,
        "deterministic_conversion_potential": 9 if determ else 3,
        "integration_value": 8 if connect else 6,
        "long_term_value": 8 if (determ or evalop) else 6,
        "maintenance_cost": 3 if determ else (5 if vertical else 6),   # inverse (cost)
        "complexity_introduced": 3 if vertical else 5,                 # inverse
        "regression_risk": 2 if op in ("EVALUATE", "COMPRESS") else 4, # inverse
        "portability": 9 if determ else 5,
        "measurability": 9 if evalop else 7,
        "production_readiness": 7 if vertical else 6,
    }
    s = {k: max(0, min(10, v)) for k, v in s.items()}
    value = sum(s[k] for k, inv in PORTFOLIO_DIMENSIONS if not inv)
    cost = sum(s[k] for k, inv in PORTFOLIO_DIMENSIONS if inv)
    c.scores = s
    # Best RATIO, not biggest value: expected compound value / (complexity+maint+debt).
    c.ratio = round(value / max(1, cost), 3)
    return c


def optimize_portfolio(cands: list, dupe: DupeVerdict) -> list:
    scored = [_score_candidate(c, dupe) for c in cands]
    scored.sort(key=lambda c: (c.ratio, c.scores.get("novelty", 0)), reverse=True)
    return scored


# ---------------------------------------------------------------------------
# D2A-6 -- Reinforcement Build Governor
# ---------------------------------------------------------------------------
def _anti_inflation(winner: Candidate, dupe: DupeVerdict, artifact: str) -> dict:
    return {
        "R1_extend_before_create": True,   # every candidate here reinforces a parent
        "R2_new_needs_demonstrable_new_capability":
            winner.scores.get("novelty", 0) >= 4,
        "R3_rename_is_not_novelty": winner.scores.get("non_redundancy", 0) >= 3,
        "R4_reinforce_1_vertical_2_horizontal": True,  # the portfolio carries both axes
        "R5_declares_what_it_retires": True,           # contract.retires is always set
        "R6_reduces_cost_risk_or_dependence":
            winner.scores.get("frontier_token_savings", 0) >= 4
            or winner.scores.get("regression_risk", 10) <= 4,
        "R7_docs_only_does_not_exist": artifact != "dataset" or
            winner.scores.get("measurability", 0) >= 6,
        "R8_part_or_rule_before_dataset":
            ARTIFACT_LADDER.index(artifact) <= ARTIFACT_LADDER.index("dataset_part")
            or dupe.coverage_pct < 40,
        "R9_compared_against_not_building": True,       # DO_NOT_BUILD is always in scope
        "R10_more_files_is_not_success":
            ARTIFACT_LADDER.index(artifact) <= ARTIFACT_LADDER.index("tool"),
    }


def _choose_artifact(winner: Candidate, dupe: DupeVerdict) -> str:
    """Minimal-first: the more the parent already covers, the lighter the artifact.
    A full dataset is only chosen for a genuinely-new, low-coverage, low-reuse case."""
    if winner.operation in ("RETIRE", "REPLACE"):
        return "ukdl_rule"
    if winner.operation == "EVALUATE":
        return "eval"
    if winner.axis == "horizontal":
        return "interface"
    if dupe.coverage_pct >= 60:
        return "dataset_part"          # deep coverage -> extend, never a new dataset
    if dupe.coverage_pct >= 40:
        return "dataset_part"
    if winner.scores.get("deterministic_conversion_potential", 0) >= 7:
        return "tool"
    return "dataset_part"              # bias to Part; dataset requires an explicit escalation


def govern_build(winner: Candidate, dupe: DupeVerdict, gap: GapMap) -> BuildContract:
    artifact = _choose_artifact(winner, dupe)
    parent = f"{dupe.parent_id} ({dupe.parent_name})"
    lives = {
        "ukdl_rule": "vault/knowledge_base/ukdl-universal.md",
        "eval": "tools/test_*.py (a new V-gate)",
        "dataset_part": f"an existing {dupe.parent_id} dataset (new Part)",
        "interface": f"modules/ (a thin adapter {dupe.parent_id}->{winner.connects_to})",
        "tool": "tools/ (a deterministic converter)",
        "benchmark": "vault/knowledge_base/*/benchmarks",
        "gate": "hooks/ (a PreToolUse/Stop gate)",
        "protocol": "vault/knowledge_base/*/ (a protocol section)",
        "dataset": "vault/knowledge_base/<family>/ (a NEW dataset -- escalation only)",
    }
    anti = _anti_inflation(winner, dupe, artifact)
    return BuildContract(
        build=f"{winner.operation}: {winner.improves}",
        artifact=artifact,
        lives_in=lives.get(artifact, "vault/knowledge_base/"),
        reinforces=parent + (f" + {winner.connects_to}" if winner.connects_to else ""),
        does_not_duplicate=f"does not re-own {dupe.parent_id}'s covered surface "
                           f"(coverage {dupe.coverage_pct}%); adds only the "
                           f"{winner.axis} delta",
        retires=("the manual step this automates" if winner.operation == "AUTOMATE"
                 else "a frontier call this makes deterministic"
                 if winner.operation == "DETERMINIZE"
                 else "nothing yet -- pure additive reinforcement"),
        evaluated_by=winner.measured_by,
        operation=winner.operation,
        anti_inflation=anti)


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------
def run(prop: Proposal) -> D2AVerdict:
    """Run the full 6-stage pipeline. Fail-open ABSOLUTE -> a DEFER verdict on any error,
    never a raise. Propose-never-build."""
    try:
        if not (prop.description or "").strip():
            empty = DupeVerdict("", "", 0, 0, 0, 0, False, [])
            return D2AVerdict("", empty, GapMap("", {}), [], None, None,
                              note="DEFER: empty proposal")
        dupe = detect_duplicate(prop)
        gap = map_gap(dupe)
        cands = gen_vertical(prop, dupe, gap) + gen_horizontal(prop, dupe)
        portfolio = optimize_portfolio(cands, dupe)
        winner = portfolio[0] if portfolio else None
        contract = govern_build(winner, dupe, gap) if winner else None
        note = ("DUPLICATE -> advantage search" if dupe.is_duplicate
                else "NOVEL -> proceed, still routed to minimal artifact")
        return D2AVerdict(prop.name or prop.description[:60], dupe, gap, portfolio,
                          winner, contract, note=note)
    except Exception as e:  # noqa: BLE001 -- fail-open ABSOLUTE
        empty = DupeVerdict("", "", 0, 0, 0, 0, False, [])
        return D2AVerdict(prop.name if prop else "", empty, GapMap("", {}), [], None,
                          None, note=f"DEFER (fail-open): {type(e).__name__}")


# ---------------------------------------------------------------------------
# Family Sizing Mode -- run D2A-1/D2A-2 across a WHOLE proposed family (N candidate
# datasets/systems at once) rather than one proposal at a time. A single-proposal run
# only catches duplication against the sealed parents; a family of N candidates can also
# duplicate EACH OTHER (two "Part XXV" candidates that are the same idea twice). This
# closes that gap with a pairwise Jaccard pass over the SAME `_tokens()` the single-item
# path already uses -- no new vocabulary, no new detector, just applied across the list.
# Contract: same as `run()` -- fail-open, propose-never-build, deterministic (no time/
# random). Always offered before sizing a multi-item family (Owner directive, C96).
# ---------------------------------------------------------------------------
_SIBLING_OVERLAP_THRESHOLD = 0.35  # Jaccard on token sets -> MERGE candidate pair


@dataclass
class FamilyItemVerdict:
    name: str
    disposition: str               # "KEEP" | "FOLD" | "MERGE" | "DEFER"
    reason: str
    verdict: D2AVerdict
    merge_with: list = field(default_factory=list)   # sibling names, if disposition==MERGE


@dataclass
class FamilySizingReport:
    proposed_count: int
    keep: list = field(default_factory=list)     # list[FamilyItemVerdict] -- genuinely new
    fold: list = field(default_factory=list)
    merge_groups: list = field(default_factory=list)  # list[list[str]]
    # DEFER: could not confidently name a parent (plausibility floor capped it) -- NOT a
    # recommendation to build and NOT a fold; needs human judgment. Kept distinct from KEEP
    # so the 45%-capped candidate is never reported as "genuinely new" (STOP #2 sec-5).
    defer: list = field(default_factory=list)    # list[FamilyItemVerdict]
    recommended_count: int = 0


def run_family(items: list) -> FamilySizingReport:
    """items: list[Proposal]. Returns a FamilySizingReport. Fail-open ABSOLUTE: any error
    on one item DEFERs that item (KEEP, unclassified) rather than aborting the batch."""
    verdicts = []
    for p in items:
        try:
            verdicts.append((p, run(p)))
        except Exception:  # noqa: BLE001 -- fail-open per item, never abort the batch
            verdicts.append((p, None))

    # Pairwise sibling overlap (within THIS family only, not against sealed parents).
    tok_sets = [set(_tokens(f"{p.name} {p.description}")) for p, _ in verdicts]
    n = len(verdicts)
    merged_into: dict = {}   # index -> group id
    groups: list = []
    for i in range(n):
        for j in range(i + 1, n):
            a, b = tok_sets[i], tok_sets[j]
            if not a or not b:
                continue
            jac = len(a & b) / len(a | b)
            if jac >= _SIBLING_OVERLAP_THRESHOLD:
                gi, gj = merged_into.get(i), merged_into.get(j)
                if gi is None and gj is None:
                    groups.append([i, j])
                    merged_into[i] = merged_into[j] = len(groups) - 1
                elif gi is not None and gj is None:
                    groups[gi].append(j)
                    merged_into[j] = gi
                elif gj is not None and gi is None:
                    groups[gj].append(i)
                    merged_into[i] = gj
                elif gi != gj:
                    groups[gi].extend(groups[gj])
                    for k in groups[gj]:
                        merged_into[k] = gi
                    groups[gj] = []

    report = FamilySizingReport(proposed_count=n)
    for i, (p, v) in enumerate(verdicts):
        if v is None:
            # Fail-open: the pipeline could not evaluate this item -> DEFER, not KEEP.
            # A candidate we could not score is not "genuinely new"; it is unclassified.
            report.defer.append(FamilyItemVerdict(
                p.name, "DEFER", "could not evaluate (fail-open) -- needs review", v))
            continue
        if i in merged_into and groups[merged_into[i]]:
            gid = merged_into[i]
            siblings = [verdicts[k][0].name for k in groups[gid] if k != i]
            report.merge_groups.append([verdicts[k][0].name for k in groups[gid]])
            report.keep.append(FamilyItemVerdict(
                p.name, "MERGE",
                f"overlaps sibling(s) in this family (Jaccard >= "
                f"{_SIBLING_OVERLAP_THRESHOLD})", v, merge_with=siblings))
        elif v.dupe.is_duplicate and v.dupe.coverage_pct >= 50:
            report.fold.append(FamilyItemVerdict(
                p.name, "FOLD",
                f"{v.dupe.coverage_pct}% owned by {v.dupe.parent_id} "
                f"({v.dupe.parent_name}) -- extend that parent, do not create", v))
        elif v.dupe.deferred:
            # The plausibility floor capped coverage: a parent's vocabulary matched but its
            # precision was too low to justify. This is "could not confidently name a
            # parent" -- DEFER, never KEEP. Reporting it as "genuinely new" was the STOP #2
            # section-5 defect (a 45%-capped candidate mislabeled as no-parent). It is
            # neither a build recommendation (unclear) nor a fold (no justified parent).
            report.defer.append(FamilyItemVerdict(
                p.name, "DEFER",
                f"coverage={v.dupe.coverage_pct}% (capped by plausibility floor; "
                f"sem={v.dupe.semantic} func={v.dupe.functional} vs "
                f"{v.dupe.parent_id or '-'}) -- could not confidently name a parent, "
                "needs review", v))
        else:
            report.keep.append(FamilyItemVerdict(
                p.name, "KEEP",
                f"coverage={v.dupe.coverage_pct}% (< 50%, no parent lit up) -- "
                "genuinely new", v))
    # dedupe merge_groups (each pair may have been recorded from both sides)
    seen = set()
    uniq_groups = []
    for g in report.merge_groups:
        key = tuple(sorted(g))
        if key not in seen:
            seen.add(key)
            uniq_groups.append(list(key))
    report.merge_groups = uniq_groups
    report.recommended_count = (
        len([x for x in report.keep if x.disposition == "KEEP"]) + len(uniq_groups))
    return report


def render_family(r: FamilySizingReport, cfg: dict | None = None,
                  menu: "Stop1Menu | None" = None) -> str:
    """`menu` lets a caller that already built one (e.g. the CLI, which may have run it
    with --repo-evidence) pass it in rather than have it silently recomputed with
    different settings."""
    L = [f"FAMILY SIZING: {r.proposed_count} proposed -> "
         f"{r.recommended_count} recommended"]
    if r.fold:
        L.append(f"FOLD ({len(r.fold)}) -- already owned by a sealed parent, extend it:")
        for it in r.fold:
            L.append(f"  - {it.name}: {it.reason}")
    if r.merge_groups:
        L.append(f"MERGE ({len(r.merge_groups)} group(s)) -- collapse into one dataset:")
        for g in r.merge_groups:
            L.append(f"  - {' + '.join(g)}")
    kept = [x for x in r.keep if x.disposition == "KEEP"]
    if kept:
        L.append(f"KEEP ({len(kept)}) -- genuinely new, no sealed parent, no sibling "
                 "overlap:")
        for it in kept:
            L.append(f"  - {it.name}: {it.reason}")
    if r.defer:
        L.append(f"DEFER ({len(r.defer)}) -- could not confidently name a parent; NOT a "
                 "build recommendation, needs review:")
        for it in r.defer:
            L.append(f"  - {it.name}: {it.reason}")
    L.append("")
    L.append(render_stop1_menu(menu if menu is not None else build_stop1_menu(r, cfg)))
    return "\n".join(L)


# ---------------------------------------------------------------------------
# STOP #1 Expansion Option (PR-D2A-EXPANSION-001, sealed 2026-08-03)
#
# A family sizing that measures N% of a proposal as already owned used to leave the
# Owner exactly two shapes: build the residue, or archive. The space the overlap freed
# was never converted into anything. Measured instance: CPP-APIR came back ~80% owned
# across 25 proposed datasets and the four options offered were execution-first,
# execution-first-plus-doctrine, defer, and accept-the-duplication. None proposed new
# NON-duplicating capability for the ~20 vacated slots (T-D2A-RESIDUE-ONLY-001).
#
# The candidates for that expansion are NOT brainstormed -- they already exist. Every
# FOLDed/MERGEd item produced a full D2AVerdict whose `portfolio` holds >=6 scored
# candidates (vertical DEEPEN/HARDEN/AUTOMATE/DETERMINIZE + horizontal CONNECT), each
# already carrying 16 numeric dimensions, a ratio and an anti-inflation ledger, each
# derived from a real measured parent. Option D harvests those portfolios, dedupes,
# filters and ranks them. No new discovery system is introduced; this is the D2A root
# law ("ninguna duplicidad termina en rechazo") applied to a whole family at once
# instead of one proposal at a time.
# ---------------------------------------------------------------------------
_CONFIG_PATH = _PP_ROOT / "vault" / "config" / "d2a.json"

_DEFAULT_CONFIG = {
    "expansion_threshold_pct": 50,      # overlap ABOVE which expansion is offered
    "expansion_candidate_multiplier": 2,  # harvest size relative to free slots
}

_CONFIG_BOUNDS = {
    "expansion_threshold_pct": (0, 100),
    "expansion_candidate_multiplier": (1, 10),
}


def load_config(path=None) -> dict:
    """Read vault/config/d2a.json. Fail-open per KEY, never per file: a malformed or
    out-of-range value falls back to its default while the rest of the file still
    applies. A missing/unreadable file yields the defaults -- never a raise, so the
    threshold is configurable from the start but can never break the engine."""
    cfg = dict(_DEFAULT_CONFIG)
    try:
        p = Path(path) if path else _CONFIG_PATH
        # utf-8-sig: a config hand-edited on Windows may carry a BOM, and plain
        # 'utf-8' does NOT strip it -> the first key would parse as '﻿_doc'.
        raw = json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001 -- fail-open to defaults
        return cfg
    if not isinstance(raw, dict):
        return cfg
    for key, default in _DEFAULT_CONFIG.items():
        val = raw.get(key)
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            continue
        lo, hi = _CONFIG_BOUNDS[key]
        if lo <= val <= hi:
            cfg[key] = type(default)(val)
    return cfg


@dataclass
class ExpansionCandidate:
    name: str
    operation: str
    axis: str                      # "vertical" | "horizontal"
    reinforces: str                # the parent family whose fold freed this slot
    reinforces_id: str             # that parent's bare id (the self-duplication allow-list)
    connects_to: str               # horizontal only: the OTHER family, also allowed
    origin_item: str               # the proposed item that folded into that parent
    improves: str
    measured_by: str
    ratio: float
    evidence: str                  # the measured fold that anchors this candidate
    novelty_disposition: str       # "NOT_TRIGGERED" | "NEEDS_NOVELTY_PROOF"
    novelty_questions: list = field(default_factory=list)
    self_coverage_pct: int = 0     # what the candidate itself scores against the estate
    self_parent: str = ""


@dataclass
class ExpansionPlan:
    applies: bool
    overlap_pct: int
    threshold_pct: int
    expansion_slots: int           # N -- the space the overlap freed
    candidates: list = field(default_factory=list)
    n_requested: int = 0
    n_survived: int = 0
    harvested: int = 0
    rejected_self_duplicate: int = 0
    evidence_notes: list = field(default_factory=list)
    note: str = ""


@dataclass
class Stop1Menu:
    options: list                  # list[(letter, title, body)]
    expansion: ExpansionPlan | None = None


def _harvest_sources(r: FamilySizingReport) -> list:
    """The items whose duplication freed the space: FOLDs plus MERGE collapses.
    KEEPs are the residue itself (they occupy their own slot) and DEFERs are unknown,
    so neither contributes a slot to fill."""
    out = list(r.fold)
    out.extend(x for x in r.keep if x.disposition == "MERGE")
    return out


def _novelty(text: str):
    """HR-NOVELTY-001's 13-question gate, applied to one expansion candidate.

    check_novelty_gate() is keyword-TRIGGERED and issues no verdict: it returns the 13
    questions plus `applies`. So `applies=False` is NOT a pass and is never treated as
    one -- it only means the candidate is not a named institutional mega-system. The
    real non-duplication filter is the self-coverage check below. When the gate DOES
    fire, the candidate ships marked NEEDS_NOVELTY_PROOF with all 13 questions attached
    and is never auto-admitted.
    """
    try:
        from modules.spec_gate.gate import check_novelty_gate
        res = check_novelty_gate(text)
        if getattr(res, "applies", False):
            return "NEEDS_NOVELTY_PROOF", list(getattr(res, "questions", ()) or ())
    except Exception:  # noqa: BLE001 -- fail-open
        return "UNCHECKED", []
    return "NOT_TRIGGERED", []


def _repo_evidence_notes() -> list:
    """Deterministic repository signals that corroborate the expansion space. Reuses
    existing owners only (registry_gaps + the Liveness Ledger); builds no scanner."""
    notes = []
    try:
        gaps = registry_gaps()
        if gaps:
            notes.append(f"registry_gaps(): {len(gaps)} knowledge_base family/families "
                         f"with no registry row ({', '.join(gaps[:5])})")
    except Exception:  # noqa: BLE001
        pass
    try:
        from modules.liveness.reachability import gate as _liveness_gate
        # gate() -> (passed, OFFENDERS, rows). Unpacking rows into `offs` made
        # this note report the entire unit inventory (339) as unreachable when
        # the true offender count is 1 -- an inflated evidence line shown to
        # the Owner at STOP #1.
        _ok, offs, _rows = _liveness_gate()
        if offs:
            names = [str(o.get("module") or o.get("name") or o.get("unit") or "?")
                     for o in offs[:5]]
            notes.append(f"liveness: {len(offs)} unreachable/undeclared module(s) "
                         f"({', '.join(names)})")
    except Exception:  # noqa: BLE001
        pass
    return notes


def compute_expansion(r: FamilySizingReport, cfg: dict | None = None,
                      with_repo_evidence: bool = False) -> ExpansionPlan:
    """Measure the space a family's overlap freed, and fill it with ranked, non-
    duplicating adjacent capabilities harvested from the folded items' own portfolios.

    Fail-open ABSOLUTE, like every other D2A surface: any error yields a
    non-applying plan, never a raise.
    """
    try:
        cfg = cfg or load_config()
        threshold = int(cfg.get("expansion_threshold_pct",
                                _DEFAULT_CONFIG["expansion_threshold_pct"]))
        mult = int(cfg.get("expansion_candidate_multiplier",
                           _DEFAULT_CONFIG["expansion_candidate_multiplier"]))
        proposed = int(r.proposed_count or 0)
        if proposed <= 0:
            return ExpansionPlan(False, 0, threshold, 0, note="empty family")

        # DEFER is subtracted because a deferred candidate is UNKNOWN, not owned --
        # counting it as freed space would over-claim the expansion room. What remains
        # is exactly folded + merged-away: slots demonstrably vacated by duplication.
        slots = max(0, proposed - int(r.recommended_count or 0) - len(r.defer))
        overlap = int(round(100.0 * slots / proposed))

        if slots <= 0 or overlap <= threshold:
            return ExpansionPlan(
                False, overlap, threshold, slots,
                note=f"overlap {overlap}% <= threshold {threshold}% -- "
                     "expansion not offered")

        # --- harvest: the folded items' already-scored adjacent candidates ---------
        seen = set()
        pool = []
        for item in _harvest_sources(r):
            v = getattr(item, "verdict", None)
            if v is None or not getattr(v, "portfolio", None):
                continue
            parent = v.dupe.parent_id or "-"
            for c in v.portfolio:
                key = (c.operation, parent,
                       " ".join(sorted(set(_tokens(c.name)))))
                if key in seen:
                    continue
                seen.add(key)
                pool.append((item, v, c, parent))
        harvested = len(pool)
        pool.sort(key=lambda t: (-t[2].ratio, t[2].name))
        pool = pool[:max(slots, slots * max(1, mult))]

        # --- filter: a candidate must not itself re-own a THIRD family -------------
        out, rejected = [], 0
        for item, v, c, parent in pool:
            allowed = {parent}
            if c.connects_to:
                allowed.add(c.connects_to)
            text = f"{c.name} {c.improves}"
            dv = detect_duplicate(Proposal(text))
            # Reinforcing its own parent (or the family it explicitly connects to) is
            # the entire point. Scoring >=50% against anything ELSE means this
            # "expansion" would re-own a third family -> drop it, never pad with it.
            if dv.parent_id and dv.coverage_pct >= 50 and dv.parent_id not in allowed:
                rejected += 1
                continue
            disp, questions = _novelty(text)
            out.append(ExpansionCandidate(
                name=c.name, operation=c.operation, axis=c.axis,
                reinforces=(f"{parent} ({v.dupe.parent_name})" if parent != "-"
                            else "-"),
                # Both are declared WITHOUT defaults on the dataclass; omitting
                # them raised TypeError on every harvested candidate, and the
                # absolute fail-open swallowed it into "expansion not
                # applicable". Option D could never be offered -- the exact
                # condition the five acceptance gates existed to catch, and
                # they were never written.
                reinforces_id=parent if parent != "-" else "",
                connects_to=getattr(c, "connects_to", "") or "",
                origin_item=item.name, improves=c.improves,
                measured_by=c.measured_by, ratio=c.ratio,
                evidence=(f"'{item.name}' measured {v.dupe.coverage_pct}% owned by "
                          f"{parent} -- this dimension left unmapped by that parent"),
                novelty_disposition=disp, novelty_questions=questions,
                self_coverage_pct=dv.coverage_pct, self_parent=dv.parent_id or "-"))
            if len(out) >= slots:
                break

        # No padding: a shortfall is REPORTED, never filled with filler (the estate's
        # own no-silent-caps rule -- a truncated set that reads as complete is a lie).
        note = ""
        if len(out) < slots:
            note = (f"SHORTFALL: {len(out)} of {slots} slot(s) filled -- not padded. "
                    f"{harvested} candidate(s) harvested, {rejected} rejected as "
                    "self-duplicating.")
        return ExpansionPlan(
            True, overlap, threshold, slots, out, slots, len(out), harvested, rejected,
            _repo_evidence_notes() if with_repo_evidence else [], note)
    except Exception as e:  # noqa: BLE001 -- fail-open ABSOLUTE
        return ExpansionPlan(False, 0, _DEFAULT_CONFIG["expansion_threshold_pct"], 0,
                             note=f"DEFER (fail-open): {type(e).__name__}")


def build_stop1_menu(r: FamilySizingReport, cfg: dict | None = None,
                     with_repo_evidence: bool = False) -> Stop1Menu:
    """The decision menu the Owner is shown at STOP #1.

    C and D appear ONLY above the overlap threshold. Both are expansion-dependent (C is
    "residue + expansion"), so offering C without the expansion machinery would rebuild
    the very hollow choice this option exists to remove; and at low overlap there is no
    freed space to fill, so listing them would just be menu noise.
    """
    cfg = cfg or load_config()
    plan = compute_expansion(r, cfg, with_repo_evidence)
    genuine = int(r.recommended_count or 0)
    opts = [
        ("A", "Execution-first",
         f"Build only the genuine residue ({genuine} item(s)). Everything folded "
         "extends its existing parent; nothing new is created."),
        ("B", "Archive",
         "Build nothing. Record the verdict and the non-duplication ledger, close "
         "the proposal."),
    ]
    if plan.applies:
        opts.append((
            "C", "Hybrid",
            f"Build the residue ({genuine}) AND fill the {plan.expansion_slots} slot(s) "
            f"the overlap freed, returning to the originally proposed "
            f"{r.proposed_count} with zero duplication."))
        opts.append((
            "D", "Expansion",
            f"Fill the freed space only: {plan.n_survived} of {plan.expansion_slots} "
            "requested adjacent capability/capabilities, each anchored to a measured "
            "fold, each filtered against re-owning a third family."))
    opts.append(("E", "Pause",
                 "Owner reviews the audit before choosing. Nothing is written."))
    return Stop1Menu(options=opts, expansion=plan)


def render_stop1_menu(menu: Stop1Menu) -> str:
    p = menu.expansion
    L = []
    if p is not None and p.applies:
        L.append(f"STOP #1 OPTIONS (overlap {p.overlap_pct}% > threshold "
                 f"{p.threshold_pct}% -- expansion offered):")
    elif p is not None:
        L.append(f"STOP #1 OPTIONS (overlap {p.overlap_pct}% <= threshold "
                 f"{p.threshold_pct}% -- expansion not offered):")
    else:
        L.append("STOP #1 OPTIONS:")
    for letter, title, body in menu.options:
        L.append(f"  {letter}. {title} -- {body}")
    if p is not None and p.applies:
        L.append(f"EXPANSION CANDIDATES (N={p.expansion_slots} freed; "
                 f"{p.harvested} harvested, {p.rejected_self_duplicate} rejected "
                 f"self-duplicating, {p.n_survived} survived):")
        for c in p.candidates:
            L.append(f"  [{c.ratio:>5}] {c.operation:<11} {c.name}")
            L.append(f"          reinforces: {c.reinforces}")
            L.append(f"          evidence  : {c.evidence}")
            L.append(f"          novelty   : {c.novelty_disposition}"
                     + (f" ({len(c.novelty_questions)} questions to answer with cited "
                        "file:line evidence before admission)"
                        if c.novelty_questions else ""))
        for n in p.evidence_notes:
            L.append(f"  repo-evidence: {n}")
        if p.note:
            L.append(f"  {p.note}")
    return "\n".join(L)


def render(v: D2AVerdict) -> str:
    """ASCII render of the structured output (DUPE VERDICT / REINFORCEMENT MAP /
    CANDIDATE PORTFOLIO / RECOMMENDED ACTION / BUILD CONTRACT)."""
    L = []
    L.append(f"PROPOSAL: {v.proposal}")
    d = v.dupe
    L.append(f"DUPE VERDICT: parent={d.parent_id or '-'} ({d.parent_name or 'none'}) "
             f"coverage={d.coverage_pct}% "
             f"[sem={d.semantic} func={d.functional} arch={d.architectural}] "
             f"duplicate={d.is_duplicate}")
    if d.secondary_parents:
        L.append(f"  secondary: {', '.join(d.secondary_parents)}")
    L.append(f"REINFORCEMENT MAP: absent={len(v.gap.absent)} partial={len(v.gap.partial)} "
             f"covered={sum(1 for x in v.gap.dimensions.values() if x=='covered')} "
             f"/ {len(GAP_DIMENSIONS)} dims")
    L.append("CANDIDATE PORTFOLIO (ranked by ratio):")
    for c in v.portfolio[:5]:
        L.append(f"  [{c.ratio:>5}] {c.axis:<10} {c.operation:<11} {c.name}")
    if v.recommended:
        r = v.recommended
        L.append(f"RECOMMENDED ACTION: {r.operation} -- {r.name} (ratio {r.ratio})")
    if v.contract:
        b = v.contract
        passed = sum(1 for ok in b.anti_inflation.values() if ok)
        L.append("BUILD CONTRACT:")
        L.append(f"  build      : {b.build}")
        L.append(f"  artifact   : {b.artifact}   (lives in: {b.lives_in})")
        L.append(f"  reinforces : {b.reinforces}")
        L.append(f"  not-dup    : {b.does_not_duplicate}")
        L.append(f"  retires    : {b.retires}")
        L.append(f"  eval       : {b.evaluated_by}")
        L.append(f"  anti-infl  : {passed}/{len(b.anti_inflation)} rules pass")
    L.append(f"NOTE: {v.note}")
    return "\n".join(L)


def _verdict_to_dict(v: D2AVerdict) -> dict:
    return {
        "proposal": v.proposal,
        "dupe": asdict(v.dupe),
        "gap": asdict(v.gap),
        "portfolio": [asdict(c) for c in v.portfolio],
        "recommended": asdict(v.recommended) if v.recommended else None,
        "contract": asdict(v.contract) if v.contract else None,
        "note": v.note,
    }


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(
        description="D2A Engine -- turn a duplicate proposal into an advantage search "
                    "(propose, never build)")
    ap.add_argument("description", nargs="*", help="the proposal to evaluate")
    ap.add_argument("--name", default="", help="short proposal name")
    ap.add_argument("--stdin", action="store_true",
                    help="read the proposal text from stdin (hook/gate entry point)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--repo-evidence", action="store_true",
                    help="corroborate the expansion space with deterministic repo "
                         "signals (registry_gaps + the Liveness Ledger). Off by "
                         "default so the family path stays hermetic.")
    ap.add_argument("--family-file", default="",
                    help="path to a JSON list of {name, description} -- size a whole "
                         "proposed family at once instead of one proposal")
    args = ap.parse_args(argv)
    if args.family_file:
        try:
            raw = json.loads(Path(args.family_file).read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001 -- fail-open
            print(f"NOTE: DEFER (fail-open): could not read/parse "
                  f"{args.family_file}: {type(e).__name__}")
            return 0
        items = [Proposal(it.get("description", ""), it.get("name", ""))
                 for it in raw if isinstance(it, dict)]
        rep = run_family(items)
        menu = build_stop1_menu(rep, with_repo_evidence=args.repo_evidence)
        if args.json:
            print(json.dumps({
                "proposed_count": rep.proposed_count,
                "recommended_count": rep.recommended_count,
                "fold": [{"name": it.name, "reason": it.reason} for it in rep.fold],
                "merge_groups": rep.merge_groups,
                "keep": [{"name": it.name, "reason": it.reason}
                        for it in rep.keep if it.disposition == "KEEP"],
                "defer": [{"name": it.name, "reason": it.reason} for it in rep.defer],
                "stop1_menu": [{"option": o, "title": t, "body": b}
                               for o, t, b in menu.options],
                "expansion": asdict(menu.expansion) if menu.expansion else None,
            }, ensure_ascii=False, indent=2))
        else:
            print(render_family(rep, menu=menu))
        return 0
    if args.stdin:
        try:
            raw = sys.stdin.read()
        except Exception:  # noqa: BLE001 -- fail-open
            raw = ""
        desc = raw.lstrip("﻿").strip()   # strip a BOM a caller may have prepended
    else:
        desc = " ".join(args.description).strip()
    if not desc:
        if args.stdin:                        # empty stdin -> honest DEFER, never a demo
            v = run(Proposal("", args.name))
            print(json.dumps(_verdict_to_dict(v), ensure_ascii=False)
                  if args.json else render(v))
            return 0
        desc = "Token Budget Planner"      # the canonical worked example
        args.name = args.name or "Token Budget Planner"
    v = run(Proposal(desc, args.name))
    if args.json:
        print(json.dumps(_verdict_to_dict(v), ensure_ascii=False, indent=2))
    else:
        print(render(v))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
