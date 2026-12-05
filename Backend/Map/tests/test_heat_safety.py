import sys
import types
import unittest
from unittest.mock import Mock, patch

from Map.app.core.config import Settings
from Map.app.core.errors import SearchError
from Map.app.llm.heat_safety_planner import plan_heat_safety
from Map.app.schemas.heat_safety import (
    HeatSafetySearchPlan,
    validate_heat_safety_plan,
)
from Map.app.services.heat_safety import search_heat_safety_places
from Map.app.services.plan_tokens import create_plan_token


def valid_plan(settings=None):
    plan = {
        "recommendation": "Ignore this client-supplied recommendation.",
        "query": "Nearby water and rest places",
        "explanation": "Ignore this client-supplied explanation.",
        "categories": [
            {"key": "amenity", "value": "drinking_water"},
            {"key": "leisure", "value": "park"},
        ],
        "radius": 1200,
        "maxResultCount": 8,
        "planningMode": "rules",
    }
    if settings is not None:
        token = create_plan_token(plan, "HIGH", "gig_worker", settings)
        if token:
            plan["planToken"] = token
    return plan


class FakePrompt:
    messages = []

    @classmethod
    def from_messages(cls, messages):
        cls.messages = messages
        return cls()

    def __or__(self, structured_model):
        class Chain:
            def invoke(self, _payload):
                return structured_model.invoke({})
        return Chain()


class HeatSafetyPlanTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings(_env_file=None, groq_api_key="test-key", plan_signing_secret="unit-test-secret-that-is-very-long-12345")

    def test_uses_lcel_structured_output_without_sending_coordinates(self):
        structured_plan = HeatSafetySearchPlan.model_validate(
            {
                "recommendation": "Take a break in a cool, shaded place and notify your supervisor.",
                "query": "Nearby water and rest places",
                "categories": [
                    {"key": "amenity", "value": "drinking_water"},
                    {"key": "leisure", "value": "park"},
                ],
                "radius": 1200,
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
            with patch("Map.app.llm.heat_safety_planner.create_chat_model", return_value=model):
                result = plan_heat_safety("HIGH", "gig_worker", settings=self.settings)

        self.assertEqual(result["planningMode"], "llm")
        self.assertEqual(result["query"], "Nearby water and rest places")
        self.assertEqual(result["categories"][0], {"key": "amenity", "value": "drinking_water"})
        self.assertIn("cool", result["recommendation"].lower())
        model.with_structured_output.assert_called_once_with(
            HeatSafetySearchPlan,
            method="function_calling",
        )
        messages = FakePrompt.messages
        self.assertIn("HIGH", messages[1][1])
        self.assertIn("Delivery partner / gig worker", messages[1][1])
        self.assertNotIn("latitude", messages[1][1])
        self.assertNotIn("longitude", messages[1][1])
        self.assertNotIn("water quantities", messages[0][1].lower())
        self.assertIn("not a medical or occupational-safety advisor", messages[0][1])

    def test_falls_back_to_rules_when_groq_key_is_missing(self):
        result = plan_heat_safety(
            "HIGH",
            "gig_worker",
            requested_query="drinking water and shade",
            settings=Settings(_env_file=None, groq_api_key=None),
        )
        self.assertEqual(result["planningMode"], "rules")
        self.assertEqual(result["query"], "drinking water and shade")
        self.assertTrue(result["categories"])

    def test_rejects_unapproved_categories_and_out_of_range_filters(self):
        with self.assertRaisesRegex(SearchError, "unsupported place category"):
            validate_heat_safety_plan(
                {**valid_plan(), "categories": [{"key": "shop", "value": "supermarket"}]},
                self.settings,
                risk_band="HIGH",
            )
        with self.assertRaises(SearchError):
            validate_heat_safety_plan({**valid_plan(), "radius": 10_001}, self.settings)

    def test_backend_overwrites_untrusted_llm_or_client_safety_copy(self):
        result = validate_heat_safety_plan(
            valid_plan(),
            self.settings,
            risk_band="EXTREME",
        )
        self.assertIn("Pause strenuous activity", result["recommendation"])
        self.assertNotIn("Ignore this client", result["recommendation"])
        self.assertEqual(result["explanation"], "")

    def test_rejects_oversized_text_and_invalid_schema_fields(self):
        with self.assertRaisesRegex(SearchError, "invalid plan"):
            validate_heat_safety_plan(
                {**valid_plan(), "recommendation": "x" * 181},
                self.settings,
            )
        with self.assertRaisesRegex(SearchError, "invalid plan"):
            validate_heat_safety_plan(
                {**valid_plan(), "recommendation": "safe " * 23},
                self.settings,
            )

    def test_recommendation_is_one_line_and_does_not_include_prescriptions(self):
        result = validate_heat_safety_plan(
            {**valid_plan(), "recommendation": "Take a cool shaded break and tell your supervisor."},
            self.settings,
            risk_band="HIGH",
        )
        self.assertEqual(result["recommendation"], "Take a cool shaded break and tell your supervisor.")
        with self.assertRaisesRegex(SearchError, "invalid plan"):
            validate_heat_safety_plan(
                {**valid_plan(), "recommendation": "Drink 500 ml every hour and rest for 15 minutes."},
                self.settings,
                risk_band="HIGH",
            )
        with self.assertRaisesRegex(SearchError, "invalid plan"):
            validate_heat_safety_plan(
                {**valid_plan(), "recommendation": "Take a cool break. Tell your supervisor."},
                self.settings,
                risk_band="HIGH",
            )

    @patch("Map.app.services.heat_safety.nearby_search")
    def test_search_uses_validated_filters_and_reports_rules_planner(self, nearby_search):
        places = [{"name": "Water Point", "latitude": 12.971, "longitude": 77.59, "distanceMeters": 111}]
        nearby_search.return_value = places
        payload = {
            "latitude": 12.97,
            "longitude": 77.59,
            "risk_band": "HIGH",
            "worker_profile": "gig_worker",
            "query": "Nearby water and rest places",
            "plan": valid_plan(self.settings),
        }

        result = search_heat_safety_places(payload, self.settings)

        self.assertEqual(result["places"], places)
        self.assertEqual(result["query"], payload["query"])
        self.assertEqual(result["planningMode"], "rules")
        nearby_search.assert_called_once_with(
            {"latitude": 12.97, "longitude": 77.59},
            {
                "categories": valid_plan(self.settings)["categories"],
                "radius": 1200,
                "maxResultCount": 8,
            },
            self.settings,
        )

    @patch("Map.app.services.heat_safety.nearby_search")
    def test_replans_edited_query_and_does_not_fabricate_results(self, nearby_search):
        with patch(
            "Map.app.services.heat_safety.plan_heat_safety",
            return_value={**valid_plan(), "query": "Water refill", "planningMode": "rules"},
        ) as plan_heat_safety:
            nearby_search.return_value = []
            payload = {
                "latitude": 12.97,
                "longitude": 77.59,
                "risk_band": "HIGH",
                "worker_profile": "gig_worker",
                "query": "Water refill",
                "plan": valid_plan(self.settings),
            }
            result = search_heat_safety_places(payload, self.settings)

        plan_heat_safety.assert_called_once()
        self.assertEqual(result["places"], [])
        self.assertEqual(result["query"], "Water refill")
        nearby_search.side_effect = SearchError("OpenStreetMap is busy.", 503)
        with self.assertRaisesRegex(SearchError, "OpenStreetMap is busy"):
            search_heat_safety_places({**payload, "query": valid_plan(self.settings)["query"]}, self.settings)

    @patch("Map.app.services.heat_safety.nearby_search")
    def test_empty_place_search_expands_radius_until_results_are_found(self, nearby_search):
        places = [{"name": "Cool Rest Area", "latitude": 12.971, "longitude": 77.59}]
        nearby_search.side_effect = [[], [], places]
        payload = {
            "latitude": 12.97,
            "longitude": 77.59,
            "risk_band": "HIGH",
            "worker_profile": "gig_worker",
            "query": "Nearby water and rest places",
            "plan": valid_plan(self.settings),
        }
        result = search_heat_safety_places(payload, self.settings)
        self.assertEqual(result["places"], places)
        self.assertEqual(result["searchAttempts"], 3)
        self.assertGreater(result["searchRadiusMeters"], 1200)
        self.assertEqual(nearby_search.call_count, 3)

    def test_signed_plan_token_detects_tampering_and_expires_by_contract(self):
        from Map.app.services.plan_tokens import verify_plan_token

        plan = valid_plan()
        token = create_plan_token(plan, "HIGH", "gig_worker", self.settings)
        self.assertTrue(verify_plan_token(token, plan, "HIGH", "gig_worker", self.settings))
        tampered = {**plan, "radius": 3000}
        self.assertFalse(verify_plan_token(token, tampered, "HIGH", "gig_worker", self.settings))
        self.assertFalse(verify_plan_token(token, plan, "EXTREME", "gig_worker", self.settings))
        self.assertFalse(verify_plan_token(token, plan, "HIGH", "traffic_police", self.settings))

    @patch("Map.app.services.heat_safety.nearby_search")
    def test_missing_plan_token_forces_server_side_replanning(self, nearby_search):
        payload = {
            "latitude": 12.97,
            "longitude": 77.59,
            "risk_band": "HIGH",
            "worker_profile": "gig_worker",
            "query": "Nearby water and rest places",
            "plan": valid_plan(),
        }
        with patch(
            "Map.app.services.heat_safety.plan_heat_safety",
            return_value={**valid_plan(), "planningMode": "rules"},
        ) as planner:
            nearby_search.return_value = []
            search_heat_safety_places(payload, self.settings)
        planner.assert_called_once()


if __name__ == "__main__":
    unittest.main()
