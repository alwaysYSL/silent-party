#!/usr/bin/env python3
"""
SILENT PARTY - generator karakter v2 (gaya Party Hard).

Rasio (tinggi badan = 100%), hasil tinjauan ulang terhadap referensi:
  kepala 20% | leher 4% | badan 32% | sabuk 4% | kaki 32% | sepatu 8%
  Badan (baju+sabuk) kira-kira sepanjang celana; lengan 1 px lurus di sisi badan,
  tangan segaris dengan lengan dan jatuh sedikit di bawah sabuk.
Figur 25 px dalam sel 32x32 (y 4..28, sol sepatu di y=28).

Ciri wajib:
- Tanpa outline, tanpa wajah (kepala = rambut bervolume + blok kulit).
- Leher terlihat, kerah V (kulit), lengan panjang, bayangan tipis pemisah lengan-badan.
- Sabuk kontras, kaki terpisah dengan celah, sepatu kiri-kanan terpisah dan berwarna.

Huruf template: H rambut, h kilap rambut, S kulit, s bayangan kulit, T baju,
                t bayangan baju, R sabuk, P celana, p bayangan celana
"""
import math
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "docs", "art")
os.makedirs(OUT_DIR, exist_ok=True)

CELL = 32
X0 = 11      # kolom kiri template (lebar 9 -> x 11..19, tengah x 15)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


GUEST_A = {
    "skin": (228, 166, 122),
    "hair": (150, 42, 14),
    "top": (126, 226, 230),
    "belt": (214, 62, 44),
    "pants": (232, 168, 92),
    "shoes": (28, 66, 170),
    "sleeve": "long",
}


def palette(spec):
    return {
        "H": spec["hair"], "h": shade(spec["hair"], 1.25),
        "S": spec["skin"], "s": shade(spec["skin"], 0.85),
        "T": spec["top"], "t": shade(spec["top"], 0.62),
        "R": spec["belt"], "P": spec["pants"], "p": shade(spec["pants"], 0.86),
        "F": spec["shoes"], "f": shade(spec["shoes"], 1.3),
        "W": (236, 236, 240), "K": (210, 214, 228), "k": (130, 134, 150),
        "D": shade(spec["top"], 0.3),    # bayangan sempit di antara lengan & badan
    }


# kepala + leher: 9 kolom (x 11..19), mulai y 4, 6 baris
HEAD = {
    "down": [
        "...hHH...",
        "..HHHHH..",
        "..HHSSS..",
        "..HSSSS..",
        "...HSSs..",
        "....Ss...",
    ],
    "up": [
        "...hHH...",
        "..HHHHH..",
        "..HHHHH..",
        "..HHHHH..",
        "...HHHH..",
        "....Ss...",
    ],
    "side": [
        "...hHH...",
        "..HHHHH..",
        "..HHHSS..",
        "..HHHSSS.",
        "...HSSs..",
        "....Ss...",
    ],
}
# badan: 9 kolom, mulai y 10, 10 baris (8 baju, sabuk, pinggul). Lengan digambar terpisah.
TORSO = {
    "down": [
        "..TTSTT..",
        "..DTSTT..",
        "..DTTTT..",
        "..DTTTT..",
        "..DTTTT..",
        "..DTTTT..",
        "..DTTTT..",
        "..DTTTT..",
        "..RRRRR..",
        "..PPPPp..",
    ],
    "up": [
        "..TTTTT..",
        "..DTTTT..",
        "..DTTTT..",
        "..DTTTT..",
        "..DTTTT..",
        "..DTTTT..",
        "..DTTTT..",
        "..DTTTT..",
        "..RRRRR..",
        "..PPPPp..",
    ],
    "side": [
        "...TTTT..",
        "...TTTT..",
        "...TTTT..",
        "...TTTT..",
        "...TTTT..",
        "...TTTT..",
        "...TTTT..",
        "...TTTt..",
        "...RRRR..",
        "...PPPP..",
    ],
}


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


