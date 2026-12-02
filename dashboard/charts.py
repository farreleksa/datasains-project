"""Gaya grafik Plotly yang seragam untuk seluruh dashboard."""

from __future__ import annotations

import plotly.graph_objects as go

# Palet kategorikal (urutan tetap, divalidasi CVD) + status + chrome
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
NEG = "#dc3c3d"          # kutub negatif diverging
POS = "#257de0"          # kutub positif diverging
NEUTRAL = "#c2c2c2"
INK, INK2 = "#191919", "#666666"
GRID, AXIS = "#e7e7e7", "#c2c2c2"
BAND = "rgba(37,125,224,0.08)"
STATUS = {"Normal": "#0aac23", "Perhatian": "#fbb315", "Waspada": "#f18a59", "Kritis": "#dc3c3d"}
STATUS_ICON = {"Normal": "●", "Perhatian": "▲", "Waspada": "◆", "Kritis": "■"}
FONT = '"Inter", system-ui, -apple-system, "Segoe UI", sans-serif'
DIVERGING = [[0, "#c13435"], [0.25, "#ec8a8a"], [0.5, "#efefef"], [0.75, "#84b9f3"], [1, "#1757ac"]]


def style(fig: go.Figure, height: int = 340, ytitle: str = "", legend: bool = True,
          hover: str = "x unified", yfmt: str | None = None) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=16, t=28 if legend else 12, b=8),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=12, color=INK2),
        hovermode=hover,
        hoverlabel=dict(bgcolor="white", bordercolor=GRID, font=dict(family=FONT, size=12, color=INK)),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0,
                    font=dict(size=12, color=INK2), bgcolor="rgba(0,0,0,0)"),
        separators=",.",
        bargap=0.25,
        barcornerradius=4,
    )
    fig.update_xaxes(showgrid=False, linecolor=AXIS, ticks="", tickfont=dict(color=INK2), title=None, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, gridwidth=1, zeroline=True, zerolinecolor=AXIS, zerolinewidth=1,
                     linecolor="rgba(0,0,0,0)", tickfont=dict(color=INK2),
                     title=dict(text=ytitle, font=dict(size=12, color=INK2)), tickformat=yfmt)
    return fig


def end_label(fig: go.Figure, x, y, text: str, color: str = INK, yshift: int = 0) -> None:
    """Label langsung di titik akhir garis (label selektif, bukan di setiap titik)."""
    fig.add_annotation(x=x, y=y, text=text, showarrow=False, xanchor="left", xshift=6, yshift=yshift,
                       font=dict(size=12, color=color, family=FONT))


def sparkline(values, color: str = "#84b9f3", width: int = 200, height: int = 34, label: str = "") -> str:
    """Garis tren mini (SVG inline) untuk kartu KPI. Titik akhir ditandai."""
    v = [float(x) for x in values if x == x]
    if len(v) < 2:
        return ""
    lo, hi = min(v), max(v)
    span = (hi - lo) or 1.0
    pad = 4
    xs = [pad + i * (width - 2 * pad) / (len(v) - 1) for i in range(len(v))]
    ys = [height - pad - (y - lo) / span * (height - 2 * pad) for y in v]
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    return (f'<svg class="spark" width="100%" height="{height}" viewBox="0 0 {width} {height}" '
            f'preserveAspectRatio="none" role="img" aria-label="{label}">'
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg>')


# Ikon indikator (SVG inline, isi biru sesuai referensi tema). Relevansi:
# PDB = batang naik, Inflasi = label harga, TPT = tas kerja, Neraca = panah ekspor-impor.
_IC = "#0093dd"
ICONS = {
    "pdb": f'<svg viewBox="0 0 48 48" width="44" height="44" aria-hidden="true"><rect x="6" y="30" width="8" height="12" rx="1.5" fill="{_IC}"/>'
           f'<rect x="20" y="22" width="8" height="20" rx="1.5" fill="{_IC}"/><rect x="34" y="16" width="8" height="26" rx="1.5" fill="{_IC}"/>'
           f'<path d="M6 24 L18 14 L26 19 L40 7" fill="none" stroke="{_IC}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
           f'<path d="M33 6 H41 V14" fill="none" stroke="{_IC}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "inflasi": f'<svg viewBox="0 0 48 48" width="44" height="44" aria-hidden="true"><path d="M24 5 H41 a2 2 0 0 1 2 2 V24 L23 44 a3 3 0 0 1 -4 0 L4 29 a3 3 0 0 1 0 -4 Z" fill="{_IC}"/>'
               f'<circle cx="34" cy="14" r="4" fill="#ffffff"/><text x="21" y="32" font-size="11" font-weight="700" fill="#ffffff" '
               f'font-family="Inter, sans-serif" transform="rotate(-45 21 29)">Rp</text></svg>',
    "tpt": f'<svg viewBox="0 0 48 48" width="44" height="44" aria-hidden="true"><path d="M17 12 V9 a3 3 0 0 1 3 -3 H28 a3 3 0 0 1 3 3 V12" fill="none" stroke="{_IC}" stroke-width="3.5"/>'
           f'<rect x="4" y="12" width="40" height="30" rx="4" fill="{_IC}"/><rect x="4" y="24" width="40" height="3" fill="#ffffff"/>'
           f'<rect x="20" y="21" width="8" height="9" rx="1.5" fill="#ffffff"/></svg>',
    "neraca": f'<svg viewBox="0 0 48 48" width="44" height="44" aria-hidden="true">'
              f'<path d="M6 16 H36" stroke="{_IC}" stroke-width="4" stroke-linecap="round"/><path d="M30 8 L39 16 L30 24" fill="none" stroke="{_IC}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
              f'<path d="M42 32 H12" stroke="#7ec8ed" stroke-width="4" stroke-linecap="round"/><path d="M18 24 L9 32 L18 40" fill="none" stroke="#7ec8ed" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
}
