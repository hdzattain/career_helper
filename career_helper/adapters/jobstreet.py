"""JobsDB / Jobstreet adapter via Apify actor (bovi/jobstreet-jobs-scraper).
Covers Hong Kong + SEA. Uses Apify run-sync REST API with APIFY_TOKEN.
"""
import os
from .base import BaseAdapter, NotConfigured
try:
    import requests
except Exception:
    requests = None

ACTOR = "bovi~jobstreet-jobs-scraper"

class JobstreetAdapter(BaseAdapter):
    name = "jobstreet"
    def __init__(self, token=None, country="hk"):
        self.token = token or os.getenv("APIFY_TOKEN", "")
        self.country = country
    def search(self, query="", location="hk", limit=20):
        if not (self.token and requests):
            raise NotConfigured("set APIFY_TOKEN to use the Apify jobstreet/jobsdb scraper")
        url = f"https://api.apify.com/v2/acts/{ACTOR}/run-sync-get-dataset-items?token={self.token}"
        payload = {"queries": [query or "AI"], "country": (location or self.country)[:2].lower(),
                   "maxItems": limit}
        r = requests.post(url, json=payload, timeout=120)
        r.raise_for_status()
        out = []
        for j in r.json()[:limit]:
            sal = j.get("salary") or ""
            if isinstance(sal, dict):
                sal = f"{sal.get('min','')}-{sal.get('max','')} {sal.get('currency','')}"
            out.append(self.make_job("jobstreet", j.get("title",""), j.get("company",""),
                       j.get("location", location), str(sal), j.get("url") or j.get("applyUrl",""),
                       j.get("description","") or j.get("teaser",""), ext_id=j.get("id"), raw=j))
        return out