def limb(img, a, b, color, back_shadow=None):
    """Garis 1 px dari a ke b. back_shadow: warna piksel di kirinya (pemisah dengan badan)."""
    (x0, y0), (x1, y1) = a, b
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    for i in range(steps + 1):
        t = i / steps
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        if back_shadow is not None:
            put(img, x - 1, y, back_shadow)
        put(img, x, y, color)


def leg(img, hip, knee, ankle, pal, side=False, back=False, toe=1, flat=True):
    """Kaki 2 px (paha+betis) + sepatu 2 baris. toe = arah ujung sepatu (-1 kiri, 1 kanan)."""
    k = 0.78 if back else 1.0
    pc, ps = shade(pal["P"], k), shade(pal["p"], k)
    for a, b in ((hip, knee), (knee, ankle)):
        (x0, y0), (x1, y1) = a, b
        steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for i in range(steps + 1):
            t = i / steps
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            put(img, x, y, pc)
            put(img, x + 1, y, pc if flat else ps)
    ax, ay = int(math.floor(ankle[0])), int(math.floor(ankle[1]))
    fc, fh = shade(pal["F"], k), shade(pal["f"], k)
    put(img, ax, ay + 1, fh)
    put(img, ax + 1, ay + 1, fc)
    put(img, ax, ay + 2, fc)
    put(img, ax + 1, ay + 2, fc)
    if side:
        put(img, ax + 2, ay + 2, fc)
    elif toe < 0:
        put(img, ax - 1, ay + 2, fc)
    else:
        put(img, ax + 2, ay + 2, fc)


def arm(img, shoulder, elbow, wrist, hand, pal, spec, dark=False, back=False, sep=False):
    """Lengan 1 px. dark = sisi bayangan. sep = beri bayangan pemisah di kiri (lengan di depan badan)."""
    k = 0.78 if back else 1.0
    tc = shade(pal["t"] if dark else pal["T"], k)
    sc = shade(pal["s"] if dark else pal["S"], k)
    sleeve = spec.get("sleeve", "long")
    sep_c = shade(pal["D"], k) if sep else None
    limb(img, shoulder, elbow, tc if sleeve != "none" else sc, sep_c)
    limb(img, elbow, wrist, tc if sleeve == "long" else sc, sep_c)
    for (x, y) in hand:
        put(img, x, y, sc)


# ----------------------------------------------------------------------------- depan / belakang
def pose_front(frame, act):
    p = {"bob": 0, "sway": 0,
         "hipL": (13, 20), "hipR": (16, 20), "kneeL": (13, 23.5), "kneeR": (16, 23.5),
         "ankL": (13, 26), "ankR": (16, 26), "liftL": 0, "liftR": 0,
         "armL": [(12, 11), (12, 14.5), (12, 18)], "handL": [(12, 19), (12, 20)],
         "armR": [(18, 11), (18, 14.5), (18, 18)], "handR": [(18, 19), (18, 20)]}
    if act == "walk":
        if frame == 1:
            p.update(kneeR=(16, 23), ankR=(16, 25),
                     armR=[(18, 11), (18, 14), (18, 17)], handR=[(18, 18)])
        elif frame == 3:
            p.update(kneeL=(13, 23), ankL=(13, 25),
                     armL=[(12, 11), (12, 14), (12, 17)], handL=[(12, 18)])
    elif act == "dance":
        sw = [0, 1, 0, -1][frame]
        b = [0, 1, 0, 1][frame]
        p.update(bob=b, sway=sw, hipL=(13 + sw, 20 + b), hipR=(16 + sw, 20 + b),
                 kneeL=(13 + sw * 0.5, 23.5 + b * 0.5), kneeR=(16 + sw * 0.5, 23.5 + b * 0.5))
        up_l = [(12 + sw, 11 + b), (11 + sw, 7 + b), (11 + sw, 4 + b)], [(11 + sw, 3 + b)]
        up_r = [(18 + sw, 11 + b), (19 + sw, 7 + b), (19 + sw, 4 + b)], [(19 + sw, 3 + b)]
        dn_l = [(12 + sw, 11 + b), (11 + sw, 14.5 + b), (11 + sw, 17 + b)], [(10 + sw, 18 + b)]
        dn_r = [(18 + sw, 11 + b), (19 + sw, 14.5 + b), (19 + sw, 17 + b)], [(20 + sw, 18 + b)]
        L, R = {0: (up_l, up_r), 1: (up_l, dn_r), 2: (up_l, up_r), 3: (dn_l, up_r)}[frame]
        p["armL"], p["handL"] = L
        p["armR"], p["handR"] = R
    elif act == "panic":
        o = frame
        p.update(armL=[(12, 11), (11, 7 + o), (11, 4 + o)], handL=[(11, 3 + o)],
                 armR=[(18, 11), (19, 7 + (1 - o)), (19, 4 + (1 - o))], handR=[(19, 3 + (1 - o))])
    elif act == "drink":
        if frame == 0:
            p.update(armR=[(18, 11), (19, 14), (18, 16)], handR=[(17, 16)])
        else:
            p.update(armR=[(18, 11), (19, 14), (18, 10)], handR=[(17, 9)])
    elif act == "stab":
        p.update(armR=[(18, 11), (19, 14), (20, 17)], handR=[(20, 18)])
    return p


