"""System families -- which constitutive baseline a mission or a repo belongs to.

Spec: docs/superpowers/specs/2026-09-24-family-baselines-design.md (S1).
Subjects predeclared before this file existed:
vault/audits/ucr_cif/18_FAMILY_MISSION_PREDECLARATION.md (commit 247ffc0).

WHY NOT CAPABILITY CONTRACTS. UBC (`capability_runtime/applicability.py`) already
matches a mission against triggers with anti-triggers as a veto. But a contract
that matches drives the ExecutionOS tier (`gsd_x/tier.classify`: one MANDATORY
-> DEEP, two -> FORENSIC), so registering "web site" as a contract would silently
raise the tier of every web prompt. This module reuses UBC's MATCHER and GRAMMAR
-- `_hits`, word-boundary, anti-triggers first -- and not its verdict. One
matcher, one grammar, no second decider.

Two questions, deliberately separate:
  classify_prompt(text)  which families does THIS mission build? -> injection
  repo_families(path)    which families does THIS repo belong to? -> promotion
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import unicodedata
from dataclasses import dataclass, field

_HERE = os.path.dirname(os.path.abspath(__file__))
_PP_ROOT = os.path.normpath(os.path.join(_HERE, "..", ".."))
if _PP_ROOT not in sys.path:
    sys.path.insert(0, _PP_ROOT)

FAMILIES_DIR = os.path.join(_PP_ROOT, "vault", "tower", "families")
_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist",
              "build", ".next", "target", "_build", "deps", ".claude"}
# Sized to a REAL repo, not to a guess. At 4000 (family_scan's bound) the
# predeclared IN subject KobiiCraft Core Files was judged OUT: 48,461 entries,
# first pom.xml at entry 5,408. Membership is computed at promotion time, not on
# the prompt path, so a full walk is affordable; a walk that still hits this
# ceiling reports the family UNJUDGED, never OUT.
_MAX_ENTRIES = 100_000
_MAX_READ = 64 * 1024


@dataclass
class Family:
    id: str
    name: str
    triggers: list = field(default_factory=list)
    anti_triggers: list = field(default_factory=list)
    # Structural repo markers. Each: {"file": <basename or glob-free name>}
    # optionally with "contains": [substrings, any of which must appear].
    repo_markers: list = field(default_factory=list)
    delegate: str = ""          # e.g. "family_scan" for persistent_state
    # Skills a builder of this family loads BEFORE building (names under ~/.claude/skills, vendored under
    # vendor/skills). The family block names them, so a skill reaches the prompt that needs it without anyone
    # remembering to ask (2026-11-16, Taste Skill absorption).
    skills: list = field(default_factory=list)
    # Optional "modules.<pkg>:<attr>" surface classifier (HF-11). A family that names one is enforced only for
    # prompts the classifier calls applicable; empty = ungated, today's behaviour exactly.
    surface_gate: str = ""


def _fold(s: str) -> str:
    """Lowercase and strip accents, so `migración` and `migracion` are one word.
    Applied to BOTH the prompt and the phrases -- folding one side only makes
    every accented trigger unreachable."""
    s = unicodedata.normalize("NFKD", str(s or ""))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def load_families(directory: str | None = None) -> list:
    d = directory or FAMILIES_DIR
    out = []
    if not os.path.isdir(d):
        return out
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".json"):
            continue
        with open(os.path.join(d, fn), "r", encoding="utf-8-sig") as fh:
            raw = json.load(fh)
        out.append(Family(id=raw["id"], name=raw.get("name", raw["id"]),
                          triggers=list(raw.get("triggers") or []),
                          anti_triggers=list(raw.get("anti_triggers") or []),
                          repo_markers=list(raw.get("repo_markers") or []),
                          delegate=str(raw.get("delegate") or ""),
                          skills=[str(s) for s in (raw.get("skills") or []) if str(s).strip()],
                          surface_gate=str(raw.get("surface_gate") or "")))
    return out


def surface_of(family, description, changed_files=None, declared_kind="") -> dict:
    """The surface verdict of `family`'s surface_gate for a prompt: {state, kind, reasons, evidence, gate}. Never raises.

    Mirrors the Phase 1 rules of capability_runtime.applicability._run_surface_gate (it takes a CapabilityContract,
    so it is not imported): only `modules.<pkg>:<attr>` paths are resolved (T-02-12); an import or call error is
    `unavailable`; `applicable` without evidence and an unrecognised state are `unknown`, never a pass. A family with
    no surface_gate is `ungated`.
    """
    path = str(getattr(family, "surface_gate", "") or "").strip()
    if not path:
        return {"state": "ungated", "kind": "unknown", "reasons": [], "evidence": [], "gate": ""}

    def verdict(state, kind, reasons, evidence):
        return {"state": state, "kind": kind, "reasons": [str(r) for r in reasons],
                "evidence": [str(e) for e in evidence], "gate": path}
    mod_name, _, attr = path.partition(":")
    if not (mod_name.startswith("modules.") and attr):
        return verdict("unavailable", "unknown", ["surface_gate %r: not a modules.* path" % path], [])
    try:
        import importlib
        fn = getattr(importlib.import_module(mod_name), attr)
        s = fn(description or "", list(changed_files or []), declared_kind or "")
        state, kind = str(s.state), str(s.kind)
        reasons = [str(r) for r in s.reasons]
        evidence = [str(e) for e in s.evidence]
    except Exception as exc:  # noqa: BLE001 -- an unreachable gate is never a pass
        return verdict("unavailable", "unknown", ["surface gate unavailable (%s)" % type(exc).__name__], [])
    if state == "applicable" and not evidence:
        return verdict("unknown", kind, ["applicable claimed without evidence"], [])
    if state not in ("applicable", "not_applicable", "unknown"):
        return verdict("unknown", kind, ["unrecognised surface state %r" % state], evidence)
    return verdict(state, kind, reasons, evidence)


def _match(text: str, phrases) -> list:
    from modules.capability_runtime.applicability import _hits
    return _hits(_fold(text), [_fold(p) for p in phrases or []])


def classify_prompt(text: str, families: list | None = None) -> list:
    """[(family_id, [trigger hits])] for every family this mission builds.
    Anti-triggers veto first, exactly as UBC's gate 1."""
    fams = families if families is not None else load_families()
    out = []
    for f in fams:
        if _match(text, f.anti_triggers):
            continue
        hits = _match(text, f.triggers)
        if hits:
            out.append((f.id, hits))
    return out


