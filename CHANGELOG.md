# Changelog — FRAUDSHIELD v1.0

All notable specification, governance, verification, PoC, and documentation changes are recorded chronologically below. Full application build (`G2`), model training (`G3`–`G4`), and cloud deployments remain **unstarted** (`G0b` overall `HOLD` — local `P0`/`P1` PoC slices passed, `G1` `NOT STARTED`, `G2`–`G10` `PENDING`).

---

## [1.0-spec] — 2026-12-03

### Added (`G0b P0` & `P1` Local Reference Path — `Run FS-G0B-001`)
- Executed owner-authorized **`G0b P0` (`E01`, `TC-01`–`TC-02`, `Rp0`)** provider meter/billing verification (`Vercel Hobby` `1M` invocations / `100 GB-Hrs` non-Fluid duration ceiling / `4h` Fluid CPU / `100 GB` transfer; `Supabase Free` `Spend cap enabled` / `$0.00` / `11` meters `< 1%`; `GitHub Free` `2,000 Actions min/mo` / Public Pages free) plus local host `initial E02` inventory (`0` cloud provisioning).
- Implemented local **`G0b P1` (`TC-03`–`TC-07`, `0` model training, `0%` cloud)** representative inference & verification slice:
  - [`packages/domain/`](packages/domain/fraudshield_domain/scoring.py) (`scoring.py`, `canonical.py` non-circular `FSC-03` hash & CAS guards, `R03 §14` tie-break priority)
  - [`packages/features/`](packages/features/fraudshield_features/as_of.py) (point-in-time `as-of` count, DST-safe UTC normalization, `float32` bounds & prohibited label quarantine)
  - [`services/api/`](services/api/fraudshield_serving/runtime.py) (`BundleRuntime`, fail-closed FastAPI [`app.py`](services/api/fraudshield_serving/app.py), locked serving dependencies [`requirements-serving.lock.txt`](services/api/requirements-serving.lock.txt) with `xgboost-cpu==3.2.0` measured at `189.64 MiB` / `198.85 MB` Linux `cp312` wheels)
  - [`artifacts/manifests/g0b_poc_two_tree_v1/`](artifacts/manifests/g0b_poc_two_tree_v1/manifest.json) (self-authored deterministic two-tree XGBoost JSON artifact without training)
  - [`scripts/verify/verify-p1-serving.py`](scripts/verify/verify-p1-serving.py), pure-stdlib independent [`tests/ml/oracle_reference.py`](tests/ml/oracle_reference.py), and [`tests/ml/test_g0b_p1_local.py`](tests/ml/test_g0b_p1_local.py) (`26 passed, 0 failed`).

### Added (`CR-FS-2026-003` — PRD, Delivery Roadmap, Extended Architecture, API Index, G1 Rubric & Memory Sync)
- Synchronized living project memory ([`docs/memory/PROJECT_STATE.md`](docs/memory/PROJECT_STATE.md), [`docs/memory/SESSION_HANDOFF.md`](docs/memory/SESSION_HANDOFF.md)) with SHA-256 Git repository history, 33 manual `.agents/rules/` agent definitions, and current `G0a PASS` / `G0b HOLD` / `G1 NOT STARTED` baseline.
- Extracted remaining canonical `MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md` and `UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md` specification indexes:
  - [`docs/product/PRD_FRAUDSHIELD_v1.0.md`](docs/product/PRD_FRAUDSHIELD_v1.0.md) (`R03 §03`, `§05`: 6 personas, 18 routes, `P0`/`P1`/`P2` release policy, `PS01`–`PS04`, `FR-P01`)
  - [`docs/governance/DELIVERY_ROADMAP.md`](docs/governance/DELIVERY_ROADMAP.md) (`R03 §39`: Phases 0–10, Milestones 1–3, `406–675` planning hours disclaimer, `G0a`–`G10` dependency graph)
  - [`docs/architecture/SYSTEM_ARCHITECTURE_OVERVIEW.md`](docs/architecture/SYSTEM_ARCHITECTURE_OVERVIEW.md) (`R03 §04`, `§16`–`§18`: C4 boundaries, Local Full 9 Kafka topics, Public `Rp0` + GitHub Pages fallback, Tx A/B lease recovery)
  - [`docs/architecture/SECURITY_AND_THREAT_MODEL.md`](docs/architecture/SECURITY_AND_THREAT_MODEL.md) (`R03 §29`–`§30`: roles `A/R/F/E/V` + `D`, permission matrices, `FSC-01` isolation, 12 core + 9 extended threats)
  - [`docs/architecture/ML_AND_MLOPS_ARCHITECTURE.md`](docs/architecture/ML_AND_MLOPS_ARCHITECTURE.md) (`R03 §25`–`§28`: 5-stage chronological splits, 3 label domains, `ML-G1`–`ML-G8`, `PSI`, `EL`/`EC`, `SHAP`, `FSC-03`)
  - [`docs/api/API_CONTRACT_INDEX.md`](docs/api/API_CONTRACT_INDEX.md) (`R03 §23`–`§24`: `/api/v1` endpoints `API-001`–`API-096`, error/retry codes, internal services `IS-01`–`IS-14`)
  - [`docs/design/G1_REVIEW_RUBRIC_TEMPLATE.md`](docs/design/G1_REVIEW_RUBRIC_TEMPLATE.md) (`UI_UX_MASTER_SPECIFICATION §12`–`§14`: 7-dimension `>= 90/100` scorecard & `UX-T01`–`UX-T05` unexecuted template)
