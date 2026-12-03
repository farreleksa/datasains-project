# Arsip skrip pengumpulan data

Skrip di folder ini dipakai pada tahap awal proyek untuk menelusuri, mengambil, membersihkan, dan
memvalidasi data dari BPS Web API (awalan nama: `cari_`, `ambil_`, `olah_`, `gabungkan_`, `audit_`,
`cek_`, `periksa_`, `validasi_`). Hasilnya tersimpan di `data/raw/` dan `data/processed/`.

Skrip ditulis ketika semua file berada di folder utama repo. Untuk menjalankan ulang, sesuaikan jalur
file (misalnya `data_processed/` menjadi `data/processed/`). Skrip yang memanggil API membutuhkan
`BPS_API_KEY` di file `.env` (jangan diunggah ke GitHub).
