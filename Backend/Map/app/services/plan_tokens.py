"""Optional HMAC tokens to bind client-returned search plans to the server plan."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import Any

from Map.app.core.config import Settings


def _plan_payload(
    plan: dict[str, Any],
    risk_band: str,
    worker_profile: str,
    issued_at: int,
) -> dict[str, Any]:
    return {
        "v": 1,
        "issued_at": issued_at,
        "risk_band": risk_band,
        "worker_profile": worker_profile,
        "query": plan["query"],
        "categories": plan["categories"],
        "radius": plan["radius"],
        "maxResultCount": plan["maxResultCount"],
        "planningMode": plan.get("planningMode", "rules"),
    }


def _encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def create_plan_token(
    plan: dict[str, Any],
    risk_band: str,
    worker_profile: str,
    settings: Settings,
) -> str | None:
    secret = settings.plan_signing_secret
    if secret is None or not secret.get_secret_value():
        return None
    payload = _plan_payload(plan, risk_band, worker_profile, int(time.time()))
    payload_bytes = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    signature = hmac.new(
        secret.get_secret_value().encode("utf-8"),
        payload_bytes,
        hashlib.sha256,
    ).digest()
    return f"{_encode(payload_bytes)}.{_encode(signature)}"


def verify_plan_token(
    token: str | None,
    plan: dict[str, Any],
    risk_band: str,
    worker_profile: str,
    settings: Settings,
) -> bool:
    secret = settings.plan_signing_secret
    if not token or secret is None or not secret.get_secret_value():
        return False
    try:
        encoded_payload, encoded_signature = token.split(".", 1)
        payload_bytes = _decode(encoded_payload)
        supplied_signature = _decode(encoded_signature)
        expected_signature = hmac.new(
            secret.get_secret_value().encode("utf-8"),
            payload_bytes,
            hashlib.sha256,
        ).digest()
        if not hmac.compare_digest(supplied_signature, expected_signature):
            return False
        payload = json.loads(payload_bytes)
        issued_at = payload.get("issued_at")
        now = int(time.time())
        if not isinstance(issued_at, int) or issued_at > now:
            return False
        if now - issued_at > settings.plan_token_ttl_seconds:
            return False
        expected_payload = _plan_payload(
            plan,
            risk_band,
            worker_profile,
            issued_at,
        )
        return payload == expected_payload
    except Exception:
        # Malformed/untrusted client tokens are an ordinary verification miss.
        return False