def _marker_hits(path: str, markers: list) -> tuple:
    """Bounded walk -> (hits, truncated). A repo is characterised by its shape;
    an unbounded walk over 42 projects is the instrument consuming the host it
    measures. `truncated` is returned, never swallowed: a cut walk that found
    nothing has not judged the repo."""
    return _marker_hits_many(path, {0: markers})[0]


def _marker_hits_many(path: str, marker_sets: dict) -> dict:
    """ONE bounded walk for several marker lists -> {key: (hits, truncated)}.

    Each key's answer is exactly what `_marker_hits(path, markers)` gives for it alone: same walk order,
    same entry bound (so `truncated` is shared), same per-spec read. `repo_family_report` used to walk
    the whole tree once per family, and gsd_x_tier runs it on EVERY prompt (cli.family_block): 5 walks
    of 15k dirs, 4.2 of 5.1 s in this repo, the hook abandoned by the 3 s chain deadline in 89 of 205
    prompts (OI L5a, 2026-12-09)."""
    if not marker_sets:
        return {}                                # nothing to look for: no walk at all, as before
    want = {}
    for key, markers in marker_sets.items():
        for m in markers or []:
            want.setdefault(m["file"].lower(), []).append((key, m))
    found = {key: [] for key in marker_sets}
    seen = 0
    for dirpath, dirnames, filenames in os.walk(path):
        dirnames[:] = [x for x in dirnames if x not in _SKIP_DIRS]
        for fn in filenames:
            seen += 1
            if seen > _MAX_ENTRIES:
                return {key: (found[key], True) for key in marker_sets}
            specs = want.get(fn.lower())
            if not specs:
                continue
            full = os.path.join(dirpath, fn)
            body = None
            for key, spec in specs:
                needles = spec.get("contains") or []
                if not needles:
                    found[key].append(os.path.relpath(full, path))
                    continue
                if body is None:                 # read once per file; a failed read is retried per spec
                    try:
                        with open(full, "r", encoding="utf-8", errors="replace") as fh:
                            body = fh.read(_MAX_READ)
                    except OSError:
                        continue
                if any(n in body for n in needles):
                    found[key].append(os.path.relpath(full, path))
    return {key: (found[key], False) for key in marker_sets}


