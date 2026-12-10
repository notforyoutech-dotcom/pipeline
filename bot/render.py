"""Renders 1080x1350 carousel slides with Pillow in the Not For You Tech look:
black, off-white, electric blue, with the NFY slash mark."""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1350
COLORS = {"bg": "#000000", "fg": "#F7F7F4", "accent": "#0A8CFF", "muted": "#8A8F98", "card": "#101216"}
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
PAD = 90
REEL = False  # reel mode hides swipe cue and slide counter
ACCENTS = {"audio": "#0A8CFF", "charger": "#18C8E8", "powerbank": "#5B7CFF", "desk": "#3DA5FF"}


def _icon(d, cat, cx, cy, s, color, w=10):
    """Original line-art icons, drawn in code."""
    if cat == "audio":
        for dx in (-0.55, 0.55):
            x = cx + dx * s
            d.ellipse([x - 0.28 * s, cy - 0.55 * s, x + 0.28 * s, cy + 0.0 * s], outline=color, width=w)
            d.rounded_rectangle([x - 0.08 * s, cy - 0.05 * s, x + 0.08 * s, cy + 0.6 * s], radius=int(0.08 * s), outline=color, width=w)
    elif cat == "charger":
        d.rounded_rectangle([cx - 0.5 * s, cy - 0.55 * s, cx + 0.5 * s, cy + 0.55 * s], radius=int(0.2 * s), outline=color, width=w)
        for dx in (-0.22, 0.22):
            d.line([(cx + dx * s, cy - 0.55 * s), (cx + dx * s, cy - 0.85 * s)], fill=color, width=w)
        d.line([(cx + 0.08 * s, cy - 0.3 * s), (cx - 0.12 * s, cy + 0.05 * s), (cx + 0.12 * s, cy + 0.05 * s), (cx - 0.08 * s, cy + 0.4 * s)], fill=color, width=w, joint="curve")
    elif cat == "powerbank":
        d.rounded_rectangle([cx - 0.45 * s, cy - 0.8 * s, cx + 0.45 * s, cy + 0.8 * s], radius=int(0.18 * s), outline=color, width=w)
        d.line([(cx + 0.1 * s, cy - 0.45 * s), (cx - 0.15 * s, cy + 0.0 * s), (cx + 0.15 * s, cy + 0.0 * s), (cx - 0.1 * s, cy + 0.45 * s)], fill=color, width=w, joint="curve")
    else:  # desk: keyboard + mouse
        d.rounded_rectangle([cx - 0.9 * s, cy - 0.1 * s, cx + 0.3 * s, cy + 0.6 * s], radius=int(0.1 * s), outline=color, width=w)
        for row in range(2):
            for col in range(5):
                x = cx - 0.78 * s + col * 0.21 * s
                y = cy + 0.05 * s + row * 0.26 * s
                d.rectangle([x, y, x + 0.12 * s, y + 0.12 * s], fill=color)
        d.rounded_rectangle([cx + 0.5 * s, cy - 0.35 * s, cx + 0.95 * s, cy + 0.6 * s], radius=int(0.22 * s), outline=color, width=w)
        d.line([(cx + 0.725 * s, cy - 0.35 * s), (cx + 0.725 * s, cy - 0.05 * s)], fill=color, width=w)


def _font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def _wrap(draw, text, font, max_w):
    lines = []
    for para in text.split("\n"):
        words, line = para.split(), ""
        for w in words:
            test = f"{line} {w}".strip()
            if draw.textlength(test, font=font) <= max_w:
                line = test
            else:
                lines.append(line)
                line = w
        lines.append(line)
    return lines


_LOGO = None


def _logo():
    global _LOGO
    if _LOGO is None:
        try:
            _LOGO = Image.open(Path(__file__).resolve().parent.parent / "assets" / "logo.png").convert("RGBA")
        except OSError:
            _LOGO = False
    return _LOGO


