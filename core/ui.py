"""Helper UI Streamlit: gaya, state sesi, cache, filter, tabel berhalaman, grafik bersama."""
from __future__ import annotations

import base64
import functools
import math
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from . import loader, pipeline, preprocessing, security
from .constants import (APP_SUBTITLE, APP_TITLE, GLOSSARY, ACCENT, ACCENT_BORDER, ACCENT_DARK, ACCENT_MID, ACCENT_SOFT, INK,
                        SEGMENT_COLORS)

PLOT_FONT = dict(family="Inter, Segoe UI, Arial, sans-serif", size=13)


# --------------------------------------------------------------------------- #
# Gaya
# --------------------------------------------------------------------------- #
LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "logo.png"


@functools.lru_cache(maxsize=1)
def logo_b64() -> str:
    try:
        return base64.b64encode(LOGO_PATH.read_bytes()).decode()
    except OSError:
        return ""


def logo_img(size: int = 64) -> str:
    b = logo_b64()
    return f'<img src="data:image/png;base64,{b}" width="{size}" alt="logo">' if b else ""


def inject_css() -> None:
    ac, ac2, soft, bd = ACCENT_DARK, ACCENT, ACCENT_SOFT, ACCENT_BORDER
    st.markdown(f"""
    <style>
    .block-container {{padding-top: 1.6rem; max-width: 1280px;}}
    h1, h2, h3 {{color: {ac};}}
    [data-testid="stMetric"] {{background:{soft}; border:1px solid {bd}; border-radius:12px; padding:12px 16px;}}
    [data-testid="stMetricValue"] {{color:{ac};}}
    [data-testid="stSidebar"] {{background:#FFF7F7; border-right:3px solid {ac2};}}
    .pku-hero {{background:linear-gradient(135deg,{ac},{ac2}); color:white; padding:18px 24px;
               border-radius:14px; margin-bottom:14px; display:flex; align-items:center; gap:16px;}}
    .pku-hero h1 {{color:white; margin:0; font-size:1.7rem;}}
    .pku-hero p {{margin:4px 0 0 0; opacity:.95;}}
    .pku-logo {{background:white; border-radius:50%; width:68px; height:68px; flex:none; display:flex;
               align-items:center; justify-content:center; box-shadow:0 1px 4px rgba(0,0,0,.25);}}
    .pku-badge {{display:inline-block; background:rgba(255,255,255,.25); color:white; border-radius:8px;
                padding:1px 8px; font-size:.78rem; margin-left:8px; vertical-align:middle;}}
    .pku-side-logo {{text-align:center; padding:4px 0 6px 0;}}
    @media (max-width: 1024px) {{
      .block-container {{padding-left:1rem; padding-right:1rem;}}
      .pku-hero h1 {{font-size:1.35rem;}}
      .pku-logo {{width:54px; height:54px;}}
    }}
    </style>""", unsafe_allow_html=True)


def hero_html(title: str, desc: str | None = None, badge: str | None = None, logo: bool = True) -> None:
    """Banner judul dengan logo PKU di kiri (logo=False untuk menyembunyikan)."""
    chip = f'<span class="pku-badge">{badge}</span>' if badge else ""
    logo_html = f'<div class="pku-logo">{logo_img(48)}</div>' if logo else ""
    st.markdown(f'<div class="pku-hero">{logo_html}'
                f'<div><h1>{title}{chip}</h1><p>{desc or APP_SUBTITLE}</p></div></div>', unsafe_allow_html=True)


def page_header(title: str, uat: str | None = None, desc: str | None = None) -> None:
    hero_html(title, desc, uat)


def sidebar_brand() -> None:
    st.sidebar.markdown(f'<div class="pku-side-logo">{logo_img(92)}</div>', unsafe_allow_html=True)
    st.sidebar.markdown(f"### {APP_TITLE}")


def help_for(term: str) -> str:
    return GLOSSARY.get(term, "")


# --------------------------------------------------------------------------- #
# State & data
# --------------------------------------------------------------------------- #
def get_raw():
    """Data mentah milik sesi ini. Tidak ada pemuatan otomatis: data baru ada setelah pengguna mengunggah."""
    return st.session_state.get("raw_df")


def set_raw(df: pd.DataFrame, source: str) -> None:
    st.session_state["raw_df"] = df
    st.session_state["data_source"] = source
    st.cache_data.clear()


def clear_raw() -> None:
    st.session_state["raw_df"] = None
    st.session_state.pop("data_source", None)
    st.cache_data.clear()


