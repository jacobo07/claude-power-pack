"""UWSRE phase 4: security entries are real ratchet entries, cited, profile-selected."""
import json
import os
import sys
import unittest

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from modules.tower import baselines as bl  # noqa: E402
from modules.tower.families import repo_security_profiles  # noqa: E402

CONTRACT = json.load(open(os.path.join(ROOT, ".planning/workstreams/uwsre/ADR-001-contract.json")))
KNOWN_PROFILES = {"all", "static", "forms", "auth", "multi_tenant", "uploads", "integrations", "agentic",
                  "long_lived_confidential", "non_web"}


class SecurityEntries(unittest.TestCase):
    def setUp(self):
        self.sec = [e for e in bl.active_entries("web_surface") if e["id"].startswith(bl.SEC_PREFIX)]

    def test_every_origin_verifies_against_the_standards_data(self):
        self.assertTrue(self.sec)
        for e in self.sec:
            self.assertEqual(bl.verify_origin(e), bl.VERIFIED, e["id"])

    def test_every_contract_defect_class_is_covered(self):
        got = {c for e in self.sec for c in e["security"]["defect_classes"]}
        self.assertFalse(set(CONTRACT["defect_classes"]) - got)

    def test_applicability_uses_known_profiles(self):
        for e in self.sec:
            app = e["security"]["applicability"]
            self.assertTrue(set(app) <= KNOWN_PROFILES, e["id"])

    def test_non_web_gets_nothing_static_stays_light_sensitive_inherits_more(self):
        self.assertEqual(bl.security_entries_for(["non_web"]), [])
        self.assertEqual(bl.security_entries_for([]), [])
        static = {e["id"] for e in bl.security_entries_for(["web_surface", "web_surface:static"])}
        auth = {e["id"] for e in bl.security_entries_for(["web_surface", "web_surface:auth"])}
        self.assertEqual(static, {"web_surface-sec-xss-reflected", "web_surface-sec-hardcoded-secret",
                                  "web_surface-sec-vulnerable-dependency"})
        self.assertTrue(static < auth)
        self.assertIn("web_surface-sec-missing-authz", auth)
        multi = {e["id"] for e in bl.security_entries_for(["web_surface", "web_surface:multi_tenant"])}
        self.assertIn("web_surface-sec-tenant-isolation", multi)
        self.assertNotIn("web_surface-sec-tenant-isolation", auth)

    def test_derived_profiles_feed_selection_end_to_end(self):
        import tempfile
        d = tempfile.mkdtemp()
        open(os.path.join(d, "index.html"), "w").write("<h1>x</h1>")
        got = bl.security_entries_for(repo_security_profiles(d)["profiles"])
        self.assertEqual(len(got), 3)

    def test_standards_data_is_honest_about_unverified_versions(self):
        data = json.load(open(os.path.join(ROOT, "vault/knowledge_base/security_standards/standards.json")))
        by = {s["id"]: s for s in data["standards"]}
        self.assertEqual(by["owasp-asvs"]["version"], "5.0.0")
        self.assertEqual(by["nist-ssdf"]["version"], "1.1")
        self.assertEqual(by["cwe"]["version"], "UNVERIFIED")
        for s in data["standards"]:
            self.assertTrue(s["url"].startswith("https://") and s["verification"])


if __name__ == "__main__":
    unittest.main()
