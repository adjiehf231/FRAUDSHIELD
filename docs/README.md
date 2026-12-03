# Documentation Index — FRAUDSHIELD v1.0

> **Single Source of Truth (SSOT) Rule:** [`docs/architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) (`FS-BP-001 v1.0 R03`, `SHA-256: 1336cc4c19cbd3600b629aa5d0bab40dc0ae4f6456f56c663d93148279e67d45`) is the frozen authoritative specification baseline (`G0a PASS`). Modular documents under `docs/` organize, index, and govern execution across gates without altering `R03` bytes or inventing unexecuted runtime evidence.

---

## Current Gate Status

| Gate / Control | Status | Authoritative Document |
|---|---|---|
| `G0a` Specification Review (R03) | **PASS** (specification-only) | [`architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §43 |
| `S2` & `D01` Governance Closure | **RECONCILED** (`CR-FS-2026-001`) | [`adr/ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md`](adr/ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md) |
| `G0b` Technical Feasibility PoC | **HOLD** (`P0` `TC-01`–`02` & `P1` `TC-03`–`07` local `PASS`; `TC-08`–`TC-39` `NOT RUN`) | [`qa/G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md`](qa/G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md) |
| `G1` Design Prototype Selection | **NOT STARTED** (`P-01`/`P-02`/`P-03` ready) | [`design/UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md`](design/UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md) |
| `G2`–`G10` Build, ML & Public Release | **PENDING** | [`governance/PROJECT_GOVERNANCE_AND_ROADMAP.md`](governance/PROJECT_GOVERNANCE_AND_ROADMAP.md) |

---

## Enterprise 15 Mandatory System Documents + Blueprint R03 Additions

Mapped against `ai-orchestrator` (`sdlc-playbook` §2 & `change-request-governance` §3) and `R03 §35`:

| # | Artifact / Standard Document | FRAUDSHIELD Document Location | Status | Primary Source in `R03` / Plan |
|---|---|---|---|---|
| **1** | Business & Product Requirements (BRD & PRD) | [`product/BRD_FRAUDSHIELD_v1.0.md`](product/BRD_FRAUDSHIELD_v1.0.md) & [`product/PRD_FRAUDSHIELD_v1.0.md`](product/PRD_FRAUDSHIELD_v1.0.md) | Extracted & Active | `R03 §02`, `§03`, `§05` |
| **2** | System Requirements Specification (SRS) | [`product/SRS/SRS_FRAUDSHIELD_v1.0.md`](product/SRS/SRS_FRAUDSHIELD_v1.0.md) | Extracted Index | `R03 §04`–`§15`, `§18` |
| **3** | Functional & Non-Functional (NFR) Specs | [`design/NFR/NFR_SPECIFICATION_v1.0.md`](design/NFR/NFR_SPECIFICATION_v1.0.md) | Extracted & Active | `R03 §31`, `§36` |
| **4** | Architecture & Boundary Spec | [`architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) & [`architecture/SYSTEM_ARCHITECTURE_OVERVIEW.md`](architecture/SYSTEM_ARCHITECTURE_OVERVIEW.md) | Frozen Baseline (`G0a PASS`) + Extracted Overview | `R03 §04`, `§16`, `§17`, `§29`–`§30` |
| **5** | ERD & Data Dictionary (58 Tables) | [`architecture/DATA_DICTIONARY_AND_ERD_OVERVIEW.md`](architecture/DATA_DICTIONARY_AND_ERD_OVERVIEW.md) | Extracted Index | `R03 §19`–`§22` |
| **6** | API Contracts (`API-001`–`API-096`) | [`api/API_CONTRACT_INDEX.md`](api/API_CONTRACT_INDEX.md) & [`api/README.md`](api/README.md) | Extracted Catalog (OpenAPI Deferred to `G2`) | `R03 §23`–`§24` |
| **7** | UI/UX Design, Flow & Design System | [`design/UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md`](design/UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md) + [`design/G1_REVIEW_RUBRIC_TEMPLATE.md`](design/G1_REVIEW_RUBRIC_TEMPLATE.md) + [`design/prototypes/`](design/prototypes/FRAUDSHIELD_v1.0_P_ATLAS_INTELLIGENCE_WORKSPACE.html) | Available (pre-`G1` remediated; `G1` `NOT STARTED`) | `R03 §32`–`§34` |
| **8** | Test Plan, Test Cases (`Q*`, `TC-*`) & RTM | [`qa/MASTER_TEST_STRATEGY_AND_RTM.md`](qa/MASTER_TEST_STRATEGY_AND_RTM.md) & [`qa/G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md`](qa/G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md) | Extracted & Active (`NOT RUN`) | `R03 §38`, `§41`–`§42` |
| **9** | Defect & Open Ticket Log (`S1`–`S4`) | [`qa/DEFECT_LOG.md`](qa/DEFECT_LOG.md) | Initialized (`0` runtime defects) | `R03 §38` |
| **10** | Change Request (CR) Register | [`governance/CHANGE_REQUEST_REGISTER.md`](governance/CHANGE_REQUEST_REGISTER.md) | Active (`CR-FS-2026-001`..`003`) | `R03 §01`, `§43` |
| **11** | Gate, SIT & UAT Execution Reports | [`reports/README.md`](reports/README.md) | Deferred (`G0b`–`G10`) | `R03 §37`, `§39` |
| **12** | Deployment & Rollback Plan | [`operations/README.md`](operations/README.md) | Deferred (`G2`–`G10`) | `R03 §36`–`§37` |
| **13** | Release Notes & Changelog | [`CHANGELOG.md`](../CHANGELOG.md) | Active (`R01`–`CR-FS-2026-003`) | `R03 §01` |
| **14** | Runbook & Operational SOP | [`operations/README.md`](operations/README.md) | Deferred (`G5`–`G8`) | `R03 §36` |
| **15** | ADR & Technical Debt Register | [`adr/README.md`](adr/README.md) & [`memory/TECHNICAL_DEBT.md`](memory/TECHNICAL_DEBT.md) | Active (`ADR-01`–`ADR-19`) | `R03 §01`, `ADR-019` |

### Blueprint-Specific Governance & ML Artifacts (`R03`)

| Artifact | Location | Purpose | Target Gate |
|---|---|---|---|
| Project Governance Charter, RACI & Milestones | [`governance/PROJECT_GOVERNANCE_AND_ROADMAP.md`](governance/PROJECT_GOVERNANCE_AND_ROADMAP.md) | RACI accountability, `G0a`–`G10` gate dependencies, `Rp0` policy | Active (`G0a+`) |
| Standalone Delivery Roadmap & Dependency Graph | [`governance/DELIVERY_ROADMAP.md`](governance/DELIVERY_ROADMAP.md) | Phases 0–10, Milestones 1–3, `G0a`–`G10` dependency graph & planning estimate | Active (`G0a+`) |
| Full Risk Register (`RK01`–`RK26`) | [`governance/RISK_REGISTER.md`](governance/RISK_REGISTER.md) | Inherent L/I, preventive controls, contingency, residual closure criteria | Active (`G0a+`) |
| Standalone Product Requirements Document (PRD) | [`product/PRD_FRAUDSHIELD_v1.0.md`](product/PRD_FRAUDSHIELD_v1.0.md) | 6 personas, 18 routes, `P0`/`P1`/`P2` scope, `PS01`–`PS04`, `FR-P01` | `G1`, `G5`–`G10` |
| System Architecture & Deployment Topology | [`architecture/SYSTEM_ARCHITECTURE_OVERVIEW.md`](architecture/SYSTEM_ARCHITECTURE_OVERVIEW.md) | C4 boundaries, Local Full 9 Kafka topics, Public `Rp0`, Tx A/B lease recovery | `G2`, `G5`, `G8`, `G10` |
| Security, RBAC & Threat Model | [`architecture/SECURITY_AND_THREAT_MODEL.md`](architecture/SECURITY_AND_THREAT_MODEL.md) | Roles `A/R/F/E/V` + `D`, permission matrix, `FSC-01` isolation, `12+9` threats | `G2`, `G6`, `G9` |
| ML & MLOps Architecture | [`architecture/ML_AND_MLOPS_ARCHITECTURE.md`](architecture/ML_AND_MLOPS_ARCHITECTURE.md) | 5-stage chronological splits, 3 label domains, `ML-G1`–`G8`, `PSI`, `EL`/`EC`, `FSC-03` | `G3`, `G4`, `G8` |
| API Contract Index (`API-001`–`API-096`, `IS-01`–`IS-14`) | [`api/API_CONTRACT_INDEX.md`](api/API_CONTRACT_INDEX.md) | Canonical `/api/v1` endpoints, error codes, retry directives, internal services | `G2`, `G5`–`G9` |
| G1 Prototype Review Rubric Template | [`design/G1_REVIEW_RUBRIC_TEMPLATE.md`](design/G1_REVIEW_RUBRIC_TEMPLATE.md) | 7-dimension `>= 90/100` scorecard & `UX-T01`–`UX-T05` template (`NOT STARTED`) | `G1` |
| Reconciled G0b Technical Feasibility Plan | [`qa/G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md`](qa/G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md) | Consolidated `S2` companion & `D01` closure (`CR-FS-2026-001`) | `G0b` |
| Model & Dataset Cards | [`model-cards/README.md`](model-cards/README.md) | Dataset license admission (`G3`), champion calibration & cards (`G4`) | `G3`–`G4` |
| Living AI Orchestrator Memory | [`memory/index.json`](memory/index.json) | Indexed project state, decisions, questions, heuristics, risks, handoffs | Active (`FS`) |
