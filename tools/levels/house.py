"""Builder level 1 (rumah pesta) -> data/levels/house.json.

Versi padat: rumah 34x19 tile (sebelumnya 43x21), 20 target + bouncer, furnitur rapat,
sampah pesta di lantai. Skrip ini memvalidasi:
  - prop tidak menimpa pintu, dinding, atau prop lain
  - slot aktivitas, titik patroli, spawn, titik kabur bisa diinjak
  - semua titik di atas terhubung (bisa dicapai dari spawn pemain)
"""
import json
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
W, H = 46, 28
g = [['"'] * W for _ in range(H)]


def fill(x0, y0, x1, y1, ch):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            g[y][x] = ch


# pagar + jalan
fill(0, 0, W - 1, 0, 'f'); fill(0, 0, 0, 22, 'f'); fill(W - 1, 0, W - 1, 22, 'f')
fill(0, 23, W - 1, 23, '_'); fill(0, 24, W - 1, 24, 'c'); fill(0, 25, W - 1, 27, '=')
for x in range(0, W, 3):
    g[26][x] = '-'
# rumah (dinding luar x1..34, y2..20)
fill(1, 2, 34, 20, '#')
fill(2, 3, 8, 7, ':')       # kamar mandi
fill(2, 9, 8, 13, ',')      # dapur
fill(2, 15, 8, 19, '.')     # lounge
fill(10, 3, 24, 13, '.')    # ruang tamu
fill(13, 6, 19, 9, 'x')     # lantai dansa
fill(10, 15, 24, 19, '.')   # hall depan
fill(26, 3, 33, 9, '+')     # kamar tidur
fill(26, 11, 33, 19, 'a')   # lorong kanan
fill(17, 21, 18, 22, 'o')   # jalan setapak
doors = [(5, 8), (6, 8), (9, 10), (9, 11), (5, 14), (6, 14), (9, 16), (9, 17),
         (16, 14), (17, 14), (18, 14), (25, 11), (25, 12), (29, 10), (30, 10),
         (25, 16), (25, 17), (17, 20), (18, 20), (34, 15), (34, 16)]
for x, y in doors:
    g[y][x] = 'D'
for x in (3, 4, 7, 12, 13, 22, 23, 28, 29, 32):
    g[20][x] = 'O'          # jendela menyala di fasad
rows = [''.join(r) for r in g]

props = [
    # --- kamar mandi (x2..8, y3..7)
    ["bathtub", 2, 3], ["bath_mat", 2, 5], ["bath_sink", 6, 3], ["toilet", 8, 3], ["toilet_mat", 8, 4],
    ["plant", 2, 7], ["painting_small", 4, 2], ["plant", 8, 7],
    # --- dapur (x2..8, y9..13)
    ["fridge", 2, 9], ["sink", 4, 9], ["stove", 7, 9, "trap_stove"],
    ["dining_table", 3, 11], ["cooler", 7, 13], ["plant", 2, 13], ["clock", 3, 8], ["pizza_box", 6, 11],
    # --- lounge (x2..8, y15..19)
    ["tv", 2, 15], ["closet", 7, 15, "container"], ["sofa_tan", 2, 17], ["coffee_table", 4, 18],
    ["armchair", 7, 19], ["painting", 3, 14], ["balloons", 8, 18],
    # --- ruang tamu (x10..24, y3..13), lantai dansa x13..19 y6..9
    ["bookshelf", 10, 3], ["plant_big", 12, 3], ["speaker", 14, 4, "trap_speaker"], ["dj_booth", 15, 4],
    ["speaker", 18, 4], ["neon_sign", 15, 2], ["streamer", 11, 2], ["streamer", 19, 2],
    ["sofa_red", 21, 3], ["plant", 24, 3], ["balloons2", 20, 3],
    ["bar_counter", 20, 7], ["punch_bowl", 24, 7, "trap_poison"], ["keg", 24, 6],
    ["stool", 20, 8], ["stool", 21, 8], ["stool", 22, 8], ["stool", 23, 8],
    ["sofa_tan", 10, 5], ["rug_living", 10, 10], ["coffee_table", 11, 11], ["armchair", 13, 12],
    ["floor_lamp", 10, 13], ["plant_big", 22, 12], ["armchair_tan", 20, 12], ["balloons", 12, 9],
    ["pizza_box", 15, 11], ["balloons2", 24, 10],
    # --- hall depan (x10..24, y15..19)
    ["rug_hall", 12, 15], ["sofa_green", 10, 15], ["sofa_red", 22, 15], ["floor_lamp", 13, 15],
    ["armchair", 12, 19], ["armchair_tan", 21, 19], ["plant", 10, 19], ["plant", 24, 19],
    ["banner", 19, 14], ["streamer", 11, 14], ["welcome_mat", 17, 19], ["balloons", 15, 19], ["balloons2", 20, 19],
    # --- kamar tidur (x26..33, y3..9)
    ["wardrobe", 26, 3, "wardrobe"], ["bed", 28, 3], ["fireplace", 31, 3], ["rug_bed", 27, 6],
    ["armchair", 26, 9], ["plant", 33, 9], ["painting_small", 27, 2],
    # --- lorong kanan (x26..33, y11..19)
    ["phone", 26, 11, "phone"], ["bookshelf", 32, 11], ["sofa_tan", 33, 17], ["armchair_tan", 31, 19],
    ["plant", 26, 19], ["clock", 28, 10], ["painting", 30, 10], ["balloons", 27, 15],
    # --- halaman timur & depan
    ["tree", 37, 3], ["tree", 42, 8], ["tree_small", 37, 14], ["dumpster", 42, 20, "container"],
    ["bush", 36, 9], ["bush", 43, 2], ["grill", 40, 12], ["keg", 41, 12], ["cart", 38, 21],
    ["globe_lamp", 2, 21], ["globe_lamp", 33, 21], ["globe_lamp", 39, 6],
    ["lamp_post", 15, 22], ["lamp_post", 20, 22],
    ["bush", 5, 21], ["bush", 9, 21], ["bush", 12, 21], ["bush", 23, 21], ["bush", 27, 21], ["bush", 30, 21],
]

