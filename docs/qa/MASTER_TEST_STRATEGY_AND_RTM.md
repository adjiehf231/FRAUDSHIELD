# Master Test Strategy & Requirements Traceability Matrix (RTM) — FRAUDSHIELD v1.0

> **Authoritative Sources:** [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §38, §41, §42 (`lines 2064–2406`) & [`G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md`](G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md) (`TC-01`–`TC-39`).
> **Execution Status:** Design/specification baseline complete (`64` parent FRs, `96` API-linked child tests, `22` NFR `TN*` tests, `36` cross-cutting `Q` cases + `10` named `Q` subcases, `1` guided-tour test `T-P01`). **All application & ML runtime tests remain `NOT RUN`.**

---

## 1. Master Verification Pyramid & Test Families (`R03 §38` & STLC)

| Test Family | Scope & Tooling | Required Execution Evidence |
|---|---|---|
| Unit (`T1` Fast Path) | Domain rules, financial cost math, feature logic, metrics (`Pytest` / `Vitest`) | JUnit / TAP output + deterministic golden fixtures |
| Integration | PostgreSQL (`non-BYPASSRLS`), Valkey/Redis, Kafka KRaft, Supabase Auth, FastAPI & replay worker | Containerized test run logs |
| Contract | Event envelope versions, REST `/api/v1` OpenAPI & Zod/Pydantic error contracts | Schema contract test output |
| Data / ML | Pandera schema checks, temporal leakage guards (`R03`), feature parity, calibration, `ML-G1`–`ML-G8` | Dataset/Model cards + benchmark reports (`G3`/`G4`) |
| End-to-End (E2E) | Replay $\to$ alert $\to$ case $\to$ maker-checker $\to$ KPI & RBAC (`Playwright`) | Traces + negative auth assertions |
| Reliability | Duplicate retries, crash/kill, DLQ replay, late events, lease expiry recovery | Reconciliation counts + zero-duplicate proof |
| Performance | `k6` local (`20 TPS / 10 min`, stretch `100 TPS`) + bounded public 5-event batch | `p50`/`p95`/`p99`, offered vs committed, hardware spec |
| Security | OWASP ZAP, Trivy, Gitleaks secret scan, IDOR/pooler negative tests (own environment only) | Finding register & remediation retest |
| UI / Accessibility | Theme (`Carbon`/`Porcelain`), locale (`EN`/`ID`), responsive `320–1920` CSS px, `@axe-core/playwright` + manual keyboard | Screenshot baseline + Axe 0 violations |
| UAT | Persona journeys & simulated financial risk review | Signed simulated UAT acceptance record |

---

## 2. Cross-Cutting QA Case Catalog (`Q01`–`Q36`, All `NOT RUN` — `R03 §38`)

| ID | Scenario / Fixture | Linked Requirements | Expected Invariant |
|---|---|---|---|
| `Q01` | `20` parallel batches on same cursor | `FR02.2`, `NFR15`, `R07` | Single lease wins; contiguous commit; losers `409` |
| `Q02` | `100` retries same event/key + changed digest | `FR04.2`, `NFR05`, `R07` | Single decision/alert; original result; changed digest `409` |
| `Q03` | Process kill after DB commit before response/offset | `FR13.3`, `NFR17`, `R07` | Retry restores original result; durable inbox; no duplicates |
| `Q04` | Lease expiry while stale worker scores | `FR02.2`, `NFR15`, `R07` | Stale epoch fence rejected; safe reclaim |
| `Q05` | Model switch during active replay run | `FR14.3`, `NFR18`, `R11` | Pinned bundle honored; historical decisions untouched |
| `Q06` | Maker attempts self-approval on policy/case/model | `FR08.3`, `FR09.3`, `FR14.3`, `R10` | `403` denied; audit log entry |
| `Q07` | Two anonymous users across API, DB, Realtime & SSR cache | `FR15.2`, `NFR07`, `R15` | Zero cross-session rows, tokens, or cached responses |
| `Q08` | Session expiry mid-batch | `FR02.1`, `FR15.4`, `NFR22`, `R12` | No commits after expiry; immediate access denial |
| `Q09` | Realtime disconnect/resubscribe | `FR02.3`, `NFR20` | Exact HTTP cursor resync; no missing/duplicate rows |
| `Q10` | Quota thresholds `59/60/79/80/90/100%`, unknown/stale telemetry | `FR16.2`, `NFR01`, `NFR16`, `R14` | Clean state transitions; admission denied; static fallback available |
| `Q11` | Vercel / Supabase outage simulation | `FR01.3`, `NFR14`, `NFR20` | Independent GitHub Pages link intact; no false live claims |
| `Q12` | Tampered calibration or feature schema in bundle | `FR14.1`, `NFR18`, `R04` | Bundle rejected; prior active pointer preserved |
| `Q13` | Equal-timestamp events & future label injection | `FR04.1`, `FR12.3`, `R03`, `R09` | Zero future feature/label leakage |
| `Q14` | `EN`/`ID`, Dark/Light, `320–1920` CSS px matrix | `FR15.4`, `NFR08`–`NFR10`, `FR-P01` | Zero overflow, full localization, keyboard/focus AA, mode disclosed |
| `Q15` | Partial batch failure on event `3` of `5` | `FR02.2`, `FR13.3`, `NFR15`, `NFR19` | `1–2` committed, `3` retryable, `4–5` untouched; contiguous cursor |
| `Q16` | Scenario holdout, ablation & drift check (`R03 §38`) | `FR12.2`, `FR12.3`, `NFR11` | Independent split, fixed thresholds, limitations disclosed |
| `Q17` | Dataset/artifact license & evidence admission | `FR12.4`, `FR14.1`, `NFR11`, `NFR12` | Hashes & terms verified; uncertain redistribution blocked |
| `Q18` | Graph bounds, CSV formula export, malicious DSL rule | `FR06.2`, `FR03.3`, `FR09.1`, `NFR07` | Graph `<=200/400`; CSV formula-safe; typed DSL rejects unsafe rules |
| `Q19` | Review capacity `K=0` & mandatory overflow | `FR04.3`, `FR10.3`, `R05` | Mandatory queue/pause; never auto-approve high-risk overflow |
| `Q20` | Cleanup failure / paused provider | `FR15.4`, `FR16.2`, `NFR22` | Expiry still denies; freeze admission if backlog unsafe |
| `Q21` | Stale SHAP cache / log-odds vs probability scale mismatch | `FR05.1`, `FR05.4`, `NFR18` | Reject stale/mismatched SHAP; honest unavailable UX |
| `Q22` | KPI denominator, currency, or label maturity mismatch | `FR01.1`, `FR11.2`, `R13` | Reconciled counts, zero division guarded, no unit mixing |
| `Q23` | Rule priority tie & boundary decimal scores (`29.7`/`59.9`/`89.9`) | `FR04.3`, `FR09.1`, `R05` | Unrounded band boundaries, deterministic conflict $\to$ `REVIEW` |
| `Q24` | Case reopen & verified label correction | `FR08.3`, `FR08.4`, `R09`, `R10` | New immutable revision; history preserved; as-of eligibility enforced |
| `Q25` | Crash after orders `11–12` committed before terminal response | `FR02.2`, `FR04.2`, `NFR15`, `NFR17`, `R07` | Same-key recovery reconstructs durable prefix under new epoch |
| `Q26` | Terminal partial followed by old key vs new suffix key | `FR02.2`, `NFR15`, `R07` | Same key+diff body `409`; new key+cursor advances; old identical replays result |
| `Q27` | `K=0` mandatory review while active slots remain | `FR04.3`, `FR10.3`, `NFR20`, `R05` | `PAUSED_CAPACITY`; no clock advance; explicit extension/stop |
| `Q28` | Admission full / active full closure vs capacity extension | `FR02.1`, `FR04.3`, `NFR15`, `NFR20`, `R05` | Closure frees active only; bounded extension (`<=20`) audited |
| `Q29` | `UNSCORED` with bundle without snapshot vs `SCORED` without snapshot | `FR04.4`, `NFR19`, `R06` | `UNSCORED` valid with `REVIEW`; `SCORED` without snapshot rejected |
| `Q30` | Sandbox A targets Sandbox B binding/activation | `FR14.3`, `FR15.2`, `NFR07`, `NFR19`, `R04` | Composite FK / API guard rejects cross-scope mutation |
| `Q31` | Direct browser `SELECT` on private schema / restricted columns | `FR03.1`, `FR15.2`, `NFR07`, `R15` | DB grant denied; API field projection only |
| `Q32` | Pooled DB connection reused across scopes post-rollback | `FR15.2`, `NFR07`, `NFR15`, `R15` | Transaction-local scope context cleared cleanly (`SET LOCAL`) |
| `Q33` | Staged activation pointer vs old runtime artifact | `FR14.3`, `FR04.2`, `NFR18`, `R11` | Activation held; old active pointer intact |
| `Q34` | Concurrent SHAP/graph/export/strategy/replay near resource limit | `FR05.4`, `FR06.2`, `FR10.2`, `FR16.2`, `NFR01`, `NFR16`, `R14` | Atomic per-resource reservation blocks projected overshoot |
| `Q35` | Draft edited after submission or checker grant revoked mid-flow | `FR08.3`, `FR09.3`, `FR14.3`, `NFR07`, `R10` | Hash/revision or permission mismatch rejects approval |
| `Q36` | Expired session retaining active Realtime subscription (`R03 §38`) | `FR02.3`, `FR15.4`, `NFR22`, `R15` | Zero private notifications post-expiry; token revoked/reconnect denied or polling fallback |

### Named R03 Subcases (`10` Subcases, All `NOT RUN` — `R03 §38 lines 2121–2135`)

| Subcase / Parent | Fixture & Expected Result | Linked Requirements / Gate |
|---|---|---|
| `Q07a` / `Q07` | Fresh verified anonymous JWT without profile/scope: only `API-005` succeeds with fixed own `D` grant; operational API before commit denied | `FR02.1`, `FR15.1/2`, `API-005`, `IS-06`, `NFR07`, `R12`, `R15` / `G0b`, `G2` |
| `Q07b` / `Q07` | Two parallel bootstrap requests: same key recovers original, changed digest conflicts (`409`), distinct key gets no second active session | `FR02.1`, `API-005`, `IS-06`, `NFR15`, `R07`, `R12` / `G0b`, `G2` |
| `Q20a` / `Q20` | Fault after Auth signup / before DB commit: no scope/grant orphan, debit attempted compute, idempotent identity cleanup | `FR15.4`, `FR16.2`, `IS-06/09`, `NFR22`, `R12`, `R14` / `G0b`, `G9` |
| `Q28a` / `Q28` | Operator with `replay.control` only attempts approve/apply: `403`; local distinct `R` or scripted scoped checker required | `FR02.1`, `FR04.3`, `API-008`, `IS-03/07`, `NFR07`, `R05`, `R10` / `G5`, `G6` |
| `Q28b` / `Q28` | Two apply attempts same approval, stale version, cumulative extension `> 20`: one successful increment only, no clock advance | `FR02.1`, `FR10.3`, `API-008`, `IS-03`, `NFR15`, `R05`, `R10` / `G5` |
| `Q30a` / `Q30` | `SYSTEM` checker A attempts scope B or login/grant/global operation: denied, no pointer mutation | `FR15.2`, `FR14.3`, `IS-06/07/08`, `NFR07`, `R15` / `G2`, `G9` |
| `Q33a` / `Q33` | Content unchanged after approval; edit content or mismatch envelope/deployment/golden hash: reject activation, old pointer intact | `FR14.3`, `API-079/080`, `IS-08`, `NFR18`, `R04`, `R11` / `G4`, `G8` |
| `Q34a` / `Q34` | `R=100`/`C=140`, expiry provisional `100` then `140`, duplicate observation, `C=70`, failed attempt: record `140`/`40` overrun or `70`/`30` unused, no duplicate/refund, throttle | `FR16.2`, `IS-09`, `NFR01/16`, `R14` / `G0b`, `G9` |
| `Q34b` / `Q34` | Concurrent cleanup, late settlement, replay and capacity commands: ordered locks, bounded retry, no lost debit or duplicate effect | `FR02.2`, `FR16.2`, `IS-01/03/09`, `NFR15/17`, `R07`, `R14` / `G5`, `G9` |
| `Q35a` / `Q35` | Simulated checker attempts global `BUNDLE` approval or user supplies actor ID: reject; changed target hash/revision or revoked human grant rejects | `FR08.3`, `FR09.3`, `FR14.3`, `API-042/052/079`, `IS-07`, `NFR07/18`, `R10`, `R11` / `G6`, `G8` |

Parent `Q` passes strictly when all associated named subcases pass.

---

## 3. Requirements Traceability Matrix (`R03 §41–§42`)

| Business Driver | Module & FR Range | APIs & Child Tests | Verification & Gate |
|---|---|---|---|
| `BR01`, `BR06` | `M01` (`FR01.1`–`01.4`) | `API-001`–`API-004` / `T01.1`–`01.4` | `Q11`, `Q22` / `G5`, `G10` |
| `BR01`, `BR05`, `BR06` | `M02` (`FR02.1`–`02.4`) | `API-005`–`API-012` / `T02.1`–`02.4` | `Q01`, `Q04`, `Q07a/b`, `Q08`, `Q09`, `Q15`, `Q25`–`28`, `Q34b`, `Q36` / `G0b`, `G5`, `G10` |
| `BR01`, `BR03`, `BR05` | `M03` (`FR03.1`–`03.4`) | `API-013`–`API-019` / `T03.1`–`03.4` | `Q18`, `Q31` / `G5` |
| `BR01`, `BR02`, `BR04` | `M04` (`FR04.1`–`04.4`) | `API-020`–`API-023` / `T04.1`–`04.4` | `Q02`, `Q13`, `Q19`, `Q23`, `Q27`–`29` / `G4`, `G5` |
| `BR03`, `BR04` | `M05` (`FR05.1`–`05.4`) | `API-024`–`API-027` / `T05.1`–`05.4` | `Q21`, `Q34` / `G6` |
| `BR03` | `M06` (`FR06.1`–`06.4`) | `API-028`–`API-031` / `T06.1`–`06.4` | `Q18`, `Q34` / `G7` |
| `BR02`, `BR03` | `M07` (`FR07.1`–`07.4`) | `API-032`–`API-036` / `T07.1`–`07.4` | `Q24`, `Q28`, `Q35` (`R03 §09:404`) / `G6` |
| `BR03`–`BR05` | `M08` (`FR08.1`–`08.4`) | `API-037`–`API-045` / `T08.1`–`08.4` | `Q06`, `Q24`, `Q35`, `Q35a` / `G6` |
| `BR02`, `BR03`, `BR05` | `M09` (`FR09.1`–`09.4`) | `API-046`–`API-054` / `T09.1`–`09.4` | `Q06`, `Q18`, `Q23`, `Q35`, `Q35a` / `G6` |
| `BR02` | `M10` (`FR10.1`–`10.4`) | `API-055`–`API-060` / `T10.1`–`10.4` | `Q19`, `Q27`, `Q28b`, `Q34` / `G7` |
| `BR02`, `BR03` | `M11` (`FR11.1`–`11.4`) | `API-061`–`API-064` / `T11.1`–`11.4` | `Q22`, `T11.1`–`11.4` / `G7` |
| `BR04` | `M12` (`FR12.1`–`12.4`) | `API-065`–`API-068` / `T12.1`–`12.4` | `Q13`, `Q16`, `Q17` / `G4`, `G7` |
| `BR04`, `BR05` | `M13` (`FR13.1`–`13.4`) | `API-069`–`API-073` / `T13.1`–`13.4` | `Q03`, `Q15` / `G3`, `G8` |
| `BR04`, `BR05` | `M14` (`FR14.1`–`14.4`) | `API-074`–`API-082` / `T14.1`–`14.4` | `Q05`, `Q06`, `Q12`, `Q17`, `Q30`, `Q33`, `Q33a`, `Q35a` / `G4`, `G8` |
| `BR05`, `BR07` | `M15` (`FR15.1`–`15.4`) | `API-083`–`API-089` / `T15.1`–`15.4` | `Q07a/b`, `Q08`, `Q14`, `Q20a`, `Q30a`, `Q31`, `Q32`, `Q36` / `G0b`, `G2`, `G9` |
| `BR04`–`BR06` | `M16` (`FR16.1`–`16.4`) | `API-090`–`API-096` / `T16.1`–`16.4` | `Q10`, `Q20`, `Q34a/b` / `G0b`, `G8`–`G10` |
| `BR06`, `BR07` | `FR-P01`, `NFR01`–`22` | `T-P01`, `TN01`–`TN22` | `G0`–`G10` (`R03 §31, §41–42`) |

For exact 64-row operation-to-table and business-rule mappings, consult [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §41–§42 (`lines 2241–2406`).

---

## 4. Release Definition of Done (`R03 §42` — All Runtime Evidence Pending)

1. `G0b` no-cost PoC passed with real account/package/latency evidence (`TC-01`–`TC-39`, `AC01`–`AC12`).
2. `G1` prototype rubric selected (`>= 90/100`).
3. Dataset licenses and terms admitted cleanly (`G3`).
4. All `16` modules (`64` parent FRs, `96` API tests), guided tour (`FR-P01` / `T-P01`), `22` NFRs, `36` cross-cutting QA cases + `10` named subcases passed.
5. Measured model & operating cost evidence verified (`Rp0`, `0` billable dependencies, independent fallback intact).
6. Local recovery & activation rollback demonstrated (`Q03`, `Q25`, `Q33a`).
7. Professional bilingual (`EN`/`ID`), light/dark, WCAG 2.2 AA, responsive (`320–1920` CSS px) UI verified.
8. Zero open blocker/critical (`S1`/`S2`) defects or security findings.
9. Complete documentation (`README`, Model/Dataset Cards, Architecture, OpenAPI, QA Report, Deployment Runbook, Limitations, Demo Video, Case Study) signed with actual artifacts.
