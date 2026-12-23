#!/usr/bin/env python3
"""
SILENT PARTY - generator karakter v2 (gaya & skala Party Hard).

Hasil pengukuran referensi (screenshot 1024x576 = skala 1.6x dari 640x360):
  tinggi orang ~30 px layar -> ~19-20 px asli, lebar badan 4 px + lengan 1 px tiap sisi,
  kepala ~4x5 px, TANPA wajah (kepala = blok kulit + rambut), tanpa outline hitam.

Aturan:
- Sel 24x24 (sama dengan pipeline game), figur 20 px: kepala 5, badan 6, kaki 9.
- Bagian tubuh dipisahkan oleh kontras warna, bukan garis.
- Cahaya dari kiri: kolom kanan tiap bagian lebih gelap 1 tingkat.
- Kepala & torso = template piksel; lengan & kaki = sendi per frame.

Huruf template: H rambut, h kilap rambut, S kulit, s bayangan kulit,
                T baju, t bayangan baju, P celana, p bayangan celana
"""
import math
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "docs", "art")
os.makedirs(OUT_DIR, exist_ok=True)

CELL = 24


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


GUEST_A = {
    "skin": (226, 170, 126),
    "hair": (138, 64, 38),
    "top": (98, 206, 204),
    "pants": (222, 166, 96),
    "shoes": (44, 50, 92),
    "sleeve": "short",
}


def palette(spec):
    return {
        "H": spec["hair"], "h": shade(spec["hair"], 1.3),
        "S": spec["skin"], "s": shade(spec["skin"], 0.82),
        "T": spec["top"], "t": shade(spec["top"], 0.76),
        "P": spec["pants"], "p": shade(spec["pants"], 0.8),
        "F": spec["shoes"], "f": shade(spec["shoes"], 1.35),
        "W": (236, 236, 240), "K": (210, 214, 228), "k": (130, 134, 150),
    }


