# SILENT PARTY — Arsitektur Sistem v0.1

Dokumen ini engine-agnostic. Nama kelas akan disesuaikan setelah engine dipilih.

## 1. Lapisan sistem
```
┌──────────────────────────────── PRESENTATION ────────────────────────────────┐
│  HUD   TouchControls   Menus   Camera   FXSystem(pool)   AudioDirector       │
└───────────────▲───────────────────────────▲──────────────────────────────────┘
                │ subscribe                 │ subscribe
┌───────────────┴──────────── EVENT BUS (GameEvents) ──────────────────────────┐
│ kill_committed · body_found · body_hidden · trap_armed · trap_triggered      │
│ noise_emitted · npc_state_changed · report_filed · alert_level_changed       │
│ police_arrived · chase_started/ended · player_caught · level_completed       │
└───────▲──────────────▲──────────────▲───────────────▲──────────────▲─────────┘
        │ emit         │ emit         │ emit          │ emit         │ emit
┌───────┴──────┐ ┌─────┴──────┐ ┌─────┴───────┐ ┌─────┴──────┐ ┌─────┴──────┐
│ PlayerSystem │ │ NPCManager │ │ TrapSystem  │ │ PoliceDisp.│ │ LevelDir.  │
│ move/kill/   │ │ FSM, tick  │ │ trap state, │ │ ETA, spawn,│ │ objective, │
│ carry/item   │ │ scheduler  │ │ fire grid   │ │ chase      │ │ win/lose   │
└───────┬──────┘ └─────┬──────┘ └─────┬───────┘ └─────┬──────┘ └─────┬──────┘
        └──────────────┴───── WORLD SERVICES ─────────┴───────────────┘
   PerceptionService (LOS grid raycast, cone test)   SpatialHash (query tetangga)
   Navigation (A* grid / navmesh + flow field untuk FLEE)   StimulusRegistry
   ScoreSystem   SuspicionState (alert global 0–5)   SaveService(JSON)   Pools
```
Aturan: sistem gameplay tidak saling memanggil langsung; komunikasi lintas sistem lewat event bus. Pemanggilan langsung hanya ke World Services (query murni).

## 2. NPC state machine
```
                    stimulus ≥30                 awareness ≥60
   ┌────────┐ ───────────────────► ┌────────────┐ ─────────────► ┌─────────────┐
   │  IDLE  │                      │ SUSPICIOUS │                │ INVESTIGATE │
   │(aktivit│ ◄─────────────────── │  "?" kuning│ ◄───────────── │ "!" kuning  │
   │ pesta) │   decay, memori 10s  └─────┬──────┘  tidak ada apa │ jalan ke    │
   └───┬────┘   habis (alert +1)         │          -apa (10s)   │ lokasi      │
       │                                 │ lihat pembunuhan/     └──────┬──────┘
       │  lihat pembunuhan langsung      │ mayat dari dekat             │ temukan mayat
       ▼                                 ▼                              ▼
   ┌───────────────────────────────── PANIC  "!" merah ─────────────────────────┐
   │  teriak (stimulus radius 5) → pilih: REPORT (ada telepon/exit terjangkau) │
   │                                  atau FLEE (alert ≥4 / pemain menghalangi)│
   └───────────┬─────────────────────────────────────────────┬─────────────────┘
               ▼                                             ▼
        ┌────────────┐  sampai telepon (3 dtk bicara)  ┌──────────┐
        │   REPORT   │ ──────► emit report_filed       │   FLEE   │ → exit map
        └────────────┘         lalu → FLEE / hide      └──────────┘   (dihitung "kabur":
                                                                     level gagal jika > X
 Dari state mana pun:  kill → DEAD   ·   sleeping gas/pukulan → KNOCKED_OUT (20 dtk)
```
Sub-state IDLE berbasis "activity slot" di map: DANCE, DRINK@bar, TALK@group, TOILET, LOUNGE@chair, SMOKE@balcony. Slot punya kapasitas dan durasi acak; NPC memilih slot berbobot sesuai kepribadian. Ini yang membuat rutinitas bisa dipelajari pemain (misalnya tamu ke kamar mandi sendirian = peluang kill).

Arketipe memodifikasi FSM:
- **Party Animal**: `report_chance = 0`, cone 60°, decay awareness 2×.
- **Bouncer**: patrol route; PANIC diganti **ENGAGE** (kejar pemain, melumpuhkan dalam jarak 1 tile = game over).
- **Staff/DJ**: IDLE terkunci di pos; tetap bisa lapor.
- **Undercover cop**: terlihat seperti tamu; saat PANIC langsung ENGAGE.

