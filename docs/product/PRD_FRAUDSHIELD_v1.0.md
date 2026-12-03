# Product Requirement Document (PRD) — FRAUDSHIELD v1.0

> **Authoritative Source:** [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §03, §05, §33 & §39 (`lines 139–164`, `217–238`).
> **Product Mode Boundary (`R01`, `R13`, `R15`):** Simulated financial fraud risk operations only. Every view discloses data source, mode (`Live simulation`, `Historical replay`, or `Offline snapshot`), period, and freshness timestamp. No fabricated accuracy or live backend claims.

---

## 1. Product Personas & Jobs-to-be-Done (`R03 §03`)

| Persona | Role Code | Job to Be Done | Primary Surface Routes |
|---|---|---|---|
| **Fraud Analyst** | `F` | Find relevant alerts, inspect calibrated probability, policy rules, SHAP reasons, and evidence; submit case dispositions | `M02`, `M03`, `M05`, `M07`, `M08` |
| **Risk Manager** | `R` | Compare financial loss vs investigation review capacity `K`; simulate policy candidates; govern distinct checker approvals | `M01`, `M09`, `M10`, `M11` |
| **ML & Data Engineer** | `E` | Validate data pipelines & leakage guards; run local experiments; register/shadow/submit models & monitor drift | `M12`, `M13`, `M14`, `M16` |
| **Administrator** | `A` | Manage local identities, scoped role grants, and system/quota health (no business approval rights) | `M15`, `M16` |
| **Executive / Auditor (Viewer)** | `V` | Inspect scoped KPIs and redacted audit exports read-only according to explicit entitlement | `M01`, `M11`, `M16` |
| **Recruiter / Reviewer (Demo)** | `D` | Complete guided portfolio demo without local setup and verify real end-to-end engineering proof | Guided Demo (`FR-P01`), About Project, isolated demo routes |

---

## 2. Core User Journey & Surface Architecture (`R03 §03` & `§05`)

**Canonical Primary Demo Flow (`3–5 minute` target usability path, not a measured claim):**
`Open Demo` $\to$ `Select Dataset / Scenario` $\to$ `Replay Transaction Batch` $\to$ `View Alert` $\to$ `Inspect Probability, Policy & Explanation` $\to$ `Investigate Case` $\to$ `Submit Disposition` $\to$ `Observe KPI Impact` $\to$ `Compare Policy Strategy` $\to$ `Inspect Model Card & Engineering Evidence`.

### Navigation Architecture (`18` Main Screens = `16` Modules + `Login` + `About Project`)
- **Workspace:** `M01` `/overview` (`P0`), `M02` `/live` (`P0`), `M03` `/transactions` (`P0`)
- **Fraud Operations:** `M04` `/engine` (`P0`), `M05` `/explainability` (`P0`), `M06` `/network` (`P1`), `M07` `/alerts` (`P0`), `M08` `/cases` (`P0`), `M09` `/policies` (`P0`)
- **Intelligence:** `M10` `/strategy` (`P1`), `M11` `/analytics` (`P1`)
- **Engineering:** `M12` `/ml-lab` (`P1`), `M13` `/data` (`P0`), `M14` `/models` (`P1`)
- **Administration:** `M15` `/access` (`P0`), `M16` `/system` (`P0`)
- **Shell Entry & Showcase:** `Login` (`/login`) & `About Project` (`/about`, hosts 7-step guided tour `FR-P01`)

---

## 3. Release Policy & Scope Phasing (`R03 §03` & `§39`)

| Tier | Policy Definition | Module / Feature Coverage | Public `Rp0` Policy |
|---|---|---|---|
| **`P0` (Core Mandatory)** | Required first; core transaction admission, scoring, explanation, alerts, cases, policies, data status, identity, quota & audit | `11` modules: `M01`–`M05`, `M07`–`M09`, `M13`, `M15`, `M16` | Full live bounded simulation or honest `UNSCORED`/`PAUSED_*`/static fallback |
| **`P1` (Expert Mandatory for v1.0)** | Required for complete v1.0 release, delivered after P0 core flows | `5` modules: `M06`, `M10`, `M11`, `M12`, `M14` | `M12`/`M14` render actual local experiment/registry reports read-only rather than fake cloud train/deploy buttons |
| **`P2` (Post-v1.0 Extension Backlog)** | Strictly outside v1.0 scope (`R03 §03, §39`) | LSTM/GRU, GNN, LLM investigation copilot, Flink/Spark/Airflow, distributed cluster | Excluded from v1.0; requires explicit post-v1.0 CR |

---

## 4. Measurable Product Success Criteria (`PS01`–`PS04` & `FR-P01`)

| ID | Measurable Product Criterion | Target Gate & Verification | Current Status |
|---|---|---|---|
| `PS01` | `>= 4/5` reviewers complete `5` guided tasks unassisted; median `<= 5 min` for short path | `G1` moderated trial (min `5` combined reviewers/roles; disclose sample size limits) | `NOT STARTED` |
| `PS02` | `100%` of task screens show source, timestamp, execution mode, and distinguish actual inference vs static report | `G9` source & mode verification | `PENDING` |
| `PS03` | `100%` of primary paths either complete cleanly or render an actionable degraded state (`UNSCORED`, `PAUSED_*`, static fallback) | `G9` scenario E2E | `PENDING` |
| `PS04` | All published benchmark figures trace cleanly to committed run IDs, manifests, and known limitations | `G10` public release evidence review | `PENDING` |
| `FR-P01` | Cross-cutting **About + Guided Demo** (`7` steps: overview, replay, inspect alert, case, compare policy, model evidence, architecture); skippable, local progress, zero privilege escalation; keyboard accessible across `EN`/`ID` & light/dark (`T-P01`) | `G1`, `G9`, `G10` (`Q14`, `Q11`) | `PENDING` |
