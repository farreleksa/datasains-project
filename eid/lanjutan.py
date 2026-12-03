"""
Analisis lanjutan: diagnostik, prediktif, preskriptif.

Semua hasil dihitung dari database (bukan angka karangan) dan disimpan ke tabel:
  diag_korelasi, diag_musiman, pred_backtest, pred_ramalan.
Rekomendasi preskriptif disusun saat runtime dari hasil ramalan + aturan yang merujuk dokumen resmi
(lihat REFERENSI). Analisis korelasi menunjukkan keterkaitan, bukan sebab-akibat.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

warnings.filterwarnings("ignore")

HORIZON = 6          # bulan ke depan
ALPHA = 0.20         # selang prediksi 80%
TRAIN_AKHIR = "2024-12-01"   # backtest: latih s.d. Des 2024, uji Jan-Des 2025


# ============================================================ DIAGNOSTIK
def _kuartal(df_bulanan: pd.DataFrame, kolom: str, agg: str) -> pd.Series:
    s = df_bulanan.set_index("tanggal")[kolom]
    return getattr(s.resample("QS"), agg)()


def korelasi_berjeda(pdb: pd.DataFrame, inf: pd.DataFrame, dag: pd.DataFrame, maks_jeda: int = 2) -> pd.DataFrame:
    """Korelasi Pearson antara indikator (triwulan t-k) dan PDB y-on-y (triwulan t), k = 0..maks_jeda."""
    pdb_q = pdb.assign(tanggal=pd.to_datetime(dict(year=pdb.tahun, month=pdb.triwulan * 3 - 2, day=1))) \
               .set_index("tanggal")["y-on-y"]
    dag = dag.copy()
    ek = _kuartal(dag, "ekspor_juta_usd", "sum")
    im = _kuartal(dag, "impor_juta_usd", "sum")
    kandidat = {
        "Ekspor y-on-y (%)": ek.pct_change(4) * 100,
        "Impor y-on-y (%)": im.pct_change(4) * 100,
        "Inflasi y-on-y (%)": _kuartal(inf.dropna(subset=["inflasi_yoy_est"]), "inflasi_yoy_est", "mean"),
    }
    rows = []
    for nama, x in kandidat.items():
        for k in range(maks_jeda + 1):
            d = pd.concat([x.shift(k).rename("x"), pdb_q.rename("y")], axis=1).dropna()
            if len(d) < 8:
                continue
            r, p = stats.pearsonr(d.x, d.y)
            rows.append({"indikator": nama, "jeda_triwulan": k, "r": round(float(r), 3),
                         "p_value": round(float(p), 4), "n": int(len(d))})
    return pd.DataFrame(rows)


def musiman_inflasi(inf: pd.DataFrame) -> pd.DataFrame:
    """Dekomposisi STL inflasi m-to-m (periode 12): rata-rata komponen musiman per bulan kalender."""
    from statsmodels.tsa.seasonal import STL
    s = inf.set_index("tanggal")["inflasi_mtm"].asfreq("MS")
    res = STL(s, period=12, robust=True).fit()
    df = pd.DataFrame({"bulan": s.index.month, "musiman": res.seasonal.values, "mtm": s.values})
    out = df.groupby("bulan").agg(musiman=("musiman", "mean"), mtm_rata2=("mtm", "mean"),
                                  mtm_min=("mtm", "min"), mtm_maks=("mtm", "max")).reset_index()
    out["kekuatan_musiman"] = round(float(max(0, 1 - np.var(res.resid) / np.var(res.resid + res.seasonal))), 3)
    return out.round(3)


# ============================================================ PREDIKTIF
@dataclass
class Seri:
    kode: str
    nama: str
    satuan: str
    s: pd.Series          # indeks bulanan (MS)
    musiman: bool


def _fit_forecast(nama_model: str, train: pd.Series, h: int, musiman: bool):
    """Kembalikan (mean, lower, upper) untuk h langkah."""
    idx = pd.date_range(train.index[-1] + pd.offsets.MonthBegin(), periods=h, freq="MS")
    if nama_model == "Naif":
        if musiman:
            mean = train.iloc[-12:].iloc[:h].to_numpy() if h <= 12 else np.resize(train.iloc[-12:].to_numpy(), h)
            err = (train - train.shift(12)).dropna()
        else:
            mean = np.repeat(train.iloc[-1], h)
            err = train.diff().dropna()
        sd = err.std() * np.sqrt(np.arange(1, h + 1) if not musiman else np.ceil(np.arange(1, h + 1) / 12))
        z = stats.norm.ppf(1 - ALPHA / 2)
        return pd.Series(mean, idx), pd.Series(mean - z * sd, idx), pd.Series(mean + z * sd, idx)
    if nama_model == "ETS":
        from statsmodels.tsa.exponential_smoothing.ets import ETSModel
        m = ETSModel(train, error="add", trend="add", damped_trend=True,
                     seasonal="add" if musiman else None, seasonal_periods=12 if musiman else None).fit(disp=False)
        pr = m.get_prediction(start=len(train), end=len(train) + h - 1).summary_frame(alpha=ALPHA)
        return (pd.Series(pr["mean"].to_numpy(), idx), pd.Series(pr["pi_lower"].to_numpy(), idx),
                pd.Series(pr["pi_upper"].to_numpy(), idx))
    if nama_model == "SARIMA":
        from statsmodels.tsa.statespace.sarimax import SARIMAX
        order, sorder = ((1, 1, 1), (0, 1, 1, 12)) if musiman else ((1, 1, 1), (0, 0, 0, 0))
        m = SARIMAX(train, order=order, seasonal_order=sorder).fit(disp=False)
        f = m.get_forecast(h)
        ci = f.conf_int(alpha=ALPHA)
        return (pd.Series(f.predicted_mean.to_numpy(), idx), pd.Series(ci.iloc[:, 0].to_numpy(), idx),
                pd.Series(ci.iloc[:, 1].to_numpy(), idx))
    raise ValueError(nama_model)


MODEL = ["Naif", "ETS", "SARIMA"]


def seri_prediksi(inf: pd.DataFrame, dag: pd.DataFrame) -> list[Seri]:
    i = inf.dropna(subset=["inflasi_yoy_est"]).set_index("tanggal")["inflasi_yoy_est"].asfreq("MS")
    d = dag.set_index("tanggal")
    return [
        Seri("inflasi", "Inflasi y-on-y", "%", i, False),
        Seri("ekspor", "Ekspor", "juta USD", d["ekspor_juta_usd"].asfreq("MS"), True),
        Seri("impor", "Impor", "juta USD", d["impor_juta_usd"].asfreq("MS"), True),
    ]


def backtest_dan_ramal(series: list[Seri]) -> tuple[pd.DataFrame, pd.DataFrame]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return _backtest_dan_ramal(series)


def _backtest_dan_ramal(series: list[Seri]) -> tuple[pd.DataFrame, pd.DataFrame]:
    bt_rows, fc_rows = [], []
    for sr in series:
        train = sr.s[sr.s.index <= TRAIN_AKHIR]
        test = sr.s[sr.s.index > TRAIN_AKHIR]
        skor = {}
        for m in MODEL:
            try:
                mean, lo, hi = _fit_forecast(m, train, len(test), sr.musiman)
            except Exception:
                continue
            err = test.to_numpy() - mean.to_numpy()
            mae = float(np.mean(np.abs(err)))
            mape = float(np.mean(np.abs(err / test.to_numpy())) * 100) if sr.kode != "inflasi" else np.nan
            cakup = float(np.mean((test.to_numpy() >= lo.to_numpy()) & (test.to_numpy() <= hi.to_numpy())) * 100)
            skor[m] = mae
            bt_rows.append({"seri": sr.kode, "nama": sr.nama, "model": m, "mae": round(mae, 3),
                            "mape": None if np.isnan(mape) else round(mape, 2), "cakupan_pi80": round(cakup, 1),
                            "n_uji": int(len(test))})
            for t, a, f, l, u in zip(test.index, test, mean, lo, hi):
                fc_rows.append({"seri": sr.kode, "jenis": "backtest", "model": m, "tanggal": t, "aktual": a,
                                "ramalan": f, "bawah": l, "atas": u})
        terbaik = min(skor, key=skor.get)
        for r in bt_rows:
            if r["seri"] == sr.kode:
                r["terpilih"] = int(r["model"] == terbaik)
        mean, lo, hi = _fit_forecast(terbaik, sr.s, HORIZON, sr.musiman)
        for t, f, l, u in zip(mean.index, mean, lo, hi):
            fc_rows.append({"seri": sr.kode, "jenis": "ramalan", "model": terbaik, "tanggal": t, "aktual": np.nan,
                            "ramalan": f, "bawah": l, "atas": u})
    bt = pd.DataFrame(bt_rows)
    fc = pd.DataFrame(fc_rows)
    fc["tanggal"] = pd.to_datetime(fc["tanggal"]).dt.strftime("%Y-%m-%d")
    for c in ["ramalan", "bawah", "atas", "aktual"]:
        fc[c] = fc[c].astype(float).round(3)
    return bt, fc


# ============================================================ PRESKRIPTIF
REFERENSI = {
    "PMK31": ("Kementerian Keuangan RI. (2024). Peraturan Menteri Keuangan Nomor 31 Tahun 2024 tentang Sasaran "
              "Inflasi Tahun 2025, Tahun 2026, dan Tahun 2027.",
              "https://jdih.kemenkeu.go.id/download/c9faf001-9da5-472a-a10c-a7f991c3d7a6/31%20Tahun%202024.pdf"),
    "BI_OKT26": ("Bank Indonesia. (2026). Inflasi IHK Oktober 2026 Tetap Terjaga.",
                 "https://www.bi.go.id/id/iru/highlight-news/Pages/Inflasi-IHK-Oktober-2026-Tetap-Terjaga.aspx"),
    "BI_GPIPS": ("Bank Indonesia. (2026). Siaran Pers: Gerakan Pengendalian Inflasi dan Pangan Sejahtera (GPIPS) "
                 "dengan strategi 4K.",
                 "https://www.bi.go.id/id/publikasi/ruang-media/news-release/Pages/sp_2810526.aspx"),
    "BI_2025": ("Bank Indonesia. (2026). Inflasi IHK 2025 Terjaga Dalam Sasaran (Siaran Pers No.28/3/DKom).",
                "https://www.bi.go.id/id/publikasi/ruang-media/news-release/Pages/sp_280326.aspx"),
    "KEMENDAG": ("Infobanknews. (2026, 8 Juli). Kemendag Siapkan 3 Strategi Dongkrak Ekspor di Tengah "
                 "Ketidakpastian Global.",
                 "https://infobanknews.com/kemendag-siapkan-3-strategi-dongkrak-ekspor-di-tengah-ketidakpastian-global"),
    "DPR_EKSPOR": ("Pusat Analisis Keparlemenan DPR RI. (2025). Info Singkat Vol. XVII No. 11: Strategi Peningkatan "
                   "Ekspor Indonesia di Tengah Perang Tarif.",
                   "https://berkas.dpr.go.id/pusaka/files/info_singkat/Info%20Singkat-XVII-11-I-P3DI-Juni-2025-224.pdf"),
    "VOKASI": ("Kementerian Koordinator Bidang Perekonomian RI. (2026, 27 Februari). Link and Match Pengembangan "
               "Kompetensi SDM Muda Nasional dengan Kebutuhan Dunia Usaha dan Industri.",
               "https://www.ekon.go.id/publikasi/detail/6833/link-and-match-pengembangan-kompetensi-sdm-muda-nasional-dengan-kebutuhan-dunia-usaha-dan-industri"),
    "KEMNAKER": ("Infobanknews. (2026). Kemnaker Bidik Penempatan Kerja hingga 2 Juta Orang, Begini Strateginya.",
                 "https://infobanknews.com/kemnaker-bidik-penempatan-kerja-hingga-2-juta-orang-begini-strateginya"),
}

STATUS_SKOR = {"Kritis": 3, "Waspada": 2, "Perhatian": 1, "Normal": 0}


def _fmt(x: float, d: int = 2) -> str:
    return f"{x:,.{d}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def rekomendasi(fc: pd.DataFrame, dag: pd.DataFrame, tpt: pd.DataFrame, berita: pd.DataFrame | None,
                target=(2.5, 1.0)) -> pd.DataFrame:
    """Prioritas perhatian + pilihan tindakan. Setiap baris: fakta dari data, status, opsi, rujukan."""
    out = []
    fc = fc.assign(tanggal=pd.to_datetime(fc.tanggal).dt.strftime("%Y-%m-%d"))
    dag = dag.assign(tanggal=pd.to_datetime(dag.tanggal))
    r = fc[fc.jenis == "ramalan"]
    lo_t, hi_t = target[0] - target[1], target[0] + target[1]

    # 1. Inflasi
    fi = r[r.seri == "inflasi"]
    puncak, atas_maks, bawah_min = fi.ramalan.max(), fi.atas.max(), fi.bawah.min()
    if puncak > hi_t:
        st = "Waspada"
    elif atas_maks > hi_t:
        st = "Perhatian"
    elif puncak < lo_t:
        st = "Perhatian"
    else:
        st = "Normal"
    rentang = (f"{_fmt(puncak)}%" if abs(puncak - fi.ramalan.min()) < 0.005
               else f"{_fmt(fi.ramalan.min())}% sampai {_fmt(puncak)}%")
    fakta = (f"Ramalan inflasi y-on-y {fi.tanggal.min()[:7]} s.d. {fi.tanggal.max()[:7]}: "
             f"{rentang} (selang 80%: {_fmt(bawah_min)}% sampai {_fmt(atas_maks)}%), "
             f"dibanding sasaran {_fmt(lo_t, 1)} sampai {_fmt(hi_t, 1)}%.")
    if st == "Normal":
        opsi = ("Pertahankan pemantauan rutin. Fokus pada periode Hari Besar Keagamaan Nasional, saat strategi 4K "
                "(keterjangkauan harga, ketersediaan pasokan, kelancaran distribusi, komunikasi efektif) biasanya diperkuat.")
    else:
        opsi = ("Perkuat sinergi pengendalian inflasi pangan melalui TPIP/TPID dan GPIPS dengan strategi 4K: "
                "keterjangkauan harga, ketersediaan pasokan, kelancaran distribusi, dan komunikasi efektif untuk "
                "menjaga ekspektasi inflasi.")
    out.append({"aspek": "Stabilitas harga", "status": st, "fakta": fakta, "opsi": opsi,
                "pelaku": "Bank Indonesia, TPIP/TPID, Bapanas", "rujukan": "PMK31;BI_OKT26;BI_GPIPS"})

    # 2. Ekspor & neraca
    fe = r[r.seri == "ekspor"].set_index("tanggal").ramalan
    fm = r[r.seri == "impor"].set_index("tanggal").ramalan
    neraca = fe - fm
    d = dag.set_index(dag.tanggal.dt.strftime("%Y-%m-%d"))
    pembanding = [f"{int(t[:4]) - 1}{t[4:]}" for t in fe.index]
    ek_lalu = d.reindex(pembanding).ekspor_juta_usd.sum()
    g = (fe.sum() / ek_lalu - 1) * 100 if ek_lalu else np.nan
    if (neraca < 0).any():
        st = "Kritis"
    elif g < -5:
        st = "Waspada"
    elif g < 0:
        st = "Perhatian"
    else:
        st = "Normal"
    fakta = (f"Ramalan ekspor {HORIZON} bulan: {_fmt(fe.sum() / 1000, 1)} miliar USD ({_fmt(g, 1)}% dibanding periode "
             f"sama tahun sebelumnya). Ramalan neraca bulanan {_fmt(neraca.min() / 1000, 2)} sampai "
             f"{_fmt(neraca.max() / 1000, 2)} miliar USD.")
    opsi = ("Perluas akses pasar melalui pemanfaatan perjanjian dagang, tingkatkan daya saing eksportir terutama UMKM, "
            "dan diversifikasi pasar serta produk agar ekspor tidak bergantung pada pasar atau komoditas tertentu."
            if st != "Normal" else
            "Kinerja diramalkan tetap tumbuh. Pertahankan diversifikasi pasar dan produk untuk mengurangi kerentanan "
            "terhadap gejolak harga komoditas primer.")
    out.append({"aspek": "Perdagangan internasional", "status": st, "fakta": fakta, "opsi": opsi,
                "pelaku": "Kementerian Perdagangan", "rujukan": "KEMENDAG;DPR_EKSPOR"})

    # 3. Ketenagakerjaan (tanpa ramalan: data 10 titik)
    tn = tpt[tpt.is_nasional == 1].sort_values(["tahun", "bulan"])
    tl = tn.iloc[-1]
    prov = tpt[(tpt.is_nasional == 0) & (tpt.tahun == tl.tahun) & (tpt.bulan == tl.bulan)]
    top = prov.sort_values("nilai_tpt", ascending=False).head(3)
    n_tinggi = int((prov.nilai_tpt > tl.nilai_tpt + 1.5).sum())
    st = "Waspada" if n_tinggi >= 5 else ("Perhatian" if n_tinggi else "Normal")
    fakta = (f"TPT nasional {_fmt(tl.nilai_tpt)}% ({tl.periode} {int(tl.tahun)}); {n_tinggi} provinsi lebih dari 1,5 pp "
             f"di atas nasional. Tertinggi: " + ", ".join(f"{p.nama_wilayah.title()} ({_fmt(p.nilai_tpt)}%)"
                                                            for p in top.itertuples()) + ".")
    opsi = ("Prioritaskan provinsi dengan TPT tertinggi untuk pelatihan vokasi berprinsip link and match, hubungkan "
            "pelatihan dengan penempatan kerja, dan perkuat informasi pasar kerja di luar Jabodetabek dan Jawa.")
    out.append({"aspek": "Ketenagakerjaan", "status": st, "fakta": fakta, "opsi": opsi,
                "pelaku": "Kemnaker, pemerintah daerah", "rujukan": "VOKASI;KEMNAKER"})

    # 4. Sentimen berita
    if berita is not None and len(berita) >= 30:
        neg = (berita.label == "Negatif").mean() * 100
        st = "Waspada" if neg > 55 else ("Perhatian" if neg > 40 else "Normal")
        out.append({"aspek": "Ekspektasi publik (sentimen berita)", "status": st,
                    "fakta": f"{_fmt(neg, 0)}% dari {len(berita)} judul berita ekonomi bernada negatif menurut model AI.",
                    "opsi": ("Komunikasi kebijakan yang efektif (unsur K4 dalam strategi 4K) untuk menjaga ekspektasi; "
                             "tingkatkan bila porsi berita negatif melonjak." if st != "Normal" else
                             "Nada pemberitaan tidak menunjukkan tekanan; pantau perubahan porsi berita negatif per minggu."),
                    "pelaku": "Bank Indonesia, Kementerian/Lembaga terkait", "rujukan": "BI_GPIPS"})

    df = pd.DataFrame(out)
    df["skor"] = df.status.map(STATUS_SKOR)
    df = df.sort_values("skor", ascending=False, kind="stable").reset_index(drop=True)
    df.insert(0, "prioritas", range(1, len(df) + 1))
    return df


# ============================================================ BUILD
def bangun(con, pdb: pd.DataFrame, inf: pd.DataFrame, dag: pd.DataFrame) -> dict:
    """Hitung semua analisis lanjutan dan simpan ke database. Dipanggil oleh scripts/build_database.py."""
    inf = inf.assign(tanggal=pd.to_datetime(inf.tanggal))
    dag = dag.assign(tanggal=pd.to_datetime(dag.tanggal))
    kor = korelasi_berjeda(pdb, inf, dag)
    mus = musiman_inflasi(inf)
    bt, fc = backtest_dan_ramal(seri_prediksi(inf, dag))
    kor.to_sql("diag_korelasi", con, index=False, if_exists="replace")
    mus.to_sql("diag_musiman", con, index=False, if_exists="replace")
    bt.to_sql("pred_backtest", con, index=False, if_exists="replace")
    fc.to_sql("pred_ramalan", con, index=False, if_exists="replace")
    return {"korelasi": len(kor), "musiman": len(mus), "backtest": len(bt), "ramalan": len(fc)}
