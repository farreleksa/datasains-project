"""Uji integritas database & logika analisis. Jalankan: pytest -q"""

import sqlite3
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DB = ROOT / "data" / "economic_intelligence.db"


@pytest.fixture(scope="session", autouse=True)
def build_db():
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_database.py")], check=True, cwd=ROOT)


def q(sql):
    with sqlite3.connect(DB) as con:
        return pd.read_sql_query(sql, con)


def test_tabel_lengkap():
    t = set(q("SELECT name FROM sqlite_master WHERE type IN ('table','view')").name)
    for name in ["pdb_pertumbuhan", "inflasi_bulanan", "inflasi_nasional", "tpt", "perdagangan_bulanan",
                 "sumber_data", "v_pdb_nasional", "v_tpt_nasional", "v_perdagangan_tahunan"]:
        assert name in t


def test_pdb_nasional_20_triwulan_tanpa_duplikat():
    d = q("SELECT * FROM v_pdb_nasional WHERE triwulan > 0 AND jenis_pertumbuhan = 'y-on-y'")
    assert len(d) == 20
    assert not d.duplicated(["tahun", "triwulan"]).any()
    assert d.nilai.between(-10, 15).all()


def test_pdb_17_sektor_per_triwulan():
    d = q("SELECT tahun, triwulan, COUNT(DISTINCT lapangan_usaha) n FROM pdb_pertumbuhan "
          "WHERE level='sektor' AND jenis_pertumbuhan='y-on-y' AND triwulan>0 GROUP BY 1,2")
    assert (d.n == 17).all()


def test_tahunan_hanya_c_to_c():
    d = q("SELECT DISTINCT jenis_pertumbuhan FROM pdb_pertumbuhan WHERE triwulan = 0")
    assert list(d.jenis_pertumbuhan) == ["c-to-c"]


def test_inflasi_nasional_60_bulan_berurutan():
    d = q("SELECT tanggal FROM inflasi_nasional ORDER BY tanggal")
    t = pd.to_datetime(d.tanggal)
    assert len(t) == 60
    assert (t.diff().dropna().dt.days.between(28, 31)).all()


def test_inflasi_chain_sesuai_angka_resmi():
    v = q("SELECT * FROM validasi_inflasi WHERE inflasi_tahunan IS NOT NULL")
    assert len(v) >= 3
    assert v.selisih.abs().max() <= 0.05


def test_tpt_nasional_dan_rentang_wajar():
    d = q("SELECT * FROM tpt")
    assert (d.is_nasional == 1).sum() == 10
    assert d.nilai_tpt.between(0, 20).all()


def test_perdagangan_60_bulan_dan_neraca_konsisten():
    d = q("SELECT * FROM perdagangan_bulanan")
    assert len(d) == 60
    assert not d.duplicated(["tahun", "bulan"]).any()
    assert d[["ekspor_juta_usd", "impor_juta_usd"]].notna().all().all()
    assert ((d.ekspor_juta_usd - d.impor_juta_usd - d.neraca_juta_usd).abs() < 0.02).all()
    assert d.ekspor_juta_usd.between(10_000, 40_000).all()


def test_peringatan_terbentuk_dan_status_valid():
    from eid import analytics
    df = analytics.peringatan_df()
    assert len(df) >= 8
    assert set(df.status) <= {"Normal", "Perhatian", "Waspada", "Kritis"}
    assert df.fakta.str.len().gt(10).all()


def test_format_angka_indonesia():
    from eid.analytics import fn
    assert fn(1234.5, 1) == "1.234,5"
    assert fn(0.35, 2, plus=True) == "+0,35"


def test_analisis_lanjutan_tersimpan_dan_konsisten():
    kor = q("SELECT * FROM diag_korelasi")
    assert len(kor) == 9 and kor.r.between(-1, 1).all() and kor.p_value.between(0, 1).all()
    mus = q("SELECT * FROM diag_musiman")
    assert len(mus) == 12
    bt = q("SELECT * FROM pred_backtest")
    assert set(bt.seri) == {"inflasi", "ekspor", "impor"}
    assert (bt.groupby("seri").terpilih.sum() == 1).all()
    fc = q("SELECT * FROM pred_ramalan WHERE jenis = 'ramalan'")
    assert (fc.groupby("seri").size() == 6).all()
    assert (fc.bawah <= fc.ramalan).all() and (fc.ramalan <= fc.atas).all()


def test_rekomendasi_berurutan_dan_bersumber():
    from eid import data, lanjutan
    rk = lanjutan.rekomendasi(data.pred_ramalan(), data.perdagangan(), data.tpt(), None)
    assert list(rk.prioritas) == list(range(1, len(rk) + 1))
    assert rk.skor.is_monotonic_decreasing
    for ruj in rk.rujukan:
        assert all(k in lanjutan.REFERENSI for k in ruj.split(";"))
