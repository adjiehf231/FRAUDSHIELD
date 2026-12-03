# Change Request (CR) Register — FRAUDSHIELD v1.0

> **Change Control Policy (`R03 §01` & `ai-orchestrator/skills/change-request-governance`):** Every material requirement, architecture, schema, gate, or process modification uses an immutable `CR-FS-<YEAR>-<NNN>` identifier with explicit scope/cost/security/data/UI impact analysis and owner approval. Changes violating `Rp0` (`R14`) or `R03` core invariants without explicit ADR/CR approval are rejected.

---

## 1. Pre-Repository Blueprint Revisions (`R01` -> `R02` -> `R03`)

| Baseline | Date | Scope Summary | Status | Source Evidence |
|---|---|---|---|---|
| **R01** | `2026-12-02` | Initial audit remediation (`AUD-001`–`AUD-030`, `RP-01`–`RP-10`, `ADR-01`–`ADR-08`) | Superseded Archive (`SPECIFIED`) | [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §01, §43 |
| **R02** | `2026-12-02` | Audit II remediation (`AUD2-001`–`AUD2-020`, `ADR-09`–`ADR-14`, `IS-01`–`IS-14`, `Q25`–`Q36`) | Superseded Archive (`SPECIFIED`) | `MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md` §01, §43 |
| **R03** | `2026-12-02` | Controlled closure `FSC-01`–`FSC-05` (`AUD3-001`–`AUD3-010`, `ADR-15`–`ADR-18`, 10 named `Q` subcases, locked canonical specs) | **ACTIVE CANONICAL BASELINE (`G0a PASS`, spec-only)** | `MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md` (`FS-BP-001`, `SHA-256: 1336cc4c...`) |

---

## 2. Project Change Request Register (`CR-FS-*`)

| CR ID | Date | Title & Scope | Impacted Area (Cost / Security / Data / UI) | Linked ADR / Evidence | Status | Owner |
|---|---|---|---|---|---|---|
| **`CR-FS-2026-001`** | `2026-12-03` | Closure of missing source `S2`, reconciliation of `D01` (self-authored deterministic two-tree artifact without training in `G0b P1`), repo structure setup (`R03 §35`), pre-`G1` HTML prototype fixes (`Atlas`, `Carbon`, `Porcelain`), and `ai-orchestrator` Antigravity binding (`PROJECT_ID: FS`). | Cost: `Rp0` unchanged. Security/Data: preserves `R03` byte checksum (`1336cc4c...`); no runtime code/training yet. UI: light `--muted` WCAG AA `#556578` (`5.07:1` on `#E8EDF2`), prototype UI state tokens, focus retention, CSV safety, 6-state/role simulator. | [`ADR-019`](../adr/ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md), [`G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md`](../qa/G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md), `node scripts/verify/verify-docs.js`, `node scripts/verify/verify-prototypes.js` | **Accepted (Static Spec & Pre-`G1` Prototypes Checked — `G0b` Runtime Remains `HOLD`)** | `adjiehf231` |
| **`CR-FS-2026-002`** | `2026-12-03` | Enterprise documentation modularization (Tahap 1): `docs/README.md`, Governance Charter & RACI, CR Register, Full `RK01`–`RK26` Risk Register, ADR Index (`ADR-01`–`ADR-19`), BRD, SRS, NFR, ERD/Data Dictionary overview, Master Test Strategy & RTM (`Q01`–`Q36` + subcases), Defect Log, placeholder `docs/reports/` & `docs/operations/`, and root `CHANGELOG.md`; plus Antigravity `@rules:` manual agent sync (`.agents/rules/`). | Cost: `Rp0`. Preserves `R03` untouched (`1336cc4c...`). Improves gate traceability against `sdlc-playbook` §2 & `R03 §35–43`. | [`docs/README.md`](../README.md), [`scripts/verify/verify-docs.js`](../../scripts/verify/verify-docs.js), [`scripts/verify/sync-antigravity-rules.js`](../../scripts/verify/sync-antigravity-rules.js) | **Accepted (Static Spec & Doc Checks)** | `adjiehf231` |
| **`CR-FS-2026-003`** | `2026-12-03` | Extended pre-`G0b`/pre-`G1` documentation extraction & memory sync: `PRD_FRAUDSHIELD_v1.0.md`, `DELIVERY_ROADMAP.md`, `SYSTEM_ARCHITECTURE_OVERVIEW.md`, `SECURITY_AND_THREAT_MODEL.md`, `ML_AND_MLOPS_ARCHITECTURE.md`, `API_CONTRACT_INDEX.md`, `G1_REVIEW_RUBRIC_TEMPLATE.md`; plus `docs/memory/` synchronization (`PROJECT_STATE.md`, `SESSION_HANDOFF.md`) and documentation index updates. | Cost: `Rp0`. Preserves `R03` SHA-256 unchanged (`1336cc4c...`). No runtime code, ML training, or external provisioning started (`G0b HOLD`, `G1 NOT STARTED`). | [`PRD_FRAUDSHIELD_v1.0.md`](../product/PRD_FRAUDSHIELD_v1.0.md), [`DELIVERY_ROADMAP.md`](DELIVERY_ROADMAP.md), [`SECURITY_AND_THREAT_MODEL.md`](../architecture/SECURITY_AND_THREAT_MODEL.md), [`API_CONTRACT_INDEX.md`](../api/API_CONTRACT_INDEX.md), [`PROJECT_STATE.md`](../memory/PROJECT_STATE.md) | **Accepted (Static Spec & Doc Checks — `G0b` `HOLD`, `G1` `NOT STARTED`)** | `adjiehf231` |

---

## 3. 9-Stage CR Execution Checklist & Template

Every future CR follows the 9 stages in `ai-orchestrator/skills/change-request-governance/SKILL.md`:
`1. Request` $\to$ `2. Analysis (AC/BR)` $\to$ `3. Technical Review (Arch/Sec/DB)` $\to$ `4. Owner Approval` $\to$ `5. Implementation (Lint/Typecheck/Unit)` $\to$ `6. SIT` $\to$ `7. UAT` $\to$ `8. Release Gate (0 open S1/S2, Rollback)` $\to$ `9. Deployment & Smoke Verification`.

```markdown
### CR-FS-YYYY-NNN — <Title>
- **Requester / Owner:** ...
- **Target Gate / Milestone:** ...
- **Reason & Business Goal:** ...
- **Impacted Requirements / Modules:** `FR*`, `NFR*`, `R*`, `M*`
- **Blast Radius (Schema / API / Cost Rp0 / Security / UI):** ...
- **Acceptance Criteria (Given / When / Then):** ...
- **Verification Evidence (`verify-docs` / `pytest` / `vitest` / `playwright`):** ...
- **Decision (`APPROVED` / `HOLD` / `REJECTED`) & Date:** ...
```
