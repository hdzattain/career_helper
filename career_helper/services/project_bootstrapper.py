"""Bootstrap a NEW role-adapted project from zero — to fill a JD gap and become
portfolio evidence (the way fresh_strategy demonstrates RL+LLM quant).
Generates a project plan + scaffolds a starter repo directory.
"""
import os, json, textwrap
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TEMPLATES = {
    "quant": {
        "name": "alpha_lab",
        "pitch": "RL+LLM 因子研究与回测：PPO 仓位 + LLM 情绪因子 + VectorBT",
        "dirs": ["data", "factors", "rl", "backtest", "notebooks"],
        "readme": "# alpha_lab\nRL+LLM quant research scaffold. PPO position sizing, LLM sentiment factor, VectorBT backtest, FAISS tick retrieval.",
        "milestones": ["数据管道(Tick/K线)", "因子库+IC评估", "PPO仓位环境", "VectorBT回测", "实盘模拟报告"],
    },
    "llm": {
        "name": "rag_agent_kit",
        "pitch": "可观测的手搓 Agent + RAG：ReAct/Reflection + 记忆压缩 + 评测",
        "dirs": ["agent", "rag", "memory", "eval", "examples"],
        "readme": "# rag_agent_kit\nHand-rolled, observable Agent+RAG. ReAct/Plan-Execute/Reflection, memory compression, RAG eval harness.",
        "milestones": ["RAG索引+检索优化", "ReAct循环+工具", "记忆四层+压缩", "Reflection质量门", "评测与可观测"],
    },
    "infra": {
        "name": "infer_bench",
        "pitch": "大模型推理压测与调度：vLLM + 异构GPU + K8s",
        "dirs": ["serve", "bench", "sched", "deploy"],
        "readme": "# infer_bench\nLLM inference benchmarking & scheduling on heterogeneous GPUs (vLLM), K8s autoscaling.",
        "milestones": ["vLLM服务化", "并发/延迟压测", "异构GPU调度", "成本/吞吐报告"],
    },
}

def pick_template(job):
    t = (job.title + " " + job.description).lower()
    if any(k in t for k in ["quant", "量化", "alpha", "factor", "trading"]): return "quant"
    if any(k in t for k in ["infra", "推理", "inference", "vllm", "gpu", "serving"]): return "infra"
    return "llm"

class ProjectBootstrapper:
    def __init__(self, llm=None):
        self.llm = llm

    def plan(self, job):
        key = pick_template(job)
        tpl = TEMPLATES[key]
        return {"template": key, **tpl, "for": f"{job.company} · {job.title}"}

    def scaffold(self, job, outdir="projects"):
        plan = self.plan(job)
        base = os.path.join(ROOT, outdir, plan["name"])
        os.makedirs(base, exist_ok=True)
        for d in plan["dirs"]:
            os.makedirs(os.path.join(base, d), exist_ok=True)
            keep = os.path.join(base, d, ".gitkeep")
            open(keep, "a").close()
        with open(os.path.join(base, "README.md"), "w", encoding="utf-8") as f:
            f.write(plan["readme"] + "\n\n## Milestones\n" +
                    "\n".join(f"- [ ] {m}" for m in plan["milestones"]) +
                    f"\n\n> Target role: {plan['for']}\n")
        with open(os.path.join(base, "PLAN.json"), "w", encoding="utf-8") as f:
            json.dump(plan, f, ensure_ascii=False, indent=2)
        return base, plan
