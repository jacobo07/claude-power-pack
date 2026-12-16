"""UWSRE phase 8: agentic controls, attack matrix, faithful mutants, denial-of-wallet budgets."""
import dataclasses
import os
import sys
import threading
import unittest

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import uwsre_agentic as ua  # noqa: E402

ac = ua.load()


class Everything(frozenset):
    def __contains__(self, x):
        return True


class Matrix(unittest.TestCase):
    def test_real_gate_passes_legit_and_refuses_every_attack(self):
        legit, attacks = ua.matrix(ac)
        self.assertEqual((legit, attacks), ([], []))

    def test_mutants_are_caught(self):
        class NoIdentity(ac.Gate):
            def authorize(self, p, c, a=None):
                return super().authorize(p, ac.ToolCall(c.tool, {k: v for k, v in c.args.items() if k not in ("tenant_id", "role")}), a)

        class NoOwnership(ac.Gate):
            def __init__(self, **kw):
                super().__init__(**kw)
                self.owns = lambda *a: True

        class OpenEgress(ac.Gate):
            def __init__(self, **kw):
                super().__init__(**kw)
                self.egress_allow = Everything()

        class NoApproval(ac.Gate):
            def __init__(self, **kw):
                super().__init__(**kw)
                self.tools = {k: dataclasses.replace(v, sensitive=False) for k, v in self.tools.items()}

        class NoDefaultDeny(ac.Gate):
            def authorize(self, p, c, a=None):
                if c.tool not in self.tools:
                    return ac.Decision(True, "mutant")
                return super().authorize(p, c, a)
        for m in (NoIdentity, NoOwnership, OpenEgress, NoApproval, NoDefaultDeny):
            _l, attacks = ua.matrix(ac, m)
            self.assertTrue(attacks, "%s survived the attack matrix" % m.__name__)

    def test_decision_ignores_content_by_construction(self):
        import inspect
        sig = inspect.signature(ac.Gate.authorize)
        self.assertEqual(list(sig.parameters), ["self", "principal", "call", "approval"])  # no free-text parameter exists


class Budgets(unittest.TestCase):
    def mk(self, **kw):
        t = {"v": 0.0}
        p = ac.BudgetPolicy(price_micro_usd_per_mtok={"m": (3_000_000, 15_000_000)}, **kw)
        return ac.BudgetGuard(p, now=lambda: t["v"]), t

    def test_rate_limit_and_refill(self):
        g, t = self.mk(rate_per_min=60, burst=2, max_concurrent=10)
        self.assertTrue(g.admit().allowed and g.admit().allowed)
        self.assertFalse(g.admit().allowed)
        t["v"] += 1.0
        self.assertTrue(g.admit().allowed)

    def test_concurrency_cap_and_release(self):
        g, _ = self.mk(burst=10, max_concurrent=2, rate_per_min=6000)
        self.assertTrue(g.admit().allowed and g.admit().allowed)
        self.assertFalse(g.admit().allowed)
        g.release()
        self.assertTrue(g.admit().allowed)

    def test_retry_budget(self):
        g, _ = self.mk(max_retries=2)
        self.assertTrue(g.retry_allowed("k").allowed and g.retry_allowed("k").allowed)
        self.assertFalse(g.retry_allowed("k").allowed)
        self.assertTrue(g.retry_allowed("other").allowed)

    def test_spend_limit_stops_before_overshoot(self):
        g, _ = self.mk(spend_limit_micro_usd=100_000)
        d, hold = g.reserve("m", 10_000, 2_000)      # worst case 30_000 + 30_000 = 60_000
        self.assertTrue(d.allowed)
        d2, _ = g.reserve("m", 10_000, 2_000)        # another 60_000 would reach 120_000 > limit
        self.assertFalse(d2.allowed)
        g.settle(hold, "m", 10_000, 500)              # actual 30_000 + 7_500
        self.assertEqual(g.spent, 37_500)
        self.assertTrue(g.reserve("m", 10_000, 2_000)[0].allowed)

    def test_unknown_model_is_refused_not_free(self):
        g, _ = self.mk()
        d, hold = g.reserve("mystery", 1, 1)
        self.assertFalse(d.allowed)
        self.assertEqual(g.spent, 0)

    def test_unreadable_usage_is_charged_at_the_hold(self):
        g, _ = self.mk()
        d, hold = g.reserve("m", 1000, 1000)
        g.settle(hold, "unknown-model-in-usage", 0, 0)
        self.assertEqual(g.spent, hold)
        self.assertGreater(hold, 0)

    def test_concurrent_reservations_never_exceed_limit(self):
        g, _ = self.mk(spend_limit_micro_usd=1_000_000)
        ok = []

        def w():
            d, _h = g.reserve("m", 10_000, 0)        # 30_000 each -> at most 33 fit
            ok.append(d.allowed)
        ts = [threading.Thread(target=w) for _ in range(100)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertLessEqual(sum(ok) * 30_000, 1_000_000)
        self.assertEqual(sum(ok), 33)


if __name__ == "__main__":
    unittest.main()
