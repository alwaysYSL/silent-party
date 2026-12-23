#!/usr/bin/env python3
"""
SILENT PARTY - generator karakter v2 (gaya Party Hard).

Proporsi diukur langsung dari tangkapan layar referensi (pria baju cyan, tinggi 50 px
layar) lalu dipetakan ke grid 0,5x -> figur 25 px dalam sel 32x32 (y 4..28):
  kepala 5 px (20%) | baju 7 px (28%) | sabuk 1 px (4%) | celana 10 px (40%) | sepatu 2 px (8%)
  lebar: rambut 4 px, baju 5 px termasuk lengan, celana 4 px, tiap kaki 1 px bercelah 2 px.
  Tinggi : lebar baju = 5 : 1 (figur kurus dan jangkung).

Ciri wajib (mengikuti referensi):
- Tanpa outline, tanpa wajah. Pandangan 3/4: rambut menumpuk di sisi belakang kepala,
  blok kulit wajah di sisi depan, kepala bergeser ke sisi depan badan.
- Kerah V sempit 1 px (kulit) menyambung dari dagu.
- Lengan 1 px menempel badan. Hanya lengan belakang yang dipisah garis gelap di
  bagian bawah; tangan menjorok keluar setinggi pinggul.
- Sabuk hanya terlihat di tengah, pinggul menyatu 4 baris lalu kaki tipis terpisah.
- Sepatu 2x2 px, kiri-kanan terpisah.

Huruf template: H rambut, h kilap rambut, S kulit, s bayangan kulit, T baju,
                R sabuk, P celana, p bayangan celana
"""
import math
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "docs", "art")
os.makedirs(OUT_DIR, exist_ok=True)

CELL = 32
X0 = 11      # kolom kiri template (lebar 9 -> x 11..19). Badan inti x 14..16, lengan x 13 dan x 17.


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


GUEST_A = {
    "skin": (232, 170, 136),
    "hair": (140, 38, 10),
    "top": (126, 226, 230),
    "belt": (206, 44, 36),
    "pants": (240, 172, 96),
    "shoes": (16, 40, 120),
    "sleeve": "long",
}


def palette(spec):
    return {
        "H": spec["hair"], "h": shade(spec["hair"], 1.25),
        "S": spec["skin"], "s": shade(spec["skin"], 0.85),
        "T": spec["top"], "t": shade(spec["top"], 0.86),
        "R": spec["belt"], "P": spec["pants"], "p": shade(spec["pants"], 0.8),
        "F": spec["shoes"], "f": shade(spec["shoes"], 1.4),
        "W": (236, 236, 240), "K": (210, 214, 228), "k": (130, 134, 150),
        "D": shade(spec["top"], 0.25),   # garis gelap pemisah lengan belakang & badan
    }


