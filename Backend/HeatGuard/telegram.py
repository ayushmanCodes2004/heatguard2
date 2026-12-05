import hashlib
import logging
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlencode

import requests
from fastapi import HTTPException

from Map.app.core.config import Settings, get_settings
from Map.app.schemas.heat_safety import default_heat_recommendation


logger = logging.getLogger("heatguard.telegram")
_REQUEST_TIMEOUT_SECONDS = 10


def _require_supabase(settings: Settings) -> tuple[str, str, str]:
    if not (
        settings.supabase_url
        and settings.supabase_anon_key
        and settings.supabase_service_role_key
    ):
        raise HTTPException(
            status_code=503,
            detail="Telegram notifications are not configured on the backend.",
        )
    return (
        settings.supabase_url.rstrip("/"),
        settings.supabase_anon_key.get_secret_value(),
        settings.supabase_service_role_key.get_secret_value(),
    )


def _require_bot(settings: Settings) -> tuple[str, str]:
    if not (settings.telegram_bot_token and settings.telegram_bot_username):
        raise HTTPException(
            status_code=503,
            detail="Telegram notifications are not configured on the backend.",
        )
    username = settings.telegram_bot_username.removeprefix("@")
    if not re.fullmatch(r"[A-Za-z0-9_]{5,32}", username):
        raise HTTPException(
            status_code=503,
            detail="The Telegram bot username is not configured correctly.",
        )
    return settings.telegram_bot_token.get_secret_value(), username


