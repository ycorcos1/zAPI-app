# zAPI — Full Task List (with Prerequisites)

Each item is a dedicated Pull Request (PR), executed strictly in order.

---

# PR #0 — Project Initialization & Environment Verification

## Prerequisites
- None (starter PR)

## Tasks
- Initialize project repository.
- Create base folder structure: `app/`, `docs/`, `docker/`, `tests/`, `migrations/`, `scripts/`.
- Create `requirements.txt` with pinned dependencies (FastAPI, SQLAlchemy, uvicorn, psycopg2-binary, alembic, pytest, python-dotenv).
- Implement minimal FastAPI app with `/health` endpoint (unauthenticated).
- Add Dockerfile + docker-compose with API + Postgres.
- Add `.env.example` with placeholder variables.
- Add Makefile with commands:
  - `make dev` — Run `docker-compose up` with hot reload for local development
  - `make build` — Run `docker-compose build` to build images
  - `make test` — Run pytest test suite
- Set up pytest configuration with test fixtures and transaction rollback strategy.
- Run container stack and confirm API boots.
- Confirm API can connect to Postgres.

## Acceptance Criteria
- `docker-compose up` runs without errors.
- `/health` endpoint returns successful response.
- DB connection works.

---

# PR #1 — Database Models & Migrations Setup

## Prerequisites
- PR #0 complete
- Docker environment functioning

## Tasks
- Create SQLAlchemy models for `Event` and `ApiKey`.
- Implement fields: UUIDs, JSONB, timestamps, status.
- Add DB session engine configuration.
- Set up Alembic migrations.
- Create initial migration.
- Run migrations locally.

## Acceptance Criteria
- DB tables created successfully.
- Migrations run cleanly.
- Schema matches architecture document.

---

# PR #2 — API Key Authentication Layer

## Prerequisites
- PR #1 complete
- zAPI app running locally

## Tasks
- Implement hashing utility for API keys.
- Create middleware to:
  - Check `Authorization: Bearer <key>`
  - Hash and verify key
  - Inject `api_key_id` into request context
- Add script for generating API keys:
  - Location: `scripts/generate_api_key.py`
  - Outputs raw API key to stdout (user must save it securely)
  - Stores hashed key in database with optional label
- Add tests for valid/invalid/missing keys.

## Acceptance Criteria
- Protected routes require authentication.
- Raw keys never stored.
- Valid/invalid key behavior tested.

---

# PR #3 — Event Ingestion Endpoint (`POST /events`)

## Prerequisites
- PR #2 complete
- DB schema operational

## Tasks
- Implement Pydantic schema for ingestion.
- Validate request body.
- Insert event with `status="pending"`.
- Return structured response.
- Add error handling.
- Add unit tests.

## Acceptance Criteria
- `/events` inserts events properly.
- Proper errors for invalid payloads.
- Tests pass.

---

# PR #4 — Inbox Retrieval (`GET /inbox`)

## Prerequisites
- PR #3 complete
- Auth layer functional

## Tasks
- Return pending events for authenticated API key.
- Add cursor-based pagination:
  - Query params: `limit` (default=50, max=100), `cursor` (opaque string encoding `created_at` + `id`)
  - Response includes `next_cursor` if more results exist
- Order by `created_at ASC`.
- Prevent cross-key data leakage.
- Add tests for filtering, pagination, empty inbox.

## Acceptance Criteria
- `/inbox` returns correct results.
- Pagination works.
- All tests pass.

---

# PR #5 — Event Acknowledgment (`POST /events/{id}/ack`)

## Prerequisites
- PR #4 complete
- Ingestion functional

## Tasks
- Implement event ID lookup + ownership check.
  - Return 404 for events not found OR not owned by the requesting API key (security through obscurity).
- Update status to `acknowledged`.
- Implement idempotent behavior.
- Add related tests.

## Acceptance Criteria
- Events update correctly.
- Multiple acks allowed without error.
- Cross-key access returns 404 (not 403) to avoid leaking event existence.

---

# PR #6 — Logging, Error Standardization & Observability

## Prerequisites
- PRs #0–5 complete

## Tasks
- Add structured request logging.
- Add error logging middleware.
- Standardize error JSON format.
- Add basic ingestion/ack counters.

## Acceptance Criteria
- Logs show method, path, status, latency.
- Errors follow consistent response schema.
- No sensitive data in logs.

---

# PR #7 — API Reference Documentation

## Prerequisites
- All endpoints implemented
- Error handling finalized

## Tasks
- Create `docs/api_reference.md`.
- Document:
  - Auth
  - `/events`
  - `/inbox`
  - `/events/{id}/ack`
  - Error formats
- Add curl examples + example client code.

## Acceptance Criteria
- External developers can integrate zAPI using documentation alone.
- Example requests tested successfully.

---

# PR #8 — Deployment Files & Production Setup

## Prerequisites
- zAPI works end-to-end locally
- Dockerfile functional

## Tasks
- Finalize production Dockerfile.
- Add ECS task definition (or Render/Fly.io setup).
- Provide env var & secrets layout.
- Create `docs/deployment_guide.md`.
- Configure load balancer health checks.

## Acceptance Criteria
- zAPI deploys following documented steps.
- `/health` works in production.
- Secrets load correctly.

---

# PR #9 — Final README

## Prerequisites
- All features built & tested
- Documentation folder complete

## Tasks
- Create project README.
- Include:
  - Project name (zAPI)
  - Brief description
  - Quickstart guide
  - Dev environment setup
  - Link to docs

## Acceptance Criteria
- README exists and is clean.
- Does not require deep detail (you will specify content later).
