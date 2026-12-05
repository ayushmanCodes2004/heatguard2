import { createGoogleMapsDirectionsUrl } from "/directions.js";

const form = document.querySelector("#search-form");
const submitButton = document.querySelector("#submit-button");
const message = document.querySelector("#message");
const resultsSection = document.querySelector("#results-section");
const resultsList = document.querySelector("#results-list");
const queryInput = document.querySelector("#query");
const workerProfileSelect = document.querySelector("#worker-profile");
const routeModeSelect = document.querySelector("#route-mode");
const mapElement = document.querySelector("#places-map");
const mapMessage = document.querySelector("#map-message");

let searchCenter;
let placesMap;
let placeMarkers;
let mapStyleUrl;
const profileExamples = {
  gig_worker: "e.g. drinking water and a shaded place to rest",
  traffic_police: "e.g. water refill and a nearby place to take a break",
  construction_worker: "e.g. drinking water, a rest spot, and a nearby clinic",
};
workerProfileSelect.addEventListener("change", () => {
  queryInput.placeholder = profileExamples[workerProfileSelect.value];
});

function textElement(tag, className, text) {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = text;
  return element;
}

function validCoordinates(coordinates) {
  return Number.isFinite(coordinates?.latitude)
    && coordinates.latitude >= -90
    && coordinates.latitude <= 90
    && Number.isFinite(coordinates?.longitude)
    && coordinates.longitude >= -180
    && coordinates.longitude <= 180;
}

function createMapPopup(titleText, detailText, placeUrl) {
  const content = document.createElement("div");
  const title = document.createElement("strong");
  title.textContent = titleText;
  content.append(title);

  if (detailText) {
    const detail = document.createElement("p");
    detail.textContent = detailText;
    content.append(detail);
  }

  if (placeUrl) {
    const link = document.createElement("a");
    link.href = placeUrl;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = "View on OpenStreetMap";
    content.append(link);
  }
  return content;
}

function createMapMarker(className, label) {
  const marker = document.createElement("span");
  marker.className = `map-marker ${className}`;
  marker.setAttribute("aria-label", label);
  marker.title = label;

  const pin = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  pin.setAttribute("viewBox", "0 0 32 40");
  pin.setAttribute("aria-hidden", "true");

  const body = document.createElementNS("http://www.w3.org/2000/svg", "path");
  body.setAttribute("class", "map-marker-pin-body");
  body.setAttribute("d", "M16 1C7.72 1 1 7.72 1 16c0 11.25 15 23 15 23s15-11.75 15-23C31 7.72 24.28 1 16 1Z");
  pin.append(body);

  const leaf = document.createElementNS("http://www.w3.org/2000/svg", "path");
  leaf.setAttribute("class", "map-marker-pin-leaf");
  leaf.setAttribute("d", "M11 19c0-4.7 3-7.6 10-8-0.4 5.8-3.3 8.7-10 8Zm0 0 6-5");
  pin.append(leaf);
  marker.append(pin);
  return marker;
}

async function getMapStyleUrl() {
  if (mapStyleUrl) return mapStyleUrl;

  const response = await fetch("/api/config");
  const config = await response.json();
  if (!response.ok || typeof config.mapStyleUrl !== "string" || !config.mapStyleUrl.startsWith("https://")) {
    throw new Error("Map style configuration is unavailable.");
  }
  mapStyleUrl = config.mapStyleUrl;
  return mapStyleUrl;
}

async function renderPlacesMap(data) {
  mapMessage.hidden = true;
  mapElement.hidden = false;
  if (!window.maplibregl) {
    mapMessage.textContent = "The map library could not load. The recommended places are still listed below.";
    mapMessage.hidden = false;
    mapElement.hidden = true;
    return;
  }

  try {
    const styleUrl = await getMapStyleUrl();
    if (!placesMap) {
      placesMap = new window.maplibregl.Map({
        container: mapElement,
        style: styleUrl,
        center: [data.searchCenter.longitude, data.searchCenter.latitude],
        zoom: 13,
        attributionControl: true,
        scrollZoom: false,
      });
      placesMap.addControl(
        new window.maplibregl.NavigationControl({ showCompass: false }),
        "top-right",
      );
      placeMarkers = [];
    } else {
      for (const marker of placeMarkers) marker.remove();
      placeMarkers = [];
    }

    const center = data.searchCenter;
    const points = [[center.longitude, center.latitude]];
    const currentElement = createMapMarker("map-marker-current", "Your location");
    const currentMarker = new window.maplibregl.Marker({ element: currentElement, anchor: "bottom" })
      .setLngLat(points[0])
      .setPopup(new window.maplibregl.Popup().setDOMContent(createMapPopup(
        "Your location",
        `Search center: ${center.latitude}, ${center.longitude}`,
      )))
      .addTo(placesMap);
    placeMarkers.push(currentMarker);

    for (const place of data.places) {
      if (!validCoordinates(place)) continue;
      const point = [place.longitude, place.latitude];
      points.push(point);

      const placeUrl = typeof place.osmUrl === "string"
        && place.osmUrl.startsWith("https://www.openstreetmap.org/")
        ? place.osmUrl
        : undefined;

      const detail = [
        place.address,
        typeof place.distanceMeters === "number" ? `${place.distanceMeters} m away` : "",
      ].filter(Boolean).join(" · ");
      const placeName = place.name || "Recommended place";
      const markerElement = createMapMarker("map-marker-recommended", placeName);
      const marker = new window.maplibregl.Marker({ element: markerElement, anchor: "bottom" })
        .setLngLat(point)
        .setPopup(new window.maplibregl.Popup().setDOMContent(createMapPopup(placeName, detail, placeUrl)))
        .addTo(placesMap);
      placeMarkers.push(marker);
    }

    const uniquePoints = new Set(points.map(([longitude, latitude]) => `${longitude},${latitude}`));
    if (uniquePoints.size === 1) {
      placesMap.setCenter(points[0]);
      placesMap.setZoom(15);
    } else {
      const bounds = new window.maplibregl.LngLatBounds();
      for (const point of points) bounds.extend(point);
      placesMap.fitBounds(bounds, { padding: 48, maxZoom: 15 });
    }
    requestAnimationFrame(() => placesMap.resize());
  } catch (error) {
    console.error("Could not display the nearby places map:", error);
    mapMessage.textContent = "The map could not be loaded. The recommended places are still listed below.";
    mapMessage.hidden = false;
    mapElement.hidden = true;
  }
}

