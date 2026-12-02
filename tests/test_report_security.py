import io
import unittest
import zipfile

from tests import _common  # noqa: F401
from core import eda, report, security
from core.formatting import fmt_num, fmt_pct
from core.loader import DataValidationError, read_upload
from core.pipeline import run_analysis
from core.preprocessing import clean_data
from tests.sample_data import generate_sample_data


class TestFormatting(unittest.TestCase):
    def test_id_format(self):
        self.assertEqual(fmt_num(1234.5), "1.234,5")
        self.assertEqual(fmt_num(0.12345, 3), "0,123")
        self.assertEqual(fmt_pct(20.66), "20,7%")
        self.assertEqual(fmt_num(float("nan")), "-")


class TestSecurity(unittest.TestCase):
    def test_login(self):
        self.assertEqual(security.verify("admin", "admin123")["username"], "admin")
        self.assertEqual(security.verify(" Admin ", "admin123")["username"], "admin")
        self.assertIsNone(security.verify("admin", "salah"))
        self.assertIsNone(security.verify("tidakada", "x"))

    def test_env_override(self):
        u = security.load_users({"PKU_USERNAME": "pku", "PKU_PASSWORD": "rahasia"})
        self.assertIsNone(security.verify("admin", "admin123", u))
        self.assertIsNone(security.verify("pku", "admin123", u))
        self.assertIsNotNone(security.verify("pku", "rahasia", u))
        self.assertFalse(security.using_default_passwords({"PKU_PASSWORD": "x"}))
        self.assertTrue(security.using_default_passwords({}))

    def test_single_account(self):
        self.assertEqual(len(security.load_users()), 1)

    def test_mask(self):
        self.assertTrue(security.mask_nik("202500001").endswith("001"))
        self.assertNotIn("2025", security.mask_nik("202500001"))
        self.assertEqual(security.mask_name("Budi Santoso"), "B*** S****")


class TestLoader(unittest.TestCase):
    def test_csv_ok_and_missing_column(self):
        csv = ("NIK,NAMA,DEPARTEMEN,TANGGAL,STATUS KEHADIRAN,JAM MASUK,JAM KELUAR,LEMBUR\n"
               "1,A,Kantor,04/06/2026,Hadir,07:00,16:00,01:30\n")
        df = read_upload(io.BytesIO(csv.encode()), "x.csv")
        self.assertEqual(list(df.columns)[0], "NIK")
        with self.assertRaises(DataValidationError) as cm:
            read_upload(io.BytesIO(csv.replace("LEMBUR", "OT").encode()), "x.csv")
        self.assertIn("LEMBUR", str(cm.exception))

    def test_bad_formats(self):
        with self.assertRaises(DataValidationError):
            read_upload(io.BytesIO(b"abc"), "x.txt")
        bad = ("NIK,NAMA,DEPARTEMEN,TANGGAL,STATUS KEHADIRAN,JAM MASUK,JAM KELUAR,LEMBUR\n"
               "1,A,Kantor,bukan,Hadir,07:00,16:00,01:30\n")
        with self.assertRaises(DataValidationError) as cm:
            read_upload(io.BytesIO(bad.encode()), "x.csv")
        self.assertIn("TANGGAL", str(cm.exception))
        with self.assertRaises(DataValidationError):
            read_upload(io.BytesIO(b"not an excel"), "x.xlsx")


class TestReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clean = clean_data(generate_sample_data()).clean
        cls.a = run_analysis(cls.clean)
        cls.ctx = report.build_report_context(cls.clean, cls.a)

    def test_numbers_match_dashboard_sources(self):
        kp = eda.overall_kpis(self.clean)
        self.assertAlmostEqual(self.ctx["kpi"]["total_jam"], self.clean["LEMBUR_JAM"].sum())
        self.assertEqual(self.ctx["kpi"]["n_karyawan"], kp["n_karyawan"])
        self.assertAlmostEqual(self.ctx["dept"]["TOTAL_JAM"].sum(), kp["total_jam"])
        self.assertEqual(int(self.ctx["seg_tbl"]["JUMLAH"].sum()), kp["n_karyawan"])
        self.assertEqual(self.ctx["dept"].iloc[0]["DEPARTEMEN"], eda.dept_summary(self.clean).iloc[0]["DEPARTEMEN"])

    def test_pptx_contains_same_numbers(self):
        data = report.build_pptx(self.ctx)
        self.assertTrue(zipfile.is_zipfile(io.BytesIO(data)))
        from pptx import Presentation
        prs = Presentation(io.BytesIO(data))
        self.assertGreaterEqual(len(prs.slides), 8)
        text = " ".join(sh.text_frame.text for s in prs.slides for sh in s.shapes if sh.has_text_frame)
        self.assertIn(fmt_num(self.ctx["kpi"]["total_jam"]), text)
        self.assertIn(self.ctx["top_dept"]["DEPARTEMEN"], text)
        self.assertIn("kebijakan mitra", text)

    def test_pdf_contains_same_numbers(self):
        pdf = report.build_pdf(self.ctx, compress=False)
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertIn(fmt_num(self.ctx["kpi"]["total_jam"]).encode("latin-1"), pdf)
        self.assertIn(b"kebijakan mitra", pdf)

    def test_recommendations_plain_language(self):
        recs = self.ctx["recommendations"]
        self.assertGreaterEqual(len(recs), 4)
        for r in recs:
            self.assertEqual(set(r), {"judul", "alasan", "langkah"})
            txt = " ".join(r.values())
            self.assertTrue(all(r.values()))
            for jargon in ("Silhouette", "DBI", "Davies", "klaster", "cluster", "WCSS"):
                self.assertNotIn(jargon, txt)

    def test_recommendations_in_pptx_and_pdf(self):
        from pptx import Presentation
        prs = Presentation(io.BytesIO(report.build_pptx(self.ctx)))
        text = " ".join(sh.text_frame.text for s in prs.slides for sh in s.shapes if sh.has_text_frame)
        pdf = report.build_pdf(self.ctx, compress=False)
        for r in self.ctx["recommendations"]:
            self.assertIn(r["judul"], text)
            self.assertIn(r["judul"].encode("latin-1"), pdf)


if __name__ == "__main__":
    unittest.main()