def render_front(spec, frame=0, view="down", act="walk"):
    pal = palette(spec)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    p = pose_front(frame, act)
    b, sw = p["bob"], p["sway"]
    leg(img, p["hipL"], p["kneeL"], p["ankL"], pal, toe=-1 if view == "down" else 0)
    leg(img, p["hipR"], p["kneeR"], p["ankR"], pal, toe=1 if view == "down" else 0, flat=False)
    stamp(img, TORSO[view], X0 + sw, 10 + b, pal)
    stamp(img, HEAD[view], X0 + sw, 4 + b, pal)
    a, h = p["armL"], p["handL"]
    arm(img, a[0], a[1], a[2], h, pal, spec)
    a, h = p["armR"], p["handR"]
    arm(img, a[0], a[1], a[2], h, pal, spec, dark=True)
    if act == "drink":
        hx, hy = p["handR"][0]
        put(img, hx - 1, hy, pal["W"])
        put(img, hx - 1, hy + 1, pal["K"])
    if act == "stab":
        hx, hy = p["handR"][0]
        for i in range(1, 4):
            put(img, hx, hy + i, pal["K"] if i < 3 else pal["k"])
    return img


# ----------------------------------------------------------------------------- samping (hadap kanan)
SIDE_WALK = [
    {"kF": (16, 23.5), "aF": (17.5, 26), "kB": (14, 23.5), "aB": (12.5, 26), "sw": 2},
    {"kF": (15, 23.5), "aF": (14.5, 26), "kB": (15.5, 23), "aB": (14.5, 25), "sw": 0},
    {"kF": (14, 23.5), "aF": (12.5, 26), "kB": (16, 23.5), "aB": (17.5, 26), "sw": -2},
    {"kF": (15.5, 23), "aF": (14.5, 25), "kB": (15, 23.5), "aB": (14.5, 26), "sw": 0},
]


def render_side(spec, frame=0, act="walk"):
    pal = palette(spec)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    L = SIDE_WALK[frame] if act == "walk" else {"kF": (15, 23.5), "aF": (15, 26), "kB": (14.5, 23.5), "aB": (14, 26), "sw": 0}
    hip, sw = (14.5, 20), L["sw"]
    sh = (15.5, 11)
    if act == "walk":   # lengan belakang
        arm(img, sh, (15.5 + sw * 0.4, 14.5), (15.5 + sw * 0.8, 18), [(15.5 + sw * 0.9, 19)], pal, spec,
            dark=True, back=True)
    leg(img, hip, L["kB"], L["aB"], pal, side=True, back=True)
    leg(img, hip, L["kF"], L["aF"], pal, side=True)
    stamp(img, TORSO["side"], X0, 10, pal)
    stamp(img, HEAD["side"], X0, 4, pal)
    if act == "stab":
        arm(img, sh, (17, 13), (18, 13), [(19, 13)], pal, spec, sep=True)
        for i in range(1, 4):
            put(img, 19 + i, 13, pal["K"] if i < 3 else pal["k"])
    else:
        arm(img, sh, (15.5 - sw * 0.4, 14.5), (15.5 - sw * 0.8, 18), [(15.5 - sw * 0.9, 19)], pal, spec, sep=True)
    return img


