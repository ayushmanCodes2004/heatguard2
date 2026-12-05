import unittest

from HeatGuard.heatstrain.iso7243 import (
    RiskBand,
    Workload,
    _REFERENCE_WBGT_C,
    classify_risk,
)


class ReferenceThresholdTests(unittest.TestCase):
    def test_niosh_reference_thresholds_for_each_workload_and_acclimatization(self):
        expected = {
            True: {
                Workload.LIGHT: 30.0,
                Workload.MODERATE: 28.0,
                Workload.HEAVY: 26.0,
                Workload.VERY_HEAVY: 25.0,
            },
            False: {
                Workload.LIGHT: 26.52,
                Workload.MODERATE: 24.05,
                Workload.HEAVY: 22.29,
                Workload.VERY_HEAVY: 20.94,
            },
        }

        for acclimatised, workload_thresholds in expected.items():
            for workload, threshold in workload_thresholds.items():
                with self.subTest(acclimatised=acclimatised, workload=workload):
                    result = classify_risk(0.0, workload, acclimatised)
                    self.assertEqual(_REFERENCE_WBGT_C[acclimatised][workload], threshold)
                    self.assertEqual(result.threshold_c, threshold)

    def test_classification_boundaries(self):
        threshold = _REFERENCE_WBGT_C[True][Workload.LIGHT]
        band_width = 3.0
        cases = (
            (threshold - band_width, RiskBand.LOW),
            (threshold - band_width + 0.01, RiskBand.CAUTION),
            (threshold, RiskBand.CAUTION),
            (threshold + 0.01, RiskBand.HIGH),
            (threshold + band_width, RiskBand.HIGH),
            (threshold + band_width + 0.01, RiskBand.EXTREME),
        )

        for wbgt, expected_band in cases:
            with self.subTest(wbgt=wbgt):
                result = classify_risk(wbgt, Workload.LIGHT, True)
                self.assertEqual(result.band, expected_band)

    def test_band_width_can_be_overridden(self):
        result = classify_risk(28.0, Workload.LIGHT, True, band_width_c=2.0)
        self.assertEqual(result.band, RiskBand.LOW)

    def test_band_width_must_be_positive_and_finite(self):
        for width in (0.0, -1.0, float("inf"), float("nan"), True, "3"):
            with self.subTest(width=width):
                with self.assertRaises(ValueError):
                    classify_risk(28.0, Workload.LIGHT, True, band_width_c=width)

    def test_rejects_nan_and_infinite_wbgt_values(self):
        for invalid in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=invalid):
                with self.assertRaisesRegex(ValueError, "finite number"):
                    classify_risk(invalid, Workload.LIGHT, acclimatised=True)

    def test_rejects_unknown_workload_and_non_boolean_acclimatization(self):
        with self.assertRaisesRegex(ValueError, "supported Workload"):
            classify_risk(25.0, "unknown", acclimatised=True)
        with self.assertRaisesRegex(ValueError, "must be a boolean"):
            classify_risk(25.0, Workload.LIGHT, acclimatised=1)


if __name__ == "__main__":
    unittest.main()
