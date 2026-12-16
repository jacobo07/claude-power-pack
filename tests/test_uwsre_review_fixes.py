"""UWSRE phase 9: regressions for the confirmed findings of the independent review of phases 3-8 (both poles)."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import uwsre_agentic as ua  # noqa: E402
from modules.done_gate.security_evidence import current_binding  # noqa: E402

ac = ua.load()
ALICE = ac.Principal("alice", "t1", frozenset({"docs.read", "mail.send"}))


class GateFixes(unittest.TestCase):
    def gate(self, secret=b"k" * 16):
        tools = {"send_mail": ac.ToolSpec("send_mail", "mail.send", sensitive=True),
                 "note": ac.ToolSpec("note", "docs.read")}
        return ac.Gate(tools=tools, approval_secret=secret)

    def test_sensitive_tool_refused_when_no_secret_is_configured(self):
        g = self.gate(secret=b"")
        call = ac.ToolCall("send_mail", {"to": "x"})
        forged = ac.mint_approval(b"", ALICE, call)
        self.assertFalse(g.authorize(ALICE, call, forged).allowed)

    def test_configured_secret_still_approves(self):
        g = self.gate()
        call = ac.ToolCall("send_mail", {"to": "x"})
        self.assertTrue(g.authorize(ALICE, call, ac.mint_approval(b"k" * 16, ALICE, call)).allowed)

    def test_identity_argument_spellings_are_refused(self):
        g = self.gate()
        for k in ("userId", "User-ID", "Role", "TENANT_ID", "accountId"):
            self.assertFalse(g.authorize(ALICE, ac.ToolCall("note", {k: "x"})).allowed, k)
        self.assertTrue(g.authorize(ALICE, ac.ToolCall("note", {"text": "x"})).allowed)


class BudgetFixes(unittest.TestCase):
    def guard(self):
        return ac.BudgetGuard(ac.BudgetPolicy(spend_limit_micro_usd=100_000, price_micro_usd_per_mtok={"m": (3_000_000, 15_000_000)}))

    def test_second_settle_of_one_hold_is_refused(self):
        g = self.guard()
        _d, hold = g.reserve("m", 1000, 1000)
        g.settle(hold, "m", 1000, 10)
        with self.assertRaises(ValueError):
            g.settle(hold, "m", 1000, 10)
        self.assertGreaterEqual(g._reserved, 0)

    def test_overshoot_is_charged_as_it_was(self):
        g = self.guard()
        _d, hold = g.reserve("m", 1000, 10)
        spent = g.settle(hold, "m", 1000, 5000)
        self.assertGreater(spent, int(hold))


class DirtyDigest(unittest.TestCase):
    def test_second_edit_to_an_already_modified_file_changes_the_binding(self):
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                subprocess.run(["git", "-C", d, "-c", "user.email=a@b", "-c", "user.name=t", *a], check=True, capture_output=True)
            git("init", "-q")
            Path(d, "f.txt").write_text("one\n")
            git("add", "."); git("commit", "-qm", "c")
            Path(d, "f.txt").write_text("two\n")
            b1 = current_binding(d)
            Path(d, "f.txt").write_text("three\n")
            b2 = current_binding(d)
            self.assertNotEqual(b1["dirty_digest"], b2["dirty_digest"])


if __name__ == "__main__":
    unittest.main()
