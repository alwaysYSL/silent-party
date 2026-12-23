#!/usr/bin/env python3
"""
SILENT PARTY - generator semua karakter (gaya v2 yang sudah disetujui).

Proporsi mengikuti versi yang disetujui (tools/chars_v2.py): figur 25 px, kepala 4x5,
badan 5 px termasuk lengan (rasio tinggi:lebar 5:1), kaki 1 px bercelah 2 px, sepatu 2x2.
Tanpa outline, tanpa wajah; lengan belakang dipisah garis gelap; tangan menjorok di pinggul.
Hanya ada 2 arah: setengah menghadap (3/4, wajah ke kanan; untuk ke kiri di-flip) dan
belakang. Tidak ada sprite samping penuh.

Output: assets/sprites/characters.png + characters.json (sel 32x32).
Menambah NPC = menambah spec di SPECIALS atau mengubah guest_specs().
"""
import json
import math
import os
import random

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")
DOCS = os.path.join(ROOT, "docs", "art")
CELL = 32
X0 = 11            # kolom kiri template 9 kolom (x 11..19)
COLS, ROWS = 4, 6

ANIM_LAYOUT = {
    "walk_down": [0, 0, 4], "walk_side": [0, 0, 4], "walk_up": [1, 0, 4], "dance": [2, 0, 4],
    "drink": [3, 0, 2], "panic": [3, 2, 2], "dead": [4, 0, 1], "sit": [4, 1, 1],
    "stab": [5, 0, 3],
}


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


def palette(s):
    top = s["top"]
    return {
        "H": s["hair"], "h": shade(s["hair"], 1.25), "S": s["skin"], "s": shade(s["skin"], 0.85),
        "L": shade(s["skin"], 1.08), "M": s.get("face", s["skin"]), "m": shade(s.get("face", s["skin"]), 0.85),
        "T": top, "t": shade(top, 0.86), "D": shade(top, 0.25), "V": s.get("vest", (30, 28, 34)),
        "R": s.get("belt", shade(s["pants"], 0.6)), "P": s["pants"], "p": shade(s["pants"], 0.86),
        "F": s["shoes"], "f": shade(s["shoes"], 1.3), "A": s.get("acc", (40, 40, 46)),
        "a": shade(s.get("acc", (40, 40, 46)), 1.4), "Y": (240, 200, 70), "W": (238, 238, 242),
        "K": (210, 214, 228), "k": (130, 134, 150), "C": s.get("acc", (34, 40, 80)),
        "c": shade(s.get("acc", (34, 40, 80)), 0.7), "G": s.get("logo", top),
    }


