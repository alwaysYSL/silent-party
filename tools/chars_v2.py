#!/usr/bin/env python3
"""
SILENT PARTY - generator karakter v2 (proporsi manusia).

Prinsip desain (mengikuti referensi Party Hard):
- Tinggi figur 28 px dalam sel 32x32, kepala 7 px (~1/4 tinggi), ada leher, bahu lebih
  lebar dari kepala, pinggang menyempit, kaki ~45% tinggi badan.
- Kepala & torso digambar per piksel (template huruf = bagian tubuh).
- Lengan & kaki dirender dari posisi sendi per frame (bahu-siku-tangan, pinggul-lutut-
  pergelangan), jadi semua animasi memakai kerangka yang sama dan tetap proporsional.
- Cahaya dari kiri-atas: sisi kanan setiap bagian memakai warna bayangan.
- Warna dibuat natural (bukan neon jenuh) supaya terasa manusia, bukan mainan.

Huruf template:
  H rambut, h highlight rambut, S kulit, s bayangan kulit, E mata, B alis,
  T baju, t bayangan baju, u highlight baju, G sabuk, P celana, p bayangan celana
"""
import math
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "docs", "art")
os.makedirs(OUT_DIR, exist_ok=True)

CELL = 32
OUTLINE = (22, 17, 28, 255)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


# ----------------------------------------------------------------------------- palet karakter
# Karakter contoh pertama: tamu pria, kemeja teal lengan pendek, chino khaki (mirip referensi).
GUEST_A = {
    "skin": (226, 172, 132),
    "hair": (70, 44, 32),
    "top": (46, 150, 152),
    "pants": (186, 152, 100),
    "belt": (64, 44, 34),
    "shoes": (48, 38, 40),
    "sleeve": "short",      # short | long | none
}


def palette(spec):
    skin, hair, top, pants = spec["skin"], spec["hair"], spec["top"], spec["pants"]
    return {
        "H": hair, "h": shade(hair, 1.45), "S": skin, "s": shade(skin, 0.82),
        "E": (34, 24, 28), "B": shade(hair, 0.8),
        "T": top, "t": shade(top, 0.72), "u": shade(top, 1.22),
        "G": spec["belt"], "P": pants, "p": shade(pants, 0.76),
        "F": spec["shoes"], "f": shade(spec["shoes"], 1.6),
        "W": (236, 236, 240), "K": (205, 210, 225), "k": (120, 124, 140),  # gelas / pisau
        "M": (110, 40, 44),   # mulut terbuka
    }


# ----------------------------------------------------------------------------- template kepala
# Lebar 7 kolom = x 13..19 di sel (tengah x=16). Baris pertama = y 2.
HEAD = {
    "down": [
        "..hHH..",
        ".HHHHH.",
        ".HSSSH.",
        ".BSSBs.",
        ".SESEs.",
        ".SSSSs.",
        "..SSs..",
        "..sSs..",
    ],
    "up": [
        "..hHH..",
        ".HHHHH.",
        ".hHHHH.",
        ".HHHHH.",
        ".SHHHs.",
        ".HHHHH.",
        "..HHH..",
        "..sSs..",
    ],
    "side": [
        "..hHH..",
        ".hHHHH.",
        ".HHHSS.",
        ".HHSBS.",
        ".HSSES.",
        ".sSSSSS",
        "..sSSs.",
        "..sSs..",
    ],
}
HEAD_PANIC_DOWN = [
    "..hHH..",
    ".HHHHH.",
    ".HSSSH.",
    ".BSSBs.",
    ".SESEs.",
    ".SSMSs.",
    "..SMs..",
    "..sSs..",
]

