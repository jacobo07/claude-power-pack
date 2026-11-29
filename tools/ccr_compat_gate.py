"""CCR compat gate (spec vault/specs/ccr-compat-gate.md): detect a host version CCR was not measured on, re-measure it,
and say exactly how to widen COMPAT. It never edits policy.ts, never releases, and spends tokens only with --confirm.

    python -I tools/ccr_compat_gate.py check                  # zero model; exit 0 only for COVERED
    python -I tools/ccr_compat_gate.py reprobe --confirm      # runs tools/ccr_compat_probe.py (up to 1.5M haiku tokens)
    python -I tools/ccr_compat_gate.py plan                   # prints the widen steps, or why it refuses
    python -I tools/ccr_compat_gate.py source-check --tree P  # P's policy.ts/register.ts vs the active release, COMPAT line aside
    python -I tools/ccr_compat_gate.py auto                   # the unattended pipeline (spec item 7): exit 0 COVERED/RELEASED, 1 stopped, 2 rolled back
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
CCR = pathlib.Path.home() / ".claude" / "ccr"
VERDICTS = REPO / "vault" / "programs" / "ccr" / "compat"
REQUIRED = ("S1b", "S2", "S3", "S4")
COMPAT_RE = re.compile(r"^export const COMPAT\s*=\s*\[([^\]]*)\][^\n]*$", re.M)
VER_RE = re.compile(r"\b(\d+\.\d+\.\d+)\b")
PROBE_TIMEOUT_S = 3000


def host_version(claude: str | None = None) -> str | None:
    claude = claude or shutil.which("claude")
    if not claude:
        return None
    try:
        out = subprocess.run([claude, "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    m = VER_RE.search(out)
    return m.group(1) if m else None


def parse_compat(text: str | None) -> list[str] | None:
    """The COMPAT list in a policy.ts, or None when the line is absent (an empty list is a valid, covers-nothing answer)."""
    m = COMPAT_RE.search(text or "")
    return re.findall(r"""['"]([^'"]+)['"]""", m.group(1)) if m else None


def read_text(p: pathlib.Path) -> str | None:
    try:
        return p.read_text(encoding="utf-8-sig")
    except OSError:
        return None


def check(version: str | None, policy_text: str | None, release: str | None) -> dict:
    compat = parse_compat(policy_text)
    base = {"host": version, "release": release, "compat": compat}
    if version is None:
        return {**base, "verdict": "UNKNOWN", "why": "host version unreadable"}
    if compat is None:
        return {**base, "verdict": "UNKNOWN", "why": "COMPAT line not found in the active policy.ts"}
    return {**base, "verdict": "COVERED" if version in compat else "UNCOVERED"}


def active_release(ccr: pathlib.Path = CCR) -> tuple[str | None, str | None]:
    policy = read_text(ccr / "active" / "hooks" / "policy.ts")
    meta = read_text(ccr / "active" / "RELEASE.json")
    try:
        rel = json.loads(meta).get("release") if meta else None
    except ValueError:
        rel = None
    return policy, rel


def plan(version: str | None, verdict_dir: pathlib.Path = VERDICTS) -> dict:
    if version is None:
        return {"ok": False, "why": "host version unreadable"}
    f = verdict_dir / f"verdict-{version}.json"
    text = read_text(f)
    if text is None:
        return {"ok": False, "why": f"no verdict for {version}: run `reprobe --confirm` first ({f.name})"}
    try:
        v = json.loads(text)
    except ValueError:
        return {"ok": False, "why": f"{f.name} is not valid JSON"}
    if v.get("host_version") != version:
        return {"ok": False, "why": f"{f.name} was measured on {v.get('host_version')}, the host is {version}"}
    got = v.get("verdicts") or {}
    bad = {k: got.get(k, "MISSING") for k in REQUIRED if got.get(k) != "PASS"}   # recomputed: the stored flag is not trusted
    if bad:
        return {"ok": False, "why": "required cases not PASS: " + json.dumps(bad), "named_limits": v.get("named_limits")}
    steps = [
        f"1. Pick the source tree (the worktree that built the active release, NOT the main tree). Run: python -I tools/ccr_compat_gate.py source-check --tree <tree>  (must say SAME_EXCEPT_COMPAT)",
        f"2. In <tree>/mods/cpp-cognitive-runtime/hooks/policy.ts line 8 add '{version}' to the explicit COMPAT list (no range, no wildcard); change nothing else.",
        "3. Gates on that tree: claude plugin test mods/cpp-cognitive-runtime; tools/test_ccr_release.py; tools/test_ccr_main_shadow.py; tools/ccr_estate_gate.py.",
        "4. From that tree: python tools/ccr_release.py release  (never edit ~/.claude/ccr/releases by hand). Rollback ready: python tools/ccr_release.py rollback",
        "5. python -I tools/ccr_compat_gate.py source-check --tree <tree> against the NEW active release must still say SAME_EXCEPT_COMPAT, and `check` must say COVERED.",
    ]
    return {"ok": True, "version": version, "named_limits": v.get("named_limits"), "steps": steps}


def source_check(tree: pathlib.Path, ccr: pathlib.Path = CCR) -> dict:
    """The tree's policy.ts and register.ts against the active release's, with the COMPAT line masked: any other
    difference means a release from this tree would drop or add behaviour (2026-10-17: a main-tree build had 381 lines
    against the active 531 and silently lost the Stage 1-3 work)."""
    out = {"tree": str(tree)}
    for name in ("policy.ts", "register.ts"):
        a = read_text(tree / "mods" / "cpp-cognitive-runtime" / "hooks" / name)
        b = read_text(ccr / "active" / "hooks" / name)
        if a is None or b is None:
            return {**out, "verdict": "UNKNOWN", "why": f"{name} unreadable in the tree or in the active release"}
        mask = lambda t: COMPAT_RE.sub("COMPAT_MASKED", t).replace("\r\n", "\n")
        if mask(a) != mask(b):
            return {**out, "verdict": "DIFFERS", "why": f"{name}: {len(a.splitlines())} lines in the tree, {len(b.splitlines())} in the active release"}
    return {**out, "verdict": "SAME_EXCEPT_COMPAT"}


# --- AutoCompat certificates (2026-11-29, plan vault/plans/ccr-autocompat-20261129.md) -------------------------------
# A release whose policy.ts carries CERT_SCHEMA reads <ccr>/state/compat/<host>.json at session start and enforces each
# surface whose state is "certified" for that exact host AND that loaded release. So a probed host is certified by WRITING
# a certificate, not by widening COMPAT and releasing. Which probe case proves which surface (ccr_compat_probe.judge):
#   S1b/S2 subagent attachment drop/replace reaches the model -> subagent; with S4 (tool deferral) -> main and unit
#   S3 tool.call rewrite through next(e), command ran once     -> project (Tool Output Projection)
#   S5 memory section drop: FAIL quarantines unit, INCONCLUSIVE is a named limit (no memory section in the probe cwd)
CERT_SCHEMA = "ccr-compat-cert/1"
SURFACE_CASES = {"subagent": ("S1b", "S2"), "main": ("S1b", "S2", "S4"), "unit": ("S1b", "S2", "S4"), "project": ("S3",)}
SURFACE_OPTIONAL = {"unit": ("S5",)}
CERT_INVALIDATORS = ["host version change", "loaded CCR release change", "a FAIL on any case this surface depends on",
                     "an explicit `invalidated` reason (demotion)"]
STALL_AFTER_S = 2 * 3600            # hourly task: two missed attempts on an uncertified host is a liveness incident, not CERTIFYING
HEALTH_LOOKBACK_S = 14 * 86400      # exposure window when the runtime left no first-sighting marker


def surface_states(verdicts: dict) -> dict:
    """certified = every required case PASS; quarantined = any required or optional case FAIL; else shadow (INCONCLUSIVE
    or missing evidence). INCONCLUSIVE is never PASS: a surface that did not fire proves nothing."""
    out = {}
    for s, req in SURFACE_CASES.items():
        got = [verdicts.get(k, "MISSING") for k in req]
        opt = [verdicts.get(k, "MISSING") for k in SURFACE_OPTIONAL.get(s, ())]
        if "FAIL" in got or "FAIL" in opt:
            out[s] = "quarantined"
        elif all(v == "PASS" for v in got):
            out[s] = "certified"
        else:
            out[s] = "shadow"
    return out


def cert_path(ccr: pathlib.Path, version: str) -> pathlib.Path:
    return ccr / "state" / "compat" / f"{version}.json"


def read_cert(ccr: pathlib.Path, version: str) -> dict | None:
    t = read_text(cert_path(ccr, version))
    try:
        return json.loads(t) if t else None
    except ValueError:
        return None


def cert_valid(doc: dict | None, version: str, release: str | None) -> bool:
    return bool(doc and doc.get("schema") == CERT_SCHEMA and doc.get("host") == version and release
                and doc.get("release") == release and not doc.get("invalidated") and isinstance(doc.get("surfaces"), dict))


def release_reads_certs(policy_text: str | None) -> bool:
    return bool(policy_text and CERT_SCHEMA in policy_text)


def certify(version: str, release: str, verdict_dir: pathlib.Path, ccr: pathlib.Path, gates: list[dict],
            now: float | None = None) -> dict:
    """Write the certificate for `version` bound to `release` from the verdict file measured on exactly this host.
    Atomic (temp + replace). Returns {"ok", "doc"|"why"}. It never edits policy.ts and never releases."""
    text = read_text(verdict_dir / f"verdict-{version}.json")
    try:
        v = json.loads(text) if text else None
    except ValueError:
        v = None
    if not v or v.get("host_version") != version or not isinstance(v.get("verdicts"), dict):
        return {"ok": False, "why": f"no usable verdict measured on {version}"}
    now = time.time() if now is None else now
    states = surface_states(v["verdicts"])
    doc = {"schema": CERT_SCHEMA, "host": version, "release": release, "platform": sys.platform, "surfaces": states,
           "evidence": {"verdict_file": f"verdict-{version}.json", "verdicts": v["verdicts"], "spent": v.get("spent"),
                        "probe_release": v.get("active_release_at_probe"), "named_limits": v.get("named_limits"),
                        "gates": gates, "surface_cases": SURFACE_CASES},
           "issued": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(now)), "issued_epoch": now,
           "invalidated": False, "invalidators": CERT_INVALIDATORS, "provenance": "tools/ccr_compat_gate.py certify"}
    f = cert_path(ccr, version)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, f)
    return {"ok": True, "doc": doc}


def resolve_pending(ccr: pathlib.Path, version: str, resolution: dict) -> dict | None:
    """Move pending-<v>.json to resolved-<v>.json with the resolution added (evidence kept, never deleted).
    Returns the pending record, or None when the runtime never left one."""
    d = ccr / "state" / "compat"
    pend = d / f"pending-{version}.json"
    t = read_text(pend)
    if t is None:
        return None
    try:
        rec = json.loads(t)
    except ValueError:
        rec = {"unparsed": t[:400]}
    rec["resolution"] = resolution
    (d / f"resolved-{version}.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    pend.unlink()
    return rec


def demote(ccr: pathlib.Path, version: str, reason: str, verdict_dir: pathlib.Path = VERDICTS) -> dict:
    """Rollback of a certificate: mark it invalidated in place (the runtime then certifies nothing for this host), keep a
    copy under compat/demoted/, and retire the verdict it stood on (renamed, never deleted) so the next certification
    needs NEW evidence: otherwise the next hourly `auto` would re-certify from the very verdict that was just distrusted."""
    doc = read_cert(ccr, version)
    if doc is None:
        return {"ok": False, "why": f"no certificate for {version}"}
    d = ccr / "state" / "compat" / "demoted"
    d.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%dT%H%M%S")
    (d / f"{version}.{stamp}.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    doc["invalidated"] = reason
    f = cert_path(ccr, version)
    tmp = f.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, f)
    vf = verdict_dir / f"verdict-{version}.json"
    retired = None
    if vf.exists():
        retired = verdict_dir / f"verdict-{version}.demoted-{stamp}.json"
        os.replace(vf, retired)
    return {"ok": True, "version": version, "reason": reason, "verdict_retired": str(retired) if retired else None}


def widen(version: str | None, tree: pathlib.Path, verdict_dir: pathlib.Path = VERDICTS, plane: str = sys.platform) -> dict:
    """Owner Q2 = auto (2026-10-24): build the release CANDIDATE for `version` by adding it to the tree's explicit COMPAT list.
    Admitted only on the same evidence `plan` demands: a verdict measured on exactly this host version with S1b, S2, S3 and
    S4 all PASS (INCONCLUSIVE, FAIL and missing are all refusals). It edits the COMPAT line and nothing else, and it never
    releases: the release and the post-release start-receipt check are listed as steps for the plane that owns the install.
    `plane` labels where the probe verdict was observed; the same host version on another plane is a different measurement."""
    p = plan(version, verdict_dir)
    if not p["ok"]:
        return {"ok": False, "why": p["why"]}
    pol = tree / "mods" / "cpp-cognitive-runtime" / "hooks" / "policy.ts"
    try:
        raw = pol.read_bytes().decode("utf-8")
    except OSError:
        return {"ok": False, "why": f"{pol} unreadable"}
    compat = parse_compat(raw)
    if compat is None:
        return {"ok": False, "why": "COMPAT line not found: refusing to invent one"}
    steps = [
        f"verdict plane={plane}: re-probe {version} on the plane that owns the install and require S1b, S2, S3, S4 PASS there too",
        "claude plugin test mods/cpp-cognitive-runtime; tools/test_ccr_release.py; tools/test_ccr_main_shadow.py; tools/ccr_estate_gate.py",
        "python tools/ccr_release.py release   (after the DEPLOY hard-rule class; rollback: python tools/ccr_release.py rollback)",
        f"one fresh headless session must write a `start` receipt with the new releaseId and compatible=true for {version}; otherwise roll back",
    ]
    if version in compat:
        return {"ok": True, "already": True, "candidate": True, "plane": plane, "compat_after": compat, "laptop_steps": steps}
    line = COMPAT_RE.search(raw)
    inner = re.search(r"\[([^\]]*)\]", line.group(0))
    items = inner.group(1).rstrip()
    new_line = line.group(0).replace(inner.group(0), f"[{items + ', ' if items.strip() else ''}'{version}']", 1)
    pol.write_bytes((raw[:line.start()] + new_line + raw[line.end():]).encode("utf-8"))
    return {"ok": True, "candidate": True, "plane": plane, "compat_after": parse_compat(new_line), "laptop_steps": steps}


def reprobe(confirm: bool, version: str | None, release: str | None) -> tuple[int, dict]:
    if not confirm:
        return 2, {"ok": False, "why": "refused: the probe spends up to 1,500,000 haiku tokens; pass --confirm"}
    if version is None:
        return 2, {"ok": False, "why": "host version unreadable"}
    import hashlib
    import tempfile
    import time
    results = VERDICTS / "probe-results.json"
    prior = results.read_bytes() if results.exists() else None
    if prior is not None:   # --fresh overwrites this path: keep what was there, typed as evidence that is not a verdict
        keep = VERDICTS / f"probe-results.unconfirmed-{hashlib.sha256(prior).hexdigest()[:12]}.json"
        if not keep.exists():
            keep.write_bytes(prior)
    desc = pathlib.Path(tempfile.mkdtemp(prefix="ccr_probe_desc_")) / "descriptor.json"
    desc.write_text(json.dumps({"issued_by": "ccr_compat_gate", "expires": time.time() + PROBE_TIMEOUT_S, "results": str(results)}), encoding="utf-8")
    try:
        p = subprocess.run([sys.executable, "-I", str(REPO / "tools" / "ccr_compat_probe.py"), "--fresh", "--results", str(results),
                            "--live-descriptor", str(desc)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=PROBE_TIMEOUT_S)
    finally:
        shutil.rmtree(desc.parent, ignore_errors=True)   # one shot: the descriptor does not outlive the run
    text = read_text(results)
    if text is None:
        return 1, {"ok": False, "why": f"probe left no results (rc={p.returncode})", "stderr": p.stderr[-300:]}
    r = json.loads(text)
    got = r.get("verdicts")
    if r.get("governed") is not True or not isinstance(got, dict) or set(got) != {"S1a", "S1b", "S2", "S3", "S4", "S5"}:
        return 1, {"ok": False, "state": "PROBE_PARTIAL_UNCONFIRMED", "rc": p.returncode, "cases_present": sorted(got or {}),
                   "why": "results are ungoverned or do not cover every case: kept as evidence, never written as a verdict"}
    m = VER_RE.search(str(r.get("host", "")))
    v = {"host_version": m.group(1) if m else None, "active_release_at_probe": release, "verdicts": r.get("verdicts"),
         "all_required_pass": r.get("all_required_pass"), "named_limits": r.get("named_limits"), "spent": r.get("spent")}
    dest = VERDICTS / f"verdict-{v['host_version'] or 'unknown'}.json"
    dest.write_text(json.dumps(v, indent=1), encoding="utf-8")
    return 0, {"ok": True, "verdict_file": str(dest), **v}


AUTO_OFF = "COMPAT_AUTO_OFF"        # a file in the CCR root; CCR_COMPAT_AUTO=0 does the same from the environment
# The probe hard-stops at its own guard (ccr_compat_probe.GUARD, 1.5M; measured spend 845k-886k), so the guard is the room
# a run needs. The old 2.0M floor sat above a lease nobody refilled: 12 host versions (2.1.319-2.1.332) stopped NO_ROOM
# daily with 1,940,561 left and never certified (incident 2026-11-29, vault/plans/ccr-autocompat-20261129.md).
# Room is not spend. The estate's goal-budget hook holds a 150k lease AND a 150k final-reply hold per live probe session
# (about 8 sessions), so a probe needs ~2.4M of ROOM while spending ~0.95M. 2026-11-29 on 2.1.332: a 1.7M grant let the
# hook refuse the probe's Agent/Bash calls at 425k-552k used ("less than one call left") and the run measured nothing.
MIN_LEASE_TOKENS = 3_000_000
# When the current lease cannot hold one probe, auto opens ONE successor lease for that host version inside the goal's
# programme envelope (Owner "GO AUTOCOMPAT", 2026-11-29), keyed on version@latest-lease (idempotent for a repeat ask,
# CAS on the latest lease); at most GRANT_MAX such grants in GRANT_WINDOW_S, then NO_ROOM as before.
PROBE_GRANT_TOKENS = 4_000_000      # holds (~2.4M) + the guard's spend ceiling headroom; unspent holds return at settle
# A verdict whose required cases are only INCONCLUSIVE (no FAIL) measured nothing about the host: it is re-bought after
# this cool-down, bounded by the grant cap. A FAIL is never re-bought automatically.
REPROBE_INCONCLUSIVE_AFTER_S = 6 * 3600
GRANT_PREFIX = "ccr-compat:"
GRANT_MAX = 3
GRANT_WINDOW_S = 7 * 86400
MIN_FREE_RAM_MB = 3000              # the probe plugin's own floor (it is refused below this)
GATES = (
    ("plugin test", ["claude", "plugin", "test", "mods/cpp-cognitive-runtime"]),
    ("test_ccr_release", [sys.executable, "-I", "tools/test_ccr_release.py"]),
    ("test_ccr_main_shadow", [sys.executable, "-I", "tools/test_ccr_main_shadow.py"]),
    ("ccr_estate_gate", [sys.executable, "-I", "tools/ccr_estate_gate.py", "--mod", "mods/cpp-cognitive-runtime"]),
)


def _run(argv: list[str], cwd: pathlib.Path) -> tuple[int, str]:
    exe = list(argv)
    if exe[0] == "claude":
        exe[0] = shutil.which("claude") or "claude"
    try:
        p = subprocess.run(exe, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    except (OSError, subprocess.SubprocessError) as e:
        return 127, f"{type(e).__name__}: {e}"
    return p.returncode, (p.stdout + p.stderr)[-400:]


def list_trees(repo: pathlib.Path = REPO) -> list[pathlib.Path]:
    """Every worktree git knows, discovered and never curated: an audit set enrolled by hand measures memory."""
    git = shutil.which("git") or r"C:\Program Files\Git\cmd\git.exe"
    try:
        out = subprocess.run([git, "-C", str(repo), "worktree", "list", "--porcelain"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [pathlib.Path(line[9:].strip()) for line in out.splitlines() if line.startswith("worktree ")]


def lease_room(goal: str = "ccr") -> int | None:
    """Tokens left on the goal's current lease, from its own ledger. Raises when unreadable: the caller stops, never guesses."""
    sys.path[:0] = [str(REPO / "tools"), str(REPO)]
    import mission_spend as ms
    led = ms._goal_ledger(goal)
    with led._lock:
        g = led._gfold(led._read())
    cap = g["leases"][-1]["cap"]
    return None if cap is None else int(cap) - int(g["used"])


