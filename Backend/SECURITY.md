# Security and secret handling

## Exposed credentials

The source archive supplied for review contained a local `Map/.env` file with a non-placeholder Groq credential. The release archive intentionally excludes that file. Treat the credential as exposed:

1. Revoke/delete the old key at the provider.
2. Create a replacement key.
3. Store the new key only in local `Map/.env` or the deployment platform's secret manager.
4. Never put secrets in React Native/web environment variables that are bundled into the client.
5. Check Git history and any previously shared archives. Removing a key from the latest source does not revoke it from old copies.

## Required deployment secrets

- `GROQ_API_KEY`: optional; only used for AI search planning.
- `HEATGUARD_PLAN_SIGNING_SECRET`: recommended; generate a unique random string of at least 32 characters. It signs the plan returned to the frontend so the backend can detect changes before OSM search.

## Safe defaults

- Do not set CORS to `*`. Configure exact frontend origins in `HEATGUARD_CORS_ORIGINS`.
- Keep provider credentials server-side.
- Keep `.env` files out of source control and release archives.
- Do not interpret OSM place tags as verified safety or availability claims.
- Do not use the current prototype risk bands as official occupational exposure categories.
