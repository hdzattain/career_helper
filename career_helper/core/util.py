"""Small stdlib-only utilities (salary parsing, fx, text)."""
import re

USD_PER_RMB = 1 / 7.2  # rough FX; tune later

def parse_salary_to_usd_year(text):
    """Best-effort parse of messy salary strings to (min_usd, max_usd) per year.
    Handles: 'USD 180-260k', '60-90K·15薪', '20-50k', '3-5万', '$160k'.
    A trailing unit binds to BOTH ends of a range ('70-110K' = 70k..110k).
    Returns (min, max) ints or None. Heuristic — verify before trusting.
    """
    if not text:
        return None
    t = text.replace(",", " ").strip()
    is_usd = bool(re.search(r"usd|us\$|\$|美金|美元", t, re.I))
    m_months = re.search(r"(\d{2})\s*薪", t)              # 15薪 / 16薪
    months = int(m_months.group(1)) if m_months else (12 if not is_usd else 1)

    def unit_mult(u):
        return 10000.0 if u == "万" else 1000.0           # 万 = 10k, k = 1k

    rng = re.search(r"(\d+(?:\.\d+)?)\s*[-~到至]\s*(\d+(?:\.\d+)?)\s*([kK万])", t)
    if rng:
        lo = float(rng.group(1)) * unit_mult(rng.group(3))
        hi = float(rng.group(2)) * unit_mult(rng.group(3))
    else:
        nums = [(float(v), unit_mult(u)) for v, u in re.findall(r"(\d+(?:\.\d+)?)\s*([kK万])", t)]
        if nums:
            vals = [v * m for v, m in nums]
            lo, hi = min(vals), max(vals)
        else:
            plain = [float(x) for x in re.findall(r"\b(\d{4,7})\b", t)]
            if not plain:
                return None
            lo, hi = min(plain), max(plain)

    if is_usd:
        return int(lo), int(hi)                           # USD already annual
    return int(lo * months * USD_PER_RMB), int(hi * months * USD_PER_RMB)


def tokenize(text):
    if not text:
        return set()
    return set(re.findall(r"[a-zA-Z]{2,}", text.lower()))
