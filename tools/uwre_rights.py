#!/usr/bin/env python3
"""Rights evidence for a reference page, without a browser (idea: Mohammad Jahid Hasan).

    python tools/uwre_rights.py URL [--allowed-use owned|licensed|authorised_clone|public_reference_study|unknown]
                                    [--max-images 20]

Reads the served HTML and its stylesheets (static only: assets that JavaScript adds are not seen; `uwre_acquire.py`
records the same evidence from the real browser load), classifies where every image and font comes from, reads the
copyright/creator fields of up to --max-images images, and quotes the sentences of the linked terms pages that talk
about copying or automated access. Every fetch goes through the same robots.txt gate as acquisition.

Exit 0 no warnings, 1 warnings (only raised for a source declared owned/licensed/authorised_clone), 2 bad args,
3 page unreachable, 4 refused by robots.txt.
"""
import argparse
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules.uwre import acquire as A, acquire_dna, provenance as PV  # noqa: E402

MAX_IMAGE_BYTES = 5_000_000


def fetch_bytes(url: str, timeout: float = 10.0):
    req = urllib.request.Request(url, headers={"User-Agent": A.UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (http/https only, gated by the caller)
            return r.status, r.read(MAX_IMAGE_BYTES)
    except Exception as exc:  # a failed asset is recorded, it does not stop the report
        return None, str(type(exc).__name__).encode()


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="uwre_rights")
    p.add_argument("url")
    p.add_argument("--allowed-use", dest="allowed_use", default=None)
    p.add_argument("--max-images", type=int, default=20)
    a = p.parse_args(argv)

    def gate(u):
        return acquire_dna.fetch_gate(u, a.allowed_use)

    try:
        gate(a.url)
    except acquire_dna.RobotsRefusal as exc:
        print(json.dumps({"result": "REFUSED", "detail": str(exc)}, indent=1))
        return 4
    except ValueError as exc:
        print(json.dumps({"result": "BAD_ARGS", "detail": str(exc)}, indent=1))
        return 2
    status, html = A.fetch_text(a.url)
    if status != 200:
        print(json.dumps({"result": "UNREACHABLE", "http_status": status, "detail": html[:200]}, indent=1))
        return 3
    assets = PV.static_assets(a.url, html, A.fetch_text, gate)
    read = 0
    for item in assets:
        if item["type"] != "image" or read >= a.max_images or item["url"].startswith("data:"):
            continue
        try:
            gate(item["url"])
        except Exception as exc:
            item["rights"] = {"not_checked": "refused: %s" % str(exc)[:120]}
            continue
        st, body = fetch_bytes(item["url"])
        read += 1
        item["rights"] = PV.image_rights(body) if st == 200 else {"not_checked": "http %s" % st}
    terms = A.terms_candidates(PV.static_links(html), a.url)
    pages = PV.read_terms(terms, gate, A.fetch_text)
    rep = PV.report(a.url, a.allowed_use, assets, pages)
    rep["images_read"] = read
    rep["static_only"] = True
    rep["result"] = "WARN" if rep["warnings"] else "OK"
    print(json.dumps(rep, indent=1, ensure_ascii=False))
    return 1 if rep["warnings"] else 0


if __name__ == "__main__":
    sys.exit(main())
