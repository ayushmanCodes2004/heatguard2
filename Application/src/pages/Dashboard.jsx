import { useState, useEffect, useRef, useMemo, useCallback } from 'react';
import DashboardHeader from '../components/DashboardHeader';
import TelegramLinkCard from '../components/TelegramLinkCard';
import { createDirectionsUrl, sortPlacesByDistance } from '../utils/places';
import { heatGuardApi } from '../utils/api';
import { getPlaceSearchRetryDelay, shouldAutoSearchPlaces, shouldRetryPlaceSearch } from '../utils/heatSafetyPolicy';
const SETTINGS_STORAGE_KEY = 'heatguard-assessment-settings';
const DEFAULT_ASSESSMENT_SETTINGS = {
  workload: 'heavy',
  acclimatized: false,
  inShade: false
};

const MAX_PLANNER_RETRIES = 2;
const getPlannerRetryDelay = (attempt) => Math.min(20000, 3000 * (2 ** Math.min(attempt, 3)));
let locationRequest;
const assessmentRequests = new Map();

function getInitialAssessmentSettings() {
  try {
    const savedSettings = sessionStorage.getItem(SETTINGS_STORAGE_KEY);
    if (!savedSettings) return DEFAULT_ASSESSMENT_SETTINGS;

    const parsedSettings = JSON.parse(savedSettings);
    const validWorkloads = ['light', 'moderate', 'heavy', 'very_heavy'];
    if (
      !parsedSettings
      || typeof parsedSettings !== 'object'
      || !validWorkloads.includes(parsedSettings.workload)
      || typeof parsedSettings.acclimatized !== 'boolean'
      || typeof parsedSettings.inShade !== 'boolean'
    ) {
      return DEFAULT_ASSESSMENT_SETTINGS;
    }
    return parsedSettings;
  } catch {
    // Storage can be unavailable in private browsing or when browser policy blocks it.
    return DEFAULT_ASSESSMENT_SETTINGS;
  }
}

function requestLocationOnce() {
  if (!locationRequest) {
    locationRequest = new Promise((resolve, reject) => {
      if (!navigator.geolocation) {
        reject(new Error("Location isn't available in this browser."));
        return;
      }

      navigator.geolocation.getCurrentPosition(resolve, reject, {
        enableHighAccuracy: true,
        maximumAge: 0,
        timeout: 12000
      });
    }).catch((error) => {
      // Do not cache a rejected promise; the user must be able to retry location access.
      locationRequest = null;
      throw error;
    });
  }
  return locationRequest;
}

function requestAssessmentOnce(payload) {
  const key = JSON.stringify(payload);
  if (!assessmentRequests.has(key)) {
    const request = heatGuardApi.assessHeatRisk(payload).finally(() => {
      // Cache only in-flight requests so StrictMode can share them without freezing stale weather.
      assessmentRequests.delete(key);
    });
    assessmentRequests.set(key, request);
  }
  return assessmentRequests.get(key);
}

function createHeatGuardMapMarker() {
  const namespace = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(namespace, 'svg');
  svg.setAttribute('viewBox', '0 0 32 36');
  svg.setAttribute('aria-hidden', 'true');

  const shield = document.createElementNS(namespace, 'path');
  shield.setAttribute('d', 'M16 1.5 29 6v10.5c0 8.3-5.3 14.2-13 18C8.3 30.7 3 24.8 3 16.5V6L16 1.5Z');
  shield.setAttribute('fill', 'currentColor');

  const sun = document.createElementNS(namespace, 'circle');
  sun.setAttribute('cx', '16');
  sun.setAttribute('cy', '17');
  sun.setAttribute('r', '4.3');
  sun.setAttribute('fill', '#ff8a00');

  const rays = document.createElementNS(namespace, 'path');
  rays.setAttribute('d', 'M16 8.3v3M16 22.7v3M7.3 17h3m11.4 0h3m-15-6.2 2.2 2.2m8.2 8.2 2.2 2.2m0-12.6-2.2 2.2m-8.2 8.2-2.2 2.2');
  rays.setAttribute('stroke', '#ff8a00');
  rays.setAttribute('stroke-width', '1.8');
  rays.setAttribute('stroke-linecap', 'round');

  svg.append(shield, sun, rays);
  return svg;
}

