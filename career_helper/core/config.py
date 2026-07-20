"""Config loader for targets.yaml + channels.yaml (YAML with JSON fallback)."""
import os, json
try:
    import yaml
    _HAS_YAML = True
except Exception:
    _HAS_YAML = False

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def _load(path):
    full = path if os.path.isabs(path) else os.path.join(ROOT, path)
    if not os.path.exists(full):
        return {}
    with open(full, encoding="utf-8") as f:
        txt = f.read()
    if _HAS_YAML:
        return yaml.safe_load(txt) or {}
    return json.loads(txt)  # fallback if config provided as JSON

class Config:
    def __init__(self, targets_path="config/targets.yaml", channels_path="config/channels.yaml"):
        self.targets = _load(targets_path)
        self.channels_cfg = _load(channels_path)

    # ----- targets
    @property
    def target_usd(self):
        return (self.targets.get("salary", {}) or {}).get("target_usd_per_year", 150000)
    @property
    def floor_usd(self):
        return (self.targets.get("salary", {}) or {}).get("floor_usd_per_year", 120000)
    @property
    def current_usd(self):
        return (self.targets.get("salary", {}) or {}).get("current_usd_per_year", 90000)
    def industries(self): return self.targets.get("industries", []) or []
    def locations(self):  return self.targets.get("locations", []) or []
    def keywords_boost(self): return [k.lower() for k in self.targets.get("keywords_boost", []) or []]
    def keywords_avoid(self): return [k.lower() for k in self.targets.get("keywords_avoid", []) or []]

    # ----- channels
    def channel(self, name):
        ch = (self.channels_cfg.get("channels", {}) or {}).get(name, {})
        d = dict(self.channels_cfg.get("defaults", {}) or {})
        d.update(ch)
        return d
    def channel_names(self):
        return list((self.channels_cfg.get("channels", {}) or {}).keys())
    def channel_mode(self, name):
        return self.channel(name).get("mode", "human_in_loop")
    def channel_enabled(self, name):
        return bool(self.channel(name).get("enabled", False))
    def outreach_template(self):
        return (self.channels_cfg.get("defaults", {}) or {}).get("outreach_template", "")
