"""Interview question bank — personal + web + company-specific.
Loads the seeded JSONL (your 候选人考察题库) into the store, supports retrieval,
and can generate company-specific prep questions via the LLM (or offline template).
"""
import os, json
from ..core.models import InterviewQuestion
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class InterviewBank:
    def __init__(self, store, llm=None):
        self.store = store; self.llm = llm

    def load_seed(self, path="data/interview_bank/seed_personal.jsonl"):
        full = path if os.path.isabs(path) else os.path.join(ROOT, path)
        n = 0
        if not os.path.exists(full):
            return 0
        with open(full, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                d = json.loads(line)
                self.store.add_question(InterviewQuestion(
                    id=d["id"], topic=d.get("topic", "General"), question=d["question"],
                    answer=d.get("answer", ""), company=d.get("company"),
                    difficulty=d.get("difficulty", "core"), tags=d.get("tags", []),
                    source=d.get("source", "personal")))
                n += 1
        return n

    def search(self, query="", topic=None, company=None, limit=20):
        return self.store.search_questions(query=query, topic=topic, company=company, limit=limit)

    def add(self, q: InterviewQuestion):
        self.store.add_question(q)

    def generate_company_questions(self, company, role, intel="", n=8):
        """Produce company-specific questions. LLM if online, else templated from topics."""
        if self.llm and self.llm.online:
            sys = "You are a senior interviewer. Generate sharp, role-specific interview questions with brief model answers. Output JSONL with keys question, answer, topic."
            usr = f"Company: {company}\nRole: {role}\nCompany intel: {intel}\nProduce {n} questions for an AI/LLM/quant candidate."
            out = self.llm.chat(sys, usr)
            return out
        # offline: synthesize from existing topics + role keywords
        base = self.search(topic="Agent方向", limit=n // 2) + self.search(topic="RAG", limit=n // 2)
        lines = [f"# {company} · {role} — prep set (offline template)"]
        for q in base:
            lines.append(f"- [{q.topic}] {q.question}")
        lines.append("- [公司结合] 针对 " + company + " 业务，你会如何设计该岗位的核心系统？(结合其产品与数据规模)")
        lines.append("- [公司结合] 该岗位最可能的线上故障/瓶颈是什么，你的排查与优化路径？")
        return "\n".join(lines)
