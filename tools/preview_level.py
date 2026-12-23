"""Render pratinjau statis level (tanpa engine) -> docs/preview_<id>.png.
Berguna untuk mengecek layout map/prop saat mengedit JSON level."""
import json, os, random, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = lambda *p: os.path.join(ROOT, *p)
lid = sys.argv[1] if len(sys.argv) > 1 else "house"
lv = json.load(open(S("data", "levels", lid + ".json")))
tm = json.load(open(S("assets", "sprites", "tiles.json")))
pm = json.load(open(S("assets", "sprites", "props.json")))
cm = json.load(open(S("assets", "sprites", "characters.json")))
tiles = Image.open(S("assets", "sprites", "tiles.png")); props = Image.open(S("assets", "sprites", "props.png"))
chars = Image.open(S("assets", "sprites", "characters.png"))
rows = lv["map"]; H = len(rows); W = len(rows[0]); T = 16; pr = tm["per_row"]
img = Image.new("RGBA", (W * T, H * T))
def tile(i): return tiles.crop(((i % pr) * T, (i // pr) * T, (i % pr) * T + T, (i // pr) * T + T))
for y, row in enumerate(rows):
    for x, ch in enumerate(row):
        d = tm["defs"].get(ch, tm["defs"][" "]); v = d["variants"]; i = v[(x * 7 + y * 13) % len(v)]
        if ch == "#" and y + 1 < H and rows[y + 1][x] not in "# ": i = tm["wall_front"]
        img.alpha_composite(tile(i), (x * T, y * T))
draw = []
for p in lv["props"]:
    m = pm[p[0]]; rx, ry, rw, rh = m["rect"]; fw, fh = max(1, m["fw"]), max(1, m["fh"])
    bx = (p[1] + fw / 2) * T; by = (p[2] + fh) * T
    draw.append((by, props.crop((rx, ry, rx + rw, ry + rh)), int(bx - rw / 2), int(by - rh)))
rnd = random.Random(3); ids = cm["guest_ids"]; cell = cm["cell"]
def ch_sprite(vid, anim="walk_down", f=0):
    ox, oy = cm["variants"][vid]; r, c0, _ = cm["anims"][anim]
    return chars.crop((ox + (c0 + f) * cell, oy + r * cell, ox + (c0 + f + 1) * cell, oy + (r + 1) * cell))
spots = [(22, 8, "dance"), (24, 9, "dance"), (26, 7, "dance"), (20, 10, "dance"), (30, 9, "drink"), (16, 6, None),
         (17, 6, None), (39, 16, None), (49, 13, None), (11, 4, "sit"), (8, 11, None)]
for i, (x, y, a) in enumerate(spots):
    sp = ch_sprite(ids[i], a or "walk_down", 1 if a == "dance" else 0)
    draw.append(((y + 0.5) * T + 4, sp, int((x + .5) * T - 12), int((y + .5) * T + 4 - 23)))
for vid, (x, y), a in (("dj", (22.5, 3), "dance"), ("bartender", (30, 7), None), ("bouncer", (24, 19), None),
                      ("player", (49, 23), None), ("party_animal", (25, 10), "dance")):
    sp = ch_sprite(vid, a or "walk_down")
    draw.append(((y + .5) * T + 4, sp, int((x + .5) * T - 12), int((y + .5) * T + 4 - 23)))
dead = ch_sprite(ids[12], "dead"); draw.append((0, dead, 33 * T, 19 * T))
for _, im, x, y in sorted(draw, key=lambda d: d[0]):
    img.alpha_composite(im, (x, y))
# tint malam
px = img.load()
for y in range(img.height):
    for x in range(img.width):
        r, g, b, a = px[x, y]; px[x, y] = (int(r * .84), int(g * .8), int(b * .96), 255)
out = S("docs", "preview_%s.png" % lid)
img.resize((img.width * 2, img.height * 2), Image.NEAREST).save(out); print(out, img.size)
