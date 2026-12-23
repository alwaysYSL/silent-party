"""Builder level 1 (rumah pesta). Menghasilkan data/levels/house.json.
Map bisa juga diedit langsung di JSON; skrip ini hanya memudahkan menggambar layout."""
import json, os
W, H = 56, 30
g = [['"'] * W for _ in range(H)]
def fill(x0, y0, x1, y1, ch):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            g[y][x] = ch
# pagar
fill(0, 0, W - 1, 0, 'f'); fill(0, 0, 0, 24, 'f'); fill(W - 1, 0, W - 1, 24, 'f')
# trotoar + jalan
fill(0, 25, W - 1, 25, '_'); fill(0, 26, W - 1, 29, '=')
for x in range(0, W, 3): g[27][x] = '-'
# rumah
fill(2, 2, 44, 22, '#')
fill(3, 3, 12, 8, ':')      # kamar mandi
fill(3, 10, 12, 15, ',')    # dapur
fill(3, 17, 12, 21, '.')    # lounge
fill(14, 3, 33, 15, '.')    # ruang tamu
fill(19, 6, 28, 11, 'x')    # lantai dansa
fill(14, 11, 17, 14, '~')   # karpet
fill(35, 3, 43, 10, '+')    # kamar tidur
fill(35, 12, 43, 21, '.')   # lorong kanan
fill(14, 17, 33, 21, '.')   # hall depan
doors = [(10, 9), (11, 9), (13, 12), (13, 13), (7, 16), (8, 16), (13, 19), (13, 20),
         (22, 16), (23, 16), (24, 16), (25, 16), (39, 11), (40, 11), (34, 13), (34, 14),
         (34, 19), (34, 20), (23, 22), (24, 22), (44, 16), (44, 17)]
for x, y in doors: g[y][x] = 'D'
rows = [''.join(r) for r in g]

