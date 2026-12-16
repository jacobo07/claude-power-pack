"""Flag harness anti-patterns in prompt / instruction files.

Source: Anthropic, "Unhobbling agent harnesses" (2026-12-08) and the vendored
claude-api prompt-audit.md. Signals only: every hit is a candidate to classify
against the keep list in skills/harness-unhobbling/SKILL.md, never an
automatic deletion.

Usage:
    python -I tools/prompt_antipattern_lint.py <file-or-dir> [...] [--json] [--top N]

Exit code: 0 when the scan ran (findings or not), 2 when a path does not exist.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

TEXT_SUFFIXES = {".md", ".txt", ".prompt", ".mdc", ""}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "vendor"}

# Booster words: English and Spanish, upper case only (the register is the signal).
BOOSTER_RE = re.compile(
    r"\b(MUST|NEVER|ALWAYS|CRITICAL|IMPORTANT|MANDATORY|NON-NEGOTIABLE|"
    r"OBLIGATORIO|OBLIGATORIA|NUNCA|SIEMPRE|CR[IÍ]TICO|IMPORTANTE|INNEGOCIABLE)\b"
)
EXCLAIM_RE = re.compile(r"!!+")

PATTERNS: dict[str, re.Pattern[str]] = {
    "verification_ritual": re.compile(
        r"(?i)(double[- ]check|triple[- ]check|re-?verify (everything|your)|"
        r"check your work|verify your work|be extra careful|"
        r"verifica dos veces|revisa(r)? (dos|tres) veces|comprueba (todo )?dos veces|"
        r"revisa tu trabajo|ten (mucho|extremo) cuidado)"
    ),
    "per_step_review": re.compile(
        r"(?i)(after (each|every) (step|tool call|action)[^.\n]{0,40}(review|verify|check|audit)|"
        r"(review|verify|audit)[^.\n]{0,30}(each|every) (step|tool call)|"
        r"despu[eé]s de cada (paso|acci[oó]n)[^.\n]{0,40}(revisa|verifica|audita))"
    ),
    "scripted_reasoning": re.compile(
        r"(?i)(think step[- ]by[- ]step|let'?s think|take a deep breath|"
        r"<(scratchpad|brainstorm|thinking)>|show your (reasoning|thinking|work)|"
        r"think out loud|piensa paso a paso|razona paso a paso|muestra tu razonamiento)"
    ),
    "forced_subagents": re.compile(
        r"(?i)((always|must|mandatory)[^.\n]{0,30}(delegate|spawn|sub-?agent)|"
        r"(delegate|spawn)[^.\n]{0,20}(every|each|all) (task|step)|"
        r"(siempre|obligatorio)[^.\n]{0,30}(delega|subagente|sub-agente))"
    ),
    "fixed_process": re.compile(r"(?im)^\s*(#+\s*)?(STEP|PASO|FASE|PHASE)\s*\d+\s*[:.\-)]"),
    "output_caps": re.compile(
        r"(?i)(at most \d+ (words|sentences|bullets)|under \d+ words|"
        r"m[aá]ximo \d+ (palabras|frases)|no m[aá]s de \d+ palabras)"
    ),
    "hedged_requirement": re.compile(r"(?i)\b(try to|if possible|ideally)\b"),
}

# Booster density at or above this many per 1,000 words gets a density finding.
BOOSTER_DENSITY_FLAG = 5.0


@dataclass
class FileReport:
    path: str
    words: int = 0
    boosters: int = 0
    exclaims: int = 0
    hits: dict[str, list[int]] = field(default_factory=dict)

    @property
    def booster_density(self) -> float:
        return 1000.0 * self.boosters / self.words if self.words else 0.0

    @property
    def score(self) -> float:
        """Rough ordering key: density plus one point per pattern hit."""
        return self.booster_density + sum(len(v) for v in self.hits.values())

    def as_dict(self) -> dict:
        return {
            "path": self.path,
            "words": self.words,
            "boosters": self.boosters,
            "booster_density_per_1k": round(self.booster_density, 1),
            "exclaims": self.exclaims,
            "hits": self.hits,
            "score": round(self.score, 1),
        }


def scan_text(text: str, path: str = "<text>") -> FileReport:
    rep = FileReport(path=path, words=len(text.split()))
    for lineno, line in enumerate(text.splitlines(), start=1):
        rep.boosters += len(BOOSTER_RE.findall(line))
        rep.exclaims += len(EXCLAIM_RE.findall(line))
        for name, rx in PATTERNS.items():
            if rx.search(line):
                rep.hits.setdefault(name, []).append(lineno)
    # Numbered steps are fine where order matters; only a long run is a signal.
    if len(rep.hits.get("fixed_process", [])) < 4:
        rep.hits.pop("fixed_process", None)
    return rep


def iter_files(paths: list[Path]):
    for p in paths:
        if p.is_file():
            yield p
            continue
        for f in sorted(p.rglob("*")):
            if any(part in SKIP_DIRS for part in f.parts):
                continue
            if f.is_file() and f.suffix.lower() in TEXT_SUFFIXES and f.stat().st_size < 2_000_000:
                yield f


def read_text(f: Path) -> str | None:
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return f.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
        except OSError:
            return None
    return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--top", type=int, default=0, help="show only the N highest-scoring files")
    args = ap.parse_args(argv)

    roots = [Path(p) for p in args.paths]
    missing = [str(p) for p in roots if not p.exists()]
    if missing:
        print(f"path not found: {', '.join(missing)}", file=sys.stderr)
        return 2

    reports = []
    for f in iter_files(roots):
        text = read_text(f)
        if text is None or not text.strip():
            continue
        rep = scan_text(text, str(f))
        if rep.hits or rep.booster_density >= BOOSTER_DENSITY_FLAG:
            reports.append(rep)
    reports.sort(key=lambda r: r.score, reverse=True)
    if args.top:
        reports = reports[: args.top]

    if args.json:
        print(json.dumps([r.as_dict() for r in reports], ensure_ascii=False, indent=2))
        return 0
    if not reports:
        print(f"no file over thresholds (pattern hits, or boosters >= {BOOSTER_DENSITY_FLAG}/1k words); "
              "lower densities are not reported")
        return 0
    for r in reports:
        print(f"{r.path}  words={r.words} boosters={r.boosters} "
              f"({r.booster_density:.1f}/1k) score={r.score:.1f}")
        for name, lines in r.hits.items():
            shown = ",".join(map(str, lines[:8])) + ("..." if len(lines) > 8 else "")
            print(f"    {name}: lines {shown}")
    print(f"\n{len(reports)} file(s) with signals. Classify each against the keep list before editing.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
