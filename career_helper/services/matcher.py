"""Match a JobPosting against the operator's profile + targets.
Rule-based + keyword scoring (deterministic, offline). LLM hook optional.
Outputs a 0-100 score, recommended resume variant, reasons, gaps.
"""
from ..core.models import MatchResult
from ..core.util import parse_salary_to_usd_year

def _variant_for(job, profile):
    text = (job.title + " " + job.description + " " + job.location).lower()
    quant = any(k in text for k in ["quant", "量化", "alpha", "factor", "trading", "hedge", "rl ", "reinforcement"])
    llm = any(k in text for k in ["llm", "大模型", "rag", "agent", "rlhf", "nlp", "foundation"])
    en = any(k in text for k in ["usd", "united states", "remote (us", "san francisco", "new york"]) or job.location.lower() in ("united states", "us", "usa")
    if quant: return "zh_quant"
    if en and llm: return "en_ai_manager"
    if llm: return "zh_llm"
    return "en_ai_manager"

class Matcher:
    def __init__(self, config, profile, llm=None):
        self.cfg = config; self.profile = profile; self.llm = llm

    def score(self, job) -> MatchResult:
        reasons, gaps = [], []
        text = (job.title + " " + job.description).lower()
        loc = job.location.lower()
        s = 40.0  # base

        # --- salary fit (drives the $150k goal)
        sal = parse_salary_to_usd_year(job.salary_text)
        if sal:
            job.salary_min_usd, job.salary_max_usd = sal
            hi = sal[1]
            if hi >= self.cfg.target_usd:
                s += 22; reasons.append(f"薪资达标 ≥${self.cfg.target_usd//1000}k (est ${sal[0]//1000}-{sal[1]//1000}k)")
            elif hi >= self.cfg.floor_usd:
                s += 10; reasons.append(f"薪资接近目标 (est ${sal[0]//1000}-{sal[1]//1000}k)")
            else:
                s -= 12; gaps.append(f"薪资偏低 (est ${sal[0]//1000}-{sal[1]//1000}k < floor ${self.cfg.floor_usd//1000}k)")

        # --- location fit
        loc_hit = False
        for L in self.cfg.locations():
            if L["name"].lower() in loc or (L["name"] == "Remote" and "remote" in loc):
                s += 8 * float(L.get("weight", 1)); reasons.append(f"地域匹配 {L['name']}"); loc_hit = True; break
        if not loc_hit and loc:
            gaps.append(f"地域不在目标 ({job.location})")

        # --- keyword boost / avoid
        boost = [k for k in self.cfg.keywords_boost() if k in text]
        avoid = [k for k in self.cfg.keywords_avoid() if k in text]
        s += min(len(boost) * 4, 24)
        if boost: reasons.append("命中方向关键词: " + ", ".join(boost[:6]))
        s -= len(avoid) * 14
        if avoid: gaps.append("出现规避关键词: " + ", ".join(avoid))

        # --- skill overlap with profile
        terms = self.profile.all_skill_terms()
        overlap = sorted({t for t in terms if t and t in text})
        s += min(len(overlap) * 2.5, 16)
        if overlap: reasons.append("技能重合: " + ", ".join(overlap[:6]))

        s = max(0.0, min(100.0, s))
        variant = _variant_for(job, self.profile)
        reasons.append(f"建议简历: {variant}")
        return MatchResult(job_id=job.id, score=round(s, 1),
                           recommended_variant=variant, reasons=reasons, gaps=gaps)
