import unittest
from unittest.mock import patch

from Map.app.core.config import Settings
from Map.app.core.errors import SearchError
from Map.app.services.overpass import build_overpass_query, clear_overpass_cache, nearby_search, place_display_name


class OverpassTests(unittest.TestCase):
    def setUp(self):
        clear_overpass_cache()
        self.settings = Settings(_env_file=None)
        self.filters = {
            "categories": [{"key": "amenity", "value": "drinking_water"}],
            "radius": 1200,
            "maxResultCount": 10,
        }

    def test_builds_overpass_query_for_all_element_types(self):
        query = build_overpass_query(
            {"latitude": 12.97, "longitude": 77.59},
            self.filters,
            self.settings,
        )
        self.assertIn('node["amenity"="drinking_water"](around:1200,12.97,77.59)', query)
        self.assertIn('way["amenity"="drinking_water"]', query)
        self.assertIn('relation["amenity"="drinking_water"]', query)
        self.assertIn("[timeout:25]", query)

    def test_names_unnamed_drinking_water_features(self):
        self.assertEqual(
            place_display_name(
                {"amenity": "drinking_water"},
                [{"key": "amenity", "value": "drinking_water"}],
            ),
            "Drinking water point",
        )
        self.assertEqual(
            place_display_name(
                {"name": "Riverside Fountain"},
                [{"key": "amenity", "value": "drinking_water"}],
            ),
            "Riverside Fountain",
        )

    @patch("Map.app.services.overpass.request_json")
    def test_nearby_search_returns_sorted_named_and_unnamed_results(self, request_json):
        request_json.return_value = {
            "elements": [
                {
                    "type": "node",
                    "id": 2,
                    "lat": 12.98,
                    "lon": 77.59,
                    "tags": {"amenity": "drinking_water"},
                },
                {
                    "type": "node",
                    "id": 1,
                    "lat": 12.971,
                    "lon": 77.591,
                    "tags": {"amenity": "drinking_water", "name": "Water Point"},
                },
            ]
        }

        places = nearby_search(
            {"latitude": 12.97, "longitude": 77.59},
            self.filters,
            self.settings,
        )

        self.assertEqual([place["id"] for place in places], ["node/1", "node/2"])
        self.assertEqual(places[0]["name"], "Water Point")
        self.assertEqual(places[1]["name"], "Drinking water point")
        self.assertEqual(places[0]["osmUrl"], "https://www.openstreetmap.org/node/1")
        self.assertEqual(request_json.call_args.kwargs["timeout"], 45)

    @patch("Map.app.services.overpass.request_json")
    def test_limit_keeps_the_exact_nearest_place_when_rounded_distances_tie(self, request_json):
        request_json.return_value = {
            "elements": [
                {
                    "type": "node",
                    "id": 2,
                    "lat": 12.9710004,
                    "lon": 77.59,
                    "tags": {"amenity": "drinking_water"},
                },
                {
                    "type": "node",
                    "id": 1,
                    "lat": 12.9710001,
                    "lon": 77.59,
                    "tags": {"amenity": "drinking_water"},
                },
            ]
        }
        filters = {**self.filters, "maxResultCount": 1}

        places = nearby_search(
            {"latitude": 12.97, "longitude": 77.59},
            filters,
            self.settings,
        )

        self.assertEqual([place["id"] for place in places], ["node/1"])
        self.assertNotIn("_distanceRank", places[0])

    @patch(
        "Map.app.services.overpass.request_json",
        side_effect=SearchError("HTTP 406: rejected", 406),
    )
    def test_maps_overpass_errors_to_user_safe_message(self, _request_json):
        with self.assertRaisesRegex(SearchError, "HTTP 406"):
            nearby_search(
                {"latitude": 12.97, "longitude": 77.59},
                self.filters,
                self.settings,
            )
        self.assertTrue(_request_json.called)

    @patch("Map.app.services.overpass.request_json")
    def test_reuses_successful_search_from_ttl_cache(self, request_json):
        request_json.return_value = {"elements": []}
        center = {"latitude": 12.97, "longitude": 77.59}
        first = nearby_search(center, self.filters, self.settings)
        second = nearby_search(center, self.filters, self.settings)
        self.assertEqual(first, second)
        request_json.assert_called_once()


if __name__ == "__main__":
    unittest.main()
