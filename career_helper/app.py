"""Factory that wires the whole system together (single place)."""
import os
from .core.store import Store
from .core.config import Config
from .core.profile import Profile
from .services.matcher import Matcher
from .services.resume_tailor import ResumeTailor
from .services.interview_bank import InterviewBank
from .services.company_research import CompanyResearch
from .services.project_bootstrapper import ProjectBootstrapper
from .agent.orchestrator import Orchestrator
from .adapters import build_adapters
from .llm.client import LLMClient

class App:
    def __init__(self, db=None, use_mock=True):
        self.store = Store(db or os.getenv("CAREER_DB", "data/career.db"))
        self.cfg = Config()
        self.profile = Profile()
        self.llm = LLMClient()
        self.matcher = Matcher(self.cfg, self.profile, self.llm)
        self.tailor = ResumeTailor(self.profile, self.llm)
        self.interview = InterviewBank(self.store, self.llm)
        self.research = CompanyResearch(self.llm)
        self.bootstrapper = ProjectBootstrapper(self.llm)
        self.adapters = build_adapters(use_mock=use_mock)
        self.orch = Orchestrator(self.store, self.cfg, self.profile, self.matcher,
                                 self.tailor, self.adapters, self.llm,
                                 interview=self.interview, researcher=self.research,
                                 bootstrapper=self.bootstrapper)

    def bootstrap_seed(self):
        n = self.interview.load_seed()
        self.store.set_kv("seeded", True)
        return n
