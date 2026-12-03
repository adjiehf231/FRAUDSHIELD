# Execution Reports Archive — FRAUDSHIELD v1.0

> **Current Gate Status:** No runtime execution reports exist yet (`G0b HOLD`, `G1 NOT STARTED`, `G2`–`G10 PENDING`). Static repository/prototype checks (`scripts/verify/*.js`, `ai-orchestrator`) validate specification integrity and pre-`G1` HTML prototypes only. Reports below may ONLY be populated from real executed verification outputs (never synthetic/projected metrics).

---

## Planned Gate, SIT & UAT Reports (`R03 §39`)

| Gate / Phase | Expected Report File | Required Evidence Source | Current Status |
|---|---|---|---|
| `G0b` | `G0b_EXECUTION_REPORT.md` | `P0`–`P7`, `TC-01`–`TC-39`, `AC01`–`AC12`, `E01`–`E13` ([G0b Plan](../qa/G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md)) | **HOLD / NOT RUN** |
| `G1` | `G1_PROTOTYPE_SELECTION_REPORT.md` (or under `docs/design/`) | Moderated rubric scoring `>= 90/100` (`P-01 Carbon` vs `P-02 Porcelain` vs `P-03 Atlas`) | **NOT STARTED** |
| `G2` | `G2_FOUNDATION_GATE_REPORT.md` | Clean repo foundation, RBAC, `non-BYPASSRLS` role, composite `scope_id` FKs, migrations & CI | **PENDING** |
| `G3` | `G3_DATASET_ADMISSION_REPORT.md` | Dataset license/terms review (`Q17`), profile & temporal leakage tests (`Q13`) | **PENDING** |
| `G4` | `G4_ML_CHAMPION_PARITY_REPORT.md` | Scenario & frozen holdout (`Q16`), calibration, cost baseline & verified cloud serving parity (`Q33a`) | **PENDING** |
| `G5` | `G5_P0_SCORING_REPLAY_REPORT.md` | P0 scoring, replay (`Q01`–`Q04`, `Q25`–`Q29`), quota/capacity control & minimum recovery | **PENDING** |
| `G6` | `G6_MAKER_CHECKER_SHAP_REPORT.md` | Alerts, cases, rules, maker-checker (`Q06`, `Q24`, `Q35a`), exact SHAP (`Q21`) & audit | **PENDING** |
| `G7` | `G7_P1_OPERATIONS_VALUE_REPORT.md` | Fraud graph (`M06`), advanced analytics (`M11`), financial simulator (`M10`), ML lab (`M12`) | **PENDING** |
| `G8` | `G8_MLOPS_OBSERVABILITY_REPORT.md` | Local Kafka broker recovery, shadow mode, bundle activation/rollback (`Q33a`) & telemetry | **PENDING** |
| `G9` | `G9_SIT_SECURITY_ACCESSIBILITY_REPORT.md` | `Q01`–`Q36` (+10 subcases), `NFR01`–`NFR22`, ZAP/Trivy/Gitleaks, Playwright + Axe (`0` open `S1`/`S2`) | **PENDING** |
| `G10` | `G10_UAT_AND_PUBLIC_RELEASE_EVIDENCE.md` | Signed simulated UAT, `Rp0` meter proof (`NFR01`/`NFR16`), GitHub Pages outage test (`Q11`), case study | **PENDING** |
