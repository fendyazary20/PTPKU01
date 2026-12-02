"""Tab 7 - Clustering."""
import streamlit as st

from core import clustering, ui
from core.constants import METHODS, SEGMENT_ORDER
from core.formatting import fmt_int

ui.page_header("Clustering dan Segmentasi Karyawan", desc="K-Means (k=3) dan Hierarchical Ward (3 klaster), dihitung pada seluruh data.")
clean, a = ui.require_analysis()
feats = a["features"]

method = st.radio("Metode clustering", METHODS, horizontal=True, key="cluster_method",
                  help=ui.help_for("K-Means") + " | " + ui.help_for("Ward"))
segcol = clustering.seg_col(method)

st.subheader("Sebaran segmen")
st.plotly_chart(ui.segment_scatter(feats, segcol), use_container_width=True)
st.caption("Sumbu X = durasi lembur (total jam), sumbu Y = total hari lembur (hari), warna = segmen. Arahkan kursor untuk melihat detail karyawan.")

st.subheader("Jumlah dan komposisi karyawan per segmen")
prof = clustering.segment_profile(feats, segcol)
c1, c2, c3 = st.columns(3)
for col, r in zip((c1, c2, c3), prof.itertuples()):
    col.metric(r.SEGMEN, f"{fmt_int(r.JUMLAH_KARYAWAN)} karyawan", f"{r.PERSEN:.1f}%".replace(".", ","), delta_color="off")
tbl = prof.rename(columns={"JUMLAH_KARYAWAN": "Jumlah Karyawan", "PERSEN": "Persentase (%)", "RATA2_TOTAL_JAM": "Rata-rata Total Jam",
                           "RATA2_HARI_LEMBUR": "Rata-rata Total Hari Lembur", "MIN_TOTAL_JAM": "Min Total Jam",
                           "MAKS_TOTAL_JAM": "Maks Total Jam", "RATA2_JAM_PER_HARI_LEMBUR": "Rata-rata Jam per Hari Lembur"})
st.markdown("**Profil rata-rata tiap segmen**")
st.dataframe(tbl.round(2), use_container_width=True, hide_index=True)

st.markdown("**Komposisi segmen per departemen (jumlah karyawan)**")
import pandas as pd  # noqa: E402
ct = pd.crosstab(feats["DEPARTEMEN"], feats[segcol]).reindex(columns=SEGMENT_ORDER, fill_value=0)
ct["Total"] = ct.sum(axis=1)
st.dataframe(ct.reset_index().rename(columns={"DEPARTEMEN": "Departemen"}), use_container_width=True, hide_index=True)

st.subheader("Dendrogram Hierarchical (Ward)", help=ui.help_for("Dendrogram"))
dd = clustering.dendrogram_data(a["linkage"], k=a["chosen_k"], truncate_p=30)
st.plotly_chart(ui.dendrogram_fig(dd, a["chosen_k"]), use_container_width=True)
if dd["truncated"]:
    st.caption(f"Dendrogram dipangkas ke 30 cabang terakhir dari {dd['n']} karyawan agar terbaca; angka dalam kurung menunjukkan jumlah karyawan yang tergabung.")

st.subheader("Daftar karyawan per segmen")
pick = st.multiselect("Tampilkan segmen", SEGMENT_ORDER, default=SEGMENT_ORDER, key="seg_pick")
lst = feats[feats[segcol].isin(pick)][["NIK", "NAMA", "DEPARTEMEN", "TOTAL_JAM_LEMBUR", "TOTAL_HARI_LEMBUR", segcol]]
lst = lst.rename(columns={segcol: "SEGMEN"}).sort_values(["SEGMEN", "TOTAL_JAM_LEMBUR"], ascending=[True, False])
lst["SEGMEN"] = lst["SEGMEN"].astype("category").cat.set_categories(SEGMENT_ORDER)
lst = lst.sort_values(["SEGMEN", "TOTAL_JAM_LEMBUR"], ascending=[True, False])
shown = ui.maybe_mask(lst)
ui.paginated_table(shown.assign(SEGMEN=shown["SEGMEN"].astype(str)), "seglist")
ui.download_buttons(shown.assign(SEGMEN=shown["SEGMEN"].astype(str)), "karyawan_per_segmen", "seg_dl")
