# SILENT PARTY — Game Design Document (ringkas) v0.1

## 1. Ringkasan
| Item | Isi |
|---|---|
| Genre | Stealth-action top-down 2D, pixel art |
| Platform | Android 8.0+ (API 26), armeabi-v7a + arm64-v8a, offline |
| Sesi | 5–12 menit per level, instant retry < 1 detik |
| Premis | Penyusup misterius "menghilangkan" semua tamu pesta tanpa ketahuan |
| Referensi | Party Hard (struktur), Hotline Miami (pacing), Hitman (deteksi & improvisasi) |
| Resolusi internal | 640×360, tile 16 px, karakter 16×24 px, integer scaling; layar 20:9 melebar horizontal (tidak di-stretch) |

Catatan: screenshot Party Hard hanya referensi gaya. Semua sprite, audio, dan nama level harus orisinal.

## 2. Pilar desain
1. **Setiap kill adalah keputusan risiko.** Pemain selalu menimbang saksi, jalur kabur, dan mayat.
2. **AI terbaca.** Pemain harus bisa memprediksi NPC dari ikon "?"/"!", cone pandang, dan rutinitas.
3. **Kekacauan yang memuaskan.** Trap dan chain reaction adalah hadiah untuk perencanaan.
4. **Mobile-first.** Satu jempol bergerak, satu jempol beraksi; semua aksi kontekstual.

## 3. Core loop
```
Masuk level ─► Observasi rutinitas ─► Pilih target/trap ─► Eksekusi
     ▲                                                        │
     │            ┌──────── tidak terlihat ◄──────────────────┤
     │            ▼                                           ▼ terlihat
     │      Sembunyikan mayat                       Saksi panik → lapor
     │            │                                           │
     │            ▼                                 Polisi datang → kabur/berbaur
     │      Kills == N ? ──ya──► Skor & bintang ──► Level berikutnya
     └──── Tertangkap/ditembak ◄── game over (instant retry)
```

## 4. Mekanik inti

### 4.1 Kontrol (Android)
- Joystick analog kiri (floating, muncul di titik sentuh, dead-zone 15%), gerak 360° di-snap halus ke 8 arah untuk animasi.
- Kanan: **ATTACK** (cooldown 1.2 dtk), **CONTEXT** (label berubah: DRAG BODY / HIDE BODY / SABOTAGE / USE / PICK UP), **ITEM** (pakai item di slot), **SPRINT** (tahan).
- Aim assist: target = NPC terdekat dalam radius 1.25 tile dan sudut ±60° dari arah hadap.
- Haptic: kill (20 ms), alarm (2×40 ms), tertangkap (200 ms). Bisa dimatikan.
- UI ditambatkan ke safe-area (notch/punch-hole), skala tombol bisa diatur 80–130%.

### 4.2 Player
- Jalan 4 tile/dtk, sprint 6.5 tile/dtk (stamina 3 dtk, regen 1.5×), seret mayat −30%.
- Kill melee 1 tile, instan, meninggalkan noda darah persisten (decal) dan jejak darah saat menyeret.
- Mayat bisa disembunyikan ke kontainer (lemari, tong sampah, kolam, laut). Kontainer punya kapasitas.
- Inventory 1 slot: Bomb, Sleeping Gas, Disguise, Poison vial.
- **Deskripsi saksi**: setiap saksi yang lapor menambah "kecocokan deskripsi" pemain. Disguise mereset nilai ini.

### 4.3 NPC AI & suspicion (lihat ARCHITECTURE.md untuk diagram)
- State: IDLE → SUSPICIOUS → INVESTIGATE → PANIC → REPORT / FLEE; plus KNOCKED_OUT dan DEAD.
- Setiap NPC punya `awareness` 0–100. Stimulus menambah nilai berdasarkan jenis, jarak, dan tingkat alert global:
  - lihat darah +15, lihat trap aktif/sabotase +25, dengar suara keras +20, lihat mayat +60, lihat pembunuhan langsung = 100.
  - ≥30 → SUSPICIOUS ("?" kuning), ≥60 → INVESTIGATE ("!" kuning), 100 → PANIC ("!" merah).
- Line of sight: cone 100°, jangkauan 7 tile (gelap: 4 tile), raycast di grid oklusi (dinding, furniture tinggi). Kerumunan ≥3 NPC dalam garis menutupi pandang.
- Memori 10 dtk: jika tidak menemukan apa-apa, kembali IDLE dan alert global +1 (maks 5).
- Panik menular: NPC yang PANIC menyebarkan stimulus "teriakan" radius 5 tile.
- Arketipe: Guest, Party Animal (mabuk, tidak melapor), Bouncer (patroli, bisa melumpuhkan pemain), Staff/DJ/Bartender (diam di pos), VIP, Undercover Cop.
- Polisi: laporan masuk → ETA 25 dtk (−3 dtk per level alert) → kendaraan tiba di tepi map → polisi menyisir lokasi kejadian. Jika deskripsi cocok ≥70% dan pemain terlihat → chase. Pemain lolos jika keluar LOS 6 dtk atau masuk kerumunan/ganti disguise.

