"""Offline mock adapter — reads data/seed_jobs.json. Lets the whole pipeline run
and be tested with zero network/credentials."""
import os, json
from .base import BaseAdapter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class MockAdapter(BaseAdapter):
    name = "mock"
    def __init__(self, path="data/seed_jobs.json"):
        self.path = path if os.path.isabs(path) else os.path.join(ROOT, path)
    def search(self, query="", location="", limit=20):
        with open(self.path, encoding="utf-8") as f:
            rows = json.load(f)
        out = []
        for r in rows[:limit]:
            out.append(self.make_job("mock", r["title"], r.get("company",""),
                       r.get("location",""), r.get("salary_text",""), r.get("url",""),
                       r.get("description",""), ext_id=r.get("id")))
        return out
    def send(self, payload):
        return {"sent_via": "mock", "preview": payload.get("message","")[:80]}
