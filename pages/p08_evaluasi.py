"""Tab 8 - Evaluasi dan Perbandingan Model."""
import streamlit as st

from core import evaluation, ui
from core.formatting import fmt_num

ui.page_header("Evaluasi dan Perbandingan Model", desc="K-Means vs Hierarchical (Ward) pada k = 3.")
_, a = ui.require_analysis()
cmp_df, best = a["comparison"], a["best_method"]
k_text = evaluation.k_recommendation(a["k_metrics"], a["elbow_k"], a["chosen_k"])

st.subheader("Tabel perbandingan")
t = cmp_df.copy()
t["Silhouette Score"] = t["Silhouette Score"].round(4)
t["Davies-Bouldin Index"] = t["Davies-Bouldin Index"].round(4)
t = t.rename(columns={"Silhouette Score": "Silhouette Score (lebih tinggi lebih baik)",
                      "Davies-Bouldin Index": "Davies-Bouldin Index (lebih rendah lebih baik)"})
st.dataframe(t, use_container_width=True, hide_index=True)
st.caption("Silhouette: " + ui.help_for("Silhouette") + "  \nDBI: " + ui.help_for("DBI"))

st.plotly_chart(ui.comparison_bar(cmp_df), use_container_width=True)

st.subheader("Metode terbaik")
st.success(f"**{best}**")
st.write(a["best_reason"])

st.divider()
st.subheader("Bukti ilmiah: Elbow, Silhouette, DBI untuk k = 2..10")
f1, f2, f3 = ui.fig_k_metrics(a["k_metrics"], a["elbow_k"], a["chosen_k"])
st.plotly_chart(f1, use_container_width=True)
c1, c2 = st.columns(2)
c1.plotly_chart(f2, use_container_width=True)
c2.plotly_chart(f3, use_container_width=True)
st.info(k_text["summary"])
for n in k_text["notes"]:
    st.warning("Catatan: " + n)
