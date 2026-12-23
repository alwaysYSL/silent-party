#!/usr/bin/env python3
"""
SILENT PARTY - generator aset pixel art.

Semua sprite dibuat dari kode di sini SEKALI, lalu disimpan sebagai PNG + JSON manifest
di assets/sprites/. Game hanya membaca PNG/JSON tersebut, jadi menambah NPC/prop baru
cukup dengan menambah entri data di file ini lalu menjalankan ulang:

    python tools/gen_sprites.py

Output:
    assets/sprites/characters.png + characters.json   (atlas karakter, 24x24 per frame)
    assets/sprites/tiles.png      + tiles.json        (tile 16x16)
    assets/sprites/props.png      + props.json        (furniture / objek)
    assets/sprites/fx.png         + fx.json           (darah, api, ledakan, ikon)
    assets/sprites/ui.png         + ui.json           (joystick, tombol, ikon)
    assets/sprites/glow.png                           (radial glow untuk blend add)
    assets/fonts/pixel.png        + pixel.fnt         (font bitmap 5x7, format BMFont)
"""
import json
import math
import os
import random

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")
FNT = os.path.join(ROOT, "assets", "fonts")
os.makedirs(SPR, exist_ok=True)
os.makedirs(FNT, exist_ok=True)

OUTLINE = (18, 14, 30, 255)


def rgba(c, a=255):
    return (c[0], c[1], c[2], a)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


class Canvas:
    """Kanvas RGBA kecil dengan helper menggambar piksel."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.px = self.img.load()

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[x, y] = rgba(c) if len(c) == 3 else c

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.px[x, y]
        return (0, 0, 0, 0)

    def rect(self, x0, y0, x1, y1, c):
        """Isi persegi inklusif (x0..x1, y0..y1)."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, c)

    def hline(self, x0, x1, y, c):
        self.rect(x0, y, x1, y, c)

    def vline(self, x, y0, y1, c):
        self.rect(x, y0, x, y1, c)

    def circle(self, cx, cy, r, c, fill=True):
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if (fill and d <= r) or (not fill and r - 1 < d <= r):
                    self.set(x, y, c)

    def outline(self, color=OUTLINE):
        """Tambah outline 1px di sekeliling semua piksel opaque (4-neighbour)."""
        src = [[self.px[x, y][3] > 0 for x in range(self.w)] for y in range(self.h)]
        for y in range(self.h):
            for x in range(self.w):
                if src[y][x]:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < self.w and 0 <= ny < self.h and src[ny][nx]:
                        self.px[x, y] = color
                        break

    def paste(self, other, ox, oy):
        self.img.alpha_composite(other.img, (ox, oy))


