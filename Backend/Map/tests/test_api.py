import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from Map.app.core.config import Settings
from Map.app.core.errors import SearchError
from Map.app.main import app


class ApiRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_serves_frontend(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("HeatGuard", response.text)
        self.assertIn('name="latitude"', response.text)
        self.assertIn('id="places-map"', response.text)
        self.assertIn("maplibre-gl@5.6.1", response.text)
        self.assertIn("OpenFreeMap", response.text)
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")

    @patch("Map.app.api.routes.search.search_nearby")
    def test_search_route_response_contract(self, search_nearby):
        result = {"places": [{"name": "Water Point"}]}
        search_nearby.return_value = result
        response = self.client.post("/api/search", json={"query": "water"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), result)
        search_nearby.assert_called_once_with({"query": "water"})

    @patch("Map.app.api.routes.places.nominatim_lookup")
    def test_place_coordinate_route_response_contract(self, lookup):
        lookup.resolve.return_value = {"latitude": 12.97, "longitude": 77.59}
        response = self.client.post(
            "/api/place-coordinates",
            json={"osmType": "node", "osmId": 5},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"latitude": 12.97, "longitude": 77.59},
        )

    @patch("Map.app.api.routes.config.get_settings")
    def test_public_map_config_does_not_expose_secrets(self, get_settings):
        get_settings.return_value = Settings(
            _env_file=None,
            groq_api_key="test-key-must-not-be-returned",
        )
        response = self.client.get("/api/config")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"mapStyleUrl": "https://tiles.openfreemap.org/styles/liberty"},
        )
        self.assertNotIn("test-key-must-not-be-returned", response.text)

    def test_rejects_malformed_json_with_http_400(self):
        response = self.client.post(
            "/api/search",
            content=b"{invalid",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("valid JSON", response.json()["error"])

    def test_rejects_oversized_request_body(self):
        response = self.client.post(
            "/api/search",
            content=b" " * 16_385,
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(response.status_code, 413)
        self.assertIn("too large", response.json()["error"])

    def test_returns_search_errors_as_json(self):
        with patch(
            "Map.app.api.routes.search.search_nearby",
            side_effect=SearchError("Invalid input.", 400),
        ):
            response = self.client.post("/api/search", json={})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"error": "Invalid input."})

    def test_rejects_static_path_traversal(self):
        response = self.client.get("/%2e%2e/README.md")
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
