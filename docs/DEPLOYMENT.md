# Deployment / 落地部署

Target: **2× BWH servers** + your **GPT $1000/day** budget, single operator. Visual: `docs/architecture/plate_3_deployment.png`.

## Topology / 拓扑

```
                 LLM CLOUD  (GPT $1000/day, OpenAI-compatible)
                       ▲ budget governor (in orchestrator)
   ┌───────────────────┴───────────────┐         ┌───────────────────────────────┐
   │ BWH Node A — Control Plane 控制面  │  WireGuard │ BWH Node B — Edge 采集面       │
   │ api(:8080) · orchestrator          │◄────────►│ boss-mcp(:8000, Playwright)   │
   │ scheduler(cron) · db(SQLite)       │  私网     │ mcp-jobs(npx) · browser-pool  │
   │ vector(Qdrant) · mcp-server        │          │ proxy / IP rotation · vault   │
   └───────────────────┬────────────────┘         └───────────────┬───────────────┘
   operator(你)  ──auth─┘  reverse proxy                            └─ internet(招聘平台, rate-limited)
```

**Why split** 为何分两机：高风险浏览器自动化（Boss 扫码、抓取）放 Node B 隔离，封号/IP 风险不影响控制面与你的数据。

## Node A — Control Plane / 控制面 (BWH #1)

```bash
git clone https://github.com/hdzattain/career_helper && cd career_helper
cp .env.example .env            # 填写 LLM_* / APIFY_TOKEN / BOSS_MCP_URL=http://node-b:8000 / SMTP_*
# 重要：CAREER_DB 指向本地磁盘（勿放网络挂载，SQLite 在网络盘上会 I/O error）
docker compose up -d            # api(:8080) + scheduler(每日流水线)
docker compose logs -f api
```

打开 `http://<node-a>:8080` 看进展看板；审批队列里一键同意/拒绝即为「混合决策」的人工确认。

## Node B — Edge / 采集面 (BWH #2)

```bash
# Boss 直聘 MCP（首启需扫码登录，cookie 持久化到卷）
git clone https://github.com/mucsbr/mcp-bosszp && cd mcp-bosszp
docker compose up -d            # 暴露 :8000 → 在 Node A 的 .env 里设 BOSS_MCP_URL
# mcp-jobs 是 TS stdio MCP：用一个薄 HTTP 网关包一层（npx -y mcp-jobs），
# 再在 Node A 设 MCP_JOBS_URL 指向它。
```

参考 `deploy/node-b.compose.yml`。两机之间用 **WireGuard** 私网互联，仅 Node A 经 reverse proxy + auth 对你暴露。

## Scheduling / 定时

`scheduler` 容器默认每日跑一次 `pipeline`。建议节奏（见演进图）：
`09:00 discover · 10:00 score · 12:00 tailor+draft · 人工 GATE 审批 · 18:00 digest`。
可改用宿主机 cron 调 `python -m career_helper.cli pipeline ...`。

## LLM budget / 预算守门

`LLM_*` 指向你的 $1000/day 端点。编排器是唯一调用方，便于加 token 计数与每日上限（路线图 P1）。离线（不配 LLM）时系统仍可跑，只是裁剪/题目生成走模板。

## Secrets / 凭据

- 用 `.env`（已 gitignore）或服务器 secret manager；切勿提交。
- Boss cookie、SMTP 密码、APIFY_TOKEN 只放 Node B / Node A 对应机器。
- `data/career.db`、`data/tailored/`、`projects/` 均已 gitignore。

## Health / 自检

```bash
make test                       # 13 用例
curl http://localhost:8080/api/status
python -m career_helper.cli status
```
