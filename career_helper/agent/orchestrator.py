"""The agent loop: discover → score → shortlist → tailor → (gate) outreach → log.
Per-channel hybrid policy decides execute-vs-queue. Everything is written to the
memory store so progress is always recoverable and visible on the dashboard.
"""
import uuid, time
from ..core.models import Application, ActionItem, Contact
from .policy import Policy, Decision

def _id(prefix): return f"{prefix}-{uuid.uuid4().hex[:8]}"

class Orchestrator:
    def __init__(self, store, config, profile, matcher, tailor, adapters, llm=None,
                 interview=None, researcher=None, bootstrapper=None):
        self.store = store; self.cfg = config; self.profile = profile
        self.matcher = matcher; self.tailor = tailor; self.adapters = adapters
        self.llm = llm; self.policy = Policy(config, store)
        self.interview = interview; self.researcher = researcher; self.bootstrapper = bootstrapper

    # ---------- pipeline stages
    def discover(self, channels=None, query="AI 大模型", location="", limit=20):
        channels = channels or list(self.adapters.keys())
        found = []
        for ch in channels:
            ad = self.adapters.get(ch)
            if not ad:
                continue
            if ch in self.cfg.channel_names() and not self.cfg.channel_enabled(ch):
                continue
            try:
                jobs = ad.search(query=query, location=location, limit=limit)
            except Exception as e:
                self.store.log_event("discover_error", {"channel": ch, "error": str(e)})
                continue
            for j in jobs:
                self.store.upsert_job(j)
                found.append(j)
            self.store.log_event("discover", {"channel": ch, "count": len(jobs)})
        return found

    def score_all(self, min_score=0.0):
        results = []
        for j in self.store.list_jobs():
            m = self.matcher.score(j)
            self.store.upsert_job(j)            # persist salary parse
            self.store.add_match(m)
            if m.score >= min_score:
                results.append(m)
        results.sort(key=lambda m: m.score, reverse=True)
        return results

    def shortlist(self, threshold=60.0, limit=10):
        return [m for m in self.store.top_matches(limit=limit*3)
                if m["score"] >= threshold][:limit]

    def tailor_for(self, job_id):
        job = self.store.get_job(job_id); m = self.store.get_match(job_id)
        if not job: return None
        variant = m.recommended_variant if m else "en_ai_manager"
        md = self.tailor.tailor(job, variant, m)
        path = self.tailor.save(job, md)
        app = Application(id=_id("app"), job_id=job_id, channel="", status="tailored",
                          resume_variant=variant, notes=f"resume:{path}")
        self.store.upsert_application(app)
        self.store.log_event("tailor", {"job": job_id, "variant": variant, "path": path})
        return path

    # ---------- outreach with hybrid gate
    def outreach(self, job_id, channel):
        job = self.store.get_job(job_id); m = self.store.get_match(job_id)
        if not job: return {"error": "job not found"}
        reasons = "; ".join((m.reasons[:3] if m else []))
        msg = self.cfg.outreach_template().format(
            years=self.profile.years, job_title=job.title,
            match_reasons=reasons or "方向匹配", wechat=self.profile.wechat or "<your-wechat>")
        kind = "greet" if channel == "boss" else "outreach"
        decision, why = self.policy.decide(channel, kind=kind)
        action = ActionItem(id=_id("act"), kind=kind, channel=channel, job_id=job_id,
                            payload={"message": msg, "job_title": job.title,
                                     "company": job.company, "url": job.url})
        if decision == Decision.SKIP:
            self.store.log_event("outreach_skip", {"job": job_id, "channel": channel, "why": why})
            return {"decision": decision, "why": why}
        if decision == Decision.EXECUTE:
            res = self._send(action)
            action.status = "sent"
            self.store.enqueue_action(action)
            self.store.log_event("outreach_sent", {"job": job_id, "channel": channel, "res": res})
            return {"decision": decision, "why": why, "result": res}
        # QUEUE → wait for human approval
        action.status = "pending"
        self.store.enqueue_action(action)
        self.store.log_event("outreach_queued", {"job": job_id, "channel": channel, "why": why})
        return {"decision": decision, "why": why, "action_id": action.id, "message": msg}

    def approve(self, action_id):
        a = self.store.get_action(action_id)
        if not a: return {"error": "action not found"}
        if a.status != "pending": return {"error": f"action status={a.status}"}
        res = self._send(a)
        self.store.update_action(action_id, "sent")
        self.store.log_event("approved_sent", {"action": action_id, "res": res})
        return {"ok": True, "result": res}

    def reject(self, action_id):
        self.store.update_action(action_id, "rejected")
        return {"ok": True}

    def _send(self, action: ActionItem):
        ad = self.adapters.get(action.channel)
        if ad and hasattr(ad, "send"):
            try:
                out = ad.send(action.payload)
            except Exception as e:
                out = {"error": str(e)}
        else:
            out = {"stub": f"[{action.channel}] would send: {action.payload.get('message','')[:60]}..."}
        # record contact (e.g. headhunter / HR)
        self.store.add_contact(Contact(id=_id("ct"), name=action.payload.get("company", "?"),
                                       channel=action.channel, company=action.payload.get("company", ""),
                                       handle=action.payload.get("url", ""), notes=action.kind))
        return out

    # ---------- one-shot pipeline
    def run_pipeline(self, channels=None, query="AI 大模型", location="", threshold=60.0,
                     topn=5, outreach_channel="headhunter"):
        self.discover(channels=channels, query=query, location=location)
        self.score_all()
        short = self.shortlist(threshold=threshold, limit=topn)
        out = []
        for row in short:
            jid = row["job_id"]
            path = self.tailor_for(jid)
            r = self.outreach(jid, outreach_channel)
            out.append({"job": jid, "title": row.get("title"), "company": row.get("company"),
                        "score": row["score"], "resume": path, "outreach": r})
        self.store.log_event("pipeline", {"shortlisted": len(short), "channel": outreach_channel})
        return out
