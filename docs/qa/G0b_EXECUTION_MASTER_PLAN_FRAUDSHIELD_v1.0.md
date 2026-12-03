# G0b EXECUTION MASTER PLAN
**FRAUDSHIELD v1.0**
Real-Time Financial Fraud Detection & Risk Intelligence Platform
Execution Runbook • Detailed Test Specification • Evidence & Gate Governance

**FS-G0B-EXEC-001 | Version 1.0 | 02 December 2026**
Baseline: FS-BP-001 v1.0 R03 + FS-G0B-PLAN-001 v1.0

## Decision status
| Control | Status |
|---|---|
| G0a specification | PASS — R03 focused closure |
| G0b feasibility plan | Approved by owner in discussion |
| G0b execution master plan | Prepared for review |
| G0b execution / AC01–AC12 | NOT RUN / evidence not collected |
| G0b gate | HOLD — execution and evidence pending |
| Authorization | Planning only; no coding, training, resource creation or deployment |
| Cost boundary | Rp0 incremental service charges |

**Purpose.** Panduan operasional untuk membuktikan native representative inference, security, reliability, quota accounting dan static fallback pada free-tier. Dokumen ini tidak mengubah R03 dan tidak mengesahkan release produk.

**Controlled distribution.** Internal working plan; public copy must remove credentials, account identifiers and private evidence. All tables marked NOT RUN are templates, not test results.

Precision Finance · Enterprise-oriented portfolio · EN/ID · Responsive · Light/Dark · No AI slop · No generic template

---

# 01 / Governance & scope lock
## Source precedence
R03 adalah kontrak produk; G0b Technical Feasibility Plan (PLAN) menetapkan ukuran sampel, toleransi dan batas eksperimen. Dokumen ini mengoperasionalkan keduanya dengan test ID lokal (TC-xx), bukan ID requirement baru. Jika konflik ditemukan, catat di ADR/CR; jangan memperbaiki R03 diam-diam. Owner telah menyetujui rencana dan daftar E01–E13, bukan hasil pengujian atau izin provisioning.
| Baseline | Locked scope |
|---|---|
| Product | 43 bagian, 16 modul, 64 parent FR, 96 child FR, 96 API, 14 internal services |
| Data/QA | 58 tabel, 22 NFR, 21 diagram, 36 QA + 10 subcases, 16 rules, 26 risks |
| Local | Kafka, PostgreSQL, Valkey-compatible cache, MLflow (full capabilities at downstream gates) |
| Public | Vercel Hobby + Supabase Free; Render Free conditional; GitHub Pages independent |
| UI | Precision Finance, custom page-specific layout; EN default + ID; 320–1920 CSS px; light/dark; WCAG 2.2 AA target; no AI slop/template |
| G0b only | Minimum representative path; no full application, champion training, financial integrations, final UI or production release |

## Approval and roles
| Responsibility | Owner of record |
|---|---|
| Product/account owner | Approve explicit execution, quota allocation, fallback, residual risk and final verdict |
| Engineering | Runtime, fixture, builds, infrastructure, resource observations |
| QA/security reviewer | Independent oracle, test execution/negative evidence, reconciliation and defect verification |
| Evidence custodian | Redaction, checksum, timestamps, archive, cleanup proof |

Satu orang dapat memegang peran berbeda dalam proyek pribadi; catat identitas aktual dan keterbatasan independensi. Scripted sandbox checker bukan reviewer manusia independen.

## Reading map
02 environment & preflight; 03 fixtures; 04 execution runbook; 05 detailed test cases; 06 resource measurement; 07 acceptance matrix; 08 evidence register; 09 defect/risk register; 10 stop/fallback/teardown; 11 gate assessment; 12 sources & decisions.

---

# 02 / Environment checklist — preflight
Semua baris harus diisi saat execution. Pending/unknown bukan PASS. P0 tidak boleh provisioning sebelum owner memberi izin eksplisit, eligibility dan cost boundary jelas. Evidence E01/E02 berisi tangkapan layar atau output yang disanitasi, bukan token.
| Check ID | Verification / required record | Status |
|---|---|---|
| ENV-01 | Source hashes; R03 and PLAN frozen; run ID, owner, approved dates | NOT RUN |
| ENV-02 | Owned PC: CPU/model, cores, RAM, free disk, OS/WSL2, Docker support; R03 candidate 4 cores/16GB, 32GB recommended | NOT RUN |
| ENV-03 | Python/runtime, OS/arch, dependency lock, license, clean build SHA; serving excludes training dependencies | NOT RUN |
| ENV-04 | Vercel Hobby personal/noncommercial; account/project limits, runtime, billing disabled/no paid resources | NOT RUN |
| ENV-05 | Supabase Free; DB, pooler, Auth/MAU, Storage, egress, Realtime quotas; no unrestricted service role | NOT RUN |
| ENV-06 | GitHub public repo eligibility, Pages and standard runners; artifact/build/traffic limits | NOT RUN |
| ENV-07 | Render Free only if selected: workspace hours, memory, CPU, egress, sleep, no paid add-ons | NOT RUN |
| ENV-08 | Isolated scope/project, preview access restricted, HTTPS/CORS, secret scan; fault hooks local or owner-only | NOT RUN |
| ENV-09 | Actual provider-cycle usage all projects; cutoff, stale >24h, reserve <=5% verified allowance and <=80% protection | NOT RUN |
| ENV-10 | Backup/rollback, cleanup owner, no real PII/payment connection, no hidden label exposure | NOT RUN |

## Account meter record (repeat per meter)
Provider/project: ______ | Meter/unit: ______ | L (allowance): ______ | O (usage): ______ | Cycle/reset UTC: ______ | Cutoff UTC: ______ | E/R/H: ______ | 80% cap: ______ | 5% PoC allocation: ______ | Remaining safe budget: ______ | Evidence path: ______ | Reviewer/status: ______

Planning references from approved PLAN: Vercel 4 CPU-h, 360 GB-h, 1M invocations; Supabase 500 MB DB, 5 GB uncached + 5 GB cached egress, 2M Realtime messages and 100 msg/s; Render 750 free instance-hours/workspace. These are not verified entitlements. Check package, timeout, memory, storage, Auth, transfer, CI, pool and peak limits on actual accounts.

---

# 03 / Fixture specification — model oracle
All data is self-authored synthetic; no external datasets, no training. PLAN §05–07 defines a deterministic two-tree native candidate (XGBoost or LightGBM). Native representation must be authored and loaded by actual inference engine; portable diagnostic alone cannot satisfy AC02. Freeze manifest and independent oracle before execution; hashes below are future fields, not generated artifacts.

**Oracle:** features in order [amount, prior_count_24h]; identity preprocess; A=-1 if amount <100000 else +1; B=0 if count<3 else +1; z=A+B; p=1/(1+exp(-z)); identity calibrator. S=100p unrounded. APPROVE cost=100p; DECLINE=100(1−p); VERIFY=90; REVIEW=80; mandatory REVIEW if count≥3. Bands LOW [0,30), MEDIUM [30,60), HIGH [60,90), CRITICAL [90,100]. Units arbitrary, no real fraud calibration claim.
| Vector | amount/count | z / p (display) | Expected |
|---|---|---|---|
| V01 | 99999 / 2 | -1 / .2689414214 | LOW, APPROVE |
| V02 | 100000 / 2 | 1 / .7310585786 | HIGH, DECLINE |
| V03 | 99999 / 3 | 0 / .5000000000 | MEDIUM, REVIEW if slot |
| V04 | 100000 / 3 | 2 / .8807970780 | HIGH, REVIEW if slot |
| V05 | 100000 / 3; no slot | internal z=2, p=.8807970780 | PAUSED_CAPACITY, no decision |
| V06 | negative amount | no score | INVALID quarantine |
| V07 | known bundle, inference fault | null | UNSCORED REVIEW if slot/alert; else pause |
| V08 | wrong deployed hash | no accepted score | PAUSED_UNAVAILABLE; old pointer intact |

Tolerance absolute ≤1e-6 for raw margin/probability; discrete fields exact; use full precision oracle (rounded display not comparator). Reject NaN/Inf, prohibited label fields, wrong feature order. Validate boundary amount=100000 and count=3. Test explanation additivity on raw margin if supported (AC-D1). Never label fixture output as accuracy, trained champion or real fraud probability.