function isValidAssessment(result) {
  return Boolean(
    result?.assessment
    && Number.isFinite(result.assessment.wbgt_effective_c)
    && Number.isFinite(result.assessment.threshold_c)
    && ['LOW', 'CAUTION', 'HIGH', 'EXTREME'].includes(result.assessment.risk_band)
    && result?.weather
    && Number.isFinite(result.weather.temperature_c)
    && Number.isFinite(result.weather.relative_humidity_percent)
    && Number.isFinite(result.weather.wind_speed_m_s)
    && Number.isFinite(result.weather.solar_radiation_w_m2)
    && result?.recommendation
  );
}

function isValidPlan(plan) {
  return Boolean(
    plan
    && typeof plan.query === 'string'
    && plan.query.trim()
    && typeof plan.recommendation === 'string'
    && plan.recommendation.trim()
    && Array.isArray(plan.categories)
    && Number.isFinite(plan.radius)
    && Number.isFinite(plan.maxResultCount)
    && ['llm', 'rules'].includes(plan.planningMode)
  );
}

function Dashboard({
  initialProfile = 'gig_worker',
  initialWorkload = 'heavy',
  accessToken = '',
  displayName = '',
  onSignOut,
  onProfileUpdate,
  signOutError = '',
  workerProfileUpdateError = ''
}) {
  const [mapMessage, setMapMessage] = useState('');
  const [position, setPosition] = useState(null);
  const [locationName, setLocationName] = useState('');
  const [locationError, setLocationError] = useState('');
  const [locationRetry, setLocationRetry] = useState(0);
  const [assessmentPosition, setAssessmentPosition] = useState(null);
  const [assessment, setAssessment] = useState(null);
  const [assessmentStatus, setAssessmentStatus] = useState('waiting');
  const [assessmentError, setAssessmentError] = useState('');
  const [assessmentRetry, setAssessmentRetry] = useState(0);
  const [workerProfile] = useState(initialProfile);
  const [manualPlaceSearch, setManualPlaceSearch] = useState(false);
  const [heatPlan, setHeatPlan] = useState(null);
  const [planStatus, setPlanStatus] = useState('waiting');
  const [planError, setPlanError] = useState('');
  const [planRetry, setPlanRetry] = useState(0);
  const [places, setPlaces] = useState([]);
  const [placeSearchStatus, setPlaceSearchStatus] = useState('idle');
  const [searchPlanningMode, setSearchPlanningMode] = useState(null);
  const [placeSearchError, setPlaceSearchError] = useState('');
  const [placeSearchRetry, setPlaceSearchRetry] = useState(0);
  const [mapStyleUrl, setMapStyleUrl] = useState('');
  const [mapConfigRetry, setMapConfigRetry] = useState(0);
  const [telegramLinked, setTelegramLinked] = useState(false);
  const [telegramAlertStatus, setTelegramAlertStatus] = useState('idle');
  const [telegramAlertError, setTelegramAlertError] = useState('');
  const [telegramAlertRetry, setTelegramAlertRetry] = useState(0);
  const [assessmentSettings, setAssessmentSettings] = useState(() => ({
    ...getInitialAssessmentSettings(),
    workload: initialWorkload || getInitialAssessmentSettings().workload
  }));
  const { workload, acclimatized, inShade } = assessmentSettings;
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const mapLoadedRef = useRef(false);
  const mapMarkersRef = useRef([]);
  const mapUserInteractedRef = useRef(false);
  const mapCenteredOnLocationRef = useRef(false);
  const mapFitToPlacesRef = useRef(false);
  const renderMapDataRef = useRef(() => {});
  const mapDataRef = useRef({ position: null, places: [] });
  const assessmentAlertIdRef = useRef(null);
  const handleTelegramLinkStatus = useCallback((linked) => {
    setTelegramLinked(linked);
  }, []);

  const updateAssessmentSettings = (key, value) => {
    if (assessmentSettings[key] === value) return;
    assessmentAlertIdRef.current = null;
    const updatedSettings = { ...assessmentSettings, [key]: value };
    try {
      sessionStorage.setItem(SETTINGS_STORAGE_KEY, JSON.stringify(updatedSettings));
    } catch {
      // Settings still apply for the current page even when browser storage is blocked.
    }
    setAssessmentSettings(updatedSettings);
    setAssessment(null);
    setHeatPlan(null);
    setPlaces([]);
    setPlanStatus('waiting');
    setPlaceSearchStatus('idle');
    setSearchPlanningMode(null);
    setAssessmentStatus('loading');
    setAssessmentRetry(0);
    setPlanRetry(0);
    setPlaceSearchRetry(0);
    setManualPlaceSearch(false);
  };

  useEffect(() => {
    let active = true;
    setLocationError('');
    requestLocationOnce().then(
      ({ coords }) => {
        if (!active) return;
        const nextPosition = {
          latitude: coords.latitude,
          longitude: coords.longitude
        };
        setPosition(nextPosition);
        setAssessmentPosition(nextPosition);
        setLocationName('My live location');
      },
      (error) => {
        if (!active) return;
        const message = error.code === 1
          ? 'Location permission was denied. Allow access in browser settings, then retry.'
          : 'Could not determine your location. Check location services and retry.';
        setLocationError(message);
      }
    );

    return () => { active = false; };
  }, [locationRetry]);

  useEffect(() => {
    if (!position) return undefined;

    const controller = new AbortController();

    const getLocationName = async () => {
      try {
        const response = await fetch(
          `https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=${position.latitude}&longitude=${position.longitude}&localityLanguage=en`,
          { signal: controller.signal }
        );
        if (!response.ok) throw new Error('Location name unavailable');

        const result = await response.json();
        const name = [result.locality, result.city, result.principalSubdivision]
          .filter((part, index, parts) => part && parts.indexOf(part) === index)
          .join(', ');

        setLocationName(name || 'My live location');
      } catch (error) {
        if (error.name !== 'AbortError') setLocationName('My live location');
      }
    };

    getLocationName();
    return () => controller.abort();
  }, [position]);

  useEffect(() => {
    if (!assessmentPosition) return undefined;

    let active = true;
    setAssessmentStatus('loading');
    setAssessmentError('');

    requestAssessmentOnce({
      latitude: assessmentPosition.latitude,
      longitude: assessmentPosition.longitude,
      workload,
      acclimatized,
      in_shade: inShade
    }).then(
      (result) => {
        if (!active) return;
        if (!isValidAssessment(result)) {
          throw new Error('The heat assessment response did not match the expected API format.');
        }
        setAssessment(result);
        setAssessmentStatus('success');
      },
      (error) => {
        if (!active) return;
        setAssessmentError(error.message);
        setAssessmentStatus('error');
      }
    ).catch((error) => {
      if (!active) return;
      setAssessmentError(error.message);
      setAssessmentStatus('error');
    });

    return () => {
      active = false;
    };
  }, [
    assessmentPosition,
    workload,
    acclimatized,
    inShade,
    assessmentRetry
  ]);

  useEffect(() => {
    if (
      assessmentStatus !== 'success'
      || !assessment?.assessment
      || !['HIGH', 'EXTREME'].includes(assessment.assessment.risk_band)
      || !assessmentPosition
      || !accessToken
      || !telegramLinked
    ) {
      setTelegramAlertStatus('idle');
      setTelegramAlertError('');
      return undefined;
    }

    const controller = new AbortController();
    if (!assessmentAlertIdRef.current) {
      assessmentAlertIdRef.current = globalThis.crypto.randomUUID();
    }
    setTelegramAlertStatus('sending');
    setTelegramAlertError('');
    heatGuardApi.sendTelegramAlert({
      event_id: assessmentAlertIdRef.current,
      risk_band: assessment.assessment.risk_band,
      wbgt: assessment.assessment.wbgt_effective_c,
      latitude: assessmentPosition.latitude,
      longitude: assessmentPosition.longitude
    }, {
      signal: controller.signal,
      headers: { Authorization: `Bearer ${accessToken}` }
    }).then((result) => {
      if (controller.signal.aborted) return;
      if (result?.sent === true || result?.reason === 'duplicate') {
        setTelegramAlertStatus('sent');
      } else if (result?.reason === 'not_linked') {
        setTelegramAlertStatus('not-linked');
      } else {
        throw new Error('Telegram alert delivery returned an invalid response.');
      }
    }).catch((error) => {
      if (error.name === 'AbortError') return;
      setTelegramAlertStatus('error');
      setTelegramAlertError(error.message || 'Telegram could not deliver this alert.');
    });

    return () => controller.abort();
  }, [
    accessToken,
    assessment?.assessment?.risk_band,
    assessment?.assessment?.wbgt_effective_c,
    assessmentPosition,
    assessmentStatus,
    telegramAlertRetry,
    telegramLinked
  ]);

  useEffect(() => {
    if (assessmentStatus !== 'success' || !assessment?.assessment) {
      return undefined;
    }

    const controller = new AbortController();
    let retryTimer;
    setPlanStatus('loading');
    setPlanError('');
    setHeatPlan(null);
    setPlaces([]);
    setPlaceSearchStatus('idle');

    const createPlan = async () => {
      try {
        const result = await heatGuardApi.createHeatSafetyPlan({
          risk_band: assessment.assessment.risk_band,
          worker_profile: workerProfile
        }, { signal: controller.signal });

        if (!isValidPlan(result)) {
          throw new Error('The heat-safety planner returned an invalid plan.');
        }
        setHeatPlan(result);
        setPlanStatus('success');
      } catch (error) {
        if (error.name === 'AbortError') return;
        setPlanError(error.message);
        setPlanStatus('error');
        if (planRetry < MAX_PLANNER_RETRIES) {
          retryTimer = setTimeout(
            () => setPlanRetry((retry) => retry + 1),
            getPlannerRetryDelay(planRetry)
          );
        }
      }
    };

    createPlan();
    return () => {
      controller.abort();
      clearTimeout(retryTimer);
    };
  }, [
    assessmentStatus,
    assessment?.assessment?.risk_band,
    workerProfile,
    planRetry
  ]);

  const riskBand = assessment?.assessment?.risk_band;
  const placeSearchRequired = shouldAutoSearchPlaces(riskBand);
  const placeSearchEnabled = placeSearchRequired || manualPlaceSearch;

  useEffect(() => {
    if (
      !assessmentPosition
      || assessmentStatus !== 'success'
      || !assessment?.assessment
      || planStatus !== 'success'
      || !heatPlan?.query
    ) {
      return undefined;
    }

    if (!placeSearchEnabled) {
      setPlaces([]);
      setPlaceSearchStatus('not-required');
      setPlaceSearchError('');
      return undefined;
    }

    const controller = new AbortController();
    let retryTimer;
    setPlaceSearchStatus('loading');
    setPlaceSearchError('');

    const scheduleRetry = () => {
      retryTimer = setTimeout(
        () => setPlaceSearchRetry((attempt) => attempt + 1),
        getPlaceSearchRetryDelay(placeSearchRetry)
      );
    };

    const searchNearbyPlaces = async () => {
      try {
        // Keep the signed backend plan intact; the server expands the radius safely.
        const result = await heatGuardApi.searchNearbyHeatSafetyPlaces({
          latitude: assessmentPosition.latitude,
          longitude: assessmentPosition.longitude,
          risk_band: riskBand,
          worker_profile: workerProfile,
          query: heatPlan.query,
          plan: heatPlan
        }, { signal: controller.signal });

        if (!Array.isArray(result?.places)) {
          throw new Error('Nearby place search returned an invalid response.');
        }

        const validPlaces = result.places.filter((place) => (
          Number.isFinite(place?.latitude)
          && place.latitude >= -90
          && place.latitude <= 90
          && Number.isFinite(place?.longitude)
          && place.longitude >= -180
          && place.longitude <= 180
        ));
        setSearchPlanningMode(result.planningMode || heatPlan.planningMode);
        setPlaces(validPlaces);

        if (validPlaces.length > 0) {
          setPlaceSearchStatus('success');
          setPlaceSearchError('');
          return;
        }

        // A successful empty response is not treated as a final failure.
        // The backend expands its search radius on every request.
        setPlaceSearchStatus('retrying');
        setPlaceSearchError('');
        scheduleRetry();
      } catch (error) {
        if (error.name === 'AbortError') return;
        if (shouldRetryPlaceSearch(error)) {
          setPlaceSearchError('');
          setPlaceSearchStatus('retrying');
          scheduleRetry();
          return;
        }
        // Client errors (for example, an invalid request) will not recover by
        // repeating the same request forever. Keep a manual retry available.
        setPlaceSearchError(error.message || 'The nearby-place request was rejected.');
        setPlaceSearchStatus('error');
      }
    };

    searchNearbyPlaces();
    return () => {
      controller.abort();
      clearTimeout(retryTimer);
    };
  }, [
    assessmentPosition,
    assessmentStatus,
    riskBand,
    planStatus,
    heatPlan,
    workerProfile,
    placeSearchEnabled,
    placeSearchRetry
  ]);

  useEffect(() => {
    const controller = new AbortController();
    let retryTimer;
    const loadMapStyle = async () => {
      try {
        const config = await heatGuardApi.getMapConfig({ signal: controller.signal });
        let styleUrl;
        try {
          styleUrl = new URL(config?.mapStyleUrl);
        } catch {
          throw new Error('The map style URL is missing or invalid.');
        }
        if (styleUrl.protocol !== 'https:') {
          throw new Error('The map style must use HTTPS.');
        }
        setMapStyleUrl(styleUrl.toString());
        setMapMessage('');
      } catch (error) {
        if (error.name === 'AbortError') return;
        if (shouldRetryPlaceSearch(error)) {
          setMapMessage('Map connection interrupted. HeatGuard will retry loading the map.');
          retryTimer = setTimeout(
            () => setMapConfigRetry((attempt) => attempt + 1),
            getPlaceSearchRetryDelay(mapConfigRetry)
          );
        } else {
          setMapMessage(error.message || 'The map could not be loaded.');
        }
      }
    };
    loadMapStyle();
    return () => {
      controller.abort();
      clearTimeout(retryTimer);
    };
  }, [mapConfigRetry]);

  const sortedPlaces = useMemo(
    () => (position ? sortPlacesByDistance(position, places) : []),
    [position, places]
  );
  const nearestPlace = sortedPlaces[0] || null;
  mapDataRef.current = { position, places: sortedPlaces };

  useEffect(() => {
    if (!mapStyleUrl || !mapContainerRef.current) return undefined;
    const maplibre = window.maplibregl;
    if (!maplibre) {
      setMapMessage('The map library could not load. Nearby place results remain available below.');
      return undefined;
    }

    let map;
    const mapContainer = mapContainerRef.current;
    const rememberMapInteraction = () => {
      mapUserInteractedRef.current = true;
    };
    try {
      mapUserInteractedRef.current = false;
      mapCenteredOnLocationRef.current = false;
      mapFitToPlacesRef.current = false;
      map = new maplibre.Map({
        container: mapContainerRef.current,
        style: mapStyleUrl,
        center: position ? [position.longitude, position.latitude] : [0, 0],
        zoom: position ? 13 : 2,
        scrollZoom: false
      });
      mapInstanceRef.current = map;
      map.addControl(new maplibre.NavigationControl({ showCompass: false }), 'top-right');
      mapContainer.addEventListener('pointerdown', rememberMapInteraction, true);
      mapContainer.addEventListener('wheel', rememberMapInteraction, true);
      mapContainer.addEventListener('keydown', rememberMapInteraction, true);
      map.on('load', () => {
        mapLoadedRef.current = true;
        renderMapDataRef.current();
      });
      map.on('error', () => {
        setMapMessage('Map tiles could not be loaded. Nearby place results remain available below.');
      });
    } catch (error) {
      setMapMessage(`The map could not be loaded: ${error.message}`);
    }

    return () => {
      map?.remove();
      mapContainer.removeEventListener('pointerdown', rememberMapInteraction, true);
      mapContainer.removeEventListener('wheel', rememberMapInteraction, true);
      mapContainer.removeEventListener('keydown', rememberMapInteraction, true);
      mapInstanceRef.current = null;
      mapLoadedRef.current = false;
      mapMarkersRef.current = [];
    };
  }, [mapStyleUrl]);

  useEffect(() => {
    const renderMapData = () => {
      const map = mapInstanceRef.current;
      const current = mapDataRef.current;
      if (!map || !mapLoadedRef.current || !current.position) return;
      const maplibre = window.maplibregl;
      mapMarkersRef.current.forEach((marker) => marker.remove());
      mapMarkersRef.current = [];

      const origin = current.position;
      const bounds = new maplibre.LngLatBounds();
      bounds.extend([origin.longitude, origin.latitude]);
      const currentMarker = document.createElement('span');
      currentMarker.className = 'heat-map-marker heat-map-marker-current';
      currentMarker.setAttribute('aria-label', 'Your current location');
      mapMarkersRef.current.push(
        new maplibre.Marker({ element: currentMarker, anchor: 'bottom' })
          .setLngLat([origin.longitude, origin.latitude])
          .addTo(map)
      );

      current.places.forEach((place, index) => {
        const markerElement = document.createElement('button');
        markerElement.type = 'button';
        markerElement.className = `heat-map-marker ${index === 0
          ? 'heat-map-marker-nearest'
          : 'heat-map-marker-place'}`;
        markerElement.append(createHeatGuardMapMarker());
        markerElement.setAttribute('aria-label', `${place.name || 'Nearby place'}, ${
          Math.round(place.distanceMeters)
        } meters away`);
        const popupContent = document.createElement('div');
        const title = document.createElement('strong');
        title.textContent = place.name || 'Nearby place';
        popupContent.append(title);
        if (place.address && !/^Near\s+-?\d/.test(place.address)) {
          const address = document.createElement('p');
          address.textContent = place.address;
          popupContent.append(address);
        }
        const distance = document.createElement('p');
        distance.textContent = `${Math.round(place.distanceMeters)} m from your location`;
        popupContent.append(distance);
        if (place.osmUrl?.startsWith('https://www.openstreetmap.org/')) {
          const link = document.createElement('a');
          link.href = place.osmUrl;
          link.target = '_blank';
          link.rel = 'noreferrer';
          link.textContent = 'View OpenStreetMap details';
          popupContent.append(link);
        }
        const directionsLink = document.createElement('a');
        directionsLink.href = createDirectionsUrl(origin, place);
        directionsLink.target = '_blank';
        directionsLink.rel = 'noreferrer';
        directionsLink.textContent = 'Walking directions';
        popupContent.append(directionsLink);
        const markerPoint = [place.longitude, place.latitude];
        mapMarkersRef.current.push(
          new maplibre.Marker({ element: markerElement, anchor: 'bottom' })
            .setLngLat(markerPoint)
            .setPopup(new maplibre.Popup({ offset: 24 }).setDOMContent(popupContent))
            .addTo(map)
        );
        bounds.extend(markerPoint);
      });

      if (current.places.length && !mapFitToPlacesRef.current) {
        mapFitToPlacesRef.current = true;
        mapCenteredOnLocationRef.current = true;
        if (!mapUserInteractedRef.current) {
          map.fitBounds(bounds, { padding: 48, maxZoom: 15 });
        }
      } else if (!mapCenteredOnLocationRef.current && !mapUserInteractedRef.current) {
        map.setCenter([origin.longitude, origin.latitude]);
        map.setZoom(15);
        mapCenteredOnLocationRef.current = true;
      }
      setMapMessage('');
    };
    renderMapDataRef.current = renderMapData;
    renderMapData();
  }, [position, sortedPlaces]);

  const heatAssessment = assessment?.assessment;
  const weather = assessment?.weather;
  const directionsUrl = position && nearestPlace
    ? createDirectionsUrl(position, nearestPlace)
    : '';
  const gaugePosition = heatAssessment
    ? Math.max(
      0,
      Math.min(
        100,
        ((heatAssessment.wbgt_effective_c - (heatAssessment.threshold_c - 6)) / 12) * 100
      )
    )
    : 0;

  return (
    <>
      <DashboardHeader
        workload={workload}
        displayName={displayName}
        onSignOut={onSignOut}
        onWorkloadChange={(value) => {
          updateAssessmentSettings('workload', value);
          onProfileUpdate?.({ workload: value });
        }}
        acclimatized={acclimatized}
        onAcclimatizedChange={(value) => updateAssessmentSettings('acclimatized', value)}
        inShade={inShade}
        onInShadeChange={(value) => updateAssessmentSettings('inShade', value)}
      />
      {signOutError && <p className="auth-message auth-error signout-feedback" role="alert">{signOutError}</p>}
      {workerProfileUpdateError && <p className="auth-message auth-error signout-feedback" role="alert">{workerProfileUpdateError}</p>}
      <main className="dashboard" id="overview">
        {/* Dashboard Intro */}
        <div className="dashboard-intro">
          <div>
            <p className="eyebrow">YOUR DAILY CHECK-IN</p>
            <h1>{displayName ? `Welcome, ${displayName.split(' ')[0]}` : 'Your heat-safety check-in'}</h1>
            <p className="daily-message">Stay safe out there.</p>
          </div>
          <span className="location-tag">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z" />
              <circle cx="12" cy="10" r="2.5" />
            </svg>
            {position ? locationName || 'My live location' : 'Locating…'}
          </span>
        </div>
        <div className="dashboard-data-status" role="status" aria-live="polite">
          {assessmentStatus === 'loading' && 'Fetching local weather and recalculating heat risk…'}
          {assessmentStatus === 'error' && (
            <span>
              Assessment unavailable: {assessmentError}{' '}
              <button className="assessment-retry" type="button" onClick={() => {
                assessmentAlertIdRef.current = null;
                setAssessmentRetry((retry) => retry + 1);
              }}>
                Retry assessment
              </button>
            </span>
          )}
          {assessmentStatus === 'waiting' && (
            <span>
              {locationError || 'Waiting for location access…'}{' '}
              {locationError && (
                <button className="assessment-retry" type="button" onClick={() => setLocationRetry((retry) => retry + 1)}>
                  Retry location
                </button>
              )}
            </span>
          )}
        </div>
        <TelegramLinkCard
          accessToken={accessToken}
          alertStatus={telegramAlertStatus}
          alertError={telegramAlertError}
          onRetryAlert={() => setTelegramAlertRetry((retry) => retry + 1)}
          onLinkedChange={handleTelegramLinkStatus}
        />

        {/* Dashboard Grid */}
        <div className="dashboard-grid">
          {/* Conditions Section */}
          <section className="conditions" aria-label="Current heat conditions">
            <article className="risk-card">
              <p className="card-label">
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <circle cx="12" cy="12" r="4" />
                  <path d="M12 2v2m0 16v2M2 12h2m16 0h2m-15.4-6.4 1.4 1.4m10 10 1.4 1.4m0-12.8-1.4 1.4m-10 10-1.4 1.4" />
                </svg>
                WBGT now
              </p>
              <div className="risk-reading">
                <strong>{heatAssessment ? `${heatAssessment.wbgt_effective_c.toFixed(1)}°C` : '—'}</strong>
                <span className="risk-badge">
                  {heatAssessment ? `${heatAssessment.risk_band} risk` : 'Waiting'}
                </span>
              </div>
              <div
                className="heat-gauge"
                role="img"
                aria-label={heatAssessment
                  ? `WBGT ${heatAssessment.wbgt_effective_c.toFixed(1)} degrees Celsius, ${heatAssessment.risk_band.toLowerCase()} risk, threshold ${heatAssessment.threshold_c.toFixed(1)} degrees`
                  : 'WBGT risk not available'}
              >
                <span
                  className="gauge-marker"
                  hidden={!heatAssessment}
                  style={{ left: `${gaugePosition}%` }}
                ></span>
              </div>
              {assessmentStatus !== 'success' && (
                <p className="risk-advice">Waiting for the local heat-risk assessment.</p>
              )}
              {heatPlan?.recommendation && (
                <div className="generated-advice" aria-live="polite">
                  <strong>What to do now</strong>
                  <p>{heatPlan.recommendation}</p>
                </div>
              )}
              {planStatus === 'loading' && (
                <p className="risk-advice" role="status">Preparing your heat-safety tip…</p>
              )}
              {planStatus === 'error' && (
                <p className="risk-advice" role="alert">
                  Suggestions unavailable: {planError}{' '}
                  <button
                    className="risk-retry"
                    onClick={() => setPlanRetry((retry) => retry + 1)}
                    type="button"
                  >
                    Retry suggestions
                  </button>
                </p>
              )}
            </article>

            <div className="metrics" id="weather-details" aria-label="Weather details">
              <article className="metric-card">
                <span>
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M12 3v18m0-18 6 6m-6-6L6 9" />
                  </svg>
                  Temperature
                </span>
                <strong>{weather ? `${weather.temperature_c.toFixed(1)}°C` : '—'}</strong>
              </article>
              <article className="metric-card">
                <span>
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M12 3s7 8 7 12a7 7 0 0 1-14 0c0-4 7-12 7-12Z" />
                  </svg>
                  Humidity
                </span>
                <strong>
                  {weather ? `${weather.relative_humidity_percent.toFixed(0)}%` : '—'}
                </strong>
              </article>
              <article className="metric-card">
                <span>
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M3 8h12a3 3 0 1 0-3-3M2 12h17a3 3 0 1 1-3 3M4 16h8a3 3 0 1 1-3 3" />
                  </svg>
                  Wind speed
                </span>
                <strong>{weather ? `${weather.wind_speed_m_s.toFixed(1)} m/s` : '—'}</strong>
              </article>
              <article className="metric-card">
                <span>
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <circle cx="12" cy="12" r="4" />
                    <path d="M12 2v2m0 16v2M2 12h2m16 0h2m-15.1-7.1 1.4 1.4m11.4 11.4 1.4 1.4m0-12.8-1.4 1.4M6.3 17.7l-1.4 1.4" />
                  </svg>
                  Solar radiation
                </span>
                <strong>{weather ? `${Math.round(weather.solar_radiation_w_m2)} W/m²` : '—'}</strong>
              </article>
            </div>
          </section>

          {/* Rest Card with Map */}
          <section className="rest-card" id="rest-zone" aria-labelledby="rest-heading">
            {placeSearchStatus === 'loading' && (
              <p className="place-search-status" role="status">Searching for nearby water and cooling places…</p>
            )}
            {placeSearchStatus === 'retrying' && (
              <p className="place-search-status" role="status" aria-live="polite">
                Retrying nearby place search…
              </p>
            )}
            {placeSearchStatus === 'error' && (
              <p className="place-search-status" role="status" aria-live="polite">
                {placeSearchError || 'Nearby place search failed.'}
                <button
                  className="assessment-retry"
                  type="button"
                  onClick={() => {
                    setPlaceSearchStatus('loading');
                    setPlaceSearchRetry((attempt) => attempt + 1);
                  }}
                >
                  Retry search
                </button>
              </p>
            )}
            {!placeSearchRequired && !manualPlaceSearch && ['LOW', 'CAUTION'].includes(riskBand) && (
              <div className="optional-place-search">
                <p>Nearby place search is optional at this risk level.</p>
                <button
                  type="button"
                  className="button button-primary"
                  onClick={() => {
                    setManualPlaceSearch(true);
                    setPlaceSearchRetry(0);
                    setPlaceSearchStatus('loading');
                  }}
                >
                  Find nearby water & shade
                </button>
              </div>
            )}
            <div className="map-panel">
              <div
                className="map-canvas"
                ref={mapContainerRef}
                role="region"
                aria-label="Map showing your current location and all nearby places"
              />
              {mapMessage && (
                <div className="map-message" role="status" aria-live="polite">
                  {mapMessage}
                  <button
                    className="assessment-retry"
                    type="button"
                    onClick={() => {
                      setMapStyleUrl('');
                      setMapConfigRetry((attempt) => attempt + 1);
                    }}
                  >
                    Retry map
                  </button>
                </div>
              )}
            </div>
            <div className="places-heading">
              <div>
                <p className="eyebrow">NEAREST MATCHING PLACE</p>
                <h2 id="rest-heading">
                  {nearestPlace?.name || (placeSearchStatus === 'success'
                    ? 'No nearby matches'
                    : 'Nearby water & cooling places')}
                </h2>
                {nearestPlace && (
                  <p className="walk-time">
                    {nearestPlace.distanceMeters < 1000
                      ? `${Math.round(nearestPlace.distanceMeters)} m away`
                      : `${(nearestPlace.distanceMeters / 1000).toFixed(1)} km away`}
                    {' · '}Closest result in the selected heat-safety categories
                  </p>
                )}
              </div>
              {nearestPlace && (
                <a
                  className="directions-button"
                  href={directionsUrl}
                  target="_blank"
                  rel="noreferrer"
                  aria-label={`Walking directions to nearest place ${nearestPlace.name || ''}`}
                >
                  Directions
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <path d="m3 11 19-9-9 19-2-8-8-2Z" />
                    <path d="m11 13 4-4" />
                  </svg>
                </a>
              )}
            </div>
          </section>
        </div>

        {/* Safety Section */}
        <section className="safety-section" id="safety-tips" aria-labelledby="safety-heading">
          <div className="safety-heading">
            <p className="eyebrow">LOOK AFTER YOURSELF</p>
            <h2 id="safety-heading">Heat safety tips</h2>
            <p>Small steps can help lower your risk while working in hot conditions.</p>
          </div>
          <div className="tips-grid">
            <article className="tip-card">
              <span className="tip-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24">
                  <path d="M12 3s7 8 7 12a7 7 0 0 1-14 0c0-4 7-12 7-12Z" />
                </svg>
              </span>
              <div>
                <h3>Drink water regularly</h3>
                <p>Drink water throughout your shift. Don't wait until you feel thirsty.</p>
              </div>
            </article>
            <article className="tip-card">
              <span className="tip-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24">
                  <circle cx="12" cy="12" r="9" />
                  <path d="M12 7v5l3 2" />
                </svg>
              </span>
              <div>
                <h3>Rest and cool down</h3>
                <p>Take regular breaks in shade or a cool place, especially when the heat risk is high.</p>
              </div>
            </article>
            <article className="tip-card">
              <span className="tip-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24">
                  <path d="M3 11 12 4l9 7M5 10v10h14V10M9 20v-6h6v6" />
                </svg>
              </span>
              <div>
                <h3>Dress for the heat</h3>
                <p>Choose lightweight, loose-fitting clothing and protect yourself from direct sun.</p>
              </div>
            </article>
            <article className="tip-card">
              <span className="tip-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24">
                  <path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z" />
                  <path d="M12 8v5m0 3h.01" />
                </svg>
              </span>
              <div>
                <h3>Notice warning signs</h3>
                <p>Headache, dizziness, nausea, weakness, or heavy sweating can be signs of heat illness. Stop and cool down; get medical help if symptoms worsen or persist.</p>
              </div>
            </article>
          </div>
          <aside className="emergency-callout" aria-label="Heat emergency">
            <strong>Heat emergency</strong>
            <p>If someone is confused, faints, has a seizure, or is unconscious, call local emergency services immediately. Move them to a cool place and start cooling them with water or cool wet cloths. Do not give drinks to someone who is unconscious.</p>
          </aside>
        </section>

      </main>
    </>
  );
}

export default Dashboard;