def repo_family_report(path: str, families: list | None = None) -> dict:
    """{"in": {family_id: [evidence]}, "unjudged": [family_id]}.

    UNJUDGED is its own answer: a family whose walk was cut before finding a
    marker, or whose delegate failed. Promotion must not treat it as OUT."""
    fams = families if families is not None else load_families()
    report: dict = {"in": {}, "unjudged": []}
    walked = _marker_hits_many(path, {i: f.repo_markers for i, f in enumerate(fams)
                                      if f.delegate != "family_scan" and f.repo_markers})
    for i, f in enumerate(fams):
        if f.delegate == "family_scan":
            try:
                sys.path.insert(0, os.path.join(_PP_ROOT, "tools"))
                from family_scan import scan_repo
                res = scan_repo(path)
            except Exception:  # noqa: BLE001
                report["unjudged"].append(f.id)
                continue
            if res.get("present"):
                report["in"][f.id] = res["present"]
            continue
        # A family that declares NO membership route -- no repo_markers and no
        # delegate -- has not been judged OUT of this repo. It has not been
        # judged at all, and the two must not look alike.
        #
        # Measured 2026-09-27 (GSD X N8): with empty `repo_markers`,
        # `_marker_hits` returns ([], False), so neither branch below fired and
        # the family fell through into NEITHER bucket. `repo_families()` returns
        # only `report["in"]`, so such a family was silently OUT of every repo
        # on the host -- and a constitutive baseline promoted under it would
        # have reached nothing, with no UNJUDGED signal to say so. That is
        # presence without reachability, inside the mechanism whose whole job is
        # to make a promoted rule reach future work.
        if not f.repo_markers:
            report["unjudged"].append(f.id)
            continue
        hits, truncated = walked[i]
        if hits:
            report["in"][f.id] = hits[:5]
        elif truncated:
            report["unjudged"].append(f.id)
    return report


def repo_families(path: str, families: list | None = None) -> dict:
    """{family_id: [evidence]} for every family this repo is PROVEN to be in."""
    return repo_family_report(path, families)["in"]


# ---------------------------------------------------------------------------
# UWSRE Phase 3: security profiles derived from repo EVIDENCE (ADR-001, D-01).
# A derivation feeding the family-baseline ratchet, not a second store. Pure
# function of the tree: recomputed on every call, so an empty dir that becomes a
# site is reclassified and nothing is remembered from the first prompt.
# ---------------------------------------------------------------------------
SECURITY_PROFILE_IDS = ("static", "forms", "auth", "multi_tenant", "uploads", "integrations",
                        "agentic", "long_lived_confidential", "non_web")

_WEB_DEPS = {"next", "react", "react-dom", "vue", "nuxt", "svelte", "@sveltejs/kit", "astro", "express",
             "fastify", "koa", "hono", "@nestjs/core", "remix", "@remix-run/react", "gatsby", "vite",
             "flask", "django", "fastapi", "starlette", "aiohttp", "tornado", "sanic", "rails", "sinatra",
             "laravel/framework", "symfony/symfony", "gin-gonic/gin", "labstack/echo", "spring-boot-starter-web"}
_SERVER_DEPS = {"express", "fastify", "koa", "hono", "@nestjs/core", "flask", "django", "fastapi",
                "starlette", "aiohttp", "tornado", "sanic", "rails", "sinatra", "laravel/framework",
                "gin-gonic/gin", "labstack/echo", "spring-boot-starter-web", "next", "nuxt", "@sveltejs/kit",
                "remix", "@remix-run/react"}
