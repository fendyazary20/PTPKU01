"""Evaluasi & perbandingan model; kesimpulan teks otomatis."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import davies_bouldin_score, silhouette_score

from .constants import SEGMENT_ORDER
from .formatting import fmt_num


def compare_models(X, seg_by_method: dict, labels_by_method: dict) -> pd.DataFrame:
    """Tabel Silhouette (naik=baik), DBI (turun=baik), ukuran klaster per metode."""
    rows = []
    for method, labels in labels_by_method.items():
        labels = np.asarray(labels)
        ok = 2 <= len(set(labels)) < len(labels)
        sil = float(silhouette_score(X, labels)) if ok else np.nan
        dbi = float(davies_bouldin_score(X, labels)) if ok else np.nan
        segs = pd.Series(seg_by_method[method]).value_counts()
        parts = [f"{s}: {int(segs.get(s, 0))}" for s in SEGMENT_ORDER if s in segs.index]
        rows.append({"Metode": method, "Silhouette Score": sil, "Davies-Bouldin Index": dbi,
                     "Jumlah Klaster": len(set(labels)), "Ukuran Klaster": " | ".join(parts)})
    return pd.DataFrame(rows)


def pick_best_method(cmp_df: pd.DataFrame):
    """Pilih metode terbaik (Silhouette tertinggi & DBI terendah) + alasan teks."""
    d = cmp_df.set_index("Metode")
    sil, dbi = d["Silhouette Score"], d["Davies-Bouldin Index"]
    s_best, d_best = sil.idxmax(), dbi.idxmin()
    other = [m for m in d.index if m != s_best]
    o = other[0] if other else s_best

    def sv(m): return fmt_num(sil[m], 4)
    def dv(m): return fmt_num(dbi[m], 4)

    if abs(sil.max() - sil.min()) < 1e-9 and abs(dbi.max() - dbi.min()) < 1e-9:
        best = d.index[0]
        reason = (f"Kedua metode menghasilkan skor yang setara (Silhouette {sv(best)}, DBI {dv(best)}); "
                  f"{best} dipilih sebagai default karena lebih sederhana.")
    elif s_best == d_best:
        best = s_best
        reason = (f"{best} unggul pada kedua metrik: Silhouette {sv(best)} vs {sv(o)} (lebih tinggi lebih baik) "
                  f"dan DBI {dv(best)} vs {dv(o)} (lebih rendah lebih baik). Artinya kelompok yang "
                  "dihasilkan paling solid dan terpisah tegas.")
    else:
        best = s_best
        reason = (f"{best} dipilih berdasarkan Silhouette tertinggi ({sv(best)} vs {sv(o)}), sebagai ukuran "
                  f"utama kekompakan dan keterpisahan klaster. Catatan: DBI terbaik justru pada {d_best} "
                  f"({dv(d_best)}), sehingga selisih kedua metode perlu dibaca secara hati-hati.")
    return best, reason


def k_recommendation(kdf: pd.DataFrame, elbow_k, chosen_k: int = 3) -> dict:
    """Kesimpulan otomatis pemilihan k (jujur terhadap metrik lain)."""
    notes = []
    k_sil = int(kdf.loc[kdf["Silhouette"].idxmax(), "K"])
    k_dbi = int(kdf.loc[kdf["DBI"].idxmin(), "K"])
    row = kdf[kdf["K"] == chosen_k]
    sil_c = float(row["Silhouette"].iloc[0]) if len(row) else np.nan
    dbi_c = float(row["DBI"].iloc[0]) if len(row) else np.nan
    if elbow_k == chosen_k:
        summary = (f"Titik siku otomatis (Kneedle) berada pada k = {elbow_k}. Clustering dijalankan dengan "
                   f"k = {chosen_k} sesuai nilai yang ditetapkan pada konfigurasi.")
    elif elbow_k is None:
        summary = (f"Titik siku tidak terdeteksi jelas pada kurva WCSS. Clustering dijalankan dengan "
                   f"k = {chosen_k} sesuai nilai yang ditetapkan pada konfigurasi.")
    else:
        summary = (f"Titik siku otomatis (Kneedle) berada pada k = {elbow_k}. Clustering dijalankan dengan "
                   f"k = {chosen_k} sesuai nilai yang ditetapkan pada konfigurasi; hasil metrik untuk nilai k "
                   "lainnya tetap ditampilkan sebagai pembanding.")
    if k_sil != chosen_k:
        s_best = float(kdf.loc[kdf["K"] == k_sil, "Silhouette"].iloc[0])
        notes.append(f"Silhouette tertinggi terjadi pada k = {k_sil} ({fmt_num(s_best, 3)}), "
                     f"sedangkan pada k = {chosen_k} sebesar {fmt_num(sil_c, 3)}.")
    if k_dbi != chosen_k:
        d_best = float(kdf.loc[kdf["K"] == k_dbi, "DBI"].iloc[0])
        notes.append(f"Davies-Bouldin Index terbaik (terendah) terjadi pada k = {k_dbi} ({fmt_num(d_best, 3)}), "
                     f"sedangkan pada k = {chosen_k} sebesar {fmt_num(dbi_c, 3)}.")
    if not notes:
        notes.append("Silhouette dan DBI juga terbaik pada k yang dipilih.")
    return {"summary": summary, "notes": notes, "elbow_k": elbow_k,
            "best_k_silhouette": k_sil, "best_k_dbi": k_dbi}
