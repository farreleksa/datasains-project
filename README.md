# PROJECT INDONESIA ECONOMIC INTELLIGENCE DASHBOARD
1. Farrel Eksa Althof Syauqi (12010223140014)
2. Nayla Raihanda Bimanthoro (12010223140005)
3. Alcia Sandra Elgina Lumban Batu (12010223140004)

## Analisis Kondisi Ekonomi Indonesia Berbasis Data Science

### 1. DESKRIPSI PROYEK

Indonesia Economic Intelligence Dashboard merupakan proyek
Lab Sains Data yang bertujuan menganalisis kondisi ekonomi
Indonesia melalui integrasi empat jenis data menggunakan
Python, AI, dan visualisasi interaktif.

Proyek ini berorientasi pada pengambilan keputusan berbasis
data (Data-Driven Decision Making).

### 2. TUJUAN PROYEK

1. Mengidentifikasi perkembangan indikator ekonomi Indonesia.
2. Menganalisis tren dan perubahan kondisi ekonomi.
3. Mengintegrasikan empat jenis sumber data.
4. Mengidentifikasi indikator dan sektor yang memerlukan
   perhatian lebih lanjut.
5. Menghasilkan rekomendasi berdasarkan hasil analisis data.

### 3. KEPUTUSAN YANG INGIN DIHASILKAN

Mengidentifikasi indikator ekonomi yang menunjukkan tekanan
dan menentukan aspek ekonomi yang perlu mendapatkan
perhatian berdasarkan bukti dari berbagai sumber data.

### 4. EMPAT JENIS DATA

**A. Data Terbuka Resmi**
- Badan Pusat Statistik (BPS)
- Bank Indonesia (BI)
- Otoritas Jasa Keuangan (OJK)
- Kementerian Keuangan

**B. Dataset Berlabel**
- Dataset ekonomi dengan kategori atau label yang jelas.
- Digunakan untuk analisis klasifikasi kondisi ekonomi.

**C. Teks Publik melalui API**
- Berita ekonomi Indonesia.
- Informasi inflasi, investasi, rupiah, dan ketenagakerjaan.
- Digunakan untuk analisis sentimen dan topik.

**D. Data dari Dokumen**
- Laporan ekonomi BPS.
- Laporan Bank Indonesia.
- Laporan APBN KiTa.
- Digunakan untuk ekstraksi informasi dari dokumen PDF.

### 5. METODE ANALISIS

1. Data collection.
2. Data cleaning.
3. Data integration.
4. Exploratory Data Analysis (EDA).
5. Data classification.
6. Text and sentiment analysis.
7. Data visualization.
8. Decision recommendation.

### 6. TEKNOLOGI YANG DIGUNAKAN

- GitHub: dokumentasi dan penyimpanan proyek.
- Harness: instruksi dan pengelolaan proses kerja AI.
- Python: pengolahan dan analisis data.
- Pandas dan NumPy: manipulasi data.
- Matplotlib dan Plotly: visualisasi.
- Streamlit: dashboard interaktif.

### 7. OUTPUT PROYEK

- Dataset dari empat jenis sumber data.
- Notebook analisis Python.
- Dokumentasi sumber data.
- Dashboard interaktif.
- Memo keputusan.
- Presentasi hasil analisis.

### 8. STRUKTUR PROYEK

```
README.md
requirements.txt                 Dependensi Python
.streamlit/config.toml           Tema dan pengaturan Streamlit

dashboard/                       WEBSITE: aplikasi Streamlit (app.py) dan gaya grafik (charts.py)
eid/                             Logika website: akses data, analisis & peringatan, model AI sentimen
models/                          Model AI terlatih + metrik evaluasi
scripts/                         Membangun database, melatih model, mengambil berita, evaluasi model

data/
├── economic_intelligence.db     Database SQLite yang dibaca website (hasil scripts/build_database.py)
├── raw/                         Data mentah dari BPS Web API (tidak diubah) + daftar kode & variabel
├── processed/                   Data hasil pembersihan per indikator + berita berlabel sentimen
├── skrip_pengumpulan/           Arsip skrip pengambilan & pembersihan data tahap awal
├── data_catalog.csv             Katalog dataset
└── README*.md                   Dokumentasi data

docs/                            INSTRUKSI_HARNESS.md (instruksi AI agent), design.md, screenshot
tests/, .github/, .harness/      Pengujian otomatis dan pipeline CI
```

Catatan: skrip di `data/skrip_pengumpulan/` adalah arsip. Skrip tersebut ditulis saat semua file masih
berada di folder utama, jadi jalur file di dalamnya perlu disesuaikan bila ingin dijalankan ulang.

