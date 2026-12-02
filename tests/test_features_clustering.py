import unittest

import numpy as np
import pandas as pd

from tests import _common  # noqa: F401
from core import clustering, evaluation, features
from core.constants import SEGMENT_ORDER
from core.pipeline import run_analysis
from core.preprocessing import clean_data
from tests.sample_data import generate_sample_data


class TestFeatures(unittest.TestCase):
    def setUp(self):
        d = pd.DataFrame({
            "NIK": ["1", "1", "1", "2", "2", "3"],
            "NAMA": ["A", "A", "A", "B", "B", "C"],
            "DEPARTEMEN": ["X", "X", "X", "Y", "Y", "Y"],
            "LEMBUR_JAM": [1.5, 0.0, 2.0, 0.0, 0.0, 4.0],
        })
        self.f = features.build_features(d)

    def test_values(self):
        f = self.f.set_index("NIK")
        self.assertEqual(f.loc["1", "TOTAL_JAM_LEMBUR"], 3.5)
        self.assertEqual(f.loc["1", "TOTAL_HARI_LEMBUR"], 2)
        self.assertEqual(f.loc["2", "TOTAL_HARI_LEMBUR"], 0)  # tanpa lembur tetap masuk
        self.assertEqual(len(f), 3)

    def test_scaling(self):
        sc, X, _ = features.scale_features(self.f)
        self.assertTrue(np.allclose(X.mean(axis=0), 0))
        self.assertTrue(np.allclose(X.std(axis=0), 1))
        st = features.descriptive_stats(sc, features.Z_COLS)
        self.assertTrue(np.allclose(st["Std (populasi)"], 1))


class TestClustering(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clean = clean_data(generate_sample_data()).clean
        cls.a = run_analysis(cls.clean)

    def test_elbow_synthetic(self):
        ks = list(range(2, 11))
        w = [100, 40, 12, 10, 9, 8.5, 8.2, 8.0, 7.9]
        self.assertEqual(clustering.find_elbow_kneedle(ks, w), 4)
        self.assertIsNone(clustering.find_elbow_kneedle(ks, [5] * 9))

    def test_label_segments_order(self):
        tot = [1, 2, 50, 55, 200, 210]
        lab = [2, 2, 0, 0, 1, 1]
        s = clustering.label_segments(tot, lab).tolist()
        self.assertEqual(s, ["Lembur Normal"] * 2 + ["Lembur Sedang"] * 2 + ["Lembur Sangat Tinggi"] * 2)

    def test_k_metrics(self):
        k = self.a["k_metrics"]
        self.assertEqual(k["K"].tolist(), list(range(2, 11)))
        self.assertTrue((k["WCSS"].diff().dropna() < 0).all())
        self.assertTrue(k["Silhouette"].between(-1, 1).all())

    def test_deterministic(self):
        b = run_analysis(self.clean)
        self.assertTrue((b["features"]["SEGMEN_KMEANS"] == self.a["features"]["SEGMEN_KMEANS"]).all())

    def test_segments_complete_and_monotonic(self):
        f = self.a["features"]
        for col in ("SEGMEN_KMEANS", "SEGMEN_HIERARCHICAL"):
            self.assertEqual(set(f[col]), set(SEGMENT_ORDER))
            m = f.groupby(col)["TOTAL_JAM_LEMBUR"].mean()
            self.assertTrue(m["Lembur Normal"] < m["Lembur Sedang"] < m["Lembur Sangat Tinggi"])

    def test_hierarchical_matches_linkage_cut(self):
        from scipy.cluster.hierarchy import fcluster
        from sklearn.metrics import adjusted_rand_score
        z = fcluster(self.a["linkage"], 3, "maxclust")
        self.assertGreater(adjusted_rand_score(z, self.a["features"]["KLASTER_HIERARCHICAL"]), 0.99)

    def test_dendrogram_data(self):
        d = clustering.dendrogram_data(self.a["linkage"], k=3, truncate_p=30)
        self.assertTrue(d["truncated"])
        self.assertEqual(len(d["ivl"]), 30)
        z = self.a["linkage"]
        self.assertTrue(z[-2, 2] > d["threshold"] > z[-3, 2])

        untruncated = clustering.dendrogram_data(self.a["linkage"], k=3, truncate_p=self.a["features"].shape[0])
        self.assertFalse(untruncated["truncated"])
        self.assertTrue(all(label == "" for label in untruncated["ivl"]))

    def test_comparison_and_best(self):
        c = self.a["comparison"]
        self.assertEqual(set(c["Metode"]), {"K-Means", "Hierarchical (Ward)"})
        best, reason = evaluation.pick_best_method(c)
        self.assertIn(best, set(c["Metode"]))
        self.assertTrue(reason)
        self.assertTrue(all(c["Ukuran Klaster"].str.contains("Lembur Normal")))

    def test_pick_best_tradeoff_is_honest(self):
        df = pd.DataFrame({"Metode": ["A", "B"], "Silhouette Score": [0.7, 0.6],
                           "Davies-Bouldin Index": [0.5, 0.4]})
        best, reason = evaluation.pick_best_method(df)
        self.assertEqual(best, "A")
        self.assertIn("DBI terbaik justru pada B", reason)

    def test_k_text_notes_when_other_k_better(self):
        t = self.a["k_text"]
        self.assertIn("k = 3", t["summary"])
        if t["best_k_silhouette"] != 3:
            self.assertTrue(any("Silhouette tertinggi" in n for n in t["notes"]))

    def test_k_summary_distinguishes_elbow_from_configured_k(self):
        kdf = pd.DataFrame({
            "K": [3, 4],
            "Silhouette": [0.4, 0.5],
            "DBI": [0.8, 0.7],
        })
        summary = evaluation.k_recommendation(kdf, elbow_k=4, chosen_k=3)["summary"]
        self.assertIn("Kneedle) berada pada k = 4", summary)
        self.assertIn("Clustering dijalankan dengan k = 3", summary)
        self.assertIn("konfigurasi", summary)
        self.assertNotIn("mitra", summary)

    def test_too_few_employees(self):
        small = self.clean[self.clean["NIK"].isin(self.clean["NIK"].unique()[:5])]
        with self.assertRaises(ValueError):
            run_analysis(small)


if __name__ == "__main__":
    unittest.main()
