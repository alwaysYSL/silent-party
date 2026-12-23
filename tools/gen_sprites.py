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
# KARAKTER
# =============================================================================
CELL = 24          # ukuran frame karakter
COLS = 4           # frame per baris animasi
ROWS = 6           # baris animasi per varian
# Layout baris (dibaca juga oleh scripts/actors/char_anim.gd lewat characters.json):
ANIM_LAYOUT = {
    "walk_down": [0, 0, 4],   # [row, start_col, count]; frame 0 = idle
    "walk_up": [1, 0, 4],
    "walk_side": [2, 0, 4],   # menghadap kanan; kiri = flip_h
    "dance": [3, 0, 4],
    "drink": [4, 0, 2],
    "panic": [4, 2, 2],
    "dead": [5, 0, 1],
    "sit": [5, 1, 1],
    "stab_down": [5, 2, 1],
    "stab_side": [5, 3, 1],
}

SKINS = [(255, 214, 170), (238, 182, 140), (200, 136, 96), (146, 90, 58), (96, 62, 44)]
HAIRS = [(36, 30, 44), (104, 64, 42), (240, 204, 96), (206, 72, 42), (255, 110, 190),
         (90, 170, 255), (232, 232, 240), (160, 90, 230)]
TOPS = [(255, 64, 160), (0, 214, 226), (150, 236, 60), (255, 216, 54), (255, 140, 40),
        (160, 84, 255), (232, 52, 64), (236, 236, 244), (52, 52, 66), (64, 114, 232),
        (30, 172, 150)]
BOTTOMS = [(58, 78, 140), (38, 38, 50), (172, 150, 104), (226, 226, 232), (108, 108, 126),
           (200, 50, 70), (46, 110, 90)]
SHOES = [(30, 26, 36), (236, 236, 240), (150, 40, 40), (90, 60, 40)]

HAIR_STYLES = ["short", "long", "bun", "mohawk", "bald", "afro", "ponytail", "spiky"]


def draw_head(c, d, spec, oy=0, ox=0, mouth_open=False):
    """Gambar kepala + rambut + aksesori. d = 'down'|'up'|'side' (menghadap kanan)."""
    skin, hair, style = spec["skin"], spec["hair"], spec["hair_style"]
    face = spec.get("face", skin)
    x0, x1, y0, y1 = 9 + ox, 14 + ox, 3 + oy, 9 + oy
    c.rect(x0, y0, x1, y1, face)
    # bayangan dagu
    c.hline(x0 + 1, x1 - 1, y1, shade(face, 0.82))
    eye = spec.get("eye", (24, 20, 34))
    if d == "down":
        c.set(x0 + 1, y0 + 3, eye)
        c.set(x1 - 1, y0 + 3, eye)
        if mouth_open:
            c.set(x0 + 2, y0 + 5, (90, 20, 30))
            c.set(x0 + 3, y0 + 5, (90, 20, 30))
    elif d == "side":
        c.set(x1, y0 + 3, eye)
        if mouth_open:
            c.set(x1, y0 + 5, (90, 20, 30))

    if style == "hood":
        hc = hair
        c.rect(x0 - 1, y0 - 1, x1 + 1, y0, hc)
        if d == "down":
            c.vline(x0 - 1, y0, y1, hc)
            c.vline(x1 + 1, y0, y1, hc)
            c.set(x0, y0 + 1, hc)
            c.set(x1, y0 + 1, hc)
        elif d == "up":
            c.rect(x0 - 1, y0, x1 + 1, y1, hc)
        else:
            c.rect(x0 - 1, y0, x0 + 2, y1, hc)
            c.set(x1 + 1, y0, hc)
    elif style == "short":
        c.rect(x0, y0 - 1, x1, y0 + 1, hair)
        if d == "down":
            c.set(x0, y0 + 2, hair)
            c.set(x1, y0 + 2, hair)
        elif d == "up":
            c.rect(x0, y0, x1, y1 - 2, hair)
        else:
            c.rect(x0, y0, x0 + 2, y0 + 4, hair)
    elif style == "spiky":
        c.rect(x0, y0 - 1, x1, y0 + 1, hair)
        for sx in range(x0, x1 + 1, 2):
            c.set(sx, y0 - 2, hair)
        if d == "up":
            c.rect(x0, y0, x1, y1 - 2, hair)
        elif d == "side":
            c.rect(x0, y0, x0 + 2, y0 + 4, hair)
    elif style == "long":
        c.rect(x0 - 1, y0 - 1, x1 + 1, y0 + 1, hair)
        if d == "down":
            c.rect(x0 - 1, y0 + 2, x0 - 1, y1 + 3, hair)
            c.rect(x1 + 1, y0 + 2, x1 + 1, y1 + 3, hair)
        elif d == "up":
            c.rect(x0 - 1, y0, x1 + 1, y1 + 3, hair)
        else:
            c.rect(x0 - 1, y0, x0 + 2, y1 + 3, hair)
    elif style == "bun":
        c.rect(x0, y0 - 1, x1, y0 + 1, hair)
        c.rect(x0 + 2, y0 - 3, x0 + 3, y0 - 2, hair)
        if d == "up":
            c.rect(x0, y0, x1, y1 - 2, hair)
        elif d == "side":
            c.rect(x0, y0, x0 + 1, y0 + 4, hair)
    elif style == "mohawk":
        c.rect(x0 + 2, y0 - 3, x0 + 3, y0, hair)
        if d == "up":
            c.rect(x0 + 2, y0, x0 + 3, y1 - 2, hair)
    elif style == "afro":
        c.circle(x0 + 3, y0 + 1, 5, hair)
        # muka tetap terlihat
        if d == "down":
            c.rect(x0 + 1, y0 + 2, x1 - 1, y1, face)
            c.set(x0 + 1, y0 + 3, eye)
            c.set(x1 - 1, y0 + 3, eye)
        elif d == "side":
            c.rect(x0 + 3, y0 + 2, x1, y1, face)
            c.set(x1, y0 + 3, eye)
        c.hline(x0 + 1, x1 - 1, y1, shade(face, 0.82))
    elif style == "ponytail":
        c.rect(x0, y0 - 1, x1, y0 + 1, hair)
        if d == "up":
            c.rect(x0, y0, x1, y1 - 2, hair)
            c.rect(x0 + 2, y1 - 1, x0 + 3, y1 + 3, hair)
        elif d == "side":
            c.rect(x0, y0, x0 + 1, y0 + 3, hair)
            c.rect(x0 - 2, y0 + 1, x0 - 1, y0 + 5, hair)
        else:
            c.set(x0, y0 + 2, hair)
            c.set(x1, y0 + 2, hair)
    # "bald": tidak ada rambut

    acc = spec.get("acc")
    if acc == "shades" and d != "up":
        if d == "down":
            c.hline(x0, x1, y0 + 3, (12, 12, 18))
        else:
            c.hline(x0 + 3, x1, y0 + 3, (12, 12, 18))
    elif acc == "cap":
        cc = spec.get("acc_color", (40, 50, 110))
        c.rect(x0, y0 - 1, x1, y0 + 1, cc)
        if d == "down":
            c.hline(x0, x1, y0 + 2, shade(cc, 0.7))
        elif d == "side":
            c.hline(x1 - 1, x1 + 2, y0 + 1, shade(cc, 0.7))
        c.set(x0 + 3, y0, (250, 210, 60))  # badge
    elif acc == "headphones":
        hc = spec.get("acc_color", (255, 70, 170))
        c.hline(x0, x1, y0 - 2, (30, 30, 36))
        if d in ("down", "up"):
            c.rect(x0 - 1, y0 + 2, x0 - 1, y0 + 4, hc)
            c.rect(x1 + 1, y0 + 2, x1 + 1, y0 + 4, hc)
        else:
            c.rect(x0 + 1, y0 + 2, x0 + 2, y0 + 4, hc)
    elif acc == "partyhat":
        hc = spec.get("acc_color", (255, 220, 50))
        c.rect(x0 + 2, y0 - 2, x0 + 3, y0 - 1, hc)
        c.set(x0 + 2, y0 - 3, hc)
        c.set(x0 + 3, y0 - 4, (255, 80, 160))


