const configuredApiBaseUrl = import.meta.env?.VITE_API_BASE_URL || 'http://localhost:8000';

export const API_BASE_URL = configuredApiBaseUrl.replace(/\/+$/, '');

export class ApiError extends Error {
  constructor(message, { status = 0, payload = null } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.payload = payload;
  }
}

function getPayloadMessage(payload) {
  const detail = payload?.detail ?? payload?.message;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => item?.msg || item?.message)
      .filter(Boolean)
      .join('; ');
  }
  if (typeof detail === 'string' && detail.trim()) return detail;
  if (typeof payload === 'string' && payload.trim()) return payload;
  return 'The HeatGuard API request failed.';
}

export async function apiRequest(path, options = {}) {
  const {
    method = 'GET',
    body,
    signal,
    headers = {},
    fetchImpl = globalThis.fetch
  } = options;

  if (typeof fetchImpl !== 'function') {
    throw new ApiError('Fetch is not available in this browser.');
  }

  const requestHeaders = { ...headers };
  const requestOptions = { method, headers: requestHeaders, signal };

  if (body !== undefined) {
    requestHeaders['Content-Type'] = 'application/json';
    requestOptions.body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetchImpl(`${API_BASE_URL}${path}`, requestOptions);
  } catch (error) {
    if (error?.name === 'AbortError') throw error;
    throw new ApiError(
      'Could not connect to HeatGuard. Check the API URL and your network connection.',
      { payload: error }
    );
  }

  let payload = null;
  const contentType = response.headers?.get?.('content-type') || '';
  try {
    if (contentType.includes('application/json')) {
      payload = await response.json();
    } else {
      const text = await response.text();
      payload = text || null;
    }
  } catch {
    payload = null;
  }

  if (!response.ok) {
    throw new ApiError(getPayloadMessage(payload), {
      status: response.status,
      payload
    });
  }

  return payload;
}

export const heatGuardApi = {
  assessHeatRisk(payload, options = {}) {
    return apiRequest('/api/v1/assess-heat-risk', {
      ...options,
      method: 'POST',
      body: payload
    });
  },

  createHeatSafetyPlan(payload, options = {}) {
    return apiRequest('/api/v1/heat-safety-plan', {
      ...options,
      method: 'POST',
      body: payload
    });
  },

  searchNearbyHeatSafetyPlaces(payload, options = {}) {
    return apiRequest('/api/v1/nearby-heat-safety-places', {
      ...options,
      method: 'POST',
      body: payload
    });
  },

  getMapConfig(options = {}) {
    return apiRequest('/api/v1/map-config', options);
  },

  getTelegramStatus(options = {}) {
    return apiRequest('/api/v1/telegram/status', options);
  },

  createTelegramLink(options = {}) {
    return apiRequest('/api/v1/telegram/link', {
      ...options,
      method: 'POST'
    });
  },

  unlinkTelegram(options = {}) {
    return apiRequest('/api/v1/telegram/link', {
      ...options,
      method: 'DELETE'
    });
  },

  sendTelegramAlert(payload, options = {}) {
    return apiRequest('/api/v1/telegram/alert', {
      ...options,
      method: 'POST',
      body: payload
    });
  }
};