Manifest template: artifact origin/license ___; engine/runtime/ABI ___; artifact SHA-256 ___; feature schema/hash ___; preprocess/calibrator ___; policy/profile ___; golden file/hash ___; content hash ___; approval ref ___; envelope/deployment hash ___; reviewer ___ (all pending).

---

# 03 / Fixture specification — replay & identity
## Deterministic proposed instantiation (PLAN extension)
T01 uses reference t=2026-01-02T12:00:00Z (synthetic). Customer A history: t−24h at order 7; t−23h at 8; t−1h at 9; t at 10. Event order 11 at t: count=3 (8,9,10); current event 11 excluded; order 12 at same t then count=4 if 11 committed. A verified historical label scheduled t+1h is unavailable at t and only becomes eligible under canonical simulation clock. Test two profiles independently; no blending datasets. This concretizes PLAN T01; freeze before test.

For F-R01–05, reset isolated run to cursor=10; source orders 11–15 immutable, distinct synthetic customer IDs (one per event), no warm-up history; each amount=99999, count=0, valid unit IDR, ordered timestamps t+1…5s. Oracle z=-1; LOW/APPROVE for all; no alert expected unless a fault explicitly creates UNSCORED/REVIEW. A separate benchmark scenario uses 150 distinct synthetic customers with same amount/count; prevents review-capacity bias. Preserve run-specific unique IDs and never fabricate counters.
| Fixture | Setup / expected result |
|---|---|
| F-B01 | A verified anonymous subject without scope; only API-005 eligible; one profile/scope/session/fixed D grant/checker |
| F-B02 | Parallel same key/different digest/new key; same result or in-progress; conflicts; one active session |
| F-B03 | Auth created, abort before DB commit; zero orphan entitlement; actual/provisional debit; separate cleanup |
| F-R01 | Orders 11–15; cursor 15, five commits; one effect per order |
| F-R02 | Fault 13; 11–12 committed, 13 retryable, 14–15 not attempted; cursor 12 |
| F-R03 | Crash before terminal response after prefix 11–12; original key recovered, higher fence |
| F-R04 | Terminal partial; old changed digest 409; new key cursor 12; original response immutable |
| F-R05 | Expired lease (30s initial) or session; stale worker no business commit; debit resource |
| F-C01 | K=0, active slot available, mandatory review; pause, no cursor/clock advance |

Synthetic subjects A/B, expired C, local HUMAN maker/checker distinct; scope-bound non-login SYSTEM checker A; global purpose-bound bootstrap actor. No real accounts/PAN/CVV or secrets in fixture. Record actual JWT only in secure ephemeral runtime; never in evidence. Registered scenario/source manifests and IDs supplied by server; client cannot provide raw transactions, labels or privileged actors.

---

# 03 / Fixture specification — accounting & reset
| Fixture | Initial state / sequence | Independent expected oracle |
|---|---|---|
| F-A01 | R=100, settle C=140; duplicate same revision | used +140, reserved −100; overrun 40; unused 0; duplicate Δ0 |
| F-A02 | R=100, expiry unknown, provisional 100, late C=140 | used +100 then +40; release once; old epoch cannot mutate business |
| F-A03 | R=100, settle C=70; separate failed unknown attempt | used +70, release 100; unused 30; unknown debit conservative R or known larger |
| F-A04 | Synthetic cap L=1000; O=790, E=0, R=0; new costly reserve 10 | projected 800/1000=80%; 429; no new costly work; actual admission overhead still booked |
| F-A04b | Same synthetic L=1000; O=780; two concurrent costly reserve 15 each | assuming no other debit before arbitration, one may reserve (795), other denied (810); account for admission overhead; no double booking |

Synthetic units (e.g. CPU-ms) are not real provider quotas. Use controlled low limits, no deliberate quota exhaustion. Global and scoped counters record same consumption at different aggregation levels; never sum as twice the provider use. For gauge/peak resource, use actual current stock/pending increments, not lifetime debit.

## Fixture lifecycle checklist
1. Freeze fixture ID/version, registered source manifest/order, expected state, seed if applicable, artifact/profile hashes and independent oracle.
2. Capture before-state scoped rows, cursor/version/fence, capacity counters, quota windows, clock and correlation IDs. Reset only isolated synthetic state; never reset provider meters or delete evidence.
3. Apply one stimulus; inspect API response + independent DB/ledger counts. Record fault timing; use local owner-only test hooks, not public fault switches.
4. Capture after-state, expected vs actual, exact errors/versions, attempt ledger and cost delta; preserve failed attempts. Redact before publication.
5. Restore isolated test scope or terminate safely; reconcile pending reservations. Run dependent regression on changed artifact/runtime/adapter.

**Fixture manifest template**
| Field | Fill at execution |
|---|---|
| Fixture ID / version / scenario / scope | __________________ |
| Ordered events / warm-up / release schedule hash | __________________ |
| Initial state / expected row counts / expected cursor | __________________ |
| Bundle content / envelope / runtime SHA | __________________ |
| Oracle location + independent reviewer | __________________ |
| Reset/cleanup evidence / restrictions | __________________ |
All fixture values above are expected specification only. No model artifact or test data has been instantiated.

---

# 04 / Execution runbook — local entry
Run only after explicit owner authorization in a later step. Execute P0→P7; each checkpoint records GO/HOLD and evidence. Local failure blocks cloud escalation if mandatory. All stages NOT RUN. Do not confuse these stage IDs with product priority P0/P1 or G0a/G0b.
## P0 — Authorization & free-tier preflight
Entry: approved R03/PLAN; owner approval of this execution scope and account use (pending). Verify file hashes, ENV-01–10, source discrepancy D01, provider actual billing/limits, safe budget and isolated test project. Confirm no payment method/upgrade/trial required; if uncertainty, STOP. Assign run ID and record owner/roles, selected provider, resource allocation and cleanup window. No resources created before entry PASS.
Exit: TC-01–02 PASS, E01 + initial E02 inventory, signed phase allocation. Owner GO to P1 only.
## P1 — Local reference & representative artifact
Entry: P0 GO; existing machine sufficient. Future engineering: lock runtime and serving dependencies; prepare isolated minimal DB schema slice and clean build. Author native two-tree artifact without training, freeze golden oracle separately. Confirm licenses, hashes, ordered features, calibration, policy and content/approval/envelope separation; run local V01–V08 and temporal fixtures. Record build output, exact dependency versions, memory/package headroom, error paths. No unadmitted data or cloud deploy.
Exit: TC-03–07; E02/E03/E04 local evidence. If native authoring infeasible, preliminary portable diagnostic may be recorded but AC02 remains HOLD; no implicit permission to train.
## P2 — Local security, replay & accounting
Entry: P1 mandatory checks pass. Set up restricted roles, private operational schema, transaction-local context, synthetic scope/bootstrap and ledger. Run TC-08–28; verify auth, parallel same-cursor 20-way and 100 duplicate retries, stale fence, partial and crash recovery, capacity approvals, conditional integrity, overrun and ordered locks. Local tests can use synthetic low budgets and controlled faults. No DB locks across inference/provider calls.
Exit: E05/E06/E07 local evidence, no unresolved mandatory defect, approved cloud test subset and measured allocation. QA confirms result matrix; owner GO to P3. Do not infer full Kafka/MLOps or final load coverage.

---

