"""Tab 4 - EDA."""
import plotly.graph_objects as go
import streamlit as st

from core import eda, ui
from core.constants import ACCENT, ACCENT_DARK, ACCENT_MID, MONTH_NAMES_ID
from core.formatting import fmt_int, fmt_num

ui.page_header("Exploratory Data Analysis", desc="Sebaran dan fluktuasi lembur.")
clean = ui.require_clean().clean

st.subheader("Filter")
filter_dept, filter_month = st.columns(2)
with filter_dept:
    st.multiselect(
        "Departemen",
        sorted(clean["DEPARTEMEN"].dropna().unique()),
        key="f_dept",
        placeholder="Semua departemen",
    )
with filter_month:
    st.multiselect(
        "Bulan",
        sorted(clean["BULAN_NO"].dropna().unique()),
        key="f_month",
        placeholder="Semua bulan",
        format_func=lambda month: f"{MONTH_NAMES_ID[month]} 2026",
    )

df = ui.apply_filters(clean)
if df.empty:
    st.warning("Tidak ada data untuk filter yang dipilih. Ubah filter di sidebar.")
    st.stop()

kp = eda.overall_kpis(df)
c1, c2, c3 = st.columns(3)
c1.metric("Total jam lembur", fmt_num(kp["total_jam"]) + " jam")
c2.metric("Rata-rata jam lembur per karyawan", fmt_num(kp["avg_jam"]) + " jam", help="Total jam lembur dibagi jumlah karyawan pada filter.")
c3.metric("Karyawan dalam filter", fmt_int(kp["n_karyawan"]))

st.subheader("Sebaran lembur per departemen")
dept = eda.dept_summary(df)
metric = st.radio("Ukuran", ["Total jam lembur", "Rata-rata jam per karyawan"], horizontal=True, key="eda_dept_metric")
col = "TOTAL_JAM" if metric.startswith("Total") else "RATA2_JAM"
d = dept.sort_values(col, ascending=False)
colors = [ACCENT_DARK if i == 0 else ACCENT_MID for i in range(len(d))]
fig = go.Figure(go.Bar(x=d["DEPARTEMEN"], y=d[col], marker_color=colors, text=[fmt_num(v) for v in d[col]], textposition="outside",
                       customdata=d[["N_KARYAWAN", "TOTAL_JAM", "RATA2_JAM"]].to_numpy(),
                       hovertemplate="<b>%{x}</b><br>Karyawan: %{customdata[0]}<br>Total: %{customdata[1]:.1f} jam<br>Rata-rata: %{customdata[2]:.1f} jam<extra></extra>"))
fig.update_layout(yaxis_title=metric + " (jam)", xaxis_tickangle=-30)
st.plotly_chart(ui.style_fig(fig, 430), use_container_width=True)
top = d.iloc[0]
st.info(f"Unit tertinggi ({metric.lower()}): **{top['DEPARTEMEN']}** dengan {fmt_num(top[col])} jam (ditandai merah tua).")
with st.expander("Tabel ringkasan per departemen"):
    t = dept.rename(columns={"N_KARYAWAN": "Karyawan", "TOTAL_JAM": "Total Jam", "RATA2_JAM": "Rata-rata Jam/Karyawan"})
    st.dataframe(t.round(2), use_container_width=True, hide_index=True)

st.subheader("Fluktuasi lembur per bulan")
mon = eda.monthly_summary(df)
kind = st.radio("Jenis grafik", ["Batang", "Garis"], horizontal=True, key="eda_month_kind")
labels = [f"{b} 2026" for b in mon["BULAN"]]
if kind == "Batang":
    f2 = go.Figure(go.Bar(x=labels, y=mon["TOTAL_JAM"], marker_color=ACCENT, text=[fmt_num(v) for v in mon["TOTAL_JAM"]], textposition="outside"))
else:
    f2 = go.Figure(go.Scatter(x=labels, y=mon["TOTAL_JAM"], mode="lines+markers+text", line=dict(color=ACCENT, width=3),
                              text=[fmt_num(v) for v in mon["TOTAL_JAM"]], textposition="top center"))
f2.update_layout(yaxis_title="Total jam lembur")
st.plotly_chart(ui.style_fig(f2, 380), use_container_width=True)
st.caption("Juni dimulai 4 Juni 2026 dan Agustus berakhir 29 Agustus 2026, sehingga bulan tidak penuh; bandingkan dengan hati-hati.")
