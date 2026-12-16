"""Managed Agents adapter: detection and the session-default contract only (UAEF W3, 04-CONTEXT D6).

Async tools are off on a Managed Agents session unless the create sets `async_tools: {"type": "enabled"}`
(claude-api skill, shared/managed-agents-async-tools.md). This module states that default as a contract and
detects whether the SDK surface exists. It never creates an agent or a session: live use needs an Owner
credential and spend authorization, so the live row is BLOCKED whatever this host has.
"""
from __future__ import annotations

import os
import shutil

from modules.durable_job.adapters.base import BLOCKED, PASS, UNVERIFIED, Adapter, Capability, Submission

ASYNC_TOOLS_ENABLED = {"type": "enabled"}


def session_defaults(extra: dict | None = None) -> dict:
    """The fields every session create carries. A caller cannot switch async tools off through `extra`;
    turning them off is an explicit, separate decision."""
    body = dict(extra or {})
    body["async_tools"] = dict(ASYNC_TOOLS_ENABLED)
    return body


def _sdk_has_sessions() -> bool:
    try:
        import anthropic
    except ImportError:
        return False
    beta = getattr(anthropic.Anthropic, "beta", None)
    if beta is None:
        return False
    try:
        from anthropic.resources.beta import sessions  # noqa: F401
        return True
    except ImportError:
        return False


class ManagedAgentsAdapter(Adapter):
    name = "managed_agents"

    def __init__(self, db=None, *, env=None, which=shutil.which, sdk_probe=_sdk_has_sessions,
                 spend_authorized: bool = False):
        super().__init__(db)
        self.env = os.environ if env is None else env
        self.which = which
        self.sdk_probe = sdk_probe
        self.spend_authorized = spend_authorized

    def capabilities(self) -> list[Capability]:
        sdk = Capability("sdk_sessions", PASS if self.sdk_probe() else UNVERIFIED,
                         "anthropic beta sessions resource" if self.sdk_probe() else "SDK lacks beta sessions")
        has_cred = bool(self.env.get("ANTHROPIC_API_KEY") or self.env.get("ANTHROPIC_AUTH_TOKEN")
                        or self.which("ant"))
        if not has_cred:
            live = Capability("session_live", BLOCKED, "no credential (ANTHROPIC_API_KEY / auth token / ant)")
        elif not self.spend_authorized:
            live = Capability("session_live", BLOCKED, "credential present, no spend authorization")
        else:
            live = Capability("session_live", BLOCKED, "live sessions are out of W3 scope (contract only)")
        return [sdk, Capability("async_tools_default", PASS, "async_tools enabled on every session create"), live]

    def submit(self, mission_id: str, key: str, spec: dict, *, job_class: str = "effectful-unsafe",
               timeout_s: float | None = None) -> Submission:
        """Returns the session body that would be sent, never sends it."""
        return Submission("", False, BLOCKED, {"session_body": session_defaults(spec.get("session")),
                                               "reason": self.capabilities()[-1].detail})


__all__ = ["ManagedAgentsAdapter", "session_defaults", "ASYNC_TOOLS_ENABLED"]