# 04 / Execution runbook — cloud and closure
## P3 — Free cloud serving candidate
Entry: local mandatory checks pass, recheck E01 including actual free account and remaining safe budget. With future authorization, create isolated minimal preview on Vercel Hobby + Supabase Free. Pin same artifact/build; verify package limits, runtime/ABI, HTTPS, pool mode and restricted path. Actual native inference and manifest mismatch test (TC-29). Use ≤5 smoke batches; count against all caps. E08 + E04 cloud evidence. No paid fallback; if unavailable use ladder in §10.
## P4 — Cloud security & reliability
Repeat representative bounded subset of TC-08–28 using two/three own scopes and authorized safe faults, not full 20-way/100 retries. TC-30 records exact subset, environment, results and any unsupported fault method. Validate bootstrap, cross-scope/private DB, pool, expiry + Realtime/poll, partial/interrupted recovery, capacity and settlement. No public fault hooks. ≤20 additional public batches (≤100 offered events); stop on any leak or incorrect commit. E05–E07 cloud updates.
## P5 — Measured resource envelope
Run TC-31–34: 30 successful five-event warm batches, cold target five natural/legitimate observations, probe each enabled operation, reconcile provider meters and calculate caps. No artificial keepalive. Use daily/phase budget and record failures separately. AC-D1/D2 diagnostics TC-35–36 if permitted; disable unmeasured nonessential operation and record owner-approved deferral. E07/E09/E10; HOLD if mandatory live path cannot be measured or safe envelope insufficient.
## P6 — Independent static showcase
TC-37: publish sanitized actual evidence only after future permission, from GitHub Pages with direct URL independent of Vercel/Supabase. Block primary network in controlled test, check static page, timestamp and mode, no API dependency or fake live values. E11. Not a production launch.
## P7 — Teardown and verdict
TC-38–39: stop admission, settle, revoke, purge synthetic data with FK-safe order, owner-approved removal of unused resources, final billing/usage verification. Review E01–E13, AC01–12, defects, risk, and diagnostic deferrals. E13 cleanup precedes final E12 signed verdict. If meter lag or missing evidence, HOLD pending reconciliation. G1 only after owner signs PASS. No further application development implied.

Phase sign-off template (repeat): P__ | Run ___ | Entry proof ___ | Allocation ___ | Cases ___ | Evidence ___ | Defects ___ | GO/HOLD ___ | Reviewer ___ | Owner/date UTC ___ | Next authorized action ___

---

# 05 / Detailed test cases — TC-01 to TC-03
All test cases are planned (NOT RUN). Each run records actual result, request/run ID, build and fixture hashes, UTC, evidence path, reviewer and defect ID.

## TC-01 — Provider eligibility & no-charge boundary
**Environment / trace:** P0 / account review | AC01; NFR01/R14; E01

**Precondition / input:** ENV-01,04–07; owner consent to inspect accounts.

**Steps:** Verify plan/terms for each used provider, payment/upgrade/trial state, actual account-wide usage and applicable region/runtime limits; capture dashboard with time and cycle.

**Expected:** Every selected provider is free/eligible; no paid activation or mandatory charge. Unknown meter/charge/eligibility = HOLD before provisioning.

**Evidence:** Redacted plan screenshots, official URLs, meter register, owner decision. | **Actual:** ______ | **Status:** NOT RUN

## TC-02 — Phase budget and admission preflight
**Environment / trace:** P0 / account review | AC01/10; NFR01/16, IS-09; E01/E10

**Precondition / input:** ENV-09; actual O/E/R/H and L; cost units per meter.

**Steps:** Calculate 80% safe budget and ≤5% PoC allocation; check all shared projects, gauges/peaks; allocate per phase; simulate unknown/stale cutoff.

**Expected:** No allocated phase exceeds smaller verified allowance; stale >24h/unknown denies heavy workload. No actual usage claimed from illustrative values.

**Evidence:** Meter worksheet, allocation approvals, timestamp and remaining budget. | **Actual:** ______ | **Status:** NOT RUN

## TC-03 — Clean serving environment & package
**Environment / trace:** P1 / local | AC02; NFR18/21; E02

**Precondition / input:** ENV-02/03; source hash, owned CPU/disk.

**Steps:** Record actual versions/ABI and lock; clean restore/build, import target engine and measure package/startup/RSS. Scan licenses/secrets/dependencies; compare effective provider limits.

**Expected:** Reproducible load/build, no mandatory paid dep, fit limits and proposed ≤80% size/memory guard where measurable. Failed candidate blocks cloud.

**Evidence:** Hardware inventory, lock/hash, build/import logs, package byte size, scan output. | **Actual:** ______ | **Status:** NOT RUN

---

# 05 / Detailed test cases — TC-04 to TC-06
All test cases are planned (NOT RUN). Each run records actual result, request/run ID, build and fixture hashes, UTC, evidence path, reviewer and defect ID.

## TC-04 — Artifact manifest & independent oracle
**Environment / trace:** P1 / local | AC02/03; R02/R04, NFR18; E03/E04

**Precondition / input:** V01–08, fixture manifest; legal self-authored native tree artifact.

**Steps:** Freeze independent oracle before runtime; verify artifact SHA, ordered features, calibrator, policy, runtime; calculate content hash, approval record and envelope separately.

**Expected:** No training or external source; approved content hash unchanged by approval; native representation exact; no global promotion. Portable diagnostic only ≠ AC02.

**Evidence:** Manifest, provenance/license, independent expected table and hashes. | **Actual:** ______ | **Status:** NOT RUN

## TC-05 — Golden scoring and policy parity
**Environment / trace:** P1 / local; repeat P3 cloud | AC03; NFR18/19, R05/06; E04/E08

**Precondition / input:** V01–V05; slot available except V05; pinned fixture bundle.

**Steps:** Load actual serialized artifact; run all vectors, capture raw margins/probabilities/bands/action, compare independent full precision oracle.

**Expected:** V01–04 numeric absolute error ≤1e-6; exact bands/actions; V05 pause, zero decision for blocked order, no clock/cursor advance.

**Evidence:** Actual vs expected vector log with artifact/runtime hash and slot/cursor checks. | **Actual:** ______ | **Status:** NOT RUN

## TC-06 — Invalid feature & temporal parity
**Environment / trace:** P1 / local; representative P3/P4 | AC03/08; Q13/Q29, R03/R09, IS-02; E04/E06

**Precondition / input:** V06, T01, two distinct profiles; malformed numeric/future label.

**Steps:** Try negative amount, NaN/Inf and label input; compare offline/online as-of order 11/12; test exact lower 24h boundary and t+1h release.

**Expected:** Invalid quarantined, no valid tx/decision; current and future label excluded; counts 3/4 if prior committed; no cross-profile state.

**Evidence:** Input/reject log, feature snapshot hashes, expected counts and clock/label proof. | **Actual:** ______ | **Status:** NOT RUN

---

# 05 / Detailed test cases — TC-07 to TC-09
All test cases are planned (NOT RUN). Each run records actual result, request/run ID, build and fixture hashes, UTC, evidence path, reviewer and defect ID.

## TC-07 — Tampered manifest, deployed mismatch & pinning
**Environment / trace:** P1 / local; repeat P3 | AC03; Q05/Q12/Q33/Q33a, IS-08; E04

**Precondition / input:** V08; valid prior pointer, changed feature/calibrator/content/deployment hash.

**Steps:** Attempt activation of wrong content/envelope or old runtime; check hash mismatch, compare original pointer; run pinned fixture under mismatch.

**Expected:** Activation denied, old pointer unchanged; PAUSED_UNAVAILABLE, no fabricated score; approved content immutable. Full model lifecycle deferred.

**Evidence:** Hash comparison, activation/rejection and pointer before/after. | **Actual:** ______ | **Status:** NOT RUN

## TC-08 — First anonymous session and token denial
**Environment / trace:** P2 / local; repeat P4 | AC05; Q07a, API-005, IS-06; E05

**Precondition / input:** F-B01; valid fresh anonymous A, expired/invalid/non-anonymous JWT variants.

**Steps:** Call operational read before bootstrap; POST /demo/sessions with registered scenario and key; attempt invalid/expired JWT/non-anon/forged role/scope.

**Expected:** Pre-bootstrap operational denied; valid 201 fixed D scope/grant/checker; invalid JWT 401, non-anon/admission 403, no client privilege.

**Evidence:** Redacted requests/status, row counts and grant projection. | **Actual:** ______ | **Status:** NOT RUN

## TC-09 — Concurrent bootstrap & immutable original
**Environment / trace:** P2 / local; bounded P4 | AC05; Q07b, R07/R12, API-005; E05

**Precondition / input:** F-B02; two simultaneous requests from A, same key, different digest, distinct key.

**Steps:** Run same-key pair then recover terminal; change scenario with same key; try new key while active. Check one active owner constraint.

**Expected:** 201 one create; 200 original while active or 409 REQUEST_IN_PROGRESS then recovery; 409 IDEMPOTENCY_CONFLICT and ACTIVE_SESSION_EXISTS. One active scope.

