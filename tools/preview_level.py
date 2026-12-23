"""Render pratinjau statis level -> docs/preview_<id>.png.
Meniru urutan render di game (scripts/systems/level.gd):
  tile lantai/dinding (autotile + muka dinding) -> AO -> karpet -> dekor dinding
  -> prop & karakter (y-sort) -> modulate malam -> cahaya additive -> vignette."""
import json
import math
import os
import random
import sys

from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = lambda *p: os.path.join(ROOT, *p)
lid = sys.argv[1] if len(sys.argv) > 1 else "house"
lv = json.load(open(S("data", "levels", lid + ".json")))
tm = json.load(open(S("assets", "sprites", "tiles.json")))
pm = json.load(open(S("assets", "sprites", "props.json")))
cm = json.load(open(S("assets", "sprites", "characters.json")))
tiles = Image.open(S("assets", "sprites", "tiles.png"))
props = Image.open(S("assets", "sprites", "props.png"))
chars = Image.open(S("assets", "sprites", "characters.png"))
glow = Image.open(S("assets", "sprites", "glow.png"))
vign = Image.open(S("assets", "sprites", "vignette.png"))
fxm = json.load(open(S("assets", "sprites", "fx.json")))
fx = Image.open(S("assets", "sprites", "fx.png"))
rows = lv["map"]
H, W, T, pr = len(rows), len(rows[0]), 16, tm["per_row"]
defs = tm["defs"]
WALLS = "#O"


