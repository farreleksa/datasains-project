import pandas as pd

files = [
    "data_processed/data_ekspor_bulanan_2021_2022.csv",
    "data_processed/data_impor_bulanan_2022.csv"
]

for file in files:
    print("\n" + "=" * 60)
    print("FILE:", file)

    df = pd.read_csv(file)

    print("JUMLAH BARIS:", len(df))
    print("DAFTAR KOLOM:", list(df.columns))

    print("\nTIGA BARIS PERTAMA:")
    print(df.head(3).to_string(index=False))

    print("\nJUMLAH DATA KOSONG:")
    print(df.isnull().sum())