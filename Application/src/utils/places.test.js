import test from 'node:test';
import assert from 'node:assert/strict';
import { createDirectionsUrl, sortPlacesByDistance } from './places.js';

test('sorts places by calculated distance and uses the nearest place as the first result', () => {
  const origin = { latitude: 12.97, longitude: 77.59 };
  const places = [
    { name: 'Farther', latitude: 12.98, longitude: 77.59 },
    { name: 'Nearest', latitude: 12.971, longitude: 77.59 }
  ];

  const sorted = sortPlacesByDistance(origin, places);

  assert.deepEqual(sorted.map((place) => place.name), ['Nearest', 'Farther']);
  assert.ok(sorted[0].distanceMeters < sorted[1].distanceMeters);
});

test('directions open a walking route from the current coordinates to the selected place', () => {
  const url = new URL(createDirectionsUrl(
    { latitude: 12.97, longitude: 77.59 },
    { latitude: 12.98, longitude: 77.6 }
  ));

  assert.equal(url.origin, 'https://www.google.com');
  assert.equal(url.searchParams.get('origin'), '12.97,77.59');
  assert.equal(url.searchParams.get('destination'), '12.98,77.6');
  assert.equal(url.searchParams.get('travelmode'), 'walking');
});