@st.cache_data(show_spinner="Membersihkan data...")
def cached_clean(raw: pd.DataFrame):
    return preprocessing.clean_data(raw)


@st.cache_data(show_spinner="Menghitung klaster...")
def cached_analysis(clean: pd.DataFrame):
    return pipeline.run_analysis(clean)


def require_raw() -> pd.DataFrame:
    raw = get_raw()
    if raw is None:
        st.info("Belum ada data. Buka halaman **Data Understanding**; pengunggahan berkas "
                "dilakukan oleh peran Admin.")
        st.stop()
    return raw


def require_clean():
    raw = require_raw()
    try:
        return cached_clean(raw)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Data tidak dapat dibersihkan: {exc}. Periksa kembali berkas yang diunggah.")
        st.stop()


def require_analysis():
    clean = require_clean().clean
    try:
        return clean, cached_analysis(clean)
    except ValueError as exc:
        st.error(f"Analisis tidak dapat dijalankan: {exc}")
        st.stop()
    except Exception as exc:  # noqa: BLE001
        st.error(f"Terjadi kesalahan saat perhitungan klaster ({type(exc).__name__}). Coba unggah ulang data.")
        st.stop()


def apply_filters(clean: pd.DataFrame) -> pd.DataFrame:
    d = clean
    sel_d, sel_m = st.session_state.get("f_dept") or [], st.session_state.get("f_month") or []
    if sel_d:
        d = d[d["DEPARTEMEN"].isin(sel_d)]
    if sel_m:
        d = d[d["BULAN_NO"].isin(sel_m)]
    return d


def maybe_mask(df: pd.DataFrame) -> pd.DataFrame:
    return security.apply_mask(df) if st.session_state.get("mask_pii") else df


# --------------------------------------------------------------------------- #
# Komponen
# --------------------------------------------------------------------------- #
def paginated_table(df: pd.DataFrame, key: str, sizes=(10, 25, 50, 100)) -> None:
    c1, c2, c3 = st.columns([1, 1, 3])
    size = c1.selectbox("Baris per halaman", sizes, index=1, key=f"{key}_size")
    pages = max(1, math.ceil(len(df) / size))
    page = c2.number_input("Halaman", min_value=1, max_value=pages, value=1, step=1, key=f"{key}_page")
    c3.caption(f"Menampilkan {min((page - 1) * size + 1, len(df)):,}-{min(page * size, len(df)):,} "
               f"dari {len(df):,} baris (halaman {page}/{pages}).".replace(",", "."))
    st.dataframe(df.iloc[(page - 1) * size: page * size], use_container_width=True, hide_index=True)


