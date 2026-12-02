"""Konstanta bersama untuk seluruh aplikasi (satu sumber kebenaran)."""
from __future__ import annotations

APP_TITLE = "Analisis Absensi & Lembur Karyawan"
APP_SUBTITLE = "PT Perkebunan Kaltim Utama 1 - K-Means & Hierarchical Clustering"

REQUIRED_COLUMNS = [
    "NIK", "NAMA", "DEPARTEMEN", "TANGGAL",
    "STATUS KEHADIRAN", "JAM MASUK", "JAM KELUAR", "LEMBUR",
]

DEPARTMENTS = [
    "Afdeling I", "Afdeling II", "Afdeling III", "Pengolahan/Proses",
    "Maintenance & Electrical", "Laboratorium & QC", "Kantor Mill",
    "Kantor", "HR-CR-Security",
]

MONTH_NAMES_ID = {
    1: "Januari", 2: "Februari", 3: "Maret", 4: "April", 5: "Mei", 6: "Juni",
    7: "Juli", 8: "Agustus", 9: "September", 10: "Oktober", 11: "November",
    12: "Desember",
}
FOCUS_MONTHS = [6, 7, 8]
DATA_YEAR = 2026

OVERTIME_LONG_HOURS = 4.0
STATUS_UTAMA = ("Hadir", "Cuti", "Sakit", "Izin", "Mangkir")  # status lain ditampilkan apa adanya
# Kebijakan mitra: lembur pada status berikut TIDAK dianggap anomali.
NON_ATTEND_GROUPS = ("Cuti", "Sakit", "Izin", "Mangkir")

SEGMENT_ORDER = ["Lembur Normal", "Lembur Sedang", "Lembur Sangat Tinggi"]
SEGMENT_COLORS = {
    "Lembur Normal": "#43A047",
    "Lembur Sedang": "#F9A825",
    "Lembur Sangat Tinggi": "#C62828",
}

METHOD_KM = "K-Means"
METHOD_HC = "Hierarchical (Ward)"
METHODS = [METHOD_KM, METHOD_HC]

RANDOM_STATE = 42
CHOSEN_K = 3
K_RANGE = (2, 10)
MIN_EMPLOYEES = 12  # minimal karyawan agar uji k = 2..10 bermakna

# Tema merah (diambil dari logo: #DC242B)
ACCENT_DARK = "#8E1B1F"
ACCENT = "#DC242B"
ACCENT_MID = "#E8777B"
ACCENT_LIGHT = "#FDECEC"
ACCENT_SOFT = "#FFF5F5"
ACCENT_BORDER = "#F4B6B8"
INK = "#212121"

POLICY_NOTE = (
    "Sesuai kebijakan mitra, lembur yang tercatat pada hari dengan status "
    "cuti, sakit, izin, atau mangkir TIDAK dianggap anomali. Data tersebut "
    "tetap dihitung dalam total jam lembur dan total hari lembur. Lembur "
    "dengan durasi minimal 4 jam per hari juga tetap dihitung dan hanya "
    "ditandai."
)

GLOSSARY = {
    "WCSS": "Within-Cluster Sum of Squares (inertia): jumlah kuadrat jarak "
            "titik ke pusat klasternya. Makin kecil makin rapat, tetapi selalu "
            "turun saat k bertambah.",
    "Elbow": "Metode siku: titik pada grafik WCSS ketika penurunan mulai "
             "melandai. Menunjukkan jumlah klaster yang efisien.",
    "Kneedle": "Algoritma otomatis untuk mencari titik siku pada kurva "
               "(di sini: jarak terjauh kurva ternormalisasi dari diagonal).",
    "Silhouette": "Silhouette Score (-1 s.d. 1): seberapa mirip sebuah titik "
                  "dengan klasternya dibanding klaster lain. LEBIH TINGGI "
                  "lebih baik.",
    "DBI": "Davies-Bouldin Index: rata-rata rasio sebaran dalam klaster "
           "terhadap jarak antar klaster. LEBIH RENDAH lebih baik.",
    "StandardScaler": "Standarisasi z-score: (nilai - rata-rata) / simpangan "
                      "baku, agar fitur berskala berbeda setara bobotnya.",
    "K-Means": "Mengelompokkan data ke k klaster dengan meminimalkan jarak "
               "ke pusat klaster (centroid).",
    "Ward": "Linkage hierarkis yang menggabungkan dua klaster yang "
            "menambah variansi dalam-klaster paling kecil.",
    "Dendrogram": "Pohon penggabungan klaster hierarkis. Garis putus-putus "
                  "menandai pemotongan pada 3 klaster.",
}