## 3. Pipeline persepsi (hemat CPU)
```
Frame N:  NPCManager memproses ~1/6 NPC (round-robin) → tiap NPC 10 Hz
  untuk tiap NPC dalam batch:
    1. SpatialHash.query(pos, range)       → kandidat (player, mayat, trap, NPC panik)
    2. jarak² + dot(facing) cone test       → buang yang di luar cone (tanpa sqrt)
    3. grid raycast (DDA) di OcclusionGrid  → dinding/furniture tinggi memblok
    4. hitung kerumunan di garis pandang    → ≥3 NPC = terhalang
    5. StimulusRegistry: tambahkan awareness = base × falloff(jarak) × (1 + 0.15 × alert)
  noise_emitted diproses event-driven (bukan polling): NPC dalam radius menerima stimulus
```
Budget: maks 24 raycast per frame; sisanya ditunda ke frame berikutnya.

## 4. Eskalasi polisi
```
report_filed ─► PoliceDispatcher: jika belum ada unit → ETA = 25 − 3×alert (min 10 dtk)
             │                                   HUD: ikon sirene + timer
             ▼
   police_arrived: kendaraan muncul di road spawn, 2–4 polisi masuk
             ▼
   SEARCH: polisi ke lokasi laporan, bandingkan pemain dgn description_match
             │  match ≥70% & LOS ─► CHASE (polisi 1.1× kecepatan jalan pemain)
             │                         ├─ tertangkap/ditembak ─► player_caught ─► GAME OVER
             │                         └─ hilang LOS 6 dtk / berbaur / disguise ─► SEARCH
             └─ 45 dtk tanpa temuan ─► sebagian polisi pergi, 1 tetap berpatroli
```

## 5. Contoh alur event: kill terlihat saksi
```
Player.attack()
 └► emit kill_committed(victim, pos, type=MELEE)
     ├► ScoreSystem: tunggu 0.2 dtk window saksi → skor 100 atau 25
     ├► FXSystem: partikel darah (pool) + decal
     ├► AudioDirector: sfx_stab
     ├► Haptics: 20 ms
     └► NPCManager: kirim stimulus WITNESS_KILL ke NPC yang punya LOS ke pos
          └► saksi → PANIC → emit npc_state_changed → HUD tampilkan "!" merah
               └► REPORT → emit report_filed → PoliceDispatcher mulai ETA
```

## 6. Strategi performa mobile (sejak hari pertama)
| Area | Teknik |
|---|---|
| Alokasi | Pool untuk NPC, polisi, partikel, popup, decal; array scratch dipakai ulang; tanpa string formatting per frame (HUD update hanya saat nilai berubah) |
| Render | Semua sprite karakter dalam 1–2 atlas; tilemap per layer; decal darah digambar ke render texture/chunk statis, bukan node per noda |
| AI | Tick 10 Hz round-robin, LOS budget, NPC di luar layar + jauh dari pemain turun ke 4 Hz (tetap jalan agar simulasi konsisten) |
| Culling | Animasi & sprite update dimatikan di luar viewport + margin 2 tile |
| Navigasi | A* grid dengan cache path per activity slot; FLEE pakai flow field ke exit yang dihitung sekali per level |
| Fisika | Tanpa rigidbody untuk NPC; gerak kinematik + separasi sederhana via SpatialHash |
| Data | Level, NPC, trap, karakter didefinisikan di file data (resource/JSON) agar tanpa kode baru per level |

## 7. Struktur folder (implementasi vertical slice)
```
/scenes            main_menu.tscn, level.tscn (node dirakit dari kode + data JSON)
/scripts/actors    actor.gd (animasi dari atlas)
/scripts/ai        npc.gd (FSM + awareness), npc_manager.gd (scheduler 10 Hz), police_dispatcher.gd
/scripts/player    player.gd
/scripts/systems   events.gd, game.gd (save/settings/haptic), audio_director.gd, level.gd,
                   grid_world.gd (LOS DDA + AStarGrid2D), fire_grid.gd, fx.gd (pool)
/scripts/traps     interactable.gd + speaker/stove/poison trap, body_container, wardrobe, phone
/scripts/ui        hud.gd, touch_controls.gd, main_menu.gd, ui_kit.gd
/scripts/tests     autotest.gd (bot headless)
/data              levels/*.json, characters.json, strings.json (EN/ID)
/assets            sprites/ (atlas PNG + JSON), audio/ (WAV), fonts/ (BMFont)
/tools             gen_sprites.py, gen_audio.py, levels/house.py, preview_level.py, build_apk.sh
```

Catatan implementasi:
- SpatialHash diganti brute-force atas array bertipe; untuk <= 50 aktor lebih murah
  dan tanpa alokasi. Ganti ke grid bucket jika level > 60 aktor.
- Mayat dari trap/racun dianggap "kecelakaan": saksi panik & kabur tapi tidak menelepon
  polisi. Mayat hasil tusukan = pembunuhan -> dilaporkan.
