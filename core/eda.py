"""Ringkasan EDA - satu sumber angka untuk dashboard DAN laporan."""
from __future__ import annotations

import pandas as pd

from .constants import MONTH_NAMES_ID


def overall_kpis(df: pd.DataFrame) -> dict:
    n = int(df["NIK"].nunique())
    total = float(df["LEMBUR_JAM"].sum())
    return {
        "n_karyawan": n, "n_baris": int(len(df)), "total_jam": total,
        "avg_jam": total / n if n else 0.0,
        "tgl_awal": df["TANGGAL"].min() if len(df) else None,
        "tgl_akhir": df["TANGGAL"].max() if len(df) else None,
    }


def dept_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Per departemen: karyawan, total jam, rata-rata jam/karyawan, urut total menurun."""
    g = df.groupby("DEPARTEMEN").agg(
        N_KARYAWAN=("NIK", "nunique"), TOTAL_JAM=("LEMBUR_JAM", "sum"))
    g["RATA2_JAM"] = g["TOTAL_JAM"] / g["N_KARYAWAN"]
    return g.sort_values("TOTAL_JAM", ascending=False).reset_index()


def monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("BULAN_NO").agg(
        TOTAL_JAM=("LEMBUR_JAM", "sum"), N_KARYAWAN_LEMBUR=("NIK", lambda s: 0)
    ).reset_index()
    ot = df[df["LEMBUR_JAM"] > 0].groupby("BULAN_NO")["NIK"].nunique()
    g["N_KARYAWAN_LEMBUR"] = g["BULAN_NO"].map(ot).fillna(0).astype(int)
    g["BULAN"] = g["BULAN_NO"].map(MONTH_NAMES_ID)
    return g.sort_values("BULAN_NO").reset_index(drop=True)[
        ["BULAN_NO", "BULAN", "TOTAL_JAM", "N_KARYAWAN_LEMBUR"]]
