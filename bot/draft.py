"""Turns one verified product row into carousel slides + caption.
Uses Claude when ANTHROPIC_API_KEY is set, otherwise a deterministic offline template."""
import json
import os

SYSTEM = """You write Instagram carousel copy for a tech affiliate account.
Rules:
- Use ONLY facts in the product data. Never invent specs, prices, or benchmarks.
- No superlatives you cannot back up from the data ("best", "fastest", "#1").
- Be honest about cons and who it is NOT for. That is the point of the account.
- Plain words, short lines, active voice. No em dashes.
- Return JSON only: {"hook": str, "slides": [{"title": str, "body": str}], "caption": str, "hashtags": [str]}
- slides: 5 total. 1 hook, 2 specs, 3 pros, 4 cons, 5 verdict.
- Slide 1 title is the hook. Lead with who it is NOT for ("Not for people who ...") using the not_for field. Body of slide 1: product name and price on two lines.
- Slide 2-4 bodies: one short fact per line, max 5 lines, no filler.
- Slide 5 body is exactly two lines: "Buy if: ..." then "Skip if: ...".
- caption: 2-4 short lines ending with a question to the reader. Do NOT include the disclosure or hashtags; they are added later."""


def _split(s: str) -> list[str]:
    return [x.strip() for x in s.split(";") if x.strip()]


def _lc(s: str) -> str:
    """Lowercase the first letter unless the word looks like an acronym or proper noun."""
    first = s.split(" ")[0]
    return s if (len(first) > 1 and first[1:].isupper()) or first in {"iPhone", "Android", "Sony"} else s[:1].lower() + s[1:]


def offline_draft(p: dict) -> dict:
    not_for = p["not_for"].rstrip(".")
    best_for = p["best_for"].rstrip(".")
    return {
        "hook": f"Not for {_lc(not_for)}",
        "slides": [
            {"title": f"Not for {_lc(not_for)}.", "body": f"{p['name']}\n${p['price']} on Amazon"},
            {"title": "The specs", "body": "\n".join(_split(p["specs"]))},
            {"title": "What works", "body": "\n".join(_split(p["pros"]))},
            {"title": "The catch", "body": "\n".join(_split(p["cons"]))},
            {"title": "The verdict", "body": f"Buy if: {best_for}\nSkip if: {not_for}"},
        ],
        "caption": f"{p['name']} is not for {_lc(not_for)}. It is for {_lc(best_for)}. Swipe for the specs, the wins, and the catch. Would you buy it?",
        "hashtags": ["#tech", "#gadgets", f"#{p['category'].replace('-', '')}"],
    }


def claude_draft(p: dict, model: str) -> dict:
    import anthropic
    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=model,
        max_tokens=1500,
        system=SYSTEM,
        messages=[{"role": "user", "content": "Product data:\n" + json.dumps(p, indent=2)}],
    )
    text = msg.content[0].text.strip()
    text = text[text.find("{"): text.rfind("}") + 1]
    return json.loads(text)


import re

_HERO_PREF = {
    "audio": ["h", "dB"],
    "charger": ["W"],
    "powerbank": ["W", "mAh"],
    "desk": ["Hz", "h"],
}
_HERO_LABEL = {"h": "hours of battery", "W": "watts", "mAh": "mAh capacity", "dB": "dB noise cancelling", "Hz": "Hz polling", "%": "less click noise"}


def product_meta(p: dict) -> dict:
    """Visual hints taken only from the verified product row."""
    cat = p["category"]
    specs = _split(p["specs"])
    hero = None
    for unit in _HERO_PREF.get(cat, ["W", "h"]):
        for s in specs:
            m = re.search(r"(\d[\d,]*\.?\d*)\s?(mAh|W|h|dB|Hz|%)(?![A-Za-z])", s)
            if m and m.group(2) == unit:
                hero = {"value": m.group(1), "unit": unit, "label": _HERO_LABEL[unit]}
                break
        if hero:
            break
    return {"category": cat, "hero": hero, "variant": sum(map(ord, p["id"])) % 3}


def make_draft(p: dict, cfg: dict) -> dict:
    d = _make_draft(p, cfg)
    d["meta"] = product_meta(p)
    return d


def _make_draft(p: dict, cfg: dict) -> dict:
    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            return claude_draft(p, cfg["claude_model"])
        except Exception as e:  # fall back, but say so
            print(f"  Claude draft failed ({e}); using offline template")
    return offline_draft(p)


def final_caption(draft: dict, cfg: dict) -> str:
    tags = " ".join(draft["hashtags"][: cfg["rules"]["max_hashtags"]])
    return f"{draft['caption']}\n\n{cfg['disclosure_line']}\n\n{tags}".strip()
