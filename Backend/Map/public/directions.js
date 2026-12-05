const travelModes = {
  walking: "walking",
  cycling: "bicycling",
  driving: "driving",
};

export function createGoogleMapsDirectionsUrl(origin, destination, mode) {
  const travelMode = travelModes[mode];
  if (!travelMode) throw new Error("Choose a supported travel mode.");
  if (
    !Number.isFinite(origin?.latitude) ||
    origin.latitude < -90 ||
    origin.latitude > 90 ||
    !Number.isFinite(origin?.longitude) ||
    origin.longitude < -180 ||
    origin.longitude > 180
  ) {
    throw new Error("Invalid origin coordinates.");
  }
  if (
    !Number.isFinite(destination?.latitude) ||
    destination.latitude < -90 ||
    destination.latitude > 90 ||
    !Number.isFinite(destination?.longitude) ||
    destination.longitude < -180 ||
    destination.longitude > 180
  ) {
    throw new Error("Invalid destination coordinates.");
  }

  const url = new URL("https://www.google.com/maps/dir/");
  url.searchParams.set("api", "1");
  url.searchParams.set("origin", `${origin.latitude},${origin.longitude}`);
  url.searchParams.set("destination", `${destination.latitude},${destination.longitude}`);
  url.searchParams.set("travelmode", travelMode);
  return url.toString();
}
