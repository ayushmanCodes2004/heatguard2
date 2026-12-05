import hashlib
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from Map.app.core.config import Settings
from HeatGuard.telegram import (
    authenticate_supabase_user,
    create_telegram_link,
    process_telegram_update,
    send_heat_alert,
)


class TelegramTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings(
            _env_file=None,
            supabase_url="https://heatguard.example",
            supabase_anon_key="anon-test-key",
            supabase_service_role_key="service-test-key",
            telegram_bot_token="bot-test-token",
            telegram_bot_username="HeatGuardTestBot",
        )

    def test_authentication_verifies_the_supabase_bearer_token(self):
        response = unittest.mock.Mock()
        response.status_code = 200
        response.ok = True
        response.json.return_value = {"id": "user-123"}
        with patch("HeatGuard.telegram.requests.get", return_value=response) as get_user:
            user_id = authenticate_supabase_user(
                "Bearer supabase-access-token",
                self.settings,
            )

        self.assertEqual(user_id, "user-123")
        get_user.assert_called_once_with(
            "https://heatguard.example/auth/v1/user",
            headers={
                "apikey": "anon-test-key",
                "Authorization": "Bearer supabase-access-token",
            },
            timeout=10,
        )

    def test_link_creation_stores_only_a_hash_and_returns_a_bot_deep_link(self):
        raw_token = "A" * 43
        with patch("HeatGuard.telegram.secrets.token_urlsafe", return_value=raw_token):
            with patch("HeatGuard.telegram._database_request", return_value=None) as database_request:
                result = create_telegram_link("user-123", self.settings)

        self.assertEqual(
            result["botLink"],
            f"https://t.me/HeatGuardTestBot?start={raw_token}",
        )
        stored_token = database_request.call_args_list[-1].kwargs["payload"]["token_hash"]
        self.assertEqual(stored_token, hashlib.sha256(raw_token.encode()).hexdigest())
        self.assertNotEqual(stored_token, raw_token)

    def test_high_alert_includes_nearby_map_search_and_is_sent_once(self):
        with patch(
            "HeatGuard.telegram._database_request",
            side_effect=[
                [{"telegram_chat_id": "123456"}],
                None,
                [{"user_id": "user-123", "event_id": "event-123"}],
            ],
        ):
            with patch("HeatGuard.telegram._send_telegram_message") as send_message:
                result = send_heat_alert(
                    "user-123",
                    "event-123",
                    "HIGH",
                    29.4,
                    13.0827,
                    77.595,
                    self.settings,
                )

        self.assertEqual(result, {"sent": True, "reason": "delivered"})
        chat_id, message, _ = send_message.call_args.args
        self.assertEqual(chat_id, "123456")
        self.assertIn("HeatGuard HIGH heat alert", message)
        self.assertIn("WBGT: 29.4°C", message)
        query = parse_qs(urlparse(message.split("Nearby water and cooling places: ")[1]).query)
        self.assertEqual(query["query"], ["cooling places and drinking water near 13.0827,77.595"])

    def test_duplicate_alert_event_does_not_send_twice(self):
        with patch(
            "HeatGuard.telegram._database_request",
            side_effect=[
                [{"telegram_chat_id": "123456"}],
                None,
                None,
            ],
        ):
            with patch("HeatGuard.telegram._send_telegram_message") as send_message:
                result = send_heat_alert(
                    "user-123",
                    "event-123",
                    "EXTREME",
                    32.1,
                    13.0,
                    77.5,
                    self.settings,
                )

        self.assertEqual(result, {"sent": False, "reason": "duplicate"})
        send_message.assert_not_called()

    def test_start_webhook_links_only_the_chat_with_the_one_time_token(self):
        raw_token = "A" * 43
        with patch(
            "HeatGuard.telegram._database_request",
            side_effect=[
                [{"user_id": "user-123"}],
                [{"user_id": "user-123"}],
                [{"user_id": "user-123"}],
                None,
            ],
        ) as database_request:
            with patch("HeatGuard.telegram._send_telegram_message") as send_message:
                process_telegram_update(
                    {
                        "message": {
                            "text": f"/start {raw_token}",
                            "chat": {"id": 123456},
                            "from": {"username": "worker"},
                        }
                    },
                    self.settings,
                )

        calls = database_request.call_args_list
        self.assertEqual(
            calls[0].kwargs["params"]["token_hash"],
            f"eq.{hashlib.sha256(raw_token.encode()).hexdigest()}",
        )
        self.assertEqual(calls[1].kwargs["params"]["consumed_at"], "is.null")
        self.assertEqual(calls[2].kwargs["payload"]["user_id"], "user-123")
        self.assertEqual(calls[2].kwargs["payload"]["telegram_chat_id"], "123456")
        self.assertIn("connected to HeatGuard", send_message.call_args.args[1])


if __name__ == "__main__":
    unittest.main()
