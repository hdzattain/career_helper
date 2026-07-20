"""Domain models (stdlib dataclasses)."""
from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Any
import time

def now() -> float:
    return time.time()

@dataclass
class JobPosting:
    id: str
    source: str
    title: str
    company: str = ""
    location: str = ""
    salary_text: str = ""
    url: str = ""
    description: str = ""
    salary_min_usd: Optional[int] = None
    salary_max_usd: Optional[int] = None
    fetched_at: float = field(default_factory=now)
    raw: Dict[str, Any] = field(default_factory=dict)
    def dict(self): return asdict(self)

@dataclass
class MatchResult:
    job_id: str
    score: float
    recommended_variant: str
    reasons: List[str] = field(default_factory=list)
    gaps: List[str] = field(default_factory=list)
    def dict(self): return asdict(self)

@dataclass
class Application:
    id: str
    job_id: str
    channel: str
    status: str = "discovered"   # discovered|matched|tailored|queued|sent|replied|interview|offer|rejected
    resume_variant: str = ""
    notes: str = ""
    created_at: float = field(default_factory=now)
    updated_at: float = field(default_factory=now)
    def dict(self): return asdict(self)

@dataclass
class Contact:
    id: str
    name: str
    channel: str
    company: str = ""
    handle: str = ""
    notes: str = ""
    last_contact: float = field(default_factory=now)
    def dict(self): return asdict(self)

@dataclass
class InterviewQuestion:
    id: str
    topic: str
    question: str
    answer: str = ""
    company: Optional[str] = None
    difficulty: str = "core"
    tags: List[str] = field(default_factory=list)
    source: str = "personal"
    def dict(self): return asdict(self)

@dataclass
class ActionItem:
    """An action awaiting (maybe) human approval — the hybrid gate."""
    id: str
    kind: str           # outreach|greet|leave_wechat|apply
    channel: str
    job_id: str
    payload: Dict[str, Any] = field(default_factory=dict)
    status: str = "pending"   # pending|approved|rejected|sent|skipped
    created_at: float = field(default_factory=now)
    def dict(self): return asdict(self)
