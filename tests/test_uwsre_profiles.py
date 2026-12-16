"""UWSRE phase 3: security profiles derive from tree evidence, both poles."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(__file__), "..")))
from modules.tower.families import repo_security_profiles as rsp  # noqa: E402


def mk(files):
    d = tempfile.mkdtemp()
    for name, body in files.items():
        p = os.path.join(d, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(body)
    return d


def pkg(**deps):
    return json.dumps({"dependencies": deps})


class Profiles(unittest.TestCase):
    def test_empty_dir_is_empty_then_site_is_reclassified(self):
        d = mk({})
        self.assertEqual(rsp(d)["profiles"], [])
        with open(os.path.join(d, "index.html"), "w") as fh:
            fh.write("<html><body>hi</body></html>")
        self.assertEqual(rsp(d)["profiles"], ["web_surface", "web_surface:static"])

    def test_non_web_repo_gets_no_web_controls(self):
        d = mk({"pyproject.toml": "[project]\nname='x'\n", "x/a.py": "print(1)\n"})
        self.assertEqual(rsp(d)["profiles"], ["non_web"])

    def test_static_site_stays_light(self):
        d = mk({"index.html": "<h1>menu</h1>", "style.css": "a{}"})
        self.assertEqual(rsp(d)["profiles"], ["web_surface", "web_surface:static"])

    def test_facets_both_poles(self):
        cases = {
            "forms": {"package.json": pkg(express="4", **{"react-hook-form": "7"})},
            "auth": {"package.json": pkg(express="4", jsonwebtoken="9")},
            "multi_tenant": {"package.json": pkg(express="4"), "db.sql": "ALTER TABLE t ADD tenant_id int;"},
            "uploads": {"package.json": pkg(express="4", multer="1")},
            "integrations": {"package.json": pkg(express="4", stripe="1")},
        }
        for facet, files in cases.items():
            got = rsp(mk(files))["profiles"]
            self.assertIn(f"web_surface:{facet}", got, facet)
            self.assertNotIn("web_surface:static", got, facet)
        plain = rsp(mk({"package.json": pkg(express="4")}))["profiles"]
        for facet in cases:
            self.assertNotIn(f"web_surface:{facet}", plain)

    def test_agentic_and_long_lived(self):
        got = rsp(mk({"requirements.txt": "fastapi\nanthropic\nfhir.resources\n"}))["profiles"]
        self.assertIn("agentic", got)
        self.assertIn("long_lived_confidential", got)
        self.assertIn("web_surface", got)
        self.assertNotIn("agentic", rsp(mk({"requirements.txt": "fastapi\n"}))["profiles"])

    def test_prose_is_not_evidence(self):
        d = mk({"README.md": "stripe tenant_id anthropic HIPAA login form", "main.c": "int main(){}"})
        self.assertEqual(rsp(d)["profiles"], ["non_web"])

    def test_next_config_not_judged_static(self):
        self.assertNotIn("web_surface:static", rsp(mk({"next.config.js": "module.exports={}"}))["profiles"])


if __name__ == "__main__":
    unittest.main()
