# Security, Privacy, RBAC & Threat Model Specification — FRAUDSHIELD v1.0

> **Authoritative Source:** [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §29 & §30 (`lines 1628–1788`), plus `ADR-04`, `ADR-06`, `ADR-15`, `FSC-01`.
> **Privacy & Simulation Boundary (`R01`, `R15`):** Simulated financial fraud domain only. Zero real PAN, CVV, bank credentials, or real customer PII. Zero PCI-DSS, OJK, or statutory regulatory certification claims.

---

## 1. Role Groups & Coarse Permission Matrix (`R03 §29`)

Five canonical operational role groups (`A`, `R`, `F`, `E`, `V`) plus the constrained access profile **`D`** (anonymous demo sandbox profile — **not** a sixth operational role group). Zero UI-only enforcement: all checks run at FastAPI + PostgreSQL boundaries.

| Capability Area | `A` (Admin) | `R` (Risk Mgr) | `F` (Analyst) | `E` (ML/Data Eng) | `V` (Viewer/Auditor) | `D` (Demo Profile) |
|---|---|---|---|---|---|---|
| Dashboard / Aggregate | `Y` | `Y` | `Y` | `Y` | `Y` (Aggregates default) | `Own` |
| Transaction Detail | `Scope` (if entitled) | `Y` | `Y` | `Scope` | `Scope` (masked/entitled) | `Own` |
| Investigate / Submit Case | `-` | `Y` | `Y` | `-` | `-` | `Own` |
| Approve Case (`R10`) | `-` | `Y*` | `-` | `-` | `-` | `Scripted*` (`SANDBOX_CHECKER`) |
| Draft Policy | `-` | `Y` | `-` | `-` | `-` | `Own draft` |
| Approve / Activate Policy | `-` | `Y*` | `-` | `-` | `-` | `Sandbox*` (`SANDBOX_CHECKER`) |
| Train / Registry Request | `-` | `-` | `-` | `Y` | `-` | `Read` (reports) |
| Promote Model Bundle | `-` | `Y*` | `-` | `Request` | `-` | `-` (forbidden) |
| Data Pipeline / Recovery | `-` | `-` | `-` | `Y` | `-` | `Read` (status/lineage) |
| Manage User Grants | `Y` (`local`) | `-` | `-` | `-` | `-` | `-` |
| Audit Log | `Scope` | `Y` | `Scope` | `Scope` | `Scope` (auditor entitlement) | `Own` |

`*` Distinct maker-checker mandatory (`maker != checker`, verified `target_hash`). Admin `A` never inherits fraud approval rights.

---

## 2. Operation-Level Named Permissions (`R03 §29 lines 1649–1705 & 1736`)

Every permission below is necessary but not sufficient: FastAPI enforces `scope_id`, assignment/ownership, field projection, state transitions, and maker-checker guards:

| Domain | Named Permission (`Roles` -> `APIs`) | Scope & Additional Guard |
|---|---|---|
| **Analytics** | `analytics.read` (`A,D,E,F,R,V` -> `API-001..004, 061..063`), `analytics.export` (`D,E,F,R,V` -> `API-064`) | Scoped; `V` executive sees aggregates; export bounded & formula-safe |
| **Demo & Bootstrap** | `demo.create` (`Bootstrap-only` -> `API-005`), `demo.read` (`D` -> `API-006`), `demo.control` (`D` -> `API-009`) | Sole unscoped endpoint `API-005`: verified anonymous JWT only; fixed `D` grant after commit |
| **Replay & Capacity** | `replay.control` (`D,E,F,R` -> `API-007, 008`), `replay.read` (`D,E,F,R` -> `API-011, 012`), `replay.score` (`D,E,F,R` -> `API-010`), `capacity.request` (`D,F,R`), `capacity.approve` (`R` or own `D` scripted checker) | `API-008` command-specific guards: `APPLY_CAPACITY_EXTENSION` is internal server-only (`IS-03/07`); `replay.control` alone cannot approve/apply capacity |
| **Transactions & Views** | `transactions.read` (`A,D,E,F,R,V` -> `API-013`), `transactions.detail` (`A,D,E,F,R,V` -> `API-014, 016`), `transactions.export` (`D,E,F,R,V` -> `API-015`), `views.read` (`D,E,F,R,V` -> `API-018`), `views.write` (`D,E,F,R,V` -> `API-017, 019`) | Scoped field projection; no private `source_truth` exposure; bounded export |
| **Scoring & SHAP** | `engine.read` (`D,E,F,R` -> `API-020..023`), `explain.read` (`D,E,F,R,V` -> `API-024..027`) | Same scope; SHAP public `<= 1` concurrent explanation/session |
| **Graph, Alerts & Cases** | `network.read` (`D,F,R` -> `API-028..030`), `alerts.read` (`D,F,R` -> `API-032, 035`), `alerts.assign` (`D,F,R` -> `API-033`), `alerts.update` (`D,F,R` -> `API-034`), `cases.create` (`D,F,R` -> `API-036`), `cases.read` (`D,F,R` -> `API-037, 038`), `cases.update` (`D,F,R` -> `API-031, 039, 040`), `cases.submit` (`D,F,R` -> `API-041`), `cases.approve` (`D,R` -> `API-042`), `cases.reopen` (`D,R` -> `API-043`) | `F` updates assigned or allowed unassigned alerts/cases; `cases.approve` & `reopen` restricted to `R` (or scripted `D`) |
| **Labels** | `labels.read` (`D,E,F,R` -> `API-044`), `labels.verify` (`R` local only -> `API-045`) | Private released mature projection only |
| **Policies** | `policies.read` (`D,E,F,R` -> `API-046, 049`), `policies.create`/`edit`/`test`/`submit`/`approve`/`activate` (`D,R` -> `API-047, 048, 050..054`) | Demo `D` applies only to own scope draft; master policies read-only |
| **Strategy** | `strategy.read` (`D,F,R,V` -> `API-055, 059, 060`), `strategy.simulate` (`D,F,R,V` -> `API-056, 057`), `strategy.save` (`D,F,R,V` -> `API-058`) | Same scope & read/write separation |
| **Experiments, Data & MLOps** | `experiments.read` (`D,E,R,V` -> `API-066..068`), `experiments.train` (`E` local -> `API-065`), `data.read` (`A,D,E,R` -> `API-069, 070, 073`), `data.recover` (`E` local -> `API-071, 072`), `models.read` (`D,E,R,V` -> `API-074, 077, 082`), `models.register`/`shadow`/`submit` (`E` local -> `API-075, 076, 078`), `models.approve`/`promote` (`R` local -> `API-079..081`) | No public dataset upload, model hot-swap, or `SYSTEM` global `BUNDLE` approval (`Q30a`, `Q35a`) |
| **Identity & Audit** | `profile.read`/`write` (`A,D,E,F,R,V` -> `API-083, 084, 088, 089`), `users.manage` (`A` local -> `API-085..087`), `audit.read` (`A,D,E,F,R,V` -> `API-090`), `audit.export` (`A,D,R,V` -> `API-094`), `system.read` (`A,D,E,F,R,V` -> `API-091..093, 096`), `system.infra` (`A,E` local -> `API-095`) | Pooled DB role checks grants inside transaction (`SET LOCAL`) |

---

## 3. Bootstrap, Typed Principals & Private Schema Defense (`FSC-01` & `ADR-06`)

1. **Identity & Session Lifecycle (`FSC-01`):** `PRE_AUTH` $\to$ `AUTHENTICATED_UNSCOPED` (`API-005` only; verified anonymous JWT + Turnstile/CAPTCHA if available at `G0b`) $\to$ `BOOTSTRAP` (restricted global `BOOTSTRAP` actor acquires §36 lock, atomically provisions `profiles`, `scopes`, `demo_sessions`, fixed `D` grant, scoped `SANDBOX_CHECKER`) $\to$ `ACTIVE_SESSION` (`15 min` immediate access expiry; `24h` target purge) $\to$ `EXPIRED` / `FAILED`.
2. **Typed Actor Separation (`ADR-15`):**
   - `HUMAN`: maps `auth_subject` = JWT subject.
   - `SYSTEM`: `auth_subject = null`, zero password/JWT/grants (`BOOTSTRAP` global admission only; `SANDBOX_CHECKER` pinned to one active `DEMO` scope, only `simulated=true` case/policy/capacity approval, **never** global `BUNDLE` approval).
3. **Private Operational Schema (`ADR-06`, `Q31`, `Q32`):** Browser roles have zero `SELECT`/`INSERT`/`UPDATE`/`DELETE` privileges on operational tables; PostgREST operational access disabled; Realtime sends opaque scope/ID/version notifications only (falling back to capped polling if active revocation on expiry fails `Q36`). Backend connects with restricted `non-BYPASSRLS` role clearing transaction-local scope state across pooled connections.

---

## 4. Threat Model & Control Matrix (`R03 §30`)

### Core Threats & Reliability Controls
| Threat / Failure Mode | Mandatory Control | Linked Verification |
|---|---|---|
| Cross-session IDOR | RLS, composite `(scope_id, id)` FKs, verified JWT & server scope | `T15.2`, `Q07`, `Q30`–`Q32` |
| Privilege escalation | Server `role_grants` checks; typed actors; no client role claims | `T15.3`, `Q28a`, `Q30a`, `Q35a` |
| Replay / duplicate request | SHA-256 request digest, unique idempotency key, atomic lease/cursor | `T02.2`, `T04.2`, `Q01`–`Q04`, `Q25`–`Q26` |
| SQL / Rule DSL injection | Parameterized SQLAlchemy queries; typed allowlist DSL (`depth <= 3`, `<= 20` conditions, `<= 50` rules) | `T09.1`, `Q18` |
| XSS / CSV formula injection | React/output escaping, strict CSP, `= + - @` & control-char CSV sanitization | `T03.3`, `Q18`, ZAP |
| Artifact / pickle poisoning | Allowlisted immutable bundles, RFC-8785 canonical hashes, golden checks; zero untrusted pickle | `T14.1`, `Q12`, `Q33a` |
| Temporal label / feature leakage | Private `source_truth`, strict as-of `feature_state` & `available_at` checks | `T04.1`, `T12.3`, `Q13` |
| DoS / `Rp0` quota exhaustion | Bounded 5-event batch, pre-work atomic reservation (`IS-09`), fail-closed `U >= 0.8` | `T02.1`, `NFR01`, `Q10`, `Q34a/b` |
| Event loss / broker crash | Transactional outbox/inbox, bounded backoff (`1s/2s/4s`), DLQ replay, `<= 15m` restart target | `T13.3`, `Q03`, `Q15`, `TN17` |
| Stale feature / model mismatch | Bundle/deployment envelope verification; explicit `UNSCORED` / `PAUSED_*`; atomic rollback | `T04.4`, `T14.3`, `Q21`, `Q33a` |
| Log secret / label leaks | Redacted telemetry (`correlation_id` safe; zero auth headers, PII, or ground truth) | `T16.3` |
| Dependency vulnerabilities | Locked manifests, SBOM, Trivy, Gitleaks secret scan, license review | CI Release Gate (`TN21`) |

### Extended Public Cloud Threat Paths (`R03 §30`)
Covers anonymous signup farming (`Q07`/`Q20a`), cross-session SSR/HTTP cache leaks (`private, no-store` headers, `Q07`), service-role bypass (`Q07`/`Q31`), Realtime private channel revocation (`Q36`), expensive endpoint exhaustion (`Q10`/`Q34`), lease races (`TN15`), bundle mismatch (`TN18`), bounded reference-only case evidence (`T03.3`), and ground truth isolation (`Q13`).
