"""Data Preparation: parsing tanggal/jam, konversi lembur, pembersihan data.

Fungsi-fungsi kecil (``parse_date_value``, ``hhmm_to_decimal``, ``normalize_clock``,
``group_status``) bersifat murni sehingga mudah diuji.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .constants import (
    DEPARTMENTS, MONTH_NAMES_ID, NON_ATTEND_GROUPS, OVERTIME_LONG_HOURS,
    REQUIRED_COLUMNS, STATUS_UTAMA,
)

_MISSING_TOKENS = {"", "-", "--", "nan", "none", "nat", "null", "n/a", "na"}
_ISO = re.compile(r"^\s*(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})")
_DMY = re.compile(r"^\s*(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})")
_STRICT_DMY = re.compile(r"^\d{2}/\d{2}/\d{4}$")
_HHMM = re.compile(r"^(\d{1,3}):(\d{1,2})(?::(\d{1,2}))?$")
_DECIMAL = re.compile(r"^\d+(?:[.,]\d+)?$")


# --------------------------------------------------------------------------- #
# Parser nilai tunggal
# --------------------------------------------------------------------------- #
def is_missing(v) -> bool:
    """True bila nilai kosong (None, NaN, NaT, '', '-', 'nan', ...)."""
    if v is None:
        return True
    if isinstance(v, str):
        return v.strip().lower() in _MISSING_TOKENS
    try:
        return bool(pd.isna(v))
    except (TypeError, ValueError):
        return False


def parse_date_value(v):
    """Ubah berbagai format tanggal menjadi ``pd.Timestamp`` (tanpa jam) atau NaT.

    Mendukung: datetime/date, serial Excel, 'DD/MM/YYYY', 'DD-MM-YYYY',
    'DD.MM.YYYY', 'YYYY-MM-DD' (dengan/tanpa jam).
    """
    if is_missing(v):
        return pd.NaT
    if isinstance(v, (pd.Timestamp, dt.datetime)):
        return pd.Timestamp(v).normalize()
    if isinstance(v, dt.date):
        return pd.Timestamp(v)
    if isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool):
        if 20000 <= float(v) <= 80000:  # serial Excel
            return (pd.Timestamp("1899-12-30") + pd.to_timedelta(float(v), "D")).normalize()
        return pd.NaT
    s = str(v).strip()
    try:
        m = _ISO.match(s)
        if m:
            y, mo, d = (int(g) for g in m.groups())
            return pd.Timestamp(year=y, month=mo, day=d)
        m = _DMY.match(s)
        if m:
            d, mo, y = (int(g) for g in m.groups())
            return pd.Timestamp(year=y, month=mo, day=d)
    except (ValueError, OverflowError):
        return pd.NaT
    return pd.NaT


def is_strict_dmy(v) -> bool:
    """True bila nilai sudah berupa teks 'DD/MM/YYYY' yang persis."""
    return isinstance(v, str) and bool(_STRICT_DMY.match(v.strip()))


def hhmm_to_decimal(v, missing: float = 0.0) -> float:
    """Konversi durasi lembur 'jam:menit' ke jam desimal (01:30 -> 1.5).

    - Nilai kosong -> ``missing`` (default 0.0).
    - Angka (int/float) dianggap sudah desimal jam; '1,5' atau '1.5' juga desimal.
    - ``datetime.time`` / ``timedelta`` / ``datetime`` (Excel) didukung.
    - Tidak valid (teks acak, negatif, > 24 jam) -> ``nan``.
    """
    if is_missing(v):
        return missing
    res = np.nan
    if isinstance(v, dt.timedelta):  # termasuk pd.Timedelta
        res = v.total_seconds() / 3600.0
    elif isinstance(v, dt.datetime):
        res = v.hour + v.minute / 60.0 + v.second / 3600.0
    elif isinstance(v, dt.time):
        res = v.hour + v.minute / 60.0 + v.second / 3600.0
    elif isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool):
        res = float(v)
    else:
        s = str(v).strip()
        m = _HHMM.match(s)
        if m:
            h, mi = int(m.group(1)), int(m.group(2))
            sec = int(m.group(3)) if m.group(3) else 0
            if mi < 60 and sec < 60:
                res = h + mi / 60.0 + sec / 3600.0
        elif _DECIMAL.match(s):
            res = float(s.replace(",", "."))
    if res is None or np.isnan(res) or res < 0 or res > 24:
        return np.nan
    return float(res)


def normalize_clock(v):
    """Normalisasi jam masuk/keluar ke teks 'HH:MM'; kosong/tidak valid -> None."""
    if is_missing(v):
        return None
    if isinstance(v, dt.datetime):
        return v.strftime("%H:%M")
    if isinstance(v, dt.time):
        return v.strftime("%H:%M")
    if isinstance(v, dt.timedelta):
        mins = int(round(v.total_seconds() / 60))
        return f"{(mins // 60) % 24:02d}:{mins % 60:02d}"
    if isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool):
        f = float(v)
        if 0 <= f < 1:  # pecahan hari Excel
            mins = int(round(f * 24 * 60))
            return f"{(mins // 60) % 24:02d}:{mins % 60:02d}"
        return None
    m = _HHMM.match(str(v).strip().replace(".", ":"))
    if m:
        h, mi = int(m.group(1)), int(m.group(2))
        if h < 24 and mi < 60:
            return f"{h:02d}:{mi:02d}"
    return None


def group_status(v) -> str:
    """Kelompokkan STATUS KEHADIRAN ke Hadir/Cuti/Sakit/Izin/Mangkir.

    Status lain TIDAK dilebur ke kategori umum: nama aslinya dipertahankan
    (dirapikan huruf kapitalnya). Nilai kosong -> 'Tidak Terisi'.
    """
    if is_missing(v):
        return "Tidak Terisi"
    s = " ".join(str(v).upper().split())
    codes = {"H": "Hadir", "C": "Cuti", "S": "Sakit", "I": "Izin", "A": "Mangkir"}
    if s in codes:
        return codes[s]
    if "MANGKIR" in s or "ALPA" in s or "ALPHA" in s or "ABSEN" in s \
            or "TANPA KETERANGAN" in s or ("TIDAK" in s and "HADIR" in s):
        return "Mangkir"
    if "CUTI" in s:
        return "Cuti"
    if "SAKIT" in s:
        return "Sakit"
    if "IZIN" in s or "IJIN" in s:
        return "Izin"
    if "HADIR" in s or "MASUK" in s or "PRESENT" in s:
        return "Hadir"
    return s.title()


def _clean_text(v):
    if is_missing(v):
        return None
    if isinstance(v, (float, np.floating)) and float(v).is_integer():
        return str(int(v))
    return " ".join(str(v).split())


# --------------------------------------------------------------------------- #
# Pipeline pembersihan
# --------------------------------------------------------------------------- #
@dataclass
class CleaningResult:
    """Hasil pembersihan: data bersih + laporan + baris duplikat yang dibuang."""
    clean: pd.DataFrame
    report: dict
    duplicates: pd.DataFrame
    warnings: list = field(default_factory=list)


CLEAN_COLUMNS = [
    "NIK", "NAMA", "DEPARTEMEN", "TANGGAL", "STATUS KEHADIRAN", "KELOMPOK STATUS",
    "JAM MASUK", "JAM KELUAR", "LEMBUR (ASLI)", "LEMBUR_JAM",
    "FLAG_LEMBUR_4JAM", "FLAG_LEMBUR_TIDAK_MASUK", "BULAN", "BULAN_NO",
]


def clean_data(raw: pd.DataFrame) -> CleaningResult:
    """Bersihkan data mentah (8 kolom wajib) sesuai UAT-1.2.

    Langkah: rapikan teks -> parse tanggal -> buang duplikat NIK+TANGGAL ->
    deteksi missing jam -> konversi LEMBUR ke desimal -> kelompokkan status ->
    tandai lembur >= 4 jam dan lembur pada hari tidak masuk (kebijakan mitra).
    """
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing_cols:
        raise ValueError("Kolom wajib tidak ditemukan: " + ", ".join(missing_cols))

    df = raw[REQUIRED_COLUMNS].copy().astype(object)
    rep: dict = {"rows_before": int(len(df)), "cols_before": int(df.shape[1])}
    warnings: list[str] = []

    rep["missing_before"] = {
        c: int(df[c].map(is_missing).sum()) for c in ("JAM MASUK", "JAM KELUAR")
    }

    for c in ("NIK", "NAMA", "DEPARTEMEN", "STATUS KEHADIRAN"):
        df[c] = df[c].map(_clean_text)

    no_nik = df["NIK"].isna()
    rep["rows_no_nik"] = int(no_nik.sum())
    df = df[~no_nik].copy()

    # Tanggal -> DD/MM/YYYY (disimpan sebagai datetime, ditampilkan DD/MM/YYYY)
    rep["dates_reformatted"] = int((~df["TANGGAL"].map(is_strict_dmy)).sum())
    parsed = pd.to_datetime(df["TANGGAL"].map(parse_date_value))
    bad_date = parsed.isna()
    rep["rows_invalid_date"] = int(bad_date.sum())
    df["TANGGAL"] = parsed
    df = df[~bad_date].copy()
    if rep["rows_invalid_date"]:
        warnings.append(f"{rep['rows_invalid_date']} baris dibuang karena tanggal tidak valid.")

    # Duplikat NIK + TANGGAL
    dup_mask = df.duplicated(subset=["NIK", "TANGGAL"], keep="first")
    duplicates = df[dup_mask].copy()
    rep["duplicates_removed"] = int(dup_mask.sum())
    df = df[~dup_mask].copy()

    # Departemen: samakan penulisan dengan 9 unit resmi (tidak peka huruf besar/kecil)
    canon = {d.lower(): d for d in DEPARTMENTS}
    df["DEPARTEMEN"] = df["DEPARTEMEN"].map(
        lambda v: canon.get(v.lower(), v) if isinstance(v, str) else v)
    unknown = sorted({d for d in df["DEPARTEMEN"].dropna().unique() if d not in DEPARTMENTS})
    rep["unknown_departments"] = unknown
    n_dept_missing = int(df["DEPARTEMEN"].isna().sum())
    if n_dept_missing:
        df["DEPARTEMEN"] = df["DEPARTEMEN"].fillna("Tidak Diketahui")
        warnings.append(f"{n_dept_missing} baris tanpa departemen diberi label 'Tidak Diketahui'.")
    if unknown:
        warnings.append("Departemen di luar 9 unit resmi: " + ", ".join(unknown) + ".")
    df["NAMA"] = df["NAMA"].fillna("(tanpa nama)")

    # Jam masuk / keluar
    raw_in, raw_out = df["JAM MASUK"], df["JAM KELUAR"]
    df["JAM MASUK"] = raw_in.map(normalize_clock)
    df["JAM KELUAR"] = raw_out.map(normalize_clock)
    rep["clock_invalid"] = int(
        ((~raw_in.map(is_missing)) & df["JAM MASUK"].isna()).sum()
        + ((~raw_out.map(is_missing)) & df["JAM KELUAR"].isna()).sum())
    rep["missing_after_dedup"] = {
        "JAM MASUK": int(df["JAM MASUK"].isna().sum()),
        "JAM KELUAR": int(df["JAM KELUAR"].isna().sum()),
    }

    # LEMBUR -> desimal
    raw_ot = df["LEMBUR"]
    rep["lembur_blank"] = int(raw_ot.map(is_missing).sum())
    rep["lembur_hhmm"] = int(raw_ot.map(lambda v: isinstance(v, str) and ":" in v).sum())
    ot = raw_ot.map(hhmm_to_decimal).astype(float)
    rep["lembur_invalid"] = int(ot.isna().sum())
    if rep["lembur_invalid"]:
        warnings.append(f"{rep['lembur_invalid']} nilai LEMBUR tidak valid dianggap 0 jam.")
    df["LEMBUR (ASLI)"] = raw_ot.map(lambda v: None if is_missing(v) else str(v))
    df["LEMBUR_JAM"] = ot.fillna(0.0).round(4)
    df = df.drop(columns=["LEMBUR"])

    # Kelompok status + penanda (semua tetap dihitung)
    df["KELOMPOK STATUS"] = df["STATUS KEHADIRAN"].map(group_status)
    df["FLAG_LEMBUR_4JAM"] = df["LEMBUR_JAM"] >= OVERTIME_LONG_HOURS
    df["FLAG_LEMBUR_TIDAK_MASUK"] = (df["LEMBUR_JAM"] > 0) & df["KELOMPOK STATUS"].isin(NON_ATTEND_GROUPS)

    # Missing jam pada hari hadir (relevan untuk dicek)
    hadir = df["KELOMPOK STATUS"] == "Hadir"
    rep["missing_hadir"] = {
        "JAM MASUK": int((hadir & df["JAM MASUK"].isna()).sum()),
        "JAM KELUAR": int((hadir & df["JAM KELUAR"].isna()).sum()),
    }

    df["BULAN_NO"] = df["TANGGAL"].dt.month.astype(int)
    df["BULAN"] = df["BULAN_NO"].map(MONTH_NAMES_ID)

    df = df[CLEAN_COLUMNS].sort_values(["NIK", "TANGGAL"]).reset_index(drop=True)

    rep["rows_after"] = int(len(df))
    rep["cols_after"] = int(df.shape[1])
    rep["employees"] = int(df["NIK"].nunique())
    vc = df["KELOMPOK STATUS"].value_counts()
    ordered = [g for g in STATUS_UTAMA if g in vc.index] + [g for g in vc.index if g not in STATUS_UTAMA]
    rep["status_counts"] = {g: int(vc[g]) for g in ordered}
    rep["status_raw_map"] = (df.groupby(["KELOMPOK STATUS", "STATUS KEHADIRAN"], dropna=False).size()
                             .reset_index(name="JUMLAH").astype({"KELOMPOK STATUS": str, "STATUS KEHADIRAN": str})
                             .to_dict("records"))
    rep["n_lembur_4jam"] = int(df["FLAG_LEMBUR_4JAM"].sum())
    rep["n_lembur_tidak_masuk"] = int(df["FLAG_LEMBUR_TIDAK_MASUK"].sum())
    return CleaningResult(clean=df, report=rep, duplicates=duplicates, warnings=warnings)


def display_table(clean: pd.DataFrame) -> pd.DataFrame:
    """Tabel data bersih untuk ditampilkan/diunduh (TANGGAL = DD/MM/YYYY)."""
    out = clean.copy()
    out["TANGGAL"] = out["TANGGAL"].dt.strftime("%d/%m/%Y")
    out["FLAG_LEMBUR_4JAM"] = out["FLAG_LEMBUR_4JAM"].map({True: "Ya", False: "Tidak"})
    out["FLAG_LEMBUR_TIDAK_MASUK"] = out["FLAG_LEMBUR_TIDAK_MASUK"].map({True: "Ya", False: "Tidak"})
    return out.drop(columns=["BULAN_NO"]).rename(columns={
        "LEMBUR_JAM": "LEMBUR (JAM DESIMAL)",
        "FLAG_LEMBUR_4JAM": "LEMBUR >= 4 JAM",
        "FLAG_LEMBUR_TIDAK_MASUK": "LEMBUR PADA HARI TIDAK MASUK",
    })
