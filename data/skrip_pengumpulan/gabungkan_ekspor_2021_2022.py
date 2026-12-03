import pandas as pd
from pathlib import Path

folder = Path("data_processed")

# Membaca data ekspor masing-masing tahun
ekspor_2021 = pd.read_csv(folder / "data_ekspor_bulanan_2021.csv")
ekspor_2022 = pd.read_csv(folder / "data_ekspor_bulanan_2022.csv")

# Menggabungkan data
df = pd.concat(
    [ekspor_2021, ekspor_2022],
    ignore_index=True,
    sort=False
)

# Mengurutkan berdasarkan tahun dan bulan
df = df.sort_values(
    by=["tahun", "bulan"]
).reset_index(drop=True)

# Validasi data
print("JUMLAH OBSERVASI:", len(df))
print("\nJUMLAH DATA PER TAHUN:")
print(df.groupby("tahun").size())

print("\nTOTAL EKSPOR PER TAHUN (JUTA USD):")
print(
    df.groupby("tahun")["nilai_ekspor_juta_usd"].sum()
)

# Menyimpan hasil
output = folder / "data_ekspor_bulanan_2021_2022.csv"
df.to_csv(output, index=False)

print("\nFile berhasil disimpan:", output)