# ----------------------------------------------------------------------------- kepala
# Proporsi = versi yang disetujui (tools/chars_v2.py): kepala 4x5 px di x 14..17, y 4..8,
# rambut di sisi belakang, kulit wajah di sisi depan, tanpa leher terpisah (kerah V menyambung).
HEADS = {
    "short": {"down": ["....hH...", "...HHHH..", "...HHHH..", "...HHSS..", "...HSSs.."],
              "up": ["....hH...", "...HHHH..", "...HHHH..", "...HHHH..", "....HH..."]},
    "buzz": {"down": ["....HH...", "...HHHH..", "...HHSS..", "...HSSS..", "...SSSs.."],
             "up": ["....HH...", "...HHHH..", "...HHHH..", "...HHHH..", "....SS..."]},
    "bald": {"down": ["....LS...", "...LSSS..", "...SSSS..", "...SSSS..", "...SSSs.."],
             "up": ["....LS...", "...LSSS..", "...SSSS..", "...SSSS..", "....SS..."]},
    "long": {"down": ["....hHH..", "...HHHHH.", "...HHHHH.", "...HHSSH.", "...HSSsH.", "...HH..H.", "...HH....",
                      "...H....."],
             "up": ["....hHH..", "...HHHHH.", "...HHHHH.", "...HHHHH.", "...HHHHH.", "...HHHHH.", "...HHHH..",
                    "....HH..."]},
    "bob": {"down": ["....hHH..", "...HHHHH.", "...HHHHH.", "...HHSSH.", "...HSSsH."],
            "up": ["....hHH..", "...HHHHH.", "...HHHHH.", "...HHHHH.", "...HHHHH."]},
    "bun": {"y": 2, "down": ["...HH....", "...hH....", "....hH...", "...HHHH..", "...HHHH..", "...HHSS..",
                             "...HSSs.."],
            "up": ["....HH...", "....hH...", "....hH...", "...HHHH..", "...HHHH..", "...HHHH..", "....HH..."]},
    "ponytail": {"down": ["....hH...", "...HHHH..", "..HHHHH..", "..HHHSS..", "..H.HSs.."],
                 "up": ["....hH...", "...HHHH..", "...HHHH..", "...HHHH..", "....HH...", "....H....", "....H...."]},
    "afro": {"y": 3, "down": ["...HHH...", "..HHHHH..", "..HHHhHH.", "..HHHHHH.", "..HHHSS..", "...HSSs.."],
             "up": ["...HHH...", "..HHHHH..", "..HHHhHH.", "..HHHHHH.", "..HHHHHH.", "...HHHH.."]},
    "hood": {"down": ["....TT...", "...TTTT..", "..TTTTT..", "..TTTMM..", "..TTMMm.."],
             "up": ["....TT...", "...TTTT..", "..TTTTT..", "..TTTTT..", "...TTTT.."]},
    "cap": {"down": ["....CC...", "...CCCCc.", "...HHSS..", "...HSSS..", "...HSSs.."],
            "up": ["....CC...", "...CCCC..", "...HHHH..", "...HHHH..", "....HH..."]},
    "headphones": {"down": ["....AA...", "...AHHA..", "...AHSA..", "...HHSS..", "...HSSs.."],
                   "up": ["....AA...", "...AHHA..", "...AHHA..", "...HHHH..", "....HH..."]},
    "partyhat": {"y": 1, "down": ["....a....", "....A....", "...AaA...", "....hH...", "...HHHH..", "...HHHH..",
                                  "...HHSS..", "...HSSs.."],
                 "up": ["....a....", "....A....", "...AaA...", "....hH...", "...HHHH..", "...HHHH..",
                        "...HHHH..", "....HH..."]},
}


def torso_rows(spec, view):
    """Badan 9 kolom x 13 baris (y 9..21): bahu+kerah 2, baju 5, sabuk 1, pinggul 4, selangkangan 1.
    Badan inti x 14..16 (lengan x 13 & x 17 digambar terpisah)."""
    style = spec.get("top_style", "v")
    bottom = spec.get("bottom", "pants")
    rows = [list("...TTTT.."), list("...TTT...")] + [list("...TTT...") for _ in range(5)] + \
        [list("...RRR...")] + [list("...PPPP..") for _ in range(4)] + [list("...Pp.P..")]
    if view == "up":
        rows[12] = list("...P.pP..")
    if style == "shirtless":
        for y in range(7):
            for x in range(3, 7):
                if rows[y][x] == "T":
                    rows[y][x] = "S"
            rows[y][5] = "s" if y > 1 else rows[y][5]
    if not spec.get("belt_on", True):
        rows[7] = list("...PPP...") if style != "dress" else list("...TTT...")
    if view == "down":
        if style in ("v", "dress"):
            rows[0][5] = rows[1][5] = "S"
        elif style == "crew":
            rows[0][5] = "S"
        elif style == "tank":
            rows[0][5] = rows[1][5] = "S"
            rows[0][6] = "S"
        elif style == "vest":
            rows[0][5] = "W"
            rows[1][5] = "R"
            for y in range(1, 7):
                rows[y][3] = "V"
        elif style == "uniform":
            rows[0][5] = "S"
            rows[2][4] = "Y"
        elif style == "hoodie":
            rows[1][5] = "W"
            rows[4][3] = rows[4][4] = rows[4][5] = "t"
        if spec.get("logo") and style in ("crew", "v", "tank"):
            rows[3][4] = rows[3][5] = "G"
    # rok / gaun: pinggul melebar 1 px dan menutup paha; kaki di bawahnya kulit
    if style == "dress" or bottom == "skirt":
        c = "T" if style == "dress" else "P"
        sh = "t" if c == "T" else "p"
        if style == "dress":
            rows[7] = list("...TTT...")
        rows[8] = list("...%s%s%s%s.." % (c, c, c, c))
        rows[9] = list("..%s%s%s%s%s.." % (c, c, c, c, c))
        rows[10] = list("..%s%s%s%s%s.." % (c, c, c, c, sh))
        rows[11] = list("..%s%s%s%s%s.." % (sh, sh, sh, sh, sh))
        rows[12] = list(".........")
    return ["".join(r) for r in rows]


