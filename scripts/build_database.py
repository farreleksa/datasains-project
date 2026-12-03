"""
Membangun database terintegrasi `data/economic_intelligence.db`.

Sumber (tidak dimodifikasi):
- data/processed/data_pdb_clean.csv                      -> pdb_pertumbuhan
- data/raw/data_raw_inflasi_2021_2025.json (diparse ulang)      -> inflasi_bulanan, inflasi_nasional, inflasi_tahunan_resmi
- data/processed/data_tpt.csv                            -> tpt
- data/processed/data_perdagangan_indonesia_2021_2022_final.csv
  + data/processed/data_perdagangan_api_2023_2025.csv    -> perdagangan_bulanan

Jalankan dari root repo:  python scripts/build_database.py
"""

from __future__ import annotations

import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
DB_PATH = ROOT / "data" / "economic_intelligence.db"

BULAN = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]
BULAN_IDX = {nama: i + 1 for i, nama in enumerate(BULAN)}
TRIWULAN_IDX = {"Triwulan I": 1, "Triwulan II": 2, "Triwulan III": 3, "Triwulan IV": 4, "Tahunan": 0}


def read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, encoding="utf-8-sig")


# ---------------------------------------------------------------- PDB
def build_pdb() -> pd.DataFrame:
    df = read_csv(PROC / "data_pdb_clean.csv")
    df["triwulan"] = df["periode"].map(TRIWULAN_IDX)

    # Baris "Tahunan" dari API BPS mengulang angka c-to-c pada kategori q-to-q
    # dan y-on-y. Untuk angka tahunan hanya c-to-c yang bermakna.
    tahunan_duplikat = (df["triwulan"] == 0) & (df["jenis_pertumbuhan"] != "c-to-c")
    df = df[~tahunan_duplikat].copy()

    nama = df["lapangan_usaha"].str.strip()
    is_agregat = nama.str.match(r"^[ABC]\. [A-Z ]+$") & nama.str.isupper()
    is_sektor = nama.str.match(r"^[A-Z](,[A-Z])*\. ") & ~is_agregat
    df["level"] = np.select([is_agregat, is_sektor], ["agregat", "sektor"], default="subsektor")
    df["lapangan_usaha"] = nama

    cols = ["tahun", "periode", "triwulan", "kode_lapangan_usaha", "lapangan_usaha",
            "level", "jenis_pertumbuhan", "nilai"]
    return df[cols].sort_values(["tahun", "triwulan", "kode_lapangan_usaha", "jenis_pertumbuhan"])


# ---------------------------------------------------------------- Inflasi
def parse_inflasi_raw() -> pd.DataFrame:
    """Parse ulang JSON mentah BPS (logika sama dengan olah_data_inflasi.py)."""
    raw = json.loads((ROOT / "data" / "raw" / "data_raw_inflasi_2021_2025.json").read_text(encoding="utf-8"))
    rows = []
    for tahun, isi in raw.items():
        var = isi["var"][0]
        th = isi["tahun"][0]
        turvar = isi["turvar"][0]
        wilayah = {str(v["val"]): v["label"] for v in isi["vervar"]}
        periode = {str(p["val"]): p["label"] for p in isi["turtahun"]}
        content = isi["datacontent"]
        for kw, nw in wilayah.items():
            for kp, npd in periode.items():
                key = f"{kw}{var['val']}{turvar['val']}{th['val']}{kp}"
                if key in content:
                    rows.append({
                        "tahun": int(tahun), "periode": npd, "kode_wilayah": kw,
                        "nama_wilayah": nw.strip(), "nilai": float(content[key]),
                    })
    return pd.DataFrame(rows)


def chain(values: pd.Series) -> float:
    return (np.prod(1 + values / 100.0) - 1) * 100.0


