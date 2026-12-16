"""Messages API async-tools loop over the durable job store (UAEF W3, 04-CONTEXT D4/D5/D9).

A manual tool loop (the SDK tool runner answers `wait` with "tool not found"). A slow tool call is started
as a durable job through the local adapter and answered at once with a running result that names the
durable job id; the job's terminal state is later sent as the call's late result. Every async-tools rule
of the claude-api skill (`shared/async-tools.md`) is implemented here and pinned by V-DJ-ADAPT-MSG-*.

The transport is injected: `transport(**body) -> {"content": [...], "stop_reason": ...}`. Tests use a
recorded transport that replays fixtures and records every request body. A live transport needs a
credential and spend authorization, neither of which exists on this host, so the live row is BLOCKED
and this module never asks for a key.

D9: `anthropic` 2.10.0 has no type for the wait tool and no `status` on ToolResultBlockParam, so every
block here is a plain dict. No SDK upgrade without the Owner.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import threading
import time

from modules.durable_job import store as djstore
from modules.durable_job.adapters.base import BLOCKED, PASS, Adapter, Capability, Submission
from modules.durable_job.adapters.local import LocalAdapter

WAIT_TOOL_TYPE = "wait_20261101"
MAX_RETRIES = 10                    # D5.9: the SDK default of 2 lets a short overload end the loop mid-call
DEFAULT_MODEL = "claude-opus-5-5"
CONSUMER = "messages_async"

# Mutation switches (D8). Each must stay True; a drill flips one and a gate has to turn red.
_CONTINUE_ON_END_TURN_RUNNING = True
_NO_STATUS_WITH_IS_ERROR = True
_WAIT_TOOL_EVERY_REQUEST = True
_HOLD_ONLY_WHEN_RUNNING = True   # W7 fault 13 drill V-DJ-ADV-MUT-ASYNC-NONE-RUNNING: False holds a wait with nothing running
_CANCEL_ON_STOP = True           # W7 fault 13 drill V-DJ-ADV-MUT-ASYNC-CANCEL-ON-STOP: False leaves the job running

ANSWER_ARRIVED = "A result arrived."
ANSWER_NO_NEWS = "No news. The wait ended after {s} seconds."
ANSWER_NONE_RUNNING = "No call is running."
STOPPED_TAIL = "This tool call was stopped before it finished. Its outcome is unknown."

FIRST_RUNNING, PROGRESS, FINAL = "first_running", "progress", "final"


def escape(text: str) -> str:
    """D5.10: third-party text is untrusted; angle brackets are escaped before it enters a result."""
    return text.replace("<", "&lt;").replace(">", "&gt;")


def block(tool_use_id: str, content: str, status: str | None = None, *, is_error: bool | None = None) -> dict:
    """One tool_result block. A block never carries both `status` and `is_error` (D5.4); a failed
    block's content is non-empty text."""
    if status not in (None, "running", "completed", "failed"):
        raise ValueError(f"unknown status {status!r}")
    if status == "failed" and not (isinstance(content, str) and content.strip()):
        raise ValueError("a failed result needs non-empty text content")
    b = {"type": "tool_result", "tool_use_id": tool_use_id, "content": content}
    if status is not None:
        b["status"] = status
    if is_error is not None and (status is None or not _NO_STATUS_WITH_IS_ERROR):
        b["is_error"] = is_error
    return b


def merge_result(existing: dict | None, existing_kind: str | None, new: dict, new_kind: str):
    """D5.6 replace table for a message no response follows. Returns (block, kind, deferred_new)."""
    if existing is None:
        return new, new_kind, None
    if existing_kind == FIRST_RUNNING:
        if new.get("status") == "running":
            return existing, existing_kind, new          # hold: send the output in the final result
        return new, new_kind, None                       # replace with the final result alone
    # a progress update: keep both outputs and take the new status
    merged = dict(new)
    merged["content"] = f"{existing['content']}\n{new['content']}"
    return merged, new_kind, None


def wait_tool(max_wait_seconds: int | None) -> dict:
    t = {"type": WAIT_TOOL_TYPE, "name": "wait"}
    if max_wait_seconds is not None:
        if not 1 <= int(max_wait_seconds) <= 86400:
            raise ValueError("max_wait_seconds must be 1..86400")
        t["max_wait_seconds"] = int(max_wait_seconds)
    return t


