# Frontend architecture

```text
Unauthenticated visitor
    |
    +--> Supabase email/password or Google OAuth
              |
              v
       Required worker onboarding
              |
              v
        Supabase worker_profiles (RLS owner-only)
              |
              v
          HeatGuard Dashboard
              |
              +--> FastAPI heat assessment (Open-Meteo + WBGT)
              |        |
              |        v
              |    application risk band
              |
              +--> LangChain/Groq structured recommendation + OSM search plan
                       |
                       v
                 backend validation / rules fallback
                       |
                       v
                 conditional nearby-place search
                    LOW/CAUTION: manual
                    HIGH/EXTREME: automatic
                       |
                       v
                 bounded radius expansion + retry/backoff
                       |
                       v
                   MapLibre + place list + directions
```

## Frontend responsibilities

- Supabase manages authentication; the browser stores only a Supabase publishable/anon key.
- `worker_profiles` stores one role/workload row per signed-in user, protected by row-level security.
- The dashboard gets browser location, sends the assessment request, and displays the returned application risk band.
- The plan endpoint returns a short recommendation and structured nearby-search filters. The frontend passes the whole plan back unchanged so the optional HMAC plan token remains intact.
- `heatSafetyPolicy.js` contains the product rule for automatic place searches and the transient-error retry/backoff policy.
- Nearby-place retries continue for empty results and transient network, 429, and 5xx failures, with exponential backoff capped at five minutes. Permanent 4xx errors are surfaced with manual retry rather than replayed indefinitely.

The risk bands are application-defined screening bands. The HIGH/EXTREME automatic-search behavior is a HeatGuard user-experience rule, not an official OSHA/ISO/NIOSH threshold.
