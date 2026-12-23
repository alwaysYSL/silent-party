#!/usr/bin/env python3
"""
SILENT PARTY - generator karakter v2 (proporsi dewasa, gaya Party Hard).

Aturan desain (hasil studi referensi):
- TANPA outline hitam. Bagian tubuh dipisahkan oleh kontras warna:
  rambut gelap | kulit | baju | celana | sepatu gelap.
- Figur 30 px dalam sel 32x32. Kepala 6 px (1/5 tinggi), leher 1 px, bahu 6 px,
  pinggang 4 px, kaki 12 px (+ sepatu 2 px) -> hampir separuh tinggi badan.
- Lengan 1 px, menjuntai sampai pertengahan paha, terpisah dari pinggang oleh celah 1 px.
- Cahaya dari kiri: kolom kanan tiap bagian lebih gelap.
- Kepala & torso = template piksel; lengan & kaki = dirender dari sendi per frame.

Huruf template:
  H rambut, h kilap rambut, S kulit, s bayangan kulit, e mata (kulit gelap),
  T baju, t bayangan baju, u kilap baju, G sabuk, P celana, p bayangan celana, M mulut
"""
import math
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "docs", "art")
os.makedirs(OUT_DIR, exist_ok=True)

CELL = 32
FOOT_Y = 30          # baris sepatu paling bawah


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


# Karakter contoh: pria, kemeja teal lengan pendek, celana chino khaki terang, sepatu navy.
GUEST_A = {
    "skin": (222, 168, 128),
    "hair": (120, 58, 36),
    "top": (92, 196, 196),
    "pants": (214, 160, 92),
    "belt": (120, 84, 50),
    "shoes": (40, 44, 78),
    "sleeve": "short",      # short | long | none
}


def palette(spec):
    skin, hair, top, pants = spec["skin"], spec["hair"], spec["top"], spec["pants"]
    return {
        "H": hair, "h": shade(hair, 1.35), "S": skin, "s": shade(skin, 0.84), "e": shade(skin, 0.55),
        "T": top, "t": shade(top, 0.74), "u": shade(top, 1.12),
        "G": spec["belt"], "P": pants, "p": shade(pants, 0.78),
        "F": spec["shoes"], "f": shade(spec["shoes"], 1.4),
        "W": (236, 236, 240), "K": (205, 210, 225), "k": (130, 134, 150), "M": (120, 50, 50),
    }


# Template 6 kolom = x 13..18, baris pertama y = 1
HEAD = {
    "down": [
        ".hHHH.",
        "HHHHH.",
        "HHSSs.",
        ".SeSe.",
        ".SSSs.",
        "..SS..",
        "..ss..",
    ],
    "up": [
        ".hHHH.",
        "HHHHH.",
        "HHHHH.",
        ".HHHH.",
        ".HHHh.",
        "..SS..",
        "..ss..",
    ],
    "side": [
        ".hHHH.",
        "HHHHH.",
        "HHHSS.",
        ".HSSeS",
        ".HSSSs",
        "..SS..",
        "..sS..",
    ],
}
HEAD_PANIC = [
    ".hHHH.",
    ".HHHHH",
    ".HSSs.",
    ".SeSe.",
    ".SSMs.",
    "..SS..",
    "..ss..",
]

