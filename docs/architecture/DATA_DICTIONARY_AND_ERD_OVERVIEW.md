# ERD & Operational Data Dictionary Index (`58` Tables) — FRAUDSHIELD v1.0

> **Authoritative Source:** [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §19–§22 (`lines 893–1192`).
> **Migration Status:** Logical/physical specification only (`G2` prerequisite). No executable SQL DDL or Alembic migrations have been generated (`migrations/` contains planning placeholder).

---

## 1. Core Relational & Isolation Invariants (`R03 §21`–`§22`)

1. **Tenant Isolation (`scope_id`):** `scope_id` (`scopes.id`) is the canonical tenancy boundary across both `LOCAL_WORKSPACE` and `DEMO` scopes. All scoped tables enforce `(scope_id, id)` composite unique keys for `id`-keyed rows (and composite `scope_id` keys on composite-PK scoped tables), with composite foreign keys prohibiting cross-scope joins (`Q30`).
2. **Private Operational Schema (`ADR-06`, `Q31`–`Q32`):** Backend executes via a restricted `non-BYPASSRLS` role setting transaction-local context cleared per transaction under pooled connections (Supavisor). Browsers never execute direct operational SQL/PostgREST reads or writes.
3. **Global vs Scoped Artifacts (`ADR-11`):** Global admitted `datasets`, `dataset_versions`, `feature_manifests`, `models`, `model_versions`, and `calibrations` are read-only shared references bound into scope-owned `release_bundles` paired with same-scope `policy_versions`.
4. **Canonical Cross-Operation Lock Order (`ADR-16`, `R03 §36`, `Q34b`):** All mutations (scoring, capacity, settlement, cleanup) acquire locks strictly in canonical `§36` order (sorted keys within class) to prevent deadlocks.
5. **Typed Principal Separation (`ADR-15`, `FSC-01`):** `profiles` cleanly separates `HUMAN` (`auth_subject` required) from `SYSTEM` (`auth_subject = null`, strictly bounded `BOOTSTRAP` or same-scope `SANDBOX_CHECKER`).

---

## 2. Logical ERD Domains (`R03 §21`)

- **ERD A — Identity, Sessions, Replay & Capacity:** `scopes`, `profiles`, `roles`, `permissions`, `role_permissions`, `role_grants`, `demo_sessions`, `replay_runs`, `replay_leases`, `review_capacity`, `review_slots`.
- **ERD B — Fraud Operations, Cases & Labels:** `transactions`, `entities`, `entity_links`, `feature_snapshots`, `decisions`, `rule_executions`, `explanations`, `alerts`, `alert_events`, `cases`, `case_revisions`, `case_events`, `case_evidence`, `analyst_dispositions`, `source_truth`, `feedback_labels`.
- **ERD C — Data, Policies, Approvals & Model Governance:** `datasets`, `dataset_versions`, `feature_manifests`, `feature_state`, `policies`, `policy_versions`, `risk_rules`, `approvals`, `policy_activations`, `models`, `model_versions`, `calibrations`, `release_bundles`, `model_activations`, `active_pointers`, `experiment_runs`, `pipeline_runs`, `quality_reports`, `drift_reports`.
- **Messaging, Quota Accounting, Analytics & Audit Infrastructure:** `quota_counters`, `quota_reservations`, `idempotency_requests`, `events_outbox`, `events_inbox`, `dead_letters`, `scenario_runs`, `saved_views`, `kpi_snapshots`, `audit_logs`, `usage_metrics`, `system_events`.

---

## 3. Complete `58` Canonical Tables Inventory (`R03 §22 lines 1096–1153`)

| # | Table | Primary Key | Tenancy Scope | Domain Group |
|---:|---|---|---|---|
| 1 | `profiles` | `subject` (uuid) | `HUMAN` or scoped/bootstrap `SYSTEM` | Identity & RBAC |
| 2 | `roles` | `id` (uuid) | Global enum (`5` role groups) | Identity & RBAC |
| 3 | `permissions` | `code` (varchar 80) | Global allowlist | Identity & RBAC |
| 4 | `role_permissions` | `(role_id, permission_code)` | Global mapping | Identity & RBAC |
| 5 | `scopes` | `id` (uuid) | Tenant root (`LOCAL_WORKSPACE` / `DEMO`) | Identity & RBAC |
| 6 | `role_grants` | `id` (uuid) | Scoped (`scope_id`) | Identity & RBAC |
| 7 | `demo_sessions` | `id` (uuid) | Scoped (`scope_id`) | Demo & Replay |
| 8 | `replay_runs` | `id` (uuid) | Scoped (`scope_id`) | Demo & Replay |
| 9 | `quota_counters` | `(resource, period_start, scope_key)` | Global or scoped key | Accounting & Quota |
| 10 | `quota_reservations` | `id` (uuid) | `scope_id?` (null only bootstrap pre-scope) | Accounting & Quota |
| 11 | `idempotency_requests` | `id` (uuid) | `scope_id?` (null only `API-005`) | Reliability & Replay |
| 12 | `replay_leases` | `replay_id` (FK `replay_runs`) | Scoped via run | Reliability & Replay |
| 13 | `review_capacity` | `(scope_id, run_id, interval_start)` | Scoped (`scope_id`) | Capacity Control |
| 14 | `review_slots` | `id` (uuid) | Scoped (`scope_id`) | Capacity Control |
| 15 | `datasets` | `id` (uuid) | Global admitted catalog (`DS-A/B/C/D`) | Data & Feature Store |
| 16 | `dataset_versions` | `id` (uuid) | Global immutable | Data & Feature Store |
| 17 | `entities` | `id` (uuid) | Scoped (`scope_id`) | Fraud Graph & Events |
| 18 | `entity_links` | `id` (uuid) | Scoped (`scope_id`) | Fraud Graph & Events |
| 19 | `transactions` | `id` (uuid) | Scoped (`scope_id`) | Fraud Operations |
| 20 | `feature_manifests` | `id` (uuid) | Global immutable schema | Data & Feature Store |
| 21 | `feature_state` | `(scope_id, replay_id, entity_id, window_code)` | Scoped (`scope_id`) | Data & Feature Store |
| 22 | `feature_snapshots` | `id` (uuid) | Scoped (`scope_id`) | Data & Feature Store |
| 23 | `decisions` | `id` (uuid) | Scoped (`scope_id`) | Fraud Operations |
| 24 | `rule_executions` | `id` (uuid) | Scoped (`scope_id`) | Fraud Operations |
| 25 | `explanations` | `id` (uuid) | Scoped (`scope_id`) | Explainability |
| 26 | `alerts` | `id` (uuid) | Scoped (`scope_id`) | Alerts & Cases |
| 27 | `alert_events` | `id` (uuid) | Scoped (`scope_id`) | Alerts & Cases |
| 28 | `cases` | `id` (uuid) | Scoped (`scope_id`) | Alerts & Cases |
| 29 | `case_revisions` | `(case_id, revision_no)` | Scoped (`scope_id`) | Alerts & Cases |
| 30 | `case_events` | `id` (uuid) | Scoped (`scope_id`) | Alerts & Cases |
| 31 | `case_evidence` | `id` (uuid) | Scoped (`scope_id`) | Alerts & Cases |
| 32 | `source_truth` | `(dataset_version_id, source_tx_id)` | Private source adapter | Labels & Ground Truth |
| 33 | `analyst_dispositions` | `id` (uuid) | Scoped (`scope_id`) | Labels & Ground Truth |
| 34 | `feedback_labels` | `id` (uuid) | Scoped (`scope_id`) | Labels & Ground Truth |
| 35 | `policies` | `id` (uuid) | Scoped (`scope_id`) | Policies & Governance |
| 36 | `policy_versions` | `id` (uuid) | Scoped (`scope_id`) | Policies & Governance |
| 37 | `risk_rules` | `id` (uuid) | Scoped (`scope_id`) | Policies & Governance |
| 38 | `approvals` | `id` (uuid) | Scoped (`scope_id`) | Maker-Checker Governance |
| 39 | `policy_activations` | `id` (uuid) | Scoped (`scope_id`) | Policies & Governance |
| 40 | `models` | `id` (uuid) | Global registry | MLOps & Research |
| 41 | `model_versions` | `id` (uuid) | Global immutable | MLOps & Research |
| 42 | `calibrations` | `id` (uuid) | Global immutable | MLOps & Research |
| 43 | `release_bundles` | `id` (uuid) | Scoped (`scope_id` NOT NULL) | MLOps & Serving Binding |
| 44 | `model_activations` | `id` (uuid) | Scoped (`scope_id`) | MLOps & Serving Binding |
| 45 | `active_pointers` | `(scope_id, environment, dataset_profile)` | Scoped (`scope_id`) | MLOps & Serving Binding |
| 46 | `experiment_runs` | `id` (uuid) | Local research | ML Laboratory |
| 47 | `pipeline_runs` | `id` (uuid) | Local research / quality | Data Engineering |
| 48 | `quality_reports` | `id` (uuid) | Linked to `pipeline_runs` | Data Engineering |
| 49 | `drift_reports` | `id` (uuid) | Scoped (`scope_id` NOT NULL) | MLOps Monitoring |
| 50 | `events_outbox` | `event_id` (uuid) | Scoped (`scope_id`) | Event Outbox/Inbox |
| 51 | `events_inbox` | `(scope_id, consumer_code, origin_namespace, event_id)` | Scoped (`scope_id`) | Event Outbox/Inbox |
| 52 | `dead_letters` | `id` (uuid) | Scoped (`scope_id`) | Event Outbox/Inbox |
| 53 | `scenario_runs` | `id` (uuid) | Scoped (`scope_id`) | Risk Simulation |
| 54 | `saved_views` | `id` (uuid) | Scoped (`scope_id`) | Workspace Analytics |
| 55 | `kpi_snapshots` | `id` (uuid) | Scoped (`scope_id`) | Analytics & KPIs |
| 56 | `audit_logs` | `id` (uuid) | `scope_id?` (system/scoped append-only) | Observability & Audit |
| 57 | `usage_metrics` | `id` (uuid) | `scope_id?` (global/scoped telemetry) | Observability & Quota |
| 58 | `system_events` | `id` (uuid) | `scope_id?` (bounded diagnostics) | Observability & Audit |

For exact column types, nullable guards, partial unique constraints, R02 amendments, and R03 `FSC-01`/`FSC-02`/`FSC-03` invariants, consult [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §22 (`lines 1092–1190`).
