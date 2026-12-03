"""
Indonesia Economic Intelligence Dashboard
Jalankan:  streamlit run dashboard/app.py

Arah desain: tema mengikuti tampilan bps.go.id atas permintaan pemilik proyek (token di docs/design.md).
- Tipografi: Inter, padanan terdekat huruf situs referensi.
- Warna: navy BPS (#002b6a, #003c80) sebagai jangkar, biru langit (#0093dd) untuk ikon dan pita info,
  oranye (#e27303) hanya untuk satu kepala panel (sinyal peringatan), latar #eef0f2.
- Logo dan nama lembaga BPS tidak dipakai: dashboard ini proyek mahasiswa, bukan produk resmi BPS.
- Motif identitas: kalimat temuan berbasis data di setiap pita judul halaman.
- Tema terang tetap (presentasi/proyektor). Gerak: hanya transisi hover.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eid import analytics as an  # noqa: E402
from eid import data  # noqa: E402
from eid import sentimen as sm  # noqa: E402
from eid import lanjutan as lanjut  # noqa: E402
import subprocess  # noqa: E402
from charts import (AQUA, BAND, BLUE, DIVERGING, GRID, INK, INK2, NEG, ORANGE, POS,  # noqa: E402
                    ICONS, STATUS_ICON, end_label, style)

fn = an.fn
CFG = {"displayModeBar": False}


def bln(ts) -> str:
    return f"{data.BULAN_SINGKAT[ts.month - 1]} {ts.year}"


st.set_page_config(page_title="Indonesia Economic Intelligence", layout="wide", initial_sidebar_state="auto")

# ------------------------------------------------------------------ CSS
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root { --navy-900:#002b6a; --navy-800:#0b2358; --navy-700:#1f3d80; --navy-600:#003c80; --sky:#0093dd;
        --sky-text:#0072b1; --orange:#e27303; --page:#eef0f2; --card:#ffffff; --panel:#f1f5f9; --line:#e5e7eb;
        --ink:#111111; --muted:#575757; --good:#006c10; --bad:#b42324; }
.stApp, .stApp p, .stApp div, .stApp label, .stApp button, .stApp input, .stApp li, .stApp h1, .stApp h2, .stApp h3,
.stApp span:not([data-testid="stIconMaterial"]) { font-family:"Inter", system-ui, sans-serif; }
.stApp { background: var(--page); }
.block-container { padding-top: 1.6rem; padding-bottom: 2rem; max-width: 1320px; }
h1, h2, h3 { color: var(--ink); }
a, button, summary, select, label, [role="button"], [role="tab"], [role="radio"] { cursor:pointer; }

/* --- sidebar: bilah navigasi navy --- */
section[data-testid="stSidebar"] { background: var(--navy-900); }
section[data-testid="stSidebar"] * { color:#ffffff !important; }
section[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.14); margin: 1rem 0; }
.brand { font-weight:800; font-style:italic; font-size:1.08rem; letter-spacing:.01em; line-height:1.25; text-transform:none; }
.brand-sub { font-size:.8rem; color:#c9d6ea !important; margin-top:4px; }
.nav-label { font-size:.75rem; font-weight:600; color:#c9d6ea !important; margin:0 0 6px 2px; }
section[data-testid="stSidebar"] [role="radiogroup"] { gap: 2px; }
section[data-testid="stSidebar"] [role="radiogroup"] label { width:100%; padding:9px 12px; border-radius:8px; margin:0;
        transition: background .15s ease; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:not([data-testid="stMarkdownContainer"]) { display:none; }
section[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: rgba(255,255,255,.08); }
section[data-testid="stSidebar"] [role="radiogroup"] label[data-selected="true"] { background: #0072b1; }
section[data-testid="stSidebar"] [role="radiogroup"] label[data-selected="true"] p { font-weight:700; }
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:focus-visible) { outline:2px solid #ffffff; outline-offset:2px; }
section[data-testid="stSidebar"] [role="radiogroup"] label p { font-size:.93rem; }


/* --- hero navy --- */
.hero { background: linear-gradient(160deg, var(--navy-800) 0%, var(--navy-700) 100%); border-radius:16px;
        padding:40px 32px 32px 32px; margin-bottom:34px; text-align:center; }
.hero .headline { color:#fff; margin:0 auto; text-align:center; max-width:980px; }
.hero .meta { color:#d3def0; margin:12px auto 28px auto; }
.page-band { background: linear-gradient(160deg, var(--navy-800) 0%, var(--navy-700) 100%); border-radius:16px;
        padding:26px 30px; margin-bottom:28px; }
.page-band .kicker { color:#8fd0f3; }
.page-band .headline { color:#fff; }
.page-band .meta { color:#d3def0; margin:10px 0 0 0; }
.kicker { font-size:.85rem; font-weight:600; margin-bottom:8px; }
.headline { font-size:clamp(1.5rem, 2.5vw, 2.3rem); font-weight:700; line-height:1.22; letter-spacing:-.01em; margin:0; }
.meta { font-size:.88rem; }
.ind-grid { display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap:20px; }
.ind { background: var(--card); border-radius:16px; padding:24px 16px 20px 16px; text-align:center; }
.ind svg { display:block; margin:0 auto 10px auto; }
.ind-title { color: var(--navy-600); font-weight:700; font-size:1.02rem; line-height:1.3; min-height:2.6em; }
.ind-value { color: var(--muted); font-weight:600; font-size:2.3rem; line-height:1.1; margin-top:12px; }
.ind-unit { color: var(--muted); font-size:.95rem; }
.ind-delta { font-size:.85rem; font-weight:600; margin-top:12px; }
.ind-period { color: var(--muted); font-size:.95rem; margin-top:4px; }
@media (max-width: 1000px) { .ind-grid { grid-template-columns: repeat(2, minmax(0,1fr)); } }
@media (max-width: 560px) { .hero, .page-band { padding:22px 16px; } .ind-grid { grid-template-columns: 1fr; } }

/* --- judul bagian gaya "Informasi Terbaru" --- */
.sec-title { font-size:1.3rem; font-weight:600; color:var(--ink); margin:8px 0 4px 0; letter-spacing:-.01em; }
.sec-sub { font-size:.88rem; color:var(--muted); margin:0 0 12px 0; }

/* --- panel oranye (kepala) --- */
.opanel { background:var(--card); border-radius:16px; overflow:hidden; }
.opanel-head { background: var(--orange); color:#fff; text-align:center; font-weight:700; font-size:1.25rem; padding:16px 20px; }
.opanel-body { padding:20px 22px 22px 22px; }
.olist { background: var(--panel); border-radius:12px; padding:6px 20px; }

/* --- panel sorotan biru & tahukah anda --- */
.spot { background: var(--sky); border-radius:16px; padding:26px 30px; color:#fff; display:flex; flex-wrap:wrap;
        align-items:center; justify-content:space-between; gap:12px; margin:8px 0 6px 0; }
.spot-title { font-size:1.55rem; font-weight:700; }
.spot-val { font-size:1.35rem; font-weight:700; }
.tahukah { background: var(--navy-600); border-radius:16px; padding:28px 34px; color:#fff; margin-top:10px; }
.tahukah-label { font-size:.8rem; font-weight:600; color:#cfe3f6; }
.tahukah-q { font-size:1.35rem; line-height:1.45; margin-top:10px; font-weight:400; }
.tahukah-src { font-size:.82rem; color:#cfe3f6; margin-top:12px; }

/* --- kartu umum --- */
.card { background:var(--card); border-radius:16px; padding:18px 20px; height:100%; }
.kpi-label { font-size:.9rem; color:var(--navy-600); font-weight:700; }
.kpi-value { font-size:2rem; font-weight:600; color:var(--muted); line-height:1.15; margin-top:6px; }
.kpi-value small { font-size:.95rem; font-weight:500; color:var(--muted); margin-left:3px; }
.kpi-delta { font-size:.85rem; margin-top:8px; font-weight:600; }
.kpi-sub { font-size:.82rem; color:var(--muted); margin-top:2px; }
.good { color:var(--good); } .bad { color:var(--bad); } .flat { color:var(--muted); }
.chip { display:inline-flex; align-items:center; gap:6px; padding:3px 10px; border-radius:6px;
        font-size:.78rem; font-weight:600; border:1px solid var(--line); background:#fff; color:var(--ink); white-space:nowrap; }
.chip i { font-style:normal; }
.chip i.st-Normal, section[data-testid="stSidebar"] .chip i.st-Normal { color:#0aac23 !important; }
.chip i.st-Perhatian, section[data-testid="stSidebar"] .chip i.st-Perhatian { color:#fbb315 !important; }
.chip i.st-Waspada, section[data-testid="stSidebar"] .chip i.st-Waspada { color:#f18a59 !important; }
.chip i.st-Kritis, section[data-testid="stSidebar"] .chip i.st-Kritis { color:#dc3c3d !important; }
section[data-testid="stSidebar"] .chip { background:rgba(255,255,255,.08); border-color:rgba(255,255,255,.18); }
.alert-row { display:flex; gap:16px; padding:14px 0; border-top:1px solid var(--line); align-items:flex-start; }
.alert-row:first-child { border-top:none; }
.alert-main { flex:1; min-width:0; }
.alert-ind { font-weight:700; color:var(--navy-600); font-size:.95rem; }
.alert-fakta { color:#333; font-size:.88rem; margin-top:3px; }
.alert-rule { color:var(--muted); font-size:.78rem; margin-top:4px; }
.alert-val { font-weight:700; color:var(--ink); font-size:1rem; text-align:right; white-space:nowrap; }
@media (max-width: 640px) { .alert-row { flex-wrap:wrap; gap:8px 12px; } .alert-main { flex-basis:100%; order:3; }
  .alert-val { text-align:left; } .spot-title { font-size:1.25rem; } .spot-val { font-size:1.2rem; } }
.note { font-size:.8rem; color:var(--muted); }
.interp { background:#fff; padding:20px 24px; border-radius:16px; font-size:.92rem; color:#1f2833; line-height:1.65; }
.interp b { color: var(--navy-600); }
div[data-testid="stPlotlyChart"] { background:#fff; border-radius:16px; padding:14px 12px 6px 12px; }
div[data-testid="stExpander"] details { background:#fff; border-radius:12px; border:1px solid var(--line); }

/* --- footer navy --- */
.foot { background: var(--navy-900); border-radius:16px; padding:28px 32px; color:#fff; margin-top:44px;
        display:grid; grid-template-columns: 1.4fr 1fr 1fr; gap:24px; font-size:.86rem; line-height:1.6; }
.foot-brand { font-weight:800; font-style:italic; font-size:1.05rem; margin-bottom:8px; }
.foot h4 { color:#fff; font-size:.92rem; font-weight:700; margin:0 0 6px 0; padding:0; }
.foot a { color:#ffffff; text-decoration:underline; }
.foot .muted { color:#c9d6ea; }
@media (max-width: 800px) { .foot { grid-template-columns: 1fr; } }
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------------ data (cache)
@st.cache_data(show_spinner="Memuat database ekonomi...")
def load():
    return dict(
        pdb=data.pdb_nasional(), pdb_thn=data.pdb_tahunan(),
        inf=data.inflasi_nasional(), tpt=data.tpt(), dag=an.perdagangan_yoy(),
        dag_thn=data.perdagangan_tahunan(), kpi=an.kpi(), alerts=an.peringatan_df(),
        status=an.ringkasan_status(), sumber=data.sumber_data(), val=data.validasi_inflasi(),
        judul=an.judul(), berita=data.berita(),
    )


try:
    D = load()
except Exception as exc:  # database hilang/rusak: jelaskan penyebab dan langkah perbaikan
    st.error(f"Database tidak dapat dibaca ({type(exc).__name__}: {exc}).")
    st.markdown("Bangun ulang database dari folder utama repo dengan perintah `python scripts/build_database.py`, "
                "lalu muat ulang halaman ini.")
    st.stop()


# ------------------------------------------------------------------ komponen
def head(kicker: str, headline: str, meta: str) -> None:
    st.markdown(f'<div class="page-band"><div class="kicker">{kicker}</div><h1 class="headline">{headline}</h1>'
                f'<div class="meta">{meta}</div></div>', unsafe_allow_html=True)


def section(title: str, sub: str = "") -> None:
    st.markdown(f'<h2 class="sec-title">{title}</h2>'
                + (f'<div class="sec-sub">{sub}</div>' if sub else '<div style="height:8px"></div>'),
                unsafe_allow_html=True)


def chip(status: str, text: str | None = None) -> str:
    return (f'<span class="chip"><i class="st-{status}" aria-hidden="true">{STATUS_ICON[status]}</i>'
            f'{text or status}</span>')


def _arah(delta, higher_is_good, good="good", bad="bad", flat="flat"):
    if delta is None or higher_is_good is None or abs(delta) < 1e-9:
        return flat, ""
    up = delta > 0
    return (good if up == higher_is_good else bad), ("▲" if up else "▼")


def kpi_card(label: str, value: str, unit: str, delta: float | None, delta_txt: str,
             higher_is_good: bool | None, sub: str) -> str:
    cls, arrow = _arah(delta, higher_is_good)
    return (f'<div class="card"><div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{value}<small>{unit}</small></div>'
            f'<div class="kpi-delta {cls}">{arrow} {delta_txt}</div>'
            f'<div class="kpi-sub">{sub}</div></div>')


def ind_card(icon: str, title: str, value: str, unit: str, delta, delta_txt: str, higher_is_good, period: str) -> str:
    """Kartu indikator gaya referensi: ikon, judul navy, angka besar, satuan, periode."""
    cls, arrow = _arah(delta, higher_is_good)
    return (f'<div class="ind">{ICONS[icon]}<div class="ind-title">{title}</div>'
            f'<div class="ind-value">{value}</div><div class="ind-unit">{unit}</div>'
            f'<div class="ind-delta {cls}">{arrow} {delta_txt}</div><div class="ind-period">{period}</div></div>')


def orange_panel(title: str, inner_html: str) -> str:
    return (f'<div class="opanel"><div class="opanel-head">{title}</div>'
            f'<div class="opanel-body"><div class="olist">{inner_html}</div></div></div>')


def xr(fig: go.Figure) -> None:
    """Sumbu waktu dibatasi ke rentang tahun terpilih, label per tahun."""
    fig.update_xaxes(range=[f"{t0 - 1}-12-01", f"{t1}-12-31"], dtick="M12", tickformat="%Y", tick0=f"{t0}-01-01")
    fig.update_layout(margin=dict(r=56))


def table(df: pd.DataFrame, label: str = "Lihat tabel data") -> None:
    with st.expander(label):
        st.dataframe(df, width="stretch", hide_index=True)


def singkat(nama: str, n: int = 30) -> str:
    """Nama lapangan usaha dipendekkan agar muat di layar sempit; nama lengkap ada di tabel."""
    import re
    nama = re.sub(r"^[A-Z,]+\. ", "", nama)
    return nama if len(nama) <= n else nama[: n - 1].rstrip(" ,;") + "…"


def kosong(pesan: str) -> None:
    st.info(pesan)


def alert_rows(df: pd.DataFrame, show_rule: bool = True) -> str:
    rows = []
    for r in df.itertuples():
        rule = f'<div class="alert-rule">Aturan: {r.aturan}</div>' if show_rule else ""
        rows.append(f'<div class="alert-row"><div style="min-width:104px">{chip(r.status)}</div>'
                    f'<div class="alert-main"><div class="alert-ind">{r.indikator} '
                    f'<span class="note">· {r.modul}</span></div>'
                    f'<div class="alert-fakta">{r.fakta}</div>{rule}</div>'
                    f'<div class="alert-val">{r.nilai}</div></div>')
    return "".join(rows)


def alert_list(df: pd.DataFrame, show_rule: bool = True) -> None:
    st.markdown('<div class="card">' + alert_rows(df, show_rule) + "</div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.markdown('<div class="brand">Indonesia Economic Intelligence</div>'
                '<div class="brand-sub">Data BPS 2021 sampai 2025</div>', unsafe_allow_html=True)
    st.markdown("---")
    st.markdown('<div class="nav-label">MODUL</div>', unsafe_allow_html=True)
    halaman = st.radio("Modul", [
        "Ringkasan Eksekutif", "Pertumbuhan Ekonomi", "Stabilitas Harga",
        "Ketenagakerjaan", "Perdagangan Internasional", "Sentimen Berita (AI)", "Analisis Lanjutan", "Economic Intelligence",
    ], label_visibility="collapsed")
    st.markdown("---")
    rentang = st.slider("Rentang tahun", 2021, 2025, (2021, 2025))
    st.markdown("---")
    st.markdown('<div class="nav-label">STATUS PER MODUL</div>', unsafe_allow_html=True)
    for m, s in D["status"].items():
        st.markdown(f'<div style="margin:5px 0">{chip(s, m)}</div>', unsafe_allow_html=True)
    st.markdown("---")
    st.caption("Sumber: BPS Web API dan publikasi BPS. Basis data: economic_intelligence.db (SQLite).")

t0, t1 = rentang
J = D["judul"]


def in_range(df: pd.DataFrame, col: str = "tahun") -> pd.DataFrame:
    return df[(df[col] >= t0) & (df[col] <= t1)]


K = D["kpi"]

# ================================================================== 1. RINGKASAN
if halaman == "Ringkasan Eksekutif":
    tg = K["inflasi"]["target"]
    per_pdb = J["ringkasan"].split(" pada ")[1].split(",")[0]
    cards = "".join([
        ind_card("pdb", "Pertumbuhan Ekonomi (y-on-y)", fn(K["pdb"]["nilai"]), "Persen", K["pdb"]["delta"],
                 f'{fn(K["pdb"]["delta"], 2, True)} pp dari TW lalu', True, per_pdb),
        ind_card("inflasi", "Inflasi Tahunan (estimasi)", fn(K["inflasi"]["nilai"]), "Persen", None,
                 f'Sasaran BI {fn(tg[0], 1)}±{fn(tg[1], 0)}%', None, K["inflasi"]["periode"]),
        ind_card("tpt", "Tingkat Pengangguran Terbuka", fn(K["tpt"]["nilai"]), "Persen", K["tpt"]["delta"],
                 f'{fn(K["tpt"]["delta"], 2, True)} pp dari tahun lalu', False, K["tpt"]["periode"]),
        ind_card("neraca", "Neraca Perdagangan", fn(K["neraca"]["nilai"], 1), "Miliar USD", K["neraca"]["delta"],
                 f'{fn(K["neraca"]["delta"], 1, True)} miliar dari 2024', True, K["neraca"]["periode"]),
    ])
    st.markdown(f'<div class="hero"><h1 class="headline">{J["ringkasan"]}</h1>'
                f'<div class="meta">Indikator makroekonomi terakhir yang tersedia di BPS.</div>'
                f'<div class="ind-grid">{cards}</div></div>', unsafe_allow_html=True)

    left, right = st.columns([1.35, 1], gap="large")
    with left:
        top = D["alerts"][D["alerts"].status != "Normal"]
        if len(top):
            st.markdown(orange_panel("Sinyal yang Perlu Diperhatikan", alert_rows(top, show_rule=False)),
                        unsafe_allow_html=True)
        else:
            kosong("Semua indikator berstatus Normal pada periode terakhir. Lihat modul Economic Intelligence untuk rinciannya.")
    with right:
        cc = st.columns(2)
        cc[0].markdown(kpi_card("Ekspor 2025 (miliar USD)", fn(K["ekspor"]["nilai"], 1), "", K["ekspor"]["growth"],
                                f'{fn(K["ekspor"]["growth"], 1, True)}% dari 2024', True, "Nilai FOB"), unsafe_allow_html=True)
        cc[1].markdown(kpi_card("Impor 2025 (miliar USD)", fn(K["impor"]["nilai"], 1), "", K["impor"]["growth"],
                                f'{fn(K["impor"]["growth"], 1, True)}% dari 2024', None, "Nilai CIF"), unsafe_allow_html=True)
        st.write("")
        section("Apakah pertumbuhan bertahan di atas 5%?", "PDB y-on-y per triwulan; garis = 5%.")
        pdb = in_range(D["pdb"])
        fig = go.Figure(go.Scatter(x=pdb.tgl, y=pdb["y-on-y"], customdata=pdb.label, mode="lines+markers",
                                   line=dict(color=BLUE, width=2), marker=dict(size=7, line=dict(color="white", width=2)),
                                   name="PDB y-on-y", hovertemplate="%{customdata}: %{y:.2f}%<extra></extra>"))
        fig.add_hline(y=5, line=dict(color=INK2, width=1))
        style(fig, height=230, ytitle="%", legend=False, hover="closest")
        xr(fig)
        st.plotly_chart(fig, width="stretch", config=CFG)

    st.markdown(f'<div class="spot"><div class="spot-title">Periode data terakhir</div>'
                f'<div class="spot-val">PDB {per_pdb} · Inflasi {K["inflasi"]["periode"]} · TPT {K["tpt"]["periode"]}</div></div>',
                unsafe_allow_html=True)

    st.write("")
    a, b = st.columns(2, gap="large")
    with a:
        section("Apakah inflasi berada di dalam sasaran?", "Area biru = rentang sasaran inflasi Bank Indonesia.")
        inf = in_range(D["inf"]).dropna(subset=["inflasi_yoy_est"])
        if inf.empty:
            kosong("Inflasi y-on-y baru tersedia mulai Januari 2022 karena butuh 12 bulan data. Perluas rentang tahun.")
        else:
            fig = go.Figure()
            for th, (t, tol) in an.TARGET_INFLASI.items():
                if t0 <= th <= t1:
                    fig.add_shape(type="rect", x0=f"{th}-01-01", x1=f"{th}-12-31", y0=t - tol, y1=t + tol,
                                  fillcolor=BAND, line_width=0, layer="below")
            fig.add_trace(go.Scatter(x=inf.tanggal, y=inf.inflasi_yoy_est, mode="lines", line=dict(color=BLUE, width=2),
                                     name="Inflasi y-on-y", hovertemplate="%{x|%m/%Y}: %{y:.2f}%<extra></extra>"))
            style(fig, height=260, ytitle="%", legend=False, hover="closest")
            xr(fig)
            st.plotly_chart(fig, width="stretch", config=CFG)
    with b:
        section("Kapan neraca perdagangan melemah?", "Biru = surplus, merah = defisit, dalam miliar USD.")
        dg = in_range(D["dag"])
        fig = go.Figure(go.Bar(x=dg.tanggal, y=dg.neraca_juta_usd / 1000,
                               marker_color=np.where(dg.neraca_juta_usd >= 0, POS, NEG),
                               hovertemplate="%{x|%m/%Y}: %{y:.2f} miliar USD<extra></extra>"))
        style(fig, height=260, ytitle="miliar USD", legend=False, hover="closest")
        xr(fig)
        st.plotly_chart(fig, width="stretch", config=CFG)

    iy_all = D["inf"].dropna(subset=["inflasi_yoy_est"]).reset_index(drop=True)
    pk_i = int(iy_all.inflasi_yoy_est.idxmax())
    pk = iy_all.loc[pk_i]
    balik = None
    for r in iy_all.loc[pk_i + 1:].itertuples():
        t_, tol_ = an.target_inflasi(int(r.tahun))
        if t_ - tol_ <= r.inflasi_yoy_est <= t_ + tol_:
            balik = r
            break
    kalimat = (f"Inflasi tahunan Indonesia sempat mencapai {fn(pk.inflasi_yoy_est)}% pada {bln(pk.tanggal)}, "
               f"tertinggi dalam data 2022 sampai 2025")
    kalimat += (f", lalu kembali ke rentang sasaran BI pada {bln(pd.Timestamp(balik.tanggal))}." if balik is not None else ".")
    st.markdown(f'<div class="tahukah"><div class="tahukah-label">TAHUKAH ANDA?</div>'
                f'<div class="tahukah-q">{kalimat}</div>'
                f'<div class="tahukah-src">Dihitung dari inflasi bulanan BPS (estimasi y-on-y).</div></div>',
                unsafe_allow_html=True)

# ================================================================== 2. PDB
elif halaman == "Pertumbuhan Ekonomi":
    head("Pertumbuhan Ekonomi", J["pdb"], "Laju pertumbuhan PDB Seri 2010, nasional dan 17 lapangan usaha. Sumber: BPS.")
    jenis = st.segmented_control("Ukuran pertumbuhan", ["y-on-y", "q-to-q", "c-to-c"], default="y-on-y",
                                 help="y-on-y: terhadap triwulan sama tahun lalu · q-to-q: terhadap triwulan sebelumnya · c-to-c: kumulatif")
    jenis = jenis or "y-on-y"

    pdb = in_range(D["pdb"])
    a, b = st.columns([1.6, 1])
    with a:
        section(f"Bagaimana PDB bergerak per triwulan? ({jenis})", "Garis abu = 5%.")
        fig = go.Figure(go.Scatter(x=pdb.tgl, y=pdb[jenis], customdata=pdb.label, mode="lines+markers", line=dict(color=BLUE, width=2),
                                   marker=dict(size=8, line=dict(color="white", width=2)),
                                   hovertemplate="%{customdata}: %{y:.2f}%<extra></extra>", name=jenis))
        last = pdb.iloc[-1]
        end_label(fig, last.tgl, last[jenis], f"{fn(last[jenis])}%")
        if jenis != "q-to-q":
            fig.add_hline(y=5, line=dict(color=INK2, width=1), annotation_text="5%", annotation_position="left")
        style(fig, height=340, ytitle="%", legend=False, hover="closest")
        xr(fig)
        fig.update_layout(margin=dict(r=56))
        st.plotly_chart(fig, width="stretch", config=CFG)
    with b:
        section("Pertumbuhan tahunan", "Kumulatif setahun (c-to-c).")
        ty = in_range(D["pdb_thn"])
        fig = go.Figure(go.Bar(x=ty.tahun.astype(str), y=ty.pertumbuhan, marker_color=BLUE, text=[f"{fn(v)}%" for v in ty.pertumbuhan],
                               textposition="outside", textfont=dict(color=INK), width=0.55,
                               hovertemplate="%{x}: %{y:.2f}%<extra></extra>"))
        style(fig, height=340, ytitle="%", legend=False, hover="closest")
        fig.update_yaxes(range=[0, max(ty.pertumbuhan) * 1.2])
        fig.update_xaxes(type="category")
        st.plotly_chart(fig, width="stretch", config=CFG)

    sek = data.pdb_sektor(jenis)
    sek = in_range(sek)
    labels = sek.sort_values(["tahun", "triwulan"]).label.unique().tolist()
    pilih = st.select_slider("Triwulan untuk peringkat sektor", options=labels, value=labels[-1])
    cur = sek[sek.label == pilih].sort_values("nilai")
    th, tw = int(pilih[:4]), int(pilih[-1])
    prev = data.pdb_sektor(jenis)
    prev = prev[(prev.tahun == th - 1) & (prev.triwulan == tw)].set_index("lapangan_usaha").nilai
    cur["tahun_lalu"] = cur.lapangan_usaha.map(prev)
    nama = cur.lapangan_usaha.map(singkat)

    a, b = st.container(), st.container()
    with a:
        section(f"Sektor mana yang memimpin dan tertinggal? {pilih.replace('TW', 'TW ')}", "Batang = triwulan terpilih · titik abu = periode sama tahun lalu.")
        fig = go.Figure()
        fig.add_trace(go.Bar(y=nama, x=cur.nilai, orientation="h", name=pilih,
                             marker_color=np.where(cur.nilai >= 0, POS, NEG),
                             hovertemplate="%{y}: %{x:.2f}%<extra></extra>"))
        if cur.tahun_lalu.notna().any():
            fig.add_trace(go.Scatter(y=nama, x=cur.tahun_lalu, mode="markers", name="Tahun lalu",
                                     marker=dict(color=INK2, size=8, line=dict(color="white", width=2)),
                                     hovertemplate="Tahun lalu: %{x:.2f}%<extra></extra>"))
        style(fig, height=520, ytitle="", legend=False, hover="y unified")
        fig.update_yaxes(automargin=True)
        fig.update_xaxes(showgrid=True, gridcolor=GRID, ticksuffix="%")
        fig.update_yaxes(gridcolor="rgba(0,0,0,0)", tickfont=dict(size=11, color=INK))
        st.plotly_chart(fig, width="stretch", config=CFG)
    with b:
        section("Bagaimana tiap sektor bergerak dari waktu ke waktu?", "Biru = tumbuh, merah = kontraksi, abu = sekitar nol.")
        hm = sek.pivot_table(index="lapangan_usaha", columns="label", values="nilai")
        hm = hm[labels]
        hm.index = [singkat(x) for x in hm.index]
        lim = float(np.nanpercentile(np.abs(hm.values), 95))
        fig = go.Figure(go.Heatmap(z=hm.values, x=hm.columns, y=hm.index, colorscale=DIVERGING, zmid=0,
                                   zmin=-lim, zmax=lim, xgap=2, ygap=2,
                                   colorbar=dict(thickness=10, ticksuffix="%", outlinewidth=0),
                                   hovertemplate="%{y}<br>%{x}: %{z:.2f}%<extra></extra>"))
        style(fig, height=520, legend=False, hover="closest")
        fig.update_yaxes(gridcolor="rgba(0,0,0,0)", zeroline=False, tickfont=dict(size=10, color=INK), autorange="reversed")
        fig.update_xaxes(tickangle=-45, tickfont=dict(size=10))
        st.plotly_chart(fig, width="stretch", config=CFG)

    table(pdb[["label", "y-on-y", "q-to-q", "c-to-c"]].rename(columns={"label": "Periode"}), "Tabel PDB nasional")

# ================================================================== 3. INFLASI
elif halaman == "Stabilitas Harga":
    head("Stabilitas Harga", J["inflasi"], "Inflasi nasional bulanan dan tahunan serta sebaran antarkota IHK. Sumber: BPS.")
    inf = in_range(D["inf"])
    iy = inf.dropna(subset=["inflasi_yoy_est"])
    if iy.empty:
        kosong("Inflasi y-on-y baru tersedia mulai Januari 2022 karena perhitungannya butuh 12 bulan data sebelumnya. "
               "Geser rentang tahun di sidebar agar mencakup 2022 atau setelahnya.")
        st.stop()

    c = st.columns(4)
    last = iy.iloc[-1]
    tg = an.target_inflasi(int(last.tahun))
    c[0].markdown(kpi_card("Inflasi y-on-y (est.)", fn(last.inflasi_yoy_est), "%", None,
                           f"Sasaran {fn(tg[0], 1)}±{fn(tg[1], 0)}%", None, bln(last.tanggal)), unsafe_allow_html=True)
    c[1].markdown(kpi_card("Inflasi m-to-m", fn(last.inflasi_mtm), "%", None, "Bulan terakhir", None,
                           bln(last.tanggal)), unsafe_allow_html=True)
    c[2].markdown(kpi_card("Puncak y-on-y", fn(iy.inflasi_yoy_est.max()), "%", None,
                           bln(iy.loc[iy.inflasi_yoy_est.idxmax()].tanggal), None, "Dalam rentang terpilih"),
                  unsafe_allow_html=True)
    c[3].markdown(kpi_card("Bulan deflasi", str(int((inf.inflasi_mtm < 0).sum())), " bulan", None,
                           f"dari {len(inf)} bulan", None, "Inflasi m-to-m < 0"), unsafe_allow_html=True)
    st.write("")

    section("Apakah inflasi berada di dalam sasaran BI?", "Area biru = rentang sasaran. y-on-y dihitung dengan chain-linking m-to-m (lihat catatan).")
    fig = go.Figure()
    for th, (t, tol) in an.TARGET_INFLASI.items():
        if t0 <= th <= t1:
            fig.add_shape(type="rect", x0=f"{th}-01-01", x1=f"{th}-12-31", y0=t - tol, y1=t + tol,
                          fillcolor=BAND, line_width=0, layer="below")
    fig.add_trace(go.Scatter(x=iy.tanggal, y=iy.inflasi_yoy_est, mode="lines", line=dict(color=BLUE, width=2),
                             name="y-on-y", hovertemplate="%{x|%m/%Y}: %{y:.2f}%<extra></extra>"))
    pk = iy.loc[iy.inflasi_yoy_est.idxmax()]
    fig.add_annotation(x=pk.tanggal, y=pk.inflasi_yoy_est, text=f"Puncak {fn(pk.inflasi_yoy_est)}%",
                       showarrow=False, yshift=12, font=dict(color=INK, size=12))
    end_label(fig, last.tanggal, last.inflasi_yoy_est, f"{fn(last.inflasi_yoy_est)}%")
    style(fig, height=330, ytitle="%", legend=False, hover="closest")
    xr(fig)
    st.plotly_chart(fig, width="stretch", config=CFG)

    a, b = st.columns([1.3, 1])
    with a:
        section("Kapan terjadi deflasi bulanan?", "Inflasi m-to-m. Biru = inflasi, merah = deflasi.")
        fig = go.Figure(go.Bar(x=inf.tanggal, y=inf.inflasi_mtm, marker_color=np.where(inf.inflasi_mtm >= 0, POS, NEG),
                               hovertemplate="%{x|%m/%Y}: %{y:.2f}%<extra></extra>"))
        style(fig, height=320, ytitle="%", legend=False, hover="closest")
        xr(fig)
        st.plotly_chart(fig, width="stretch", config=CFG)
    with b:
        tanggal = sorted(D["inf"].dropna(subset=["inflasi_yoy_est"]).tanggal.dt.strftime("%Y-%m").unique())
        pilih = st.selectbox("Periode sebaran kota", tanggal[::-1], index=0)
        th, bl = map(int, pilih.split("-"))
        kota = data.inflasi_kota(th, bl).dropna(subset=["inflasi_yoy_est"]).sort_values("inflasi_yoy_est")
        sel = pd.concat([kota.head(7), kota.tail(7)]).drop_duplicates()
        nas = float(D["inf"].query("tahun == @th and bulan == @bl").inflasi_yoy_est.iloc[0])
        section("Kota mana yang paling jauh dari angka nasional?", f"{len(kota)} kota IHK · garis = nasional ({fn(nas)}%).")
        fig = go.Figure(go.Bar(y=sel.nama_wilayah.str.title(), x=sel.inflasi_yoy_est, orientation="h",
                               marker_color=np.where(sel.inflasi_yoy_est > nas, ORANGE, BLUE),
                               hovertemplate="%{y}: %{x:.2f}%<extra></extra>"))
        fig.add_vline(x=nas, line=dict(color=INK, width=1))
        style(fig, height=330, legend=False, hover="closest")
        fig.update_xaxes(showgrid=True, gridcolor=GRID, ticksuffix="%")
        fig.update_yaxes(gridcolor="rgba(0,0,0,0)", tickfont=dict(size=11, color=INK))
        st.plotly_chart(fig, width="stretch", config=CFG)
        st.markdown('<span class="note">Oranye = di atas nasional · biru = di bawah nasional.</span>', unsafe_allow_html=True)

    with st.expander("Catatan metodologi & validasi"):
        st.markdown("API BPS hanya menyediakan inflasi **m-to-m**. Inflasi y-on-y dan year-to-date dihitung dengan "
                    "*chain-linking*: (∏(1 + m/100) − 1) × 100. Angka ini adalah **estimasi**, bukan rilis resmi y-on-y BPS. "
                    "Validasi terhadap angka tahunan resmi (Desember) yang tersedia di API:")
        st.dataframe(D["val"], hide_index=True, width="stretch")
    table(inf[["tanggal", "inflasi_mtm", "inflasi_ytd_est", "inflasi_yoy_est"]].assign(tanggal=lambda d: d.tanggal.dt.strftime("%Y-%m")))

# ================================================================== 4. TPT
elif halaman == "Ketenagakerjaan":
    head("Ketenagakerjaan", J["tpt"], "Tingkat Pengangguran Terbuka hasil Sakernas Februari dan Agustus. Sumber: BPS.")
    tpt = in_range(D["tpt"])
    nas = tpt[tpt.is_nasional == 1].copy()
    nas["label"] = nas.periode.str.slice(0, 3) + " " + nas.tahun.astype(str)

    a, b = st.columns([1.4, 1])
    with a:
        section("Apakah pengangguran terus turun?", "Survei Februari dan Agustus ditampilkan sebagai dua seri agar musiman tidak tercampur.")
        fig = go.Figure()
        for per, col in [("Februari", BLUE), ("Agustus", ORANGE)]:
            s = nas[nas.periode == per]
            fig.add_trace(go.Scatter(x=s.tahun, y=s.nilai_tpt, mode="lines+markers", name=per,
                                     line=dict(color=col, width=2), marker=dict(size=8, line=dict(color="white", width=2)),
                                     hovertemplate=per + " %{x}: %{y:.2f}%<extra></extra>"))
            end_label(fig, s.tahun.iloc[-1], s.nilai_tpt.iloc[-1], f"{per[:3]} {fn(s.nilai_tpt.iloc[-1])}%",
                      yshift=10 if per == "Agustus" else -10)
        style(fig, height=330, ytitle="%", hover="x unified")
        fig.update_xaxes(dtick=1, range=[t0 - 0.2, t1 + 0.8])
        fig.update_layout(margin=dict(r=40))
        st.plotly_chart(fig, width="stretch", config=CFG)
    with b:
        last = nas.iloc[-1]
        first = nas[nas.periode == last.periode].iloc[0]
        st.markdown(kpi_card("TPT terkini", fn(last.nilai_tpt), "%", last.nilai_tpt - first.nilai_tpt,
                             f"{fn(last.nilai_tpt - first.nilai_tpt, 2, True)} pp sejak {first.periode} {first.tahun}", False,
                             f"{last.periode} {last.tahun}"), unsafe_allow_html=True)
        st.write("")
        prov_last = tpt[(tpt.is_nasional == 0) & (tpt.tahun == last.tahun) & (tpt.bulan == last.bulan)]
        st.markdown(kpi_card("Rentang antarprovinsi", f"{fn(prov_last.nilai_tpt.min())}–{fn(prov_last.nilai_tpt.max())}", "%", None,
                             f"{len(prov_last)} provinsi", None,
                             f"Tertinggi: {prov_last.loc[prov_last.nilai_tpt.idxmax()].nama_wilayah.title()}"),
                    unsafe_allow_html=True)

    periode_opts = (nas.periode + " " + nas.tahun.astype(str)).tolist()[::-1]
    pilih = st.selectbox("Periode provinsi", periode_opts)
    per, th = pilih.split(" ")
    th = int(th)
    prov = D["tpt"][(D["tpt"].is_nasional == 0) & (D["tpt"].tahun == th) & (D["tpt"].periode == per)].sort_values("nilai_tpt")
    prev = D["tpt"][(D["tpt"].is_nasional == 0) & (D["tpt"].tahun == th - 1) & (D["tpt"].periode == per)].set_index("nama_wilayah").nilai_tpt
    prov["delta"] = prov.nama_wilayah.map(prev)
    prov["delta"] = prov.nilai_tpt - prov["delta"]
    nas_v = float(D["tpt"].query("is_nasional == 1 and tahun == @th and periode == @per").nilai_tpt.iloc[0])

    a, b = st.columns(2)
    with a:
        section(f"Provinsi mana yang di atas nasional? {pilih}", f"Garis = nasional ({fn(nas_v)}%). Oranye = di atas nasional.")
        fig = go.Figure(go.Bar(y=prov.nama_wilayah.str.title(), x=prov.nilai_tpt, orientation="h",
                               marker_color=np.where(prov.nilai_tpt > nas_v, ORANGE, BLUE),
                               hovertemplate="%{y}: %{x:.2f}%<extra></extra>"))
        fig.add_vline(x=nas_v, line=dict(color=INK, width=1))
        style(fig, height=820, legend=False, hover="closest")
        fig.update_xaxes(showgrid=True, gridcolor=GRID, ticksuffix="%", side="top")
        fig.update_yaxes(gridcolor="rgba(0,0,0,0)", tickfont=dict(size=11, color=INK))
        st.plotly_chart(fig, width="stretch", config=CFG)
    with b:
        pv = prov.dropna(subset=["delta"]).sort_values("delta")
        section(f"Provinsi mana yang memburuk sejak {per} {th - 1}?", "Biru = TPT turun (membaik), merah = naik (memburuk). Satuan: poin persen.")
        if len(pv):
            fig = go.Figure(go.Bar(y=pv.nama_wilayah.str.title(), x=pv.delta, orientation="h",
                                   marker_color=np.where(pv.delta <= 0, POS, NEG),
                                   hovertemplate="%{y}: %{x:+.2f} pp<extra></extra>"))
            style(fig, height=820, legend=False, hover="closest")
            fig.update_xaxes(showgrid=True, gridcolor=GRID, side="top", zeroline=True, zerolinecolor=INK2)
            fig.update_yaxes(gridcolor="rgba(0,0,0,0)", tickfont=dict(size=11, color=INK))
            st.plotly_chart(fig, width="stretch", config=CFG)
        else:
            st.info("Tidak ada data tahun sebelumnya untuk periode ini.")
    table(prov[["nama_wilayah", "nilai_tpt", "delta"]].rename(columns={"nama_wilayah": "Provinsi", "nilai_tpt": "TPT (%)", "delta": "Perubahan (pp)"}))

# ================================================================== 5. PERDAGANGAN
elif halaman == "Perdagangan Internasional":
    head("Perdagangan Internasional", J["dagang"], "Ekspor (FOB), impor (CIF), dan neraca perdagangan bulanan. Sumber: BPS.")
    dg = in_range(D["dag"])
    dt = in_range(D["dag_thn"])

    c = st.columns(3)
    cur, prv = dt.iloc[-1], (dt.iloc[-2] if len(dt) > 1 else None)
    for col, lab, k in [(c[0], "Ekspor", "ekspor_juta_usd"), (c[1], "Impor", "impor_juta_usd"), (c[2], "Neraca", "neraca_juta_usd")]:
        g = (cur[k] / prv[k] - 1) * 100 if prv is not None else None
        col.markdown(kpi_card(f"{lab} {int(cur.tahun)}", fn(cur[k] / 1000, 1), " miliar USD", g,
                              f"{fn(g, 1, True)}% vs {int(prv.tahun)}" if g is not None else "",
                              True if lab != "Impor" else None, f"{int(cur.jumlah_bulan)} bulan"), unsafe_allow_html=True)
    st.write("")

    section("Seberapa lebar jarak ekspor dan impor?", "Nilai bulanan dalam miliar USD.")
    fig = go.Figure()
    for k, nm, col in [("ekspor_juta_usd", "Ekspor", BLUE), ("impor_juta_usd", "Impor", ORANGE)]:
        fig.add_trace(go.Scatter(x=dg.tanggal, y=dg[k] / 1000, name=nm, mode="lines", line=dict(color=col, width=2),
                                 hovertemplate=nm + ": %{y:.2f}<extra></extra>"))
        end_label(fig, dg.tanggal.iloc[-1], dg[k].iloc[-1] / 1000, nm, color=INK)
    style(fig, height=340, ytitle="miliar USD", hover="x unified")
    xr(fig)
    fig.update_xaxes(hoverformat="%m/%Y")
    st.plotly_chart(fig, width="stretch", config=CFG)

    a, b = st.columns(2)
    with a:
        section("Kapan surplus menyempit?", "Biru = surplus, merah = defisit · garis = rata-rata bergerak 3 bulan.")
        fig = go.Figure()
        fig.add_trace(go.Bar(x=dg.tanggal, y=dg.neraca_juta_usd / 1000, name="Neraca",
                             marker_color=np.where(dg.neraca_juta_usd >= 0, POS, NEG),
                             hovertemplate="Neraca: %{y:.2f}<extra></extra>"))
        fig.add_trace(go.Scatter(x=dg.tanggal, y=dg.neraca_3b / 1000, name="Rata-rata 3 bulan", mode="lines",
                                 line=dict(color=INK, width=2), hovertemplate="Rata-rata 3 bln: %{y:.2f}<extra></extra>"))
        style(fig, height=320, ytitle="miliar USD", hover="x unified")
        xr(fig)
        fig.update_xaxes(hoverformat="%m/%Y")
        st.plotly_chart(fig, width="stretch", config=CFG)
    with b:
        section("Apakah ekspor masih tumbuh?", "Perubahan terhadap bulan yang sama tahun sebelumnya (%).")
        fig = go.Figure()
        for k, nm, col in [("ekspor_yoy", "Ekspor", BLUE), ("impor_yoy", "Impor", ORANGE)]:
            fig.add_trace(go.Scatter(x=dg.tanggal, y=dg[k], name=nm, mode="lines", line=dict(color=col, width=2),
                                     hovertemplate=nm + ": %{y:.1f}%<extra></extra>"))
        style(fig, height=320, ytitle="%", hover="x unified")
        xr(fig)
        fig.update_xaxes(hoverformat="%m/%Y")
        st.plotly_chart(fig, width="stretch", config=CFG)

    section("Bagaimana rekap per tahun?", "Total setahun dalam miliar USD.")
    fig = go.Figure()
    for k, nm, col in [("ekspor_juta_usd", "Ekspor", BLUE), ("impor_juta_usd", "Impor", ORANGE), ("neraca_juta_usd", "Neraca", AQUA)]:
        fig.add_trace(go.Bar(x=dt.tahun.astype(str), y=dt[k] / 1000, name=nm, marker_color=col,
                             hovertemplate=nm + ": %{y:.1f}<extra></extra>"))
    style(fig, height=320, ytitle="miliar USD", hover="x unified")
    fig.update_layout(barmode="group", bargroupgap=0.08)
    fig.update_xaxes(type="category")
    st.plotly_chart(fig, width="stretch", config=CFG)

    st.markdown('<span class="note">2021–2022: publikasi BPS (LBDSE, Buletin Impor). 2023–2025: agregasi BPS Web API '
                '<i>dataexim</i> per kode HS 2 digit; dapat berbeda tipis dari rilis resmi akibat revisi. '
                'Neraca dihitung sebagai ekspor FOB − impor CIF.</span>', unsafe_allow_html=True)
    table(dg[["tanggal", "ekspor_juta_usd", "impor_juta_usd", "neraca_juta_usd", "sumber"]]
          .assign(tanggal=lambda d: d.tanggal.dt.strftime("%Y-%m")))

# ================================================================== 7. SENTIMEN BERITA (AI)
elif halaman == "Sentimen Berita (AI)":
    WARNA = {"Positif": POS, "Netral": "#9aa3ad", "Negatif": NEG}
    B = D["berita"]
    if len(B):
        neg = (B.label == "Negatif").mean() * 100
        judul_hal = (f"{fn(neg, 0)}% dari {len(B)} judul berita ekonomi terbaru bernada negatif "
                     f"menurut model AI.")
    else:
        judul_hal = "Model AI membaca nada judul berita ekonomi berbahasa Indonesia."
    head("Sentimen Berita · AI", judul_hal,
         "Model machine learning (scikit-learn) dilatih dengan 12.260 kalimat berlabel dari dataset SmSA IndoNLU.")

    model_ok, model_err = sm.tersedia(), None
    if model_ok:
        try:
            sm.muat()
        except Exception as exc:  # versi scikit-learn berbeda dengan saat model disimpan
            model_ok, model_err = False, f"{type(exc).__name__}: {exc}"
    if not model_ok:
        st.error("Model AI belum siap" + (f" ({model_err})." if model_err else ": file models/sentimen.joblib belum ada."))
        st.markdown("Model bisa dilatih ulang dari sini (butuh internet untuk mengunduh dataset, sekitar 10 sampai 30 detik).")
        if st.button("Latih ulang model sekarang", type="primary"):
            with st.spinner("Melatih model sentimen..."):
                res = subprocess.run([sys.executable, str(ROOT / "scripts" / "latih_model_sentimen.py")],
                                     capture_output=True, text=True, cwd=ROOT)
            if res.returncode == 0:
                st.success(res.stdout.strip().splitlines()[-1])
                sm._cache.clear()
                st.rerun()
            else:
                st.error("Pelatihan gagal. Pesan terakhir: " + (res.stderr.strip().splitlines() or ["(kosong)"])[-1])
        st.stop()

    # ---- 1. coba model
    a, b = st.columns([1.1, 1], gap="large")
    with a:
        section("Coba model AI", "Tulis satu judul atau kalimat berita, lalu jalankan analisis.")
        with st.form("uji_sentimen", border=False):
            teks = st.text_area("Teks berita", placeholder="Contoh: tulis judul berita ekonomi yang ingin dianalisis",
                                height=110, max_chars=400)
            kirim = st.form_submit_button("Analisis sentimen", type="primary")
        if kirim:
            if not teks.strip():
                st.warning("Teks masih kosong. Tulis minimal satu kalimat.")
            else:
                st.session_state["hasil_uji"] = (teks.strip(), sm.prediksi([teks])[0])
        if "hasil_uji" in st.session_state:
            t_, h = st.session_state["hasil_uji"]
            status = {"Positif": "Normal", "Netral": "Perhatian", "Negatif": "Kritis"}[h["label"]]
            st.markdown(f'<div class="card"><div class="kpi-label">Hasil untuk: “{t_[:120]}”</div>'
                        f'<div class="kpi-value">{h["label"]}</div>'
                        f'<div class="kpi-sub">Keyakinan model {fn(h["keyakinan"] * 100, 0)}%</div></div>',
                        unsafe_allow_html=True)
            fig = go.Figure(go.Bar(y=sm.URUTAN[::-1], x=[h[k] * 100 for k in sm.URUTAN[::-1]], orientation="h",
                                   marker_color=[WARNA[k] for k in sm.URUTAN[::-1]],
                                   text=[f"{fn(h[k] * 100, 0)}%" for k in sm.URUTAN[::-1]], textposition="outside",
                                   hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
            style(fig, height=170, legend=False, hover="closest")
            fig.update_xaxes(range=[0, 115], showticklabels=False)
            fig.update_yaxes(gridcolor="rgba(0,0,0,0)", tickfont=dict(color=INK, size=12))
            st.plotly_chart(fig, width="stretch", config=CFG)
    with b:
        M = sm.metrik()
        section("Seberapa akurat modelnya?", "Diuji pada 500 kalimat SmSA yang tidak dipakai saat pelatihan.")
        cc = st.columns(2)
        cc[0].markdown(kpi_card("Akurasi uji", fn(M["akurasi"] * 100, 1), "%", None, "", None, "500 kalimat"),
                       unsafe_allow_html=True)
        cc[1].markdown(kpi_card("F1 makro", fn(M["f1_makro"], 3), "", None, "", None, "rata-rata 3 kelas"),
                       unsafe_allow_html=True)
        cmv = np.array(M["confusion_matrix"]["nilai"])
        lab = M["confusion_matrix"]["label"]
        fig = go.Figure(go.Heatmap(z=cmv, x=lab, y=lab,
                                   colorscale=[[0, "#eef4fb"], [1, "#1757ac"]], showscale=False, xgap=3, ygap=3,
                                   text=cmv, texttemplate="%{text}", textfont=dict(size=14),
                                   hovertemplate="%{y} → %{x}: %{z} kalimat<extra></extra>"))
        style(fig, height=250, legend=False, hover="closest")
        fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)", zeroline=False, tickfont=dict(color=INK))
        fig.update_xaxes(side="top", tickfont=dict(color=INK), title=dict(text="Prediksi model", font=dict(size=12, color=INK2)))
        fig.update_yaxes(title=dict(text="Label asli", font=dict(size=12, color=INK2)))
        st.plotly_chart(fig, width="stretch", config=CFG)
        pk = pd.DataFrame(M["per_kelas"]).T.rename(columns={"precision": "Presisi", "recall": "Recall", "f1-score": "F1"})
        st.dataframe(pk.round(3), width="stretch")

    MD = sm.metrik_domain()
    if MD:
        st.markdown(f'<div class="spot"><div class="spot-title">Validasi pada berita ekonomi</div>'
                    f'<div class="spot-val">Akurasi {fn(MD["akurasi"] * 100, 1)}% · F1 {fn(MD["f1_makro"], 3)} · '
                    f'{MD["jumlah"]} judul berlabel manual</div></div>', unsafe_allow_html=True)
    else:
        st.warning("Akurasi di atas diukur pada data SmSA (sebagian besar ulasan), bukan berita ekonomi. "
                   "Sebelum menarik kesimpulan, validasi dengan label manual: "
                   "`python scripts/evaluasi_domain.py --buat-sampel 100`, isi kolom label, lalu "
                   "`python scripts/evaluasi_domain.py`.")

    # ---- 2. berita
    st.write("")
    if B.empty:
        section("Nada pemberitaan ekonomi", "")
        kosong("Belum ada data berita. Jalankan dari folder utama repo (butuh internet): "
               "python scripts/ambil_berita.py, lalu python scripts/build_database.py, lalu muat ulang halaman ini.")
    else:
        ambil = str(B.diambil_pada.iloc[0])[:10]
        section("Bagaimana nada pemberitaan per topik?",
                f"{len(B)} judul unik dari Google News, diambil {ambil}. Label adalah prediksi model.")
        ct = pd.crosstab(B.topik, B.label, normalize="index").reindex(columns=sm.URUTAN, fill_value=0) * 100
        ct = ct.sort_values("Negatif")
        fig = go.Figure()
        for k in sm.URUTAN:
            fig.add_trace(go.Bar(y=ct.index, x=ct[k], name=k, orientation="h", marker_color=WARNA[k],
                                 marker_line=dict(color="white", width=2),
                                 hovertemplate=k + ": %{x:.0f}%<extra></extra>"))
        style(fig, height=60 + 48 * len(ct), legend=True, hover="y unified")
        fig.update_layout(barmode="stack", barcornerradius=0)
        fig.update_xaxes(ticksuffix="%", range=[0, 100], showgrid=True, gridcolor=GRID)
        fig.update_yaxes(gridcolor="rgba(0,0,0,0)", tickfont=dict(color=INK))
        st.plotly_chart(fig, width="stretch", config=CFG)

        mingguan = B.dropna(subset=["tanggal"]).assign(minggu=lambda d: d.tanggal.dt.to_period("W").dt.start_time)
        mg = mingguan.groupby("minggu").agg(n=("label", "size"), neg=("label", lambda s: (s == "Negatif").mean() * 100))
        mg = mg[mg.n >= 5]
        if len(mg) >= 2:
            section("Apakah nada negatif meningkat?", "Persentase judul negatif per minggu (minggu dengan minimal 5 judul).")
            fig = go.Figure(go.Scatter(x=mg.index, y=mg.neg, mode="lines+markers", customdata=mg.n,
                                       line=dict(color=NEG, width=2), marker=dict(size=7),
                                       hovertemplate="Minggu %{x|%d/%m/%Y}: %{y:.0f}% negatif (%{customdata} judul)<extra></extra>"))
            style(fig, height=280, ytitle="% negatif", legend=False, hover="closest")
            fig.update_yaxes(range=[0, 100], ticksuffix="%")
            fig.update_xaxes(tickformat="%d/%m")
            st.plotly_chart(fig, width="stretch", config=CFG)

        section("Daftar judul berita", "Saring per topik dan label. Klik tautan untuk membaca berita aslinya.")
        f1, f2 = st.columns(2)
        tp = f1.selectbox("Topik", ["Semua"] + sorted(B.topik.unique().tolist()))
        lb = f2.selectbox("Label", ["Semua"] + sm.URUTAN)
        v = B.copy()
        if tp != "Semua":
            v = v[v.topik == tp]
        if lb != "Semua":
            v = v[v.label == lb]
        if v.empty:
            kosong("Tidak ada judul untuk kombinasi saringan ini. Ubah topik atau label.")
        else:
            st.dataframe(v.sort_values("tanggal", ascending=False)[["tanggal", "topik", "judul", "sumber", "label", "keyakinan", "url"]],
                         hide_index=True, width="stretch",
                         column_config={"tanggal": st.column_config.DateColumn("Tanggal", format="DD/MM/YYYY"),
                                        "topik": "Topik", "judul": "Judul", "sumber": "Sumber", "label": "Label",
                                        "keyakinan": st.column_config.ProgressColumn("Keyakinan", min_value=0, max_value=1, format="%.2f"),
                                        "url": st.column_config.LinkColumn("Tautan", display_text="buka")})

# ================================================================== 8. ANALISIS LANJUTAN
elif halaman == "Analisis Lanjutan":
    head("Analisis Lanjutan", "Mengapa indikator bergerak, ke mana arahnya, dan apa yang perlu diprioritaskan.",
         "Diagnostik, prediktif, dan preskriptif. Semua angka dihitung dari database; rekomendasi merujuk dokumen resmi.")
    tab_d, tab_p, tab_s, tab_r = st.tabs(["Diagnostik", "Prediktif", "Preskriptif", "Daftar Pustaka"])

    # ---------------------------------------------------------- DIAGNOSTIK
    with tab_d:
        kor = data.diag_korelasi()
        section("Indikator mana yang bergerak searah dengan pertumbuhan PDB?",
                "Korelasi Pearson antara indikator pada triwulan t−k dan PDB y-on-y pada triwulan t (2022 sampai 2025). "
                "Jeda 1 = indikator satu triwulan lebih dulu.")
        pv = kor.pivot(index="indikator", columns="jeda_triwulan", values="r")
        pp = kor.pivot(index="indikator", columns="jeda_triwulan", values="p_value")
        teks = [[f"r = {fn(pv.iloc[i, j], 2)}<br>p = {fn(pp.iloc[i, j], 3)}" + (" ✓" if pp.iloc[i, j] < 0.05 else "")
                 for j in range(pv.shape[1])] for i in range(pv.shape[0])]
        fig = go.Figure(go.Heatmap(z=pv.values, x=[f"Jeda {c} triwulan" for c in pv.columns], y=pv.index,
                                   zmin=-1, zmax=1, zmid=0, colorscale=DIVERGING, xgap=3, ygap=3, text=teks,
                                   texttemplate="%{text}", textfont=dict(size=12),
                                   colorbar=dict(thickness=10, outlinewidth=0, title=dict(text="r", side="right")),
                                   hovertemplate="%{y}, %{x}<br>%{text}<extra></extra>"))
        style(fig, height=300, legend=False, hover="closest")
        fig.update_yaxes(gridcolor="rgba(0,0,0,0)", zeroline=False, tickfont=dict(color=INK))
        fig.update_xaxes(side="top", tickfont=dict(color=INK))
        st.plotly_chart(fig, width="stretch", config=CFG)
        best = kor.loc[kor.r.abs().idxmax()]
        n_uji = len(kor)
        st.markdown(f'<div class="interp"><b>Temuan.</b> Keterkaitan terkuat: <b>{best.indikator}</b> dengan jeda '
                    f'{int(best.jeda_triwulan)} triwulan (r = {fn(best.r, 2)}, p = {fn(best.p_value, 3)}, n = {int(best.n)}). '
                    f'✓ menandai p &lt; 0,05.<br><b>Batasan.</b> Sampel hanya {int(kor.n.min())} sampai {int(kor.n.max())} triwulan dan '
                    f'ada {n_uji} uji sekaligus; dengan koreksi Bonferroni (p &lt; {fn(0.05 / n_uji, 4)}) '
                    f'{"keterkaitan ini tetap signifikan" if best.p_value < 0.05 / n_uji else "tidak ada yang tetap signifikan"}. '
                    f'Korelasi menunjukkan keterkaitan, bukan sebab-akibat.</div>', unsafe_allow_html=True)

        st.write("")
        pdbq = D["pdb"].assign(tanggal=lambda d: pd.to_datetime(dict(year=d.tahun, month=d.triwulan * 3 - 2, day=1)))
        dgq = D["dag"].set_index("tanggal")
        nama_kol = {"Ekspor y-on-y (%)": "ekspor_juta_usd", "Impor y-on-y (%)": "impor_juta_usd"}
        if best.indikator in nama_kol:
            xq = dgq[nama_kol[best.indikator]].resample("QS").sum().pct_change(4) * 100
        else:
            xq = D["inf"].set_index("tanggal").inflasi_yoy_est.resample("QS").mean()
        dd = pd.concat([xq.shift(int(best.jeda_triwulan)).rename("x"), pdbq.set_index("tanggal")["y-on-y"].rename("y")],
                       axis=1).dropna()
        section(f"Sebaran: {best.indikator} (jeda {int(best.jeda_triwulan)}) terhadap PDB y-on-y",
                "Setiap titik = satu triwulan. Garis = regresi linear sederhana.")
        k_, c_ = np.polyfit(dd.x, dd.y, 1)
        xs = np.linspace(dd.x.min(), dd.x.max(), 20)
        lbl = [f"{t.year} TW{(t.month - 1) // 3 + 1}" for t in dd.index]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=dd.x, y=dd.y, mode="markers", customdata=lbl,
                                 marker=dict(size=10, color=BLUE, line=dict(color="white", width=2)),
                                 hovertemplate="%{customdata}<br>x = %{x:.1f}%<br>PDB = %{y:.2f}%<extra></extra>"))
        fig.add_trace(go.Scatter(x=xs, y=k_ * xs + c_, mode="lines", line=dict(color=INK2, width=2), hoverinfo="skip"))
        style(fig, height=320, ytitle="PDB y-on-y (%)", legend=False, hover="closest")
        fig.update_xaxes(title=dict(text=f"{best.indikator}, {int(best.jeda_triwulan)} triwulan sebelumnya",
                                    font=dict(size=12, color=INK2)), showgrid=True, gridcolor=GRID)
        st.plotly_chart(fig, width="stretch", config=CFG)

        mus = data.diag_musiman()
        section("Bulan apa tekanan harga cenderung naik?",
                "Komponen musiman inflasi m-to-m hasil dekomposisi STL (2021 sampai 2025). Positif = di atas tren.")
        nb = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
        fig = go.Figure(go.Bar(x=nb, y=mus.musiman, marker_color=np.where(mus.musiman >= 0, NEG, POS),
                               customdata=np.stack([mus.mtm_rata2, mus.mtm_min, mus.mtm_maks], axis=1),
                               hovertemplate="%{x}: musiman %{y:+.2f} pp<br>rata-rata m-to-m %{customdata[0]:.2f}% "
                                             "(min %{customdata[1]:.2f}, maks %{customdata[2]:.2f})<extra></extra>"))
        style(fig, height=280, ytitle="poin persen", legend=False, hover="closest")
        fig.update_xaxes(type="category")
        st.plotly_chart(fig, width="stretch", config=CFG)
        tinggi = mus.sort_values("musiman", ascending=False).head(3)
        st.markdown('<div class="interp"><b>Temuan.</b> Komponen musiman tertinggi pada '
                    + ", ".join(f"{nb[int(r.bulan) - 1]} ({fn(r.musiman, 2, True)} pp)" for r in tinggi.itertuples())
                    + f'. Kekuatan musiman {fn(float(mus.kekuatan_musiman.iloc[0]), 2)} (0 = tidak ada pola, 1 = sangat kuat).'
                    '<br><b>Batasan.</b> Hari raya yang tanggalnya bergeser setiap tahun (misalnya Ramadan dan Idulfitri) '
                    'tidak tertangkap sempurna oleh pola musiman 12 bulan.</div>', unsafe_allow_html=True)

    # ---------------------------------------------------------- PREDIKTIF
    with tab_p:
        bt = data.pred_backtest()
        fc = data.pred_ramalan()
        nama_seri = {"inflasi": "Inflasi y-on-y (%)", "ekspor": "Ekspor (miliar USD)", "impor": "Impor (miliar USD)"}
        pilih = st.segmented_control("Seri yang diramal", list(nama_seri), default="inflasi",
                                     format_func=lambda k: nama_seri[k], key="seri_pred") or "inflasi"
        skala = 1 if pilih == "inflasi" else 1000
        terpilih = bt[(bt.seri == pilih) & (bt.terpilih == 1)].iloc[0]
        section(f"Ke mana {nama_seri[pilih].split(' (')[0].lower()} bergerak 6 bulan ke depan?",
                f"Model terpilih: {terpilih.model} (MAE terendah saat diuji pada data 2025). Area = selang prediksi 80%.")
        if pilih == "inflasi":
            hist = D["inf"].dropna(subset=["inflasi_yoy_est"]).set_index("tanggal").inflasi_yoy_est
        else:
            hist = D["dag"].set_index("tanggal")[f"{pilih}_juta_usd"] / 1000
        hist = hist[hist.index >= "2023-01-01"]
        r_ = fc[(fc.seri == pilih) & (fc.jenis == "ramalan")]
        b_ = fc[(fc.seri == pilih) & (fc.jenis == "backtest") & (fc.model == terpilih.model)]
        fig = go.Figure()
        if pilih == "inflasi":
            for th, (t, tol) in list(an.TARGET_INFLASI.items()) + [(2026, (2.5, 1.0))]:
                if th >= 2023:
                    fig.add_shape(type="rect", x0=f"{th}-01-01", x1=f"{th}-12-31", y0=t - tol, y1=t + tol,
                                  fillcolor=BAND, line_width=0, layer="below")
        fig.add_trace(go.Scatter(x=list(r_.tanggal) + list(r_.tanggal[::-1]),
                                 y=list(r_.atas / skala) + list(r_.bawah[::-1] / skala), fill="toself", mode="lines",
                                 fillcolor="rgba(244,114,48,0.18)", line=dict(width=0), hoverinfo="skip", name="Selang 80%"))
        fig.add_trace(go.Scatter(x=hist.index, y=hist, mode="lines", line=dict(color=BLUE, width=2), name="Aktual",
                                 hovertemplate="Aktual %{x|%m/%Y}: %{y:.2f}<extra></extra>"))
        fig.add_trace(go.Scatter(x=b_.tanggal, y=b_.ramalan / skala, mode="lines", line=dict(color=INK2, width=2, dash="dot"),
                                 name="Uji 2025 (ramalan vs aktual)", hovertemplate="Uji %{x|%m/%Y}: %{y:.2f}<extra></extra>"))
        fig.add_trace(go.Scatter(x=r_.tanggal, y=r_.ramalan / skala, mode="lines+markers", line=dict(color=ORANGE, width=2),
                                 marker=dict(size=7), name="Ramalan 2026",
                                 hovertemplate="Ramalan %{x|%m/%Y}: %{y:.2f}<extra></extra>"))
        style(fig, height=380, ytitle=nama_seri[pilih].split("(")[1].rstrip(")"), hover="closest")
        fig.update_xaxes(dtick="M6", tickformat="%m/%Y")
        st.plotly_chart(fig, width="stretch", config=CFG)

        cc = st.columns(3)
        rr = r_.set_index("tanggal")
        if pilih == "inflasi":
            cc[0].markdown(kpi_card("Ramalan Jun 2026", fn(rr.ramalan.iloc[-1]), "%", None, "", None,
                                    f"selang 80%: {fn(rr.bawah.iloc[-1])} sampai {fn(rr.atas.iloc[-1])}%"), unsafe_allow_html=True)
        else:
            cc[0].markdown(kpi_card("Total ramalan 6 bulan", fn(rr.ramalan.sum() / 1000, 1), " mia USD", None, "", None,
                                    "Jan sampai Jun 2026"), unsafe_allow_html=True)
        cc[1].markdown(kpi_card("Galat rata-rata (MAE) uji 2025", fn(terpilih.mae / skala, 2),
                                "%" if pilih == "inflasi" else " mia USD", None, "", None, f"{int(terpilih.n_uji)} bulan diuji"),
                       unsafe_allow_html=True)
        cc[2].markdown(kpi_card("Aktual di dalam selang 80%", fn(terpilih.cakupan_pi80, 0), "%", None, "", None,
                                "ideal sekitar 80%"), unsafe_allow_html=True)
        st.write("")
        section("Perbandingan model pada uji 2025", "Dilatih s.d. Desember 2024, diuji pada 12 bulan 2025. Model naif = "
                + ("nilai bulan terakhir." if pilih == "inflasi" else "nilai bulan yang sama tahun sebelumnya."))
        tb = bt[bt.seri == pilih][["model", "mae", "mape", "cakupan_pi80", "terpilih"]].copy()
        tb["terpilih"] = np.where(tb.terpilih == 1, "Ya", "")
        tb["mape"] = tb["mape"].map(lambda v: "tidak dihitung" if pd.isna(v) else fn(v, 2))
        tb["mae"] = (tb["mae"] / skala).map(lambda v: fn(v, 3))
        st.dataframe(tb.rename(columns={"model": "Model", "mae": "MAE", "mape": "MAPE (%)",
                                        "cakupan_pi80": "Cakupan selang 80% (%)", "terpilih": "Terpilih"}),
                     hide_index=True, width="stretch")
        naif = bt[(bt.seri == pilih) & (bt.model == "Naif")].iloc[0]
        st.markdown('<div class="interp"><b>Cara membaca.</b> '
                    + ("Model statistik (ETS/SARIMA) <b>tidak</b> lebih akurat daripada model naif pada data uji, jadi "
                       "model naif dipakai. Artinya pola historis 2021 sampai 2024 belum cukup untuk memprediksi "
                       "lebih baik daripada asumsi \"sama seperti periode acuan\"." if terpilih.model == "Naif" else
                       f"Model {terpilih.model} mengurangi galat {fn((1 - terpilih.mae / naif.mae) * 100, 0)}% dibanding "
                       "model naif pada data uji.")
                    + "<br><b>Batasan.</b> Hanya 48 sampai 60 titik bulanan; ramalan tidak memperhitungkan kebijakan atau "
                      "guncangan baru. PDB (20 triwulan) dan TPT (10 titik) terlalu pendek untuk diramal dengan layak. "
                      "Data aktual 2026 sudah dirilis BPS sehingga ramalan ini dapat diuji ulang setelah data diperbarui.</div>",
                    unsafe_allow_html=True)

    # ---------------------------------------------------------- PRESKRIPTIF
    with tab_s:
        rk = lanjut.rekomendasi(data.pred_ramalan(), D["dag"], D["tpt"], D["berita"] if len(D["berita"]) else None)
        nomor = {k: i + 1 for i, k in enumerate(lanjut.REFERENSI)}
        section("Aspek mana yang perlu diprioritaskan, dan apa pilihannya?",
                "Prioritas diurutkan dari status terberat. Status dihitung dari ramalan dan data terbaru; pilihan tindakan "
                "diambil dari dokumen resmi (nomor rujukan di tab Daftar Pustaka).")
        for r in rk.itertuples():
            ruj = ", ".join(f'<a href="{lanjut.REFERENSI[k][1]}" target="_blank" rel="noopener">[{nomor[k]}]</a>'
                            for k in r.rujukan.split(";"))
            st.markdown(f'<div class="card" style="margin-bottom:14px"><div style="display:flex;gap:12px;align-items:center;'
                        f'flex-wrap:wrap"><span class="kpi-value" style="margin:0;font-size:1.6rem">#{r.prioritas}</span>'
                        f'<span class="kpi-label" style="font-size:1.05rem">{r.aspek}</span>{chip(r.status)}</div>'
                        f'<div class="alert-fakta" style="margin-top:10px"><b>Dasar data:</b> {r.fakta}</div>'
                        f'<div class="alert-fakta" style="margin-top:6px"><b>Pilihan tindakan:</b> {r.opsi}</div>'
                        f'<div class="alert-rule">Pelaku utama: {r.pelaku} · Rujukan: {ruj}</div></div>',
                        unsafe_allow_html=True)
        st.markdown('<div class="note">Rekomendasi adalah pilihan tindakan yang tercantum dalam dokumen kebijakan, dipicu '
                    'oleh aturan berbasis data. Ini bukan nasihat kebijakan resmi dan perlu ditelaah lebih lanjut.</div>',
                    unsafe_allow_html=True)

    # ---------------------------------------------------------- PUSTAKA
    with tab_r:
        section("Daftar pustaka", "Rujukan rekomendasi (diakses 3 Desember 2026) dan sumber data.")
        items = [f'<li style="margin-bottom:8px">{t} <a href="{u}" target="_blank" rel="noopener">{u}</a></li>'
                 for t, u in lanjut.REFERENSI.values()]
        items += [
            '<li style="margin-bottom:8px">Badan Pusat Statistik. (2026). Web API BPS: PDB menurut lapangan usaha, '
            'inflasi, TPT, ekspor-impor. <a href="https://webapi.bps.go.id" target="_blank" rel="noopener">https://webapi.bps.go.id</a></li>',
            '<li style="margin-bottom:8px">Wilie, B., dkk. (2020). IndoNLU: Benchmark and Resources for Evaluating Indonesian '
            'Natural Language Understanding. AACL-IJCNLP 2020. <a href="https://github.com/IndoNLP/indonlu" target="_blank" '
            'rel="noopener">https://github.com/IndoNLP/indonlu</a></li>',
        ]
        st.markdown('<div class="card"><ol style="margin:0;padding-left:1.2rem">' + "".join(items) + "</ol></div>",
                    unsafe_allow_html=True)

# ================================================================== 6. INTELLIGENCE
else:
    head("Economic Intelligence", J["intel"], "Peringatan dini berbasis aturan, arah tren, dan interpretasi yang dipisahkan dari fakta.")
    al = D["alerts"]
    c = st.columns(4)
    for col, s in zip(c, ["Kritis", "Waspada", "Perhatian", "Normal"]):
        n = int((al.status == s).sum())
        col.markdown(f'<div class="card"><div class="kpi-label">{chip(s)}</div>'
                     f'<div class="kpi-value">{n}<small> indikator</small></div></div>', unsafe_allow_html=True)
    st.write("")

    section("Daftar peringatan", "FAKTA berasal langsung dari database; ATURAN menjelaskan ambang yang dipakai.")
    alert_list(al)
    st.write("")

    section("Arah tren (kemiringan regresi linear)", "Dihitung pada rentang tahun terpilih. Bukan proyeksi.")
    pdb = in_range(D["pdb"]); inf = in_range(D["inf"]).dropna(subset=["inflasi_yoy_est"])
    tn = in_range(D["tpt"]).query("is_nasional == 1"); dg = in_range(D["dag"])
    tren = pd.DataFrame([
        ("PDB y-on-y", an.tren_linear(pdb["y-on-y"]) * 4, "pp per tahun", "naik = membaik"),
        ("Inflasi y-on-y (est.)", an.tren_linear(inf.inflasi_yoy_est) * 12, "pp per tahun", "mendekati sasaran = membaik"),
        ("TPT nasional (Agustus)", an.tren_linear(tn[tn.periode == "Agustus"].nilai_tpt), "pp per tahun", "turun = membaik"),
        ("Ekspor bulanan", an.tren_linear(dg.ekspor_juta_usd) * 12, "juta USD per tahun", "naik = membaik"),
        ("Neraca bulanan", an.tren_linear(dg.neraca_juta_usd) * 12, "juta USD per tahun", "naik = membaik"),
    ], columns=["Indikator", "Kemiringan", "Satuan", "Arah yang diinginkan"])
    tren["Kemiringan"] = tren["Kemiringan"].map(lambda v: fn(v, 2, True))
    st.dataframe(tren, hide_index=True, width="stretch")

    section("Interpretasi", "Bagian ini adalah tafsiran analis atas fakta di atas, bukan klaim sebab-akibat.")
    k = K
    st.markdown(f"""<div class="interp">
