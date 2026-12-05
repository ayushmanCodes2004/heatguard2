import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from Map.app.core.errors import SearchError


def request_json(
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
    timeout: float,
) -> object:
    request = Request(url, data=body, headers=headers or {}, method=method)
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise SearchError(f"HTTP {error.code}: {details[:500]}", error.code) from error
    except URLError as error:
        raise SearchError(
            f"Could not connect to an external search service: {error.reason}",
            502,
        ) from error
    except TimeoutError as error:
        raise SearchError("An external search service timed out. Please try again.", 502) from error
    except json.JSONDecodeError as error:
        raise SearchError("An external search service returned invalid JSON.", 502) from error
