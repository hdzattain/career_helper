"""Adapter interface. Every channel normalizes to JobPosting and (optionally)
implements send() for outreach. Real adapters degrade gracefully when their
credentials/services are not configured, so the system always runs.
"""
import hashlib
from ..core.models import JobPosting

class NotConfigured(Exception):
    pass

class BaseAdapter:
    name = "base"
    def search(self, query="", location="", limit=20):
        raise NotImplementedError
    def send(self, payload):  # outreach (optional)
        return {"stub": f"[{self.name}] send not implemented", "payload": payload}

    @staticmethod
    def make_job(source, title, company="", location="", salary_text="", url="",
                 description="", ext_id=None, raw=None):
        base = ext_id or url or (title + company + location)
        jid = f"{source}-" + hashlib.sha1(base.encode("utf-8")).hexdigest()[:10]
        return JobPosting(id=jid, source=source, title=title, company=company,
                          location=location, salary_text=salary_text, url=url,
                          description=description, raw=raw or {})
