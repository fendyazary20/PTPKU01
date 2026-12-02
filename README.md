<<<<<<< HEAD
# Dashboard Analitik Absensi & Lembur - PT Perkebunan Kaltim Utama 1

Capstone (Scientific Method): *Analisis Tren Data Historis Absensi dan Lembur Karyawan Menggunakan
Metode K-Means dan Hierarchical Clustering*. Seluruh antarmuka berbahasa Indonesia. Data diproses lokal
dan tidak dikirim ke layanan eksternal.

## Menjalankan

**Linux / macOS**
```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
**Windows (PowerShell)**
```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```
Buka http://localhost:8501.

**Docker**
```bash
docker build -t pku1-lembur .
docker run -p 8501:8501 -e PKU_USERNAME=... -e PKU_PASSWORD=... pku1-lembur
```

## Login
Satu akun untuk seluruh fitur (semua halaman, unggah/hapus data).
Bawaan (HANYA demo): pengguna `admin`, kata sandi `admin123`.
Ganti dengan variabel lingkungan `PKU_USERNAME` dan `PKU_PASSWORD`.
Tidak ada data yang dimuat otomatis dan tidak ada data yang disimpan ke disk: data hanya ada di sesi browser setelah diunggah, dan hilang saat halaman ditutup atau di-refresh.

## Tema dan logo
Tema merah mengikuti warna logo (#DC242B). Warna segmen tetap: Normal hijau, Sedang kuning, Sangat Tinggi merah.
Ganti logo dengan menimpa `assets/logo.png` (PNG transparan, persegi).

## Pengujian
```bash
python -m unittest discover -s tests -t .    # juga jalan dengan pytest
python tests/smoke_ui_fake.py                # menjalankan semua halaman dengan stub Streamlit
```

## Struktur
```
app.py              login, sidebar filter, navigasi
assets/logo.png     logo (latar transparan): layar login, banner halaman, sidebar, ikon tab
pages/p01..p08      8 halaman (Beranda, Data Understanding, Preparation, EDA, Feature Eng., Klaster Optimal,
                    Clustering, Evaluasi)
core/               loader, preprocessing, features, eda, clustering, evaluation, pipeline,
                    security, constants, formatting, ui
tests/              unit test + smoke test (+ sample_data.py: data sintetis khusus pengujian)
```

## Keputusan metodologis
- Fitur: Total Jam Lembur dan Total Hari Lembur (hari lembur > 0) per karyawan, StandardScaler, `random_state=42`.
- k = 3 (nilai yang digunakan pada konfigurasi). Titik siku dihitung otomatis (Kneedle). Bila Elbow/Silhouette/DBI menunjuk k lain,
  aplikasi menampilkannya apa adanya sebagai catatan.
- Segmen diberi nama dari rata-rata total jam lembur: Normal < Sedang < Sangat Tinggi.
- Metode terbaik: Silhouette tertinggi dan DBI terendah; bila keduanya berselisih, Silhouette menjadi penentu dan perbedaan dijelaskan.
- Kebijakan mitra: lembur pada status cuti/sakit/izin/mangkir bukan anomali; lembur minimal 4 jam hanya ditandai. Semuanya dihitung.
- Filter sidebar hanya memengaruhi EDA; clustering memakai seluruh data.
=======
# PTPKU01
capstone project
>>>>>>> db90c58b4016983fa070969cefaa3a788eedf17a
