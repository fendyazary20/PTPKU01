"""Pemuatan & validasi berkas unggahan (.xlsx/.csv)."""
from __future__ import annotations

import io
import os

import pandas as pd

from .constants import REQUIRED_COLUMNS
from .preprocessing import hhmm_to_decimal, is_missing, parse_date_value

_ALIASES = {
    "NAMA KARYAWAN": "NAMA", "DEPARTMEN": "DEPARTEMEN", "DEPARTEMEN/UNIT": "DEPARTEMEN",
    "UNIT": "DEPARTEMEN", "TGL": "TANGGAL", "STATUS": "STATUS KEHADIRAN",
    "KEHADIRAN": "STATUS KEHADIRAN", "JAM DATANG": "JAM MASUK", "JAM PULANG": "JAM KELUAR",
    "OVERTIME": "LEMBUR", "JAM LEMBUR": "LEMBUR",
}


class DataValidationError(ValueError):
    """Kesalahan validasi data dengan pesan ramah pengguna (Bahasa Indonesia)."""


def normalize_header(name) -> str:
    h = " ".join(str(name).replace("_", " ").strip().upper().split())
    return _ALIASES.get(h, h)


def validate_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Validasi 8 kolom wajib & format dasar; kembalikan DataFrame berurutan baku."""
    if df is None or df.shape[1] == 0:
        raise DataValidationError("Berkas kosong atau tidak memiliki kolom.")
    df = df.copy()
    df.columns = [normalize_header(c) for c in df.columns]
    if df.columns.duplicated().any():
        dups = sorted(set(df.columns[df.columns.duplicated()]))
        raise DataValidationError("Terdapat kolom ganda: " + ", ".join(dups) + ".")
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise DataValidationError(
            "Kolom wajib tidak ditemukan: " + ", ".join(missing)
            + ". Kolom yang terbaca: " + ", ".join(map(str, df.columns))
            + ". Pastikan 8 kolom: " + ", ".join(REQUIRED_COLUMNS) + ".")
    df = df[REQUIRED_COLUMNS].dropna(how="all").reset_index(drop=True).astype(object)
    if df.empty:
        raise DataValidationError("Berkas tidak berisi baris data.")

    def _bad_ratio(series, parser, is_bad):
        vals = [v for v in series if not is_missing(v)]
        if not vals:
            return 1.0, None
        bad = [v for v in vals if is_bad(parser(v))]
        return len(bad) / len(vals), (bad[0] if bad else None)

    r, ex = _bad_ratio(df["TANGGAL"], parse_date_value, pd.isna)
    if r > 0.5:
        raise DataValidationError(
            f"Kolom TANGGAL tidak dapat dibaca sebagai tanggal (contoh nilai: {ex!r}). "
            "Gunakan format DD/MM/YYYY atau YYYY-MM-DD.")
    r, ex = _bad_ratio(df["LEMBUR"], hhmm_to_decimal, lambda x: x != x)
    if r > 0.5:
        raise DataValidationError(
            f"Kolom LEMBUR salah format (contoh nilai: {ex!r}). "
            "Gunakan format jam:menit (mis. 01:30) atau angka desimal.")
    if df["NIK"].map(is_missing).all():
        raise DataValidationError("Kolom NIK kosong seluruhnya.")
    return df


def read_upload(file_obj, filename: str) -> pd.DataFrame:
    """Baca berkas unggahan .xlsx/.csv lalu validasi. Melempar DataValidationError."""
    ext = os.path.splitext(filename or "")[1].lower()
    try:
        data = file_obj.read() if hasattr(file_obj, "read") else bytes(file_obj)
    except Exception as exc:  # noqa: BLE001
        raise DataValidationError(f"Berkas tidak dapat dibaca: {exc}") from exc
    if not data:
        raise DataValidationError("Berkas kosong.")
    try:
        if ext in (".xlsx", ".xlsm"):
            df = pd.read_excel(io.BytesIO(data), dtype=object, engine="openpyxl")
        elif ext == ".csv":
            text = None
            for enc in ("utf-8-sig", "latin-1"):
                try:
                    text = data.decode(enc)
                    break
                except UnicodeDecodeError:
                    continue
            df = pd.read_csv(io.StringIO(text), dtype=str, sep=None, engine="python",
                             keep_default_na=False)
        else:
            raise DataValidationError("Format berkas tidak didukung. Gunakan .xlsx atau .csv.")
    except DataValidationError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise DataValidationError(
            f"Berkas {ext or ''} tidak dapat dibaca ({type(exc).__name__}). "
            "Pastikan berkas tidak rusak dan tidak diproteksi sandi.") from exc
    return validate_dataframe(df)


def df_to_xlsx_bytes(df: pd.DataFrame, sheet_name: str = "Data") -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        df.to_excel(xw, index=False, sheet_name=sheet_name[:31])
    return buf.getvalue()


def df_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")
