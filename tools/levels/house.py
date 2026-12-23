"""Builder level 1 (rumah pesta) -> data/levels/house.json.
Skala baru: orang 26 px (±1.6 tile), sofa 3 tile, bak mandi 4x2, pintu 2 tile.
Menjalankan skrip ini juga memvalidasi: prop tidak menutup pintu, slot & titik patroli bisa diinjak."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
W, H = 56, 30
g = [['"'] * W for _ in range(H)]


def fill(x0, y0, x1, y1, ch):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            g[y][x] = ch


fill(0, 0, W - 1, 0, 'f'); fill(0, 0, 0, 24, 'f'); fill(W - 1, 0, W - 1, 24, 'f')
fill(0, 25, W - 1, 25, '_'); fill(0, 26, W - 1, 26, 'c'); fill(0, 27, W - 1, 29, '=')
for x in range(0, W, 3):
    g[28][x] = '-'
fill(2, 2, 44, 22, '#')
fill(3, 3, 12, 8, ':')      # kamar mandi
fill(3, 10, 12, 15, ',')    # dapur
fill(3, 17, 12, 21, '.')    # lounge
fill(14, 3, 33, 15, '.')    # ruang tamu
fill(19, 6, 27, 11, 'x')    # lantai dansa
fill(35, 3, 43, 10, '+')    # kamar tidur
fill(35, 12, 43, 21, 'a')   # lorong kanan (parket)
fill(14, 17, 33, 21, '.')   # hall depan
fill(23, 23, 24, 24, 'o')   # jalan setapak batu
doors = [(10, 9), (11, 9), (13, 12), (13, 13), (7, 16), (8, 16), (13, 19), (13, 20),
         (22, 16), (23, 16), (24, 16), (25, 16), (39, 11), (40, 11), (34, 13), (34, 14),
         (34, 19), (34, 20), (23, 22), (24, 22), (44, 16), (44, 17)]
for x, y in doors:
    g[y][x] = 'D'
for x in (5, 6, 9, 10, 17, 18, 29, 30, 38, 39):
    g[22][x] = 'O'          # jendela menyala di fasad depan
rows = [''.join(r) for r in g]

props = [
    # kamar mandi
    ["bathtub", 3, 3], ["bath_mat", 4, 5], ["bath_sink", 8, 3], ["toilet", 11, 3], ["toilet_mat", 11, 4],
    ["plant", 3, 8], ["painting_small", 6, 2],
    # dapur
    ["fridge", 3, 10], ["stove", 5, 10, "trap_stove"], ["counter", 7, 10], ["sink", 8, 10], ["counter_micro", 9, 10],
    ["dining_table", 6, 13], ["cooler", 11, 15], ["plant", 3, 15], ["clock", 5, 9],
    # lounge
    ["tv", 5, 17], ["closet", 10, 17, "container"], ["sofa_tan", 3, 18], ["coffee_table", 5, 19],
    ["armchair", 8, 20], ["plant", 12, 21], ["painting", 3, 16],
    # ruang tamu
    ["bookshelf", 14, 3], ["plant_big", 16, 3], ["speaker", 19, 4, "trap_speaker"], ["dj_booth", 21, 4],
    ["speaker", 25, 4], ["neon_sign", 21, 2], ["sofa_red", 29, 3], ["plant", 33, 3],
    ["bar_counter", 28, 8], ["punch_bowl", 32, 8, "trap_poison"],
    ["stool", 28, 9], ["stool", 29, 9], ["stool", 30, 9], ["stool", 31, 9],
    ["sofa_tan", 14, 6], ["rug_living", 15, 10], ["coffee_table", 16, 11], ["armchair", 31, 13],
    ["floor_lamp", 14, 15], ["plant_big", 26, 14], ["painting", 27, 2],
    # kamar tidur
    ["wardrobe", 35, 3, "wardrobe"], ["bed", 37, 3], ["nightstand", 40, 3], ["fireplace", 41, 3],
    ["rug_bed", 36, 6], ["armchair", 36, 9], ["plant", 43, 9],
    # lorong kanan
    ["phone", 36, 12, "phone"], ["bookshelf", 41, 12], ["sofa_tan", 43, 17], ["armchair_tan", 41, 21],
    ["plant", 35, 21], ["clock", 37, 11],
    # hall depan
    ["rug_hall", 19, 17], ["sofa_green", 15, 17], ["sofa_red", 30, 17], ["floor_lamp", 18, 17],
    ["plant", 14, 21], ["plant", 33, 21], ["banner", 26, 16], ["painting", 19, 16], ["welcome_mat", 23, 21],
    # halaman & depan
    ["tree", 47, 4], ["tree", 52, 9], ["tree_small", 47, 16], ["dumpster", 52, 21, "container"],
    ["bush", 46, 11], ["bush", 53, 3], ["grill", 50, 13], ["cart", 50, 23],
    ["globe_lamp", 3, 23], ["globe_lamp", 41, 23], ["globe_lamp", 45, 2],
    ["lamp_post", 20, 24], ["lamp_post", 27, 24],
    ["bush", 6, 23], ["bush", 11, 23], ["bush", 15, 23], ["bush", 32, 23], ["bush", 36, 23], ["bush", 30, 1],
    ["tree_small", 12, 1], ["tree_small", 38, 1],
]
slots = [
    {"kind": "dance", "rect": [19, 6, 27, 11], "cap": 6, "dur": [8, 16]},
    {"kind": "drink", "cells": [[28, 9], [29, 9], [30, 9], [31, 9]], "cap": 4, "dur": [5, 9]},
    {"kind": "punch", "cells": [[32, 9]], "cap": 1, "dur": [4, 6]},
    {"kind": "talk", "rect": [16, 6, 17, 8], "cap": 3, "dur": [8, 14]},
    {"kind": "talk", "rect": [21, 18, 26, 20], "cap": 4, "dur": [8, 14]},
    {"kind": "talk", "rect": [38, 15, 41, 18], "cap": 3, "dur": [8, 14]},
    {"kind": "talk", "rect": [47, 12, 49, 14], "cap": 3, "dur": [8, 14]},
    {"kind": "talk", "rect": [8, 11, 10, 12], "cap": 2, "dur": [6, 12]},
    {"kind": "sit", "cells": [[14, 6], [14, 7], [14, 8], [29, 3], [30, 3], [31, 3], [31, 13], [3, 18], [3, 19],
                              [3, 20], [8, 20], [15, 17], [16, 17], [17, 17], [30, 17], [31, 17], [32, 17],
                              [36, 9], [43, 17], [43, 18], [43, 19], [41, 21]], "cap": 1, "dur": [8, 16]},
    {"kind": "sit", "cells": [[38, 4], [39, 4]], "cap": 1, "dur": [10, 18]},
    {"kind": "toilet", "cells": [[11, 4]], "cap": 1, "dur": [6, 10]},
    {"kind": "smoke", "cells": [[49, 7], [53, 13], [48, 20], [44, 24], [8, 24]], "cap": 1, "dur": [8, 14]},
]
WARM = [1.0, 0.82, 0.55]
level = {
    "id": "house", "name_key": "LVL_HOUSE", "desc_key": "LVL_HOUSE_DESC",
    "map": rows, "props": props, "slots": slots,
    "npcs": [
        {"kind": "guest", "count": 7},
        {"kind": "party_animal", "count": 1},
        {"kind": "dj", "pos": [22, 3], "variant": "dj"},
        {"kind": "bartender", "pos": [30, 7], "variant": "bartender"},
        {"kind": "bouncer", "variant": "bouncer", "patrol": [[24, 19], [38, 19], [38, 14], [28, 13], [18, 14],
                                                             [8, 19], [24, 19], [24, 24], [49, 22], [49, 10],
                                                             [49, 17], [38, 17]]},
    ],
    "player_spawn": [49, 23],
    "flee_points": [[52, 2], [54, 22], [3, 24], [30, 24], [17, 24], [4, 1]],
    "exit_cells": [[23, 24], [24, 24]],
    "police": {"car_y": 28, "car_stop_x": 24, "entry": [24, 24]},
    # cahaya (additive). scale relatif tekstur glow 128 px; sx/sy opsional untuk bentuk lonjong
    "glows": [
        # lampu ruangan (hangat, lembut)
        {"pos": [24, 8], "color": WARM, "alpha": 0.16, "scale": 3.2},
        {"pos": [24, 19], "color": WARM, "alpha": 0.16, "scale": 2.6},
        {"pos": [7.5, 19], "color": WARM, "alpha": 0.15, "scale": 1.8},
        {"pos": [7.5, 12.5], "color": WARM, "alpha": 0.15, "scale": 1.8},
        {"pos": [7.5, 5.5], "color": [0.8, 0.95, 1.0], "alpha": 0.14, "scale": 1.6},
        {"pos": [39, 6.5], "color": WARM, "alpha": 0.14, "scale": 1.7},
        {"pos": [39, 16.5], "color": WARM, "alpha": 0.14, "scale": 2.0},
        # lantai dansa & DJ
        {"pos": [23, 9], "color": [1.0, 0.25, 0.75], "alpha": 0.32, "scale": 1.8, "pulse": 2.2},
        {"pos": [20, 4], "color": [0.1, 0.85, 1.0], "alpha": 0.35, "scale": 0.8, "pulse": 4.0},
        {"pos": [25.5, 4], "color": [0.6, 0.3, 1.0], "alpha": 0.35, "scale": 0.8, "pulse": 3.0},
        {"pos": [22.5, 3.5], "color": [1.0, 0.3, 0.8], "alpha": 0.3, "scale": 0.6, "pulse": 5.0},
        # TV, perapian, lampu meja
        {"pos": [6.5, 17.5], "color": [0.3, 0.6, 1.0], "alpha": 0.35, "scale": 0.8, "pulse": 7.0},
        {"pos": [42.5, 3.5], "color": [1.0, 0.5, 0.15], "alpha": 0.45, "scale": 1.1, "pulse": 9.0},
        {"pos": [40.5, 2.5], "color": [1.0, 0.85, 0.5], "alpha": 0.35, "scale": 0.5},
        {"pos": [14.5, 14], "color": [1.0, 0.85, 0.5], "alpha": 0.35, "scale": 0.6},
        {"pos": [18.5, 16], "color": [1.0, 0.85, 0.5], "alpha": 0.35, "scale": 0.6},
        # luar: lampu taman bulat & tiang
        {"pos": [3.5, 22.5], "color": [1.0, 0.85, 0.45], "alpha": 0.6, "scale": 1.3},
        {"pos": [41.5, 22.5], "color": [1.0, 0.85, 0.45], "alpha": 0.6, "scale": 1.3},
        {"pos": [45.5, 1.5], "color": [1.0, 0.85, 0.45], "alpha": 0.6, "scale": 1.3},
        {"pos": [20.5, 22.5], "color": [1.0, 0.9, 0.6], "alpha": 0.5, "scale": 1.4},
        {"pos": [27.5, 22.5], "color": [1.0, 0.9, 0.6], "alpha": 0.5, "scale": 1.4},
        # cahaya jendela jatuh ke rumput
        {"pos": [6, 23.3], "color": WARM, "alpha": 0.28, "scale": 0.6, "sx": 1.6, "sy": 0.7},
        {"pos": [10, 23.3], "color": WARM, "alpha": 0.28, "scale": 0.6, "sx": 1.6, "sy": 0.7},
        {"pos": [18, 23.3], "color": WARM, "alpha": 0.28, "scale": 0.6, "sx": 1.6, "sy": 0.7},
        {"pos": [30, 23.3], "color": WARM, "alpha": 0.28, "scale": 0.6, "sx": 1.6, "sy": 0.7},
        {"pos": [39, 23.3], "color": WARM, "alpha": 0.28, "scale": 0.6, "sx": 1.6, "sy": 0.7},
        {"pos": [24, 23], "color": WARM, "alpha": 0.3, "scale": 0.7, "sx": 1.4, "sy": 1.0},
    ],
    "targets": "all_counted", "par_time": 300, "stars": [1500, 2600], "music": "music_party",
}

# ----------------------------------------------------------------------------- validasi
meta = json.load(open(os.path.join(ROOT, "assets", "sprites", "props.json")))
tiles = json.load(open(os.path.join(ROOT, "assets", "sprites", "tiles.json")))["defs"]
solid = [[tiles.get(rows[y][x], tiles[" "])["solid"] for x in range(W)] for y in range(H)]
errors = []
for p in props:
    m = meta[p[0]]
    if m["layer"] or not m["solid"]:
        continue
    for dy in range(max(1, m["fh"])):
        for dx in range(max(1, m["fw"])):
            x, y = p[1] + dx, p[2] + dy
            if rows[y][x] == "D":
                errors.append("%s menutup pintu di %d,%d" % (p[0], x, y))
            if solid[y][x] and rows[y][x] not in "#O":
                pass
            solid[y][x] = True
# pintu harus punya tetangga bebas di kedua sisi
for x, y in doors:
    free = [(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if not solid[y + dy][x + dx]]
    if len(free) < 2:
        errors.append("pintu %d,%d terhalang" % (x, y))
for s in slots:
    cells = s.get("cells") or [[x, y] for y in range(s["rect"][1], s["rect"][3] + 1)
                                for x in range(s["rect"][0], s["rect"][2] + 1)]
    for c in cells:
        if solid[c[1]][c[0]]:
            errors.append("slot %s di %s solid" % (s["kind"], c))
for n in level["npcs"]:
    for pt in n.get("patrol", []) + ([n["pos"]] if "pos" in n else []):
        if solid[int(pt[1])][int(pt[0])]:
            errors.append("titik NPC %s solid" % pt)
for pt in level["flee_points"] + [level["player_spawn"]] + level["exit_cells"]:
    if solid[pt[1]][pt[0]]:
        errors.append("titik %s solid" % pt)
if errors:
    print("\n".join(errors))
    sys.exit(1)
with open(os.path.join(ROOT, "data", "levels", "house.json"), "w") as f:
    json.dump(level, f, indent=1)
print("house.json OK")
