"""USIE router (contract s8, s10): one entry per operation, provider selection over certified state.

Operations are separate on purpose:
  discover / search / community / historical   network, return CANDIDATES (id, url, snippet); never write the evidence store
  retrieve / thread                            network, return full records and WRITE them to the store (provenance kept)
  enrich                                       store only, ZERO requests; may only add a flagged, cited inference
Selection reads certified state (certify.effective_state): only VERIFIED is used, DEGRADED only when the caller allows it,
everything else is listed in the plan with the reason it was left out. Failure handling is bounded and explicit:
at most `max_providers` providers per call, at most `retries`+1 requests each, one pass, no recursion; a fallback must come
from an independent upstream and is recorded as such on every record. Nothing is silent: the result carries `status`,
`degraded`, `reason` and the full `attempts` list. Requests and EUR cost go to the ledger (router_ledger.jsonl).
"""
from __future__ import annotations

import datetime as dt
import json
import re
import time
import urllib.parse
from dataclasses import dataclass, field
from html.parser import HTMLParser

from . import certify as C
from . import evidence as E
from . import http as H
from . import providers as P
from .store import Store

OK, DEGRADED, UNAVAILABLE, REFUSED, BUDGET = "OK", "DEGRADED", "UNAVAILABLE", "REFUSED", "BUDGET"
FAILOVER = {"TRANSPORT", "UNAVAILABLE", "RATE_LIMITED", "BLOCKED", "CHALLENGE", "BAD_PAYLOAD", "BUDGET"}
READ_OPS = ("discover", "search", "community", "historical", "forum")     # candidates only
WRITE_OPS = ("retrieve", "thread", "forum_thread")                        # full records into the store
OPS = READ_OPS + WRITE_OPS + ("enrich",)
CAPABILITY = {"discover": "discover_linked_posts", "search": "global_keyword_search", "community": "search_subreddit",
              "historical": "search_subreddit", "retrieve": "retrieve_by_id", "thread": "thread",
              "forum": "forum_search", "forum_thread": "forum_thread"}
# A forum host the caller names: a public DNS name only. No scheme, port, path, credentials, IP literal or local name.
_HOST = re.compile(r"^(?=.{4,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")
_LOCAL_SUFFIX = (".local", ".localhost", ".internal", ".lan", ".home", ".test", ".invalid")


@dataclass
class Budget:
    per_provider_24h: int = 200        # request budget per provider per 24h (enforced inside http.fetch)
    max_providers: int = 2             # primary + at most one independent fallback
    retries: int = 1                   # extra requests per provider on transport-class failure
    max_eur: float = 0.0               # spend ceiling for one call; paid providers need > 0 AND a known price

    @property
    def max_requests(self) -> int:
        return self.max_providers * (self.retries + 1)


@dataclass
class Plan:
    op: str
    capability: str
    platform: str | None
    chosen: list = field(default_factory=list)      # [(provider_id, state)]
    rejected: list = field(default_factory=list)    # [{provider, state, why}]


# ---- provider adapters: how a certified capability is called and parsed ----------------------------------------------
def _arctic_url(op: str, a: dict) -> str:
    base = P.ARCTIC
    if op in ("community", "historical"):
        q = {"subreddit": a["subreddit"], "limit": str(a.get("limit", 25))}
        for k in ("query", "after", "before"):
            if a.get(k):
                q[k] = a[k]
        return f"{base}/posts/search?{urllib.parse.urlencode(q)}"
    if op == "retrieve":
        return f"{base}/posts/ids?ids=t3_{a['native_id']}"
    return f"{base}/comments/tree?link_id={a['native_id']}&limit={a.get('limit', 50)}"


def _walk(nodes, out):
    for n in nodes if isinstance(nodes, list) else []:
        if not isinstance(n, dict):
            continue
        d = n.get("data") if isinstance(n.get("data"), dict) else n
        out.append(d)
        ch = d.get("children") or d.get("replies")
        if isinstance(ch, dict):
            ch = ch.get("data", {}).get("children") if isinstance(ch.get("data"), dict) else None
        _walk(ch, out)


