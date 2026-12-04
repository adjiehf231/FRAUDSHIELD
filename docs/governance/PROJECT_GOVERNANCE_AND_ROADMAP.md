# Project Governance Charter, RACI & Delivery Roadmap — FRAUDSHIELD v1.0

> **Authoritative Sources:** [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §01, §35, §36, §39 & §43; `ai-orchestrator` (`sdlc-playbook` §1, §5, §6 & `change-request-governance`).

---

## 1. Non-Negotiable Governance Invariants

1. **Zero Recurring Service Cost (`R14`, `D03`, `ADR-12`, `ADR-16`):** Strictly `Rp0` recurring cost. No paid tier, auto-upgrade, paid LLM API, paid template, or billable dependency.
2. **Simulated-Only Scope (`R01`, `R15`):** Simulated financial fraud risk operations only. Zero live bank integration, real PAN/CVV, real customer PII, AML/KYC, or regulatory compliance certification claims.
3. **Immutable Specification Baseline (`R03`):** `MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md` retains canonical `SHA-256: 1336cc4c19cbd3600b629aa5d0bab40dc0ae4f6456f56c663d93148279e67d45`. Operational precedence rules in `R03 §01` apply whenever narrative summaries or diagrams conflict with canonical tables (`§14`, `§18`, `§22`, `§24`, `§28`, `§29`, `§36`).
4. **Evidence-Only Gate Transitions:** No runtime gate (`G0b`–`G10`), test (`TC-*`, `Q*`, `T*`, `TN*`), or risk (`RK01`–`RK26`) may be marked `PASS` or `CLOSED` by documentation presence alone. All runtime gates require executed tool/test evidence.

---

## 2. Accountability & Enterprise RACI Matrix

In personal portfolio delivery (`R03 §02`), Product/Account Owner (`adjiehf231`) holds final human approval (**A**), while Antigravity specialist subagents execute technical authoring, verification, and adversarial audits under explicit owner authorization:

- `R` = Responsible (executes work / produces evidence)
- `A` = Accountable (final sign-off / gate decision)
- `C` = Consulted (technical or domain input)
- `V` = Verifies / Audits (independent check before gate closure)

| Activity / Gate Deliverable | Owner (`adjiehf231`) | `product-manager` | `system-analyst` | `solution-architect` | Engineering (`backend`/`frontend`/`data`/`mlops`) | QA (`test-architect`/`qa-engineer`/`qa-manual`) | Security (`security-engineer`/`privacy-reviewer`) | Release / Ops (`devops-engineer`/`release-manager`) | `quality-auditor` / `code-reviewer` |
|---|---|---|---|---|---|---|---|---|---|
| **Scope, CR & Gate Authorization (`G0b`, `G1`, Releases)** | **A** | R | C | C | I | C | C | C | **V** |
| **BRD, SRS, Business Rules & RTM** | **A** | R | R | C | I | C | C | I | **V** |
| **Architecture & ADR (`ADR-*`)** | **A** | I | C | **R** | C | C | C | C | **V** |
| **Data Model, Schema (`58` Tables) & API Contracts (`96` IDs)** | **A** | I | R | C | R (`backend`/`database`) | C | C | I | **V** |
| **UI/UX Prototypes & `G1` Selection (`>= 90/100`)** | **A** | C | I | I | R (`frontend`/`ux`) | **V** | C | I | **V** |
| **`G0b` PoC Execution (`P0`–`P7`, `E01`–`E13`)** | **A** | I | C | R | R | **V** | C | R | **V** |
| **Dataset Admission & ML Research (`G3`–`G4`)** | **A** | I | I | C | R (`data-scientist`/`mlops`) | **V** | C (`privacy-reviewer`) | I | **V** |
| **Code Implementation, Lint & Unit Tests (`Orchestrator Gate 2` / `R03 G2+`)** | **A** | I | I | C | **R** | C | I | I | **V** (`code-reviewer`) |
| **Security, Privacy, IDOR & Stress Validation (`Q01`–`Q36`)** | **A** | I | I | C | C | **R** | **R** | C | **V** |
| **Deployment, Rollback & Public Showcase (`G10`)** | **A** | I | I | C | I | C | C | **R** | **V** |

> *Gate Scale Note:* `R03` project release gates use **`G0a`, `G0b`, `G1`–`G10`**; `ai-orchestrator` internal SDLC checks use **`Gate 1`–`Gate 8`** (e.g., `Gate 2` Definition of Done, `Gate 6` safety/security). Both scales remain orthogonal and complementary.

---

## 3. Milestones, Phases & Release Gates (`R03 §39`)

Planning workload range in `R03 §39`: **`406–675` engineering hours** across Phases 0–10 (planning estimate only, not a delivery commitment; recalibrate after `G0`/`G1`). For the detailed phase breakdown and Mermaid `G0a`–`G10` dependency graph, see [`DELIVERY_ROADMAP.md`](DELIVERY_ROADMAP.md).

| Milestone | Phases | Exit Gates | Core Deliverables | Current Status |
|---|---|---|---|---|
| **Milestone 1: Core Fraud Intelligence** | `0`–`6` | `G0a`, `G0b`, `G1`, `G2`, `G3`, `G4`, `G5`, `G6` | Baseline, `G0b` no-cost PoC, `G1` prototype selection, RBAC & DB foundation (`G2`), dataset admission (`G3`), champion & parity (`G4`), P0 scoring/replay/UI (`G5`), maker-checker alerts/cases/policies/SHAP (`G6`) | `G0a` **PASS**; `G0b` **PASS (`Rp0`)**; `G1` **NOT STARTED**; `G2`–`G6` **PENDING** |
| **Milestone 2: Expert Financial Risk Operations** | `7`–`8` | `G7`, `G8` | Network graph, advanced analytics, financial simulator, ML lab (`G7`); MLOps registry, local Kafka recovery, activation rollback & observability (`G8`) | **PENDING** |
| **Milestone 3: Production-Oriented Portfolio Release** | `9`–`10` | `G9`, `G10` | Full `36` QA + `10` subcases, security, responsive/bilingual parity, defect closure (`G9`); public zero-cost inference, independent GitHub Pages static fallback, case study (`G10`) | **PENDING** |

### Mandatory Gate Dependency Rules (`R03 §39`)
- `G0a` specification review closes design blockers (`PASS` at R03 document level, 02 Dec 2026).
- `G0b` proves free-tier PoC feasibility using self-authored native two-tree deterministic artifact without training (`D01`, `ADR-019`). Requires explicit owner authorization (`OQ-G0B-001`) before touching external provider accounts.
- `G1` UI prototype selection runs **after `G0a` and `G0b`** (`>= 90/100` rubric).
- `G2` builds repo foundation, restricted DB role (`non-BYPASSRLS`), composite `scope_id` FKs, auth, migrations, CI **after `G1` & proof of architecture**.
- `G3` enforces dataset license/terms & temporal leakage guard **before** dataset training use.
- `G4` freezes champion model, calibration, immutable bundle, and rechecks actual cloud serving parity **before `G5`**.
- `G5` proves atomic scoring, pinning, quota, outbox, minimum recovery (`IS-01`–`IS-05`, `IS-09`, `Q25`–`Q29`), and capacity control **before `G6`** and any public live demo.
- `G6` covers maker-checker, cases, policies, SHAP, and label revision integrity (`Q24`, `Q35`).
- `G7` covers P1 analytics, graph, and financial simulator using versioned committed data.
- `G8` covers local Kafka/broker recovery, shadow mode, verified activation/rollback (`Q33a`), and observability.
- `G9` closes all `P0`/`P1` requirements, `Q01`–`Q36` (+10 subcases), `NFR01`–`NFR22`, security, and `0` open critical/blocking defects.
- `G10` releases publicly **only after** `Rp0` proof + actual public inference + independent GitHub Pages static showcase fallback.

---

## 4. Formal Delivery State Transitions (`change-request-governance` §2)

1. `READY_FOR_TEST`: Code merged cleanly, static lint/typecheck/unit checks pass, staged in isolated test tier.
2. `PASSED_SIT`: Automated (`Vitest`/`Pytest`/`Playwright`/`Axe`) and manual exploratory SIT pass cleanly.
3. `APPROVED_UAT`: Product Owner (`adjiehf231`) validates simulated acceptance journeys and signs off evidence.
4. `RELEASE_APPROVED`: Quality & Release gates audited; `0` open `S1`/`S2` defects; rollback runbook tested.
5. `DEPLOYED`: Live environment passes `< 30s` smoke tests with monitored telemetry and zero billable upgrades.
