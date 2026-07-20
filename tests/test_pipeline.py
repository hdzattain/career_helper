import os, tempfile, unittest
from career_helper.app import App

class TestPipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False, dir="/tmp").name
        self.app = App(db=self.tmp)
        self.app.bootstrap_seed()
    def tearDown(self):
        os.unlink(self.tmp)

    def test_seed_loaded(self):
        self.assertGreater(self.app.store.count_questions(), 50)

    def test_score_discriminates(self):
        self.app.orch.discover(channels=["mock"])
        ms = self.app.orch.score_all()
        by = {m.job_id: m.score for m in ms}
        # frontend outsourcing must be near zero; AI/quant high
        lo = min(by.values()); hi = max(by.values())
        self.assertLess(lo, 20)
        self.assertGreater(hi, 80)

    def test_variant_selection(self):
        self.app.orch.discover(channels=["mock"])
        self.app.orch.score_all()
        # a quant role should map to zh_quant
        for j in self.app.store.list_jobs():
            if "quant" in (j.title + j.description).lower():
                self.assertEqual(self.app.store.get_match(j.id).recommended_variant, "zh_quant")

    def test_gate_auto_vs_human(self):
        self.app.orch.discover(channels=["mock"]); self.app.orch.score_all()
        jid = self.app.orch.shortlist(threshold=60, limit=1)[0]["job_id"]
        # headhunter = auto -> execute
        r1 = self.app.orch.outreach(jid, "headhunter")
        self.assertEqual(r1["decision"], "execute")
        # boss = human_in_loop -> queue
        r2 = self.app.orch.outreach(jid, "boss")
        self.assertEqual(r2["decision"], "queue")
        # approve the queued boss action
        res = self.app.orch.approve(r2["action_id"])
        self.assertTrue(res.get("ok"))
        self.assertEqual(self.app.store.get_action(r2["action_id"]).status, "sent")

    def test_pipeline_produces_resumes(self):
        out = self.app.orch.run_pipeline(channels=["mock"], threshold=60, outreach_channel="headhunter")
        self.assertGreaterEqual(len(out), 3)
        self.assertTrue(all(o["resume"] for o in out))

    def test_bootstrap_project(self):
        self.app.orch.discover(channels=["mock"]); self.app.orch.score_all()
        jid = [j.id for j in self.app.store.list_jobs() if "quant" in (j.title+j.description).lower()][0]
        base, plan = self.app.bootstrapper.scaffold(self.app.store.get_job(jid))
        self.assertTrue(os.path.isdir(base))
        self.assertEqual(plan["template"], "quant")

if __name__ == "__main__":
    unittest.main()