slots = [
    {"kind": "dance", "rect": [13, 6, 19, 9], "cap": 9, "dur": [8, 16]},
    {"kind": "drink", "cells": [[20, 8], [21, 8], [22, 8], [23, 8]], "cap": 4, "dur": [5, 9]},
    {"kind": "punch", "cells": [[24, 8]], "cap": 1, "dur": [4, 6]},
    {"kind": "talk", "rect": [11, 6, 12, 8], "cap": 3, "dur": [8, 14]},
    {"kind": "talk", "rect": [14, 16, 21, 18], "cap": 6, "dur": [8, 14]},
    {"kind": "talk", "rect": [28, 13, 31, 16], "cap": 4, "dur": [8, 14]},
    {"kind": "talk", "rect": [38, 10, 40, 11], "cap": 3, "dur": [8, 14]},
    {"kind": "talk", "rect": [5, 11, 7, 12], "cap": 3, "dur": [6, 12]},
    {"kind": "talk", "rect": [4, 16, 6, 17], "cap": 2, "dur": [6, 12]},
    {"kind": "talk", "rect": [27, 7, 30, 8], "cap": 2, "dur": [6, 12]},
    {"kind": "talk", "rect": [20, 10, 22, 11], "cap": 3, "dur": [6, 12]},
    {"kind": "sit", "cells": [[10, 5], [10, 6], [10, 7], [21, 3], [22, 3], [23, 3], [2, 17], [2, 18], [2, 19],
                              [7, 19], [10, 15], [11, 15], [12, 15], [22, 15], [23, 15], [24, 15], [12, 19],
                              [21, 19], [33, 17], [33, 18], [33, 19], [31, 19], [26, 9], [13, 12], [20, 12]],
     "cap": 1, "dur": [8, 16]},
    {"kind": "sit", "cells": [[29, 4], [30, 4]], "cap": 1, "dur": [10, 18]},
    {"kind": "toilet", "cells": [[8, 4]], "cap": 1, "dur": [6, 10]},
    {"kind": "smoke", "cells": [[36, 2], [43, 13], [40, 19], [36, 22], [3, 22]], "cap": 1, "dur": [8, 14]},
]

