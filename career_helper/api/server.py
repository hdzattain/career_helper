"""FastAPI progress dashboard — the '记录找工作进展' surface.
Run:  uvicorn career_helper.api.server:app --host 0.0.0.0 --port 8080
Lazy deps: fastapi + uvicorn (see requirements.txt). HTML rendered inline (no
template engine needed). Shows stats, top matches, the approval queue (with
one-click approve/reject = the human-in-loop gate), applications and events.
"""
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from ..app import App

app = FastAPI(title="career_helper", version="0.1.0")
_app = None
def core():
    global _app
    if _app is None:
        _app = App()
        if not _app.store.get_kv("seeded"):
            _app.bootstrap_seed()
    return _app

PAGE = """<!doctype html><html lang=zh><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>career_helper · 进展看板</title>
<style>
:root{{--bg:#0B1220;--panel:#101D33;--hair:#1E3050;--ink:#EAEEF7;--mute:#90A2C0;--amber:#E7AC44;--teal:#45BBA8;--violet:#9B86EA;--rose:#E27084;--green:#5FBE8E;--blue:#5293E2}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 -apple-system,Segoe UI,Roboto,'Noto Sans CJK SC',sans-serif}}
header{{padding:18px 24px;border-bottom:1px solid var(--hair);display:flex;align-items:center;gap:14px}}
h1{{font-size:18px;margin:0;letter-spacing:3px;font-weight:600}}
.tag{{color:var(--amber);font-family:ui-monospace,monospace;font-size:12px}}
.wrap{{padding:20px 24px;display:grid;grid-template-columns:repeat(6,1fr);gap:14px}}
.card{{background:var(--panel);border:1px solid var(--hair);border-radius:12px;padding:14px}}
.kpi{{text-align:center}}.kpi b{{display:block;font-size:26px}}.kpi span{{color:var(--mute);font-size:12px}}
.col6{{grid-column:span 6}}.col3{{grid-column:span 3}}.col2{{grid-column:span 2}}
table{{width:100%;border-collapse:collapse}}td,th{{padding:8px 6px;border-bottom:1px solid var(--hair);text-align:left;font-size:13px;vertical-align:top}}
th{{color:var(--mute);font-weight:500}}
.btn{{cursor:pointer;border:1px solid var(--hair);background:#16243d;color:var(--ink);border-radius:8px;padding:6px 12px;font-size:12px}}
.btn.ok{{border-color:var(--green);color:var(--green)}}.btn.no{{border-color:var(--rose);color:var(--rose)}}.btn.go{{border-color:var(--amber);color:var(--amber)}}
.score{{font-family:ui-monospace,monospace;color:var(--teal)}}
.pill{{font-size:11px;padding:2px 8px;border-radius:20px;border:1px solid var(--hair);color:var(--mute)}}
h3{{margin:0 0 10px;font-size:14px;color:var(--mute);letter-spacing:1px}}
small{{color:var(--mute)}}
</style></head><body>
<header><h1>CAREER · HELPER</h1><span class=tag>进展看板 / progress board</span>
<span style="margin-left:auto"><button class="btn go" onclick="run()">▶ 运行流水线 Run pipeline</button></span></header>
<div class=wrap>
{kpis}
<div class="card col3"><h3>① 待审批 APPROVAL QUEUE（混合决策）</h3>{actions}</div>
<div class="card col3"><h3>② 高分匹配 TOP MATCHES</h3>{matches}</div>
<div class="card col3"><h3>③ 投递进展 APPLICATIONS</h3>{apps}</div>
<div class="card col3"><h3>④ 最近事件 EVENTS</h3>{events}</div>
</div>
<script>
async function run(){{await fetch('/pipeline',{{method:'POST'}});location.reload()}}
async function approve(id){{await fetch('/approve/'+id,{{method:'POST'}});location.reload()}}
async function reject(id){{await fetch('/reject/'+id,{{method:'POST'}});location.reload()}}
</script></body></html>"""

def _kpis(s):
    items = [("jobs","职位"),("matches","匹配"),("applications","投递"),("contacts","联系人"),("questions","题库"),("pending_actions","待审批")]
    out=""
    for k,zh in items:
        out+=f'<div class="card col2 kpi"><b>{s.get(k,0)}</b><span>{zh} {k}</span></div>'
    return out

@app.get("/", response_class=HTMLResponse)
def home():
    a = core(); st = a.store
    s = st.stats()
    acts = st.list_actions(status="pending")
    arows = "".join(
        f"<tr><td><span class=pill>{x.channel}</span> {x.kind}<br><small>{x.payload.get('company','')} · {x.payload.get('job_title','')}</small></td>"
        f"<td><button class='btn ok' onclick=\"approve('{x.id}')\">✓ 同意</button> "
        f"<button class='btn no' onclick=\"reject('{x.id}')\">✕</button></td></tr>"
        for x in acts) or "<tr><td><small>无待审批项 / empty</small></td></tr>"
    matches = st.top_matches(limit=8)
    mrows = "".join(
        f"<tr><td>{m['title']}<br><small>{m['company']} · {m['location']}</small></td>"
        f"<td class=score>{m['score']:.0f}</td><td><span class=pill>{m['recommended_variant']}</span></td></tr>"
        for m in matches) or "<tr><td><small>先运行流水线</small></td></tr>"
    apps = st.list_applications()
    aprows = "".join(
        f"<tr><td>{p.job_id[:14]}</td><td><span class=pill>{p.status}</span></td><td><small>{p.resume_variant}</small></td></tr>"
        for p in apps[:8]) or "<tr><td><small>无</small></td></tr>"
    evs = st.recent_events(8)
    erows = "".join(f"<tr><td><small>{e['kind']}</small></td><td><small>{str(e['data'])[:60]}</small></td></tr>" for e in evs) or "<tr><td><small>无</small></td></tr>"
    return PAGE.format(kpis=_kpis(s),
                       actions=f"<table>{arows}</table>",
                       matches=f"<table>{mrows}</table>",
                       apps=f"<table>{aprows}</table>",
                       events=f"<table>{erows}</table>")

@app.post("/pipeline")
def pipeline():
    a = core()
    out = a.orch.run_pipeline(channels=["mock"], threshold=60, outreach_channel="headhunter")
    return JSONResponse({"shortlisted": len(out)})

@app.post("/approve/{action_id}")
def approve(action_id: str):
    return JSONResponse(core().orch.approve(action_id))

@app.post("/reject/{action_id}")
def reject(action_id: str):
    return JSONResponse(core().orch.reject(action_id))

@app.get("/api/status")
def status():
    return JSONResponse(core().store.stats())