def draw_body(c, d, spec, frame, pose="walk"):
    """Gambar badan lengkap untuk 1 frame. Return canvas."""
    skin = spec["skin"]
    top = spec["top"]
    bottom = spec["bottom"]
    shoe = spec["shoe"]
    top_style = spec.get("top_style", "tee")
    bot_style = spec.get("bottom_style", "pants")
    sleeve = top if top_style in ("tee", "shirt", "hoodie", "uniform", "vest") else skin
    arm_skin = top if top_style in ("hoodie", "uniform", "shirt") else skin

    bob = 0
    if pose == "walk" and frame in (1, 3):
        bob = -1
    if pose == "dance":
        bob = [0, -1, 0, -1][frame]
    sit = pose == "sit"
    if sit:
        bob = 2

    # ---------- kaki ----------
    leg_l = leg_r = 0  # pengangkatan kaki (px)
    if pose == "walk" and d in ("down", "up"):
        if frame == 1:
            leg_l = 1
        elif frame == 3:
            leg_r = 1
    hip_y = 17 + bob if not sit else 18
    leg_color = bottom if bot_style == "pants" else skin
    if d in ("down", "up"):
        hx_shift = 0
        if pose == "dance":
            hx_shift = [0, 1, 0, -1][frame]
        lx, rx = 9 + hx_shift, 13 + hx_shift
        if sit:
            c.rect(lx, hip_y + 1, lx + 1, hip_y + 2, leg_color)
            c.rect(rx, hip_y + 1, rx + 1, hip_y + 2, leg_color)
            c.rect(lx, hip_y + 3, lx + 1, hip_y + 3, shoe)
            c.rect(rx, hip_y + 3, rx + 1, hip_y + 3, shoe)
        else:
            c.rect(lx, hip_y + 2, lx + 1, 21 - leg_l, leg_color)
            c.rect(rx, hip_y + 2, rx + 1, 21 - leg_r, leg_color)
            c.rect(lx, 22 - leg_l, lx + 1, 22 - leg_l, shoe)
            c.rect(rx, 22 - leg_r, rx + 1, 22 - leg_r, shoe)
        # pinggul
        c.rect(9 + hx_shift, hip_y, 14 + hx_shift, hip_y + 1, bottom)
        if bot_style == "skirt":
            c.rect(8 + hx_shift, hip_y, 15 + hx_shift, hip_y + 2, bottom)
        elif bot_style == "shorts":
            c.rect(9 + hx_shift, hip_y + 2, 10 + hx_shift, hip_y + 2, bottom)
            c.rect(13 + hx_shift, hip_y + 2, 14 + hx_shift, hip_y + 2, bottom)
    else:  # side, menghadap kanan
        if pose == "walk":
            spread = [0, 2, 0, 2][frame]
        else:
            spread = 0
        if sit:
            c.rect(10, hip_y, 15, hip_y + 1, bottom)
            c.rect(14, hip_y + 2, 15, hip_y + 3, leg_color)
            c.rect(14, hip_y + 4, 16, hip_y + 4, shoe)
        else:
            c.rect(10, hip_y, 13, hip_y + 1, bottom)
            fx_, bx_ = 11 + spread, 11 - spread
            c.rect(bx_, hip_y + 2, bx_ + 1, 21, shade(leg_color, 0.8))
            c.rect(bx_, 22, bx_ + 2, 22, shade(shoe, 0.8))
            c.rect(fx_, hip_y + 2, fx_ + 1, 21, leg_color)
            c.rect(fx_, 22, fx_ + 2, 22, shoe)
            if bot_style == "skirt":
                c.rect(9, hip_y, 14, hip_y + 2, bottom)
            elif bot_style == "shorts":
                c.rect(bx_, hip_y + 2, bx_ + 1, hip_y + 2, bottom)
                c.rect(fx_, hip_y + 2, fx_ + 1, hip_y + 2, bottom)

    # ---------- badan ----------
    ty0, ty1 = 10 + bob, 16 + bob
    if d in ("down", "up"):
        dx = [0, 1, 0, -1][frame] if pose == "dance" else 0
        tx0, tx1 = 9 + (dx if pose == "dance" else 0), 14 + (dx if pose == "dance" else 0)
        tx0, tx1 = 9, 14
        c.rect(tx0, ty0, tx1, ty1, top)
        c.vline(tx1, ty0 + 1, ty1, shade(top, 0.78))  # shading
        if top_style == "tank":
            c.set(tx0, ty0, skin)
            c.set(tx1, ty0, skin)
            if d == "down":
                c.set(tx0 + 2, ty0, skin)
                c.set(tx0 + 3, ty0, skin)
        elif top_style == "shirtless":
            c.rect(tx0, ty0, tx1, ty1, skin)
            c.vline(tx1, ty0 + 1, ty1, shade(skin, 0.82))
            if d == "down":
                c.set(tx0 + 2, ty0 + 3, shade(skin, 0.85))
                c.set(tx0 + 3, ty0 + 3, shade(skin, 0.85))
        elif top_style == "dress":
            c.rect(tx0 - 1, ty1 - 1, tx1 + 1, ty1 + 3, top)
        elif top_style == "vest" and d == "down":
            c.rect(tx0, ty0, tx0 + 1, ty1, spec.get("vest", (30, 30, 36)))
            c.rect(tx1 - 1, ty0, tx1, ty1, spec.get("vest", (30, 30, 36)))
            c.set(tx0 + 2, ty0, (200, 30, 40))
            c.set(tx0 + 3, ty0, (200, 30, 40))
        elif top_style == "shirt" and d == "down":
            c.set(tx0 + 2, ty0, (240, 240, 245))
            c.set(tx0 + 3, ty0, (240, 240, 245))
            c.vline(tx0 + 2, ty0 + 1, ty1, shade(top, 0.85))
        elif top_style == "uniform" and d == "down":
            c.set(tx0 + 1, ty0 + 2, (250, 210, 60))
            c.hline(tx0, tx1, ty1, (30, 30, 30))
        elif top_style == "hoodie" and d == "down":
            c.vline(tx0 + 2, ty0 + 1, ty0 + 3, (200, 200, 210))
            c.hline(tx0 + 1, tx1 - 1, ty1 - 1, shade(top, 0.85))
        if spec.get("logo") and d == "down":
            c.set(tx0 + 3, ty0 + 3, spec["logo"])
            c.set(tx0 + 2, ty0 + 3, spec["logo"])
    else:
        tx0, tx1 = 10, 13
        c.rect(tx0, ty0, tx1, ty1, top)
        c.vline(tx0, ty0 + 1, ty1, shade(top, 0.8))
        if top_style == "shirtless":
            c.rect(tx0, ty0, tx1, ty1, skin)
        elif top_style == "dress":
            c.rect(tx0 - 1, ty1 - 1, tx1 + 1, ty1 + 3, top)

    # ---------- lengan ----------
    def arm(x, y_top, length, col_sleeve, col_skin):
        c.rect(x, y_top, x, y_top + 1, col_sleeve)
        c.rect(x, y_top + 2, x, y_top + length - 1, col_skin)
        c.set(x, y_top + length, skin)  # tangan

    if d in ("down", "up"):
        if pose == "walk":
            sw = [0, 1, 0, -1][frame]
            arm(8, ty0, 5 + (sw if sw > 0 else 0), sleeve, arm_skin)
            arm(15, ty0, 5 + (-sw if sw < 0 else 0), sleeve, arm_skin)
        elif pose == "dance":
            if frame in (0, 2):
                # dua tangan ke atas
                c.rect(8, ty0 - 4, 8, ty0, arm_skin)
                c.rect(15, ty0 - 4, 15, ty0, arm_skin)
                c.set(8, ty0 - 5, skin)
                c.set(15, ty0 - 5, skin)
            else:
                up = 8 if frame == 1 else 15
                down = 15 if frame == 1 else 8
                c.rect(up, ty0 - 4, up, ty0, arm_skin)
                c.set(up, ty0 - 5, skin)
                c.rect(down - (1 if down == 8 else -1), ty0 + 1, down, ty0 + 1, arm_skin)
                c.set(down + (-2 if down == 8 else 2), ty0 + 1, skin)
        elif pose == "panic":
            off = frame
            c.rect(7, ty0 - 4 + off, 8, ty0 - 3 + off, arm_skin)
            c.rect(15, ty0 - 4 + (1 - off), 16, ty0 - 3 + (1 - off), arm_skin)
            c.vline(8, ty0 - 2, ty0, sleeve)
            c.vline(15, ty0 - 2, ty0, sleeve)
        elif pose == "drink":
            arm(8, ty0, 5, sleeve, arm_skin)
            if frame == 0:
                c.rect(15, ty0, 15, ty0 + 3, sleeve)
                c.rect(13, ty0 + 3, 14, ty0 + 4, (240, 240, 250))  # gelas
            else:
                c.rect(15, ty0, 15, ty0 + 1, sleeve)
                c.rect(14, ty0 - 2, 14, ty0, arm_skin)
                c.rect(12, ty0 - 3, 13, ty0 - 2, (240, 240, 250))
        elif pose == "stab":
            arm(8, ty0, 5, sleeve, arm_skin)
            c.rect(15, ty0, 15, ty0 + 2, sleeve)
            c.rect(15, ty0 + 3, 16, ty0 + 5, arm_skin)
            c.rect(16, ty0 + 6, 16, ty0 + 9, (210, 214, 230))  # pisau
        else:  # sit / idle
            arm(8, ty0, 5, sleeve, arm_skin)
            arm(15, ty0, 5, sleeve, arm_skin)
    else:
        if pose == "walk":
            sw = [0, 2, 0, -2][frame]
            c.rect(11, ty0, 12, ty0 + 1, sleeve)
            c.rect(11 + (1 if sw > 0 else 0), ty0 + 2, 11 + (1 if sw > 0 else 0), ty0 + 4, arm_skin)
            c.set(11 + (sw // 2 if sw else 0), ty0 + 5, skin)
        elif pose == "stab":
            c.rect(11, ty0 + 1, 15, ty0 + 2, sleeve)
            c.set(16, ty0 + 2, skin)
            c.rect(17, ty0 + 2, 20, ty0 + 2, (210, 214, 230))
        else:
            c.rect(11, ty0, 12, ty0 + 1, sleeve)
            c.rect(11, ty0 + 2, 11, ty0 + 4, arm_skin)
            c.set(11, ty0 + 5, skin)

    # ---------- kepala ----------
    head_bob = bob
    if pose == "dance":
        head_ox = [0, 1, 0, -1][frame]
    else:
        head_ox = 0
    draw_head(c, d, spec, oy=head_bob, ox=head_ox, mouth_open=(pose == "panic"))


def make_frame(spec, d, frame, pose):
    c = Canvas(CELL, CELL)
    draw_body(c, d, spec, frame, pose)
    c.outline()
    return c


def make_variant_sheet(spec):
    """Buat sheet 4x6 frame untuk 1 varian karakter."""
    sheet = Canvas(CELL * COLS, CELL * ROWS)
    for f in range(4):
        sheet.paste(make_frame(spec, "down", f, "walk"), f * CELL, 0)
        sheet.paste(make_frame(spec, "up", f, "walk"), f * CELL, CELL)
        sheet.paste(make_frame(spec, "side", f, "walk"), f * CELL, CELL * 2)
        sheet.paste(make_frame(spec, "down", f, "dance"), f * CELL, CELL * 3)
    for f in range(2):
        sheet.paste(make_frame(spec, "down", f, "drink"), f * CELL, CELL * 4)
        sheet.paste(make_frame(spec, "down", f, "panic"), (2 + f) * CELL, CELL * 4)
    # mati: frame idle diputar 90 derajat, ditaruh rebah di bawah
    idle = make_frame(spec, "down", 0, "walk")
    dead = idle.img.rotate(90, expand=False)
    dead_c = Canvas(CELL, CELL)
    dead_c.img.alpha_composite(dead, (0, 6))
    # mata jadi "x" sederhana: ganti 2 piksel mata dengan merah gelap
    sheet.paste(dead_c, 0, CELL * 5)
    sheet.paste(make_frame(spec, "down", 0, "sit"), CELL, CELL * 5)
    sheet.paste(make_frame(spec, "down", 0, "stab"), CELL * 2, CELL * 5)
    sheet.paste(make_frame(spec, "side", 0, "stab"), CELL * 3, CELL * 5)
    return sheet


def guest_specs(n, seed=1337):
    rnd = random.Random(seed)
    specs = []
    for i in range(n):
        top_style = rnd.choice(["tee", "tee", "tank", "dress", "shirt", "tee", "tank"])
        bot_style = rnd.choice(["pants", "shorts", "skirt", "pants"])
        if top_style == "dress":
            bot_style = "skirt"
        spec = {
            "id": "guest_%02d" % i,
            "skin": rnd.choice(SKINS),
            "hair": rnd.choice(HAIRS),
            "hair_style": rnd.choice(HAIR_STYLES),
            "top": rnd.choice(TOPS),
            "top_style": top_style,
            "bottom": rnd.choice(BOTTOMS),
            "bottom_style": bot_style,
            "shoe": rnd.choice(SHOES),
        }
        if rnd.random() < 0.2:
            spec["acc"] = "shades"
        if rnd.random() < 0.25:
            spec["logo"] = rnd.choice(TOPS)
        specs.append(spec)
    return specs


SPECIAL_SPECS = [
    # Pemain: hoodie hitam, topeng putih, mata pink menyala
    {"id": "player", "skin": (232, 228, 236), "face": (236, 236, 242), "eye": (255, 40, 150),
     "hair": (30, 28, 40), "hair_style": "hood", "top": (36, 34, 48), "top_style": "hoodie",
     "bottom": (28, 28, 36), "bottom_style": "pants", "shoe": (16, 16, 20)},
    # Penyamaran pemain (tanpa topeng)
    {"id": "player_disguise_1", "skin": (238, 182, 140), "hair": (36, 30, 44), "hair_style": "short",
     "top": (255, 140, 40), "top_style": "shirt", "bottom": (58, 78, 140), "bottom_style": "pants",
     "shoe": (30, 26, 36), "acc": "shades"},
    {"id": "player_disguise_2", "skin": (238, 182, 140), "hair": (104, 64, 42), "hair_style": "spiky",
     "top": (0, 214, 226), "top_style": "tank", "bottom": (38, 38, 50), "bottom_style": "shorts",
     "shoe": (236, 236, 240)},
    {"id": "player_disguise_3", "skin": (238, 182, 140), "hair": (240, 204, 96), "hair_style": "short",
     "top": (150, 236, 60), "top_style": "tee", "bottom": (172, 150, 104), "bottom_style": "pants",
     "shoe": (90, 60, 40), "acc": "cap", "acc_color": (232, 52, 64)},
    {"id": "bouncer", "skin": (96, 62, 44), "hair": (20, 20, 20), "hair_style": "bald",
     "top": (24, 24, 30), "top_style": "tee", "bottom": (30, 30, 38), "bottom_style": "pants",
     "shoe": (14, 14, 18), "acc": "shades", "logo": (240, 240, 240)},
    {"id": "police", "skin": (238, 182, 140), "hair": (60, 40, 30), "hair_style": "short",
     "top": (52, 84, 178), "top_style": "uniform", "bottom": (26, 34, 70), "bottom_style": "pants",
     "shoe": (14, 14, 18), "acc": "cap", "acc_color": (26, 34, 80)},
    {"id": "dj", "skin": (200, 136, 96), "hair": (36, 30, 44), "hair_style": "short",
     "top": (160, 84, 255), "top_style": "tee", "bottom": (38, 38, 50), "bottom_style": "pants",
     "shoe": (236, 236, 240), "acc": "headphones", "acc_color": (255, 70, 170), "logo": (0, 230, 240)},
    {"id": "party_animal", "skin": (255, 214, 170), "hair": (206, 72, 42), "hair_style": "spiky",
     "top": (255, 214, 170), "top_style": "shirtless", "bottom": (255, 64, 160), "bottom_style": "shorts",
     "shoe": (236, 236, 240), "acc": "partyhat", "acc_color": (0, 214, 226)},
    {"id": "bartender", "skin": (146, 90, 58), "hair": (36, 30, 44), "hair_style": "bun",
     "top": (236, 236, 244), "top_style": "vest", "vest": (30, 30, 36), "bottom": (30, 30, 38),
     "bottom_style": "pants", "shoe": (14, 14, 18)},
    {"id": "vip", "skin": (255, 214, 170), "hair": (232, 232, 240), "hair_style": "short",
     "top": (236, 200, 60), "top_style": "shirt", "bottom": (236, 236, 244), "bottom_style": "pants",
     "shoe": (236, 236, 240), "acc": "shades"},
]


def build_characters():
    specs = SPECIAL_SPECS + guest_specs(22)
    vw, vh = CELL * COLS, CELL * ROWS
    per_row = 8
    rows = (len(specs) + per_row - 1) // per_row
    atlas = Canvas(vw * per_row, vh * rows)
    manifest = {"cell": CELL, "cols": COLS, "rows": ROWS, "anims": ANIM_LAYOUT, "variants": {}}
    for i, spec in enumerate(specs):
        sheet = make_variant_sheet(spec)
        ox, oy = (i % per_row) * vw, (i // per_row) * vh
        atlas.paste(sheet, ox, oy)
        manifest["variants"][spec["id"]] = [ox, oy]
    manifest["guest_ids"] = [s["id"] for s in specs if s["id"].startswith("guest_")]
    atlas.img.save(os.path.join(SPR, "characters.png"))
    with open(os.path.join(SPR, "characters.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print("characters:", len(specs), "variants", atlas.img.size)


# =============================================================================
# TILE 16x16
# =============================================================================
T = 16


def noise_tile(base, rnd, amount=10, density=0.25):
    c = Canvas(T, T)
    c.rect(0, 0, T - 1, T - 1, base)
    for y in range(T):
        for x in range(T):
            if rnd.random() < density:
                f = 1 + rnd.uniform(-amount, amount) / 100
                c.set(x, y, shade(base, f))
    return c


def tile_wood(rnd, base=(92, 58, 44)):
    c = Canvas(T, T)
    plank_h = 4
    for py in range(0, T, plank_h):
        col = shade(base, rnd.uniform(0.92, 1.08))
        c.rect(0, py, T - 1, py + plank_h - 1, col)
        c.hline(0, T - 1, py + plank_h - 1, shade(base, 0.7))
        seam = rnd.randrange(2, T - 2)
        c.vline(seam, py, py + plank_h - 2, shade(base, 0.72))
        for _ in range(3):
            c.set(rnd.randrange(T), py + rnd.randrange(plank_h - 1), shade(col, 1.1))
    return c


def tile_checker(a, b, size=8):
    c = Canvas(T, T)
    for y in range(T):
        for x in range(T):
            c.set(x, y, a if ((x // size) + (y // size)) % 2 == 0 else b)
    return c


def tile_grid(base, line, step=8):
    c = Canvas(T, T)
    c.rect(0, 0, T - 1, T - 1, base)
    for i in range(0, T, step):
        c.hline(0, T - 1, i, line)
        c.vline(i, 0, T - 1, line)
    return c


def tile_carpet(base, pattern, rnd):
    c = noise_tile(base, rnd, 6, 0.3)
    for y in range(0, T, 4):
        for x in range((y // 4) % 2 * 2, T, 4):
            c.set(x, y, pattern)
    return c


def tile_rug_border(base, border):
    c = Canvas(T, T)
    c.rect(0, 0, T - 1, T - 1, base)
    return c


def tile_grass(rnd):
    c = noise_tile((34, 66, 44), rnd, 18, 0.5)
    for _ in range(10):
        x, y = rnd.randrange(T), rnd.randrange(1, T)
        c.set(x, y, (52, 96, 58))
        c.set(x, y - 1, (44, 84, 52))
    return c


def tile_road(rnd, line=False):
    c = noise_tile((40, 40, 50), rnd, 10, 0.35)
    if line:
        c.rect(2, 7, 9, 8, (210, 190, 80))
    return c


def tile_sidewalk(rnd):
    c = noise_tile((86, 86, 100), rnd, 8, 0.3)
    c.hline(0, T - 1, 0, (66, 66, 80))
    c.vline(0, 0, T - 1, (66, 66, 80))
    return c


def tile_wall_top():
    c = Canvas(T, T)
    c.rect(0, 0, T - 1, T - 1, (30, 26, 42))
    c.hline(0, T - 1, 0, (44, 40, 60))
    return c


def tile_wall_front(rnd):
    c = Canvas(T, T)
    c.rect(0, 0, T - 1, T - 1, (74, 62, 96))
    c.rect(0, 0, T - 1, 3, (30, 26, 42))
    c.hline(0, T - 1, 4, (100, 86, 128))
    c.rect(0, 13, T - 1, T - 1, (48, 40, 64))  # plint
    for _ in range(6):
        c.set(rnd.randrange(T), rnd.randrange(5, 13), (80, 68, 104))
    return c


def tile_fence(rnd, grass):
    c = Canvas(T, T)
    c.paste(grass, 0, 0)
    c.rect(0, 6, T - 1, 7, (120, 96, 70))
    c.rect(0, 11, T - 1, 12, (120, 96, 70))
    for x in (2, 8, 14):
        c.rect(x - 1, 3, x, 14, (150, 120, 86))
        c.set(x - 1, 3, (180, 150, 110))
    return c


def tile_dancefloor(rnd, variant):
    cols = [(255, 64, 160), (0, 214, 226), (160, 84, 255), (255, 216, 54), (40, 30, 60)]
    c = Canvas(T, T)
    for qy in range(2):
        for qx in range(2):
            col = cols[(qx + qy * 2 + variant) % len(cols)]
            if rnd.random() < 0.35:
                col = (40, 30, 60)
            c.rect(qx * 8, qy * 8, qx * 8 + 7, qy * 8 + 7, shade(col, 0.55))
            c.rect(qx * 8 + 1, qy * 8 + 1, qx * 8 + 6, qy * 8 + 6, shade(col, 0.75))
            c.hline(qx * 8 + 1, qx * 8 + 6, qy * 8 + 1, shade(col, 0.95))
    return c


def tile_water(rnd, frame=0):
    c = noise_tile((30, 90, 150), rnd, 8, 0.3)
    for i in range(4):
        y = (i * 4 + frame) % T
        x = rnd.randrange(T - 4)
        c.hline(x, x + 3, y, (90, 170, 220))
    return c


def tile_door(rnd, wood):
    c = Canvas(T, T)
    c.paste(wood, 0, 0)
    c.rect(0, 0, T - 1, 2, (60, 40, 30))
    return c


def build_tiles():
    rnd = random.Random(7)
    tiles = []   # list of (name, canvas)
    defs = {}    # char -> {variants:[idx], solid, occlude, room_floor}

    def add(name, canvas):
        tiles.append((name, canvas))
        return len(tiles) - 1

    def deftile(ch, name, variants, solid=False, occlude=False, floor=True):
        defs[ch] = {"name": name, "variants": variants, "solid": solid, "occlude": occlude,
                    "floor": floor}

    wood = [tile_wood(rnd) for _ in range(3)]
    deftile(".", "wood", [add("wood%d" % i, w) for i, w in enumerate(wood)])
    deftile(",", "kitchen", [add("kitchen", tile_checker((222, 210, 180), (150, 110, 80)))])
    deftile(":", "bath", [add("bath", tile_grid((70, 150, 150), (50, 110, 112), 4))])
    deftile("~", "rug", [add("rug%d" % i, tile_carpet((128, 28, 40), (170, 60, 60), rnd)) for i in range(2)])
    deftile("+", "bedroom", [add("bed%d" % i, tile_carpet((70, 50, 110), (90, 70, 140), rnd)) for i in range(2)])
    grass = [tile_grass(rnd) for _ in range(3)]
    deftile('"', "grass", [add("grass%d" % i, g) for i, g in enumerate(grass)])
    deftile("=", "road", [add("road%d" % i, tile_road(rnd)) for i in range(2)])
    deftile("-", "road_line", [add("road_line", tile_road(rnd, True))])
    deftile("_", "sidewalk", [add("sidewalk%d" % i, tile_sidewalk(rnd)) for i in range(2)])
    deftile("x", "dancefloor", [add("dance%d" % i, tile_dancefloor(rnd, i)) for i in range(4)])
    deftile("D", "door", [add("door", tile_door(rnd, wood[0]))])
    deftile("w", "water", [add("water%d" % i, tile_water(rnd, i)) for i in range(2)], solid=True, floor=False)
    deftile("#", "wall", [add("wall_top", tile_wall_top())], solid=True, occlude=True, floor=False)
    deftile("f", "fence", [add("fence", tile_fence(rnd, grass[0]))], solid=True, occlude=False, floor=False)
    deftile(" ", "void", [add("void", noise_tile((14, 12, 22), rnd, 10, 0.2))], solid=True, floor=False)
    wall_front = add("wall_front", tile_wall_front(rnd))

    per_row = 8
    rows = (len(tiles) + per_row - 1) // per_row
    atlas = Canvas(T * per_row, T * rows)
    for i, (_, cv) in enumerate(tiles):
        atlas.paste(cv, (i % per_row) * T, (i // per_row) * T)
    atlas.img.save(os.path.join(SPR, "tiles.png"))
    with open(os.path.join(SPR, "tiles.json"), "w") as f:
        json.dump({"size": T, "per_row": per_row, "count": len(tiles), "wall_front": wall_front,
                   "defs": defs}, f, indent=1)
    print("tiles:", len(tiles))


# =============================================================================
# PROPS
# =============================================================================
def prop(w, h):
    return Canvas(w, h)


def p_sofa(col=(70, 110, 70), horizontal=True):
    if horizontal:
        c = prop(32, 22)
        c.rect(1, 4, 30, 20, shade(col, 0.7))
        c.rect(1, 4, 30, 9, col)            # sandaran
        c.rect(1, 4, 3, 20, shade(col, 0.85))
        c.rect(28, 4, 30, 20, shade(col, 0.85))
        c.rect(4, 11, 15, 18, shade(col, 1.15))
        c.rect(16, 11, 27, 18, shade(col, 1.15))
        c.hline(4, 27, 11, shade(col, 1.3))
    else:
        c = prop(18, 34)
        c.rect(1, 2, 16, 32, shade(col, 0.7))
        c.rect(1, 2, 5, 32, col)
        c.rect(1, 2, 16, 4, shade(col, 0.85))
        c.rect(1, 30, 16, 32, shade(col, 0.85))
        c.rect(7, 6, 15, 17, shade(col, 1.15))
        c.rect(7, 18, 15, 29, shade(col, 1.15))
    c.outline()
    return c


def p_armchair(col=(170, 60, 60)):
    c = prop(16, 18)
    c.rect(1, 2, 14, 16, shade(col, 0.7))
    c.rect(1, 2, 14, 6, col)
    c.rect(4, 8, 11, 14, shade(col, 1.15))
    c.outline()
    return c


def p_table(w=32, h=16, col=(110, 76, 52)):
    c = prop(w, h + 4)
    c.rect(1, 1, w - 2, h - 2, col)
    c.hline(1, w - 2, 1, shade(col, 1.25))
    c.rect(1, h - 1, w - 2, h + 1, shade(col, 0.6))
    c.rect(2, h + 2, 3, h + 2, shade(col, 0.5))
    c.rect(w - 4, h + 2, w - 3, h + 2, shade(col, 0.5))
    c.outline()
    return c


def p_coffee_table():
    c = p_table(32, 14, (90, 70, 60))
    c.set(8, 5, (240, 240, 250))
    c.set(9, 5, (240, 240, 250))
    c.rect(20, 4, 23, 7, (60, 200, 120))
    c.set(14, 8, (220, 60, 80))
    return c


def p_tv():
    c = prop(32, 26)
    c.rect(2, 2, 29, 17, (20, 20, 26))
    c.rect(4, 4, 27, 15, (40, 120, 200))
    c.rect(4, 4, 15, 9, (80, 170, 240))
    c.rect(0, 18, 31, 24, (70, 50, 40))
    c.hline(0, 31, 18, (100, 76, 60))
    c.outline()
    return c


def p_bookshelf():
    c = prop(32, 30)
    c.rect(1, 1, 30, 28, (80, 54, 38))
    for sy in (3, 11, 19):
        x = 3
        rnd = random.Random(sy)
        while x < 28:
            bw = rnd.randint(1, 3)
            col = rnd.choice(TOPS)
            c.rect(x, sy, x + bw - 1, sy + 6, shade(col, 0.8))
            x += bw + rnd.randint(0, 1)
        c.hline(2, 29, sy + 7, (56, 36, 26))
    c.outline()
    return c


def p_plant():
    c = prop(16, 24)
    c.rect(5, 17, 10, 22, (170, 90, 60))
    c.hline(4, 11, 17, (200, 110, 70))
    for (x, y, r) in ((8, 10, 5), (5, 8, 3), (11, 7, 3), (8, 4, 3)):
        c.circle(x, y, r, (40, 130, 70))
    for (x, y) in ((6, 6), (9, 3), (10, 9), (5, 11)):
        c.set(x, y, (90, 190, 100))
    c.outline()
    return c


def p_bar_counter():
    c = prop(48, 26)
    c.rect(0, 8, 47, 24, (70, 40, 40))
    c.rect(0, 8, 47, 11, (120, 80, 60))
    c.hline(0, 47, 8, (160, 110, 80))
    rnd = random.Random(3)
    for x in range(3, 45, 4):
        col = rnd.choice([(60, 160, 80), (200, 120, 40), (180, 40, 60), (200, 200, 220)])
        c.rect(x, 2, x + 1, 8, col)
        c.set(x, 1, shade(col, 0.6))
    c.rect(0, 22, 47, 24, (40, 24, 24))
    c.outline()
    return c


def p_punch_bowl():
    c = prop(16, 20)
    c.rect(1, 8, 14, 18, (110, 76, 52))
    c.hline(1, 14, 8, (140, 100, 70))
    c.circle(8, 7, 5, (200, 220, 240))
    c.circle(8, 6, 4, (240, 60, 120))
    c.set(6, 5, (255, 140, 190))
    c.outline()
    return c


def p_punch_bowl_poison():
    c = p_punch_bowl()
    c.circle(8, 6, 3.5, (120, 220, 60))
    c.set(6, 4, (200, 255, 140))
    c.set(10, 3, (200, 255, 140))
    return c


def p_fridge():
    c = prop(16, 30)
    c.rect(1, 1, 14, 28, (210, 214, 224))
    c.vline(14, 1, 28, (160, 164, 178))
    c.hline(1, 14, 11, (150, 154, 168))
    c.vline(3, 4, 9, (120, 120, 130))
    c.vline(3, 14, 20, (120, 120, 130))
    c.outline()
    return c


def p_stove(active=False):
    c = prop(16, 20)
    c.rect(0, 2, 15, 18, (180, 184, 196))
    c.rect(1, 3, 14, 9, (60, 60, 70))
    for (x, y) in ((4, 5), (11, 5), (4, 8), (11, 8)):
        c.circle(x, y - 0.5, 1.5, (255, 120, 40) if active else (30, 30, 36))
    c.rect(2, 11, 13, 16, (120, 124, 136))
    c.hline(4, 11, 12, (60, 60, 70))
    c.outline()
    return c


def p_counter(sink=False):
    c = prop(16, 20)
    c.rect(0, 2, 15, 18, (150, 110, 80))
    c.rect(0, 2, 15, 5, (220, 220, 210))
    if sink:
        c.rect(3, 3, 12, 5, (140, 160, 180))
        c.set(7, 2, (200, 200, 210))
    c.vline(7, 7, 17, (110, 80, 60))
    c.outline()
    return c


def p_dining_table():
    c = prop(32, 28)
    # kursi
    for x in (6, 22):
        c.rect(x - 2, 0, x + 2, 4, (120, 80, 50))
        c.rect(x - 2, 21, x + 2, 26, (120, 80, 50))
    c.rect(1, 5, 30, 19, (150, 104, 70))
    c.hline(1, 30, 5, (180, 130, 90))
    c.rect(1, 18, 30, 20, (100, 70, 46))
    c.circle(10, 11, 2.5, (240, 240, 245))
    c.circle(22, 12, 2.5, (240, 240, 245))
    c.rect(15, 9, 17, 14, (220, 80, 60))
    c.outline()
    return c


def p_toilet():
    c = prop(16, 18)
    c.rect(4, 0, 11, 4, (236, 240, 246))
    c.circle(8, 10, 5, (236, 240, 246))
    c.circle(8, 10, 3, (150, 190, 210))
    c.outline()
    return c


def p_bathtub():
    c = prop(32, 18)
    c.rect(0, 1, 31, 16, (236, 240, 246))
    c.rect(3, 4, 28, 13, (120, 190, 220))
    c.rect(3, 4, 28, 5, (170, 220, 240))
    c.set(29, 2, (180, 180, 190))
    c.outline()
    return c


def p_bath_sink():
    c = prop(16, 18)
    c.rect(1, 2, 14, 14, (236, 240, 246))
    c.circle(8, 8, 4, (150, 190, 210))
    c.rect(7, 2, 8, 4, (170, 170, 180))
    c.rect(4, 0, 11, 1, (120, 200, 220))  # cermin
    c.outline()
    return c


def p_bed():
    c = prop(32, 34)
    c.rect(0, 0, 31, 4, (90, 60, 44))
    c.rect(1, 3, 30, 31, (230, 230, 236))
    c.rect(3, 4, 13, 9, (250, 250, 255))
    c.rect(18, 4, 28, 9, (250, 250, 255))
    c.rect(1, 12, 30, 31, (220, 60, 120))
    c.hline(1, 30, 12, (250, 120, 170))
    c.rect(0, 31, 31, 33, (70, 46, 34))
    c.outline()
    return c


def p_nightstand():
    c = prop(16, 20)
    c.rect(1, 6, 14, 18, (100, 70, 50))
    c.hline(1, 14, 6, (130, 94, 66))
    c.rect(5, 1, 10, 5, (250, 220, 120))
    c.rect(7, 5, 8, 6, (80, 60, 40))
    c.outline()
    return c


def p_wardrobe():
    c = prop(16, 30)
    c.rect(0, 1, 15, 28, (110, 70, 110))
    c.vline(7, 3, 27, (70, 40, 70))
    c.set(6, 15, (240, 210, 90))
    c.set(9, 15, (240, 210, 90))
    c.hline(0, 15, 1, (150, 100, 150))
    c.outline()
    return c


def p_closet(open_=False):
    c = prop(32, 30)
    c.rect(0, 1, 31, 28, (96, 70, 56))
    c.hline(0, 31, 1, (130, 96, 76))
    if open_:
        c.rect(2, 4, 29, 26, (20, 16, 20))
    else:
        c.vline(15, 3, 27, (60, 42, 32))
        c.vline(16, 3, 27, (60, 42, 32))
        c.set(13, 15, (240, 210, 90))
        c.set(18, 15, (240, 210, 90))
        for y in range(5, 26, 3):
            c.hline(3, 12, y, (84, 60, 48))
            c.hline(19, 28, y, (84, 60, 48))
    c.outline()
    return c


def p_dj_booth():
    c = prop(32, 22)
    c.rect(0, 6, 31, 20, (40, 36, 56))
    c.rect(0, 6, 31, 8, (70, 64, 96))
    c.circle(8, 4, 4, (30, 30, 34))
    c.circle(8, 4, 1.5, (255, 70, 170))
    c.circle(23, 4, 4, (30, 30, 34))
    c.circle(23, 4, 1.5, (0, 214, 226))
    c.rect(13, 1, 18, 6, (60, 60, 70))
    for x in range(14, 18):
        c.set(x, 3, (150, 236, 60))
    c.hline(2, 29, 14, (255, 64, 160))
    c.outline()
    return c


def p_speaker(broken=False):
    c = prop(16, 30)
    c.rect(1, 1, 14, 28, (34, 32, 40))
    c.hline(1, 14, 1, (60, 58, 70))
    c.circle(7.5, 8, 3, (70, 70, 80))
    c.circle(7.5, 8, 1.2, (20, 20, 24))
    c.circle(7.5, 19, 5, (70, 70, 80))
    c.circle(7.5, 19, 2, (20, 20, 24))
    if broken:
        c.rect(3, 24, 12, 26, (255, 200, 40))
        c.set(12, 4, (255, 60, 40))
        c.set(13, 5, (255, 200, 40))
    c.outline()
    return c


def p_phone_table():
    c = prop(16, 22)
    c.rect(2, 10, 13, 20, (110, 76, 52))
    c.hline(2, 13, 10, (140, 100, 70))
    c.rect(4, 5, 11, 10, (220, 40, 50))
    c.rect(3, 4, 12, 5, (180, 30, 40))
    c.set(7, 7, (250, 250, 250))
    c.outline()
    return c


def p_dumpster(open_=False):
    c = prop(32, 24)
    c.rect(1, 6, 30, 22, (40, 110, 70))
    c.hline(1, 30, 10, (30, 86, 56))
    c.rect(4, 13, 27, 19, (34, 96, 62))
    if open_:
        c.rect(1, 0, 30, 5, (30, 30, 34))
    else:
        c.rect(0, 3, 31, 6, (50, 140, 90))
    c.outline()
    return c


def p_tree():
    c = prop(40, 44)
    c.rect(17, 30, 22, 42, (90, 60, 40))
    for (x, y, r, col) in ((20, 18, 15, (30, 80, 50)), (12, 20, 9, (30, 80, 50)), (28, 20, 9, (30, 80, 50)),
                           (20, 12, 10, (40, 100, 60)), (15, 14, 6, (50, 120, 70)), (26, 22, 5, (40, 100, 60))):
        c.circle(x, y, r, col)
    rnd = random.Random(5)
    for _ in range(40):
        x, y = rnd.randrange(6, 34), rnd.randrange(4, 32)
        if c.get(x, y)[3]:
            c.set(x, y, (60, 140, 80))
    c.outline()
    return c


def p_bush():
    c = prop(16, 16)
    c.circle(8, 9, 6, (36, 96, 56))
    c.circle(5, 8, 3, (50, 120, 70))
    c.circle(11, 7, 3, (50, 120, 70))
    c.set(6, 6, (255, 110, 190))
    c.set(11, 10, (255, 216, 54))
    c.outline()
    return c


def p_lamp_post():
    c = prop(16, 36)
    c.rect(7, 8, 8, 34, (60, 60, 70))
    c.rect(4, 2, 11, 7, (40, 40, 50))
    c.rect(5, 4, 10, 7, (255, 236, 150))
    c.rect(5, 34, 10, 35, (40, 40, 50))
    c.outline()
    return c


def p_grill():
    c = prop(16, 20)
    c.circle(8, 7, 6, (40, 40, 46))
    c.hline(3, 13, 6, (90, 90, 100))
    c.hline(3, 13, 8, (90, 90, 100))
    c.vline(4, 12, 18, (60, 60, 66))
    c.vline(11, 12, 18, (60, 60, 66))
    c.outline()
    return c


def p_police_car():
    c = prop(56, 30)
    c.rect(2, 8, 53, 24, (236, 236, 244))
    c.rect(2, 16, 53, 24, (26, 34, 80))
    c.rect(16, 3, 40, 10, (236, 236, 244))
    c.rect(18, 4, 26, 9, (60, 120, 180))
    c.rect(30, 4, 38, 9, (60, 120, 180))
    c.rect(26, 0, 28, 2, (255, 40, 60))
    c.rect(29, 0, 31, 2, (40, 120, 255))
    for x in (9, 44):
        c.rect(x - 4, 22, x + 4, 28, (20, 20, 24))
        c.rect(x - 2, 24, x + 2, 26, (90, 90, 100))
    c.hline(4, 51, 12, (180, 180, 190))
    c.rect(0, 12, 1, 15, (255, 230, 120))
    c.rect(54, 12, 55, 15, (220, 40, 40))
    c.outline()
    return c


def p_police_car_flash():
    c = p_police_car()
    c.rect(26, 0, 28, 2, (60, 20, 30))
    c.rect(29, 0, 31, 2, (150, 220, 255))
    return c


def p_body_bag():
    c = prop(24, 12)
    c.rect(1, 2, 22, 9, (40, 40, 46))
    c.hline(2, 21, 5, (80, 80, 90))
    c.outline()
    return c


def p_puddle():
    c = prop(32, 16)
    for (x, y, r) in ((10, 8, 6), (20, 8, 6), (16, 6, 5)):
        c.circle(x, y, r, (70, 120, 170, 200))
    c.set(12, 6, (180, 220, 255, 220))
    return c


def p_window_light():
    c = prop(16, 16)
    return c


def build_props():
    items = {
        # name: (canvas, footprint_w, footprint_h, solid, occlude)
        "sofa_h": (p_sofa((60, 110, 70)), 2, 1, False, False),
        "sofa_h_red": (p_sofa((160, 50, 60)), 2, 1, False, False),
        "sofa_v": (p_sofa((150, 120, 70), False), 1, 2, False, False),
        "armchair": (p_armchair(), 1, 1, False, False),
        "coffee_table": (p_coffee_table(), 2, 1, True, False),
        "tv": (p_tv(), 2, 1, True, False),
        "bookshelf": (p_bookshelf(), 2, 1, True, True),
        "plant": (p_plant(), 1, 1, True, False),
        "bar_counter": (p_bar_counter(), 3, 1, True, False),
        "punch_bowl": (p_punch_bowl(), 1, 1, True, False),
        "punch_bowl_poison": (p_punch_bowl_poison(), 1, 1, True, False),
        "fridge": (p_fridge(), 1, 1, True, True),
        "stove": (p_stove(False), 1, 1, True, False),
        "stove_on": (p_stove(True), 1, 1, True, False),
        "counter": (p_counter(False), 1, 1, True, False),
        "sink": (p_counter(True), 1, 1, True, False),
        "dining_table": (p_dining_table(), 2, 1, True, False),
        "toilet": (p_toilet(), 1, 1, True, False),
        "bathtub": (p_bathtub(), 2, 1, True, False),
        "bath_sink": (p_bath_sink(), 1, 1, True, False),
        "bed": (p_bed(), 2, 2, False, False),
        "nightstand": (p_nightstand(), 1, 1, True, False),
        "wardrobe": (p_wardrobe(), 1, 1, True, True),
        "closet": (p_closet(False), 2, 1, True, True),
        "closet_open": (p_closet(True), 2, 1, True, True),
        "dj_booth": (p_dj_booth(), 2, 1, True, False),
        "speaker": (p_speaker(False), 1, 1, True, True),
        "speaker_broken": (p_speaker(True), 1, 1, True, True),
        "phone": (p_phone_table(), 1, 1, True, False),
        "dumpster": (p_dumpster(False), 2, 1, True, False),
        "dumpster_open": (p_dumpster(True), 2, 1, True, False),
        "tree": (p_tree(), 2, 1, True, True),
        "bush": (p_bush(), 1, 1, True, False),
        "lamp_post": (p_lamp_post(), 1, 1, True, False),
        "grill": (p_grill(), 1, 1, True, False),
        "police_car": (p_police_car(), 0, 0, False, False),
        "police_car_flash": (p_police_car_flash(), 0, 0, False, False),
        "body_bag": (p_body_bag(), 0, 0, False, False),
        "puddle": (p_puddle(), 0, 0, False, False),
    }
    # shelf packing sederhana
    W = 256
    x = y = shelf_h = 0
    placed = {}
    for name, (cv, fw, fh, solid, occ) in items.items():
        w, h = cv.w, cv.h
        if x + w > W:
            x = 0
            y += shelf_h + 1
            shelf_h = 0
        placed[name] = (x, y)
        x += w + 1
        shelf_h = max(shelf_h, h)
    H = y + shelf_h + 1
    atlas = Canvas(W, H)
    manifest = {}
    for name, (cv, fw, fh, solid, occ) in items.items():
        px, py = placed[name]
        atlas.paste(cv, px, py)
        manifest[name] = {"rect": [px, py, cv.w, cv.h], "fw": fw, "fh": fh, "solid": solid, "occlude": occ}
    atlas.img.save(os.path.join(SPR, "props.png"))
    with open(os.path.join(SPR, "props.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print("props:", len(items), atlas.img.size)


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

    # bayangan karakter
    c = Canvas(12, 5)
    for yy in range(5):
        for xx in range(12):
            if ((xx - 5.5) / 6) ** 2 + ((yy - 2) / 2.5) ** 2 <= 1:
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

    # glow radial putih (dipakai dengan blend add + modulate warna)
    g = Image.new("RGBA", (64, 64))
    gp = g.load()
    for yy in range(64):
        for xx in range(64):
            d = math.hypot(xx - 31.5, yy - 31.5) / 32
            a = max(0.0, 1 - d) ** 2
            gp[xx, yy] = (255, 255, 255, int(a * 255))
    g.save(os.path.join(SPR, "glow.png"))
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

    items["joy_base"] = ring(64, 31, 3, (255, 255, 255, 120), (255, 255, 255, 28))
    items["joy_knob"] = ring(28, 13.5, 3, (255, 255, 255, 220), (255, 64, 160, 150))
    items["btn"] = ring(44, 21.5, 2, (255, 255, 255, 170), (20, 16, 34, 150))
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
    """Ikon aplikasi 192x192: wajah topeng pemain di latar neon."""
    spec = SPECIAL_SPECS[0]
    frame = make_frame(spec, "down", 0, "walk").img.crop((6, 0, 18, 12))
    bg = Image.new("RGBA", (192, 192), (24, 16, 40, 255))
    px = bg.load()
    for y in range(192):
        for x in range(192):
            d = math.hypot(x - 96, y - 96) / 96
            if d < 1:
                k = max(0, 1 - d) ** 1.5
                px[x, y] = (int(24 + 200 * k), int(16 + 30 * k), int(40 + 110 * k), 255)
    face = frame.resize((12 * 14, 12 * 14), Image.NEAREST)
    bg.alpha_composite(face, (12, 20))
    bg.save(os.path.join(SPR, "icon.png"))


if __name__ == "__main__":
    build_icon()
    build_characters()
    build_tiles()
    build_props()
    build_fx()
    build_ui()
    build_font()
