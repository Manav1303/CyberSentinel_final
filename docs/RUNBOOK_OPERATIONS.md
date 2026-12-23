# CyberSentinel — Operations Runbook (Phase 8)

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
Backup:
```powershell
docker exec cybersentinel-postgres pg_dump -U cybersentinel -Fc cybersentinel > backup_$(Get-Date -Format yyyyMMdd_HHmm).dump
```
Restore into a clean database:
```powershell
docker exec -i cybersentinel-postgres pg_restore -U cybersentinel -d cybersentinel --clean --if-exists < backup.dump
```

## 3. Evidence & Report Retention
- Raw scanner evidence (`backend/.evidence/`) and generated PDF reports (`backend/.reports/`) are gitignored and SHA-256 hashed in PostgreSQL.
- In production, mount object storage (S3-compatible) with encryption at rest, bucket lifecycle retention rules, and least-privilege IAM roles.

## 4. Deployment & Rollback
1. Verify CI passes on `main` (`.github/workflows/ci.yml`).
2. Take a PostgreSQL backup before running `alembic upgrade head`.
3. Build and deploy hardened containers (`backend/Dockerfile`, `frontend/Dockerfile`).
4. Verify `/api/v1/health` returns `200 OK` (`database: "connected"`) and `/metrics` responds.
5. **Rollback:** Deploy the previous container tag; if a schema change must be reverted, run `alembic downgrade -1` only after confirming compatibility or restoring the pre-deploy backup.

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
