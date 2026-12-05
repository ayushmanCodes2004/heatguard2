# HeatGuard Backend

HeatGuard is a Python backend prototype with two related FastAPI applications:

1. **Primary HeatGuard API** (`HeatGuard/api.py`) — weather-backed outdoor WBGT screening, application-defined risk bands, structured heat-safety place planning, and nearby-place search.
2. **Standalone Map app** (`Map/app/main.py`) — the legacy browser-based OSM search interface and API. It reuses the same planning, validation, Nominatim, and Overpass services.

The primary frontend is maintained separately and is not included in this backend archive.

> **Safety boundary:** HeatGuard is a prototype screening tool. Its risk bands are application-defined and are not official ISO/NIOSH classifications. The backend does not issue work/rest schedules or hydration quantities. It is not a substitute for on-site WBGT measurement, a validated workplace heat-safety program, medical assessment, or qualified occupational-safety guidance.

## 1. Architecture

```text
React Native / Web Dashboard
             |
             v
    HeatGuard FastAPI API
       /           \
      /             \
 Heat Engine       Place Planning
      |             |
 Open-Meteo      LangChain LCEL + Groq (optional)
      |             |
 heatstress      Structured Pydantic output
 Liljegren WBGT      |
      |           Local allowlist + bounds validation
 Application-defined risk band
      |             |
      +-------> Nearby Places Service
                      |
                 Overpass API
                      |
          Normalize + deduplicate + Haversine sort
                      |
                 Frontend map/list
```

The LLM receives worker profile, risk-band context, and search text. It does **not** receive device coordinates and does not calculate heat risk, determine exposure thresholds, produce hydration quantities, or invent actual places. Python validates the generated search filters and performs the external OSM request.

## 2. Quick start

Use Python 3.10 or newer. Run commands from the `Backend/` directory.

### Install core backend

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Enable the LangChain/Groq planner

LangChain/Groq is optional. Install it when you want AI-assisted search intent planning:

```bash
python -m pip install -r requirements-ai.txt
```

Without the optional packages or a `GROQ_API_KEY`, the backend uses deterministic rules for nearby-place search. Weather assessment and OSM place discovery do not require Groq.

### Configure local environment

```bash
# Windows PowerShell
Copy-Item Map/.env.example Map/.env

# macOS/Linux
cp Map/.env.example Map/.env
```

Edit `Map/.env` and set:

- `GROQ_API_KEY` (optional; only needed for AI planning)
- `HEATGUARD_PLAN_SIGNING_SECRET` (recommended; generate a unique random secret of at least 32 characters)
- `HEATGUARD_CORS_ORIGINS` (comma-separated exact frontend origins)
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY` for Telegram account linking (the service-role key stays on the backend)
- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_BOT_USERNAME`, and `TELEGRAM_WEBHOOK_SECRET`
- `OVERPASS_USER_AGENT` and `NOMINATIM_USER_AGENT` with a project contact where appropriate

Never commit or include `Map/.env` in an archive. If a real API key was previously exposed in a ZIP, repository, log, or chat, revoke it and create a replacement.

Run `Application/supabase/telegram_notifications.sql` in the Supabase SQL Editor. Create a Telegram bot with @BotFather. Once the API is deployed to a public HTTPS host, set its webhook to `/api/v1/telegram/webhook` and configure the same random webhook secret in both Telegram and `TELEGRAM_WEBHOOK_SECRET`. Users link from the dashboard by opening the bot and tapping **Start**; a phone number alone cannot be used to message a Telegram user.

### Run the primary HeatGuard API

```bash
uvicorn HeatGuard.api:app --host 0.0.0.0 --port 8000 --reload
```

Open `http://127.0.0.1:8000/docs` for the interactive API docs.

### Run the legacy standalone Map app

```bash
python -m Map.app.main
```

By default it serves the legacy page at `http://127.0.0.1:3000` and docs at `/docs`.