def make_live_transport(client_factory=None):
    """A real `messages.create` with MAX_RETRIES. Constructing it does not spend; calling it does,
    so the loop only receives it when the live row is authorized (never on this host)."""
    if client_factory is None:
        import anthropic
        client_factory = anthropic.Anthropic
    client = client_factory(max_retries=MAX_RETRIES)

    def transport(**body):
        return client.messages.create(**body).to_dict()
    return transport


def _get(obj, key, default=None):
    return obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)


class MessagesAsyncLoop:
    """One conversation. `slow_tools[name](input) -> argv` runs as a durable local job;
    `quick_tools[name](input) -> str` answers with a final result at once."""

    def __init__(self, transport, *, tools: list[dict], slow_tools: dict, quick_tools: dict | None = None,
                 mission_id: str, db=None, job_class: str = djstore.EFFECTFUL_IDEMPOTENT,
                 sources: dict | None = None, model: str = DEFAULT_MODEL, max_tokens: int = 16000,
                 max_wait_seconds: int = 600, max_idle_seconds: float = 1800, job_timeout_s: float = 600,
                 poll_s: float = 0.05, max_requests: int = 50):
        self.transport = transport
        self.custom_tools = list(tools)
        self.slow_tools = dict(slow_tools)
        self.quick_tools = dict(quick_tools or {})
        self.mission_id = mission_id
        self.adapter = LocalAdapter(db)
        self.job_class = job_class
        self.sources = dict(sources or {})
        self.model, self.max_tokens = model, max_tokens
        self.max_wait_seconds, self.max_idle_seconds = max_wait_seconds, max_idle_seconds
        self.job_timeout_s, self.poll_s, self.max_requests = job_timeout_s, poll_s, max_requests
        self.messages: list[dict] = []
        self.requests: int = 0
        self.running: dict[str, tuple[str, str]] = {}      # tool_use_id -> (job_id, tool name)
        self.last_results: dict[str, tuple[dict, str]] = {}  # tool_use_id -> (block, kind), no response after it
        self.deferred: dict[str, dict] = {}                  # held running output for a first running result
        self.delivered: list[str] = []                       # result_ids sent, consumed on the next response
        self.ended: str = ""
        self.stop_event = threading.Event()

    # ------------------------------------------------------------------ request
    def _tools(self) -> list[dict]:
        tools = list(self.custom_tools)
        if _WAIT_TOOL_EVERY_REQUEST or self.requests == 0:
            tools.append(wait_tool(self.max_wait_seconds))
        return tools

    def _send(self) -> dict:
        body = {"model": self.model, "max_tokens": self.max_tokens, "tools": self._tools(),
                "messages": json.loads(json.dumps(self.messages))}
        self.requests += 1
        response = self.transport(**body)
        self._ack(self.delivered, "consumed")   # a response after the message means Claude read it
        self.delivered = []
        return response

    def _ack(self, result_ids, kind):
        if not result_ids:
            return
        st = self.adapter._store()
        try:
            for rid in result_ids:
                st.ack(rid, CONSUMER, kind)
        finally:
            st.close()

    # ------------------------------------------------------------------ results
    def _first_result(self, call: dict) -> dict:
        name, tid, inp = call["name"], call["id"], call.get("input") or {}
        if self.stop_event.is_set():                   # D5.7: nothing new starts after a stop
            return block(tid, f"{name}: not started, the loop was stopped.", "failed")
        if name in self.slow_tools:
            try:
                argv = self.slow_tools[name](inp)
                key = f"{name}:{hashlib.sha256(json.dumps(inp, sort_keys=True).encode()).hexdigest()[:16]}"
                sub = self.adapter.submit(self.mission_id, key, {"argv": argv}, job_class=self.job_class,
                                          timeout_s=self.job_timeout_s, wait=False)
            except Exception as exc:  # noqa: BLE001 -- a builder/start error is a failed result, not a loop exit
                return block(tid, f"{name}: not started: {type(exc).__name__}: {escape(str(exc))}", "failed")
            state = self.adapter.poll(sub.job_id)
            if state in djstore.TERMINAL:              # D5.9: a repeat returns the stored outcome, no second run
                return self._deliver([self._final_for(tid, sub.job_id, name, state)])[0][0]
            self.running[tid] = (sub.job_id, name)
            return block(tid, f"Started job {sub.job_id}. It is still running.", "running")
        if name in self.quick_tools:
            try:
                return block(tid, escape(str(self.quick_tools[name](inp))))
            except Exception as exc:  # noqa: BLE001 -- a tool's error is a failed result, not a loop exit
                return block(tid, f"{name}: {type(exc).__name__}: {exc}", "failed")
        return block(tid, f"Unknown tool: {name}", "failed")

    def _final_for(self, tid: str, jid: str, name: str, state: str):
        st = self.adapter._store()
        try:
            rows = st.results(jid)
            body = st.result_body(rows[-1]["result_id"]) if rows else None
            rid = rows[-1]["result_id"] if rows else None
        finally:
            st.close()
        source = self.sources.get(name, "a local subprocess")
        if state == djstore.SUCCEEDED:
            text = (body or b"").decode("utf-8", "replace")
            return block(tid, f"Job {jid} ({name}): output of {source}:\n{escape(text)}"), rid
        if state == djstore.OUTCOME_UNKNOWN:
            return block(tid, f"{jid}: {STOPPED_TAIL}", "failed"), rid
        return block(tid, f"Job {jid} ({name}) ended {state}.", "failed"), rid

    def _take_finished(self, seconds: float) -> list[tuple[dict, str | None]]:
        deadline = time.monotonic() + max(0.0, seconds)
        while True:
            done = []
            for tid, (jid, name) in list(self.running.items()):
                state = self.adapter.poll(jid)
                if state in djstore.TERMINAL:
                    del self.running[tid]
                    done.append(self._final_for(tid, jid, name, state))
            if done or time.monotonic() >= deadline or self.stop_event.is_set():
                return done
            time.sleep(self.poll_s)

    def _stop_running(self) -> list[tuple[dict, str | None]]:
        """D5.7: stop the work in code, then end each call with a failed result naming its job."""
        out = []
        for tid, (jid, name) in list(self.running.items()):
            if _CANCEL_ON_STOP:
                self.adapter.cancel(jid)
            deadline = time.monotonic() + 30
            state = self.adapter.poll(jid)
            while state == djstore.RUNNING and time.monotonic() < deadline:
                time.sleep(self.poll_s)
                state = self.adapter.poll(jid)
            if state in djstore.TERMINAL:              # it may have finished just before the cancel
                out.append(self._final_for(tid, jid, name, state))
            else:
                out.append((block(tid, f"{jid}: {STOPPED_TAIL}", "failed"), None))
            del self.running[tid]
        return out

    def _add_response(self, content: list) -> None:
        if content:                                     # D5.6: an empty response is left out
            self.messages.append({"role": "assistant", "content": content})
            self.last_results.clear()

    def _add_results(self, results: list[tuple[dict, str]]) -> None:
        if self.last_results:
            self.messages.pop()
        for b, kind in results:
            tid = b["tool_use_id"]
            old, old_kind = self.last_results.get(tid, (None, None))
            merged, mkind, held = merge_result(old, old_kind, b, kind)
            self.last_results[tid] = (merged, mkind)
            if held is not None:
                self.deferred[tid] = held
        self.messages.append({"role": "user", "content": [b for b, _ in self.last_results.values()]})

    def _deliver(self, finals: list[tuple[dict, str | None]]) -> list[tuple[dict, str]]:
        rids = [rid for _, rid in finals if rid]
        self.delivered.extend(rids)
        self._ack(rids, "delivered")
        return [(b, FINAL) for b, _ in finals]

    # ------------------------------------------------------------------ loop
    def run(self, user_text: str) -> str:
        if self.requests or self.messages:            # per-run state (requests, acks, stop) is not reset
            raise RuntimeError("MessagesAsyncLoop runs one conversation; build a new loop for another")
        self.messages = [{"role": "user", "content": user_text}]
        try:
            return self._loop()
        finally:
            unsent = self._take_finished(0) + self._stop_running()
            # Only calls whose tool_use is in the transcript get a result; a call from a response that was
            # never stored (an error before _add_response) has its work stopped above but no orphan result.
            stored = {_get(b, "id") for m in self.messages if m["role"] == "assistant"
                      for b in m["content"] if _get(b, "type") == "tool_use"}
            unsent = [(b, rid) for b, rid in unsent if b["tool_use_id"] in stored]
            if unsent:
                self._add_results(self._deliver(unsent))

    def _loop(self) -> str:
        while self.requests < self.max_requests:
            resp = self._send()
            content = list(_get(resp, "content", []) or [])
            stop = _get(resp, "stop_reason")
            if stop not in ("tool_use", "end_turn"):
                self.ended = f"stopped:{stop}"
                return self.ended
            calls = [b for b in content if _get(b, "type") == "tool_use"]
            if not calls:
                self._add_response(content)
                if not self.running:
                    self.ended = "end_turn"
                    return self.ended
                if not _CONTINUE_ON_END_TURN_RUNNING:
                    self.ended = "end_turn"
                    return self.ended
                late = self._take_finished(self.max_idle_seconds)   # D5.5: a bounded idle wait
                if not late:
                    self.ended = "idle_limit"
                    return self.ended
                self._add_results(self._deliver(late))
                continue
            calls = [dict(c) if isinstance(c, dict) else c.to_dict() for c in calls]
            limit = 0.0
            if all(c["name"] == "wait" for c in calls) and (self.running or not _HOLD_ONLY_WHEN_RUNNING):  # D5.3
                timeouts = [c.get("input", {}).get("timeout_seconds") for c in calls]
                limit = min([self.max_wait_seconds, *(t for t in timeouts if isinstance(t, int))])
            t0 = time.monotonic()
            late = self._take_finished(limit)
            held = int(time.monotonic() - t0)
            stopped = []
            if self.stop_event.is_set():
                stopped = self._stop_running()
            firsts = [(self._first_result(c), FIRST_RUNNING) for c in calls if c["name"] != "wait"]
            firsts = [(b, FIRST_RUNNING if b.get("status") == "running" else FINAL) for b, _ in firsts]
            if late or stopped:
                answer = ANSWER_ARRIVED
            elif self.running:
                answer = ANSWER_NO_NEWS.format(s=held)
            else:
                answer = ANSWER_NONE_RUNNING
            waits = [(block(c["id"], answer), FINAL) for c in calls if c["name"] == "wait"]
            self._add_response(content)       # stored only now: an error in the hold leaves no call unanswered
            self._add_results([*firsts, *waits, *self._deliver(late), *self._deliver(stopped)])
            if stopped:
                self.ended = "stopped_early"
                return self.ended
        self.ended = "request_limit"
        return self.ended