# ----------------------------------------------------------------------------- primitif
def stamp(img, rows, x0, y0, pal):
    px = img.load()
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != "." and 0 <= x0 + i < img.width and 0 <= y0 + j < img.height:
                px[x0 + i, y0 + j] = pal[ch] + (255,)


def put(img, x, y, c):
    x, y = int(math.floor(x)), int(math.floor(y))
    if 0 <= x < img.width and 0 <= y < img.height:
        img.load()[x, y] = tuple(c[:3]) + (255,)


def seg(img, a, b, fn):
    (x0, y0), (x1, y1) = a, b
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    for i in range(steps + 1):
        t = i / steps
        fn(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)


def leg(img, hip, knee, ankle, pal, spec):
    """Kaki 1 px + sepatu 2x2 (mengarah ke kanan)."""
    bottom = spec.get("bottom", "pants")
    if spec.get("top_style") == "dress":
        bottom = "skirt"
    thigh = pal["P"] if bottom in ("pants", "shorts") else pal["S"]
    shin = pal["P"] if bottom == "pants" else pal["S"]
    seg(img, hip, knee, lambda x, y: put(img, x, y, thigh))
    seg(img, knee, ankle, lambda x, y: put(img, x, y, shin))
    ax, ay = int(math.floor(ankle[0])), int(math.floor(ankle[1]))
    put(img, ax, ay + 1, pal["F"])
    put(img, ax + 1, ay + 1, pal["f"])
    put(img, ax, ay + 2, pal["F"])
    put(img, ax + 1, ay + 2, pal["F"])


def arm(img, pts, hand, pal, spec, dark=False):
    sleeve = spec.get("sleeve", "long")
    tc = pal["t2"] if dark else pal["T"]
    sc = pal["S"]
    sh, el, wr = pts
    if sleeve == "none":
        seg(img, sh, el, lambda x, y: put(img, x, y, sc))
    elif sleeve == "short":
        mid = (sh[0] + (el[0] - sh[0]) * 0.5, sh[1] + (el[1] - sh[1]) * 0.5)
        seg(img, sh, mid, lambda x, y: put(img, x, y, tc))
        seg(img, mid, el, lambda x, y: put(img, x, y, sc))
    else:
        seg(img, sh, el, lambda x, y: put(img, x, y, tc))
    seg(img, el, wr, lambda x, y: put(img, x, y, tc if sleeve == "long" else sc))
    for (x, y) in hand:
        put(img, x, y, sc)