## 3. API endpoints

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Process health check; does not call providers |
| `POST` | `/api/v1/assess-heat-risk` | Fetch weather, estimate WBGT, classify prototype risk band |
| `GET` | `/api/v1/map-config` | Return public map style URL |
| `POST` | `/api/v1/heat-safety-plan` | Build validated nearby-place search plan |
| `POST` | `/api/v1/nearby-heat-safety-places` | Search OSM around supplied coordinates |
| `POST` | `/api/v1/telegram/link` | Create an authenticated, short-lived bot-link URL |
| `GET` | `/api/v1/telegram/status` | Check the signed-in user's Telegram connection |
| `DELETE` | `/api/v1/telegram/link` | Disconnect the signed-in user's Telegram chat |
| `POST` | `/api/v1/telegram/alert` | Send a deduplicated HIGH/EXTREME alert |
| `POST` | `/api/v1/telegram/webhook` | Receive Telegram bot `/start` updates |

Telegram endpoints except the webhook validate the Supabase access token against Supabase Auth. HIGH/EXTREME alerts are sent when a connected user's dashboard makes an assessment. There is no background weather monitor, so alerts are not sent while the dashboard is closed.

### Assess heat risk

Request:

```json
{
  "latitude": 13.0827,
  "longitude": 77.595,
  "workload": "heavy",
  "acclimatized": false,
  "in_shade": true
}
```

The response includes requested coordinates, weather inputs, sun/shade WBGT values, workload, acclimatization context, the prototype risk band, and a disclaimer. `recommendation.work_minutes`, `rest_minutes`, and `water_ml_per_hour` are deliberately `null`: the previous fixed values were not validated occupational prescriptions. The client must handle these nullable fields.

### Plan nearby heat-safety places

Request:

```json
{
  "risk_band": "HIGH",
  "worker_profile": "gig_worker"
}
```

The response includes:

- A short risk-specific recommendation generated by the optional LangChain/Groq planner, validated by Pydantic and checked against a conservative deterministic action. If Groq is unavailable, fixed risk-specific wording is returned.
- A query and a bounded list of OSM categories
- Search radius and result limit
- `planningMode`: `llm` or `rules`
- `planToken` when `HEATGUARD_PLAN_SIGNING_SECRET` is configured

The LLM uses LangChain's LCEL composition (`ChatPromptTemplate | structured_model`) and Pydantic structured output. Coordinates are not part of the prompt.

### Search nearby places

Send the returned plan object together with the latest device coordinates, the same risk band/profile, and the user-visible query:

```json
{
  "latitude": 13.0827,
  "longitude": 77.595,
  "risk_band": "HIGH",
  "worker_profile": "gig_worker",
  "query": "Nearby public drinking water and rest places",
  "plan": {
    "recommendation": "Take a break in a cool, shaded place and let your supervisor know.",
    "query": "Nearby public drinking water and rest places",
    "explanation": "",
    "categories": [{"key": "amenity", "value": "drinking_water"}],
    "radius": 1500,
    "maxResultCount": 10,
    "planningMode": "rules",
    "planToken": "<the-token-returned-by-the-plan-endpoint>"
  }
}
```

The example values are illustrative; use the actual plan returned by the endpoint. Keep the entire plan object, including `planToken`, when passing it back. A valid signature binds the query, filters, profile, risk band, and expiry. If the token is missing, invalid, expired, or the query changes, the backend regenerates the plan rather than trusting client-supplied filters. Without a signing secret, it regenerates the plan on the place-search request; the deterministic fallback still works.

The place result contains OSM identifiers, display name, approximate address, categories, coordinates, distance, and OSM URL. The service computes Haversine distance and sorts by the unrounded distance before returning the configured number of nearest candidates. If the first OSM radius returns no records, the backend increases the radius in bounded steps up to the configured maximum and reports `searchRadiusMeters` / `searchAttempts`. The frontend retries empty results and transient upstream failures with exponential backoff.

The HIGH/EXTREME automatic-search behavior is a frontend product rule. LOW/CAUTION users can start a nearby search manually. These application-defined labels do not correspond to official OSHA or ISO/NIOSH auto-search thresholds.