def _mark(d, x, y, size=108):
    """The NFY logo (assets/logo.png). Falls back to a simple drawn mark if the file is missing."""
    logo, base = _logo(), getattr(d, "_image", None)
    if logo and base is not None:
        base.paste(logo.resize((int(size), int(size)), Image.LANCZOS), (int(x), int(y)), logo.resize((int(size), int(size)), Image.LANCZOS))
        return
    d.ellipse([x, y, x + size, y + size], outline=COLORS["accent"], width=max(3, size // 22))
    f = _font(FONT_BOLD, int(size * 0.30))
    t = "NFY"
    tw = d.textlength(t, font=f)
    d.text((x + (size - tw) / 2, y + size * 0.34), t, font=f, fill=COLORS["fg"])
    d.polygon([(x + size * 0.14, y + size * 0.74), (x + size * 0.84, y + size * 0.27),
               (x + size * 0.86, y + size * 0.30), (x + size * 0.30, y + size * 0.78)], fill=COLORS["accent"])


def _bullet(d, kind, x, y, r=17):
    c = COLORS["accent"]
    if kind == "check":
        d.line([(x - r, y), (x - r * 0.3, y + r * 0.8), (x + r, y - r * 0.8)], fill=c, width=8, joint="curve")
    elif kind == "cross":
        d.line([(x - r * 0.8, y - r * 0.8), (x + r * 0.8, y + r * 0.8)], fill=COLORS["fg"], width=8)
        d.line([(x - r * 0.8, y + r * 0.8), (x + r * 0.8, y - r * 0.8)], fill=COLORS["fg"], width=8)
    else:
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=c)


def _chrome(d, idx, total, brand):
    _mark(d, PAD, 58)
    d.text((PAD + 132, 92), brand.upper(), font=_font(FONT_BOLD, 30), fill=COLORS["fg"])
    if not REEL:
        d.text((W - PAD - 90, 92), f"{idx + 1}/{total}", font=_font(FONT_REG, 30), fill=COLORS["muted"])
    # progress bar
    seg = (W - 2 * PAD) / total
    for i in range(total):
        d.rectangle([PAD + i * seg + 4, H - 80, PAD + (i + 1) * seg - 4, H - 72],
                    fill=COLORS["accent"] if i <= idx else "#23262C")
    if idx < total - 1 and not REEL:
        d.text((W - PAD - 150, H - 140), "swipe  →", font=_font(FONT_BOLD, 30), fill=COLORS["muted"])


def _hook(d, title, body, meta):
    cat = meta.get("category", "audio")
    hero = meta.get("hero")
    variant = meta.get("variant", 0)
    accent = COLORS["accent"]
    t = title
    for pre in ("Not for ", "not for "):
        if t.startswith(pre):
            t = t[len(pre):]
            break
    t = t[:1].upper() + t[1:]
    y = 230
    if variant == 0 and hero:  # giant stat first
        d.text((PAD, y - 20), hero["value"], font=_font(FONT_BOLD, 250), fill=accent)
        vw = d.textlength(hero["value"], font=_font(FONT_BOLD, 250))
        d.text((PAD + vw + 20, y + 140), hero["unit"], font=_font(FONT_BOLD, 90), fill=COLORS["fg"])
        d.text((PAD, y + 270), hero["label"].upper(), font=_font(FONT_BOLD, 34), fill=COLORS["muted"])
        y += 360
    elif variant == 1:  # icon first
        _icon(d, cat, W // 2, y + 140, 190, accent)
        y += 330
    else:  # type first, icon watermark bottom right
        _icon(d, cat, W - PAD - 150, 560, 150, "#15181D", w=16)
    d.text((PAD, y), "NOT FOR YOU IF", font=_font(FONT_BOLD, 40), fill=accent)
    y += 80
    size = 84 if len(t) < 34 else 70
    tf = _font(FONT_BOLD, size)
    for line in _wrap(d, t, tf, W - 2 * PAD):
        d.text((PAD, y), line, font=tf, fill=COLORS["fg"])
        y += int(size * 1.2)
    cy = max(y + 50, 960)
    d.rounded_rectangle([PAD, cy, W - PAD, cy + 210], radius=28, fill=COLORS["card"], outline="#23262C", width=2)
    lines = body.split("\n")
    nf = _font(FONT_BOLD, 46)
    ny = cy + 30
    for line in _wrap(d, lines[0], nf, W - 2 * PAD - 70)[:2]:
        d.text((PAD + 35, ny), line, font=nf, fill=COLORS["fg"])
        ny += 56
    if len(lines) > 1:
        d.text((PAD + 35, cy + 210 - 62), lines[1], font=_font(FONT_BOLD, 38), fill=accent)


def _bullets(d, title, body, kind):
    y = 270
    d.rectangle([PAD, y, PAD + 110, y + 10], fill=COLORS["accent"])
    y += 50
    tf = _font(FONT_BOLD, 92)
    for line in _wrap(d, title, tf, W - 2 * PAD):
        d.text((PAD, y), line, font=tf, fill=COLORS["fg"])
        y += 112
    y += 40
    bf = _font(FONT_REG, 54)
    for item in [i for i in body.split("\n") if i.strip()]:
        wrapped = _wrap(d, item, bf, W - 2 * PAD - 90)
        _bullet(d, kind, PAD + 20, y + 38)
        for line in wrapped:
            d.text((PAD + 80, y), line, font=bf, fill=COLORS["fg"])
            y += 72
        y += 40


def _verdict(d, title, body):
    y = 270
    d.rectangle([PAD, y, PAD + 110, y + 10], fill=COLORS["accent"])
    y += 50
    tf = _font(FONT_BOLD, 92)
    d.text((PAD, y), title, font=tf, fill=COLORS["fg"])
    y += 160
    rows = []
    for line in body.split("\n"):
        k, _, v = line.partition(":")
        rows.append((k.strip().upper(), v.strip() or line))
    bf = _font(FONT_REG, 46)
    for label, text in rows[:2]:
        buy = label.startswith("BUY")
        lines = _wrap(d, text, bf, W - 2 * PAD - 80)
        h = 120 + 62 * len(lines)
        d.rounded_rectangle([PAD, y, W - PAD, y + h], radius=28,
                            fill=COLORS["accent"] if buy else COLORS["card"],
                            outline=None if buy else "#23262C", width=2)
        d.text((PAD + 40, y + 28), label, font=_font(FONT_BOLD, 34), fill="#000000" if buy else COLORS["accent"])
        ty = y + 84
        for line in lines:
            d.text((PAD + 40, ty), line, font=bf, fill="#000000" if buy else COLORS["fg"])
            ty += 62
        y += h + 36


def render_slide(title, body, idx, total, brand, out: Path, meta=None):
    meta = meta or {}
    COLORS["accent"] = ACCENTS.get(meta.get("category"), "#0A8CFF")
    img = Image.new("RGB", (W, H), COLORS["bg"])
    d = ImageDraw.Draw(img)
    _chrome(d, idx, total, brand)
    if idx == 0:
        _hook(d, title, body, meta)
    elif idx == total - 1:
        _verdict(d, title, body)
    else:
        _bullets(d, title, body, {1: "dot", 2: "check", 3: "cross"}.get(idx, "dot"))
    img.save(out, "PNG")


def render_carousel(draft: dict, item_id: str, brand: str, out_dir: Path) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    slides = draft["slides"]
    for i, s in enumerate(slides):
        p = out_dir / f"{item_id}_{i + 1}.png"
        render_slide(s["title"], s["body"], i, len(slides), brand, p, draft.get("meta"))
        paths.append(p.name)
    return paths