def _arctic_parse(op: str, j, a: dict, provider: str, query: str) -> list[dict]:
    data = j.get("data") if isinstance(j, dict) else j
    items: list = []
    _walk(data, items) if op == "thread" else items.extend(i for i in (data or []) if isinstance(i, dict))
    out = []
    for i in items:
        if not isinstance(i.get("id"), str) or not i["id"]:
            continue   # partial result: an item with no usable identity is dropped, never invented
        is_comment = op == "thread" and "body" in i
        kind, text = ("comment", i.get("body")) if is_comment else ("post", i.get("selftext"))
        sub = i.get("subreddit") or a.get("subreddit") or ""
        out.append(dict(platform="reddit", kind=kind, native_id=i["id"], author=i.get("author"), title=i.get("title"), text=text,
                        created_utc=i.get("created_utc"), url=f"https://www.reddit.com{i['permalink']}" if i.get("permalink")
                        else f"https://www.reddit.com/r/{sub}/comments/{i.get('link_id', i['id']).replace('t3_', '')}/",
                        metrics={k: i[k] for k in ("score", "num_comments") if k in i},
                        parent_id=i.get("parent_id"), root_id=(i.get("link_id") or "").replace("t3_", "") or None, raw=i))
    return out


def _fx_url(op: str, a: dict) -> str:
    return f"https://api.fxtwitter.com/status/{a['native_id']}"


def _fx_parse(op, j, a, provider, query):
    t = (j or {}).get("tweet") or {}
    if not t:
        return []
    au = t.get("author") or {}
    return [dict(platform="x", kind="post", native_id=t.get("id", a["native_id"]), author=au.get("screen_name"), title=None,
                 text=t.get("text"), created_utc=t.get("created_timestamp"), url=t.get("url") or f"https://x.com/i/status/{a['native_id']}",
                 metrics={k: t[k] for k in ("likes", "retweets", "replies", "views") if k in t}, lang=t.get("lang"), raw=t)]


def _hn_url(op: str, a: dict) -> str:
    q = urllib.parse.urlencode({"query": a.get("query") or "x.com/status", "restrictSearchableAttributes": "url", "tags": "story",
                                "hitsPerPage": str(a.get("limit", 20))})
    return f"https://hn.algolia.com/api/v1/search_by_date?{q}"


def _hn_parse(op, j, a, provider, query):
    out = []
    for h in (j or {}).get("hits", []):
        u = h.get("url") or ""
        if "/status/" in u and ("x.com/" in u or "twitter.com/" in u):
            out.append(dict(platform="x", kind="post", native_id=u.rstrip("/").rsplit("/status/", 1)[1].split("?")[0].split("/")[0],
                            author=None, title=h.get("title"), text=None, created_utc=h.get("created_at_i"), url=u,
                            metrics={"points": h.get("points", 0)}, raw=h,
                            limitations=["discovered via a Hacker News story link: a narrow, biased sample, not X search"]))
    return out


