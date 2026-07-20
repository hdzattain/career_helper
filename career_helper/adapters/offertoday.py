"""OfferToday adapter (overseas referral). No public API — manual/assisted.
search() returns []; send() drafts a referral note for human action."""
from .base import BaseAdapter

class OfferTodayAdapter(BaseAdapter):
    name = "offertoday"
    def search(self, query="", location="", limit=20):
        return []
    def send(self, payload):
        return {"draft": payload.get("message",""),
                "action": "OfferToday 暂无API：请人工在平台发起内推/留言（已生成草稿）"}
