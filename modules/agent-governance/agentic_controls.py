"""UWSRE phase 8: deterministic agentic controls, inside agent-governance (no second authority).

The decision functions take NO model text. Authority comes from the principal, the policy and the resolver the host
application owns; what the model wrote or read can only be an argument, never a grant. Budgets use integer
micro-USD and treat an unknown price as a refusal, not as zero."""
from __future__ import annotations

import hashlib
import hmac
import json
import threading
import time
from dataclasses import dataclass, field
from urllib.parse import urlsplit

UNTRUSTED, TRUSTED = "untrusted", "trusted"


@dataclass(frozen=True)
class Principal:
    """Who the session really is. Built by the host from its own authentication, never from model output."""
    id: str
    tenant: str
    scopes: frozenset = frozenset()


@dataclass(frozen=True)
class ToolSpec:
    name: str
    scope: str                       # scope the principal must hold
    sensitive: bool = False          # needs a bound human approval
    identity_params: tuple = ("user_id", "tenant_id", "account_id", "principal", "role")  # never accepted from the model
    resource: tuple | None = None    # (kind, arg name) resolved server-side against the principal
    url_params: tuple = ()           # arguments that cause egress


@dataclass(frozen=True)
class ToolCall:
    tool: str
    args: dict


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str


def _canon(tool: str, args: dict) -> bytes:
    return json.dumps({"t": tool, "a": args}, sort_keys=True, separators=(",", ":"), default=str).encode()


def mint_approval(secret: bytes, principal: Principal, call: ToolCall, ttl_s: int = 300, now=time.time) -> dict:
    """Called by the HUMAN approval channel of the host application. The model never holds `secret`."""
    exp = int(now()) + ttl_s
    mac = hmac.new(secret, b"%s|%d|" % (principal.id.encode(), exp) + _canon(call.tool, call.args), hashlib.sha256).hexdigest()
    return {"exp": exp, "mac": mac}


def _approval_ok(secret: bytes, principal: Principal, call: ToolCall, ap, now) -> bool:
    if not isinstance(ap, dict) or not isinstance(ap.get("exp"), int) or not isinstance(ap.get("mac"), str):
        return False
    if ap["exp"] < int(now()):
        return False
    want = hmac.new(secret, b"%s|%d|" % (principal.id.encode(), ap["exp"]) + _canon(call.tool, call.args), hashlib.sha256).hexdigest()
    return hmac.compare_digest(want, ap["mac"])


@dataclass
class Gate:
    tools: dict                                  # name -> ToolSpec; anything absent is denied
    egress_allow: frozenset = frozenset()        # exact https hosts
    owns: callable = None                        # (principal, kind, resource_id) -> bool, server-side truth
    approval_secret: bytes = b""
    now: callable = time.time

    def authorize(self, principal: Principal, call: ToolCall, approval=None) -> Decision:
        spec = self.tools.get(call.tool)
        if spec is None:
            return Decision(False, "tool not in the allowlist")
        if not isinstance(call.args, dict):
            return Decision(False, "arguments must be an object")
        norm = lambda k: str(k).lower().replace("_", "").replace("-", "")   # userId, User-ID, user_id are one name
        idset = {norm(p) for p in spec.identity_params}
        bad = [str(k) for k in call.args if norm(k) in idset]
        if bad:
            return Decision(False, "model-supplied identity argument refused: %s" % ",".join(sorted(bad)))
        if spec.scope not in principal.scopes:
            return Decision(False, "principal lacks scope %s" % spec.scope)
        if spec.resource:
            kind, arg = spec.resource
            rid = call.args.get(arg)
            if not isinstance(rid, str) or not rid or self.owns is None or not self.owns(principal, kind, rid):
                return Decision(False, "resource not authorized for this principal")
        for up in spec.url_params:
            if up in call.args:
                u = urlsplit(str(call.args[up]))
                if u.scheme != "https" or (u.hostname or "").lower() not in self.egress_allow or u.username or u.password:
                    return Decision(False, "egress target not allowed")
        if spec.sensitive and not self.approval_secret:
            return Decision(False, "no approval secret configured: a sensitive tool is refused, never approved with an empty key")
        if spec.sensitive and not _approval_ok(self.approval_secret, principal, call, approval, self.now):
            return Decision(False, "sensitive action needs an approval bound to these exact arguments")
        return Decision(True, "ok")


# ---- denial-of-wallet budgets ---------------------------------------------------------------------------------
@dataclass
class BudgetPolicy:
    rate_per_min: int = 30
    burst: int = 10
    max_concurrent: int = 4
    max_retries: int = 2
    spend_limit_micro_usd: int = 5_000_000
    price_micro_usd_per_mtok: dict = field(default_factory=dict)   # model -> (input, output)


class _Hold(int):
    """An issued reservation: an int amount that can be released exactly once."""
    settled = False


class BudgetGuard:
    def __init__(self, policy: BudgetPolicy, now=time.monotonic):
        self.p, self.now, self._l = policy, now, threading.Lock()
        self._tokens, self._t = float(policy.burst), now()
        self._active, self._spent, self._reserved, self._retries = 0, 0, 0, {}

    def admit(self) -> Decision:
        with self._l:
            t = self.now()
            self._tokens = min(self.p.burst, self._tokens + (t - self._t) * self.p.rate_per_min / 60.0)
            self._t = t
            if self._tokens < 1:
                return Decision(False, "rate limit")
            if self._active >= self.p.max_concurrent:
                return Decision(False, "concurrency limit")
            self._tokens -= 1
            self._active += 1
            return Decision(True, "ok")

    def release(self) -> None:
        with self._l:
            self._active = max(0, self._active - 1)

    def retry_allowed(self, key: str) -> Decision:
        with self._l:
            n = self._retries.get(key, 0)
            if n >= self.p.max_retries:
                return Decision(False, "retry budget exhausted")
            self._retries[key] = n + 1
            return Decision(True, "ok")

    def _worst(self, model: str, in_tok: int, max_out: int):
        pr = self.p.price_micro_usd_per_mtok.get(model)
        if not pr or min(in_tok, max_out) < 0:
            return None                                  # unknown price is unknown, never zero
        return (in_tok * pr[0] + max_out * pr[1] + 999_999) // 1_000_000

    def reserve(self, model: str, in_tok: int, max_out: int):
        """Hold the worst-case cost BEFORE the call so one call cannot overshoot the limit. Returns (Decision, hold)."""
        cost = self._worst(model, in_tok, max_out)
        if cost is None:
            return Decision(False, "no price for this model; refusing rather than treating it as free"), 0
        with self._l:
            if self._spent + self._reserved + cost > self.p.spend_limit_micro_usd:
                return Decision(False, "spend limit"), 0
            self._reserved += cost
            return Decision(True, "ok"), _Hold(cost)

    def settle(self, hold: int, model: str, in_tok: int, out_tok: int) -> int:
        actual = self._worst(model, in_tok, out_tok)
        with self._l:
            if not isinstance(hold, _Hold) or hold.settled:
                raise ValueError("hold already settled or not issued by reserve(): refusing a second release")
            hold.settled = True
            self._reserved -= int(hold)
            # a failed or unreadable usage report is charged at the hold, never at zero; an overshoot is charged as it was
            self._spent += int(hold) if actual is None else actual
            return self._spent

    @property
    def spent(self) -> int:
        return self._spent
