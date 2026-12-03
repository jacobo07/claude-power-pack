"""Candidate provider specs (contract s6) for the generic certifier in certify.py.

Controls come from first-contact measurements recorded in phases/01-reality-scan/EVIDENCE.md. Nothing here is a
verdict: a verdict only exists once `cli certify` has run the probes and saved a dated record.
All traffic goes through modules.usie.http (ledgered, polite). The paid X API makes NO request.
"""
from __future__ import annotations

import json
import urllib.parse
from typing import Callable

from . import http as H
from .certify import Probe, ProbeResult, ProviderSpec

ARCTIC = "https://arctic-shift.photon-reddit.com/api"
Check = Callable[[object], tuple[int, bool]]   # parsed json -> (items, matched)


def probe(provider: str, url: str, check: Check, *, want_json: bool = True, transport=None, purpose: str = "certify",
          not_found_is_empty: bool = False) -> Callable[[], ProbeResult]:
    """Build one control. `check(parsed)` -> (items, matched). For HTML providers pass want_json=False (check gets text)."""
    def run() -> ProbeResult:
        r = H.fetch(url, provider=provider, purpose=purpose, want_json=want_json, transport=transport, retries=0)
        if not_found_is_empty and r.outcome == "NOT_FOUND":   # provider says "no such thing": a valid negative answer
            return ProbeResult("OK", 0, False, r.seconds, f"HTTP {r.status} NOT_FOUND = clean empty", url, r.status)
        if not r.ok:
            return ProbeResult(r.outcome, seconds=r.seconds, detail=r.detail, request=url, status=r.status)
        try:
            res = check(r.json() if want_json else r.text())
            items, matched = res[0], res[1]
            if len(res) > 2 and res[2]:   # check may report a page that answers 200 but says the service is withdrawn/blocked
                return ProbeResult(res[2], items, False, r.seconds, "HTTP 200 body states: " + res[3] if len(res) > 3 else "HTTP 200", url, r.status)
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            return ProbeResult("BAD_PAYLOAD", seconds=r.seconds, detail=f"{type(e).__name__}: {e}", request=url, status=r.status)
        return ProbeResult("OK", items, matched, r.seconds, f"HTTP {r.status}", url, r.status)
    return run


def _data_items(j) -> list:
    d = j.get("data") if isinstance(j, dict) else j
    return d if isinstance(d, list) else []


def _has_id(want: str) -> Check:
    def c(j):
        its = _data_items(j)
        return len(its), any(str(i.get("id")) == want for i in its if isinstance(i, dict))
    return c


def _nonempty(j):
    its = _data_items(j)
    return len(its), bool(its)


def arctic(transport=None) -> ProviderSpec:
    p = "arctic_shift"
    sub = f"{ARCTIC}/posts/search?subreddit=smallbusiness&after=2015-12-01&before=2016-01-01&limit=25"
    sub_neg = f"{ARCTIC}/posts/search?subreddit=usie_no_such_sub_zz9&limit=5"
    ids = f"{ARCTIC}/posts/ids?ids=t3_1ya1a1g"
    ids_neg = f"{ARCTIC}/posts/ids?ids=t3_zzzzzz9"
    tree = f"{ARCTIC}/comments/tree?link_id=1ya1a1g&limit=20"
    tree_neg = f"{ARCTIC}/comments/tree?link_id=zzzzzz9&limit=20"
    return ProviderSpec(
        id=p, name="Arctic Shift API", kind="historical-archive", upstream=["arctic-shift"],
        terms_url="https://github.com/ArthurHeitmann/arctic_shift", license="UNVERIFIED",
        account_required=False, provider_account_or_key=False, cookies_required=False, cost_eur_per_request=0.0,
        declared={"search_subreddit": True, "retrieve_by_id": True, "thread": True, "global_keyword_search": False},
        probes={
            "search_subreddit": Probe(probe(p, sub, _has_id("3yyr4m"), transport=transport),
                                      probe(p, sub_neg, lambda j: (len(_data_items(j)), bool(_data_items(j))), transport=transport)),
            "retrieve_by_id": Probe(probe(p, ids, _has_id("1ya1a1g"), transport=transport),
                                    probe(p, ids_neg, lambda j: (len(_data_items(j)), bool(_data_items(j))), transport=transport)),
            "thread": Probe(probe(p, tree, _nonempty, transport=transport),
                            probe(p, tree_neg, lambda j: (len(_data_items(j)), bool(_data_items(j))), transport=transport)),
        },
        notes="Historical Reddit archive. `query` requires subreddit or author: global keyword search is not offered (measured 2026-12-01).")


