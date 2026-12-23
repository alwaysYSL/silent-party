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


spots = [(21, 8, "dance", 1), (23, 9, "dance", 3), (25, 7, "dance", 0), (20, 10, "dance", 2), (26, 10, "dance", 1),
         (29, 9, "drink", 1), (16, 7, "walk_down", 0), (17, 7, "walk_down", 0), (39, 16, "walk_down", 0),
         (48, 13, "walk_up", 0), (11, 4, "sit", 0), (9, 12, "walk_down", 2), (22, 19, "walk_down", 0),
         (25, 19, "walk_up", 0), (15, 17, "sit", 0), (38, 4, "sit", 0)]
for i, (x, y, a, f) in enumerate(spots):
    place_char(ids[i % len(ids)], x, y, a, f, flip=(i % 3 == 0))
place_char("dj", 22, 3, "dance", 0)
place_char("bartender", 30, 7)
place_char("bouncer", 36, 19, "walk_down", 1)
place_char("player", 46, 21, "walk_down", 1, flip=True)
place_char("police", 21, 24, "walk_up", 0)
dead = ch_sprite(ids[20], "dead")
blood = fx.crop(tuple(fxm["blood_1"][:2]) + (fxm["blood_1"][0] + fxm["blood_1"][2], fxm["blood_1"][1] + fxm["blood_1"][3]))
img.alpha_composite(blood.resize((24, 24), Image.NEAREST), (32 * T + 4, 13 * T))
img.alpha_composite(dead, (32 * T - 4, 12 * T - 6))
car = prop_img("police_car")
draw.append((28 * T + 16, car, 30 * T, 28 * T + 16 - car.height + 8))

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
img.crop((13 * T, 1 * T, 35 * T, 17 * T)).resize((22 * T * 3, 16 * T * 3), Image.NEAREST).save(S("docs", "preview_%s_zoom.png" % lid))
print(out)
