"""K-Means, Hierarchical (Ward), uji k optimal, pelabelan segmen, data dendrogram."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import dendrogram, linkage
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.metrics import davies_bouldin_score, silhouette_score

from .constants import RANDOM_STATE, SEGMENT_ORDER, METHOD_KM, METHOD_HC


def seg_col(method: str) -> str:
    return "SEGMEN_KMEANS" if method == METHOD_KM else "SEGMEN_HIERARCHICAL"


def cluster_col(method: str) -> str:
    return "KLASTER_KMEANS" if method == METHOD_KM else "KLASTER_HIERARCHICAL"


def evaluate_k(X, k_min: int = 2, k_max: int = 10, random_state: int = RANDOM_STATE) -> pd.DataFrame:
    """Uji k = k_min..k_max: WCSS (inertia), Silhouette, Davies-Bouldin."""
    n = len(X)
    k_max = min(k_max, n - 1)
    rows = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for k in range(k_min, k_max + 1):
            km = KMeans(n_clusters=k, n_init=10, random_state=random_state).fit(X)
            lab = km.labels_
            if len(set(lab)) >= 2:
                sil, dbi = float(silhouette_score(X, lab)), float(davies_bouldin_score(X, lab))
            else:
                sil, dbi = np.nan, np.nan
            rows.append({"K": k, "WCSS": float(km.inertia_), "Silhouette": sil, "DBI": dbi})
    return pd.DataFrame(rows)


def find_elbow_kneedle(ks, wcss):
    """Titik siku (gaya Kneedle) untuk kurva menurun-cembung; None bila tak ada siku."""
    x, y = np.asarray(ks, float), np.asarray(wcss, float)
    if len(x) < 3 or np.ptp(y) == 0 or np.ptp(x) == 0:
        return None
    xn = (x - x.min()) / np.ptp(x)
    yn = (y - y.min()) / np.ptp(y)
    diff = (1 - yn) - xn
    i = int(np.argmax(diff))
    return int(x[i]) if diff[i] > 1e-9 else None


def fit_kmeans(X, k: int = 3, random_state: int = RANDOM_STATE):
    km = KMeans(n_clusters=k, n_init=10, random_state=random_state).fit(X)
    return km.labels_.copy(), km


def fit_hierarchical(X, k: int = 3) -> np.ndarray:
    return AgglomerativeClustering(n_clusters=k, linkage="ward").fit(X).labels_.copy()


def linkage_matrix(X) -> np.ndarray:
    return linkage(np.asarray(X, float), method="ward")


def label_segments(total_hours, labels, names=SEGMENT_ORDER) -> pd.Series:
    """Beri nama segmen berdasar rata-rata total jam lembur (rendah -> tinggi)."""
    s = pd.Series(np.asarray(total_hours, float))
    means = s.groupby(np.asarray(labels)).mean().sort_values(kind="stable")
    ids = list(means.index)
    mapping = {cid: (names[i] if len(ids) == len(names) else f"Segmen {i + 1}")
               for i, cid in enumerate(ids)}
    return pd.Series([mapping[c] for c in labels], name="SEGMEN")


def segment_profile(df: pd.DataFrame, segcol: str) -> pd.DataFrame:
    """Jumlah, komposisi (%) dan profil rata-rata tiap segmen."""
    g = df.groupby(segcol)
    out = pd.DataFrame({
        "JUMLAH_KARYAWAN": g.size(),
        "RATA2_TOTAL_JAM": g["TOTAL_JAM_LEMBUR"].mean(),
        "RATA2_HARI_LEMBUR": g["TOTAL_HARI_LEMBUR"].mean(),
        "MIN_TOTAL_JAM": g["TOTAL_JAM_LEMBUR"].min(),
        "MAKS_TOTAL_JAM": g["TOTAL_JAM_LEMBUR"].max(),
        "SUM_JAM": g["TOTAL_JAM_LEMBUR"].sum(),
        "SUM_HARI": g["TOTAL_HARI_LEMBUR"].sum(),
    })
    out["PERSEN"] = out["JUMLAH_KARYAWAN"] / out["JUMLAH_KARYAWAN"].sum() * 100
    out["RATA2_JAM_PER_HARI_LEMBUR"] = np.where(out["SUM_HARI"] > 0, out["SUM_JAM"] / out["SUM_HARI"].replace(0, np.nan), 0.0)
    order = [s for s in SEGMENT_ORDER if s in out.index] + [s for s in out.index if s not in SEGMENT_ORDER]
    out = out.loc[order].drop(columns=["SUM_JAM", "SUM_HARI"]).reset_index().rename(columns={segcol: "SEGMEN"})
    return out


def dendrogram_data(Z, labels=None, k: int = 3, truncate_p: int = 30) -> dict:
    """Data garis dendrogram (dipotong di level k klaster; truncate bila banyak daun)."""
    n = Z.shape[0] + 1
    p = min(truncate_p, n)
    truncated = n > p
    d = dendrogram(Z, truncate_mode="lastp" if truncated else None, p=p, no_plot=True)
    thr = None
    if n >= k + 1 and k >= 2:
        thr = float((Z[n - k - 1, 2] + Z[n - k, 2]) / 2) if k < n else None
    ivl = list(d["ivl"])
    # Gunakan nomor urut cabang agar label NIK/angka identitas tidak tampil
    # pada sumbu dendrogram. Saat dipangkas, label scipy tetap menunjukkan
    # jumlah karyawan yang tergabung dalam tiap cabang.
    if not truncated:
        ivl = ["" for _ in ivl]
    return {"icoord": d["icoord"], "dcoord": d["dcoord"], "ivl": ivl,
            "threshold": thr, "truncated": truncated, "n": n}