_WEB_MARKER_FILES = {"next.config.js", "next.config.mjs", "next.config.ts", "astro.config.mjs",
                     "nuxt.config.ts", "svelte.config.js", "vercel.json", "netlify.toml", "index.html",
                     "wp-config.php", "manage.py"}
_CODE_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".py", ".rb", ".php", ".go", ".java", ".kt",
             ".cs", ".rs", ".html", ".htm", ".vue", ".svelte", ".astro", ".sql", ".prisma", ".json",
             ".toml", ".yml", ".yaml", ".txt", ".lock", ".cfg", ".mod", ".gemfile", ".gradle", ".xml"}
_MANIFESTS = {"package.json", "requirements.txt", "pyproject.toml", "pipfile", "gemfile", "go.mod",
              "composer.json", "pom.xml", "build.gradle", "cargo.toml", "setup.py", "setup.cfg"}
_SOURCE_LIKE_NAMES = {"dockerfile", "makefile"}
# profile -> (dependency names, content patterns searched in code/manifest files)
_PROFILE_SIGNALS = {
    "forms": ({"formik", "react-hook-form", "formspree", "@formspree/react", "wtforms", "flask-wtf",
               "django-crispy-forms", "nodemailer"},
              [r"<form[\s>]", r"formspree\.io", r"FormData\(", r"request\.form\b", r"csrf"]),
    "auth": ({"next-auth", "@auth/core", "passport", "@clerk/nextjs", "@auth0/nextjs-auth0", "auth0",
              "jsonwebtoken", "bcrypt", "bcryptjs", "argon2", "flask-login", "django-allauth",
              "firebase-auth", "@supabase/supabase-js", "lucia", "better-auth", "authlib", "pyjwt"},
             [r"django\.contrib\.auth", r"login_required", r"\bjwt\.(sign|verify|decode)", r"session\[['\"]user"]),
    "multi_tenant": (set(),
                     [r"\btenant_id\b", r"\btenantId\b", r"\borganization_id\b", r"\borg_id\b",
                      r"\bworkspace_id\b", r"\baccount_id\b", r"row[- ]level security", r"\bCREATE POLICY\b"]),
    "uploads": ({"multer", "formidable", "busboy", "express-fileupload", "uploadthing", "@aws-sdk/client-s3",
                 "boto3", "python-multipart", "django-storages", "sharp", "pillow"},
                [r"type=[\"']file[\"']", r"\bUploadFile\b", r"request\.files\b", r"multipart/form-data",
                 r"getSignedUrl|generate_presigned"]),
    "integrations": ({"stripe", "twilio", "@sendgrid/mail", "sendgrid", "mailgun.js", "plaid", "paypal",
                      "@slack/web-api", "slack-sdk", "octokit", "@octokit/rest", "shopify-api-node",
                      "@shopify/shopify-api", "resend", "postmark"},
                     [r"\bwebhook", r"api\.stripe\.com", r"hooks\.slack\.com", r"\boauth2?\b"]),
    "agentic": ({"anthropic", "@anthropic-ai/sdk", "openai", "langchain", "@langchain/core", "llamaindex",
                 "ai", "@ai-sdk/openai", "@modelcontextprotocol/sdk", "mcp", "crewai", "autogen",
                 "google-generativeai", "@google/generative-ai", "ollama"},
                [r"api\.anthropic\.com", r"api\.openai\.com", r"\btool_use\b", r"\bmcpServers\b",
                 r"ChatCompletion|chat\.completions|messages\.create"]),
    "long_lived_confidential": ({"fhir", "fhir.resources", "plaid", "hl7"},
                                [r"\bHIPAA\b", r"\bFHIR\b", r"\bpatient[_ ]?(id|record|data)", r"\bmedical_record",
                                 r"\bKYC\b", r"\bIBAN\b", r"\bssn\b", r"\bsocial[_ ]security\b",
                                 r"\bdiagnosis\b", r"\bpassport[_ ]number\b"]),
}


