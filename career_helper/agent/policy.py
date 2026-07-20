"""Hybrid, per-channel decision policy.
Each channel is auto | human_in_loop | off (configured in channels.yaml).
The policy decides whether the agent may EXECUTE an action or must QUEUE it for
your one-click approval — and enforces per-channel daily rate limits.
"""
class Decision:
    EXECUTE = "execute"
    QUEUE = "queue"
    SKIP = "skip"

class Policy:
    def __init__(self, config, store):
        self.cfg = config; self.store = store

    def decide(self, channel, kind="outreach"):
        if not self.cfg.channel_enabled(channel):
            return Decision.SKIP, f"channel '{channel}' disabled"
        mode = self.cfg.channel_mode(channel)
        if mode == "off":
            return Decision.SKIP, f"channel '{channel}' mode=off"
        # rate limit check (per day)
        limit = int(self.cfg.channel(channel).get("rate_limit_per_day", 30))
        sent_today = self._sent_today(channel)
        if sent_today >= limit:
            return Decision.QUEUE, f"rate limit reached ({sent_today}/{limit}) → queue"
        if mode == "auto":
            # leaving wechat / greet on high-risk always queues even if auto
            if kind in ("leave_wechat", "greet") and channel in ("boss", "wechat_handoff"):
                return Decision.QUEUE, f"{kind} on {channel} forced to human-in-loop"
            return Decision.EXECUTE, "auto"
        return Decision.QUEUE, "human_in_loop"

    def _sent_today(self, channel):
        import time
        cutoff = time.time() - 86400
        n = 0
        for a in self.store.list_actions():
            if a.channel == channel and a.status == "sent" and a.created_at >= cutoff:
                n += 1
        return n
