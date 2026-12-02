"""Tab 3 - Data Preparation."""
import pandas as pd
import streamlit as st

from core import ui
from core.formatting import fmt_int
from core.preprocessing import display_table

ui.page_header("Data Preparation", desc="Pembersihan data: duplikat, missing value, format tanggal, konversi lembur, status.")
res = ui.require_clean()
rep, clean = res.report, res.clean

for w in res.warnings:
    st.warning(w)

st.subheader("1. Duplikat (NIK + TANGGAL)")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Duplikat terdeteksi", fmt_int(rep["duplicates_removed"]))
c2.metric("Dihapus", fmt_int(rep["duplicates_removed"]))
c3.metric("Baris data awal", fmt_int(rep["rows_before"]))
c4.metric("Baris tersisa", fmt_int(rep["rows_after"]))
st.success(f"Dilaporkan: {fmt_int(rep['duplicates_removed'])} baris duplikat dihapus (baris pertama dipertahankan).")
if len(res.duplicates):
    with st.expander("Lihat baris duplikat yang dihapus"):
        d = res.duplicates.copy(); d["TANGGAL"] = d["TANGGAL"].dt.strftime("%d/%m/%Y")
        st.dataframe(ui.maybe_mask(d[["NIK", "NAMA", "DEPARTEMEN", "TANGGAL", "STATUS KEHADIRAN"]]), use_container_width=True, hide_index=True)

st.subheader("2. Missing value jam masuk dan jam keluar")
mv = pd.DataFrame({
    "Kolom": ["JAM MASUK", "JAM KELUAR"],
    "Missing (data mentah)": [rep["missing_before"]["JAM MASUK"], rep["missing_before"]["JAM KELUAR"]],
    "Missing (setelah hapus duplikat)": [rep["missing_after_dedup"]["JAM MASUK"], rep["missing_after_dedup"]["JAM KELUAR"]],
    "Di antaranya pada hari Hadir": [rep["missing_hadir"]["JAM MASUK"], rep["missing_hadir"]["JAM KELUAR"]],
})
st.dataframe(mv, use_container_width=True, hide_index=True)
st.caption("Jam kosong pada hari cuti/sakit/izin/mangkir wajar. Baris tidak dihapus dan jam tidak ditebak, "
           "karena durasi lembur diambil langsung dari kolom LEMBUR.")

st.subheader("3. Keseragaman tanggal dan konversi lembur")
c1, c2, c3 = st.columns(3)
c1.metric("Tanggal diseragamkan ke DD/MM/YYYY", fmt_int(rep["dates_reformatted"]), help="Nilai yang semula bukan teks DD/MM/YYYY persis.")
c2.metric("LEMBUR jam:menit dikonversi", fmt_int(rep["lembur_hhmm"]), help="Contoh: 01:30 menjadi 1,5 jam.")
c3.metric("LEMBUR kosong/tidak valid -> 0", fmt_int(rep["lembur_blank"] + rep["lembur_invalid"]))
ex = clean[clean["LEMBUR_JAM"] > 0].head(5)[["LEMBUR (ASLI)", "LEMBUR_JAM"]].rename(columns={"LEMBUR (ASLI)": "Sebelum (jam:menit)", "LEMBUR_JAM": "Sesudah (jam desimal)"})
st.dataframe(ex, use_container_width=True, hide_index=True)

st.subheader("4. Pengelompokan status dan penanda lembur")
sc = pd.DataFrame({"Kelompok status": list(rep["status_counts"]), "Jumlah baris": list(rep["status_counts"].values())})
c1, c2 = st.columns([1, 1])
c1.dataframe(sc, use_container_width=True, hide_index=True)
with c2:
    st.metric("Lembur minimal 4 jam per hari (ditandai, tetap dihitung)", fmt_int(rep["n_lembur_4jam"]))
    st.metric("Lembur pada hari cuti/sakit/izin/mangkir (BUKAN anomali)", fmt_int(rep["n_lembur_tidak_masuk"]))
with st.expander("Rincian: teks status asli pada data dan kelompoknya"):
    mp = pd.DataFrame(rep["status_raw_map"]).rename(columns={"STATUS KEHADIRAN": "Status asli di data", "JUMLAH": "Jumlah baris"})
    st.dataframe(mp, use_container_width=True, hide_index=True)
st.caption("Hadir/Cuti/Sakit/Izin/Mangkir dikenali otomatis (termasuk penulisan lain seperti 'Ijin' atau 'Alpa'). "
           "Status lain ditampilkan dengan namanya sendiri, tidak digabung ke kategori umum.")
st.info("Kebijakan mitra: lembur pada status cuti/sakit/izin/mangkir tidak dianggap anomali dan tetap dihitung.")

st.subheader("5. Ringkasan sebelum vs sesudah pembersihan")
summ = pd.DataFrame({
    "Aspek": ["Jumlah baris", "Jumlah kolom", "Baris duplikat", "Baris tanpa NIK", "Baris tanggal tidak valid",
              "Missing JAM MASUK", "Missing JAM KELUAR", "Format tanggal tidak seragam", "LEMBUR bertipe teks jam:menit"],
    "Sebelum": [rep["rows_before"], rep["cols_before"], rep["duplicates_removed"], rep["rows_no_nik"], rep["rows_invalid_date"],
                rep["missing_before"]["JAM MASUK"], rep["missing_before"]["JAM KELUAR"], rep["dates_reformatted"], rep["lembur_hhmm"]],
    "Sesudah": [rep["rows_after"], rep["cols_after"], 0, 0, 0, rep["missing_after_dedup"]["JAM MASUK"],
                rep["missing_after_dedup"]["JAM KELUAR"], 0, 0],
})
st.dataframe(summ, use_container_width=True, hide_index=True)
st.caption("Kolom bertambah karena ditambahkan KELOMPOK STATUS, LEMBUR_JAM (desimal), dua penanda, dan BULAN.")

st.subheader("6. Data bersih")
shown = ui.maybe_mask(display_table(clean))
ui.paginated_table(shown, "clean")
ui.download_buttons(shown, "data_bersih_lembur", "clean_dl")
