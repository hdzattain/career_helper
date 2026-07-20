# career_helper — Session Handoff / 交接文档

> 本文档记录本次交付会话的全部**设计决策、代码架构逻辑、QA 问答、环境约束与下一步计划**，供后续继续开发或交接他人使用。
> Handoff for the personal job-hunting agent built this session. Author profile: **黄德臻 / Johnson Huang (hdzattain)**.

Date: 2026-06 · Repo target: `github.com/hdzattain/career_helper` · Status: **MVP 完成、已本地验证、待你 push**。

---

## 1. 目标与背景 / Goal

打造一个**个人找工作智能助理**，记录找工作进展并自动化重复动作。核心诉求：

- 有效的**记忆**、**简历**（多套、按岗位匹配）、**项目集**、**面试题库**。
- **投递渠道**：猎头、Boss、猎聘、OfferToday、JobsDB。
- Agent 替人完成：改简历、从 0 起适配岗位的新项目、和猎头交互、**留微信**。
- **收入目标 $150k+/yr**（现 $90k）；行业：互联网 / AI / 量化研究 / 量化×AI；地域：深圳 / 香港 / 美国。
- 资源：两台 BWH 服务器、每天 $1000 GPT 额度。

---

## 2. 会话中确认的关键决策 / Clarified decisions

通过开场提问确定（这三点决定了实现方向）：

| 问题 | 选择 | 影响 |
|---|---|---|
| 交付程度 | **架构图 + 完整 MVP 代码** | 既出 canvas-design 海报，也交付可运行代码 |
| 图语言 | **中英双语** | 所有图与文档 ZH/EN 并置 |
| Agent 决策模式 | **混合（按渠道可配置）** | 策略引擎按渠道 auto/human-in-loop/off，见 `config/channels.yaml` |

---

## 3. 驱动系统的用户事实 / Operator facts（从你的真实材料抽取）

来源：`resource/` 下三份简历 + 签证 + 《候选人考察题库.docx》。已固化为 `data/profile.json` 与种子文件。

- HK High-Talent Pass 持有者（可在港工作，24 个月）；现任**中国建筑(香港) AI 算法经理**；ex-Huawei。
- 三套简历方向已存在 → 直接成为三套底稿：`en_ai_manager`（AI 管理/架构）、`zh_quant`（RL+LLM 量化）、`zh_llm`（大模型算法）。
- 代表项目：`fresh_strategy`（RL+LLM 量化，PPO 仓位 + LLM 情绪因子 + VectorBT + FAISS）、CSmartBot、路由器 RLHF 客服、Codemate。
- 面试题库：抽出 **79 条** Q&A（Agent 方向 + RAG 方向），落到 `data/interview_bank/seed_personal.jsonl`。

> **隐私**：`resource/`（含签证件）已加入 `.gitignore`，不会进 GitHub。

---

## 4. 设计决策 / Design decisions（含取舍理由）

1. **记忆优先（Memory-first）**：所有阶段写入单一 SQLite；Agent 无状态，store 即真相。→ 进展随时可恢复、可在看板可视化。
2. **离线优先（Offline-first）**：核心仅用标准库；未配 LLM/凭据时用确定性模板运行。→ 可测试、可演示、零成本起步；配置后自动切真实 LLM（你的 $1000/day 额度）。
3. **按渠道混合决策（Hybrid by channel）**：自主度是每个渠道的独立选择，不是全局开关。低风险（猎头邮件）可自动；高风险（Boss/微信）强制人工确认。→ 规避封号/误投/ToS 风险。
4. **适配器优雅降级**：缺 key 只会禁用该渠道，绝不让主循环崩溃。→ 真实与演示可共存。
5. **双机隔离部署**：Node A 控制面 / Node B 采集面（浏览器自动化隔离）。→ 抓取风险不污染数据与控制面。
6. **可视化即信息设计**：canvas-design 海报采用《Schematic Constellation》——技术蓝图/星图语言，既是艺术品也是可读架构文档。

---

## 5. 代码架构逻辑 / Code architecture

分层（详见 `docs/ARCHITECTURE.md` 与海报第 1 张）：

```
L1 adapters/   渠道接入：search()->JobPosting, send()->outreach
                mock · headhunter(SMTP) · boss(mcp-bosszp) · mcp_jobs(猎聘/智联/51job) · jobstreet(Apify) · offertoday
L2 services/   Matcher(打分/选简历) · ResumeTailor(裁剪+diff) · InterviewBank(题库) ·
                ProjectBootstrapper(孵化项目) · CompanyResearch(情报)
L3 core/store  SQLite: jobs/matches/applications/contacts/questions/actions/events/kv
L4 agent/      Orchestrator(编排闭环) + Policy(混合决策网关)
L5 surfaces    cli.py(argparse) · api/server.py(FastAPI看板) · mcp/server.py(Claude Desktop)
   llm/client   OpenAI 兼容(requests) + 离线 stub；App(app.py) 为唯一装配工厂
```

