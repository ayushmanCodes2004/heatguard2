import os
import unittest
from unittest.mock import patch

from pydantic import ValidationError

from Map.app.core.config import Settings


class SettingsTests(unittest.TestCase):
    @patch.dict(
        os.environ,
        {
            "GROQ_API_KEY": "test-key",
            "GROQ_MODEL": "test/model",
            "PORT": "4310",
            "OVERPASS_TIMEOUT_SECONDS": "32",
        },
        clear=True,
    )
    def test_reads_environment_settings_and_keeps_secret_masked(self):
        settings = Settings(_env_file=None)
        self.assertEqual(settings.groq_model, "test/model")
        self.assertEqual(settings.port, 4310)
        self.assertEqual(settings.overpass_timeout_seconds, 32)
        self.assertNotEqual(str(settings.groq_api_key), "test-key")
        self.assertEqual(settings.groq_api_key.get_secret_value(), "test-key")

    def test_rejects_inconsistent_radius_configuration(self):
        with self.assertRaises(ValidationError):
            Settings(
                _env_file=None,
                search_min_radius_meters=2000,
                search_max_radius_meters=1000,
            )

    def test_rejects_default_result_count_above_configured_limit(self):
        with self.assertRaises(ValidationError):
            Settings(
                _env_file=None,
                search_default_result_count=10,
                search_max_result_count=5,
            )

    def test_rejects_map_style_urls_with_credentials_or_query_keys(self):
        for style_url in (
            "http://tiles.example/{z}/{x}/{y}.png",
            "https://tiles.example/{z}/{x}/{y}.png?key=secret",
            "https://user:password@tiles.example/{z}/{x}/{y}.png",
        ):
            with self.subTest(style_url=style_url):
                with self.assertRaises(ValidationError):
                    Settings(_env_file=None, map_style_url=style_url)

    def test_rejects_short_plan_signing_secret(self):
        with self.assertRaises(ValidationError):
            Settings(_env_file=None, plan_signing_secret="too-short")


if __name__ == "__main__":
    unittest.main()