def needs_probe(verdict_dir: pathlib.Path, version: str, now: float | None = None) -> str | None:
    """Why this host needs a (re)probe, or None. Absent verdict -> probe. A verdict with any FAIL -> never automatically
    (a real incompatibility is quarantined, not re-bought). A verdict whose required cases include INCONCLUSIVE and no
    FAIL measured nothing -> re-probe once it is older than REPROBE_INCONCLUSIVE_AFTER_S (spend still bounded by grants)."""
    f = verdict_dir / f"verdict-{version}.json"
    text = read_text(f)
    if text is None:
        return "no verdict for this host"
    try:
        got = (json.loads(text).get("verdicts") or {})
    except ValueError:
        return None                       # unreadable evidence is not silently replaced; plan/certify will refuse it
    vals = [got.get(k, "MISSING") for k in REQUIRED]
    if "FAIL" in got.values() or all(v == "PASS" for v in vals):
        return None
    age = (time.time() if now is None else now) - f.stat().st_mtime
    if age >= REPROBE_INCONCLUSIVE_AFTER_S:
        return f"verdict measured nothing on {[k for k in REQUIRED if got.get(k) != 'PASS']} and is {round(age / 3600, 1)} h old"
    return None


def grant_probe_lease(version: str, goal: str = "ccr", *, ledger=None, now: float | None = None) -> dict:
    """Open one successor lease of PROBE_GRANT_TOKENS for `version` on the goal's ledger, inside its programme envelope.
    Idempotent per version (succession id), CAS on the latest lease, refused past GRANT_MAX grants in GRANT_WINDOW_S.
    Returns the ledger's answer plus `granted`; never raises for a refusal (the caller stops NO_ROOM with the reason)."""
    if ledger is None:
        sys.path[:0] = [str(REPO / "tools"), str(REPO)]
        import mission_spend as ms
        ledger = ms._goal_ledger(goal)
    now = time.time() if now is None else now
    recs = ledger._read()
    recent = [r for r in recs if r.get("op") == "lease_open" and str(r.get("succession_id", "")).startswith(GRANT_PREFIX)
              and now - float(r.get("ts") or 0) < GRANT_WINDOW_S]
    g = ledger._gfold(recs)
    prev = g["leases"][-1]["id"] if g["leases"] else None
    # Keyed on the version AND the lease it succeeds: a repeat ask on the same latest lease is idempotent (no double
    # grant from two callers), while a grant that was itself spent by a probe can be followed by one more (the cap below
    # still bounds them). A per-version key made the first, too-small grant final for that host (2026-11-29).
    sid = f"{GRANT_PREFIX}{version}@{prev}"
    if any(r.get("succession_id") == sid for r in recs):
        return {"ok": True, "granted": False, "reason": f"{sid} already granted (idempotent)"}
    if len(recent) >= GRANT_MAX:
        return {"ok": False, "granted": False,
                "reason": f"{len(recent)} probe grants in the last {GRANT_WINDOW_S // 86400} days (max {GRANT_MAX})"}
    out = ledger.lease_open(sid, PROBE_GRANT_TOKENS, prev_lease=prev)
    return {**out, "granted": bool(out.get("ok") and out.get("applied"))}


