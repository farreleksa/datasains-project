import os
import time
import requests
import pandas as pd
from pathlib import Path

# ==================================================
# KONFIGURASI
# ==================================================

API_KEY = os.getenv("BPS_API_KEY")

if not API_KEY:
    raise ValueError("BPS_API_KEY tidak ditemukan.")

URL = "https://webapi.bps.go.id/v1/api/dataexim/"

TAHUN = [2023, 2024, 2025]
KODE_HS = [f"{i:02d}" for i in range(1, 98)]
SUMBER = {
    1: "ekspor",
    2: "impor"
}

folder_raw = Path("data_raw_perdagangan")
folder_processed = Path("data_processed")

folder_raw.mkdir(exist_ok=True)
folder_processed.mkdir(exist_ok=True)

session = requests.Session()

seluruh_data = []
log_api = []

# ==================================================
# FUNGSI PENGAMBILAN DATA
# ==================================================

def ambil_data(sumber, tahun, kode_hs):

    params = {
        "sumber": sumber,
        "periode": 1,
        "kodehs": kode_hs,
        "jenishs": 1,
        "tahun": tahun,
        "key": API_KEY
    }

    for percobaan in range(3):
        try:
            response = session.get(
                URL,
                params=params,
                timeout=90
            )

            response.raise_for_status()
            hasil = response.json()

            return hasil

        except Exception as e:
            print(
                f"  Percobaan {percobaan + 1} gagal: {e}"
            )
            time.sleep(3)

    return None


# ==================================================
# PROSES SELURUH HS, TAHUN, DAN JENIS PERDAGANGAN
# ==================================================

total_permintaan = len(TAHUN) * len(KODE_HS) * len(SUMBER)
selesai = 0

for tahun in TAHUN:

    for sumber, nama_sumber in SUMBER.items():

        print("\n" + "=" * 60)
        print(f"MENGAMBIL DATA {nama_sumber.upper()} {tahun}")
        print("=" * 60)

        for kode_hs in KODE_HS:

            selesai += 1

            print(
                f"[{selesai}/{total_permintaan}] "
                f"{nama_sumber} {tahun} HS {kode_hs}"
            )

            hasil = ambil_data(
                sumber,
                tahun,
                kode_hs
            )

            if hasil is None:
                log_api.append({
                    "tahun": tahun,
                    "jenis_perdagangan": nama_sumber,
                    "kode_hs": kode_hs,
                    "status": "gagal"
                })
                continue

            status = hasil.get("status")
            ketersediaan = hasil.get("data-availability")
            records = hasil.get("data", [])

            log_api.append({
                "tahun": tahun,
                "jenis_perdagangan": nama_sumber,
                "kode_hs": kode_hs,
                "status": status,
                "ketersediaan": ketersediaan,
                "jumlah_record": len(records)
            })

            if records:

                for record in records:
                    record["tahun"] = tahun
                    record["jenis_perdagangan"] = nama_sumber
                    record["kode_hs_request"] = kode_hs

                    seluruh_data.append(record)

            time.sleep(0.15)


# ==================================================
# SIMPAN DATA MENTAH
# ==================================================

df_raw = pd.DataFrame(seluruh_data)

if df_raw.empty:
    raise ValueError("Tidak ada data yang berhasil diambil.")

file_raw = folder_raw / "perdagangan_hs_2023_2025_raw.csv"

df_raw.to_csv(file_raw, index=False)

print("\nDATA MENTAH TERSIMPAN:", file_raw)


# ==================================================
# VALIDASI KOLOM DAN NILAI
# ==================================================

kolom_wajib = [
    "tahun",
    "bulan",
    "value",
    "jenis_perdagangan"
]

for kolom in kolom_wajib:
    if kolom not in df_raw.columns:
        raise ValueError(
            f"Kolom wajib tidak ditemukan: {kolom}"
        )

df_raw["value"] = pd.to_numeric(
    df_raw["value"],
    errors="coerce"
)

# Mengambil nomor bulan dari label API, misalnya [04] April
df_raw["bulan"] = (
    df_raw["bulan"]
    .astype(str)
    .str.extract(r"\[(\d{2})\]")[0]
)

df_raw["bulan"] = pd.to_numeric(
    df_raw["bulan"],
    errors="coerce"
)

df_raw = df_raw.dropna(
    subset=["tahun", "bulan", "value"]
)

df_raw["tahun"] = df_raw["tahun"].astype(int)
df_raw["bulan"] = df_raw["bulan"].astype(int)


# ==================================================
# AGREGASI NILAI PER BULAN
# ==================================================

agregat = (
    df_raw.groupby(
        ["tahun", "bulan", "jenis_perdagangan"],
        as_index=False
    )
    .agg(
        nilai_api=("value", "sum"),
        jumlah_record=("value", "count")
    )
)

nama_bulan = {
    1: "Januari",
    2: "Februari",
    3: "Maret",
    4: "April",
    5: "Mei",
    6: "Juni",
    7: "Juli",
    8: "Agustus",
    9: "September",
    10: "Oktober",
    11: "November",
    12: "Desember"
}

agregat["nama_bulan"] = agregat["bulan"].map(nama_bulan)

# Pisahkan ekspor dan impor
ekspor = agregat[
    agregat["jenis_perdagangan"] == "ekspor"
].drop(columns=["jenis_perdagangan"])

impor = agregat[
    agregat["jenis_perdagangan"] == "impor"
].drop(columns=["jenis_perdagangan"])

ekspor = ekspor.rename(columns={
    "nilai_api": "nilai_ekspor_api",
    "jumlah_record": "jumlah_record_ekspor"
})

impor = impor.rename(columns={
    "nilai_api": "nilai_impor_api",
    "jumlah_record": "jumlah_record_impor"
})

# Simpan hasil agregasi
file_ekspor = folder_processed / "data_ekspor_api_2023_2025.csv"
file_impor = folder_processed / "data_impor_api_2023_2025.csv"

ekspor.to_csv(file_ekspor, index=False)
impor.to_csv(file_impor, index=False)


# ==================================================
# SIMPAN LOG API
# ==================================================

df_log = pd.DataFrame(log_api)

file_log = folder_raw / "log_pengambilan_perdagangan_2023_2025.csv"
df_log.to_csv(file_log, index=False)


# ==================================================
# LAPORAN HASIL
# ==================================================

print("\n" + "=" * 60)
print("PENGAMBILAN DATA PERDAGANGAN SELESAI")
print("=" * 60)

print("Jumlah record mentah:", len(df_raw))

print("\nJUMLAH OBSERVASI EKSPOR PER TAHUN:")
print(ekspor.groupby("tahun").size())

print("\nJUMLAH OBSERVASI IMPOR PER TAHUN:")
print(impor.groupby("tahun").size())

print("\nJUMLAH KODE HS DENGAN DATA:")
print(
    df_log.groupby(
        ["tahun", "jenis_perdagangan"]
    )["jumlah_record"].apply(
        lambda x: (x > 0).sum()
    )
)

print("\nFILE HASIL:")
print(file_raw)
print(file_ekspor)
print(file_impor)
print(file_log)

print("=" * 60)