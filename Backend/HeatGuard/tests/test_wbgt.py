import unittest

import heatstress as hs

from HeatGuard.heatstrain.wbgt import estimate_wbgt


class EstimateWBGTTests(unittest.TestCase):
    def setUp(self):
        self.weather = {
            "temp_c": 33.0,
            "rh_percent": 55.0,
            "wind_m_s": 1.5,
            "solar_w_m2": 850.0,
            "pressure_hpa": 1008.0,
            "time": "2026-07-15T10:00:00Z",
            "lat": 38.42,
            "lon": 27.14,
        }

    def test_outdoor_result_uses_heatstress_liljegren_components(self):
        zenith = hs.solar_zenith(
            self.weather["time"], lat=self.weather["lat"], lon=self.weather["lon"]
        )
        expected = hs.wbgt_liljegren_components(
            t=self.weather["temp_c"],
            rh=self.weather["rh_percent"],
            wind=self.weather["wind_m_s"],
            solar=self.weather["solar_w_m2"],
            zenith=zenith,
            pressure=self.weather["pressure_hpa"],
            wind_height=10,
        )

        result = estimate_wbgt(**self.weather)

        self.assertAlmostEqual(result.wbgt_sun_c, round(float(expected.wbgt), 2))
        self.assertEqual(result.wbgt_effective_c, result.wbgt_sun_c)

    def test_shade_result_uses_heatstress_liljegren_shade_method(self):
        wind_at_2m = hs.wind_speed_at_height(self.weather["wind_m_s"], 10, 2)
        expected = hs.wbgt_shade(
            t=self.weather["temp_c"],
            rh=self.weather["rh_percent"],
            pressure=self.weather["pressure_hpa"],
            wind=wind_at_2m,
            method="liljegren",
        )

        result = estimate_wbgt(**self.weather, in_shade=True)

        self.assertEqual(result.in_shade, True)
        self.assertAlmostEqual(result.wbgt_effective_c, round(float(expected), 2))

    def test_missing_required_weather_input_is_reported(self):
        weather = {**self.weather, "solar_w_m2": None}

        with self.assertRaisesRegex(ValueError, "solar_w_m2"):
            estimate_wbgt(**weather)

if __name__ == "__main__":
    unittest.main()
