"""UWSRE phase 5: the security baseline reaches a neutral prompt from repo EVIDENCE, per session."""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from modules.gsd_x import cli  # noqa: E402

REPOS = os.path.join(ROOT, "tests", "fixtures", "uwsre", "repos")
NEUTRAL = "Please continue with the next task for this project."


class Activation(unittest.TestCase):
    def setUp(self):
        self.state = tempfile.mkdtemp(prefix="uwsre-act-")
        self._old = os.environ.get("CPP_TOWER_STATE_DIR")
        os.environ["CPP_TOWER_STATE_DIR"] = self.state

    def tearDown(self):
        if self._old is None:
            os.environ.pop("CPP_TOWER_STATE_DIR", None)
        else:
            os.environ["CPP_TOWER_STATE_DIR"] = self._old
        shutil.rmtree(self.state, ignore_errors=True)

    def block(self, prompt, repo, sid="s1"):
        return cli.family_block(prompt, {"session_id": sid, "cwd": os.path.join(REPOS, repo)})

    def test_neutral_prompt_in_web_repo_gets_security_entries(self):
        out = self.block(NEUTRAL, "web_app")
        self.assertIn("web_surface-sec-", out)
        self.assertIn("repo:", out)

    def test_neutral_prompt_in_plain_library_gets_nothing(self):
        self.assertEqual(self.block(NEUTRAL, "plain_library"), "")

    def test_anti_trigger_in_prompt_vetoes_repo_route(self):
        self.assertNotIn("web_surface", self.block("port this wii homebrew thing", "web_app"))

    def test_each_new_session_is_offered_again(self):
        # a delegated subagent or a rotated context is a new session id: it is not silenced by the first one
        self.assertIn("web_surface-sec-", self.block(NEUTRAL, "web_app", "parent"))
        self.assertIn("web_surface-sec-", self.block(NEUTRAL, "web_app", "child"))

    def test_offers_are_capped_per_session(self):
        outs = [self.block(NEUTRAL, "web_app", "cap") for _ in range(cli.MAX_OFFERS + 1)]
        self.assertTrue(all(outs[:cli.MAX_OFFERS]))
        self.assertEqual(outs[-1], "")

    def test_missing_cwd_and_kill_switch_never_raise(self):
        self.assertEqual(cli.family_block(NEUTRAL, {"session_id": "x", "cwd": "/nonexistent-uwsre"}), "")
        os.environ[cli.FAMILY_SWITCH] = "off"
        try:
            self.assertEqual(self.block(NEUTRAL, "web_app", "off"), "")
        finally:
            os.environ.pop(cli.FAMILY_SWITCH, None)

    def _tmp_repo(self, files):
        d = tempfile.mkdtemp(prefix="uwsre-repo-")
        self.addCleanup(shutil.rmtree, d, True)
        for name, body in files.items():
            with open(os.path.join(d, name), "w") as fh:
                fh.write(body)
        return d

    def test_index_html_only_repo_gets_security_entries(self):
        d = self._tmp_repo({"index.html": "<!doctype html><html><body><form action='/x'></form></body></html>"})
        out = cli.family_block(NEUTRAL, {"session_id": "h1", "cwd": d})
        self.assertIn("web_surface-sec-", out)

    def test_flask_login_repo_gets_security_entries(self):
        d = self._tmp_repo({"app.py": "from flask import Flask, session\napp = Flask(__name__)\n"
                                      "@app.route('/login', methods=['POST'])\ndef login():\n    return 'ok'\n",
                            "requirements.txt": "flask\n"})
        out = cli.family_block(NEUTRAL, {"session_id": "f1", "cwd": d})
        self.assertIn("web_surface-sec-", out)

    def test_anti_trigger_vetoes_profile_route(self):
        d = self._tmp_repo({"index.html": "<html><body></body></html>"})
        out = cli.family_block("port this wii homebrew thing", {"session_id": "v1", "cwd": d})
        self.assertNotIn("web_surface", out)


if __name__ == "__main__":
    unittest.main()
