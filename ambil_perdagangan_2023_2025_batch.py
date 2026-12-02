import os
import re
import time
import requests
import pandas as pd
from pathlib import Path

# ==========================================
# KONFIGURASI
# ==========================================

API_KEY = os.getenv("BPS_API_KEY")

if not API_KEY:
    raise ValueError("BPS_API_KEY tidak ditemukan.")

URL = "https://webapi.bps.go.id/v1/api/dataexim/"

TAHUN_LIST = [2023, 2024, 2025]
JENIS_LIST = {
    1: "ekspor",
    2: "impor"
}

# HS 01 sampai 97, dibagi maksimal 20 kode per batch
SEMUA_HS = [f"{i:02d}" for i in range(1, 98)]

BATCH_SIZE = 20
JEDA = 3

FOLDER_RAW = Path("data_raw_perdagangan/batch_2023_2025")
FOLDER_PROCESSED = Path("data_processed")

FOLDER_RAW.mkdir(parents=True, exist_ok=True)
FOLDER_PROCESSED.mkdir(parents=True, exist_ok=True)

session = requests.Session()


# ==========================================
# MEMBAGI KODE HS
# ==========================================

def buat_batch(data, ukuran):
    return [
        data[i:i + ukuran]
        for i in range(0, len(data), ukuran)
    ]


BATCH_HS = buat_batch(SEMUA_HS, BATCH_SIZE)


# ==========================================
# MENGAMBIL DATA API
# ==========================================

def ambil_data(tahun, sumber, nama_jenis, nomor_batch, kode_batch):

    nama_file = (
        f"{nama_jenis}_{tahun}_batch_{nomor_batch:02d}.csv"
    )

    path_file = FOLDER_RAW / nama_file

    # Lewati batch yang sudah berhasil tersimpan
    if path_file.exists():
        print("SUDAH ADA, dilewati:", nama_file)
        return pd.read_csv(path_file)

    params = {
        "sumber": sumber,
        "periode": 1,
        "kodehs": ",".join(kode_batch),
        "jenishs": 1,
        "tahun": tahun,
        "key": API_KEY
    }

    for percobaan in range(1, 6):

        try:
            print(
                f"{nama_jenis.upper()} {tahun} | "
                f"Batch {nomor_batch}/{len(BATCH_HS)} | "
                f"Percobaan {percobaan}"
            )

            response = session.get(
                URL,
                params=params,
                timeout=120
            )

            if response.status_code == 429:
                waktu_tunggu = 15 * percobaan
                print(
                    f"Terkena batas API 429. "
                    f"Tunggu {waktu_tunggu} detik."
                )
                time.sleep(waktu_tunggu)
                continue

            response.raise_for_status()

            hasil = response.json()

            if hasil.get("status") != "OK":
                raise ValueError(
                    f"Status API tidak OK: {hasil}"
                )

            data = hasil.get("data", [])

            df = pd.DataFrame(data)

            if not df.empty:
                df["tahun"] = tahun
                df["jenis_perdagangan"] = nama_jenis

            df.to_csv(path_file, index=False, encoding="utf-8-sig")

            print(
                f"BERHASIL: {len(df):,} record "
                f"disimpan ke {nama_file}"
            )

            return df

        except Exception as e:
            print("ERROR:", str(e))

            if percobaan < 5:
                time.sleep(10 * percobaan)

    raise RuntimeError(
        f"Gagal mengambil {nama_jenis} {tahun} "
        f"batch {nomor_batch}. Jalankan ulang script "
        f"setelah memeriksa penyebabnya."
    )


# ==========================================
# PROSES SELURUH TAHUN DAN JENIS PERDAGANGAN
# ==========================================

semua_data = []

for tahun in TAHUN_LIST:

    for sumber, nama_jenis in JENIS_LIST.items():

        print("\n" + "=" * 65)
        print(f"MENGAMBIL {nama_jenis.upper()} TAHUN {tahun}")
        print("=" * 65)

        for nomor, kode_batch in enumerate(BATCH_HS, start=1):

            df = ambil_data(
                tahun,
                sumber,
                nama_jenis,
                nomor,
                kode_batch
            )

            if not df.empty:
                semua_data.append(df)

            time.sleep(JEDA)


# ==========================================
# GABUNGKAN DATA
# ==========================================

if not semua_data:
    raise ValueError("Tidak ada data yang berhasil diperoleh.")

df_raw = pd.concat(semua_data, ignore_index=True)

path_raw = (
    FOLDER_RAW / "perdagangan_hs_2023_2025_raw.csv"
)

df_raw.to_csv(
    path_raw,
    index=False,
    encoding="utf-8-sig"
)

print("\nTOTAL RECORD MENTAH:", len(df_raw))


# ==========================================
# AGREGASI BULANAN NASIONAL
# ==========================================

df_raw["nilai_usd"] = pd.to_numeric(
    df_raw["value"],
    errors="coerce"
)

df_raw["bulan"] = (
    df_raw["bulan"]
    .astype(str)
    .str.extract(r"\[(\d{1,2})\]")[0]
)

df_raw["bulan"] = pd.to_numeric(
    df_raw["bulan"],
    errors="coerce"
)

df_raw["tahun"] = pd.to_numeric(
    df_raw["tahun"],
    errors="coerce"
)

df_bersih = df_raw.dropna(
    subset=["tahun", "bulan", "nilai_usd"]
).copy()

df_bulanan = (
    df_bersih
    .groupby(
        ["tahun", "bulan", "jenis_perdagangan"],
        as_index=False
    )
    .agg(
        nilai_usd=("nilai_usd", "sum"),
        jumlah_record=("nilai_usd", "size")
    )
)

df_bulanan["nilai_juta_usd"] = (
    df_bulanan["nilai_usd"] / 1_000_000
)

df_bulanan["bulan"] = (
    df_bulanan["bulan"].astype(int)
)

df_bulanan = df_bulanan.sort_values(
    ["tahun", "bulan", "jenis_perdagangan"]
)

# ==========================================
# SIMPAN HASIL
# ==========================================

for jenis in ["ekspor", "impor"]:

    hasil = df_bulanan[
        df_bulanan["jenis_perdagangan"] == jenis
    ].copy()

    hasil.to_csv(
        FOLDER_PROCESSED /
        f"data_{jenis}_api_2023_2025.csv",
        index=False,
        encoding="utf-8-sig"
    )

df_bulanan.to_csv(
    FOLDER_PROCESSED /
    "data_perdagangan_api_2023_2025.csv",
    index=False,
    encoding="utf-8-sig"
)

# ==========================================
# VALIDASI
# ==========================================

print("\n" + "=" * 65)
print("RINGKASAN HASIL")
print("=" * 65)

print(
    df_bulanan.pivot(
        index=["tahun", "bulan"],
        columns="jenis_perdagangan",
        values="nilai_juta_usd"
    ).round(2)
)

print("\nJUMLAH BULAN PER TAHUN DAN JENIS:")

print(
    df_bulanan.groupby(
        ["tahun", "jenis_perdagangan"]
    )["bulan"].nunique()
)

print("\nJUMLAH BARIS DATA BULANAN:", len(df_bulanan))

print("\nFILE BERHASIL DISIMPAN:")
print(path_raw)
print("data_processed/data_ekspor_api_2023_2025.csv")
print("data_processed/data_impor_api_2023_2025.csv")
print("data_processed/data_perdagangan_api_2023_2025.csv")

print("\nPROSES SELESAI.")