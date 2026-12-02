"""Feature Engineering: fitur per karyawan + standarisasi (UAT-1.4)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

FEATURE_COLS = ["TOTAL_JAM_LEMBUR", "TOTAL_HARI_LEMBUR"]
Z_COLS = ["Z_TOTAL_JAM_LEMBUR", "Z_TOTAL_HARI_LEMBUR"]


def _mode(s: pd.Series):
    s = s.dropna()
    return s.mode().iloc[0] if len(s) else "-"


def build_features(clean: pd.DataFrame) -> pd.DataFrame:
    """Per karyawan: Total Jam Lembur & Total Hari Lembur (jumlah hari dengan lembur > 0 jam)."""
    if clean.empty:
        raise ValueError("Data bersih kosong; tidak ada fitur yang dapat dibentuk.")
    g = clean.groupby("NIK", sort=True)
    feats = pd.DataFrame({
        "NAMA": g["NAMA"].agg(_mode),
        "DEPARTEMEN": g["DEPARTEMEN"].agg(_mode),
        "TOTAL_JAM_LEMBUR": g["LEMBUR_JAM"].sum().round(4),
        "TOTAL_HARI_LEMBUR": g["LEMBUR_JAM"].agg(lambda s: int((s > 0).sum())),
    }).reset_index()
    return feats


def scale_features(feats: pd.DataFrame):
    """StandardScaler -> (DataFrame z-score, matriks X, scaler)."""
    scaler = StandardScaler()
    X = scaler.fit_transform(feats[FEATURE_COLS].astype(float).to_numpy())
    scaled = feats[["NIK", "NAMA", "DEPARTEMEN"]].copy()
    scaled[Z_COLS[0]] = X[:, 0]
    scaled[Z_COLS[1]] = X[:, 1]
    return scaled, X, scaler


def descriptive_stats(df: pd.DataFrame, cols) -> pd.DataFrame:
    """Statistik deskriptif (std populasi, ddof=0, konsisten dengan StandardScaler)."""
    d = df[list(cols)].astype(float)
    out = pd.DataFrame({
        "Jumlah": d.count(), "Rata-rata": d.mean(), "Std (populasi)": d.std(ddof=0),
        "Min": d.min(), "Q1": d.quantile(.25), "Median": d.median(),
        "Q3": d.quantile(.75), "Maks": d.max(),
    })
    out.index.name = "Fitur"
    return out.reset_index()