def _mcp(pid: str, name: str, repo: str) -> ProviderSpec:
    return ProviderSpec(
        id=pid, name=name, kind="mcp-wrapper", upstream=["arctic-shift"], terms_url=repo, license="UNVERIFIED",
        account_required=False, provider_account_or_key=False, cookies_required=False, cost_eur_per_request=0.0,
        declared={"search_subreddit": True, "retrieve_by_id": True},
        notes="Wrapper over the Arctic Shift API: shares its upstream, so it is not an independent source and adds no "
              "coverage. Not executed in this run (an MCP needs a client session); DECLARED only.")


def fxtwitter(transport=None) -> ProviderSpec:
    p = "fxtwitter"
    base = "https://api.fxtwitter.com"

    def tweet_ok(j):
        t = j.get("tweet") or {}
        return (1 if t else 0), str(t.get("id")) == "20"

    def tweet_neg(j):
        return (1 if j.get("tweet") else 0), bool(j.get("tweet"))
    spec = ProviderSpec(
        id=p, name="FxTwitter / FxEmbed API", kind="resolver", upstream=["x-platform-embed"],
        terms_url="https://github.com/FxEmbed/FxEmbed", license="UNVERIFIED", account_required=False,
        provider_account_or_key=False, cookies_required=False, cost_eur_per_request=0.0,
        declared={"retrieve_by_id": True, "search": False},
        probes={"retrieve_by_id": Probe(probe(p, f"{base}/status/20", tweet_ok, transport=transport),
                                        probe(p, f"{base}/status/99999999999999999999", tweet_neg, transport=transport, not_found_is_empty=True))},
        notes="Retrieves one X post by id. Its /2/search answers 503 'X/Twitter search is unavailable' (provider's own words).")
    return spec


def hn_x_discovery(transport=None) -> ProviderSpec:
    p = "hn_algolia_x_discovery"
    u = "https://hn.algolia.com/api/v1/search_by_date?query=x.com/status&restrictSearchableAttributes=url&tags=story&hitsPerPage=20"
    neg = "https://hn.algolia.com/api/v1/search_by_date?query=usie-no-such-zz9-token&restrictSearchableAttributes=url&tags=story"

    def pos(j):
        hits = j.get("hits", [])
        return len(hits), any("x.com/" in (h.get("url") or "") and "/status/" in (h.get("url") or "") for h in hits)

    def ng(j):
        hits = j.get("hits", [])
        return len(hits), bool(hits)
    return ProviderSpec(
        id=p, name="Hacker News Algolia (X links)", kind="meta-search", upstream=["hn-algolia"],
        terms_url="https://hn.algolia.com/api", license="UNVERIFIED", account_required=False,
        provider_account_or_key=False, cookies_required=False, cost_eur_per_request=0.0,
        declared={"discover_linked_posts": True},
        probes={"discover_linked_posts": Probe(probe(p, u, pos, transport=transport), probe(p, neg, ng, transport=transport))},
        notes="Discovery of X status URLs linked from HN stories only (a biased, narrow sample). Not X search. Pair with fxtwitter retrieval.")


def _html_provider(pid, name, kind, upstream, url, marker, *, obsolete=None, license_="UNVERIFIED", terms="", notes="", transport=None,
                   withdrawn=(), blocked=()):
    def check(t):
        low = t.lower()
        for w in withdrawn:
            if w in low:
                return 1, False, "WITHDRAWN", w
        for b in blocked:
            if b in low:
                return 1, False, "BLOCKED", b
        return (1 if t else 0), marker(low)
    spec = ProviderSpec(
        id=pid, name=name, kind=kind, upstream=upstream, terms_url=terms or url, license=license_,
        account_required=False, provider_account_or_key=False, cookies_required=False, cost_eur_per_request=0.0,
        declared={"search": True},
        probes={"search": Probe(probe(pid, url, check, want_json=False, transport=transport), None)}, notes=notes)
    if obsolete:
        spec.obsolete_evidence["search"] = obsolete
    return spec


def searxng_public(transport=None) -> ProviderSpec:
    p = "searxng_public"
    spec = ProviderSpec(
        id=p, name="Public SearXNG (searx.be json)", kind="meta-search", upstream=["searxng-public-instances"],
        terms_url="https://searx.space/", license="AGPL-3.0 (software)", account_required=False,
        provider_account_or_key=False, cookies_required=False, cost_eur_per_request=0.0,
        declared={"search": True},
        probes={"search": Probe(probe(p, "https://searx.be/search?q=site%3Areddit.com+small+business&format=json",
                                      lambda j: (len(j.get("results", [])), bool(j.get("results"))), transport=transport), None)},
        notes="Public instances block automated JSON (0 of 34 usable on 2026-12-01). Challenges are never bypassed.")
    return spec