# kepala: 9 kolom (x 11..19), y 4..8
HEAD = {
    "down": [
        "....hH...",
        "...HHHH..",
        "...HHHH..",
        "...HHSS..",
        "...HSSs..",
    ],
    "up": [
        "....hH...",
        "...HHHH..",
        "...HHHH..",
        "...HHHH..",
        "....HH...",
    ],
    "side": [
        "....hH...",
        "...HHHH..",
        "...HHSS..",
        "...HHSSS.",
        "...HSSs..",
    ],
}
# badan: y 9..21 (2 baris bahu+kerah, 5 baris baju, sabuk, 4 baris pinggul, 1 baris selangkangan)
TORSO = {
    "down": [
        "...TTST..",
        "...TTS...",
        "...TTT...",
        "...TTT...",
        "...TTT...",
        "...TTT...",
        "...TTT...",
        "...RRR...",
        "...PPPP..",
        "...PPPP..",
        "...PPPP..",
        "...PPPP..",
        "...Pp.P..",
    ],
    "up": [
        "...TTTT..",
        "...TTT...",
        "...TTT...",
        "...TTT...",
        "...TTT...",
        "...TTT...",
        "...TTT...",
        "...RRR...",
        "...PPPP..",
        "...PPPP..",
        "...PPPP..",
        "...PPPP..",
        "...P.pP..",
    ],
    "side": [
        "...TTS...",
        "...TTS...",
        "...TTT...",
        "...TTT...",
        "...TTT...",
        "...TTT...",
        "...TTT...",
        "...RRR...",
        "...PPP...",
        "...PPP...",
        "...PPP...",
        "...PPP...",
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


def leg(img, hip, knee, ankle, pal, side=False, back=False):
    """Kaki 1 px (paha+betis) + sepatu 2x2 px yang ujungnya mengarah ke kanan."""
    k = 0.78 if back else 1.0
    pc = shade(pal["P"], k)
    limb(img, hip, knee, pc)
    limb(img, knee, ankle, pc)
    ax, ay = int(math.floor(ankle[0])), int(math.floor(ankle[1]))
    fc, fh = shade(pal["F"], k), shade(pal["f"], k)
    put(img, ax, ay + 1, fc)
    put(img, ax + 1, ay + 1, fh)
    put(img, ax, ay + 2, fc)
    put(img, ax + 1, ay + 2, fc)
    if side:
        put(img, ax + 2, ay + 2, fc)


def arm(img, shoulder, elbow, wrist, hand, pal, spec, dark=False, back=False, sep=False):
    """Lengan 1 px. dark = sisi bayangan. sep = beri bayangan pemisah di kiri (lengan di depan badan)."""
    k = 0.78 if back else 1.0
    tc = shade(pal["t"] if dark else pal["T"], k)
    sc = shade(pal["S"], k)
    sleeve = spec.get("sleeve", "long")
    sep_c = shade(pal["D"], k) if sep else None
    limb(img, shoulder, elbow, tc if sleeve != "none" else sc, sep_c)
    limb(img, elbow, wrist, tc if sleeve == "long" else sc, sep_c)
    for (x, y) in hand:
        put(img, x, y, sc)


# ----------------------------------------------------------------------------- depan / belakang
def pose_front(frame, act):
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
                 kneeL=(14 + sw * 0.5, 23.5 + b * 0.5), kneeR=(17 + sw * 0.5, 23.5 + b * 0.5))
        up_l = [(13 + sw, 10 + b), (12 + sw, 8 + b), (12 + sw, 4 + b)], [(12 + sw, 3 + b)]
        up_r = [(17 + sw, 10 + b), (18 + sw, 8 + b), (18 + sw, 4 + b)], [(18 + sw, 3 + b)]
        dn_l = [(13 + sw, 10 + b), (12 + sw, 13 + b), (12 + sw, 15 + b)], [(11 + sw, 16 + b)]
        dn_r = [(17 + sw, 10 + b), (18 + sw, 13 + b), (18 + sw, 15 + b)], [(19 + sw, 16 + b)]
        L, R = {0: (up_l, up_r), 1: (up_l, dn_r), 2: (up_l, up_r), 3: (dn_l, up_r)}[frame]
        p["armL"], p["handL"] = L
        p["armR"], p["handR"] = R
        p["sepL"] = False
    elif act == "panic":
        o = frame
        p.update(armL=[(13, 10), (12, 8 + o), (12, 4 + o)], handL=[(12, 3 + o)],
                 armR=[(17, 10), (18, 8 + (1 - o)), (18, 4 + (1 - o))], handR=[(18, 3 + (1 - o))],
                 sepL=False)
    elif act == "drink":
        if frame == 0:
            p.update(armR=[(17, 10), (18, 13), (18, 15)], handR=[(17, 15)])
        else:
            p.update(armR=[(17, 10), (18, 12), (18, 10)], handR=[(18, 9)])
    elif act == "stab":
        p.update(armR=[(17, 10), (18, 13), (19, 15)], handR=[(19, 16)])
    return p


def render_front(spec, frame=0, view="down", act="walk"):
    pal = palette(spec)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    p = pose_front(frame, act)
    b, sw = p["bob"], p["sway"]
    leg(img, p["hipL"], p["kneeL"], p["ankL"], pal)
    leg(img, p["hipR"], p["kneeR"], p["ankR"], pal)
    stamp(img, TORSO[view], X0 + sw, 9 + b, pal)
    stamp(img, HEAD[view], X0 + sw, 4 + b, pal)
    if p["sepL"]:    # garis gelap di bawah lengan belakang, sampai menutup ujung sabuk
        for y in range(13, 17):
            put(img, 14 + sw, y + b, pal["D"])
    a, h = p["armL"], p["handL"]
    arm(img, a[0], a[1], a[2], h, pal, spec, dark=True)
    a, h = p["armR"], p["handR"]
    arm(img, a[0], a[1], a[2], h, pal, spec)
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
    {"kF": (16, 23.5), "aF": (17.5, 26), "kB": (14.5, 23.5), "aB": (12.5, 26), "sw": 2},
    {"kF": (15, 23.5), "aF": (15, 26), "kB": (15.5, 23), "aB": (14.5, 25), "sw": 0},
    {"kF": (14.5, 23.5), "aF": (12.5, 26), "kB": (16, 23.5), "aB": (17.5, 26), "sw": -2},
    {"kF": (15.5, 23), "aF": (14.5, 25), "kB": (15, 23.5), "aB": (15, 26), "sw": 0},
]


def render_side(spec, frame=0, act="walk"):
    pal = palette(spec)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    L = SIDE_WALK[frame] if act == "walk" else {"kF": (16, 23.5), "aF": (16, 26), "kB": (14, 23.5), "aB": (14, 26), "sw": 0}
    hip, sw = (15, 21), L["sw"]
    sh = (15, 10)
    if act == "walk":   # lengan belakang
        arm(img, sh, (15 + sw * 0.4, 13), (15 + sw * 0.8, 16), [(15 + sw * 0.9, 17)], pal, spec,
            dark=True, back=True)
    leg(img, hip, L["kB"], L["aB"], pal, side=True, back=True)
    leg(img, hip, L["kF"], L["aF"], pal, side=True)
    stamp(img, TORSO["side"], X0, 9, pal)
    stamp(img, HEAD["side"], X0, 4, pal)
    if act == "stab":
        arm(img, sh, (16, 12), (17, 12), [(18, 12)], pal, spec, sep=True)
        for i in range(1, 4):
            put(img, 18 + i, 12, pal["K"] if i < 3 else pal["k"])
    else:
        arm(img, sh, (15 - sw * 0.4, 13), (15 - sw * 0.8, 16), [(15 - sw * 0.9, 17)], pal, spec, sep=True)
    return img


def render_sit(spec):
    pal = palette(spec)
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    leg(img, (16, 21), (18, 21), (18, 26), pal, side=True, back=True)
    leg(img, (16, 22), (19, 22), (19, 26), pal, side=True)
    stamp(img, TORSO["side"][:10], X0, 13, pal)
    stamp(img, HEAD["side"], X0, 8, pal)
    arm(img, (15, 14), (15, 17), (16.5, 19.5), [(17, 20)], pal, spec, sep=True)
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
