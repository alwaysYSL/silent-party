# SILENT PARTY

Game stealth-action top-down 2D pixel art untuk Android (Godot 4.4, GDScript).
Penyusup bertopeng harus menghabisi semua tamu pesta tanpa ketahuan.

Status: **vertical slice** – 1 level (rumah pesta), 20 target + 1 bouncer, 3 trap
(speaker, kompor gas, racun punch), polisi, HUD, menu, save lokal. Lihat `docs/GDD.md`
dan `docs/ARCHITECTURE.md`.

![preview](docs/preview_house.png)

## Cara main
| Kontrol | Sentuh | Keyboard (desktop) |
|---|---|---|
| Gerak | joystick kiri (muncul di titik sentuh) | WASD / panah |
| Tusuk | tombol pisau (besar, kanan bawah) | J / Spasi |
| Aksi kontekstual | tombol tangan (label berubah: SERET MAYAT, SABOTASE, ...) | K / E |
| Sprint | tombol lari (tahan, pakai stamina) | Shift |
| Pause | tombol kanan atas / tombol Back Android | Esc / P |

- **Kill bersih** (tanpa saksi) = 100 poin, **terlihat** = 25, **trap** = 150, MULTI-KILL = bonus.
- Saksi panik → lari ke **telepon** → polisi datang ±25 detik kemudian. Putus kabel telepon dulu
  supaya pelapor harus lari keluar rumah.
- Setiap laporan menambah **CIRI-CIRI** (deskripsi) pemain. ≥70% = polisi/bouncer langsung
  mengejar saat melihatmu. **Ganti baju** di lemari kamar tidur untuk reset.
- Seret mayat ke **lemari lounge** atau **tong sampah halaman** (+50 poin).
- Trap: **speaker** di samping DJ (ledakan), **kompor** dapur (api menyebar), **mangkuk punch** di bar (racun).
- Bouncer hanya bisa dibunuh dari belakang. Polisi tidak bisa ditusuk (tapi bisa kena trap).
- Selesai tanpa satu pun laporan polisi = **GHOST BONUS** +2000 dan 3 bintang.

## Install di HP
1. Buka https://github.com/alwaysYSL/silent-party/raw/apk-builds/silent-party.apk di browser HP
   (branch `apk-builds` hanya berisi APK terbaru).
2. Buka file di HP → izinkan "Install unknown apps" untuk browser/file manager → Install.
3. Build berikutnya ditandatangani key yang sama, jadi bisa di-install menimpa versi lama
   tanpa kehilangan save.

## Build dari source
Kebutuhan: Godot 4.4.1 (+ export templates), Android SDK (`platform-tools`,
`build-tools;34.0.0`, `platforms;android-34`), JDK 17, Python 3 + Pillow + numpy (untuk aset).

```bash
# 1. (opsional) generate ulang aset dari kode
pip install pillow numpy
python tools/gen_sprites.py          # semua sprite: karakter (gen_characters.py), lingkungan
                                     # (gen_env.py: tile, prop, cahaya), fx, ui, font -> assets/
python tools/gen_audio.py            # SFX + musik sintesis -> assets/audio/
python tools/levels/house.py         # layout level -> data/levels/house.json
python tools/preview_level.py house  # pratinjau PNG -> docs/

# 2. tes otomatis (headless)
godot --headless --import
godot --headless --fixed-fps 60 res://scenes/level.tscn -- --autotest
godot --headless --fixed-fps 60 res://scenes/level.tscn -- --autotest --chase
godot --headless res://scenes/main_menu.tscn -- --autotest --ui   # semua menu muat di 480x270

# 3. build APK (release, armeabi-v7a + arm64-v8a)
export ANDROID_HOME=/path/android-sdk JAVA_HOME=/path/jdk-17
tools/build_apk.sh                   # -> build/silent-party.apk
```

## Struktur
```
assets/sprites   atlas PNG + manifest JSON (dibuat tools/gen_sprites.py)
assets/audio     WAV hasil sintesis (tools/gen_audio.py), loop via chunk 'smpl'
assets/fonts     font bitmap 5x7 (BMFont)
data/            level JSON, karakter, string EN/ID
scenes/          main_menu.tscn, level.tscn (node dirakit dari kode + data)
scripts/actors   Actor (animasi atlas)
scripts/ai       NPC (FSM + suspicion), NPCManager (scheduler), PoliceDispatcher
scripts/player   Player
scripts/systems  Events, Game (save/settings), Audio, Level, GridWorld, FireGrid, FX
scripts/traps    Interactable + trap/kontainer/lemari/telepon
scripts/ui       HUD, TouchControls, MainMenu, UIKit
scripts/tests    autotest bot
tools/           generator aset, builder level, skrip build APK, keystore
```

### Menambah konten tanpa kode baru
- **NPC/varian baru**: tambahkan spec di `SPECIALS` atau ubah `guest_specs()` di
  `tools/gen_characters.py`, jalankan ulang → varian otomatis ada di `characters.json` dan bisa
  dipakai di level lewat `"variant": "<id>"`.
- **Prop baru**: tambah fungsi gambar + `add(...)` di `build_props()` (`tools/gen_env.py`).
  `layer`: kosong = furnitur (y-sort, bayangan jatuh), `floor` = karpet, `wall` = dekor dinding.
- **Level baru**: buat `data/levels/<id>.json` (map ASCII, props, slots, npcs) lalu daftarkan di
  `data/levels/index.json`.

Keystore `tools/keystore/silentparty-debug.keystore` (password `silentparty`) sengaja
di-commit untuk pemakaian pribadi supaya update APK bisa menimpa versi lama. Jangan pakai
untuk rilis Play Store.