### 4.4 Trap & environmental kill (14 jenis)
| # | Trap | Efek | Pakai |
|---|---|---|---|
| 1 | Speaker sabotase | Ledakan radius 2.5 tile | 1× |
| 2 | Kompor/tabung gas | Api menyebar antar tile (timer 0.8 dtk/tile, maks 1 ruangan) | 1× |
| 3 | Dorong ke kolam/laut | Tenggelam, 1 target | ∞, cooldown 5 dtk |
| 4 | Kabel listrik + genangan | Setrum semua di area genangan | 1× |
| 5 | Racun minuman di bar | NPC berikutnya yang minum mati 5 dtk kemudian | 1× per gelas |
| 6 | Chandelier jatuh | Area 2×2 tile | 1× |
| 7 | AC/papan iklan jatuh | Area 1×3 tile | 1× |
| 8 | Pintu jebakan | Jatuh ke basement | cooldown 15 dtk |
| 9 | Lubang lift | Dorong ke shaft | 1× |
| 10 | Mesin pemotong rumput | Bergerak lurus, membunuh di jalurnya | 1× |
| 11 | Panggangan BBQ | Ledakan + api kecil | 1× |
| 12 | Kembang api (pantai) | Proyektil acak di area 4 tile | 1× |
| 13 | Hot tub + radio | Setrum isi hot tub | 1× |
| 14 | Sekring (fuse box) | Blackout 15 dtk, jarak pandang NPC turun | cooldown 60 dtk |

Aturan umum: menyiapkan trap di depan saksi = stimulus +40; trap yang meledak tetap memicu panik di sekitarnya; kill beruntun dalam 1.5 dtk dari satu sumber = MULTI-KILL xN.

### 4.5 Level (8)
| # | Tema | Tamu | Spesial | Objective varian |
|---|---|---|---|---|
| 1 | Rumah pesta (vertical slice) | 20 | Bouncer | Bunuh semua |
| 2 | Kapal pesiar | 24 | Kapten (tidak terpengaruh panik) | Bunuh semua |
| 3 | Pesta kolam renang | 26 | Lifeguard (lari cepat) | Ghost clear |
| 4 | Klub malam | 32 | DJ VIP | Bunuh VIP saja |
| 5 | BBQ taman | 28 | Polisi tamu | Bunuh semua + timer |
| 6 | Pesta kantor | 30 | Satpam + CCTV | Ghost clear |
| 7 | Festival pantai | 40 | Pasukan bouncer | Bunuh semua |
| 8 | Penthouse (finale) | 35 | Bodyguard bersenjata + VIP | Bunuh VIP + semua tamu |

Ukuran map 1–1.5× layar (sampai 960×540 px internal), kamera mengikuti dengan smoothing.

### 4.6 Skor & progresi
- Kill bersih 100, kill terlihat 25, trap kill 150, MULTI-KILL +100×(N−1), mayat tersembunyi +50, ghost clear +2000, sisa waktu ×5/dtk (jika timer aktif).
- Bintang: ★ selesai, ★★ skor ≥ ambang level, ★★★ ghost clear atau skor ≥ ambang tinggi.
- 10 karakter unlockable (berdasarkan total bintang):
  Drifter (default), Ninja (langkah senyap, radius suara −60%), Cleaner (seret normal, darah tidak menetes), Psycho (stamina 2×), Chef (racun instan), Electrician (sabotase 2× lebih cepat, tanpa stimulus), Chameleon (disguise 2×), Brute (bisa membunuh bouncer, kill lebih berisik), Shade (tak terlihat di area gelap saat diam), Magician (1× smoke bomb kabur per level).
- Save: JSON lokal (progress, highscore, unlock, setting), ditulis atomik (tulis file temp → rename).

### 4.7 Audio & feel
- Musik loop per level, dua layer (normal/tegang) di-crossfade saat alert ≥3 atau polisi datang.
- SFX: kill, jeritan, sirene, ledakan, setrum, ambient crowd.
- Juice: screen shake (ledakan), hit-stop 60 ms saat kill, slow-mo 0.3× selama 1 dtk saat kill terakhir, flash merah saat tertangkap, partikel darah pixel + decal persisten.

### 4.8 HUD & UI
- Kiri atas: `POINTS:0000` (ungu/pink) dan `KILLS:00/24`, font pixel. Ikon status alert di sebelahnya.
- Ikon "?" kuning / "!" merah di atas NPC; popup poin; kill feed 3 baris.
- Layar: Main menu, Level select, Character select, Pause, Game over, Victory, Settings.
- Lokalisasi EN + ID lewat tabel string (CSV).

## 5. Target teknis
- 60 FPS di Snapdragon 695 / Helio G85 dengan 40 NPC + 4 polisi + 200 partikel.
- RAM < 400 MB (target nyata < 200 MB), APK < 100 MB (target < 60 MB).
- Offline penuh; hook opsional Google Play Games (leaderboard) di belakang interface yang bisa no-op.
