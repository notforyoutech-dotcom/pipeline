"""Automatic pre-flight checks. Anything flagged here shows up in your 10-minute review."""
from datetime import datetime


def run_checks(item: dict, cfg: dict) -> list[str]:
    r = cfg["rules"]
    problems = []
    cap = item["caption"].lower()

    for phrase in r["disclosure_phrases"]:
        if phrase.lower() not in cap:
            problems.append(f"missing disclosure: '{phrase}'")

    all_text = cap + " " + " ".join((s["title"] + " " + s["body"]).lower() for s in item["slides"])
    for w in r["banned_words"]:
        if w.lower() in all_text:
            problems.append(f"banned word: '{w}'")

    if len(item["caption"]) > r["max_caption_chars"]:
        problems.append("caption too long")
    if item["caption"].count("#") - cap.count("#ad") > r["max_hashtags"]:
        problems.append("too many hashtags")
    if not (r["min_slides"] <= len(item["slides"]) <= r["max_slides"]):
        problems.append("slide count out of range")

    try:
        age = datetime.now() - datetime.fromisoformat(item["price_checked"])
        if age.total_seconds() > r["max_price_age_hours"] * 3600:
            problems.append(f"price is {int(age.total_seconds() // 3600)}h old: re-verify")
    except Exception:
        problems.append("price_checked timestamp missing or invalid")

    if "REPLACE" in item["affiliate_link"] or "REPLACE" in item["product_name"]:
        problems.append("placeholder data: replace sample product / affiliate ID")

    return problems
