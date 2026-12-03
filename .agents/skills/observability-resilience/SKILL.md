---
name: observability-resilience
description: Production-grade Site Reliability Engineering (SRE) and resilience framework — structured logging with correlation IDs, OpenTelemetry tracing, UU PDP-compliant PII scrubbing, health and readiness probe architecture, circuit breakers, exponential backoff with jitter, graceful degradation, and failure budget monitoring.
---

# Observability, Telemetry & Production Resilience — FRAUDSHIELD

Repository references: `ai-orchestrator/docs/qa/RELEASE_QUALITY_GATES.md`, `ai-orchestrator/skills/release-management/SKILL.md`.

A system is not production-ready merely because it runs in local development. High-level enterprise engineering demands **deep observability and intrinsic resilience**: the system must provide transparent diagnostic signals without leaking personal data, withstand external dependency degradation without cascading failures, and self-heal whenever transient faults occur.

---

## 1. The Core Observability Triad

```mermaid
flowchart TD
    Req[Incoming User Request] --> Trace[1. Generate / Propagate Correlation ID: x-request-id]
    Trace --> Log[2. Structured JSON Logging with Trace Context & PII Masking]
    Trace --> Metrics[3. Emit Operational Metrics: Latency, Status, Active Locks]
    Trace --> Resilience[4. Guard Downstream I/O with Circuit Breakers & Timeout Budgets]
```

---

## 2. Structured Logging & PII Scrubbing Standards (UU PDP Compliance)

### 2.1 Canonical Log Format
Every log entry emitted by server-side code or background workers must be structured JSON:

```json
{
  "timestamp": "2026-10-29T10:15:30.123Z",
  "level": "info",
  "traceId": "req_01h7x8...",
  "module": "billing",
  "action": "credit_deduction",
  "userId": "usr_9921",
  "durationMs": 42,
  "status": "success",
  "metadata": {
    "creditsDeducted": 1,
    "remainingBalance": 4
  }
}
```

### 2.2 Inviolable Privacy Invariant: PII Scrubbing
Under Constitution §12 and the project's applicable privacy requirements, telemetry logs must **NEVER** contain:
- Raw document text or resume markdown.
- Personal identity numbers (NIK), phone numbers, or physical addresses.
- Cleartext email addresses (use hashed identifier or omit).
- Passwords, authorization headers, bearer tokens, or session secrets.
- Payment card or bank account details.

*Violation of this invariant is an automatic Severity 1 Security Defect.*

---

## 3. Distributed Tracing, Correlation IDs & OpenTelemetry Semantic Conventions

1. **Request Ingress:** Next.js / API middleware extracts `x-request-id` from incoming HTTP headers or generates a secure UUIDv7 trace identifier.
2. **Context Propagation:** The trace ID is attached to the asynchronous execution context (`AsyncLocalStorage`) and forwarded to:
   - All server-side database queries (as SQL query comments: `/* traceId: req_... */`).
   - All outgoing external HTTP requests (`x-request-id` header).
   - All error envelopes returned to clients (for fast support lookup without exposing stack traces).
3. **OpenTelemetry Semantic Attributes Standards:**
   Emit traces conforming to standard OpenTelemetry semantic naming:
   - `http.method`: `GET`, `POST`, `PUT`, `DELETE`
   - `http.route`: e.g. `/api/v1/documents/:id`
   - `http.status_code`: `200`, `400`, `404`, `500`
   - `db.system`: `"postgresql"`
   - `db.operation`: `"SELECT"`, `"INSERT"`, `"UPDATE"`
   - `error.type`: e.g. `"ENTITY_NOT_FOUND"`, `"VALIDATION_ERROR"`

---

## 4. Health & Readiness Probe Architecture

Production orchestrators (Docker, Kubernetes) require distinct health endpoints:

### 4.1 Liveness Probe (`GET /api/health/live`)
- **Purpose:** Verifies that the Node.js process is alive, the event loop is responsive, and memory is within bounds.
- **SLA:** Must respond with `200 OK` in $< 50\text{ms}$. Does not query external databases.

### 4.2 Readiness Probe (`GET /api/health/ready`)
- **Purpose:** Verifies that the application can currently accept and process customer traffic.
- **Checks:**
  - Database connection pool health (`SELECT 1`).
  - Active database migration version matches codebase expectation.
  - Storage adapter access verification.
- **Response:**
  - `200 OK` when all critical dependencies are operational.
  - `503 Service Unavailable` with structured dependency status when a critical dependency is down.

---

## 5. Fault-Tolerance & Resilience Patterns

### 5.1 Exponential Backoff with Full Jitter
When retrying transient network errors (e.g., external webhook, database transient connection blip), never use fixed-interval retries (which cause thundering herd spikes). Apply exponential backoff with full jitter:

$$t_{sleep} = \text{random}(0, \; \min(t_{max}, \; t_{base} \times 2^{\text{attempt}}))$$

### 5.2 Circuit Breakers for External Dependencies
Wrap all external integrations (LLM APIs, email delivery, payment providers) in circuit breakers:
- **CLOSED (Normal):** Requests pass through.
- **OPEN (Tripped):** When error rate exceeds 30% over a 1-minute window, immediately fail fast without calling the external service, returning safe fallback data.
- **HALF-OPEN (Probing):** Periodically permit 5% probe traffic to test if the external service has recovered.

### 5.3 Bulkhead Isolation (Resource Throttling)
Prevent one failing or slow third-party service from monopolizing server threads and database connections:
- Assign independent concurrency semaphores to each integration adapter:
  - Max 10 concurrent requests to LLM / AI providers.
  - Max 20 concurrent requests to Payment Gateways.
  - Max 15 concurrent outbound email dispatches.
- If a bulkhead is saturated, immediately queue or reject with `429 Too Many Requests` rather than allowing connection pool exhaustion.

### 5.4 Graceful Degradation & Fallback Defaults
If an external enhancement service (e.g. AI-powered real-time suggestion) fails, the application must gracefully degrade:
- Render basic non-AI interface components rather than crashing the entire screen.
- Inform the user politely: `"Saran AI sementara tidak tersedia; silakan lanjutkan pengeditan manual."`

---

## 6. Graceful Shutdown & Process Lifecycle (`nodebestpractices` §1.17)

To prevent dropped requests, broken transactions, or zombie processes during rolling container updates:
1. **Signal Interception:** Listen for `SIGTERM` (Docker/K8s stop) and `SIGINT` (Ctrl+C).
2. **Stop Accepting Ingress:** Call `server.close()` immediately so load balancers divert traffic to healthy pods.
3. **In-Flight Request Drain:** Allow existing active requests to finish with a maximum grace period of $15\text{–}30\text{s}$.
4. **Drain Connection Pools:** Cleanly close database and redis connections (`await pool.end()`).
5. **Clean Exit:** Call `process.exit(0)`. If the grace timeout expires before connections drain, force-kill with `process.exit(1)`.

---

## 7. SRE Error Budget & Alerting Thresholds

- **Availability Target:** 99.9% uptime for core user journeys (document editing, workflow processing).
- **Latency Budgets:**
  - $p_{95} < 200\text{ms}$ for standard REST read queries.
  - $p_{95} < 500\text{ms}$ for transactional mutations (credit deduction, account update).
  - $p_{95} < 2.5\text{s}$ for core diagnostic calculations.
  - SLA $< 30\text{s}$ for transactional account erasure cascade.
