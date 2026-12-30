# CyberSentinel — Operations Runbook (Phase 8)

## Verify the GitHub release candidate

From the repository root, take the numeric run ID from the GitHub Actions run
URL for the push to main. Use a clean release checkout. In PowerShell, replace
the example run ID when verifying a newer revision.

```powershell
$revision = git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw "Cannot read the local commit" }
$changes = git status --porcelain
if ($LASTEXITCODE -ne 0 -or $changes) { throw "Use a clean release checkout" }
$runId = 52558275160
python monitoring/check_release_ci.py $revision $runId
if ($LASTEXITCODE -ne 0) { throw "Release CI is unverified" }
```

The checker reads public GitHub metadata without a token. It checks the workflow,
branch, commit, latest run attempt and required job steps, then compares the
revision with published main. If GitHub reports a partial rerun without all jobs,
verify a full run before release. An unavailable API or a rate limit leaves CI
unverified. The script never starts a workflow or changes the repository.
For an older checkout without the checker, run the script from a newer checkout
and explicitly pass the intended full SHA. The revision must still be published
at the tip of main.

## Confirm the running revision

CI labels the final backend and frontend images with the commit it checked out.
For a manual build, use a clean checkout of the intended release and set
`$env:RELEASE_REVISION = git rev-parse HEAD` in PowerShell before the approved
Compose build. The default value is `unknown`. Use this read-only check afterward.

```powershell
$expected = git rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or (git status --porcelain)) { throw "Use a clean release checkout" }
foreach ($service in 'backend', 'frontend') {
    $container = docker compose ps -q $service
    if ($LASTEXITCODE -ne 0 -or @($container).Count -ne 1) { throw "Check $service status" }
    $labels = docker inspect --format '{{json .Config.Labels}}' $container | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0 -or $labels.'org.opencontainers.image.revision' -ne $expected) {
        throw "Unexpected or missing revision for $service"
    }
    Write-Output "$service matches $expected"
}
```

The label records the build input. Verify CI and image provenance separately.
This check does not restart containers or prove that sign-in and persistence work.

## Validate an offline recovery

Use separate directories for reports and evidence. Neither may contain the other or be a symbolic link. Keep the original version 1 JSON manifest under separate protection. The verifier reads at most 4097 bytes and rejects a manifest over 4096 bytes, duplicate or extra fields, invalid counts and malformed fingerprints. A malformed manifest exits with code 2 before inventory queries. A valid manifest with different records exits with code 1.

Run `python -m pytest -q tests/test_restore_inventory.py` from backend for a disposable exercise using synthetic SQLite data. It copies 101 reports and 101 evidence files into a new tree, moves the original aside, checks the copy, changes the final evidence file without changing its length and verifies recovery after repair. A hosted PostgreSQL restore still needs an independent rehearsal.

## Local stability check

With the development UI, API and monitoring profile running, use this from the repository root on Windows.

```powershell
backend\.venv\Scripts\python.exe monitoring/check_stability.py --rounds 3
```

Each round checks the UI shell on port 5173, database health through the API on 8000,
Grafana on 3001 and Prometheus on 9090. It waits 30 seconds between rounds.
Use 60 rounds for roughly half an hour. A missed check causes a nonzero exit even
if later rounds recover. Timings cover successful probes only. Monitoring latency
includes the entire Grafana and Prometheus sequence.

Check the clock and rule schedule if an evaluation is over 135 seconds old or
more than 15 seconds ahead. The threshold assumes the current 60-second rule interval.
This local check does not exercise sign-in, hosted infrastructure or user workflows.

## 1. Database Migrations
Apply migrations before starting a new API version:
```powershell
Set-Location backend
.\.venv\Scripts\alembic.exe upgrade head
```
To inspect current revision:
```powershell
.\.venv\Scripts\alembic.exe current
```

## 2. Backup & Restore (PostgreSQL)
Run this example from the repository root against a local Compose database. Use a private backup directory outside the repository. Pause writes and capture both file volumes at the same point as the database. The database dump alone excludes PDFs and evidence. Keep the original database intact during the rehearsal.

