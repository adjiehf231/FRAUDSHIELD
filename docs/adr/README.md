# Architecture & Governance Decision Index (`ADR-01`–`ADR-19`) — FRAUDSHIELD v1.0

> **Canonical Storage Rule (`R03 §35`):** New ADRs are authored inside [`docs/adr/`](.) and linked to [`docs/memory/DECISIONS.md`](../memory/DECISIONS.md) and [`CHANGE_REQUEST_REGISTER.md`](../governance/CHANGE_REQUEST_REGISTER.md).
> **Precedence Rule (`R03 §01`):** Canonical operational tables in `R03 §14, §18, §22, §24, §28, §29, §36` govern over diagrams and legacy R01/R02 prose wherever superseded.

---

## 1. Baseline Strategic Decisions (`D01`–`D10` — `R03 §01`)

| ID | Canonical Decision | Baseline Status | Reconciled / Gate Notes |
|---|---|---|---|
| `D01` | 16 modules (`11 P0`, `5 P1`; `P2` deferred); `G0b` PoC uses **self-authored deterministic native two-tree XGBoost/LightGBM artifact without training** | Reconciled (`ADR-019`) | Closed discrepancy between `R03 §37` phrasing & `G0b Plan §03/§12` via [`ADR-019`](ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md) |
| `D02` | Dual profile: Local Full + Public Serverless with shared domain logic | Approved | Pending parity verification in `G0b`/`G5` |
| `D03` | Strictly `Rp0` recurring cost; no auto-upgrades or paid dependencies | Approved | Non-negotiable (`R14`) |
| `D04` | Handbook primary simulation; PaySim & IEEE-CIS separate benchmarks; simulator | Approved | Domain separation (`R02`) |
| `D05` | Precision Finance visual system; 3 HTML prototypes before `G1` selection; `EN` default + `ID` | Approved | Prototypes under `docs/design/prototypes/` |
| `D06` | XGBoost / LightGBM serving candidates; calibration, policy rules, and anomaly decoupled | Approved | Model governance `G4`/`G8` |
| `D07` | Supabase Auth; isolated public demo sessions; read-only master policies | Technical Design | Pending verification in `G0b`/`G2` |
| `D08` | Cloud on-demand replay; local Kafka + Redis-compatible cache + MLflow; independent GitHub Pages fallback snapshot | Approved | Pending verification in `G0b`/`G5`/`G10` |
| `D09` | Lightweight cloud inference package; Render Free fallback only if free | `G0b` Gate PoC | Open pending `G0b P1`–`P3` |
| `D10` | Point-in-time amount/labels, atomic quota reservation, feature parity, transactional outbox | Technical Design | Pending verification via `Q01`–`Q36` |

---

## 2. R01 Architectural Decisions (`ADR-01`–`ADR-08` — `R03 §01`)

| ADR ID | Decision & Rationale | Required Gate / Evidence | Canonical Definition |
|---|---|---|---|
| `ADR-01` | Dual event profile: local Kafka + cloud DB event adapter sharing canonical DB state (no cloud Kafka) | `G0`/`G5` parity & recovery | `R03 §01, §16, §17` |
| `ADR-02` | Public bounded replay, multi-resource quotas, and independent GitHub Pages static evidence | `G0`/`G10` usage & outage test | `R03 §01, §17, §36` |
| `ADR-03` | Domain-specific models; 5-stage temporal protocol; immutable release bundle | `G3`/`G4`/`G8` manifest & metrics | `R03 §01, §25, §28` |
| `ADR-04` | Anonymous demo scope; scoped scripted checker (`SANDBOX_CHECKER`) for demo; local distinct two-user maker-checker | `G2`/`G6`/`G9` negative tests | `R03 §01, §29` |
| `ADR-05` | Precision Finance UI system; mandatory `G1` prototype rubric before UI coding | `G1` signed rubric (`>= 90/100`) | `R03 §01, §32–34` |
| `ADR-06` | Supabase pooler + restricted non-`BYPASSRLS` backend DB role; API-first private operational schema (browser only Auth / bounded notification) | `G0`/`G2` DB policy tests | `R03 §01, §29–30` |
| `ADR-07` | Minimal serving dependencies; Valkey candidate local cache; exact versions locked via PoC | `G0` compatibility matrix lock | `R03 §01, §35` |
| `ADR-08` | Activation bundle pinned per replay run; immutable decisions; atomic per-event commit | `G5`/`G8` concurrency tests | `R03 §01, §18, §28` |

---

## 3. R02 Architectural Decisions (`ADR-09`–`ADR-14` — `R03 §01`)

| ADR ID | Decision & Rationale | Required Evidence | Canonical Definition |
|---|---|---|---|
| `ADR-09` | Durable per-event idempotent progress + immutable terminal response; same-key recovery applies strictly to original request payload | `Q25`, `Q26` | `R03 §01, §18, §24` |
| `ADR-10` | Interval admission budget separated from active review capacity; resume only on released slot or authorized extension (no clock jump) | `Q27`, `Q28` | `R03 §01, §14, §27` |
| `ADR-11` | Global read-only admitted research artifacts, scoped release bundle bindings, API-first private DB, explicit grants | `Q30`–`Q32` | `R03 §01, §21, §28, §29` |
| `ADR-12` | Per-operation resource vector reservation; hard `Rp0` boundary; explicit handling of provider telemetry lag | `Q34`, `G0b` | `R03 §01, §36` |
| `ADR-13` | Staged serving verification mandatory before atomic active pointer activation; pinned bundle availability guard | `Q33` | `R03 §01, §28` |
| `ADR-14` | Simulation clock advances to next eligible source event time strictly when admitted; warm-up generates no business decisions | `Q13`, `T04.1` | `R03 §01, §20` |

---

## 4. R03 Controlled Closure Decisions (`ADR-15`–`ADR-18` — `R03 §01`)

| ADR ID | Decision & Rationale | Required Evidence | Canonical Definition |
|---|---|---|---|
| `ADR-15` | Verified-unscoped bootstrap (`API-005`), typed `HUMAN` vs `SYSTEM` actor profiles, command-specific maker-checker | `Q07a/b`, `Q20a`, `Q28a/b`, `Q30a`, `Q35a` | `R03 §01, §22, §23, §29` |
| `ADR-16` | Actual resource debit decoupled from provisional reservation; monotone settlement; single ordered cross-operation lock contract | `Q34a/b`, `TN16` | `R03 §01, §18, §22, §36` |
| `ADR-17` | Separate immutable content hash, approval target record, and verified release envelope hash (non-circular binding) | `Q33a`, `Q35a` | `R03 §01, §15, §22, §28` |
| `ADR-18` | Cross-section synchronization across ERD, API contracts, state machines, named `Q` subcases, and `G0a` closure gate | `R03 §21–24`, `§37–43` | `R03 §01, §43` |

---

## 5. Post-Blueprint Standalone ADRs (`docs/adr/`)

| ADR ID | Date | Title & Scope | Status | File |
|---|---|---|---|---|
| **`ADR-019`** | `2026-12-03` | Closure of Source `S2`, Reconciliation of `D01` (No-Training Two-Tree PoC Artifact) & `ai-orchestrator` Binding (`CR-FS-2026-001`) | Accepted (Governance/Spec — `G0b` remains `HOLD`) | [`ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md`](ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md) |
