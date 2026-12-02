"""
Indonesia Economic Intelligence Dashboard
Jalankan:  streamlit run dashboard/app.py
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
from charts import (AQUA, BAND, BLUE, DIVERGING, GRID, INK, INK2, NEG, NEUTRAL, ORANGE, POS,  # noqa: E402
                    STATUS, STATUS_ICON, end_label, style)

fn = an.fn


def bln(ts) -> str:
    return f"{data.BULAN_SINGKAT[ts.month - 1]} {ts.year}"
CFG = {"displayModeBar": False}

st.set_page_config(page_title="Indonesia Economic Intelligence", page_icon="📊", layout="wide",
                   initial_sidebar_state="expanded")

# ------------------------------------------------------------------ CSS
st.markdown("""
<style>
:root { --ink:#191919; --ink2:#666; --line:rgba(11,11,11,.10); --plane:#f6f7f9; }
.stApp { background: var(--plane); }
.block-container { padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1320px; }
section[data-testid="stSidebar"] { background:#0f1b2d; }
section[data-testid="stSidebar"] * { color:#dfe6ef !important; }
section[data-testid="stSidebar"] .stRadio label p { font-size: 0.95rem; }
section[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.12); }
h1, h2, h3 { color: var(--ink); letter-spacing: -0.01em; }
.page-head h1 { font-size: 1.75rem; margin: 0 0 .15rem 0; font-weight: 700; }
.page-head p { color: var(--ink2); margin: 0 0 1.1rem 0; font-size: .95rem; }
.card { background:#fff; border:1px solid var(--line); border-radius:12px; padding:16px 18px; height:100%; }
.kpi-label { font-size:.8rem; color:var(--ink2); text-transform:uppercase; letter-spacing:.04em; font-weight:600; }
.kpi-value { font-size:2rem; font-weight:700; color:var(--ink); line-height:1.15; margin-top:6px; }
.kpi-value small { font-size:1rem; font-weight:600; color:var(--ink2); margin-left:2px; }
.kpi-delta { font-size:.85rem; margin-top:6px; font-weight:600; }
.kpi-sub { font-size:.8rem; color:var(--ink2); margin-top:2px; }
.good { color:#006c10; } .bad { color:#b42324; } .flat { color:var(--ink2); }
.chip { display:inline-flex; align-items:center; gap:6px; padding:3px 10px; border-radius:999px;
        font-size:.78rem; font-weight:600; border:1px solid var(--line); background:#fff; color:var(--ink); white-space:nowrap; }
.chip i { font-style:normal; }
.chip i.st-Normal, section[data-testid="stSidebar"] .chip i.st-Normal { color:#0aac23 !important; }
.chip i.st-Perhatian, section[data-testid="stSidebar"] .chip i.st-Perhatian { color:#fbb315 !important; }
.chip i.st-Waspada, section[data-testid="stSidebar"] .chip i.st-Waspada { color:#f18a59 !important; }
.chip i.st-Kritis, section[data-testid="stSidebar"] .chip i.st-Kritis { color:#dc3c3d !important; }
section[data-testid="stSidebar"] .chip { background:rgba(255,255,255,.06); border-color:rgba(255,255,255,.18); }
.sec-title { font-size:1.02rem; font-weight:650; color:var(--ink); margin:0 0 2px 0; }
.sec-sub { font-size:.83rem; color:var(--ink2); margin:0 0 6px 0; }
.alert-row { display:flex; gap:14px; padding:12px 0; border-top:1px solid var(--line); }
.alert-row:first-child { border-top:none; }
.alert-main { flex:1; }
.alert-ind { font-weight:650; color:var(--ink); font-size:.95rem; }
.alert-fakta { color:#333; font-size:.88rem; margin-top:2px; }
.alert-rule { color:var(--ink2); font-size:.78rem; margin-top:3px; }
.alert-val { font-weight:700; color:var(--ink); font-size:1rem; min-width:120px; text-align:right; }
.note { font-size:.8rem; color:var(--ink2); }
.interp { background:#f2f6fc; border-left:3px solid #257de0; padding:12px 16px; border-radius:6px; font-size:.9rem; color:#222; }
div[data-testid="stPlotlyChart"] { background:#fff; border:1px solid var(--line); border-radius:12px; padding:10px 8px 4px 8px; }
div[data-testid="stExpander"] { background:#fff; border-radius:10px; }
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------------ data (cache)
@st.cache_data
def load():
    return dict(
        pdb=data.pdb_nasional(), pdb_thn=data.pdb_tahunan(),
        inf=data.inflasi_nasional(), tpt=data.tpt(), dag=an.perdagangan_yoy(),
        dag_thn=data.perdagangan_tahunan(), kpi=an.kpi(), alerts=an.peringatan_df(),
        status=an.ringkasan_status(), sumber=data.sumber_data(), val=data.validasi_inflasi(),
    )


D = load()


# ------------------------------------------------------------------ komponen
def head(title: str, sub: str) -> None:
    st.markdown(f'<div class="page-head"><h1>{title}</h1><p>{sub}</p></div>', unsafe_allow_html=True)


def section(title: str, sub: str = "") -> None:
    st.markdown(f'<div class="sec-title">{title}</div>' + (f'<div class="sec-sub">{sub}</div>' if sub else ""),
                unsafe_allow_html=True)


def chip(status: str, text: str | None = None) -> str:
    return (f'<span class="chip"><i class="st-{status}">{STATUS_ICON[status]}</i>'
            f'{text or status}</span>')


def kpi_card(label: str, value: str, unit: str, delta: float | None, delta_txt: str,
             higher_is_good: bool | None, sub: str) -> str:
    if delta is None or abs(delta) < 1e-9 or higher_is_good is None:
        cls, arrow = "flat", "→" if delta is not None and abs(delta) < 1e-9 else ""
    else:
        up = delta > 0
        cls = "good" if up == higher_is_good else "bad"
        arrow = "▲" if up else "▼"
    return (f'<div class="card"><div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{value}<small>{unit}</small></div>'
            f'<div class="kpi-delta {cls}">{arrow} {delta_txt}</div>'
            f'<div class="kpi-sub">{sub}</div></div>')


def xr(fig: go.Figure) -> None:
    """Sumbu waktu dibatasi ke rentang tahun terpilih, label per tahun."""
    fig.update_xaxes(range=[f"{t0 - 1}-12-01", f"{t1}-12-31"], dtick="M12", tickformat="%Y", tick0=f"{t0}-01-01")
    fig.update_layout(margin=dict(r=56))


def table(df: pd.DataFrame, label: str = "Lihat tabel data") -> None:
    with st.expander(label):
        st.dataframe(df, use_container_width=True, hide_index=True)


def alert_list(df: pd.DataFrame, show_rule: bool = True) -> None:
    rows = []
    for r in df.itertuples():
        rule = f'<div class="alert-rule">Aturan: {r.aturan}</div>' if show_rule else ""
        rows.append(f'<div class="alert-row"><div style="min-width:112px">{chip(r.status)}</div>'
                    f'<div class="alert-main"><div class="alert-ind">{r.indikator} '
                    f'<span class="note">· {r.modul}</span></div>'
                    f'<div class="alert-fakta">{r.fakta}</div>{rule}</div>'
                    f'<div class="alert-val">{r.nilai}</div></div>')
    st.markdown('<div class="card">' + "".join(rows) + "</div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.markdown("### 📊 Economic Intelligence")
    st.caption("Indonesia · Data BPS 2021–2025")
    st.markdown("---")
    halaman = st.radio("Modul", [
        "Ringkasan Eksekutif", "Pertumbuhan Ekonomi", "Stabilitas Harga",
        "Ketenagakerjaan", "Perdagangan Internasional", "Economic Intelligence",
    ], label_visibility="collapsed")
    st.markdown("---")
    th_min, th_max = 2021, 2025
    rentang = st.slider("Rentang tahun", th_min, th_max, (th_min, th_max))
    st.markdown("---")
    st.caption("Status per modul")
    for m, s in D["status"].items():
        st.markdown(f'<div style="margin:4px 0">{chip(s, m)}</div>', unsafe_allow_html=True)
    st.markdown("---")
    st.caption("Sumber: BPS Web API & publikasi BPS. Basis data: economic_intelligence.db (SQLite).")

t0, t1 = rentang


def in_range(df: pd.DataFrame, col: str = "tahun") -> pd.DataFrame:
    return df[(df[col] >= t0) & (df[col] <= t1)]


K = D["kpi"]

# ================================================================== 1. RINGKASAN
if halaman == "Ringkasan Eksekutif":
    head("Ringkasan Eksekutif", "Posisi terkini indikator makroekonomi utama Indonesia dan sinyal yang perlu diperhatikan.")

    c = st.columns(4)
    tg = K["inflasi"]["target"]
    cards = [
        kpi_card("Pertumbuhan PDB (y-on-y)", fn(K["pdb"]["nilai"]), "%", K["pdb"]["delta"],
                 f'{fn(K["pdb"]["delta"], 2, True)} pp vs triwulan lalu', True, K["pdb"]["periode"]),
        kpi_card("Inflasi (y-on-y, est.)", fn(K["inflasi"]["nilai"]), "%", None,
                 f'Sasaran {fn(tg[0], 1)}±{fn(tg[1], 0)}% · {fn(K["inflasi"]["delta"], 2, True)} pp m-o-m',
                 None, K["inflasi"]["periode"]),
        kpi_card("Pengangguran Terbuka", fn(K["tpt"]["nilai"]), "%", K["tpt"]["delta"],
                 f'{fn(K["tpt"]["delta"], 2, True)} pp vs tahun lalu', False, K["tpt"]["periode"]),
        kpi_card("Neraca Perdagangan", fn(K["neraca"]["nilai"], 1), " miliar USD", K["neraca"]["delta"],
                 f'{fn(K["neraca"]["delta"], 1, True)} miliar vs tahun lalu', True,
                 f'{K["neraca"]["periode"]} · {K["neraca"]["bulan_surplus"]} bulan surplus'),
    ]
    for col, html in zip(c, cards):
        col.markdown(html, unsafe_allow_html=True)

    st.write("")
    left, right = st.columns([1.35, 1])
    with left:
        section("Sinyal prioritas", "Peringatan berbasis aturan, diurutkan dari tingkat tertinggi.")
        top = D["alerts"][D["alerts"].status != "Normal"]
        alert_list(top if len(top) else D["alerts"].head(3), show_rule=False)
    with right:
        section("Ekspor & impor 2025", "Total setahun dan pertumbuhan terhadap 2024.")
        cc = st.columns(2)
        cc[0].markdown(kpi_card("Ekspor", fn(K["ekspor"]["nilai"], 1), " miliar USD", K["ekspor"]["growth"],
                                f'{fn(K["ekspor"]["growth"], 1, True)}% y-o-y', True, "FOB"), unsafe_allow_html=True)
        cc[1].markdown(kpi_card("Impor", fn(K["impor"]["nilai"], 1), " miliar USD", K["impor"]["growth"],
                                f'{fn(K["impor"]["growth"], 1, True)}% y-o-y', None, "CIF"), unsafe_allow_html=True)
        st.write("")
        pdb = in_range(D["pdb"])
        fig = go.Figure(go.Scatter(x=pdb.tgl, y=pdb["y-on-y"], customdata=pdb.label, mode="lines+markers", line=dict(color=BLUE, width=2),
                                   marker=dict(size=7), name="PDB y-on-y",
                                   hovertemplate="%{customdata}: %{y:.2f}%<extra></extra>"))
        fig.add_hline(y=5, line=dict(color=INK2, width=1), annotation_text="5%", annotation_position="right")
        style(fig, height=230, ytitle="PDB y-on-y (%)", legend=False, hover="closest")
        xr(fig)
        st.plotly_chart(fig, use_container_width=True, config=CFG)

    st.write("")
    a, b = st.columns(2)
    with a:
        section("Inflasi y-on-y vs sasaran", "Area biru = rentang sasaran inflasi Bank Indonesia.")
        inf = in_range(D["inf"]).dropna(subset=["inflasi_yoy_est"])
        fig = go.Figure()
        for th, (t, tol) in an.TARGET_INFLASI.items():
            if t0 <= th <= t1:
                fig.add_shape(type="rect", x0=f"{th}-01-01", x1=f"{th}-12-31", y0=t - tol, y1=t + tol,
                              fillcolor=BAND, line_width=0, layer="below")
        fig.add_trace(go.Scatter(x=inf.tanggal, y=inf.inflasi_yoy_est, mode="lines", line=dict(color=BLUE, width=2),
                                 name="Inflasi y-on-y", hovertemplate="%{x|%b %Y}: %{y:.2f}%<extra></extra>"))
        style(fig, height=260, ytitle="%", legend=False, hover="closest")
        xr(fig)
        st.plotly_chart(fig, use_container_width=True, config=CFG)
    with b:
        section("Neraca perdagangan bulanan", "Biru = surplus, merah = defisit (miliar USD).")
        dg = in_range(D["dag"])
        fig = go.Figure(go.Bar(x=dg.tanggal, y=dg.neraca_juta_usd / 1000,
                               marker_color=np.where(dg.neraca_juta_usd >= 0, POS, NEG),
                               hovertemplate="%{x|%b %Y}: %{y:.2f} miliar USD<extra></extra>"))
        style(fig, height=260, ytitle="miliar USD", legend=False, hover="closest")
        xr(fig)
        st.plotly_chart(fig, use_container_width=True, config=CFG)

# ================================================================== 2. PDB
elif halaman == "Pertumbuhan Ekonomi":
    head("Pertumbuhan Ekonomi", "Laju pertumbuhan Produk Domestik Bruto (Seri 2010) nasional dan per lapangan usaha.")
    jenis = st.segmented_control("Ukuran pertumbuhan", ["y-on-y", "q-to-q", "c-to-c"], default="y-on-y",
                                 help="y-on-y: terhadap triwulan sama tahun lalu · q-to-q: terhadap triwulan sebelumnya · c-to-c: kumulatif")
    jenis = jenis or "y-on-y"

    pdb = in_range(D["pdb"])
    a, b = st.columns([1.6, 1])
    with a:
        section(f"PDB nasional per triwulan ({jenis})")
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
        st.plotly_chart(fig, use_container_width=True, config=CFG)
    with b:
        section("Pertumbuhan tahunan")
        ty = in_range(D["pdb_thn"])
        fig = go.Figure(go.Bar(x=ty.tahun.astype(str), y=ty.pertumbuhan, marker_color=BLUE, text=[f"{fn(v)}%" for v in ty.pertumbuhan],
                               textposition="outside", textfont=dict(color=INK), width=0.55,
                               hovertemplate="%{x}: %{y:.2f}%<extra></extra>"))
        style(fig, height=340, ytitle="%", legend=False, hover="closest")
        fig.update_yaxes(range=[0, max(ty.pertumbuhan) * 1.2])
        fig.update_xaxes(type="category")
        st.plotly_chart(fig, use_container_width=True, config=CFG)

    sek = data.pdb_sektor(jenis)
    sek = in_range(sek)
    labels = sek.sort_values(["tahun", "triwulan"]).label.unique().tolist()
    pilih = st.select_slider("Triwulan untuk peringkat sektor", options=labels, value=labels[-1])
    cur = sek[sek.label == pilih].sort_values("nilai")
    th, tw = int(pilih[:4]), int(pilih[-1])
    prev = data.pdb_sektor(jenis)
    prev = prev[(prev.tahun == th - 1) & (prev.triwulan == tw)].set_index("lapangan_usaha").nilai
    cur["tahun_lalu"] = cur.lapangan_usaha.map(prev)
    nama = cur.lapangan_usaha.str.replace(r"^[A-Z,]+\. ", "", regex=True).str.slice(0, 70)

    a, b = st.container(), st.container()
    with a:
        section(f"Peringkat 17 lapangan usaha · {pilih}", "Batang = triwulan terpilih · titik abu = periode sama tahun lalu.")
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
        st.plotly_chart(fig, use_container_width=True, config=CFG)
    with b:
        section("Peta panas pertumbuhan sektor", "Biru = tumbuh, merah = kontraksi, abu = sekitar nol.")
        hm = sek.pivot_table(index="lapangan_usaha", columns="label", values="nilai")
        hm = hm[labels]
        hm.index = hm.index.str.replace(r"^[A-Z,]+\. ", "", regex=True).str.slice(0, 60)
        lim = float(np.nanpercentile(np.abs(hm.values), 95))
        fig = go.Figure(go.Heatmap(z=hm.values, x=hm.columns, y=hm.index, colorscale=DIVERGING, zmid=0,
                                   zmin=-lim, zmax=lim, xgap=2, ygap=2,
                                   colorbar=dict(thickness=10, ticksuffix="%", outlinewidth=0),
                                   hovertemplate="%{y}<br>%{x}: %{z:.2f}%<extra></extra>"))
        style(fig, height=520, legend=False, hover="closest")
        fig.update_yaxes(gridcolor="rgba(0,0,0,0)", zeroline=False, tickfont=dict(size=10, color=INK), autorange="reversed")
        fig.update_xaxes(tickangle=-45, tickfont=dict(size=10))
        st.plotly_chart(fig, use_container_width=True, config=CFG)

    table(pdb[["label", "y-on-y", "q-to-q", "c-to-c"]].rename(columns={"label": "Periode"}), "Tabel PDB nasional")

# ================================================================== 3. INFLASI
elif halaman == "Stabilitas Harga":
    head("Stabilitas Harga", "Inflasi nasional bulanan (m-to-m) dan tahunan (y-on-y) beserta sebaran antarkota.")
    inf = in_range(D["inf"])
    iy = inf.dropna(subset=["inflasi_yoy_est"])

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

    section("Inflasi y-on-y nasional terhadap sasaran BI", "Area biru = rentang sasaran. y-on-y dihitung dengan chain-linking m-to-m (lihat catatan).")
    fig = go.Figure()
    for th, (t, tol) in an.TARGET_INFLASI.items():
        if t0 <= th <= t1:
            fig.add_shape(type="rect", x0=f"{th}-01-01", x1=f"{th}-12-31", y0=t - tol, y1=t + tol,
                          fillcolor=BAND, line_width=0, layer="below")
    fig.add_trace(go.Scatter(x=iy.tanggal, y=iy.inflasi_yoy_est, mode="lines", line=dict(color=BLUE, width=2),
                             name="y-on-y", hovertemplate="%{x|%b %Y}: %{y:.2f}%<extra></extra>"))
    pk = iy.loc[iy.inflasi_yoy_est.idxmax()]
    fig.add_annotation(x=pk.tanggal, y=pk.inflasi_yoy_est, text=f"Puncak {fn(pk.inflasi_yoy_est)}%",
                       showarrow=False, yshift=12, font=dict(color=INK, size=12))
    end_label(fig, last.tanggal, last.inflasi_yoy_est, f"{fn(last.inflasi_yoy_est)}%")
    style(fig, height=330, ytitle="%", legend=False, hover="closest")
    xr(fig)
    st.plotly_chart(fig, use_container_width=True, config=CFG)

    a, b = st.columns([1.3, 1])
    with a:
        section("Inflasi bulanan (m-to-m)", "Biru = inflasi, merah = deflasi.")
        fig = go.Figure(go.Bar(x=inf.tanggal, y=inf.inflasi_mtm, marker_color=np.where(inf.inflasi_mtm >= 0, POS, NEG),
                               hovertemplate="%{x|%b %Y}: %{y:.2f}%<extra></extra>"))
        style(fig, height=320, ytitle="%", legend=False, hover="closest")
        xr(fig)
        st.plotly_chart(fig, use_container_width=True, config=CFG)
    with b:
        tanggal = sorted(D["inf"].dropna(subset=["inflasi_yoy_est"]).tanggal.dt.strftime("%Y-%m").unique())
        pilih = st.selectbox("Periode sebaran kota", tanggal[::-1], index=0)
        th, bl = map(int, pilih.split("-"))
        kota = data.inflasi_kota(th, bl).dropna(subset=["inflasi_yoy_est"]).sort_values("inflasi_yoy_est")
        sel = pd.concat([kota.head(7), kota.tail(7)]).drop_duplicates()
        nas = float(D["inf"].query("tahun == @th and bulan == @bl").inflasi_yoy_est.iloc[0])
        section(f"7 kota terendah & tertinggi · y-on-y", f"{len(kota)} kota IHK · garis = nasional ({fn(nas)}%).")
        fig = go.Figure(go.Bar(y=sel.nama_wilayah.str.title(), x=sel.inflasi_yoy_est, orientation="h",
                               marker_color=np.where(sel.inflasi_yoy_est > nas, ORANGE, BLUE),
                               hovertemplate="%{y}: %{x:.2f}%<extra></extra>"))
        fig.add_vline(x=nas, line=dict(color=INK, width=1))
        style(fig, height=330, legend=False, hover="closest")
        fig.update_xaxes(showgrid=True, gridcolor=GRID, ticksuffix="%")
        fig.update_yaxes(gridcolor="rgba(0,0,0,0)", tickfont=dict(size=11, color=INK))
        st.plotly_chart(fig, use_container_width=True, config=CFG)
        st.markdown('<span class="note">Oranye = di atas nasional · biru = di bawah nasional.</span>', unsafe_allow_html=True)

    with st.expander("Catatan metodologi & validasi"):
        st.markdown("API BPS hanya menyediakan inflasi **m-to-m**. Inflasi y-on-y dan year-to-date dihitung dengan "
                    "*chain-linking*: (∏(1 + m/100) − 1) × 100. Angka ini adalah **estimasi**, bukan rilis resmi y-on-y BPS. "
                    "Validasi terhadap angka tahunan resmi (Desember) yang tersedia di API:")
        st.dataframe(D["val"], hide_index=True, use_container_width=True)
    table(inf[["tanggal", "inflasi_mtm", "inflasi_ytd_est", "inflasi_yoy_est"]].assign(tanggal=lambda d: d.tanggal.dt.strftime("%Y-%m")))

# ================================================================== 4. TPT
elif halaman == "Ketenagakerjaan":
    head("Ketenagakerjaan", "Tingkat Pengangguran Terbuka (TPT) hasil Sakernas Februari dan Agustus.")
    tpt = in_range(D["tpt"])
    nas = tpt[tpt.is_nasional == 1].copy()
    nas["label"] = nas.periode.str.slice(0, 3) + " " + nas.tahun.astype(str)

    a, b = st.columns([1.4, 1])
    with a:
        section("TPT nasional", "Survei Februari dan Agustus ditampilkan sebagai dua seri agar musiman tidak tercampur.")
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
        st.plotly_chart(fig, use_container_width=True, config=CFG)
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
        section(f"TPT per provinsi · {pilih}", f"Garis = nasional ({fn(nas_v)}%). Oranye = di atas nasional.")
        fig = go.Figure(go.Bar(y=prov.nama_wilayah.str.title(), x=prov.nilai_tpt, orientation="h",
                               marker_color=np.where(prov.nilai_tpt > nas_v, ORANGE, BLUE),
                               hovertemplate="%{y}: %{x:.2f}%<extra></extra>"))
        fig.add_vline(x=nas_v, line=dict(color=INK, width=1))
        style(fig, height=820, legend=False, hover="closest")
        fig.update_xaxes(showgrid=True, gridcolor=GRID, ticksuffix="%", side="top")
        fig.update_yaxes(gridcolor="rgba(0,0,0,0)", tickfont=dict(size=11, color=INK))
        st.plotly_chart(fig, use_container_width=True, config=CFG)
    with b:
        pv = prov.dropna(subset=["delta"]).sort_values("delta")
        section(f"Perubahan vs {per} {th - 1}", "Biru = TPT turun (membaik), merah = naik (memburuk). Satuan: poin persen.")
        if len(pv):
            fig = go.Figure(go.Bar(y=pv.nama_wilayah.str.title(), x=pv.delta, orientation="h",
                                   marker_color=np.where(pv.delta <= 0, POS, NEG),
                                   hovertemplate="%{y}: %{x:+.2f} pp<extra></extra>"))
            style(fig, height=820, legend=False, hover="closest")
            fig.update_xaxes(showgrid=True, gridcolor=GRID, side="top", zeroline=True, zerolinecolor=INK2)
            fig.update_yaxes(gridcolor="rgba(0,0,0,0)", tickfont=dict(size=11, color=INK))
            st.plotly_chart(fig, use_container_width=True, config=CFG)
        else:
            st.info("Tidak ada data tahun sebelumnya untuk periode ini.")
    table(prov[["nama_wilayah", "nilai_tpt", "delta"]].rename(columns={"nama_wilayah": "Provinsi", "nilai_tpt": "TPT (%)", "delta": "Perubahan (pp)"}))

# ================================================================== 5. PERDAGANGAN
elif halaman == "Perdagangan Internasional":
    head("Perdagangan Internasional", "Nilai ekspor (FOB), impor (CIF), dan neraca perdagangan bulanan Indonesia.")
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

    section("Ekspor dan impor bulanan", "miliar USD")
    fig = go.Figure()
    for k, nm, col in [("ekspor_juta_usd", "Ekspor", BLUE), ("impor_juta_usd", "Impor", ORANGE)]:
        fig.add_trace(go.Scatter(x=dg.tanggal, y=dg[k] / 1000, name=nm, mode="lines", line=dict(color=col, width=2),
                                 hovertemplate=nm + ": %{y:.2f}<extra></extra>"))
        end_label(fig, dg.tanggal.iloc[-1], dg[k].iloc[-1] / 1000, nm, color=INK)
    style(fig, height=340, ytitle="miliar USD", hover="x unified")
    xr(fig)
    fig.update_xaxes(hoverformat="%b %Y")
    st.plotly_chart(fig, use_container_width=True, config=CFG)

    a, b = st.columns(2)
    with a:
        section("Neraca perdagangan bulanan", "Biru = surplus, merah = defisit · garis = rata-rata bergerak 3 bulan.")
        fig = go.Figure()
        fig.add_trace(go.Bar(x=dg.tanggal, y=dg.neraca_juta_usd / 1000, name="Neraca",
                             marker_color=np.where(dg.neraca_juta_usd >= 0, POS, NEG),
                             hovertemplate="Neraca: %{y:.2f}<extra></extra>"))
        fig.add_trace(go.Scatter(x=dg.tanggal, y=dg.neraca_3b / 1000, name="Rata-rata 3 bulan", mode="lines",
                                 line=dict(color=INK, width=2), hovertemplate="Rata-rata 3 bln: %{y:.2f}<extra></extra>"))
        style(fig, height=320, ytitle="miliar USD", hover="x unified")
        xr(fig)
        fig.update_xaxes(hoverformat="%b %Y")
        st.plotly_chart(fig, use_container_width=True, config=CFG)
    with b:
        section("Pertumbuhan y-on-y", "Perubahan terhadap bulan yang sama tahun sebelumnya (%).")
        fig = go.Figure()
        for k, nm, col in [("ekspor_yoy", "Ekspor", BLUE), ("impor_yoy", "Impor", ORANGE)]:
            fig.add_trace(go.Scatter(x=dg.tanggal, y=dg[k], name=nm, mode="lines", line=dict(color=col, width=2),
                                     hovertemplate=nm + ": %{y:.1f}%<extra></extra>"))
        style(fig, height=320, ytitle="%", hover="x unified")
        xr(fig)
        fig.update_xaxes(hoverformat="%b %Y")
        st.plotly_chart(fig, use_container_width=True, config=CFG)

    section("Rekap tahunan", "miliar USD")
    fig = go.Figure()
    for k, nm, col in [("ekspor_juta_usd", "Ekspor", BLUE), ("impor_juta_usd", "Impor", ORANGE), ("neraca_juta_usd", "Neraca", AQUA)]:
        fig.add_trace(go.Bar(x=dt.tahun.astype(str), y=dt[k] / 1000, name=nm, marker_color=col,
                             hovertemplate=nm + ": %{y:.1f}<extra></extra>"))
    style(fig, height=320, ytitle="miliar USD", hover="x unified")
    fig.update_layout(barmode="group", bargroupgap=0.08)
    st.plotly_chart(fig, use_container_width=True, config=CFG)

    st.markdown('<span class="note">2021–2022: publikasi BPS (LBDSE, Buletin Impor). 2023–2025: agregasi BPS Web API '
                '<i>dataexim</i> per kode HS 2 digit; dapat berbeda tipis dari rilis resmi akibat revisi. '
                'Neraca dihitung sebagai ekspor FOB − impor CIF.</span>', unsafe_allow_html=True)
    table(dg[["tanggal", "ekspor_juta_usd", "impor_juta_usd", "neraca_juta_usd", "sumber"]]
          .assign(tanggal=lambda d: d.tanggal.dt.strftime("%Y-%m")))

# ================================================================== 6. INTELLIGENCE
else:
    head("Economic Intelligence", "Peringatan dini berbasis aturan, tren, dan interpretasi yang dipisahkan dari fakta.")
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
    st.dataframe(tren, hide_index=True, use_container_width=True)

    section("Interpretasi", "Bagian ini adalah tafsiran analis atas fakta di atas, bukan klaim sebab-akibat.")
    k = K
    st.markdown(f"""<div class="interp">
<b>1. Pertumbuhan.</b> PDB tumbuh {fn(k['pdb']['nilai'])}% (y-on-y) pada {k['pdb']['periode']}, di atas ambang 5%.
Namun pertumbuhan tidak merata: sektor dengan pertumbuhan negatif pada triwulan terakhir perlu dipantau karena
dapat menahan pertumbuhan agregat bila berlanjut.<br><br>
<b>2. Harga.</b> Inflasi y-on-y (estimasi) {fn(k['inflasi']['nilai'])}% pada {k['inflasi']['periode']} berada di dalam
rentang sasaran {fn(k['inflasi']['target'][0], 1)}±{fn(k['inflasi']['target'][1], 0)}%, di paruh atas rentang. Frekuensi
deflasi bulanan yang tinggi pada tahun yang sama menunjukkan volatilitas harga yang perlu dibaca bersama komponen
(pangan bergejolak, harga diatur pemerintah) — data komponen belum tersedia di database ini.<br><br>
<b>3. Tenaga kerja.</b> TPT nasional {fn(k['tpt']['nilai'])}% ({k['tpt']['periode']}) menurun dibanding tahun lalu,
tetapi disparitas antarprovinsi tetap lebar; provinsi industri/urban (Jawa Barat, Banten, Kep. Riau) dan Papua
berada jauh di atas angka nasional.<br><br>
<b>4. Eksternal.</b> Neraca perdagangan surplus {k['neraca']['bulan_surplus']} bulan sepanjang {k['neraca']['periode'][-4:]}
dengan total {fn(k['neraca']['nilai'], 1)} miliar USD. Korelasi ekspor dengan pertumbuhan PDB pada data ini tidak
dapat ditafsirkan sebagai hubungan kausal.
</div>""", unsafe_allow_html=True)
    st.write("")

    section("Sumber data & keterbatasan")
    st.dataframe(D["sumber"], hide_index=True, use_container_width=True)
    st.markdown("""<div class="note">
<b>Belum tercakup:</b> nilai tukar rupiah dan suku bunga (BI-Rate), data teks berita (analisis sentimen),
dataset berlabel (klasifikasi), dan ekstraksi dokumen PDF sebagaimana tercantum di INSTRUKSI_HARNESS.md.
Dashboard ini hanya menampilkan indikator yang datanya telah terkumpul dan tervalidasi.
</div>""", unsafe_allow_html=True)

    db_bytes = data.DB_PATH.read_bytes()
    st.download_button("Unduh database SQLite", db_bytes, file_name="economic_intelligence.db",
                       mime="application/x-sqlite3")