# =============================================================================
# FX
# =============================================================================
def build_fx():
    rnd = random.Random(11)
    frames = {}

    def blood(seed, size=16, n=7):
        r = random.Random(seed)
        c = Canvas(size, size)
        cx = cy = size / 2
        c.circle(cx, cy, size * 0.22, (150, 10, 24))
        for _ in range(n):
            a = r.uniform(0, math.tau)
            d = r.uniform(2, size * 0.45)
            c.circle(cx + math.cos(a) * d, cy + math.sin(a) * d * 0.7, r.uniform(0.8, 2.2), (150, 10, 24))
        for _ in range(4):
            x, y = r.randrange(size), r.randrange(size)
            if c.get(x, y)[3]:
                c.set(x, y, (190, 24, 40))
        return c

    for i in range(4):
        frames["blood_%d" % i] = blood(100 + i)
    for i in range(2):
        frames["drip_%d" % i] = blood(200 + i, 8, 2)

    def scorch(seed):
        r = random.Random(seed)
        c = Canvas(16, 16)
        for _ in range(26):
            c.circle(r.uniform(3, 13), r.uniform(3, 13), r.uniform(1, 3), (20, 16, 18, 170))
        return c

    frames["scorch_0"] = scorch(1)
    frames["scorch_1"] = scorch(2)

    # api: 4 frame 16x24
    for f in range(4):
        r = random.Random(300 + f)
        c = Canvas(16, 24)
        for layer, col in ((0, (200, 40, 20)), (1, (255, 120, 30)), (2, (255, 220, 80))):
            for i in range(5 - layer):
                x = 8 + r.uniform(-4 + layer, 4 - layer)
                h = r.uniform(8, 18) - layer * 4
                base = 22
                w = 3.5 - layer
                for yy in range(int(base - h), base):
                    t = (base - yy) / h
                    ww = max(0.6, w * (1 - t * 0.8))
                    sway = math.sin((yy + f * 3) * 0.6) * 1.2 * t
                    for xx in range(int(x - ww + sway), int(x + ww + sway) + 1):
                        c.set(xx, yy, col)
        frames["fire_%d" % f] = c

    # ledakan: 6 frame 48x48
    for f in range(6):
        c = Canvas(48, 48)
        t = (f + 1) / 6
        r_out = 6 + t * 18
        r = random.Random(400 + f)
        if f < 4:
            c.circle(24, 24, r_out, (255, 120, 30))
            c.circle(24, 24, r_out * 0.75, (255, 200, 60))
            c.circle(24, 24, r_out * 0.45 * (1 - t * 0.6), (255, 255, 220))
        else:
            for _ in range(14):
                a = r.uniform(0, math.tau)
                d = r.uniform(4, r_out)
                c.circle(24 + math.cos(a) * d, 24 + math.sin(a) * d, r.uniform(2, 5), (70, 60, 70, 200))
            c.circle(24, 24, r_out * 0.3, (255, 140, 40))
        frames["explosion_%d" % f] = c

    for f in range(4):
        c = Canvas(16, 16)
        rr = 3 + f * 1.5
        c.circle(8, 8, rr, (120, 120, 130, 200 - f * 45))
        frames["smoke_%d" % f] = c

    # ikon alert
    def icon_q(col):
        c = Canvas(7, 11)
        pat = ["  ###  ", " ## ## ", "    ## ", "   ##  ", "  ##   ", "  ##   ", "       ", "  ##   "]
        for y, row in enumerate(pat):
            for x, ch in enumerate(row):
                if ch == "#":
                    c.set(x, y + 1, col)
        c.outline()
        return c

    def icon_ex(col):
        c = Canvas(6, 12)
        for y in range(1, 8):
            c.rect(2, y, 3, y, col)
        c.rect(2, 9, 3, 10, col)
        c.outline()
        return c

    frames["icon_q"] = icon_q((255, 220, 40))
    frames["icon_ex_y"] = icon_ex((255, 200, 40))
    frames["icon_ex_r"] = icon_ex((255, 40, 60))

    c = Canvas(9, 9)
    c.circle(4.5, 4, 3.5, (150, 236, 60))
    c.set(3, 3, (20, 30, 10))
    c.set(6, 3, (20, 30, 10))
    c.hline(3, 6, 6, (20, 30, 10))
    c.outline()
    frames["icon_poison"] = c

    c = Canvas(9, 9)
    for (x, y) in ((1, 1), (2, 1), (3, 1), (3, 2), (2, 3), (1, 4), (2, 4), (3, 4), (5, 4), (6, 4), (6, 5), (5, 6), (6, 6)):
        c.set(x, y, (200, 220, 255))
    frames["icon_zzz"] = c

    c = Canvas(12, 12)
    for (x0, y0, x1, y1) in ((6, 0, 3, 5), (3, 5, 8, 5), (8, 5, 4, 11)):
        steps = max(abs(x1 - x0), abs(y1 - y0))
        for i in range(steps + 1):
            c.set(round(x0 + (x1 - x0) * i / steps), round(y0 + (y1 - y0) * i / steps), (255, 255, 140))
    frames["spark"] = c

    # ---- sampah pesta (decal lantai) ----
    def litter(pattern, pal):
        c = Canvas(len(pattern[0]), len(pattern))
        for y, row in enumerate(pattern):
            for x, ch in enumerate(row):
                if ch != ".":
                    c.set(x, y, pal[ch])
        return c

    frames["litter_cup"] = litter([".rrR", "rrrR", "wrrR"], {"r": (200, 40, 50), "R": (140, 24, 34), "w": (240, 240, 240)})
    frames["litter_cup2"] = litter(["rr", "rr", "RR", "ww"], {"r": (200, 40, 50), "R": (140, 24, 34), "w": (240, 240, 240)})
    frames["litter_can"] = litter(["sbbbs", "bBBBb"], {"s": (200, 200, 210), "b": (60, 120, 200), "B": (40, 80, 150)})
    frames["litter_can2"] = litter(["sggs", "gGGg"], {"s": (200, 200, 210), "g": (90, 170, 80), "G": (60, 120, 60)})
    frames["litter_bottle"] = litter(["..gggg", "GgggggG", "..gggg"], {"g": (60, 140, 80), "G": (40, 90, 50)})
    frames["litter_bottle2"] = litter(["..bbbb", "Bbbbbbb", "..bbbb"], {"b": (140, 90, 40), "B": (90, 56, 26)})
    frames["litter_plate"] = litter([".www.", "wwoww", ".www."], {"w": (236, 236, 236), "o": (220, 120, 60)})
    frames["litter_pizza"] = litter(["yyyy.", "yrryy", "yyryy", ".yyy."], {"y": (230, 180, 80), "r": (200, 60, 40)})
    frames["litter_chips"] = litter([".y.y", "y.yy", ".yy."], {"y": (240, 200, 70)})
    frames["litter_napkin"] = litter(["ww.", "www", ".ww"], {"w": (226, 226, 220)})
    rc = random.Random(99)
    cf = Canvas(10, 10)
    for _ in range(9):
        cf.set(rc.randrange(10), rc.randrange(10), rc.choice([(255, 80, 160), (80, 220, 240), (255, 220, 60), (160, 100, 255)]))
    frames["litter_confetti"] = cf

    # ---- ikon emote (di atas kepala NPC) ----
    c = Canvas(7, 9)
    for (x, y) in ((4, 0), (5, 0), (4, 1), (6, 1), (4, 2), (4, 3), (4, 4), (4, 5), (2, 5), (3, 5), (1, 6), (2, 6),
                   (3, 6), (2, 7)):
        c.set(x, y, (255, 120, 210))
    frames["icon_note"] = c
    c = Canvas(9, 8)
    c.rect(0, 0, 8, 5, (240, 240, 245))
    c.set(1, 6, (240, 240, 245))
    c.set(1, 7, (240, 240, 245))
    for x in (2, 4, 6):
        c.set(x, 3, (60, 60, 80))
    frames["icon_chat"] = c
    c = Canvas(7, 6)
    for (x, y) in ((1, 0), (2, 0), (4, 0), (5, 0), (0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (0, 2), (1, 2),
                   (2, 2), (3, 2), (4, 2), (5, 2), (6, 2), (1, 3), (2, 3), (3, 3), (4, 3), (5, 3), (2, 4), (3, 4), (4, 4),
                   (3, 5)):
        c.set(x, y, (255, 80, 110))
    frames["icon_heart"] = c

    # bayangan karakter
    c = Canvas(14, 5)
    for yy in range(5):
        for xx in range(14):
            if ((xx - 6.5) / 7) ** 2 + ((yy - 2) / 2.5) ** 2 <= 1:
                c.set(xx, yy, (0, 0, 0, 90))
    frames["shadow"] = c

    # target marker (panah)
    c = Canvas(9, 6)
    for y in range(5):
        c.hline(y, 8 - y, y, (255, 60, 150))
    c.outline()
    frames["arrow"] = c

    # pack
    W = 256
    x = y = sh = 0
    placed = {}
    for name, cv in frames.items():
        if x + cv.w > W:
            x, y, sh = 0, y + sh + 1, 0
        placed[name] = (x, y)
        x += cv.w + 1
        sh = max(sh, cv.h)
    atlas = Canvas(W, y + sh + 1)
    manifest = {}
    for name, cv in frames.items():
        px, py = placed[name]
        atlas.paste(cv, px, py)
        manifest[name] = [px, py, cv.w, cv.h]
    atlas.img.save(os.path.join(SPR, "fx.png"))
    with open(os.path.join(SPR, "fx.json"), "w") as f:
        json.dump(manifest, f, indent=1)

    print("fx:", len(frames))


# =============================================================================
# UI
# =============================================================================
def build_ui():
    items = {}

    def ring(size, r_out, thick, col, fill=None):
        c = Canvas(size, size)
        cx = cy = size / 2
        for y in range(size):
            for x in range(size):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if r_out - thick < d <= r_out:
                    c.set(x, y, col)
                elif fill and d <= r_out - thick:
                    c.set(x, y, fill)
        return c

    items["joy_base"] = ring(72, 35, 3, (255, 255, 255, 120), (255, 255, 255, 28))
    items["joy_knob"] = ring(32, 15.5, 3, (255, 255, 255, 220), (255, 64, 160, 150))
    items["btn"] = ring(44, 21.5, 2, (255, 255, 255, 170), (20, 16, 34, 150))
    # tombol in-game ukuran besar (radius = setengah ukuran)
    for nm, sz in (("btn_a", 60), ("btn_i", 48), ("btn_s", 40)):
        items[nm] = ring(sz, sz / 2 - 0.5, 2, (255, 255, 255, 180), (20, 16, 34, 150))
        items[nm + "_down"] = ring(sz, sz / 2 - 0.5, 2, (255, 140, 210, 255), (255, 64, 160, 170))
    items["btn_down"] = ring(44, 21.5, 2, (255, 120, 200, 255), (255, 64, 160, 170))
    items["btn_small"] = ring(30, 14.5, 2, (255, 255, 255, 170), (20, 16, 34, 150))

    def icon(pattern, col):
        h = len(pattern)
        w = max(len(r) for r in pattern)
        c = Canvas(w + 2, h + 2)
        for y, row in enumerate(pattern):
            for x, ch in enumerate(row):
                if ch == "#":
                    c.set(x + 1, y + 1, col)
                elif ch == "o":
                    c.set(x + 1, y + 1, shade(col, 0.6))
        c.outline()
        return c

    items["ic_knife"] = icon([
        "           ##",
        "          ###",
        "         ### ",
        "        ###  ",
        "       ###   ",
        "      ###    ",
        "  #  ###     ",
        "   ####      ",
        "    ##       ",
        "   #o##      ",
        "  #oo  #     ",
        " #oo         ",
        " #o          ",
    ], (230, 234, 245))
    items["ic_hand"] = icon([
        "    #      ",
        "  # # #    ",
        "  # # # #  ",
        "  # # # #  ",
        "  ####### #",
        "  ######## ",
        "  ####### ",
        "   #####   ",
        "   #####   ",
    ], (255, 220, 160))
    items["ic_run"] = icon([
        "     ##    ",
        "     ##    ",
        "   ####    ",
        "  # ### #  ",
        "    ##  ## ",
        "   # ##    ",
        "  #   #    ",
        " #     #   ",
    ], (150, 236, 60))
    items["ic_pause"] = icon([
        "## ##",
        "## ##",
        "## ##",
        "## ##",
        "## ##",
        "## ##",
    ], (255, 255, 255))
    items["ic_siren"] = icon([
        "   ##   ",
        "  #oo#  ",
        " #oooo# ",
        " #oooo# ",
        "########",
    ], (255, 60, 80))
    items["ic_siren_b"] = icon([
        "   ##   ",
        "  #oo#  ",
        " #oooo# ",
        " #oooo# ",
        "########",
    ], (60, 130, 255))
    items["ic_eye"] = icon([
        "  ####  ",
        " #    # ",
        "#  ##  #",
        " #    # ",
        "  ####  ",
    ], (255, 220, 40))
    items["star_on"] = icon([
        "    #    ",
        "   ###   ",
        "#########",
        " ####### ",
        "  #####  ",
        " ### ### ",
        " ##   ## ",
    ], (255, 216, 54))
    items["star_off"] = icon([
        "    #    ",
        "   ###   ",
        "#########",
        " ####### ",
        "  #####  ",
        " ### ### ",
        " ##   ## ",
    ], (70, 64, 90))
    items["ic_lock"] = icon([
        "  ###  ",
        " #   # ",
        " #   # ",
        "#######",
        "###o###",
        "###o###",
        "#######",
    ], (200, 200, 210))
    items["ic_skull"] = icon([
        " ##### ",
        "#######",
        "#o##o##",
        "#######",
        " ## ## ",
        " # # # ",
    ], (236, 236, 244))

    # panel 9-slice 12x12 (border 4)
    p = Canvas(12, 12)
    p.rect(0, 0, 11, 11, (20, 16, 34, 230))
    p.hline(0, 11, 0, (255, 64, 160))
    p.hline(0, 11, 11, (120, 30, 80))
    p.vline(0, 0, 11, (255, 64, 160))
    p.vline(11, 0, 11, (120, 30, 80))
    items["panel"] = p
    b = Canvas(12, 12)
    b.rect(0, 0, 11, 11, (52, 30, 80, 240))
    b.hline(0, 11, 0, (150, 110, 220))
    b.hline(0, 11, 11, (26, 16, 40))
    b.vline(0, 0, 11, (150, 110, 220))
    b.vline(11, 0, 11, (26, 16, 40))
    items["button"] = b
    bh = Canvas(12, 12)
    bh.rect(0, 0, 11, 11, (255, 64, 160, 250))
    bh.hline(0, 11, 0, (255, 170, 220))
    bh.hline(0, 11, 11, (120, 30, 80))
    bh.vline(0, 0, 11, (255, 170, 220))
    bh.vline(11, 0, 11, (120, 30, 80))
    items["button_hover"] = bh
    bd = Canvas(12, 12)
    bd.rect(0, 0, 11, 11, (40, 36, 50, 220))
    bd.hline(0, 11, 0, (80, 76, 96))
    bd.vline(0, 0, 11, (80, 76, 96))
    bd.hline(0, 11, 11, (20, 18, 26))
    bd.vline(11, 0, 11, (20, 18, 26))
    items["button_disabled"] = bd
    pr = Canvas(4, 4)
    pr.rect(0, 0, 3, 3, (255, 255, 255))
    items["white"] = pr

    W = 256
    x = y = sh = 0
    placed = {}
    for name, cv in items.items():
        if x + cv.w > W:
            x, y, sh = 0, y + sh + 1, 0
        placed[name] = (x, y)
        x += cv.w + 1
        sh = max(sh, cv.h)
    atlas = Canvas(W, y + sh + 1)
    manifest = {}
    for name, cv in items.items():
        px, py = placed[name]
        atlas.paste(cv, px, py)
        manifest[name] = [px, py, cv.w, cv.h]
    atlas.img.save(os.path.join(SPR, "ui.png"))
    with open(os.path.join(SPR, "ui.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print("ui:", len(items))


# =============================================================================
# FONT 5x7 (BMFont)
# =============================================================================
GLYPHS = {
    "A": [" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"],
    "B": ["#### ", "#   #", "#   #", "#### ", "#   #", "#   #", "#### "],
    "C": [" ### ", "#   #", "#    ", "#    ", "#    ", "#   #", " ### "],
    "D": ["#### ", "#   #", "#   #", "#   #", "#   #", "#   #", "#### "],
    "E": ["#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#####"],
    "F": ["#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#    "],
    "G": [" ### ", "#   #", "#    ", "# ###", "#   #", "#   #", " ####"],
    "H": ["#   #", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"],
    "I": ["#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "#####"],
    "J": ["  ###", "   # ", "   # ", "   # ", "   # ", "#  # ", " ##  "],
    "K": ["#   #", "#  # ", "# #  ", "##   ", "# #  ", "#  # ", "#   #"],
    "L": ["#    ", "#    ", "#    ", "#    ", "#    ", "#    ", "#####"],
    "M": ["#   #", "## ##", "# # #", "# # #", "#   #", "#   #", "#   #"],
    "N": ["#   #", "##  #", "# # #", "#  ##", "#   #", "#   #", "#   #"],
    "O": [" ### ", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "],
    "P": ["#### ", "#   #", "#   #", "#### ", "#    ", "#    ", "#    "],
    "Q": [" ### ", "#   #", "#   #", "#   #", "# # #", "#  # ", " ## #"],
    "R": ["#### ", "#   #", "#   #", "#### ", "# #  ", "#  # ", "#   #"],
    "S": [" ####", "#    ", "#    ", " ### ", "    #", "    #", "#### "],
    "T": ["#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  "],
    "U": ["#   #", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "],
    "V": ["#   #", "#   #", "#   #", "#   #", "#   #", " # # ", "  #  "],
    "W": ["#   #", "#   #", "#   #", "# # #", "# # #", "# # #", " # # "],
    "X": ["#   #", "#   #", " # # ", "  #  ", " # # ", "#   #", "#   #"],
    "Y": ["#   #", "#   #", " # # ", "  #  ", "  #  ", "  #  ", "  #  "],
    "Z": ["#####", "    #", "   # ", "  #  ", " #   ", "#    ", "#####"],
    "0": [" ### ", "#   #", "#  ##", "# # #", "##  #", "#   #", " ### "],
    "1": ["  #  ", " ##  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "],
    "2": [" ### ", "#   #", "    #", "   # ", "  #  ", " #   ", "#####"],
    "3": ["#### ", "    #", "    #", " ### ", "    #", "    #", "#### "],
    "4": ["   # ", "  ## ", " # # ", "#  # ", "#####", "   # ", "   # "],
    "5": ["#####", "#    ", "#### ", "    #", "    #", "#   #", " ### "],
    "6": [" ### ", "#    ", "#    ", "#### ", "#   #", "#   #", " ### "],
    "7": ["#####", "    #", "   # ", "  #  ", "  #  ", "  #  ", "  #  "],
    "8": [" ### ", "#   #", "#   #", " ### ", "#   #", "#   #", " ### "],
    "9": [" ### ", "#   #", "#   #", " ####", "    #", "    #", " ### "],
    ".": ["  ", "  ", "  ", "  ", "  ", "  ", "# "],
    ",": ["  ", "  ", "  ", "  ", "  ", " #", "# "],
    ":": ["  ", "# ", "  ", "  ", "  ", "# ", "  "],
    ";": ["  ", " #", "  ", "  ", "  ", " #", "# "],
    "!": ["# ", "# ", "# ", "# ", "# ", "  ", "# "],
    "?": [" ### ", "#   #", "    #", "   # ", "  #  ", "     ", "  #  "],
    "'": ["# ", "# ", "  ", "  ", "  ", "  ", "  "],
    '"': ["# #", "# #", "   ", "   ", "   ", "   ", "   "],
    "-": ["    ", "    ", "    ", "####", "    ", "    ", "    "],
    "+": ["     ", "  #  ", "  #  ", "#####", "  #  ", "  #  ", "     "],
    "=": ["    ", "    ", "####", "    ", "####", "    ", "    "],
    "/": ["    #", "    #", "   # ", "  #  ", " #   ", "#    ", "#    "],
    "(": [" #", "# ", "# ", "# ", "# ", "# ", " #"],
    ")": ["# ", " #", " #", " #", " #", " #", "# "],
    "%": ["##  #", "##  #", "   # ", "  #  ", " #   ", "#  ##", "#  ##"],
    "#": [" # # ", " # # ", "#####", " # # ", "#####", " # # ", " # # "],
    "*": ["     ", "# # #", " ### ", "#####", " ### ", "# # #", "     "],
    "<": ["   #", "  # ", " #  ", "#   ", " #  ", "  # ", "   #"],
    ">": ["#   ", " #  ", "  # ", "   #", "  # ", " #  ", "#   "],
    "_": ["    ", "    ", "    ", "    ", "    ", "    ", "####"],
    "&": [" ##  ", "#  # ", "#  # ", " ##  ", "# # #", "#  # ", " ## #"],
    "@": [" ### ", "#   #", "# ###", "# # #", "# ###", "#    ", " ####"],
    "[": ["##", "# ", "# ", "# ", "# ", "# ", "##"],
    "]": ["##", " #", " #", " #", " #", " #", "##"],
    "x": ["     ", "     ", "#   #", " # # ", "  #  ", " # # ", "#   #"],
}


def build_font():
    cell_w, cell_h = 7, 10   # 5x7 + padding
    chars = list(GLYPHS.keys())
    per_row = 16
    rows = (len(chars) + per_row - 1) // per_row + 1
    img = Image.new("RGBA", (cell_w * per_row, cell_h * rows), (0, 0, 0, 0))
    px = img.load()
    entries = []
    for i, ch in enumerate(chars):
        g = GLYPHS[ch]
        gx, gy = (i % per_row) * cell_w, (i // per_row) * cell_h
        w = max(len(r) for r in g)
        for y, row in enumerate(g):
            for x, v in enumerate(row):
                if v == "#":
                    px[gx + x, gy + y] = (255, 255, 255, 255)
        entries.append((ord(ch), gx, gy, w, 7, w + 1))
    # spasi
    entries.append((32, 0, 0, 0, 0, 4))
    # huruf kecil -> pakai glyph huruf besar (kecuali 'x' yang punya glyph sendiri)
    by_code = {e[0]: e for e in entries}
    for code in range(ord("a"), ord("z") + 1):
        if code in by_code:
            continue
        up = by_code[code - 32]
        entries.append((code,) + up[1:])
    img.save(os.path.join(FNT, "pixel.png"))
    lines = [
        'info face="SilentPixel" size=8 bold=0 italic=0 charset="" unicode=1 stretchH=100 smooth=0 aa=0 padding=0,0,0,0 spacing=1,1',
        "common lineHeight=9 base=7 scaleW=%d scaleH=%d pages=1 packed=0" % img.size,
        'page id=0 file="pixel.png"',
        "chars count=%d" % len(entries),
    ]
    for code, x, y, w, h, adv in entries:
        lines.append("char id=%d x=%d y=%d width=%d height=%d xoffset=0 yoffset=0 xadvance=%d page=0 chnl=15"
                     % (code, x, y, w, h, adv))
    with open(os.path.join(FNT, "pixel.fnt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("font:", len(entries), "glyphs")


def build_icon():
    """Ikon aplikasi 192x192: kepala pemain bertopeng di latar neon."""
    import gen_characters as gc
    spec = gc.SPECIALS[0]
    head = gc.render(spec, 0, "down", "walk").crop((11, 2, 21, 12))
    bg = Image.new("RGBA", (192, 192), (24, 16, 40, 255))
    px = bg.load()
    for y in range(192):
        for x in range(192):
            d = math.hypot(x - 96, y - 96) / 96
            if d < 1:
                k = max(0, 1 - d) ** 1.5
                px[x, y] = (int(24 + 200 * k), int(16 + 30 * k), int(40 + 110 * k), 255)
    bg.alpha_composite(head.resize((150, 150), Image.NEAREST), (21, 26))
    bg.save(os.path.join(SPR, "icon.png"))


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gen_characters
    import gen_env
    gen_characters.build_all()
    gen_env.build_tiles()
    gen_env.build_props()
    gen_env.build_lights()
    build_icon()
    build_fx()
    build_ui()
    build_font()
