"""Boss 直聘 adapter (mucsbr/mcp-bosszp FastMCP server).
Tools exposed by that server: login_full_auto, get_recommend_jobs_tool,
greet_boss_tool. Point BOSS_MCP_URL at the running FastMCP HTTP endpoint.

High-risk channel: greet/leave-wechat is forced through the human-in-loop gate
by policy. `send` performs greet_boss_tool only after approval.
"""
import os, json
from .base import BaseAdapter, NotConfigured
try:
    import requests
except Exception:
    requests = None

class BossAdapter(BaseAdapter):
    name = "boss"
    def __init__(self, url=None):
        self.url = url or os.getenv("BOSS_MCP_URL", "")  # e.g. http://node-b:8000

    def _call(self, tool, args):
        if not (self.url and requests):
            raise NotConfigured("set BOSS_MCP_URL to the running mcp-bosszp server")
        # FastMCP streamable-http tools/call (JSON-RPC); contract may need tuning per version.
        body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": tool, "arguments": args}}
        r = requests.post(self.url.rstrip("/") + "/mcp", json=body, timeout=60)
        r.raise_for_status()
        return r.json()

    def search(self, query="", location="", limit=20):
        data = self._call("get_recommend_jobs_tool",
                          {"page": 1, "experience": "三到五年", "job_type": "全职", "salary": "20-50k"})
        jobs = []
        # parse tolerant of shape
        items = data.get("result") or data.get("jobs") or []
        if isinstance(items, dict):
            items = items.get("jobs", [])
        for j in items[:limit]:
            jobs.append(self.make_job("boss", j.get("jobName") or j.get("title",""),
                        j.get("brandName") or j.get("company",""), j.get("cityName", location),
                        j.get("salaryDesc",""), j.get("url",""), j.get("jobLabels","") and
                        " ".join(j.get("jobLabels", [])), ext_id=str(j.get("securityId") or j.get("encryptJobId","")),
                        raw=j))
        return jobs

    def send(self, payload):
        # greet HR — only reached after human approval (policy gate)
        sid = payload.get("security_id"); jid = payload.get("job_id")
        if not (sid and jid):
            return {"note": "boss greet needs security_id+job_id from the job raw payload",
                    "message": payload.get("message","")}
        return self._call("greet_boss_tool", {"security_id": sid, "job_id": jid})
