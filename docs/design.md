# design.md: Tema dashboard (referensi: tampilan bps.go.id, 2 Desember 2026)

Sumber: satu screenshot halaman penuh bps.go.id (1910 × 6901 px). Warna diambil dari piksel dominan tiap komponen.
Identitas BPS (logo, nama lembaga, slogan) **tidak** dipakai: dashboard ini proyek mahasiswa, hanya palet dan pola komponen yang diadopsi.

## Token warna

| Token | Hex | Bukti (komponen referensi) |
|---|---|---|
| navy-900 | `#002b6a` | bilah navigasi atas, footer |
| navy-800 | `#0b2358` | latar hero (bagian tergelap) |
| navy-700 | `#1f3d80` | latar hero (bagian terang) |
| navy-600 | `#003c80` | judul kartu indikator, judul kolom subjek, latar "Tahukah Anda?" |
| sky-500 | `#0093dd` | bilah pengumuman, ikon indikator, panah tautan, panel "Jadwal Jumpa Pers" |
| orange-600 | `#e27303` | kepala panel "Statistik menurut Subjek" |
| green-500 | `#5dab2c` | aksen lengkung di blok "Tahukah Anda?" (tidak dipakai) |
| page | `#eef0f2` | latar halaman |
| card | `#fcfcfc` / `#ffffff` | kartu indikator dan kartu berita |
| panel | `#f1f5f9` | kotak daftar subjek |
| line | `#e5e7eb` | garis pemisah baris daftar |
| ink | `#111111` | judul bagian ("Informasi Terbaru") |
| ink-muted | `#575757` | angka indikator, satuan, periode |

## Tipografi

- Sans-serif geometris-humanis tanpa serif. Keluarga pastinya tidak dapat diverifikasi dari screenshot; dashboard memakai **Inter** sebagai padanan terdekat.
- Judul hero: tebal (700), putih, rata tengah, sekitar 2,4 rem.
- Judul bagian: semi-tebal (600), `ink`, rata kiri, sekitar 1,75 rem.
- Judul kartu indikator: tebal (700), `navy-600`, rata tengah, 1,05 rem, dua baris.
- Angka indikator: semi-tebal (600), `ink-muted`, sekitar 2,3 rem.
- Satuan dan periode: reguler, `ink-muted`.

## Komponen

| Komponen | Pola |
|---|---|
| Navigasi | Bilah `navy-900`, teks putih; item aktif ditandai garis bawah putih |
| Bilah pengumuman | Pita penuh `sky-500`, teks putih, kata kunci tebal |
| Hero | Latar `navy-800` → `navy-700`, judul putih rata tengah, deret kartu indikator putih di bawahnya |
| Kartu indikator | Putih, radius 16 px, tanpa bayangan; ikon biru di atas, judul navy, angka besar abu, satuan, periode di bawah |
| Panel subjek | Kepala oranye rata tengah (radius 16 px atas), badan putih, kolom berjudul navy, daftar di kotak `panel` dengan garis `line` |
| Panel sorotan | Kotak `sky-500` radius 16 px, teks putih besar |
| Tahukah Anda? | Latar `navy-600`, label kecil, kutipan besar putih |
| Footer | `navy-900`, teks putih, kolom tautan |

## Ritme

- Kontainer maks sekitar 1690 px pada layar 1910 px (margin samping 110 px); kartu indikator berjarak 22 px.
- Antar-bagian sekitar 60 sampai 70 px.
