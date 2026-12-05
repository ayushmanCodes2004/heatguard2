# HeatGuard pages

## Landing (`src/pages/Landing.jsx`)

The public landing page describes HeatGuard and links visitors into sign-up or login.

## Authentication (`src/auth/AuthPage.jsx`)

Supabase Auth supports email/password sign-up, email/password login and Google OAuth. The split-panel layout follows the HTML design provided with the project.

## Worker profile setup (`src/auth/ProfileSetupPage.jsx`)

First-time authenticated users must choose their work profile (gig worker, traffic police or construction worker), usual workload, and display name. The record is stored in `public.worker_profiles`, protected by row-level security.

## Dashboard (`src/pages/Dashboard.jsx`)

- Requests location through the browser Geolocation API.
- Gets weather-backed WBGT screening and application-defined risk band from FastAPI.
- Displays one concise risk-specific recommendation from LangChain/Groq, with deterministic wording as fallback.
- Automatically searches nearby places for HIGH and EXTREME. LOW and CAUTION users can search manually. This is HeatGuard product behavior, not an official occupational threshold.
- Offers optional Telegram linking; linked users receive HIGH/EXTREME alerts with a nearby water/cooling map search link when the dashboard assesses local conditions.
- Retries empty place results and transient map/API failures with exponential backoff. The backend broadens the OSM radius in bounded steps.
- Shows candidate places on MapLibre and provides walking directions. OSM tags are not proof that a place is open, safe, shaded, cool, accessible or has potable water.
- Includes general heat-safety reminders and emergency warning-sign information.

## Page flow

```text
Landing → Sign up / Log in → Worker profile setup (first sign-in) → Dashboard
                                              ↑                  |
                                              └──── Sign out ────┘
```
