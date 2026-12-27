"""No API key or proprietary data required: exercise the SQL on synthetic inputs."""
import unittest
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd

from sql_pipeline import ACTUAL_COLUMNS, FORECAST_COLUMNS, build_panel, verify_against_reference


class TestMarketPanel(unittest.TestCase):
    def setUp(self):
        # The two repeated autumn clock hours must remain distinct on their UTC key.
        utc = pd.to_datetime(["2025-11-02 05:00Z", "2025-11-02 06:00Z", "2025-11-02 07:00Z"], utc=True)
        local = utc.tz_convert("America/New_York").tz_localize(None)
        self.prices = pd.DataFrame({"utc": utc, "local": local, "date": local.strftime("%Y-%m-%d"),
                                    "hour": local.hour, "year": local.year, "weekend": (local.dayofweek >= 5).astype(int),
                                    "spread": [1.0, 2.0, 3.0]})
        # Decision for Sunday delivery: Saturday 10:00 EDT = 14:00 UTC.
        self.forecasts = pd.DataFrame([
            (utc[0], "2025-11-01 13:00Z", "RTO", 10000),
            (utc[0], "2025-11-01 13:45Z", "RTO", 11000),
            (utc[0], "2025-11-01 13:46Z", "RTO", 99999),  # late after 15-minute buffer
            (utc[1], "2025-11-01 13:30Z", "RTO", 12000),
            (utc[2], "2025-11-01 14:00Z", "RTO", 13000),  # too late
        ], columns=FORECAST_COLUMNS)
        areas = ["AEP", "AP", "ATSI", "DAY", "DEOK", "DOM", "DUQ", "EKPC", "MIDATL", "NI"]
        self.actual = pd.DataFrame([(utc[0], area, 1100) for area in areas]
                                   + [(utc[1], area, 1000) for area in areas[:-1]],
                                   columns=ACTUAL_COLUMNS)

    def build(self):
        return build_panel(self.prices, self.forecasts, self.actual,
                           decision_hour_ept=10, availability_buffer_minutes=15)

    def test_cutoffs_dst_joins_and_partial_actual(self):
        panel = self.build()
        self.assertEqual(len(panel), 3)
        self.assertEqual(panel.hour.tolist(), [1, 1, 2])
        self.assertEqual(panel.available.tolist(), [True, True, False])
        self.assertEqual(panel.forecast_gw.iloc[:2].tolist(), [11.0, 12.0])
        self.assertEqual(panel.revision_gw.iloc[0], 1.0)
        self.assertEqual(panel.has_revision.iloc[1], 0)
        self.assertEqual(panel.ramp.tolist(), [0.0, 1.0, 0.0])
        self.assertEqual(panel.actual_gw.iloc[0], 11.0)
        self.assertTrue(pd.isna(panel.actual_gw.iloc[1]))
        self.assertTrue(pd.isna(panel.forecast_gw.iloc[2]))
        self.assertEqual(panel.decision.iloc[0], pd.Timestamp("2025-11-01 14:00Z"))
        self.assertEqual(panel.issue.iloc[0], pd.Timestamp("2025-11-01 13:45Z"))

    def test_duplicate_forecast_key_fails(self):
        self.forecasts = pd.concat([self.forecasts, self.forecasts.iloc[:1]], ignore_index=True)
        with self.assertRaisesRegex(ValueError, "duplicate_forecast_keys"):
            self.build()

    def test_duplicate_price_key_fails(self):
        self.prices = pd.concat([self.prices, self.prices.iloc[:1]], ignore_index=True)
        with self.assertRaisesRegex(ValueError, "duplicate_price_hours"):
            self.build()

    def test_duplicate_actual_key_fails(self):
        self.actual = pd.concat([self.actual, self.actual.iloc[:1]], ignore_index=True)
        with self.assertRaisesRegex(ValueError, "duplicate_actual_keys"):
            self.build()

    def test_empty_actual_is_allowed(self):
        self.actual = self.actual.iloc[:0]
        panel = self.build()
        self.assertTrue(panel.actual_gw.isna().all())

    def test_matches_existing_pandas_feature_builder(self):
        import signals as S
        with TemporaryDirectory() as temp:
            folder = Path(temp) / "data" / "forecast"
            folder.mkdir(parents=True)
            for name, rows in [("load_forecast_2025_h2.json", self.forecasts),
                               ("actual_load_2025_h2.json", self.actual)]:
                items = json.loads(rows.to_json(orient="records", date_format="iso"))
                (folder / name).write_text(json.dumps({"items": items, "totalRows": len(items)}))
            with patch.object(S, "ROOT", Path(temp)):
                reference, _ = S.build_features(self.prices)
        verify_against_reference(self.build(), reference, S.CAL + S.LOAD)

    def test_reference_difference_fails(self):
        panel = self.build()
        verify_against_reference(panel, panel.copy(), ["forecast_gw"])
        different = panel.copy()
        different.loc[0, "forecast_gw"] = 0.0
        with self.assertRaises(AssertionError):
            verify_against_reference(panel, different, ["forecast_gw"])


if __name__ == "__main__":
    unittest.main()
