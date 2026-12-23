#!/usr/bin/env python3
"""
SILENT PARTY - generator semua karakter (gaya v2 yang sudah disetujui).

Ciri: tanpa outline, tanpa wajah, kepala 1/5 tinggi, leher terlihat, lengan 1 px dengan
bayangan pemisah, sabuk kontras, kaki terpisah, sepatu kiri-kanan terpisah.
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
COLS, ROWS = 4, 5

ANIM_LAYOUT = {
    "walk_down": [0, 0, 4], "walk_side": [0, 0, 4], "walk_up": [1, 0, 4], "dance": [2, 0, 4],
    "drink": [3, 0, 2], "panic": [3, 2, 2], "dead": [4, 0, 1], "sit": [4, 1, 1],
    "stab_down": [4, 2, 1], "stab_side": [4, 2, 1],
}


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


def palette(s):
    top = s["top"]
    return {
        "H": s["hair"], "h": shade(s["hair"], 1.25), "S": s["skin"], "s": shade(s["skin"], 0.85),
        "L": shade(s["skin"], 1.08), "M": s.get("face", s["skin"]), "m": shade(s.get("face", s["skin"]), 0.85),
        "T": top, "t": shade(top, 0.62), "D": shade(top, 0.32), "V": s.get("vest", (30, 28, 34)),
        "R": s.get("belt", shade(s["pants"], 0.6)), "P": s["pants"], "p": shade(s["pants"], 0.86),
        "F": s["shoes"], "f": shade(s["shoes"], 1.3), "A": s.get("acc", (40, 40, 46)),
        "a": shade(s.get("acc", (40, 40, 46)), 1.4), "Y": (240, 200, 70), "W": (238, 238, 242),
        "K": (210, 214, 228), "k": (130, 134, 150), "C": s.get("acc", (34, 40, 80)),
        "c": shade(s.get("acc", (34, 40, 80)), 0.7), "G": s.get("logo", top),
    }


# ----------------------------------------------------------------------------- kepala (mulai y=4 kecuali diset)
HEADS = {
    "short": {"down": ["...hHH...", "..HHHHH..", "..HHSSS..", "..HSSSS..", "...HSSs..", "....Ss..."],
              "up": ["...hHH...", "..HHHHH..", "..HHHHH..", "..HHHHH..", "...HHHH..", "....Ss..."]},
    "buzz": {"down": ["...HHH...", "..HHHHH..", "..HSSSS..", "..SSSSS..", "...SSSs..", "....Ss..."],
             "up": ["...HHH...", "..HHHHH..", "..HHHHH..", "..HHHHH..", "...SSSs..", "....Ss..."]},
    "bald": {"down": ["...LSS...", "..LSSSs..", "..SSSSs..", "..SSSSs..", "...SSSs..", "....Ss..."],
             "up": ["...LSS...", "..LSSSs..", "..SSSSs..", "..SSSSs..", "...SSSs..", "....Ss..."]},
    "long": {"down": ["...hHHH..", "..HHHHHH.", "..HHSSSH.", "..HSSSSH.", "..HHSSsH.", "..HH.SsH.",
                      "..HH...H.", "..HH....."],
             "up": ["...hHHH..", "..HHHHHH.", "..HHHHHH.", "..HHHHHH.", "..HHHHHH.", "..HHHHHH.",
                    "..HHHHHH.", "...HHHH.."]},
    "bob": {"down": ["...hHHH..", "..HHHHHH.", "..HHSSSH.", "..HSSSSH.", "..HHSSsH.", "....Ss..."],
            "up": ["...hHHH..", "..HHHHHH.", "..HHHHHH.", "..HHHHHH.", "..HHHHHH.", "....Ss..."]},
    "bun": {"y": 2, "down": ["...HH....", "..HhH....", "...hHH...", "..HHHHH..", "..HHSSS..", "..HSSSS..",
                             "...HSSs..", "....Ss..."],
            "up": ["....HH...", "...HhHH..", "...hHH...", "..HHHHH..", "..HHHHH..", "..HHHHH..",
                   "...HHHH..", "....Ss..."]},
    "ponytail": {"down": ["...hHH...", "..HHHHH..", "..HHSSS..", ".HHSSSS..", ".H.HSSs..", ".H..Ss...", "........."],
                 "up": ["...hHH...", "..HHHHH..", "..HHHHH..", "..HHHHH..", "...HHHH..", "....HH...",
                        "....HH...", ".....H..."]},
    "afro": {"y": 2, "down": ["...HHH...", "..HHHHH..", ".HHHhHHH.", ".HHHHHHH.", ".HHHSSSH.", "..HSSSS..",
                              "...HSSs..", "....Ss..."],
             "up": ["...HHH...", "..HHHHH..", ".HHHhHHH.", ".HHHHHHH.", ".HHHHHHH.", "..HHHHH..",
                    "...HHHs..", "....Ss..."]},
    "hood": {"down": ["...TTT...", "..TTTTT..", "..TTMMM..", "..TMMMM..", "..TTMMm..", "...TTT..."],
             "up": ["...TTT...", "..TTTTT..", "..TTTTT..", "..TTTTT..", "..TTTTT..", "...TTT..."]},
    "cap": {"down": ["...CCC...", "..CCCCCc.", "..HSSSS..", "..HSSSS..", "...HSSs..", "....Ss..."],
            "up": ["...CCC...", "..CCCCC..", "..HHHHH..", "..HHHHH..", "...HHHH..", "....Ss..."]},
    "headphones": {"down": ["..AaAA...", "..AHHHA..", "..AHSSA..", "..HSSSS..", "...HSSs..", "....Ss..."],
                   "up": ["..AaAA...", "..AHHHA..", "..AHHHA..", "..HHHHH..", "...HHHH..", "....Ss..."]},
    "partyhat": {"y": 1, "down": ["....a....", "....A....", "...AaA...", "...hHH...", "..HHHHH..", "..HHSSS..",
                                  "..HSSSS..", "...HSSs..", "....Ss..."],
                 "up": ["....a....", "....A....", "...AaA...", "...hHH...", "..HHHHH..", "..HHHHH..",
                        "..HHHHH..", "...HHHH..", "....Ss..."]},
}


def torso_rows(spec, view):
    """Badan 9 kolom x 8 baris (y 10..17), lengan tidak termasuk."""
    rows = [list("..TTTTT..") for _ in range(6)] + [list("..RRRRR.."), list("..PPPPp..")]
    for y in range(1, 6):
        rows[y][2] = "D"            # bayangan pemisah lengan kiri
    style = spec.get("top_style", "v")
    if style == "shirtless":
        for y in range(6):
            for x in range(2, 7):
                rows[y][x] = "S"
            rows[y][6] = "s"
        for y in range(1, 6):
            rows[y][2] = "s"
        if view == "down":
            rows[2][4] = "s"
    if not spec.get("belt_on", True):
        rows[6] = list("..PPPPp..") if style != "dress" else list("..TTTTT..")
    if view == "down":
        if style == "v":
            rows[0][4] = rows[1][4] = "S"
        elif style == "crew":
            rows[0][4] = "S"
        elif style == "tank":
            rows[0][2] = rows[0][6] = "S"
            rows[0][4] = rows[1][4] = "S"
        elif style == "vest":
            rows[0][4] = "W"
            rows[1][4] = "R"
            for y in range(1, 6):
                rows[y][2] = rows[y][3] = "V"
                rows[y][5] = rows[y][6] = "V"
        elif style == "uniform":
            rows[0][4] = "S"
            rows[2][3] = "Y"
            rows[3][5] = "t"
        elif style == "hoodie":
            rows[3][3] = rows[3][4] = rows[3][5] = "t"
            rows[1][4] = "W"
        elif style == "dress":
            rows[0][2] = rows[0][6] = "S"
            rows[0][4] = "S"
        if spec.get("logo") and style in ("crew", "v", "tank"):
            rows[3][4] = rows[3][5] = "G"
    if style == "dress":
        rows[6] = list("..TTTTT..")
        rows[7] = list("..TTTTt..")
    return ["".join(r) for r in rows]


def skirt_rows(spec):
    """Rok/gaun di atas paha (y 17..21)."""
    c = "T" if spec.get("top_style") == "dress" else "P"
    sh = "t" if c == "T" else "p"
    return [f"..{c*5}..", f".{c*6}{sh}.", f".{c*6}{sh}.", f".{c*6}{sh}.", f".{sh*7}."]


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


def leg(img, hip, knee, ankle, pal, spec, flat=True, toe=1):
    bottom = spec.get("bottom", "pants")
    thigh = pal["P"] if bottom in ("pants", "shorts") else pal["S"]
    thigh_s = pal["p"] if bottom in ("pants", "shorts") else pal["s"]
    shin = pal["P"] if bottom == "pants" else pal["S"]
    shin_s = pal["p"] if bottom == "pants" else pal["s"]
    seg(img, hip, knee, lambda x, y: (put(img, x, y, thigh), put(img, x + 1, y, thigh if flat else thigh_s)))
    seg(img, knee, ankle, lambda x, y: (put(img, x, y, shin), put(img, x + 1, y, shin if flat else shin_s)))
    ax, ay = int(math.floor(ankle[0])), int(math.floor(ankle[1]))
    put(img, ax, ay + 1, pal["f"])
    put(img, ax + 1, ay + 1, pal["F"])
    put(img, ax, ay + 2, pal["F"])
    put(img, ax + 1, ay + 2, pal["F"])
    if toe:
        put(img, ax + (2 if toe > 0 else -1), ay + 2, pal["F"])


def arm(img, pts, hand, pal, spec, dark=False):
    sleeve = spec.get("sleeve", "long")
    tc = pal["t"] if dark else pal["T"]
    sc = pal["s"] if dark else pal["S"]
    if spec.get("top_style") == "vest":
        tc = shade(pal["T"], 0.85) if dark else pal["T"]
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


# ----------------------------------------------------------------------------- pose
def pose(frame, act):
    p = {"bob": 0, "sway": 0,
         "hipL": (13, 18), "hipR": (16, 18), "kneeL": (13, 22.5), "kneeR": (16, 22.5),
         "ankL": (13, 26), "ankR": (16, 26),
         "armL": [(12, 11), (12, 13.5), (12, 16)], "handL": [(12, 17), (11, 17), (11, 18)],
         "armR": [(18, 11), (18, 13.5), (18, 16)], "handR": [(18, 17), (19, 17), (19, 18)]}
    if act == "walk":
        if frame == 1:
            p.update(kneeR=(16, 22), ankR=(16, 25), handL=[(12, 17), (12, 18)],
                     armR=[(18, 11), (18, 13), (18, 15)], handR=[(18, 16)])
        elif frame == 3:
            p.update(kneeL=(13, 22), ankL=(13, 25), armL=[(12, 11), (12, 13), (12, 15)], handL=[(12, 16)],
                     handR=[(18, 17), (18, 18)])
        else:
            p.update(handL=[(12, 17)], handR=[(18, 17)])
    elif act == "dance":
        sw = [0, 1, 0, -1][frame]
        b = [0, 1, 0, 1][frame]
        p.update(bob=b, sway=sw, hipL=(13 + sw, 18 + b), hipR=(16 + sw, 18 + b),
                 kneeL=(13 + sw * 0.5, 22.5 + b * 0.5), kneeR=(16 + sw * 0.5, 22.5 + b * 0.5))
        up_l = [(12 + sw, 11 + b), (11 + sw, 8 + b), (11 + sw, 6 + b)], [(11 + sw, 5 + b)]
        up_r = [(18 + sw, 11 + b), (19 + sw, 8 + b), (19 + sw, 6 + b)], [(19 + sw, 5 + b)]
        dn_l = [(12 + sw, 11 + b), (11 + sw, 13.5 + b), (11 + sw, 15 + b)], [(10 + sw, 16 + b)]
        dn_r = [(18 + sw, 11 + b), (19 + sw, 13.5 + b), (19 + sw, 15 + b)], [(20 + sw, 16 + b)]
        L, R = {0: (up_l, up_r), 1: (up_l, dn_r), 2: (up_l, up_r), 3: (dn_l, up_r)}[frame]
        (p["armL"], p["handL"]), (p["armR"], p["handR"]) = L, R
    elif act == "panic":
        o = frame
        p.update(armL=[(12, 11), (11, 8 + o), (11, 6 + o)], handL=[(11, 5 + o)],
                 armR=[(18, 11), (19, 9 - o), (19, 7 - o)], handR=[(19, 6 - o)])
    elif act == "drink":
        p.update(armR=[(18, 11), (19, 13), (18, 15)], handR=[(17, 15)]) if frame == 0 else \
            p.update(armR=[(18, 11), (19, 12), (18, 10)], handR=[(17, 9)])
    elif act == "stab":
        p.update(armR=[(18, 11), (19, 13), (20, 15)], handR=[(21, 15)])
    elif act == "sit":
        b = 3
        p.update(bob=b, hipL=(13, 21), hipR=(16, 21), kneeL=(13, 22.5), kneeR=(16, 22.5),
                 ankL=(13, 26), ankR=(16, 26),
                 armL=[(12, 14), (12, 16), (12.5, 18.5)], handL=[(13, 19)],
                 armR=[(18, 14), (18, 16), (17.5, 18.5)], handR=[(17, 19)])
    return p


def render(spec, frame=0, view="down", act="walk"):
    pal = palette(spec)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    p = pose(frame, act)
    b, sw = p["bob"], p["sway"]
    leg(img, p["hipL"], p["kneeL"], p["ankL"], pal, spec, toe=-1 if view == "down" else 0)
    leg(img, p["hipR"], p["kneeR"], p["ankR"], pal, spec, flat=False, toe=1 if view == "down" else 0)
    bottom = spec.get("bottom", "pants")
    if spec.get("top_style") == "dress" or bottom == "skirt":
        stamp(img, skirt_rows(spec), X0 + sw, 17 + b, pal)
    stamp(img, torso_rows(spec, view), X0 + sw, 10 + b, pal)
    hd = HEADS[spec.get("hair_style", "short")]
    stamp(img, hd[view], X0 + sw, hd.get("y", 4) + b, pal)
    arm(img, p["armL"], p["handL"], pal, spec)
    arm(img, p["armR"], p["handR"], pal, spec, dark=True)
    if act == "drink":
        hx, hy = p["handR"][0]
        put(img, hx - 1, hy, pal["W"])
        put(img, hx - 1, hy + 1, pal["K"])
    if act == "stab":
        hx, hy = p["handR"][0]
        for i in range(1, 4):
            put(img, hx + 1, hy + i - 1, pal["K"] if i < 3 else pal["k"])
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
    sheet.alpha_composite(render(spec, 0, "down", "stab"), (CELL * 2, CELL * 4))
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
