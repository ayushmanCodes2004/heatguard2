import json
from typing import Any

from fastapi import Request

from Map.app.core.config import get_settings
from Map.app.core.errors import SearchError


async def read_json_body(request: Request) -> Any:
    settings = get_settings()
    try:
        content_length = int(request.headers.get("content-length", "0"))
    except ValueError as error:
        raise SearchError("Invalid Content-Length header.", 400) from error
    if content_length < 0:
        raise SearchError("Invalid Content-Length header.", 400)
    if content_length > settings.max_request_bytes:
        raise SearchError("Request body is too large.", 413)

    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > settings.max_request_bytes:
            raise SearchError("Request body is too large.", 413)
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise SearchError("Request must contain valid JSON.", 400) from error
