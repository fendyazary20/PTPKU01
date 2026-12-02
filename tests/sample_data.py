"""Fixture TES: generator dataset sintetis realistis (+-150 karyawan, 4 Juni - 29 Agustus 2026)."""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from core.constants import DEPARTMENTS, REQUIRED_COLUMNS

_FIRST = ["Budi", "Agus", "Slamet", "Joko", "Andi", "Rudi", "Hendra", "Eko", "Dedi", "Yusuf",
          "Ahmad", "Rizki", "Fajar", "Bambang", "Wahyu", "Dwi", "Hasan", "Ilham", "Syahrul",
          "Arif", "Rahmat", "Supriadi", "Marwan", "Darwis", "Johan", "Anwar", "Sulaiman",
          "Siti", "Rina", "Dewi", "Yanti", "Lestari", "Ani", "Nurhayati", "Fitri", "Ratna", "Sri", "Wati"]
_LAST = ["Santoso", "Wijaya", "Saputra", "Hidayat", "Pratama", "Nugroho", "Setiawan", "Kurniawan",
         "Siregar", "Hasibuan", "Lubis", "Simanjuntak", "Sitompul", "Ginting", "Tarigan",
         "Daeng", "Mappiase", "Lasoni", "Yunus", "Rahman", "Ramadhan", "Susanto", "Purnomo",
         "Utomo", "Wibowo", "Hakim", "Maulana", "Firmansyah", "Putra", "Sari", "Amir", "Basri"]

# Komposisi karyawan per unit (urutan = DEPARTMENTS) dan peluang kelompok beban lembur
_SIZE_W = [22, 22, 20, 26, 16, 12, 10, 14, 8]
_GROUP_P = [
    [0.50, 0.35, 0.15], [0.50, 0.35, 0.15], [0.50, 0.35, 0.15],
    [0.25, 0.40, 0.35], [0.30, 0.40, 0.30], [0.50, 0.35, 0.15],
    [0.60, 0.30, 0.10], [0.75, 0.22, 0.03], [0.50, 0.30, 0.20],
]
_MONTH_F = {6: 1.0, 7: 1.15, 8: 0.95}


def _hhmm(hours: float) -> str:
    m = int(round(hours * 60))
    return f"{m // 60:02d}:{m % 60:02d}"


def generate_sample_data(seed: int = 42, n_employees: int = 150,
                         start: dt.date = dt.date(2026, 6, 4),
                         end: dt.date = dt.date(2026, 8, 29)) -> pd.DataFrame:
    """Buat data mentah sintetis berisi 8 kolom wajib.

    Sengaja memuat ketidakrapian kecil agar tahap Data Preparation terlihat:
    duplikat NIK+TANGGAL, jam kosong pada hari hadir, sebagian tanggal berformat
    YYYY-MM-DD, serta lembur pada hari cuti/sakit/izin/mangkir (kebijakan mitra).
    """
    rng = np.random.default_rng(seed)
    w = np.array(_SIZE_W, float)
    sizes = np.floor(w / w.sum() * n_employees).astype(int)
    for i in np.argsort(-(w / w.sum() * n_employees - sizes))[: n_employees - sizes.sum()]:
        sizes[i] += 1

    names: set[str] = set()
    emps = []
    idx = 0
    for d_i, size in enumerate(sizes):
        for _ in range(size):
            idx += 1
            while True:
                nm = f"{rng.choice(_FIRST)} {rng.choice(_LAST)}"
                if nm not in names:
                    names.add(nm)
                    break
            g = int(rng.choice(3, p=_GROUP_P[d_i]))
            p_ot = [rng.uniform(0.03, 0.12), rng.uniform(0.20, 0.40), rng.uniform(0.55, 0.85)][g]
            emps.append(dict(nik=f"2025{idx:05d}", nama=nm, dept=DEPARTMENTS[d_i], g=g, p=p_ot,
                             start_min=int(390 + (60 if DEPARTMENTS[d_i] in ("Kantor", "Kantor Mill") else 0))))
    opts = {0: ([1, 1.5, 2], [.4, .3, .3]),
            1: ([1.5, 2, 2.5, 3], [.25, .35, .25, .15]),
            2: ([2, 3, 3.5, 4, 4.5, 5], [.15, .25, .2, .2, .12, .08])}

    days = [d for d in pd.date_range(start, end).date if d.weekday() != 6 and d != dt.date(2026, 8, 17)]
    stat_names = ["Hadir", "Cuti", "Sakit", "Izin", "Mangkir"]
    stat_p = [0.92, 0.03, 0.025, 0.015, 0.01]
    rows = []
    for e in emps:
        for d in days:
            st_ = rng.choice(stat_names, p=stat_p)
            ot = 0.0
            masuk = keluar = ""
            if st_ == "Hadir":
                if rng.random() < min(0.95, e["p"] * _MONTH_F[d.month]):
                    vals, pr = opts[e["g"]]
                    ot = float(rng.choice(vals, p=pr))
                m0 = e["start_min"] + int(rng.integers(0, 46))
                m1 = m0 + 480 + int(ot * 60) + int(rng.integers(-5, 11))
                masuk, keluar = f"{m0 // 60:02d}:{m0 % 60:02d}", f"{m1 // 60:02d}:{m1 % 60:02d}"
                if rng.random() < 0.008:
                    if rng.random() < 0.5:
                        masuk = ""
                    else:
                        keluar = ""
                if rng.random() < 0.02:
                    st_ = "HADIR"
            elif rng.random() < 0.03:
                ot = float(rng.choice([1.0, 1.5, 2.0]))
            tgl = d.isoformat() if rng.random() < 0.01 else d.strftime("%d/%m/%Y")
            rows.append([e["nik"], e["nama"], e["dept"], tgl, str(st_), masuk, keluar, _hhmm(ot)])

    df = pd.DataFrame(rows, columns=REQUIRED_COLUMNS)
    dup = df.sample(frac=0.012, random_state=seed)
    df = pd.concat([df, dup]).sort_index(kind="stable").reset_index(drop=True)
    return df.astype(object)