WARM = [1.0, 0.82, 0.55]
WIN = {"color": WARM, "alpha": 0.28, "scale": 0.5, "sx": 1.6, "sy": 0.7}
level = {
    "id": "house", "name_key": "LVL_HOUSE", "desc_key": "LVL_HOUSE_DESC",
    "map": rows, "props": props, "slots": slots,
    "litter": {"count": 90, "dance_confetti": 14, "seed": 7},
    "npcs": [
        {"kind": "guest", "count": 16},
        {"kind": "party_animal", "count": 2},
        {"kind": "dj", "pos": [16, 3], "variant": "dj"},
        {"kind": "bartender", "pos": [21, 6], "variant": "bartender"},
        {"kind": "bouncer", "variant": "bouncer", "patrol": [[17, 17], [29, 17], [29, 12], [22, 11], [12, 12],
                                                             [5, 17], [17, 17], [17, 22], [41, 21], [40, 9],
                                                             [38, 16], [30, 15]]},
    ],
    "player_spawn": [41, 17],
    "flee_points": [[43, 1], [44, 22], [2, 22], [25, 22], [12, 22], [4, 1]],
    "exit_cells": [[17, 21], [18, 21]],
    "police": {"car_y": 26, "car_stop_x": 17, "entry": [17, 21]},
    "glows": [
        {"pos": [17, 8], "color": WARM, "alpha": 0.16, "scale": 2.4},
        {"pos": [17, 17], "color": WARM, "alpha": 0.16, "scale": 1.9},
        {"pos": [5, 17], "color": WARM, "alpha": 0.15, "scale": 1.3},
        {"pos": [5, 11], "color": WARM, "alpha": 0.15, "scale": 1.3},
        {"pos": [5, 5], "color": [0.8, 0.95, 1.0], "alpha": 0.14, "scale": 1.2},
        {"pos": [29.5, 6], "color": WARM, "alpha": 0.14, "scale": 1.3},
        {"pos": [29.5, 15], "color": WARM, "alpha": 0.14, "scale": 1.5},
        {"pos": [16, 7.5], "color": [1.0, 0.25, 0.75], "alpha": 0.32, "scale": 1.5, "pulse": 2.2},
        {"pos": [14, 4], "color": [0.1, 0.85, 1.0], "alpha": 0.35, "scale": 0.7, "pulse": 4.0},
        {"pos": [18, 4], "color": [0.6, 0.3, 1.0], "alpha": 0.35, "scale": 0.7, "pulse": 3.0},
        {"pos": [16, 3.5], "color": [1.0, 0.3, 0.8], "alpha": 0.3, "scale": 0.5, "pulse": 5.0},
        {"pos": [3.5, 15.5], "color": [0.3, 0.6, 1.0], "alpha": 0.35, "scale": 0.7, "pulse": 7.0},
        {"pos": [32.5, 3.5], "color": [1.0, 0.5, 0.15], "alpha": 0.45, "scale": 0.9, "pulse": 9.0},
        {"pos": [10, 12.5], "color": [1.0, 0.85, 0.5], "alpha": 0.35, "scale": 0.5},
        {"pos": [13, 14.5], "color": [1.0, 0.85, 0.5], "alpha": 0.35, "scale": 0.5},
        {"pos": [2.5, 20.5], "color": [1.0, 0.85, 0.45], "alpha": 0.6, "scale": 1.1},
        {"pos": [33.5, 20.5], "color": [1.0, 0.85, 0.45], "alpha": 0.6, "scale": 1.1},
        {"pos": [39.5, 5.5], "color": [1.0, 0.85, 0.45], "alpha": 0.6, "scale": 1.1},
        {"pos": [15.5, 20.5], "color": [1.0, 0.9, 0.6], "alpha": 0.5, "scale": 1.2},
        {"pos": [20.5, 20.5], "color": [1.0, 0.9, 0.6], "alpha": 0.5, "scale": 1.2},
        {"pos": [17.5, 21], "color": WARM, "alpha": 0.3, "scale": 0.6, "sx": 1.4, "sy": 1.0},
    ] + [dict(WIN, pos=[x, 21.3]) for x in (3.5, 7, 12.5, 22.5, 28.5, 32)],
    "targets": "all_counted", "par_time": 300, "stars": [2500, 4200], "music": "music_party",
}

# ----------------------------------------------------------------------------- validasi
meta = json.load(open(os.path.join(ROOT, "assets", "sprites", "props.json")))
tiles = json.load(open(os.path.join(ROOT, "assets", "sprites", "tiles.json")))["defs"]
solid = [[tiles.get(rows[y][x], tiles[" "])["solid"] for x in range(W)] for y in range(H)]
occupied = {}
errors = []
for p in props:
    m = meta[p[0]]
    if m["layer"]:
        continue
    for dy in range(max(1, m["fh"])):
        for dx in range(max(1, m["fw"])):
            x, y = p[1] + dx, p[2] + dy
            if rows[y][x] == "D":
                errors.append("%s menutup pintu di %d,%d" % (p[0], x, y))
            if rows[y][x] in "#O f":
                errors.append("%s menimpa dinding/pagar di %d,%d" % (p[0], x, y))
            if (x, y) in occupied:
                errors.append("%s menimpa %s di %d,%d" % (p[0], occupied[(x, y)], x, y))
            occupied[(x, y)] = p[0]
            if m["solid"]:
                solid[y][x] = True
points = {}
for s in slots:
    cells = s.get("cells") or [[x, y] for y in range(s["rect"][1], s["rect"][3] + 1)
                                for x in range(s["rect"][0], s["rect"][2] + 1)]
    for c in cells:
        points["slot %s %s" % (s["kind"], c)] = c
for n in level["npcs"]:
    for pt in n.get("patrol", []) + ([n["pos"]] if "pos" in n else []):
        points["npc %s" % pt] = [int(pt[0]), int(pt[1])]
for pt in level["flee_points"] + level["exit_cells"]:
    points["titik %s" % pt] = pt
points["entry"] = level["police"]["entry"]
start = tuple(level["player_spawn"])
seen = {start}
q = deque([start])
while q:
    x, y = q.popleft()
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        n = (x + dx, y + dy)
        if 0 <= n[0] < W and 0 <= n[1] < H and n not in seen and not solid[n[1]][n[0]]:
            seen.add(n)
            q.append(n)
for name, c in points.items():
    if solid[c[1]][c[0]]:
        errors.append("%s solid" % name)
    elif (c[0], c[1]) not in seen:
        errors.append("%s tidak terjangkau" % name)
for x, y in doors:
    if (x, y) not in seen:
        errors.append("pintu %d,%d tidak terjangkau" % (x, y))
if errors:
    print("\n".join(errors))
    sys.exit(1)
with open(os.path.join(ROOT, "data", "levels", "house.json"), "w") as f:
    json.dump(level, f, indent=1)
print("house.json OK  (%dx%d, %d prop, %d slot)" % (W, H, len(props), len(slots)))
print("\n".join(rows))
