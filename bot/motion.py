"""Procedural motion b-roll: original animated backgrounds drawn in code (no stock footage, no licensing)."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RW, RH = 1080, 1920
GRID = 120


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


class MotionBg:
    def __init__(self, accent="#0A8CFF", seed=7):
        self.acc = np.array(_hex(accent), dtype=np.float32)
        rnd = random.Random(seed)
        # perspective-free scrolling grid, drawn once, taller than the frame
        g = Image.new("RGB", (RW, RH + GRID), (4, 6, 10))
        d = ImageDraw.Draw(g)
        for x in range(0, RW + 1, GRID):
            d.line([(x, 0), (x, RH + GRID)], fill=(14, 20, 30), width=2)
        for y in range(0, RH + GRID + 1, GRID):
            d.line([(0, y), (RW, y)], fill=(14, 20, 30), width=2)
        self.grid = np.asarray(g)
        # glowing dots rising at different speeds
        self.parts = [(rnd.uniform(0, RW), rnd.uniform(0, RH), rnd.uniform(30, 110), rnd.uniform(3, 9)) for _ in range(46)]
        yy, xx = np.mgrid[0:RH, 0:1]  # for the sweep band
        self.yy = yy.astype(np.float32)
        # vignette
        vy, vx = np.mgrid[0:RH, 0:RW]
        r = np.sqrt(((vx - RW / 2) / (RW / 2)) ** 2 + ((vy - RH / 2) / (RH / 2)) ** 2)
        self.vig = np.clip(1.15 - 0.55 * r, 0.35, 1.0).astype(np.float32)[..., None]

    def frame(self, t):
        off = int((t * 28) % GRID)
        base = self.grid[GRID - off: GRID - off + RH].astype(np.float32)
        # light sweep: a soft accent band travelling down every 5 seconds
        pos = ((t % 5.0) / 5.0) * (RH + 600) - 300
        band = np.exp(-((self.yy - pos) / 160.0) ** 2) * 0.22
        base += band[:, :, None] * self.acc[None, None, :]
        img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(img, "RGBA")
        for x, y0, v, s in self.parts:
            y = (y0 - v * t) % RH
            xx = x + 18 * math.sin(t * 0.9 + x)
            a = int(60 + 50 * math.sin(t * 2 + y0))
            col = tuple(int(c) for c in self.acc) + (a,)
            d.ellipse([xx - s, y - s, xx + s, y + s], fill=col)
        img = img.filter(ImageFilter.GaussianBlur(1.2))
        out = np.asarray(img).astype(np.float32) * self.vig
        return out
