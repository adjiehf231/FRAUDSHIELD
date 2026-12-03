# Business Requirements Document (BRD) & Product Scope — FRAUDSHIELD v1.0

> **Authoritative Source:** [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §02 & §03 (`lines 120–164`).
> **Companion Product Artifacts:** [`PRD_FRAUDSHIELD_v1.0.md`](PRD_FRAUDSHIELD_v1.0.md) (personas, routes, `P0`/`P1`/`P2` release policy, `PS01`–`PS04`, `FR-P01`) & [`SRS/SRS_FRAUDSHIELD_v1.0.md`](SRS/SRS_FRAUDSHIELD_v1.0.md) (module & functional requirements index).

---

## 1. Vision, Context & Value Proposition (`R03 §02`)

FraudShield simulates digital payment fraud risk operations end-to-end: transactions are scored upon admission, risk drivers are explained, alerts are prioritized, fraud analysts investigate and dispose cases, risk managers simulate and govern policies, and ML/data engineers monitor data quality and model lifecycle. Portfolio credibility is established strictly through verifiable end-to-end engineering proof rather than algorithm counts or unverified accuracy claims.

---

## 2. Business Requirements (`BR01`–`BR07`)

| ID | Business Requirement / Outcome | Verification / Success Evidence | Primary Linked Modules / NFRs |
|---|---|---|---|
| `BR01` | Detect suspicious transactions with timely decisions | Benchmark scoring & deterministic replay | `M01`–`M04`, `NFR02`–`NFR05` |
| `BR02` | Reduce fraud loss & unnecessary investigation burden | Financial backtest vs rule baseline & Precision@K under capacity `K` | `M04`, `M07`, `M09`–`M11` |
| `BR03` | Explain risk decisions and manage cases with accountability | Reason codes, evidence, two-actor maker-checker approval, audit trail | `M03`, `M05`–`M09`, `M11` |
| `BR04` | Reproducible models, datasets, features, and policies | Immutable manifests, temporal validation, model registry, atomic rollback | `M04`, `M05`, `M08`, `M12`–`M14`, `M16`, `NFR11`, `NFR12` |
| `BR05` | Reliable, tenant-isolated, and secure operations | Duplicate recovery, lease fencing, RLS/RBAC, negative auth tests | `M02`, `M03`, `M08`, `M09`, `M13`–`M16`, `NFR02`–`NFR07` |
| `BR06` | `Rp0` public demo with honest degraded / offline fallback UX | Measured provider budget evidence, GitHub Pages fallback snapshot, cold-start UX | `M01`, `M02`, `M16`, `NFR01`, `NFR04`, `NFR13`, `NFR14` |
| `BR07` | Professional Precision Finance UX; bilingual (`EN`/`ID`) & accessible | Design rubric (`G1 >= 90/100`), Playwright + Axe WCAG 2.2 AA (`Q14`) | `M15`, `FR-P01`, `NFR08`–`NFR10` |

---

## 3. Scope Boundary (`R03 §02` & `§03`)

- **In Scope:** Simulated card payments (`Handbook` primary simulation), mobile money (`PaySim` separate benchmark), e-commerce transactions (`IEEE-CIS` separate benchmark), behavioral/velocity indicators, and account-takeover/merchant/network risk indicators strictly when schema-supported or synthetic with explicit disclosure. All approve/verify/review/decline actions are simulated (`R01`).
- **Out of Scope:** No real core-banking connectivity, real financial transactions, PAN/CVV/real customer PII (`R15`), AML/KYC workflows, credit application underwriting, cryptocurrency fraud, or statutory/regulatory compliance claims.
- **Post-v1.0 Backlog (`P2`):** GNN, LSTM/GRU, LLM investigation copilot, and distributed stream/cluster frameworks (Flink/Spark/Airflow/Kubernetes) are strictly outside v1.0.

---

## 4. Target Stakeholders & Personas (`R03 §03`)

| Persona | Code | Job to Be Done | Primary Surfaces |
|---|---|---|---|
| Fraud Analyst | `F` | Triage relevant alerts, inspect reasons & evidence, submit case dispositions | `M02`, `M03`, `M05`, `M07`, `M08` |
| Risk Manager | `R` | Compare financial loss vs review capacity, govern policy & case approvals | `M01`, `M09`, `M10`, `M11` |
| ML & Data Engineer | `E` | Validate data quality, run experiments, govern model versions & rollbacks | `M12`, `M13`, `M14`, `M16` |
| Administrator | `A` | Manage local identity, roles, grants, and technical audit | `M15`, `M16` |
| Executive / Auditor (Viewer) | `V` | Monitor KPIs and audit logs read-only within granted entitlement | `M01`, `M11`, `M16` |
| Constrained Demo / Recruiter | `D` | Execute bounded 3–5 min guided demo and inspect engineering evidence | Guided Demo (`FR-P01`), About Project |

---

## 5. Product Success Criteria (`PS01`–`PS04` & `FR-P01` — `R03 §03`)

| ID | Measurable Criterion | Verification Gate | Current Status |
|---|---|---|---|
| `PS01` | `>= 4/5` reviewers complete `5` guided tasks unassisted; median `<= 5 min` for short path | `G1` moderated trial (min `5` reviewers) | `NOT STARTED` |
| `PS02` | Every view discloses data source, mode (`Live` / `Historical` / `Snapshot`), timestamp, and actual inference vs report | `G9` source & mode checks | `PENDING` |
| `PS03` | `100%` of primary paths complete or present an actionable degraded state | `G9` scenario E2E | `PENDING` |
| `PS04` | All published benchmarks link cleanly to immutable run IDs, manifests, and limitations | `G10` evidence audit | `PENDING` |
| `FR-P01` | Cross-cutting 7-step About + Guided Demo tour (skippable, local progress, keyboard accessible across `EN`/`ID` & themes; `T-P01`) | `G1`, `G9`, `G10` | `PENDING` |
