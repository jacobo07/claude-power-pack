"""ACT-ROUTE-01/02: activation extends applicability; re-evaluation, abstention, dedupe, recursion."""
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from modules.capability_runtime import activation as A  # noqa: E402
from modules.capability_runtime.contract import load_contracts  # noqa: E402

CS = ROOT / "vault" / "capability_runtime" / "contracts"
KOBI = {"kobimcp_seo_audit", "kobimcp_blog_gates", "kobimcp_flow_retrieval"}
KOBI_ALL = KOBI | {"kobimcp_page_audit_url", "kobimcp_evidence_router", "kobimcp_demand_import",
                   "kobimcp_opportunity_engines", "kobimcp_technical_reality", "kobimcp_ai_citation_import"}


def run(prompt, paths=(), st=None):
    return A.decide(prompt, list(paths), st or A.ActivationState(), contracts_dir=CS)


class T(unittest.TestCase):
    def setUp(self):
        os.environ.pop(A.DEPTH_ENV, None)

    def test_intent_activates_seo(self):
        d, _ = run("please run a site audit and check the sitemap and hreflang")
        self.assertIn("kobimcp_seo_audit", d.active)
        self.assertEqual(d.action, "activate")

    def test_changed_surface_alone_activates(self):
        d, _ = run("continue with the next step", ["src/seo/auditors.ts"])
        self.assertIn("kobimcp_seo_audit", d.active)
        self.assertIn("kobimcp_seo_audit", d.surfaces)

    def test_unrelated_prompt_does_not_activate_kobimcp_caps(self):
        d, _ = run("refactor the billing invoice rounding helper in the python service")
        self.assertFalse(KOBI & set(d.active))

    def test_abstain_short_prompt_no_signal(self):
        d, st = run("ok")
        self.assertEqual(d.action, "abstain")
        self.assertEqual(st.evals, 0)

    def test_anti_trigger_vetoes_even_with_surface(self):
        d, _ = run("fix a typo in the seo module", ["src/seo/audit.ts"])
        self.assertNotIn("kobimcp_seo_audit", d.active)

    def test_unchanged_is_not_reevaluated(self):
        d1, s1 = run("seo audit of the site", ["src/seo/a.ts"])
        d2, s2 = run("seo audit of the site", ["src/seo/a.ts", "src/seo/b.ts"], s1)
        self.assertEqual(d2.action, "unchanged")
        self.assertEqual(s2.evals, s1.evals)

    def test_material_diff_reevaluates_and_dedupes(self):
        d1, s1 = run("seo audit of the site", ["src/seo/a.ts"])
        d2, s2 = run("seo audit of the site", ["src/seo/a.ts", "src/writing/editorial.ts"], s1)
        self.assertEqual(s2.evals, s1.evals + 1)
        self.assertIn("kobimcp_blog_gates", d2.new)
        self.assertNotIn("kobimcp_seo_audit", d2.new)
        self.assertIn("kobimcp_seo_audit", d2.active)

    def test_recursion_guard(self):
        os.environ[A.DEPTH_ENV] = "1"
        d, _ = run("seo audit of the site", ["src/seo/a.ts"])
        self.assertEqual(d.action, "abstain")
        self.assertIn("recursion", d.reason)

    def test_recursion_guard_unparseable_depth_is_nested(self):
        os.environ[A.DEPTH_ENV] = "garbage"
        d, _ = run("seo audit of the site")
        self.assertEqual(d.action, "abstain")

    def test_eval_ceiling(self):
        d, _ = run("seo audit of the site", st=A.ActivationState(evals=A.MAX_EVALS_PER_SESSION))
        self.assertEqual(d.action, "abstain")

    def test_fail_open_on_corrupt_surface_map(self):
        p = ROOT / "tmp_bad_surfaces.json"
        p.write_text("{not json")
        try:
            d, _ = A.decide("seo audit of the site", [], A.ActivationState(),
                            contracts_dir=CS, surfaces_path=p)
            self.assertIn(d.action, ("abstain", "activate", "unchanged"))
        finally:
            p.unlink()

    def test_existing_engine_still_decides_for_estate_contracts(self):
        from modules.capability_runtime.applicability import MissionContext, compile_stack
        real = load_contracts()
        self.assertTrue(real)
        s = compile_stack(MissionContext(description="refactor the api plan and integrate import"),
                          contracts=real)
        self.assertIn("premise_verification", s["activate"] + s["dormant"] + list(s["blocked"]))

    def test_ignore_phrase_masks_repo_name(self):
        d, _ = run("commit the changes in the GEO-audit repo")
        self.assertFalse(KOBI & set(d.active))
        d2, _ = run("do a GEO review of the off-plan guide")   # positive control: bare GEO still counts
        self.assertIn("kobimcp_seo_audit", d2.active)

    def test_generic_words_no_longer_trigger(self):
        for p in ("draft an email to Maria about the case", "run the kb build script again",
                  "audit the token usage of this session", "reduce this matrix to canonical form"):
            d, _ = run(p)
            self.assertFalse(KOBI & set(d.active), p)

    def test_hints_for_new_caps(self):
        h = A.hints_for(["kobimcp_seo_audit", "unknown_cap"], A.load_surfaces())
        self.assertIn("seo_audit", h["kobimcp_seo_audit"])
        self.assertNotIn("unknown_cap", h)

    def test_hook_fail_open_on_bad_stdin(self):
        import subprocess
        r = subprocess.run([sys.executable, str(ROOT / "hooks" / "capability_activation_hook.py")],
                           input="{not json", capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "")

    def test_hook_announces_only_owned_caps(self):
        import json, subprocess
        hook = str(ROOT / "hooks" / "capability_activation_hook.py")
        ev = {"prompt": "run the test suite and commit the result", "session_id": "ut-owned-caps", "cwd": str(ROOT)}
        sp = Path.home() / ".claude" / "state" / "activation" / "ut-owned-caps.json"
        try:
            r = subprocess.run([sys.executable, hook], input=json.dumps(ev), capture_output=True, text=True, timeout=60)
            self.assertEqual(r.stdout.strip(), "", r.stdout)       # cost_routing may activate; it is not announced
            ev["prompt"] = "run a seo audit of the home page"     # positive control: an owned cap is announced
            r = subprocess.run([sys.executable, hook], input=json.dumps(ev), capture_output=True, text=True, timeout=60)
            self.assertIn("kobimcp_seo_audit", r.stdout)
            self.assertNotIn("cost_routing", r.stdout)
        finally:
            if sp.exists():
                sp.unlink()

    def test_owned_file_alone_is_sufficient(self):
        d, _ = run("continue", ["src/evidence/provider-table.ts"])
        self.assertIn("kobimcp_evidence_router", d.active)

    def test_owned_phrase_alone_is_sufficient_and_anti_still_vetoes(self):
        d, _ = run("find striking distance keywords we could push")
        self.assertIn("kobimcp_opportunity_engines", d.active)
        d2, _ = run("fix a typo in the striking distance notes", ["src/seo/striking-distance.ts"])
        self.assertFalse(KOBI_ALL & set(d2.active))

    def test_generic_seo_prompt_does_not_surface_phase9_caps(self):
        d, _ = run("run a seo audit of the home page")
        self.assertEqual(sorted(KOBI_ALL & set(d.active)), ["kobimcp_flow_retrieval", "kobimcp_seo_audit"])

    def test_phrase_shift_is_material(self):
        _, s1 = run("find striking distance queries for the pricing section")
        d2, _ = run("now do the lighthouse lab run on the checkout page", st=s1)
        self.assertEqual(d2.action, "activate")
        self.assertIn("kobimcp_technical_reality", d2.new)

    def test_estate_contract_relevance_unchanged(self):
        from modules.capability_runtime.applicability import MissionContext, compile_stack
        real = load_contracts()
        text = "run the test suite and commit the result"
        base = compile_stack(MissionContext(description=text), contracts=real)["activate"]
        d, _ = run(text)
        self.assertEqual(sorted(set(d.active) - KOBI_ALL), sorted(set(base) - KOBI_ALL))

    def test_negative_control_glob_does_not_overmatch(self):
        h = A.surface_hits(["src/seoul/x.ts", "docs/src/seo/x.ts"], A.load_surfaces())
        self.assertNotIn("kobimcp_seo_audit", h)


if __name__ == "__main__":
    unittest.main()