# ----------------------------------------------------------------------------- pose (sama dengan versi disetujui)
def pose(frame, act):
    p = {"bob": 0, "sway": 0, "sepL": True,
         "hipL": (14, 21), "hipR": (17, 21), "kneeL": (14, 23.5), "kneeR": (17, 23.5),
         "ankL": (14, 26), "ankR": (17, 26),
         "armL": [(13, 10), (13, 13), (13, 16)], "handL": [(13, 17), (13, 18), (12, 18)],
         "armR": [(17, 10), (17, 13), (17, 16)], "handR": [(18, 16), (18, 17)]}
    if act == "walk":
        if frame == 1:
            p.update(kneeR=(17, 23), ankR=(17, 25),
                     armR=[(17, 10), (17, 13), (17, 15)], handR=[(18, 15), (18, 16)])
        elif frame == 3:
            p.update(kneeL=(14, 23), ankL=(14, 25),
                     armL=[(13, 10), (13, 13), (13, 15)], handL=[(13, 16), (12, 17)])
    elif act == "dance":
        sw = [0, 1, 0, -1][frame]
        b = [0, 1, 0, 1][frame]
        p.update(bob=b, sway=sw, hipL=(14 + sw, 21 + b), hipR=(17 + sw, 21 + b),
                 kneeL=(14 + sw * 0.5, 23.5 + b * 0.5), kneeR=(17 + sw * 0.5, 23.5 + b * 0.5), sepL=False)
        up_l = [(13 + sw, 10 + b), (12 + sw, 8 + b), (12 + sw, 4 + b)], [(12 + sw, 3 + b)]
        up_r = [(17 + sw, 10 + b), (18 + sw, 8 + b), (18 + sw, 4 + b)], [(18 + sw, 3 + b)]
        dn_l = [(13 + sw, 10 + b), (12 + sw, 13 + b), (12 + sw, 15 + b)], [(11 + sw, 16 + b)]
        dn_r = [(17 + sw, 10 + b), (18 + sw, 13 + b), (18 + sw, 15 + b)], [(19 + sw, 16 + b)]
        L, R = {0: (up_l, up_r), 1: (up_l, dn_r), 2: (up_l, up_r), 3: (dn_l, up_r)}[frame]
        (p["armL"], p["handL"]), (p["armR"], p["handR"]) = L, R
    elif act == "panic":
        o = frame
        p.update(armL=[(13, 10), (12, 8 + o), (12, 4 + o)], handL=[(12, 3 + o)],
                 armR=[(17, 10), (18, 9 - o), (18, 5 - o)], handR=[(18, 4 - o)], sepL=False)
    elif act == "drink":
        if frame == 0:
            p.update(armR=[(17, 10), (18, 13), (18, 15)], handR=[(17, 15)])
        else:
            p.update(armR=[(17, 10), (18, 12), (18, 10)], handR=[(18, 9)])
    elif act == "stab":
        # f0 ancang-ancang: pisau diangkat ke atas belakang kepala, badan condong ke belakang
        # f1 tusukan: badan condong ke depan, lengan lurus ke depan-bawah, kaki depan melangkah
        # f2 tarik: lengan sedikit kembali, ujung pisau berdarah
        if frame == 0:
            p.update(sway=-1, hipL=(13, 21), hipR=(16, 21), kneeL=(13, 23.5), kneeR=(16, 23.5),
                     ankL=(13, 26), ankR=(16, 26),
                     armL=[(12, 10), (12, 13), (13, 15)], handL=[(14, 16)],
                     armR=[(16, 10), (17, 8), (17, 6)], handR=[(17, 5)],
                     knife=[(17, 4, "h"), (17, 3, "K"), (17, 2, "W"), (17, 1, "k")], sepL=False)
        elif frame == 1:
            p.update(sway=1, hipL=(15, 21), hipR=(18, 21), kneeL=(14.5, 23.5), kneeR=(19, 23.5),
                     ankL=(13.5, 26), ankR=(20, 26),
                     armL=[(14, 10), (13, 13), (12, 15)], handL=[(12, 16)],
                     armR=[(18, 10), (20, 11), (22, 12)], handR=[(23, 12)],
                     knife=[(24, 12, "h"), (25, 12, "K"), (26, 12, "W"), (27, 12, "K"), (28, 12, "k")], sepL=False)
        else:
            p.update(sway=1, hipL=(15, 21), hipR=(18, 21), kneeL=(14.5, 23.5), kneeR=(18.5, 23.5),
                     ankL=(14, 26), ankR=(19, 26),
                     armL=[(14, 10), (13, 13), (13, 15)], handL=[(13, 16)],
                     armR=[(18, 10), (20, 12), (21, 14)], handR=[(21, 15)],
                     knife=[(22, 15, "h"), (23, 16, "K"), (24, 17, "B"), (25, 18, "B")], sepL=False)
    elif act == "sit":
        p.update(bob=3, hipL=(14, 24), hipR=(17, 24), kneeL=(14, 25), kneeR=(17, 25),
                 ankL=(14, 26), ankR=(17, 26),
                 armL=[(13, 13), (13, 16), (13, 19)], handL=[(14, 20)],
                 armR=[(17, 13), (17, 16), (17, 19)], handR=[(16, 20)], sepL=False)
    return p