def build_inflasi(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    bulanan = df[df["periode"] != "Tahunan"].copy()
    bulanan["bulan"] = bulanan["periode"].map(BULAN_IDX)
    bulanan = bulanan.rename(columns={"nilai": "inflasi_mtm"})
    bulanan["tanggal"] = pd.to_datetime(dict(year=bulanan.tahun, month=bulanan.bulan, day=1)).dt.strftime("%Y-%m-%d")
    bulanan = bulanan.sort_values(["kode_wilayah", "tahun", "bulan"])

    # y-on-y & year-to-date dihitung dengan chain-linking m-to-m (estimasi).
    def per_wilayah(g: pd.DataFrame) -> pd.DataFrame:
        g = g.sort_values("tanggal").copy()
        idx = (1 + g["inflasi_mtm"] / 100).cumprod()
        # y-on-y hanya valid jika 12 bulan sebelumnya tersedia berurutan
        tgl = pd.to_datetime(g["tanggal"])
        lag = tgl.shift(12)
        valid = (tgl.dt.year - lag.dt.year) * 12 + (tgl.dt.month - lag.dt.month) == 12
        g["inflasi_yoy_est"] = np.where(valid, (idx / idx.shift(12) - 1) * 100, np.nan)
        g["inflasi_ytd_est"] = g.groupby("tahun")["inflasi_mtm"].transform(
            lambda s: (np.cumprod(1 + s / 100) - 1) * 100)
        return g

    bulanan = pd.concat([per_wilayah(g) for _, g in bulanan.groupby("kode_wilayah")], ignore_index=True)
    bulanan[["inflasi_yoy_est", "inflasi_ytd_est"]] = bulanan[["inflasi_yoy_est", "inflasi_ytd_est"]].round(2)

    nasional = bulanan[bulanan["nama_wilayah"].str.upper() == "INDONESIA"].copy()
    nasional = nasional[["tahun", "bulan", "tanggal", "inflasi_mtm", "inflasi_ytd_est", "inflasi_yoy_est"]]

    tahunan = df[df["periode"] == "Tahunan"].rename(columns={"nilai": "inflasi_tahunan"})
    tahunan = tahunan[["tahun", "kode_wilayah", "nama_wilayah", "inflasi_tahunan"]]

    bulanan = bulanan[["tahun", "bulan", "tanggal", "kode_wilayah", "nama_wilayah",
                       "inflasi_mtm", "inflasi_ytd_est", "inflasi_yoy_est"]]
    return bulanan, nasional, tahunan


# ---------------------------------------------------------------- TPT
def build_tpt() -> pd.DataFrame:
    df = read_csv(PROC / "data_tpt.csv")
    df["bulan"] = df["periode"].map(BULAN_IDX)
    df["nama_wilayah"] = df["nama_wilayah"].str.strip()
    df["is_nasional"] = (df["nama_wilayah"].str.upper() == "INDONESIA").astype(int)
    return df[["tahun", "periode", "bulan", "kode_wilayah", "nama_wilayah", "is_nasional", "nilai_tpt"]]


# ---------------------------------------------------------------- Perdagangan
def build_perdagangan() -> pd.DataFrame:
    a = read_csv(PROC / "data_perdagangan_indonesia_2021_2022_final.csv")
    a = pd.DataFrame({
        "tahun": a["tahun"], "bulan": a["bulan"],
        "ekspor_juta_usd": a["nilai_ekspor_juta_usd"],
        "impor_juta_usd": a["nilai_impor_total_juta_usd"],
        "impor_migas_juta_usd": a["nilai_impor_migas_juta_usd"],
        "impor_nonmigas_juta_usd": a["nilai_impor_nonmigas_juta_usd"],
        "sumber": "BPS publikasi (LBDSE / Buletin Impor)",
        "basis_valuasi": "Ekspor FOB - Impor CIF",
    })

    b = read_csv(PROC / "data_perdagangan_api_2023_2025.csv")
    b = b.pivot_table(index=["tahun", "bulan"], columns="jenis_perdagangan",
                      values="nilai_juta_usd", aggfunc="sum").reset_index()
    b = pd.DataFrame({
        "tahun": b["tahun"], "bulan": b["bulan"],
        "ekspor_juta_usd": b["ekspor"], "impor_juta_usd": b["impor"],
        "impor_migas_juta_usd": np.nan, "impor_nonmigas_juta_usd": np.nan,
        "sumber": "BPS Web API dataexim (agregasi HS 2 digit 01-97)",
        "basis_valuasi": "Ekspor FOB - Impor CIF",
    })

    df = pd.concat([a, b], ignore_index=True).sort_values(["tahun", "bulan"])
    df["neraca_juta_usd"] = df["ekspor_juta_usd"] - df["impor_juta_usd"]
    df["status_neraca"] = np.where(df["neraca_juta_usd"] >= 0, "Surplus", "Defisit")
    df["tanggal"] = pd.to_datetime(dict(year=df.tahun, month=df.bulan, day=1)).dt.strftime("%Y-%m-%d")
    for c in ["ekspor_juta_usd", "impor_juta_usd", "neraca_juta_usd"]:
        df[c] = df[c].round(2)
    return df.reset_index(drop=True)


# ---------------------------------------------------------------- Metadata
SUMBER = [
    ("pdb_pertumbuhan", "Laju pertumbuhan PDB menurut lapangan usaha (Seri 2010)", "BPS Web API",
     "2021 TW I - 2025 TW IV", "Triwulanan & tahunan", "Persen",
     "Baris 'Tahunan' untuk q-to-q dan y-on-y dihapus karena duplikat angka c-to-c. 2024-2025 angka sementara."),
    ("inflasi_bulanan", "Inflasi bulanan m-to-m 90/150 kota + nasional", "BPS Web API (var 1)",
     "Jan 2021 - Des 2025", "Bulanan", "Persen",
     "Kolom *_est dihitung dengan chain-linking m-to-m; bukan angka resmi y-on-y BPS."),
    ("inflasi_nasional", "Inflasi nasional m-to-m, ytd (est.), y-on-y (est.)", "Turunan dari inflasi_bulanan",
     "Jan 2021 - Des 2025", "Bulanan", "Persen", "Lihat tabel validasi_inflasi untuk selisih terhadap angka resmi."),
    ("inflasi_tahunan_resmi", "Inflasi tahunan (Desember) resmi", "BPS Web API (periode 'Tahunan')",
     "2021-2023", "Tahunan", "Persen", "API tidak menyediakan angka tahunan 2024-2025."),
    ("tpt", "Tingkat Pengangguran Terbuka per provinsi + nasional", "BPS Web API (var 543)",
     "Feb 2021 - Agu 2025", "Semesteran (Feb, Agu)", "Persen", "Provinsi baru Papua mulai 2023."),
    ("perdagangan_bulanan", "Nilai ekspor, impor, neraca perdagangan", "BPS publikasi (2021-2022) & BPS API dataexim (2023-2025)",
     "Jan 2021 - Des 2025", "Bulanan", "Juta USD",
     "2023-2025 hasil agregasi kode HS; dapat berbeda tipis dari rilis resmi karena revisi."),
    ("berita_sentimen", "Judul berita ekonomi + label sentimen dari model AI", "Google News RSS (judul saja)",
     "Bergantung waktu pengambilan", "Saat skrip dijalankan", "Label + probabilitas",
     "Dibuat oleh scripts/ambil_berita.py; label adalah prediksi model, bukan anotasi manusia."),
]


def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    pdb = build_pdb()
    inf_raw = parse_inflasi_raw()
    inf_bln, inf_nas, inf_thn = build_inflasi(inf_raw)
    tpt = build_tpt()
    dag = build_perdagangan()

    # Validasi: ytd Desember hasil chain vs angka tahunan resmi
    nas_des = inf_nas[inf_nas.bulan == 12][["tahun", "inflasi_ytd_est"]]
    resmi = inf_thn[inf_thn.nama_wilayah.str.upper() == "INDONESIA"][["tahun", "inflasi_tahunan"]]
    val = nas_des.merge(resmi, on="tahun", how="left")
    val["selisih"] = (val["inflasi_ytd_est"] - val["inflasi_tahunan"]).round(2)

    berita_csv = PROC / "berita_sentimen.csv"
    berita = pd.read_csv(berita_csv, encoding="utf-8-sig") if berita_csv.exists() else None

    meta = pd.DataFrame(SUMBER, columns=["tabel", "deskripsi", "sumber", "cakupan", "frekuensi", "satuan", "catatan"])
    info = pd.DataFrame([{"kunci": "dibangun_pada", "nilai": datetime.now(timezone.utc).isoformat(timespec="seconds")}])

    with sqlite3.connect(DB_PATH) as con:
        pdb.to_sql("pdb_pertumbuhan", con, index=False)
        inf_bln.to_sql("inflasi_bulanan", con, index=False)
        inf_nas.to_sql("inflasi_nasional", con, index=False)
        inf_thn.to_sql("inflasi_tahunan_resmi", con, index=False)
        val.to_sql("validasi_inflasi", con, index=False)
        tpt.to_sql("tpt", con, index=False)
        dag.to_sql("perdagangan_bulanan", con, index=False)
        if berita is not None:
            berita.to_sql("berita_sentimen", con, index=False)
        meta.to_sql("sumber_data", con, index=False)
        info.to_sql("info_build", con, index=False)
        con.executescript("""
            CREATE INDEX idx_pdb ON pdb_pertumbuhan(kode_lapangan_usaha, jenis_pertumbuhan, tahun, triwulan);
            CREATE INDEX idx_inf ON inflasi_bulanan(kode_wilayah, tanggal);
            CREATE INDEX idx_tpt ON tpt(kode_wilayah, tahun, bulan);
            CREATE VIEW v_pdb_nasional AS
                SELECT tahun, periode, triwulan, jenis_pertumbuhan, nilai
                FROM pdb_pertumbuhan WHERE lapangan_usaha = 'C. PRODUK DOMESTIK BRUTO';
            CREATE VIEW v_tpt_nasional AS
                SELECT tahun, periode, bulan, nilai_tpt FROM tpt WHERE is_nasional = 1;
            CREATE VIEW v_perdagangan_tahunan AS
                SELECT tahun, ROUND(SUM(ekspor_juta_usd),1) AS ekspor_juta_usd,
                       ROUND(SUM(impor_juta_usd),1) AS impor_juta_usd,
                       ROUND(SUM(neraca_juta_usd),1) AS neraca_juta_usd, COUNT(*) AS jumlah_bulan
                FROM perdagangan_bulanan GROUP BY tahun;
        """)

    # Analisis lanjutan (diagnostik & prediktif) dihitung dari tabel yang baru dibuat
    sys.path.insert(0, str(ROOT))
    from eid import data as eid_data, lanjutan
    with sqlite3.connect(DB_PATH) as con:
        info_lanjut = lanjutan.bangun(con, eid_data.pdb_nasional(), eid_data.inflasi_nasional(), eid_data.perdagangan())

    print(f"Database dibuat: {DB_PATH.relative_to(ROOT)}")
    for nama, d in [("pdb_pertumbuhan", pdb), ("inflasi_bulanan", inf_bln), ("inflasi_nasional", inf_nas),
                    ("tpt", tpt), ("perdagangan_bulanan", dag)]:
        print(f"  {nama:22s} {len(d):6d} baris")
    print(f"  {'berita_sentimen':22s} {len(berita) if berita is not None else 0:6d} baris"
          + ("" if berita is not None else "  (belum ada: jalankan scripts/ambil_berita.py)"))
    print(f"  analisis lanjutan        {info_lanjut}")
    print("\nValidasi inflasi (ytd Desember hasil chain vs resmi):")
    print(val.to_string(index=False))


if __name__ == "__main__":
    main()
