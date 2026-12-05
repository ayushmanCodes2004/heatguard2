# HeatGuard Backend — Architecture and Implementation Analysis

**Reviewed implementation:** 3 December 2026  
**Architecture style:** Modular monolith with a separate legacy Map entry point  
**Primary API:** `HeatGuard.api:app`  
**Python:** 3.10+

---

## 1. Executive summary

The backend is a good fit for a **modular monolith**. Its main responsibilities are closely related and do not currently justify a microservice split:

1. Retrieve weather inputs for a GPS coordinate.
2. Estimate outdoor WBGT using the `heatstress` Liljegren implementation.
3. Classify a prototype heat-risk band using workload and acclimatization context.
4. Generate a short risk-specific next-step recommendation and translate search intent into bounded OpenStreetMap filters.
5. Search Overpass, normalize OSM features, calculate distances, and return nearby candidates.

The primary API remains a single FastAPI application. Shared map functionality lives under the importable `Map.app` package. The standalone Map browser app is retained for development, but is no longer imported through a generic top-level `app` package or a runtime `sys.path` insertion.

### What has been improved in this version

- Fixed non-finite WBGT risk classification (`NaN`/`Infinity` can no longer become a risk band).
- Added stricter timestamp and numeric validation around the WBGT calculation.
- Removed unvalidated fixed work/rest/hydration quantities from live API output. The corresponding fields remain present but return `null`.
- Added a short, risk-specific one-line recommendation using LangChain/Groq structured output, with a deterministic fallback when the model is unavailable or fails validation.
- Converted LangChain planning to an explicit LCEL composition: `ChatPromptTemplate | structured_model`.
- The LLM receives only the supplied risk context, worker profile, and search intent; coordinates and actual map results stay outside the prompt.
- Added deterministic search fallback when the Groq key, provider, or LangChain dependencies are unavailable.
- Added strict Pydantic validation and an OSM heat-safety category allowlist.
- Added optional HMAC plan tokens to detect modified or stale client-returned search plans.
- Added bounded in-process TTL caches for weather and successful Overpass queries.
- Replaced generic `app.*` imports with `Map.app.*` and made both applications importable from the backend root.
- Unified dependency installation and updated tests and documentation.
- Removed the real local `.env` from the distributable project; only `.env.example` is included.

The backend is still a prototype. The companion frontend has Supabase authentication and worker-profile onboarding. Telegram link/status/alert endpoints verify the Supabase session with Auth; the assessment and nearby-search endpoints remain unauthenticated. Telegram chat links and idempotency records are stored in Supabase, but there is no assessment-history persistence, background scheduling, Redis, distributed rate limiting, or WhatsApp/SMS delivery.

---

## 2. Current architecture

```text
                React Native / Web Dashboard
                           |
                           | HTTP / JSON
                           v
                  HeatGuard FastAPI API
                  HeatGuard/api.py
                           |
            +--------------+--------------+
            |                             |
            v                             v
       Heat Engine                  Nearby Place Flow
            |                             |
     Open-Meteo client             Search Planner
            |                      (LangChain optional)
            v                             |
      WeatherReading              ChatPromptTemplate
            |                            |
            v                         ChatGroq
     WBGT / Liljegren                  (optional)
       `heatstress`                       |
            |                     structured Pydantic model
            v                             |
    classify_risk()                       v
            |                    local validation/allowlist
            v                             |
    application risk band                 v
            |                    Nearby Places Service
            |                             |
            |                             v
            |                       Overpass query
            |                             |
            |                             v
            |                  normalize / deduplicate
            |                             |
            |                             v
            |                  Haversine distance sorting
            |                             |
            +--------------+--------------+
                           |
                           v
                  JSON response to client
```

### Architecture judgement

**Keep the modular monolith.** Heat calculation, planning, and place discovery have simple request/response relationships and currently have no independent scaling or deployment requirements. Creating separate services, Kafka topics, or an agent orchestration server now would add operational complexity without a demonstrated benefit.

The `Map/` directory is a package boundary, not a separate microservice. The legacy Map FastAPI app remains independently runnable for its browser UI, but the primary application imports its service modules directly.

---

## 3. Directory structure