def _dep_names(manifest: str, body: str) -> set:
    names = set()
    if manifest == "package.json":
        try:
            data = json.loads(body)
        except ValueError:
            return names
        for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
            sect = data.get(key)
            if isinstance(sect, dict):
                names.update(k.lower() for k in sect)
    else:
        for tok in re.findall(r"[A-Za-z0-9_.@/\-]{2,}", body):
            names.add(tok.lower())
    return names


def repo_security_profiles(path: str) -> dict:
    """Derive security profiles from the repo's own files.

    -> {"profiles": [ids], "evidence": {id: [relpath...]}, "unjudged": bool, "truncated": bool}
    web_surface (base) and web_surface:<facet> ids appear only on positive web evidence; a repo with files but no
    web evidence is `non_web`; an empty tree is []. `unjudged` is True when the bounded walk was cut before any
    evidence was found: that is "not judged", never "no profile"."""
    ev: dict = {}
    web_files: list = []
    server_hit = False
    seen = 0
    truncated = False
    nonempty = False
    compiled = {p: [re.compile(x, re.I) for x in pats] for p, (_d, pats) in _PROFILE_SIGNALS.items()}
    for dirpath, dirnames, filenames in os.walk(path):
        dirnames[:] = [x for x in dirnames if x not in _SKIP_DIRS]
        for fn in filenames:
            seen += 1
            if seen > _MAX_ENTRIES:
                truncated = True
                break
            nonempty = True
            low = fn.lower()
            ext = os.path.splitext(low)[1]
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, path)
            if low in _WEB_MARKER_FILES:
                web_files.append(rel)
            if low.split(".")[0] in ("next", "nuxt", "svelte") and ".config" in low:
                server_hit = True   # an app framework can grow routes: never judged static on its config alone
            if ext not in _CODE_EXT and low not in _MANIFESTS and low not in _SOURCE_LIKE_NAMES:
                continue
            try:
                with open(full, "r", encoding="utf-8", errors="replace") as fh:
                    body = fh.read(_MAX_READ)
            except OSError:
                continue
            if ext in (".html", ".htm", ".vue", ".svelte", ".astro") and low != "index.html":
                web_files.append(rel)
            deps = _dep_names(low, body) if low in _MANIFESTS else set()
            if deps & _WEB_DEPS:
                web_files.append(rel)
            if deps & _SERVER_DEPS:
                server_hit = True
            if re.search(r"\b(flask|fastapi|django|express)\b", body, re.I) and ext in (".py", ".js", ".ts"):
                if re.search(r"(from|import|require)\b.*\b(flask|fastapi|django|express)\b", body, re.I):
                    web_files.append(rel)
                    server_hit = True
            for prof, (dnames, _pats) in _PROFILE_SIGNALS.items():
                if deps & dnames or any(r.search(body) for r in compiled[prof]):
                    ev.setdefault(prof, []).append(rel)
        if truncated:
            break
    profiles: list = []
    evidence: dict = {}
    is_web = bool(web_files)
    if is_web:
        profiles.append("web_surface")
        evidence["web_surface"] = sorted(set(web_files))[:5]
        facets = [p for p in ("forms", "auth", "multi_tenant", "uploads", "integrations") if p in ev]
        if not server_hit and not facets:
            profiles.append("web_surface:static")
            evidence["web_surface:static"] = evidence["web_surface"]
        for p in facets:
            profiles.append(f"web_surface:{p}")
            evidence[f"web_surface:{p}"] = sorted(set(ev[p]))[:5]
    for p in ("agentic", "long_lived_confidential"):
        if p in ev:
            profiles.append(p)
            evidence[p] = sorted(set(ev[p]))[:5]
    if nonempty and not is_web:
        profiles.append("non_web")
        evidence["non_web"] = []
    return {"profiles": profiles, "evidence": evidence,
            "unjudged": bool(truncated and not profiles), "truncated": truncated}


# ---------------------------------------------------------------------------------------------------------------
# HF-23: a fresh scaffold of a family inherits a CANDIDATE obligation set when its surface qualifies.
# ---------------------------------------------------------------------------------------------------------------
CANDIDATES_DIR = os.path.join(_PP_ROOT, "vault", "tower", "candidates")
DEFAULT_REGISTRY = os.path.join(CANDIDATES_DIR, "human_first_value.json")