def authenticate_supabase_user(
    authorization: str | None,
    settings: Settings | None = None,
) -> str:
    settings = settings or get_settings()
    supabase_url, anon_key, _ = _require_supabase(settings)
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="A valid HeatGuard sign-in is required.")

    try:
        response = requests.get(
            f"{supabase_url}/auth/v1/user",
            headers={
                "apikey": anon_key,
                "Authorization": authorization,
            },
            timeout=_REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        logger.warning("Supabase authentication request failed (%s).", type(error).__name__)
        raise HTTPException(
            status_code=503,
            detail="Could not verify your HeatGuard sign-in.",
        ) from error

    if response.status_code in (401, 403):
        raise HTTPException(status_code=401, detail="Your HeatGuard sign-in has expired.")
    if not response.ok:
        logger.warning("Supabase authentication returned HTTP %s.", response.status_code)
        raise HTTPException(
            status_code=503,
            detail="Could not verify your HeatGuard sign-in.",
        )

    try:
        user_id = response.json().get("id")
    except (ValueError, AttributeError):
        user_id = None
    if not isinstance(user_id, str):
        raise HTTPException(status_code=401, detail="Your HeatGuard sign-in is invalid.")
    return user_id


def _database_request(
    method: str,
    table: str,
    *,
    params: dict[str, str] | None = None,
    payload: dict[str, Any] | None = None,
    prefer: str | None = None,
    allow_conflict: bool = False,
    settings: Settings | None = None,
) -> Any:
    settings = settings or get_settings()
    supabase_url, _, service_key = _require_supabase(settings)
    headers = {
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
        "Content-Type": "application/json",
    }
    if prefer:
        headers["Prefer"] = prefer

    try:
        response = requests.request(
            method,
            f"{supabase_url}/rest/v1/{table}",
            headers=headers,
            params=params,
            json=payload,
            timeout=_REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        logger.warning("Supabase database request failed (%s).", type(error).__name__)
        raise HTTPException(
            status_code=503,
            detail="Telegram notification storage is temporarily unavailable.",
        ) from error

    if allow_conflict and response.status_code == 409:
        return None
    if not response.ok:
        logger.warning(
            "Supabase database request for %s returned HTTP %s.",
            table,
            response.status_code,
        )
        raise HTTPException(
            status_code=503,
            detail="Telegram notification storage is temporarily unavailable.",
        )
    if not response.content:
        return None
    try:
        return response.json()
    except ValueError:
        return None


def _send_telegram_message(
    chat_id: str,
    text: str,
    settings: Settings,
) -> None:
    bot_token, _ = _require_bot(settings)
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{bot_token}/sendMessage",
            json={"chat_id": chat_id, "text": text, "disable_web_page_preview": False},
            timeout=_REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        logger.warning("Telegram sendMessage request failed (%s).", type(error).__name__)
        raise HTTPException(
            status_code=502,
            detail="Telegram could not be reached. Retry the alert.",
        ) from error
    if not response.ok:
        logger.warning("Telegram sendMessage returned HTTP %s.", response.status_code)
        raise HTTPException(
            status_code=502,
            detail="Telegram could not deliver the alert. Retry the alert.",
        )
    try:
        delivered = response.json().get("ok") is True
    except (ValueError, AttributeError):
        delivered = False
    if not delivered:
        logger.warning("Telegram sendMessage did not confirm delivery.")
        raise HTTPException(
            status_code=502,
            detail="Telegram could not deliver the alert. Retry the alert.",
        )


def create_telegram_link(
    user_id: str,
    settings: Settings | None = None,
) -> dict[str, Any]:
    settings = settings or get_settings()
    _require_supabase(settings)
    _, username = _require_bot(settings)

    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=10)
    _database_request(
        "DELETE",
        "telegram_link_tokens",
        params={"expires_at": f"lt.{now.isoformat()}"},
        settings=settings,
    )
    _database_request(
        "DELETE",
        "telegram_link_tokens",
        params={"consumed_at": "not.is.null"},
        settings=settings,
    )
    _database_request(
        "DELETE",
        "telegram_link_tokens",
        params={"user_id": f"eq.{user_id}"},
        settings=settings,
    )
    _database_request(
        "POST",
        "telegram_link_tokens",
        payload={
            "user_id": user_id,
            "token_hash": token_hash,
            "expires_at": expires_at.isoformat(),
        },
        prefer="return=minimal",
        settings=settings,
    )
    return {
        "botLink": f"https://t.me/{username}?{urlencode({'start': token})}",
        "expiresInSeconds": 600,
    }


def get_telegram_status(
    user_id: str,
    settings: Settings | None = None,
) -> dict[str, bool]:
    settings = settings or get_settings()
    _require_supabase(settings)
    _require_bot(settings)
    rows = _database_request(
        "GET",
        "telegram_connections",
        params={"user_id": f"eq.{user_id}", "select": "user_id", "limit": "1"},
        settings=settings,
    )
    return {"linked": bool(rows)}


def unlink_telegram(
    user_id: str,
    settings: Settings | None = None,
) -> dict[str, bool]:
    settings = settings or get_settings()
    _require_supabase(settings)
    _require_bot(settings)
    _database_request(
        "DELETE",
        "telegram_connections",
        params={"user_id": f"eq.{user_id}"},
        settings=settings,
    )
    _database_request(
        "DELETE",
        "telegram_link_tokens",
        params={"user_id": f"eq.{user_id}"},
        settings=settings,
    )
    return {"linked": False}


def send_heat_alert(
    user_id: str,
    event_id: str,
    risk_band: str,
    wbgt: float,
    latitude: float,
    longitude: float,
    settings: Settings | None = None,
) -> dict[str, Any]:
    settings = settings or get_settings()
    _require_supabase(settings)
    _require_bot(settings)
    connections = _database_request(
        "GET",
        "telegram_connections",
        params={
            "user_id": f"eq.{user_id}",
            "select": "telegram_chat_id",
            "limit": "1",
        },
        settings=settings,
    )
    if not connections:
        return {"sent": False, "reason": "not_linked"}

    retention_cutoff = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    _database_request(
        "DELETE",
        "telegram_alert_deliveries",
        params={
            "user_id": f"eq.{user_id}",
            "created_at": f"lt.{retention_cutoff}",
        },
        settings=settings,
    )
    inserted = _database_request(
        "POST",
        "telegram_alert_deliveries",
        payload={"user_id": user_id, "event_id": event_id},
        prefer="return=representation",
        allow_conflict=True,
        settings=settings,
    )
    if inserted is None:
        return {"sent": False, "reason": "duplicate"}

    map_query = f"cooling places and drinking water near {latitude},{longitude}"
    map_link = "https://www.google.com/maps/search/?" + urlencode({"api": "1", "query": map_query})
    message = (
        f"HeatGuard {risk_band} heat alert\n"
        f"WBGT: {wbgt:.1f}°C\n"
        f"{default_heat_recommendation(risk_band)}\n\n"
        f"Nearby water and cooling places: {map_link}"
    )
    try:
        _send_telegram_message(
            str(connections[0]["telegram_chat_id"]),
            message,
            settings,
        )
    except HTTPException:
        _database_request(
            "DELETE",
            "telegram_alert_deliveries",
            params={
                "user_id": f"eq.{user_id}",
                "event_id": f"eq.{event_id}",
            },
            settings=settings,
        )
        raise
    return {"sent": True, "reason": "delivered"}


def process_telegram_update(
    update: dict[str, Any],
    settings: Settings | None = None,
) -> None:
    settings = settings or get_settings()
    message = update.get("message")
    if not isinstance(message, dict):
        return
    text = message.get("text")
    chat = message.get("chat")
    sender = message.get("from")
    if not isinstance(text, str) or not isinstance(chat, dict):
        return
    match = re.fullmatch(r"/start(?:@\w+)?(?:\s+([^\s]+))?", text.strip())
    if not match:
        return

    chat_id = str(chat.get("id", ""))
    if not chat_id or not chat_id.lstrip("-").isdigit():
        return
    raw_token = match.group(1)
    if not raw_token or not re.fullmatch(r"[A-Za-z0-9_-]{32,64}", raw_token):
        _send_telegram_message(
            chat_id,
            "To connect Telegram, create a link from the HeatGuard dashboard and open it here.",
            settings,
        )
        return

    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc).isoformat()
    tokens = _database_request(
        "GET",
        "telegram_link_tokens",
        params={
            "token_hash": f"eq.{token_hash}",
            "consumed_at": "is.null",
            "expires_at": f"gt.{now}",
            "select": "user_id",
            "limit": "1",
        },
        settings=settings,
    )
    if not tokens:
        existing_connection = _database_request(
            "GET",
            "telegram_connections",
            params={
                "telegram_chat_id": f"eq.{chat_id}",
                "select": "user_id",
                "limit": "1",
            },
            settings=settings,
        )
        response_text = (
            "This Telegram account is already connected to HeatGuard."
            if existing_connection
            else "That HeatGuard link has expired. Create a fresh Telegram link from your dashboard."
        )
        _send_telegram_message(
            chat_id,
            response_text,
            settings,
        )
        return

    user_id = tokens[0]["user_id"]
    consumed_token = _database_request(
        "PATCH",
        "telegram_link_tokens",
        params={
            "token_hash": f"eq.{token_hash}",
            "consumed_at": "is.null",
            "expires_at": f"gt.{now}",
        },
        payload={"consumed_at": now},
        prefer="return=representation",
        settings=settings,
    )
    if not consumed_token:
        return

    telegram_username = sender.get("username") if isinstance(sender, dict) else None
    connection = _database_request(
        "POST",
        "telegram_connections",
        payload={
            "user_id": user_id,
            "telegram_chat_id": chat_id,
            "telegram_username": telegram_username,
        },
        prefer="resolution=merge-duplicates,return=representation",
        allow_conflict=True,
        settings=settings,
    )
    if connection is None:
        _send_telegram_message(
            chat_id,
            "This Telegram account is already connected to another HeatGuard account.",
            settings,
        )
        return

    _send_telegram_message(
        chat_id,
        "Your Telegram account is connected to HeatGuard. You will receive HIGH and EXTREME heat alerts here. Use the dashboard to disconnect at any time.",
        settings,
    )

