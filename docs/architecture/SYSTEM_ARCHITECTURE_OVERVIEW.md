# System & Dual-Environment Architecture Overview — FRAUDSHIELD v1.0

> **Authoritative Source:** [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §04, §16, §17 & §18 (`lines 167–214`, `709–892`), plus `ADR-01`, `ADR-02`, `ADR-08`, `ADR-09`, `ADR-16`.

---

## 1. C4 Logical Ownership & Environment Boundary (`R03 §04`)

- **Browser / Presentation (`apps/web/` — Next.js TypeScript):** Untrusted client surface. Authenticates via Supabase Auth adapter, consumes authorized REST `/api/v1` projections, and subscribes only to minimal opaque Realtime notifications (or bounded polling fallback). Never holds service secrets or runs scoring/business logic.
- **Application Authority (`services/api/` — Python FastAPI):** Validates Pydantic schemas, enforces named RBAC & `scope_id`, reads/updates rolling feature state via shared `packages/features/` & `packages/domain/`, evaluates XGBoost/LightGBM + rules, enforces quotas & idempotency, and persists atomic commits.
- **Canonical State (`migrations/` — PostgreSQL):** Authoritative store (`58` tables) with composite `(scope_id, id)` foreign keys for `id`-keyed rows (and composite scope keys for composite-PK tables), `non-BYPASSRLS` backend role, and transactional outbox/inbox.

---

## 2. Profile A — Local Full Engineering Environment (`R03 §16`)

Docker Compose segmented into optional profiles (`core`, `research`, `observe`) so local machines manage RAM cleanly:
- **Core:** Next.js web workspace, FastAPI API, PostgreSQL, Valkey / license-reviewed Redis-compatible derived cache (non-authoritative), single-broker **Kafka KRaft** (`3` partitions initial test topology, not HA; `24h` / `256 MB` topic cap, `7d` / `128 MB` DLQ cap), and async replay/alert worker (`workers/replay/`).
- **Research & Observe:** MLflow tracking/registry + Parquet artifacts; Prometheus/Grafana + OpenTelemetry.
- **9 Canonical Event Topics (`v1`, envelope includes `origin_namespace`, `event_id`, `scope_id`, `payload_hash`, `schema_version`):**
  `transaction.received.v1`, `decision.created.v1`, `alert.created.v1`, `case.updated.v1`, `label.available.v1`, `policy.activated.v1`, `model.activated.v1`, `quality.violation.v1`, `dlq.v1`.
  *Invariant:* At-least-once broker delivery + durable `events_inbox` deduplication (`(scope_id, consumer_code, origin_namespace, event_id)`), committed strictly before offset ACK; no consumer double-scores a synchronously committed transaction.

---

## 3. Profile B — Public `Rp0` Serverless & Static Fallback (`R03 §17`)

- **Vercel Hobby:** Hosts Next.js UI and bounded Python FastAPI serverless endpoints (no perpetual background workers, Kafka, Redis, MLflow, or training dependencies).
- **Supabase Free:** Hosts Auth (anonymous sign-in + CAPTCHA/rate controls), private PostgreSQL (via Supavisor pooler + `non-BYPASSRLS` role), and optional minimal Realtime notifications (cursor-based HTTP resync authoritative on disconnect/expiry).
- **Render Free (`750` hrs/mo, sleeps after `15m` idle):** Conditional Python API fallback only if needed during `G0b` (`D09`).
- **GitHub Pages (Independent Static Showcase):** Completely decoupled static artifact repository containing only admitted sanitized benchmark manifests, methodologies, and build timestamps (`Q11`, `NFR14`) so reviewers always have an honest fallback without fake live state.
- **Public Outbox Drain:** Bounded request-driven drain (`<= 5` items/attempt); critical alert row is committed synchronously with decision so zero alert loss occurs without background daemons.

---

## 4. Atomic Commit, Fencing Lease & Replay Recovery (`R03 §18` & `ADR-09`)

1. **Two-Phase DB Boundary (No open DB transaction during ML inference):**
   - **Transaction A:** Under §36 lock order, reserve idempotency key + payload digest, global/scoped resource quota vector, expected cursor, pinned `release_bundle`, and expiring replay lease (`30s` initial, monotonically increasing `epoch`).
   - **Inference:** Read point-in-time committed features (`feature_state`) + score calibrated probability + evaluate ordered rules (`R05`).
   - **Transaction B:** Re-acquire locks in canonical §36 order, verify active lease/epoch, scope expiry, cursor, and feature versions, then atomically commit transaction, `feature_snapshot`, decision, audit log, critical alert + capacity slot (`B(t)`/`C(t)`), durable `events_outbox`, durable request progress, and contiguous next cursor.
2. **Idempotency & Partial Failure Protocol (`Q01`–`Q04`, `Q15`, `Q25`, `Q26`):**
   - Invalid event $\to$ `422` `QUARANTINED` in `dead_letters` (blocks cursor until audited `RESOLVE_QUARANTINE` skip/retry; never creates fake decision).
   - Mid-batch failure (e.g., item `3` of `5`) leaves `1–2` committed, marks `3` `RETRYABLE` and `4–5` `NOT_ATTEMPTED`, yielding immutable `PARTIAL_TERMINAL` (`committed_cursor = 2`). Same key+payload returns immutable response or recovers unfinished `PARTIAL_IN_PROGRESS`; changed digest returns `409`; only a terminal partial permits a new idempotency key for unresolved suffix orders.
