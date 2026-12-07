# Delivery Roadmap, Milestones & Gate Schedule — FRAUDSHIELD v1.0

> **Authoritative Source:** [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §39 (`lines 2140–2161`).
> **Workload Planning Range:** `406–675` engineering hours across Phases `0–10` (design, PoC, build, ML, QA). **This is a planning estimate only, not a delivery commitment**; recalibrate explicitly after `G0` and `G1`.

---

## 1. Milestone & Phase Breakdown (`Phases 0–10`, `R03 §39`)

| Milestone | Phase | Core Deliverables | Exit Gate | Current Status |
|---|---|---|---|---|
| **M1 — Core Fraud Intelligence** | **0** | Blueprint baseline `R03`, `ADR-01`–`ADR-19`, free provider PoC (`G0b`: `P0`–`P7`, `TC-01`–`39`, `AC01`–`12`) | `G0a` (Design) + `G0b` (Feasibility & `Rp0`) | `G0a` **PASS** (spec-only); `G0b` **PASS (`Rp0`)** |
| **M1 — Core Fraud Intelligence** | **1** | Interactive HTML prototypes (`P-01 Carbon v1.4 Frosted Bento`, `P-02 Porcelain`, `P-03 Atlas`), design system audit | `G1` selection & UX rubric | **PASS (Owner Conditional Sign-Off)** (`v1.4`: `UX-T01`–`T05` `5/5 PASS`) |
| **M1 — Core Fraud Intelligence** | **2** | Monorepo foundation (`R03 §35`), Auth/RBAC, Alembic migrations (`58` tables), `apps/web` slices A–D, CI | `G2` clean foundation, RBAC & `non-BYPASSRLS` | **PASS** (`0005` `58/58` tables + RLS, `pytest` `53 passed`) |
| **M1 — Core Fraud Intelligence** | **3** | Dataset adapters (`DS-A/B/C`), `feature_manifests`, data quality validation & baseline chronological experiments | `G3` dataset license/profile + leakage checks (`Q13`) | **PASS** (`adapters.py`, `Q13` + `quality_reports` DB verified) |
| **M1 — Core Fraud Intelligence** | **4** | Champion candidate, calibration (sigmoid/isotonic), cost baseline, immutable bundle & cloud serving parity check | `G4` frozen holdout (`ML-G1`–`G8`) + serving parity (`Q33a`) | **PASS** (`calibration.py`, `Q33a` parity, `pytest` `58 passed`) |
| **M1 — Core Fraud Intelligence** | **5** | Core scoring (`M04`), bounded/Kafka replay (`M02`), Command Center (`M01`), Transaction Explorer (`M03`), quotas | `G5` P0 E2E + atomic quota + min recovery (`IS-01..05, 09`, `Q25–29`) | **PASS** (`pytest` P0 E2E + `TC-15..25` PASS) |
| **M1 — Core Fraud Intelligence** | **6** | Alerts (`M07`), Investigation & Cases (`M08`), Policy rules (`M09`), Explainable AI (`M05`), Audit (`M16`) | `G6` two-actor maker-checker & explainability (`Q06`, `Q24`, `Q35a`) | **PASS** (`explainability.py`, `Q24`/`Q35a` + `apps/web` panel, `60` pytest PASS) |
| **M2 — Expert Financial Risk Ops** | **7** | Fraud Network graph (`M06`), Strategy Simulator (`M10`), Advanced Analytics (`M11`), ML Lab (`M12`) | `G7` P1 business value & versioned cohort evidence | **PASS** (`M06`/`M10`/`M11`/`M12` API + `apps/web` + tests PASS) |
| **M2 — Expert Financial Risk Ops** | **8** | MLOps & Model Registry (`M14`), local Kafka broker recovery, shadow scoring, verified bundle activation/rollback (`M13`/`M14`) | `G8` model governance, recovery (`<= 15 min`), telemetry | **PASS** (`M14` registry, `API-079` guard, telemetry, `62` pytest PASS) |
| **M3 — Portfolio Release (`Rp0`)** | **9** | All `64` FRs, `96` APIs, `22` NFRs, `36` QA + `10` subcases, security (`ZAP`/`Trivy`/IDOR), responsive `EN`/`ID` + Axe | `G9` full release QA & `0` open critical/blocking defects | **PASS** (`0` open `S1`/`S2`, `0006` RLS hardening, `64` pytest + `apps/web` + `v1.4` PASS) |
| **M3 — Portfolio Release (`Rp0`)** | **10** | Public `Rp0` deployment (Vercel + Supabase + optional Render Free), independent GitHub Pages static fallback, case study | `G10` `Rp0` proof + actual public inference + outage fallback (`Q11`) | **PENDING** |

---

## 2. Mandatory Gate Dependency Graph (`R03 §39`)

```mermaid
flowchart LR
    G0a["G0a: Spec Review R03 (PASS)"] --> G0b["G0b: Rp0 PoC (HOLD / NOT RUN)"]
    G0a --> G1["G1: Prototype Selection (NOT STARTED)"]
    G0b --> G1
    G1 --> G2["G2: Repo, RBAC & Schema (PENDING)"]
    G2 --> G3["G3: Dataset & Leakage (PENDING)"]
    G3 --> G4["G4: Champion & Serving Parity (PENDING)"]
    G2 --> G5["G5: P0 Scoring, Quota & Replay (PENDING)"]
    G4 --> G5
    G5 --> G6["G6: Cases, Policy & SHAP (PENDING)"]
    G6 --> G7["G7: P1 Graph, Simulator & Analytics (PENDING)"]
    G5 --> G8["G8: Local Kafka, MLOps & Rollback (PENDING)"]
    G7 --> G9["G9: Full 36 QA, Sec & UI Matrix (PENDING)"]
    G8 --> G9
    G9 --> G10["G10: Public Rp0 Release & Static Fallback (PENDING)"]
```

---

## 3. Non-Negotiable Release & Scope Controls

1. **Authorization Boundary:** `G0a PASS` certifies specification consistency only and authorizes **no** external account mutations, app source coding, model training, or cloud deployments. Explicit owner approval (`OQ-G0B-001`) is required before starting `G0b` (`P0`–`P7`).
2. **Minimum Viable Reliability (`G5` Prerequisite):** `IS-01`–`IS-05`, `IS-09`, and `Q25`–`Q29` must pass before exposing any live public demo.
3. **Zero Silent Relaxation:** If any runtime gate fails or reveals a contradiction with `R03`, halt progression (`HOLD`), open a formal `CR-FS-*` / `ADR`, and never waive `Rp0` (`R14`), security (`R15`), or data validity (`R03`, `R09`).
4. **Scope Exclusions (`P2`):** `GNN`, `LSTM/GRU`, `LLM copilot`, and distributed streaming (`Flink`/`Spark`/`Airflow`/`Kubernetes`) remain deferred post-v1.0 unless separately approved with zero-cost feasibility.
