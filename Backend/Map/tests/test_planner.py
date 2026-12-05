import sys
import types
import unittest
from unittest.mock import Mock, patch

from Map.app.core.config import Settings
from Map.app.core.profiles import WORKER_PROFILES
from Map.app.llm.planner import plan_search
from Map.app.schemas.search import SearchPlan


class FakePrompt:
    messages = []

    @classmethod
    def from_messages(cls, messages):
        cls.messages = messages
        return cls()

    def __or__(self, structured_model):
        class Chain:
            def invoke(self, payload):
                return structured_model.invoke(payload)
        return Chain()


class GroqPlannerTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings(_env_file=None, groq_api_key="test-key")

    def test_uses_lcel_structured_output_and_returns_validated_plan(self):
        structured_plan = SearchPlan.model_validate(
            {
                "categories": [{"key": "amenity", "value": "drinking_water"}],
                "radius": 1500,
                "maxResultCount": 8,
            }
        )
        model = Mock()
        model.with_structured_output.return_value.invoke.return_value = structured_plan
        fake_prompts = types.ModuleType("langchain_core.prompts")
        fake_prompts.ChatPromptTemplate = FakePrompt
        fake_core = types.ModuleType("langchain_core")
        fake_core.prompts = fake_prompts

        with patch.dict(sys.modules, {
            "langchain_core": fake_core,
            "langchain_core.prompts": fake_prompts,
        }):
            with patch("Map.app.llm.planner.create_chat_model", return_value=model):
                filters = plan_search(
                    "water",
                    {"latitude": 12.97, "longitude": 77.59},
                    WORKER_PROFILES["gig_worker"],
                    self.settings,
                )

        self.assertEqual(filters["maxResultCount"], 8)
        model.with_structured_output.assert_called_once_with(
            SearchPlan,
            method="function_calling",
        )
        self.assertIn("Delivery partner / gig worker", FakePrompt.messages[0][1])
        self.assertIn("Search request", FakePrompt.messages[1][1])
        self.assertNotIn("12.97", repr(FakePrompt.messages))
        self.assertNotIn("77.59", repr(FakePrompt.messages))

    def test_uses_rules_fallback_when_api_key_is_missing(self):
        filters = plan_search(
            "water and public toilets",
            {"latitude": 1.0, "longitude": 2.0},
            WORKER_PROFILES["gig_worker"],
            Settings(_env_file=None, groq_api_key=None),
        )
        self.assertEqual(
            filters["categories"],
            [
                {"key": "amenity", "value": "drinking_water"},
                {"key": "amenity", "value": "toilets"},
            ],
        )
        self.assertEqual(filters["radius"], 1500)

    def test_falls_back_when_provider_or_langchain_raises(self):
        with patch("Map.app.llm.planner.create_chat_model", side_effect=RuntimeError("provider unavailable")):
            filters = plan_search(
                "nearby park",
                {"latitude": 1.0, "longitude": 2.0},
                WORKER_PROFILES["gig_worker"],
                self.settings,
            )
        self.assertEqual(filters["categories"], [{"key": "leisure", "value": "park"}])


if __name__ == "__main__":
    unittest.main()