def searxng_selfhosted() -> ProviderSpec:
    return ProviderSpec(
        id="searxng_selfhosted", name="Self-hosted SearXNG (usie-searxng)", kind="meta-search",
        upstream=["searxng-engines"], terms_url="https://github.com/searxng/searxng", license="AGPL-3.0",
        account_required=False, provider_account_or_key=False, cookies_required=False, cost_eur_per_request=0.0,
        declared={"search": True},
        pending_authorisation={"search": "docker socket permission denied for this user (measured 2026-12-01); "
                                          "a usie-searxng container cannot be started without Owner action. Not bypassed."},
        notes="Even when running, its upstream engines (Google/Bing/DDG) rate-limit datacentre IPs.")


def paid_x() -> ProviderSpec:
    return ProviderSpec(
        id="x_api_paid", name="X API (paid tiers)", kind="paid-api", upstream=["x-platform"],
        terms_url="https://developer.x.com/en/products/x-api", license="proprietary", account_required=True,
        provider_account_or_key=True, cookies_required=False, cost_eur_per_request=None,
        declared={"search": True, "retrieve_by_id": True},
        pending_authorisation={"search": "BLOCKED:payment-not-authorised (0 EUR external, Owner decision D-0)",
                               "retrieve_by_id": "BLOCKED:payment-not-authorised (0 EUR external, Owner decision D-0)"},
        notes="Never called: no request is made for a paid provider.")


def jina_reddit(transport=None) -> ProviderSpec:
    p = "jina_reader"
    return _html_provider(p, "Jina Reader (r.jina.ai)", "reader", ["jina-reader"],
                          "https://r.jina.ai/https://www.reddit.com/r/smallbusiness/", lambda low: "smallbusiness" in low and "blocked" not in low,
                          terms="https://jina.ai/reader/", notes="Reader for generic pages; Reddit answers 403 through it (2026-12-01).",
                          transport=transport, blocked=("blocked by network security", "target url returned error 403"))


def nitter(transport=None) -> ProviderSpec:
    return _html_provider("nitter_net", "nitter.net", "api", ["nitter-instance-nitter-net"], "https://nitter.net/search?f=tweets&q=small+business",
                          lambda low: "tweet-content" in low or "timeline-item" in low,
                          obsolete="shutdown notice citing X Corp cease and desist (2026-08/09)", license_="AGPL-3.0 (software)",
                          notes="Reevaluated only because the contract asks; evidence says withdrawn.", transport=transport,
                          withdrawn=("is offline", "cease and desist", "shut down", "shutdown"))


def xcancel(transport=None) -> ProviderSpec:
    return _html_provider("xcancel", "xcancel.com", "api", ["nitter-instance-xcancel"], "https://xcancel.com/search?f=tweets&q=small+business",
                          lambda low: "tweet-content" in low or "timeline-item" in low,
                          obsolete="HTTP 451 legal block (2026-12-01)", notes="Reevaluated only because the contract asks.", transport=transport)


def ddg_html(transport=None) -> ProviderSpec:
    q = urllib.parse.quote("site:x.com small business")
    return _html_provider("ddg_html", "DuckDuckGo html (site: discovery)", "meta-search", ["ddg-index"],
                          f"https://html.duckduckgo.com/html/?q={q}", lambda low: "result__a" in low,
                          terms="https://duckduckgo.com/terms", notes="Anti-bot anomaly challenge on 2026-12-01; never bypassed.",
                          transport=transport)


DISCOURSE_CERT_HOST = "meta.discourse.org"   # Discourse's own public forum: the control the whole adapter is certified on


def discourse_shape(j) -> bool:
    """True only for a Discourse answer. Another site's JSON (or an error page) must not pass for 'no results'."""
    return isinstance(j, dict) and ("grouped_search_result" in j or "post_stream" in j)


