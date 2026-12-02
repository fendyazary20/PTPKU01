"""Tab 1 - Beranda / Business Understanding."""
import streamlit as st

from core import eda, ui
from core.constants import POLICY_NOTE, SEGMENT_COLORS
from core.formatting import fmt_date, fmt_int, fmt_num

ui.page_header("Beranda - Business Understanding", desc="Analisis tren absensi dan lembur karyawan PT Perkebunan Kaltim Utama 1 "
               "dengan K-Means dan Hierarchical Clustering")

raw = ui.get_raw()
clean = res = None
if raw is not None:
    try:
        res = ui.cached_clean(raw)
        clean = res.clean
    except Exception:  # noqa: BLE001 - Beranda tetap tampil; detail error ada di halaman Data Preparation
        res = clean = None

c1, c2, c3 = st.columns(3)
if clean is None:
    c1.metric("Jumlah karyawan", "-"); c2.metric("Total jam lembur", "-"); c3.metric("Periode data", "-")
else:
    kp = eda.overall_kpis(clean)
    c1.metric("Jumlah karyawan", fmt_int(kp["n_karyawan"]))
    c2.metric("Total jam lembur", fmt_num(kp["total_jam"]) + " jam")
    c3.metric("Periode data", f"{fmt_date(kp['tgl_awal'])} - {fmt_date(kp['tgl_akhir'])}")

st.subheader("Status data")
if res is None:
    st.info("Belum ada data aktif. Buka **Data Understanding** untuk mengunggah berkas .xlsx/.csv.")
else:
    rep = res.report
    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Sumber data", st.session_state.get("data_source", "Data yang diunggah").replace("Berkas: ", ""))
    d2.metric("Baris mentah", fmt_int(rep["rows_before"]))
    d3.metric("Duplikat dihapus", fmt_int(rep["duplicates_removed"]))
    d4.metric("Baris bersih", fmt_int(rep["rows_after"]))
    for w in res.warnings:
        st.warning(w)
    st.caption("Langkah berikutnya: buka menu Data Preparation, lalu lanjut berurutan sampai Evaluasi Model.")

st.divider()
st.header("Tentang dashboard ini")
st.markdown(
    "Dashboard ini membaca data **absensi dan lembur karyawan**, lalu **mengelompokkan karyawan berdasarkan seberapa "
    "banyak dan seberapa sering mereka lembur**. Tujuannya agar pembagian lembur bisa dinilai secara adil dan "
    "diputuskan berdasarkan data, bukan perkiraan.")

col_a, col_b = st.columns(2)
with col_a:
    st.subheader("Masalah yang ingin dijawab")
    st.write("Data absensi dan lembur selama tiga bulan (Juni - Agustus 2026) selama ini hanya tersimpan sebagai "
             "spreadsheet mentah dan belum dianalisis. Akibatnya, belum diketahui siapa yang paling sering lembur, "
             "unit mana yang paling terbebani, dan apakah beban lembur sudah terbagi merata.")
with col_b:
    st.subheader("Sasaran")
    st.write("Membantu PT Perkebunan Kaltim Utama 1 mengatur pembagian lembur dengan lebih merata dan mengelola "
             "SDM lebih efisien, dengan dasar angka yang jelas.")

st.subheader("Bagaimana cara kerjanya?")
st.markdown("""
1. **Data dibersihkan.** Baris ganda dibuang, format tanggal dan jam lembur diseragamkan.
2. **Setiap karyawan diringkas dengan dua angka:** total jam lembur dan jumlah hari ia lembur.
3. **Karyawan dikelompokkan otomatis** menjadi tiga kelompok yang punya pola lembur mirip, memakai dua metode
   yang dibandingkan (K-Means dan Hierarchical Clustering).
4. **Hasilnya diuji dan disajikan** dalam grafik dan tabel pada dashboard.
""")

st.subheader("Tiga kelompok karyawan yang dihasilkan")
st.caption("Pembagian kelompok ditentukan otomatis dari data, bukan dari batas jam yang ditetapkan manual. "
           "Kelompok diurutkan dari rata-rata total jam lembur terendah ke tertinggi.")
g1, g2, g3 = st.columns(3)
for col, (name, text) in zip((g1, g2, g3), [
        ("Lembur Normal", "Jarang lembur dan total jamnya rendah. Biasanya masih punya ruang untuk membantu pekerjaan lembur rekan."),
        ("Lembur Sedang", "Lembur cukup sering dengan total jam menengah. Perlu dipantau agar tidak naik menjadi beban berlebih."),
        ("Lembur Sangat Tinggi", "Paling sering dan paling banyak lembur. Kelompok ini paling perlu diperhatikan untuk pemerataan tugas.")]):
    color = SEGMENT_COLORS[name]
    col.markdown(f'<div style="border-left:6px solid {color}; background:#FAFAFA; padding:10px 14px; border-radius:8px;">'
                 f'<b style="color:{color}">{name}</b><br><span style="font-size:.92rem">{text}</span></div>',
                 unsafe_allow_html=True)

st.subheader("Panduan menu")
st.markdown("""
| Menu | Fungsinya |
|---|---|
| **Data Understanding** | Mengunggah berkas Excel/CSV dan melihat isinya |
| **Data Preparation** | Membersihkan data dan menampilkan ringkasan sebelum dan sesudah |
| **EDA** | Melihat total lembur per departemen dan per bulan |
| **Feature Engineering** | Menghitung total jam dan jumlah hari lembur tiap karyawan |
| **Klaster Optimal** | Menguji berapa jumlah kelompok yang paling masuk akal |
| **Clustering** | Melihat kelompok karyawan, grafik sebarannya, dan daftar namanya |
| **Evaluasi Model** | Membandingkan dua metode dan memilih yang terbaik |
""")

with st.expander("Arti istilah yang muncul di dashboard"):
    st.markdown("""
- **Clustering:** cara komputer mengelompokkan data yang mirip tanpa diberi contoh kelompok sebelumnya.
- **K-Means dan Hierarchical (Ward):** dua cara berbeda untuk melakukan clustering. Keduanya dibandingkan agar hasilnya lebih meyakinkan.
- **Elbow (siku):** grafik untuk melihat jumlah kelompok yang efisien; titik tempat grafik mulai melandai.
- **Silhouette Score:** ukuran seberapa rapi dan terpisah kelompok yang terbentuk. **Makin tinggi makin baik.**
- **Davies-Bouldin Index (DBI):** ukuran seberapa tumpang-tindih antar kelompok. **Makin rendah makin baik.**
- **Total hari lembur:** jumlah hari seorang karyawan tercatat lembur lebih dari 0 jam.
""")

st.info("**Kebijakan mitra:** " + POLICY_NOTE)
