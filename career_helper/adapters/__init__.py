from .mock import MockAdapter
from .mcp_jobs import McpJobsAdapter
from .jobstreet import JobstreetAdapter
from .boss import BossAdapter
from .offertoday import OfferTodayAdapter
from .headhunter import HeadhunterAdapter

def build_adapters(use_mock=True):
    """Return channel->adapter map. Real adapters self-disable until configured."""
    ad = {
        "headhunter": HeadhunterAdapter(),
        "boss": BossAdapter(),
        "liepin": McpJobsAdapter(),
        "jobsdb": JobstreetAdapter(),
        "offertoday": OfferTodayAdapter(),
    }
    if use_mock:
        ad["mock"] = MockAdapter()
    return ad
