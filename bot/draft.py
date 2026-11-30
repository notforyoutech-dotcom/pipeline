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
- slides: 5 total. 1 hook, 2 what it is (specs), 3 pros, 4 cons, 5 who it is for / not for.
- caption: 2-4 short lines ending with a question to the reader. Do NOT include the disclosure or hashtags; they are added later."""


def _split(s: str) -> list[str]:
    return [x.strip() for x in s.split(";") if x.strip()]


def offline_draft(p: dict) -> dict:
    return {
        "hook": f"{p['name']}: worth it or skip?",
        "slides": [
            {"title": p["name"], "body": f"Worth it or skip? Price checked at ${p['price']}."},
            {"title": "What you get", "body": "\n".join(_split(p["specs"]))},
            {"title": "What works", "body": "\n".join(_split(p["pros"]))},
            {"title": "What does not", "body": "\n".join(_split(p["cons"]))},
            {"title": "Who it is for", "body": f"Buy if: {p['best_for']}\nSkip if: {p['not_for']}"},
        ],
        "caption": f"{p['name']} at ${p['price']}. I broke down the good, the bad, and who should skip it. Would you buy it?",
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


def make_draft(p: dict, cfg: dict) -> dict:
    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            return claude_draft(p, cfg["claude_model"])
        except Exception as e:  # fall back, but say so
            print(f"  Claude draft failed ({e}); using offline template")
    return offline_draft(p)


def final_caption(draft: dict, cfg: dict) -> str:
    tags = " ".join(draft["hashtags"][: cfg["rules"]["max_hashtags"]])
    return f"{draft['caption']}\n\n{cfg['disclosure_line']}\n\n{tags}".strip()
