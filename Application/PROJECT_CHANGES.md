# HeatGuard change notes

## User-facing behavior

- The heat-risk card shows a one-line recommendation returned by the plan endpoint. Groq/LangChain is used when configured; validated deterministic risk-specific wording is the fallback.
- The previous long caution copy, observation timestamp line, long screening paragraph, and raw "Finding nearby places matching ..." query status are not rendered in the dashboard.
- Automatic place discovery runs for HIGH and EXTREME. LOW and CAUTION retain a manual place-search action. This is a HeatGuard product UX rule, not an OSHA/ISO/NIOSH rule.
- Empty results and retryable network, rate-limit, and server errors are retried with exponential backoff capped at five minutes. Non-retryable 4xx input/auth errors are surfaced with a manual retry action.
- The backend expands the Overpass radius on an empty result in bounded steps, up to the configured maximum.

## Authentication and onboarding

- Email/password signup and login plus Google OAuth are implemented using Supabase Auth.
- First-time signed-in users must complete worker profile onboarding. Supported roles are `gig_worker`, `traffic_police`, `construction_worker`; workload options are `light`, `moderate`, `heavy`, `very_heavy`.
- Run `supabase/worker_profiles.sql` in Supabase before profile onboarding. RLS policies scope each profile row to `auth.uid()`.
- Configure `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY` (or anon key) locally. Do not put a `service_role` key in the browser.
- Google OAuth requires setup in Google Cloud and the Supabase Auth provider/redirect allow-list. OAuth was not live-tested because no project credentials were supplied.

## Validation status

- Frontend unit tests use Node's built-in test runner. A browser build and Supabase OAuth round-trip require `npm install`, a configured Supabase project, and local browser testing.
- Backend Map suite is run from the `Backend/` directory with `python -m unittest discover -s Map/tests -v`.
- HeatGuard scientific calculations still require the real `heatstress` dependency to run locally; use the exact dependencies from `requirements-ai.txt` / `requirements.txt` as documented in the backend README.
