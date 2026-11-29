import pandas as pd
from pathlib import Path

# Data ekspor Indonesia tahun 2022
data = {
    "tahun": [2022] * 12,
    "bulan": list(range(1, 13)),
    "nama_bulan": [
        "Januari", "Februari", "Maret", "April",
        "Mei", "Juni", "Juli", "Agustus",
        "September", "Oktober", "November", "Desember"
    ],
    "nilai_ekspor_juta_usd": [
        19140, 20490, 26590, 27320,
        21490, 26140, 25470, 27930,
        24760, 24730, 24060, 23780
    ],
    "jenis_nilai": ["FOB"] * 12,
    "sumber": [
        "BPS Statistik Perdagangan Luar Negeri Indonesia Ekspor 2022 Jilid I"
    ] * 12,
    "halaman_sumber": ["Gambar 2.1, halaman cetak 6"] * 12,
    "status_data": ["Angka dibulatkan dalam US$ miliar"] * 12
}

df = pd.DataFrame(data)

# Membuat folder output jika belum tersedia
folder = Path("data_processed")
folder.mkdir(parents=True, exist_ok=True)

# Menyimpan CSV
output = folder / "data_ekspor_bulanan_2022.csv"
df.to_csv(output, index=False)

# Validasi
print("DATA EKSPOR 2022")
print(df)

print("\nJumlah observasi:", len(df))
print(
    "Total ekspor (juta USD):",
    df["nilai_ekspor_juta_usd"].sum()
)
print(
    "Total ekspor (miliar USD):",
    df["nilai_ekspor_juta_usd"].sum() / 1000
)

print("\nFile berhasil disimpan:", output)