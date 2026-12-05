import unittest
from unittest.mock import Mock
from urllib.parse import parse_qs, urlparse

from Map.app.core.config import Settings
from Map.app.core.errors import SearchError
from Map.app.services.nominatim import NominatimLookup, build_nominatim_osm_id


class NominatimTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings(
            _env_file=None,
            nominatim_request_interval_seconds=0,
        )

    def test_resolves_osm_feature_coordinates_and_caches_lookup(self):
        request_json = Mock(return_value=[{"lat": "12.9716", "lon": "77.5946"}])
        lookup = NominatimLookup(self.settings, request_func=request_json)
        payload = {"osmType": "way", "osmId": 123}

        first = lookup.resolve(payload)
        second = lookup.resolve(payload)

        self.assertEqual(first, {"latitude": 12.9716, "longitude": 77.5946})
        self.assertIs(second, first)
        self.assertEqual(request_json.call_count, 1)
        self.assertEqual(
            parse_qs(urlparse(request_json.call_args.args[0]).query)["osm_ids"],
            ["W123"],
        )

    def test_rate_limits_uncached_lookups(self):
        now = [1000.0]
        sleeps = []

        def sleep(delay):
            sleeps.append(delay)
            now[0] += delay

        request_json = Mock(
            side_effect=[
                [{"lat": "12.97", "lon": "77.59"}],
                [{"lat": "12.98", "lon": "77.60"}],
            ]
        )
        settings = self.settings.model_copy(
            update={"nominatim_request_interval_seconds": 1.1}
        )
        lookup = NominatimLookup(
            settings,
            request_func=request_json,
            clock=lambda: now[0],
            sleep=sleep,
        )

        lookup.resolve({"osmType": "node", "osmId": 1})
        now[0] += 0.2
        lookup.resolve({"osmType": "node", "osmId": 2})

        self.assertEqual(len(sleeps), 1)
        self.assertAlmostEqual(sleeps[0], 0.9)

    def test_rejects_invalid_osm_feature_references(self):
        for payload in (
            {"osmType": "unknown", "osmId": 123},
            {"osmType": "node", "osmId": "1;W2"},
            {"osmType": "node", "osmId": True},
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(SearchError):
                    build_nominatim_osm_id(payload)

    def test_rejects_invalid_nominatim_coordinates(self):
        lookup = NominatimLookup(
            self.settings,
            request_func=Mock(return_value=[{"lat": "NaN", "lon": "5"}]),
        )
        with self.assertRaisesRegex(SearchError, "invalid place coordinates"):
            lookup.resolve({"osmType": "node", "osmId": 1})


if __name__ == "__main__":
    unittest.main()