# ----------------------------------------------------------------------------- template torso
# Lebar 9 kolom = x 12..20. Baris pertama = y 10. (lengan TIDAK termasuk)
TORSO = {
    "down": [
        ".uTTsTTt.",
        ".uTTTTTt.",
        ".uTTTTtt.",
        ".TTTTTtt.",
        "..uTTTt..",
        "..TTTTt..",
        "..TTTTt..",
        "..GGGGG..",
        "..PPPPp..",
    ],
    "up": [
        ".TTTTTTt.",
        ".TTTTTTt.",
        ".TTTTTtt.",
        ".TTTTTtt.",
        "..TTTTt..",
        "..TTTTt..",
        "..TTTTt..",
        "..GGGGG..",
        "..PPPPp..",
    ],
    "side": [
        "..uTTTt..",
        "..uTTTTt.",
        "..uTTTTt.",
        "..TTTTTt.",
        "..TTTTt..",
        "..TTTTt..",
        "..tTTTt..",
        "..GGGGG..",
        "..PPPPp..",
    ],
}


def stamp(img, rows, x0, y0, pal):
    px = img.load()
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            x, y = x0 + i, y0 + j
            if 0 <= x < img.width and 0 <= y < img.height:
                px[x, y] = pal[ch] + (255,)


def put(img, x, y, c):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.load()[int(x), int(y)] = tuple(c[:3]) + (255,)


def limb(img, a, b, width, color, shadow, cap=None):
    """Segmen tungkai dari titik a ke b. width 1/2 px; kolom kanan memakai bayangan."""
    (x0, y0), (x1, y1) = a, b
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    for i in range(steps + 1):
        t = i / steps
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t
        xi, yi = int(math.floor(x)), int(math.floor(y))
        put(img, xi, yi, color)
        if width >= 2:
            put(img, xi + 1, yi, shadow)


def leg(img, hip, knee, ankle, pal, spec, back=False, side=False, lift=0):
    """Kaki: paha + betis dari sendi, lalu sepatu. back=True -> kaki belakang (lebih gelap)."""
    k = 0.8 if back else 1.0
    thigh = spec.get("thigh", "pants")
    shin = spec.get("shin", "pants")
    pc, ps = shade(pal["P"], k), shade(pal["p"], k)
    sc, ss = shade(pal["S"], k), shade(pal["s"], k)
    limb(img, hip, knee, 2, pc if thigh == "pants" else sc, ps if thigh == "pants" else ss)
    limb(img, knee, ankle, 2, pc if shin == "pants" else sc, ps if shin == "pants" else ss)
    ax, ay = int(math.floor(ankle[0])), int(math.floor(ankle[1]))
    fc, fh = shade(pal["F"], k), shade(pal["f"], k)
    if side:
        # sepatu tampak samping: memanjang ke depan (kanan)
        put(img, ax, ay + 1, fc)
        put(img, ax + 1, ay + 1, fc)
        put(img, ax + 2, ay + 1, fh)
        put(img, ax + 1, ay, fc)
    else:
        put(img, ax, ay + 1, fh)
        put(img, ax + 1, ay + 1, fc)
        put(img, ax, ay, fc)
        put(img, ax + 1, ay, fc)


def arm(img, shoulder, elbow, hand, pal, spec, back=False, over_body=False):
    k = 0.8 if back else 1.0
    sleeve = spec.get("sleeve", "short")
    tc = shade(pal["T"], k * (0.8 if over_body else 1.0))
    sc = shade(pal["S"], k)
    upper = tc if sleeve in ("short", "long") else sc
    lower = tc if sleeve == "long" else sc
    limb(img, shoulder, elbow, 1, upper, upper)
    limb(img, elbow, hand, 1, lower, lower)
    hx, hy = int(math.floor(hand[0])), int(math.floor(hand[1]))
    put(img, hx, hy, shade(pal["S"], 0.92 * k))
    put(img, hx, hy + 1, shade(pal["s"], k))


