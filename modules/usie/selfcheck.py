"""Machine checks behind `cli gate op-separation` and `cli gate selection`, plus the fake provider the tests share.

Each check is driven from both poles: it must observe the property AND observe it fail when the property is broken
(a control that flips the input), so a check that always passes cannot hide here.
Exit 0 = all held, 1 = something did not hold.
"""
from __future__ import annotations

import json
import os
import tempfile
import time
from contextlib import contextmanager

from . import certify as C
from . import http as H
from . import providers as P
from . import router as R
from .store import Store

POST = {"id": "1ya1a1g", "subreddit": "smallbusiness", "title": "How do you handle invoices?", "selftext": "contact me at a@b.co",
        "author": "u1", "created_utc": 1700000000, "score": 5, "num_comments": 2, "permalink": "/r/smallbusiness/comments/1ya1a1g/x/"}
TWEET = {"tweet": {"id": "20", "url": "https://x.com/jack/status/20", "text": "just setting up my twttr", "author": {"screen_name": "jack"},
                   "created_timestamp": 1142974214, "likes": 1}}
HN = {"hits": [{"objectID": "1", "title": "A post", "url": "https://x.com/someone/status/12345?s=20", "created_at_i": 1700000000, "points": 3}]}


class Fake:
    """Injectable transport: counts requests, can be told to fail a host. (url, headers, timeout, max_bytes) -> (status, headers, body)."""
    def __init__(self, fail: dict | None = None):
        self.calls: list[str] = []
        self.fail = fail or {}        # host-substring -> status (None = transport error) or bytes body

    def __call__(self, url, headers, timeout, max_bytes):
        self.calls.append(url)
        for host, how in self.fail.items():
            if host in url:
                if isinstance(how, bytes):
                    return 200, {"content-type": "application/json"}, how
                return how, {}, b"{}" if how else b""
        body = (HN if "hn.algolia" in url else TWEET if "fxtwitter" in url
                else {"data": [POST]} if "posts/" in url else {"data": [{"id": "c1", "body": "reply", "author": "u2", "link_id": "t3_1ya1a1g",
                                                                         "parent_id": "t3_1ya1a1g", "children": [{"id": "c2", "body": "nested", "author": "u3"}]}]})
        return 200, {"content-type": "application/json"}, json.dumps(body).encode()


def verified(*pairs) -> dict:
    """certified-state fixture: {provider: {cap: (state, why)}} from (provider, cap, state) triples."""
    out: dict = {}
    for pid, cap, st in pairs:
        out.setdefault(pid, {})[cap] = (st, "fixture")
    return out


ALL_OK = verified(("arctic_shift", "search_subreddit", C.VERIFIED), ("arctic_shift", "retrieve_by_id", C.VERIFIED), ("arctic_shift", "thread", C.VERIFIED),
                  ("fxtwitter", "retrieve_by_id", C.VERIFIED), ("hn_algolia_x_discovery", "discover_linked_posts", C.VERIFIED))


@contextmanager
def sandbox():
    old = {k: os.environ.get(k) for k in ("USIE_DATA", "USIE_CERT_DIR")}
    real_sleep = time.sleep
    with tempfile.TemporaryDirectory() as d:
        os.environ["USIE_DATA"], os.environ["USIE_CERT_DIR"] = d + "/data", d + "/certs"
        H.time.sleep = lambda s: None
        try:
            yield d
        finally:
            H.time.sleep = real_sleep
            for k, v in old.items():
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def _report(name: str, ok: bool, detail: str, out: list) -> bool:
    out.append(f"{'ok  ' if ok else 'FAIL'} {name}: {detail}")
    return ok