```text
Backend/
├── README.md
├── PROJECT_ANALYSIS.md
├── SECURITY.md
├── requirements.txt
├── requirements-ai.txt
├── pyproject.toml
├── common/
│   ├── __init__.py
│   └── ttl_cache.py
├── HeatGuard/
│   ├── __init__.py
│   ├── api.py
│   ├── requirements.txt
│   ├── heatstrain/
│   │   ├── __init__.py
│   │   ├── weather.py
│   │   ├── wbgt.py
│   │   ├── iso7243.py
│   │   └── rest_cycle.py
│   └── tests/
│       ├── test_api.py
│       ├── test_iso7243.py
│       ├── test_wbgt.py
│       └── test_weather.py
└── Map/
    ├── __init__.py
    ├── .env.example
    ├── README.md
    ├── requirements.txt
    ├── app/
    │   ├── main.py
    │   ├── api/
    │   │   ├── dependencies.py
    │   │   └── routes/
    │   ├── core/
    │   │   ├── config.py
    │   │   ├── errors.py
    │   │   └── profiles.py
    │   ├── llm/
    │   │   ├── groq.py
    │   │   ├── fallback.py
    │   │   ├── heat_safety_planner.py
    │   │   ├── planner.py
    │   │   └── prompts.py
    │   ├── schemas/
    │   │   ├── heat_safety.py
    │   │   └── search.py
    │   ├── services/
    │   │   ├── heat_safety.py
    │   │   ├── http.py
    │   │   ├── nominatim.py
    │   │   ├── overpass.py
    │   │   └── plan_tokens.py
    │   └── utils/
    │       ├── coordinates.py
    │       └── geo.py
    ├── public/
    │   ├── index.html
    │   ├── app.js
    │   ├── directions.js
    │   └── styles.css
    └── tests/
        ├── test_api.py
        ├── test_config.py
        ├── test_heat_safety.py
        ├── test_nominatim.py
        ├── test_overpass.py
        ├── test_planner.py
        ├── test_search_service.py
        └── test_validation.py
```

The primary frontend is maintained separately and is not in this archive.

---

## 4. Primary API request flows

### 4.1 Heat-risk assessment

Endpoint: `POST /api/v1/assess-heat-risk`

```text
Client coordinates + workload + acclimatization + shade context
                              |
                              v
                      Pydantic request checks
                              |
                              v
                      Open-Meteo current data
                              |
                              v
              finite/physical input validation
                              |
                              v
               heatstress Liljegren WBGT model
                              |
                              v
                     classify_risk()
                              |
                              v
              response + screening disclaimer
```

Weather fields requested:

- `temperature_2m`
- `relative_humidity_2m`
- `wind_speed_10m`
- `shortwave_radiation`
- `surface_pressure`
- current observation `time`

Units explicitly requested are m/s for wind and UTC for time. Missing, non-numeric, or non-finite provider values fail the assessment instead of being replaced by defaults.

`estimate_wbgt()` validates the timestamp as ISO-8601. Since the Open-Meteo request explicitly uses UTC, a timestamp without an offset is interpreted as UTC; offset-aware values are normalized to UTC before the solar calculation. Solar and shade WBGT values are retained separately.

### 4.2 Risk classification

`HeatGuard/heatstrain/iso7243.py` contains:

- `Workload`: light, moderate, heavy, very heavy.
- `RiskBand`: LOW, CAUTION, HIGH, EXTREME.
- Reference threshold values derived from the source assumptions already documented in the project.
- Prototype-defined `band_width_c` (default 3°C).

A previous edge case allowed `NaN` comparisons to fall through to `EXTREME`. The classifier now rejects non-finite WBGT, validates the workload enum, and requires a real boolean acclimatization flag.

**Important scientific boundary:** these four labels and the 3°C band width are application-defined. They are not official ISO 7243 risk labels or a complete NIOSH RAL/REL work/rest algorithm. The derived unacclimatized thresholds use prototype upper workload-band rates; they should be treated as assumptions pending qualified review.

### 4.3 Work/rest/hydration response

The former fixed mapping (e.g. 45/15 minutes and 250 ml/hour) was not individualized or validated. It has been removed from the active response.

The response keeps these keys for API-shape continuity:

```json
{
  "work_minutes": null,
  "rest_minutes": null,
  "water_ml_per_hour": null,
  "label": "Screening only",
  "note": "No work/rest schedule or water quantity is prescribed..."
}
```