**Evidence:** Request IDs/digest, response equivalence, profile/grant counts. | **Actual:** ______ | **Status:** NOT RUN

---

# 05 / Detailed test cases — TC-10 to TC-12
All test cases are planned (NOT RUN). Each run records actual result, request/run ID, build and fixture hashes, UTC, evidence path, reviewer and defect ID.

## TC-10 — Bootstrap abort & orphan cleanup
**Environment / trace:** P2 / local; bounded P4 if safe | AC05/09; Q20a, IS-06/09, NFR22; E05/E07

**Precondition / input:** F-B03; controlled fault before DB commit after Auth signup.

**Steps:** Inject authorized fault; inspect atomic rollback; settle compute; invoke restricted cleanup twice; simulate cleanup backlog.

**Expected:** No orphan scope/grant; debit actual/conservative attempt; cleanup idempotent; admission freezes if backlog exceeds approved limit; no SLA claim while paused.

**Evidence:** Before/after Auth/DB records, settlement and cleanup logs. | **Actual:** ______ | **Status:** NOT RUN

## TC-11 — Cross-scope, direct DB & cache isolation
**Environment / trace:** P2 / local; repeat P4 | AC06; Q07/Q30/Q31, R15/NFR07; E05

**Precondition / input:** A/B active, B opaque IDs/bundle/export; restricted browser access.

**Steps:** As A request B details/export/binding; test direct PostgREST SELECT/write private table; compare cached SSR responses and allowed fields.

**Expected:** 403/404 per contract; DB grants deny; no B row/hidden labels/token; no-store private cache; no pointer change.

**Evidence:** Redacted requests, actual restricted-role grant results, response headers. | **Actual:** ______ | **Status:** NOT RUN

## TC-12 — Pool context commit/rollback reuse
**Environment / trace:** P2 / local; repeat P4 | AC06; Q32, NFR07/15, R15; E05

**Precondition / input:** Actual chosen pool mode, restricted non-BYPASSRLS role; A/B.

**Steps:** Set transaction-local A context; commit then reuse connection for B; repeat rollback/error; check prepared-statement compatibility, connections.

**Expected:** No prior context leak, B context set anew; only B scope visible; pool under verified cap; no service-role normal request.

**Evidence:** Connection reuse IDs, role attributes, grants, result counts, max slots. | **Actual:** ______ | **Status:** NOT RUN

---

# 05 / Detailed test cases — TC-13 to TC-15
All test cases are planned (NOT RUN). Each run records actual result, request/run ID, build and fixture hashes, UTC, evidence path, reviewer and defect ID.

## TC-13 — System actor and approval spoof
**Environment / trace:** P2 / local; bounded P4 | AC06/08; Q06/Q30a/Q35a, IS-06/07/08; E05/E06

**Precondition / input:** A SYSTEM checker non-login, local distinct HUMAN maker/checker.

**Steps:** Attempt login/grant to SYSTEM; submit actor ID, self-approve, revoked checker and global/cross-scope BUNDLE approval; change target hash.

**Expected:** Denied (403 or hash conflict 409 as applicable); no mutation/pointer; legitimate scoped script simulated only; actual local humans distinct.

**Evidence:** Actor type/grants, target hash, audit denial, prior pointer. | **Actual:** ______ | **Status:** NOT RUN

## TC-14 — Expiry, notification & polling fallback
**Environment / trace:** P2 / local; repeat P4 | AC06; Q08/Q09/Q36, IS-10, NFR22; E05

**Precondition / input:** Expired C, live A/B scoped subscriptions or polling; bounded cursor.

**Steps:** Expire/revoke A mid subscription; attempt resubscribe/read. Disconnect/reconnect B and resync cursor. If cannot prove Realtime revoke, disable it and repeat polling ≥5s.

**Expected:** No further private A notification; denied expired access; resync exact/no dup; polling uses scoped auth, no residual channel and measured overhead.

**Evidence:** Event timeline, revocation test or polling proof, response codes. | **Actual:** ______ | **Status:** NOT RUN

## TC-15 — Ordered five-event batch & reconciliation
**Environment / trace:** P2 / local; repeat P4 | AC07; F-R01, API-007/010/011/012, IS-01/02/04; E06

**Precondition / input:** Cursor 10, valid registered orders 11–15, known fixture hash.

**Steps:** Start via API-007; POST batch size5 expected_cursor10; inspect results and API read/status; reconcile DB rows with independent ledger; disconnect/resync.

**Expected:** Five ordered SCORED APPROVE, cursor15, five unique decisions/required snapshots/audit/outbox, no alert for this fixture, no duplicate on resync.

**Evidence:** Request/response, row IDs/counts, cursor and ledger reconciliation. | **Actual:** ______ | **Status:** NOT RUN

---

# 05 / Detailed test cases — TC-16 to TC-18
All test cases are planned (NOT RUN). Each run records actual result, request/run ID, build and fixture hashes, UTC, evidence path, reviewer and defect ID.

## TC-16 — Same-cursor concurrency & duplicate retries
**Environment / trace:** P2 / local only; small sample P4 | AC07; Q01/Q02, NFR05/15; E06

**Precondition / input:** F-R01; fixed initial run/key; isolated local counter.

**Steps:** Send 20 parallel same-cursor requests (distinct keys); only one lease wins; repeat 100 identical original-key retries; send changed digest.

**Expected:** One contiguous business commit per event; losers 409; same-key terminal response immutable; changed digest 409; all attempts metered.

**Evidence:** Concurrency trace, 20/100 counts, row/alert counts and digest. | **Actual:** ______ | **Status:** NOT RUN

## TC-17 — Terminal partial and suffix retry
**Environment / trace:** P2 / local; bounded P4 | AC07; Q15/Q26, API-010; E06

**Precondition / input:** F-R02/F-R04; inject retryable fault at order13.

**Steps:** Process 11–15, finalize partial; retry old key unchanged; attempt old key changed suffix; new key cursor12 with batch size3; try stale cursor.

**Expected:** 200 PARTIAL_TERMINAL: 11/12 committed,13 RETRYABLE,14/15 NOT_ATTEMPTED; old result unchanged; conflict 409; new suffix commits 13–15 only; cursor15.

**Evidence:** Per-order progress, response digest, cursor, row count. | **Actual:** ______ | **Status:** NOT RUN

## TC-18 — Interrupted batch before terminal response
**Environment / trace:** P2 / local; bounded P4 | AC07; Q25/Q03, IS-01, NFR17; E06

**Precondition / input:** F-R03; 11–12 committed, no terminal response, lease expiry.

**Steps:** Abort after durable prefix, retry exact original key/digest after reclaim, inspect progress; compare original run state; reconstruct response.

**Expected:** Higher fencing epoch; recover prefix without duplicate; only unresolved work executed; terminal response reconstructed immutable. Local controlled restart ≤15 min target.

**Evidence:** Fault timestamp, recovery time, epoch/progress ledger, row counts. | **Actual:** ______ | **Status:** NOT RUN

---

# 05 / Detailed test cases — TC-19 to TC-21
All test cases are planned (NOT RUN). Each run records actual result, request/run ID, build and fixture hashes, UTC, evidence path, reviewer and defect ID.

## TC-19 — Lost response after commit & outbox recovery
**Environment / trace:** P2 / local; bounded P4 | AC07; Q03, R07, IS-05; E06

**Precondition / input:** F-R01; inject loss after terminal persist / before delivery.

**Steps:** Drop response; retry same original key; inspect outbox and duplicate delivery via bounded local adapter.

**Expected:** Original response recovered; no duplicate transaction/decision/alert/audit business effect; at-least-once delivery with idempotent consumer. Full Kafka offset suite G8.

**Evidence:** Immutable response digest, outbox/inbox ledger, delivery attempt count. | **Actual:** ______ | **Status:** NOT RUN

## TC-20 — Expired lease and session during scoring
**Environment / trace:** P2 / local; bounded P4 | AC07/06; Q04/Q08, NFR15/22; E06/E05

**Precondition / input:** F-R05; initial lease30s, two workers, session expiry.

**Steps:** Pause worker outside DB lock; expire lease and reclaim with new epoch; attempt old commit; separate run expires session mid scoring.

**Expected:** Stale fence/session prevents new commit; no lost debit; cursor consistent; expiry denies access; no DB lock held during inference.

