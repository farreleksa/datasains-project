
import pandas as pd
from pathlib import Path

# ==================================================
# 1. MEMBACA DATA
# ==================================================

folder = Path("data_processed")

ekspor = pd.read_csv(
    folder / "data_ekspor_bulanan_2021_2022.csv"
)

impor_2021 = pd.read_csv(
    folder / "data_impor_bulanan_2021.csv"
)

impor_2022 = pd.read_csv(
    folder / "data_impor_bulanan_2022.csv"
)

# ==================================================
# 2. MENYERAGAMKAN STRUKTUR IMPOR 2021
# ==================================================

impor_2021 = impor_2021.rename(columns={
    "nilai_impor_juta_usd": "nilai_impor_total_juta_usd"
})

impor_2021["nilai_impor_migas_juta_usd"] = pd.NA
impor_2021["nilai_impor_nonmigas_juta_usd"] = pd.NA

# ==================================================
# 3. MENYERAGAMKAN STRUKTUR IMPOR 2022
# ==================================================

kolom_impor = [
    "tahun",
    "bulan",
    "nama_bulan",
    "nilai_impor_total_juta_usd",
    "nilai_impor_migas_juta_usd",
    "nilai_impor_nonmigas_juta_usd"
]

impor_2021 = impor_2021[kolom_impor]
impor_2022 = impor_2022[kolom_impor]

# ==================================================
# 4. MENGGABUNGKAN DATA IMPOR
# ==================================================

impor = pd.concat(
    [impor_2021, impor_2022],
    ignore_index=True
)

# ==================================================
# 5. MENGGABUNGKAN EKSPOR DAN IMPOR
# ==================================================

data = pd.merge(
    ekspor,
    impor,
    on=["tahun", "bulan", "nama_bulan"],
    how="outer",
    validate="one_to_one"
)

# ==================================================
# 6. MENGHITUNG SELISIH EKSPOR DAN IMPOR
# ==================================================

data["selisih_ekspor_impor_juta_usd"] = (
    data["nilai_ekspor_juta_usd"]
    - data["nilai_impor_total_juta_usd"]
)

data["basis_valuasi"] = "Ekspor FOB - Impor CIF"

# ==================================================
# 7. MENGURUTKAN DATA
# ==================================================

data = data.sort_values(
    ["tahun", "bulan"]
).reset_index(drop=True)

# ==================================================
# 8. VALIDASI
# ==================================================

print("=" * 60)
print("VALIDASI DATA PERDAGANGAN INDONESIA")
print("=" * 60)

print("Jumlah observasi:", len(data))
print("Jumlah tahun:", data["tahun"].nunique())
print("Tahun:", sorted(data["tahun"].unique()))
print("Jumlah data kosong:")
print(data.isnull().sum())

print("\nJumlah observasi per tahun:")
print(data.groupby("tahun").size())

print("\nRingkasan perdagangan per tahun:")

ringkasan = data.groupby("tahun").agg(
    total_ekspor=("nilai_ekspor_juta_usd", "sum"),
    total_impor=("nilai_impor_total_juta_usd", "sum"),
    selisih=("selisih_ekspor_impor_juta_usd", "sum")
).reset_index()

print(ringkasan.to_string(index=False))

# ==================================================
# 9. MENYIMPAN DATA
# ==================================================

output = folder / "data_perdagangan_indonesia_2021_2022.csv"

data.to_csv(output, index=False)

print("\nFILE BERHASIL DISIMPAN:", output)
print("=" * 60)