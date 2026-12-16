"""V-KAH-*: the KobiMCP activation UserPromptSubmit hook, driven as the dispatcher drives it (stdin JSON -> stdout)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

PP = Path(__file__).resolve().parents[1]
HOOK = PP / "tools" / "kobimcp_activation_prompt.py"
DISPATCHER = Path.home() / ".claude" / "hooks" / "hook-dispatcher.js"


class KobimcpActivationHook(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = Path(self.tmp.name) / "state"
        self.cwd = Path(self.tmp.name) / "proj"   # not a git tree: surface evidence is empty
        self.cwd.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def drive(self, prompt, sid="s1", env_extra=None, cwd=None):
        env = dict(os.environ, CPP_KOBIMCP_ACTIVATION_STATE=str(self.state))
        env.pop("CPP_ACTIVATION_DEPTH", None)
        env.pop("CPP_KOBIMCP_ACTIVATION", None)
        env.update(env_extra or {})
        payload = {"prompt": prompt, "session_id": sid, "cwd": str(cwd or self.cwd)}
        t0 = time.time()
        r = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload), capture_output=True,
                           text=True, env=env, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip(), time.time() - t0

    def ctx(self, out):
        return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""

    def test_seo_prompt_activates_seo_audit(self):
        out, _ = self.drive("haz una auditoria seo del sitemap y el canonical de la web del cliente")
        self.assertIn("kobimcp_seo_audit", self.ctx(out))
        self.assertIn("mcp__kobimcp__seo_audit", self.ctx(out))

    def test_geo_aeo_prompts_activate(self):
        for i, p in enumerate(["haz una auditoria GEO y AEO de la web de la inmobiliaria",
                               "mejora la visibilidad en AI Overviews y ChatGPT de la web"]):
            out, _ = self.drive(p, sid="geo%d" % i)
            self.assertIn("kobimcp_seo_audit", self.ctx(out), p)

    def test_control_geolocation_is_not_geo(self):
        out, _ = self.drive("activa la geolocalizacion en la app del movil")
        self.assertEqual(out, "")

    def test_control_unrelated_prompt_is_silent(self):
        out, _ = self.drive("arregla el bug del boton de login en la app de android")
        self.assertEqual(out, "")

    def test_second_identical_prompt_is_not_reannounced(self):
        p = "audit the site for seo: sitemap, robots.txt and hreflang"
        first, _ = self.drive(p)
        second, _ = self.drive(p)
        self.assertTrue(first)
        self.assertEqual(second, "")

    def test_kill_switch(self):
        out, _ = self.drive("seo audit of the sitemap", env_extra={"CPP_KOBIMCP_ACTIVATION": "off"})
        self.assertEqual(out, "")

    def test_recursion_guard(self):
        out, _ = self.drive("seo audit of the sitemap", env_extra={"CPP_ACTIVATION_DEPTH": "1"})
        self.assertEqual(out, "")

    def test_changed_surface_alone_activates(self):
        repo = Path(self.tmp.name) / "repo"
        (repo / "src" / "seo").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        (repo / "src" / "seo" / "audit.ts").write_text("x", encoding="utf-8")
        out, _ = self.drive("sigue con lo de antes por favor", cwd=repo)
        self.assertIn("kobimcp_seo_audit", self.ctx(out))
        self.assertIn("changed files", self.ctx(out))

    def test_garbage_stdin_fails_open(self):
        r = subprocess.run([sys.executable, str(HOOK)], input="{not json", capture_output=True, text=True,
                           env=dict(os.environ, CPP_KOBIMCP_ACTIVATION_STATE=str(self.state)), timeout=30)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_fast_enough_for_the_chain(self):
        _, dt = self.drive("seo audit of the sitemap and canonical tags")
        self.assertLess(dt, 6.0)   # dispatcher member timeout

    def test_registered_in_prompt_chain(self):
        src = DISPATCHER.read_text(encoding="utf-8")
        chain = src.split("'UserPromptSubmit-chain': [", 1)[1].split("],", 1)[0]
        self.assertIn("tools/kobimcp_activation_prompt.py", chain)


if __name__ == "__main__":
    unittest.main()
