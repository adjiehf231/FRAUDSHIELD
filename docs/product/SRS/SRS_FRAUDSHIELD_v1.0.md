# System Requirements Specification (SRS) Index — FRAUDSHIELD v1.0

> **Authoritative Baseline:** [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §04–§18 (`lines 167–892`). Detailed child FRs (`FR01.1`–`FR16.4`), typed payload schemas (`§24`), and UML state/sequence diagrams (`§15`, `§18`) remain authoritative in `R03`.

---

## 1. System Context & Trust Boundaries (`R03 §04`, `§16`–`§17`)

- **Presentation Layer (`apps/web/`):** Next.js + TypeScript UI only. Never computes authoritative scores, labels, or business mutations. Browser may interact only with Auth adapter and bounded private notification/polling (`ADR-06`); zero direct operational SQL/PostgREST access.
- **Application Authority (`services/api/`):** Python FastAPI + Pydantic v2 + SQLAlchemy. Owns schema validation, named permission & `scope_id` enforcement, atomic scoring/quota reservation, idempotency, maker-checker enforcement, and transaction boundaries.
- **Canonical State (`migrations/`):** PostgreSQL with `non-BYPASSRLS` backend role, transaction-local scope context, and composite `scope_id` foreign keys across `58` canonical tables.
- **Dual Environment Profiles (`ADR-01`):**
  - **Local Full:** Docker Compose, Kafka KRaft single-broker (`workers/replay/`), Valkey/Redis-compatible derived cache, MLflow, Prometheus/Grafana/OpenTelemetry.
  - **Public `Rp0`:** Vercel Hobby (Frontend + bounded Python functions) + Supabase Free (Auth/Postgres/Realtime) + Render Free (conditional fallback only) + GitHub Pages (independent static fallback showcase).

---

## 2. Functional Module Catalog (`M01`–`M16`, `18` Routes — `R03 §05`)

Plus `2` shell/entry routes (`Login`, `About Project`) = `18` primary UI screens (`UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md`). Detailed requirements and `96` API-linked child FRs reside in `R03 §06`–`§13`.

| Module | Priority | Route | Public `Rp0` Capability | Local Full Capability | Parent FR Range (`§06–§13`) |
|---|---|---|---|---|---|
| `M01` Risk Command Center | `P0` | `/overview` | Live + snapshot | Full | `FR01.1`–`FR01.4` |
| `M02` Live Transaction Monitoring | `P0` | `/live` | Bounded replay | Kafka replay | `FR02.1`–`FR02.4` |
| `M03` Transaction Explorer | `P0` | `/transactions` | Scoped query | Full | `FR03.1`–`FR03.4` |
| `M04` Fraud & Risk Decision Engine | `P0` | `/engine` | Actual ML inference | Full | `FR04.1`–`FR04.4` |
| `M05` Explainable AI Center | `P0` | `/explainability` | On-demand / exact verified cache | Full SHAP | `FR05.1`–`FR05.4` |
| `M06` Fraud Network Intelligence | `P1` | `/network` | Bounded graph (`<=200` nodes / `400` edges) | Full graph | `FR06.1`–`FR06.4` |
| `M07` Alert Management | `P0` | `/alerts` | Sandbox queue | Full | `FR07.1`–`FR07.4` |
| `M08` Investigation & Case Management | `P0` | `/cases` | Sandbox workflow (`SANDBOX_CHECKER`) | Full two-user maker-checker | `FR08.1`–`FR08.4` |
| `M09` Risk Policy & Rules | `P0` | `/policies` | Session-local drafts & approval demo | Full policy governance | `FR09.1`–`FR09.4` |
| `M10` Risk Strategy & Financial Simulator | `P1` | `/strategy` | Interactive | Full | `FR10.1`–`FR10.4` |
| `M11` Advanced Fraud Analytics | `P1` | `/analytics` | Scoped + snapshot | Full | `FR11.1`–`FR11.4` |
| `M12` Machine Learning Laboratory | `P1` | `/ml-lab` | Actual experiment reports | Train / backtest | `FR12.1`–`FR12.4` |
| `M13` Data Engineering & Quality | `P0` | `/data` | Event status, verified reports | Full pipeline | `FR13.1`–`FR13.4` |
| `M14` MLOps & Model Governance | `P1` | `/models` | Registry reports; no deploy permission | Full lifecycle | `FR14.1`–`FR14.4` |
| `M15` Identity & Access | `P0` | `/access` | Auth + limited demo bootstrap (`API-005`) | Full administration | `FR15.1`–`FR15.4` |
| `M16` Observability & Audit | `P0` | `/system` | App metrics, scoped audit | Full infra | `FR16.1`–`FR16.4` |

---

## 3. Canonical Business Rules (`R01`–`R16` — `R03 §14`)

| Rule ID | Name | Mandatory System Behavior |
|---|---|---|
| `R01` | Simulated-only | No real payment, bank credential, or real monetary action |
| `R02` | Source separation | Enforce dataset/model/currency compatibility; never blind-merge sources |
| `R03` | Point-in-time | Compute features strictly from events observable at decision time; never use future labels |
| `R04` | Immutable decision | Persist pinned model, calibration, feature manifest, and policy versions per decision |
| `R05` | Policy precedence order | Evaluate `Safety/Validity` $\to$ `Mandatory Review` $\to$ `Cost/Capacity Policy` with stable priority tie-break |
| `R06` | Deterministic failure handling | Reject invalid input (`422 INVALID`, quarantine metadata only); valid scoring outage $\to$ `REVIEW/UNSCORED` only if known pinned bundle & both review capacities exist, else `PAUSED_*`; zero fabricated probability |
| `R07` | Idempotency | Scoped unique source/event/replay-run keys; identical original key/payload recovers unfinished progress or returns immutable terminal response; changed digest returns `409`; new suffix key required after partial terminal (`R03 §14`) |
| `R08` | Alert & case cardinality | Maximum `1` actionable alert per decision; maximum `1` primary case per alert |
| `R09` | Label maturity | Exclude unknown, pending, or inconclusive labels from verified training sets |
| `R10` | Maker-checker separation | Requester cannot approve own revision/activation; distinct typed actor (`HUMAN` or scoped `SYSTEM`) + exact `target_hash` match |
| `R11` | Atomic activation | Future `effective_at` + expected version CAS; never overwrite historical decisions |
| `R12` | Server-enforced demo limits | Server-enforced session/global quotas (`API-005` bootstrap admission before active scope; 1 active session per owner) |
| `R13` | Data provenance disclosure | Every visualization discloses source, mode, period, and freshness timestamp |
| `R14` | Zero-cost boundary | Strictly `Rp0`; pause live operations on cap breach; record actual overrun separately, never discard spent compute |
| `R15` | Privacy isolation | Synthetic/authorized data only; zero PAN, CVV, or real PII; strict tenant scope boundaries |
| `R16` | Export safety | Scoped, row-bounded (`<= 1,000` public), redacted, formula-neutralized CSV/exports, audited |

---

## 4. Canonical Decision & Scoring Integrity (`R03 §14`, `§15`, `§24`)

- **Decision Actions (simulated):** `APPROVE`, `VERIFY`, `REVIEW`, `DECLINE`
- **Decision / Event Integrity Outcomes:**
  - `SCORED`: Committed transaction + same-transaction `feature_snapshot` + scoped pinned `release_bundle` + finite `p in [0, 1]` + unrounded risk band (`0<=S<30`, `30<=S<60`, `60<=S<90`, `90<=S<=100`).
  - `UNSCORED`: Committed only with known pinned compatible bundle, nullable `feature_snapshot`, and both admission/active review capacities (`p = null`, `anomaly = null`, `risk_band = null`, mandatory `REVIEW` + failure reason + alert + slot).
  - `INVALID`: Quarantine metadata only (`422`), zero transaction or decision created.
  - `PAUSED_CAPACITY` / `PAUSED_UNAVAILABLE`: Blocked event leaves committed prefix intact without cursor advance; resume explicitly via capacity release/extension (`API-008`) or stop.
- **Canonical Entity State & Disposition Enums (`R03 §15`, `§22`, `§24`):**
  - **Replay Run States (`§15`, `§22`):** `CREATED`, `RUNNING`, `PAUSED`, `PAUSED_CAPACITY`, `PAUSED_UNAVAILABLE`, `STOPPED`, `COMPLETED`, `EXPIRED`.
  - **Alert States (`§15`):** `NEW` $\to$ `ACKNOWLEDGED` $\to$ `LINKED` or `DISMISSED`.
  - **Case States (`§15`):** `OPEN` $\to$ `ASSIGNED` $\to$ `INVESTIGATING` $\to$ `PENDING_APPROVAL` $\to$ `CLOSED` or `RETURNED` (`RETURNED` / reopened `CLOSED` $\to$ `INVESTIGATING`).
  - **Case Submit Dispositions & Approval Results (`§22`, `§24`):** Submit disposition = `FRAUD`, `LEGITIMATE`, `INCONCLUSIVE`; Approval result = `APPROVED`, `RETURNED`, `REJECTED`.
  - **Label Presentation & Verified Storage Enums (`§15`, `§22`):** UI presentation `UNKNOWN` / `PENDING` $\to$ `CONFIRMED_FRAUD`, `CONFIRMED_LEGITIMATE`, `INCONCLUSIVE`; verified storage `feedback_labels.status` = `VERIFIED_FRAUD`, `VERIFIED_LEGITIMATE`, `INCONCLUSIVE`, `WITHDRAWN`.
  - **Policy Lifecycle States (`§15`):** `DRAFT` $\to$ `SUBMITTED` $\to$ `APPROVED` / `REJECTED` (`APPROVED` $\to$ `ACTIVE` $\to$ `SUPERSEDED`).
