"""YouTube Shorts metadata. The mp4 from reel.py is already 1080x1920 and under 60 seconds."""

DISCLOSURE = "Affiliate disclosure: some links are affiliate links. I may earn a small commission at no cost to you. It never changes the verdict."


def shorts_meta(draft: dict, product: dict, buy_url: str = "") -> dict:
    name = product["name"]
    hook = draft["slides"][0]["title"].rstrip(".")
    title = f"{name}: {hook[:1].lower() + hook[1:]}"
    if len(title) > 95:
        title = title[:92].rstrip() + "..."
    link = f"Buy it on Amazon: {buy_url}" if buy_url else "Link: coming soon"
    desc = "\n".join([
        DISCLOSURE, "",
        draft["caption"].replace("Swipe for", "Watch for"), "",
        link,
        f"Price checked: {product['price_checked'][:10]}. Prices change, so check the live price.", "",
        "New pick every few days. Follow @notforyoutech.", "",
        "#Shorts #tech #gadgets",
    ])
    return {"title": title, "description": desc, "tags": ["tech", "gadgets", "who should skip", product["category"]]}