<b>1. Pertumbuhan.</b> PDB tumbuh {fn(k['pdb']['nilai'])}% (y-on-y) pada {k['pdb']['periode']}, di atas ambang 5%.
Namun pertumbuhan tidak merata: sektor dengan pertumbuhan negatif pada triwulan terakhir perlu dipantau karena
dapat menahan pertumbuhan agregat bila berlanjut.<br><br>
<b>2. Harga.</b> Inflasi y-on-y (estimasi) {fn(k['inflasi']['nilai'])}% pada {k['inflasi']['periode']} berada di dalam
rentang sasaran {fn(k['inflasi']['target'][0], 1)}±{fn(k['inflasi']['target'][1], 0)}%, di paruh atas rentang. Frekuensi
deflasi bulanan yang tinggi pada tahun yang sama menunjukkan volatilitas harga yang perlu dibaca bersama komponen
(pangan bergejolak, harga diatur pemerintah). Data komponen belum tersedia di database ini.<br><br>
<b>3. Tenaga kerja.</b> TPT nasional {fn(k['tpt']['nilai'])}% ({k['tpt']['periode']}) menurun dibanding tahun lalu,
tetapi disparitas antarprovinsi tetap lebar; provinsi industri/urban (Jawa Barat, Banten, Kep. Riau) dan Papua
berada jauh di atas angka nasional.<br><br>
<b>4. Eksternal.</b> Neraca perdagangan surplus {k['neraca']['bulan_surplus']} bulan sepanjang {k['neraca']['periode'][-4:]}
dengan total {fn(k['neraca']['nilai'], 1)} miliar USD. Korelasi ekspor dengan pertumbuhan PDB pada data ini tidak
dapat ditafsirkan sebagai hubungan kausal.
</div>""", unsafe_allow_html=True)
    st.write("")

    section("Sumber data dan keterbatasan")
    st.dataframe(D["sumber"], hide_index=True, width="stretch")
    st.markdown("""<div class="note">
