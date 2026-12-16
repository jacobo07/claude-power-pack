#!/usr/bin/env python3
"""Workflow assimilation: turn a third-party automation workflow (n8n JSON, or a generic DAG JSON) into a safe,
reviewable capability-diff skeleton, WITHOUT reading its content into the report.

What it emits (JSON, optionally Markdown): file sha256, node inventory (names, types, families, counts), triggers,
external HOSTS only (never full URLs), embedded-code flags (length and a hash prefix, never code), contradictions
found inside the workflow, structural problems (orphans, dangling links, loops), nodes that a deterministic step
could replace, and a capability-diff skeleton: one row per node family that an agent fills in (our equivalent,
class, decision, acceptance, validation). Nothing inside the workflow is executed or fetched.

Redaction contract (tested): no prompt text, URL path or query, header, credential, id or code from the input
appears in the output. Names, types, hosts, numbers and sha256 prefixes only.

Usage:
    workflow_assimilate.py analyse WORKFLOW.json [--md OUT.md] [--out OUT.json]
    workflow_assimilate.py validate DIFF.json      # exit 0 only if the diff reconciles with its own inventory
Exit codes: 0 ok, 1 validation failed, 2 input unreadable or not a recognised workflow (INCONCLUSIVE, never empty ok).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from typing import Any

SCHEMA = "workflow-assimilation/1"
FAMILIES = ("trigger", "note", "llm", "media", "http", "storage", "wait", "control", "code", "transform", "other")
_FAMILY_HINTS = (  # first match wins; matched against lower-cased type
    ("note", ("stickynote", "note")),
    ("trigger", ("trigger", "webhook", "cron", "schedule", "manualtrigger", "formtrigger")),
    ("code", ("code", "function", "executecommand", "python", "script")),
    ("wait", ("wait", "delay", "sleep")),
    ("llm", ("langchain", "openai", "gemini", "anthropic", "claude", "llm", "agent", "chatmodel", "mistral", "ollama")),
    ("media", ("image", "video", "audio", "ffmpeg", "editimage", "convertto", "extractfromfile")),
    ("storage", ("drive", "s3", "dropbox", "airtable", "sheets", "googledocs", "supabase", "postgres", "mysql", "mongo", "ftp", "storage", "upload")),
    ("http", ("httprequest", "http", "webhookrespond", "graphql")),
    ("control", ("if", "switch", "merge", "splitinbatches", "loop", "filter", "noop", "stopanderror", "compare")),
    ("transform", ("set", "aggregate", "splitout", "sort", "limit", "removeduplicates", "rename", "datetime", "xml", "html", "markdown", "summarize")),
)
_URL = re.compile(r"https?://([A-Za-z0-9.-]+)(?::\d+)?", re.I)
_CODE_KEYS = ("jscode", "pythoncode", "functioncode", "code", "command")
_DANGEROUS = ("eval(", "require(", "child_process", "exec(", "subprocess", "os.system", "import os", "fetch(", "xmlhttprequest")
_RANGE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:-|–|to)\s*(\d+(?:\.\d+)?)\s*(?:s|sec|secs|seconds)\b", re.I)
_ASK = re.compile(r"\b(?:generate|create|write|produce|make|give|return|output)\s+(?:exactly\s+)?(\d+)\b", re.I)
_NUMBERED = re.compile(r"^\s*(\d+)[.)]\s+\S", re.M)
_MANDATE = re.compile(r"\b(grip|grips|gripping|holds?|holding|held|hands? (?:on|visible|shown)|in (?:his|her|their|one|both) hands?)\b", re.I)
_BAN = re.compile(r"\b(?:avoid|no|never|without|do not|don't)\b[^.\n]{0,25}\bhands?\b|\bhands? (?:out of frame|hidden|not (?:shown|visible))\b", re.I)
_DUR_KEYS = ("duration", "seconds", "length", "videolength", "videoduration")
_REPLACEABLE = (  # (label, name/type hint regex, why a deterministic step can do it)
    ("geometry", re.compile(r"resize|crop|canvas|grid|split_?image|tile|scale|aspect", re.I), "pixel geometry needs no model"),
    ("parse_or_split", re.compile(r"pars|split|extract_?prompts|aggregate|format|merge", re.I), "list/format handling is deterministic"),
    ("poll_wait", re.compile(r"wait|poll|check_?status|delay|get_?status|switch_?status", re.I), "provider callbacks or ledger reconcile replace polling"),
    ("count_or_limit", re.compile(r"limit|count|dedup", re.I), "counting is arithmetic"),
)


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def family(ntype: str) -> str:
    t = (ntype or "").lower().rsplit(".", 1)[-1]
    for fam, hints in _FAMILY_HINTS:
        if any(h in t for h in hints):
            return fam
    return "other"


class NotAWorkflow(ValueError):
    pass


def load(path: str) -> tuple[dict[str, Any], str]:
    try:
        raw = open(path, "rb").read()
        data = json.loads(raw.decode("utf-8"))
    except (OSError, ValueError) as e:
        raise NotAWorkflow(f"unreadable: {type(e).__name__}") from e
    if isinstance(data, list) and len(data) == 1 and isinstance(data[0], dict):
        data = data[0]
    if not isinstance(data, dict) or not isinstance(data.get("nodes"), list) or not data["nodes"]:
        raise NotAWorkflow("no non-empty 'nodes' list")
    return data, _sha(raw)


def normalise(data: dict[str, Any]) -> tuple[list[dict], list[tuple[str, str]], str]:
    """-> (nodes[{name,type,params}], edges[(src,dst)], dialect). Edges whose ends are unknown are kept (dangling)."""
    nodes, seen = [], set()
    for i, n in enumerate(data["nodes"]):
        if not isinstance(n, dict):
            raise NotAWorkflow(f"node {i} is not an object")
        name = str(n.get("name") or n.get("id") or f"node{i}")
        if name in seen:
            name = f"{name}#{i}"
        seen.add(name)
        nodes.append({"name": name, "type": str(n.get("type") or "unknown"),
                      "params": n.get("parameters") if isinstance(n.get("parameters"), dict) else {k: v for k, v in n.items() if k not in ("name", "id", "type")}})
    edges: list[tuple[str, str]] = []
    conn = data.get("connections")
    if isinstance(conn, dict):  # n8n: {src: {"main": [[{"node": dst}, ...], ...]}}
        for src, outs in conn.items():
            for lst in (outs or {}).values():
                for branch in lst or []:
                    for link in branch or []:
                        if isinstance(link, dict) and "node" in link:
                            edges.append((src, str(link["node"])))
        return nodes, edges, "n8n"
    for e in data.get("edges") or data.get("links") or []:
        if isinstance(e, dict):
            s, d = e.get("from", e.get("source")), e.get("to", e.get("target"))
        elif isinstance(e, (list, tuple)) and len(e) == 2:
            s, d = e
        else:
            continue
        if s is not None and d is not None:
            edges.append((str(s), str(d)))
    return nodes, edges, "dag"


def _strings(obj: Any, key: str = ""):
    if isinstance(obj, str):
        yield key, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _strings(v, str(k))
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v, key)


def _numbers(obj: Any, key: str = ""):
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        yield key, float(obj)
    elif isinstance(obj, str) and re.fullmatch(r"\d+(?:\.\d+)?", obj.strip()):
        yield key, float(obj)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _numbers(v, str(k))
    elif isinstance(obj, list):
        for v in obj:
            yield from _numbers(v, key)


def hosts(nodes: list[dict]) -> list[dict]:
    c: dict[str, set[str]] = defaultdict(set)
    for n in nodes:
        for _, s in _strings(n["params"]):
            for h in _URL.findall(s):
                c[h.lower().rstrip(".")].add(n["name"])
    return [{"host": h, "nodes": sorted(v)} for h, v in sorted(c.items())]


def code_flags(nodes: list[dict]) -> list[dict]:
    out = []
    for n in nodes:
        fam = family(n["type"])
        blobs = [(k, s) for k, s in _strings(n["params"]) if k.lower() in _CODE_KEYS or fam == "code"]
        danger = sorted({d for _, s in _strings(n["params"]) for d in _DANGEROUS if d in s.lower()})
        if blobs or danger:
            body = "\n".join(s for _, s in blobs)
            out.append({"node": n["name"], "type": n["type"], "code_bytes": len(body.encode()),
                        "code_sha256_prefix": _sha(body.encode())[:12] if body else None, "dangerous_tokens": danger})
    return out


def contradictions(nodes: list[dict]) -> list[dict]:
    out = []
    for n in nodes:
        texts = [s for _, s in _strings(n["params"]) if len(s) >= 20]
        nums = list(_numbers(n["params"]))
        for s in texts:
            m = _ASK.search(s)
            items = [int(x) for x in _NUMBERED.findall(s)]
            if m and len(items) >= 2 and int(m.group(1)) != max(items):
                out.append({"node": n["name"], "kind": "count", "asked": int(m.group(1)), "defined": max(items)})
            r = _RANGE.search(s)
            if r:
                lo, hi = float(r.group(1)), float(r.group(2))
                for k, v in nums:
                    if k.lower() in _DUR_KEYS and not lo <= v <= hi:
                        out.append({"node": n["name"], "kind": "duration", "narrated": [lo, hi], "configured": v})
            if _BAN.search(s) and _MANDATE.search(s):
                out.append({"node": n["name"], "kind": "hands", "detail": "mandate and ban in one instruction"})
        lowkeys = {k.lower(): v for k, v in _flat(n["params"])}
        if lowkeys.get("ignoreaspectratio") in (True, "true"):
            out.append({"node": n["name"], "kind": "aspect", "detail": "resize ignores aspect ratio"})
        w, h = lowkeys.get("width"), lowkeys.get("height")
        decl = next((v for k, v in lowkeys.items() if k in ("aspect_ratio", "aspectratio") and isinstance(v, str)), None)
        if decl and re.fullmatch(r"\d+:\d+", decl) and isinstance(w, (int, float)) and isinstance(h, (int, float)) and h:
            a, b = (int(x) for x in decl.split(":"))
            if b and abs(w / h - a / b) > 0.01 * (a / b):
                out.append({"node": n["name"], "kind": "aspect", "declared": decl, "output": [w, h]})
    return out


def _flat(obj: Any, key: str = ""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _flat(v, str(k))
    elif isinstance(obj, list):
        for v in obj:
            yield from _flat(v, key)
    else:
        yield key, obj


def ai_sources(data: dict[str, Any]) -> set[str]:
    """n8n sub-nodes (tools, models, memory) feed their agent through ai_* connections: sources by design, not orphans."""
    out: set[str] = set()
    conn = data.get("connections")
    if isinstance(conn, dict):
        for src, outs in conn.items():
            if any(str(k).startswith("ai_") for k in (outs or {})):
                out.add(src)
    return out


def structure(nodes: list[dict], edges: list[tuple[str, str]], ai_src: set[str] = frozenset()) -> dict:
    names = {n["name"] for n in nodes}
    fam = {n["name"]: family(n["type"]) for n in nodes}
    dangling = sorted({f"{a}->{b}" for a, b in edges if a not in names or b not in names})
    good = [(a, b) for a, b in edges if a in names and b in names]
    indeg = Counter(b for _, b in good)
    outdeg = Counter(a for a, _ in good)
    orphans = sorted(n for n in names if fam[n] not in ("trigger", "note") and indeg[n] == 0 and n not in ai_src)
    isolated = sorted(n for n in names if fam[n] != "note" and indeg[n] == 0 and outdeg[n] == 0)
    adj: dict[str, list[str]] = defaultdict(list)
    for a, b in good:
        adj[a].append(b)
    state: dict[str, int] = {}
    loops: list[list[str]] = []

    def dfs(u: str, path: list[str]) -> None:
        state[u] = 1
        for v in adj[u]:
            if state.get(v) == 1:
                loops.append(path[path.index(v):] + [v] if v in path else [u, v])
            elif v not in state:
                dfs(v, path + [v])
        state[u] = 2
    sys.setrecursionlimit(max(1000, 4 * len(names)))
    for n in sorted(names):
        if n not in state:
            dfs(n, [n])
    loop_rows = [{"nodes": lp, "has_wait": any(fam.get(x) == "wait" for x in lp)} for lp in loops]
    return {"dangling_edges": dangling, "orphans": orphans, "isolated": isolated, "loops": loop_rows,
            "unbounded_loops": sum(1 for lp in loop_rows if not lp["has_wait"])}


def replaceable(nodes: list[dict]) -> list[dict]:
    out = []
    for n in nodes:
        fam = family(n["type"])
        if fam in ("trigger", "note"):
            continue
        for label, rx, why in _REPLACEABLE:
            if rx.search(n["name"]) or (fam in ("wait",) and label == "poll_wait"):
                out.append({"node": n["name"], "candidate": label, "why": why, "confidence": "name-heuristic: verify"})
                break
    return out


def diff_skeleton(nodes: list[dict]) -> list[dict]:
    by = defaultdict(list)
    for n in nodes:
        by[family(n["type"])].append(n["name"])
    rows = []
    for i, fam in enumerate(f for f in FAMILIES if f in by):
        auto = fam in ("trigger", "note")
        rows.append({"id": f"R{i + 1:02d}", "family": fam, "nodes": sorted(by[fam]),
                     "our_equivalent": "n/a" if auto else "", "class": "BUCKET" if auto else "UNCLASSIFIED",
                     "decision": "intake or documentation only" if auto else "", "acceptance": "", "validation": ""})
    return rows


def analyse(path: str) -> dict:
    data, sha = load(path)
    nodes, edges, dialect = normalise(data)
    fams = Counter(family(n["type"]) for n in nodes)
    rep = {
        "schema": SCHEMA, "source_sha256": sha, "dialect": dialect,
        "rights": "UNKNOWN: report holds names, types, hosts, numbers and hash prefixes only",
        "inventory": {"nodes": len(nodes), "edges": len(edges), "families": dict(fams),
                      "types": dict(Counter(n["type"] for n in nodes)), "node_names": [n["name"] for n in nodes]},
        "triggers": [n["name"] for n in nodes if family(n["type"]) == "trigger"],
        "external_hosts": hosts(nodes),
        "embedded_code": code_flags(nodes),
        "contradictions": contradictions(nodes),
        "structure": structure(nodes, edges, ai_sources(data)),
        "deterministic_replaceable": replaceable(nodes),
        "capability_diff": diff_skeleton(nodes),
    }
    return rep


def validate(diff: dict) -> list[str]:
    """A diff is valid when its rows partition the inventory's nodes exactly and no row is left blank/UNCLASSIFIED."""
    errs = []
    if diff.get("schema") != SCHEMA:
        errs.append("schema mismatch")
    names = diff.get("inventory", {}).get("node_names")
    rows = diff.get("capability_diff")
    if not isinstance(names, list) or not names or not isinstance(rows, list) or not rows:
        return errs + ["inventory or capability_diff missing"]
    seen = Counter(x for r in rows for x in r.get("nodes", []))
    for n in names:
        if seen[n] != 1:
            errs.append(f"node {n!r} appears in {seen[n]} rows (need exactly 1)")
    for x in seen:
        if x not in names:
            errs.append(f"row names a node {x!r} that is not in the inventory")
    if len(names) != diff.get("inventory", {}).get("nodes"):
        errs.append("inventory node count differs from node_names")
    for r in rows:
        for k in ("our_equivalent", "decision", "acceptance", "validation"):
            if not str(r.get(k, "")).strip():
                errs.append(f"row {r.get('id')} has empty {k}")
        if r.get("class") in (None, "", "UNCLASSIFIED"):
            errs.append(f"row {r.get('id')} is UNCLASSIFIED")
    return errs