**Evidence:** Lease/version timestamps, denied commit and accounting records. | **Actual:** ______ | **Status:** NOT RUN

## TC-21 — Review capacity pause and recovery
**Environment / trace:** P2 / local; bounded P4 | AC08; Q27/Q28/Q19, R05, IS-03; E06

**Precondition / input:** F-C01; K=0 active slot available; separate active-full fixture.

**Steps:** Process V05; capture cursor, clock, label release and decision. Close active case, check counters; request authorized extension or STOP.

**Expected:** PAUSED_CAPACITY without fabricated decision; closure releases active slot only; admission not refunded; no future label/clock jump; authorized recovery or stop.

**Evidence:** Capacity counters before/after, pause/resume/stop trail. | **Actual:** ______ | **Status:** NOT RUN

---

# 05 / Detailed test cases — TC-22 to TC-24
All test cases are planned (NOT RUN). Each run records actual result, request/run ID, build and fixture hashes, UTC, evidence path, reviewer and defect ID.

## TC-22 — Capacity command authorization & duplicate apply
**Environment / trace:** P2 / local; bounded P4 | AC08; Q28a/b, API-008, IS-03/07; E06/E05

**Precondition / input:** Maker with request right; separate R checker or scoped sandbox script; interval extension initially 0.

**Steps:** Try operator-only approval/client APPLY; request +10 with hash/version; approve exact command; replay twice, stale version and cumulative >20 attempt.

**Expected:** Unauthorized 403; one +10 increment; approved apply server-only and atomic; stale409/cap429; no second increment or clock change.

**Evidence:** Command hash/version, actor, approval, counters and audit. | **Actual:** ______ | **Status:** NOT RUN

## TC-23 — Conditional SCORED/UNSCORED integrity
**Environment / trace:** P2 / local; bounded P4 | AC08; Q29/Q30, NFR19, R06; E06

**Precondition / input:** V06–08; known bundle with/without review slot; valid score missing snapshot.

**Steps:** Force inference fault with known compatible bundle; repeat no slot; invalid event; attempt invalid FK or SCORED with null snapshot.

**Expected:** UNSCORED REVIEW+slot+alert/reason; null p/anomaly/band, snapshot nullable; invalid/paused no decision; incompatible bundle pause; invalid SCORED/FK rejected.

**Evidence:** Decision and snapshot/alert/slot queries, error and audit. | **Actual:** ______ | **Status:** NOT RUN

## TC-24 — Actual resource overrun and dedupe
**Environment / trace:** P2 / local; bounded P4 | AC09; Q34a, R14/NFR16, IS-09; E07

**Precondition / input:** F-A01 R100/C140, trusted observation revision1.

**Steps:** Reserve, settle absolute140, replay identical revision; submit conflicting payload with same revision.

**Expected:** Used+140, reserved−100 once, overrun40; duplicate delta0, conflicting observation rejected; no clamp; evaluate throttle.

**Evidence:** Counter before/after, reservation/revision, delta, system event. | **Actual:** ______ | **Status:** NOT RUN

---

# 05 / Detailed test cases — TC-25 to TC-27
All test cases are planned (NOT RUN). Each run records actual result, request/run ID, build and fixture hashes, UTC, evidence path, reviewer and defect ID.

## TC-25 — Expiry provisional debit and late settlement
**Environment / trace:** P2 / local; bounded P4 | AC09; Q34a, NFR16/R14; E07

**Precondition / input:** F-A02 R100; usage initially unknown.

**Steps:** Expire reservation, provisional debit100; late trusted revision140; replay older/duplicate revision; attempt stale worker business commit.

**Expected:** Debit100 then40, total140, outstanding released once; old revision cannot regress; stale business rejected; accounting allowed.

**Evidence:** Revision ledger, counter snapshots, expiry and fence proof. | **Actual:** ______ | **Status:** NOT RUN

## TC-26 — Unused reservation and failed attempt
**Environment / trace:** P2 / local; bounded P4 | AC09; Q34a, IS-09/R14; E07

**Precondition / input:** F-A03, R100/C70; separate failed unknown attempt.

**Steps:** Settle C70; inspect unused field and release; fail separate attempt with unknown actual; reconcile with verified measurement only.

**Expected:** Used+70, reserved−100, unused30 informational; no second refund. Failed unknown debit conservative100 or known larger; correction only with verified evidence.

**Evidence:** Reservation/usage rows, failed attempt ID, reconciliation proof. | **Actual:** ______ | **Status:** NOT RUN

## TC-27 — Quota thresholds and atomic admission
**Environment / trace:** P2 / local; bounded P4 | AC09/10; Q10/Q34, NFR01/16; E07/E10

**Precondition / input:** F-A04/F-A04b; synthetic L1000; threshold variants.

**Steps:** Test 59/60/79/80/90/100%, projected80% and concurrent reserve15; stale/unknown meter; reads/expensive operation guards.

**Expected:** Warning/restrict at60, deny costly at projected≥80 (429 RESOURCE_BUDGET_EXHAUSTED), limited read/static≥90, independent static≥100; unknown heavy denied; no real quota exhaustion.

**Evidence:** Synthetic state/transition log, accepted/denied deltas, actual attempt debit. | **Actual:** ______ | **Status:** NOT RUN

---

# 05 / Detailed test cases — TC-28 to TC-30
All test cases are planned (NOT RUN). Each run records actual result, request/run ID, build and fixture hashes, UTC, evidence path, reviewer and defect ID.

## TC-28 — Canonical locks and concurrent settlement
**Environment / trace:** P2 / local; bounded P4 if safe | AC09; Q34b, NFR15/17, IS-01/03/09; E07/E06

**Precondition / input:** Replay/cleanup/capacity/late settlement in isolated scope.

**Steps:** Run overlapping operations with trace of lock classes; inject serialization conflict; bounded retry with original key/fence.

**Expected:** Global→scoped/reservation→principal/session→run/request→capacity→feature→business; no inversion, lost debit or duplicate effect; no external call inside lock.

**Evidence:** Ordered trace, retries, reconciliation and timings. | **Actual:** ______ | **Status:** NOT RUN

## TC-29 — Actual native inference on free candidate
**Environment / trace:** P3 / cloud | AC01/02/03; NFR18, §37; E08/E04

**Precondition / input:** P2 GO, E01 refreshed, native artifact and pinned runtime.

**Steps:** After explicit future approval, deploy minimal isolated preview. Capture actual build/package, runtime import/load, golden vectors and tamper check; verify DB and free plan.

**Expected:** Actual native serving, not cached/hardcoded output; parity tolerance≤1e-6; discrete exact; free plan maintained; compatible artifact; mismatch rejected.

**Evidence:** Restricted URL/deployment ref, build SHA, runtime logs, golden and billing evidence. | **Actual:** ______ | **Status:** NOT RUN

## TC-30 — Bounded cloud security and reliability suite
**Environment / trace:** P4 / cloud | AC05–09; Q07a/b,Q25–36; E05–E07

**Precondition / input:** P3 PASS; two/three own scopes; ≤20 additional batches, safe fault controls.

**Steps:** Repeat TC08–14,15,17–18,20–28 representative paths including partial/crash, capacity and settlement; log exact sample and safe fault technique. No 20-way/100 retries in cloud.

**Expected:** All mandatory cloud behaviors evidenced; no leak/duplicate/stale commit; fallback polling if needed. Missing mandatory behavior = BLOCKED/HOLD, not pass by local proxy.

**Evidence:** Cloud per-case result refs, DB/ledger evidence, budget counters, limitations. | **Actual:** ______ | **Status:** NOT RUN

---

# 05 / Detailed test cases — TC-31 to TC-33
All test cases are planned (NOT RUN). Each run records actual result, request/run ID, build and fixture hashes, UTC, evidence path, reviewer and defect ID.

## TC-31 — Warm latency benchmark
**Environment / trace:** P5 / cloud | AC04; NFR04; E09

**Precondition / input:** 150-event distinct-customer valid manifest; active session ≤15min; budget allocated.

**Steps:** Run 30 successful batches of five, paced ≤10/min/session, record client end-to-end time and server metrics, offered/committed/rejected/errors. Sort latencies ascending.

