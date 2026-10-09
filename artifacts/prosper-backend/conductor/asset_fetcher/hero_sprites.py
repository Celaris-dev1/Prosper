"""
Hero sprites - procedural side-view platformer player frames.

Draws ten chunky cartoon heroes (Kenney "New Platformer Pack" look: flat
colours, one shade and one highlight tone, dark outline, big eyes) as RGBA
PNG frames: idle, walk_a, walk_b, jump and hit. Pillow only.

Drawing happens on a 4x supersampled canvas in a fixed 128-unit logical grid
(facing right, ground line at y=115) and is downsampled with LANCZOS.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from PIL import Image, ImageDraw

HEROES = ("penguin", "fox", "knight", "robot", "cat", "frog", "bear", "ninja", "astronaut", "slime")

GRID = 128.0
GROUND = 115.0
SUPERSAMPLE = 4
OL = 3.0  # outline width in grid units (~3px at 128)
TILT_DEG = 8.0  # hit recoil: lean backwards (counterclockwise)
FIT_SCALE = 0.88  # drawings sit ~121/128 tall; scaled so feet land near 115/128

OUT = (34, 36, 48, 255)
WHITE = (255, 255, 255, 255)
PINK = (255, 150, 170, 255)

# ---------------------------------------------------------------- text lookup

_ALIASES = {
    "penguin": "penguin",
    "fox": "fox",
    "knight": "knight",
    "robot": "robot",
    "cat": "cat",
    "kitty": "cat",
    "kitten": "cat",
    "frog": "frog",
    "toad": "frog",
    "bear": "bear",
    "ninja": "ninja",
    "samurai": "ninja",
    "astronaut": "astronaut",
    "cosmonaut": "astronaut",
    "slime": "slime",
}


def _hero_for_token(tok: str) -> Optional[str]:
    candidates = [tok]
    if tok.endswith("ies"):
        candidates.append(tok[:-3] + "y")
    if tok.endswith("es"):
        candidates.append(tok[:-2])
    if tok.endswith("s"):
        candidates.append(tok[:-1])
    for cand in candidates:
        if cand in _ALIASES:
            return _ALIASES[cand]
    return None


def hero_for(text: str) -> Optional[str]:
    """Return the hero named by the first matching word in ``text``, or None."""
    if not text or not isinstance(text, str):
        return None
    for tok in re.findall(r"[a-z]+", text.lower()):
        hero = _hero_for_token(tok)
        if hero:
            return hero
    return None


# ---------------------------------------------------------------- poses

@dataclass(frozen=True)
class _Pose:
    leg: float = 0.0  # stride: +1 front leg forward, -1 back
    arm: float = 0.0  # arm swing, opposite to legs
    bob: float = 0.0  # whole-body vertical offset in grid units
    jump: bool = False
    hit: bool = False


_POSES = {
    "idle": _Pose(),
    "walk_a": _Pose(leg=1.0, arm=-1.0),
    "walk_b": _Pose(leg=-1.0, arm=1.0, bob=-1.5),
    "jump": _Pose(jump=True),
    "hit": _Pose(hit=True),
}


# ---------------------------------------------------------------- canvas

class _Canvas:
    """Draws in 128-unit logical coordinates onto a supersampled RGBA layer."""

    def __init__(self, px: int):
        self.img = Image.new("RGBA", (px, px), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        self.k = px / GRID

    def _box(self, x0, y0, x1, y1):
        k = self.k
        return [x0 * k, y0 * k, x1 * k, y1 * k]

    def ell(self, cx, cy, rx, ry, fill, ol=OL):
        if ol > 0:
            self.d.ellipse(self._box(cx - rx - ol, cy - ry - ol, cx + rx + ol, cy + ry + ol), fill=OUT)
        self.d.ellipse(self._box(cx - rx, cy - ry, cx + rx, cy + ry), fill=fill)

    def rr(self, x0, y0, x1, y1, r, fill, ol=OL):
        if ol > 0:
            self.d.rounded_rectangle(self._box(x0 - ol, y0 - ol, x1 + ol, y1 + ol),
                                     radius=(r + ol) * self.k, fill=OUT)
        self.d.rounded_rectangle(self._box(x0, y0, x1, y1), radius=r * self.k, fill=fill)

    def _stroke(self, x0, y0, x1, y1, w, fill):
        k = self.k
        self.d.line([(x0 * k, y0 * k), (x1 * k, y1 * k)], fill=fill, width=max(1, round(w * k)))
        rad = w * k / 2
        for x, y in ((x0, y0), (x1, y1)):
            self.d.ellipse([x * k - rad, y * k - rad, x * k + rad, y * k + rad], fill=fill)

    def cap(self, x0, y0, x1, y1, w, fill, ol=OL):
        """Capsule (thick rounded line) with outline."""
        if ol > 0:
            self._stroke(x0, y0, x1, y1, w + 2 * ol, OUT)
        self._stroke(x0, y0, x1, y1, w, fill)

    def poly(self, pts, fill, ol=OL):
        if ol > 0:
            closed = list(pts) + [pts[0]]
            for (x0, y0), (x1, y1) in zip(closed, closed[1:]):
                self._stroke(x0, y0, x1, y1, 2 * ol, OUT)
        self.d.polygon([(x * self.k, y * self.k) for x, y in pts], fill=fill)

    def line(self, pts, fill, w):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            self._stroke(x0, y0, x1, y1, w, fill)


def _eye(c: _Canvas, x, y, r, hit, sclera=WHITE, pupil=OUT, look=0.35, xcol=OUT):
    if hit:
        s = r * 0.8
        c.line([(x - s, y - s), (x + s, y + s)], xcol, 1.8)
        c.line([(x - s, y + s), (x + s, y - s)], xcol, 1.8)
        return
    c.ell(x, y, r, r * 1.05, sclera, ol=1.2)
    c.ell(x + look * r, y + 0.1 * r, r * 0.5, r * 0.55, pupil, ol=0)
    c.ell(x + look * r - 0.25 * r, y - 0.3 * r, r * 0.2, r * 0.2, WHITE, ol=0)


def _hand(p: _Pose, sx, sy, front: bool):
    if p.jump:
        return (sx + 8, sy - 24) if front else (sx - 4, sy - 26)
    if front:
        return (sx + 4 + 5 * p.arm, sy + 22)
    return (sx - 4 - 5 * p.arm, sy + 22)


def _arm(c: _Canvas, p: _Pose, sx, sy, front, col, hand_col=None, w=7.0, hand=None):
    hx, hy = hand if hand is not None else _hand(p, sx, sy, front)
    c.cap(sx, sy, hx, hy, w, col)
    c.ell(hx, hy, w / 2 + 0.5, w / 2 + 0.5, hand_col or col)


def _legs(c: _Canvas, p: _Pose, hip_back, hip_front, hip_y, col, foot_col, w=7.0, foot_rx=7.0):
    if p.jump:
        for hx in (hip_back, hip_front):
            fx, fy = hx + 4, 104.0
            c.cap(hx, hip_y, fx, fy, w, col)
            c.ell(fx + 2, fy + 1, foot_rx - 1, 3.2, foot_col)
        return
    back_x = hip_back - 6 * p.leg
    back_y = GROUND - 3.5 - 3 * max(0.0, -p.leg)
    front_x = hip_front + 6 * p.leg
    front_y = GROUND - 3.5 - 3 * max(0.0, p.leg)
    for hx, fx, fy in ((hip_back, back_x, back_y), (hip_front, front_x, front_y)):
        c.cap(hx, hip_y, fx, fy, w, col)
        c.ell(fx + 2, fy, foot_rx, 3.5, foot_col)


# ---------------------------------------------------------------- heroes

PENGUIN_BLACK = (38, 42, 52, 255)
PENGUIN_HI = (66, 72, 88, 255)
PENGUIN_FLIPPER = (56, 62, 76, 255)
ORANGE = (255, 150, 44, 255)
ORANGE_SH = (214, 110, 30, 255)
BELLY = (246, 247, 251, 255)


def _penguin(c: _Canvas, p: _Pose):
    _legs(c, p, 56, 68, 100, ORANGE_SH, ORANGE, w=6, foot_rx=8)
    c.ell(62, 76, 28, 38, PENGUIN_BLACK)
    c.ell(56, 60, 9, 12, PENGUIN_HI, ol=0)
    c.ell(70, 86, 16, 24, BELLY, ol=0)
    c.poly([(88, 60), (103, 66), (88, 72)], ORANGE)
    _eye(c, 68, 54, 5.5, p.hit)
    _eye(c, 79, 54, 5.0, p.hit)
    if p.jump:
        _arm(c, p, 58, 72, True, PENGUIN_FLIPPER, hand=(74, 48), w=6)
    else:
        _arm(c, p, 58, 72, True, PENGUIN_FLIPPER, hand=(56 + 3 * p.arm, 96), w=6)


FOX_OR = (242, 128, 42, 255)
FOX_SH = (204, 94, 30, 255)
FOX_HI = (255, 176, 96, 255)
FOX_INNER = (255, 206, 170, 255)
FOX_DARK = (58, 42, 40, 255)


def _fox(c: _Canvas, p: _Pose):
    tip_y = 58 if p.jump else 68 + 2.5 * p.arm
    c.cap(44, 84, 22, tip_y, 9, FOX_OR)
    c.ell(21, tip_y, 5.5, 5, WHITE)
    _legs(c, p, 46, 76, 96, FOX_SH, FOX_DARK, w=7, foot_rx=7)
    c.poly([(70, 50), (72, 28), (86, 44)], FOX_OR)
    c.poly([(74, 46), (75, 36), (82, 45)], FOX_INNER, ol=0)
    c.poly([(82, 46), (90, 28), (94, 52)], FOX_SH)
    c.ell(60, 86, 28, 18, FOX_OR)
    c.ell(56, 78, 14, 5, FOX_HI, ol=0)
    c.ell(78, 90, 7, 10, WHITE, ol=0)
    c.poly([(88, 54), (106, 64), (92, 72)], FOX_OR)
    c.ell(80, 60, 17, 15, FOX_OR)
    c.ell(96, 68, 8, 5, WHITE, ol=0)
    c.ell(106, 63, 3, 2.5, OUT, ol=0)
    _eye(c, 82, 56, 4.6, p.hit)
    _arm(c, p, 68, 80, True, FOX_SH, FOX_DARK, w=6)


KNIGHT_STEEL = (164, 172, 186, 255)
KNIGHT_SH = (112, 120, 136, 255)
KNIGHT_HI = (216, 222, 232, 255)
KNIGHT_RED = (214, 58, 64, 255)
KNIGHT_VISOR = (44, 50, 64, 255)
KNIGHT_GOLD = (232, 182, 62, 255)
KNIGHT_BOOT = (70, 74, 88, 255)
KNIGHT_GLOW = (150, 230, 255, 255)


def _knight(c: _Canvas, p: _Pose):
    _arm(c, p, 52, 74, False, KNIGHT_SH, w=8)
    _legs(c, p, 56, 70, 98, KNIGHT_SH, KNIGHT_BOOT, w=8, foot_rx=8)
    c.poly([(56, 34), (38, 24), (36, 34), (30, 40), (44, 42), (60, 40)], KNIGHT_RED)
    c.rr(46, 64, 82, 104, 8, KNIGHT_STEEL)
    c.rr(50, 68, 58, 84, 3, KNIGHT_HI, ol=0)
    c.rr(46, 88, 82, 94, 2, KNIGHT_SH, ol=0)
    c.ell(64, 46, 17, 17, KNIGHT_STEEL)
    c.rr(54, 42, 78, 52, 4, KNIGHT_VISOR, ol=0)
    _eye(c, 62, 47, 3.4, p.hit, sclera=KNIGHT_GLOW, pupil=KNIGHT_VISOR, look=0.3, xcol=WHITE)
    _eye(c, 71, 47, 3.4, p.hit, sclera=KNIGHT_GLOW, pupil=KNIGHT_VISOR, look=0.3, xcol=WHITE)
    if p.jump:
        hx, hy = 88, 52
    else:
        hx, hy = 84 + 2 * p.arm, 84
    _arm(c, p, 70, 76, True, KNIGHT_STEEL, w=6, hand=(hx, hy))
    c.poly([(hx, hy - 3), (hx + 26, hy - 27), (hx + 29, hy - 24), (hx + 3, hy + 3)], KNIGHT_HI, ol=1.5)
    c.cap(hx - 4, hy - 4, hx + 4, hy + 4, 2.5, KNIGHT_GOLD, ol=1)


ROBOT_METAL = (190, 198, 208, 255)
ROBOT_SH = (128, 138, 152, 255)
ROBOT_JOINT = (90, 96, 110, 255)
ROBOT_SCREEN = (40, 48, 62, 255)
ROBOT_CYAN = (80, 230, 255, 255)
ROBOT_RED = (230, 70, 60, 255)


def _robot(c: _Canvas, p: _Pose):
    _arm(c, p, 52, 74, False, ROBOT_JOINT, ROBOT_SH, w=7)
    _legs(c, p, 56, 70, 100, ROBOT_JOINT, ROBOT_SH, w=8, foot_rx=9)
    c.cap(64, 34, 64, 22, 2.5, ROBOT_JOINT)
    c.ell(64, 19, 4.5, 4.5, ROBOT_RED)
    c.rr(46, 62, 82, 104, 8, ROBOT_METAL)
    c.rr(54, 74, 74, 92, 4, ROBOT_SH, ol=0)
    c.ell(60, 82, 2.5, 2.5, ROBOT_CYAN, ol=0)
    c.ell(68, 82, 2.5, 2.5, ROBOT_RED, ol=0)
    c.rr(46, 32, 82, 64, 10, ROBOT_METAL)
    c.rr(52, 40, 76, 58, 7, ROBOT_SCREEN, ol=0)
    c.ell(48, 48, 2.5, 4, ROBOT_JOINT, ol=0)
    c.ell(80, 48, 2.5, 4, ROBOT_JOINT, ol=0)
    _eye(c, 65, 49, 7.5, p.hit, sclera=ROBOT_CYAN, pupil=ROBOT_SCREEN, look=0.25, xcol=ROBOT_CYAN)
    _arm(c, p, 76, 74, True, ROBOT_METAL, ROBOT_JOINT, w=7)


CAT_GREY = (150, 156, 170, 255)
CAT_SH = (108, 114, 130, 255)
CAT_WHITE = (238, 240, 246, 255)
CAT_BELLY = (222, 226, 236, 255)
CAT_EYE = (150, 230, 120, 255)


def _cat(c: _Canvas, p: _Pose):
    tip_y = 52 if p.jump else 72 + 2 * p.arm
    c.cap(40, 92, 22, tip_y, 6.5, CAT_GREY)
    _arm(c, p, 52, 80, False, CAT_SH, CAT_WHITE, w=6)
    _legs(c, p, 46, 70, 100, CAT_SH, CAT_WHITE, w=6, foot_rx=6)
    c.poly([(66, 48), (66, 26), (80, 42)], CAT_GREY)
    c.poly([(69, 44), (68, 33), (76, 42)], PINK, ol=0)
    c.poly([(78, 46), (90, 26), (92, 50)], CAT_GREY)
    c.poly([(81, 44), (88, 33), (89, 46)], PINK, ol=0)
    c.ell(58, 88, 26, 17, CAT_GREY)
    c.ell(56, 95, 15, 8, CAT_BELLY, ol=0)
    c.ell(78, 60, 17, 15, CAT_GREY)
    c.poly([(92, 63), (97, 63), (94.5, 67)], PINK, ol=0.8)
    c.line([(96, 66), (112, 62)], OUT, 1.2)
    c.line([(96, 68), (112, 71)], OUT, 1.2)
    _eye(c, 72, 58, 4.8, p.hit, sclera=CAT_EYE, pupil=OUT, look=0.25)
    _eye(c, 86, 57, 4.5, p.hit, sclera=CAT_EYE, pupil=OUT, look=0.25)
    _arm(c, p, 68, 80, True, CAT_GREY, CAT_WHITE, w=6)


FROG_GREEN = (104, 196, 74, 255)
FROG_SH = (64, 150, 56, 255)
FROG_BELLY = (206, 240, 150, 255)


def _frog(c: _Canvas, p: _Pose):
    _legs(c, p, 44, 76, 100, FROG_SH, FROG_SH, w=8, foot_rx=10)
    c.ell(62, 90, 30, 19, FROG_GREEN)
    c.ell(64, 94, 18, 10, FROG_BELLY, ol=0)
    c.ell(64, 66, 26, 18, FROG_GREEN)
    _eye(c, 52, 50, 9.5, p.hit, look=0.3)
    _eye(c, 76, 50, 9.5, p.hit, look=0.3)
    c.line([(48, 70), (66, 74), (88, 68)], OUT, 2.2)
    _arm(c, p, 80, 84, True, FROG_SH, FROG_GREEN, w=6)


BEAR_BROWN = (138, 90, 58, 255)
BEAR_SH = (104, 64, 40, 255)
BEAR_TAN = (222, 184, 134, 255)
BEAR_NOSE = (50, 36, 30, 255)


def _bear(c: _Canvas, p: _Pose):
    _arm(c, p, 50, 78, False, BEAR_SH, BEAR_TAN, w=9)
    _legs(c, p, 48, 76, 100, BEAR_SH, BEAR_TAN, w=9, foot_rx=9)
    c.ell(58, 40, 8, 8, BEAR_BROWN)
    c.ell(84, 40, 8, 8, BEAR_BROWN)
    c.ell(58, 41, 4, 4, BEAR_SH, ol=0)
    c.ell(84, 41, 4, 4, BEAR_SH, ol=0)
    c.ell(60, 88, 27, 21, BEAR_BROWN)
    c.ell(66, 94, 15, 12, BEAR_TAN, ol=0)
    c.ell(72, 58, 20, 17, BEAR_BROWN)
    c.ell(84, 66, 10, 8, BEAR_TAN, ol=1.5)
    c.ell(92, 61, 4.5, 3.5, BEAR_NOSE, ol=0)
    _eye(c, 74, 52, 4.8, p.hit, look=0.2)
    _arm(c, p, 70, 82, True, BEAR_BROWN, BEAR_TAN, w=9)


NINJA_BLACK = (34, 34, 46, 255)
NINJA_HI = (60, 62, 82, 255)
NINJA_RED = (222, 52, 62, 255)
NINJA_RED_SH = (168, 34, 44, 255)


def _ninja(c: _Canvas, p: _Pose):
    t = -3.0 if p.jump else 2.5 * p.arm
    c.poly([(50, 38), (26, 30 + t), (30, 38 + t), (50, 44)], NINJA_RED)
    c.poly([(50, 40), (28, 46 + t), (34, 52 + t), (50, 47)], NINJA_RED_SH)
    _arm(c, p, 52, 72, False, NINJA_BLACK, w=7)
    _legs(c, p, 56, 70, 100, NINJA_BLACK, NINJA_HI, w=7, foot_rx=8)
    c.rr(50, 62, 78, 106, 8, NINJA_BLACK)
    c.rr(54, 66, 62, 76, 3, NINJA_HI, ol=0)
    c.rr(50, 88, 78, 94, 2, NINJA_RED, ol=0)
    c.ell(64, 48, 16, 16, NINJA_BLACK)
    c.rr(48, 36, 80, 42, 2, NINJA_RED, ol=0)
    c.rr(66, 45, 82, 52, 3, WHITE, ol=0)
    c.ell(76, 48.5, 2.6, 2.6, NINJA_BLACK, ol=0)
    if p.hit:
        c.line([(70, 44), (80, 53)], WHITE, 1.6)
        c.line([(70, 53), (80, 44)], WHITE, 1.6)
    _arm(c, p, 74, 74, True, NINJA_BLACK, w=7)


ASTRO_WHITE = (238, 242, 248, 255)
ASTRO_SH = (186, 194, 208, 255)
ASTRO_VISOR = (44, 70, 120, 255)
ASTRO_VISOR_HI = (168, 214, 255, 255)
ASTRO_GREY = (120, 128, 144, 255)
ASTRO_BOOT = (96, 104, 120, 255)


def _astronaut(c: _Canvas, p: _Pose):
    _arm(c, p, 52, 76, False, ASTRO_SH, ASTRO_GREY, w=7)
    _legs(c, p, 56, 72, 100, ASTRO_SH, ASTRO_BOOT, w=8, foot_rx=8)
    c.rr(34, 64, 52, 98, 6, ASTRO_SH)
    c.rr(48, 62, 80, 104, 12, ASTRO_WHITE)
    c.rr(60, 76, 72, 84, 3, ASTRO_SH, ol=0)
    c.ell(66, 80, 2, 2, (255, 96, 96, 255), ol=0)
    c.ell(64, 46, 20, 19, ASTRO_WHITE)
    c.ell(70, 48, 13, 11, ASTRO_VISOR, ol=1.5)
    c.ell(66, 42, 5, 2.5, ASTRO_VISOR_HI, ol=0)
    _eye(c, 68, 50, 3.6, p.hit, sclera=WHITE, pupil=ASTRO_VISOR, look=0.3, xcol=WHITE)
    _arm(c, p, 74, 80, True, ASTRO_WHITE, ASTRO_GREY, w=7)


SLIME_BLUE = (92, 200, 240, 255)
SLIME_SH = (60, 150, 200, 255)
SLIME_HI = (214, 246, 255, 255)


def _slime(c: _Canvas, p: _Pose):
    ground = 105.0 if p.jump else GROUND
    if p.jump:
        rx, ry = 26.0, 44.0
    elif p.leg > 0:
        rx, ry = 36.0, 36.0
    elif p.leg < 0:
        rx, ry = 31.0, 41.0
    else:
        rx, ry = 33.0, 39.0
    cy = ground - ry
    c.ell(64, cy, rx, ry, SLIME_BLUE)
    c.ell(64, ground - 9, rx * 0.8, 7, SLIME_SH, ol=0)
    c.ell(52, cy - ry * 0.5, rx * 0.28, ry * 0.18, SLIME_HI, ol=0)
    ey = cy + 4
    _eye(c, 56, ey, 6.5, p.hit, look=0.35)
    _eye(c, 74, ey, 6.5, p.hit, look=0.35)


_DRAWERS: dict[str, Callable[[_Canvas, _Pose], None]] = {
    "penguin": _penguin,
    "fox": _fox,
    "knight": _knight,
    "robot": _robot,
    "cat": _cat,
    "frog": _frog,
    "bear": _bear,
    "ninja": _ninja,
    "astronaut": _astronaut,
    "slime": _slime,
}


# ---------------------------------------------------------------- rendering

def _fit_to_frame(layer: Image.Image, px: int, k: float) -> Image.Image:
    """Shrink the drawing so its outline bottom sits on the ground line and it fills ~60-70% of the height."""
    n = round(px * FIT_SCALE)
    scaled = layer.resize((n, n), Image.LANCZOS)
    s = n / px
    dx = round((64 - 64 * s) * k)
    dy = round((GROUND - (GROUND + 6) * s) * k)
    out = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    out.paste(scaled, (dx, dy), scaled.getchannel("A"))
    return out


def _draw_frame(hero: str, pose: _Pose, size: int) -> Image.Image:
    px = size * SUPERSAMPLE
    canvas = _Canvas(px)
    _DRAWERS[hero](canvas, pose)
    layer = _fit_to_frame(canvas.img, px, canvas.k)
    k = canvas.k
    if pose.hit:
        layer = layer.rotate(TILT_DEG, resample=Image.BICUBIC, center=(64 * k, GROUND * k))
    if pose.bob:
        moved = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        moved.paste(layer, (0, round(pose.bob * k)), layer.getchannel("A"))
        layer = moved
    if pose.hit:
        rgb = Image.blend(layer.convert("RGB"), Image.new("RGB", layer.size, (235, 60, 60)), 0.3)
        rgb.putalpha(layer.getchannel("A"))
        layer = rgb
    return layer.resize((size, size), Image.LANCZOS)


def render(hero: str, out_dir: Path, size: int = 128) -> dict[str, Path]:
    """Write player_{idle,walk_a,walk_b,jump,hit}.png for ``hero`` into ``out_dir``."""
    if hero not in _DRAWERS:
        raise ValueError(f"unknown hero: {hero!r}")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for name, pose in _POSES.items():
        path = out / f"player_{name}.png"
        _draw_frame(hero, pose, size).save(path)
        paths[f"player_{name}"] = path
    return paths
