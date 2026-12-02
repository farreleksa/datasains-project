import pandas as pd
from pathlib import Path

folder = Path("data_processed")

# ==================================================
# 1. MEMBACA DATA EKSPOR REVISI
# ==================================================

ekspor = pd.read_csv(
    folder / "data_ekspor_bulanan_2021_2022_revisi.csv"
)

# ==================================================
# 2. MEMBACA DATA IMPOR 2021 DAN 2022
# ==================================================

impor_2021 = pd.read_csv(
    folder / "data_impor_bulanan_2021.csv"
)

impor_2022 = pd.read_csv(
    folder / "data_impor_bulanan_2022.csv"
)

# Menyamakan nama kolom impor 2021
impor_2021 = impor_2021.rename(columns={
    "nilai_impor_juta_usd": "nilai_impor_total_juta_usd"
})

# Data migas dan nonmigas 2021 tidak tersedia
impor_2021["nilai_impor_migas_juta_usd"] = pd.NA
impor_2021["nilai_impor_nonmigas_juta_usd"] = pd.NA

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

# Menggabungkan data impor
impor = pd.concat(
    [impor_2021, impor_2022],
    ignore_index=True
)

# ==================================================
# 3. MENGGABUNGKAN EKSPOR DAN IMPOR
# ==================================================

data = pd.merge(
    ekspor,
    impor,
    on=["tahun", "bulan", "nama_bulan"],
    how="outer",
    validate="one_to_one",
    indicator=True
)

# Memastikan semua bulan memiliki data ekspor dan impor
print("STATUS PENGGABUNGAN:")
print(data["_merge"].value_counts())

if not (data["_merge"] == "both").all():
    raise ValueError(
        "Ada bulan yang belum memiliki pasangan data ekspor dan impor."
    )

data = data.drop(columns=["_merge"])

# ==================================================
# 4. MENGHITUNG SELISIH EKSPOR DAN IMPOR
# ==================================================

data["selisih_ekspor_impor_juta_usd"] = (
    data["nilai_ekspor_juta_usd"]
    - data["nilai_impor_total_juta_usd"]
)

data["basis_valuasi"] = "Ekspor FOB - Impor CIF"

# ==================================================
# 5. MENAMBAHKAN KETERANGAN DATA
# ==================================================

data["catatan_metodologi"] = data["tahun"].map({
    2021: "Impor total tersedia; rincian migas dan nonmigas tidak tersedia",
    2022: "Impor total serta rincian migas dan nonmigas tersedia"
})

# ==================================================
# 6. MENGURUTKAN DATA
# ==================================================

data = data.sort_values(
    ["tahun", "bulan"]
).reset_index(drop=True)

# ==================================================
# 7. VALIDASI DATA
# ==================================================

print("\n" + "=" * 60)
print("VALIDASI DATA PERDAGANGAN INDONESIA 2021-2022")
print("=" * 60)

print("Jumlah observasi:", len(data))
print("Jumlah tahun:", data["tahun"].nunique())
print("Periode:", sorted(data["tahun"].unique()))

print("\nJumlah observasi per tahun:")
print(data.groupby("tahun").size())

print("\nData kosong:")
print(data.isnull().sum())

print("\nDuplikasi tahun-bulan:")
print(data.duplicated(["tahun", "bulan"]).sum())

# ==================================================
# 8. RINGKASAN TAHUNAN
# ==================================================

ringkasan = data.groupby("tahun").agg(
    total_ekspor=("nilai_ekspor_juta_usd", "sum"),
    total_impor=("nilai_impor_total_juta_usd", "sum"),
    selisih_ekspor_impor=(
        "selisih_ekspor_impor_juta_usd", "sum"
    )
).reset_index()

print("\nRINGKASAN PERDAGANGAN:")
print(ringkasan.round(1).to_string(index=False))

# ==================================================
# 9. MENYIMPAN DATA FINAL
# ==================================================

output = folder / "data_perdagangan_indonesia_2021_2022_final.csv"

data.to_csv(output, index=False)

ringkasan.to_csv(
    folder / "ringkasan_perdagangan_2021_2022.csv",
    index=False
)

print("\nFILE BERHASIL DISIMPAN:")
print(output)

print(
    folder / "ringkasan_perdagangan_2021_2022.csv"
)

print("=" * 60)