**Expected:** n=30; nearest rank ceil(.95×30)=29; p95≤2000ms; zero unexpected failures/timeouts, all 150 committed; report all attempts. No selective omission.

**Evidence:** Raw samples, p95 calculation, request IDs, environment, errors, cap proof. | **Actual:** ______ | **Status:** NOT RUN

## TC-32 — Cold observations and degraded state
**Environment / trace:** P5 / cloud; local reference | AC04/10; NFR04/20; E09

**Precondition / input:** Same candidate; naturally cold/legitimate fresh-deployment observations.

**Steps:** Record target5 cold observations; no keepalive/redeploy abuse; classify only by evidence. Measure import/start, wall, CPU/RSS, outcome; test honest timeout/degraded UI.

**Expected:** Report n and reason if <5; no stable cold percentile claim on tiny n; separate warm; cold failures explicit and safe. Local reference p95 inference≤100ms/e2e≤500ms targets reported, full load later.

**Evidence:** Cold/warm raw rows, classification reason, timeout/degraded logs. | **Actual:** ______ | **Status:** NOT RUN

## TC-33 — Per-operation resource probes
**Environment / trace:** P5 / local + cloud | AC09/10; IS-09/NFR16; E07/E09/E10

**Precondition / input:** Enabled operation list, nominal and permitted upper workload; budget.

**Steps:** Probe each enabled operation ≥3 at nominal and upper if safe, incl cold/failure/denial, measure CPU/RSS/wall/bytes, DB/Realtime/Auth/CI meters; retain raw counts.

**Expected:** Conservative cost vector each enabled operation; 1.25×max rounded up and compare provider delta; unmeasured nonessential disabled; mandatory path not disabled.

**Evidence:** Raw metrics, operation profile, observed/provider unit mapping. | **Actual:** ______ | **Status:** NOT RUN

---

# 05 / Detailed test cases — TC-34 to TC-36
All test cases are planned (NOT RUN). Each run records actual result, request/run ID, build and fixture hashes, UTC, evidence path, reviewer and defect ID.

## TC-34 — Quota reconciliation and effective cap
**Environment / trace:** P5 / cloud account review | AC01/10; NFR01/16, R14; E09/E10

**Precondition / input:** Verified current L/O/E/R/H, cutoff and per-operation upper cost.

**Steps:** Reconcile non-overlapping provider windows; compute additive daily ceiling and separate gauge/peak limits; test minimum bootstrap+5-event replay+read/resync+terminate budget.

**Expected:** At least one complete journey/day supported within smaller limits; no unexpected charge; all enabled operations measured or disabled; unknown mandatory meter holds.

**Evidence:** Provider screenshots, vector worksheet, effective cap, owner approval. | **Actual:** ______ | **Status:** NOT RUN

## TC-35 — Explanation diagnostic (AC-D1)
**Environment / trace:** P5 / local/cloud if authorized | AC-D1; Q21, NFR18; E04/E09

**Precondition / input:** Known V01–04 model/snapshot hash and explainer version.

**Steps:** Compute exact native/SHAP raw-margin contributions; compare local parity and additivity; change snapshot/hash then request cached result.

**Expected:** Additivity error≤1e-6 proposed; no stale cache; otherwise UNAVAILABLE with reason, bounded cost and owner-approved diagnostic deferral. No fake explanation.

**Evidence:** Contribution table, measured cost or disabled/deferral record. | **Actual:** ______ | **Status:** NOT RUN

## TC-36 — Bounded heavy operations (AC-D2)
**Environment / trace:** P5 / local/cloud if authorized | AC-D2, AC10; Q18/Q34; E09/E10

**Precondition / input:** Synthetic bounded graph/strategy/export fixture; limits per PLAN.

**Steps:** Probe only enabled representative operations (graph depth2/200 nodes/400 edges, strategy500/3 policies, export1000/1MB); verify admission/rate/global cap and sanitized output.

**Expected:** Bounds enforced and costs measured; unmeasured disabled with owner-approved deferral; no full module claim; cannot waive mandatory live path.

**Evidence:** Probe results/caps, disabled list, risk and deferral approval. | **Actual:** ______ | **Status:** NOT RUN

---

# 05 / Detailed test cases — TC-37 to TC-39
All test cases are planned (NOT RUN). Each run records actual result, request/run ID, build and fixture hashes, UTC, evidence path, reviewer and defect ID.

## TC-37 — Independent static showcase outage proof
**Environment / trace:** P6 / cloud static | AC11; Q11, NFR12/14/20; E11

**Precondition / input:** Sanitized actual PoC evidence, approved Pages publication.

**Steps:** Open direct Pages URL/README link with primary Vercel/Supabase requests blocked in controlled client; inspect network and displayed mode/time/source.

**Expected:** Static loads independently; no live API dependency; no fake inference/uptime; sanitized artifacts, actual evidence only.

**Evidence:** Direct URL, timestamped screenshots/network log and redaction review. | **Actual:** ______ | **Status:** NOT RUN

## TC-38 — Teardown, cleanup and final billing
**Environment / trace:** P7 / local + cloud | AC12; NFR22, Q20; E13

**Precondition / input:** All attempts captured; owner approved cleanup scope.

**Steps:** Stop admission; terminate scopes, revoke test tokens/subs, settle pending reservations; FK-safe purge, restricted identity cleanup; disable preview/fault controls; verify final usage/no charges.

**Expected:** No new writes after expiry; no orphan grants/outstanding unreconciled use; 24h target and daily check while active; no purge SLA if paused; any unresolved charge/cleanup = HOLD.

**Evidence:** Cleanup log, final dashboard/usage, retained evidence hashes. | **Actual:** ______ | **Status:** NOT RUN

## TC-39 — Final evidence and gate review
**Environment / trace:** P7 / reviewer + owner | AC12; §37/39/40/43; E12/E13

**Precondition / input:** All TC/AC/E records incl failed runs, defects and E13; reviewer assigned.

**Steps:** Check AC01–12 individually against actual evidence, diagnostic deferrals and risks, selected free path, owner signature. Retest failed dependencies after approved changes.

**Expected:** PASS only all mandatory AC PASS, evidence verified, no unresolved mandatory defect, Rp0, owner approval. Otherwise HOLD; no G1 authorization.

**Evidence:** Signed gate report, matrix, defects/risks, ADRs, cleanup proof. | **Actual:** ______ | **Status:** NOT RUN

---

# 06 / Measurement protocol & budget worksheet
Record every attempt incl denial/failure; separate process CPU proxy from actual billed Active CPU. Do not treat wall latency as CPU. Provider telemetry may lag; use nonoverlapping cutoff and conservative estimate until reconciled. Do not double-count global/scoped ledger or app and provider window.
| Meter | Record / reconciliation |
|---|---|
| CPU | Process CPU-ms per attempt incl cold/import/retry; actual provider CPU delta by window |
| Memory | Peak RSS diagnostic; provisioned GB × billed duration; provider GB-h (not RSS × CPU-time) |
| Invocation/duration | Count, wall-ms, cold/warm, response status; provider invocations incl applicable SSR/health |
| DB/Storage | pg_database_size, index/WAL, growth, current gauge, pending increment, pool peak |
| Egress | Actual payload bytes + transport overhead, cached/uncached separately, polling |
| Realtime/Auth | Published/delivered fanout, peak subscriptions, signup/MAU, rate; actual dashboard |
| CI/Pages/Render | Runner/instance hours, build/artifact/transfer/storage, workspace shared usage |

**Formula (R03/PLAN):** U(r)=(O+E+R)/L. For new costly reservation deny if projected U≥0.8. B(r)=max(0,0.8L−O−E−R−H), where H is reserved future non-replay workload; R excludes already settled. c(r) conservative comparable per-event cost = max measured relevant cost ×1.25 rounded up, compared with attributable provider delta; overhead/failures separate. Daily additive ceiling=min(1000, floor(min B(r)/(remaining operating days × c(r)))). Gauge/peak constraints evaluated separately. Unknown denominator/limit blocks costly work.

**Illustration only:** CPU L=4h; 80%=3.2h; H=1h, O/E/R=0, 30 days. c=100ms → 2640/day → hard cap1000; c=500ms →528/day. Other meters may reduce. Experiment allocation ≤5% allowance (CPU 0.2h, memory18GB-h, DB incremental25MB in PLAN examples) and safe remaining budget. Actual values pending.

