# CyberSentinel

**Current priority** - [Verify live API connectivity and dashboard operation](HANDOVER.md). [Original product audit](docs/PRODUCT_AUDIT.md)

### Review access

Single-user development without accounts requires a loopback client. Keep this mode isolated from proxies. For a single-user Docker Desktop dashboard, set LOCAL_DOCKER_DASHBOARD=true and ACCESS_ACCOUNTS=[] in the private .env only. Keep port 8000 bound to 127.0.0.1. Local users and trusted bridge clients may have owner access. Disable this setting on shared machines. For shared use, configure ACCESS_ACCOUNTS on the backend as a JSON array of objects with name, role and digest. Each digest is the lowercase SHA-256 hex of a unique high-entropy bearer token. Keep tokens private. Use HTTPS for remote connections. Set APP_ENV to production outside development. Missing accounts then block application data.

The reviewer role can read dashboard records and reports and update finding status with a reason. The admin role has full API access including raw evidence. Roles span all targets. This is not tenant isolation or OIDC. The dashboard offers token entry when disconnected and keeps the token in memory until reload. Clear session before switching accounts.


AI-powered website security intelligence, authorized vulnerability assessment, remediation, and responsible-disclosure platform.

## Important Project Boundary

Website discovery is passive intelligence and does **not** grant permission to scan. Active security testing is permitted only against:
- intentionally vulnerable applications and infrastructure that the project owner controls (Lab Mode); or
- external assets with documented, current, explicit authorization and a validated scope (Authorized Assessment Mode).

No agent, LLM, scheduler, or scanner may bypass the authorization gateway. Public security contacts or disclosure policies are not permission to test.

---

## Local Development Setup (Phase 1)

### Prerequisites
- Python 3.11+
- Node.js 20+ & npm
- Docker Desktop (for PostgreSQL 16 and Redis 7)

### 1. Environment Configuration
```powershell
Copy-Item .env.example .env
```
Review `.env` if you need custom local ports or credentials. Never commit `.env`.

### 2. Start Infrastructure (PostgreSQL & Redis)
```powershell
docker compose up -d
docker compose ps
```

### 3. Backend Setup & Migrations
```powershell
python -m venv backend\.venv
backend\.venv\Scripts\pip.exe install -r backend\requirements.txt

# Apply Alembic migrations
Set-Location backend
.\.venv\Scripts\alembic.exe upgrade head

# Run backend API (http://localhost:8000)
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

### 4. Frontend Setup
```powershell
Set-Location frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser to verify live connectivity to `GET /api/v1/health`.

### 5. Verification Commands
```powershell
# Backend tests & lint
Set-Location backend
.\.venv\Scripts\pytest.exe
.\.venv\Scripts\ruff.exe check .

# Frontend typecheck & production build
Set-Location frontend
npm run typecheck
npm run build
```

---

## Documentation
- [AGENTS.md](AGENTS.md) — engineering rules and mandatory cybersecurity guardrails.
- [CURRENT_STATUS.md](CURRENT_STATUS.md) — current phase status and next task.
- [HANDOVER.md](HANDOVER.md) — latest handover notes.
- [OPEN_QUESTIONS.md](OPEN_QUESTIONS.md) — unresolved architectural/operational decisions.
- `docs/` — `PROJECT_MASTER.md`, `ROADMAP_0-8.md`, `ARCHITECTURE.md`, `SECURITY_GUARDRAILS.md`, `TECH_STACK.md`, `DATA_MODEL.md`, `THREAT_MODEL.md`, `ACCEPTANCE_CRITERIA.md`, `PHASE_1_BACKLOG.md`, and `docs/phases/PHASE_0.md`–`PHASE_8.md`.
