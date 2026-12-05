import unittest
from unittest.mock import patch

import requests
from fastapi.testclient import TestClient

from HeatGuard.api import app
from HeatGuard.heatstrain.iso7243 import Workload, classify_risk
from HeatGuard.heatstrain.rest_cycle import build_rest_plan
from HeatGuard.heatstrain.weather import WeatherReading, clear_weather_cache
from HeatGuard.heatstrain.wbgt import WBGTResult


class HeatGuardAPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def setUp(self):
        clear_weather_cache()
        self.payload = {
            "latitude": 13.0827,
            "longitude": 77.595,
            "workload": "heavy",
            "acclimatized": False,
            "in_shade": False,
        }

    def test_low_risk_screening_does_not_create_occupational_prescriptions(self):
        risk = classify_risk(20.0, Workload.LIGHT, acclimatised=True)

        plan = build_rest_plan(risk)

        self.assertEqual(risk.band.value, "LOW")
        self.assertIn("not an occupational exposure limit", plan.note)
        self.assertIsNone(plan.work_minutes)
        self.assertIsNone(plan.rest_minutes)
        self.assertIsNone(plan.water_ml_per_hour)

    def test_health_does_not_fetch_weather(self):
        with patch("HeatGuard.api.get_hourly_weather") as get_weather:
            response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"status": "ok", "service": "HeatGuard API"},
        )
        get_weather.assert_not_called()

    def test_assessment_returns_serializable_existing_pipeline_outputs(self):
        reading = WeatherReading(
            temp_c=33.0,
            rh_percent=55.0,
            wind_m_s=1.5,
            solar_w_m2=850.0,
            pressure_hpa=1008.0,
            time="2026-07-15T10:00:00Z",
            lat=self.payload["latitude"],
            lon=self.payload["longitude"],
        )
        with patch("HeatGuard.api.get_hourly_weather", return_value=reading) as get_weather:
            response = self.client.post(
                "/api/v1/assess-heat-risk",
                json=self.payload,
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(
            data["location"],
            {"latitude": self.payload["latitude"], "longitude": self.payload["longitude"]},
        )
        self.assertEqual(
            data["weather"],
            {
                "temperature_c": reading.temp_c,
                "relative_humidity_percent": reading.rh_percent,
                "wind_speed_m_s": reading.wind_m_s,
                "solar_radiation_w_m2": reading.solar_w_m2,
                "pressure_hpa": reading.pressure_hpa,
                "observation_time_utc": reading.time,
            },
        )
        self.assertEqual(data["assessment"]["workload"], Workload.HEAVY.value)
        self.assertFalse(data["assessment"]["acclimatized"])
        self.assertEqual(data["assessment"]["threshold_c"], 22.29)
        self.assertEqual(data["recommendation"]["label"], "Screening only")
        self.assertIn("not official ISO/NIOSH risk categories", data["disclaimer"])
        self.assertIn("qualified occupational-safety guidance", data["disclaimer"])

        expected_risk = classify_risk(
            data["assessment"]["wbgt_effective_c"],
            Workload.HEAVY,
            acclimatised=False,
        )
        self.assertEqual(data["assessment"]["risk_band"], expected_risk.band.value)
        self.assertIsNone(data["recommendation"]["work_minutes"])
        self.assertIsNone(data["recommendation"]["rest_minutes"])
        self.assertIsNone(data["recommendation"]["water_ml_per_hour"])
        get_weather.assert_called_once_with(
            self.payload["latitude"],
            self.payload["longitude"],
        )

    def test_risk_band_response_never_emits_unvalidated_prescriptions(self):
        cases = (
            (0.0, False, 19.29, "LOW"),
            (0.0, True, 22.29, "CAUTION"),
            (0.0, False, 23.29, "HIGH"),
            (0.0, True, 25.30, "EXTREME"),
            (1.0, False, 22.29, "CAUTION"),
        )

        for solar_w_m2, in_shade, wbgt_c, expected_band in cases:
            with self.subTest(solar=solar_w_m2, in_shade=in_shade, wbgt=wbgt_c):
                reading = WeatherReading(
                    temp_c=33.0,
                    rh_percent=55.0,
                    wind_m_s=1.5,
                    solar_w_m2=solar_w_m2,
                    pressure_hpa=1008.0,
                    time="2026-07-15T10:00:00Z",
                    lat=self.payload["latitude"],
                    lon=self.payload["longitude"],
                )
                request_payload = {**self.payload, "in_shade": in_shade}
                wbgt = WBGTResult(
                    wbgt_sun_c=wbgt_c,
                    wbgt_effective_c=wbgt_c,
                    vapor_pressure_hpa=20.0,
                    in_shade=in_shade,
                )
                with patch("HeatGuard.api.get_hourly_weather", return_value=reading):
                    with patch("HeatGuard.api.estimate_wbgt", return_value=wbgt):
                        response = self.client.post(
                            "/api/v1/assess-heat-risk",
                            json=request_payload,
                        )

                self.assertEqual(response.status_code, 200)
                self.assertIn(
                    "not an occupational exposure limit",
                    response.json()["recommendation"]["note"],
                )
                self.assertEqual(
                    response.json()["assessment"]["risk_band"],
                    expected_band,
                )

    def test_invalid_latitude_is_rejected(self):
        invalid_payload = {**self.payload, "latitude": 90.01}
        response = self.client.post("/api/v1/assess-heat-risk", json=invalid_payload)
        self.assertEqual(response.status_code, 422)

    def test_invalid_longitude_is_rejected(self):
        invalid_payload = {**self.payload, "longitude": -180.01}
        response = self.client.post("/api/v1/assess-heat-risk", json=invalid_payload)
        self.assertEqual(response.status_code, 422)

    def test_invalid_workload_is_rejected(self):
        invalid_payload = {**self.payload, "workload": "superheavy"}
        response = self.client.post("/api/v1/assess-heat-risk", json=invalid_payload)
        self.assertEqual(response.status_code, 422)

    def test_weather_provider_timeout_returns_sanitized_502(self):
        with patch("requests.get", side_effect=requests.Timeout):
            response = self.client.post("/api/v1/assess-heat-risk", json=self.payload)

        self.assertEqual(response.status_code, 502)
        self.assertEqual(
            response.json()["detail"],
            "Weather provider request failed or returned incomplete data.",
        )

    def test_missing_weather_field_returns_502(self):
        current = {
            "temperature_2m": 33.0,
            "relative_humidity_2m": 55.0,
            "wind_speed_10m": 1.5,
            "surface_pressure": 1008.0,
            "time": "2026-07-15T10:00:00",
        }
        upstream_response = unittest.mock.Mock()
        upstream_response.json.return_value = {"current": current}
        with patch("requests.get", return_value=upstream_response):
            response = self.client.post("/api/v1/assess-heat-risk", json=self.payload)

        self.assertEqual(response.status_code, 502)
        self.assertNotIn("shortwave_radiation", response.json()["detail"])

    def test_unexpected_calculation_error_returns_generic_500(self):
        reading = WeatherReading(
            temp_c=33.0,
            rh_percent=55.0,
            wind_m_s=1.5,
            solar_w_m2=850.0,
            pressure_hpa=1008.0,
            time="2026-07-15T10:00:00Z",
            lat=self.payload["latitude"],
            lon=self.payload["longitude"],
        )
        with patch("HeatGuard.api.get_hourly_weather", return_value=reading):
            with patch("HeatGuard.api.estimate_wbgt", side_effect=TypeError("internal detail")):
                with self.assertLogs("heatguard.api", level="ERROR"):
                    response = self.client.post(
                        "/api/v1/assess-heat-risk",
                        json=self.payload,
                    )

        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["detail"], "Heat-risk assessment failed.")
        self.assertNotIn("internal detail", response.text)

    def test_development_cors_origin_is_allowed(self):
        for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
            with self.subTest(origin=origin):
                response = self.client.options(
                    "/api/v1/assess-heat-risk",
                    headers={
                        "Origin": origin,
                        "Access-Control-Request-Method": "POST",
                    },
                )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["access-control-allow-origin"], origin)

    def test_telegram_cors_preflight_allows_authenticated_unlink(self):
        response = self.client.options(
            "/api/v1/telegram/link",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "DELETE",
                "Access-Control-Request-Headers": "authorization",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("DELETE", response.headers["access-control-allow-methods"])
        self.assertIn("authorization", response.headers["access-control-allow-headers"].lower())

    def test_map_config_exposes_only_the_public_openfreemap_style(self):
        response = self.client.get("/api/v1/map-config")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"mapStyleUrl": "https://tiles.openfreemap.org/styles/liberty"},
        )

    def test_heat_safety_plan_uses_existing_risk_band_without_coordinates(self):
        result = {
            "recommendation": "Pause in a cooler place and drink water.",
            "query": "Nearby water and rest places",
            "explanation": "The HIGH band calls for reducing heat exposure.",
            "categories": [{"key": "amenity", "value": "drinking_water"}],
            "radius": 1200,
            "maxResultCount": 8,
        }
        with patch("Map.app.services.heat_safety.create_heat_safety_plan", return_value=result) as create_plan:
            response = self.client.post(
                "/api/v1/heat-safety-plan",
                json={
                    "risk_band": "HIGH",
                    "worker_profile": "gig_worker",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), result)
        create_plan.assert_called_once_with(
            {
                "risk_band": "HIGH",
                "worker_profile": "gig_worker",
            }
        )

    def test_nearby_heat_search_rejects_invalid_coordinates_before_search(self):
        with patch("Map.app.services.heat_safety.search_heat_safety_places") as search_places:
            response = self.client.post(
                "/api/v1/nearby-heat-safety-places",
                json={
                    "latitude": 91,
                    "longitude": 77.59,
                    "risk_band": "HIGH",
                    "worker_profile": "gig_worker",
                    "query": "water",
                    "plan": {},
                },
            )

        self.assertEqual(response.status_code, 422)
        search_places.assert_not_called()

    def test_telegram_alert_accepts_high_and_extreme_only_for_authenticated_users(self):
        alert = {
            "event_id": "fc3e978e-279f-4214-9f06-493064b6919d",
            "risk_band": "EXTREME",
            "wbgt": 31.2,
            "latitude": 13.0827,
            "longitude": 77.595,
        }
        with patch("HeatGuard.api.authenticate_supabase_user", return_value="user-123"):
            with patch(
                "HeatGuard.api.send_heat_alert",
                return_value={"sent": True, "reason": "delivered"},
            ) as send_alert:
                response = self.client.post(
                    "/api/v1/telegram/alert",
                    json=alert,
                    headers={"Authorization": "Bearer valid-session"},
                )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"sent": True, "reason": "delivered"})
        send_alert.assert_called_once_with(
            "user-123",
            alert["event_id"],
            "EXTREME",
            alert["wbgt"],
            alert["latitude"],
            alert["longitude"],
        )

        invalid_alert = {**alert, "risk_band": "CAUTION"}
        response = self.client.post("/api/v1/telegram/alert", json=invalid_alert)
        self.assertEqual(response.status_code, 422)

    def test_telegram_webhook_rejects_invalid_secret(self):
        from Map.app.core.config import Settings

        with patch("HeatGuard.api.get_settings", return_value=Settings(
            _env_file=None,
            telegram_webhook_secret="configured-secret",
        )):
            with patch("HeatGuard.api.process_telegram_update") as process_update:
                response = self.client.post(
                    "/api/v1/telegram/webhook",
                    json={},
                    headers={"X-Telegram-Bot-Api-Secret-Token": "wrong-secret"},
                )

        self.assertEqual(response.status_code, 403)
        process_update.assert_not_called()

    def test_rejects_oversized_request_body(self):
        response = self.client.post(
            "/api/v1/assess-heat-risk",
            content=b" " * 16_385,
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(response.status_code, 413)
        self.assertEqual(response.json()["detail"], "Request body is too large.")

    def test_strict_boolean_context_rejects_string_values(self):
        payload = {**self.payload, "acclimatized": "false"}
        response = self.client.post("/api/v1/assess-heat-risk", json=payload)
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