def outline(img):
    src = img.copy().load()
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            if src[x, y][3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < img.width and 0 <= ny < img.height and src[nx, ny][3]:
                    px[x, y] = OUTLINE
                    break


# ----------------------------------------------------------------------------- pose
# Semua koordinat dalam piksel sel (x 0..31, y 0..31). Telapak kaki di y=29.
def pose_front(frame=0, view="down", act="walk"):
    """Kembalikan dict pose untuk tampak depan/belakang."""
    bob = 0
    hipL, hipR = (14, 19), (17, 19)
    ankL, ankR = (14, 27), (17, 27)
    kneeL, kneeR = (14, 23), (17, 23)
    shL, shR = (12, 11), (20, 11)
    elL, elR = (12, 15), (20, 15)
    hdL, hdR = (12, 18), (20, 18)
    sway = 0
    if act == "walk":
        if frame == 1:      # kaki kanan diangkat, lengan kiri ke depan
            hipL, hipR = (14, 18), (17, 18)
            ankR, kneeR = (17, 26), (17, 22)
            hdL, hdR = (12, 19), (20, 17)
            bob = -1
        elif frame == 3:
            hipL, hipR = (14, 18), (17, 18)
            ankL, kneeL = (14, 26), (14, 22)
            hdL, hdR = (12, 17), (20, 19)
            bob = -1
    elif act == "dance":
        sway = [0, 1, 0, -1][frame]
        bob = [0, 1, 0, 1][frame]
        kneeL = (14 + sway * 0.5, 23 + bob * 0.5)
        kneeR = (17 + sway * 0.5, 23 + bob * 0.5)
        hipL, hipR = (14 + sway, 19 + bob), (17 + sway, 19 + bob)
        if frame in (0, 2):
            elL, hdL = (10, 9 + bob), (10, 5 + bob)
            elR, hdR = (22, 9 + bob), (22, 5 + bob)
        elif frame == 1:
            elL, hdL = (10, 9 + bob), (11, 5 + bob)
            elR, hdR = (22, 14 + bob), (23, 17 + bob)
        else:
            elL, hdL = (10, 14 + bob), (9, 17 + bob)
            elR, hdR = (22, 9 + bob), (21, 5 + bob)
        shL, shR = (12 + sway, 11 + bob), (20 + sway, 11 + bob)
    elif act == "panic":
        o = frame
        elL, hdL = (10, 9 - o), (11, 5 - o)
        elR, hdR = (22, 9 - (1 - o)), (21, 5 - (1 - o))
    elif act == "drink":
        if frame == 0:
            elR, hdR = (21, 15), (19, 15)
        else:
            elR, hdR = (21, 13), (18, 8)
    elif act == "stab":
        elR, hdR = (21, 15), (22, 20)
    elif act == "sit":
        bob = 4
        hipL, hipR = (14, 23), (17, 23)
        kneeL, kneeR = (14, 25.5), (17, 25.5)
        ankL, ankR = (14, 27), (17, 27)
        shL, shR = (12, 15), (20, 15)
        elL, elR = (12, 19), (20, 19)
        hdL, hdR = (13, 22), (19, 22)
    return {"bob": bob, "sway": sway, "hipL": hipL, "hipR": hipR, "kneeL": kneeL, "kneeR": kneeR,
            "ankL": ankL, "ankR": ankR, "shL": shL, "shR": shR, "elL": elL, "elR": elR,
            "hdL": hdL, "hdR": hdR}


def render_front(spec, frame=0, view="down", act="walk"):
    pal = palette(spec)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    p = pose_front(frame, view, act)
    bob, sway = p["bob"], p["sway"]
    # kaki
    leg(img, p["hipL"], p["kneeL"], p["ankL"], pal, spec)
    leg(img, p["hipR"], p["kneeR"], p["ankR"], pal, spec)
    # torso + kepala
    stamp(img, TORSO[view], 12 + sway, 10 + bob, pal)
    head = HEAD_PANIC_DOWN if (act == "panic" and view == "down") else HEAD[view]
    stamp(img, head, 13 + sway, 2 + bob, pal)
    # lengan (di depan torso pada sisi luar)
    arm(img, p["shL"], p["elL"], p["hdL"], pal, spec)
    arm(img, p["shR"], p["elR"], p["hdR"], pal, spec)
    if act == "drink":
        hx, hy = p["hdR"]
        put(img, hx - 1, hy - 1, pal["W"])
        put(img, hx - 1, hy, pal["K"])
    if act == "stab":
        hx, hy = p["hdR"]
        for i in range(1, 5):
            put(img, hx + (1 if i > 2 else 0), hy + 1 + i, pal["K"] if i < 4 else pal["k"])
    outline(img)
    return img


def render_side(spec, frame=0, act="walk"):
    pal = palette(spec)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    hip = (15.5, 19)
    bob = 0
    # sendi per frame (kaki depan = F, kaki belakang = B), langkah ~6 px
    if act == "walk":
        legs = [
            # contact: F di depan, B di belakang
            {"kF": (17.5, 23), "aF": (19, 27), "kB": (14.5, 23.5), "aB": (12.5, 27)},
            # passing: B melewati, lutut terangkat
            {"kF": (16, 23), "aF": (15.5, 27), "kB": (16.5, 22.5), "aB": (15, 25.5)},
            # contact sebaliknya
            {"kF": (14.5, 23.5), "aF": (12.5, 27), "kB": (17.5, 23), "aB": (19, 27)},
            {"kF": (16.5, 22.5), "aF": (15, 25.5), "kB": (16, 23), "aB": (15.5, 27)},
        ][frame]
        bob = [0, -1, 0, -1][frame]
        swing = [3, 0, -3, 0][frame]
    else:
        legs = {"kF": (16, 23), "aF": (16, 27), "kB": (15, 23), "aB": (15, 27)}
        swing = 0
    sh = (16, 10.5 + bob)
    # lengan belakang (lebih gelap, di balik badan)
    if act == "walk":
        arm(img, sh, (16 + swing * 0.4, 15 + bob), (16 + swing * 0.9, 18 + bob), pal, spec, back=True)
    leg(img, (hip[0], hip[1] + bob), legs["kB"], legs["aB"], pal, spec, back=True, side=True)
    leg(img, (hip[0], hip[1] + bob), legs["kF"], legs["aF"], pal, spec, side=True)
    stamp(img, TORSO["side"], 12, 10 + bob, pal)
    stamp(img, HEAD["side"], 13, 2 + bob, pal)
    if act == "stab":
        arm(img, sh, (18, 13), (21, 13), pal, spec)
        for i in range(1, 5):
            put(img, 21 + i, 13, pal["K"] if i < 4 else pal["k"])
    else:
        arm(img, sh, (16 - swing * 0.4, 15 + bob), (16 - swing * 0.9, 18 + bob), pal, spec, over_body=True)
    outline(img)
    return img


def render_dead(spec):
    idle = render_front(spec, 0, "down", "walk")
    rot = idle.rotate(90, expand=False)          # kepala ke kiri
    out = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    out.alpha_composite(rot, (0, 9))
    return out


# ----------------------------------------------------------------------------- sheet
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
    sheet.alpha_composite(render_front(spec, 0, "down", "sit"), (CELL, CELL * 5))
    sheet.alpha_composite(render_front(spec, 0, "down", "stab"), (CELL * 2, CELL * 5))
    sheet.alpha_composite(render_side(spec, 0, "stab"), (CELL * 3, CELL * 5))
    return sheet


def preview(sheet, name):
    """Lembar pratinjau: semua frame diperbesar 6x di atas lantai kayu gelap + label."""
    z = 6
    labels = ["JALAN DEPAN", "JALAN BELAKANG", "JALAN SAMPING", "JOGET", "MINUM | PANIK", "MATI | DUDUK | TUSUK"]
    W = CELL * 4 * z + 260
    H = CELL * 6 * z
    bg = Image.new("RGBA", (W, H), (34, 26, 30, 255))
    d = ImageDraw.Draw(bg)
    for y in range(0, H, 16 * z // 4):
        d.line([(0, y), (W, y)], fill=(44, 33, 36), width=2)
    big = sheet.resize((sheet.width * z, sheet.height * z), Image.NEAREST)
    bg.alpha_composite(big, (250, 0))
    for i, lb in enumerate(labels):
        d.text((12, i * CELL * z + CELL * z // 2 - 6), lb, fill=(230, 220, 240))
    bg.save(os.path.join(OUT_DIR, name))


if __name__ == "__main__":
    sheet = build_sheet(GUEST_A)
    sheet.save(os.path.join(OUT_DIR, "char_v2_guest_a.png"))
    preview(sheet, "char_v2_guest_a_preview.png")
    print("ok")