def render(spec, frame=0, view="down", act="walk"):
    pal = palette(spec)
    pal["t2"] = shade(pal["T"], 0.86)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    p = pose(frame, act)
    b, sw = p["bob"], p["sway"]
    leg(img, p["hipL"], p["kneeL"], p["ankL"], pal, spec)
    leg(img, p["hipR"], p["kneeR"], p["ankR"], pal, spec)
    stamp(img, torso_rows(spec, view), X0 + sw, 9 + b, pal)
    hd = HEADS[spec.get("hair_style", "short")]
    if p["sepL"]:   # garis gelap di bawah lengan belakang (pemisah lengan-badan)
        for y in range(13, 17):
            put(img, 14 + sw, y + b, pal["D"])
    arm(img, p["armL"], p["handL"], pal, spec, dark=True)
    arm(img, p["armR"], p["handR"], pal, spec)
    stamp(img, hd[view], X0 + sw, hd.get("y", 4) + b, pal)
    if act == "drink":
        hx, hy = p["handR"][0]
        put(img, hx - 1, hy, pal["W"])
        put(img, hx - 1, hy + 1, pal["K"])
    for (x, y, k) in p.get("knife", []):
        put(img, x, y, {"h": (58, 38, 30), "B": (190, 20, 34)}.get(k) or pal[k])
    return img


def render_dead(spec):
    rot = render(spec, 0, "down", "walk").rotate(90, expand=False)
    out = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    out.alpha_composite(rot, (0, 11))
    return out


def build_sheet(spec):
    sheet = Image.new("RGBA", (CELL * COLS, CELL * ROWS), (0, 0, 0, 0))
    for f in range(4):
        sheet.alpha_composite(render(spec, f, "down", "walk"), (f * CELL, 0))
        sheet.alpha_composite(render(spec, f, "up", "walk"), (f * CELL, CELL))
        sheet.alpha_composite(render(spec, f, "down", "dance"), (f * CELL, CELL * 2))
    for f in range(2):
        sheet.alpha_composite(render(spec, f, "down", "drink"), (f * CELL, CELL * 3))
        sheet.alpha_composite(render(spec, f, "down", "panic"), ((2 + f) * CELL, CELL * 3))
    sheet.alpha_composite(render_dead(spec), (0, CELL * 4))
    sheet.alpha_composite(render(spec, 0, "down", "sit"), (CELL, CELL * 4))
    for f in range(3):
        sheet.alpha_composite(render(spec, f, "down", "stab"), (f * CELL, CELL * 5))
    return sheet


# ----------------------------------------------------------------------------- data karakter
SKINS = [(240, 196, 160), (228, 166, 122), (204, 140, 98), (168, 108, 70), (124, 80, 52), (92, 60, 42)]
HAIR_COLORS = [(34, 26, 24), (64, 40, 28), (112, 66, 36), (150, 42, 14), (214, 170, 90), (236, 220, 170),
               (40, 36, 44), (196, 90, 150)]