function renderPlace(place) {
  const card = document.createElement("article");
  card.className = "place-card";
  const details = document.createElement("div");
  const name = place.name || "Unnamed place";
  details.append(textElement("h3", "place-name", name));
  if (place.address) details.append(textElement("p", "place-address", place.address));

  const meta = document.createElement("div");
  meta.className = "place-meta";
  if (typeof place.distanceMeters === "number") {
    const distance = place.distanceMeters < 1000
      ? `${place.distanceMeters} m away`
      : `${(place.distanceMeters / 1000).toLocaleString(undefined, { maximumFractionDigits: 1 })} km away`;
    meta.append(textElement("span", "place-type", distance));
  }
  for (const category of (place.categories || []).slice(0, 2)) {
    meta.append(textElement("span", "place-type", category.replace("=", ": ").replaceAll("_", " ")));
  }
  if (meta.childElementCount) details.append(meta);
  card.append(details);

  const actions = document.createElement("div");
  actions.className = "place-actions";

  const placeLink = document.createElement("a");
  placeLink.className = "map-link";
  placeLink.href = place.osmUrl;
  placeLink.target = "_blank";
  placeLink.rel = "noopener noreferrer";
  placeLink.textContent = "View place ↗";
  actions.append(placeLink);

  const directionsButton = document.createElement("button");
  directionsButton.className = "map-link directions-button";
  directionsButton.type = "button";
  directionsButton.textContent = "Directions ↗";
  directionsButton.addEventListener("click", async () => {
    const directionsWindow = window.open("about:blank", "_blank");
    if (!directionsWindow) {
      message.textContent = "Allow pop-ups to open Google Maps directions.";
      message.hidden = false;
      return;
    }

    directionsWindow.opener = null;
    directionsButton.disabled = true;
    directionsButton.textContent = "Getting directions…";
    message.hidden = true;
    try {
      const response = await fetch("/api/place-coordinates", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ osmType: place.osmType, osmId: place.osmId }),
      });
      const coordinates = await response.json();
      if (!response.ok) throw new Error(coordinates.error || "Could not look up this place’s coordinates.");
      directionsWindow.location.replace(createGoogleMapsDirectionsUrl(searchCenter, coordinates, routeModeSelect.value));
    } catch (error) {
      directionsWindow.close();
      message.textContent = error.message || "Could not open directions. Please try again.";
      message.hidden = false;
    } finally {
      directionsButton.disabled = false;
      directionsButton.textContent = "Directions ↗";
    }
  });
  actions.append(directionsButton);
  card.append(actions);
  return card;
}

function renderResults(data) {
  searchCenter = data.searchCenter;
  document.querySelector("#results-title").textContent = `Potential places near ${data.location}`;
  document.querySelector("#results-subtitle").textContent = `${data.workerProfile} · “${data.query}”`;
  document.querySelector("#result-count").textContent = `${data.places.length} ${data.places.length === 1 ? "place" : "places"}`;

  const summary = document.querySelector("#search-summary");
  summary.replaceChildren();
  const labels = [
    `Profile: ${data.workerProfile}`,
    ...data.filters.categories.map(({ key, value }) => `${key}: ${value}`.replaceAll("_", " ")),
    `${(data.filters.radius / 1000).toLocaleString(undefined, { maximumFractionDigits: 1 })} km radius`,
    "closest first",
  ];
  for (const label of labels) summary.append(textElement("span", "filter-chip", label));

  resultsList.replaceChildren();
  if (!data.places.length) {
    resultsList.append(textElement("p", "empty-state", "No places matched this search. Try a broader query or a larger area."));
  } else {
    for (const place of data.places) resultsList.append(renderPlace(place));
  }
  resultsSection.hidden = false;
  void renderPlacesMap(data);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  message.hidden = true;
  resultsSection.hidden = true;
  submitButton.disabled = true;
  submitButton.querySelector("span").textContent = "Finding places…";
  try {
    const formData = new FormData(form);
    const response = await fetch("/api/search", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(Object.fromEntries(formData)),
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Search failed. Please try again.");
    renderResults(payload);
  } catch (error) {
    message.textContent = error.message || "Could not connect to the search service. Make sure the app is running and try again.";
    message.hidden = false;
  } finally {
    submitButton.disabled = false;
    submitButton.querySelector("span").textContent = "Find places";
  }
});