def scaffold_family(family_id, name, triggers, description, declared_kind="", anti_triggers=(),
                    repo_markers=(), entries=(), registry=None, families_dir=None, root=None) -> dict:
    """Create a NEW family: its JSON under `families_dir` and its B0 under `root`.

    B0 inherits every entry of the candidate `registry` (default vault/tower/candidates/human_first_value.json) as a
    copy with status `candidate` -- inert until `ratchet.promote_candidate` records a promotion -- but ONLY when the
    registry's surface_gate calls `description` applicable (via `surface_of`; headless, unknown, unavailable and the
    CPP_HF_VALUE kill switch inherit nothing). The family JSON carries `surface_gate` only when something was
    inherited, so a family that inherited nothing is enforced exactly like any ungated family. Caller `entries` are
    written as given. Every input is validated before the first write; B0 is written first and the family JSON is
    created exclusively (never overwrites). A failure after the first write raises RuntimeError naming both paths --
    never a silent retry. Returns {family, family_json, b0, inherited, surface}.
    """
    from modules.tower import baselines as bl

    fid = str(family_id or "")
    if not re.fullmatch(r"[a-z0-9_]+", fid):
        raise ValueError("family id %r must match [a-z0-9_]+" % fid)
    trig = [str(t) for t in triggers or [] if str(t).strip()]
    if not trig:
        raise ValueError("a family needs at least one trigger")
    fdir = families_dir or FAMILIES_DIR
    fam_path = os.path.join(fdir, fid + ".json")
    if os.path.exists(fam_path) or any(f.id == fid for f in load_families(fdir)):
        raise ValueError("family %s already exists in %s" % (fid, fdir))
    if bl.generations(fid, root):
        raise ValueError("family %s already has generations under %s" % (fid, root or bl.BASELINES_DIR))
    reg_path = registry or DEFAULT_REGISTRY
    with open(reg_path, "rb") as fh:
        reg_bytes = fh.read()
    reg = json.loads(reg_bytes.decode("utf-8-sig"))
    reg_entries = list(reg.get("entries") or [])
    for e in reg_entries:
        missing = [k for k in bl.REQUIRED if k not in e]
        if missing or e.get("status") != bl.CANDIDATE:
            raise ValueError("registry entry %r must carry %s and status candidate (missing %s, status %r)"
                             % (e.get("id"), "/".join(bl.REQUIRED), missing, e.get("status")))
    gate = str(reg.get("surface_gate") or "")
    surface = surface_of(Family(id="_registry", name="_registry", surface_gate=gate), description, [], declared_kind)
    inherited = [dict(e) for e in reg_entries] if surface["state"] == "applicable" else []
    own = [dict(e) for e in entries or []]
    ids = [e.get("id") for e in inherited + own]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate entry ids in the scaffold: %s" % sorted(map(str, ids)))
    doc = {"id": fid, "name": str(name or fid), "triggers": trig,
           "anti_triggers": [str(t) for t in anti_triggers or []],
           "repo_markers": list(repo_markers or [])}
    if inherited:
        doc["surface_gate"] = gate
    os.makedirs(fdir, exist_ok=True)
    b0 = bl.write_generation(
        fid, inherited + own, "scaffold %s" % fid, root=root,
        extra={"inherited_from": reg_path,
               "inherited_from_sha256": hashlib.sha256(reg_bytes.replace(b"\r\n", b"\n")).hexdigest(),
               "scaffold_surface": surface})
    try:
        with open(fam_path, "x", encoding="utf-8", newline="\n") as fh:
            json.dump(doc, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
    except Exception as exc:  # noqa: BLE001 -- surfaced, never swallowed
        raise RuntimeError("scaffold %s wrote B0 at %s but failed to create %s (%s: %s); the family is half-created"
                           % (fid, b0, fam_path, type(exc).__name__, exc)) from exc
    return {"family": fid, "family_json": fam_path, "b0": b0, "inherited": [e["id"] for e in inherited],
            "surface": surface}
