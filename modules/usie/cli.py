"""USIE command line: certify | capabilities | gate.

  certify [--provider ID] [--json] [--check]   run probes and save dated certs; --check only verifies certs exist and are fresh
  capabilities [--json]                         effective per-capability state (TTL aware) from saved certs
  gate [NAME]                                   no NAME: run the 25-gate checker; NAME: a single machine check
Exit codes: 0 ok, 1 failed check, 2 usage, 3 blocked. Gates not built yet print `unknown command` (donegate reads it as UNKNOWN).
"""
from __future__ import annotations

import json
import subprocess
import sys

from . import certify as C
from . import donegate
from . import providers as P

# Platform -> (capability pairs that count as an authorised account-free path). Both discover AND acquire are needed.
PLATFORMS = {
    "reddit": {"acquire": [("arctic_shift", "search_subreddit"), ("arctic_shift", "retrieve_by_id")],
               "discover": [("arctic_shift", "search_subreddit")]},
    "x": {"acquire": [("fxtwitter", "retrieve_by_id")], "discover": [("hn_algolia_x_discovery", "discover_linked_posts")]},
}


def _states() -> dict:
    out = {}
    for pid in P.registry():
        cert = C.load(pid)
        out[pid] = {cap: C.effective_state(cert, cap) for cap in (cert or {}).get("capabilities", {})}
    return out


def cmd_certify(argv: list[str]) -> int:
    reg = P.registry()
    if "--check" in argv:
        missing = [pid for pid in reg if C.load(pid) is None]
        stale = [(pid, cap) for pid, caps in _states().items() for cap, (s, _) in caps.items() if s == C.UNKNOWN]
        print(f"certs: {len(reg) - len(missing)}/{len(reg)} present; missing={missing}; stale_or_unknown={stale}")
        return 0 if not missing and not stale else 1
    only = argv[argv.index("--provider") + 1] if "--provider" in argv else None
    if only and only not in reg:
        print(f"unknown provider {only!r}; known: {sorted(reg)}", file=sys.stderr)
        return 2
    summary = {}
    for pid, spec in reg.items():
        if only and pid != only:
            continue
        cert = C.certify_provider(spec)
        cert["repo_meta"] = P.repo_meta(spec)
        C.save(cert)
        summary[pid] = {cap: rec["state"] for cap, rec in cert["capabilities"].items()}
    if "--json" in argv:
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        for pid, caps in summary.items():
            print(f"{pid:34s} " + "  ".join(f"{c}={s}" for c, s in sorted(caps.items())))
    return 0


def cmd_capabilities(argv: list[str]) -> int:
    st = _states()
    if not any(st.values()):
        print("no certificates yet: run `certify` first", file=sys.stderr)
        return 1
    if "--json" in argv:
        print(json.dumps({p: {c: {"state": s, "reason": r} for c, (s, r) in caps.items()} for p, caps in st.items()}, indent=2, sort_keys=True))
    else:
        for pid, caps in sorted(st.items()):
            for cap, (s, r) in sorted(caps.items()):
                print(f"{pid:34s} {cap:24s} {s:22s} {r[:80]}")
    return 0


def _path_per_platform() -> int:
    st = _states()
    ok = True
    for plat, need in PLATFORMS.items():
        verdict = {}
        for role in ("discover", "acquire"):
            verdict[role] = all(st.get(p, {}).get(c, (C.UNKNOWN, ""))[0] == C.VERIFIED for p, c in need[role])
        print(f"{plat}: discover={'VERIFIED' if verdict['discover'] else 'NOT-VERIFIED'} acquire={'VERIFIED' if verdict['acquire'] else 'NOT-VERIFIED'}")
        ok = ok and all(verdict.values())
    return 0 if ok else 1


def _microcommits() -> int:
    r = subprocess.run(["git", "log", "--format=%s", "-n", "400"], capture_output=True, text=True, cwd=donegate.ROOT)
    n = sum(1 for s in r.stdout.splitlines() if "(usie)" in s or s.startswith(("feat(usie)", "docs(usie)", "test(usie)", "fix(usie)")))
    print(f"usie micro-commits in recent history: {n}")
    return 0 if n >= 8 else 1


def cmd_gate(argv: list[str]) -> int:
    if not argv or argv[0].startswith("--"):
        return donegate.main(argv)
    name = argv[0]
    if name == "path-per-platform":
        return _path_per_platform()
    if name == "microcommits":
        return _microcommits()
    print(f"unknown command: gate {name} (not built yet)", file=sys.stderr)
    return 1


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    fn = {"certify": cmd_certify, "capabilities": cmd_capabilities, "gate": cmd_gate}.get(cmd)
    if fn is None:
        print(f"unknown command: {cmd}", file=sys.stderr)
        return 2
    return fn(rest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
