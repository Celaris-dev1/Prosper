#!/usr/bin/env python3
"""Make the Prosper icons in assets/brand from the artwork prosper-source.png: prosper.ico (Windows) and prosper-256.png (Linux and macOS).
prosper.svg (and prosper-ui's public/favicon.svg and components/Logo.tsx) hold the same artwork as vector shapes.
Run it again after replacing prosper-source.png.  Needs Pillow."""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "assets" / "brand"
BOX = (243, 256, 1023, 1036)          # the square around the mark in the 1254 px source
RADIUS = 170


def render(px: int = 1024) -> Image.Image:
    art = Image.open(OUT / "prosper-source.png").convert("RGB").crop(BOX).resize((px, px), Image.LANCZOS)
    mask = Image.new("L", (px, px), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, px - 1, px - 1], radius=RADIUS * px / (BOX[2] - BOX[0]), fill=255)
    img = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    img.paste(art, (0, 0), mask)
    return img


if __name__ == "__main__":
    big = render(1024)
    big.resize((256, 256), Image.LANCZOS).save(OUT / "prosper-256.png")
    big.save(OUT / "prosper.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    print("wrote", [p.name for p in sorted(OUT.iterdir())])
