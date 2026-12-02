"""Tab 2 - Data Understanding."""
import pandas as pd
import streamlit as st

from core import loader, ui
from core.constants import REQUIRED_COLUMNS

ui.page_header("Data Understanding", desc="Unggah data, pratinjau, dan kenali struktur 8 kolom wajib.")

st.markdown("**Kolom wajib (8):** " + " | ".join(f"`{c}`" for c in REQUIRED_COLUMNS))
up = st.file_uploader("Unggah berkas .xlsx atau .csv", type=["xlsx", "xlsm", "csv"])
if up is not None and st.session_state.get("_last_upload") != (up.name, up.size):
    try:
        with st.spinner("Memvalidasi berkas..."):
            df = loader.read_upload(up, up.name)
        ui.set_raw(df, f"Berkas: {up.name}")
        st.session_state["_last_upload"] = (up.name, up.size)
        st.success(f"Berkas **{up.name}** berhasil dimuat: {len(df):,} baris.".replace(",", "."))
    except loader.DataValidationError as exc:
        st.error(str(exc))
    except Exception as exc:  # noqa: BLE001
        st.error(f"Terjadi kesalahan tak terduga saat membaca berkas ({type(exc).__name__}). "
                 "Pastikan berkas valid, lalu coba lagi.")
if st.button("Hapus data aktif", help="Menghapus data dari sesi ini; unggah berkas baru setelahnya."):
    ui.clear_raw(); st.session_state.pop("_last_upload", None); st.rerun()

raw = ui.get_raw()
if raw is None:
    st.info("Belum ada data aktif.")
    st.stop()

st.caption("Sumber: " + st.session_state.get("data_source", "data yang diunggah"))
c1, c2 = st.columns(2)
c1.metric("Jumlah baris", f"{len(raw):,}".replace(",", "."))
c2.metric("Jumlah kolom", raw.shape[1])

st.subheader("Pratinjau data")
ui.paginated_table(ui.maybe_mask(raw), "raw")

st.subheader("Kolom dan tipe data")
info = pd.DataFrame({
    "No": range(1, len(raw.columns) + 1), "Kolom": raw.columns,
    "Tipe data terdeteksi": [str(raw[c].map(lambda v: type(v).__name__).mode().iloc[0]) for c in raw.columns],
    "Terisi": [int((raw[c].astype(str).str.strip() != "").sum()) for c in raw.columns],
    "Contoh": [str(raw[c].dropna().iloc[0]) if raw[c].notna().any() else "-" for c in raw.columns],
})
st.dataframe(info, use_container_width=True, hide_index=True)
st.caption("Semua kolom dibaca sebagai teks agar format asli (mis. jam:menit) tidak berubah; konversi tipe dilakukan pada Data Preparation.")
