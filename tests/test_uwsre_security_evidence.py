"""UWSRE phase 6 (part 1): the evidence judge is tree-bound and cannot be satisfied by prose."""
import os
import sys
import unittest

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from modules.done_gate.security_evidence import judge  # noqa: E402

BIND = {"head_tree": "t1", "dirty_digest": "CLEAN", "dependency_digest": "d1", "policy_version": "p1",
        "tool_versions": {"python": "3"}, "ruleset_digest": "NOT_USED", "advisory_snapshot": "NOT_USED",
        "artifact_digest": "NOT_USED"}


def rec(outcome, bind=None, ok=True, exit_code=0, claimed="PASS"):
    return {"claimed_state": claimed, "exit_code": exit_code, "binding": dict(bind or BIND),
            "observations": [{"name": "scan_outcome", "expected": "CLEAN", "observed": outcome, "ok": ok}]}


class Judge(unittest.TestCase):
    def test_clean_bound_passes(self):
        self.assertEqual(judge(rec("CLEAN"), BIND), "PASS")

    def test_findings_fail_even_if_the_record_claims_pass(self):
        self.assertEqual(judge(rec("FINDINGS", ok=False, exit_code=1, claimed="PASS"), BIND), "FAIL")

    def test_each_binding_field_invalidates(self):
        for f in ("head_tree", "dirty_digest", "dependency_digest", "policy_version"):
            self.assertEqual(judge(rec("CLEAN"), dict(BIND, **{f: "other"})), "STALE", f)

    def test_absent_and_unchecked_are_unknown_never_pass(self):
        self.assertEqual(judge(None, BIND), "UNKNOWN")
        self.assertEqual(judge(rec("UNCHECKED", ok=False, exit_code=1), BIND), "UNKNOWN")

    def test_prose_pass_claim_without_outcome_satisfies_nothing(self):
        self.assertEqual(judge({"claimed_state": "PASS", "binding": dict(BIND), "observations": []}, BIND), "UNKNOWN")

    def test_clean_with_nonzero_exit_is_not_pass(self):
        self.assertNotEqual(judge(rec("CLEAN", exit_code=2), BIND), "PASS")


if __name__ == "__main__":
    unittest.main()


class Emission(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import security_scan
        self.ss = security_scan

    def res(self, sast, sca, verdict="MEASURED"):
        return {"verdict": verdict, "sast": {"outcome": sast}, "sca": {"outcome": sca}}

    def test_round_trip_through_the_judge(self):
        for (a, b, v), want in {("CLEAN", "CLEAN", "MEASURED"): "PASS", ("FINDINGS", "CLEAN", "MEASURED"): "FAIL",
                                ("CLEAN", "UNCHECKED", "MEASURED"): "UNKNOWN",
                                ("UNCHECKED", "UNCHECKED", "UNMEASURABLE"): "UNKNOWN"}.items():
            self.assertEqual(judge(self.ss.evidence_record(self.res(a, b, v), BIND), BIND), want, (a, b, v))

    def test_no_scanner_is_never_clean(self):
        r = self.ss.scan(__import__("pathlib").Path(ROOT), "HEAD", __import__("pathlib").Path("/nonexistent/osv"),
                         __import__("pathlib").Path("/nonexistent/semgrep"), 5)
        self.assertNotEqual(judge(self.ss.evidence_record(r, BIND), BIND), "PASS")
