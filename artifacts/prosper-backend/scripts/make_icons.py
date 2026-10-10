#!/usr/bin/env python3
"""Draw the Prosper mark (the same artwork as prosper-ui's Logo.tsx) into assets/brand: prosper.ico (Windows), prosper-256.png and prosper.svg (Linux).
Run it again after changing the mark.  Needs Pillow."""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "assets" / "brand"
CELLS = [(1, y) for y in range(1, 7)] + [(2, y) for y in range(1, 7)] + [(3, 1), (3, 2), (4, 2), (3, 3), (4, 3), (3, 4), (4, 4), (3, 5)]
TIP = (5, 3)


def render(px: int = 1024) -> Image.Image:
    k = px / 32
    grad = Image.new("RGB", (px, px))
    a, b = (59, 130, 246), (109, 40, 217)
    g = grad.load()
    for y in range(px):
        for x in range(px):
            t = (x + y) / (2 * px - 2)
            g[x, y] = tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
    mask = Image.new("L", (px, px), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, px - 1, px - 1], radius=8 * k, fill=255)
    img = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)
    for x, y in CELLS:
        d.rectangle([(4 + 3 * x) * k, (4 + 3 * y) * k, (7 + 3 * x) * k - 1, (7 + 3 * y) * k - 1], fill=(255, 255, 255, 255))
    x, y = TIP
    d.rectangle([(4 + 3 * x) * k, (4 + 3 * y) * k, (7 + 3 * x) * k - 1, (7 + 3 * y) * k - 1], fill=(74, 222, 128, 255))
    return img


def svg() -> str:
    body = "".join(f'<rect x="{4 + 3 * x}" y="{4 + 3 * y}" width="3" height="3"/>' for x, y in CELLS)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" shape-rendering="crispEdges"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
            '<stop offset="0" stop-color="#3b82f6"/><stop offset="1" stop-color="#6d28d9"/></linearGradient></defs><rect width="32" height="32" rx="8" fill="url(#g)"/>'
            f'<g fill="#fff">{body}</g><rect x="{4 + 3 * TIP[0]}" y="{4 + 3 * TIP[1]}" width="3" height="3" fill="#4ade80"/></svg>\n')


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    big = render(1024)
    big.resize((256, 256), Image.LANCZOS).save(OUT / "prosper-256.png")
    big.save(OUT / "prosper.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    (OUT / "prosper.svg").write_text(svg())
    print("wrote", [p.name for p in sorted(OUT.iterdir())])
