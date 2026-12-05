import test from 'node:test';
import assert from 'node:assert/strict';
import { getPlaceSearchRetryDelay, shouldAutoSearchPlaces, shouldRetryPlaceSearch } from './heatSafetyPolicy.js';

test('automatically searches places only for HIGH and EXTREME product bands', () => {
  assert.equal(shouldAutoSearchPlaces('LOW'), false);
  assert.equal(shouldAutoSearchPlaces('CAUTION'), false);
  assert.equal(shouldAutoSearchPlaces('HIGH'), true);
  assert.equal(shouldAutoSearchPlaces('EXTREME'), true);
});

test('transient place-search failures retry every second', () => {
  assert.equal(getPlaceSearchRetryDelay(0), 1000);
  assert.equal(getPlaceSearchRetryDelay(1), 1000);
  assert.equal(getPlaceSearchRetryDelay(20), 1000);
});


test('retries transient map errors but not permanent client errors', () => {
  assert.equal(shouldRetryPlaceSearch({ status: 0 }), true);
  assert.equal(shouldRetryPlaceSearch({ status: 408 }), true);
  assert.equal(shouldRetryPlaceSearch({ status: 429 }), true);
  assert.equal(shouldRetryPlaceSearch({ status: 503 }), true);
  assert.equal(shouldRetryPlaceSearch({ status: 400 }), false);
  assert.equal(shouldRetryPlaceSearch({ status: 401 }), false);
  assert.equal(shouldRetryPlaceSearch(new Error('Invalid response')), false);
});