class MessagesAsyncAdapter(Adapter):
    """Adapter face of the loop: contract rows PASS (recorded transport), live BLOCKED."""
    name = "messages_async"

    def __init__(self, db=None, *, transport=None, env=None, which=shutil.which):
        super().__init__(db)
        self.transport = transport
        self.env = os.environ if env is None else env
        self.which = which

    def capabilities(self) -> list[Capability]:
        has_cred = bool(self.env.get("ANTHROPIC_API_KEY") or self.env.get("ANTHROPIC_AUTH_TOKEN")
                        or self.which("ant"))
        why = ("credential present but no spend authorization" if has_cred
               else "no ANTHROPIC_API_KEY / auth token and `ant` absent")
        return [Capability("async_tools_contract", PASS, "recorded transport replay"),
                Capability("async_tools_live", BLOCKED, why)]

    def submit(self, mission_id: str, key: str, spec: dict, *, job_class: str = djstore.EFFECTFUL_IDEMPOTENT,
               timeout_s: float | None = None) -> Submission:
        if self.transport is None:
            return Submission("", False, BLOCKED, {"reason": self.capabilities()[1].detail})
        loop = MessagesAsyncLoop(self.transport, tools=spec["tools"], slow_tools=spec["slow_tools"],
                                 quick_tools=spec.get("quick_tools"), mission_id=mission_id, db=self.db,
                                 job_class=job_class, job_timeout_s=timeout_s or 600)
        ended = loop.run(spec["prompt"])
        return Submission(key, True, ended, {"messages": loop.messages, "requests": loop.requests})


__all__ = ["MessagesAsyncLoop", "MessagesAsyncAdapter", "block", "merge_result", "escape", "wait_tool",
           "make_live_transport", "MAX_RETRIES", "WAIT_TOOL_TYPE", "ANSWER_ARRIVED", "ANSWER_NO_NEWS",
           "ANSWER_NONE_RUNNING", "STOPPED_TAIL", "FIRST_RUNNING", "PROGRESS", "FINAL"]
