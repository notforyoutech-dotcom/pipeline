"""Renders 1080x1350 carousel slides with Pillow. Edit COLORS and fonts to match your brand."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1350
COLORS = {"bg": "#0F1115", "fg": "#F5F5F2", "accent": "#7CF2B6", "muted": "#8A8F98"}
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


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


def render_slide(title, body, idx, total, brand, out: Path):
    img = Image.new("RGB", (W, H), COLORS["bg"])
    d = ImageDraw.Draw(img)
    pad = 90
    d.rectangle([pad, 110, pad + 90, 118], fill=COLORS["accent"])
    tf = _font(FONT_BOLD, 72 if idx else 84)
    y = 150
    for line in _wrap(d, title, tf, W - 2 * pad):
        d.text((pad, y), line, font=tf, fill=COLORS["fg"])
        y += 96
    y += 50
    bf = _font(FONT_REG, 46)
    for line in _wrap(d, body, bf, W - 2 * pad):
        d.text((pad, y), line, font=bf, fill=COLORS["fg"] if line else COLORS["muted"])
        y += 66
    d.text((pad, H - 110), brand, font=_font(FONT_BOLD, 34), fill=COLORS["accent"])
    d.text((W - pad - 120, H - 110), f"{idx + 1}/{total}", font=_font(FONT_REG, 34), fill=COLORS["muted"])
    img.save(out, "PNG")


def render_carousel(draft: dict, item_id: str, brand: str, out_dir: Path) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    slides = draft["slides"]
    for i, s in enumerate(slides):
        p = out_dir / f"{item_id}_{i + 1}.png"
        render_slide(s["title"], s["body"], i, len(slides), brand, p)
        paths.append(p.name)
    return paths
