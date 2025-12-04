# zAPI — Zapier Triggers API (High-Level PRD)

## 1. Executive Summary
zAPI is Zapier’s unified, public-facing event ingestion API. It enables any external application to send real-time events into Zapier using a simple REST interface. Events are securely ingested, stored, delivered, and acknowledged, powering modern agentic and event-driven workflows.  
zAPI consolidates fragmented trigger mechanisms into a single, durable gateway for all inbound automation signals.

## 2. Problem Statement
Zapier's existing trigger system is distributed across individual integrations, making it difficult to support broad, real-time automation. zAPI solves this by providing a centralized event gateway—standardized, reliable, scalable—allowing any service to trigger workflows programmatically.

## 3. Goals & Success Criteria
- Provide a fully functional prototype of zAPI that ingests and delivers events.
- Achieve 99.9% successful ingestion reliability.
- Maintain <100ms ingestion latency under normal load.
- Ensure durable event persistence and correct delivery semantics.
- Require secure API-key authentication for all endpoints.
- Provide example clients and clean developer documentation.

## 4. Target Users & Personas
- **Developers:** Integrate their apps by sending events to zAPI.
- **Automation Specialists:** Build workflows triggered by real-time events.
- **Analysts:** Need fresh, real-time event data for downstream insights.

## 5. User Stories
- As a developer, I can send events into zAPI via POST.
- As a developer, I can fetch pending events from my zAPI inbox.
- As a developer, I can acknowledge delivered events.
- As a Zapier stakeholder, I can trust that events are stored reliably.

## 6. Functional Requirements

### P0 — Must Have

#### Event Ingestion (`POST /events`)
- Accept JSON payloads.
- Validate required fields:
  - `event_type` (string, required) — type/category of the event
  - `payload` (object, required) — JSONB event data
- Generate unique event IDs and timestamps.
- Store incoming events with `status=pending`.
- Associate event with the API key used.
- Return structured acknowledgment.

#### Event Persistence & Delivery
- Store events in Postgres using durable storage.
- Provide `/inbox` endpoint to retrieve undelivered events.
- Support pagination and deterministic ordering.
- Ensure concurrency-safe retrieval behavior.

#### Event Acknowledgment
- Endpoint: `POST /events/{id}/ack`
- Change status to `acknowledged`.
- Operation must be idempotent.

#### Authentication
- All zAPI endpoints require a valid API key.
- Authorization header: `Bearer <key>`.
- API keys stored hashed in the database.

### P1 — Should Have
- Clear error responses.
- Strict input validation.
- Retry-friendly behavior (pending until acked).

### P2 — Nice To Have
- Minimal developer documentation.
- Example client scripts for Node/Python.
- Optional OpenAPI or Swagger spec.

## 7. Non-Functional Requirements
- <100ms ingestion latency target.
- HTTPS enforced for all external traffic.
- Robust authentication + secure secret storage.
- Horizontal scalability for zAPI ingestion layer.
- GDPR/CCPA-friendly handling of event payloads.

## 8. Technical Requirements

### Backend
- Python + FastAPI or Flask.
- REST-based zAPI implementation.

### Storage
- Postgres (preferably AWS RDS).
- JSONB column for payload storage.

### Infrastructure
- AWS EC2 or ECS for running zAPI services.
- Optional S3 for large payload storage.
- Environment variables for all secrets.

### Data Schemas
- Event schema (type, payload, metadata).
- API Key schema.
- Database migrations.

## 9. UX / Developer Experience
- Clean, predictable endpoint design.
- JSON error responses with helpful messages.
- Example usage in documentation.
- Consistent naming aligning with zAPI branding.

## 10. Dependencies & Assumptions
- AWS infrastructure available during deployment.
- Developer familiarity with REST and JSON formats.
- No GUI dashboard required in MVP.

## 11. Out of Scope
- Streaming/websocket ingestion.
- Full UI dashboard for event monitoring.
- Dead-letter queues or advanced retry systems.
- Long-term data retention & archival systems.

## 12. Success Criteria (Final Checklist)
- zAPI ingests and stores events successfully.
- `/inbox` returns the correct pending events.
- Ack endpoint correctly updates statuses.
- All endpoints require authentication.
- Docker-based local dev environment works flawlessly.
- Deployment to AWS completes successfully.

## 13. Final Deliverables
- Complete zAPI source code.
- Dockerfile + docker-compose configuration.
- Postgres schema + migrations.
- Node/Python example clients.
- API documentation.
- Deployment and environment setup guide.

## 14. Optional Improvement Features (Not Required)
- Event replay API.
- API rate limiting.
- Dead-letter queues.
- Adjustable event retention policies.
- Scoped API keys (ingest-only vs consume-only).
- zAPI monitoring dashboard UI.
- Webhook fanout support.
- Idempotency keys.
- Bulk ingestion endpoint.
- Metrics endpoint for ops teams.