**数据流**：
```
adapter.search → JobPosting → Matcher.score → MatchResult → shortlist
   → ResumeTailor.tailor → data/tailored/*.md
   → Orchestrator.outreach → Policy.decide ─┬ EXECUTE → adapter.send → Contact
                                            └ QUEUE  → ActionItem(pending) → approve → adapter.send
每一步 → store.log_event（看板/status 可见）
```

**关键实现点**：
- `Matcher.score`：基分 40，叠加**薪资达标度**（驱动 $150k）、地域、方向关键词、技能重合；命中规避词（纯前端/外包）大幅减分。自动推荐简历变体（quant→zh_quant，US+LLM→en_ai_manager，LLM→zh_llm）。
- `Policy.decide`：读渠道 mode + 每日限频；`greet`/`leave_wechat` 在 Boss/微信渠道即使 auto 也强制入队。
- `ResumeTailor`：LLM 在线则重写；离线则加“定向焦点”+ 保留底稿 + 补强建议，并产出 unified diff。
- `salary util`：范围单位绑定修复——`70-110K` 视为 70k..110k；`薪`数=月数；RMB→USD(÷7.2)；USD 视为年薪。
- `ProjectBootstrapper`：按 JD 选 quant/llm/infra 模板，脚手架目录 + README(里程碑) + PLAN.json。

---

## 6. 渠道与策略 / Channels & policy