TOPS = [(126, 226, 230), (226, 96, 84), (232, 196, 80), (170, 130, 220), (236, 236, 240), (44, 44, 52),
        (200, 44, 60), (110, 150, 80), (52, 70, 140), (240, 130, 170), (60, 170, 150), (250, 160, 70)]
PANTS = [(232, 168, 92), (64, 84, 140), (40, 40, 48), (120, 120, 132), (226, 222, 210), (84, 96, 60),
         (110, 70, 50)]
SHOES = [(28, 66, 170), (36, 30, 30), (236, 236, 240), (150, 40, 40), (110, 70, 40), (40, 40, 48)]
BELTS = [(214, 62, 44), (60, 40, 30), (30, 30, 34), (200, 160, 60)]

SPECIALS = [
    {"id": "player", "skin": (232, 228, 236), "face": (238, 238, 244), "hair": (30, 28, 38), "hair_style": "hood",
     "top": (38, 36, 50), "top_style": "hoodie", "sleeve": "long", "pants": (30, 30, 38), "shoes": (18, 18, 22),
     "belt_on": False},
    {"id": "player_disguise_1", "skin": (228, 166, 122), "hair": (34, 26, 24), "hair_style": "buzz",
     "top": (250, 160, 70), "top_style": "crew", "sleeve": "short", "pants": (64, 84, 140), "shoes": (36, 30, 30),
     "belt": (60, 40, 30)},
    {"id": "player_disguise_2", "skin": (228, 166, 122), "hair": (112, 66, 36), "hair_style": "short",
     "top": (60, 170, 150), "top_style": "tank", "sleeve": "none", "pants": (40, 40, 48), "bottom": "shorts",
     "shoes": (236, 236, 240)},
    {"id": "player_disguise_3", "skin": (228, 166, 122), "hair": (214, 170, 90), "hair_style": "cap",
     "acc": (200, 44, 60), "top": (110, 150, 80), "top_style": "v", "sleeve": "long", "pants": (232, 168, 92),
     "shoes": (110, 70, 40)},
    {"id": "bouncer", "skin": (92, 60, 42), "hair": (20, 18, 18), "hair_style": "bald", "top": (28, 28, 34),
     "top_style": "crew", "sleeve": "short", "pants": (36, 36, 44), "shoes": (16, 16, 18), "belt": (16, 16, 18),
     "logo": (220, 220, 225)},
    {"id": "police", "skin": (228, 166, 122), "hair": (60, 40, 30), "hair_style": "cap", "acc": (28, 36, 80),
     "top": (64, 98, 186), "top_style": "uniform", "sleeve": "long", "pants": (28, 34, 70), "shoes": (16, 16, 18),
     "belt": (20, 20, 22)},
    {"id": "dj", "skin": (168, 108, 70), "hair": (34, 26, 24), "hair_style": "headphones", "acc": (240, 70, 160),
     "top": (170, 130, 220), "top_style": "crew", "sleeve": "short", "pants": (40, 40, 48), "shoes": (236, 236, 240),
     "logo": (90, 230, 240)},
    {"id": "party_animal", "skin": (240, 196, 160), "hair": (150, 42, 14), "hair_style": "partyhat",
     "acc": (90, 220, 230), "top": (240, 196, 160), "top_style": "shirtless", "sleeve": "none",
     "pants": (240, 100, 160), "bottom": "shorts", "shoes": (236, 236, 240), "belt_on": False},
    {"id": "bartender", "skin": (124, 80, 52), "hair": (34, 26, 24), "hair_style": "bun", "top": (238, 238, 242),
     "top_style": "vest", "vest": (32, 30, 36), "sleeve": "long", "pants": (32, 30, 36), "shoes": (16, 16, 18),
     "belt": (32, 30, 36)},
    {"id": "vip", "skin": (240, 196, 160), "hair": (236, 220, 170), "hair_style": "short", "top": (236, 232, 220),
     "top_style": "v", "sleeve": "long", "pants": (236, 232, 220), "shoes": (110, 70, 40), "belt": (200, 160, 60)},
]


