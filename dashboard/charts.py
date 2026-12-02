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
FONT = 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'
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
