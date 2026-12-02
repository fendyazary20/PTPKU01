"""Orkestrasi analisis: fitur -> uji k -> clustering -> evaluasi (seluruh data)."""
from __future__ import annotations

import pandas as pd

from . import clustering, evaluation, features
from .constants import CHOSEN_K, K_RANGE, METHOD_HC, METHOD_KM, MIN_EMPLOYEES, RANDOM_STATE


def run_analysis(clean: pd.DataFrame, k: int = CHOSEN_K, random_state: int = RANDOM_STATE) -> dict:
    """Jalankan seluruh analisis pada data bersih. Hasil clustering TIDAK dipengaruhi filter."""
    feats = features.build_features(clean)
    if len(feats) < MIN_EMPLOYEES:
        raise ValueError(f"Jumlah karyawan ({len(feats)}) terlalu sedikit untuk clustering; "
                         f"minimal {MIN_EMPLOYEES} karyawan.")
    scaled, X, scaler = features.scale_features(feats)
    kdf = clustering.evaluate_k(X, K_RANGE[0], K_RANGE[1], random_state)
    elbow = clustering.find_elbow_kneedle(kdf["K"], kdf["WCSS"])

    km_lab, _ = clustering.fit_kmeans(X, k, random_state)
    hc_lab = clustering.fit_hierarchical(X, k)
    Z = clustering.linkage_matrix(X)

    res = feats.copy()
    total = res["TOTAL_JAM_LEMBUR"].to_numpy()
    res["KLASTER_KMEANS"] = km_lab
    res["KLASTER_HIERARCHICAL"] = hc_lab
    res["SEGMEN_KMEANS"] = clustering.label_segments(total, km_lab).to_numpy()
    res["SEGMEN_HIERARCHICAL"] = clustering.label_segments(total, hc_lab).to_numpy()

    cmp_df = evaluation.compare_models(
        X, {METHOD_KM: res["SEGMEN_KMEANS"], METHOD_HC: res["SEGMEN_HIERARCHICAL"]},
        {METHOD_KM: km_lab, METHOD_HC: hc_lab})
    best, reason = evaluation.pick_best_method(cmp_df)
    return {
        "features": res, "scaled": scaled, "X": X, "k_metrics": kdf, "elbow_k": elbow,
        "k_text": evaluation.k_recommendation(kdf, elbow, k), "linkage": Z,
        "comparison": cmp_df, "best_method": best, "best_reason": reason,
        "chosen_k": k, "random_state": random_state, "n_employees": int(len(res)),
        "scaler_mean": scaler.mean_.tolist(), "scaler_scale": scaler.scale_.tolist(),
    }