class _Text(HTMLParser):
    """Discourse sends each post as rendered HTML ('cooked'): keep the words, drop tags, scripts and styles."""
    def __init__(self):
        super().__init__()
        self.parts, self._skip = [], 0

    def handle_starttag(self, tag, attrs):
        self._skip += tag in ("script", "style")
        if tag in ("p", "br", "li", "blockquote", "pre", "h1", "h2", "h3", "h4"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        self._skip -= tag in ("script", "style") and self._skip > 0

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def html_text(cooked: str | None) -> str:
    p = _Text()
    p.feed(cooked or "")
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n\n", "".join(p.parts))).strip()


def _epoch(iso: str | None) -> float | None:
    try:
        return dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00")).timestamp() if iso else None
    except ValueError:
        return None


def _dc_url(op: str, a: dict) -> str:
    host = a["forum"].lower()
    if op == "forum":
        return f"https://{host}/search.json?{urllib.parse.urlencode({'q': a['query']})}"
    return f"https://{host}/t/{int(a['native_id'])}.json"


def _dc_parse(op, j, a, provider, query):
    if not P.discourse_shape(j):
        raise ValueError(f"{a['forum']} did not answer like a Discourse forum (no search or topic payload)")
    host = a["forum"].lower()
    if op == "forum":
        titles = {t.get("id"): t for t in j.get("topics", []) if isinstance(t, dict)}
        out = []
        for x in j.get("posts", []):
            if not isinstance(x, dict) or not x.get("id") or not x.get("topic_id"):
                continue
            t = titles.get(x["topic_id"], {})
            out.append(dict(platform="forum", kind="post", native_id=f"{host}/p/{x['id']}", author=x.get("username"),
                            title=t.get("title"), text=x.get("blurb"), created_utc=_epoch(x.get("created_at")),
                            url=f"https://{host}/t/{t.get('slug') or 'topic'}/{x['topic_id']}/{x.get('post_number', 1)}",
                            metrics={k: x[k] for k in ("like_count", "post_number") if k in x}, raw=x,
                            limitations=["Discourse search blurb: a snippet of the post, not the whole post; read the thread for context"]))
        return out
    posts = (j.get("post_stream") or {}).get("posts", [])
    total = len((j.get("post_stream") or {}).get("stream", [])) or len(posts)
    tid = j.get("id")
    lim = [f"first {len(posts)} of {total} posts: the forum sends the rest in later pages, not fetched"] if total > len(posts) else []
    out = []
    for x in posts:
        if not isinstance(x, dict) or not x.get("id"):
            continue
        first = x.get("post_number") == 1
        out.append(dict(platform="forum", kind="post" if first else "comment", native_id=f"{host}/p/{x['id']}",
                        author=x.get("username"), title=j.get("title") if first else None, text=html_text(x.get("cooked")),
                        created_utc=_epoch(x.get("created_at")), url=f"https://{host}/t/{j.get('slug') or 'topic'}/{tid}/{x.get('post_number', 1)}",
                        metrics={k: x[k] for k in ("like_count", "reply_count", "post_number") if k in x},
                        parent_id=f"{host}/t/{tid}#{x['reply_to_post_number']}" if x.get("reply_to_post_number") else None,
                        root_id=f"{host}/t/{tid}", raw=x, limitations=list(lim)))
    return out


ADAPTERS = {  # (provider, capability) -> (platform, url builder, parser)
    ("discourse", "forum_search"): ("forum", _dc_url, _dc_parse),
    ("discourse", "forum_thread"): ("forum", _dc_url, _dc_parse),
    ("arctic_shift", "search_subreddit"): ("reddit", _arctic_url, _arctic_parse),
    ("arctic_shift", "retrieve_by_id"): ("reddit", _arctic_url, _arctic_parse),
    ("arctic_shift", "thread"): ("reddit", _arctic_url, _arctic_parse),
    ("fxtwitter", "retrieve_by_id"): ("x", _fx_url, _fx_parse),
    ("hn_algolia_x_discovery", "discover_linked_posts"): ("x", _hn_url, _hn_parse),
}


# ---- selection -------------------------------------------------------------------------------------------------------
def certified_states() -> dict:
    return {pid: {cap: C.effective_state(C.load(pid), cap) for cap in (C.load(pid) or {}).get("capabilities", {})} for pid in P.registry()}


def select(op: str, platform: str | None = None, *, states: dict | None = None, specs: dict | None = None,
           exclude: set | None = None, allow_degraded: bool = False, budget: Budget | None = None) -> Plan:
    """Pure function of certified state: which providers may serve `op`, in order, and why the others may not."""
    cap = CAPABILITY[op]
    states = certified_states() if states is None else states
    specs = specs if specs is not None else P.registry()
    budget = budget or Budget()
    plan = Plan(op, cap, platform)
    ranked = []
    for pid, spec in sorted(specs.items()):
        st, why = states.get(pid, {}).get(cap, (C.UNKNOWN, "no certification record for this capability"))
        if (pid, cap) not in ADAPTERS:
            if st in C.USABLE or cap in spec.declared:
                plan.rejected.append({"provider": pid, "state": st, "why": "no adapter: certified or declared but the router cannot call it"})
            continue
        plat = ADAPTERS[(pid, cap)][0]
        if platform and plat != platform:
            plan.rejected.append({"provider": pid, "state": st, "why": f"serves {plat}, asked {platform}"})
        elif exclude and pid in exclude:
            plan.rejected.append({"provider": pid, "state": st, "why": "excluded by caller (failed earlier in this call)"})
        elif st not in C.USABLE and not (allow_degraded and st == C.DEGRADED):
            plan.rejected.append({"provider": pid, "state": st, "why": f"not certified usable: {why[:100]}"})
        elif spec.cost_eur_per_request is None:
            plan.rejected.append({"provider": pid, "state": st, "why": "price unknown: unknown is never treated as free"})
        elif spec.cost_eur_per_request > 0 and budget.max_eur < spec.cost_eur_per_request:
            plan.rejected.append({"provider": pid, "state": st, "why": f"costs {spec.cost_eur_per_request} EUR/request, ceiling {budget.max_eur}"})
        else:
            ranked.append((0 if st == C.VERIFIED else 1, spec.cost_eur_per_request, pid, st, spec))
    ranked.sort(key=lambda r: r[:3])
    used_upstreams: list = []
    for _, _, pid, st, spec in ranked:
        if len(plan.chosen) >= budget.max_providers:
            plan.rejected.append({"provider": pid, "state": st, "why": "max_providers reached"})
        elif plan.chosen and set(spec.upstream) & set(used_upstreams):
            plan.rejected.append({"provider": pid, "state": st, "why": "shares an upstream with a chosen provider: not an independent fallback"})
        else:
            plan.chosen.append((pid, st))
            used_upstreams += spec.upstream
    return plan


# ---- ledger ----------------------------------------------------------------------------------------------------------
def _router_ledger(rec: dict) -> None:
    try:
        with open(H.data_dir() / "router_ledger.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
    except OSError:
        pass


def ledger_summary(since_ts: float = 0.0) -> dict:
    p = H.data_dir() / "router_ledger.jsonl"
    tot = {"calls": 0, "requests": 0, "cost_eur": 0.0, "by_provider": {}, "by_status": {}}
    if p.is_file():
        for line in p.read_text(errors="replace").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("ts", 0) < since_ts:
                continue
            tot["calls"] += 1
            tot["requests"] += r.get("requests", 0)
            tot["cost_eur"] = round(tot["cost_eur"] + r.get("cost_eur", 0.0), 6)
            bp = tot["by_provider"].setdefault(r.get("provider") or "-", {"requests": 0, "cost_eur": 0.0})
            bp["requests"] += r.get("requests", 0)
            bp["cost_eur"] = round(bp["cost_eur"] + r.get("cost_eur", 0.0), 6)
            tot["by_status"][r.get("status")] = tot["by_status"].get(r.get("status"), 0) + 1
    return tot


# ---- execution -------------------------------------------------------------------------------------------------------
def _result(op, status, reason, attempts, plan, **kw) -> dict:
    return {"op": op, "status": status, "degraded": status != OK, "reason": reason, "attempts": attempts,
            "requests": sum(a.get("requests", 0) for a in attempts), "cost_eur": round(sum(a.get("cost_eur", 0.0) for a in attempts), 6),
            "plan": {"chosen": plan.chosen, "rejected": plan.rejected, "capability": plan.capability}, **kw}


def _validate(op: str, a: dict, platform: str | None = None) -> str | None:
    need = {"community": ("subreddit",), "historical": ("subreddit", "after", "before"), "retrieve": ("native_id",),
            "thread": ("native_id",), "search": ("query",), "forum": ("forum", "query"),
            "forum_thread": ("forum", "native_id")}.get(op, ())
    miss = [k for k in need if not a.get(k)]
    if not miss and op in ("forum", "forum_thread"):
        host = str(a["forum"]).strip().lower()
        if not _HOST.match(host) or host.endswith(_LOCAL_SUFFIX):
            return f"forum must be a public host name such as {P.DISCOURSE_CERT_HOST} (no scheme, port, path, IP or local name); got {a['forum']!r}"
        if op == "forum_thread" and not str(a["native_id"]).isdigit():
            return f"forum_thread needs the numeric topic id from the forum URL (/t/slug/<id>); got {a['native_id']!r}"
    if not miss and op == "retrieve" and not platform:
        return "ambiguous identity: a bare id names no platform (pass platform or a platform:kind:id evidence id)"
    return f"missing {miss} for {op}" if miss else None


def run(op: str, args: dict, *, platform: str | None = None, store: Store | None = None, states: dict | None = None,
        specs: dict | None = None, transport=None, budget: Budget | None = None, allow_degraded: bool = False,
        min_interval: float = H.DEFAULT_MIN_INTERVAL, investigation: str | None = None, use_cache: bool = True) -> dict:
    if op == "enrich":
        return enrich(args.get("ids", []), store=store, investigation=investigation)
    if op not in CAPABILITY:
        return {"op": op, "status": REFUSED, "degraded": True, "reason": f"unknown operation {op!r}; known: {sorted(OPS)}", "attempts": []}
    budget = budget or Budget()
    specs = specs if specs is not None else P.registry()
    bad = _validate(op, args, platform)
    plan = select(op, platform, states=states, specs=specs, allow_degraded=allow_degraded, budget=budget)
    if bad:
        return _result(op, REFUSED, bad, [], plan)
    q = args.get("query", "") or args.get("subreddit", "") or args.get("native_id", "")
    own_store = store is None and op in WRITE_OPS
    store = Store() if own_store else store
    attempts: list = []
    failed: set = set()
    try:
        while True:
            if not plan.chosen:
                why = "no certified provider can serve this operation" + ("" if not attempts else f" after {len(attempts)} failed attempt(s)")
                return _result(op, UNAVAILABLE, why, attempts, plan)
            pid, st = plan.chosen[0]
            spec, cap = specs[pid], plan.capability
            _, build, parse = ADAPTERS[(pid, cap)]
            ckey = json.dumps({k: args.get(k) for k in sorted(args)}, sort_keys=True)
            if use_cache and store is not None and op in WRITE_OPS:
                hit = store.reusable(pid, op, ckey)
                if hit is not None:
                    attempts.append({"provider": pid, "outcome": "CACHE", "requests": 0, "cost_eur": 0.0, "state": st})
                    _router_ledger({"ts": time.time(), "op": op, "provider": pid, "requests": 0, "cost_eur": 0.0, "status": "CACHE"})
                    return _result(op, OK, "served from cache: no request made", attempts, plan, evidence_ids=hit, cached=True)
            t0 = time.time()
            r = H.fetch(build(op, args), provider=pid, purpose=f"router:{op}", transport=transport, retries=budget.retries,
                        min_interval=min_interval, budget=budget.per_provider_24h)
            nreq = r.attempts if r.outcome != "BUDGET" else 0
            att = {"provider": pid, "outcome": r.outcome, "requests": nreq, "state": st, "detail": r.detail[:120],
                   "cost_eur": round(nreq * (spec.cost_eur_per_request or 0.0), 6), "seconds": round(time.time() - t0, 3)}
            attempts.append(att)
            _router_ledger({"ts": time.time(), "op": op, "provider": pid, "requests": nreq, "cost_eur": att["cost_eur"], "status": r.outcome})
            items = []
            if r.ok:
                try:
                    items = parse(op, r.json(), args, pid, q)
                except (ValueError, KeyError, TypeError, AttributeError) as e:
                    att["outcome"], att["detail"] = "BAD_PAYLOAD", f"{type(e).__name__}: {e}"[:120]
            elif r.outcome == "NOT_FOUND" and op in ("forum", "forum_thread"):
                # A forum host is the caller's guess: 404 can mean no such topic, a private forum, or not Discourse at all.
                return _result(op, UNAVAILABLE, f"{args['forum']} answered 404: no such topic, a private forum, or not a Discourse "
                                                "forum; this does not say nobody wrote about it", attempts, plan)
            elif r.outcome == "NOT_FOUND":
                return _result(op, OK, "provider answered: no such item (a valid empty answer, not a failure)", attempts, plan, evidence_ids=[], candidates=[])
            if att["outcome"] == "OK":
                fb = [a["provider"] for a in attempts[:-1]]
                note = [f"served by fallback after {fb} failed: {[a['outcome'] for a in attempts[:-1]]}"] if fb else []
                status, reason = (DEGRADED, f"{pid} is in state {st}, not VERIFIED") if st != C.VERIFIED else (OK, "served by " + pid)
                if fb:
                    status, reason = DEGRADED, f"primary failed ({fb}); {reason}"
                return _finish(op, items, pid, q, store, investigation, attempts, plan, status, reason, note, ckey, args)
            if att["outcome"] not in FAILOVER or len(attempts) >= budget.max_providers:
                return _result(op, UNAVAILABLE, f"{pid} failed with {att['outcome']}; no further provider within the bound", attempts, plan)
            failed.add(pid)
            plan = select(op, platform, states=states, specs=specs, exclude=failed, allow_degraded=allow_degraded, budget=budget)
            plan.chosen = [c for c in plan.chosen if c[0] not in failed][: budget.max_providers - len(attempts)]
    finally:
        if own_store and store is not None:
            store.close()


def _off_target(op: str, items: list, args: dict) -> tuple[list, int]:
    """Semantic check: a valid-looking answer that is about something else is not evidence for this request."""
    keep, bad = [], 0
    for it in items:
        sub = (it.get("raw") or {}).get("subreddit") if isinstance(it.get("raw"), dict) else None
        if op in ("community", "historical") and sub and args.get("subreddit") and str(sub).lower() != str(args["subreddit"]).lower():
            bad += 1
        elif op == "retrieve" and args.get("native_id") and E.canonical_id(it["platform"], it["kind"], it["native_id"]) != E.canonical_id(it["platform"], it["kind"], str(args["native_id"])):
            bad += 1
        else:
            keep.append(it)
    return keep, bad


def _finish(op, items, pid, q, store, investigation, attempts, plan, status, reason, note, ckey, args=None) -> dict:
    items, off = _off_target(op, items, args or {})
    if off:
        status, reason = DEGRADED, f"{reason}; {off} off-target item(s) excluded (answer did not match the request)"
        note = note + [f"{off} off-target item(s) from {pid} excluded"]
        if not items:
            return _result(op, UNAVAILABLE, f"{pid} answered with {off} item(s), none matching the request: not used as evidence", attempts, plan)
    if op in READ_OPS:
        cands = []
        for it in items:
            snippet, _ = E.redact((it.get("title") or it.get("text") or "")[:240])
            cands.append({"evidence_id": E.canonical_id(it["platform"], it["kind"], it["native_id"]), "url": it["url"], "provider": pid,
                          "snippet": snippet, "created_utc": it.get("created_utc"), "limitations": it.get("limitations", []),
                          "author_hash": E.author_hash(it["platform"], it.get("author")), "traceable": bool(it.get("raw")) and bool(it.get("url"))})
        return _result(op, status, reason, attempts, plan, candidates=cands)
    ids, new = [], 0
    for it in items:
        rec = E.make(provider=pid, method=op, query=q, limitations=list(it.pop("limitations", [])) + note, **it)
        out = store.put(rec, investigation=investigation)
        ids.append(out["evidence_id"])
        new += out["new"]
    if ids:
        store.remember_query(pid, op, ckey, ids)
    return _result(op, status, reason, attempts, plan, evidence_ids=ids, new=new)


def enrich(ids: list[str], *, store: Store | None, investigation: str | None = None) -> dict:
    """Store-only. Zero requests. Reports what the stored evidence says about itself; never fetches, never edits observations."""
    own = store is None
    store = store or Store()
    try:
        rows, missing = [], []
        for i in ids:
            r = store.get(i)
            if r is None:
                missing.append(i)
                continue
            rows.append({"evidence_id": i, "platform": r["platform"], "kind": r["kind"], "providers": sorted({p["provider"] for p in store.provenance(i)}),
                         "sightings": len(store.provenance(i)), "injection_suspect": bool(r["flags"]["injection_suspect"]),
                         "redactions": r["flags"]["redactions"], "stale": r["_store"]["stale"], "tombstone": r["_store"]["tombstone"],
                         "epistemic": r["epistemic"]})
        status = OK if rows and not missing else (DEGRADED if rows else UNAVAILABLE)
        return {"op": "enrich", "status": status, "degraded": status != OK, "requests": 0, "cost_eur": 0.0, "attempts": [],
                "reason": "store only" + (f"; not in store: {missing}" if missing else ""), "enriched": rows, "missing": missing}
    finally:
        if own:
            store.close()
