"""Akses data dari database SQLite."""

from __future__ import annotations

import sqlite3
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "economic_intelligence.db"

PDB_NASIONAL = "C. PRODUK DOMESTIK BRUTO"
BULAN_SINGKAT = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def ensure_db() -> Path:
    if not DB_PATH.exists():
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build_database.py")], check=True, cwd=ROOT)
    return DB_PATH


def query(sql: str, params: tuple = ()) -> pd.DataFrame:
    with sqlite3.connect(ensure_db()) as con:
        return pd.read_sql_query(sql, con, params=params)


def pdb_nasional() -> pd.DataFrame:
    df = query("SELECT * FROM v_pdb_nasional")
    q = df[df.triwulan > 0].pivot_table(index=["tahun", "triwulan"], columns="jenis_pertumbuhan", values="nilai")
    q = q.reset_index().sort_values(["tahun", "triwulan"])
    q["label"] = q.tahun.astype(str) + " TW" + q.triwulan.astype(str)
    q["tgl"] = pd.to_datetime(dict(year=q.tahun, month=q.triwulan * 3 - 1, day=15))
    return q


def pdb_tahunan() -> pd.DataFrame:
    return query("SELECT tahun, nilai AS pertumbuhan FROM v_pdb_nasional "
                 "WHERE triwulan = 0 AND jenis_pertumbuhan = 'c-to-c' ORDER BY tahun")


def pdb_sektor(jenis: str = "y-on-y") -> pd.DataFrame:
    df = query("SELECT tahun, triwulan, lapangan_usaha, nilai FROM pdb_pertumbuhan "
               "WHERE level = 'sektor' AND jenis_pertumbuhan = ? AND triwulan > 0", (jenis,))
    df["label"] = df.tahun.astype(str) + " TW" + df.triwulan.astype(str)
    return df


def inflasi_nasional() -> pd.DataFrame:
    df = query("SELECT * FROM inflasi_nasional ORDER BY tanggal")
    df["tanggal"] = pd.to_datetime(df["tanggal"])
    return df


def inflasi_kota(tahun: int, bulan: int) -> pd.DataFrame:
    df = query("SELECT * FROM inflasi_bulanan WHERE tahun = ? AND bulan = ? AND UPPER(nama_wilayah) != 'INDONESIA'",
               (tahun, bulan))
    return df


def tpt() -> pd.DataFrame:
    return query("SELECT * FROM tpt ORDER BY tahun, bulan")


def perdagangan() -> pd.DataFrame:
    df = query("SELECT * FROM perdagangan_bulanan ORDER BY tanggal")
    df["tanggal"] = pd.to_datetime(df["tanggal"])
    return df


def perdagangan_tahunan() -> pd.DataFrame:
    return query("SELECT * FROM v_perdagangan_tahunan ORDER BY tahun")


def sumber_data() -> pd.DataFrame:
    return query("SELECT * FROM sumber_data")


def validasi_inflasi() -> pd.DataFrame:
    return query("SELECT * FROM validasi_inflasi")


def berita() -> pd.DataFrame:
    """Judul berita + label sentimen. DataFrame kosong jika belum diambil."""
    with sqlite3.connect(ensure_db()) as con:
        ada = con.execute("SELECT 1 FROM sqlite_master WHERE name='berita_sentimen'").fetchone()
        if not ada:
            return pd.DataFrame()
        df = pd.read_sql_query("SELECT * FROM berita_sentimen", con)
    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce")
    return df


def diag_korelasi() -> pd.DataFrame:
    return query("SELECT * FROM diag_korelasi")


def diag_musiman() -> pd.DataFrame:
    return query("SELECT * FROM diag_musiman ORDER BY bulan")


def pred_backtest() -> pd.DataFrame:
    return query("SELECT * FROM pred_backtest")


def pred_ramalan() -> pd.DataFrame:
    df = query("SELECT * FROM pred_ramalan")
    df["tanggal"] = pd.to_datetime(df["tanggal"])
    return df
