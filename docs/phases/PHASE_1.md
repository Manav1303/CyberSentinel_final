# Phase 1 — Foundation & Environment Setup

**Objective:** reliable local development foundation.

Tasks:
1. Initialize Git monorepo and README.
2. Create FastAPI backend with configuration, health endpoint and tests.
3. Create React + TypeScript frontend with basic shell and API health check.
4. Add PostgreSQL, SQLAlchemy and Alembic.
5. Add Docker Compose for PostgreSQL and Redis (Redis may remain unused until Phase 6).
6. Add `.env.example`, `.gitignore`, formatting/linting and structured logging.
7. Add CI smoke checks if simple; full CI is Phase 8.
8. Document clean setup and verification commands.

Deliverable: frontend, backend and database run locally and communicate.

Exit: clean setup works, migration applies, health checks pass, no secrets are committed.