### 9. SUMBER DATA

| Tabel | Indikator | Sumber | Cakupan |
|---|---|---|---|
| pdb_pertumbuhan | Laju pertumbuhan PDB (y-on-y, q-to-q, c-to-c), 17 lapangan usaha | BPS Web API | 2021 TW I – 2025 TW IV |
| inflasi_bulanan / inflasi_nasional | Inflasi m-to-m nasional + 90/150 kota; y-on-y & ytd (estimasi chain-linking) | BPS Web API | Jan 2021 – Des 2025 |
| tpt | Tingkat Pengangguran Terbuka nasional & 38 provinsi | BPS Web API | Feb 2021 – Agu 2025 |
| perdagangan_bulanan | Ekspor (FOB), impor (CIF), neraca | Publikasi BPS (2021–2022), BPS API dataexim (2023–2025) | Jan 2021 – Des 2025 |

Catatan metodologi:
- Inflasi y-on-y dihitung dari m-to-m: (∏(1 + m/100) − 1) × 100. Hasil Desember cocok dengan angka tahunan resmi 2021–2023 (selisih ≤ 0,02 pp); lihat tabel `validasi_inflasi`.
- Baris "Tahunan" untuk q-to-q dan y-on-y pada data PDB dihapus karena hanya menduplikasi angka c-to-c.
- Ekspor-impor 2023–2025 adalah agregasi kode HS 2 digit dari API, dapat berbeda tipis dari rilis resmi.

### 10. MENJALANKAN PROYEK

```bash
pip install -r requirements.txt
python scripts/build_database.py      # membangun data/economic_intelligence.db
pytest -q                              # menguji data & analisis
streamlit run dashboard/app.py         # membuka dashboard di http://localhost:8501
```

Publikasi: hubungkan repo ke [Streamlit Community Cloud](https://share.streamlit.io) dengan *main file* `dashboard/app.py`.

### 10a. FITUR AI: ANALISIS SENTIMEN BERITA

| Aspek | Keterangan |
|---|---|
| Tugas | Klasifikasi nada judul berita ekonomi: Positif, Netral, Negatif |
| Model | TF-IDF (n-gram kata 1-2 + karakter 3-5) + Linear SVM terkalibrasi (scikit-learn) |
| Data latih (dataset berlabel) | SmSA, IndoNLU (Wilie dkk., 2020), Apache-2.0: 12.260 kalimat latih+validasi, 500 kalimat uji |
| Evaluasi | lihat `models/metrik_sentimen.json` (akurasi uji 79,6%, F1 makro 0,747) |
| Data berita | Judul Google News RSS (gratis, tanpa API key), 6 topik ekonomi |
| Keterbatasan | SmSA didominasi ulasan; akurasi pada berita ekonomi wajib divalidasi dengan label manual |

```bash
python scripts/latih_model_sentimen.py          # melatih ulang model (opsional, model sudah tersedia)
python scripts/ambil_berita.py                  # mengambil & melabeli judul berita 30 hari terakhir
python scripts/build_database.py                # memasukkan hasilnya ke database
python scripts/evaluasi_domain.py --buat-sampel 100   # templat label manual untuk validasi
python scripts/evaluasi_domain.py               # menghitung akurasi pada berita ekonomi
```

### 11. MODUL DASHBOARD

1. **Ringkasan Eksekutif** – KPI utama, sinyal prioritas, tren ringkas.
2. **Pertumbuhan Ekonomi** – PDB nasional, pertumbuhan tahunan, peringkat & peta panas 17 sektor.
3. **Stabilitas Harga** – inflasi y-on-y vs sasaran BI, m-to-m, sebaran antarkota.
4. **Ketenagakerjaan** – TPT nasional (Feb/Agu), TPT dan perubahannya per provinsi.
5. **Perdagangan Internasional** – ekspor, impor, neraca, pertumbuhan y-on-y, rekap tahunan.
6. **Sentimen Berita (AI)** – uji model langsung, metrik & confusion matrix, nada berita per topik dan per minggu.
7. **Economic Intelligence** – peringatan dini berbasis aturan (fakta + aturan + status), arah tren, interpretasi yang dipisahkan dari fakta, sumber data.

### 12. STATUS & KETERBATASAN

Selesai: integrasi data statistik resmi BPS (kategori A), database SQLite, dashboard 7 modul, pengujian, pipeline CI.

Fitur AI: model sentimen (kategori B: dataset berlabel SmSA; kategori C: judul berita via RSS).

Belum dikerjakan (wajib menurut docs/INSTRUKSI_HARNESS.md): nilai tukar & BI-Rate, ekstraksi dokumen PDF (kategori D).
