"""mergedao/mcp-jobs adapter (猎聘/Boss/智联/51job aggregation, TypeScript MCP).
Run the MCP as an HTTP gateway and point MCP_JOBS_URL at it, or wrap `npx -y
mcp-jobs` with an MCP client. Falls back to NotConfigured so the app still runs.
"""
import os
from .base import BaseAdapter, NotConfigured
try:
    import requests
except Exception:
    requests = None

class McpJobsAdapter(BaseAdapter):
    name = "mcp_jobs"
    def __init__(self, url=None):
        self.url = url or os.getenv("MCP_JOBS_URL", "")
    def search(self, query="", location="", limit=20):
        if not (self.url and requests):
            raise NotConfigured("set MCP_JOBS_URL to an mcp-jobs HTTP gateway (wrap `npx -y mcp-jobs`)")
        # Expected gateway contract: GET {url}/search?q=&city=&limit=
        r = requests.get(self.url.rstrip("/") + "/search",
                         params={"q": query, "city": location, "limit": limit}, timeout=30)
        r.raise_for_status()
        out = []
        for j in r.json().get("jobs", []):
            out.append(self.make_job("mcp_jobs", j.get("title",""), j.get("company",""),
                       j.get("city", location), j.get("salary",""), j.get("url",""),
                       j.get("description",""), ext_id=j.get("id"), raw=j))
        return out