```powershell
$stamp = Get-Date -Format yyyyMMdd_HHmmss
$archive = Join-Path $HOME "cybersentinel-$stamp.dump"
$isolated = "cs_restore_$stamp"
if (Test-Path -LiteralPath $archive) { throw "Archive already exists" }
docker compose exec -T postgres sh -ec 'umask 077 && pg_dump -U "$POSTGRES_USER" -Fc -f "$1" "$POSTGRES_DB"' sh "/tmp/$stamp.dump"
if ($LASTEXITCODE) { throw "Dump failed" }
docker compose cp "postgres:/tmp/$stamp.dump" $archive
if ($LASTEXITCODE) { throw "Archive copy failed" }
docker compose cp $archive "postgres:/tmp/verify-$stamp.dump"
if ($LASTEXITCODE) { throw "Archive readback failed" }
docker compose exec -T postgres sh -ec 'createdb -U "$POSTGRES_USER" "$1" && pg_restore --exit-on-error -U "$POSTGRES_USER" -d "$1" "$2"' sh $isolated "/tmp/verify-$stamp.dump"
if ($LASTEXITCODE) { throw "Restore failed. Do not switch traffic." }
```

Use the isolated database name printed by `$isolated` for verification. Keep the durable archive in protected storage. After acceptance, remove the two temporary copies from the container under the retention policy. This procedure uses binary file copies and avoids PowerShell stream conversion.

## 3. Evidence & Report Retention
- Raw scanner evidence (`backend/.evidence/`) and generated PDF reports (`backend/.reports/`) are gitignored and SHA-256 hashed in PostgreSQL.
- In production, mount object storage (S3-compatible) with encryption at rest, bucket lifecycle retention rules, and least-privilege IAM roles.

## 4. Deployment & Rollback
1. Verify CI passes on `main` (`.github/workflows/ci.yml`).
2. Pause writes and capture PostgreSQL, reports and evidence at the same point before migration. Record both image digests and the current Alembic revision. Validate the backup in isolation.
3. Build and deploy hardened containers (`backend/Dockerfile`, `frontend/Dockerfile`).
4. Verify `/api/v1/health` returns `200 OK` (`database: "connected"`) and `/metrics` responds.
5. **Application rollback.** Pause writes. Compare the installed schema with the previous image's migration history before starting it. The API runs migrations at startup. For the switch from `61d7dd5` to `bc88116` the migration files are identical. Keep the schema in place and restore the previous verified image pair. Check both image revisions, health, sign-in, roles and a report download before reopening traffic.
6. **Data recovery.** If the earlier release needs an incompatible schema, restore the matching database and both file volumes into an isolated environment. Verify the inventory against the saved manifest and reconcile any writes since backup before switching traffic. Preserve the current deployment for recovery.

**Do not downgrade migration 0006 to roll back an application build.** Its downgrade drops reports, disclosures, posture snapshots and domain observations. Reapplying it creates empty tables. To reproduce the report recovery check safely, run `python -m pytest -q tests/test_rollback_recovery.py` from backend. It uses only a temporary SQLite database and synthetic files.

## 5. Incident Response
- **Suspected unauthorized scan:** Immediately revoke the authorization via `POST /api/v1/authorizations/{id}/revoke` and cancel queued jobs via `POST /api/v1/scans/{id}/cancel`.
- **Suspected credential exposure:** Rotate compromised keys immediately, update the secret manager, and review `audit_logs` for anomalous access.
- **Unwanted disclosure draft:** Do not approve/send; audit `disclosures` table (`status` must remain `draft`).

## Phase 8 local deployment verification

Run from the repository root. Rebuild the frontend after any public API URL change. The browser port remains 5173 and Nginx listens on 8080 inside the container.

```powershell
docker compose up -d --build --wait frontend
docker compose exec frontend id -u
docker compose exec backend id -u
docker compose exec frontend nginx -t
docker compose --profile monitoring up -d --wait prometheus grafana
```

Both UIDs should be nonzero. Open http://localhost:5173/ and wait for API & DB Online. Check http://localhost:9090/targets for the cybersentinel-api job. In http://localhost:3001/ open CyberSentinel - Overview & Security Metrics. After two scrape intervals compare the six panels with http://localhost:8000/metrics. The dashboard and data source are provisioned from read-only files under monitoring/.

