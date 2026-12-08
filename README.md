# FRAUDSHIELD v1.0

**Real-Time Financial Fraud Detection & Risk Intelligence Platform**  
*Detect. Understand. Investigate. Prevent.*

Enterprise-oriented personal portfolio • Zero-cost (`Rp0`) engineering • Precision Finance • Bilingual (`EN` / `ID`)

---

## Gate & Implementation Status

| Gate / Control | Status | Reference |
|---|---|---|
| `G0a` Specification Review (R03) | **PASS** (specification-only) | [`docs/architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](docs/architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) |
| `S2` & `D01` Reconciliation | **RECONCILED** (`ADR-019` / `CR-FS-2026-001`) | [`docs/adr/ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md`](docs/adr/ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md) |
| `G0b` Technical Feasibility PoC | **PASS (Local)** (`P0`–`P3` verified locally with Postgres 16 + `paysim-xgb-v1`) | [`docs/qa/G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md`](docs/qa/G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md) |
| `G1` Design Prototype Selection | **CONDITIONAL PASS** (Carbon v1.4 Frosted Bento implemented; polish tracked in `PROJECT_STATE.md`) | [`docs/design/UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md`](docs/design/UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md) |
| `G2`–`G9` Build, ML & Local QA | **IMPLEMENTED (Local)** (`apps/web`, `services/api`, `packages/domain`, `tests/ml` + `tests/integration`) | [`docs/memory/PROJECT_STATE.md`](docs/memory/PROJECT_STATE.md) |
| Recurring Service Cost Boundary | **Rp0** (no billable services or auto-upgrades) | `R14` / `ADR-12` / `ADR-16` |

---

## Authoritative Documents & Prototypes

| Category | Artifact | Description |
|---|---|---|
| **Master Blueprint** | [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](docs/architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) ([`.docx`](docs/architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.docx)) | 43 chapters, 16 modules, 64 parent FR, 96 APIs, 14 internal services, 58 tables, 22 NFR, 16 rules, 36 QA cases + 10 subcases |
| **G0b Execution Plan** | [`G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md`](docs/qa/G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md) ([`.docx`](docs/qa/G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.docx)) | Execution runbook (`P0`–`P7`), `TC-01`–`TC-39`, `AC01`–`AC12`, resource accounting (`U(r)/B(r)/c(r)`), evidence register (`E01`–`E13`) |
| **G0b Technical Feasibility Plan** | [`G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md`](docs/qa/G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md) | Reconciled `FS-G0B-PLAN-001` companion closed via `ADR-019` |
| **UI/UX Master Specification** | [`UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md`](docs/design/UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md) ([`.docx`](docs/design/UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.docx)) | Precision Finance design system, WCAG 2.2 AA tokens, 18 screen contracts, `UX-FS-001` tasks |
| **Prototype P-03 (Atlas)** | [`FRAUDSHIELD_v1.0_P_ATLAS_INTELLIGENCE_WORKSPACE.html`](docs/design/prototypes/FRAUDSHIELD_v1.0_P_ATLAS_INTELLIGENCE_WORKSPACE.html) | Investigation-first docked workspace (R03 recommended candidate, pending G1 selection) |
| **Prototype P-01 (Carbon)** | [`FRAUDSHIELD_v1.0_P_CARBON_RISK_TERMINAL.html`](docs/design/prototypes/FRAUDSHIELD_v1.0_P_CARBON_RISK_TERMINAL.html) | Dense operations console with compact vertical navigation & status rail |
| **Prototype P-02 (Porcelain)** | [`FRAUDSHIELD_v1.0_P_PORCELAIN_ANALYTICS_STUDIO.html`](docs/design/prototypes/FRAUDSHIELD_v1.0_P_PORCELAIN_ANALYTICS_STUDIO.html) | Editorial analytical workspace with horizontal chapter navigation |

---

## Repository Structure (`R03 §35` + Orchestrator)

```text
FRAUDSHIELD/
├── AGENTS.md / .agents/                  # Antigravity IDE rules (manual @rules) & skills
├── orchestrator-checks.json              # Registered workspace verification scripts
├── ai-orchestrator/                      # Adapted AI Master Orchestrator (PROJECT_CONTEXT.md -> FS)
├── apps/web/                             # Planned Next.js + TypeScript frontend (G2+)
├── services/api/                         # Planned Python FastAPI scoring & workflow authority (G2+)
├── workers/replay/                       # Planned local Kafka/outbox worker (G5/G8)
├── packages/                             # Planned shared domain, features, contracts
├── research/                             # Local ML notebooks & evaluation reports (G3/G4)
├── infra/local/                          # Planned Docker Compose (Postgres, Valkey, Kafka, MLflow)
├── migrations/                           # Planned Alembic migrations for 58 tables (G2+)
├── tests/                                # Planned unit, integration, e2e, data, ml, load suites
├── artifacts/manifests/                  # Planned release bundle & fixture manifests
├── scripts/verify/                       # Deterministic doc & prototype verification scripts
├── CHANGELOG.md                          # Specification & release changelog
└── docs/
    ├── README.md                         # Master 15+5 enterprise documentation index
    ├── adr/                              # ADR Index & standalone ADRs (ADR-01..ADR-19+)
    ├── api/                              # API Contract Index (API-001..096) & G2 OpenAPI placeholders
    ├── architecture/                     # Master Blueprint R03, System Overview, Security/Threat Model, ML/MLOps & ERD Index
    ├── design/                           # UI/UX Spec, NFR Spec, G1 Review Rubric Template & 3 HTML prototypes
    ├── governance/                       # Project Charter/RACI, Delivery Roadmap, CR Register & Risk Register (RK01..RK26)
    ├── memory/                           # Indexed living project memory (PROJECT_STATE, DECISIONS, etc.)
    ├── model-cards/                      # Model & dataset card placeholders
    ├── operations/                       # Deployment, Rollback & SOP Runbook placeholders
    ├── product/                          # Extracted BRD, PRD & SRS Index (aligned to R03)
    ├── qa/                               # G0b Master Plan, Master Test Strategy/RTM & Defect Log
    └── reports/                          # Gate, SIT & UAT execution report archive
```

---

## Local Verification & AI Master Orchestrator

All verification checks below test documentation integrity, prototype compliance, and orchestrator configuration only (zero live backend or model training):

```powershell
# 1. Verify FRAUDSHIELD docs, R03 checksum, ADR-019, and memory index
node scripts/verify/verify-docs.js

# 2. Verify all 3 HTML prototypes (WCAG AA contrast, canonical R03 enums, CSV safety, 18-screen render matrix)
node scripts/verify/verify-prototypes.js

# 3. Verify AI Master Orchestrator parity, gates, and audit
cd ai-orchestrator
npm run sync -- --check
npm run verify:gates
npm run audit
```
