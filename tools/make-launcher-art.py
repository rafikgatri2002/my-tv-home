#!/usr/bin/env python3
"""Generate the launcher icon + TV banner for the my-tv-home APK (no font needed).
A minimal clock glyph in warm gold on a dark tile — matches the home screen."""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "..", "android-shell", "res")
GOLD = (244, 199, 126, 255)
BG = (12, 16, 22, 255)


def clock(d, cx, cy, r, w):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=GOLD, width=w)
    d.line([cx, cy, cx, cy - int(r * 0.62)], fill=GOLD, width=w)          # minute hand
    d.line([cx, cy, cx + int(r * 0.42), cy], fill=GOLD, width=w)          # hour hand
    d.ellipse([cx - w, cy - w, cx + w, cy + w], fill=GOLD)


def make_icon(size=192):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=int(size * 0.22), fill=BG)
    clock(d, size // 2, size // 2, int(size * 0.28), max(3, size // 32))
    out = os.path.join(RES, "mipmap-xxhdpi")
    os.makedirs(out, exist_ok=True)
    img.save(os.path.join(out, "ic_launcher.png"))


def make_banner(w=320, h=180):
    img = Image.new("RGB", (w, h), BG[:3])
    d = ImageDraw.Draw(img)
    for y in range(h):                      # subtle vertical gradient
        t = y / h
        d.line([(0, y), (w, y)], fill=(int(12 + 9 * t), int(16 + 11 * t), int(22 + 15 * t)))
    clock(d, 62, h // 2, 40, 5)
    d.line([108, h // 2, w - 36, h // 2], fill=(255, 255, 255, 40), width=1)  # quiet accent
    out = os.path.join(RES, "drawable-xhdpi")
    os.makedirs(out, exist_ok=True)
    img.save(os.path.join(out, "banner.png"))


if __name__ == "__main__":
    make_icon()
    make_banner()
    print("wrote ic_launcher.png (mipmap-xxhdpi) + banner.png (drawable-xhdpi)")