props = [
 # kamar mandi
 ["bathtub", 3, 3], ["bath_sink", 7, 3], ["toilet", 12, 3], ["plant", 3, 8],
 # dapur
 ["fridge", 3, 10], ["stove", 4, 10, "trap_stove"], ["counter", 5, 10], ["sink", 6, 10], ["counter", 7, 10],
 ["dining_table", 6, 13], ["plant", 12, 15],
 # lounge
 ["closet", 10, 17, "container"], ["sofa_v", 3, 18], ["coffee_table", 5, 19], ["tv", 4, 21], ["plant", 12, 21],
 # ruang tamu
 ["bookshelf", 14, 3], ["plant", 16, 3], ["speaker", 20, 4, "trap_speaker"], ["dj_booth", 22, 4],
 ["speaker", 25, 4], ["plant", 33, 3], ["bar_counter", 29, 8], ["punch_bowl", 32, 8, "trap_poison"],
 ["sofa_h", 14, 15], ["sofa_h_red", 29, 15], ["armchair", 14, 9], ["coffee_table", 15, 12],
 # kamar tidur
 ["wardrobe", 35, 3, "wardrobe"], ["nightstand", 38, 3], ["bed", 39, 3], ["nightstand", 41, 3],
 ["plant", 43, 3], ["armchair", 36, 9],
 # lorong kanan
 ["phone", 36, 12, "phone"], ["sofa_v", 43, 18], ["armchair", 41, 21], ["plant", 35, 21], ["bookshelf", 41, 12],
 # hall depan
 ["plant", 14, 17], ["plant", 33, 17], ["sofa_h", 16, 21], ["sofa_h_red", 29, 21],
 # halaman
 ["tree", 47, 3], ["tree", 51, 9], ["tree", 47, 15], ["dumpster", 52, 21, "container"], ["bush", 46, 11],
 ["bush", 53, 3], ["grill", 50, 16], ["lamp_post", 45, 23], ["bush", 3, 23], ["bush", 10, 23],
 ["bush", 40, 23], ["lamp_post", 21, 23], ["lamp_post", 26, 23], ["bush", 30, 1],
]
slots = [
 {"kind": "dance", "rect": [19, 6, 28, 11], "cap": 6, "dur": [8, 16]},
 {"kind": "drink", "cells": [[29, 9], [30, 9], [31, 9]], "cap": 3, "dur": [5, 9]},
 {"kind": "punch", "cells": [[32, 9]], "cap": 1, "dur": [4, 6]},
 {"kind": "talk", "rect": [15, 5, 17, 7], "cap": 3, "dur": [8, 14]},
 {"kind": "talk", "rect": [19, 18, 22, 20], "cap": 3, "dur": [8, 14]},
 {"kind": "talk", "rect": [38, 15, 41, 18], "cap": 3, "dur": [8, 14]},
 {"kind": "talk", "rect": [48, 12, 50, 14], "cap": 3, "dur": [8, 14]},
 {"kind": "talk", "rect": [8, 11, 11, 12], "cap": 2, "dur": [6, 12]},
 {"kind": "sit", "cells": [[14, 15], [15, 15], [29, 15], [30, 15], [14, 9], [3, 18], [3, 19], [16, 21], [17, 21],
                           [36, 9], [43, 18], [43, 19], [41, 21]], "cap": 1, "dur": [8, 16]},
 {"kind": "sit", "cells": [[39, 4], [40, 4]], "cap": 1, "dur": [10, 18]},
 {"kind": "toilet", "cells": [[11, 4]], "cap": 1, "dur": [6, 10]},
 {"kind": "smoke", "cells": [[49, 6], [53, 13], [48, 20], [44, 24], [8, 24]], "cap": 1, "dur": [8, 14]},
]
level = {
 "id": "house", "name_key": "LVL_HOUSE", "desc_key": "LVL_HOUSE_DESC",
 "map": rows,
 "props": props,
 "slots": slots,
 "npcs": [
  {"kind": "guest", "count": 7},
  {"kind": "party_animal", "count": 1},
  {"kind": "dj", "pos": [22.5, 3], "variant": "dj"},
  {"kind": "bartender", "pos": [30, 7], "variant": "bartender"},
  {"kind": "bouncer", "variant": "bouncer", "patrol": [[24, 19], [38, 19], [38, 14], [28, 13], [17, 13],
                                                       [8, 19], [24, 19], [24, 24], [49, 22], [49, 10], [46, 17], [38, 17]]}
 ],
 "player_spawn": [49, 23],
 "flee_points": [[52, 2], [52, 23], [3, 24], [27, 24], [18, 24], [4, 1]],
 "exit_cells": [[23, 24], [24, 24]],
 "police": {"car_y": 27.5, "car_stop_x": 24, "entry": [24, 24]},
 "glows": [
  {"pos": [23.5, 8.5], "color": [1.0, 0.2, 0.7], "scale": 4.0, "pulse": 2.0},
  {"pos": [21, 5], "color": [0.0, 0.8, 0.9], "scale": 2.0, "pulse": 4.0},
  {"pos": [26, 5], "color": [0.6, 0.3, 1.0], "scale": 2.0, "pulse": 3.0},
  {"pos": [5, 21.5], "color": [0.2, 0.5, 1.0], "scale": 1.6, "pulse": 0},
  {"pos": [45.5, 22.5], "color": [1.0, 0.9, 0.5], "scale": 2.2, "pulse": 0},
  {"pos": [21.5, 22.5], "color": [1.0, 0.9, 0.5], "scale": 2.2, "pulse": 0},
  {"pos": [26.5, 22.5], "color": [1.0, 0.9, 0.5], "scale": 2.2, "pulse": 0},
  {"pos": [38.5, 3.5], "color": [1.0, 0.8, 0.4], "scale": 1.0, "pulse": 0},
  {"pos": [41.5, 3.5], "color": [1.0, 0.8, 0.4], "scale": 1.0, "pulse": 0}
 ],
 "targets": "all_counted",
 "par_time": 300,
 "stars": [1500, 2600],
 "music": "music_party"
}
out = os.path.join(os.path.dirname(__file__), "..", "..", "data", "levels", "house.json")
with open(out, "w") as f:
    json.dump(level, f, indent=1)
print("\n".join(rows))
