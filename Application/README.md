# HeatGuard Application

React + Vite frontend for HeatGuard's heat-risk screening and nearby heat-safety place discovery. Includes Supabase email/password and Google authentication, required worker-profile onboarding, and the authenticated dashboard.

## Run

1. Run `supabase/worker_profiles.sql` in the Supabase SQL Editor.
2. Copy `.env.example` to `.env` and configure the API URL, Supabase URL and browser-safe publishable/anon key.
3. Configure Email and Google authentication redirect URLs in Supabase as described in `SUPABASE_SETUP.md`.
4. Run `npm install` and `npm run dev`.

See `QUICKSTART.md` for the complete backend + frontend startup flow.

## Key modules

- `src/auth/`: sign up, sign in, Google OAuth and worker-profile onboarding.
- `src/utils/supabase.js`: browser-safe Supabase client and worker/workload options.
- `src/pages/Dashboard.jsx`: geolocation, heat assessment, LangChain plan, risk-based nearby search, MapLibre and retry behavior.
- `src/utils/heatSafetyPolicy.js`: HIGH/EXTREME automatic-search product rule and retry/backoff policy.
- `src/utils/api.js`: centralized FastAPI client and error handling.
- `supabase/worker_profiles.sql`: profile table and owner-only RLS policies.

## Commands

```bash
npm test
npm run build
npm run preview
```

No backend credentials belong in this frontend. `VITE_*` values are public and embedded into the built application. Only use a Supabase publishable/anon key here—never the `service_role` key.

The archive intentionally does not include a stale lockfile after adding the Supabase client. Run `npm install` once in your environment to resolve dependencies and generate a fresh `package-lock.json` before committing or running CI.
