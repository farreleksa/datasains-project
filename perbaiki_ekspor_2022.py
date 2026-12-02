import pandas as pd
from pathlib import Path
import shutil

folder = Path("data_processed")

file_lama = folder / "data_ekspor_bulanan_2021_2022.csv"
file_baru = folder / "data_ekspor_bulanan_2021_2022_revisi.csv"

# Membaca data ekspor sebelumnya
df = pd.read_csv(file_lama)

# Membuat cadangan sebelum revisi
cadangan = folder / "data_ekspor_bulanan_2021_2022_backup.csv"
shutil.copy2(file_lama, cadangan)

# Data ekspor 2022 berdasarkan BPS LBDSE Februari 2023
ekspor_2022 = {
    1: 19173.7,
    2: 20472.9,
    3: 26497.5,
    4: 27322.3,
    5: 21509.8,
    6: 26150.1,
    7: 25563.2,
    8: 27862.1,
    9: 24777.2,
    10: 24728.4,
    11: 24094.0,
    12: 23827.9
}

# Memperbarui hanya baris tahun 2022
mask = df["tahun"] == 2022

df.loc[mask, "nilai_ekspor_juta_usd"] = (
    df.loc[mask, "bulan"].map(ekspor_2022)
)

# Memperbarui informasi sumber untuk tahun 2022
df.loc[mask, "sumber"] = (
    "BPS LBDSE Februari 2023 Tabel 3.6"
)

df.loc[mask, "status_data"] = (
    "Seri bulanan revisi, juta USD"
)

# Memastikan seluruh bulan 2022 terisi
if df.loc[mask, "nilai_ekspor_juta_usd"].isna().any():
    raise ValueError("Ada nilai ekspor 2022 yang belum terisi.")

# Validasi total
total_2022 = df.loc[
    mask, "nilai_ekspor_juta_usd"
].sum()

print("TOTAL EKSPOR 2022:", round(total_2022, 1))

# Simpan sebagai file revisi baru
df.to_csv(file_baru, index=False)

print("\nDATA EKSPOR 2022 SETELAH REVISI:")
print(
    df.loc[mask, [
        "bulan",
        "nama_bulan",
        "nilai_ekspor_juta_usd"
    ]].to_string(index=False)
)

print("\nFILE CADANGAN:", cadangan)
print("FILE REVISI:", file_baru)