# career_helper · 个人找工作智能助理

> 端到端记录并自动化你的找工作进展：**记忆 · 简历 · 项目集 · 面试题库 · 多渠道发现 · 按渠道混合决策的猎头触达**。
> An end-to-end agent that records and automates your job search: **memory · résumés · portfolio · interview bank · multi-channel discovery · per-channel hybrid (human-in-loop) outreach.**

为 **黄德臻 / Johnson Huang** 定制 · 目标 `$150k+/yr`（现 `$90k`）· 行业：互联网 / AI / 量化研究 / 量化×AI · 地域：深圳 · 香港 · 美国。

---

## 0. 一图看懂 / Architecture at a glance

设计稿见 [`docs/architecture/`](docs/architecture/)：

- `career_helper_architecture.pdf` — 三页中英双语图：**交付架构 · 演进路线 · 落地部署**
- `plate_1_architecture.png` / `plate_2_evolution.png` / `plate_3_deployment.png`
- `DESIGN_PHILOSOPHY.md` — 视觉哲学《Schematic Constellation》

```
L1 渠道接入  Boss(mcp-bosszp) · mcp-jobs(猎聘/智联/51job) · JobsDB/Jobstreet(Apify) · 猎头(email) · OfferToday
        │  归一化 → JobPosting
L2 核心服务  Matcher 匹配 · Resume Tailor 简历裁剪 · Project Boot 项目孵化 · Interview Bank 题库 · Company Intel 情报
L3 记忆存储  SQLite(进展/投递/联系人/事件) · Vector(JD&题库语义) · Asset(简历变体/项目)
L4 智能体编排 Orchestrator + 混合决策(按渠道 auto/human-in-loop/off) + 审批队列 + 留微信
L5 交互      CLI · FastAPI 看板 · MCP Server(接入 Claude Desktop)
        ↑  LLM Gateway: 你的 GPT $1000/day 额度 (OpenAI-compatible)
```

---

## 1. 30 秒上手 / Quickstart

```bash
# 1) 仅需标准库即可跑通离线闭环（无需任何 key）
python -m career_helper.cli init                 # 载入面试题库种子(79题) + 初始化记忆
python -m career_helper.cli pipeline --channel mock --outreach headhunter
python -m career_helper.cli status

# 2) 看板（可选，需 pip install -r requirements.txt）
uvicorn career_helper.api.server:app --port 8080 # 打开 http://localhost:8080

# 3) 接入 Claude Desktop（可选）
python -m career_helper.mcp.server               # 暴露 discover/score/tailor/outreach/approve/prep...
```

> **离线优先**：未配置 `LLM_*` 时全系统以确定性模板运行，可测试可演示；配置后自动切换为真实 LLM（你的 $1000/day 额度）。

---

## 2. 它能做什么 / What it does

| 能力 | 说明 | 入口 |
|---|---|---|
| **记忆 Memory** | SQLite 持久化职位/匹配/投递/联系人/事件/审批队列 | `core/store.py` |
| **简历裁剪 Resume** | 三套底稿（`en_ai_manager`/`zh_quant`/`zh_llm`）按岗位自动选型 + 定向裁剪 + diff | `services/resume_tailor.py` |
| **项目孵化 Portfolio** | 按 JD 缺口从 0 脚手架一个适配项目（quant/llm/infra 模板） | `services/project_bootstrapper.py` |
| **面试题库 Interview** | 你的《候选人考察题库》(Agent/RAG) + 网络 + 公司结合生成 | `services/interview_bank.py` |
| **多渠道发现 Channels** | 猎头 · Boss · 猎聘 · JobsDB/Jobstreet · OfferToday | `adapters/` |
| **混合决策 Outreach** | 按渠道 `auto` / `human_in_loop` / `off`，高风险动作入审批队列 | `agent/policy.py` |
| **编排闭环 Loop** | discover→score→shortlist→tailor→gate→outreach→log | `agent/orchestrator.py` |

匹配引擎按 **薪资达标度（驱动 $150k 目标）· 地域 · 方向关键词 · 技能重合** 打分，并自动**规避**方向不符的岗位（如纯前端/外包→0 分）。

---

## 3. 渠道与上游 MCP / Channels & upstream

| 渠道 | 适配器 | 上游 | 默认策略 |
|---|---|---|---|
| 猎头 headhunter | `headhunter.py`(SMTP) | 邮件 | `auto`（低风险，可自动发） |
| Boss 直聘 | `boss.py` | [mucsbr/mcp-bosszp](https://github.com/mucsbr/mcp-bosszp)（扫码登录+打招呼） | `human_in_loop`（易封号） |
| 猎聘 Liepin | `mcp_jobs.py` | [mergedao/mcp-jobs](https://github.com/mergedao/mcp-jobs)（聚合猎聘/智联/51job） | `human_in_loop` |
| JobsDB/Jobstreet | `jobstreet.py` | [Apify bovi/jobstreet-jobs-scraper](https://apify.com/bovi/jobstreet-jobs-scraper)（HK+东南亚） | `auto` |
| OfferToday | `offertoday.py` | 暂无 API（生成草稿，人工发起） | `human_in_loop` |

所有真实适配器在**未配置凭据时自动降级**（返回草稿或 `NotConfigured`），不影响系统运行。策略在 [`config/channels.yaml`](config/channels.yaml) 中按渠道可调。

---

## 4. 安全与合规 / Safety

- **混合决策默认偏保守**：Boss/微信等高风险动作即使在 `auto` 渠道也强制入审批队列。
- **留微信 / greet HR 永远需人工一键确认**（`wechat_handoff` 渠道）。
- 每渠道**每日限频**（`rate_limit_per_day`），超限自动转入队列。
- Node B（采集面）与 Node A（控制面）**隔离**，凭据/Cookie 单独存放。
- 请遵守各招聘平台 ToS；自动化抓取与触达有账号风险，按需调低频率。

---

## 5. 部署 / Deploy

两台 BWH 服务器：**Node A 控制面**（API+编排+DB+调度）/ **Node B 采集面**（浏览器自动化、mcp-bosszp）。详见 [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md)。

```bash
cp .env.example .env        # 填 LLM_* / APIFY_TOKEN / BOSS_MCP_URL / SMTP_*
docker compose up -d        # Node A: api(:8080) + scheduler(每日流水线)
```

---

## 6. 测试 / Tests

```bash
python -m unittest discover -s tests -v      # 13 个用例：解析/存储/匹配/网关/闭环/孵化
# 或（装好依赖后） pytest -q
```

---

## 7. 演进 / Roadmap

`P0 人工辅助 MVP（当前）` → `P1 自动化(定时闭环)` → `P2 多智能体(侦察/匹配/写手/谈判)` → `P3 自进化(结果回馈调参 · 量化×AI 项目组合 · Offer 谈判分析)`。完整路线见 `docs/architecture/plate_2_evolution.png`。

## 8. 目录 / Layout

```
career_helper/        核心包: core(models/store/config/profile/util) · adapters · services · agent · llm · api · mcp · cli
config/               targets.yaml(目标) · channels.yaml(按渠道混合决策)
data/                 profile.json · resumes/(3变体) · interview_bank/(79题种子) · seed_jobs.json
docs/architecture/    设计稿(PDF+PNG) + 设计哲学
deploy/               Node B compose
scripts/              make_poster.py · push.sh · push.ps1
tests/                unittest 用例
```

MIT-style personal project. 由 Claude 协助生成于交付会话。
