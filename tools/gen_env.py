#!/usr/bin/env python3
"""
SILENT PARTY - generator lingkungan (tile + prop) bergaya Party Hard.

Skala: orang 26 px (sel 32). Tile 16 px. Sofa 3 tile, bak mandi 4x2 tile, pintu 2 tile.
Gaya: tanpa outline hitam; bentuk dibaca dari bidang terang/gelap (cahaya dari kiri-atas),
lantai bertekstur halus, dinding gelap dengan tepi terang, setiap prop punya bayangan jatuh
lembut (baked) supaya "menempel" ke lantai.

Output:
  assets/sprites/tiles.png  + tiles.json   (lantai, dinding autotile 16 mask, muka dinding, AO)
  assets/sprites/props.png  + props.json   (furnitur, dekor dinding, karpet, eksterior)
  assets/sprites/glow.png, vignette.png
"""
import json
import math
import os
import random

from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")
T = 16


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class C:
    """Kanvas kecil + helper gambar."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.px = self.img.load()

    def set(self, x, y, c, a=255):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            if a >= 255:
                self.px[x, y] = tuple(c[:3]) + (255,)
            else:
                r, g, b, oa = self.px[x, y]
                if oa == 0:
                    self.px[x, y] = tuple(c[:3]) + (a,)
                else:
                    t = a / 255
                    self.px[x, y] = (int(r + (c[0] - r) * t), int(g + (c[1] - g) * t), int(b + (c[2] - b) * t), max(oa, a))

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.px[x, y]
        return (0, 0, 0, 0)

    def rect(self, x0, y0, x1, y1, c, a=255):
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                self.set(x, y, c, a)

    def hline(self, x0, x1, y, c, a=255):
        self.rect(x0, y, x1, y, c, a)

    def vline(self, x, y0, y1, c, a=255):
        self.rect(x, y0, x, y1, c, a)

    def box(self, x0, y0, x1, y1, base, light=1.18, dark=0.7):
        """Persegi dengan tepi terang kiri/atas dan gelap kanan/bawah (bevel 1 px)."""
        self.rect(x0, y0, x1, y1, base)
        self.hline(x0, x1, y0, shade(base, light))
        self.vline(x0, y0, y1, shade(base, light * 0.97))
        self.hline(x0, x1, y1, shade(base, dark))
        self.vline(x1, y0, y1, shade(base, dark * 1.05))

    def circle(self, cx, cy, r, c, a=255):
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                if math.hypot(x + 0.5 - cx, y + 0.5 - cy) <= r:
                    self.set(x, y, c, a)

    def ellipse(self, cx, cy, rx, ry, c, a=255):
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                    self.set(x, y, c, a)

    def noise(self, x0, y0, x1, y1, base, rnd, amt=0.08, dens=0.35):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if rnd.random() < dens:
                    self.set(x, y, shade(base, 1 + rnd.uniform(-amt, amt)))

    def paste(self, other, ox, oy):
        self.img.alpha_composite(other.img, (int(ox), int(oy)))


def drop_shadow(cv, dx=2, dy=2, alpha=90, base_only_rows=None):
    """Tambahkan bayangan jatuh lembut di belakang sprite (ke kanan-bawah)."""
    pad = 3
    out = C(cv.w + pad, cv.h + pad)
    a = cv.img.split()[3]
    sh = Image.new("RGBA", (cv.w + pad, cv.h + pad), (0, 0, 0, 0))
    mask = Image.new("L", (cv.w + pad, cv.h + pad), 0)
    mask.paste(a, (dx, dy))
    mask = mask.point(lambda v: alpha if v > 0 else 0).filter(ImageFilter.BoxBlur(0.6))
    sh.putalpha(mask)
    shp = sh.load()
    for y in range(sh.height):
        for x in range(sh.width):
            r, g, b, al = shp[x, y]
            shp[x, y] = (8, 6, 12, al)
    out.img.alpha_composite(sh)
    out.img.alpha_composite(cv.img, (0, 0))
    out.px = out.img.load()
    return out


# =============================================================================
# TILE
# =============================================================================
def t_wood(rnd, base=(74, 50, 40)):
    """Papan kayu panjang: garis antar papan lembut, sambungan ujung jarang (papan > 1 tile)."""
    c = C(T, T)
    for py in range(0, T, 4):
        col = shade(base, rnd.uniform(0.93, 1.06))
        c.rect(0, py, T - 1, py + 3, col)
        c.hline(0, T - 1, py + 3, shade(base, 0.76))
        if rnd.random() < 0.3:
            seam = rnd.randrange(1, T - 1)
            c.vline(seam, py, py + 2, shade(base, 0.74))
        for _ in range(4):   # serat kayu halus
            x = rnd.randrange(T)
            ln = rnd.randint(3, 7)
            c.hline(x, min(T - 1, x + ln), py + rnd.randint(0, 2), shade(col, rnd.choice([0.93, 1.07])))
    return c


def t_parquet(rnd, base=(64, 44, 36)):
    c = C(T, T)
    for by in range(0, T, 8):
        for bx in range(0, T, 8):
            horiz = ((bx + by) // 8) % 2 == 0
            col = shade(base, rnd.uniform(0.92, 1.08))
            c.rect(bx, by, bx + 7, by + 7, col)
            for i in range(0, 8, 2):
                if horiz:
                    c.hline(bx, bx + 7, by + i + 1, shade(col, 0.8))
                else:
                    c.vline(bx + i + 1, by, by + 7, shade(col, 0.8))
            c.hline(bx, bx + 7, by, shade(col, 1.1))
    return c


def t_checker(rnd):
    c = C(T, T)
    a, b = (214, 196, 160), (150, 116, 84)
    for qy in range(2):
        for qx in range(2):
            col = a if (qx + qy) % 2 == 0 else b
            c.rect(qx * 8, qy * 8, qx * 8 + 7, qy * 8 + 7, col)
            c.noise(qx * 8, qy * 8, qx * 8 + 7, qy * 8 + 7, col, rnd, 0.04, 0.3)
            c.hline(qx * 8, qx * 8 + 7, qy * 8, shade(col, 1.06))
            c.set(qx * 8 + 1, qy * 8 + 1, shade(col, 1.12))
    c.hline(0, T - 1, T - 1, (110, 90, 70))
    c.vline(T - 1, 0, T - 1, (110, 90, 70))
    c.hline(0, T - 1, 7, (126, 104, 80))
    c.vline(7, 0, T - 1, (126, 104, 80))
    return c


def t_bath(rnd):
    c = C(T, T)
    base = (92, 150, 148)
    for qy in range(0, T, 4):
        for qx in range(0, T, 4):
            col = shade(base, rnd.uniform(0.94, 1.06))
            c.rect(qx, qy, qx + 3, qy + 3, col)
            c.set(qx, qy, shade(col, 1.15))
            c.hline(qx, qx + 3, qy + 3, (60, 96, 96))
            c.vline(qx + 3, qy, qy + 3, (60, 96, 96))
    return c


def t_carpet(rnd, base=(86, 48, 72)):
    c = C(T, T)
    c.rect(0, 0, T - 1, T - 1, base)
    c.noise(0, 0, T - 1, T - 1, base, rnd, 0.1, 0.55)
    return c


def t_grass(rnd):
    c = C(T, T)
    base = (30, 50, 38)
    c.rect(0, 0, T - 1, T - 1, base)
    c.noise(0, 0, T - 1, T - 1, base, rnd, 0.18, 0.6)
    for _ in range(9):
        x, y = rnd.randrange(T), rnd.randrange(2, T)
        g = rnd.choice([(44, 72, 50), (38, 64, 46), (52, 82, 56)])
        c.set(x, y, g)
        c.set(x, y - 1, shade(g, 0.9))
    for _ in range(3):
        c.set(rnd.randrange(T), rnd.randrange(T), (22, 36, 28))
    return c


def t_stone(rnd):
    c = C(T, T)
    c.rect(0, 0, T - 1, T - 1, (34, 40, 36))
    for (x0, y0, x1, y1) in ((1, 1, 7, 6), (9, 1, 14, 7), (1, 8, 6, 14), (8, 9, 14, 14)):
        col = shade((112, 108, 104), rnd.uniform(0.85, 1.05))
        c.box(x0, y0, x1, y1, col, 1.12, 0.72)
        c.noise(x0 + 1, y0 + 1, x1 - 1, y1 - 1, col, rnd, 0.06, 0.3)
    return c


def t_sidewalk(rnd):
    c = C(T, T)
    base = (88, 90, 100)
    c.rect(0, 0, T - 1, T - 1, base)
    c.noise(0, 0, T - 1, T - 1, base, rnd, 0.06, 0.5)
    c.hline(0, T - 1, 0, (66, 68, 78))
    c.vline(0, 0, T - 1, (70, 72, 82))
    if rnd.random() < 0.4:
        x = rnd.randrange(3, 12)
        for i in range(5):
            c.set(x + i // 2, 3 + i, (64, 66, 74))
    return c


def t_curb(rnd):
    c = t_sidewalk(rnd)
    c.rect(0, 11, T - 1, 12, (120, 122, 132))
    c.rect(0, 13, T - 1, T - 1, (54, 56, 64))
    return c


def t_road(rnd, line=False):
    c = C(T, T)
    base = (38, 38, 46)
    c.rect(0, 0, T - 1, T - 1, base)
    c.noise(0, 0, T - 1, T - 1, base, rnd, 0.14, 0.6)
    if line:
        c.rect(0, 7, 9, 8, (196, 176, 90))
        c.hline(0, 9, 7, (220, 200, 110))
    return c


def t_dance(rnd, phase):
    """Lantai dansa: kaca gelap dengan lampu LED; phase = frame animasi (warna bergeser)."""
    cols = [(240, 60, 160), (60, 210, 230), (150, 90, 240), (250, 210, 70)]
    c = C(T, T)
    for qy in range(2):
        for qx in range(2):
            k = (qx + qy * 2 + phase) % 4
            on = (qx * 3 + qy * 5 + phase * 7) % 5 != 0
            col = cols[k] if on else (40, 30, 56)
            x0, y0 = qx * 8, qy * 8
            c.rect(x0, y0, x0 + 7, y0 + 7, (24, 20, 32))
            c.rect(x0 + 1, y0 + 1, x0 + 6, y0 + 6, shade(col, 0.45))
            c.rect(x0 + 2, y0 + 2, x0 + 5, y0 + 5, shade(col, 0.75))
            c.rect(x0 + 3, y0 + 3, x0 + 4, y0 + 4, shade(col, 1.0))
            c.set(x0 + 2, y0 + 2, shade(col, 1.15))
    return c


def t_door(rnd, wood):
    c = C(T, T)
    c.paste(wood, 0, 0)
    c.rect(0, 0, T - 1, 1, (40, 28, 24))
    c.hline(0, T - 1, 2, (96, 70, 52))
    return c


def t_water(rnd, f):
    c = C(T, T)
    base = (36, 96, 140)
    c.rect(0, 0, T - 1, T - 1, base)
    c.noise(0, 0, T - 1, T - 1, base, rnd, 0.08, 0.4)
    for i in range(3):
        y = (i * 5 + f * 2) % T
        x = rnd.randrange(T - 5)
        c.hline(x, x + 4, y, (90, 170, 210))
    return c


WALL = (30, 27, 38)
WALL_RIM = (82, 78, 96)
WALL_EDGE = (16, 14, 22)


def t_wall_top(mask):
    """Dinding dilihat dari atas. mask bit: 1=N,2=E,4=S,8=W berisi lantai (bukan dinding)."""
    c = C(T, T)
    c.rect(0, 0, T - 1, T - 1, WALL)
    for y in range(T):
        for x in range(T):
            if (x * 7 + y * 3) % 11 == 0:
                c.set(x, y, shade(WALL, 1.08))
    if mask & 1:
        c.hline(0, T - 1, 0, WALL_EDGE)
        c.hline(0, T - 1, 1, WALL_RIM)
    if mask & 4:
        c.hline(0, T - 1, T - 2, WALL_RIM)
        c.hline(0, T - 1, T - 1, WALL_EDGE)
    if mask & 8:
        c.vline(0, 0, T - 1, WALL_EDGE)
        c.vline(1, 0, T - 1, WALL_RIM)
    if mask & 2:
        c.vline(T - 2, 0, T - 1, WALL_RIM)
        c.vline(T - 1, 0, T - 1, WALL_EDGE)
    return c


def t_wall_face(rnd, kind, mask=0, window=False):
    """Dinding dengan muka menghadap ke bawah (lantai di selatan).
    kind: 'interior' (wallpaper + plint) / 'exterior' (siding fasad)."""
    c = C(T, T)
    top = t_wall_top(mask & ~4)
    c.paste(top, 0, 0)
    face_y = 6
    if kind == "interior":
        paper = (92, 70, 70)
        c.rect(0, face_y, T - 1, T - 1, paper)
        for x in range(0, T, 4):
            c.vline(x, face_y, T - 3, shade(paper, 0.86))
            c.vline(x + 1, face_y, T - 3, shade(paper, 1.06))
        c.hline(0, T - 1, face_y, shade(paper, 1.25))
        c.rect(0, T - 3, T - 1, T - 1, (58, 40, 32))
        c.hline(0, T - 1, T - 3, (84, 60, 46))
    else:
        side = (70, 76, 90)
        c.rect(0, face_y, T - 1, T - 1, side)
        for y in range(face_y, T, 3):
            c.hline(0, T - 1, y, shade(side, 0.78))
            c.hline(0, T - 1, y + 1, shade(side, 1.1))
        c.rect(0, T - 2, T - 1, T - 1, (44, 46, 56))
        if window:
            c.rect(2, face_y + 1, 13, T - 3, (40, 34, 30))
            c.rect(3, face_y + 2, 12, T - 4, (250, 214, 130))
            c.rect(3, face_y + 2, 7, T - 4, (255, 232, 170))
            c.vline(7, face_y + 2, T - 4, (120, 90, 60))
            c.hline(3, 12, face_y + 4, (200, 160, 90))
    for x in range(T):   # sambungan dengan bagian atas
        c.set(x, face_y - 1, WALL_EDGE)
    return c


def t_fence(rnd, grass):
    c = C(T, T)
    c.paste(grass, 0, 0)
    c.rect(0, 5, T - 1, 6, (96, 80, 64))
    c.rect(0, 11, T - 1, 12, (96, 80, 64))
    for x in (2, 8, 14):
        c.rect(x - 1, 1, x, 14, (124, 104, 82))
        c.vline(x - 1, 1, 14, (150, 128, 100))
        c.set(x - 1, 15, (20, 30, 24))
        c.set(x, 15, (20, 30, 24))
    return c


def t_hedge(rnd):
    c = C(T, T)
    c.rect(0, 0, T - 1, T - 1, (26, 54, 36))
    for _ in range(26):
        c.circle(rnd.uniform(0, 16), rnd.uniform(0, 16), rnd.uniform(1.2, 2.5), rnd.choice([(34, 70, 44), (40, 82, 52), (30, 62, 40)]))
    c.hline(0, T - 1, T - 1, (16, 32, 22))
    return c


def t_ao(kind):
    """Overlay bayangan ambient (alpha) di lantai yang menempel dinding."""
    c = C(T, T)
    if "n" in kind:
        for y in range(6):
            c.hline(0, T - 1, y, (6, 4, 10), int(120 * (1 - y / 6) ** 1.5))
    if "w" in kind:
        for x in range(3):
            c.vline(x, 0, T - 1, (6, 4, 10), int(70 * (1 - x / 3)))
    if "e" in kind:
        for x in range(3):
            c.vline(T - 1 - x, 0, T - 1, (6, 4, 10), int(70 * (1 - x / 3)))
    return c


def build_tiles():
    rnd = random.Random(7)
    tiles, defs = [], {}

    def add(cv):
        tiles.append(cv)
        return len(tiles) - 1

    def deft(ch, name, variants, solid=False, occlude=False, floor=True, outdoor=False, anim=0):
        defs[ch] = {"name": name, "variants": variants, "solid": solid, "occlude": occlude, "floor": floor,
                    "outdoor": outdoor, "anim": anim}

    wood = [t_wood(rnd) for _ in range(4)]
    deft(".", "wood", [add(w) for w in wood])
    deft("a", "parquet", [add(t_parquet(rnd)) for _ in range(2)])
    deft(",", "kitchen", [add(t_checker(rnd)) for _ in range(2)])
    deft(":", "bath", [add(t_bath(rnd)) for _ in range(2)])
    deft("+", "bedroom", [add(t_carpet(rnd)) for _ in range(3)])
    deft("~", "carpet_red", [add(t_carpet(rnd, (112, 30, 36))) for _ in range(2)])
    grass = [t_grass(rnd) for _ in range(4)]
    deft('"', "grass", [add(g) for g in grass], outdoor=True)
    deft("o", "stone", [add(t_stone(rnd)) for _ in range(2)], outdoor=True)
    deft("_", "sidewalk", [add(t_sidewalk(rnd)) for _ in range(3)], outdoor=True)
    deft("c", "curb", [add(t_curb(rnd)) for _ in range(2)], outdoor=True)
    deft("=", "road", [add(t_road(rnd)) for _ in range(3)], outdoor=True)
    deft("-", "road_line", [add(t_road(rnd, True))], outdoor=True)
    # lantai dansa: 4 frame animasi, disusun berurutan di atlas (TileSet animation)
    dance0 = add(t_dance(rnd, 0))
    for f in range(1, 4):
        add(t_dance(rnd, f))
    deft("x", "dancefloor", [dance0], anim=4)
    deft("D", "door", [add(t_door(rnd, wood[0]))])
    deft("w", "water", [add(t_water(rnd, 0)), add(t_water(rnd, 1))], solid=True, floor=False, outdoor=True)
    deft("f", "fence", [add(t_fence(rnd, grass[0]))], solid=True, floor=False, outdoor=True)
    deft("h", "hedge", [add(t_hedge(rnd)) for _ in range(2)], solid=True, occlude=True, floor=False, outdoor=True)
    deft(" ", "void", [add(t_grass(rnd))], solid=True, floor=False, outdoor=True)
    wall_top = [add(t_wall_top(m)) for m in range(16)]
    deft("#", "wall", [wall_top[0]], solid=True, occlude=True, floor=False)
    deft("O", "wall_window", [wall_top[0]], solid=True, occlude=True, floor=False)
    wall_face_in = [add(t_wall_face(rnd, "interior", m)) for m in range(16)]
    wall_face_out = [add(t_wall_face(rnd, "exterior", m)) for m in range(16)]
    wall_window = add(t_wall_face(rnd, "exterior", 0, True))
    ao = {k: add(t_ao(k)) for k in ["n", "w", "e", "nw", "ne", "we", "nwe"]}

    per_row = 16
    rows = (len(tiles) + per_row - 1) // per_row
    atlas = Image.new("RGBA", (T * per_row, T * rows), (0, 0, 0, 0))
    for i, cv in enumerate(tiles):
        atlas.alpha_composite(cv.img, ((i % per_row) * T, (i // per_row) * T))
    atlas.save(os.path.join(SPR, "tiles.png"))
    with open(os.path.join(SPR, "tiles.json"), "w") as f:
        json.dump({"size": T, "per_row": per_row, "count": len(tiles), "defs": defs,
                   "wall_top": wall_top, "wall_face_in": wall_face_in, "wall_face_out": wall_face_out,
                   "wall_window": wall_window, "ao": ao}, f, indent=1)
    print("tiles:", len(tiles))


# =============================================================================
# PROPS
# =============================================================================
def p_sofa(col, w=48):
    c = C(w, 30)
    dk, lt = shade(col, 0.66), shade(col, 1.22)
    c.rect(1, 2, w - 2, 27, dk)                        # badan
    c.rect(2, 2, w - 3, 11, col)                       # sandaran
    c.hline(3, w - 4, 2, lt)
    c.hline(3, w - 4, 3, shade(col, 1.1))
    for sx in range(4, w - 4, (w - 8) // 3):           # jahitan sandaran
        c.vline(sx + (w - 8) // 6, 4, 10, shade(col, 0.82))
    c.rect(0, 6, 4, 26, shade(col, 0.9))               # sandaran tangan
    c.rect(w - 5, 6, w - 1, 26, shade(col, 0.8))
    c.hline(0, 4, 6, lt)
    c.hline(w - 5, w - 1, 6, shade(col, 1.05))
    seat_w = (w - 10) // 3
    for i in range(3):                                 # bantal dudukan
        x0 = 5 + i * seat_w
        c.rect(x0, 12, x0 + seat_w - 1, 22, shade(col, 1.06))
        c.hline(x0, x0 + seat_w - 1, 12, lt)
        c.vline(x0 + seat_w - 1, 12, 22, shade(col, 0.78))
        c.hline(x0, x0 + seat_w - 1, 22, shade(col, 0.75))
    c.rect(1, 23, w - 2, 27, shade(col, 0.55))
    c.rect(2, 28, 3, 29, (30, 22, 20))
    c.rect(w - 4, 28, w - 3, 29, (30, 22, 20))
    return c


def p_sofa_v(col):
    c = C(26, 50)
    dk, lt = shade(col, 0.66), shade(col, 1.2)
    c.rect(1, 1, 24, 47, dk)
    c.rect(1, 1, 8, 47, col)                            # sandaran kiri
    c.vline(1, 1, 47, lt)
    c.rect(1, 1, 24, 5, shade(col, 0.95))
    c.rect(1, 43, 24, 47, shade(col, 0.82))
    c.hline(1, 24, 1, lt)
    for i in range(3):
        y0 = 7 + i * 12
        c.rect(9, y0, 22, y0 + 10, shade(col, 1.06))
        c.hline(9, 22, y0, lt)
        c.hline(9, 22, y0 + 10, shade(col, 0.74))
        c.vline(22, y0, y0 + 10, shade(col, 0.78))
    c.rect(2, 48, 3, 49, (30, 22, 20))
    c.rect(22, 48, 23, 49, (30, 22, 20))
    return c


def p_armchair(col):
    c = C(24, 26)
    c.rect(1, 2, 22, 22, shade(col, 0.66))
    c.rect(2, 2, 21, 9, col)
    c.hline(3, 20, 2, shade(col, 1.22))
    c.rect(0, 6, 4, 21, shade(col, 0.9))
    c.rect(19, 6, 23, 21, shade(col, 0.78))
    c.rect(5, 10, 18, 19, shade(col, 1.06))
    c.hline(5, 18, 10, shade(col, 1.2))
    c.rect(1, 20, 22, 22, shade(col, 0.55))
    c.rect(2, 23, 3, 24, (30, 22, 20))
    c.rect(20, 23, 21, 24, (30, 22, 20))
    return c


def p_table(w, h, top=(110, 74, 50), items=None, rnd=None):
    c = C(w, h + 6)
    c.rect(1, 1, w - 2, h, top)
    c.hline(1, w - 2, 1, shade(top, 1.25))
    c.vline(1, 1, h, shade(top, 1.1))
    c.rect(1, h + 1, w - 2, h + 3, shade(top, 0.6))
    for x in range(3, w - 3, 3):
        c.set(x, rnd.randint(3, h - 2) if rnd else 4, shade(top, 0.9))
    c.rect(2, h + 4, 3, h + 5, shade(top, 0.45))
    c.rect(w - 4, h + 4, w - 3, h + 5, shade(top, 0.45))
    for (x, y, col, sz) in (items or []):
        c.rect(x, y, x + sz[0] - 1, y + sz[1] - 1, col)
        c.set(x, y, shade(col, 1.3))
    return c


def p_coffee_table(rnd):
    return p_table(32, 14, (70, 50, 42), [(6, 4, (230, 230, 236), (2, 3)), (10, 6, (200, 60, 70), (2, 2)),
                                          (19, 4, (60, 160, 110), (6, 4)), (26, 8, (240, 200, 80), (2, 3))], rnd)


def p_tv(rnd):
    c = C(44, 36)
    c.rect(0, 22, 43, 33, (62, 44, 36))                 # meja TV
    c.hline(0, 43, 22, (94, 68, 52))
    c.rect(4, 26, 19, 31, (48, 34, 28))
    c.rect(24, 26, 39, 31, (48, 34, 28))
    c.set(12, 28, (150, 120, 80))
    c.set(31, 28, (150, 120, 80))
    c.rect(4, 1, 39, 20, (18, 18, 24))                  # layar
    c.rect(6, 3, 37, 18, (40, 110, 190))
    c.rect(6, 3, 21, 9, (80, 160, 230))
    for y in range(4, 18, 2):
        c.hline(6, 37, y, (50, 120, 200))
    c.rect(19, 20, 24, 21, (30, 30, 36))
    c.rect(34, 33, 35, 35, (30, 22, 20))
    c.rect(8, 33, 9, 35, (30, 22, 20))
    return c


def p_bookshelf(rnd):
    c = C(34, 44)
    wood = (84, 56, 40)
    c.rect(0, 0, 33, 41, wood)
    c.hline(0, 33, 0, shade(wood, 1.3))
    c.vline(0, 0, 41, shade(wood, 1.15))
    c.vline(33, 0, 41, shade(wood, 0.7))
    for sy in (3, 15, 27):
        c.rect(2, sy, 31, sy + 10, (34, 24, 20))
        x = 3
        while x < 30:
            bw = rnd.randint(1, 3)
            bh = rnd.randint(6, 10)
            col = rnd.choice([(170, 50, 50), (60, 90, 150), (200, 170, 80), (70, 120, 80), (150, 110, 170),
                              (220, 220, 210), (120, 70, 40)])
            if rnd.random() < 0.12:
                c.rect(x, sy + 10 - 3, x + 4, sy + 10, shade(col, 0.9))   # buku ditumpuk
                x += 6
                continue
            c.rect(x, sy + 10 - bh + 1, x + bw - 1, sy + 10, col)
            c.vline(x, sy + 10 - bh + 1, sy + 10, shade(col, 1.2))
            x += bw + (1 if rnd.random() < 0.3 else 0)
        c.hline(1, 32, sy + 11, shade(wood, 1.2))
    c.rect(0, 40, 33, 41, shade(wood, 0.55))
    c.rect(1, 42, 2, 43, (30, 22, 20))
    c.rect(31, 42, 32, 43, (30, 22, 20))
    return c


def p_plant(rnd, big=True):
    w, h = (30, 34) if big else (18, 26)
    c = C(w, h)
    pot_w = 10 if big else 8
    px0 = w // 2 - pot_w // 2
    c.rect(px0, h - 9, px0 + pot_w - 1, h - 1, (150, 84, 56))
    c.hline(px0 - 1, px0 + pot_w, h - 9, (190, 110, 74))
    c.vline(px0 + pot_w - 1, h - 8, h - 1, (110, 60, 40))
    c.hline(px0, px0 + pot_w - 1, h - 8, (60, 40, 30))
    leaves = 9 if big else 5
    for i in range(leaves):
        a = -math.pi / 2 + rnd.uniform(-1.4, 1.4)
        ln = rnd.uniform(0.45, 0.95) * (h - 10)
        x1 = w / 2 + math.cos(a) * ln * 0.9
        y1 = h - 9 + math.sin(a) * ln
        col = rnd.choice([(46, 120, 66), (56, 140, 74), (38, 100, 56)])
        steps = int(ln)
        for s in range(steps):
            t = s / max(1, steps)
            x = w / 2 + (x1 - w / 2) * t
            y = h - 9 + (y1 - (h - 9)) * t
            rr = 0.6 + math.sin(t * math.pi) * (2.6 if big else 1.6)
            c.ellipse(x, y, rr, rr * 0.8, col)
        c.set(x1, y1, shade(col, 1.3))
    for _ in range(14 if big else 6):
        x, y = rnd.randrange(w), rnd.randrange(h - 9)
        if c.get(x, y)[3]:
            c.set(x, y, (90, 180, 100))
    return c


def p_bar_counter(rnd):
    w = 64
    c = C(w, 34)
    c.rect(0, 12, w - 1, 31, (64, 36, 34))
    for x in range(4, w - 2, 8):
        c.rect(x, 17, x + 5, 29, (54, 30, 28))
        c.hline(x, x + 5, 17, (80, 48, 44))
    c.rect(0, 9, w - 1, 13, (120, 84, 60))              # meja atas
    c.hline(0, w - 1, 9, (160, 116, 84))
    c.hline(0, w - 1, 13, (70, 46, 36))
    x = 3
    while x < w - 4:                                   # botol & gelas
        kind = rnd.random()
        if kind < 0.55:
            col = rnd.choice([(60, 150, 80), (200, 120, 40), (170, 40, 50), (200, 200, 220), (90, 60, 140)])
            hgt = rnd.randint(6, 9)
            c.rect(x, 10 - hgt, x + 1, 9, col)
            c.vline(x, 10 - hgt, 9, shade(col, 1.3))
            c.set(x, 9 - hgt, shade(col, 0.6))
            x += 3
        else:
            c.rect(x, 6, x + 1, 8, (210, 230, 240))
            c.set(x, 7, (240, 160, 80))
            x += 3
    c.rect(0, 31, w - 1, 33, (34, 20, 20))
    return c


def p_stool():
    c = C(12, 16)
    c.ellipse(6, 3, 5, 2.5, (150, 50, 50))
    c.hline(2, 9, 2, (190, 80, 80))
    c.vline(3, 5, 14, (70, 70, 80))
    c.vline(8, 5, 14, (60, 60, 70))
    c.hline(3, 8, 10, (90, 90, 100))
    return c


def p_punch(rnd, poison=False):
    c = C(22, 26)
    c.rect(1, 12, 20, 22, (110, 76, 52))
    c.hline(1, 20, 12, (150, 106, 74))
    c.rect(1, 22, 20, 23, (70, 46, 34))
    c.rect(2, 24, 3, 25, (40, 30, 24))
    c.rect(18, 24, 19, 25, (40, 30, 24))
    c.ellipse(11, 9, 8, 4.5, (200, 220, 236))
    c.ellipse(11, 8.5, 7, 3.5, (120, 220, 70) if poison else (236, 70, 120))
    c.hline(7, 12, 7, (200, 255, 150) if poison else (255, 150, 190))
    c.rect(15, 3, 16, 8, (200, 200, 210))             # sendok
    for gx in (2, 18):
        c.rect(gx, 9, gx + 1, 11, (210, 230, 240))
    if poison:
        c.set(9, 6, (200, 255, 150))
        c.set(13, 5, (200, 255, 150))
    return c


def p_cooler():
    c = C(28, 28)
    c.rect(1, 6, 26, 25, (220, 226, 236))
    c.hline(1, 26, 6, (250, 250, 255))
    c.vline(26, 6, 25, (160, 168, 186))
    c.rect(1, 3, 26, 8, (60, 120, 200))
    c.hline(1, 26, 3, (110, 170, 240))
    for i, x in enumerate((5, 9, 13, 17, 21)):
        c.rect(x, 1, x + 2, 3, [(200, 60, 60), (60, 170, 90), (240, 200, 80), (90, 140, 230), (200, 60, 60)][i])
    # tulisan ICE
    for (x, y) in ((8, 12), (8, 13), (8, 14), (8, 15), (8, 16), (11, 12), (12, 12), (13, 12), (11, 13), (11, 14),
                   (11, 15), (11, 16), (12, 16), (13, 16), (16, 12), (17, 12), (18, 12), (16, 13), (16, 14), (17, 14),
                   (16, 15), (16, 16), (17, 16), (18, 16)):
        c.set(x, y, (60, 120, 200))
    c.rect(1, 25, 26, 26, (120, 126, 140))
    return c


def p_fridge():
    c = C(26, 44)
    body = (214, 218, 228)
    c.rect(0, 0, 25, 41, body)
    c.hline(0, 25, 0, (244, 246, 252))
    c.vline(0, 0, 41, (236, 238, 246))
    c.vline(25, 0, 41, (160, 164, 180))
    c.hline(0, 25, 15, (150, 154, 170))
    c.rect(3, 4, 4, 12, (140, 144, 160))
    c.rect(3, 18, 4, 30, (140, 144, 160))
    for (x, y, col) in ((10, 5, (240, 80, 80)), (15, 7, (80, 160, 240)), (12, 22, (250, 210, 80)), (18, 26, (120, 200, 120))):
        c.rect(x, y, x + 3, y + 3, col)                 # magnet / foto
    c.rect(0, 40, 25, 41, (110, 114, 130))
    c.rect(1, 42, 3, 43, (40, 40, 46))
    c.rect(22, 42, 24, 43, (40, 40, 46))
    return c


def p_stove(on=False):
    c = C(32, 30)
    c.rect(0, 6, 31, 27, (190, 194, 206))
    c.hline(0, 31, 6, (230, 232, 240))
    c.vline(31, 6, 27, (130, 134, 150))
    c.rect(1, 0, 30, 9, (50, 50, 58))                   # kompor atas
    c.hline(1, 30, 0, (80, 80, 90))
    for (x, y) in ((7, 3), (16, 3), (24, 3), (11, 6)):
        c.circle(x, y, 2.6, (30, 30, 34))
        c.circle(x, y, 1.4, (255, 140, 40) if on else (70, 70, 80))
    c.rect(4, 12, 27, 24, (60, 60, 70))                 # pintu oven
    c.rect(6, 14, 25, 22, (36, 30, 30) if not on else (120, 50, 20))
    c.hline(6, 25, 11, (170, 170, 180))
    for x in (6, 11, 16, 21, 26):
        c.circle(x, 9.5, 1, (40, 40, 46))
    c.rect(0, 27, 31, 29, (100, 104, 118))
    return c


def p_counter(rnd, kind="plain"):
    c = C(16, 30)
    c.rect(0, 8, 15, 27, (120, 86, 62))
    c.rect(2, 12, 13, 25, (104, 72, 52))
    c.hline(2, 13, 12, (140, 104, 76))
    c.set(11, 18, (200, 180, 120))
    c.rect(0, 4, 15, 9, (214, 210, 200))
    c.hline(0, 15, 4, (240, 238, 232))
    c.hline(0, 15, 9, (150, 146, 140))
    if kind == "sink":
        c.rect(3, 5, 12, 8, (140, 160, 180))
        c.hline(3, 12, 5, (110, 130, 150))
        c.rect(7, 1, 8, 4, (190, 190, 200))
    elif kind == "micro":
        c.rect(1, 0, 14, 5, (60, 60, 68))
        c.rect(2, 1, 9, 4, (30, 34, 40))
        c.set(12, 2, (120, 240, 120))
    else:
        c.rect(3, 5, 9, 7, (180, 130, 80))              # talenan
        c.rect(11, 3, 12, 7, (240, 240, 240))
    c.rect(0, 27, 15, 29, (60, 42, 32))
    return c


def p_dining(rnd):
    c = C(40, 36)

    def chair(x, y, back_top):
        c.rect(x, y, x + 7, y + 6, (120, 80, 50))
        c.hline(x, x + 7, y, (150, 104, 70))
        if back_top:
            c.rect(x, y - 4, x + 7, y - 2, (100, 66, 40))
    chair(4, 4, True)
    chair(28, 4, True)
    c.ellipse(20, 17, 18, 9, (130, 90, 60))
    c.ellipse(20, 16, 17, 8, (160, 114, 78))
    c.ellipse(20, 17.5, 16.5, 7.5, (150, 104, 70))
    c.ellipse(20, 16, 10, 4, (236, 232, 224))         # taplak
    for (x, y) in ((13, 15), (26, 16)):
        c.circle(x, y, 2.5, (250, 250, 255))
        c.circle(x, y, 1.2, (220, 120, 80))
    c.rect(19, 13, 21, 16, (200, 60, 60))
    c.rect(19, 25, 21, 31, (90, 60, 40))
    chair(4, 26, False)
    chair(28, 26, False)
    return c


def p_toilet():
    c = C(20, 26)
    c.rect(4, 0, 15, 8, (232, 236, 242))
    c.hline(4, 15, 0, (255, 255, 255))
    c.vline(15, 0, 8, (180, 186, 196))
    c.rect(8, 2, 11, 3, (190, 196, 206))
    c.ellipse(10, 16, 7, 7.5, (232, 236, 242))
    c.ellipse(10, 15.5, 5, 5.5, (200, 208, 218))
    c.ellipse(10, 16, 3.5, 4, (130, 180, 200))
    c.rect(6, 23, 13, 25, (190, 196, 206))
    return c


def p_bathtub():
    c = C(64, 34)
    c.rect(0, 2, 63, 29, (226, 232, 240))
    c.hline(0, 63, 2, (255, 255, 255))
    c.vline(0, 2, 29, (250, 250, 255))
    c.vline(63, 2, 29, (170, 176, 190))
    c.rect(4, 6, 59, 22, (110, 180, 210))
    c.rect(4, 6, 59, 8, (170, 220, 240))
    c.hline(4, 59, 22, (80, 140, 170))
    for i in range(6):
        c.hline(10 + i * 7, 13 + i * 7, 12 + (i % 2) * 4, (150, 210, 235))
    c.rect(56, 0, 58, 5, (190, 194, 206))              # keran
    c.rect(4, 24, 59, 28, (190, 196, 206))
    c.rect(0, 29, 63, 31, (150, 156, 170))
    c.rect(2, 32, 4, 33, (120, 120, 130))
    c.rect(59, 32, 61, 33, (120, 120, 130))
    return c


def p_bath_sink():
    c = C(24, 30)
    c.rect(3, 0, 20, 7, (150, 200, 220))               # cermin
    c.rect(4, 1, 10, 4, (200, 230, 245))
    c.rect(2, 8, 21, 27, (230, 226, 214))
    c.hline(2, 21, 8, (250, 250, 245))
    c.ellipse(12, 12, 7, 3, (200, 210, 220))
    c.ellipse(12, 12, 5, 2, (150, 180, 200))
    c.rect(11, 8, 12, 10, (180, 180, 190))
    c.vline(12, 16, 26, (190, 186, 176))
    c.rect(2, 27, 21, 29, (160, 156, 146))
    return c


def p_bed():
    c = C(48, 56)
    c.rect(0, 0, 47, 8, (80, 54, 40))                  # kepala ranjang
    c.hline(0, 47, 0, (120, 84, 60))
    for x in range(4, 44, 6):
        c.vline(x, 2, 7, (64, 42, 30))
    c.rect(1, 7, 46, 51, (230, 230, 236))
    c.rect(4, 9, 21, 17, (250, 250, 255))               # bantal
    c.rect(26, 9, 43, 17, (250, 250, 255))
    c.hline(4, 21, 17, (200, 200, 210))
    c.hline(26, 43, 17, (200, 200, 210))
    c.rect(1, 22, 46, 51, (176, 50, 90))                # selimut
    c.rect(1, 22, 46, 25, (220, 220, 230))
    c.hline(1, 46, 26, (210, 80, 120))
    for y in range(30, 50, 6):
        c.hline(3, 44, y, (150, 40, 76))
    c.vline(46, 22, 51, (130, 34, 66))
    c.rect(0, 51, 47, 54, (70, 46, 34))
    return c


def p_nightstand():
    c = C(16, 30)
    c.rect(1, 14, 14, 27, (100, 70, 50))
    c.hline(1, 14, 14, (140, 100, 72))
    c.hline(2, 13, 20, (70, 48, 34))
    c.set(8, 17, (220, 190, 120))
    c.set(8, 23, (220, 190, 120))
    c.rect(5, 10, 10, 13, (70, 60, 50))                 # lampu
    c.rect(3, 3, 12, 9, (250, 220, 150))
    c.hline(3, 12, 3, (255, 240, 190))
    c.vline(12, 3, 9, (220, 180, 110))
    c.rect(1, 27, 14, 29, (60, 42, 30))
    return c


def p_wardrobe():
    c = C(30, 46)
    w = (104, 70, 96)
    c.rect(0, 0, 29, 43, w)
    c.hline(0, 29, 0, shade(w, 1.3))
    c.vline(0, 0, 43, shade(w, 1.15))
    c.vline(29, 0, 43, shade(w, 0.7))
    c.vline(14, 3, 41, shade(w, 0.6))
    c.vline(15, 3, 41, shade(w, 1.1))
    for (x0, x1) in ((3, 11), (18, 26)):
        c.rect(x0, 4, x1, 18, shade(w, 0.9))
        c.rect(x0, 22, x1, 39, shade(w, 0.9))
        c.hline(x0, x1, 4, shade(w, 1.1))
        c.hline(x0, x1, 22, shade(w, 1.1))
    c.set(12, 20, (240, 210, 100))
    c.set(17, 20, (240, 210, 100))
    c.rect(0, 43, 29, 45, shade(w, 0.5))
    return c


def p_closet(open_=False):
    c = C(32, 42)
    w = (96, 70, 54)
    c.rect(0, 0, 31, 39, w)
    c.hline(0, 31, 0, shade(w, 1.3))
    c.vline(0, 0, 39, shade(w, 1.12))
    c.vline(31, 0, 39, shade(w, 0.7))
    if open_:
        c.rect(3, 3, 28, 37, (18, 14, 16))
        c.rect(3, 3, 28, 5, (40, 30, 30))
        for x in (7, 12, 18, 23):
            c.rect(x, 6, x + 3, 22, [(180, 60, 60), (60, 100, 160), (200, 200, 190), (90, 130, 80)][(x // 5) % 4])
    else:
        c.vline(15, 2, 37, shade(w, 0.6))
        c.vline(16, 2, 37, shade(w, 1.1))
        for y in range(5, 36, 3):
            c.hline(3, 12, y, shade(w, 0.85))
            c.hline(19, 28, y, shade(w, 0.85))
        c.set(13, 20, (240, 210, 100))
        c.set(18, 20, (240, 210, 100))
    c.rect(0, 39, 31, 41, shade(w, 0.5))
    return c


def p_dj_booth():
    c = C(50, 32)
    c.rect(0, 10, 49, 29, (36, 32, 48))
    c.hline(0, 49, 10, (70, 64, 92))
    c.rect(3, 15, 46, 26, (28, 24, 38))
    for i, x in enumerate(range(5, 45, 4)):             # LED depan
        c.rect(x, 20, x + 2, 21, [(240, 60, 160), (60, 210, 230), (150, 90, 240)][i % 3])
    c.rect(0, 29, 49, 31, (20, 18, 28))
    c.rect(2, 2, 47, 11, (54, 50, 62))                  # meja atas
    c.hline(2, 47, 2, (86, 82, 98))
    for cx in (11, 38):                                 # turntable
        c.circle(cx, 6.5, 4.5, (24, 24, 28))
        c.circle(cx, 6.5, 3.5, (40, 40, 46))
        c.circle(cx, 6.5, 1, (240, 70, 160) if cx < 20 else (60, 210, 230))
    c.rect(20, 3, 29, 10, (70, 70, 80))                 # mixer
    for x in range(21, 29, 2):
        c.vline(x, 5, 8, (30, 30, 34))
        c.set(x, 4 + (x % 3), (150, 236, 60))
    return c


def p_speaker(broken=False):
    c = C(20, 40)
    b = (30, 28, 36)
    c.rect(0, 0, 19, 37, b)
    c.hline(0, 19, 0, (64, 62, 74))
    c.vline(0, 0, 37, (50, 48, 60))
    c.vline(19, 0, 37, (18, 18, 22))
    c.circle(10, 9, 4, (60, 60, 70))
    c.circle(10, 9, 2.6, (24, 24, 28))
    c.circle(10, 9, 1, (90, 90, 100))
    c.circle(10, 25, 7, (60, 60, 70))
    c.circle(10, 25, 5.4, (24, 24, 28))
    c.circle(10, 25, 2, (90, 90, 100))
    c.set(16, 3, (120, 240, 120))
    if broken:
        c.rect(3, 32, 16, 35, (40, 30, 20))
        c.rect(4, 33, 9, 34, (255, 200, 40))
        c.set(15, 4, (255, 60, 40))
        c.set(16, 6, (255, 200, 40))
        c.set(4, 16, (255, 200, 40))
    c.rect(0, 37, 19, 39, (16, 14, 20))
    return c


def p_phone():
    c = C(18, 28)
    c.rect(2, 12, 15, 25, (110, 76, 52))
    c.hline(2, 15, 12, (150, 106, 74))
    c.vline(15, 12, 25, (80, 54, 38))
    c.rect(3, 25, 4, 27, (60, 42, 30))
    c.rect(13, 25, 14, 27, (60, 42, 30))
    c.rect(4, 6, 13, 11, (200, 36, 44))                 # telepon
    c.rect(3, 4, 14, 6, (160, 26, 34))
    c.hline(3, 14, 4, (230, 70, 80))
    c.rect(7, 8, 10, 10, (240, 230, 220))
    c.vline(14, 7, 14, (30, 30, 30))                    # kabel
    return c


def p_fireplace(lit=True):
    c = C(48, 40)
    st = (120, 112, 110)
    c.rect(0, 0, 47, 37, st)
    for y in range(0, 37, 5):                           # bata
        off = 0 if (y // 5) % 2 == 0 else 4
        c.hline(0, 47, y, shade(st, 0.75))
        for x in range(off, 48, 8):
            c.vline(x, y, y + 4, shade(st, 0.8))
    c.rect(0, 0, 47, 3, (90, 64, 50))                    # rak atas
    c.hline(0, 47, 0, (130, 94, 72))
    c.rect(10, 14, 37, 35, (24, 18, 18))
    c.rect(12, 16, 35, 35, (40, 24, 20))
    if lit:
        for (x, h, col) in ((16, 10, (230, 90, 30)), (22, 14, (250, 150, 40)), (28, 11, (230, 90, 30)),
                            (24, 7, (255, 230, 120)), (19, 6, (255, 200, 80))):
            for i in range(h):
                ww = max(1, int((h - i) / h * 3))
                c.hline(x - ww, x + ww, 34 - i, col)
    c.rect(12, 33, 35, 35, (80, 50, 40))
    for x in (6, 40):                                   # pajangan
        c.rect(x - 1, -1 + 2, x + 1, 2, (200, 180, 120))
    return c


def p_dumpster(open_=False):
    c = C(40, 32)
    g = (44, 104, 70)
    c.rect(1, 8, 38, 29, g)
    c.hline(1, 38, 8, shade(g, 1.3))
    c.vline(38, 8, 29, shade(g, 0.7))
    for x in range(5, 36, 6):
        c.vline(x, 11, 27, shade(g, 0.8))
    c.rect(4, 14, 14, 20, (230, 230, 220))
    c.rect(5, 15, 13, 19, (200, 60, 60))
    if open_:
        c.rect(1, 1, 38, 7, (22, 22, 26))
        c.rect(3, 3, 12, 6, (60, 60, 64))
        c.rect(16, 2, 22, 6, (180, 160, 120))
    else:
        c.rect(0, 4, 39, 9, shade(g, 1.15))
        c.hline(0, 39, 4, shade(g, 1.45))
    c.rect(3, 30, 6, 31, (20, 20, 22))
    c.rect(33, 30, 36, 31, (20, 20, 22))
    return c


def p_tree(rnd, w=64, h=76):
    c = C(w, h)
    cx = w / 2
    c.rect(cx - 3, h - 22, cx + 2, h - 3, (66, 46, 34))
    c.vline(cx - 3, h - 22, h - 3, (90, 64, 46))
    c.rect(cx - 5, h - 4, cx + 4, h - 2, (50, 36, 28))
    blobs = []
    for _ in range(16):
        a = rnd.uniform(0, math.tau)
        d = rnd.uniform(0, w * 0.28)
        blobs.append((cx + math.cos(a) * d, h * 0.38 + math.sin(a) * d * 0.8, rnd.uniform(w * 0.14, w * 0.24)))
    for (x, y, r) in blobs:
        c.circle(x, y, r, (20, 40, 30))
    for (x, y, r) in blobs:
        c.circle(x - r * 0.15, y - r * 0.2, r * 0.82, (28, 54, 38))
    for (x, y, r) in blobs[:9]:
        c.circle(x - r * 0.3, y - r * 0.35, r * 0.5, (38, 70, 48))
    for _ in range(70):
        x, y = rnd.randrange(w), rnd.randrange(int(h * 0.8))
        if c.get(x, y)[3] and c.get(x, y)[1] > 50:
            c.set(x, y, (54, 92, 62))
    return c


def p_bush(rnd):
    c = C(26, 22)
    for _ in range(9):
        c.circle(rnd.uniform(6, 20), rnd.uniform(7, 15), rnd.uniform(4, 6.5), (26, 58, 38))
    for _ in range(7):
        c.circle(rnd.uniform(6, 18), rnd.uniform(5, 12), rnd.uniform(2, 4), (36, 76, 48))
    for _ in range(5):
        c.set(rnd.randrange(4, 22), rnd.randrange(4, 16), rnd.choice([(240, 120, 170), (250, 220, 90), (240, 240, 240)]))
    return c


def p_lamp_post():
    c = C(16, 50)
    c.rect(7, 12, 8, 46, (54, 54, 62))
    c.vline(7, 12, 46, (84, 84, 94))
    c.rect(4, 46, 11, 49, (40, 40, 48))
    c.rect(3, 3, 12, 11, (40, 40, 48))
    c.rect(4, 5, 11, 10, (255, 236, 160))
    c.rect(4, 5, 7, 10, (255, 250, 210))
    c.rect(5, 1, 10, 3, (60, 60, 70))
    return c


def p_globe_lamp():
    c = C(22, 30)
    c.rect(9, 18, 12, 27, (60, 60, 68))
    c.rect(6, 27, 15, 29, (44, 44, 52))
    c.circle(11, 10, 9, (255, 220, 120))
    c.circle(10, 9, 7, (255, 240, 180))
    c.circle(8, 7, 3, (255, 255, 235))
    return c


def p_grill():
    c = C(22, 28)
    c.ellipse(11, 9, 9, 6, (40, 40, 46))
    c.ellipse(11, 8, 8, 4.5, (70, 70, 78))
    for x in range(5, 18, 2):
        c.vline(x, 5, 11, (100, 100, 110))
    c.vline(4, 14, 26, (60, 60, 66))
    c.vline(18, 14, 26, (60, 60, 66))
    c.hline(4, 18, 21, (60, 60, 66))
    return c


def p_cart():
    c = C(44, 40)
    c.rect(2, 16, 41, 33, (226, 226, 232))
    c.hline(2, 41, 16, (250, 250, 255))
    c.vline(41, 16, 33, (170, 170, 180))
    c.rect(4, 2, 39, 6, (236, 236, 240))               # atap
    c.vline(6, 6, 16, (180, 180, 190))
    c.vline(37, 6, 16, (180, 180, 190))
    c.rect(8, 18, 35, 24, (60, 60, 70))                 # kursi
    for x in (9, 34):
        c.rect(x - 4, 31, x + 4, 37, (24, 24, 28))
        c.rect(x - 2, 33, x + 2, 35, (90, 90, 100))
    return c


def p_police_car(flash=False):
    c = C(68, 36)
    c.rect(2, 12, 65, 29, (236, 236, 244))
    c.rect(2, 20, 65, 29, (28, 36, 84))
    c.hline(2, 65, 12, (255, 255, 255))
    c.rect(18, 3, 48, 13, (226, 226, 236))
    c.rect(20, 5, 31, 12, (70, 120, 170))
    c.rect(35, 5, 46, 12, (70, 120, 170))
    c.rect(20, 5, 24, 8, (130, 180, 220))
    c.rect(28, 0, 32, 3, (255, 50, 70) if not flash else (90, 20, 30))
    c.rect(33, 0, 37, 3, (60, 130, 255) if flash else (20, 40, 90))
    c.hline(4, 63, 17, (170, 170, 186))
    for x in (12, 54):
        c.rect(x - 6, 26, x + 6, 34, (16, 16, 18))
        c.rect(x - 3, 28, x + 3, 32, (100, 100, 110))
    c.rect(0, 16, 1, 20, (255, 236, 150))
    c.rect(66, 16, 67, 20, (220, 40, 40))
    for x in range(38, 52, 2):                           # tulisan POLICE (garis)
        c.set(x, 23, (236, 236, 244))
    return c


def p_body_bag():
    c = C(30, 12)
    c.ellipse(15, 6, 14, 4.5, (40, 40, 46))
    c.hline(3, 27, 5, (80, 80, 90))
    c.rect(26, 4, 27, 6, (200, 200, 60))
    return c


def p_puddle():
    c = C(32, 16)
    for (x, y, r) in ((10, 8, 6), (20, 8, 6), (16, 6, 5)):
        c.ellipse(x, y, r, r * 0.7, (70, 120, 170), 190)
    c.set(12, 6, (180, 220, 255), 220)
    return c


def p_rug(w, h, base=(120, 26, 34), border=(70, 16, 24), pattern=(190, 150, 90), rnd=None):
    """Karpet besar berpola (lapisan lantai)."""
    c = C(w, h)
    c.rect(0, 0, w - 1, h - 1, border)
    c.rect(3, 3, w - 4, h - 4, base)
    for x in range(1, w - 1, 3):
        c.set(x, 1, pattern)
        c.set(x, h - 2, pattern)
    for y in range(1, h - 1, 3):
        c.set(1, y, pattern)
        c.set(w - 2, y, pattern)
    c.rect(5, 5, w - 6, 5, pattern)
    c.rect(5, h - 6, w - 6, h - 6, pattern)
    c.rect(5, 5, 5, h - 6, pattern)
    c.rect(w - 6, 5, w - 6, h - 6, pattern)
    for y in range(9, h - 9, 6):                         # motif belah ketupat
        for x in range(9, w - 9, 6):
            col = shade(base, 1.18)
            c.set(x, y, col)
            c.set(x - 1, y + 1, col)
            c.set(x + 1, y + 1, col)
            c.set(x, y + 2, col)
    if rnd:
        c.noise(3, 3, w - 4, h - 4, base, rnd, 0.06, 0.25)
    return c


def p_mat(w, h, col):
    c = C(w, h)
    c.rect(0, 0, w - 1, h - 1, col)
    c.rect(1, 1, w - 2, h - 2, shade(col, 1.15))
    for x in range(2, w - 2, 2):
        c.vline(x, 2, h - 3, shade(col, 0.9))
    return c


def p_banner():
    """Spanduk dinding 'SILENT PARTY'."""
    c = C(52, 16)
    c.rect(0, 0, 51, 13, (236, 230, 220))
    c.hline(0, 51, 0, (255, 255, 250))
    c.rect(0, 13, 51, 14, (180, 170, 160))
    glyph = {
        "S": ["###", "#..", "###", "..#", "###"], "I": ["#", "#", "#", "#", "#"], "L": ["#..", "#..", "#..", "#..", "###"],
        "E": ["###", "#..", "##.", "#..", "###"], "N": ["#.#", "###", "###", "#.#", "#.#"], "T": ["###", ".#.", ".#.", ".#.", ".#."],
        "P": ["###", "#.#", "###", "#..", "#.."], "A": ["###", "#.#", "###", "#.#", "#.#"], "R": ["##.", "#.#", "##.", "#.#", "#.#"],
        "Y": ["#.#", "#.#", ".#.", ".#.", ".#."], " ": ["..", "..", "..", "..", ".."],
    }
    x = 3
    for i, ch in enumerate("SILENT PARTY"):
        g = glyph[ch]
        for yy, row in enumerate(g):
            for xx, v in enumerate(row):
                if v == "#":
                    c.set(x + xx, 4 + yy, (200, 30, 50) if i < 6 else (40, 40, 50))
        x += len(g[0]) + 1
    return c


def p_painting(rnd, w=22, h=14):
    c = C(w, h)
    c.rect(0, 0, w - 1, h - 1, (160, 120, 60))
    c.rect(1, 1, w - 2, h - 2, (200, 160, 80))
    c.rect(2, 2, w - 3, h - 3, (60, 90, 120))
    c.rect(2, h // 2, w - 3, h - 3, (70, 110, 70))
    c.circle(w * 0.7, 4, 1.6, (250, 220, 120))
    return c


def p_neon_sign():
    c = C(30, 14)
    c.rect(0, 0, 29, 13, (20, 16, 28))
    for i, x in enumerate(range(3, 27)):
        y = 6 + int(3 * math.sin(i * 0.5))
        c.set(x, y, (255, 80, 190))
        c.set(x, y - 1, (255, 160, 220))
    return c


def p_clock():
    c = C(12, 12)
    c.circle(6, 6, 5.5, (60, 50, 40))
    c.circle(6, 6, 4.5, (236, 232, 220))
    c.vline(6, 3, 6, (30, 30, 30))
    c.hline(6, 8, 6, (30, 30, 30))
    return c


def p_floor_lamp():
    c = C(14, 40)
    c.vline(7, 10, 36, (70, 66, 60))
    c.rect(3, 36, 10, 38, (50, 46, 40))
    c.rect(2, 2, 11, 10, (250, 224, 160))
    c.hline(2, 11, 2, (255, 244, 200))
    c.vline(11, 2, 10, (220, 186, 120))
    return c


def p_balloons(rnd):
    c = C(20, 40)
    cols = [(240, 60, 130), (60, 200, 230), (250, 210, 70), (150, 100, 240)]
    pts = [(6, 6), (13, 5), (9, 12), (15, 13)]
    for i, (x, y) in enumerate(pts):
        col = cols[(i + rnd.randrange(4)) % 4]
        seg_x = x
        for yy in range(y + 4, 38):            # tali
            if yy % 3 == 0:
                seg_x += 1 if seg_x < 10 else -1 if seg_x > 10 else 0
            c.set(seg_x, yy, (200, 200, 210))
        c.ellipse(x, y, 3.6, 4.4, col)
        c.ellipse(x - 1, y - 1.5, 1.2, 1.4, shade(col, 1.45))
        c.set(x, y + 4.5, shade(col, 0.7))
    c.rect(8, 37, 12, 39, (90, 90, 100))
    return c


def p_streamer(rnd):
    c = C(32, 10)
    cols = [(240, 60, 130), (60, 200, 230), (250, 210, 70), (150, 100, 240)]
    for x in range(32):
        y = int(2 + 2.5 * math.sin(x / 32 * math.pi * 2)) + 2
        c.set(x, y, (220, 220, 230))
    for i, x in enumerate(range(1, 32, 4)):   # bendera segitiga
        y = int(2 + 2.5 * math.sin(x / 32 * math.pi * 2)) + 2
        col = cols[i % 4]
        c.rect(x, y + 1, x + 2, y + 1, col)
        c.rect(x, y + 2, x + 1, y + 2, col)
        c.set(x, y + 3, col)
    return c


def p_pizza_box():
    c = C(12, 12)
    c.rect(0, 0, 11, 11, (196, 160, 110))
    c.rect(1, 1, 10, 10, (214, 180, 130))
    c.ellipse(6, 6, 4.5, 4.5, (226, 170, 80))
    c.ellipse(6, 6, 3.5, 3.5, (220, 110, 50))
    for (x, y) in ((4, 5), (7, 4), (6, 8)):
        c.set(x, y, (150, 40, 40))
    c.rect(8, 8, 11, 11, (196, 160, 110))
    return c


def p_keg():
    c = C(16, 22)
    c.rect(2, 2, 13, 19, (170, 172, 184))
    c.vline(2, 2, 19, (210, 212, 222))
    c.vline(13, 2, 19, (120, 122, 134))
    c.hline(2, 13, 6, (120, 122, 134))
    c.hline(2, 13, 15, (120, 122, 134))
    c.rect(6, 0, 9, 2, (60, 60, 70))
    c.rect(9, 0, 12, 1, (200, 40, 40))
    c.rect(3, 20, 12, 21, (90, 90, 100))
    return c


def build_props():
    rnd = random.Random(42)
    # name: (canvas, fw, fh, solid, occlude, layer)  layer: "" | "floor" | "wall"
    P = {}

    def add(name, cv, fw, fh, solid=True, occ=False, layer="", shadow=True):
        if shadow and layer == "":
            cv = drop_shadow(cv)
        P[name] = (cv, fw, fh, solid, occ, layer)

    add("sofa_green", p_sofa((60, 104, 70)), 3, 1, solid=False)
    add("sofa_red", p_sofa((150, 46, 54)), 3, 1, solid=False)
    add("sofa_tan", p_sofa_v((176, 140, 90)), 1, 3, solid=False)
    add("armchair", p_armchair((150, 60, 60)), 1, 1, solid=False)
    add("armchair_tan", p_armchair((176, 140, 90)), 1, 1, solid=False)
    add("coffee_table", p_coffee_table(rnd), 2, 1)
    add("tv", p_tv(rnd), 3, 1)
    add("bookshelf", p_bookshelf(rnd), 2, 1, occ=True)
    add("plant_big", p_plant(rnd, True), 2, 1)
    add("plant", p_plant(rnd, False), 1, 1)
    add("bar_counter", p_bar_counter(rnd), 4, 1)
    add("stool", p_stool(), 0, 0, solid=False)
    add("punch_bowl", p_punch(rnd), 1, 1)
    add("punch_bowl_poison", p_punch(rnd, True), 1, 1)
    add("cooler", p_cooler(), 2, 1)
    add("fridge", p_fridge(), 2, 1, occ=True)
    add("stove", p_stove(False), 2, 1)
    add("stove_on", p_stove(True), 2, 1)
    add("counter", p_counter(rnd), 1, 1)
    add("counter_micro", p_counter(rnd, "micro"), 1, 1)
    add("sink", p_counter(rnd, "sink"), 1, 1)
    add("dining_table", p_dining(rnd), 2, 1)
    add("toilet", p_toilet(), 1, 1)
    add("bathtub", p_bathtub(), 4, 2)
    add("bath_sink", p_bath_sink(), 1, 1)
    add("bed", p_bed(), 3, 3, solid=False)
    add("nightstand", p_nightstand(), 1, 1)
    add("wardrobe", p_wardrobe(), 2, 1, occ=True)
    add("closet", p_closet(False), 2, 1, occ=True)
    add("closet_open", p_closet(True), 2, 1, occ=True)
    add("dj_booth", p_dj_booth(), 3, 1)
    add("speaker", p_speaker(False), 1, 1, occ=True)
    add("speaker_broken", p_speaker(True), 1, 1, occ=True)
    add("phone", p_phone(), 1, 1)
    add("fireplace", p_fireplace(), 3, 1)
    add("floor_lamp", p_floor_lamp(), 1, 1)
    add("dumpster", p_dumpster(False), 2, 1)
    add("dumpster_open", p_dumpster(True), 2, 1)
    add("tree", p_tree(rnd), 2, 1, occ=True)
    add("tree_small", p_tree(rnd, 44, 54), 1, 1, occ=True)
    add("bush", p_bush(rnd), 1, 1)
    add("lamp_post", p_lamp_post(), 1, 1)
    add("globe_lamp", p_globe_lamp(), 1, 1)
    add("grill", p_grill(), 1, 1)
    add("cart", p_cart(), 3, 1)
    add("balloons", p_balloons(rnd), 1, 1, solid=False)
    add("balloons2", p_balloons(rnd), 1, 1, solid=False)
    add("keg", p_keg(), 1, 1)
    add("streamer", p_streamer(rnd), 2, 1, solid=False, layer="wall")
    add("pizza_box", p_pizza_box(), 1, 1, solid=False, layer="floor")
    add("police_car", p_police_car(False), 0, 0, solid=False)
    add("police_car_flash", p_police_car(True), 0, 0, solid=False)
    add("body_bag", p_body_bag(), 0, 0, solid=False, shadow=False)
    add("puddle", p_puddle(), 0, 0, solid=False, shadow=False)
    # lapisan lantai (karpet) - ukuran dalam tile = fw x fh
    add("rug_hall", p_rug(160, 64, rnd=rnd), 10, 4, solid=False, layer="floor")
    add("rug_living", p_rug(64, 64, (40, 60, 90), (24, 34, 54), (180, 170, 140), rnd), 4, 4, solid=False, layer="floor")
    add("rug_bed", p_rug(80, 48, (150, 120, 80), (110, 80, 50), (220, 200, 160), rnd), 5, 3, solid=False, layer="floor")
    add("bath_mat", p_mat(28, 14, (70, 140, 90)), 2, 1, solid=False, layer="floor")
    add("toilet_mat", p_mat(18, 14, (180, 150, 80)), 1, 1, solid=False, layer="floor")
    add("welcome_mat", p_mat(30, 12, (120, 80, 50)), 2, 1, solid=False, layer="floor")
    # dekor dinding (digambar di muka dinding)
    add("banner", p_banner(), 4, 1, solid=False, layer="wall")
    add("painting", p_painting(rnd), 2, 1, solid=False, layer="wall")
    add("painting_small", p_painting(rnd, 14, 12), 1, 1, solid=False, layer="wall")
    add("neon_sign", p_neon_sign(), 2, 1, solid=False, layer="wall")
    add("clock", p_clock(), 1, 1, solid=False, layer="wall")

    W = 512
    x = y = sh = 0
    placed = {}
    for name, (cv, *_rest) in P.items():
        if x + cv.w > W:
            x, y, sh = 0, y + sh + 1, 0
        placed[name] = (x, y)
        x += cv.w + 1
        sh = max(sh, cv.h)
    atlas = Image.new("RGBA", (W, y + sh + 1), (0, 0, 0, 0))
    manifest = {}
    for name, (cv, fw, fh, solid, occ, layer) in P.items():
        px, py = placed[name]
        atlas.alpha_composite(cv.img, (px, py))
        manifest[name] = {"rect": [px, py, cv.w, cv.h], "fw": fw, "fh": fh, "solid": solid, "occlude": occ,
                          "layer": layer, "shadow_pad": 3 if (layer == "" and name not in ("body_bag", "puddle")) else 0}
    atlas.save(os.path.join(SPR, "props.png"))
    with open(os.path.join(SPR, "props.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print("props:", len(P), atlas.size)


def build_lights():
    # glow radial halus (dipakai blend add, filter linear)
    g = Image.new("RGBA", (128, 128))
    gp = g.load()
    for yy in range(128):
        for xx in range(128):
            d = math.hypot(xx - 63.5, yy - 63.5) / 64
            a = max(0.0, 1 - d)
            gp[xx, yy] = (255, 255, 255, int((a ** 2.2) * 255))
    g.save(os.path.join(SPR, "glow.png"))
    # vignette layar (hitam di tepi)
    v = Image.new("RGBA", (256, 144))
    vp = v.load()
    for yy in range(144):
        for xx in range(256):
            dx, dy = (xx - 127.5) / 128, (yy - 71.5) / 72
            d = math.sqrt(dx * dx * 0.9 + dy * dy)
            a = max(0.0, min(1.0, (d - 0.55) / 0.6))
            vp[xx, yy] = (4, 2, 10, int((a ** 1.6) * 200))
    v.save(os.path.join(SPR, "vignette.png"))


if __name__ == "__main__":
    build_tiles()
    build_props()
    build_lights()
