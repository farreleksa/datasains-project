import pandas as pd
from pathlib import Path

# Membuat folder output
folder = Path("data_processed")
folder.mkdir(exist_ok=True)

# Data impor Indonesia tahun 2022
data = [
    [1, "Januari", 2229.2, 15981.9, 18211.1],
    [2, "Februari", 2902.3, 13736.2, 16638.5],
    [3, "Maret", 3492.2, 18470.2, 21962.4],
    [4, "April", 3813.9, 15943.6, 19757.5],
    [5, "Mei", 3353.7, 15255.6, 18609.3],
    [6, "Juni", 3673.0, 17330.9, 21003.9],
    [7, "Juli", 4455.3, 16889.7, 21345.0],
    [8, "Agustus", 3701.4, 18449.2, 22150.6],
    [9, "September", 3426.1, 16382.2, 19808.3],
    [10, "Oktober", 3364.1, 15771.3, 19135.4],
    [11, "November", 2804.2, 16157.9, 18962.1],
    [12, "Desember", 3201.0, 16662.1, 19863.1],
]

df = pd.DataFrame(
    data,
    columns=[
        "bulan",
        "nama_bulan",
        "nilai_impor_migas_juta_usd",
        "nilai_impor_nonmigas_juta_usd",
        "nilai_impor_total_juta_usd"
    ]
)

df.insert(0, "tahun", 2022)

df["jenis_nilai"] = "CIF"
df["sumber"] = "BPS - Laporan Bulanan Data Sosial Ekonomi"
df["tabel_sumber"] = "Tabel 3.2"
df["status_data"] = "Data bulanan dibulatkan satu desimal"

# Simpan CSV
output = folder / "data_impor_bulanan_2022.csv"
df.to_csv(output, index=False, encoding="utf-8-sig")

# Validasi
print("JUMLAH OBSERVASI:", len(df))
print("TOTAL IMPOR BULANAN:", df["nilai_impor_total_juta_usd"].sum())
print("TOTAL MIGAS:", df["nilai_impor_migas_juta_usd"].sum())
print("TOTAL NONMIGAS:", df["nilai_impor_nonmigas_juta_usd"].sum())

print("\nDATA PER BULAN:")
print(df[["nama_bulan", "nilai_impor_total_juta_usd"]])

print("\nFILE BERHASIL DISIMPAN:", output)