The client must handle nullable values. Do not render `null` as zero.

---

## 5. LangChain and Groq architecture

### 5.1 Correct role of the LLM

The planner is a **structured LLM pipeline**, not an autonomous tool-calling agent.

The model selects:

- A concise nearby-place search query.
- Candidate OSM tag categories from the allowed heat-safety list.
- Search radius within configured bounds.
- Maximum result count within configured bounds.

The model does not:

- Compute WBGT or change the supplied risk band.
- Generate work/rest schedules or water quantities.
- Call Overpass itself.
- Receive device coordinates.
- Return actual facility names, addresses, distances, open hours, or availability.

That is the right separation for the current use case. An agent framework is unnecessary while the workflow is predictable and deterministic after planning.

### 5.2 LCEL flow

`Map/app/llm/heat_safety_planner.py` composes the prompt and structured model using LCEL:

```python
prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("human", human_prompt),
])

structured_model = model.with_structured_output(
    HeatSafetySearchPlan,
    method="function_calling",
)

planner_chain = prompt | structured_model
result = planner_chain.invoke({})
```

`HeatSafetySearchPlan` is deliberately narrower than the client-visible plan. Its schema contains search fields only. Python then builds the response text and validates the search filters with local Pydantic schemas and allowlists.

### 5.3 Provider fallback

Groq and LangChain are optional dependencies. The request does not fail just because the key, provider, or integration package is missing.

`Map/app/llm/fallback.py` maps common user terms to bounded OSM categories. The API returns `planningMode`:

- `llm` — validated structured plan from LangChain/Groq.
- `rules` — deterministic keyword fallback.

The fallback is intentionally simple and transparent. It is not an LLM substitute for arbitrary natural language, but it keeps common heat-safety searches available.

### 5.4 Why not an Agent / LangGraph right now?

The current workflow is:

```text
prompt → structured filters → local validation → Python Overpass call
```

The backend already owns the actual tool call. Adding an agent loop would introduce dynamic execution, more failure modes, more prompt/tool security considerations, and additional latency without adding necessary capability.

Reconsider an agent only when the product genuinely needs multi-step tool choice or iterative recovery, such as choosing between multiple verified data providers, geocoding an ambiguous place request, or asking the user a follow-up question. Keep heat-risk decisions deterministic and outside the LLM.

---

## 6. Nearby-place search flow

Endpoint: `POST /api/v1/nearby-heat-safety-places`

1. Validate the request, coordinates, query, worker profile, and risk band.
2. Parse and validate the client-returned plan.
3. Verify the optional HMAC plan token. The signature binds query, categories, radius, count, risk band, worker profile, planner mode, and expiry.
4. If the token is absent/invalid/expired or the query was edited, generate a fresh plan server-side.
5. Revalidate filters against the heat-safety OSM allowlist and configured bounds.
6. Build the Overpass QL query.
7. Call Overpass with timeout and configured user agent.
8. Normalize valid nodes, ways and relations; deduplicate OSM IDs; prefer name/brand/operator; create readable fallbacks; and format available address data.
9. Calculate Haversine distances from the requested center.
10. Sort by exact unrounded distance, truncate to max result count, and return candidates.

### 6.1 Plan-token integrity

`Map/app/services/plan_tokens.py` uses HMAC-SHA256 and constant-time signature comparison. Tokens expire according to `HEATGUARD_PLAN_TOKEN_TTL_SECONDS` (default 900 seconds).

Set `HEATGUARD_PLAN_SIGNING_SECRET` to a unique random secret of at least 32 characters. Without this secret, generated plans are not cryptographically bound to the server and the nearby endpoint regenerates the plan instead of trusting client filters. Keep the frontend passing the entire returned plan object, including `planToken`.

This token is an integrity mechanism, not user authentication. It does not identify the worker or authorize access to private user data.

### 6.2 OSM data limitation

OSM tags are community-maintained map metadata. A result tagged `amenity=drinking_water` does not prove that water is potable, currently available, or working. A park or shelter tag does not prove shade, cooling, public access, hours, or safety. UI copy must describe results as potential nearby candidates.

---

## 7. Caching and provider resilience

`common/ttl_cache.py` implements a small thread-safe bounded in-process TTL cache. Returned values are copied so callers cannot mutate cached data.

