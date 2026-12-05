import unittest
from unittest.mock import patch

from Map.app.core.config import Settings
from Map.app.core.errors import SearchError
from Map.app.services.search import search_nearby


class SearchServiceTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings(_env_file=None)
        self.payload = {
            "query": " water ",
            "latitude": "12.97",
            "longitude": "77.59",
            "workerProfile": "gig_worker",
        }

    @patch("Map.app.services.search.nearby_search")
    @patch("Map.app.services.search.plan_search")
    def test_orchestrates_planning_and_osm_search_with_compatible_response(
        self,
        plan_search,
        nearby_search,
    ):
        filters = {
            "categories": [{"key": "amenity", "value": "drinking_water"}],
            "radius": 1500,
            "maxResultCount": 8,
        }
        places = [{"id": "node/1", "name": "Water Point"}]
        plan_search.return_value = filters
        nearby_search.return_value = places

        result = search_nearby(self.payload, self.settings)

        self.assertEqual(
            result,
            {
                "query": "water",
                "location": "12.97, 77.59",
                "searchCenter": {"latitude": 12.97, "longitude": 77.59},
                "workerProfile": "Delivery partner / gig worker",
                "filters": filters,
                "places": places,
            },
        )
        plan_search.assert_called_once()
        nearby_search.assert_called_once_with(
            {"latitude": 12.97, "longitude": 77.59},
            filters,
            self.settings,
        )

    def test_rejects_invalid_input_before_planning(self):
        with patch("Map.app.services.search.plan_search") as plan_search:
            with self.assertRaises(SearchError):
                search_nearby(
                    {**self.payload, "workerProfile": "unsupported"},
                    self.settings,
                )
        plan_search.assert_not_called()

    def test_uses_configured_query_limit(self):
        settings = self.settings.model_copy(update={"search_max_query_length": 3})
        with self.assertRaisesRegex(SearchError, "at most 3 characters"):
            search_nearby(self.payload, settings)


if __name__ == "__main__":
    unittest.main()