| Meter / operation | L/O/E/R/H | c / bound | Safe remaining / cap | Proof |
|---|---|---|---|---|
| __________ | __________ | __________ | __________ | __________ |
| __________ | __________ | __________ | __________ | __________ |
No quota reset or additional accounts to bypass caps. Reconcile final costs and provider usage before E12.

---

# 06 / Benchmark execution controls
| Workload | Approved planning limit |
|---|---|
| Public hard caps | R03 1,000/day UTC, 500/session, 3 concurrent, 15min, 1–5/batch, 10 batches/min/session; 1–5 TPS burst, max 50 events/min/session sustained |
| PoC daily limits | ≤300 offered source events, ≤150 scoring requests including retries, ≤300 other API requests; use stricter measured cap |
| Smoke / reliability | ≤5 smoke batches (≤25 events), ≤20 additional reliability batches (≤100) |
| Warm | 30 successful five-event batches (150 events), paced; p95 rank29; zero unexpected failure |
| Cold | Target5 observations where attainable; report actual n/reason; count all attempts |
| Other reads/auth | 30 reads/min/session, page≤100, 3 concurrent reads global; auth3 attempts/min/client key, PLAN3 admissions/IP/hour |
| Explanation/graph | SHAP3/min/session, 1 global + session; graph3/min, depth≤2, 200 nodes/400 edges, 1 global |
| Strategy/export | Strategy2/min, ≤500 cohort/3 policies, 1 global; export1/min, ≤1,000 rows/1MB, 1 global |
| Notifications | ≤1 subscription/session, coalesced, polling interval≥5s |

Track offered event count including retry attempts conservatively as PoC safety count, separately from unique committed business events. Check remaining budget before each stage; cold/golden/recovery can consume remaining 25 events beyond planned smoke+warm+reliability (275). If insufficient, schedule a separate authorized day within same provider-cycle allocation; do not exceed caps or omit required tests. Report actual cold count. No artificial keepalive or repeated deployments to force cold starts.

## Raw measurement row template (repeat)
Run ID ___ | Test ID ___ | Attempt/request ID ___ | UTC start/end ___ | Environment/runtime/commit ___ | Artifact/fixture hash ___ | operation ___ | cold/warm/unknown ___ | batch offered/committed/skipped/rejected ___ | HTTP status/error ___ | CPU proxy ms ___ | wall ms ___ | peak RSS MiB ___ | provisioned GB-h estimate ___ | bytes in/out ___ | fanout ___ | reservation/revision ___ | actual/estimated units ___ | provider cutoff ___ | evidence ___

Warm p95: nearest rank sorted latency L[ceil(.95n)] (1-based); record client end-to-end and server metrics separately, n and all failures. No cherry-picking. Local p95 targets 100ms inference/500ms e2e are representative diagnostics; full local 20 TPS/10min later G5/G9.

---

# 07 / Acceptance matrix AC01–AC12
Criteria preserved from approved PLAN §14. Status NOT RUN (no actual evidence). Local representative tests do not close full release Q/NFR. All 12 mandatory; no score-based override.
| AC | Mandatory pass condition | Test references | Evidence |
|---|---|---|---|
| AC01 | Verified free eligibility, no payment/trial/add-on, Rp0, current account meters | TC-01/02/29/34/38 | E01/E08/E10/E13 |
| AC02 | Legal self-authored artifact, locked build, actual native free cloud inference | TC-03/04/29 | E02–04/E08 |
| AC03 | Golden tolerance, exact actions, tamper/invalid rejection | TC-04–07/29 | E04/E08 |
| AC04 | Warm 30×5 p95≤2s, zero unexpected failure; cold reported | TC-31/32 | E09 |
| AC05 | Verified-unscoped bootstrap, one session, abort/no orphan | TC-08–10/30 | E05 |
| AC06 | Restricted role, pooled isolation, no spoof, revocation or polling | TC-11–14/20/30 | E05 |
| AC07 | Original/suffix recovery, fencing, contiguous, zero duplicate/lost commit | TC-15–20/30 | E06 |
| AC08 | Capacity pause/recovery; conditional UNSCORED, no fabricated score | TC-21–23/30 | E06 |
| AC09 | Actual overrun/late/duplicate settlement, failed debit, lock order | TC-24–28/30/33 | E07 |
| AC10 | Measured vectors/caps, ≥1 complete journey/day, no unexpected charges | TC-02/27/31–34/36 | E09/E10 |
| AC11 | Independent Pages under primary outage; sanitized, honest static | TC-37 | E11 |
| AC12 | All evidence verified, no unresolved mandatory defect, owner approval + cleanup | TC-38/39 | E12/E13 |

AC-D1 (TC-35): explanation native/SHAP parity if feasible; otherwise exact unavailable disclosure, owner-approved deferral. AC-D2 (TC-36): bounded graph/strategy/export probe; disable unmeasured optional operations. Neither permits waiver of actual inference, bootstrap, security, recovery, resource accounting or Rp0. Record diagnostic deferral and retest at G4/G9. All current AC statuses NOT RUN; final template in §11.

---

# 08 / Evidence register E01–E13
Planned filenames are suggested paths under a future run directory, not existing artifacts. Keep raw private evidence local; sanitized copies only in public repository. Every item has hash, UTC cutoff, run/build/fixture provenance and reviewer. User-approved checklist ≠ verified evidence.
| ID | Planned evidence / file label | Origin |
|---|---|---|
| E01 | account-plan-meters.pdf/png + approval | TC-01/02/29/34/38 |
| E02 | environment-lock-build.txt/json | TC-03 |
| E03 | fixture-oracle-manifest.json/csv | TC-04 |
| E04 | golden-parity.csv + integrity log | TC-04–07/29/35 |
| E05 | security-bootstrap-pool-report | TC-08–14/20/22/30 |
| E06 | replay-recovery-ledger-report | TC-15–23/28/30 |
| E07 | resource-settlement-ledger | TC-10/24–28/30/33 |
| E08 | preview-runtime-build-evidence | TC-29 |
| E09 | raw-performance-resource.csv | TC-31–33/35/36 |
| E10 | measured-envelope-and-meter-recon | TC-02/27/33/34/36 |
| E11 | static-outage-proof + direct URL | TC-37 |
| E12 | signed-gate-assessment + risk/defect | TC-39 |
| E13 | cleanup-billing-final | TC-38 |
All E01–E13 currently NOT RUN. Evidence naming suggestion: `runs/<run_id>/<evidence_id>/<test_id>-<env>-<utc>`; immutable failed run files retained, new revision on retest. No tokens, passwords, DB strings, hidden truth or real account IDs in public artifacts.

## Evidence verification form (repeat each E01–E13)
Evidence ID ___ | Run/test/AC ___ | File/path/hash ___ | Timestamp UTC ___ | Environment/build SHA ___ | Fixture/artifact/envelope ___ | Actual result ___ | Expected ___ | Meter cutoff/units ___ | Redaction reviewed by ___ | Reviewer/date ___ | Limitations ___ | Status NOT RUN / RECEIVED / VERIFIED / REJECTED ___ | Defect/ADR link ___
Reviewer verifies artifact contents and matching build/run, not only file presence. E12 approval written after E13; missing, stale, contradictory or unverified evidence blocks associated AC.

---

# 09 / Defect register & residual risks
Severity: P0 cost/security/integrity blocker; P1 mandatory test/compatibility failure; P2 nonblocking diagnostic or documentation gap; P3 minor editorial. Any defect that prevents mandatory AC blocks PASS regardless of label. Never waive Rp0/security/inference/integrity by lowering severity.
| Defect ID | TC/AC / environment | Severity | State | Owner / evidence |
|---|---|---|---|---|
| DEF-___ | ___ | ___ | ___ | ___ |
| DEF-___ | ___ | ___ | ___ | ___ |
No defects logged because testing has not started; not evidence of zero defects.

