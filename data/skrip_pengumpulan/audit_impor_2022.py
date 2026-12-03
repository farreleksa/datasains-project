import pandas as pd
from pathlib import Path

file = Path("data_processed/data_impor_bulanan_2022.csv")
df = pd.read_csv(file)

print("=" * 60)
print("AUDIT DATA IMPOR INDONESIA 2022")
print("=" * 60)

# 1. Memeriksa jumlah observasi dan periode
print("\nJUMLAH OBSERVASI:", len(df))
print("TAHUN:", sorted(df["tahun"].unique()))
print("JUMLAH BULAN:", df["bulan"].nunique())

# 2. Memeriksa kesesuaian komponen impor
df["hasil_penjumlahan_komponen"] = (
    df["nilai_impor_migas_juta_usd"]
    + df["nilai_impor_nonmigas_juta_usd"]
)

df["selisih_komponen"] = (
    df["nilai_impor_total_juta_usd"]
    - df["hasil_penjumlahan_komponen"]
)

print("\nPEMERIKSAAN KOMPONEN IMPOR:")
print(df[[
    "nama_bulan",
    "nilai_impor_migas_juta_usd",
    "nilai_impor_nonmigas_juta_usd",
    "nilai_impor_total_juta_usd",
    "selisih_komponen"
]].to_string(index=False))

# 3. Menghitung total tahunan
total_migas = df["nilai_impor_migas_juta_usd"].sum()
total_nonmigas = df["nilai_impor_nonmigas_juta_usd"].sum()
total_bulanan = df["nilai_impor_total_juta_usd"].sum()

print("\nTOTAL IMPOR MIGAS:", round(total_migas, 1))
print("TOTAL IMPOR NONMIGAS:", round(total_nonmigas, 1))
print("TOTAL IMPOR BULANAN:", round(total_bulanan, 1))
print(
    "TOTAL KOMPONEN MIGAS + NONMIGAS:",
    round(total_migas + total_nonmigas, 1)
)

# 4. Membandingkan dengan angka tahunan resmi BPS
impor_resmi_bps = 237447.1

print("\nTOTAL IMPOR TAHUNAN RESMI BPS:", impor_resmi_bps)
print(
    "SELISIH DENGAN TOTAL BULANAN:",
    round(total_bulanan - impor_resmi_bps, 1)
)

# 5. Memeriksa data kosong dan duplikasi
print("\nDATA KOSONG:")
print(df.isnull().sum())

print(
    "\nJUMLAH DUPLIKASI TAHUN-BULAN:",
    df.duplicated(subset=["tahun", "bulan"]).sum()
)

# 6. Kesimpulan pemeriksaan
print("\nSTATUS PEMERIKSAAN:")

if len(df) == 12 and df["bulan"].nunique() == 12:
    print("- Kelengkapan 12 bulan: SESUAI")
else:
    print("- Kelengkapan 12 bulan: PERLU DIPERIKSA")

if df["selisih_komponen"].abs().max() < 0.001:
    print("- Konsistensi komponen migas dan nonmigas: SESUAI")
else:
    print("- Konsistensi komponen migas dan nonmigas: PERLU DIPERIKSA")

print("=" * 60)