CORE_GATES = ("plugin test", "test_ccr_release")   # the evidence floor of the 2.1.330 certification (39/0, 24/24)
MOD_SKIP = {".state-dev", "node_modules", ".git"}


def mod_digest(tree: pathlib.Path) -> str | None:
    """sha256 over every file of the tree's CCR mod (relative path + bytes; the COMPAT line of policy.ts masked). Two trees
    with one digest build the same release. None when the mod is unreadable: never treated as identical."""
    import hashlib
    root = tree / "mods" / "cpp-cognitive-runtime"
    h = hashlib.sha256()
    try:
        files = sorted(p for p in root.rglob("*") if p.is_file() and not (MOD_SKIP & set(p.relative_to(root).parts)))
        if not files:
            return None
        for p in files:
            rel = p.relative_to(root).as_posix()
            data = p.read_bytes()
            if rel == "hooks/policy.ts":
                data = COMPAT_RE.sub("export const COMPAT = [<masked>]", data.decode("utf-8-sig")).encode("utf-8")
            h.update(rel.encode() + b"\0" + data.replace(b"\r\n", b"\n") + b"\0")
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    return h.hexdigest()


def free_ram_mb() -> int | None:
    if sys.platform == "win32":
        import ctypes

        class _MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong), ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = _MS()
        m.dwLength = ctypes.sizeof(_MS)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            return None
        return int(m.ullAvailPhys // (1024 * 1024))
    text = read_text(pathlib.Path("/proc/meminfo")) or ""
    hit = re.search(r"MemAvailable:\s+(\d+)\s+kB", text)
    return int(hit.group(1)) // 1024 if hit else None


GOAL = "ccr"    # the goal that pays for the probe (Owner D2, 2026-10-27)


def _billed_reprobe(version: str, release: str | None) -> tuple[int, dict]:
    """The probe's claude sessions run with cwd=<temp dir>, which no goal root contains, and they inherit our environment:
    without CPP_GOAL their spend binds to nothing and the lease check in `auto` would be a promise about money that is not
    charged there. The environment variable is the binding that survives a temp cwd (hooks/lib/goal_binding.js, (b))."""
    os.environ["CPP_GOAL"] = GOAL
    return reprobe(True, version, release)


def pick_tree(trees, ccr: pathlib.Path) -> tuple[pathlib.Path | None, dict]:
    """The one source tree of the active release: exactly one SAME_EXCEPT_COMPAT tree, or several whose whole mods are
    byte-identical (mod_digest). Returns (tree, facts) or (None, facts) with the reason."""
    cands = [t for t in (list_trees() if trees is None else trees) if source_check(t, ccr)["verdict"] == "SAME_EXCEPT_COMPAT"]
    digests = {str(t): mod_digest(t) for t in cands}
    same = len(cands) > 1 and None not in digests.values() and len(set(digests.values())) == 1
    facts = {"matches": sorted(digests), "identical": same}
    if len(cands) != 1 and not same:
        return None, facts
    return sorted(cands, key=str)[0], facts


def _certify_branch(version, rel0, ccr, verdicts, trees, run, note, stop):
    """auto on a release that reads certificates: zero-model gates on the source tree, then the certificate. A partial
    verdict certifies the surfaces it proves and quarantines or shadows only the rest (narrow quarantine)."""
    tree, facts = pick_tree(trees, ccr)
    note("tree", tree is not None, **facts)
    if tree is None:
        return stop("TREE", f"{len(facts['matches'])} trees match the active release with differing mods (need exactly 1)",
                    matches=facts["matches"])
    gates = []
    for name, argv in GATES:
        script = next((a for a in argv if a.startswith("tools/")), None)
        if script and not (tree / script).exists():
            if name in CORE_GATES:
                return stop("GATE_FAILED", f"{name}: {script} absent in {tree}")
            gates.append({"gate": name, "state": "UNMEASURED"})
            note(f"gate:{name}", True, state="UNMEASURED", why=f"{script} absent in this tree")
            continue
        rc, tail = run(argv, tree)
        gates.append({"gate": name, "rc": rc})
        note(f"gate:{name}", rc == 0, rc=rc, tail=tail[-160:])
        if rc != 0:
            return stop("GATE_FAILED", f"{name} rc={rc}; no certificate written")
    out = certify(version, rel0, verdicts, ccr, gates)
    note("certify", out["ok"], why=out.get("why"), surfaces=(out.get("doc") or {}).get("surfaces"))
    if not out["ok"]:
        return stop("NOT_CERTIFIABLE", out["why"])
    st = out["doc"]["surfaces"]
    state = "CERTIFIED" if all(v == "certified" for v in st.values()) else (
        "QUARANTINED" if not any(v == "certified" for v in st.values()) else "PARTIAL")
    pend = resolve_pending(ccr, version, {"state": state, "by": "certify", "ts": time.time(), "surfaces": st})
    note("certified", True, state=state, surfaces=st, pending_first_seen=(pend or {}).get("first_seen"))
    return 0, {"ok": True, "state": state, "surfaces": st, "release": rel0, "tree": str(tree),
               "certificate": str(cert_path(ccr, version)), "steps": []}


def auto(version: str | None, *, ccr: pathlib.Path = CCR, verdicts: pathlib.Path = VERDICTS, trees=None, run=_run,
         reprobe_fn=None, room_fn=lease_room, ram_fn=free_ram_mb, env=None, plane: str = sys.platform,
         grant_fn=None) -> tuple[int, dict]:
    """The unattended pipeline (spec item 7). Exit 0 COVERED or RELEASED; 1 stopped before anything changed or after a clean
    revert; 2 a step failed after the release and the previous release was restored. It never commits.
    grant_fn: the probe-lease grant. None means the real ledger grant ONLY when `ccr` is the real ~/.claude/ccr; a fixture
    world gets no grant at all (2026-11-29: a fixture run reached the real ledger through a module default and opened L33)."""
    env = os.environ if env is None else env
    if grant_fn is None:
        try:
            real = pathlib.Path(ccr).resolve() == CCR.resolve()
        except OSError:
            real = False
        grant_fn = grant_probe_lease if real else (lambda _v: {"ok": False, "granted": False,
                                                                "reason": "no grant outside the real ~/.claude/ccr"})
    steps: list[dict] = []
    writing = False
    journal = verdicts / f"auto-{version}.jsonl"

    def note(step: str, ok: bool, **kw) -> None:
        rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "step": step, "ok": ok, **kw}
        steps.append(rec)
        if writing:
            verdicts.mkdir(parents=True, exist_ok=True)
            with journal.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")

    def stop(state: str, why: str, rc: int = 1, **kw) -> tuple[int, dict]:
        note("stop", False, state=state, why=why, **kw)
        return rc, {"ok": False, "state": state, "why": why, "steps": steps, **kw}

    if str(env.get("CCR_COMPAT_AUTO", "")).strip() == "0" or (ccr / AUTO_OFF).exists():
        return 1, {"ok": False, "state": "DISABLED", "why": f"CCR_COMPAT_AUTO=0 or {AUTO_OFF} present; nothing was read or changed"}
    if version is None:
        return 1, {"ok": False, "state": "UNKNOWN", "why": "host version unreadable"}
    policy, rel0 = active_release(ccr)
    c = check(version, policy, rel0)
    if c["verdict"] == "COVERED":
        return 0, {"ok": True, "state": "COVERED", **c}
    if c["verdict"] != "UNCOVERED":
        return 1, {"ok": False, "state": "UNKNOWN", "why": c.get("why"), **c}
    certs = release_reads_certs(policy)
    if certs and cert_valid(read_cert(ccr, version), version, rel0):
        doc = read_cert(ccr, version)
        resolve_pending(ccr, version, {"state": "CERTIFIED", "by": "existing certificate", "ts": time.time()})
        return 0, {"ok": True, "state": "CERTIFIED", "surfaces": doc["surfaces"], "release": rel0, **c}
    writing = True
    verdicts.mkdir(parents=True, exist_ok=True)
    lock = verdicts / "auto.lock"
    for attempt in (0, 1):
        try:
            os.close(os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except FileExistsError:
            if attempt == 0 and time.time() - lock.stat().st_mtime > PROBE_TIMEOUT_S + 1800:
                lock.unlink()                       # a run that died holding it; a live one is younger than the probe bound
                continue
            return stop("LOCKED", "another auto run holds the lock")
    pol = None
    orig = b""
    try:
        note("start", True, version=version, release=rel0)
        why_probe = needs_probe(verdicts, version)
        if why_probe:   # absent, or INCONCLUSIVE-only past the cool-down; a verdict that FAILED is never re-bought
            note("needs_probe", True, why=why_probe)
            try:
                room = room_fn()
            except Exception as e:  # noqa: BLE001 - any ledger failure is a stop with its reason, never a guess
                return stop("NO_ROOM", f"lease room unreadable ({type(e).__name__}: {e}); nothing was spent")
            ram = ram_fn()
            if ram is None or ram < MIN_FREE_RAM_MB:   # before any grant: authority the probe cannot use is not asked for
                return stop("NO_RAM", f"free RAM {ram} MB < {MIN_FREE_RAM_MB}; nothing was spent")
            if room is None or room < MIN_LEASE_TOKENS:
                try:
                    gr = grant_fn(version)
                except Exception as e:  # noqa: BLE001 - a ledger failure is a stop with its reason
                    return stop("NO_ROOM", f"lease room {room}; probe grant failed ({type(e).__name__}: {e}); nothing was spent")
                note("grant", bool(gr.get("granted")), lease=gr.get("lease"), why=gr.get("reason"))
                try:
                    room = room_fn()
                except Exception as e:  # noqa: BLE001
                    return stop("NO_ROOM", f"lease room unreadable after the grant ({type(e).__name__}: {e}); nothing was spent")
                if room is None or room < MIN_LEASE_TOKENS:
                    return stop("NO_ROOM", f"lease room {room} < {MIN_LEASE_TOKENS:,} after the grant "
                                           f"({gr.get('reason') or 'none'}); nothing was spent")
            rc, out = (reprobe_fn or (lambda: _billed_reprobe(version, rel0)))()
            note("reprobe", rc == 0, rc=rc, spent=out.get("spent"), why=out.get("why"))
            if rc != 0:
                return stop("PROBE_FAILED", str(out.get("why") or out.get("state")))
        if certs:
            return _certify_branch(version, rel0, ccr, verdicts, trees, run, note, stop)
        p = plan(version, verdicts)
        note("plan", p["ok"], why=p.get("why"))
        if not p["ok"]:
            return stop("NOT_COVERABLE", p["why"])
        cands = [t for t in (list_trees() if trees is None else trees) if source_check(t, ccr)["verdict"] == "SAME_EXCEPT_COMPAT"]
        # Several matching trees are refused only when their mods DIFFER: a release from the wrong tree silently lost
        # 150 lines (2026-10-17), but byte-identical mods (COMPAT masked) build the same release from any of them.
        digests = {str(t): mod_digest(t) for t in cands}
        same = len(cands) > 1 and None not in digests.values() and len(set(digests.values())) == 1
        note("tree", len(cands) == 1 or same, matches=sorted(digests), identical=same)
        if len(cands) != 1 and not same:
            return stop("TREE", f"{len(cands)} trees match the active release with differing mods (need exactly 1)",
                        matches=sorted(digests))
        tree = sorted(cands, key=str)[0]
        pol = tree / "mods" / "cpp-cognitive-runtime" / "hooks" / "policy.ts"
        orig = pol.read_bytes()
        w = widen(version, tree, verdicts, plane)
        note("widen", w["ok"], why=w.get("why"))
        if not w["ok"]:
            return stop("WIDEN", str(w.get("why")))
        for name, argv in GATES:
            script = next((a for a in argv if a.startswith("tools/")), None)
            if script and not (tree / script).exists():
                if name in CORE_GATES:      # the floor the 2.1.330 certification stood on may never be skipped
                    pol.write_bytes(orig)
                    return stop("GATE_FAILED", f"{name}: {script} absent in {tree}; policy.ts restored", rc=1)
                note(f"gate:{name}", True, state="UNMEASURED", why=f"{script} absent in this tree")
                continue
            rc, tail = run(argv, tree)
            note(f"gate:{name}", rc == 0, rc=rc, tail=tail[-160:])
            if rc != 0:
                pol.write_bytes(orig)
                return stop("GATE_FAILED", f"{name} rc={rc}; policy.ts restored", rc=1)
        rc, tail = run([sys.executable, "-I", "tools/ccr_release.py", "release", "--impact", "policy"], tree)
        rel1 = active_release(ccr)[1]
        note("release", rc == 0, rc=rc, release=rel1, tail=tail[-160:])

        def undo(state: str, why: str) -> tuple[int, dict]:
            if rel1 != rel0:
                rrc, _t = run([sys.executable, "-I", "tools/ccr_release.py", "rollback"], tree)
                note("rollback", rrc == 0, rc=rrc, restored=active_release(ccr)[1])
            pol.write_bytes(orig)
            return stop(state, why, rc=2)

        if rc != 0:
            return undo("RELEASE_FAILED", f"ccr_release release rc={rc}")
        policy1, rel1 = active_release(ccr)
        sc, ck = source_check(tree, ccr), check(version, policy1, rel1)
        note("verify", sc["verdict"] == "SAME_EXCEPT_COMPAT" and ck["verdict"] == "COVERED", source=sc["verdict"], check=ck["verdict"])
        if sc["verdict"] != "SAME_EXCEPT_COMPAT" or ck["verdict"] != "COVERED":
            return undo("ROLLED_BACK", f"after the release source-check={sc['verdict']} check={ck['verdict']}")
        note("released", True, release=rel1)
        return 0, {"ok": True, "state": "RELEASED", "release": rel1, "previous": rel0, "tree": str(tree),
                   "uncommitted": [str(pol)], "steps": steps}
    finally:
        try:
            lock.unlink()
        except FileNotFoundError:
            note("lock", True, why="lock already gone")


def _start_receipts(receipts: pathlib.Path, version: str, since: float) -> list[dict]:
    """Every `start` receipt for `version` in receipt files modified since `since` (epoch seconds). Bounded by mtime."""
    rows = []
    for f in receipts.rglob("*.jsonl") if receipts.exists() else []:
        try:
            if f.stat().st_mtime < since:
                continue
            for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
                if '"ev":"start"' in line and f'"version":"{version}"' in line:
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        pass
        except OSError:
            continue
    return sorted(rows, key=lambda r: r.get("ts") or 0)


def health(version: str | None, ccr: pathlib.Path = CCR, verdicts: pathlib.Path = VERDICTS, now: float | None = None) -> dict:
    """The one queryable CCR compatibility health answer. state: OFF | UNKNOWN | HEALTHY_CERTIFIED | PARTIALLY_DEGRADED |
    QUARANTINED | CERTIFYING | STALLED; plus stale_release, the surfaces and why, the pending obligation, and the metrics
    (Unknown Host Exposure, Time to Compatibility, Surface Degradation Radius). Zero model, read only."""
    now = time.time() if now is None else now
    policy, rel = active_release(ccr)
    out: dict = {"host": version, "release": rel, "reads_certs": release_reads_certs(policy)}
    if (ccr / "state" / "OFF").exists():
        return {**out, "state": "OFF", "why": "state/OFF present"}
    if version is None:
        return {**out, "state": "UNKNOWN", "why": "host version unreadable"}
    d = ccr / "state" / "compat"
    pend_t = read_text(d / f"pending-{version}.json") or read_text(d / f"resolved-{version}.json")
    try:
        pend = json.loads(pend_t) if pend_t else None
    except ValueError:
        pend = None
    first_seen = (pend or {}).get("first_seen")                       # epoch ms, written by the runtime
    first_s = first_seen / 1000 if isinstance(first_seen, (int, float)) else now - HEALTH_LOOKBACK_S
    starts = _start_receipts(ccr / "state" / "receipts", version, first_s)
    exposed = [r for r in starts if r.get("compatible") is False]
    last = starts[-1] if starts else None
    out["metrics"] = {"unknown_host_exposure_sessions": len(exposed), "sessions_on_host": len(starts),
                      "first_seen": first_seen, "last_start_release": (last or {}).get("releaseId"),
                      "last_start_effective": (last or {}).get("effective")}
    out["stale_release"] = bool(last and last.get("releaseId") and rel and last.get("releaseId") != rel)
    compat = parse_compat(policy)
    if compat is not None and version in compat:
        return {**out, "state": "HEALTHY_CERTIFIED", "basis": "compat-seed", "surfaces": dict.fromkeys(SURFACE_CASES, "certified")}
    doc = read_cert(ccr, version)
    if out["reads_certs"] and cert_valid(doc, version, rel):
        st = doc["surfaces"]
        n = sum(1 for v in st.values() if v == "certified")
        state = "HEALTHY_CERTIFIED" if n == len(st) else ("PARTIALLY_DEGRADED" if n else "QUARANTINED")
        issued = doc.get("issued_epoch")
        ttc = issued - first_s if isinstance(issued, (int, float)) and isinstance(first_seen, (int, float)) else None
        out["metrics"]["time_to_compatibility_s"] = round(ttc) if ttc is not None else None
        out["metrics"]["degradation_radius"] = round(1 - n / len(st), 3)
        return {**out, "state": state, "basis": "certificate", "surfaces": st, "certificate": str(cert_path(ccr, version)),
                "why": {s: v for s, v in st.items() if v != "certified"} or None}
    # Uncertified: CERTIFYING while the pipeline is visibly working on it, STALLED when nothing tried within the window.
    jr = verdicts / f"auto-{version}.jsonl"
    last_stop = None
    for x in reversed((read_text(jr) or "").splitlines()):
        if '"step": "stop"' in x:
            try:
                last_stop = json.loads(x)
            except ValueError:
                last_stop = {"state": "UNPARSED", "why": x[:200]}
            break
    age = now - jr.stat().st_mtime if jr.exists() else None
    state = "CERTIFYING" if age is not None and age < STALL_AFTER_S else "STALLED"
    return {**out, "state": state, "basis": "unknown", "surfaces": dict.fromkeys(SURFACE_CASES, "unknown"),
            "pending": pend, "last_attempt_age_s": round(age) if age is not None else None,
            "blocked_by": (last_stop or {}).get("state"), "why": (last_stop or {}).get("why") or "no certification attempt recorded"}


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else ""
    version = host_version()
    if cmd == "auto":
        rc, out = auto(version)
        print(json.dumps(out, indent=1))
        return rc
    if cmd == "health":
        out = health(version)
        print(json.dumps(out, indent=1))
        return 0 if out["state"] == "HEALTHY_CERTIFIED" else 1
    if cmd == "demote" and "--reason" in argv:
        out = demote(CCR, argv[argv.index("--version") + 1] if "--version" in argv else version, argv[argv.index("--reason") + 1])
        print(json.dumps(out))
        return 0 if out["ok"] else 1
    if cmd == "check":
        policy, rel = active_release()
        out = check(version, policy, rel)
        print(json.dumps(out))
        return {"COVERED": 0, "UNCOVERED": 1}.get(out["verdict"], 3)
    if cmd == "reprobe":
        rc, out = reprobe("--confirm" in argv, version, active_release()[1])
        print(json.dumps(out))
        return rc
    if cmd == "plan":
        out = plan(version)
        print(json.dumps(out, indent=1))
        return 0 if out["ok"] else 1
    if cmd == "widen" and "--tree" in argv:
        plane = argv[argv.index("--plane") + 1] if "--plane" in argv else sys.platform
        out = widen(version, pathlib.Path(argv[argv.index("--tree") + 1]), plane=plane)
        print(json.dumps(out, indent=1))
        return 0 if out["ok"] else 1
    if cmd == "source-check" and "--tree" in argv:
        out = source_check(pathlib.Path(argv[argv.index("--tree") + 1]))
        print(json.dumps(out))
        return 0 if out["verdict"] == "SAME_EXCEPT_COMPAT" else 1
    print(__doc__)
    return 64


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