def discourse(transport=None) -> ProviderSpec:
    """Any forum that runs Discourse, through that forum's own public JSON (idea: Niall Gallacher, AI SEO Rainmakers).

    Many niche communities run on Discourse, and each one answers /search.json and /t/<id>.json without an account.
    Certification runs against meta.discourse.org; at run time the caller names the forum host."""
    p, h = "discourse", f"https://{DISCOURSE_CERT_HOST}"

    def search_pos(j):
        posts = j.get("posts", []) if discourse_shape(j) else []
        return len(posts), discourse_shape(j) and any(x.get("topic_id") and x.get("blurb") for x in posts)

    def search_neg(j):
        posts = j.get("posts", []) if isinstance(j, dict) else []
        return len(posts), bool(posts)

    def topic_pos(j):
        posts = (j.get("post_stream") or {}).get("posts", []) if discourse_shape(j) else []
        return len(posts), str(j.get("id")) == "1" and bool(posts)

    def topic_neg(j):
        posts = (j.get("post_stream") or {}).get("posts", []) if isinstance(j, dict) else []
        return len(posts), bool(posts)
    return ProviderSpec(
        id=p, name="Discourse forums (public JSON)", kind="forum-api", upstream=["discourse-forum-self-hosted"],
        terms_url="https://github.com/discourse/discourse", license="GPL-2.0 (software)", account_required=False,
        provider_account_or_key=False, cookies_required=False, cost_eur_per_request=0.0,
        declared={"forum_search": True, "forum_thread": True},
        probes={"forum_search": Probe(probe(p, f"{h}/search.json?q=invoice%20plugin", search_pos, transport=transport),
                                      probe(p, f"{h}/search.json?q=usienosuchzz9token", search_neg, transport=transport)),
                "forum_thread": Probe(probe(p, f"{h}/t/1.json", topic_pos, transport=transport),
                                      probe(p, f"{h}/t/999999999.json", topic_neg, transport=transport, not_found_is_empty=True))},
        notes="Discourse only (not phpBB, XenForo or vBulletin, which have no public JSON). Each forum is its own host and "
              "its own rate limit; a private or login-only forum answers 403/404 and is reported, never bypassed.")


def repo_only(pid: str, name: str, kind: str, repo: str, upstream: list[str], declared: dict, notes: str) -> ProviderSpec:
    return ProviderSpec(
        id=pid, name=name, kind=kind, upstream=upstream, terms_url=repo, license="UNVERIFIED", account_required=None,
        provider_account_or_key=None, cookies_required=None, cost_eur_per_request=None, declared=declared, notes=notes)


def registry(transport=None) -> dict[str, ProviderSpec]:
    specs = [
        arctic(transport),
        _mcp("arctic_shift_mcp_brayanguinand", "arctic-shift-mcp (brayanguinand)", "https://github.com/brayanguinand/arctic-shift-mcp"),
        _mcp("arctic_shift_mcp_second", "second Arctic Shift MCP (unidentified in the contract)", "https://github.com/ArthurHeitmann/arctic_shift"),
        fxtwitter(transport), hn_x_discovery(transport),
        repo_only("fxtwitter_skill", "fxtwitter-skill", "api-wrapper", "https://github.com/mokouliszt/fxtwitter-skill",
                  ["x-platform-embed"], {"retrieve_by_id": True}, "Agent skill wrapping FxTwitter: same upstream as fxtwitter; not independent."),
        repo_only("xview_readonly", "xview-readonly", "api", "https://github.com/EdgeOfAssembly/xview-readonly",
                  ["x-platform"], {"retrieve_by_id": True}, "Repo-level review only unless a no-account path is shown."),
        repo_only("weir_mcp", "Weir MCP", "mcp-wrapper", "https://github.com/tarun-khatri/weir-mcp", ["unknown"],
                  {"search": True}, "Repo-level review only: upstream not yet established."),
        searxng_public(transport), searxng_selfhosted(), ddg_html(transport), jina_reddit(transport), nitter(transport),
        xcancel(transport), paid_x(), discourse(transport),
    ]
    return {s.id: s for s in specs}


def repo_of(url: str) -> str | None:
    p = urllib.parse.urlsplit(url)
    if p.netloc != "github.com":
        return None
    parts = [x for x in p.path.split("/") if x]
    return "/".join(parts[:2]) if len(parts) >= 2 else None


def repo_meta(spec: ProviderSpec, transport=None) -> dict:
    """Licence, activity and archived flag from the GitHub API for the provider's repo (dated evidence, not assumed)."""
    repo = repo_of(spec.terms_url)
    if not repo:
        return {"repo": None, "note": "terms_url is not a GitHub repo; licence/terms not machine-verified"}
    r = H.fetch(f"https://api.github.com/repos/{repo}", provider="github_meta", purpose="licence/activity", transport=transport, retries=0)
    if not r.ok:
        return {"repo": repo, "outcome": r.outcome, "detail": r.detail}
    j = r.json()
    return {"repo": repo, "outcome": "OK", "license": (j.get("license") or {}).get("spdx_id") or "NONE-DECLARED",
            "pushed_at": j.get("pushed_at"), "archived": j.get("archived"), "stars": j.get("stargazers_count")}


__all__ = ["registry", "repo_meta", "json"]
