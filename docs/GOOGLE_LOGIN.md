# Google sign-in

The local Web client allows http://127.0.0.1:5173 and http://localhost:5173. Use the Google Identity Services button with a popup. No redirect endpoint or client secret is needed. Set OIDC_CLIENT_ID and OIDC_AUDIENCE to the same public client ID and OIDC_ISSUER_URL to https://accounts.google.com in the ignored .env.

1. With development access enabled and ACCESS_ACCOUNTS empty, rebuild with `docker compose up -d --build backend frontend`. Select Verify Google account in the dashboard and sign in with Google. This verifies your identity only. It does not grant any role.
2. Copy the verified numeric subject into the ignored .env when ready to require login. Example format using a placeholder that must be replaced.
   ```
   ACCESS_ACCOUNTS='[{"name":"Owner","role":"admin","google_sub":"REPLACE_WITH_VERIFIED_NUMERIC_SUBJECT"}]'
   LOCAL_DOCKER_DASHBOARD=false
   ```
3. Run `docker compose up -d --force-recreate backend` and reload. Confirm that signed-out requests fail, your approved account works and unlisted identities are denied. Only enroll identities you have independently verified. Existing digest accounts remain supported as separate entries. Keep service monitoring access separate and verify metrics after enabling authentication.
4. For any other host register its exact HTTPS origin with Google and configure CORS_ORIGINS. Keep the app in testing until shared access and monitoring are verified. Reloading clears the in-memory ID token. No refresh token is requested.

After verification, expand Owner setup and select the generated ACCESS_ACCOUNTS line. Replace the empty entry in the private .env file only after confirming the intended owner. This preview never edits permissions. Use Clear verified identity to remove the displayed value. Do not share the generated line or commit it.
The account bar identifies local development, token or Google access. Reviewers may read findings, update review status and download reports. The API enforces these permissions independently. Sign out clears the current dashboard tab and does not sign you out of Google.