# kepala: template 6 kolom di x 9..14, mulai y 3 (5 baris)
HEAD = {
    "down": ["..hH..", ".HHHH.", ".HSSs.", ".SSSs.", "..Ss.."],
    "up":   ["..hH..", ".HHHH.", ".HHHH.", ".HHHH.", "..Ss.."],
    "side": ["..hH..", ".HHHH.", ".HHSS.", ".HSSs.", "..Ss.."],
}
# torso: template 6 kolom di x 9..14, mulai y 8 (6 baris; lengan terpisah)
TORSO = {
    "down": [".TTTt.", ".TTTt.", ".TTTt.", ".TTTt.", ".TTTt.", ".PPPp."],
    "up":   [".TTTt.", ".TTTt.", ".TTTt.", ".TTTt.", ".TTTt.", ".PPPp."],
    "side": ["..TTt.", "..TTt.", "..TTt.", "..TTt.", "..TTt.", "..PPp."],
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


def limb(img, a, b, width, color, shadow):
    (x0, y0), (x1, y1) = a, b
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    for i in range(steps + 1):
        t = i / steps
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        put(img, x, y, color)
        if width >= 2:
            put(img, x + 1, y, shadow)


def leg(img, hip, knee, ankle, pal, back=False, side=False):
    k = 0.8 if back else 1.0
    pc, ps = shade(pal["P"], k), shade(pal["p"], k)
    limb(img, hip, knee, 2, pc, ps)
    limb(img, knee, ankle, 2, pc, ps)
    ax, ay = int(math.floor(ankle[0])), int(math.floor(ankle[1]))
    fc = shade(pal["F"], k)
    put(img, ax, ay + 1, fc)
    put(img, ax + 1, ay + 1, fc)
    if side:
        put(img, ax + 2, ay + 1, fc)


def arm(img, shoulder, elbow, hand, pal, spec, back=False):
    k = 0.8 if back else 1.0
    tc, sc = shade(pal["T"], k), shade(pal["S"], k)
    sleeve = spec.get("sleeve", "short")
    if sleeve == "short":
        sx, sy = shoulder
        limb(img, shoulder, (sx + (elbow[0] - sx) * 0.3, sy + (elbow[1] - sy) * 0.3), 1, tc, tc)
        limb(img, (sx + (elbow[0] - sx) * 0.35, sy + (elbow[1] - sy) * 0.35), elbow, 1, sc, sc)
        limb(img, elbow, hand, 1, sc, sc)
    else:
        limb(img, shoulder, elbow, 1, tc, tc)
        limb(img, elbow, hand, 1, tc if sleeve == "long" else sc, tc)
        put(img, hand[0], hand[1], sc)


# ----------------------------------------------------------------------------- pose depan / belakang
def pose_front(frame, act):
    p = {"bob": 0, "sway": 0,
         "hipL": (10, 14), "hipR": (12, 14), "kneeL": (10, 17.5), "kneeR": (12, 17.5),
         "ankL": (10, 21), "ankR": (12, 21),
         "shL": (9, 8), "shR": (14, 8), "elL": (9, 11), "elR": (14, 11),
         "hdL": (9, 14), "hdR": (14, 14)}
    if act == "walk":
        if frame == 1:
            p.update(kneeR=(12, 17), ankR=(12, 20), hdL=(9, 14), hdR=(14, 13))
        elif frame == 3:
            p.update(kneeL=(10, 17), ankL=(10, 20), hdL=(9, 13), hdR=(14, 14))
    elif act == "dance":
        sw = [0, 1, 0, -1][frame]
        b = [0, 1, 0, 1][frame]
        p.update(bob=b, sway=sw, hipL=(10 + sw, 14 + b), hipR=(12 + sw, 14 + b),
                 kneeL=(10 + sw * 0.5, 17.5 + b * 0.5), kneeR=(12 + sw * 0.5, 17.5 + b * 0.5),
                 shL=(9 + sw, 8 + b), shR=(14 + sw, 8 + b))
        up_l = (8 + sw, 6 + b), (9 + sw, 3 + b)
        up_r = (15 + sw, 6 + b), (14 + sw, 3 + b)
        dn_l = (8 + sw, 11 + b), (8 + sw, 13 + b)
        dn_r = (15 + sw, 11 + b), (15 + sw, 13 + b)
        if frame in (0, 2):
            (p["elL"], p["hdL"]), (p["elR"], p["hdR"]) = up_l, up_r
        elif frame == 1:
            (p["elL"], p["hdL"]), (p["elR"], p["hdR"]) = up_l, dn_r
        else:
            (p["elL"], p["hdL"]), (p["elR"], p["hdR"]) = dn_l, up_r
    elif act == "panic":
        o = frame
        p.update(elL=(8, 6 + o), hdL=(9, 3 + o), elR=(15, 7 - o), hdR=(14, 4 - o))
    elif act == "drink":
        p.update(elR=(15, 11), hdR=(13, 11) if frame == 0 else (13, 7))
    elif act == "stab":
        p.update(elR=(15, 10), hdR=(16, 13))
    return p


def render_front(spec, frame=0, view="down", act="walk"):
    pal = palette(spec)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    p = pose_front(frame, act)
    b, sw = p["bob"], p["sway"]
    if view == "up":
        arm(img, p["shL"], p["elL"], p["hdL"], pal, spec)
        arm(img, p["shR"], p["elR"], p["hdR"], pal, spec)
    leg(img, p["hipL"], p["kneeL"], p["ankL"], pal)
    leg(img, p["hipR"], p["kneeR"], p["ankR"], pal)
    stamp(img, TORSO[view], 9 + sw, 8 + b, pal)
    stamp(img, HEAD[view], 9 + sw, 3 + b, pal)
    if view != "up":
        arm(img, p["shL"], p["elL"], p["hdL"], pal, spec)
        arm(img, p["shR"], p["elR"], p["hdR"], pal, spec)
    if act == "drink":
        hx, hy = p["hdR"]
        put(img, hx - 1, hy, pal["W"])
    if act == "stab":
        hx, hy = p["hdR"]
        for i in range(1, 4):
            put(img, hx, hy + i, pal["K"] if i < 3 else pal["k"])
    return img


# ----------------------------------------------------------------------------- samping (hadap kanan)
SIDE_WALK = [
    {"kF": (12, 17.5), "aF": (13, 21), "kB": (10.5, 17.5), "aB": (9.5, 21), "sw": 2},
    {"kF": (11.5, 17.5), "aF": (11, 21), "kB": (12, 17), "aB": (11, 20), "sw": 0},
    {"kF": (10.5, 17.5), "aF": (9.5, 21), "kB": (12, 17.5), "aB": (13, 21), "sw": -2},
    {"kF": (12, 17), "aF": (11, 20), "kB": (11.5, 17.5), "aB": (11, 21), "sw": 0},
]


def render_side(spec, frame=0, act="walk"):
    pal = palette(spec)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    L = SIDE_WALK[frame] if act == "walk" else {"kF": (11.5, 17.5), "aF": (11.5, 21), "kB": (11, 17.5), "aB": (11, 21), "sw": 0}
    hip, sh, swing = (11, 14), (11.5, 8), L["sw"]
    if act == "walk":
        arm(img, sh, (11.5 + swing * 0.4, 11), (11.5 + swing * 0.9, 14), pal, spec, back=True)
    leg(img, hip, L["kB"], L["aB"], pal, back=True, side=True)
    leg(img, hip, L["kF"], L["aF"], pal, side=True)
    stamp(img, TORSO["side"], 9, 8, pal)
    stamp(img, HEAD["side"], 9, 3, pal)
    if act == "stab":
        arm(img, sh, (13, 10), (15, 10), pal, spec)
        for i in range(1, 4):
            put(img, 15 + i, 10, pal["K"] if i < 3 else pal["k"])
    else:
        arm(img, sh, (11.5 - swing * 0.4, 11), (11.5 - swing * 0.9, 14), pal, spec)
    return img


def render_sit(spec):
    pal = palette(spec)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    hip = (10, 17)
    leg(img, hip, (13, 17), (13.5, 21), pal, back=True, side=True)
    leg(img, hip, (14, 17.5), (14.5, 21), pal, side=True)
    stamp(img, TORSO["side"][:5], 8, 12, pal)
    stamp(img, HEAD["side"], 8, 7, pal)
    arm(img, (10.5, 12), (11, 15), (13, 16), pal, spec)
    return img


def render_dead(spec):
    rot = render_front(spec, 0, "down", "walk").rotate(90, expand=False)
    out = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    out.alpha_composite(rot, (0, 8))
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
    z = 8
    labels = ["JALAN DEPAN", "JALAN BELAKANG", "JALAN SAMPING", "JOGET", "MINUM | PANIK", "MATI | DUDUK | TUSUK"]
    W, H = CELL * 4 * z + 200, CELL * 6 * z
    bg = Image.new("RGBA", (W, H), (34, 26, 30, 255))
    d = ImageDraw.Draw(bg)
    bg.alpha_composite(sheet.resize((sheet.width * z, sheet.height * z), Image.NEAREST), (190, 0))
    for i, lb in enumerate(labels):
        d.text((12, i * CELL * z + CELL * z // 2 - 6), lb, fill=(230, 220, 240))
    bg.save(os.path.join(OUT_DIR, name))


if __name__ == "__main__":
    sheet = build_sheet(GUEST_A)
    sheet.save(os.path.join(OUT_DIR, "char_v2_guest_a.png"))
    preview(sheet, "char_v2_guest_a_preview.png")
    print("ok")
