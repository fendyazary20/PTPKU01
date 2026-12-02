import datetime as dt
import unittest

import numpy as np
import pandas as pd

from tests import _common  # noqa: F401
from core.constants import REQUIRED_COLUMNS
from core.preprocessing import (clean_data, group_status, hhmm_to_decimal,
                                is_missing, normalize_clock, parse_date_value)


def _raw(rows):
    return pd.DataFrame(rows, columns=REQUIRED_COLUMNS).astype(object)


class TestHhmmToDecimal(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(hhmm_to_decimal("01:30"), 1.5)
        self.assertEqual(hhmm_to_decimal("00:45"), 0.75)
        self.assertEqual(hhmm_to_decimal("4:00"), 4.0)
        self.assertAlmostEqual(hhmm_to_decimal("01:20"), 1 + 20 / 60)

    def test_seconds_and_types(self):
        self.assertAlmostEqual(hhmm_to_decimal("01:30:00"), 1.5)
        self.assertEqual(hhmm_to_decimal(dt.time(2, 15)), 2.25)
        self.assertEqual(hhmm_to_decimal(dt.timedelta(hours=3, minutes=30)), 3.5)

    def test_decimal_inputs(self):
        self.assertEqual(hhmm_to_decimal("1,5"), 1.5)
        self.assertEqual(hhmm_to_decimal(2), 2.0)
        self.assertEqual(hhmm_to_decimal(1.25), 1.25)

    def test_missing_and_invalid(self):
        for v in (None, "", "-", np.nan):
            self.assertEqual(hhmm_to_decimal(v), 0.0)
        for v in ("abc", "01:75", "25:00", -1):
            self.assertTrue(np.isnan(hhmm_to_decimal(v)), v)


class TestParsers(unittest.TestCase):
    def test_dates(self):
        t = pd.Timestamp(2026, 6, 4)
        for v in ("04/06/2026", "4-6-2026", "2026-06-04", "2026-06-04 00:00:00", dt.datetime(2026, 6, 4, 8)):
            self.assertEqual(parse_date_value(v), t, v)
        self.assertTrue(pd.isna(parse_date_value("31/02/2026")))
        self.assertTrue(pd.isna(parse_date_value("bukan tanggal")))

    def test_clock(self):
        self.assertEqual(normalize_clock("7:05"), "07:05")
        self.assertEqual(normalize_clock(dt.time(16, 2)), "16:02")
        self.assertIsNone(normalize_clock(""))
        self.assertIsNone(normalize_clock("99:99"))

    def test_status(self):
        self.assertEqual(group_status("HADIR"), "Hadir")
        self.assertEqual(group_status("Tidak Hadir"), "Mangkir")
        self.assertEqual(group_status("sakit"), "Sakit")
        self.assertEqual(group_status("Ijin"), "Izin")
        self.assertEqual(group_status("Alpa"), "Mangkir")
        self.assertEqual(group_status("dinas  luar"), "Dinas Luar")  # tidak dilebur ke "Lainnya"
        self.assertEqual(group_status(None), "Tidak Terisi")

    def test_is_missing(self):
        self.assertTrue(is_missing(None) and is_missing("  ") and is_missing(pd.NaT))
        self.assertFalse(is_missing("0") or is_missing(0))


class TestCleanData(unittest.TestCase):
    def setUp(self):
        self.raw = _raw([
            ["1", "A", "afdeling i", "04/06/2026", "Hadir", "07:00", "17:30", "01:30"],
            ["1", "A", "Afdeling I", "2026-06-04", "Hadir", "07:00", "17:30", "01:30"],   # duplikat (format lain)
            ["1", "A", "Afdeling I", "05/06/2026", "Hadir", "", "16:00", "00:00"],        # missing masuk
            ["2", "B", "Kantor", "04/06/2026", "Sakit", "", "", "02:00"],                 # lembur saat sakit
            ["2", "B", "Kantor", "05/06/2026", "Hadir", "07:30", "", "04:30"],            # >= 4 jam, missing keluar
            ["3", "C", "Kantor", "tanggal salah", "Hadir", "07:00", "16:00", "01:00"],    # tanggal invalid
            [None, "D", "Kantor", "04/06/2026", "Hadir", "07:00", "16:00", "01:00"],      # tanpa NIK
        ])
        self.res = clean_data(self.raw)
        self.df, self.rep = self.res.clean, self.res.report

    def test_duplicates(self):
        self.assertEqual(self.rep["duplicates_removed"], 1)
        self.assertEqual(len(self.res.duplicates), 1)
        self.assertFalse(self.df.duplicated(["NIK", "TANGGAL"]).any())

    def test_row_accounting(self):
        self.assertEqual(self.rep["rows_before"], 7)
        self.assertEqual(self.rep["rows_no_nik"], 1)
        self.assertEqual(self.rep["rows_invalid_date"], 1)
        self.assertEqual(self.rep["rows_after"], 4)

    def test_missing_counts(self):
        self.assertEqual(self.rep["missing_before"]["JAM MASUK"], 2)
        self.assertEqual(self.rep["missing_hadir"], {"JAM MASUK": 1, "JAM KELUAR": 1})

    def test_decimal_conversion_and_dept(self):
        self.assertEqual(self.df["LEMBUR_JAM"].sum(), 1.5 + 0 + 2.0 + 4.5)
        self.assertIn("Afdeling I", set(self.df["DEPARTEMEN"]))

    def test_flags_policy(self):
        sakit = self.df[self.df["KELOMPOK STATUS"] == "Sakit"].iloc[0]
        self.assertTrue(sakit["FLAG_LEMBUR_TIDAK_MASUK"])
        self.assertEqual(sakit["LEMBUR_JAM"], 2.0)  # tetap dihitung
        self.assertEqual(self.rep["n_lembur_4jam"], 1)
        self.assertEqual(self.rep["n_lembur_tidak_masuk"], 1)

    def test_missing_columns_error(self):
        with self.assertRaises(ValueError):
            clean_data(self.raw.drop(columns=["NIK"]))


if __name__ == "__main__":
    unittest.main()