## Shared configuration check

For both Render blueprints, set `VITE_API_BASE_URL` to the API's exact HTTPS
origin, such as `https://api.example.org`. Do not include a trailing slash,
path, query or credentials. The frontend image checks this build argument
with `REQUIRE_HOSTED_API=true`. Rebuild the frontend after changing it.
The API's `CORS_ORIGINS` must instead include the **dashboard** origin.

Inside the API service with the deployment environment injected, run
`python verify_release.py --google --persistent --dashboard-origin https://dashboard.example.org`
before directing traffic to it. Replace the example with the dashboard origin
shown by the hosting provider. The comparison is exact, including an explicit
nondefault port. Use the same dashboard origin in the Google sign-in settings.
Omit `--persistent` for disposable staging and omit `--google` for a token-only installation.
The command ignores local dotenv files, prints no account data, and makes no network calls.
It checks the shared access configuration, dashboard origin, maintenance switch, database
and cache URL formats. The optional flags require a configured Google administrator and
separate absolute storage paths. A passing result cannot confirm a real identity, remote
connectivity or a mounted disk. Verify these independently before opening access.

## File persistence check

For an isolated staging replacement, set REPORTS_DIR and EVIDENCE_DIR to distinct absolute mount paths. Run `python verify_storage.py --prepare` inside the API service as its normal user. Save the printed UUID outside the container. Replace the staging instance with the same volume configuration, then run `python verify_storage.py --confirm RUN_ID` using that UUID. This verifies both small synthetic files before removing them. A missing or changed file fails the check. Do not repeat preparation to mask a failure. Running both commands without replacing the instance only checks reads and writes. The CI workflow performs a replacement on disposable Compose volumes.

Set KILL_SWITCH_ACTIVE=true in the deployment environment during maintenance. Compose passes this setting and the JSON array CORS_ORIGINS to the API. Updating environment variables requires recreating the service. Confirm the effective settings before staging use.

## Staging and recovery acceptance

The root Render blueprint is for disposable tests. Use cloud/render-persistent.yaml only after approving the paid API and disk. Both definitions restrict inbound database and cache connections to the private network. Before deploying, check Render's plan and retention settings, set the explicit HTTPS dashboard origin and API base URL, and use private environment settings for access accounts and provider configuration. Keep local development access disabled in staging. Verify service-user write access to both storage paths with synthetic files, restart the service and verify the original PDF download. A disk on the service is not an independent backup.

For a recovery drill, pause writes, record report and evidence counts independently, and capture the database and both directories at one consistent point. Retain a protected backup off the service. Restore to an isolated database and new paths. Run the following commands in separate processes from backend or from the built API image. Explicitly set DATABASE_URL to the appropriate read-only database in each process. Substitute the recorded counts and actual paths. Keep the source manifest separately in protected storage. It contains counts and a fingerprint only.

```sh
# Source while writes are paused
python verify_restore.py --reports /source/reports --evidence /source/evidence --expected-reports 1 --expected-evidence 1 --record-manifest /private/source.restore-manifest.json

# After restoring the database and both file volumes in isolation
python verify_restore.py --reports /restore/reports --evidence /restore/evidence --expected-reports 1 --expected-evidence 1 --check-manifest /private/source.restore-manifest.json
```

A zero exit requires matching row counts, at least one record, valid file references and matching SHA-256 hashes. Evidence sizes are also checked. Investigate any mismatch before switching traffic. Verify authenticated downloads and role separation separately. The checker does not create backups.

Add `--exact-files` to both commands for dedicated directories where each entry
should belong to the inventory. This also rejects extra files, hidden markers and
subdirectories. The verifier counts unexpected entries without reading their contents,
printing names or removing anything. It tracks one name per distinct reference in
memory. Stop writes first and keep the manifest outside both directories.
Without this flag, unrelated entries are ignored. The number of invalid items in
exact mode includes unexpected entries and can exceed the number of database rows.

The optional manifest comparison also checks record IDs, report target IDs, evidence job IDs, storage references, digests and evidence sizes. This detects a different internally consistent snapshot with the same counts. It covers only these inventory fields. It does not authenticate the manifest or validate other database tables. Never regenerate the source manifest from the restored copy.
