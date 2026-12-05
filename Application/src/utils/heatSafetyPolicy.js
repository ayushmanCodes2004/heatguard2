export const AUTOMATIC_PLACE_SEARCH_BANDS = new Set(['HIGH', 'EXTREME']);

/** HeatGuard product UX rule; these are app bands, not official OSHA categories. */
export function shouldAutoSearchPlaces(riskBand) {
  return AUTOMATIC_PLACE_SEARCH_BANDS.has(riskBand);
}

/** Retry transient map and nearby-place failures once per second. */
export function getPlaceSearchRetryDelay() {
  return 1000;
}


/**
 * Retry network failures, rate limits and upstream/server errors. A 4xx
 * validation/auth error will not become successful by replaying the same body.
 */
export function shouldRetryPlaceSearch(error) {
  if (!Number.isFinite(error?.status)) return false;
  const status = Number(error.status);
  return status === 0 || status === 408 || status === 425 || status === 429 || status >= 500;
}