def render_sit(spec):
    pal = palette(spec)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    hip = (14, 21)
    leg(img, hip, (17.5, 21), (18, 26), pal, side=True, back=True)
    leg(img, hip, (18.5, 21.5), (19, 26), pal, side=True)
    stamp(img, TORSO["side"][:9], X0 - 1, 12, pal)
    stamp(img, HEAD["side"], X0 - 1, 6, pal)
    arm(img, (14.5, 13), (15, 16.5), (16.5, 19.5), [(17, 20)], pal, spec, sep=True)
    return img


def render_dead(spec):
    rot = render_front(spec, 0, "down", "walk").rotate(90, expand=False)
    out = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    out.alpha_composite(rot, (0, 11))
    return out


def build_sheet(spec):
    sheet = Image.new("RGBA", (CELL * 4, CELL * 6), (0, 0, 0, 0))
    for f in range(4):
        sheet.alpha_composite(render_front(spec, f, "down", "walk"), (f * CELL, 0))
        sheet.alpha_composite(render_front(spec, f, "up", "walk"), (f * CELL, CELL))
        sheet.alpha_composite(render_side(spec, f, "walk"), (f * CELL, CELL * 2))
        sheet.alpha_composite(render_front(spec, f, "down", "dance"), (f * CELL, CELL * 3))
    for f in range(2):
        sheet.alpha_composite(render_front(spec, f, "down", "drink"), (f * CELL, CELL * 4))
        sheet.alpha_composite(render_front(spec, f, "down", "panic"), ((2 + f) * CELL, CELL * 4))
    sheet.alpha_composite(render_dead(spec), (0, CELL * 5))
    sheet.alpha_composite(render_sit(spec), (CELL, CELL * 5))
    sheet.alpha_composite(render_front(spec, 0, "down", "stab"), (CELL * 2, CELL * 5))
    sheet.alpha_composite(render_side(spec, 0, "stab"), (CELL * 3, CELL * 5))
    return sheet


def preview(sheet, name):
    z = 6
    labels = ["JALAN DEPAN", "JALAN BELAKANG", "JALAN SAMPING", "JOGET", "MINUM | PANIK", "MATI | DUDUK | TUSUK"]
    W, H = CELL * 4 * z + 200, CELL * 6 * z
    bg = Image.new("RGBA", (W, H), (34, 26, 30, 255))
    d = ImageDraw.Draw(bg)
    bg.alpha_composite(sheet.resize((sheet.width * z, sheet.height * z), Image.NEAREST), (190, 0))
    for i, lb in enumerate(labels):
        d.text((12, i * CELL * z + CELL * z // 2 - 6), lb, fill=(230, 220, 240))
    bg.save(os.path.join(OUT_DIR, name))


def closeup(sheet, name):
    """Frame diam depan diperbesar besar (untuk dibandingkan dengan referensi)."""
    fr = sheet.crop((8, 2, 24, 32))
    z = 30
    bg = Image.new("RGBA", (fr.width * z, fr.height * z), (34, 26, 30, 255))
    bg.alpha_composite(fr.resize((fr.width * z, fr.height * z), Image.NEAREST))
    bg.save(os.path.join(OUT_DIR, name))


if __name__ == "__main__":
    sheet = build_sheet(GUEST_A)
    sheet.save(os.path.join(OUT_DIR, "char_v2_guest_a.png"))
    preview(sheet, "char_v2_guest_a_preview.png")
    closeup(sheet, "char_v2_closeup.png")
    print("ok")
