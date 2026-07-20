"""Company background research — feeds interview prep & outreach.
Pluggable: if an MCP/web tool is wired via `fetcher`, uses it; else returns a
structured stub the operator can fill. Kept dependency-free.
"""
class CompanyResearch:
    def __init__(self, llm=None, fetcher=None):
        self.llm = llm; self.fetcher = fetcher  # fetcher: callable(query)->text

    def research(self, company, role=""):
        intel = {"company": company, "role": role, "sources": []}
        raw = ""
        if self.fetcher:
            try:
                raw = self.fetcher(f"{company} company background business model recent news")
                intel["sources"].append("fetcher")
            except Exception as e:
                raw = f"(fetcher error: {e})"
        if self.llm and self.llm.online and raw:
            sys = "Summarize the company for a job candidate: business, products, tech stack, scale, recent news, interview focus. Concise bullets."
            intel["summary"] = self.llm.chat(sys, raw[:6000])
        else:
            intel["summary"] = (f"[stub] 研究 {company}：补充业务/产品/技术栈/规模/最新动态。"
                                f" 连接 web/MCP fetcher 或设置 LLM 后自动生成。")
        return intel