def guest_specs(n=22, seed=2024):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        female = i % 2 == 1
        spec = {"id": "guest_%02d" % i, "skin": rnd.choice(SKINS), "hair": rnd.choice(HAIR_COLORS[:6] if rnd.random() < 0.85 else HAIR_COLORS),
                "top": rnd.choice(TOPS), "pants": rnd.choice(PANTS), "shoes": rnd.choice(SHOES),
                "belt": rnd.choice(BELTS)}
        if female:
            spec["hair_style"] = rnd.choice(["long", "long", "bob", "bun", "ponytail", "afro"])
            look = rnd.choice(["dress", "dress", "skirt", "pants"])
            if look == "dress":
                spec.update(top_style="dress", sleeve="none", bottom="skirt", belt_on=False)
            elif look == "skirt":
                spec.update(top_style=rnd.choice(["tank", "crew"]), bottom="skirt")
                spec["sleeve"] = "none" if spec["top_style"] == "tank" else "short"
            else:
                spec.update(top_style=rnd.choice(["v", "tank", "crew"]), bottom="pants")
                spec["sleeve"] = {"v": "long", "tank": "none", "crew": "short"}[spec["top_style"]]
        else:
            spec["hair_style"] = rnd.choice(["short", "short", "buzz", "bald", "afro", "ponytail"])
            spec["top_style"] = rnd.choice(["v", "crew", "crew", "tank"])
            spec["sleeve"] = {"v": "long", "tank": "none", "crew": "short"}[spec["top_style"]]
            spec["bottom"] = rnd.choice(["pants", "pants", "pants", "shorts"])
            if rnd.random() < 0.3:
                spec["logo"] = rnd.choice(TOPS)
        if spec["top"] == spec["pants"]:
            spec["pants"] = PANTS[(PANTS.index(spec["pants"]) + 1) % len(PANTS)]
        out.append(spec)
    return out


def build_all():
    specs = SPECIALS + guest_specs()
    vw, vh = CELL * COLS, CELL * ROWS
    per_row = 8
    rows = (len(specs) + per_row - 1) // per_row
    atlas = Image.new("RGBA", (vw * per_row, vh * rows), (0, 0, 0, 0))
    manifest = {"cell": CELL, "cols": COLS, "rows": ROWS, "anims": ANIM_LAYOUT, "variants": {}}
    for i, spec in enumerate(specs):
        ox, oy = (i % per_row) * vw, (i // per_row) * vh
        atlas.alpha_composite(build_sheet(spec), (ox, oy))
        manifest["variants"][spec["id"]] = [ox, oy]
    manifest["guest_ids"] = [s["id"] for s in specs if s["id"].startswith("guest_")]
    atlas.save(os.path.join(SPR, "characters.png"))
    with open(os.path.join(SPR, "characters.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    # lembar pratinjau semua karakter (frame diam) untuk review
    os.makedirs(DOCS, exist_ok=True)
    z = 4
    lineup = Image.new("RGBA", (len(specs) * 18 * z // 2 + 40, 2 * 32 * z), (40, 30, 34, 255))
    for i, spec in enumerate(specs):
        fr = render(spec, 0, "down", "walk").crop((8, 0, 24, 32))
        col, row = i % (len(specs) // 2 + 1), i // (len(specs) // 2 + 1)
        lineup.alpha_composite(fr.resize((16 * z, 32 * z), Image.NEAREST), (10 + col * 18 * z, row * 32 * z))
    lineup.save(os.path.join(DOCS, "characters_lineup.png"))
    print("characters:", len(specs), atlas.size)


if __name__ == "__main__":
    build_all()