def download_buttons(df: pd.DataFrame, base: str, key: str) -> None:
    c1, c2, _ = st.columns([1, 1, 4])
    c1.download_button("Unduh CSV", loader.df_to_csv_bytes(df), f"{base}.csv", "text/csv", key=f"{key}_csv")
    c2.download_button("Unduh XLSX", loader.df_to_xlsx_bytes(df), f"{base}.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key=f"{key}_xlsx")


def style_fig(fig: go.Figure, height: int = 420) -> go.Figure:
    fig.update_layout(template="plotly_white", height=height, font=PLOT_FONT,
                      margin=dict(l=10, r=10, t=50, b=10), legend=dict(orientation="h", y=-0.2))
    return fig


def fig_k_metrics(kdf: pd.DataFrame, elbow_k, chosen_k: int = 3):
    """Tiga grafik: Elbow (WCSS), Silhouette, Davies-Bouldin per k."""
    figs = []
    specs = [("WCSS", "WCSS (inertia)", "Grafik Elbow (WCSS)", None),
             ("Silhouette", "Silhouette Score", "Silhouette Score per k (lebih tinggi lebih baik)", "max"),
             ("DBI", "Davies-Bouldin Index", "Davies-Bouldin Index per k (lebih rendah lebih baik)", "min")]
    for col, ylab, title, best in specs:
        f = go.Figure()
        f.add_trace(go.Scatter(x=kdf["K"], y=kdf[col], mode="lines+markers", name=ylab,
                               line=dict(color=ACCENT, width=3), marker=dict(size=8),
                               hovertemplate="k = %{x}<br>" + ylab + " = %{y:.4f}<extra></extra>"))
        f.add_vline(x=chosen_k, line_dash="dot", line_color="#546E7A",
                    annotation_text=f"k = {chosen_k} (dipilih)", annotation_position="top")
        mark_k = elbow_k if col == "WCSS" else (
            int(kdf.loc[kdf[col].idxmax() if best == "max" else kdf[col].idxmin(), "K"]) if best else None)
        if mark_k is not None:
            y = float(kdf.loc[kdf["K"] == mark_k, col].iloc[0])
            f.add_trace(go.Scatter(x=[mark_k], y=[y], mode="markers", name="Titik siku" if col == "WCSS" else "Terbaik",
                                   marker=dict(symbol="star", size=18, color=INK),
                                   hovertemplate=f"k = {mark_k}<extra>{'Titik siku (Kneedle)' if col == 'WCSS' else 'Nilai terbaik'}</extra>"))
        f.update_layout(title=title, xaxis_title="Jumlah klaster (k)", yaxis_title=ylab)
        f.update_xaxes(dtick=1)
        figs.append(style_fig(f, 360))
    return figs


def segment_scatter(df: pd.DataFrame, segcol: str) -> go.Figure:
    """Scatter total jam lembur (X) vs total hari lembur (Y); warna = segmen; tooltip lengkap (bisa disamarkan)."""
    d = maybe_mask(df)
    fig = go.Figure()
    for seg, color in SEGMENT_COLORS.items():
        m = (df[segcol] == seg).to_numpy()
        if not m.any():
            continue
        sub = d[m]
        fig.add_trace(go.Scatter(
            x=sub["TOTAL_JAM_LEMBUR"], y=sub["TOTAL_HARI_LEMBUR"], mode="markers", name=seg,
            marker=dict(color=color, size=10, line=dict(color="white", width=1), opacity=.9),
            customdata=sub[["NIK", "NAMA", "DEPARTEMEN"]].to_numpy(),
            hovertemplate=("<b>%{customdata[1]}</b><br>NIK: %{customdata[0]}<br>Departemen: %{customdata[2]}"
                           "<br>Total jam lembur: %{x:.1f} jam<br>Total hari lembur: %{y} hari<br>Segmen: "
                           + seg + "<extra></extra>")))
    fig.update_layout(xaxis_title="Durasi lembur (total jam)", yaxis_title="Total hari lembur (hari)")
    return style_fig(fig, 520)


def dendrogram_fig(dd: dict, k: int = 3) -> go.Figure:
    fig = go.Figure()
    for ic, dc in zip(dd["icoord"], dd["dcoord"]):
        fig.add_trace(go.Scatter(x=ic, y=dc, mode="lines", line=dict(color=ACCENT, width=1.6),
                                 hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(x=[(ic[1] + ic[2]) / 2], y=[dc[1]], mode="markers", showlegend=False,
                                 marker=dict(size=5, color=ACCENT_DARK),
                                 hovertemplate="Jarak penggabungan (Ward): %{y:.2f}<extra></extra>"))
    if dd["threshold"] is not None:
        fig.add_hline(y=dd["threshold"], line_dash="dash", line_color=INK,
                      annotation_text=f"Potong di {k} klaster", annotation_position="top right")
    ticks = [5 + 10 * i for i in range(len(dd["ivl"]))]
    fig.update_layout(xaxis=dict(tickmode="array", tickvals=ticks, ticktext=dd["ivl"], tickangle=-60),
                      yaxis_title="Jarak (Ward)", xaxis_title="Karyawan (angka dalam kurung = jumlah karyawan tergabung)"
                      if dd["truncated"] else "Karyawan")
    return style_fig(fig, 520)


def comparison_bar(cmp_df: pd.DataFrame) -> go.Figure:
    fig = make_subplots(rows=1, cols=2, subplot_titles=("Silhouette Score (lebih tinggi lebih baik)",
                                                       "Davies-Bouldin Index (lebih rendah lebih baik)"))
    colors = [ACCENT_DARK, ACCENT_MID]
    for i, r in cmp_df.reset_index(drop=True).iterrows():
        fig.add_trace(go.Bar(x=[r["Metode"]], y=[r["Silhouette Score"]], name=r["Metode"], marker_color=colors[i % 2],
                             text=[f"{r['Silhouette Score']:.4f}"], textposition="outside"), row=1, col=1)
        fig.add_trace(go.Bar(x=[r["Metode"]], y=[r["Davies-Bouldin Index"]], name=r["Metode"], marker_color=colors[i % 2],
                             text=[f"{r['Davies-Bouldin Index']:.4f}"], textposition="outside", showlegend=False), row=1, col=2)
    fig.update_layout(barmode="group")
    return style_fig(fig, 400)