## 4. LangChain / LLM flow

```text
User query + worker profile + existing risk band
                    |
                    v
           ChatPromptTemplate
                    |
                    v
             ChatGroq model
                    |
                    v
      with_structured_output(HeatSafetySearchPlan)
                    |
                    v
         Pydantic + local validation
                    |
                    v
       Allowed OSM categories / bounds
                    |
                    v
            Overpass service
```

The LLM is a search-intent planner, not an autonomous agent. It does not call tools itself. Python owns tool execution and result processing. If Groq is unavailable or returns invalid output, a deterministic rule-based planner maps common terms (water, shade, rest, toilets, clinic, pharmacy, park, etc.) to a restricted OSM filter set.

This keeps the primary user workflow available during AI-provider outages and avoids making safety decisions depend on generated text.

## 5. Caching and external providers

- **Weather:** in-process TTL cache, keyed by rounded coordinates; default 10 minutes.
- **Overpass:** in-process TTL cache keyed by the normalized query; default 3 minutes.
- **Nominatim:** existing bounded in-process cache and minimum interval between uncached lookups.

These caches are per process. They are not shared between multiple Render instances or Uvicorn workers and are not a substitute for Redis at scale. Set the respective cache TTL to `0` to disable it.

Provider use:

| Provider | Purpose | Coordinates sent? |
|---|---|---|
| Open-Meteo | Current forecast/grid weather inputs | Yes |
| `heatstress` | Local Liljegren WBGT calculation | No network call by this project code |
| Groq | Search intent only | No |
| Overpass / OpenStreetMap | Nearby place data | Yes |
| Nominatim | Resolve selected OSM object coordinates in legacy directions flow | OSM type/ID |
| OpenFreeMap | Map style/tiles in browser | Browser map viewport |
| Google Maps | Opens an external directions URL | Origin/destination included in URL |

Public Nominatim and Overpass instances are rate-limited. They are suitable for a low-volume prototype, not a high-volume production backend.

## 6. Run tests

Run from `Backend/` after installing `requirements.txt`:

```bash
python -m unittest discover -s Map/tests -v
python -m unittest discover -s HeatGuard/tests -v
```

The test suites mock external providers. Passing tests do not prove that live Open-Meteo, Groq, Nominatim, Overpass, map tiles, or a deployed frontend are available.

## 7. Deployment notes

For Render or another container host, use the primary API command:

```bash
uvicorn HeatGuard.api:app --host 0.0.0.0 --port $PORT
```

Set these environment variables in the host dashboard:

- `HEATGUARD_CORS_ORIGINS`: exact deployed frontend origin(s), comma-separated; do not use `*`.
- `HEATGUARD_PLAN_SIGNING_SECRET`: unique random value of at least 32 characters.
- `GROQ_API_KEY`: optional; without it the rules planner is used.
- `OVERPASS_USER_AGENT` / `NOMINATIM_USER_AGENT`: identify your application appropriately.

Do not deploy the legacy Map UI and primary API as separate services unless you explicitly want two applications. The primary HeatGuard API already imports the shared Map services.

## 8. Current scope and remaining production work

The backend includes Telegram chat linking and deduplicated alert delivery, but does not include a scheduled alert runner, WhatsApp/SMS, contractor dashboards, or Redis. Assessment and nearby-search endpoints remain unauthenticated; only the Telegram user endpoints validate Supabase access tokens. Before a real worker rollout, add a background worker/queue for continuous monitoring, robust delivery retries/receipts, API rate limiting, shared caching, monitoring, and occupational-safety validation with qualified experts.

OSM tags do not prove water potability, shade, indoor cooling, open hours, eligibility, accessibility, public access, or site safety. Search results must be presented as **potential candidates**, not verified facilities.

## 5. Frontend authentication boundary

The companion React application authenticates users with Supabase Auth and stores each worker profile under Supabase row-level security. Telegram user endpoints verify access tokens by asking Supabase Auth for the current user; assessment and nearby-search endpoints still do not validate tokens. Do not use a Supabase `service_role` key in the browser.