def tile_img(i):
    return tiles.crop(((i % pr) * T, (i // pr) * T, (i % pr) * T + T, (i // pr) * T + T))


def ch(x, y):
    if 0 <= y < H and 0 <= x < W:
        return rows[y][x]
    return " "


def wall_tile_index(x, y):
    """Logika autotile dinding yang sama dengan level.gd."""
    mask = 0
    for bit, (dx, dy) in ((1, (0, -1)), (2, (1, 0)), (4, (0, 1)), (8, (-1, 0))):
        n = ch(x + dx, y + dy)
        if n not in WALLS and n != " ":
            mask |= bit
    below = ch(x, y + 1)
    if below not in WALLS and below != " ":
        outdoor = defs.get(below, defs[" "])["outdoor"]
        if ch(x, y) == "O" and outdoor:
            return tm["wall_window"]
        return (tm["wall_face_out"] if outdoor else tm["wall_face_in"])[mask & ~4]
    return tm["wall_top"][mask]


def ao_key(x, y):
    if ch(x, y) in WALLS or defs.get(ch(x, y), defs[" "])["outdoor"] or defs.get(ch(x, y), defs[" "])["solid"]:
        return None
    k = ""
    if ch(x, y - 1) in WALLS:
        k += "n"
    if ch(x - 1, y) in WALLS:
        k += "w"
    if ch(x + 1, y) in WALLS:
        k += "e"
    return k if k in tm["ao"] else None


img = Image.new("RGBA", (W * T, H * T), (0, 0, 0, 255))
for y in range(H):
    for x in range(W):
        c = ch(x, y)
        if c in WALLS:
            i = wall_tile_index(x, y)
        else:
            v = defs.get(c, defs[" "])["variants"]
            i = v[(x * 7 + y * 13) % len(v)]
        img.alpha_composite(tile_img(i), (x * T, y * T))
for y in range(H):
    for x in range(W):
        k = ao_key(x, y)
        if k:
            img.alpha_composite(tile_img(tm["ao"][k]), (x * T, y * T))


def prop_img(name):
    r = pm[name]["rect"]
    return props.crop((r[0], r[1], r[0] + r[2], r[1] + r[3]))


draw = []
for p in lv["props"]:
    m = pm[p[0]]
    im = prop_img(p[0])
    fw, fh = max(1, m["fw"]), max(1, m["fh"])
    pad = m.get("shadow_pad", 0)
    if m["layer"] == "floor":
        img.alpha_composite(im, (p[1] * T, p[2] * T))
    elif m["layer"] == "wall":
        bx = (p[1] + fw / 2) * T
        img.alpha_composite(im, (int(bx - im.width / 2), (p[2] + 1) * T - 2 - im.height))
    else:
        bx = (p[1] + fw / 2) * T
        by = (p[2] + fh) * T
        draw.append((by, im, int(bx - (im.width - pad) / 2), int(by - (im.height - pad))))

cell = cm["cell"]


def ch_sprite(vid, anim="walk_down", f=0, flip=False):
    ox, oy = cm["variants"][vid]
    r, c0, _ = cm["anims"][anim]
    s = chars.crop((ox + (c0 + f) * cell, oy + r * cell, ox + (c0 + f + 1) * cell, oy + (r + 1) * cell))
    return s.transpose(Image.FLIP_LEFT_RIGHT) if flip else s


shadow_r = fxm["shadow"]
shadow = fx.crop((shadow_r[0], shadow_r[1], shadow_r[0] + shadow_r[2], shadow_r[1] + shadow_r[3]))
rnd = random.Random(5)
ids = cm["guest_ids"]


def place_char(vid, tx, ty, anim="walk_down", f=0, flip=False):
    px, py = (tx + 0.5) * T, (ty + 0.5) * T + 4
    img.alpha_composite(shadow, (int(px - shadow.width / 2), int(py - 3)))
    draw.append((py, ch_sprite(vid, anim, f, flip), int(px - 16), int(py - 30)))


# litter (sama dengan level.gd: seed deterministik, distribusi mirip)
lit = lv.get("litter", {})
lr = random.Random(lit.get("seed", 1))
lnames = sorted(k for k in fxm if k.startswith("litter_") and k != "litter_confetti")
solid_cells = set()
for p in lv["props"]:
    m = pm[p[0]]
    if m["layer"] == "" and m["solid"]:
        for dy in range(max(1, m["fh"])):
            for dx in range(max(1, m["fw"])):
                solid_cells.add((p[1] + dx, p[2] + dy))


def fx_img(n):
    r = fxm[n]
    return fx.crop((r[0], r[1], r[0] + r[2], r[1] + r[3]))


placed = conf = 0
while placed < lit.get("count", 0) or conf < lit.get("dance_confetti", 0):
    x, y = lr.randint(1, W - 2), lr.randint(1, H - 2)
    c = ch(x, y)
    d = defs.get(c, defs[" "])
    if d["solid"] or (x, y) in solid_cells or c == "D":
        continue
    px, py = x * T + 8 + lr.uniform(-6, 6), y * T + 8 + lr.uniform(-6, 6)
    if c == "x":
        if conf < lit.get("dance_confetti", 0):
            im = fx_img("litter_confetti"); img.alpha_composite(im, (int(px - im.width / 2), int(py - im.height / 2))); conf += 1
        continue
    if placed >= lit.get("count", 0) or (d["outdoor"] and (lr.random() > 0.12 or c in "=-c")):
        continue
    im = fx_img(lr.choice(lnames)); img.alpha_composite(im, (int(px - im.width / 2), int(py - im.height / 2))); placed += 1

# NPC di slot aktivitas (seperti saat game berjalan)
rnd = random.Random(3)
gi = 0
anims = {"dance": ("dance", None), "drink": ("drink", 1), "punch": ("drink", 0), "sit": ("sit", 0),
         "toilet": ("sit", 0), "talk": ("walk_down", 0), "smoke": ("walk_down", 0)}
budget = {"dance": 7, "drink": 3, "sit": 5, "talk": 2, "toilet": 1, "smoke": 1, "punch": 1}
used = {}
for sl in lv["slots"]:
    cells = sl.get("cells") or [[x, y] for y in range(sl["rect"][1], sl["rect"][3] + 1)
                                for x in range(sl["rect"][0], sl["rect"][2] + 1)]
    k = sl["kind"]
    n = min(len(cells), budget[k] if k not in ("talk",) else 2) - used.get(k, 0) if k in ("sit", "dance") else min(len(cells), budget[k])
    for c in rnd.sample(cells, max(0, n)):
        a, f = anims[k]
        oy = 5 / 16 if k in ("sit", "toilet") else 0
        place_char(ids[gi % len(ids)], c[0], c[1] + oy, a, f if f is not None else rnd.randrange(4), flip=rnd.random() < 0.5)
        gi += 1
    used[k] = used.get(k, 0) + max(0, n)
place_char("dj", 16, 3, "dance", 0)
place_char("bartender", 21, 6)
place_char("bouncer", 29, 17, "walk_down", 1)
place_char("player", 40, 16, "stab", 1)
place_char(ids[21], 41.3, 16)
place_char("police", 16, 21.5, "walk_up", 0)
dead = ch_sprite(ids[20], "dead")
blood = fx_img("blood_1")
img.alpha_composite(blood.resize((24, 24), Image.NEAREST), (23 * T + 2, 10 * T + 6))
img.alpha_composite(dead, (23 * T - 6, 10 * T - 4))
car = prop_img("police_car")
draw.append((26 * T + 16, car, 22 * T, 26 * T + 16 - car.height + 8))

for _, im, x, y in sorted(draw, key=lambda d: d[0]):
    img.alpha_composite(im, (x, y))

# modulate malam (CanvasModulate)
mod = (0.92, 0.9, 1.0)
r, g, b, a = img.split()
img = Image.merge("RGBA", (r.point(lambda v: int(v * mod[0])), g.point(lambda v: int(v * mod[1])),
                           b.point(lambda v: int(v * mod[2])), a))
# cahaya additive
light = Image.new("RGB", img.size, (0, 0, 0))
for gdef in lv.get("glows", []):
    sc = gdef["scale"]
    sx, sy = gdef.get("sx", 1.0), gdef.get("sy", 1.0)
    w, h = max(2, int(128 * sc * sx)), max(2, int(128 * sc * sy))
    gm = glow.resize((w, h), Image.BILINEAR).split()[3]
    col = tuple(int(255 * c * gdef.get("alpha", 0.45)) for c in gdef["color"])
    layer = Image.new("RGB", (w, h), col)
    layer = ImageChops.multiply(layer, Image.merge("RGB", (gm, gm, gm)))
    cx, cy = (gdef["pos"][0] + 0.5) * T, (gdef["pos"][1] + 0.5) * T
    tmp = Image.new("RGB", img.size, (0, 0, 0))
    tmp.paste(layer, (int(cx - w / 2), int(cy - h / 2)))
    light = ImageChops.add(light, tmp)
rgb = ImageChops.add(img.convert("RGB"), light)
img = rgb.convert("RGBA")
# vignette layar (ditaruh pada ukuran map penuh)
img.alpha_composite(vign.resize(img.size, Image.BILINEAR))
out = S("docs", "preview_%s.png" % lid)
img.resize((img.width * 2, img.height * 2), Image.NEAREST).save(out)
# tampilan HP 20:9: kamera 600x270 px dunia (= 2400x1080 layar, skala 4x)
VW, VH = 600, 270
cx, cy = 22 * T, 11 * T
phone = img.crop((cx - VW // 2, cy - VH // 2, cx + VW // 2, cy + VH // 2))
phone.alpha_composite(vign.resize(phone.size, Image.BILINEAR))
um = json.load(open(S("assets", "sprites", "ui.json")))
ui = Image.open(S("assets", "sprites", "ui.png"))


def ui_img(n, scale=1):
    r = um[n]
    im = ui.crop((r[0], r[1], r[0] + r[2], r[1] + r[3]))
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST) if scale != 1 else im


def put_c(im, cxp, cyp):
    phone.alpha_composite(im, (int(cxp - im.width / 2), int(cyp - im.height / 2)))


R, B = VW - 12, VH - 12
for tex, icn, (bx, by) in (("btn_a", "ic_knife", (R - 32, B - 32)), ("btn_i", "ic_hand", (R - 100, B - 24)),
                           ("btn_s", "ic_run", (R - 28, B - 104))):
    put_c(ui_img(tex), bx, by)
    put_c(ui_img(icn, 2), bx, by)
put_c(ui_img("joy_base"), 60, VH - 60)
put_c(ui_img("joy_knob"), 60, VH - 60)
font = Image.open(S("assets", "fonts", "pixel.png"))
fnt = {}
for line in open(S("assets", "fonts", "pixel.fnt")):
    if line.startswith("char id="):
        kv = dict(t.split("=") for t in line.split()[1:])
        fnt[int(kv["id"])] = [int(kv[k]) for k in ("x", "y", "width", "height", "xadvance")]


def text(t, x, y, col, scale=2):
    for chh in t:
        g = fnt.get(ord(chh))
        if not g:
            continue
        gl = font.crop((g[0], g[1], g[0] + max(1, g[2]), g[1] + max(1, g[3]))).resize((max(1, g[2]) * scale, max(1, g[3]) * scale), Image.NEAREST)
        tint = Image.new("RGBA", gl.size, col + (255,))
        tint.putalpha(gl.split()[3])
        sh = Image.new("RGBA", gl.size, (18, 12, 30, 255)); sh.putalpha(gl.split()[3])
        phone.alpha_composite(sh, (x + 1, y + 1)); phone.alpha_composite(tint, (x, y))
        x += g[4] * scale


text("POINTS:", 8, 4, (184, 115, 255)); text("0350", 8 + 7 * 12, 4, (255, 255, 255))
text("  KILLS:", 8, 20, (255, 64, 160)); text("03/20", 8 + 8 * 12, 20, (255, 255, 255))
put_c(ui_img("btn_small"), VW - 23, 21); put_c(ui_img("ic_pause"), VW - 23, 21)
phone.resize((VW * 2, VH * 2), Image.NEAREST).save(S("docs", "preview_%s_phone.png" % lid))
print(out)
