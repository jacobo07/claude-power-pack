"""Execution adapters for durable jobs (UAEF W3). See base.py for the contract."""
from modules.durable_job.adapters.base import (BLOCKED, PASS, UNVERIFIED, Adapter, Capability, Submission,
                                               count_pass)

from modules.durable_job.adapters.local import LocalAdapter
from modules.durable_job.adapters.remote import RemoteAdapter

# name -> adapter class (each adapter's `name`). tools/job.py `run --adapter remote` resolves through it.
ADAPTERS = {cls.name: cls for cls in (LocalAdapter, RemoteAdapter)}

__all__ = ["PASS", "BLOCKED", "UNVERIFIED", "Adapter", "Capability", "Submission", "count_pass", "ADAPTERS",
           "LocalAdapter", "RemoteAdapter"]