| 渠道 | 适配器 | 上游 | 默认策略 | 每日限频 |
|---|---|---|---|---|
| headhunter 猎头 | `headhunter.py` (SMTP) | 邮件 | `auto` | 40 |
| boss 直聘 | `boss.py` | [mucsbr/mcp-bosszp](https://github.com/mucsbr/mcp-bosszp) 扫码+打招呼 | `human_in_loop` | 15 |
| liepin 猎聘 | `mcp_jobs.py` | [mergedao/mcp-jobs](https://github.com/mergedao/mcp-jobs) 聚合 | `human_in_loop` | 20 |
| jobsdb / jobstreet | `jobstreet.py` | [Apify bovi/jobstreet-jobs-scraper](https://apify.com/bovi/jobstreet-jobs-scraper) HK+SEA | `auto` | 30 |
| offertoday | `offertoday.py` | 无 API（草稿+人工） | `human_in_loop` | 15 |
| wechat_handoff 留微信 | 策略层 | — | `human_in_loop` | — |

策略集中在 `config/channels.yaml`，目标集中在 `config/targets.yaml`，皆可热改。

---

## 7. 环境约束与规避 / Environment constraints（重要，交接必读）

本次在沙箱内遇到的限制，及为何某些动作要**在你本机**完成：

| 约束 | 现象 | 规避方案 |
|---|---|---|
| 沙箱无法访问 GitHub | 代理 403 | 提供 `scripts/push.ps1` / `push.sh`，由你本机用 `claude_gh_auth_token` push |
| Windows 用户环境变量不进 Linux 沙箱 | `claude_gh_auth_token` 在沙箱不可见 | push 脚本读你本机环境变量 |
| 挂载盘不支持 SQLite 文件锁 | `disk I/O error` | 代码支持 `CAREER_DB` 环境变量；测试用 `/tmp`；**生产务必把 DB 放本地磁盘，勿放网络盘** |
| 挂载盘不支持 git 写锁 | `.git/config.lock: Operation not permitted` | 未在挂载盘建 .git；push 脚本在你本机 `git init` |
| PyPI 被墙 | 无法装 fastapi/typer/openai 等 | 核心仅标准库；LLM 用 requests；FastAPI/MCP 为可选面 |
| 挂载盘偶发写入插入空字节 | `make_poster.py` 曾被注入 175 个 NUL | 已 strip 并回写验证；如再遇到，`tr -d '\000'` 清理后重验 |

---

## 8. QA / 验证问答 / Verification Q&A

**Q: 系统真的能跑通吗？** A: 能。`python -m career_helper.cli pipeline --channel mock --outreach headhunter` 完成 发现→打分→裁简历→生成留微信触达→按策略执行/入队。

**Q: 打分是否有区分度？** A: 有。Tencent AI Infra=100、ByteDance LLM=100、Jane St 量化=91、量化 Dev=84.6、纯前端外包=0（规避词命中）。

**Q: 薪资解析对吗？** A: 修复后对：`70-110K·16薪`→$155k-244k；`USD 180-260k`→$180k-260k；`20-30K`→$33k-50k。曾有“范围只取后一个数”的 bug，已修（单位绑定两端）。

**Q: 混合决策网关生效吗？** A: 生效。headhunter(auto)→`execute`；boss(human_in_loop)→`queue`（pending action_id），`approve` 后置为 `sent`。

**Q: 测试覆盖？** A: `python -m unittest discover -s tests` → **13/13 通过**（解析/存储/匹配/变体选择/网关/闭环/项目孵化）。用 unittest 便于沙箱直接跑，你机上 `pytest` 也能识别。

**Q: 全部代码语法干净？** A: 是。所有 `.py` 通过 `ast.parse`；试提交（trial commit）成功，62 个文件，`resource/`+DB+缓存均被 `.gitignore` 正确排除。

---

## 9. 交付物清单 / Deliverables

```
docs/architecture/  DESIGN_PHILOSOPHY.md · career_helper_architecture.pdf(3页) ·
                    plate_1_architecture.png · plate_2_evolution.png · plate_3_deployment.png
docs/               ARCHITECTURE.md · DEPLOYMENT.md · HANDOFF.md(本文)
career_helper/      core · adapters · services · agent · llm · api · mcp · cli · app
config/             targets.yaml · channels.yaml
data/               profile.json · resumes/(3) · interview_bank/seed_personal.jsonl(79题) · seed_jobs.json
deploy/             node-b.compose.yml
scripts/            make_poster.py · push.ps1 · push.sh
tests/              test_util_store.py · test_pipeline.py  (13 cases)
根目录              README.md · pyproject.toml · requirements.txt · Dockerfile · docker-compose.yml · Makefile · .env.example · .gitignore
```

---

## 10. 下一步 / Next steps（具体、可执行）

**立即（你本机，5 分钟）**
1. `cd C:\Users\70924\JohnsonWork\research_project\career_helper`
2. 替换 `data/profile.json` 里的 `REPLACE_WITH_YOUR_WECHAT_ID` 为真实微信号。
3. `./scripts/push.ps1` —— push 到 `hdzattain/career_helper`（脚本完成后会抹掉 token）。

**接通真实渠道（按优先级）**
4. `cp .env.example .env`，填 `LLM_BASE_URL/LLM_API_KEY/LLM_MODEL`（你的 $1000/day 端点）→ 简历裁剪/题目生成转真实 LLM。
5. `APIFY_TOKEN` → 打通 JobsDB/Jobstreet（香港岗位，`--channel jobsdb`）。
6. Node B 起 `mcp-bosszp`，设 `BOSS_MCP_URL` → Boss 直聘（先人工确认再打招呼）。
7. `MCP_JOBS_URL`：给 `npx -y mcp-jobs` 包一层 HTTP 网关 → 猎聘/智联/51job。
8. `SMTP_*` + `HEADHUNTER_TO` → 猎头邮件真实发送。

**部署（两台 BWH）**
9. Node A：`docker compose up -d`（api:8080 + scheduler 每日流水线）。
10. Node B：跑采集容器，WireGuard 私网连 A；DB 放本地磁盘。

**演进（路线图 P1→P3，见海报第 2 张）**
11. P1：LLM 预算守门（token 计数 + 每日上限）；定时闭环上线。
12. P2：拆多智能体（侦察/匹配/写手/谈判）；公司情报 RAG；Boss 岗位 `security_id/job_id` 落库以支持自动 greet 载荷。
13. P3：结果回馈（面试/offer）反调 Matcher 权重与简历侧重；量化×AI 项目组合；Offer 谈判分析。

**技术债 / TODO**
- 给核心函数补全 type annotations（团队 Python 规范：PEP8 + 注解 + black/ruff）。
- 向量检索：用 FAISS/Qdrant 支撑 `InterviewBank.search` 与 JD 语义匹配（当前为 LIKE/关键词）。
- `boss.py` 的 FastMCP 调用契约需按 mcp-bosszp 实际版本对齐（JSON-RPC/SSE）。
- 邮件**接收**侧（猎头来信解析入库）尚未实现，仅有发送。
- 汇率 7.2 与 RMB 月数假设可移入 `config/targets.yaml`。

---

## 11. 快速命令 / Cheatsheet

```bash
make test            # 13 用例
make pipeline        # 离线跑通闭环
make status          # 进展统计
make api             # 看板 http://localhost:8080
make mcp             # MCP server（Claude Desktop）
make poster          # 重生成架构海报
python -m career_helper.cli prep --topic Agent方向   # 面试题库检索
python -m career_helper.cli approve <action_id>      # 人工确认高风险触达
```