# Template 8 kolom = x 12..19, baris pertama y = 8 (lengan tidak termasuk)
TORSO = {
    "down": [
        ".TTTTTt.",
        ".uTTTTt.",
        ".uTTTtt.",
        "..TTTt..",
        "..TTTt..",
        "..TTTt..",
        "..TTTt..",
        "..TTTt..",
        "..GGGG..",
        "..PPPp..",
    ],
    "up": [
        ".TTTTTt.",
        ".TTTTTt.",
        ".TTTTtt.",
        "..TTTt..",
        "..TTTt..",
        "..TTTt..",
        "..TTTt..",
        "..TTTt..",
        "..GGGG..",
        "..PPPp..",
    ],
    "side": [
        "..uTTt..",
        "..uTTTt.",
        "..uTTTt.",
        "..TTTTt.",
        "..TTTt..",
        "..TTTt..",
        "..TTTt..",
        "..TTTt..",
        "..GGGG..",
        "..PPPp..",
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


def limb(img, a, b, width, color, shadow):
    (x0, y0), (x1, y1) = a, b
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    for i in range(steps + 1):
        t = i / steps
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        put(img, x, y, color)
        if width >= 2:
            put(img, x + 1, y, shadow)


def leg(img, hip, knee, ankle, pal, spec, back=False, side=False):
    k = 0.78 if back else 1.0
    pc, ps = shade(pal["P"], k), shade(pal["p"], k)
    sc, ss = shade(pal["S"], k), shade(pal["s"], k)
    thigh_pants = spec.get("thigh", "pants") == "pants"
    shin_pants = spec.get("shin", "pants") == "pants"
    limb(img, hip, knee, 2, pc if thigh_pants else sc, ps if thigh_pants else ss)
    limb(img, knee, ankle, 2, pc if shin_pants else sc, ps if shin_pants else ss)
    ax, ay = int(math.floor(ankle[0])), int(math.floor(ankle[1]))
    fc, fh = shade(pal["F"], k), shade(pal["f"], k)
    if side:
        put(img, ax, ay + 1, fc)
        put(img, ax + 1, ay + 1, fc)
        put(img, ax + 2, ay + 1, fc)
        put(img, ax, ay, fh)
        put(img, ax + 1, ay, fc)
    else:
        put(img, ax, ay + 1, fh)
        put(img, ax + 1, ay + 1, fc)
        put(img, ax, ay, fc)
        put(img, ax + 1, ay, fc)


def arm(img, shoulder, elbow, hand, pal, spec, back=False, dim=1.0):
    k = (0.78 if back else 1.0) * dim
    sleeve = spec.get("sleeve", "short")
    tc, sc = shade(pal["T"], k), shade(pal["S"], k)
    upper = tc if sleeve in ("short", "long") else sc
    lower = tc if sleeve == "long" else sc
    # lengan baju pendek: hanya 2 px teratas lengan atas
    if sleeve == "short":
        sx, sy = shoulder
        ex, ey = elbow
        mid = (sx + (ex - sx) * 0.45, sy + (ey - sy) * 0.45)
        limb(img, shoulder, mid, 1, tc, tc)
        limb(img, mid, elbow, 1, sc, sc)
    else:
        limb(img, shoulder, elbow, 1, upper, upper)
    limb(img, elbow, hand, 1, lower, lower)
    put(img, hand[0], hand[1], shade(pal["s"], k))


# ----------------------------------------------------------------------------- pose depan / belakang
def pose_front(frame, act):
    p = {
        "bob": 0, "sway": 0,
        "hipL": (14, 18), "hipR": (16, 18), "kneeL": (14, 23), "kneeR": (16, 23),
        "ankL": (14, 28), "ankR": (16, 28),
        "shL": (12, 9), "shR": (19, 9), "elL": (12, 13), "elR": (19, 13),
        "hdL": (12, 18), "hdR": (19, 18),
    }
    if act == "walk":
        if frame == 1:
            p.update(bob=-1, hipL=(14, 17), hipR=(16, 17), kneeR=(16, 22), ankR=(16, 27),
                     shL=(12, 8), shR=(19, 8), elL=(12, 12), elR=(19, 12), hdL=(12, 18), hdR=(19, 16))
        elif frame == 3:
            p.update(bob=-1, hipL=(14, 17), hipR=(16, 17), kneeL=(14, 22), ankL=(14, 27),
                     shL=(12, 8), shR=(19, 8), elL=(12, 12), elR=(19, 12), hdL=(12, 16), hdR=(19, 18))
    elif act == "dance":
        sw = [0, 1, 0, -1][frame]
        b = [0, 1, 0, 1][frame]
        p.update(bob=b, sway=sw, hipL=(14 + sw, 18 + b), hipR=(16 + sw, 18 + b),
                 kneeL=(14 + sw * 0.5, 23 + b * 0.5), kneeR=(16 + sw * 0.5, 23 + b * 0.5),
                 shL=(12 + sw, 9 + b), shR=(19 + sw, 9 + b))
        up_l = (11 + sw, 6 + b), (12 + sw, 2 + b)
        up_r = (20 + sw, 6 + b), (19 + sw, 2 + b)
        down_l = (11 + sw, 13 + b), (11 + sw, 17 + b)
        down_r = (20 + sw, 13 + b), (20 + sw, 17 + b)
        if frame in (0, 2):
            (p["elL"], p["hdL"]), (p["elR"], p["hdR"]) = up_l, up_r
        elif frame == 1:
            (p["elL"], p["hdL"]), (p["elR"], p["hdR"]) = up_l, down_r
        else:
            (p["elL"], p["hdL"]), (p["elR"], p["hdR"]) = down_l, up_r
    elif act == "panic":
        o = frame
        p.update(elL=(11, 6 + o), hdL=(12, 2 + o), elR=(20, 7 - o), hdR=(19, 3 - o))
    elif act == "drink":
        if frame == 0:
            p.update(elR=(20, 13), hdR=(18, 14))
        else:
            p.update(elR=(20, 12), hdR=(18, 7))
    elif act == "stab":
        p.update(elR=(20, 13), hdR=(21, 18))
    return p


def render_front(spec, frame=0, view="down", act="walk"):
    pal = palette(spec)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    p = pose_front(frame, act)
    b, sw = p["bob"], p["sway"]
    behind = view == "up"
    # tampak belakang: lengan digambar dulu (tertutup badan bila menyilang)
    if behind:
        arm(img, p["shL"], p["elL"], p["hdL"], pal, spec)
        arm(img, p["shR"], p["elR"], p["hdR"], pal, spec)
    leg(img, p["hipL"], p["kneeL"], p["ankL"], pal, spec)
    leg(img, p["hipR"], p["kneeR"], p["ankR"], pal, spec)
    stamp(img, TORSO[view], 12 + sw, 8 + b, pal)
    head = HEAD_PANIC if (act == "panic" and view == "down") else HEAD[view]
    stamp(img, head, 13 + sw, 1 + b, pal)
    if not behind:
        arm(img, p["shL"], p["elL"], p["hdL"], pal, spec)
        arm(img, p["shR"], p["elR"], p["hdR"], pal, spec)
    if act == "drink":
        hx, hy = p["hdR"]
        put(img, hx - 1, hy - 1, pal["W"])
        put(img, hx - 1, hy, pal["K"])
    if act == "stab":
        hx, hy = p["hdR"]
        for i in range(1, 5):
            put(img, hx, hy + i, pal["K"] if i < 4 else pal["k"])
    return img


# ----------------------------------------------------------------------------- pose samping (hadap kanan)
SIDE_WALK = [
    {"kF": (17, 23), "aF": (18.5, 28), "kB": (14.5, 23.5), "aB": (12.5, 28), "sw": 3, "b": 0},
    {"kF": (15.5, 23), "aF": (15, 28), "kB": (16.5, 22.5), "aB": (14.5, 26.5), "sw": 0, "b": -1},
    {"kF": (14.5, 23.5), "aF": (12.5, 28), "kB": (17, 23), "aB": (18.5, 28), "sw": -3, "b": 0},
    {"kF": (16.5, 22.5), "aF": (14.5, 26.5), "kB": (15.5, 23), "aB": (15, 28), "sw": 0, "b": -1},
]


def render_side(spec, frame=0, act="walk"):
    pal = palette(spec)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    if act == "walk":
        L = SIDE_WALK[frame]
    else:
        L = {"kF": (16, 23), "aF": (16, 28), "kB": (15, 23), "aB": (15, 28), "sw": 0, "b": 0}
    b, swing = L["b"], L["sw"]
    hip = (15, 18 + b)
    sh = (15.5, 9 + b)
    if act == "walk":
        arm(img, sh, (15.5 + swing * 0.4, 13 + b), (15.5 + swing * 0.9, 17 + b), pal, spec, back=True)
    leg(img, hip, L["kB"], L["aB"], pal, spec, back=True, side=True)
    leg(img, hip, L["kF"], L["aF"], pal, spec, side=True)
    stamp(img, TORSO["side"], 12, 8 + b, pal)
    stamp(img, HEAD["side"], 13, 1 + b, pal)
    if act == "stab":
        arm(img, sh, (17.5, 12), (20, 12), pal, spec)
        for i in range(1, 5):
            put(img, 20 + i, 12, pal["K"] if i < 4 else pal["k"])
    else:
        arm(img, sh, (15.5 - swing * 0.4, 13 + b), (15.5 - swing * 0.9, 17 + b), pal, spec)
    return img


def render_sit(spec):
    """Duduk, tampak samping (paha horizontal, betis turun)."""
    pal = palette(spec)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    hip = (14, 22)
    leg(img, hip, (18, 22), (18.5, 28), pal, spec, back=True, side=True)
    leg(img, hip, (19, 22.5), (19.5, 28), pal, spec, side=True)
    stamp(img, TORSO["side"][:9], 11, 13, pal)
    stamp(img, HEAD["side"], 12, 6, pal)
    arm(img, (14.5, 14), (15, 18), (17.5, 20.5), pal, spec)
    return img


def render_dead(spec):
    idle = render_front(spec, 0, "down", "walk")
    rot = idle.rotate(90, expand=False)
    out = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    out.alpha_composite(rot, (0, 10))
    return out


ANIM_LAYOUT = {
    "walk_down": [0, 0, 4], "walk_up": [1, 0, 4], "walk_side": [2, 0, 4], "dance": [3, 0, 4],
    "drink": [4, 0, 2], "panic": [4, 2, 2], "dead": [5, 0, 1], "sit": [5, 1, 1],
    "stab_down": [5, 2, 1], "stab_side": [5, 3, 1],
}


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
    W, H = CELL * 4 * z + 260, CELL * 6 * z
    bg = Image.new("RGBA", (W, H), (34, 26, 30, 255))
    d = ImageDraw.Draw(bg)
    for y in range(0, H, 4 * z):
        d.line([(0, y), (W, y)], fill=(44, 33, 36), width=2)
    bg.alpha_composite(sheet.resize((sheet.width * z, sheet.height * z), Image.NEAREST), (250, 0))
    for i, lb in enumerate(labels):
        d.text((12, i * CELL * z + CELL * z // 2 - 6), lb, fill=(230, 220, 240))
    bg.save(os.path.join(OUT_DIR, name))


if __name__ == "__main__":
    sheet = build_sheet(GUEST_A)
    sheet.save(os.path.join(OUT_DIR, "char_v2_guest_a.png"))
    preview(sheet, "char_v2_guest_a_preview.png")
    print("ok")
