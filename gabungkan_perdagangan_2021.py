import pandas as pd
import os

# =====================================
# 1. MEMBACA DATA
# =====================================

file_ekspor = "data_processed/data_ekspor_bulanan_2021.csv"
file_impor = "data_processed/data_impor_bulanan_2021.csv"

ekspor = pd.read_csv(file_ekspor)
impor = pd.read_csv(file_impor)

# =====================================
# 2. MENGGABUNGKAN DATA
# =====================================

df = pd.merge(
    ekspor[
        ["tahun", "bulan", "nama_bulan",
         "nilai_ekspor_juta_usd"]
    ],
    impor[
        ["tahun", "bulan",
         "nilai_impor_juta_usd"]
    ],
    on=["tahun", "bulan"],
    how="outer",
    validate="one_to_one"
)

df = df.sort_values("bulan").reset_index(drop=True)

# =====================================
# 3. MENGHITUNG NERACA PERDAGANGAN
# =====================================

df["neraca_perdagangan_juta_usd"] = (
    df["nilai_ekspor_juta_usd"]
    - df["nilai_impor_juta_usd"]
)

df["status_neraca"] = df[
    "neraca_perdagangan_juta_usd"
].apply(
    lambda x: "Surplus" if x > 0
    else ("Defisit" if x < 0 else "Seimbang")
)

# =====================================
# 4. VALIDASI DATA
# =====================================

assert len(df) == 12, "Jumlah bulan tidak sesuai."

assert df["nilai_ekspor_juta_usd"].notna().all()
assert df["nilai_impor_juta_usd"].notna().all()

assert not df.duplicated(
    ["tahun", "bulan"]
).any()

# =====================================
# 5. MENYIMPAN DATA
# =====================================

os.makedirs("data_processed", exist_ok=True)

output = (
    "data_processed/"
    "data_perdagangan_indonesia_2021.csv"
)

df.to_csv(
    output,
    index=False,
    encoding="utf-8-sig"
)

# =====================================
# 6. RINGKASAN
# =====================================

print("=" * 55)
print("DATA PERDAGANGAN INDONESIA 2021")
print("=" * 55)

print("\nJUMLAH OBSERVASI:", len(df))

print("\nTOTAL EKSPOR:",
      round(df["nilai_ekspor_juta_usd"].sum(), 2))

print("TOTAL IMPOR:",
      round(df["nilai_impor_juta_usd"].sum(), 2))

print("TOTAL SELISIH FOB-CIF:",
      round(df["neraca_perdagangan_juta_usd"].sum(), 2))

print("\nRINCIAN BULANAN:")
print(df.to_string(index=False))

print("\nFILE TERSIMPAN:", output)
print("\nVALIDASI DATA BERHASIL")