| Data | Default TTL | Key | Notes |
|---|---:|---|---|
| Open-Meteo current weather | 600 seconds | rounded latitude/longitude | Forecast/grid estimate; not a site sensor |
| Overpass search result | 180 seconds | SHA-256 of generated query | Successful results only |
| Nominatim coordinate lookup | existing settings | OSM type/ID | Existing bounded cache and request-interval gate |

These caches are process-local. Multiple worker processes and replicas do not share entries. Redis is a later scaling improvement if duplicate requests become material.

External provider failures are mapped to safe HTTP errors. Logs record error classes rather than dumping provider payloads or secret values.

---

## 8. Package and application startup

The old integrated API appended `Map/` to `sys.path` and imported a generic package named `app`. That could create import collisions and made the launch mode dependent on the current directory.

The updated code adds package markers and uses explicit namespaces:

- `HeatGuard.api:app`
- `Map.app.main:app`
- `Map.app.services.*`

Run commands from the `Backend/` root after installing dependencies. The root `pyproject.toml` discovers `HeatGuard*`, `Map*`, and `common*` packages.

---

## 9. Configuration and secrets

The safe configuration template is `Map/.env.example`. A real `Map/.env` must remain local and is excluded from the distributable ZIP.

Important settings:

| Setting | Default / purpose |
|---|---|
| `GROQ_API_KEY` | Optional model credential |
| `GROQ_MODEL` | Groq model name |
| `HEATGUARD_PLAN_SIGNING_SECRET` | Optional HMAC key; recommended for deployment |
| `HEATGUARD_PLAN_TOKEN_TTL_SECONDS` | Plan token validity window |
| `HEATGUARD_CORS_ORIGINS` | Explicit comma-separated browser origins |
| `WEATHER_CACHE_TTL_SECONDS` | Weather cache TTL |
| `OVERPASS_CACHE_TTL_SECONDS` | Successful Overpass cache TTL |
| `SEARCH_MAX_QUERY_LENGTH` | User query cap |
| `SEARCH_MIN_RADIUS_METERS` / `SEARCH_MAX_RADIUS_METERS` | Search radius bounds |
| `SEARCH_MAX_RESULT_COUNT` | Maximum results |
| `SEARCH_MAX_CATEGORIES` | Maximum OSM categories |
| `OVERPASS_TIMEOUT_SECONDS` | Overpass network timeout |
| `NOMINATIM_REQUEST_INTERVAL_SECONDS` | Minimum delay between uncached lookups |
| `MAP_STYLE_URL` | Public OpenFreeMap style URL |

Never expose `GROQ_API_KEY` or the plan-signing secret to the React Native/web frontend.

---

## 10. Security and operational review

### Improvements now in place

- Secrets are not included in the release ZIP; `.env.example` contains placeholders only.
- Pydantic rejects unexpected fields on primary request models.
- Latitude/longitude values reject NaN and infinity and are range-limited.
- Assessment context booleans use strict validation.
- Heat-safety OSM categories are allowlisted.
- Radius, query length, category count and result count have configured bounds.
- Client-returned search plans can be HMAC-verified.
- CORS rejects wildcard origins and uses explicit configured origins.
- Primary API request bodies are capped, including chunked uploads.
- Security response headers include `X-Content-Type-Options` and `Referrer-Policy`.
- HeatGuard responses use `Cache-Control: no-store`.
- Weather and Overpass caches have bounded size/TTL.

### Not implemented yet

- General API authentication/authorization or tenant isolation; only Telegram user endpoints validate Supabase sessions.
- Redis/shared caching or distributed rate limiting.
- Per-user/per-IP API rate limiting.
- Assessment history, scheduled user preferences, and delivery monitoring.
- Background scheduler and notification queue.
- Background Telegram alert scheduling, delivery receipts/retries, or WhatsApp/SMS/email delivery.
- Provider circuit breaker/central observability stack.
- Verified facility data, water-quality status, opening hours, shade/cooling, or accessibility.

These should be added when their product requirements and data model are defined; they are not represented as already working.

---

## 11. Tests and verification

Verification for the current revised source tree (December 3, 2026):

