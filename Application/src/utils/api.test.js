import test from 'node:test';
import assert from 'node:assert/strict';
import { apiRequest, ApiError, heatGuardApi } from './api.js';

function makeResponse({ status = 200, payload = {}, contentType = 'application/json' } = {}) {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: { get: (name) => (name.toLowerCase() === 'content-type' ? contentType : null) },
    json: async () => payload,
    text: async () => typeof payload === 'string' ? payload : JSON.stringify(payload)
  };
}

test('apiRequest sends JSON requests to the configured API origin', async () => {
  let requestUrl;
  let requestOptions;
  const result = await apiRequest('/test', {
    method: 'POST',
    body: { latitude: 12.9, in_shade: false },
    fetchImpl: async (url, options) => {
      requestUrl = url;
      requestOptions = options;
      return makeResponse({ payload: { ok: true } });
    }
  });

  assert.equal(requestUrl.endsWith('/test'), true);
  assert.equal(requestOptions.method, 'POST');
  assert.equal(requestOptions.headers['Content-Type'], 'application/json');
  assert.deepEqual(JSON.parse(requestOptions.body), { latitude: 12.9, in_shade: false });
  assert.deepEqual(result, { ok: true });
});

test('API validation details are converted into a readable error', async () => {
  await assert.rejects(
    apiRequest('/bad-request', {
      fetchImpl: async () => makeResponse({
        status: 422,
        payload: { detail: [{ msg: 'latitude is required' }, { msg: 'longitude is required' }] }
      })
    }),
    (error) => {
      assert.ok(error instanceof ApiError);
      assert.equal(error.status, 422);
      assert.equal(error.message, 'latitude is required; longitude is required');
      return true;
    }
  );
});

test('network errors produce a useful API connection message', async () => {
  await assert.rejects(
    apiRequest('/offline', {
      fetchImpl: async () => { throw new Error('offline'); }
    }),
    /Could not connect to HeatGuard/
  );
});

test('nearby search helper sends the complete plan including its signature token', async () => {
  const plan = {
    recommendation: 'Screening only.',
    explanation: 'Prototype screening estimate.',
    query: 'drinking water',
    categories: [{ key: 'amenity', value: 'drinking_water' }],
    radius: 1500,
    maxResultCount: 10,
    planningMode: 'rules',
    planToken: 'signed-plan-token'
  };
  let requestBody;
  await heatGuardApi.searchNearbyHeatSafetyPlaces({
    latitude: 12.9,
    longitude: 77.5,
    risk_band: 'HIGH',
    worker_profile: 'gig_worker',
    query: plan.query,
    plan
  }, {
    fetchImpl: async (_url, options) => {
      requestBody = JSON.parse(options.body);
      return makeResponse({ payload: { places: [] } });
    }
  });

  assert.equal(requestBody.plan.planToken, 'signed-plan-token');
  assert.equal(requestBody.plan.planningMode, 'rules');
  assert.deepEqual(requestBody.plan.categories, plan.categories);
});

test('Telegram alert helper sends the authenticated HIGH/EXTREME alert payload', async () => {
  const alert = {
    event_id: 'fc3e978e-279f-4214-9f06-493064b6919d',
    risk_band: 'EXTREME',
    wbgt: 31.2,
    latitude: 12.9,
    longitude: 77.5
  };
  let requestUrl;
  let requestOptions;
  const result = await heatGuardApi.sendTelegramAlert(alert, {
    headers: { Authorization: 'Bearer access-token' },
    fetchImpl: async (url, options) => {
      requestUrl = url;
      requestOptions = options;
      return makeResponse({ payload: { sent: true, reason: 'delivered' } });
    }
  });

  assert.equal(requestUrl.endsWith('/api/v1/telegram/alert'), true);
  assert.equal(requestOptions.method, 'POST');
  assert.equal(requestOptions.headers.Authorization, 'Bearer access-token');
  assert.deepEqual(JSON.parse(requestOptions.body), alert);
  assert.deepEqual(result, { sent: true, reason: 'delivered' });
});
