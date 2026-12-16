"""V-UNHOBBLE-* gates for tools/prompt_antipattern_lint.py. Each detector is driven from both poles."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prompt_antipattern_lint import BOOSTER_DENSITY_FLAG, main, scan_text  # noqa: E402

CLEAN = (
    "Fix the failing invoice export. Done means the export test passes and the CSV opens in Excel. "
    "Ask before deleting any file, because the folder is shared with accounting."
)

POSITIVE = {
    "verification_ritual": ["Always double-check your work.", "Verifica dos veces cada cambio."],
    "per_step_review": ["After every tool call, review the result with a second model."],
    "scripted_reasoning": ["Think step by step before answering.", "Usa <scratchpad> para pensar.",
                           "Piensa paso a paso."],
    "forced_subagents": ["You must always delegate research to a sub-agent."],
    "output_caps": ["Answer in at most 50 words.", "Máximo 100 palabras."],
    "hedged_requirement": ["Try to include a summary."],
}


def check(name: str, cond: bool, failures: list[str]) -> None:
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        failures.append(name)


def run() -> int:
    failures: list[str] = []

    clean = scan_text(CLEAN)
    check("V-UNHOBBLE-01 clean prompt has no hits", not clean.hits and clean.boosters == 0, failures)

    for name, samples in POSITIVE.items():
        for s in samples:
            rep = scan_text(s)
            check(f"V-UNHOBBLE-02 {name} fires on {s!r}", name in rep.hits, failures)

    shout = "IMPORTANT: you MUST NEVER skip this. CRITICAL. SIEMPRE OBLIGATORIO. " * 3
    rep = scan_text(shout)
    check("V-UNHOBBLE-03 booster density crosses flag", rep.booster_density >= BOOSTER_DENSITY_FLAG, failures)
    calm = scan_text("Use the tool when the user asks for a refund. Never refund above 200 EUR, by policy. " * 20)
    check("V-UNHOBBLE-04 lowercase never is not a booster", calm.boosters == 0, failures)

    steps3 = "STEP 1: a\nSTEP 2: b\nSTEP 3: c\n"
    steps5 = steps3 + "STEP 4: d\nPASO 5: e\n"
    check("V-UNHOBBLE-05 short numbered list is allowed", "fixed_process" not in scan_text(steps3).hits, failures)
    check("V-UNHOBBLE-06 long step choreography fires", "fixed_process" in scan_text(steps5).hits, failures)

    check("V-UNHOBBLE-07 missing path exits 2", main(["Z:/definitely/not/here"]) == 2, failures)

    print(f"\n{'ALL PASS' if not failures else f'{len(failures)} FAIL'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(run())
