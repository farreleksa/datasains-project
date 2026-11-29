import pandas as pd
import os

os.makedirs("data_processed", exist_ok=True)

data_ekspor = [
    [2021, 1, "Januari", 15300.2],
    [2021, 2, "Februari", 15255.4],
    [2021, 3, "Maret", 18398.4],
    [2021, 4, "April", 18474.1],
    [2021, 5, "Mei", 16908.0],
    [2021, 6, "Juni", 18547.8],
    [2021, 7, "Juli", 19369.6],
    [2021, 8, "Agustus", 21443.2],
    [2021, 9, "September", 20618.8],
    [2021, 10, "Oktober", 22091.0],
    [2021, 11, "November", 22845.3],
    [2021, 12, "Desember", 22357.7]
]

df = pd.DataFrame(
    data_ekspor,
    columns=[
        "tahun",
        "bulan",
        "nama_bulan",
        "nilai_ekspor_juta_usd"
    ]
)

df["jenis_nilai"] = "FOB"
df["sumber"] = "BPS LBDSE Februari 2023 Tabel 3.5"
df["status_data"] = "Seri historis revisi"

# Validasi
assert len(df) == 12
assert df["nilai_ekspor_juta_usd"].notna().all()
assert not df.duplicated(["tahun", "bulan"]).any()

total = df["nilai_ekspor_juta_usd"].sum()

print("DATA EKSPOR 2021")
print("Jumlah observasi:", len(df))
print("Total ekspor:", round(total, 1), "juta USD")

print("\nDATA BULANAN:")
print(df.to_string(index=False))

output = "data_processed/data_ekspor_bulanan_2021.csv"

df.to_csv(
    output,
    index=False,
    encoding="utf-8-sig"
)

print("\nFILE TERSIMPAN:", output)