<b>Belum tercakup:</b> nilai tukar rupiah dan suku bunga (BI-Rate) dan ekstraksi dokumen PDF sebagaimana
tercantum di INSTRUKSI_HARNESS.md. Analisis sentimen berita tersedia di modul Sentimen Berita (AI).
Dashboard ini hanya menampilkan indikator yang datanya telah terkumpul dan tervalidasi.
</div>""", unsafe_allow_html=True)

    db_bytes = data.DB_PATH.read_bytes()
    st.download_button("Unduh database SQLite", db_bytes, file_name="economic_intelligence.db",
                       mime="application/x-sqlite3")


# ------------------------------------------------------------------ footer
st.markdown("""<div class="foot">
<div><div class="foot-brand">Indonesia Economic Intelligence Dashboard</div>
<div class="muted">Proyek Lab Sains Data: Farrel Eksa Althof Syauqi, Nayla Raihanda Bimanthoro,
Alcia Sandra Elgina Lumban Batu.</div></div>
<div><h4>Sumber data</h4><div class="muted">Badan Pusat Statistik: Web API dan publikasi resmi
(LBDSE, Buletin Impor).</div><a href="https://www.bps.go.id" target="_blank" rel="noopener">bps.go.id</a></div>
<div><h4>Catatan</h4><div class="muted">Bukan publikasi resmi BPS. Inflasi y-on-y adalah estimasi dari data bulanan;
lihat modul Economic Intelligence untuk metodologi.</div></div>
</div>""", unsafe_allow_html=True)