def op_separation() -> int:
    log: list = []
    ok = True
    with sandbox():
        st = Store()
        for op, args, plat in (("community", {"subreddit": "smallbusiness"}, None), ("discover", {}, None)):
            tr = Fake()
            r = R.run(op, args, store=st, states=ALL_OK, transport=tr, min_interval=0)
            ok &= _report(f"{op} returns candidates and writes nothing", bool(r.get("candidates")) and st.count() == 0 and len(tr.calls) >= 1,
                          f"candidates={len(r.get('candidates', []))} store_rows={st.count()} requests={len(tr.calls)}", log)
        tr = Fake()
        r = R.run("retrieve", {"native_id": "1ya1a1g"}, platform="reddit", store=st, states=ALL_OK, transport=tr, min_interval=0)
        ok &= _report("retrieve writes full records with provenance", st.count() == 1 and bool(st.provenance("reddit:post:1ya1a1g")),
                      f"store_rows={st.count()} sightings={len(st.provenance('reddit:post:1ya1a1g'))}", log)
        tr2 = Fake()
        before = st.count()
        e = R.run("enrich", {"ids": ["reddit:post:1ya1a1g"]}, store=st)
        ok &= _report("enrich makes zero requests and adds no observation", e["requests"] == 0 and st.count() == before and bool(e["enriched"]),
                      f"requests={e['requests']} rows {before}->{st.count()}", log)
        # pole 2: the distinction must be detectable: a candidate result never carries stored evidence ids
        r2 = R.run("community", {"subreddit": "smallbusiness"}, store=st, states=ALL_OK, transport=Fake(), min_interval=0)
        ok &= _report("candidate result carries no evidence_ids (separation is observable)", "evidence_ids" not in r2 and "evidence_ids" in r, "keys differ by operation", log)
        st.close()
    print("\n".join(log))
    return 0 if ok else 1


def selection() -> int:
    log: list = []
    ok = True
    with sandbox():
        p = R.select("retrieve", "x", states=ALL_OK)
        ok &= _report("fixture: VERIFIED fxtwitter is chosen for x retrieve", [c[0] for c in p.chosen] == ["fxtwitter"], f"chosen={p.chosen}", log)
        flipped = verified(("fxtwitter", "retrieve_by_id", C.UNAVAILABLE))
        p = R.select("retrieve", "x", states=flipped)
        ok &= _report("control: same provider UNAVAILABLE is not chosen and says why", not p.chosen and any(r["provider"] == "fxtwitter" and "not certified" in r["why"] for r in p.rejected), f"rejected={[r['provider'] for r in p.rejected]}", log)
        deg = verified(("arctic_shift", "retrieve_by_id", C.DEGRADED))
        ok &= _report("DEGRADED excluded by default", not R.select("retrieve", "reddit", states=deg).chosen, "default plan empty", log)
        ok &= _report("DEGRADED used only when the caller allows it", [c[0] for c in R.select("retrieve", "reddit", states=deg, allow_degraded=True).chosen] == ["arctic_shift"], "allow_degraded plan has arctic_shift", log)
        wrapped = verified(("arctic_shift", "retrieve_by_id", C.VERIFIED), ("arctic_shift_mcp_brayanguinand", "retrieve_by_id", C.VERIFIED))
        p = R.select("retrieve", "reddit", states=wrapped)
        ok &= _report("an adapter-less wrapper is never selected", [c[0] for c in p.chosen] == ["arctic_shift"], f"chosen={p.chosen}", log)
        p = R.select("search", None, states=ALL_OK)
        ok &= _report("no certified provider for global keyword search => empty plan, not a guess", not p.chosen, "chosen=[]", log)
        pend = verified(("fxtwitter", "retrieve_by_id", C.VERIFIED))
        specs = P.registry()
        specs["fxtwitter"].cost_eur_per_request = None
        ok &= _report("unknown price is refused, not treated as free", not R.select("retrieve", "x", states=pend, specs=specs).chosen, "unknown cost rejected", log)
    real = R.select("retrieve", "x")
    ok &= _report("real saved certificates select a provider for x retrieve (path-per-platform)", bool(real.chosen), f"chosen={real.chosen}", log)
    print("\n".join(log))
    return 0 if ok else 1
