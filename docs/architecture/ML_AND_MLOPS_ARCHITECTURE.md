# ML Methodology, Risk Mathematics & MLOps Governance — FRAUDSHIELD v1.0

> **Authoritative Source:** [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §25–§28 (`lines 1443–1626`), plus `ADR-03`, `ADR-08`, `ADR-13`, `ADR-14`, `ADR-17`, `FSC-03`, and [`ADR-019`](../adr/ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md).
> **Experiment Status:** **NO MODEL TRAINING EXECUTED.** `G0b` (`P1`) uses a self-authored deterministic native two-tree XGBoost/LightGBM artifact without training (`D01`). Real training begins strictly at `G3`/`G4`.

---

## 1. Research, Labeling & Frozen Holdout Protocol (`R03 §25`)

- **Domain Separation (`R02`, `D04`):** Profile `DS-A` (Handbook primary simulation), `DS-B` (PaySim), and `DS-C` (IEEE-CIS) separately with adapter-specific features (`research/notebooks/`); never blind-merge incompatible sources.
- **5-Stage Chronological Protocol (Candidate split `50%` train / `15%` tune / `10%` calibration / `10%` policy / `15%` sealed final test):**
  1. Fit preprocessors, class weights, and candidate models strictly on matured training rows (`never resample before split`).
  2. Tune on rolling chronological folds with label-delay cutoffs via `AP` and capacity cost utility.
  3. Calibrate (`sigmoid` or `isotonic`) on an independent natural-prevalence chronological calibration slice.
  4. Freeze action thresholds, costs, eligible actions, and capacity `K` on an independent later policy window.
  5. Evaluate the **one sealed future holdout** once without re-tuning.
- **Three Distinct Label Domains (`R09`, `Q13`, `Q24`):**
  1. `source_truth`: private synthetic ground truth released by schedule (`available_at`).
  2. `analyst_disposition`: maker-checker case disposition (`not ground truth by default`).
  3. `verified_training_label` (`feedback_labels`): promoted only with independent verification & maturity cutoff (`VERIFIED_FRAUD`, `VERIFIED_LEGITIMATE`, `INCONCLUSIVE`, `WITHDRAWN`; inconclusive/pending/unknown/withdrawn never serve as negatives).

---

## 2. Evaluation Metrics, Promotion Gates & Drift Contract (`R03 §26`)

- **Metrics:** `Precision`, `Recall`, `FPR`, **`Average Precision (AP)`** ($\sum (R_n - R_{n-1}) P_n$, primary ranking metric, distinct from trapezoidal `PR-AUC`), `Precision@K`, `Recall@K`, `Amount-weighted recall`, `ROC-AUC` (secondary), `Brier score`, `Log loss`, and `Expected/Observed Action Cost`. Zero denominator always yields `N/A`. Zero pre-experiment arbitrary `0.90 ROC-AUC` guarantees.
- **8 Quantitative Promotion Gates (`ML-G1`–`ML-G8`, all `NOT RUN`):**
  - `ML-G1` Zero leakage assertions & quality rules pass; parity verified.
  - `ML-G2` Validation `AP >` dummy `AP` and rule baseline `AP` (with temporal block CIs).
  - `ML-G3` Policy-tune expected cost `<=` rule baseline with `slots <= K` and zero mandatory-rule violations.
  - `ML-G4` Calibration `Brier <=` constant natural-prevalence baseline.
  - `ML-G5` Frozen holdout meets thresholds pinned at `G4`.
  - `ML-G6` Warm inference `p95`, bundle size & runtime pass `NFR03`/`NFR04` & golden vectors.
  - `ML-G7` Scenario/cold-start/drift/ablation disclosure report complete (`RK02`/`RK22`).
  - `ML-G8` Signed model card, artifact license, distinct checker & rollback proof.
- **PSI Drift Contract (`R03 §26`):** Reference/current bins frozen from training reference with explicit missing/out-of-range bucket and `+0.5` smoothing per bin; minimum `200` samples and `>= 2` nonempty bins (below threshold report `INSUFFICIENT_DATA`, never `0` drift). Drift triggers human review, never autonomous retraining or promotion.

---

## 3. Financial Risk Math, Capacity `K` & `K01`–`K15` Semantics (`R03 §27`)

- **Expected Loss & Action Cost:** `RiskScore = 100 * p`; $EL_i = p_i \times A_i \times LGF_i$; $EC(a) = p \cdot C(a, F) + (1-p) \cdot C(a, L)$. Optimal action minimizes $EC(a)$ subject to mandatory safety priority (`R05`) and capacity `K`.
- **Two-Layer Capacity Guard (`ADR-10`):**
  - Interval admission budget $B(t) = \max(0, K_t + E_t - N_{\text{admitted},t} - N_{\text{reserved},t})$ (monotonic per interval; bounded extension `E` via `API-008` `CapacityCommand`, max `+20`/interval & `500`/session).
  - Run-level active concurrency $C(t) = \max(0, L - N_{\text{active}} - N_{\text{active\_reserved}})$ (released once upon case closure or authorized unlinked alert dismissal). Both `B > 0` and `C > 0` are required for `REVIEW`.
- **15 Canonical Semantic KPIs (`K01`–`K15`):** `K01` transactions, `K02` scored, `K03` high-risk rate, `K04` observed fraud, `K05` label coverage, `K06` alerts, `K07` review utilization, `K08` amount recall, `K09` SLA attainment, `K10` expected loss, `K11` policy benefit, `K12` latency, `K13` throughput, `K14` freshness, `K15` audit completeness (zero division $\to$ `N/A`; full provenance metadata).

---

## 4. Non-Circular MLOps Binding, SHAP & Activation Lifecycle (`R03 §28`, `FSC-03`)

1. **SHAP Modes:** Exact local/cached contributions keyed by `(bundle, feature_snapshot_hash, explainer_version, scale)` with additivity tolerance check; public `Rp0` bounded to `<= 1` concurrent SHAP explanation/session, returning explicit unavailable rather than substituting global importance.
2. **Non-Circular Hashes (`FSC-03`):**
   - `content_hash = SHA256(RFC-8785 canonical manifest excluding approvals, deployment evidence, status, and hash itself)`.
   - `approval.target_hash` matches exact submitted `BUNDLE` content (`content_hash`) or scoped `POLICY` target (`SANDBOX_CHECKER` never approves global `BUNDLE`).
   - `release_envelope_hash` binds canonical RFC-8785 `{scope_id, bundle_id, content_hash, approval_id, approval_target_hash, approval_result, environment, dataset_profile, deployment_ref, artifact_hash, golden_report_hash, verified_at}` (excluding the envelope hash itself and mutable pointer/status).
3. **Activation, Failure & Rollback Pipeline (`Q33`, `Q33a`):**
   `REGISTERED` $\to$ `VALIDATED` $\to$ `SHADOW_TESTED` $\to$ `APPROVED` $\to$ `STAGED` $\to$ `DEPLOYED` $\to$ `VERIFIED` (hash + golden inference + smoke) $\to$ `ACTIVE` (atomic CAS pointer swap; mismatches pause run or hold pointer without altering historical decisions). Failure/retirement transitions: `REJECTED`, `DEPLOYED` $\to$ `FAILED_DEPLOYMENT`, and `ACTIVE` $\to$ `RETIRED` $\to$ `STAGED` (via approved rollback).