**Defect detail template:** ID ___; detected UTC ___; test/run/build/fixture ___; preconditions ___; reproduction steps ___; expected ___; actual ___; error/trace and sanitized evidence ___; impact (billing/security/consistency) ___; severity ___; stop action ___; owner ___; root cause ___; remediation/ADR ___; dependent regression IDs ___; retest run/evidence ___; reviewer closure ___; residual risk ___; status OPEN → TRIAGED → FIXED → RETEST → CLOSED / REOPENED. Rejected/deferred diagnostic requires owner rationale, no mandatory waiver.

## Risk mapping from PLAN §16 / R03 §40
| Existing R03 risk IDs (group) | Evidence and gate response |
|---|---|
| RK06/17/18 — quota/account | E01/E07/E10; freeze costly admission, no paid upgrade |
| RK10/19/24 — bootstrap/isolation | E05; deny, stop, revoke affected credentials |
| RK16/21/23 — actor/hash/provenance | E04/E05; reject activation, preserve pointer |
| RK20/25 — concurrency/recovery | E06/E07; stop, reconcile ledger and retest |
Provider terms, native ABI, telemetry delay recorded as operational uncertainty under existing risks/ADR. No new canonical risk ID. Risk register template: RK___ / trigger ___ / likelihood-impact actual ___ / controls ___ / residual exposure ___ / test evidence ___ / owner ___ / accepted or OPEN ___ / review date ___ / next gate ___. Current residual risks OPEN/UNASSESSED.

---

# 10 / Stop conditions, fallback & teardown
| Trigger | Immediate action / restart criterion |
|---|---|
| Billing unclear, paid upgrade/trial required | STOP before create; HOLD until verified no-charge route |
| Unexpected charges or plan change | Freeze; capture dashboard; owner resolve; never upgrade or conceal usage |
| Projected costly U≥80%, actual overrun, stale/unknown >24h | Deny costly operation; settle full usage; reconcile, lower cap; ≥90% limited read/static; ≥100% independent static |
| Leak, wrong artifact, duplicate/lost effect, stale fence | Stop affected path, isolate/revoke if necessary, preserve evidence; fix and dependent security/recovery retest |
| OOM, timeout, package or warm p95 failure | Optimize serving-only deps/runtime/compact compatible artifact; retest parity, security, cost and latency |
| Primary path still fails | Render Free conditional after fresh eligibility, memory/hours/egress check and owner authorization; rerun AC02–10 applicable path; no paid service |
| Realtime revocation cannot be demonstrated | Disable channel, authorized polling≥5s; retest AC06/10; no residual subscription |
| Provider paused/unavailable | Independent Pages; manual free restore if allowed; recheck quota, expiry, cursor/outbox and smoke before resuming |
| No free live path meets criteria | HOLD; static case study only, not live proof or full release |

## Teardown checklist (TC-38 / E13)
- Stop replay/admission; preserve final cursor/progress and attempt ledger.
- Expire/terminate scopes and revoke test credentials/subscriptions; ensure no new commit or notification.
- Settle outstanding reservations, reconcile actual/estimated usage including late telemetry and failed requests; do not erase consumed usage.
- Purge synthetic operational data in FK-safe order; authorized anonymous cleanup separately; retain sanitized audit evidence. 24h target, daily check while active; no guaranteed purge when paused.
- Disable temporary preview/fault adapters; delete unused cloud resources only with owner approval. Retain independent sanitized Pages evidence if permitted.
- Capture final account usage/no-charge proof after telemetry reconciliation; pending bills/meters or unresolved cleanup block verdict. Never reset counters to conceal use.

Restart after HOLD requires owner approval, updated allocation, defect/ADR closure, affected and dependent test rerun. No automatic upgrade, no artificial keepalive, no public stress/flood.

---

# 11 / Gate assessment template
**Current G0b decision: HOLD — not executed.** PLAN execution status NOT RUN; HOLD is gate interpretation of missing mandatory evidence, not a failed technical benchmark. E01–E13 checklist approved by owner, none independently validated yet.
| AC | Status | Actual evidence / defect / reviewer |
|---|---|---|
| AC01 | NOT RUN | __________________ |
| AC02 | NOT RUN | __________________ |
| AC03 | NOT RUN | __________________ |
| AC04 | NOT RUN | __________________ |
| AC05 | NOT RUN | __________________ |
| AC06 | NOT RUN | __________________ |
| AC07 | NOT RUN | __________________ |
| AC08 | NOT RUN | __________________ |
| AC09 | NOT RUN | __________________ |
| AC10 | NOT RUN | __________________ |
| AC11 | NOT RUN | __________________ |
| AC12 | NOT RUN | __________________ |

**Decision record E12:** Gate FS-G0b | Run ID ___ | Candidate/provider and build ___ | actual costs/currency/period ___ | measured effective daily cap ___ | E01–E13 verified count ___/13 | mandatory AC PASS ___/12 | unresolved mandatory defects ___ | AC-D1/D2 deferrals and evidence ___ | open/residual risks ___ | E13 cleanup proof ___ | verdict PASS/HOLD ___ | rationale ___ | QA reviewer/sign/date UTC ___ | product owner/sign/date UTC ___

PASS iff all 12 mandatory AC verified PASS, selected free path actually performs native representative inference, security/reliability/accounting negatives pass, evidence complete incl cleanup, no unexpected charge or paid activation, conservative cap approved and no unresolved mandatory defect, owner signs. Any FAIL/BLOCKED/NOT RUN/missing proof → HOLD. Retain old evidence on retest; material change ADR/CR. No partial score overrides.

After approved PASS only: G1 Precision Finance prototype design selection; G2 full foundation; G3 dataset admission; G4 champion research & cloud parity; G5 reliable engine; G6 operations; G7 advanced intelligence; G8 MLOps/Kafka; G9 actual full QA; G10 zero-cost release. G0b is not model scientific validation or production authorization.

---

# 12 / Sources & planning decisions
## Source register
S1: `docs/architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md` and corresponding DOCX, FS-BP-001 v1.0 R03. Key sections §14,18,22–24,28–31,36–43. SHA-256 MD: `1336cc4c19cbd3600b629aa5d0bab40dc0ae4f6456f56c663d93148279e67d45` (verified intact).

S2: `docs/qa/G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md` (reconciled companion `FS-G0B-PLAN-001-RECONCILED` via `docs/adr/ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md` / `CR-FS-2026-001`). Original standalone S2 file with historical SHA-256 `a57299e5770ed7278c55a369065074aeb0b1c6281db9b828fd6c1fe80c370bee` was absent at repository initialization; normative §03–17 fixtures, caps, AC and evidence parameters remain preserved and reconciled without falsifying the historical hash.

Official provider sources inherited from PLAN §18 (not freshly verified account entitlements): https://vercel.com/docs/plans/hobby ; https://vercel.com/docs/functions/usage-and-pricing ; https://vercel.com/docs/functions/runtimes/python ; https://supabase.com/pricing ; https://supabase.com/docs/guides/realtime/limits ; https://supabase.com/docs/guides/auth/auth-anonymous ; https://supabase.com/docs/guides/database/connecting-to-postgres ; https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits ; https://render.com/docs/free . Recheck actual account/terms in E01 before provisioning.
## Decisions / open clarifications
| ID | Decision / condition |
|---|---|
| D01 | **RECONCILED (`ADR-019` / `CR-FS-2026-001`, 2026-12-03):** Owner confirms G0b P1 uses a **self-authored deterministic two-tree native artifact (XGBoost or LightGBM) without model training**. R03 §37 phrasing *"trained representative tabular artifact shape"* is clarified via ADR-019 as compatible native artifact structure, keeping actual training gated until G3/G4. Portable diagnostic alone cannot satisfy AC02. |
| D02 | T01 timestamps, F-R01 event/customer inputs and 150-event warm manifest are proposed concrete fixture instantiations; freeze and review before test. No generated artifact. |
| D03 | TC-01–39 IDs, evidence filenames, phase checkpoints and templates are plan-local; not new canonical requirements. |
| D04 | PLAN proposed caps (300 offered/day, 5% allocation, 1.25 factor, 30 warm/5 cold, tolerance1e-6) retained. Lower if actual quota needs; no change to R03 hard caps. |
| D05 | Exact hardware, runtime, selected native engine, pool mode, account entitlement, meter attribution and explanation support unresolved until future tests. |

Source documents unchanged. This deliverable contains no application code, executed tests, trained model, account/resource creation or deployment. All planned operations require later explicit authorization.