- Cross-linked new artifacts across `README.md`, `docs/README.md`, `docs/api/README.md`, `docs/product/BRD_FRAUDSHIELD_v1.0.md`, `docs/governance/PROJECT_GOVERNANCE_AND_ROADMAP.md`, and `scripts/verify/verify-docs.js`.

### Added (`CR-FS-2026-002` — Enterprise Documentation & Antigravity Workspace Integration)
- Added master documentation navigation map at [`docs/README.md`](docs/README.md) aligning Blueprint `R03 §35` with `ai-orchestrator` 15 mandatory enterprise documents (`sdlc-playbook`).
- Added formal governance and planning extracts grounded strictly in `MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`:
  - [`docs/governance/PROJECT_GOVERNANCE_AND_ROADMAP.md`](docs/governance/PROJECT_GOVERNANCE_AND_ROADMAP.md) (RACI, Milestones 1–3, `G0a`–`G10` gate dependencies)
  - [`docs/governance/CHANGE_REQUEST_REGISTER.md`](docs/governance/CHANGE_REQUEST_REGISTER.md) (`CR-FS-2026-001`..`002`)
  - [`docs/governance/RISK_REGISTER.md`](docs/governance/RISK_REGISTER.md) (`RK01`–`RK26`)
  - [`docs/adr/README.md`](docs/adr/README.md) (`D01`–`D10`, `ADR-01`–`ADR-19`)
  - [`docs/product/BRD_FRAUDSHIELD_v1.0.md`](docs/product/BRD_FRAUDSHIELD_v1.0.md)
  - [`docs/product/SRS/SRS_FRAUDSHIELD_v1.0.md`](docs/product/SRS/SRS_FRAUDSHIELD_v1.0.md)
  - [`docs/design/NFR/NFR_SPECIFICATION_v1.0.md`](docs/design/NFR/NFR_SPECIFICATION_v1.0.md) (`NFR01`–`NFR22` & `§36` `Rp0` caps)
  - [`docs/architecture/DATA_DICTIONARY_AND_ERD_OVERVIEW.md`](docs/architecture/DATA_DICTIONARY_AND_ERD_OVERVIEW.md) (58 canonical tables overview)
  - [`docs/qa/MASTER_TEST_STRATEGY_AND_RTM.md`](docs/qa/MASTER_TEST_STRATEGY_AND_RTM.md) (`Q01`–`Q36` + 10 subcases & RTM)
  - [`docs/qa/DEFECT_LOG.md`](docs/qa/DEFECT_LOG.md)
  - Structured stage placeholders under [`docs/reports/README.md`](docs/reports/README.md) and [`docs/operations/README.md`](docs/operations/README.md)
- Added [`scripts/verify/sync-antigravity-rules.js`](scripts/verify/sync-antigravity-rules.js) and generated 33 `trigger: manual` rule files in `.agents/rules/` so all orchestrator/specialist roles can be `@rules:`-mentioned in Antigravity IDE with zero automatic token overhead.

### Added & Changed (`CR-FS-2026-001` — Project Setup, S2/D01 Closure & Pre-G1 Remediation)
- Initialized `R03 §35` directory layout (`apps/`, `services/`, `workers/`, `packages/`, `research/`, `infra/`, `migrations/`, `tests/`, `artifacts/`, `docs/`, `scripts/verify/`).
- Integrated `AI-MASTER-ORCHESTRATOR-DEVELOPMENT` (`0822520`) at `ai-orchestrator/` bound to `PROJECT_ID: FS`, initialized `docs/memory/` (`7` indexed entries), registered workspace checks in [`orchestrator-checks.json`](orchestrator-checks.json), and deployed Antigravity plugin `universal-orchestrator`.
- Published [`docs/adr/ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md`](docs/adr/ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md) and consolidated [`docs/qa/G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md`](docs/qa/G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md), closing missing source `S2` transparently and reconciling `D01` to self-authored two-tree artifact without training in `G0b P1`.
- Remediated all 3 pre-`G1` HTML prototypes (`Atlas`, `Carbon`, `Porcelain`) and `UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md` for WCAG AA light `--muted` contrast (`#556578`), focus preservation, canonical `R03 §15/§24` state enums, 44px mobile touch targets, role/state preview simulation, and formula-safe CSV export.
- Cleaned non-Antigravity host adapters from repository root so root keeps only Antigravity & Antigravity IDE entrypoints (`AGENTS.md`, `.agents/`).

---

## [1.0-R03] — 2026-12-02 (Frozen Specification Baseline)

- Completed controlled specification closure `FSC-01`–`FSC-05` (`FS-BP-001 v1.0 R03`, `G0a PASS` at specification level only; runtime `G0b`–`G10` unexecuted).
- Preserved historical remediation records `R01` (`30` audit findings, `ADR-01`–`ADR-08`) and `R02` (`20` audit findings, `ADR-09`–`ADR-14`, `14` internal services `IS-01`–`IS-14`, `Q25`–`Q36`).
