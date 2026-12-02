"""Tab 6 - Penentuan Klaster Optimal."""
import streamlit as st

from core import evaluation, ui
from core.formatting import fmt_num

ui.page_header("Penentuan Klaster Optimal", desc="Uji k = 2..10 dengan Elbow, Silhouette, dan Davies-Bouldin Index.")
_, a = ui.require_analysis()
kdf, elbow = a["k_metrics"], a["elbow_k"]
t = evaluation.k_recommendation(kdf, elbow, a["chosen_k"])

st.subheader("Elbow (WCSS)", help=ui.help_for("Elbow") + " " + ui.help_for("Kneedle"))
f1, f2, f3 = ui.fig_k_metrics(kdf, elbow, a["chosen_k"])
st.plotly_chart(f1, use_container_width=True)
st.caption("Bintang merah = titik siku otomatis (Kneedle). " + (f"Terdeteksi pada k = {elbow}." if elbow else "Titik siku tidak terdeteksi jelas."))
c1, c2 = st.columns(2)
c1.subheader("Silhouette Score", help=ui.help_for("Silhouette"))
c1.plotly_chart(f2, use_container_width=True)
c2.subheader("Davies-Bouldin Index", help=ui.help_for("DBI"))
c2.plotly_chart(f3, use_container_width=True)

st.subheader("Kesimpulan otomatis")
st.success(t["summary"])
for n in t["notes"]:
    st.warning("Catatan: " + n)

st.subheader("Tabel metrik per k")
show = kdf.rename(columns={"WCSS": "WCSS (inertia)", "Silhouette": "Silhouette (naik=baik)", "DBI": "DBI (turun=baik)"}).copy()
show["Titik siku"] = show["K"].map(lambda k: "Ya" if k == elbow else "")
show["Dipilih"] = show["K"].map(lambda k: "Ya" if k == a["chosen_k"] else "")
st.dataframe(show.round(4), use_container_width=True, hide_index=True)
