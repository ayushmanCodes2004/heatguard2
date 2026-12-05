# Supabase setup for HeatGuard

HeatGuard uses Supabase Auth for email/password and Google sign-in. The authenticated user's worker profile is stored in `public.worker_profiles`; the frontend never uses a service-role key.

## 1. Create a Supabase project

Create a project in the Supabase dashboard. In **Project Settings → API** (or the project's Connect dialog), copy:

- Project URL
- Publishable key (or the legacy `anon` key)

Do not put a `service_role` key in a `VITE_` variable or in frontend code.

## 2. Create the worker profile table

Open **SQL Editor → New query**, paste the contents of `supabase/worker_profiles.sql`, and run it. The table has row-level security policies that let an authenticated user read, create and update only the row whose `id` matches `auth.uid()`.

## 3. Configure local frontend environment

Copy `.env.example` to `.env` and set:

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=YOUR_SUPABASE_PUBLISHABLE_OR_ANON_KEY
```

Restart Vite after changing `.env`.

## 4. Enable email/password

In **Authentication → Sign In / Providers**, enable Email. Configure whether email confirmation is required. If confirmation is enabled, the new user must click the confirmation email before they can continue to worker-profile setup.

## 5. Enable Google sign-in

1. In Google Cloud Console, create an OAuth 2.0 Web Client ID.
2. Add the Supabase Auth callback URL shown in **Supabase → Authentication → Providers → Google** to the Google OAuth client's authorized redirect URIs.
3. Enable Google in Supabase and paste the Google Client ID and Client Secret there.
4. In **Supabase → Authentication → URL Configuration**, set the Site URL to `http://localhost:5173` for local development and add `http://localhost:5173` to the Redirect URLs allow list.
5. For production, add your real HTTPS domain to the Site URL / redirect allow list and use the deployed URL in the app.

The frontend calls `supabase.auth.signInWithOAuth({ provider: 'google', options: { redirectTo: window.location.origin } })`. Supabase handles the OAuth redirect and restores the session when the user returns.

## 6. User journey

1. Landing page → Sign up / Log in.
2. Email/password or Google sign-in through Supabase Auth.
3. First-time users are redirected to required worker-profile setup.
4. User chooses Gig worker, Traffic police or Construction worker and selects their normal workload.
5. The profile is saved in `worker_profiles` under the authenticated user's UUID.
6. Returning users with a saved profile go directly to the dashboard.

## 7. Dashboard profile changes

The dashboard's work-profile and workload settings update the signed-in user's own `worker_profiles` row. Supabase RLS is the access-control boundary; client-side checks are not treated as security.
