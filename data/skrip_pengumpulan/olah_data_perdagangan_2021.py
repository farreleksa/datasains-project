import pandas as pd
import os

# Membuat folder output
os.makedirs("data_processed", exist_ok=True)

# Data impor Indonesia tahun 2021
data_impor = [
    [2021, 1, "Januari", 13329.9],
    [2021, 2, "Februari", 13265.0],
    [2021, 3, "Maret", 16787.5],
    [2021, 4, "April", 16204.3],
    [2021, 5, "Mei", 14234.8],
    [2021, 6, "Juni", 17218.5],
    [2021, 7, "Juli", 15263.1],
    [2021, 8, "Agustus", 16678.9],
    [2021, 9, "September", 16234.1],
    [2021, 10, "Oktober", 16293.6],
    [2021, 11, "November", 19328.2],
    [2021, 12, "Desember", 21352.0]
]

df = pd.DataFrame(
    data_impor,
    columns=[
        "tahun",
        "bulan",
        "nama_bulan",
        "nilai_impor_juta_usd"
    ]
)

df["jenis_nilai"] = "CIF"
df["sumber"] = "BPS Buletin Impor Desember 2021"
df["halaman_sumber"] = 12

# Validasi
assert len(df) == 12
assert df["nilai_impor_juta_usd"].notna().all()
assert not df.duplicated(["tahun", "bulan"]).any()

# Simpan CSV
output = "data_processed/data_impor_bulanan_2021.csv"

df.to_csv(
    output,
    index=False,
    encoding="utf-8-sig"
)

print("DATA IMPOR 2021 BERHASIL DIOLAH")
print("Jumlah observasi:", len(df))
print("Total impor 2021:", round(
    df["nilai_impor_juta_usd"].sum(), 2
), "juta USD")

print("\nDATA:")
print(df.to_string(index=False))

print("\nFILE TERSIMPAN:", output)