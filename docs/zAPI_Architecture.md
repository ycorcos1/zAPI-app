# zAPI — Architecture Document

## 1. Purpose of This Document
This document describes the **system architecture** for **zAPI (Zapier Triggers API)**, a unified event ingestion service for Zapier. It clarifies how to implement the system defined in the PRD without expanding scope.

## 2. High-Level System Overview
zAPI is a stateless REST API that:
1. Accepts JSON events from external clients.
2. Authenticates requests via API keys.
3. Stores events durably in Postgres.
4. Exposes an inbox of pending events.
5. Supports acknowledgement for delivered events.

Components:
- API Service (FastAPI)
- Postgres (RDS)
- Auth Layer
- Infrastructure (Docker, AWS ECS/EC2, RDS, ALB)
- Developer Tooling (Docker Compose)

## 3. Component Architecture

### 3.1 API Service (FastAPI)
Responsibilities:
- Expose REST endpoints
- Validate payloads
- Authenticate API keys
- Interact with database
- Return structured JSON responses

Tech:
- Python 3.x
- FastAPI
- SQLAlchemy
- Uvicorn / Gunicorn

### 3.2 Database (Postgres on AWS RDS)
Responsibilities:
- Store all event records
- Store API key records

### 3.3 Authentication Layer
Responsibilities:
- Validate `Authorization: Bearer <api_key>`
- Lookup hashed API key in DB
- Return 401 if invalid

### 3.4 Logging & Observability
- Log requests, status codes, timing
- Log errors and validation failures
- Basic metrics hooks
- **Format:** JSON structured logging (CloudWatch compatible)

### 3.5 Infrastructure Layer
- Docker image
- ECS / EC2 compute
- RDS for Postgres
- ALB for HTTPS entrypoint
- Secrets in Parameter Store

## 4. Data Model

### 4.1 Events Table
Columns:
- id (UUID PK)
- api_key_id (UUID FK)
- event_type (TEXT)
- payload (JSONB)
- status (pending | acknowledged)
- created_at (timestamp)
- updated_at (timestamp) — managed via Postgres trigger

### 4.2 API Keys Table
Columns:
- id (UUID PK)
- key_hash (TEXT)
- label (TEXT)
- created_at (timestamp)
- active (boolean)

## 5. API Design & Request Flows

### 5.1 POST /events
Flow:
1. Auth check
2. Validate body
3. Insert into DB as pending
4. Return event ID + timestamp

### 5.2 GET /inbox
Flow:
1. Auth check
2. Retrieve pending events
3. Return with pagination

### 5.3 POST /events/{id}/ack
Flow:
1. Auth check
2. Lookup event
3. Set status to acknowledged (idempotent)
4. Return JSON response

### 5.4 GET /health
Returns service + DB health state.

**Note:** This endpoint is unauthenticated to support ALB health checks.

## 6. Request Lifecycle
Client → ALB → ECS → Auth Middleware → Route → DB → Response → Logs to CloudWatch.

## 7. Security Model
- HTTPS enforced
- All endpoints require API key
- Keys stored as hashes
- Secrets in AWS SSM/Secrets Manager
- Event access restricted to owning API key

## 8. Error Handling & Validation
Standard error structure:
```
{
  "error": {
    "code": "INVALID_PAYLOAD",
    "message": "Field 'payload' is required"
  }
}
```

### Error Code to HTTP Status Mapping
| Error Code | HTTP Status |
|------------|-------------|
| UNAUTHORIZED | 401 |
| INVALID_PAYLOAD | 400 |
| NOT_FOUND | 404 |
| INTERNAL_ERROR | 500 |

**Note:** Cross-key access attempts return 404 (NOT_FOUND) to avoid leaking event existence.

## 9. Observability & Monitoring
- Request logs
- Error logs
- Event ingestion metrics
- ECS/ALB health checks

## 10. Deployment Topology

### Production
- Clients → ALB → ECS → FastAPI Containers → RDS
- Logs → CloudWatch
- Secrets → Parameter Store

### Local Dev
- Docker Compose: API + Postgres

## 11. Codebase Structure
```
zAPI-app/
  app/
    main.py
    routes/
    models/
    schemas/
    services/
    middleware/
  migrations/
  tests/
  scripts/
  docker/
  docs/
  Makefile
  requirements.txt
```

## 12. Non-Functional Considerations
- Horizontal scalability
- <100ms ingestion latency
- Automated container restarts
- Durable storage in RDS

## 13. Future Extensions (Not Required)
- Dead-letter queues
- Webhook fanout worker
- Replay endpoint
- UI dashboard
- Metrics endpoint
