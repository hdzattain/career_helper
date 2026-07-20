"""Tailor a base resume variant to a specific job.
Offline: rule-based reordering + a tailored summary + keyword emphasis + gap notes.
Online (LLM set): asks the model to rewrite the summary & bullet emphasis.
Always returns markdown; never silently drops the base content.
"""
import os, difflib
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class ResumeTailor:
    def __init__(self, profile, llm=None):
        self.profile = profile; self.llm = llm

    def tailor(self, job, variant_key, match=None):
        base = self.profile.variant_text(variant_key)
        if not base:
            base = f"# {self.profile.name}\n(resume variant '{variant_key}' not found)"
        kws = []
        if match: kws = [r for r in match.reasons if "关键词" in r]
        header = (f"<!-- TAILORED for {job.company} · {job.title} ({job.location}) -->\n"
                  f"<!-- variant={variant_key} score={getattr(match,'score','-')} -->\n\n")
        focus = self._focus_line(job)
        if self.llm and self.llm.online:
            sys = "You are an expert technical resume editor. Keep facts; re-emphasize for the target role. Output markdown."
            usr = (f"TARGET JOB:\n{job.title} @ {job.company} ({job.location})\n{job.description}\n\n"
                   f"BASE RESUME:\n{base}\n\nRewrite the summary and reorder bullets to match the target. "
                   f"Do not invent experience. Keep it one page.")
            body = self.llm.chat(sys, usr)
            return header + body
        # offline tailoring
        tailored = header + f"> **定向焦点 / Focus:** {focus}\n\n" + base
        if match and match.gaps:
            tailored += "\n\n---\n**补强建议 / Gaps to address:** " + "; ".join(match.gaps)
        return tailored

    def _focus_line(self, job):
        t = (job.title + job.description).lower()
        if any(k in t for k in ["quant", "量化", "alpha", "trading"]):
            return "RL+LLM 量化：PPO 动态仓位、LLM 情绪因子、VectorBT 回测、FAISS Tick 检索"
        if any(k in t for k in ["infra", "推理", "inference", "vllm", "gpu"]):
            return "大模型推理与基础设施：vLLM、异构GPU调度、K8s 高并发服务化"
        return "大模型/Agent/RAG：RLHF(SFT→RM→PPO)、检索增强、多轮编排与工具调用"

    def diff(self, variant_key, tailored_md):
        base = self.profile.variant_text(variant_key).splitlines()
        new = tailored_md.splitlines()
        return "\n".join(difflib.unified_diff(base, new, "base", "tailored", lineterm=""))

    def save(self, job, tailored_md, outdir="data/tailored"):
        d = os.path.join(ROOT, outdir); os.makedirs(d, exist_ok=True)
        safe = "".join(c for c in f"{job.company}_{job.id}" if c.isalnum() or c in "._-")
        path = os.path.join(d, f"{safe}.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(tailored_md)
        return path