- `Map/tests`: **47 passed** after the short-recommendation and bounded-radius changes.
- `HeatGuard/tests`: **9 passed** (`test_iso7243.py` and `test_weather.py`). The `test_api.py` and `test_wbgt.py` modules could not be imported in this environment because the declared `heatstress` dependency is not installed.
- Frontend utility tests: **9 passed** using Node's built-in test runner.
- Frontend JS/JSX parsing: **26 files parsed with zero TypeScript parser diagnostics**.
- A production Vite build was not run: the environment had no `node_modules`, and package registry DNS was unavailable. Run `npm install` and `npm run build` locally.
- Supabase email/Google authentication was not live-tested because no Supabase project credentials or Google OAuth client were supplied.
- Live Open-Meteo, Groq, Nominatim, Overpass and frontend-to-backend browser behavior were not exercised.

Passing mocked tests is not a live-provider availability guarantee. Install the declared backend dependencies, including the real `heatstress` package, and run the full suites locally/CI before deployment.

## 12. Recommended next phases

### P0 — before showing this to real workers

1. Validate workload mapping and WBGT assumptions with a qualified occupational-hygiene professional.
2. Use site-level instruments or explicitly communicate forecast-grid uncertainty.
3. Do not add work/rest or water-volume instructions without occupational-safety validation.
4. Rotate any Groq credential that has ever been included in an uploaded ZIP or shared archive.
5. Configure explicit production CORS origins and a unique plan-signing secret.

### P1 — product/backend foundation

1. Add Postgres models for assessment history and scheduled notification preferences.
2. Extend authentication and authorization to assessment/search APIs after defining worker/contractor/admin roles.
3. Add rate limiting and a shared cache (Redis) once the app runs multiple workers/replicas.
4. Add provider health metrics, structured logs, tracing/request IDs, and alerts.

### P2 — notifications and scheduled monitoring

1. Add a separate background worker for periodic risk refresh and alert evaluation.
2. Add a queue (Redis-backed or managed) with retry/backoff and idempotency keys.
3. Add delivery receipts/monitoring; consider WhatsApp/SMS only after provider/account requirements are met.
4. Keep location sharing opt-in and avoid sending exact coordinates unless necessary and consented.

### P3 — richer place confidence

1. Enrich OSM candidates with authoritative/open municipal datasets where available.
2. Add data freshness and source metadata.
3. Distinguish “mapped candidate” from “verified/available facility”.
4. Collect corrections from users without claiming that crowdsourced status is guaranteed.

---

## 13. Final architecture verdict

Keep the modular monolith. The strongest shape for the current product is:

- FastAPI as the API boundary.
- Pure Python modules for weather normalization, WBGT, risk classification, and safety policy.
- LangChain LCEL + Groq for optional structured one-line safety wording and nearby-search intent.
- Pydantic + allowlists for output validation.
- Python services for Overpass/Nominatim calls and geospatial calculations.
- Small in-process TTL caches now; Redis only when multi-instance requirements justify it.
- A separate background worker later for scheduled alerts, rather than putting timers or message delivery inside the API request process.

This is simpler to deploy, test, explain, and extend than prematurely converting the project into many microservices or an autonomous LLM agent.


---

## 14. December 3, 2026 application integration update

The paired React application now includes Supabase email/password signup/login, Google OAuth, and required onboarding for `gig_worker`, `traffic_police`, or `construction_worker`, with a workload selection. Worker metadata is stored in `public.worker_profiles`; `Application/supabase/worker_profiles.sql` enables RLS and limits each authenticated user to their own row. Telegram link/status/alert endpoints validate Supabase access tokens, but the assessment and nearby-search routes do not, so frontend authentication is not equivalent to general backend API authorization.

The heat-safety planner now returns a concise, risk-specific one-sentence recommendation. LangChain/Groq generates it when available; Pydantic validation restricts it to 22 words, one sentence, and no numeric hydration/work/rest schedules. If the LLM is unavailable or the text is unsuitable, the backend returns a deterministic risk-specific fallback. The frontend renders that recommendation instead of the former long disclaimer paragraphs.

The frontend product rule automatically searches for nearby places at HIGH and EXTREME, while LOW and CAUTION keep a manual search action. This is a HeatGuard UX decision, not an OSHA/ISO/NIOSH threshold. The backend expands the Overpass radius in bounded steps; the frontend retries empty results and transient map/search failures with exponential backoff capped at five minutes. Permanent 4xx request errors stop automatic retries and expose a manual retry.