def to_md(rep: dict) -> str:
    i = rep["inventory"]
    L = [f"# Workflow assimilation ({rep['dialect']})", f"sha256 `{rep['source_sha256']}` | {i['nodes']} nodes, {i['edges']} edges",
         f"families: {i['families']}", f"triggers: {rep['triggers']}", f"rights: {rep['rights']}", "",
         f"## External hosts ({len(rep['external_hosts'])})"]
    L += [f"- {h['host']} <- {', '.join(h['nodes'])}" for h in rep["external_hosts"]] or ["- none"]
    L += ["", f"## Embedded code ({len(rep['embedded_code'])})"]
    L += [f"- {c['node']}: {c['code_bytes']} bytes, dangerous {c['dangerous_tokens']}" for c in rep["embedded_code"]] or ["- none"]
    L += ["", f"## Contradictions ({len(rep['contradictions'])})"]
    L += [f"- {c['node']}: {c['kind']} {({k: v for k, v in c.items() if k not in ('node', 'kind')})}" for c in rep["contradictions"]] or ["- none found"]
    s = rep["structure"]
    L += ["", "## Structure", f"- dangling edges: {s['dangling_edges']}", f"- orphans: {s['orphans']}",
          f"- loops: {len(s['loops'])} ({s['unbounded_loops']} without a wait)"]
    L += ["", f"## Deterministic-replaceable candidates ({len(rep['deterministic_replaceable'])})"]
    L += [f"- {c['node']}: {c['candidate']} ({c['why']})" for c in rep["deterministic_replaceable"]] or ["- none"]
    L += ["", "## Capability diff skeleton", "| id | family | nodes | our equivalent | class | decision |", "|---|---|---|---|---|---|"]
    L += [f"| {r['id']} | {r['family']} | {', '.join(r['nodes'])} | {r['our_equivalent']} | {r['class']} | {r['decision']} |" for r in rep["capability_diff"]]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyse")
    a.add_argument("workflow")
    a.add_argument("--out")
    a.add_argument("--md")
    v = sub.add_parser("validate")
    v.add_argument("diff")
    args = ap.parse_args(argv)
    if args.cmd == "analyse":
        try:
            rep = analyse(args.workflow)
        except NotAWorkflow as e:
            print(f"INCONCLUSIVE: {e}", file=sys.stderr)
            return 2
        text = json.dumps(rep, indent=2, ensure_ascii=False)
        if args.out:
            open(args.out, "w", encoding="utf-8").write(text + "\n")
        else:
            print(text)
        if args.md:
            open(args.md, "w", encoding="utf-8").write(to_md(rep))
        return 0
    try:
        errs = validate(json.load(open(args.diff, encoding="utf-8")))
    except (OSError, ValueError) as e:
        print(f"INCONCLUSIVE: {type(e).__name__}", file=sys.stderr)
        return 2
    for e in errs:
        print("INVALID:", e)
    print("VALID" if not errs else f"{len(errs)} problem(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
