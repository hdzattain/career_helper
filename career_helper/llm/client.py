"""OpenAI-compatible LLM client.

Uses the user's GPT budget ($1000/day) via any OpenAI-compatible endpoint.
Configure with env:  LLM_BASE_URL, LLM_API_KEY, LLM_MODEL.
If unset, runs in OFFLINE mode with deterministic template output so the whole
system is runnable/testable without network or spend.
"""
import os, json
try:
    import requests
except Exception:
    requests = None


class LLMClient:
    def __init__(self, base_url=None, api_key=None, model=None, timeout=60):
        self.base_url = base_url or os.getenv("LLM_BASE_URL", "")
        self.api_key = api_key or os.getenv("LLM_API_KEY", "")
        self.model = model or os.getenv("LLM_MODEL", "gpt-4o-mini")
        self.timeout = timeout

    @property
    def online(self):
        return bool(self.base_url and self.api_key and requests is not None)

    def chat(self, system, user, temperature=0.3, max_tokens=1200):
        if not self.online:
            return self._offline(system, user)
        url = self.base_url.rstrip("/") + "/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        body = {"model": self.model, "temperature": temperature, "max_tokens": max_tokens,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": user}]}
        try:
            r = requests.post(url, headers=headers, json=body, timeout=self.timeout)
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]
        except Exception as e:
            return self._offline(system, user, note=f"[LLM offline fallback: {e}]")

    def _offline(self, system, user, note="[offline mode — set LLM_BASE_URL/LLM_API_KEY for live LLM]"):
        # Deterministic, useful-enough stub: echoes the structured ask.
        return note + "\n" + user[:1800]
