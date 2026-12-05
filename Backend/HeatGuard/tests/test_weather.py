import unittest
from unittest.mock import patch

from HeatGuard.heatstrain.weather import clear_weather_cache, get_hourly_weather


class GetHourlyWeatherTests(unittest.TestCase):
    def setUp(self):
        clear_weather_cache()
        self.current = {
            "temperature_2m": 32.0,
            "relative_humidity_2m": 60,
            "wind_speed_10m": 1.2,
            "shortwave_radiation": 700,
            "surface_pressure": 1005,
            "time": "2026-06-15T06:30",
        }

    @patch("requests.get")
    def test_reads_all_required_wbgt_inputs_in_metric_units(self, get):
        get.return_value.json.return_value = {"current": self.current}

        reading = get_hourly_weather(19.076, 72.8777)

        self.assertEqual(reading.wind_m_s, 1.2)
        self.assertEqual(reading.solar_w_m2, 700)
        self.assertEqual(reading.pressure_hpa, 1005)
        self.assertEqual(reading.time, self.current["time"])
        self.assertEqual(get.call_args.kwargs["params"]["wind_speed_unit"], "ms")
        self.assertEqual(get.call_args.kwargs["params"]["timezone"], "UTC")

    @patch("requests.get")
    def test_missing_required_weather_field_is_reported(self, get):
        incomplete = {**self.current}
        del incomplete["shortwave_radiation"]
        get.return_value.json.return_value = {"current": incomplete}

        with self.assertRaisesRegex(RuntimeError, "shortwave_radiation"):
            get_hourly_weather(19.076, 72.8777)

    @patch("requests.get")
    def test_reuses_recent_weather_reading_from_cache(self, get):
        get.return_value.json.return_value = {"current": self.current}
        first = get_hourly_weather(19.076, 72.8777)
        second = get_hourly_weather(19.076, 72.8777)
        self.assertEqual(first, second)
        get.assert_called_once()


if __name__ == "__main__":
    unittest.main()
