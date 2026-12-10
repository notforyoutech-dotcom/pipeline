"""Extra post formats: single image, intro carousel, and the weekly format planner."""
from datetime import date, timedelta
from pathlib import Path

from PIL import Image, ImageDraw

from bot import render as R
from bot.render import COLORS, ACCENTS, W, H, PAD, _font, _wrap, _mark, _icon, _bullet, _chrome, _bullets, FONT_BOLD, FONT_REG


def _head(d, brand, right=""):
    _mark(d, PAD, 58)
    d.text((PAD + 132, 92), brand.upper(), font=_font(FONT_BOLD, 30), fill=COLORS["fg"])
    if right:
        d.text((W - PAD - 330, 92), right, font=_font(FONT_REG, 28), fill=COLORS["muted"])


def render_single(draft, item_id, brand, out_dir: Path, link_line: bool = True) -> list[str]:
    """One image: stat or icon, who should skip it, who should buy it."""
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = draft.get("meta") or {}
    cat = meta.get("category", "audio")
    COLORS["accent"] = ACCENTS.get(cat, "#0A8CFF")
    acc = COLORS["accent"]
    img = Image.new("RGB", (W, H), COLORS["bg"])
    d = ImageDraw.Draw(img)
    _head(d, brand, "one-minute verdict")
    hero = meta.get("hero")
    y = 220
    if hero:
        f = _font(FONT_BOLD, 200)
        d.text((PAD, y - 20), hero["value"], font=f, fill=acc)
        vw = d.textlength(hero["value"], font=f)
        d.text((PAD + vw + 18, y + 100), hero["unit"], font=_font(FONT_BOLD, 76), fill=COLORS["fg"])
        d.text((PAD, y + 210), hero["label"].upper(), font=_font(FONT_BOLD, 30), fill=COLORS["muted"])
        y += 290
    else:
        _icon(d, cat, W - PAD - 150, y + 110, 120, acc)
        y += 250
    d.text((PAD, y), "NOT FOR YOU IF", font=_font(FONT_BOLD, 38), fill=acc)
    y += 66
    hook = draft["slides"][0]["title"]
    t = hook[8:] if hook.lower().startswith("not for ") else hook
    t = t[:1].upper() + t[1:]
    tf = _font(FONT_BOLD, 70)
    for line in _wrap(d, t, tf, W - 2 * PAD):
        d.text((PAD, y), line, font=tf, fill=COLORS["fg"])
        y += 84
    y += 36
    verdict = draft["slides"][-1]["body"].split("\n")
    buy = verdict[0].partition(":")[2].strip() if verdict else ""
    bf = _font(FONT_REG, 42)
    lines = _wrap(d, buy, bf, W - 2 * PAD - 80)[:3]
    h = 110 + 54 * len(lines)
    d.rounded_rectangle([PAD, y, W - PAD, y + h], radius=28, fill=acc)
    d.text((PAD + 40, y + 26), "BUY IT IF", font=_font(FONT_BOLD, 32), fill="#000000")
    ty = y + 78
    for line in lines:
        d.text((PAD + 40, ty), line, font=bf, fill="#000000")
        ty += 54
    cy = H - 280
    d.rounded_rectangle([PAD, cy, W - PAD, cy + 150], radius=28, fill=COLORS["card"], outline="#23262C", width=2)
    nm, _, price = draft["slides"][0]["body"].partition("\n")
    d.text((PAD + 35, cy + 24), nm, font=_font(FONT_BOLD, 40), fill=COLORS["fg"])
    d.text((PAD + 35, cy + 84), price, font=_font(FONT_BOLD, 36), fill=acc)
    if link_line:
        d.text((W - PAD - 260, H - 100), "link in bio", font=_font(FONT_BOLD, 32), fill=COLORS["muted"])
    p = out_dir / f"{item_id}_1.png"
    img.save(p, "PNG")
    return [p.name]


def render_intro(brand, out_dir: Path, disclosure_line: str) -> list[str]:
    """3-slide 'who we are' carousel."""
    out_dir.mkdir(parents=True, exist_ok=True)
    COLORS["accent"] = "#0A8CFF"
    acc = COLORS["accent"]
    names = []
    # slide 1
    img = Image.new("RGB", (W, H), COLORS["bg"]); d = ImageDraw.Draw(img)
    _chrome(d, 0, 3, brand)
    y = 300
    d.text((PAD, y), "WHO WE ARE", font=_font(FONT_BOLD, 38), fill=acc)
    y += 80
    big = _font(FONT_BOLD, 86)
    for line in _wrap(d, "Most tech reviews tell you what to buy.", big, W - 2 * PAD):
        d.text((PAD, y), line, font=big, fill=COLORS["fg"]); y += 104
    y += 30
    for line in _wrap(d, "We tell you who should skip it.", big, W - 2 * PAD):
        d.text((PAD, y), line, font=big, fill=acc); y += 104
    _icon(d, "audio", W - PAD - 130, H - 300, 80, "#15181D", w=14)
    img.save(out_dir / "intro_1.png"); names.append("intro_1.png")
    # slide 2
    img = Image.new("RGB", (W, H), COLORS["bg"]); d = ImageDraw.Draw(img)
    _chrome(d, 1, 3, brand)
    R._bullets(d, "How it works", "One gadget per post\nThe specs, the wins, the catch\nA clear skip-it or buy-it call\nReal prices, checked and dated", "check")
    img.save(out_dir / "intro_2.png"); names.append("intro_2.png")
    # slide 3
    img = Image.new("RGB", (W, H), COLORS["bg"]); d = ImageDraw.Draw(img)
    _chrome(d, 2, 3, brand)
    y = 270
    d.rectangle([PAD, y, PAD + 110, y + 10], fill=acc); y += 50
    d.text((PAD, y), "Straight talk", font=_font(FONT_BOLD, 92), fill=COLORS["fg"]); y += 150
    cf = _font(FONT_REG, 44)
    lines = _wrap(d, "Some links are affiliate links. We may earn a small commission at no cost to you. It never changes the verdict.", cf, W - 2 * PAD - 80)
    h = 100 + 58 * len(lines)
    d.rounded_rectangle([PAD, y, W - PAD, y + h], radius=28, fill=COLORS["card"], outline="#23262C", width=2)
    d.text((PAD + 40, y + 26), "DISCLOSURE", font=_font(FONT_BOLD, 32), fill=acc)
    ty = y + 80
    for line in lines:
        d.text((PAD + 40, ty), line, font=cf, fill=COLORS["fg"]); ty += 58
    y += h + 50
    d.rounded_rectangle([PAD, y, W - PAD, y + 190], radius=28, fill=acc)
    d.text((PAD + 40, y + 34), "FOLLOW", font=_font(FONT_BOLD, 32), fill="#000000")
    d.text((PAD + 40, y + 90), "New pick every few days.", font=_font(FONT_BOLD, 46), fill="#000000")
    img.save(out_dir / "intro_3.png"); names.append("intro_3.png")
    return names


# ---- weekly planner -------------------------------------------------------

_ROTATION = ["carousel", "reel", "single", "carousel", "reel", "single", "carousel"]


def plan_formats(start: date, days: list[int], weeks: int = 4) -> list[tuple[date, str]]:
    """days: weekday numbers (Mon=0). Formats rotate so a day is not always the same format
    and the same format never lands twice in a row."""
    out, n = [], 0
    for w in range(weeks):
        for dow in sorted(days):
            day = start - timedelta(days=start.weekday()) + timedelta(weeks=w, days=dow)
            if day < start:
                continue
            out.append((day, _ROTATION[n % len(_ROTATION)]))
            n += 1
    return out
