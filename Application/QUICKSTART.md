# HeatGuard Application — Quick Start

The frontend and backend are separate applications. Keep them in sibling folders and run them in two terminals.

## 1. Configure Supabase (required for sign-up / login)

1. Create a Supabase project.
2. In **SQL Editor**, run `supabase/worker_profiles.sql` and `supabase/telegram_notifications.sql` from this folder.
3. In **Project Settings → API**, copy the Project URL and browser-safe publishable key (or legacy `anon` key). Never use the `service_role` key in the browser.
4. Follow `SUPABASE_SETUP.md` to enable Email and Google providers and configure the OAuth redirect URLs.
5. Copy `.env.example` to `.env` and set the values below.

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=YOUR_SUPABASE_PUBLISHABLE_OR_ANON_KEY
```

Restart Vite after changing `.env`. The account journey is: landing page → sign up / sign in → required worker profile → dashboard.

## 2. Configure and start the backend

From the `Backend/` directory:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-ai.txt
Copy-Item Map/.env.example Map/.env
```

In `Backend/Map/.env`, set:

- `GROQ_API_KEY` to enable LLM-generated one-line recommendations and AI-assisted place planning. If missing or unavailable, deterministic safe wording and search rules are used.
- `HEATGUARD_PLAN_SIGNING_SECRET` to a random secret of at least 32 characters.
- `HEATGUARD_CORS_ORIGINS=http://localhost:5173`.
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY` for backend-verified Telegram linking. Keep the service-role key only on the backend.
- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_BOT_USERNAME`, and a random `TELEGRAM_WEBHOOK_SECRET`.

Generate a signing secret:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## 3. Set up Telegram alerts

1. In Telegram, create a bot with **@BotFather** and copy its token and username into the backend environment (`TELEGRAM_BOT_TOKEN` and `TELEGRAM_BOT_USERNAME`).
2. Set `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY` in `Backend/Map/.env`. These are backend settings, not `VITE_*` browser variables.
3. Generate a separate random value for `TELEGRAM_WEBHOOK_SECRET` using the command above.
4. Telegram requires a publicly reachable HTTPS backend for bot linking. After deploying the backend, register its webhook URL with Telegram:

```powershell
$body = @{
  url = "https://YOUR_BACKEND_HOST/api/v1/telegram/webhook"
  secret_token = "YOUR_TELEGRAM_WEBHOOK_SECRET"
} | ConvertTo-Json
Invoke-RestMethod -Method Post `
  -Uri "https://api.telegram.org/bot$env:TELEGRAM_BOT_TOKEN/setWebhook" `
  -ContentType "application/json" -Body $body
```

Workers connect Telegram from the dashboard by opening the bot link and tapping **Start**. Telegram bots cannot initiate chats by phone number. Connecting is optional; linked users receive HIGH/EXTREME alerts from dashboard assessments, with a Google Maps nearby water/cooling search link. The message includes the user's current coordinates. Disconnecting from the dashboard removes the Telegram chat mapping.

This sends alerts when the signed-in dashboard performs an assessment; it does not continuously monitor weather or send alerts while the app is closed.

Start the API from `Backend/`:

```powershell
uvicorn HeatGuard.api:app --host 0.0.0.0 --port 8000 --reload
```

Check `http://localhost:8000/health` and `http://localhost:8000/docs`.

## 4. Start the frontend

In a second terminal, from `Application/`:

```powershell
npm install
npm run dev
```

Open `http://localhost:5173`. Browser geolocation works on localhost and HTTPS; allow location access when prompted.

## 5. Risk-based nearby search

HeatGuard applies this **product rule** to its application-defined bands:

| Risk band | Automatic nearby-place search |
|---|---|
| LOW | No; user can search manually |
| CAUTION | No; user can search manually |
| HIGH | Yes |
| EXTREME | Yes |

This is an app interaction rule, not an OSHA/ISO/NIOSH threshold. The frontend retries empty results and transient nearby-search/map-config network, rate-limit, or server failures with exponential backoff capped at five minutes. Permanent 4xx request errors stop automatic retries and show a manual retry. The backend broadens the Overpass search radius in bounded steps for each search request.

## 6. Build and test

```powershell
npm test
npm run build
npm run preview
```

## Notes

- Work profiles: `gig_worker`, `traffic_police`, `construction_worker`.
- Workloads: `light`, `moderate`, `heavy`, `very_heavy`.
- The dashboard shows a short model-generated recommendation when Groq is available; deterministic risk-specific wording is used when the model is unavailable.
- The dashboard does not display the old long screening/disclaimer paragraphs, observation timestamp, or raw generated search query.
- `recommendation.work_minutes`, `rest_minutes`, and `water_ml_per_hour` remain nullable and are not shown as occupational prescriptions.
- Public OpenStreetMap/Overpass services are community infrastructure with usage limits. Backoff reduces load but cannot guarantee that a place will eventually be returned. A missing OSM record is not proof that a facility does not exist.
- Never expose Groq keys, plan-signing secrets, Telegram bot credentials, or Supabase `service_role` keys in `VITE_*` variables.
