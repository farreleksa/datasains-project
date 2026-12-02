"""
Analisis & peringatan dini berbasis aturan (rule-based).

Setiap peringatan memuat: fakta (angka dari database), aturan yang dipakai,
dan status. Tidak ada klaim sebab-akibat; interpretasi dipisahkan dari fakta.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from eid import data

# Sasaran inflasi BI (PMK 101/PMK.010/2021 & PMK 124/PMK.010/2017)
TARGET_INFLASI = {2021: (3.0, 1.0), 2022: (3.0, 1.0), 2023: (3.0, 1.0), 2024: (2.5, 1.0), 2025: (2.5, 1.0)}

STATUS_URUT = {"Kritis": 3, "Waspada": 2, "Perhatian": 1, "Normal": 0}


@dataclass
class Peringatan:
    modul: str
    indikator: str
    status: str          # Normal | Perhatian | Waspada | Kritis
    nilai: str
    fakta: str
    aturan: str


def fn(x: float, d: int = 2, plus: bool = False) -> str:
    """Format angka gaya Indonesia (koma desimal, titik ribuan)."""
    s = f"{x:+,.{d}f}" if plus else f"{x:,.{d}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def target_inflasi(tahun: int) -> tuple[float, float]:
    return TARGET_INFLASI.get(tahun, (2.5, 1.0))


def pct_change(a: float, b: float) -> float:
    return (a / b - 1) * 100 if b else np.nan


# ------------------------------------------------------------------ KPI
def kpi() -> dict:
    pdb = data.pdb_nasional()
    inf = data.inflasi_nasional()
    tpt = data.tpt()
    dag = data.perdagangan()

    p_last, p_prev = pdb.iloc[-1], pdb.iloc[-2]
    i_last = inf.dropna(subset=["inflasi_yoy_est"]).iloc[-1]
    i_prev = inf.dropna(subset=["inflasi_yoy_est"]).iloc[-2]
    t_nas = tpt[tpt.is_nasional == 1].sort_values(["tahun", "bulan"])
    t_last = t_nas.iloc[-1]
    t_yoy = t_nas[(t_nas.tahun == t_last.tahun - 1) & (t_nas.bulan == t_last.bulan)].iloc[0]

    th = int(dag.tahun.max())
    cur, prv = dag[dag.tahun == th], dag[dag.tahun == th - 1]

    return {
        "pdb": {"nilai": p_last["y-on-y"], "delta": p_last["y-on-y"] - p_prev["y-on-y"], "periode": p_last.label},
        "inflasi": {"nilai": i_last.inflasi_yoy_est, "delta": i_last.inflasi_yoy_est - i_prev.inflasi_yoy_est,
                    "periode": f"{data.BULAN_SINGKAT[int(i_last.bulan) - 1]} {int(i_last.tahun)}",
                    "target": target_inflasi(int(i_last.tahun))},
        "tpt": {"nilai": t_last.nilai_tpt, "delta": t_last.nilai_tpt - t_yoy.nilai_tpt,
                "periode": f"{t_last.periode} {int(t_last.tahun)}"},
        "neraca": {"nilai": cur.neraca_juta_usd.sum() / 1000, "delta": (cur.neraca_juta_usd.sum() - prv.neraca_juta_usd.sum()) / 1000,
                   "periode": f"Jan-Des {th}", "bulan_surplus": int((cur.neraca_juta_usd > 0).sum())},
        "ekspor": {"nilai": cur.ekspor_juta_usd.sum() / 1000,
                   "growth": pct_change(cur.ekspor_juta_usd.sum(), prv.ekspor_juta_usd.sum()), "periode": str(th)},
        "impor": {"nilai": cur.impor_juta_usd.sum() / 1000,
                  "growth": pct_change(cur.impor_juta_usd.sum(), prv.impor_juta_usd.sum()), "periode": str(th)},
    }


# ------------------------------------------------------------------ Tren
def tren_linear(y: pd.Series) -> float:
    """Kemiringan OLS per periode (satuan indikator per periode)."""
    y = pd.Series(y).dropna().to_numpy(dtype=float)
    if len(y) < 3:
        return np.nan
    x = np.arange(len(y))
    return float(np.polyfit(x, y, 1)[0])


def perdagangan_yoy() -> pd.DataFrame:
    d = data.perdagangan().copy()
    for c in ["ekspor_juta_usd", "impor_juta_usd"]:
        d[c.replace("_juta_usd", "_yoy")] = d[c].pct_change(12) * 100
    d["neraca_3b"] = d["neraca_juta_usd"].rolling(3).mean()
    return d


def sektor_terkini() -> pd.DataFrame:
    s = data.pdb_sektor("y-on-y")
    last = s[(s.tahun == s.tahun.max())]
    last = last[last.triwulan == last.triwulan.max()]
    prev = s[(s.tahun == last.tahun.iloc[0] - 1) & (s.triwulan == last.triwulan.iloc[0])]
    m = last.merge(prev[["lapangan_usaha", "nilai"]], on="lapangan_usaha", suffixes=("", "_tahun_lalu"))
    return m.sort_values("nilai", ascending=False)


# ------------------------------------------------------------------ Peringatan
def peringatan() -> list[Peringatan]:
    out: list[Peringatan] = []

    # 1. PDB
    pdb = data.pdb_nasional()
    last = pdb.iloc[-1]
    yoy = pdb["y-on-y"].to_numpy()
    if last["y-on-y"] < 0:
        st = "Kritis"
    elif last["y-on-y"] < 4.5:
        st = "Waspada"
    elif last["y-on-y"] < 5.0 or (yoy[-1] < yoy[-2] < yoy[-3]):
        st = "Perhatian"
    else:
        st = "Normal"
    out.append(Peringatan(
        "Pertumbuhan Ekonomi", "PDB y-on-y", st, f"{fn(last['y-on-y'], 2)}%",
        f"{last.label}: {fn(last['y-on-y'], 2)}% (triwulan sebelumnya {fn(pdb.iloc[-2]['y-on-y'], 2)}%).",
        "Kritis < 0%; Waspada < 4,5%; Perhatian < 5,0% atau turun 2 triwulan berturut-turut."))

    sek = sektor_terkini()
    neg = sek[sek.nilai < 0]
    out.append(Peringatan(
        "Pertumbuhan Ekonomi", "Sektor terkontraksi", "Waspada" if len(neg) >= 2 else ("Perhatian" if len(neg) == 1 else "Normal"),
        f"{len(neg)} dari {len(sek)} sektor",
        ("Sektor dengan pertumbuhan y-on-y negatif: " + "; ".join(f"{r.lapangan_usaha} ({fn(r.nilai, 2)}%)" for r in neg.itertuples()))
        if len(neg) else "Tidak ada sektor dengan pertumbuhan y-on-y negatif pada triwulan terakhir.",
        "Perhatian = 1 sektor negatif; Waspada >= 2 sektor negatif."))

    # 2. Inflasi
    inf = data.inflasi_nasional().dropna(subset=["inflasi_yoy_est"])
    il = inf.iloc[-1]
    tgt, tol = target_inflasi(int(il.tahun))
    lo, hi = tgt - tol, tgt + tol
    v = il.inflasi_yoy_est
    if v > hi + 1 or v < 0:
        st = "Kritis"
    elif v > hi or v < lo:
        st = "Waspada"
    elif v > hi - 0.3 or v < lo + 0.3:
        st = "Perhatian"
    else:
        st = "Normal"
    out.append(Peringatan(
        "Stabilitas Harga", "Inflasi y-on-y (est.)", st, f"{fn(v, 2)}%",
        f"{data.BULAN_SINGKAT[int(il.bulan) - 1]} {int(il.tahun)}: {fn(v, 2)}% terhadap sasaran {fn(tgt,1)}±{fn(tol,0)}% ({fn(lo,1)}–{fn(hi,1)}%).",
        "Kritis jika > batas atas +1 pp atau < 0%; Waspada di luar rentang sasaran; Perhatian dalam 0,3 pp dari batas."))

    n_defl = int((data.inflasi_nasional().query("tahun == @il.tahun").inflasi_mtm < 0).sum())
    out.append(Peringatan(
        "Stabilitas Harga", "Bulan deflasi (m-to-m)", "Perhatian" if n_defl >= 3 else "Normal", f"{n_defl} bulan",
        f"Jumlah bulan dengan inflasi m-to-m negatif pada {int(il.tahun)}: {n_defl}.",
        "Perhatian jika >= 3 bulan deflasi dalam satu tahun kalender."))

    # 3. Ketenagakerjaan
    t = data.tpt()
    tn = t[t.is_nasional == 1].sort_values(["tahun", "bulan"])
    tl = tn.iloc[-1]
    ty = tn[(tn.tahun == tl.tahun - 1) & (tn.bulan == tl.bulan)].iloc[0]
    d = tl.nilai_tpt - ty.nilai_tpt
    out.append(Peringatan(
        "Ketenagakerjaan", "TPT nasional", "Waspada" if d > 0.3 else ("Perhatian" if d > 0 else "Normal"),
        f"{fn(tl.nilai_tpt, 2)}%",
        f"{tl.periode} {int(tl.tahun)}: {fn(tl.nilai_tpt, 2)}% ({fn(d, 2, plus=True)} pp dibanding {ty.periode} {int(ty.tahun)}).",
        "Dibandingkan periode survei yang sama tahun sebelumnya. Perhatian jika naik; Waspada jika naik > 0,3 pp."))

    prov = t[(t.is_nasional == 0) & (t.tahun == tl.tahun) & (t.bulan == tl.bulan)]
    tinggi = prov[prov.nilai_tpt > tl.nilai_tpt + 1.5].sort_values("nilai_tpt", ascending=False)
    out.append(Peringatan(
        "Ketenagakerjaan", "Provinsi TPT tinggi", "Perhatian" if len(tinggi) else "Normal", f"{len(tinggi)} provinsi",
        ("TPT > nasional +1,5 pp: " + ", ".join(f"{r.nama_wilayah.title()} ({fn(r.nilai_tpt, 2)}%)" for r in tinggi.itertuples()))
        if len(tinggi) else "Tidak ada provinsi dengan TPT > nasional +1,5 pp.",
        "Provinsi dengan TPT melebihi angka nasional lebih dari 1,5 pp."))

    # 4. Perdagangan
    dg = perdagangan_yoy()
    dl = dg.iloc[-1]
    n_def = int((dg[dg.tahun == dl.tahun].neraca_juta_usd < 0).sum())
    out.append(Peringatan(
        "Perdagangan Internasional", "Neraca perdagangan", "Kritis" if dl.neraca_juta_usd < 0 else ("Waspada" if n_def else "Normal"),
        f"{fn(dl.neraca_juta_usd / 1000, 2, plus=True)} miliar USD",
        f"{data.BULAN_SINGKAT[int(dl.bulan) - 1]} {int(dl.tahun)}: {dl.status_neraca.lower()} {fn(abs(dl.neraca_juta_usd) / 1000, 2)} miliar USD; "
        f"{n_def} bulan defisit sepanjang {int(dl.tahun)}.",
        "Kritis jika bulan terakhir defisit; Waspada jika ada bulan defisit dalam tahun berjalan."))

    e3 = dg.ekspor_juta_usd.tail(3).sum()
    e3p = dg.ekspor_juta_usd.iloc[-15:-12].sum()
    g = pct_change(e3, e3p)
    out.append(Peringatan(
        "Perdagangan Internasional", "Ekspor 3 bulan (y-on-y)", "Waspada" if g < -5 else ("Perhatian" if g < 0 else "Normal"),
        f"{fn(g, 1, plus=True)}%",
        f"Total ekspor 3 bulan terakhir {fn(e3 / 1000, 1)} miliar USD vs {fn(e3p / 1000, 1)} miliar USD periode sama tahun lalu.",
        "Perhatian jika tumbuh negatif; Waspada jika turun > 5%."))

    i3 = dg.impor_juta_usd.tail(3).sum()
    i3p = dg.impor_juta_usd.iloc[-15:-12].sum()
    gi = pct_change(i3, i3p)
    out.append(Peringatan(
        "Perdagangan Internasional", "Impor 3 bulan (y-on-y)", "Perhatian" if gi < -5 else "Normal",
        f"{fn(gi, 1, plus=True)}%",
        f"Total impor 3 bulan terakhir {fn(i3 / 1000, 1)} miliar USD vs {fn(i3p / 1000, 1)} miliar USD periode sama tahun lalu.",
        "Perhatian jika impor turun > 5% (impor bahan baku/modal yang melemah dapat mendahului perlambatan produksi)."))

    # 5. Sentimen berita (model AI), hanya jika data berita sudah diambil
    b = data.berita()
    if len(b) >= 30:
        neg = (b.label == "Negatif").mean() * 100
        out.append(Peringatan(
            "Sentimen Berita", "Judul berita bernada negatif", "Waspada" if neg > 55 else ("Perhatian" if neg > 40 else "Normal"),
            f"{fn(neg, 0)}%",
            f"{int((b.label == 'Negatif').sum())} dari {len(b)} judul berita ekonomi diklasifikasikan Negatif oleh model AI.",
            "Perhatian jika > 40% judul negatif; Waspada jika > 55%. Label berasal dari prediksi model, bukan anotasi manusia."))

    return sorted(out, key=lambda p: -STATUS_URUT[p.status])


def peringatan_df() -> pd.DataFrame:
    return pd.DataFrame([asdict(p) for p in peringatan()])


def ringkasan_status() -> dict[str, str]:
    """Status terburuk per modul."""
    df = peringatan_df()
    df["skor"] = df.status.map(STATUS_URUT)
    worst = df.sort_values("skor", ascending=False).groupby("modul").first()
    return worst["status"].to_dict()


# ------------------------------------------------------------------ Judul berbasis data
def _streak_surplus(neraca: pd.Series) -> int:
    n = 0
    for v in neraca[::-1]:
        if v <= 0:
            break
        n += 1
    return n


def judul() -> dict[str, str]:
    """Satu kalimat temuan utama per modul, disusun dari angka di database."""
    k = kpi()
    pdb = data.pdb_nasional()
    tgt = k["inflasi"]["target"]
    lo, hi = tgt[0] - tgt[1], tgt[0] + tgt[1]
    v = k["inflasi"]["nilai"]
    posisi = "di dalam" if lo <= v <= hi else ("di atas" if v > hi else "di bawah")

    sek = sektor_terkini()
    n5 = int((sek.nilai >= 5).sum())

    tn = data.tpt().query("is_nasional == 1")
    terendah = k["tpt"]["nilai"] <= tn.nilai_tpt.min()

    dag = data.perdagangan()
    streak = _streak_surplus(dag.neraca_juta_usd.to_numpy())

    al = peringatan_df()
    n_sinyal = int((al.status != "Normal").sum())

    romawi = {1: "I", 2: "II", 3: "III", 4: "IV"}
    p = pdb.iloc[-1]
    per_pdb = f"TW {romawi[int(p.triwulan)]} {int(p.tahun)}"
    d = k["tpt"]["delta"]
    arah = f"turun {fn(abs(d))} pp" if d < 0 else f"naik {fn(d)} pp"
    if streak == len(dag):
        dagang = (f"Neraca perdagangan surplus di seluruh {streak} bulan sejak Januari 2021; "
                  f"total {k['neraca']['periode'][-4:]} {fn(k['neraca']['nilai'], 1)} miliar USD.")
    else:
        dagang = (f"Neraca perdagangan surplus {streak} bulan berturut-turut; "
                  f"total {k['neraca']['periode'][-4:]} {fn(k['neraca']['nilai'], 1)} miliar USD.")
    return {
        "ringkasan": f"Ekonomi tumbuh {fn(k['pdb']['nilai'])}% pada {per_pdb}, "
                     f"inflasi {fn(v)}% {posisi} sasaran BI.",
        "pdb": f"PDB tumbuh {fn(k['pdb']['nilai'])}% (y-on-y) pada {per_pdb}; "
               f"{n5} dari {len(sek)} sektor tumbuh 5% atau lebih.",
        "inflasi": f"Inflasi {fn(v)}% pada {k['inflasi']['periode']}, {posisi} rentang sasaran {fn(lo, 1)} sampai {fn(hi, 1)}%.",
        "tpt": f"Pengangguran terbuka {fn(k['tpt']['nilai'])}% pada {k['tpt']['periode']}"
               + (", terendah sejak 2021." if terendah else f", {arah} dari tahun lalu."),
        "dagang": dagang,
        "intel": f"{n_sinyal} dari {len(al)} indikator yang dipantau memberi sinyal perlu perhatian.",
    }
