# CyberSentinel

**Phase 10** - [Start here](HANDOVER.md). V2 and V4 scored 31/32 and 32/32 on paired-v2. Local dashboard import verified. See the handoff for the next independent evaluation.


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
