"""UWSRE phase 6: the Tower done-gate judges scan-backed security entries on tree-bound evidence, both poles."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from modules.done_gate import security_evidence as se  # noqa: E402
from modules.tower import donegate  # noqa: E402

SEC = "web_surface-sec-xss-reflected"


def _git(repo, *a):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a],
                   check=True, capture_output=True)


def _repo():
    d = Path(tempfile.mkdtemp(prefix="uwsre-dg-")) / "p"
    d.mkdir(parents=True)
    _git(d, "init", "-q")
    (d / "index.html").write_text("<h1>x</h1>", encoding="utf-8")
    _git(d, "add", "-A")
    _git(d, "commit", "-q", "-m", "x")
    return d


def _entry(rep):
    return next(e for e in rep["entries"] if e["entry_id"] == SEC)


def _write_ev(repo, observed, binding=None):
    rec = {"schema": "uwsre-evidence/1", "kind": "scan", "exit_code": 0 if observed == "CLEAN" else 1,
           "observations": [{"name": "scan_outcome", "expected": "CLEAN", "observed": observed, "ok": observed == "CLEAN"}],
           "binding": binding or se.current_binding(repo)}
    (repo / ".uwsre").mkdir(exist_ok=True)
    (repo / se.EVIDENCE_REL).write_text(json.dumps(rec), encoding="utf-8")


class DoneGateScanEvidence(unittest.TestCase):
    def setUp(self):
        self.repo = _repo()
        self.addCleanup(shutil.rmtree, self.repo.parent, True)

    def verdict(self):
        return _entry(donegate.judge("web_surface", str(self.repo)))["verdict"]

    def test_no_evidence_is_unjudged_never_applied(self):
        self.assertEqual(self.verdict(), donegate.UNJUDGED)

    def test_clean_current_evidence_is_applied_verified(self):
        _write_ev(self.repo, "CLEAN")
        self.assertEqual(self.verdict(), donegate.APPLIED_VERIFIED)

    def test_findings_evidence_is_violated(self):
        _write_ev(self.repo, "FINDINGS")
        self.assertEqual(self.verdict(), donegate.VIOLATED)

    def test_stale_after_tree_changes(self):
        _write_ev(self.repo, "CLEAN")
        (self.repo / "app.py").write_text("x=1\n", encoding="utf-8")
        self.assertEqual(self.verdict(), donegate.VIOLATED)  # dirty tree -> STALE -> violated

    def test_forged_binding_is_stale(self):
        b = dict(se.current_binding(self.repo), head_tree="0" * 40)
        _write_ev(self.repo, "CLEAN", b)
        self.assertEqual(self.verdict(), donegate.VIOLATED)

    def test_unchecked_scan_is_unjudged(self):
        _write_ev(self.repo, "UNCHECKED")
        self.assertEqual(self.verdict(), donegate.UNJUDGED)

    def test_non_git_dir_is_unjudged(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        self.assertEqual(_entry(donegate.judge("web_surface", d))["verdict"], donegate.UNJUDGED)


if __name__ == "__main__":
    unittest.main()
