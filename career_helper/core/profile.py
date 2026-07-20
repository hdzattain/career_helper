"""Profile + resume-variant loader."""
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class Profile:
    def __init__(self, path="data/profile.json"):
        full = path if os.path.isabs(path) else os.path.join(ROOT, path)
        with open(full, encoding="utf-8") as f:
            self.data = json.load(f)

    @property
    def name(self): return self.data.get("name_en", "")
    @property
    def wechat(self): return self.data.get("contact", {}).get("wechat", "")
    @property
    def years(self): return 5

    def all_skill_terms(self):
        terms = []
        for _, lst in (self.data.get("skills", {}) or {}).items():
            terms += [str(x).lower() for x in lst]
        # add project/experience keywords
        for p in self.data.get("projects", []):
            terms.append(str(p.get("name", "")).lower())
        return terms

    def variants(self):
        return self.data.get("resume_variants", {})

    def variant_text(self, key):
        v = self.variants().get(key)
        if not v: return ""
        full = os.path.join(ROOT, v["file"])
        if os.path.exists(full):
            with open(full, encoding="utf-8") as f:
                return f.read()
        return ""
