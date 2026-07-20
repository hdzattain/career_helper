"""MCP server — expose career_helper to Claude Desktop / any MCP client.
Run:  python -m career_helper.mcp.server   (needs `mcp` / fastmcp, see requirements)
Tools: discover, score, shortlist, tailor, outreach, approve, prep, research,
bootstrap, status. The hybrid gate still applies — high-risk outreach returns a
pending action_id you approve explicitly.
"""
import json
try:
    from mcp.server.fastmcp import FastMCP
except Exception as e:  # pragma: no cover
    raise SystemExit("Install MCP deps:  pip install 'mcp[cli]'  (or fastmcp)\n" + str(e))

from ..app import App

mcp = FastMCP("career_helper")
_app = None
def core():
    global _app
    if _app is None:
        _app = App()
        if not _app.store.get_kv("seeded"):
            _app.bootstrap_seed()
    return _app

@mcp.tool()
def discover(channel: str = "mock", query: str = "AI 大模型", location: str = "") -> str:
    """Discover jobs from a channel adapter (mock/headhunter/boss/liepin/jobsdb/offertoday)."""
    jobs = core().orch.discover(channels=[channel], query=query, location=location)
    return json.dumps([{"id": j.id, "title": j.title, "company": j.company} for j in jobs], ensure_ascii=False)

@mcp.tool()
def score() -> str:
    """Score every stored job against your profile + targets. Returns top 10."""
    ms = core().orch.score_all()
    return json.dumps([{"job": m.job_id, "score": m.score, "variant": m.recommended_variant,
                        "reasons": m.reasons} for m in ms[:10]], ensure_ascii=False)

@mcp.tool()
def shortlist(threshold: float = 60.0, limit: int = 10) -> str:
    """Return jobs scoring at/above threshold."""
    return json.dumps(core().orch.shortlist(threshold=threshold, limit=limit), ensure_ascii=False)

@mcp.tool()
def tailor(job_id: str) -> str:
    """Tailor the recommended resume variant to a job; returns the saved path."""
    return json.dumps({"resume": core().orch.tailor_for(job_id)}, ensure_ascii=False)

@mcp.tool()
def outreach(job_id: str, channel: str = "headhunter") -> str:
    """Draft/queue/send outreach per the channel's hybrid policy. High-risk → pending action_id."""
    return json.dumps(core().orch.outreach(job_id, channel), ensure_ascii=False)

@mcp.tool()
def approve(action_id: str) -> str:
    """Approve a queued outreach action (human-in-loop gate)."""
    return json.dumps(core().orch.approve(action_id), ensure_ascii=False)

@mcp.tool()
def prep(topic: str = "", query: str = "", company: str = "", limit: int = 10) -> str:
    """Retrieve interview questions from your bank (topic: Agent方向 / RAG)."""
    a = core()
    qs = a.interview.search(query=query, topic=topic or None, company=company or None, limit=limit)
    return json.dumps([{"topic": q.topic, "q": q.question, "a": q.answer} for q in qs], ensure_ascii=False)

@mcp.tool()
def research(company: str, role: str = "") -> str:
    """Research a company (background → interview prep & outreach)."""
    return json.dumps(core().research.research(company, role), ensure_ascii=False)

@mcp.tool()
def bootstrap(job_id: str) -> str:
    """Scaffold a new role-adapted portfolio project to fill a JD gap."""
    job = core().store.get_job(job_id)
    if not job:
        return json.dumps({"error": "job not found; discover first"})
    base, plan = core().bootstrapper.scaffold(job)
    return json.dumps({"scaffolded": base, "plan": plan}, ensure_ascii=False)

@mcp.tool()
def status() -> str:
    """Current progress stats + recent events."""
    s = core().store
    return json.dumps({"stats": s.stats(), "recent": s.recent_events(10)}, ensure_ascii=False)

if __name__ == "__main__":
    mcp.run()
