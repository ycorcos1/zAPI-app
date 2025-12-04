# zAPI — Zapier Triggers API

A unified, public-facing event ingestion API that enables any external application to send real-time events using a simple REST interface. Events are securely ingested, stored, delivered, and acknowledged, powering modern agentic and event-driven workflows.

---

## Table of Contents

1. [Overview](#overview)
2. [Features](#features)
3. [Architecture](#architecture)
4. [Tech Stack](#tech-stack)
5. [Data Model](#data-model)
6. [Prerequisites](#prerequisites)
7. [Quickstart](#quickstart)
8. [API Reference](#api-reference)
9. [Example Clients](#example-clients)
10. [Testing](#testing)
11. [Deployment Guide](#deployment-guide)
12. [Project Structure](#project-structure)
13. [Configuration](#configuration)
14. [Security](#security)
15. [Limitations](#limitations)

---

## Overview

zAPI consolidates fragmented trigger mechanisms into a single, durable gateway for all inbound automation signals. It provides a centralized event gateway—standardized, reliable, and scalable—allowing any service to trigger workflows programmatically.

### Why zAPI?

- **Unified Interface**: Single REST API for all event ingestion
- **Durable Storage**: Events persisted in PostgreSQL with JSONB payloads
- **Secure by Default**: API key authentication with hashed storage
- **Developer Friendly**: Clean endpoints, structured errors, example clients

---

## Features

- **Event Ingestion** (`POST /events`) — Accept JSON payloads with event type and arbitrary payload
- **Inbox Retrieval** (`GET /inbox`) — Fetch pending events with cursor-based pagination
- **Event Acknowledgment** (`POST /events/{id}/ack`) — Mark events as processed (idempotent)
- **Health Checks** (`GET /health`) — Liveness probe for load balancers
- **API Key Authentication** — Bearer token auth with SHA-256 hashed keys
- **Structured Logging** — JSON logs with request ID, method, path, status, latency
- **Production Ready** — Multi-stage Docker build, Gunicorn workers, non-root user

---

## Architecture

```
┌─────────────┐     ┌─────────────────────────────────────────┐     ┌──────────────┐
│   Client    │────▶│              zAPI Service               │────▶│  PostgreSQL  │
│  (curl/SDK) │     │  ┌─────────┐  ┌────────┐  ┌─────────┐  │     │    (RDS)     │
└─────────────┘     │  │  Auth   │─▶│ Routes │─▶│   DB    │  │     └──────────────┘
                    │  │Middleware│  │        │  │ Session │  │
                    │  └─────────┘  └────────┘  └─────────┘  │
                    └─────────────────────────────────────────┘
                                      │
                                      ▼
                              ┌──────────────┐
                              │  CloudWatch  │
                              │    Logs      │
                              └──────────────┘
```

### Request Flow

1. Client sends request with `Authorization: Bearer <api_key>`
2. Auth middleware validates key (hash lookup in DB)
3. Route handler processes request
4. Database operation executes
5. Structured JSON response returned
6. Request logged with timing metrics

---

## Tech Stack

| Component        | Technology                 |
| ---------------- | -------------------------- |
| Framework        | Python 3.11 + FastAPI      |
| Database         | PostgreSQL 15              |
| ORM              | SQLAlchemy 2.0             |
| Migrations       | Alembic                    |
| Server (Dev)     | Uvicorn                    |
| Server (Prod)    | Gunicorn + Uvicorn workers |
| Containerization | Docker + Docker Compose    |
| Infrastructure   | AWS ECS Fargate, RDS, ALB  |

---

## Data Model

### Events Table

| Column       | Type      | Description                          |
| ------------ | --------- | ------------------------------------ |
| `id`         | UUID      | Primary key                          |
| `api_key_id` | UUID      | Foreign key to `api_keys`            |
| `event_type` | TEXT      | Event category (e.g., `user.signup`) |
| `payload`    | JSONB     | Arbitrary event data                 |
| `status`     | TEXT      | `pending` or `acknowledged`          |
| `created_at` | TIMESTAMP | Auto-generated on insert             |
| `updated_at` | TIMESTAMP | Auto-updated via trigger             |

### API Keys Table

| Column       | Type      | Description                |
| ------------ | --------- | -------------------------- |
| `id`         | UUID      | Primary key                |
| `key_hash`   | TEXT      | SHA-256 hash of raw key    |
| `label`      | TEXT      | Optional identifier        |
| `created_at` | TIMESTAMP | Auto-generated             |
| `active`     | BOOLEAN   | Key status (default: true) |

---

## Prerequisites

- **Docker** and **Docker Compose** (for local development)
- **Python 3.11+** (optional, for running scripts outside container)
- **Node.js 18+** (optional, for Node.js example client)
- **AWS CLI** (for production deployment)

---

## Quickstart

Get zAPI running locally in under 5 minutes:

### 1. Clone and Start

```bash
git clone <repository-url>
cd zAPI-app
make dev
```

### 2. Run Migrations

```bash
docker compose exec api alembic upgrade head
```

### 3. Generate an API Key

```bash
docker compose exec api python -m scripts.generate_api_key --label "my-first-key"
# Save the printed key securely!
```

### 4. Test the API

```bash
export ZAPI_KEY="<your-key-here>"

# Health check
curl http://localhost:8000/health

# Ingest an event
curl -X POST http://localhost:8000/events \
  -H "Authorization: Bearer $ZAPI_KEY" \
  -H "Content-Type: application/json" \
  -d '{"event_type": "user.signup", "payload": {"user_id": "123"}}'

# Fetch inbox
curl http://localhost:8000/inbox \
  -H "Authorization: Bearer $ZAPI_KEY"

# Acknowledge event (use ID from previous response)
curl -X POST http://localhost:8000/events/<event-id>/ack \
  -H "Authorization: Bearer $ZAPI_KEY"
```

### 5. Stop

```bash
docker compose down      # Stop containers
docker compose down -v   # Stop and remove data
```

---

## API Reference

<details>
<summary><strong>📖 Click to expand full API Reference</strong></summary>

### Base URLs

| Environment       | Base URL                      | Notes                      |
| ----------------- | ----------------------------- | -------------------------- |
| Local development | `http://localhost:8000`       | Provided by `make dev`     |
| Production        | `https://api.your-domain.com` | Replace with your hostname |

---

### Authentication

All endpoints **except** `GET /health` require an API key via the `Authorization` header:

```http
Authorization: Bearer <raw_api_key>
```

#### Obtaining API Keys

```bash
docker compose exec api python -m scripts.generate_api_key --label "My Integration"
```

The script prints the raw key exactly once—store it securely. zAPI never stores nor shows raw keys again.

#### Authentication Failures

| Scenario                         | Response                                      |
| -------------------------------- | --------------------------------------------- |
| Missing `Authorization` header   | `401 UNAUTHORIZED` — `Missing API key`        |
| Non-Bearer scheme or empty token | `401 UNAUTHORIZED` — `Invalid API key format` |
| Unknown or inactive key          | `401 UNAUTHORIZED` — `Invalid API key`        |

---

### Endpoints

#### GET `/health`

|                   |                                         |
| ----------------- | --------------------------------------- |
| **Auth required** | No                                      |
| **Description**   | Basic liveness probe for load balancers |

**Response (200)**:

```json
{
  "status": "healthy",
  "database": "connected"
}
```

`database` reports `"disconnected"` if the API cannot reach PostgreSQL.

---

#### POST `/events`

|                   |                              |
| ----------------- | ---------------------------- |
| **Auth required** | Yes                          |
| **Description**   | Ingest a new event into zAPI |

**Request Body**:

```json
{
  "event_type": "user.signup",
  "payload": {
    "user_id": "12345",
    "email": "user@example.com"
  }
}
```

- `event_type` _(string, required)_ — logical category for the event
- `payload` _(object, required)_ — arbitrary JSON payload stored as JSONB

**Response (201)**:

```json
{
  "id": "9fe980fa-05d2-4b67-9c33-e702413ac62e",
  "event_type": "user.signup",
  "status": "pending",
  "created_at": "2025-01-15T18:24:01.135231Z"
}
```

**Errors**:

| Condition              | Response              |
| ---------------------- | --------------------- |
| Missing/invalid fields | `400 INVALID_PAYLOAD` |
| Authentication failure | `401 UNAUTHORIZED`    |

---

#### GET `/inbox`

|                   |                                                 |
| ----------------- | ----------------------------------------------- |
| **Auth required** | Yes                                             |
| **Description**   | Retrieve pending events for the calling API key |

**Query Parameters**:

| Name     | Type   | Default | Constraints | Description                              |
| -------- | ------ | ------- | ----------- | ---------------------------------------- |
| `limit`  | int    | 50      | 1–100       | Number of events per page                |
| `cursor` | string | `null`  | —           | Pagination cursor from previous response |

Events are ordered by `created_at ASC` then `id ASC`.

**Response (200)**:

```json
{
  "events": [
    {
      "id": "885401e3-2fe6-415b-a104-a58ddf61d79c",
      "event_type": "order.created",
      "payload": { "order_id": "A-1009" },
      "status": "pending",
      "created_at": "2025-01-15T18:26:09.512431Z"
    }
  ],
  "next_cursor": "eyJjcmVhdGVkX2F0IjogIjIwMjUtMDEtMTVUMTg6MjY6MDkuNTEyNDMxWiIsICJpZCI6ICI4ODU0MDFlMy0yZmU2LTQxNWItYTEwNC1hNThkZGY2MWQ3OWMifQ=="
}
```

- `events` — pending events scoped to the authenticated API key
- `next_cursor` — pass as `cursor` to fetch the next page (null if no more results)

**Errors**:

| Condition               | Response             |
| ----------------------- | -------------------- |
| Invalid cursor encoding | `400 INVALID_CURSOR` |
| Authentication failure  | `401 UNAUTHORIZED`   |

---

#### POST `/events/{id}/ack`

|                   |                                           |
| ----------------- | ----------------------------------------- |
| **Auth required** | Yes                                       |
| **Description**   | Acknowledge a specific event (idempotent) |

**Path Parameters**:

| Name | Type | Description      |
| ---- | ---- | ---------------- |
| `id` | UUID | Event identifier |

**Response (200)**:

```json
{
  "id": "9fe980fa-05d2-4b67-9c33-e702413ac62e",
  "status": "acknowledged",
  "updated_at": "2025-01-15T18:31:44.883521Z"
}
```

Re-acknowledging an already acknowledged event returns the same payload.

**Errors**:

| Condition                               | Response           |
| --------------------------------------- | ------------------ |
| Event missing or belongs to another key | `404 NOT_FOUND`    |
| Authentication failure                  | `401 UNAUTHORIZED` |

---

### Error Format

All errors follow a consistent envelope:

```json
{
  "error": {
    "code": "INVALID_PAYLOAD",
    "message": "Field 'event_type' is required"
  }
}
```

#### Error Codes

| Code              | HTTP Status | Description                                  |
| ----------------- | ----------- | -------------------------------------------- |
| `UNAUTHORIZED`    | 401         | Missing or invalid API key                   |
| `INVALID_PAYLOAD` | 400         | Request body failed validation               |
| `INVALID_CURSOR`  | 400         | Malformed pagination cursor                  |
| `NOT_FOUND`       | 404         | Resource missing or owned by another API key |
| `INTERNAL_ERROR`  | 500         | Unexpected server error                      |

---

### Pagination

zAPI uses opaque, cursor-based pagination:

1. Request a page with optional `cursor`
2. If `next_cursor` is present, pass it to fetch the next page
3. Cursors encode `created_at` + `id` for deterministic ordering

```bash
# First page
curl -H "Authorization: Bearer $ZAPI_KEY" "http://localhost:8000/inbox?limit=25"

# Next page (if next_cursor was returned)
curl -H "Authorization: Bearer $ZAPI_KEY" "http://localhost:8000/inbox?limit=25&cursor=<next_cursor>"
```

---

### curl Examples

```bash
export ZAPI_URL="http://localhost:8000"
export ZAPI_KEY="<your-api-key>"

# Ingest an event
curl -X POST "$ZAPI_URL/events" \
  -H "Authorization: Bearer $ZAPI_KEY" \
  -H "Content-Type: application/json" \
  -d '{"event_type": "order.created", "payload": {"order_id": "A-1009"}}'

# Fetch inbox
curl "$ZAPI_URL/inbox?limit=10" \
  -H "Authorization: Bearer $ZAPI_KEY"

# Acknowledge an event
curl -X POST "$ZAPI_URL/events/<event-id>/ack" \
  -H "Authorization: Bearer $ZAPI_KEY"

# Health check (no auth)
curl "$ZAPI_URL/health"
```

</details>

---

## Example Clients

### Python

```python
import os
import requests

BASE_URL = os.environ.get("ZAPI_URL", "http://localhost:8000")
API_KEY = os.environ["ZAPI_KEY"]
HEADERS = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}

# Ingest event
response = requests.post(
    f"{BASE_URL}/events",
    json={"event_type": "order.created", "payload": {"order_id": "A-1009"}},
    headers=HEADERS,
)
event = response.json()
print(f"Ingested: {event['id']}")

# Fetch inbox
inbox = requests.get(f"{BASE_URL}/inbox", headers=HEADERS).json()
print(f"Pending events: {len(inbox['events'])}")

# Acknowledge
for item in inbox["events"]:
    requests.post(f"{BASE_URL}/events/{item['id']}/ack", headers=HEADERS)
    print(f"Acknowledged: {item['id']}")
```

### Node.js

```javascript
const BASE_URL = process.env.ZAPI_URL || "http://localhost:8000";
const API_KEY = process.env.ZAPI_KEY;
const headers = {
  Authorization: `Bearer ${API_KEY}`,
  "Content-Type": "application/json",
};

// Ingest event
const event = await fetch(`${BASE_URL}/events`, {
  method: "POST",
  headers,
  body: JSON.stringify({
    event_type: "user.signup",
    payload: { user_id: "123" },
  }),
}).then((r) => r.json());
console.log(`Ingested: ${event.id}`);

// Fetch inbox
const inbox = await fetch(`${BASE_URL}/inbox`, { headers }).then((r) =>
  r.json()
);
console.log(`Pending events: ${inbox.events.length}`);

// Acknowledge
for (const item of inbox.events) {
  await fetch(`${BASE_URL}/events/${item.id}/ack`, { method: "POST", headers });
  console.log(`Acknowledged: ${item.id}`);
}
```

---

## Testing

Run the test suite:

```bash
make test
```

This executes pytest inside the Docker container with transaction rollback for database isolation.

### Test Coverage

- Authentication (valid/invalid/missing keys)
- Event ingestion (success, validation errors)
- Inbox retrieval (filtering, pagination, empty state)
- Event acknowledgment (success, idempotency, cross-key access)
- Health endpoint
- Structured logging

---

## Deployment Guide

<details>
<summary><strong>🚀 Click to expand full Deployment Guide</strong></summary>

### Prerequisites

- **AWS CLI** configured with appropriate IAM permissions
- **Docker** installed locally
- **AWS Account** with access to: ECR, ECS, RDS, Secrets Manager, CloudWatch, VPC, ALB

### Required IAM Permissions

- `ecr:*` — Push images to ECR
- `ecs:*` — Manage ECS services and tasks
- `secretsmanager:GetSecretValue` — Read secrets at runtime
- `logs:CreateLogGroup`, `logs:CreateLogStream`, `logs:PutLogEvents` — CloudWatch logging

---

### Environment Variables

| Variable       | Required | Default | Description                  |
| -------------- | -------- | ------- | ---------------------------- |
| `DATABASE_URL` | Yes      | —       | PostgreSQL connection string |
| `LOG_LEVEL`    | No       | `INFO`  | Logging verbosity            |

---

### Secrets Management

Store sensitive configuration in **AWS Secrets Manager**:

```bash
aws secretsmanager create-secret \
  --name zapi/database-url \
  --description "zAPI PostgreSQL connection string" \
  --secret-string "postgresql://zapi_user:YOUR_PASSWORD@your-rds-endpoint.region.rds.amazonaws.com:5432/zapi"
```

---

### Infrastructure Setup

#### 1. Create ECR Repository

```bash
aws ecr create-repository \
  --repository-name zapi \
  --image-scanning-configuration scanOnPush=true
```

#### 2. Create RDS PostgreSQL Instance

- **Engine:** PostgreSQL 15
- **Instance class:** `db.t3.micro` (dev) or `db.t3.small` (prod)
- **Storage:** 20 GB gp3
- **VPC:** Same VPC as ECS cluster
- **Security group:** Allow inbound 5432 from ECS security group

#### 3. Create ECS Cluster

```bash
aws ecs create-cluster --cluster-name zapi-cluster
```

#### 4. Create CloudWatch Log Group

```bash
aws logs create-log-group --log-group-name /ecs/zapi
```

---

### Build and Push Docker Image

```bash
# Authenticate with ECR
aws ecr get-login-password --region REGION | \
  docker login --username AWS --password-stdin ACCOUNT_ID.dkr.ecr.REGION.amazonaws.com

# Build production image
docker build -t zapi:latest --target production .

# Tag and push
docker tag zapi:latest ACCOUNT_ID.dkr.ecr.REGION.amazonaws.com/zapi:latest
docker push ACCOUNT_ID.dkr.ecr.REGION.amazonaws.com/zapi:latest
```

Or use the Makefile:

```bash
export AWS_ACCOUNT_ID=123456789012
export AWS_REGION=us-east-1
make build-prod
make push
```

---

### Database Setup

Run migrations via ECS task:

```bash
aws ecs run-task \
  --cluster zapi-cluster \
  --task-definition zapi \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx],assignPublicIp=DISABLED}" \
  --overrides '{"containerOverrides":[{"name":"zapi","command":["alembic","upgrade","head"]}]}'
```

---

### ECS Service Deployment

#### Register Task Definition

Update placeholders in `deploy/ecs-task-definition.json`:

- Replace `ACCOUNT_ID` with your AWS account ID
- Replace `REGION` with your AWS region

```bash
aws ecs register-task-definition --cli-input-json file://deploy/ecs-task-definition.json
```

#### Create ECS Service

```bash
aws ecs create-service \
  --cluster zapi-cluster \
  --service-name zapi-service \
  --task-definition zapi \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-private-1,subnet-private-2],securityGroups=[sg-zapi],assignPublicIp=DISABLED}" \
  --load-balancers "targetGroupArn=arn:aws:elasticloadbalancing:REGION:ACCOUNT_ID:targetgroup/zapi-tg/xxx,containerName=zapi,containerPort=8000"
```

#### Update Existing Service

```bash
aws ecs update-service \
  --cluster zapi-cluster \
  --service zapi-service \
  --force-new-deployment
```

---

### Load Balancer Configuration

#### Create Target Group

```bash
aws elbv2 create-target-group \
  --name zapi-tg \
  --protocol HTTP \
  --port 8000 \
  --vpc-id vpc-xxx \
  --target-type ip \
  --health-check-path /health \
  --health-check-interval-seconds 30 \
  --health-check-timeout-seconds 10 \
  --healthy-threshold-count 2 \
  --unhealthy-threshold-count 3
```

#### Health Check Settings

| Setting             | Value      |
| ------------------- | ---------- |
| Path                | `/health`  |
| Protocol            | HTTP       |
| Port                | 8000       |
| Healthy threshold   | 2          |
| Unhealthy threshold | 3          |
| Timeout             | 10 seconds |
| Interval            | 30 seconds |

---

### Verification

```bash
# Check service status
aws ecs describe-services \
  --cluster zapi-cluster \
  --services zapi-service \
  --query 'services[0].{status:status,running:runningCount,desired:desiredCount}'

# Test health endpoint
curl https://api.your-domain.com/health
# Expected: {"status": "healthy", "database": "connected"}

# Test authenticated endpoint
curl -H "Authorization: Bearer YOUR_API_KEY" https://api.your-domain.com/inbox
```

---

### Rollback Procedures

#### Rollback to Previous Task Definition

```bash
aws ecs list-task-definitions --family-prefix zapi
aws ecs update-service \
  --cluster zapi-cluster \
  --service zapi-service \
  --task-definition zapi:PREVIOUS_REVISION
```

#### Rollback Database Migration

```bash
aws ecs run-task \
  --cluster zapi-cluster \
  --task-definition zapi \
  --overrides '{"containerOverrides":[{"name":"zapi","command":["alembic","downgrade","-1"]}]}'
```

---

### Monitoring and Logs

#### CloudWatch Logs

```bash
aws logs tail /ecs/zapi --follow
```

#### Key Metrics to Monitor

| Metric               | Source | Alert Threshold  |
| -------------------- | ------ | ---------------- |
| Request count        | ALB    | —                |
| Target response time | ALB    | > 500ms          |
| Healthy host count   | ALB    | < desired count  |
| CPU utilization      | ECS    | > 80%            |
| Memory utilization   | ECS    | > 80%            |
| 5XX errors           | ALB    | > 1% of requests |

---

### Local Production Testing

Test the production Docker image locally before deploying:

```bash
# Build and run production stack
docker-compose -f docker-compose.prod.yml up --build

# In another terminal, run migrations
docker-compose -f docker-compose.prod.yml exec api alembic upgrade head

# Generate API key
docker-compose -f docker-compose.prod.yml exec api python -m scripts.generate_api_key --label test

# Test endpoints
curl http://localhost:8000/health
curl -H "Authorization: Bearer YOUR_KEY" http://localhost:8000/inbox

# Tear down
docker-compose -f docker-compose.prod.yml down -v
```

</details>

---

## Project Structure

```
zAPI-app/
├── app/
│   ├── main.py              # FastAPI application entry point
│   ├── database.py          # SQLAlchemy engine and session
│   ├── routes/
│   │   ├── events.py        # POST /events, POST /events/{id}/ack
│   │   ├── inbox.py         # GET /inbox
│   │   └── health.py        # GET /health
│   ├── models/
│   │   ├── event.py         # Event SQLAlchemy model
│   │   └── api_key.py       # ApiKey SQLAlchemy model
│   ├── schemas/
│   │   ├── event.py         # Pydantic request/response schemas
│   │   └── error.py         # Error response schemas
│   ├── middleware/
│   │   ├── auth.py          # API key authentication
│   │   └── logging.py       # Request logging
│   ├── services/
│   │   └── auth.py          # Key generation and hashing
│   └── utils/
│       ├── logging.py       # Structured logger setup
│       └── metrics.py       # Basic counters
├── migrations/
│   └── versions/            # Alembic migration scripts
├── scripts/
│   └── generate_api_key.py  # CLI for creating API keys
├── tests/                   # pytest test suite
├── deploy/
│   └── ecs-task-definition.json
├── Dockerfile               # Production multi-stage build
├── Dockerfile.dev           # Development build
├── docker-compose.yml       # Local development stack
├── docker-compose.prod.yml  # Local production testing
├── Makefile                 # Common commands
├── requirements.txt         # Python dependencies
├── alembic.ini              # Alembic configuration
└── README.md
```

---

## Configuration

| Variable       | Required | Default                                              | Description                                             |
| -------------- | -------- | ---------------------------------------------------- | ------------------------------------------------------- |
| `DATABASE_URL` | Yes      | `postgresql+psycopg://zapi:zapi@localhost:5432/zapi` | PostgreSQL connection string                            |
| `LOG_LEVEL`    | No       | `INFO`                                               | Logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |

For local development, these are set automatically in `docker-compose.yml`.

---

## Security

- **API Keys are Hashed**: Raw keys are never stored; only SHA-256 hashes are persisted
- **Cross-Key Isolation**: Events are scoped to the owning API key; cross-key access returns `404 NOT_FOUND` (not `403`) to avoid leaking event existence
- **Non-Root Container**: Production Docker image runs as unprivileged `zapi` user
- **Secrets via Environment**: No secrets baked into images; use AWS Secrets Manager in production
- **HTTPS Required**: ALB terminates TLS; enforce HTTPS for all external traffic

---

## Limitations

The following are **out of scope** for this MVP:

- Streaming/websocket ingestion
- Full UI dashboard for event monitoring
- Dead-letter queues or advanced retry systems
- Long-term data retention & archival
- Rate limiting (recommended: implement client-side backoff)
- Scoped API keys (ingest-only vs consume-only)
- Webhook fanout support
- Bulk ingestion endpoint
