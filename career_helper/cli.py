"""career_helper CLI — stdlib argparse, runs offline.

Examples:
  python -m career_helper.cli init
  python -m career_helper.cli pipeline --channel mock --outreach headhunter
  python -m career_helper.cli status
  python -m career_helper.cli actions
  python -m career_helper.cli approve <action_id>
  python -m career_helper.cli prep --topic Agent方向
  python -m career_helper.cli bootstrap --job <job_id>
"""
import argparse, json, sys
from .app import App

def _print(o): print(json.dumps(o, ensure_ascii=False, indent=2))

def main(argv=None):
    p = argparse.ArgumentParser("career_helper")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="load interview-bank seed + show status")
    d = sub.add_parser("discover"); d.add_argument("--channel", default="mock"); d.add_argument("--query", default="AI 大模型"); d.add_argument("--location", default="")
    sub.add_parser("score")
    sl = sub.add_parser("shortlist"); sl.add_argument("--threshold", type=float, default=60.0); sl.add_argument("--limit", type=int, default=10)
    t = sub.add_parser("tailor"); t.add_argument("--job", required=True)
    o = sub.add_parser("outreach"); o.add_argument("--job", required=True); o.add_argument("--channel", default="headhunter")
    pl = sub.add_parser("pipeline"); pl.add_argument("--channel", default="mock"); pl.add_argument("--query", default="AI 大模型"); pl.add_argument("--location", default=""); pl.add_argument("--threshold", type=float, default=60.0); pl.add_argument("--outreach", default="headhunter"); pl.add_argument("--topn", type=int, default=5)
    sub.add_parser("actions")
    ap = sub.add_parser("approve"); ap.add_argument("action_id")
    rj = sub.add_parser("reject"); rj.add_argument("action_id")
    pr = sub.add_parser("prep"); pr.add_argument("--topic", default=None); pr.add_argument("--query", default=""); pr.add_argument("--company", default=None); pr.add_argument("--limit", type=int, default=10)
    rs = sub.add_parser("research"); rs.add_argument("--company", required=True); rs.add_argument("--role", default="")
    bs = sub.add_parser("bootstrap"); bs.add_argument("--job", required=True)
    sub.add_parser("status")

    args = p.parse_args(argv)
    app = App()

    if args.cmd == "init":
        n = app.bootstrap_seed(); _print({"seeded_questions": n, "stats": app.store.stats()})
    elif args.cmd == "discover":
        jobs = app.orch.discover(channels=[args.channel], query=args.query, location=args.location)
        _print({"found": len(jobs), "jobs": [{"id": j.id, "title": j.title, "company": j.company} for j in jobs]})
    elif args.cmd == "score":
        ms = app.orch.score_all(); _print({"scored": len(ms), "top": [{"job": m.job_id, "score": m.score, "variant": m.recommended_variant} for m in ms[:10]]})
    elif args.cmd == "shortlist":
        _print(app.orch.shortlist(threshold=args.threshold, limit=args.limit))
    elif args.cmd == "tailor":
        _print({"resume": app.orch.tailor_for(args.job)})
    elif args.cmd == "outreach":
        _print(app.orch.outreach(args.job, args.channel))
    elif args.cmd == "pipeline":
        _print(app.orch.run_pipeline(channels=[args.channel], query=args.query, location=args.location,
                                     threshold=args.threshold, topn=args.topn, outreach_channel=args.outreach))
    elif args.cmd == "actions":
        _print([a.dict() for a in app.store.list_actions()])
    elif args.cmd == "approve":
        _print(app.orch.approve(args.action_id))
    elif args.cmd == "reject":
        _print(app.orch.reject(args.action_id))
    elif args.cmd == "prep":
        if not app.store.get_kv("seeded"): app.bootstrap_seed()
        qs = app.interview.search(query=args.query, topic=args.topic, company=args.company, limit=args.limit)
        _print([{"topic": q.topic, "q": q.question, "a": q.answer[:160]} for q in qs])
    elif args.cmd == "research":
        _print(app.research.research(args.company, args.role))
    elif args.cmd == "bootstrap":
        job = app.store.get_job(args.job)
        if not job: _print({"error": "job not found; run discover first"}); return
        base, plan = app.bootstrapper.scaffold(job); _print({"scaffolded": base, "plan": plan})
    elif args.cmd == "status":
        _print({"stats": app.store.stats(), "recent": app.store.recent_events(10)})

if __name__ == "__main__":
    main()
