# API & Internal Services Contract Index (`96` APIs + `14` IS) — FRAUDSHIELD v1.0

> **Authoritative Source:** [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §23 & §24 (`lines 1193–1441`).
> **Generation Status:** Design-level interface contract catalog only (`G2` prerequisite). **Executable OpenAPI JSON/YAML and Pydantic/Zod runtime contracts are deferred to `G2` (`services/api/`, `packages/contracts/`).**

---

## 1. Common REST Protocol & Error Envelope (`R03 §23`–`§24`)

- **Base URL:** `/api/v1` (`JSON UTF-8`, UTC ISO-8601 timestamps, decimal strings `<= 20` digits / scale `<= 4`, cursor pagination `default 25 / max 100`).
- **Write Guards:** `POST` / `PATCH` / `DELETE` require `Idempotency-Key` (`<= 128` chars), `correlation_id` UUID, server-resolved JWT/scope (never client-trusted), and positive integer `expected_version` / `expected_revision` optimistic locks.
- **Error Envelope:** `{code, message, request_id, field_errors[], retryable}` (never stack traces or raw secrets).
- **Standard Status & Error Codes:** `400 INVALID_STATE`, `401 AUTH_REQUIRED`, `403 FORBIDDEN`, `404 NOT_FOUND_OR_SCOPE`, `409 VERSION_CONFLICT / IDEMPOTENCY_CONFLICT / LEASE_EXPIRED / CURSOR_CONFLICT / FEATURE_VERSION_CONFLICT / REQUEST_IN_PROGRESS / ACTIVE_SESSION_EXISTS / TARGET_HASH_MISMATCH / SCOPE_REQUIRED`, `410 SESSION_EXPIRED`, `422 VALIDATION_ERROR`, `429 RATE_LIMIT / RESOURCE_BUDGET_EXHAUSTED / CAPACITY_EXHAUSTED`, `503 SCORING_UNAVAILABLE / PAUSED_CAPACITY / DEPLOYMENT_MISMATCH`.
- **Retry Directives (`Batch`):** `SAME_ORIGINAL_KEY` (unchanged payload), `NEW_SUFFIX_KEY` (strictly after `PARTIAL_TERMINAL`), `WAIT`, `STOP`. Static paths (`/export`, `/queue-metrics`) register before dynamic `{id}` routes.

---

## 2. Canonical Public & Local Endpoints (`API-001`–`API-096`)

`B` = Both (Public `Rp0` & Local) | `P` = Public `Rp0` only | `L` = Local Full only (excluded from public router).

| Module | API IDs | Endpoints & Environment | Linked Parent FRs |
|---|---|---|---|
| `M01` Overview | `API-001`–`API-004` | `GET /analytics/{summary, risk-breakdown, drilldown, compare}` (`B`) | `FR01.1`–`FR01.4` |
| `M02` Replay & Demo | `API-005`–`API-012` | `POST /demo/sessions` (`P` bootstrap), `GET /demo/sessions/{id}` (`P`), `POST /demo/sessions/{id}/terminate` (`P`), `POST /replay/{start, control, batch}` (`B`), `GET /replay/{id}/{events, status}` (`B`) | `FR02.1`–`FR02.4` |
| `M03` Explorer & Views | `API-013`–`API-019` | `GET /transactions` (`B`), `/transactions/{id}` (`B`), `/transactions/export` (`B`), `/transactions/{id}/provenance` (`B`), `POST/GET /views`, `DELETE /views/{id}` (`B`) | `FR03.1`–`FR03.4` |
| `M04` Scoring Engine | `API-020`–`API-023` | `GET /engine/features/{id}`, `/engine/decisions/{id}`, `/engine/decisions/{id}/rules`, `/engine/status` (`B`) | `FR04.1`–`FR04.4` |
| `M05` Explainability | `API-024`–`API-027` | `POST /transactions/{id}/explain`, `GET /explanations/{id}`, `/explainability/{global, status}` (`B`) | `FR05.1`–`FR05.4` |
| `M06` Fraud Graph | `API-028`–`API-031` | `GET /network`, `/network/entities/{id}`, `/network/metrics`, `POST /cases/{id}/graph-evidence` (`B`) | `FR06.1`–`FR06.4` |
| `M07` Alerts | `API-032`–`API-036` | `GET /alerts`, `POST /alerts/{id}/{assign, transition}`, `GET /alerts/queue-metrics`, `POST /cases` (`B`) | `FR07.1`–`FR07.4` |
| `M08` Cases & Labels | `API-037`–`API-045` | `GET /cases`, `GET/PATCH /cases/{id}`, `POST /cases/{id}/{evidence, submit, decision, reopen}`, `GET /cases/{id}/label-status` (`B`); `POST /labels/verify` (`L` only) | `FR08.1`–`FR08.4` |
| `M09` Risk Policies | `API-046`–`API-054` | `GET/POST /policies`, `PATCH /policies/{id}/draft`, `GET /policies/{id}/diff`, `POST /policies/{id}/{dry-run, submit, approve, activate, rollback}` (`B`) | `FR09.1`–`FR09.4` |
| `M10` Strategy Sim | `API-055`–`API-060` | `GET /strategy/options`, `POST /strategy/{simulate, optimize, runs}`, `GET /strategy/runs`, `/strategy/runs/{id}/export` (`B`) | `FR10.1`–`FR10.4` |
| `M11` Analytics | `API-061`–`API-064` | `GET /analytics/{series, cohorts, segments, export}` (`B`) | `FR11.1`–`FR11.4` |
| `M12` ML Lab | `API-065`–`API-068` | `POST /local/experiments` (`L` only); `GET /experiments`, `/experiments/{id}/{evaluation, report}` (`B`) | `FR12.1`–`FR12.4` |
| `M13` Data Eng & DLQ | `API-069`–`API-073` | `GET /data/{quality, lineage, pipelines}` (`B`); `GET /local/data/dlq`, `POST /local/data/dlq/{id}/replay` (`L` only) | `FR13.1`–`FR13.4` |
| `M14` MLOps & Models | `API-074`–`API-082` | `GET /models`, `/models/{id}/{evaluation, drift}` (`B`); `POST /local/models/register`, `POST /local/models/{id}/{shadow, submit, approve, promote, rollback}` (`L` only) | `FR14.1`–`FR14.4` |
| `M15` Identity & Access | `API-083`–`API-089` | `GET /me`, `/me/permissions`, `PATCH /me/preferences`, `POST /me/sign-out` (`B`); `GET /local/users`, `POST /local/users/{id}/grants`, `DELETE /local/grants/{id}` (`L` only) | `FR15.1`–`FR15.4` |
| `M16` System & Audit | `API-090`–`API-096` | `GET /audit`, `/system/{quota, metrics, health, evidence}`, `/audit/export` (`B`); `GET /local/system/infra` (`L` only) | `FR16.1`–`FR16.4` |

Exact per-route request/response schemas and permission mappings reside in [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §23 (`lines 1200–1364`).

---

## 3. Internal Service Contracts (`IS-01`–`IS-14` — `R03 §23 lines 1365–1383`)

| Service ID | Linked FRs | Core Internal Responsibility & Guards | Linked Tests |
|---|---|---|---|
| `IS-01` | `FR02.2`, `FR04.2` | Idempotent replay progress, epoch leasing, immutable terminal Batch reconstruction | `Q25`, `Q26` |
| `IS-02` | `FR04.1`, `FR13.2` | Point-in-time feature vector construction & label cutoff guard | `T04.1`, `Q13` |
| `IS-03` | `FR04.3`, `FR10.3` | Atomic capacity admission/active counters & server-only `APPLY_CAPACITY_EXTENSION` | `Q27`, `Q28a/b` |
| `IS-04` | `FR04.4` | Conditional `SCORED` vs `UNSCORED` vs `PAUSED_*` integrity enforcement | `Q29`, `Q33` |
| `IS-05` | `FR13.3` | Envelope validation, origin namespace deduplication, outbox/inbox ACK & conflict quarantine | `Q03`, `Q15` |
| `IS-06` | `FR15.1`, `FR15.2` | Default-deny scope/grant/projection resolution & sole verified-unscoped `API-005` bootstrap | `Q07a/b`, `Q20a`, `Q30`–`Q32` |
| `IS-07` | `FR08.3`, `FR09.3`, `FR14.3` | Immutable `target_hash`, typed actor & grant verification on case/policy/bundle/capacity approvals | `Q35`, `Q35a` |
| `IS-08` | `FR14.3` | Verification of approved content hash + verified envelope + atomic `active_pointers` CAS swap | `Q33`, `Q33a` |
| `IS-09` | `FR16.2` | Global/scoped per-operation resource vector reservation & monotone overrun settlement (`§36` locks) | `Q34`, `Q34a/b` |
| `IS-10` | `FR02.3`, `FR15.4` | Opaque private Realtime notification eligibility & expiry revocation check | `Q36` |
| `IS-11` | `FR05.4`, `FR06.2`, `FR10.2` | Bounded SHAP (`<=1`), graph (`<=200/400`), & strategy execution under `§36` caps | `Q21`, `Q34` |
| `IS-12` | `FR12.1`, `FR13.1` | Local-only durable experiment/pipeline job execution (`PENDING`..`CANCELLED`) | `T12.1`, `T13.1` |
| `IS-13` | `FR01.1`, `FR11.2`, `FR14.4` | Semantic KPI calculation, denominator/N/A guard & drift reports | `Q22`, `Q16` |
| `IS-14` | `FR16.1`, `FR16.4` | Read-only independent expected-action ledger vs `audit_logs` & outbox/inbox reconciliation | `Q03`, `Q25` |
