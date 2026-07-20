import os, tempfile, unittest
from career_helper.core.util import parse_salary_to_usd_year as P
from career_helper.core.store import Store
from career_helper.core.models import JobPosting, InterviewQuestion, ActionItem

class TestSalary(unittest.TestCase):
    def test_rmb_range_binds_unit(self):
        lo, hi = P("70-110K·16薪")
        self.assertLess(lo, hi)
        self.assertGreater(hi, 200000)        # 110k*16/7.2 ~ 244k
    def test_usd(self):
        self.assertEqual(P("USD 180-260k"), (180000, 260000))
    def test_low_rmb(self):
        lo, hi = P("20-30K")
        self.assertLess(hi, 60000)
    def test_none(self):
        self.assertIsNone(P(""))

class TestStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False, dir="/tmp").name
        self.s = Store(self.tmp)
    def tearDown(self):
        os.unlink(self.tmp)
    def test_job_roundtrip(self):
        j = JobPosting(id="x1", source="t", title="LLM Eng", company="ACME")
        self.s.upsert_job(j)
        self.assertEqual(self.s.get_job("x1").title, "LLM Eng")
        self.assertEqual(len(self.s.list_jobs()), 1)
    def test_question_search(self):
        self.s.add_question(InterviewQuestion(id="q1", topic="RAG", question="什么是RAG?", answer="检索增强生成"))
        self.assertEqual(len(self.s.search_questions(query="RAG")), 1)
        self.assertEqual(self.s.count_questions(), 1)
    def test_action_queue(self):
        a = ActionItem(id="a1", kind="outreach", channel="boss", job_id="x1")
        self.s.enqueue_action(a)
        self.assertEqual(len(self.s.list_actions(status="pending")), 1)
        self.s.update_action("a1", "sent")
        self.assertEqual(len(self.s.list_actions(status="pending")), 0)

if __name__ == "__main__":
    unittest.main()
