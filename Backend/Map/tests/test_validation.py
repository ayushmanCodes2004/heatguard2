import unittest

from pydantic import ValidationError

from Map.app.core.config import Settings
from Map.app.core.errors import SearchError
from Map.app.core.profiles import validate_worker_profile
from Map.app.schemas.search import SearchPlan, validate_search_filters
from Map.app.utils.coordinates import parse_coordinates


class CoordinateValidationTests(unittest.TestCase):
    def test_parses_valid_coordinates_and_bounds(self):
        self.assertEqual(
            parse_coordinates("12.9716", "77.5946"),
            {"latitude": 12.9716, "longitude": 77.5946},
        )
        self.assertEqual(
            parse_coordinates("-90", "180"),
            {"latitude": -90.0, "longitude": 180.0},
        )

    def test_rejects_invalid_coordinates(self):
        for latitude, longitude in [
            ("", "77.5"),
            ("north", "77.5"),
            ("90.1", "77.5"),
            ("12.5", "181"),
            (True, "0"),
        ]:
            with self.subTest(latitude=latitude, longitude=longitude):
                with self.assertRaises(SearchError):
                    parse_coordinates(latitude, longitude)


class SearchPlanValidationTests(unittest.TestCase):
    def test_validates_categories_and_deduplicates(self):
        filters = validate_search_filters(
            {
                "categories": [
                    {"key": "amenity", "value": "drinking_water"},
                    {"key": "amenity", "value": "drinking_water"},
                    {"key": "leisure", "value": "park"},
                ],
                "radius": 1200,
                "maxResultCount": 8,
            },
            Settings(_env_file=None),
        )
        self.assertEqual(
            filters,
            {
                "categories": [
                    {"key": "amenity", "value": "drinking_water"},
                    {"key": "leisure", "value": "park"},
                ],
                "radius": 1200,
                "maxResultCount": 8,
            },
        )

    def test_rejects_invalid_tool_arguments_with_pydantic(self):
        with self.assertRaises(ValidationError):
            SearchPlan.model_validate(
                {
                    "categories": [{"key": "unknown", "value": "park"}],
                    "radius": 1000,
                    "maxResultCount": 10,
                }
            )

    def test_rejects_filters_outside_configured_limits(self):
        settings = Settings(
            _env_file=None,
            search_max_radius_meters=1500,
            search_default_result_count=5,
            search_max_result_count=5,
            search_max_categories=2,
        )
        with self.assertRaisesRegex(SearchError, "search radius"):
            validate_search_filters(
                {
                    "categories": [{"key": "amenity", "value": "toilets"}],
                    "radius": 2000,
                    "maxResultCount": 5,
                },
                settings,
            )

    def test_rejects_invalid_search_filters(self):
        valid = {
            "categories": [{"key": "amenity", "value": "toilets"}],
            "radius": 1000,
            "maxResultCount": 10,
        }
        for change in (
            {"radius": 10_001},
            {"radius": True},
            {"maxResultCount": 0},
            {"categories": [{"key": "unknown", "value": "park"}]},
            {"categories": [{"key": "amenity", "value": 'toilets"];out;'}]},
            {"unexpected": True},
        ):
            with self.subTest(change=change):
                with self.assertRaises(SearchError):
                    validate_search_filters({**valid, **change}, Settings(_env_file=None))


class WorkerProfileTests(unittest.TestCase):
    def test_preserves_worker_profiles_and_rejects_unknown_role(self):
        self.assertEqual(
            validate_worker_profile("gig_worker")["label"],
            "Delivery partner / gig worker",
        )
        self.assertEqual(
            validate_worker_profile("traffic_police")["label"],
            "Traffic police",
        )
        self.assertEqual(
            validate_worker_profile("construction_worker")["label"],
            "Construction worker",
        )
        with self.assertRaises(SearchError):
            validate_worker_profile("unknown")


if __name__ == "__main__":
    unittest.main()
