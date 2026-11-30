"""Product selection. Facts come ONLY from data/products.csv so every spec and
price is something a human entered or verified. Trending feeds are suggestions."""
import csv
import json
from collections import Counter

from .config import DATA, QUEUE_FILE


def load_products() -> list[dict]:
    with open(DATA / "products.csv", newline="") as f:
        return list(csv.DictReader(f))


def _recent_ids(n: int = 30) -> list[str]:
    if not QUEUE_FILE.exists():
        return []
    items = json.loads(QUEUE_FILE.read_text())
    return [i["product_id"] for i in items][-n:]


def pick_products(count: int) -> list[dict]:
    """Least-recently-used first, rotating categories so the feed stays varied."""
    products = load_products()
    recent = _recent_ids()
    use_count = Counter(recent)
    last_cat = None
    chosen = []
    pool = sorted(products, key=lambda p: (use_count[p["id"]], p["id"]))
    for p in pool:
        if len(chosen) >= count:
            break
        if p["category"] == last_cat and len(pool) > count:
            continue
        chosen.append(p)
        last_cat = p["category"]
    for p in pool:  # fill if category rotation left gaps
        if len(chosen) >= count:
            break
        if p not in chosen:
            chosen.append(p)
    return chosen


def trending_ideas(limit: int = 10) -> list[str]:
    """Best-effort ideas from public RSS. Suggestions only: add verified rows to
    products.csv yourself before they can be posted."""
    import re
    import requests
    ideas = []
    for url in ("https://www.producthunt.com/feed", "https://www.reddit.com/r/gadgets/top/.rss?t=week"):
        try:
            r = requests.get(url, timeout=10, headers={"User-Agent": "tech-affiliate-bot/0.1"})
            r.raise_for_status()
            ideas += re.findall(r"<title>(.*?)</title>", r.text)[1:limit]
        except Exception:
            continue
    return ideas[:limit]
