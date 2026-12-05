const EARTH_RADIUS_METERS = 6_371_000;

function isValidPoint(point) {
  return Number.isFinite(point?.latitude)
    && point.latitude >= -90
    && point.latitude <= 90
    && Number.isFinite(point?.longitude)
    && point.longitude >= -180
    && point.longitude <= 180;
}

function validatePoints(origin, destination) {
  if (!isValidPoint(origin) || !isValidPoint(destination)) {
    throw new Error('Directions require valid coordinates.');
  }
}

export function distanceBetweenMeters(origin, destination) {
  validatePoints(origin, destination);
  const radians = (degrees) => (degrees * Math.PI) / 180;
  const latitude1 = radians(origin.latitude);
  const latitude2 = radians(destination.latitude);
  const latitudeDelta = radians(destination.latitude - origin.latitude);
  const longitudeDelta = radians(destination.longitude - origin.longitude);
  const value = Math.sin(latitudeDelta / 2) ** 2
    + Math.cos(latitude1) * Math.cos(latitude2) * Math.sin(longitudeDelta / 2) ** 2;
  return EARTH_RADIUS_METERS * 2 * Math.atan2(Math.sqrt(value), Math.sqrt(1 - value));
}

export function sortPlacesByDistance(origin, places) {
  return places
    .map((place, index) => ({
      ...place,
      distanceMeters: distanceBetweenMeters(origin, place),
      originalIndex: index
    }))
    .sort((left, right) => left.distanceMeters - right.distanceMeters
      || left.originalIndex - right.originalIndex)
    .map(({ originalIndex, ...place }) => place);
}

export function createDirectionsUrl(origin, destination) {
  validatePoints(origin, destination);
  const url = new URL('https://www.google.com/maps/dir/');
  url.searchParams.set('api', '1');
  url.searchParams.set('origin', `${origin.latitude},${origin.longitude}`);
  url.searchParams.set('destination', `${destination.latitude},${destination.longitude}`);
  url.searchParams.set('travelmode', 'walking');
  return url.toString();
}
