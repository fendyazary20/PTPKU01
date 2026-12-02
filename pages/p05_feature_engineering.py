"""Tab 5 - Feature Engineering."""
import streamlit as st

from core import features, ui
from core.formatting import fmt_int

ui.page_header("Feature Engineering", desc="Fitur per karyawan dan standarisasi StandardScaler (seluruh data).")
clean, a = ui.require_analysis()
feats, scaled = a["features"], a["scaled"]

st.markdown("**Fitur per karyawan:** `TOTAL_JAM_LEMBUR` (jumlah jam lembur) dan `TOTAL_HARI_LEMBUR` (jumlah hari dengan lembur > 0 jam). "
            "Karyawan tanpa lembur tetap disertakan (nilai 0).")
st.metric("Jumlah karyawan (baris fitur)", fmt_int(len(feats)))

st.subheader("Sebelum standarisasi")
before = feats[["NIK", "NAMA", "DEPARTEMEN", "TOTAL_JAM_LEMBUR", "TOTAL_HARI_LEMBUR"]]
ui.paginated_table(ui.maybe_mask(before).round(2), "feat_before")

st.subheader("Sesudah standarisasi (z-score)", help=ui.help_for("StandardScaler"))
ui.paginated_table(ui.maybe_mask(scaled).round(4), "feat_after")

st.subheader("Statistik deskriptif")
c1, c2 = st.columns(2)
c1.markdown("**Sebelum standarisasi**")
c1.dataframe(features.descriptive_stats(feats, features.FEATURE_COLS).round(3), use_container_width=True, hide_index=True)
c2.markdown("**Sesudah standarisasi**")
c2.dataframe(features.descriptive_stats(scaled, features.Z_COLS).round(3), use_container_width=True, hide_index=True)
st.caption("Setelah StandardScaler, rata-rata fitur = 0 dan simpangan baku (populasi) = 1.")

ui.download_buttons(ui.maybe_mask(before), "fitur_karyawan", "feat_dl")
