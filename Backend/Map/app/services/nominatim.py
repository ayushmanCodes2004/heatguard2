import re
import logging
import threading
import time
from collections import OrderedDict
from typing import Callable
from urllib.parse import urlencode

from Map.app.core.config import Settings, get_settings
from Map.app.core.errors import SearchError
from Map.app.services.http import request_json
from Map.app.utils.coordinates import parse_nominatim_coordinates


logger = logging.getLogger(__name__)

OSM_TYPE_PREFIXES = {"node": "N", "way": "W", "relation": "R"}
MAX_SAFE_INTEGER = 9_007_199_254_740_991


def build_nominatim_osm_id(payload: dict[str, object]) -> str:
    osm_type = payload.get("osmType")
    prefix = OSM_TYPE_PREFIXES.get(osm_type) if isinstance(osm_type, str) else None
    osm_id = payload.get("osmId")
    if isinstance(osm_id, bool):
        id_text = ""
    elif isinstance(osm_id, int):
        id_text = str(osm_id)
    elif isinstance(osm_id, str):
        id_text = osm_id
    else:
        id_text = ""

    if not prefix or not re.fullmatch(r"[1-9]\d*", id_text):
        raise SearchError("Invalid OpenStreetMap place reference.", 400)
    if int(id_text) > MAX_SAFE_INTEGER:
        raise SearchError("Invalid OpenStreetMap place reference.", 400)
    return f"{prefix}{id_text}"


class NominatimLookup:
    def __init__(
        self,
        settings: Settings | None = None,
        request_func: Callable[..., object] | None = None,
        clock: Callable[[], float] | None = None,
        sleep: Callable[[float], None] | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._request_json = request_func or request_json
        self._clock = clock or time.monotonic
        self._sleep = sleep or time.sleep
        self._lock = threading.Lock()
        self._last_request_at = 0.0
        self._coordinate_cache: OrderedDict[str, dict[str, float]] = OrderedDict()

    def resolve(self, payload: object) -> dict[str, float]:
        if not isinstance(payload, dict):
            raise SearchError("Request body must be a JSON object.", 400)
        osm_id = build_nominatim_osm_id(payload)

        with self._lock:
            if osm_id in self._coordinate_cache:
                self._coordinate_cache.move_to_end(osm_id)
                return self._coordinate_cache[osm_id]

            delay = max(
                0.0,
                self.settings.nominatim_request_interval_seconds
                - (self._clock() - self._last_request_at),
            )
            if delay:
                self._sleep(delay)

            url = (
                f"{self.settings.nominatim_lookup_url}?"
                f"{urlencode({'osm_ids': osm_id, 'format': 'jsonv2'})}"
            )
            self._last_request_at = self._clock()
            try:
                places = self._request_json(
                    url,
                    headers={
                        "Accept": "application/json",
                        "User-Agent": self.settings.nominatim_user_agent,
                    },
                    timeout=self.settings.nominatim_timeout_seconds,
                )
            except SearchError as error:
                logger.warning("Nominatim lookup failed (%s).", type(error).__name__)
                raise SearchError(
                    "OpenStreetMap could not look up this place. Try again shortly.",
                    502,
                ) from error

            if not isinstance(places, list) or not places:
                raise SearchError("Nominatim could not find coordinates for this place.", 404)
            coordinates = parse_nominatim_coordinates(places[0])
            if self.settings.nominatim_cache_size:
                self._coordinate_cache[osm_id] = coordinates
                if len(self._coordinate_cache) > self.settings.nominatim_cache_size:
                    self._coordinate_cache.popitem(last=False)
            return coordinates


nominatim_lookup = NominatimLookup()
