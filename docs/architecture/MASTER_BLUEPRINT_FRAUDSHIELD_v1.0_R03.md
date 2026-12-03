# MASTER BLUEPRINT
## FRAUDSHIELD v1.0
Real-Time Financial Fraud Detection & Risk Intelligence Platform
**Detect. Understand. Investigate. Prevent.**
Enterprise-oriented personal portfolio • Zero-cost engineering • Precision Finance
Dokumen induk BRD / PRD / SRS / Architecture / Data & ML / UX / QA / Release Governance
**Baseline disetujui pengguna — final specification closure R03 | 02 Desember 2026 | ID: FS-BP-001**
Status: revised design baseline; persetujuan arah dan perbaikan audit telah diberikan; G0a PASS pada review spesifikasi R03; G0b/G1 dan seluruh runtime tests belum dijalankan. Spesifikasi desain untuk implementasi, bukan laporan sistem yang telah dibangun. Seluruh target performa, hasil model, kuota aktual, dan bukti kelulusan masih harus diuji. Dokumen berbahasa Indonesia dengan istilah teknis Inggris; produk wajib bilingual EN/ID.

## Daftar isi
- 01 / Document control & decision register
- 02 / Business Requirement Document (BRD)
- 03 / Product Requirement Document (PRD)
- 04 / SRS — system context & architecture principles
- 05 / SRS — module catalog & navigation
- 06 / Functional specifications — M01 & M02
- 07 / Functional specifications — M03 & M04
- 08 / Functional specifications — M05 & M06
- 09 / Functional specifications — M07 & M08
- 10 / Functional specifications — M09 & M10
- 11 / Functional specifications — M11 & M12
- 12 / Functional specifications — M13 & M14
- 13 / Functional specifications — M15 & M16
- 14 / Business rules & decision semantics
- 15 / UML — use case & state model
- 16 / Architecture — local full environment
- 17 / Architecture — public zero-cost environment
- 18 / UML — sequence & reliability
- 19 / Data architecture & dataset strategy
- 20 / Data contracts, feature store & quality
- 21 / ERD — operations & relational constraints
- 22 / Data dictionary — operational schema
- 23 / API specification — interface contracts
- 24 / API semantics & scoring workflow
- 25 / Machine learning — methodology & research design
- 26 / ML metrics, calibration & model selection
- 27 / Financial risk mathematics & KPI dictionary
- 28 / MLOps & model governance
- 29 / Security, privacy & RBAC
- 30 / Threat model & reliability controls
- 31 / NFR — engineering quality targets
- 32 / Precision Finance — design system & identity
- 33 / UI architecture — page-specific layouts
- 34 / UI/UX prototypes & responsive acceptance
- 35 / Technology stack & repository strategy
- 36 / Zero-cost deployment & capacity management
- 37 / Deployment runbook & feasibility gate
- 38 / QA strategy & test plan
- 39 / Delivery roadmap & milestones
- 40 / Risk register & mitigation ownership
- 41 / Requirements traceability matrix
- 42 / Business-rule traceability & release readiness
- 43 / Reference register & open decisions

---

# 01 / Document control & decision register
| Atribut | Nilai |
|---|---|
| Product / version | FraudShield v1.0; satu baseline, tiga milestone |
| Owner | Portfolio developer / product owner |
| Audience | Developer, reviewer, recruiter, fraud analyst demo |
| Source of truth | Dokumen ini + ADR dan perubahan yang disetujui; repository belum dibuat |
| Status | Approved direction; design assumptions dan technical gates terbuka |
| Supersedes | Konsep awal 18 modul, PaySim primer, VPS berbayar |

## Baseline decisions
| ID | Keputusan | Status |
|---|---|---|
| D01 | 16 modul: 11 P0 dan 5 P1; P2 di backlog | Disetujui |
| D02 | Local full + public serverless, shared domain logic | Disetujui |
| D03 | Rp0 layanan, tanpa upgrade otomatis atau paid dependency | Disetujui |
| D04 | Handbook primer; PaySim dan IEEE-CIS benchmark terpisah; simulator | Disetujui |
| D05 | Precision Finance; tiga konsep UI sebelum seleksi; EN default + ID | Disetujui |
| D06 | XGBoost/LightGBM kandidat; kalibrasi, rules dan anomaly terpisah | Disetujui |
| D07 | Auth Supabase; public demo sesi terisolasi; policy read-only master | Rancangan teknis |
| D08 | Cloud replay on-demand; Kafka/Redis-compatible cache/MLflow lokal; independent GitHub Pages fallback snapshot | Disetujui |
| D09 | Cloud inference package ringan, fallback Render hanya jika gratis | Gate PoC |
| D10 | Amount/label as-of, quota atomic, feature parity dan event outbox | Rancangan teknis |

Change control: setiap CR berisi ID, alasan, impact scope/biaya/security/data/UI, requirement terdampak, evidence, owner, dan keputusan. Perubahan yang melanggar Rp0 atau mengubah scope wajib persetujuan eksplisit. Minor koreksi baseline v1.0 dicatat di changelog tanpa menyatakan implementasi selesai.

## Revision control — R01 (versi produk tetap v1.0)
Baseline R01 menggantikan baseline awal; R02 menggantikan R01 pada tanggal 02 Desember 2026. Seluruh 30 temuan dan RP-01–RP-10 diterima sebagai perubahan desain. Ketentuan rinci pada bab terkait mengikat seluruh tabel, diagram, test dan environment adapter. Tidak ada perubahan versi produk, jumlah modul, maupun biaya layanan. Status perbaikan adalah SPECIFIED, bukan VERIFIED IN RUNTIME. Jika PoC gagal, ajukan ADR/CR tanpa layanan berbayar dan jangan mengklaim release berhasil.
| ADR | Decision / rationale | Gate / evidence |
| --- | --- | --- |
| ADR-01 | Dual profile: local Kafka + cloud DB event adapter; shared logic dan DB canonical state, bukan cloud Kafka | G0/G5 parity dan recovery |
| ADR-02 | Public bounded replay, quotas multidimensi dan independent GitHub Pages static evidence | G0/G10 usage + outage test |
| ADR-03 | Domain-specific models; five-stage temporal protocol; immutable bundle | G3/G4/G8 manifest + metrics |
| ADR-04 | Anonymous demo scope; scripted checker khusus demo; local two-user approval | G2/G6/G9 negative tests |
| ADR-05 | Precision Finance; prototype selection wajib sebelum UI production | G1 signed rubric |
| ADR-06 | Supabase pooler + restricted backend DB role; API-first; operational schema private; browser only Auth/private notification, no direct operational SELECT or write | G0/G2 DB policy test |
| ADR-07 | Serving dependency minimal, Valkey kandidat cache lokal; exact versions dipilih lewat PoC | G0 compatibility lock |
| ADR-08 | Activation bundle pinned per replay run; immutable decision; atomic per-event commit | G5/G8 concurrency test |
ADR record wajib mencatat alternatives, constraints, owner, date, supersedes, rollback, acceptance dan bukti. Changelog R01 memuat 30 ID di bab 43; semua ADR berstatus desain diterima, verifikasi terbuka.

## Revision control — R02 (product v1.0)
R02 diterima pengguna sebagai perbaikan AUD2-001–AUD2-020. Seluruh 43 bab, 16 modul, 64 parent FR, 96 API IDs, 22 NFR dan 16 business rules dipertahankan. R01 dan R02 menjadi arsip; R03 adalah baseline kanonik. R02 adalah baseline historis pada saat revisi kedua. R02 menambah service contracts internal, bukan public endpoints atau modul. Jumlah tabel dipertahankan 58 dengan perubahan kolom dan constraints. Q25–Q36 menambah 12 skenario menjadi 36. Seluruh evidence runtime NOT RUN; G0a menunggu review spesifikasi; G0b belum dimulai. Tidak ada coding aplikasi, training, atau deployment.
| ADR | Keputusan R02 | Evidence |
| --- | --- | --- |
| ADR-09 | Durable per-event progress + terminal response immutable; same-key recovery hanya original request | Q25,Q26 |
| ADR-10 | Admission budget dan active capacity terpisah; resume pada slot/authorized extension, bukan loncat clock | Q27,Q28 |
| ADR-11 | Global model artifacts, scoped release binding; API-first private DB; explicit grants | Q30–Q32 |
| ADR-12 | Resource reservation per operation; hard free-plan boundary, provider telemetry lag | Q34,G0b |
| ADR-13 | Staged serving verification sebelum atomic activation; pinned bundle availability | Q33 |
| ADR-14 | Simulation clock = next eligible source event time hanya ketika event admitted; feature warm-up tidak menciptakan business decisions | Q13,T04.1 |
Decision precedence: tabel canonical pada §14, §18, §22, §24, §28, §29 dan §36 adalah definisi operasional; diagram harus mengikuti tabel tersebut. Riwayat R01 pada §43 tidak berarti temuan telah diuji. Perubahan setelah R03 melalui CR/ADR. Bagian historis R01/R02 berlaku hanya sejauh konsisten dengan koreksi R03.

## Revision control — R03 (product v1.0)
Controlled correction FSC-01–FSC-05 disetujui pemilik melalui instruksi revisi; tidak mengubah scope, stack, 43 bab, 16 modul, 64 parent FR, 96 child FR/API, 14 IS, 58 tabel, 22 NFR, 21 diagram, 36 QA utama, 16 business rules dan 26 risiko. R03 mengikat seluruh kontrak operasional. Historical remediation R01/R02 tetap tercatat, bukan status gate terkini. G0a PASS berdasarkan focused specification review §37/43; keputusan ini bukan independent third-party certification. Semua risiko implementasi masih OPEN sampai evidence runtime; G0b belum diotorisasi untuk eksekusi dalam pekerjaan dokumen ini.
| ADR | Keputusan R03 | Evidence yang wajib |
| --- | --- | --- |
| ADR-15 | Bootstrap verified-unscoped, typed non-login principal dan command-specific maker-checker | Q07a/b,Q20a,Q28a/b,Q30a,Q35a |
| ADR-16 | Actual debit terpisah dari reservation; monotone settlement, lock order lintas operasi | Q34a/b, TN16 |
| ADR-17 | Content hash, approval record dan release envelope terpisah | Q33a,Q35a |
| ADR-18 | Sinkronisasi ERD, API, state, QA subcases dan closure gate | §21–24,37–43 |

---

# 02 / Business Requirement Document (BRD)
## Vision, context & value proposition
FraudShield mensimulasikan operasi risiko pembayaran digital: transaksi dinilai saat diterima, risiko dijelaskan, alert diprioritaskan, analyst menyelesaikan kasus, manager menguji kebijakan, engineer memantau kualitas data/model. Nilai portofolio berasal dari bukti end-to-end, bukan jumlah algoritma atau klaim akurasi.
| ID | Business requirement / outcome | Success evidence |
|---|---|---|
| BR01 | Deteksi transaksi mencurigakan dengan keputusan tepat waktu | Benchmark scoring dan replay |
| BR02 | Kurangi biaya kesalahan dan beban investigasi | Backtest biaya vs rule baseline dan Precision@K |
| BR03 | Jelaskan keputusan dan tangani kasus dengan akuntabilitas | Reason codes, evidence, approval, audit trail |
| BR04 | Model, data dan kebijakan dapat direproduksi | Manifest, temporal test, registry, rollback |
| BR05 | Operasi andal, terisolasi dan aman | Duplicate/recovery/RBAC/security tests |
| BR06 | Demo publik Rp0 dan tetap informatif saat layanan offline | Usage proof, fallback snapshot, cold-start UX |
| BR07 | UX finansial profesional; bilingual dan aksesibel | Design review, prototype selection, E2E/axe |

## Scope boundary
In scope: pembayaran kartu (Handbook), mobile money (PaySim benchmark), transaksi e-commerce (IEEE-CIS benchmark), perilaku dan velocity, indikator account takeover/merchant/network hanya jika atribut didukung atau sintetis dengan disclosure. Transaksi dan tindakan approve/verify/review/decline adalah simulasi. Tidak ada koneksi core banking, transaksi uang nyata, AML/KYC, credit application, crypto fraud atau kepatuhan regulasi yang diklaim.
Stakeholder: analyst (triase dan kasus), manager (policy, strategi dan approval), ML/data engineer (pipeline dan model), admin (identity), executive/auditor (read-only), recruiter (guided demo). Pengembang tunggal mengisi peran pengembangan; approval operasional disimulasikan dengan akun terpisah.

---

# 03 / Product Requirement Document (PRD)
## Product experience & user journeys
| Persona | Job to be done | Primary surface |
|---|---|---|
| Analyst | Temukan alert relevan, lihat alasan dan evidence, ajukan keputusan | M02, M03, M05, M07, M08 |
| Risk Manager | Bandingkan biaya, kapasitas review, approval kebijakan dan kasus | M01, M09, M10, M11 |
| ML/Data Engineer | Validasi data, eksperimen, deploy versi model, rollback | M12, M13, M14, M16 |
| Admin | Kelola akun, akses, audit teknis | M15, M16 |
| Viewer | Pantau KPI dan audit sesuai entitlement | M01, M11, M16 |
| Recruiter | Lihat kualitas produk dan bukti teknis tanpa setup rumit | Guided demo, About Project |

Journey utama: buka demo → pilih dataset/scenario → replay transaksi → lihat alert → inspect probability, policy, explanation → investigasi → submit decision → lihat perubahan KPI → bandingkan policy → periksa model card dan engineering evidence. Setiap langkah menampilkan mode Live simulation, Historical replay atau Offline snapshot.
## Release policy
P0 = core mandatory; P1 = expert mandatory untuk v1.0 tetapi diselesaikan setelah P0. P2 = extension pasca-v1.0 (LSTM/GRU, GNN, LLM copilot, Flink/Spark/Airflow, distributed cluster). Tidak semua P1 harus melakukan training atau monitoring infrastruktur di cloud; public evidence harus berasal dari run lokal aktual. Tidak ada tombol palsu: fitur lokal diberi label, laporan read-only, dan cara reproduksi.
## Product success
Demo dapat selesai dalam 3–5 menit sebagai target usability (bukan hasil uji); pengguna memahami alasan suatu keputusan, dapat mereproduksi simulasi, dan membedakan confirmed fraud, predicted risk, serta estimated loss. Kriteria go/no-go: seluruh P0/P1 acceptance criteria berlaku sesuai environment, zero-cost verified, tidak ada critical security finding atau known blocking defect.

## Measurable success & guided recruiter flow
| ID | Success criterion | Verification |
| --- | --- | --- |
| PS01 | ≥4/5 reviewer menyelesaikan 5 guided tasks tanpa bantuan, median ≤5 menit untuk jalur ringkas | G1 moderated trial; minimal 5 reviewer/role gabungan, catat keterbatasan sampel |
| PS02 | Setiap task menampilkan sumber, waktu, mode, actual inference vs report | G9 source and mode checks |
| PS03 | 100% primary paths dapat selesai atau memberi actionable degraded state | G9 scenario E2E |
| PS04 | Seluruh benchmark dapat ditelusuri ke run ID, manifest, dan limitation | G10 evidence review |
FR-P01 (cross-cutting, bukan modul baru): About + guided demo menyediakan 7 langkah: overview, replay, inspect alert, case, compare policy, model evidence, architecture. Step dapat di-skip, progress lokal, tidak mengubah hak akses. Saat live unavailable, arahkan ke evidence snapshot, tanpa simulasi palsu. T-P01: kelima tugas utama dan fallback dapat diselesaikan dengan keyboard pada kedua bahasa/tema. Owner Product/UX; gate G1/G9/G10.

---

# 04 / SRS — system context & architecture principles
**System context (C4-style)**

```mermaid
flowchart LR
    U["Analyst / Risk Manager"]
    E["ML & Data Engineer"]
    V["Executive / Recruiter"]
    F["FraudShield / Risk operations + ML"]
    S["Registered datasets / Synthetic simulator"]
    A["Auth / database / Local or Supabase"]
    U -->|investigate / approve| F
    E -->|train / govern| F
    V -->|view / demo| F
    S -->|replay| F
    F -->|authorized storage| A
```

## System boundary & design principles
Frontend Next.js menangani presentation; FastAPI merupakan authority untuk scoring, workflow dan business rules; PostgreSQL menjadi sumber kebenaran transaksi, kasus, policy dan audit. Client tidak mengirim label atau fitur hasil perhitungan sebagai fakta yang dipercaya. Shared feature library dan schema contract digunakan untuk training dan serving. Auth, event transport, feature state, artifact storage dan telemetry memiliki adapter yang terpisah menurut environment.
Public mode memakai Supabase Auth, Postgres dan Realtime dengan bounded HTTP request. Local mode memakai Docker Compose, Kafka KRaft single broker, Redis, worker, MLflow dan observability; bukan HA cluster. Tidak ada training atau daemon wajib di public serverless. Serverless request berakhir setelah bounded unit of work; retry aman, tidak mengandalkan memori proses yang persisten.
## Logical boundaries
Identity & tenant, transactions & feature computation, fraud scoring, policies, case workflow, analytics, ML lifecycle, data quality, observability. Domain services tidak bergantung langsung pada UI atau broker. Semua data penelitian dipisahkan dari data operasional; mode dan source selalu dicatat.

## C4 component ownership & trust boundary
**C4 container/component view — logical ownership**

```mermaid
flowchart TB
    B[Browser / untrusted] --> W[Next.js presentation]
    W --> I[Auth adapter / JWT verify]
    W --> A[FastAPI application boundary]
    A --> S[Scoring orchestrator]
    A --> C[Case / policy services]
    A --> Q[Query / quota / audit services]
    S --> F[Shared feature + model + policy]
    S --> P[PostgreSQL canonical state]
    C --> P
    Q --> P
    P --> O[Outbox adapter / local Kafka or public drain]
    O --> P
    P --> R[Scoped notifications]
    R --> W
```
Browser dan hosted auth merupakan trust boundary; FastAPI domain service memiliki keputusan dan mutation; repository adapter memiliki transaction boundary; worker tidak menulis ulang keputusan. Query service hanya membaca scope; model runtime tidak mengakses label ground truth. Admin menjalankan identity maintenance lokal/privileged, tidak memiliki approval bisnis. Seluruh komunikasi eksternal melalui HTTPS; local isolated network untuk DB/broker. C4 diagram adalah logical view, deployment profile di bab 16–17.

R02 trust boundary: operational data private; browser only Supabase Auth and bounded private notification or polling. All business data GET/mutation via FastAPI named permission, scope, assignment and field projection; backend role non-BYPASSRLS, transaction-local context. §29 canonical. Global admitted research artifact read-only, scoped binding/policy and decisions isolated.

---

# 05 / SRS — module catalog & navigation
| ID / priority | Module | Public capability | Local capability |
|---|---|---|---|
| M01 P0 | Risk Command Center | Live + snapshot | Full |
| M02 P0 | Live Transaction Monitoring | Bounded replay | Kafka replay |
| M03 P0 | Transaction Explorer | Scoped query | Full |
| M04 P0 | Fraud & Risk Decision Engine | Actual ML inference | Full |
| M05 P0 | Explainable AI Center | On-demand/exact verified cache | Full SHAP |
| M06 P1 | Fraud Network Intelligence | Bounded graph | Full graph |
| M07 P0 | Alert Management | Sandbox queue | Full |
| M08 P0 | Investigation & Case Management | Sandbox workflow | Full |
| M09 P0 | Risk Policy & Rules | Session-local drafts and approval demo | Full policy |
| M10 P1 | Risk Strategy & Financial Simulator | Interactive | Full |
| M11 P1 | Advanced Fraud Analytics | Scoped + snapshot | Full |
| M12 P1 | ML Laboratory | Actual experiment reports | Train/backtest |
| M13 P0 | Data Engineering & Quality | Event status, verified reports | Full pipeline |
| M14 P1 | MLOps & Model Governance | Registry reports; no deploy permission | Full lifecycle |
| M15 P0 | Identity & Access | Auth + limited demo | Full administration |
| M16 P0 | Observability & Audit | App metrics, scoped audit | Full infra |

18 main pages = 16 module routes + Login + About Project; nested routes and overlays are not counted as modules. Navigation groups: Workspace (M01–03), Fraud Operations (M04–09), Intelligence (M10–11), Engineering (M12–14), Administration (M15–16). M05/M06 also accessible contextually from transaction/case. Guided tour accessible from About and app shell.

---

# 06 / Functional specifications — M01 & M02
## M01 — Executive Risk Command Center / P0 / /overview
Actors: manager, analyst, viewer, engineer. Inputs: period, source, session, channel, label-maturity and model version filters. Output: reconciled KPI, trend, prioritized queue, freshness timestamp. Layout: analytical grid with compact KPI strip, risk trend, exposure breakdown, priority queue. No default hero banner.
| ID | Functional requirement | Acceptance / evidence |
|---|---|---|
| FR01.1 | Filter all widgets by same dataset, period, session; show currency and timezone | T01.1: totals match source query; changing filter updates all |
| FR01.2 | Separate predicted high risk, alert count, confirmed fraud, estimated loss | T01.2: unknown labels excluded from confirmed denominator |
| FR01.3 | Drill through to transactions/cases, show stale/offline indicators | T01.3: link retains filter; offline data labeled |
| FR01.4 | Compare periods using identical scope and show no denominator as N/A | T01.4: empty/zero scenarios verified |

## M02 — Live Transaction Monitoring / P0 / /live
Actors: analyst, engineer, demo. Inputs: scenario, replay speed, batch, pause/resume/stop. Output: ordered event feed, decision result, lag and quota. Public runs on-demand; local Kafka uses source event time and ingest time separately. Server validates scenario ID and sequence; source labels hidden until release time.
| ID | Functional requirement | Acceptance / evidence |
|---|---|---|
| FR02.1 | Start bounded replay, pause, resume, stop, reset only own session | T02.1: quota, state transition and cancellation enforced |
| FR02.2 | Emit event ID, event time, received time, status, correlation ID | T02.2: duplicates/late events visible and deterministic |
| FR02.3 | Subscribe to authorized live updates; reconnect via cursor | T02.3: reconnect retrieves missed events without duplicates |
| FR02.4 | Inspector shows amount, decision, version, reasons, error state | T02.4: inference failure never shown as approval |

## M01 — child requirement & verification contract
| Child FR / test | Operation / API | Acceptance criterion | Negative / boundary |
| --- | --- | --- | --- |
| FR01.1.001 / T01.1-001 | GET /analytics/summary (API-001) | same filter hash across all widgets | different session forbidden |
| FR01.2.002 / T01.2-002 | GET /analytics/risk-breakdown (API-002) | observed and predicted cohorts separate | unknown labels excluded |
| FR01.3.003 / T01.3-003 | GET /analytics/drilldown (API-003) | filter retained | stale snapshot labeled |
| FR01.4.004 / T01.4-004 | GET /analytics/compare (API-004) | equivalent period/filter | zero denominator N/A |

## M02 — child requirement & verification contract
| Child FR / test | Operation / API | Acceptance criterion | Negative / boundary |
| --- | --- | --- | --- |
| FR02.1.005 / T02.1-005 | POST /demo/sessions (API-005) | one active per owner and global cap | CAPTCHA/expired token or cap rejected |
| FR02.1.006 / T02.1-006 | GET /demo/sessions/{id} (API-006) | authoritative expiry and quota | cross scope denied |
| FR02.1.007 / T02.1-007 | POST /replay/start (API-007) | new pinned run, speed and quota | invalid scenario or duplicate active run rejected |
| FR02.1.008 / T02.1-008 | POST /replay/control (API-008) | pause/resume/stop at boundary, reset creates run; capacity extension/recovery conditional | invalid transition or stale version rejected; Q27–Q28 |
| FR02.1.009 / T02.1-009 | POST /demo/sessions/{id}/terminate (API-009) | revoke scope immediately | terminated session cannot write |
| FR02.2.010 / T02.2-010 | POST /replay/batch (API-010) | ordered results, atomic event commit | parallel same cursor/stale fence/partial fail |
| FR02.3.011 / T02.3-011 | GET /replay/{id}/events (API-011) | resync after reconnect | foreign cursor denied |
| FR02.4.012 / T02.4-012 | GET /replay/{id}/status (API-012) | inspector status, lag, quota | unscored no fake probability |

R02 M01/M02 acceptance: semantic KPI definitions §27; FR02.1 control includes PAUSED_CAPACITY/PAUSED_UNAVAILABLE, bounded manager extension or STOP; FR02.2 original-key recovery and suffix-new-key contract §18; FR02.3 minimal Realtime notification with authorized resync. Q25–Q28,Q36 required.

---

# 07 / Functional specifications — M03 & M04
## M03 — Transaction Explorer / P0 / /transactions
Actors: all authorized with field/tenant restrictions. Input: date, ID, source, channel, risk, decision, amount range and status. Output: stable cursor-paginated results; transaction detail with feature snapshot, decision versions and evidence. UI: full-width table with saved filters and contextual detail drawer.
| ID | Functional requirement | Acceptance / evidence |
|---|---|---|
| FR03.1 | Search/filter/sort on allowlisted fields; stable cursor and limit | T03.1: same ordered result; no cross-tenant row access |
| FR03.2 | Detail includes raw source references, decision history, related case | T03.2: IDs and model/policy version reconcile |
| FR03.3 | Export bounded authorized results; mask fields; spreadsheet-safe text | T03.3: export matches filter and cannot inject formulas |
| FR03.4 | Display source currency, demo context, label maturity and missing data | T03.4: no misleading conversion or unknown as legitimate |

## M04 — Fraud Detection & Risk Decision Engine / P0 / /engine
Actors: analyst/manager read; ML/data engineer prepares model; manager approves promotion. Input: validated event and point-in-time features. Output: calibrated probability, separate anomaly score, rule outcomes, recommended simulated action and model/policy version. UI: technical control workspace with decision trace.
| ID | Functional requirement | Acceptance / evidence |
|---|---|---|
| FR04.1 | Validate input and assemble feature vector using shared logic | T04.1: offline/online feature parity and prohibited fields absent |
| FR04.2 | Use approved champion and calibration artifact; score once per event | T04.2: golden inference and idempotent retry |
| FR04.3 | Evaluate versioned policy and capacity-aware costs | T04.3: deterministic policy/priority and audit reason |
| FR04.4 | Missing/stale artifact, timeout or stale features trigger degraded/review | T04.4: no fabricated probability or silent approve |

## M03 — child requirement & verification contract
| Child FR / test | Operation / API | Acceptance criterion | Negative / boundary |
| --- | --- | --- | --- |
| FR03.1.013 / T03.1-013 | GET /transactions (API-013) | stable keyset | unsupported sort denied |
| FR03.2.014 / T03.2-014 | GET /transactions/{id} (API-014) | exact decision/version/timeline | field-level projection |
| FR03.3.015 / T03.3-015 | GET /transactions/export (API-015) | authorized rows ≤1000 and sanitized CSV | formula injection/overlimit denied |
| FR03.4.016 / T03.4-016 | GET /transactions/{id}/provenance (API-016) | unit/source/maturity | hidden label excluded |
| FR03.1.017 / T03.1-017 | POST /views (API-017) | own scope only | unsafe filters rejected |
| FR03.1.018 / T03.1-018 | GET /views (API-018) | own saved views | other user denied |
| FR03.1.019 / T03.1-019 | DELETE /views/{id} (API-019) | delete own view | cross-user denied |

## M04 — child requirement & verification contract
| Child FR / test | Operation / API | Acceptance criterion | Negative / boundary |
| --- | --- | --- | --- |
| FR04.1.020 / T04.1-020 | GET /engine/features/{id} (API-020) | manifest parity and availability | future label never appears |
| FR04.2.021 / T04.2-021 | GET /engine/decisions/{id} (API-021) | exact pinned version | duplicate retry gives same result |
| FR04.3.022 / T04.3-022 | GET /engine/decisions/{id}/rules (API-022) | deterministic order/capacity | policy conflict reason |
| FR04.4.023 / T04.4-023 | GET /engine/status (API-023) | degraded/no fake p | stale bundle triggers unscored review |

R02 M03/M04 acceptance: field projection only through authorized API; SCORED/UNSCORED/INVALID/PAUSED matrix §14, conditional FK §22, IS-02–04; Q29,Q31,Q33. Do not label pause as committed decision.

---

# 08 / Functional specifications — M05 & M06
## M05 — Explainable AI Center / P0 / /explainability
Actors: analyst, manager, engineer, authorized viewer. Input: immutable feature snapshot and model artifact hash. Output: local SHAP contribution, base value, feature names/units, global importance from held-out sample and explanation metadata. Explainability is not causal evidence or proof of fraud. For tree models, explain raw model output (e.g. margin/log-odds) and present calibrated probability separately; explicitly label scales.
| ID | Functional requirement | Acceptance / evidence |
|---|---|---|
| FR05.1 | Generate local explanation on demand from exact model version | T05.1: SHAP additivity on declared output scale |
| FR05.2 | Show top risk-increasing/decreasing contributions and rule reasons separately | T05.2: same event reproduces reasons; no causal claim |
| FR05.3 | Global importance/segment insights from versioned sample | T05.3: source/split and sample size displayed |
| FR05.4 | Cache by event, snapshot, artifact and explainer version | T05.4: stale cache rejected; unavailable is explicit |

## M06 — Fraud Network Intelligence / P1 / /network
Actors: analyst, manager. Inputs: seed entity, time window, depth and source. Output: graph of observed customer–terminal or sender–receiver relations with risk overlays and entity inspector. Additional device/merchant links only for simulator. Network link is not proof of fraud.
| ID | Functional requirement | Acceptance / evidence |
|---|---|---|
| FR06.1 | Build time-bounded graph from allowed observed edges | T06.1: edge counts match transaction data and source |
| FR06.2 | Expand neighbors, filter, zoom and inspect entity/edge | T06.2: cap 200 nodes/400 edges public; accessible list alternative |
| FR06.3 | Degree/components and optional clustering with explainable provenance | T06.3: graph fixture yields expected values |
| FR06.4 | Link graph evidence to case without declaring linked entity fraud | T06.4: source/time recorded and case permission enforced |

## M05 — child requirement & verification contract
| Child FR / test | Operation / API | Acceptance criterion | Negative / boundary |
| --- | --- | --- | --- |
| FR05.1.024 / T05.1-024 | POST /transactions/{id}/explain (API-024) | exact snapshot/scale additivity | timeout explicit unavailable |
| FR05.2.025 / T05.2-025 | GET /explanations/{id} (API-025) | positive/negative and rule reasons | no causal claim |
| FR05.3.026 / T05.3-026 | GET /explainability/global (API-026) | version/sample size | wrong run denied |
| FR05.4.027 / T05.4-027 | GET /explainability/status (API-027) | exact cache key | stale artifact no cache reuse |

## M06 — child requirement & verification contract
| Child FR / test | Operation / API | Acceptance criterion | Negative / boundary |
| --- | --- | --- | --- |
| FR06.1.028 / T06.1-028 | GET /network (API-028) | observed time-bounded links | future edges excluded |
| FR06.2.029 / T06.2-029 | GET /network/entities/{id} (API-029) | expand bounded 200/400 | scope denial |
| FR06.3.030 / T06.3-030 | GET /network/metrics (API-030) | known degree/components | cap/truncation explicit |
| FR06.4.031 / T06.4-031 | POST /cases/{id}/graph-evidence (API-031) | observed provenance | foreign graph rejected |

---

# 09 / Functional specifications — M07 & M08
## M07 — Alert Management Center / P0 / /alerts
Actors: analyst, manager. Input: policy outcome, amount exposure, queue capacity, assignment, SLA. Output: deduplicated actionable alerts, triage state, priority and aging. Default sort: severity/exposure and event time with deterministic tie-break. SLA begins at alert creation; escalation configurable; no public background SLA guarantee.
| ID | Functional requirement | Acceptance / evidence |
|---|---|---|
| FR07.1 | Create one actionable alert per decision/policy and dedupe retry | T07.1: duplicate event generates one alert |
| FR07.2 | Filter, assign, acknowledge and dismiss with reason | T07.2: invalid transition and unauthorized assignment rejected |
| FR07.3 | Show queue capacity, SLA due time, aging and escalation status | T07.3: boundary-time test and backlog computed correctly |
| FR07.4 | Open/link investigation case with immutable alert context | T07.4: repeat action returns existing case |

## M08 — Investigation & Case Management / P0 / /cases
Actors: analyst (maker), risk manager (checker). Inputs: alert, evidence references, notes, proposed disposition. Outputs: decision, history, verified feedback label if justified. Workspace: queue, central evidence, right timeline/decision rail; mobile steps.
| ID | Functional requirement | Acceptance / evidence |
|---|---|---|
| FR08.1 | Create/assign case, inspect evidence, append notes and timeline | T08.1: evidence source and actor immutable |
| FR08.2 | Submit confirmed fraud/legitimate/inconclusive proposal with reason | T08.2: missing evidence/reason rejected |
| FR08.3 | Checker approves/rejects/returns; maker cannot self-approve | T08.3: same actor rejected, concurrent update conflict |
| FR08.4 | Record feedback availability time separately from event time | T08.4: unknown/inconclusive never promoted as negative labels |

## M07 — child requirement & verification contract
| Child FR / test | Operation / API | Acceptance criterion | Negative / boundary |
| --- | --- | --- | --- |
| FR07.1.032 / T07.1-032 | GET /alerts (API-032) | one actionable alert | duplicate decision suppressed |
| FR07.2.033 / T07.2-033 | POST /alerts/{id}/assign (API-033) | authorized assignee | foreign scope denied |
| FR07.2.034 / T07.2-034 | POST /alerts/{id}/transition (API-034) | acknowledge/dismiss/reassign guard | invalid transition rejected |
| FR07.3.035 / T07.3-035 | GET /alerts/queue-metrics (API-035) | SLA and backlog at cutoff | exact boundary test |
| FR07.4.036 / T07.4-036 | POST /cases (API-036) | one primary case/alert | retry returns same case |

## M08 — child requirement & verification contract
| Child FR / test | Operation / API | Acceptance criterion | Negative / boundary |
| --- | --- | --- | --- |
| FR08.1.037 / T08.1-037 | GET /cases (API-037) | assigned/own scope | cross scope denied |
| FR08.1.038 / T08.1-038 | GET /cases/{id} (API-038) | case timeline/evidence | restricted evidence excluded |
| FR08.1.039 / T08.1-039 | PATCH /cases/{id} (API-039) | valid assign/start | stale version rejected |
| FR08.1.040 / T08.1-040 | POST /cases/{id}/evidence (API-040) | allowed immutable reference | unsafe upload denied |
| FR08.2.041 / T08.2-041 | POST /cases/{id}/submit (API-041) | nonempty evidence/reason | missing evidence rejected |
| FR08.3.042 / T08.3-042 | POST /cases/{id}/decision (API-042) | distinct checker or labeled sandbox script | self approve local denied |
| FR08.3.043 / T08.3-043 | POST /cases/{id}/reopen (API-043) | new revision retains history | closed-only guard |
| FR08.4.044 / T08.4-044 | GET /cases/{id}/label-status (API-044) | mature released projection only | unknown not negative |
| FR08.4.045 / T08.4-045 | POST /labels/verify (API-045) | independent provenance | unverified/inconclusive not training negative |

R02 M07/M08 acceptance: escalation orthogonal, review active slot releases exactly once on closure/authorized dismissal, reopen reserves capacity; immutable approval hash and label correction as-of (§15,§27,§29). Q24,Q28,Q35.

---

# 10 / Functional specifications — M09 & M10
## M09 — Risk Policy & Rules Management / P0 / /policies
Actors: manager maker/checker; analyst read. Input: structured condition, priority, action, dataset compatibility and effective date. Output: immutable policy version, dry-run report, approval and activation record. Rules use allowlisted attributes/operators; no arbitrary evaluation or user code.
| ID | Functional requirement | Acceptance / evidence |
|---|---|---|
| FR09.1 | Draft, validate, version and diff rules with bounded typed DSL | T09.1: unsupported field/operator or invalid value rejected |
| FR09.2 | Dry-run policy on versioned data and show workload/cost | T09.2: no mutation of active policy or transactions |
| FR09.3 | Separate maker/checker, approve and activate atomically | T09.3: self-approval rejected; one active version per scope |
| FR09.4 | Roll back via new activation record; retain historical decision provenance | T09.4: old transaction still points to original policy |

## M10 — Risk Strategy & Financial Simulator / P1 / /strategy
Actors: manager, analyst, viewer/demo. Input: probabilities from selected model/run, costs, capacity, LGF and action effectiveness. Output: expected and realized-on-labeled-sample cost, confusion metrics, scenario comparison and assumptions. No real decline or financial advice; scenario changes do not modify active policy.
| ID | Functional requirement | Acceptance / evidence |
|---|---|---|
| FR10.1 | Configure costs, thresholds and review budget with validation | T10.1: negative cost, invalid probability and capacity rejected |
| FR10.2 | Compare approve, verify, review and decline vs baseline | T10.2: golden cost examples and assumptions reconcile |
| FR10.3 | Optimize within review capacity and approved action constraints | T10.3: selected strategy never exceeds K reviews |
| FR10.4 | Save/export scenario with dataset/model/parameters | T10.4: rerun reproduces output and marks simulation |

## M09 — child requirement & verification contract
| Child FR / test | Operation / API | Acceptance criterion | Negative / boundary |
| --- | --- | --- | --- |
| FR09.1.046 / T09.1-046 | GET /policies (API-046) | draft/master status | demo read sanitized |
| FR09.1.047 / T09.1-047 | POST /policies (API-047) | create own draft | master write denied demo |
| FR09.1.048 / T09.1-048 | PATCH /policies/{id}/draft (API-048) | typed DSL and version | arbitrary operator denied |
| FR09.1.049 / T09.1-049 | GET /policies/{id}/diff (API-049) | immutable diff | incompatible scope denied |
| FR09.2.050 / T09.2-050 | POST /policies/{id}/dry-run (API-050) | no active mutation | invalid cost rejected |
| FR09.3.051 / T09.3-051 | POST /policies/{id}/submit (API-051) | immutable submitted draft | missing dry-run denied |
| FR09.3.052 / T09.3-052 | POST /policies/{id}/approve (API-052) | distinct checker/local or scripted demo | self approve denied |
| FR09.3.053 / T09.3-053 | POST /policies/{id}/activate (API-053) | compatible new run only | no master mutation demo |
| FR09.4.054 / T09.4-054 | POST /policies/{id}/rollback (API-054) | new activation record | historical decision untouched |

## M10 — child requirement & verification contract
| Child FR / test | Operation / API | Acceptance criterion | Negative / boundary |
| --- | --- | --- | --- |
| FR10.1.055 / T10.1-055 | GET /strategy/options (API-055) | cost constraints and units | invalid currency combination denied |
| FR10.2.056 / T10.2-056 | POST /strategy/simulate (API-056) | golden costs | negative inputs rejected |
| FR10.3.057 / T10.3-057 | POST /strategy/optimize (API-057) | capacity constraint, online vs hindsight | infeasible explicit |
| FR10.4.058 / T10.4-058 | POST /strategy/runs (API-058) | immutable assumptions | foreign result denied |
| FR10.4.059 / T10.4-059 | GET /strategy/runs (API-059) | saved comparison | scope enforced |
| FR10.4.060 / T10.4-060 | GET /strategy/runs/{id}/export (API-060) | reproducible evidence | bounded export |

R02 M09/M10 acceptance: policy approval hash and verified activation, no mid-run bundle change; capacity-aware solver returns infeasible with unmet constraints, bounded public cohort (§27,§36). Q27,Q28,Q34,Q35.

---

# 11 / Functional specifications — M11 & M12
## M11 — Advanced Fraud Analytics / P1 / /analytics
Actors: manager, viewer, analyst, engineer. Inputs: dataset, window, segment, maturity and version. Outputs: volume/value, temporal distribution, behavioral cohorts, channel/segment performance, drill-through. Display sample sizes and uncertainty; avoid comparing heterogeneous datasets as if same population.
| ID | Functional requirement | Acceptance / evidence |
|---|---|---|
| FR11.1 | Explore temporal, segment and amount distributions | T11.1: aggregate filters reconcile with source |
| FR11.2 | Separate predicted rates from matured observed fraud rates | T11.2: denominator and availability dates shown |
| FR11.3 | Drill through, compare periods/cohorts with source provenance | T11.3: linked selection retains context |
| FR11.4 | Export charts/data, show small sample and missing data warning | T11.4: zero/low sample never rendered as certainty |

## M12 — Machine Learning Laboratory / P1 / /ml-lab
Actors: ML/data engineer, manager/viewer read. Local training and benchmark; public immutable report explorer. Inputs: dataset/feature version, split, seed, algorithm, hyperparameters, calibration. Outputs: run manifest, AP, PR curves, confusion, calibration, backtesting, cost, runtime and model card.
| ID | Functional requirement | Acceptance / evidence |
|---|---|---|
| FR12.1 | Train baseline and candidate models with reproducible config | T12.1: rerun within recorded tolerance |
| FR12.2 | Compare same splits, capacity and metrics; protect holdout | T12.2: test not used for tuning; report split IDs |
| FR12.3 | Record calibration and temporal backtesting with delayed labels | T12.3: time/label assertions pass |
| FR12.4 | Publish actual result report and artifacts, not fabricated metrics | T12.4: report hash links to run and dataset card |

## M11 — child requirement & verification contract
| Child FR / test | Operation / API | Acceptance criterion | Negative / boundary |
| --- | --- | --- | --- |
| FR11.1.061 / T11.1-061 | GET /analytics/series (API-061) | aggregate reconciliation | unsupported segment denied |
| FR11.2.062 / T11.2-062 | GET /analytics/cohorts (API-062) | maturity coverage | unknown not legitimate |
| FR11.3.063 / T11.3-063 | GET /analytics/segments (API-063) | linked filters | incompatible unit comparison N/A |
| FR11.4.064 / T11.4-064 | GET /analytics/export (API-064) | low sample warning | row cap |

## M12 — child requirement & verification contract
| Child FR / test | Operation / API | Acceptance criterion | Negative / boundary |
| --- | --- | --- | --- |
| FR12.1.065 / T12.1-065 | POST /local/experiments (API-065) | reproducible bounded local training | unadmitted dataset denied |
| FR12.2.066 / T12.2-066 | GET /experiments (API-066) | same split/capacity | holdout protection |
| FR12.3.067 / T12.3-067 | GET /experiments/{id}/evaluation (API-067) | calibration/temporal evidence | no metrics invented |
| FR12.4.068 / T12.4-068 | GET /experiments/{id}/report (API-068) | run hash/card | artifact publication permission |

---

# 12 / Functional specifications — M13 & M14
## M13 — Data Engineering & Quality Center / P0 / /data
Actors: engineer, admin read. Inputs: registered source, schema, data quality rule, replay scenario. Outputs: data lineage, validation status, quarantine, event logs and versioned Parquet. Public exposes bounded event status and actual local evidence; no unrestricted file upload.
| ID | Functional requirement | Acceptance / evidence |
|---|---|---|
| FR13.1 | Validate contracts, schema, timestamps, amounts and IDs | T13.1: invalid events rejected/quarantined with reason |
| FR13.2 | Version source, transformations and feature manifest | T13.2: lineage resolves source hash to run |
| FR13.3 | Replay/recover events with idempotency, retry and DLQ locally | T13.3: restart/fault test has no duplicated effect |
| FR13.4 | Track freshness, missingness, late events and parity | T13.4: injected anomaly detected with correct count |

## M14 — MLOps & Model Governance / P1 / /models
Actors: engineer maker; manager checker; viewer read. Input: experiment artifact, model card, gate report, approval. Output: versioned champion/challenger, monitoring reports, promotion and rollback events. Public registry explorer reflects deployed manifest and verified reports; model deployment via controlled maintainer CI, not public demo button.
| ID | Functional requirement | Acceptance / evidence |
|---|---|---|
| FR14.1 | Register model, feature schema, calibration and artifact hashes | T14.1: tampered/incompatible artifacts rejected |
| FR14.2 | Shadow test challenger and compare against promotion gates | T14.2: challenger cannot affect final decisions |
| FR14.3 | Require checker approval, controlled promote and rollback | T14.3: rejected/self approval cannot activate; rollback tested |
| FR14.4 | Track data/prediction drift and matured performance separately | T14.4: drift alert does not auto-promote retrained model |

## M13 — child requirement & verification contract
| Child FR / test | Operation / API | Acceptance criterion | Negative / boundary |
| --- | --- | --- | --- |
| FR13.1.069 / T13.1-069 | GET /data/quality (API-069) | schema violations and source | redacted invalid payload |
| FR13.2.070 / T13.2-070 | GET /data/lineage (API-070) | source→manifest→run | hash consistency |
| FR13.3.071 / T13.3-071 | POST /local/data/dlq/{id}/replay (API-071) | original ID preserved | unsupported schema remains quarantined |
| FR13.3.072 / T13.3-072 | GET /local/data/dlq (API-072) | reason and status | demo forbidden |
| FR13.4.073 / T13.4-073 | GET /data/pipelines (API-073) | freshness/parity | public report timestamp |

## M14 — child requirement & verification contract
| Child FR / test | Operation / API | Acceptance criterion | Negative / boundary |
| --- | --- | --- | --- |
| FR14.1.074 / T14.1-074 | GET /models (API-074) | actual registry reports | no fabricated champion |
| FR14.1.075 / T14.1-075 | POST /local/models/register (API-075) | hash and compatibility | tampered artifact rejected |
| FR14.2.076 / T14.2-076 | POST /local/models/{id}/shadow (API-076) | no policy effect | incompatible features rejected |
| FR14.2.077 / T14.2-077 | GET /models/{id}/evaluation (API-077) | shadow comparison | sample source displayed |
| FR14.3.078 / T14.3-078 | POST /local/models/{id}/submit (API-078) | validated gate report | missing gate fails |
| FR14.3.079 / T14.3-079 | POST /local/models/{id}/approve (API-079) | distinct checker | self approval denied |
| FR14.3.080 / T14.3-080 | POST /local/models/{id}/promote (API-080) | CAS compatible bundle | no unapproved promote |
| FR14.3.081 / T14.3-081 | POST /local/models/{id}/rollback (API-081) | prior approved bundle | incompatible runtime denied |
| FR14.4.082 / T14.4-082 | GET /models/{id}/drift (API-082) | separate data/prediction/performance | no auto-promote |

R02 M13/M14 acceptance: origin-aware inbox, exact warm-up parity, scoped release bindings and deployed hash verification before pointer activation (§16,§20,§28). Q25,Q30,Q33.

---

# 13 / Functional specifications — M15 & M16
## M15 — Identity & Access Management / P0 / /access
Actors: admin, all authenticated users for own preferences. Input: identity claims, role, permissions, session. Output: scoped access and audit. Supabase Auth public; local auth adapter with test accounts and equivalent permission contract. Public demo session has narrow permissions and expiry; no access to real admin accounts.
| ID | Functional requirement | Acceptance / evidence |
|---|---|---|
| FR15.1 | Authenticate and validate JWT signature, issuer, expiry, audience | T15.1: expired/tampered tokens rejected |
| FR15.2 | Server-side RBAC and tenant/session RLS | T15.2: direct API and DB cross-session tests deny access |
| FR15.3 | Manage role grants in privileged local/admin context with audit | T15.3: demo role cannot elevate privileges |
| FR15.4 | Theme/language preference, sign out and expiry | T15.4: expired session cannot continue writes |

## M16 — Observability & Audit Center / P0 / /system
Actors: admin, engineer, manager, scoped auditor. Input: application metrics, audit events, system status. Output: redacted structured logs, request IDs, p95, error rate, backlog, quota state. Public only measured app telemetry and exported local infrastructure reports. Local Prometheus/Grafana; no live infra claim from snapshots.
| ID | Functional requirement | Acceptance / evidence |
|---|---|---|
| FR16.1 | Record actor, action, target, time, before/after and correlation | T16.1: critical action has one immutable audit record |
| FR16.2 | Report latency, throughput, error and quota with time window | T16.2: measured values reconcile with test telemetry |
| FR16.3 | Health/degraded/offline state; redact secrets and sensitive data | T16.3: outage and log-secret checks pass |
| FR16.4 | Local metrics for Kafka lag, Redis, worker and recovery | T16.4: fault injection produces actual alerts and recovery evidence |

## M15 — child requirement & verification contract
| Child FR / test | Operation / API | Acceptance criterion | Negative / boundary |
| --- | --- | --- | --- |
| FR15.1.083 / T15.1-083 | GET /me (API-083) | verified JWT/grants | expired token denied |
| FR15.2.084 / T15.2-084 | GET /me/permissions (API-084) | server-derived scope | cross session denied |
| FR15.3.085 / T15.3-085 | GET /local/users (API-085) | redacted identity list | demo forbidden |
| FR15.3.086 / T15.3-086 | POST /local/users/{id}/grants (API-086) | least privilege audit | arbitrary role denied |
| FR15.3.087 / T15.3-087 | DELETE /local/grants/{id} (API-087) | revoke grant | scope check |
| FR15.4.088 / T15.4-088 | PATCH /me/preferences (API-088) | persist own | unsupported locale denied |
| FR15.4.089 / T15.4-089 | POST /me/sign-out (API-089) | terminate local session/public demo plus provider logout | expired token cannot mutate |

## M16 — child requirement & verification contract
| Child FR / test | Operation / API | Acceptance criterion | Negative / boundary |
| --- | --- | --- | --- |
| FR16.1.090 / T16.1-090 | GET /audit (API-090) | redacted scoped history | audit cannot be modified |
| FR16.2.091 / T16.2-091 | GET /system/quota (API-091) | resource usage timestamp and estimate | stale unknown fail closed |
| FR16.2.092 / T16.2-092 | GET /system/metrics (API-092) | actual telemetry | N/A absent source |
| FR16.3.093 / T16.3-093 | GET /system/health (API-093) | mode and component status | no credentials |
| FR16.3.094 / T16.3-094 | GET /audit/export (API-094) | redacted bounded scope | unauthorized audit denied |
| FR16.4.095 / T16.4-095 | GET /local/system/infra (API-095) | actual broker/cache metrics | public route absent |
| FR16.4.096 / T16.4-096 | GET /system/evidence (API-096) | local measured report | not live infra claim |

R03 M15/M16 acceptance: API-first scope resolution/private DB; API-005 verified-unscoped bootstrap only; typed non-login checker; notification revocation; per-operation reservation and actual/overrun accounting (§29,§36). Q07a/b,Q20a,Q30a,Q34a/b,Q35a,Q36.

---

# 14 / Business rules & decision semantics
| ID | Rule | Behavior |
|---|---|---|
| R01 | Simulated-only | No real payment, bank credential or monetary action |
| R02 | Source separation | Dataset/model/currency compatibility required; no blind merge |
| R03 | Point-in-time | Features available at decision time; label not input |
| R04 | Immutable decision | Persist model, calibration, feature and policy versions |
| R05 | Policy order | Safety/validity → mandatory review → cost/capacity policy; stable priority tie-break |
| R06 | Failure handling | Invalid input rejected; valid but unavailable scoring → REVIEW/UNSCORED only with known pinned bundle and capacity; otherwise pause; no fabricated p |
| R07 | Idempotency | Unique source/event/replay-run key within authorized scope; same original key/payload recovers unfinished progress or returns immutable terminal response; changed digest conflict; new suffix key after partial terminal |
| R08 | Alert/case | Unique actionable alert per decision; one primary case per alert |
| R09 | Label maturity | Unknown, pending, inconclusive excluded from verified training labels |
| R10 | Maker-checker | Requester cannot approve same policy/model/case/capacity revision; distinct typed actor and exact content hash; simulated checker only own sandbox |
| R11 | Version activation | Atomic activate; future effective time; historical decisions never overwritten |
| R12 | Demo limits | Server-enforced session/global quota; no client-only limits; API-005 bootstrap admission before active scope, atomic one active session/principal |
| R13 | Data provenance | All visualizations disclose source, mode, period and last refresh |
| R14 | Cost | No paid service or automatic upgrades; stop live demo if cap reached; record actual overrun separately, never discard spent compute |
| R15 | Privacy | Synthetic/authorized data only; no PAN, CVV, real customer PII |
| R16 | Export | Scoped, bounded, redacted, formula-safe and audited |

Decision states: APPROVE, VERIFY, REVIEW, DECLINE (simulated). Scoring status: SCORED, UNSCORED, INVALID. A risk level describes calibrated probability, not ground truth; anomaly score is independent. Threshold bands are scenario-configurable (default display bands: 0 ≤ S < 30; 30 ≤ S < 60; 60 ≤ S < 90; 90 ≤ S ≤ 100); final values must be selected on tuning data and recorded, not assumed operationally optimal. Capacity breach cannot auto-approve high-risk events; retain review queue or explicitly pause replay.

## Deterministic decision table & rule conflict contract
| Stage | Condition | Result / invariant |
| --- | --- | --- |
| 1 | Auth/scope invalid | 401/403/404; no score or state mutation |
| 2 | Schema/source/amount invalid | 422 INVALID; quarantine metadata only; no decision |
| 3 | Pinned compatible bundle known but transient scoring failure, feature stale, timeout | UNSCORED + REVIEW only if policy can be safely evaluated for mandatory review and both capacities available; p/risk band null; else pause; missing/unverified bundle or deployment hash mismatch always pause |
| 4 | Mandatory safety rule | Restrict eligible action; REVIEW always wins over APPROVE; conflicting mandatory actions → REVIEW + conflict audit |
| 5 | Ordinary rules | Sort ascending numeric priority (1 highest), then stable rule UUID; first matching action restriction applied; equal-priority conflicting actions → REVIEW and policy conflict; reject conflicting draft during dry-run when detectable |
| 6 | No mandatory action | Choose lowest expected cost among eligible actions under capacity; ties prefer VERIFY then REVIEW then DECLINE then APPROVE, provided slot available |
| 7 | Commit | Pin version, reasons, capacity reservation, canonical feature state, outbox and audit |
Mandatory REVIEW with no admission budget or active slot: PAUSED_CAPACITY, no decision or cursor advance; unavailable scoring follows same rule. Invalid event is quarantined, not a review. Recovery per §27: release active slot via closure/dismissal; if interval admission exhausted, explicit bounded budget extension by Risk Manager (sandbox simulated approval) or stop run; no implicit time jump. No automatic decline or approve solely on missing model. Risk band determined by unrounded score; display rounding does not change band. R05 and R06 govern all simulation modes. Rule DSL: allowlisted typed field, operator (=, !=, <, ≤, >, ≥, IN), bounded AND/OR groups max depth 3, max 20 conditions/rule and 50 rules/version; no arbitrary code, regex or SQL; type mismatch fails validation. Approval does not activate; activation is separate with effective_at and expected active version. Public draft policy can be applied only to own replay and compatible release bundle; no master policy changes.

## R02 canonical decision integrity (R04–R07)
| Outcome | Transaction / decision | Required provenance | Action / reason |
| --- | --- | --- | --- |
| SCORED | both committed | scoped pinned bundle + same-transaction feature snapshot + finite p in [0,1] | eligible policy action; risk band from unrounded p |
| UNSCORED | both committed only with known compatible binding and both review capacities | pinned bundle, nullable snapshot, p/anomaly/risk band null, failure reason | REVIEW; actionable alert and slot atomically committed |
| INVALID | quarantine metadata only; neither transaction nor decision | source order/digest/failure code | no action; authorized skip separate |
| PAUSED_CAPACITY / PAUSED_UNAVAILABLE | no decision or transaction for blocked event; committed prefix remains | blocked order, reason, run/bundle when known | no action; resume or stop explicitly |
Case/alert outcome is not payment execution. Risk score is not manufactured when model fails. Quarantine and pause remain distinct from terminal source event states.

---

# 15 / UML — use case & state model
**UML use-case overview**

```mermaid
flowchart LR
    A["Fraud Analyst"]
    R["Risk Manager"]
    E["ML/Data Engineer"]
    V["Viewer / Recruiter"]
    U1["(Monitor / investigate)"]
    U2["(Approve case / policy)"]
    U3["(Train / register model)"]
    U4["(View reports / demo)"]
    A --> U1
    R --> U2
    E --> U3
    V --> U4
    R --> U4
    A --> U4
```

**UML case state machine**

```mermaid
stateDiagram-v2
    [*] --> OPEN
    OPEN --> ASSIGNED: assign
    ASSIGNED --> INVESTIGATING: start
    INVESTIGATING --> PENDING_APPROVAL: submit
    PENDING_APPROVAL --> CLOSED: approve
    PENDING_APPROVAL --> RETURNED: return
    RETURNED --> INVESTIGATING: revise
    CLOSED --> INVESTIGATING: reopen / new revision
```

Case state transitions: OPEN → ASSIGNED → INVESTIGATING → PENDING_APPROVAL → CLOSED or RETURNED (back to INVESTIGATING). Escalation is an attribute/event with reason and owner, not a substitute for disposition. CLOSED requires checker, disposition and timestamp; reopening requires manager reason and new revision. Alert states NEW → ACKNOWLEDGED → LINKED or DISMISSED; duplicates are suppressed with references. Label presentation states UNKNOWN/PENDING → CONFIRMED_FRAUD, CONFIRMED_LEGITIMATE or INCONCLUSIVE (verified storage status VERIFIED_FRAUD/VERIFIED_LEGITIMATE; WITHDRAWN invalidates eligibility); only verified labels with availability date are eligible. Simulated source ground truth is released by schedule, not by model decision.

## UML transition contracts
State names canonical for API/DB; every transition requires expected_version and audit event. Reject returns case to RETURNED with rejection reason (does not imply legitimate). Escalation remains orthogonal.
| Object | From → to | Actor / guard |
| --- | --- | --- |
| Replay | CREATED → RUNNING → PAUSED / PAUSED_CAPACITY / PAUSED_UNAVAILABLE → RUNNING | Owner; valid lease, quota/cursor, capacity/runtime guard |
| Replay | RUNNING/any PAUSED state → STOPPED; RUNNING → COMPLETED | Owner stop / end of source; stop at event boundary |
| Replay | Any active → EXPIRED; STOPPED/COMPLETED → new CREATED | Server expiry; reset makes new run; old run immutable |
| Alert | NEW → ACKNOWLEDGED; ACKNOWLEDGED → LINKED | Assigned analyst/manager; one case per alert |
| Alert | NEW/ACKNOWLEDGED → DISMISSED | Analyst with reason, manager review if configured; not label |
| Alert | ACKNOWLEDGED → ACKNOWLEDGED | Reassign by manager, increment version |
| Case | OPEN → ASSIGNED → INVESTIGATING | Manager/authorized analyst, scope and assignment |
| Case | INVESTIGATING → PENDING_APPROVAL | Maker; evidence, reason, proposed disposition and revision |
| Case | PENDING_APPROVAL → CLOSED / RETURNED | Distinct checker; approve or reject/return with reason |
| Case | RETURNED / CLOSED → INVESTIGATING | Maker revise returned; manager reopen closed with reason/new revision; old label superseded, not deleted |
| Policy | DRAFT → SUBMITTED → APPROVED / REJECTED | Maker submit dry-run, distinct checker approve/reject |
| Policy | APPROVED → ACTIVE → SUPERSEDED | Activation transaction and compatible bundle; rollback creates activation record |
| Bundle | REGISTERED → VALIDATED → SHADOW_TESTED → APPROVED → STAGED → DEPLOYED → VERIFIED → ACTIVE → RETIRED | Engineer maker; manager checker; fail gate → REJECTED/FAILED_DEPLOYMENT; rollback through verified deployment (§28) |
| Label | UNKNOWN → PENDING → VERIFIED / INCONCLUSIVE | Source schedule or verified independent evidence; append correction version |
**Policy lifecycle — separate approval and activation**

```mermaid
stateDiagram-v2
    [*] --> DRAFT
    DRAFT --> SUBMITTED: dry-run and submit
    SUBMITTED --> APPROVED: exact target hash and distinct checker
    SUBMITTED --> REJECTED: reason
    REJECTED --> DRAFT: new version
    APPROVED --> ACTIVE: activate bundle
    ACTIVE --> SUPERSEDED: new activation
    SUPERSEDED --> ACTIVE: approved rollback
```

## R02 exceptional transitions & approval guards
| Object / event | Guard | Result |
| --- | --- | --- |
| Alert escalation / reassignment | Assigned analyst or manager per permission; expected version; reason | Same state with owner/SLA event; no implicit disposition; a linked alert cannot be dismissed while case remains active |
| Case reopen | Manager, closed case, active slot available, new revision | INVESTIGATING; append label correction/withdrawal effective now, historical as-of unchanged |
| Draft edit after submission | Only return/reject/withdraw then create revision; never mutate submitted hash | Previous approval ineligible; new submit required |
| Two checker requests | Under lock compare revision/hash/state and active grant | First valid decision succeeds; stale second 409 |
| Revoked checker/expired session | Revalidate at commit | 403/404, no mutation |
| Simulated checker | Non-login sandbox SYSTEM profile, scope/purpose verified, exact target hash, simulated flag | Only own scoped case/policy; never global model release |
| Activation mismatch | Expected active pointer + verified manifest + compatible deployment | HOLD/409; previous pointer unchanged |
Approval target_hash covers immutable submitted content only: evidence references/checksums, proposed reason/disposition, revision, policy/rules, capacity command or bundle content_hash as applicable. Exclude approval IDs, checker outcome, deployment evidence and envelope hash; see §28 for canonical encoding. Approve/reject/return records immutable; no approval transfer. Case resolution frees concurrent slot exactly once, reopen reacquires it. A submitted revision cannot be edited in place.

---

# 16 / Architecture — local full environment
**Local full engineering architecture**

```mermaid
flowchart TB
    S["Dataset replay / simulator"]
    API["FastAPI / validation + shared feature / ML / policy"]
    DB["PostgreSQL / transaction + decision + outbox"]
    R["Redis / derived feature cache"]
    K["Kafka KRaft / event broker"]
    W["Worker / alerts / enrichment / analytics"]
    ML["MLflow + Parquet / training / registry"]
    UI["Next.js workspace"]
    O["Prometheus / Grafana / metrics + traces"]
    S -->|events| API
    UI -->|HTTP| API
    API -->|atomic commit| DB
    API -->|cache| R
    DB -->|outbox relay| K
    K -->|consume| W
    W -->|idempotent effects| DB
    ML -->|approved artifact| API
    API -->|telemetry| O
    W -->|telemetry| O
```

Local Docker Compose profiles: core (web, API, Postgres, Redis, Kafka KRaft, worker); research (MLflow, training runner, Parquet/artifacts); observe (Prometheus/Grafana). Optional profiles start only when needed to fit RAM. Shared SQLAlchemy/Alembic migrations; local auth adapter or local Supabase for parity tests. Reverse proxy/HTTPS only if exposing a private test; no public tunnel required.
Synchronous path: validate and reserve idempotency key → read ordered features → score → evaluate policy → atomic commit decision, feature state, audit, outbox → respond. Asynchronous: outbox dispatcher to Kafka → worker dedup → alert enrichment/analytics/reconciliation. Redis cache is derived, not authoritative. Feature-state commit is serialized per source/entity or protected by transaction locks; for multi-entity events lock in stable order. Replay event order and tie-break by stable source sequence/event ID; late events quarantined or scored using explicit as-of reconstruction; no retroactive changes to past decisions.

## Event topology and ordering
Kafka local topics are single-node, 3 partitions as initial test configuration (not HA); retention 24h/size cap 256 MB per topic initially, reconcile against local disk; DLQ 7 days bounded 128 MB. Partition key source/session/customer; terminal/receiver state coordinated by DB version and sorted locks. Consumer groups independently commit offsets only after durable inbox effect. No TransactionReceived consumer may double-score a synchronously committed event: ingestion topic is optional transport for local source, sole scoring owner assigned per replay run; decision.created is published only after commit.
| Topic / major | Producer → consumer group | Effect / partition |
| --- | --- | --- |
| transaction.received.v1 | Replay adapter → scoring | Optional local ingestion; canonical event key; source/session/customer |
| decision.created.v1 | Outbox → alerts, analytics, telemetry | One actionable alert; aggregate idempotently by decision ID |
| alert.created.v1 | Alert worker → case/analytics | Notify; no auto case duplication |
| case.updated.v1 | Case service → audit projections | Refresh case/status, case ID |
| label.available.v1 | Label service → evaluation | As-of maturity, tx ID; private payload |
| policy.activated.v1 | Policy service → cache invalidation | Scope/release version |
| model.activated.v1 | Registry → runtime | Bundle version; existing run pinned |
| quality.violation.v1 | Validation → observability | Redacted summary; source |
| dlq.v1 | Worker → recovery | Authorized re-drive; original ID retained |
Event envelope: event_id UUID, event_type, schema_version major.minor, aggregate_id, scope_id, correlation_id, causation_id nullable, occurred_at UTC, source_event_time nullable, received_at UTC, producer, payload_hash, payload. Additive optional fields minor; breaking changes new major topic; unknown major quarantined. Per-key ordering only, no global Kafka order guarantee. Out-of-order feature-affecting events quarantined or processed in explicit separate reconstruction run; committed history unchanged.

R02 event identity: origin_namespace (registered immutable producer/source ID) + event_id + scope_id, payload digest and schema version. Inbox deduplicates per consumer, scope, origin and ID; local outbox link required only for local-origin deliveries. External events carry validated immutable envelope and no outbox FK. Hash conflict quarantined. Source ordering is stable per run, partition ordering is advisory for cross-entity updates; database locks/CAS remain authority. Acknowledgement only after inbox+effect commit. Recovery from broker outage reuses identity, never regenerates event ID.

---

# 17 / Architecture — public zero-cost environment
**Public cloud architecture — Rp0**

```mermaid
flowchart TB
    U["Browser / recruiter"]
    N["Next.js on Vercel Hobby / replay controller + UI"]
    A["Supabase Auth / JWT / session"]
    F["FastAPI on Vercel / bounded inference / policy"]
    P["Private Supabase PostgreSQL / RLS + quota + inbox/outbox"]
    R["Supabase Realtime / minimal private notification"]
    L["Local research / CI / verified artifact + snapshot"]
    U -->|HTTPS| N
    N -->|authenticate| A
    N -->|bounded batch| F
    F -->|atomic decision| P
    P -->|committed updates| R
    R -->|session subscription| N
    L -->|approved model| F
    L -->|verified reports| N
```

Vercel Hobby hosts Next.js and lightweight Python/FastAPI functions; Supabase Free provides PostgreSQL, Auth, bounded Realtime. Serverless event adapter uses transactional database inbox/outbox and request-driven bounded draining, not a perpetual consumer. Client triggers small batches from authorized scenario references; server owns cursor, quota and state. Public scoring can use Postgres rolling-state rows, with same feature algorithm as local. Realtime subscriptions scoped to own session; reconnect via cursor-based HTTP resync. If Realtime unavailable, capped polling with backoff.
Use separate frontend/API deployments only if build requires; restrict CORS and validate auth on both. No background thread, Kafka/Redis/MLflow server or training requirement in cloud. Snapshot site includes actual benchmark artifact metadata; when API sleeps, project paused or quota reached, show clear read-only mode. Technical PoC must prove packaging, memory, cold/warm latency, SQL connection pooling, auth/RLS, parity, Realtime and no paid plan before selecting final runtime. Vercel WebSocket capabilities have evolved [S05]; this design deliberately does not depend on persistent sockets.

## Independent zero-cost showcase & cloud adapter
**Public deployment — independent static fallback**

```mermaid
flowchart TB
    B[Recruiter / portfolio links] --> V[Vercel Hobby / Next.js]
    B --> G[GitHub Pages / static evidence]
    V --> F[FastAPI / bounded inference]
    V --> A[Supabase Auth]
    F --> P[Supabase Postgres / transaction + outbox]
    P --> R[Realtime / own scope]
    R --> V
    L[Local verified reports + approved bundle] --> F
    L --> G
    L --> V
```
Two independent URLs in portfolio and README; GitHub Pages is a static export (no SSR, Auth, DB or API dependency), contains only admitted evidence, build/release timestamps and methodology. Local-only engineering views publish verified report manifest and explicit unavailable state. Public outbox drain: bounded same-request or next authorized request (max 5 items/attempt); synchronous critical alert row committed with decision; async enrichment may remain pending until next request/maintainer sweep. Public never claims continuous worker or guaranteed eventual drain without traffic. After missed Realtime signal, HTTP cursor resync is authoritative. Public frontend/backend may share Hobby team budget; separate projects do not reset team limits.

R02 Realtime sends minimal opaque notification only with current session eligibility; HTTP API provides details/resync. If active subscription revocation cannot be enforced within free-tier, use authorized capped polling. No direct operational SELECT. Model runtime verifies scoped pinned bundle and deployment hash (§28). Per-operation resource admission §36 applies to all requests, independent Pages remains static and not live inference.

---

# 18 / UML — sequence & reliability
**UML sequence — scoring and asynchronous processing**

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as API
    participant M as ML + policy
    participant D as Database
    participant W as Worker
    B->>A: 1. Replay batch + key
    A->>D: 2. Check scope / reserve / features
    D->>A: 3. Feature state / version
    A->>M: 4. Score + evaluate
    M->>A: 5. Probability + action
    A->>D: 6. Commit decision + progress + critical alert + outbox
    D->>A: 7. Commit ACK
    A->>B: 8. Result + cursor
    D->>W: 9. Outbox / event
    W->>D: 10. Idempotent enrichment / metrics
    D->>B: 11. Scoped live update
```

## Consistency and recovery contract
Reserve quota, idempotency and feature-state update in transaction-safe flow; do not charge duplicates. Store request digest and decision version. For synchronous model calls outside database transaction, acquire expiring reservation with owner/fencing token; commit only if token/current feature version matches, retry on conflict. Failed reservation is reclaimable; never expose partial score as decision. On local Kafka worker, acknowledge offset after durable inbox effect; duplicate delivery is normal. Outbox relay can publish twice; consumers use unique inbox keys. At-least-once delivery + idempotent business effects, not exactly-once end-to-end.
Retry transient errors with capped exponential backoff + jitter (e.g. 1s, 2s, 4s; max 3); permanent schema errors quarantined. Public processing bounded per request; next request resumes pending items, session expiry stops new work. Dead-letter replay requires authorized operator, original event link and audit. Sequence records correlation ID; log raw labels/PII never. Test kill/restart, delayed event, concurrent duplicate, broker outage and DB timeout.

## Atomic commit, leasing, cursor and reservation specification
Processing unit = one event; batch ≤5 ordered contiguous events; public one active batch lease per replay run. Transaction A reserves idempotency (scope, operation, key, digest), quota for maximum work, expected cursor, pinned bundle and feature row versions; reserve lease 30s initial, fencing epoch monotonically increases on recovery. No DB transaction remains open during inference. Compute from prior committed state and released labels as-of simulation clock. Transaction B acquires required rows in global lock order (§36 FSC-02), including quota rows before run and feature keys, verifies lease not expired, epoch, versions, cursor and same bundle; commits immutable event/decision, feature update, audit, actionable alert, outbox, capacity reservation/consumption and next cursor together. Cursor advances only across contiguous terminal events (COMMITTED or explicitly quarantined via audited skip). Invalid event never becomes scored transaction; permanent quarantine blocks until owner-authorized skip with reason. Each event commit atomically appends durable progress to original request. Terminal response is finalized from progress; same key/digest returns immutable terminal response or recovers unfinished original request. Conflicting digest returns 409. Only a terminal partial response permits a new key for unresolved suffix and current cursor; original response remains immutable. No parallel event for same run; local multi-run concurrency protected by scoped feature keys and row versions.

Quota: reserve before work, count processed committed events once; actual resource budget also charges failed attempts and repeated computation (separate from business transaction count). Settle actual usage or conservative debit even after failure/expiry; release unused reservation only, never refund consumed compute; overrun records and protection per §36 FSC-02. A stale worker may not commit after expiry; cleanup uses epoch comparison. Capacity admission and active slot reserved/consumed in the same decision commit; admission count is monotonic within interval; active slot released exactly once on final case closure or authorized dismissal. Reopen must reserve active slot before transition, without charging new admission for same case. Reconcile both ledgers per §27.
**Transaction processing states**

```mermaid
stateDiagram-v2
    [*] --> RECEIVED
    RECEIVED --> RESERVED
    RESERVED --> PROCESSING
    PROCESSING --> COMMITTED: atomic transaction
    PROCESSING --> RETRYABLE: transient failure
    PROCESSING --> PAUSED_CAPACITY: no review slot
    PROCESSING --> PAUSED_UNAVAILABLE: no compatible runtime
    PAUSED_CAPACITY --> RESERVED: guard satisfied / new request
    PAUSED_UNAVAILABLE --> RESERVED: runtime verified
    PROCESSING --> QUARANTINED: permanent invalid
    RETRYABLE --> RESERVED: new fence
    COMMITTED --> DISPATCHED: outbox delivery
    QUARANTINED --> SKIPPED: authorized audit
    DISPATCHED --> [*]
    SKIPPED --> [*]
```
Failure contract: network loss after commit → GET status or same idempotency retry; lease expiry → 409 LEASE_EXPIRED, stale commit rejected; version conflict → 409 FEATURE_VERSION_CONFLICT, reload and retry capped; provider timeout → 503 SCORING_UNAVAILABLE or committed UNSCORED REVIEW only when §14 guard passes; deployment mismatch always pauses. If batch event 3 fails, events 1–2 remain committed, 4–5 NOT_ATTEMPTED; return ordered result and committed cursor; no silent skip. Worker commits inbox+effect then offset, retries use same original event ID; reconciliation compares distinct committed decisions, alert keys and outbox/inbox counts. Tests Q01–Q04/Q15 and TN15/TN17.

Commit guard also checks scope/session expiry and ACTIVE state under lock; no commit after termination/expiry. On expiry, invalidate lease epoch, release unused quota and stop source clock. Any committed prefix remains durable. For quarantined event, store source order + failure digest in dead_letters; authorized skip is a distinct audited operation (local operator or own sandbox permitted recovery command), does not create a transaction or consume review slot. Resume only after skip/recovery or verified capacity recovery (§14, §27); cursor is last terminal source order. No implicit clock jump.

## R02 canonical replay protocol (AUD2-001,002,007)
| Request state | Durable fields / recovery |
| --- | --- |
| RESERVED | Original run, expected cursor, ordered source orders/IDs/digests, request hash, reserved resource units, epoch, expiry; no event commit |
| PROCESSING | Append per-event progress in same transaction as business effect and cursor; store source order, outcome, transaction/decision IDs, response summary, consumed resource estimate |
| PARTIAL_IN_PROGRESS | Crash or lost terminal response: same original key/digest reclaims expired lease with higher epoch and fresh reservation for unresolved work; reconstruct prefix, resume only unresolved contiguous events; no new key until terminal response |
| COMPLETED / PARTIAL_TERMINAL / FAILED_TERMINAL | Persist immutable response and final cursor under lock; original key returns exactly stored response; suffix after partial terminal uses new key and current cursor |
| PAUSED_CAPACITY / PAUSED_UNAVAILABLE | Persist partial terminal response with blocked order; no cursor movement for blocked event; RESUME validates recovery guard and next request uses new key |
| Expired/terminated run | Refuse new effects; preserve committed prefix, finalize interrupted request with read-only status only for still-authorized owner; expired session access denied |
Original digest covers operation, run, expected cursor, batch size and server-selected immutable source manifest; server records selected orders before inference. On recovery, original cursor need not match current cursor if every advance is explained by durable original-request progress. New key with stale cursor is 409 CURSOR_CONFLICT. Concurrent same-key requests return 409 REQUEST_IN_PROGRESS + retry hint, or terminal response when available; different digest always 409. Lease recovery uses epoch plus owner; terminal response is stored under lock before HTTP response. Do not rely on client-provided event IDs or mutate terminal response. Source order and run are part of unique business key; all persisted progress references same scope. At terminal partial, suffix is derived server-side from current cursor and requested batch limit; no skipped orders.
**R02 interrupted batch recovery sequence**

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as API
    participant D as Database
    B->>A: Original key + cursor 10 + batch 5
    A->>D: Reserve original request / epoch 1
    A->>D: Commit order 11 + durable progress
    A->>D: Commit order 12 + durable progress
    Note over A,D: Crash before terminal response
    B->>A: Same original key and payload
    A->>D: Reclaim expired lease / epoch 2
    D->>A: Prefix 11–12 / cursor 12
    A->>D: Process order 13 or pause
    A->>D: Finalize terminal response
    A->>B: Immutable result + cursor
    B->>A: New key for suffix only if terminal partial
```
Resource attempts charged even if no business event commits. Q25–Q28 validate all paths including K=0, expired lease and retry after partial terminal.

---

# 19 / Data architecture & dataset strategy
| ID | Source & size (published) | Role & restrictions |
|---|---|---|
| DS-A | Fraud Detection Handbook: 1,754,155 transactions; 14,681 fraud (~0.84%) [S01] | Primary card simulation; customer-terminal links, timestamps, amount |
| DS-B | PaySim: 6,362,620 transactions; 8,213 fraud (~0.129%) | Secondary mobile money benchmark; verify file counts; exclude four balance fields per source [S03] |
| DS-C | IEEE-CIS, competition labeled train data | Separate e-commerce benchmark; agree rules before download; no unauthorized redistribution [S04] |
| DS-D | Custom seeded simulator | Public demo, drift scenarios, workflow/recovery testing; synthetic only |

Dataset admission: record source URL, version/date, checksum, license/terms and approval, size, class count, schema, limitations and split boundaries. Do not redistribute source data or derivative artifacts unless terms permit. If Handbook dataset redistribution unclear, regenerate permitted sample or use self-generated DS-D for public replay; research stays local. Verify model artifact publication permission separately. IEEE-CIS benchmark uses labeled train data only with temporal holdout; competition test labels unavailable. No claim of real-world performance from simulation.
Currency: preserve source-native amount and explicit currency/unit; Handbook/PaySim values not converted to IDR by assumption. Custom DS-D may be IDR; financial scenarios use explicit currency and assumptions. Do not aggregate incompatible units. No fabricated device/IP/location added to primary model; synthetic metadata marked. Source labels and fraud scenario identifiers isolated from inference. Dataset counts above are source-reported, not locally profiled.

## Dataset admission & external validity
DS-A generator creates scenario-specific patterns (high amounts, terminal compromise, customer behavior); never treat synthetic performance as production validation. Store generator version, seed, scenario parameters, fraud scenario ID private, and source license evidence. Scenario-level test by fraud pattern; scenario holdout on separate generated DS-D population/seed excluding held-out rule from training; report as controlled distribution shift, not real-world generalization. Cold-start customer/terminal cohorts, ablate dominant amount/velocity features, drift and class-prevalence stress, rule-only baseline. DS-B exclude all four balance fields and isFlaggedFraud; DS-C train-only labeled chronological benchmark, anonymous fields reviewed for leakage and time availability. Cross-dataset comparison is independent domain-specific model, no blind concatenation or transfer claim. Dataset admission sign-off at G3: source terms, training use, derived artifact redistribution, public sample redistribution assessed separately; any uncertain license blocks publication, use self-authored DS-D only if compatible model legally publishable. Dataset card includes sample counts, split cutoffs, units, label mechanism, intended and excluded uses.

---

# 20 / Data contracts, feature store & quality
| Contract | Required fields / semantics |
|---|---|
| TransactionEvent v1 | schema_version, event_id, scope_id, replay_id, session_id optional public, source_id, source_tx_id, event_time UTC, received_at UTC, amount decimal, currency/unit, customer/entity token, counterparty token where available, channel optional, payload_hash |
| LabelEvent v1 | event_id, label_status, label_available_at, label_source, evidence_ref, verified_by, version |
| DecisionEvent v1 | decision_id, event_id, correlation_id, score_status, probability nullable, anomaly nullable, action, reason codes, feature_snapshot_id, model/policy/calibration version, decision_at |
| FeatureManifest | ordered names/types, units, missing strategy, availability rule, schema hash, code version, dataset profile |

Validation: Pydantic for API; Pandera for datasets; quarantine invalid schema/type, negative amount for payment domain, unknown source, nonfinite numbers, invalid date, duplicate conflicting payload; missing optional fields flagged not imputed silently. Persist UTC; display user locale timezone (default Asia/Jakarta for ID, UTC toggle). Amount fixed precision decimal; currency rounding applied only at presentation. Feature lineage: raw immutable manifest → cleaned Parquet → point-in-time transformed dataset → split → model → decision.
Online features: transaction amount; hour/day; previous count/sum/mean in 1h/24h/7d windows; customer/terminal history and time-since-last; risk history using matured labels only. Use prior events by (event_time, event_id), including only events observable at decision time. Historical warm-up excluded from evaluation. Cold-start feature defaults and missing flags versioned. Source-specific feature schemas; parity fixtures compare local Redis-backed state and cloud Postgres state. Graph features only if available online; no future network topology.

## Clock, feature & data quality contract
| Field / rule | Semantics |
| --- | --- |
| source_event_time | Original UTC timestamp; step-based dataset mapped to declared synthetic origin and granularity, no false precision |
| simulation_clock | Server-owned logical replay time; monotonic per run; speed controls wall cadence only |
| received_at / decision_at / completed_at | Server UTC actual processing timestamps; latency uses monotonic duration, not event clock |
| label_available_at | Simulation timeline cutoff; separate observed/verified timestamps and release source |
| ordering | source_event_time + stable source sequence/event ID; same timestamp only earlier committed ordered events |
| feature availability | Prior events with observable_at ≤ simulation_clock and order < current; released verified labels only |
| warm-up | Initialize from admitted historical prefix; no future/test-label information; warm-up excluded metrics |
| late event | Reject/reconstruct separately; no retroactive updates to historical scores |
| feature state | Scope/entity/window key; version, last_order, expiry, sums/counts/history; DB canonical, cache version checked |
| quality thresholds | 100% required field validity on admitted rows, zero prohibited columns, zero duplicate conflicting key; optional missingness reported by segment; quarantine counts reconciled |
| schema evolution | Additive optional change minor; breaking change new manifest + adapter + bundle validation |
**Data lineage and label separation**

```mermaid
flowchart LR
    A[Admitted raw manifest] --> B[Validated Parquet]
    B --> C[As-of feature builder]
    L[Private ground truth] --> M[Release schedule / verified label]
    M --> C
    C --> D[Temporal splits]
    D --> E[Training + calibration + policy]
    E --> F[Immutable bundle]
    F --> G[Live inference]
    G --> H[Decision + snapshot]
    H --> I[Evidence / reports]
```
Ground truth is never exposed to feature builder before label release; label eligibility governed by verified domain, not analyst prediction. Data quality evidence records rule ID, row count, sample redacted reference, threshold, severity, run ID and source checksum. Online/offline parity compares ordered values, missing flags, types and tolerances (integer exact; float abs ≤1e-8 initially; model golden probability ≤1e-6, revise only via recorded gate).

## R02 deterministic warm-up, clock and feature parity
| Rule | Canonical behavior |
| --- | --- |
| Stable order | Sort admitted manifest by source_event_time, stable source_order (unique within run); same timestamp uses order, not ID sort at serving time |
| Warm-up | Immutable historical prefix strictly before first selected event, bounded to max feature lookback; no live transactions/decisions/alerts or review slots; checksum and counts in run manifest |
| Initial clock | First event time is candidate as-of; prefix ends before first order; source time UTC separate from server receive/decision clock |
| Clock advance | Candidate event time used for evaluation only after run/lease/quota validation; committed simulation_clock advances with terminal event or audited skip, not on failed/pause/retry; no future label visibility |
| Label projection | Before scoring event i, use latest verified label revision with available_at ≤ candidate event time and prior source order only; project in scoped transaction staging; public UI displays only committed clock projection; rollback discards speculative release |
| Window | Rolling W uses prior j≺i and t_i−W < t_j ≤ t_i; current event excluded; state expiry uses event-time window; no wall-clock TTL alters features |
| Missing/cold entity | Versioned defaults and missing flags; no inference if required feature absent and no allowed default; UNSCORED guard §14 |
| Late event | Quarantine out-of-order source event, or separate reconstruction run; no mutation historical decision |
| Parity | Same adapter, ordered schema, warm-up manifest, clock, label version and code hash; golden fixtures integer exact, float abs ≤1e-8, p ≤1e-6 unless approved tolerance |
Count_W(i) = Σ_{j≺i} 1(t_i−W < t_j ≤ t_i). Historical label feature additionally requires available_at_j ≤ t_i and eligibility at that cutoff. Test same timestamp, boundary t_i−W excluded, label release exactly cutoff, withdrawal, cold start, retry and paused clock. Simulation state committed atomically with cursor; actual elapsed processing and SLA measured separately.

---

# 21 / ERD — operations & relational constraints
**Logical ERD — core operational relationships**

```mermaid
erDiagram
    REPLAY_RUN ||--o{ TRANSACTION : contains
    TRANSACTION ||--o{ FEATURE_SNAPSHOT : captures
    TRANSACTION ||--o| DECISION : yields
    FEATURE_SNAPSHOT o|--o| DECISION : optional_for_unscored
    DECISION ||--o| ALERT : triggers
    ALERT ||--o| CASE : opens
    CASE ||--o{ CASE_EVENT_EVIDENCE : records
    TRANSACTION ||--o{ FEEDBACK_LABEL : receives
    RELEASE_BUNDLE ||--o{ DECISION : pins
    MODEL_VERSION ||--o{ RELEASE_BUNDLE : packages
    POLICY_VERSION ||--o{ RELEASE_BUNDLE : governs
```

Logical entities shown; local and public transactions belong to replay run; optional snapshot only for UNSCORED, same-transaction snapshot mandatory for SCORED; all scoped tables carry scope_id with composite foreign keys preventing cross-scope joins; public session maps to one scope. PostgreSQL migrations enforce unique event key, one decision per event for live scoring, one primary case per alert, and immutable version references. Re-evaluation is recorded as separate simulation run, never overwrite operational decision. Indexes: (session_id,event_time,event_id), (session_id,status,created_at), (session_id,entity_id,event_time), (session_id,correlation_id). All timestamps UTC, IDs UUID or stable source IDs scoped by source. Role grants belong to authenticated principal; session ownership verified server-side. Source data, labels, policy and model versions cannot be modified by demo users. Detailed schema fields and constraints follow.

## Domain ERD — identity, replay, decision and governance
The following domain diagrams complement the core operational ERD. `scope_id` is the canonical tenant key (demo session or local workspace); `session_id` is an optional public session reference, not a second independent authorization boundary. The diagrams show logical cardinality; composite scope foreign keys apply to scoped entities. Every scoped child references (scope_id,id) of scoped parent; global admitted research entities are read-only references; release bundle is always scope-bound; global immutable model/feature/calibration artifacts are shared read-only; scoped policy and binding are never shared across scopes. One run pins bundle, source and feature state namespace; reset creates a new run, not reuse of event keys.
**ERD A — identity & replay**

```mermaid
erDiagram
    PROFILES ||--o{ ROLE_GRANTS : receives
    ROLES ||--o{ ROLE_GRANTS : grants
    ROLES ||--o{ ROLE_PERMISSIONS : contains
    PERMISSIONS ||--o{ ROLE_PERMISSIONS : defines
    SCOPES ||--o{ ROLE_GRANTS : bounds
    SCOPES ||--o| DEMO_SESSIONS : owns
    SCOPES ||--o{ REPLAY_RUNS : owns
    DEMO_SESSIONS o|--o{ REPLAY_RUNS : public_only
    SCOPES o|--o{ PROFILES : scoped_system_actor
    REPLAY_RUNS ||--o| REPLAY_LEASES : fences
    REPLAY_RUNS o|--o{ QUOTA_RESERVATIONS : optional_run_reference
    REPLAY_RUNS ||--o{ TRANSACTIONS : contains
    REPLAY_RUNS ||--o{ REVIEW_CAPACITY : allocates
    REVIEW_CAPACITY ||--o{ REVIEW_SLOTS : tracks
```

**ERD B — fraud operations & labels**

```mermaid
erDiagram
    TRANSACTIONS ||--o{ FEATURE_SNAPSHOTS : captures
    TRANSACTIONS ||--o| DECISIONS : yields
    RELEASE_BUNDLES ||--o{ DECISIONS : pins
    FEATURE_SNAPSHOTS o|--o| DECISIONS : optional_for_unscored
    DECISIONS ||--o{ RULE_EXECUTIONS : explains
    DECISIONS ||--o{ EXPLANATIONS : explains
    DECISIONS ||--o| ALERTS : triggers
    ALERTS ||--o{ ALERT_EVENTS : history
    ALERTS ||--o| CASES : opens
    CASES ||--o{ CASE_REVISIONS : versions
    CASE_REVISIONS ||--o{ CASE_EVENTS : records
    CASE_REVISIONS ||--o{ CASE_EVIDENCE : records
    CASE_REVISIONS ||--o| ANALYST_DISPOSITIONS : proposes
    TRANSACTIONS ||--o{ FEEDBACK_LABELS : verifies
```

**ERD C — data and model governance**

```mermaid
erDiagram
    DATASETS ||--o{ DATASET_VERSIONS : versions
    DATASET_VERSIONS ||--o{ FEATURE_MANIFESTS : defines
    DATASET_VERSIONS ||--o{ EXPERIMENT_RUNS : evaluates
    DATASET_VERSIONS ||--o{ PIPELINE_RUNS : ingests
    PIPELINE_RUNS ||--o{ QUALITY_REPORTS : measures
    EXPERIMENT_RUNS ||--o{ MODEL_VERSIONS : produces
    MODELS ||--o{ MODEL_VERSIONS : versions
    MODEL_VERSIONS ||--o{ CALIBRATIONS : calibrates
    MODEL_VERSIONS ||--o{ RELEASE_BUNDLES : packages
    FEATURE_MANIFESTS ||--o{ RELEASE_BUNDLES : constrains
    CALIBRATIONS ||--o{ RELEASE_BUNDLES : calibrates
    POLICIES ||--o{ POLICY_VERSIONS : versions
    POLICY_VERSIONS ||--o{ RISK_RULES : contains
    POLICY_VERSIONS ||--o{ RELEASE_BUNDLES : governs
    RELEASE_BUNDLES ||--o{ MODEL_ACTIVATIONS : activates
    APPROVALS ||--o{ MODEL_ACTIVATIONS : authorizes_content
    MODEL_ACTIVATIONS ||--o| ACTIVE_POINTERS : current
```

**R02 scoped binding and activation ERD**

```mermaid
erDiagram
    SCOPES ||--o{ RELEASE_BUNDLES : owns
    MODEL_VERSIONS ||--o{ RELEASE_BUNDLES : shared_artifact
    FEATURE_MANIFESTS ||--o{ RELEASE_BUNDLES : shared_schema
    CALIBRATIONS ||--o{ RELEASE_BUNDLES : shared_calibration
    POLICY_VERSIONS ||--o{ RELEASE_BUNDLES : same_scope
    RELEASE_BUNDLES ||--o{ REPLAY_RUNS : pins
    RELEASE_BUNDLES ||--o{ DECISIONS : same_scope
    RELEASE_BUNDLES ||--o{ MODEL_ACTIVATIONS : verifies
    MODEL_ACTIVATIONS ||--o| ACTIVE_POINTERS : active
```
All links involving scoped rows use composite scope keys; global artifact links use global IDs and admitted read entitlement. Core logical decision-to-model/policy provenance is derived through release bundle, not independent direct FK.

---

# 22 / Data dictionary — operational schema
| Table / group | Key fields & constraints |
|---|---|
| users, roles, role_grants | user_id (Auth subject), role_id, scope; unique grant; no passwords stored locally in public |
| demo_sessions, quota_counters | id, owner_id, mode, state, expires_at, cursor; scope/day unique counter; atomic increment |
| datasets, dataset_versions | source_id, version, schema_hash, terms_ref, checksum; immutable version |
| entities, entity_links | session_id, entity_id, type, source; link from/to, event_ref, observed_at; source provenance |
| transactions | id, session_id, source/version, source_tx_id, event_time, received_at, amount, unit, payload_hash; unique replay run/source event |
| feature_state, feature_snapshots | entity/window/version, state JSON, last_order; snapshot ordered values, manifest hash, as_of; immutable snapshot |
| decisions | id, tx_id unique, status, p nullable [0,1], anomaly, action, model/calibration/policy version, time, reasons |
| alerts | id, decision_id unique, severity, priority, status, assignee, due_at, version |
| cases, case_events | id, alert_id unique, state, maker/checker, disposition, version; events append-only |
| case_evidence | case_id, reference, checksum, created_by, observed_at; allowed sources only |
| feedback_labels | transaction_id, version, status, available_at, evidence_ref, verified_by; append-only |
| policies, policy_versions, policy_activations | policy ID, version/rules hash, compatibility, approval, effective_at; one active per scope; 0≤active_review_count+active_review_reserved≤active_review_limit |
| model_versions, model_activations | artifact/manifest/calibration hash, metrics ref, approval, effective_at; immutable versions |
| events_outbox, events_inbox | event_id, payload, attempts, status, next_attempt; unique consumer/event key |
| pipeline_runs, quality_reports, experiment_runs | run_id, dataset/feature/code version, status, report/hash |
| scenario_runs, audit_logs | assumptions/results, owner; audit actor/action/target/time/correlation, immutable append |

Retention: public session data target 24h (lazy bounded cleanup plus maintainer cleanup; expiry immediately blocks access); research artifacts local; audit public minimized and purged with session unless legitimate aggregate evidence retained. Never rely on cleanup schedule to enforce access expiry. Local audit append-only during retention; backup and restore tested. Database schema is logical design, not executable migration.

## Physical schema specification — typed fields & constraints
Notation: uuid (UUID), timestamptz (UTC), varchar(n), bigint/int, numeric(p,s), double finite, bool, jsonb schema-validated, char(64) SHA-256; `?` means nullable, otherwise required; lifecycle fields default only where stated. All entity PK immutable; PK `id` UUID assigned server-side. Scoped tables include scope_id UUID FK scopes and UQ(scope_id,id) for id-keyed rows; other composite keys include scope_id where scoped; scoped FKs composite. Enum values are canonical in §14–15 and §18; generic lifecycle status enum defined by related state contract (runs PENDING/RUNNING/SUCCEEDED/FAILED/CANCELLED (local jobs only; terminal state immutable), severity LOW/MEDIUM/HIGH/CRITICAL, outbox PENDING/PROCESSING/DISPATCHED/FAILED, DLQ OPEN/REPLAYED/SKIPPED). All mutable records version bigint default 1; created_at timestamptz default server clock, updated_at on mutation. Scope_id nullable only on explicitly system telemetry tables, global bootstrap quota reservations and bootstrap idempotency_requests before/after scope creation as specified below; release_bundles always scoped. FK deletion RESTRICT by default; purge in dependency order using authorized job, never cascade active/audit evidence inadvertently. No raw account credentials. Schema design below is not executed SQL.
| Table / PK | Primary key | Fields / FK | Constraints / lifecycle |
| --- | --- | --- | --- |
| profiles | subject uuid PK (internal actor ID) | actor_kind enum HUMAN/SYSTEM, auth_subject uuid?, system_purpose enum BOOTSTRAP/SANDBOX_CHECKER?, system_scope_id FK scopes?, display_name varchar(80), locale enum EN/ID, theme enum light/dark/system | HUMAN: auth_subject=subject UQ, system fields null; SYSTEM: auth_subject null, purpose required, no Auth account/grants; BOOTSTRAP global, SANDBOX_CHECKER same DEMO scope; partial UQ purpose/scope |
| roles | id uuid PK | code varchar(32) UQ | 5 role groups, immutable role codes |
| permissions | code varchar(80) PK | description varchar(200) | allowlisted named permission |
| role_permissions | PK role_id,permission_code | role_id FK roles, permission_code FK permissions | unique pair |
| scopes | id uuid PK | kind enum LOCAL_WORKSPACE/DEMO, owner_id FK profiles, expires_at timestamptz?, state enum ACTIVE/EXPIRED/PURGED | scope is tenant boundary |
| role_grants | id uuid PK | subject FK profiles, role_id FK roles, scope_id FK scopes, granted_by FK profiles, expires_at timestamptz? | UQ subject,role,scope; HUMAN subject only; local/admin or restricted bootstrap grant; granted_by typed actor |
| demo_sessions | id uuid PK | scope_id FK scopes, owner_id FK profiles, expires_at timestamptz, state enum CREATED/ACTIVE/EXPIRED/TERMINATED/PURGED | partial UQ active owner; one scope per session |
| replay_runs | id uuid PK | scope_id, session_id FK demo_sessions nullable local, dataset_version_id FK dataset_versions, bundle_id FK release_bundles, state enum CREATED/RUNNING/PAUSED/PAUSED_CAPACITY/PAUSED_UNAVAILABLE/STOPPED/COMPLETED/EXPIRED, cursor bigint, simulation_clock timestamptz, active_review_limit int, active_review_count int, active_review_reserved int, speed numeric(5,2), version bigint | cursor ≥0, speed 1–5 public; one active per scope; 0≤active_review_count+active_review_reserved≤active_review_limit |
| quota_counters | PK resource,period_start,scope_key | used numeric(20,6), reserved numeric(20,6), limit_value numeric(20,6), reconciled_at timestamptz | all ≥0, atomic compare+reserve |
| quota_reservations | id uuid PK | scope_id? (system/global bootstrap before scope exists), replay_id FK replay_runs?, request_id FK idempotency_requests?, operation varchar(80), quota_key FK quota_counters (composite), amount numeric(20,6), actual_consumed numeric(20,6), overrun numeric(20,6) derived, unused numeric(20,6) derived, settlement_revision bigint, epoch bigint, expires_at timestamptz,state enum RESERVED/CONSUMED/RELEASED/EXPIRED | amount,actual_consumed≥0; overrun=max(0,actual_consumed−amount); unused=max(0,amount−actual_consumed); epoch monotone; settlement distinct from lease; §36 |
| idempotency_requests | id uuid PK | scope_id? (null only API-005), bootstrap_subject uuid?, created_scope_id FK scopes?, operation varchar(80), key varchar(128), digest char(64), status enum RESERVED/PROCESSING/PARTIAL_IN_PROGRESS/COMPLETED/PARTIAL_TERMINAL/FAILED_TERMINAL, run_id FK replay_runs?, original_cursor bigint?, source_manifest jsonb?, progress jsonb, response jsonb?, epoch bigint, expires_at timestamptz | partial UQ scope,operation,key for scoped; partial UQ bootstrap_subject,operation,key for API-005; bootstrap_subject verified JWT; immutable global request identity; progress append atomically; immutable terminal result |
| replay_leases | replay_id PK FK replay_runs | epoch bigint, owner_token uuid, expires_at timestamptz, expected_cursor bigint | monotonic epoch, one live lease |
| review_capacity | PK scope_id,run_id,interval_start | run_id FK replay_runs, capacity int, extension int default 0, used int, reserved int | 0≤used+reserved≤capacity+extension; active counts in replay_runs (§27) |
| review_slots | id uuid PK | scope_id, run_id FK replay_runs, interval_start timestamptz, decision_id FK decisions?, state enum RESERVED/CONSUMED/RELEASED, admission_consumed bool, active_generation int, released_at timestamptz? | partial UQ decision_id when nonnull; composite FK capacity row; release idempotent, admission never refunded after commit |
| datasets | id uuid PK | code varchar(24) UQ, domain varchar(40), title varchar(160) | DS-A/B/C/D |
| dataset_versions | id uuid PK | dataset_id FK datasets, version varchar(40), checksum char(64), schema_hash char(64), terms_ref text, admission_status enum, manifest_ref text | UQ dataset_id,version; immutable admitted version |
| entities | id uuid PK | scope_id, dataset_version_id FK dataset_versions, source_entity_key varchar(128), kind enum CUSTOMER/TERMINAL/ACCOUNT/DEVICE/MERCHANT | UQ scope,source,kind,key |
| entity_links | id uuid PK | scope_id, from_entity_id FK entities, to_entity_id FK entities, transaction_id FK transactions, observed_at timestamptz, link_type varchar(40) | UQ transaction,from,to,type |
| transactions | id uuid PK | scope_id, replay_id FK replay_runs, dataset_version_id FK dataset_versions, source_tx_id varchar(128), source_order bigint, source_event_time timestamptz, received_at timestamptz, amount numeric(20,4), unit varchar(16), customer_id FK entities?, counterparty_id FK entities?, payload_hash char(64) | amount≥0; UQ run,source_tx_id; UQ run,source_order |
| feature_manifests | id uuid PK | dataset_version_id FK dataset_versions, schema_hash char(64) UQ, ordered_schema jsonb, code_hash char(64), availability_rules jsonb | immutable |
| feature_state | PK scope_id,replay_id,entity_id,window_code | replay_id FK replay_runs, entity_id FK entities, manifest_id FK feature_manifests, state jsonb, last_order bigint, version bigint, expires_at timestamptz? | CAS version, no future feature state |
| feature_snapshots | id uuid PK | scope_id, transaction_id FK transactions, manifest_id FK feature_manifests, feature_hash char(64), values jsonb, as_of timestamptz | immutable; UQ transaction,manifest |
| decisions | id uuid PK | scope_id, transaction_id FK transactions UQ, snapshot_id FK feature_snapshots?, bundle_id FK release_bundles, status enum SCORED/UNSCORED, p double?, anomaly double?, action enum APPROVE/VERIFY/REVIEW/DECLINE, risk_band enum?, reason_codes jsonb, decision_at timestamptz | SCORED requires same-transaction snapshot,p in [0,1], risk_band; UNSCORED p/anomaly/risk null, REVIEW, failure reason, snapshot optional; bundle always same scope; immutable |
| rule_executions | id uuid PK | scope_id, decision_id FK decisions, rule_id FK risk_rules, matched bool, outcome varchar(32), reason varchar(160) | UQ decision,rule |
| explanations | id uuid PK | scope_id, decision_id FK decisions, snapshot_hash char(64), bundle_id FK release_bundles, explainer_version varchar(40), scale varchar(32), base double, contributions jsonb | UQ decision,snapshot_hash,bundle,explainer_version,scale; finite values |
| alerts | id uuid PK | scope_id, decision_id FK decisions UQ, severity enum, priority numeric(16,4), state enum, assignee_id FK profiles?, due_at timestamptz, version bigint | actionable one per decision |
| alert_events | id uuid PK | scope_id, alert_id FK alerts, actor FK profiles?, from_state varchar(32), to_state varchar(32), reason text?, created_at timestamptz | append only |
| cases | id uuid PK | scope_id, alert_id FK alerts UQ, assignee_id FK profiles?, state enum, current_revision int, opened_at timestamptz, closed_at timestamptz?, version bigint | closed requires approved revision |
| case_revisions | PK case_id,revision_no | scope_id, maker FK profiles, checker FK profiles?, proposed_disposition enum?, final_disposition enum?, reason text, submitted_at timestamptz?, approved_at timestamptz? | checker≠maker; previous revision immutable |
| case_events | id uuid PK | scope_id, case_id FK cases, revision_no int, type varchar(32), actor FK profiles?, body jsonb, created_at timestamptz | FK revision pair; append-only |
| case_evidence | id uuid PK | scope_id, case_id FK cases, revision_no int, reference_type enum TRANSACTION/DECISION/GRAPH/NOTE, reference_id uuid?, note varchar(2000)?, checksum char(64), observed_at timestamptz, created_by FK profiles | FK revision pair; bounded and append-only |
| source_truth | PK dataset_version_id,source_tx_id | truth bool, scenario_id varchar(40), source_label_available_at timestamptz | private, read only source adapter/label service |
| analyst_dispositions | id uuid PK | scope_id, case_id FK cases, revision_no int, disposition enum, recorded_at timestamptz | FK revision pair; immutable, not auto truth |
| feedback_labels | id uuid PK | scope_id, transaction_id FK transactions, version int, status enum VERIFIED_FRAUD/VERIFIED_LEGITIMATE/INCONCLUSIVE/WITHDRAWN, source varchar(40), available_at timestamptz, verified_by FK profiles?, evidence_ref text, supersedes FK feedback_labels? | UQ transaction,version; private label projection only after clock cutoff |
| policies | id uuid PK | scope_id, name varchar(100), dataset_profile varchar(40) | master local or demo scope |
| policy_versions | id uuid PK | scope_id, policy_id FK policies, version int, hash char(64), status enum, config jsonb, maker FK profiles | UQ policy,version; immutable on submit |
| risk_rules | id uuid PK | scope_id, policy_version_id FK policy_versions, priority int, condition jsonb, action enum, mandatory bool | priority≥1, typed DSL |
| approvals | id uuid PK | scope_id, target_type enum CASE/POLICY/BUNDLE/CAPACITY, case_id FK cases?, revision_no int?, policy_version_id FK policy_versions?, bundle_id FK release_bundles?, capacity_run_id FK replay_runs?, capacity_interval_start timestamptz?, capacity_extension int?, capacity_applied_at timestamptz?, capacity_command_id FK idempotency_requests?, target_hash char(64), target_revision bigint, simulated bool, maker FK profiles, checker FK profiles, result enum APPROVED/REJECTED/RETURNED, reason varchar(1000), created_at timestamptz | exactly one typed target, maker≠checker, case revision FK; CAPACITY uses composite FK to review_capacity and extension 1–20; unique terminal target/revision/command hash; partial UQ capacity_command_id for CAPACITY; checker kind/scope/purpose guard; capacity apply once |
| policy_activations | id uuid PK | scope_id, policy_version_id FK policy_versions, bundle_id FK release_bundles, approval_id FK approvals, effective_at timestamptz, replaced_id FK policy_activations? | append only |
| models | id uuid PK | name varchar(80), dataset_profile varchar(40) | UQ name,profile |
| model_versions | id uuid PK | model_id FK models, experiment_id FK experiment_runs, artifact_hash char(64), artifact_ref text, version varchar(40) | UQ model,version; immutable |
| calibrations | id uuid PK | model_version_id FK model_versions, method enum SIGMOID/ISOTONIC, artifact_hash char(64), split_hash char(64) | immutable |
| release_bundles | id uuid PK | scope_id, model_version_id FK model_versions, feature_manifest_id FK feature_manifests, calibration_id FK calibrations, policy_version_id FK policy_versions, content_hash char(64), manifest jsonb, status enum | UQ scope_id,content_hash; immutable content, lifecycle via events; policy FK same scope |
| model_activations | id uuid PK | scope_id, environment enum LOCAL/PUBLIC, dataset_profile varchar(40), bundle_id FK release_bundles, approval_id FK approvals, deployment_ref varchar(200), artifact_hash char(64), content_hash char(64), release_envelope_hash char(64), verified_at timestamptz, golden_report_hash char(64), effective_at timestamptz, previous_id FK model_activations? | append only; exact approved content and verified deployment; §28 |
| active_pointers | PK scope_id,environment,dataset_profile | activation_id FK model_activations, policy_activation_id FK policy_activations, version bigint | one compatible current pair, CAS |
| experiment_runs | id uuid PK | dataset_version_id FK dataset_versions, manifest_id FK feature_manifests, split_hash char(64), config jsonb, metrics_ref text?, status enum, code_hash char(64) | immutable completed run |
| pipeline_runs | id uuid PK | dataset_version_id FK dataset_versions, manifest_id FK feature_manifests?, status enum, started_at timestamptz, finished_at timestamptz?, lineage_ref text | timestamp order |
| quality_reports | id uuid PK | pipeline_id FK pipeline_runs, rule_code varchar(64), count bigint, severity enum, report_hash char(64), created_at timestamptz | count≥0 |
| drift_reports | id uuid PK | scope_id, bundle_id FK release_bundles, window_start timestamptz, window_end timestamptz, reference_start timestamptz, reference_end timestamptz, bins_hash char(64), sample_count bigint, label_as_of timestamptz?, metrics jsonb, report_hash char(64) | end>start; reference_end>reference_start; sample_count≥0 |
| events_outbox | event_id uuid PK | scope_id, event_type varchar(64), aggregate_id uuid, envelope jsonb, payload_hash char(64), attempts int, status enum, next_attempt timestamptz | UQ event_id, attempts≥0 |
| events_inbox | PK scope_id,consumer_code,origin_namespace,event_id | scope_id, consumer_code varchar(80), origin_namespace varchar(80), event_id uuid, local_outbox_id FK events_outbox?, payload_hash char(64), envelope jsonb, processed_at timestamptz, effect_ref uuid? | local origin requires matching outbox ID/hash; external origin requires null local_outbox_id; atomic effect |
| dead_letters | id uuid PK | scope_id, original_event_id uuid, failure_code varchar(64), attempts int, redacted_ref text, state enum, created_at timestamptz | re-drive preserves original ID |
| scenario_runs | id uuid PK | scope_id, dataset_version_id FK dataset_versions, bundle_id FK release_bundles, assumptions jsonb, cohort_hash char(64), results jsonb, created_by FK profiles | immutable run, bounded inputs |
| saved_views | id uuid PK | scope_id, owner_id FK profiles, surface varchar(32), name varchar(80), filters jsonb, columns jsonb | UQ owner,scope,surface,name |
| kpi_snapshots | id uuid PK | scope_id, kpi_id varchar(16), filter_hash char(64), label_as_of timestamptz?, calculated_at timestamptz, numerator numeric?, denominator numeric?, value numeric?, unit varchar(16), provenance jsonb | no zero denominator division |
| audit_logs | id uuid PK | scope_id?, actor_id FK profiles?, action varchar(80), target_type varchar(40), target_id uuid?, before_after jsonb, correlation_id uuid, created_at timestamptz | append only during retention; redacted |
| usage_metrics | id uuid PK | scope_id?, resource varchar(40), interval_start timestamptz, value numeric(20,6), unit varchar(20), source varchar(40), observed_at timestamptz, reservation_id FK quota_reservations?, observation_revision bigint?, provider_cutoff timestamptz? | nonnegative absolute observation; UQ reservation_id,observation_revision when present; no double debit; §36 |
| system_events | id uuid PK | scope_id?, severity enum, event_type varchar(64), correlation_id uuid, redacted_details jsonb, created_at timestamptz | bounded retention |
Indexes: scoped transactions (scope_id,replay_id,source_order), (scope_id,source_event_time,id); alerts (scope_id,state,priority DESC,due_at,id); cases (scope_id,assignee_id,state,updated_at,id); entity links (scope_id,from_entity_id,observed_at), reverse link equivalent; labels (scope_id,transaction_id,available_at,version DESC); audit (scope_id,created_at,id), correlation; outbox (status,next_attempt,event_id); expiry (state,expires_at); unique/partial active pointer and owner constraints. Use keyset pagination, stable ID tie-break; verify EXPLAIN on representative data at G5. API does not accept raw SQL.
Retention: expiry immediately revokes access; public scoped rows purge at 24h target via bounded 50-row batches per maintainer/authorized request, in FK order (evidence/labels/alerts/cases, decisions/features/tx, run/session then scope). Remove anonymous Auth users only after no active session, then scrub/delete profile references; provider admin cleanup separately; retain sanitized aggregate only if no user identifier and admitted license. Local raw research persists per manifest; operational data 30d initial, local audit 90d initial; owner can extend local retention via ADR, not public quota. Backups encrypted locally, restore verification G8; never promise hardware-loss RPO zero. Public DB bloat and WAL monitored; maintainer runs approved vacuum/analyze as provider supports, no unbounded cleanup; pause admission if purge backlog or quota unsafe.

Schema refinements: approvals include simulated bool default false, target_hash char(64), target_revision bigint (as in canonical row); case_revisions include submitted_hash char(64)?; dead_letters include replay_id FK, source_order bigint, digest char(64), skip_reason? and skipped_by?; replay_runs store pinned policy version via bundle. Add private API projection views for authorized released label status and sanitized reports; no browser grants; not additional persistent tables. Auth user deletion occurs after reference cleanup/pseudonymization, never with unresolved FK. Registry master scope is a designated internal workspace; demo can reference read-only admitted artifacts but never modify master rows. Every binding is scoped, including master/local workspace. Only global model_versions, calibrations, feature_manifests and admitted dataset_versions are shared read-only; create scoped binding to same-scope policy version. No cross-scope bundle reference.

## R02 physical integrity amendments (same 58 tables)
| Table/domain | Canonical constraints and ownership |
| --- | --- |
| scopes, role_grants, demo_sessions | Server-only create scope/grant; grant references active scope; demo expiry and scope expiry synchronized; service principal purpose restricted; no role escalation from profile |
| release_bundles | NOT NULL scope_id; FK(scope_id,policy_version_id) → policy_versions(scope_id,id); immutable global artifact references; UQ(scope_id,content_hash); status events audited |
| replay_runs, decisions, explanations, scenario_runs, approvals, model_activations, policy_activations | Each bundle_id composite FK(scope_id,bundle_id); replay pins one binding; decision bundle matches run via checked composite FK/transaction guard; explanation must match decision bundle and snapshot hash |
| active_pointers | PK scope/environment/profile; activation and policy activation must refer to same bundle and scope; effective_at ≤ now; pointer update CAS atomic; no browser access |
| feature_snapshots / decisions | FK(scope_id,transaction_id,snapshot_id) → unique(scope_id,transaction_id,id) on snapshots; nullable only UNSCORED; decision references exact run binding; validate manifest matches binding |
| idempotency_requests | Original run/cursor/manifest immutable after reservation; bounded progress (max five events), each progress entry typed, append with per-event commit; terminal response and digest immutable until purge |
| review_capacity | Admission rows only; run-level active counters on replay_runs; 0≤active_review_count+active_review_reserved≤active_review_limit; follow §36 lock order (run then admission row then slot, after required quota/scope locks); do not reset run active count at interval boundary |
| review_slots | Nullable decision_id only RESERVED; transaction B sets decision_id and admission_consumed=true, increments admission used and active_count; release only active count; generation prevents duplicate release/reopen |
| quota_reservations | Non-replay operations allowed; operation/request link and scope/global quota key; one reservation per resource/window/request/attempt; expires with fence; settle actual or conservative debit, including overruns, per §36 |
| events_inbox/outbox | External source identity (scope,origin,event_id); local origin requires outbox ID equality and same digest/scope; same ID/different hash quarantine; FK local_outbox_id nullable; no external FK to outbox |
| approvals / case_revisions | Exactly one target; composite FK scope/target; approval hash char(64), revision/version, simulated flag; one accepted terminal approval per target revision; CAPACITY approval binds run/interval/extension/current version and is consumed exactly once atomically with extension; capacity_applied_at records application; submitted content immutable; revoke grant checked at commit |
| feedback_labels / source_truth | Truth private; latest eligible verified revision by available_at then version; withdrawal effective only from availability; no future label reads by UI or feature service |
| drift_reports | Add scope_id NOT NULL and composite FK to bundle; reference/current interval, bins/version, sample count and metrics provenance; immutable report |
| audit / usage / system | Append-only audit during retention; separate global/system telemetry; no operational browser SELECT; expected-action ledger derived from committed mutation/outbox/request records independently of audit table |
All scoped references require matching scope in database constraints (or transaction guard where cross-row invariant cannot be CHECK); SQL migration review at G2 must show composite UQ/FK and negative fixtures. Index active pointers by scope/environment/profile, request status/expiry, inbox origin key, slot state/run, quota expiry; no raw SQL in API. Purge progress, reservations, inbox/outbox and replay bindings in FK order; do not delete global artifact while any binding references it. Derived notification projection is not additional persistent table. R02 logical schema remains design specification; migration not generated or executed.

## R03 constraint amendments — FSC-01/FSC-02/FSC-03 (58 existing tables)
| Domain | Canonical invariant |
| --- | --- |
| Bootstrap | API-005 request row has scope_id NULL and verified bootstrap_subject, no other operation accepts null scope. created_scope_id set once at successful commit; same-key result immutable while valid, expiry denies access. Global request ledger has private server-only access. No client-selected principal. |
| Actor | profiles is actor registry, not Auth account list. HUMAN auth_subject=subject; SYSTEM has no auth_subject or role_grants. Global BOOTSTRAP principal can create only fixed demo grant; SANDBOX_CHECKER is bound to one active DEMO scope and never global. Enforce via CHECK/partial UQ plus cross-row transaction guard. No SYSTEM scope ownership. |
| Session | Atomic profile + scope + session + fixed D grant + scoped checker + terminal request; unique active owner and one session/scope. Rollback creates no entitlement. Auth signup external to DB; orphan identity cleanup only after absence of active session. |
| Approval | Checker FK points to typed profiles; HUMAN checker requires current named grant; SYSTEM checker requires same scope, allowed target and simulated=true. Maker HUMAN; distinct actor; no SYSTEM global BUNDLE approval. Case revision checker and approval checker match. |
| Content | release_bundles.content_hash = canonical manifest hash excluding approval/deployment/state. approval.target_hash identifies submitted content; model_activations.release_envelope_hash binds content, approval(s) and verified deployment. Existing manifest_hash API alias means content_hash for bundles only. |
| Accounting | quota reservation amount is admission estimate; actual_consumed nonnegative may exceed amount. Derived overrun/unused never cap actual. Ledger observation revision unique; expired fence bars business mutation, not accounting. No deletion while unsettled; settlement before purge. |
| Lock order | All writers, including cleanup/settlement, use §36 order; sorted keys within class. No lower-class lock acquisition followed by higher-priority lock. |
| Local jobs | experiment_runs and pipeline_runs status PENDING/RUNNING/SUCCEEDED/FAILED/CANCELLED. Terminal jobs immutable; cancelled run excluded from promotion. |
Purge typed checker after dependent approval/audit records are purged or pseudonymized per retention; remove system_scope_id reference before deleting scope only via authorized cleanup of its actor row after dependencies. HUMAN Auth cleanup must never target SYSTEM; no user can create or impersonate SYSTEM.

---

# 23 / API specification — interface contracts
REST base: /api/v1. JSON UTF-8, ISO 8601 UTC, decimal amounts serialized as string, stable cursor pagination (default 25; max 100). Authorization: bearer JWT/session; scope derived from authenticated user, never trusted from client. POST mutation carries Idempotency-Key and correlation ID; optimistic locking via expected_version. Internal error response: code, safe message, request_id, field_errors; no stack traces.

## Canonical endpoint catalog (R02; preserved IDs)
API prefix /api/v1; B=both, P=public only, L=local only. Role codes A/R/F/E/V/D (D demo). Each operation permission below is necessary, not sufficient: apply scope, assignment, field projection, maker-checker and state checks. Sole unscoped exception API-005 uses verified JWT plus bootstrap admission, not an existing D grant; §29. D may only perform own sandbox operations; `cases.approve`/`policies.approve`/activation in D invoke server-scripted simulated checker (no real grant). F assign only own/unassigned alert when policy allows; R reassign. V export/audit only separately entitled. A cannot approve business action. Local-only routes excluded from public build/router.


## M01 — API contracts
| API / FR | Method & route / environment | Permission / roles | Request → response |
| --- | --- | --- | --- |
| API-001 / FR01.1 | GET /analytics/summary / B | analytics.read / A,R,F,E,V,D | Filter → KpiSet |
| API-002 / FR01.2 | GET /analytics/risk-breakdown / B | analytics.read / A,R,F,E,V,D | Filter → RiskBreakdown |
| API-003 / FR01.3 | GET /analytics/drilldown / B | analytics.read / A,R,F,E,V,D | Filter,kpi_id,cursor → Page[TxSummary] |
| API-004 / FR01.4 | GET /analytics/compare / B | analytics.read / A,R,F,E,V,D | Filter,comparison_window → Comparison |

## M02 — API contracts
| API / FR | Method & route / environment | Permission / roles | Request → response |
| --- | --- | --- | --- |
| API-005 / FR02.1 | POST /demo/sessions / P | bootstrap-only verified anonymous JWT (D issued on success) | scenario_id? + Idempotency-Key → Session; 201/200/409/429 |
| API-006 / FR02.1 | GET /demo/sessions/{id} / P | demo.read / D | PathId → Session |
| API-007 / FR02.1 | POST /replay/start / B | replay.control / F,R,E,D | scenario_id,speed,expected_version → Replay |
| API-008 / FR02.1 | POST /replay/control / B | command-specific §29 (F,R,E,D) | run_id,action,expected_version, conditional recovery or CapacityCommand → Replay |
| API-009 / FR02.1 | POST /demo/sessions/{id}/terminate / P | demo.control / D | expected_version → Session |
| API-010 / FR02.2 | POST /replay/batch / B | replay.score / F,R,E,D | run_id,expected_cursor,batch_size → Batch |
| API-011 / FR02.3 | GET /replay/{id}/events / B | replay.read / F,R,E,D | cursor,limit → Page[EventSummary] |
| API-012 / FR02.4 | GET /replay/{id}/status / B | replay.read / F,R,E,D | PathId → ReplayStatus |

## M03 — API contracts
| API / FR | Method & route / environment | Permission / roles | Request → response |
| --- | --- | --- | --- |
| API-013 / FR03.1 | GET /transactions / B | transactions.read / A,R,F,E,V,D | Filter,cursor,limit,sort → Page[TxSummary] |
| API-014 / FR03.2 | GET /transactions/{id} / B | transactions.detail / A,R,F,E,V,D | PathId → TxDetail |
| API-015 / FR03.3 | GET /transactions/export / B | transactions.export / R,F,E,V,D | Filter,format → BoundedExport |
| API-016 / FR03.4 | GET /transactions/{id}/provenance / B | transactions.detail / R,F,E,V,D | PathId → Provenance |
| API-017 / FR03.1 | POST /views / B | views.write / R,F,E,V,D | surface,name,filters,columns → SavedView |
| API-018 / FR03.1 | GET /views / B | views.read / R,F,E,V,D | surface → Page[SavedView] |
| API-019 / FR03.1 | DELETE /views/{id} / B | views.write / R,F,E,V,D | expected_version → Ack |

## M04 — API contracts
| API / FR | Method & route / environment | Permission / roles | Request → response |
| --- | --- | --- | --- |
| API-020 / FR04.1 | GET /engine/features/{id} / B | engine.read / R,F,E,D | transaction_id → FeatureSummary |
| API-021 / FR04.2 | GET /engine/decisions/{id} / B | engine.read / R,F,E,D | PathId → Decision |
| API-022 / FR04.3 | GET /engine/decisions/{id}/rules / B | engine.read / R,F,E,D | PathId → RuleTrace |
| API-023 / FR04.4 | GET /engine/status / B | engine.read / R,F,E,D | scope → EngineStatus |

## M05 — API contracts
| API / FR | Method & route / environment | Permission / roles | Request → response |
| --- | --- | --- | --- |
| API-024 / FR05.1 | POST /transactions/{id}/explain / B | explain.read / R,F,E,D | transaction_id → Explanation |
| API-025 / FR05.2 | GET /explanations/{id} / B | explain.read / R,F,E,D | PathId → Explanation |
| API-026 / FR05.3 | GET /explainability/global / B | explain.read / R,F,E,V,D | run_id,segment? → GlobalExplanation |
| API-027 / FR05.4 | GET /explainability/status / B | explain.read / R,F,E,D | transaction_id → ExplanationStatus |

## M06 — API contracts
| API / FR | Method & route / environment | Permission / roles | Request → response |
| --- | --- | --- | --- |
| API-028 / FR06.1 | GET /network / B | network.read / R,F,D | entity_id,Filter,depth → Graph |
| API-029 / FR06.2 | GET /network/entities/{id} / B | network.read / R,F,D | depth,Filter → EntityDetail |
| API-030 / FR06.3 | GET /network/metrics / B | network.read / R,F,D | entity_id,Filter → GraphMetrics |
| API-031 / FR06.4 | POST /cases/{id}/graph-evidence / B | cases.update / R,F,D | graph_ref,expected_version → Evidence |

## M07 — API contracts
| API / FR | Method & route / environment | Permission / roles | Request → response |
| --- | --- | --- | --- |
| API-032 / FR07.1 | GET /alerts / B | alerts.read / R,F,D | Filter,cursor,limit → Page[Alert] |
| API-033 / FR07.2 | POST /alerts/{id}/assign / B | alerts.assign / R,F,D | assignee_id,expected_version → Alert |
| API-034 / FR07.2 | POST /alerts/{id}/transition / B | alerts.update / R,F,D | action,reason?,expected_version → Alert |
| API-035 / FR07.3 | GET /alerts/queue-metrics / B | alerts.read / R,F,D | Filter → QueueMetrics |
| API-036 / FR07.4 | POST /cases / B | cases.create / R,F,D | alert_id → Case |

## M08 — API contracts
| API / FR | Method & route / environment | Permission / roles | Request → response |
| --- | --- | --- | --- |
| API-037 / FR08.1 | GET /cases / B | cases.read / R,F,D | Filter,cursor → Page[Case] |
| API-038 / FR08.1 | GET /cases/{id} / B | cases.read / R,F,D | PathId → CaseDetail |
| API-039 / FR08.1 | PATCH /cases/{id} / B | cases.update / R,F,D | assignment_or_state,expected_version → Case |
| API-040 / FR08.1 | POST /cases/{id}/evidence / B | cases.update / R,F,D | reference_type,reference_id?,note?,expected_version → Evidence |
| API-041 / FR08.2 | POST /cases/{id}/submit / B | cases.submit / R,F,D | disposition,reason,expected_version → Case |
| API-042 / FR08.3 | POST /cases/{id}/decision / B | cases.approve / R,D | result,reason,target_hash,expected_revision,expected_version → Case |
| API-043 / FR08.3 | POST /cases/{id}/reopen / B | cases.reopen / R,D | reason,expected_version → Case |
| API-044 / FR08.4 | GET /cases/{id}/label-status / B | labels.read / R,F,E,D | PathId → LabelStatus |
| API-045 / FR08.4 | POST /labels/verify / L | labels.verify / R | transaction_id,evidence_ref,status,available_at,expected_version → LabelStatus |

## M09 — API contracts
| API / FR | Method & route / environment | Permission / roles | Request → response |
| --- | --- | --- | --- |
| API-046 / FR09.1 | GET /policies / B | policies.read / R,F,E,D | Filter,cursor → Page[Policy] |
| API-047 / FR09.1 | POST /policies / B | policies.create / R,D | name,dataset_profile → Policy |
| API-048 / FR09.1 | PATCH /policies/{id}/draft / B | policies.edit / R,D | rules,config,expected_version → PolicyVersion |
| API-049 / FR09.1 | GET /policies/{id}/diff / B | policies.read / R,D | from_version,to_version → VersionDiff |
| API-050 / FR09.2 | POST /policies/{id}/dry-run / B | policies.test / R,D | version_id,cohort_id,assumptions → ScenarioResult |
| API-051 / FR09.3 | POST /policies/{id}/submit / B | policies.submit / R,D | version_id,dry_run_id,expected_version → PolicyVersion |
| API-052 / FR09.3 | POST /policies/{id}/approve / B | policies.approve / R,D | version_id,result,reason,target_hash,expected_revision,expected_version → Approval |
| API-053 / FR09.3 | POST /policies/{id}/activate / B | policies.activate / R,D | version_id,approval_id,expected_version → Activation |
| API-054 / FR09.4 | POST /policies/{id}/rollback / B | policies.activate / R,D | prior_version,reason,expected_version → Activation |

## M10 — API contracts
| API / FR | Method & route / environment | Permission / roles | Request → response |
| --- | --- | --- | --- |
| API-055 / FR10.1 | GET /strategy/options / B | strategy.read / R,F,V,D | dataset_profile → StrategyOptions |
| API-056 / FR10.2 | POST /strategy/simulate / B | strategy.simulate / R,F,V,D | cohort_id,bundle_id,assumptions → ScenarioResult |
| API-057 / FR10.3 | POST /strategy/optimize / B | strategy.simulate / R,F,V,D | cohort_id,assumptions,K → ScenarioResult |
| API-058 / FR10.4 | POST /strategy/runs / B | strategy.save / R,F,V,D | result_ref,name → ScenarioRun |
| API-059 / FR10.4 | GET /strategy/runs / B | strategy.read / R,F,V,D | cursor → Page[ScenarioRun] |
| API-060 / FR10.4 | GET /strategy/runs/{id}/export / B | strategy.read / R,F,V,D | format → BoundedExport |

## M11 — API contracts
| API / FR | Method & route / environment | Permission / roles | Request → response |
| --- | --- | --- | --- |
| API-061 / FR11.1 | GET /analytics/series / B | analytics.read / R,F,E,V,D | Filter,group_by → Series |
| API-062 / FR11.2 | GET /analytics/cohorts / B | analytics.read / R,F,E,V,D | Filter,label_as_of → CohortSet |
| API-063 / FR11.3 | GET /analytics/segments / B | analytics.read / R,F,E,V,D | Filter,segment → SegmentSet |
| API-064 / FR11.4 | GET /analytics/export / B | analytics.export / R,F,E,V,D | Filter,format → BoundedExport |

## M12 — API contracts
| API / FR | Method & route / environment | Permission / roles | Request → response |
| --- | --- | --- | --- |
| API-065 / FR12.1 | POST /local/experiments / L | experiments.train / E | dataset_version,manifest_id,split_id,config → RunRef |
| API-066 / FR12.2 | GET /experiments / B | experiments.read / R,E,V,D | dataset_profile,cursor → Page[Experiment] |
| API-067 / FR12.3 | GET /experiments/{id}/evaluation / B | experiments.read / R,E,V,D | PathId → Evaluation |
| API-068 / FR12.4 | GET /experiments/{id}/report / B | experiments.read / R,E,V,D | PathId → ReportManifest |

## M13 — API contracts
| API / FR | Method & route / environment | Permission / roles | Request → response |
| --- | --- | --- | --- |
| API-069 / FR13.1 | GET /data/quality / B | data.read / A,E,R,D | Filter,cursor → Page[QualityReport] |
| API-070 / FR13.2 | GET /data/lineage / B | data.read / A,E,R,D | dataset_version → Lineage |
| API-071 / FR13.3 | POST /local/data/dlq/{id}/replay / L | data.recover / E | reason,expected_version → Recovery |
| API-072 / FR13.3 | GET /local/data/dlq / L | data.recover / E | cursor → Page[DeadLetter] |
| API-073 / FR13.4 | GET /data/pipelines / B | data.read / A,E,R,D | cursor,Filter → Page[Pipeline] |

## M14 — API contracts
| API / FR | Method & route / environment | Permission / roles | Request → response |
| --- | --- | --- | --- |
| API-074 / FR14.1 | GET /models / B | models.read / R,E,V,D | dataset_profile,cursor → Page[Model] |
| API-075 / FR14.1 | POST /local/models/register / L | models.register / E | experiment_id,manifest_ref → Bundle |
| API-076 / FR14.2 | POST /local/models/{id}/shadow / L | models.shadow / E | cohort_id,bundle_id → RunRef |
| API-077 / FR14.2 | GET /models/{id}/evaluation / B | models.read / R,E,V,D | PathId → Evaluation |
| API-078 / FR14.3 | POST /local/models/{id}/submit / L | models.submit / E | bundle_id,gate_report → Bundle |
| API-079 / FR14.3 | POST /local/models/{id}/approve / L | models.approve / R | bundle_id,result,reason,target_hash,expected_revision,expected_version → Approval |
| API-080 / FR14.3 | POST /local/models/{id}/promote / L | models.promote / R | bundle_id,approval_id,content_hash,release_envelope_hash,expected_version → Activation |
| API-081 / FR14.3 | POST /local/models/{id}/rollback / L | models.promote / R | prior_bundle_id,reason,expected_version → Activation |
| API-082 / FR14.4 | GET /models/{id}/drift / B | models.read / R,E,V,D | Filter → DriftReport |

## M15 — API contracts
| API / FR | Method & route / environment | Permission / roles | Request → response |
| --- | --- | --- | --- |
| API-083 / FR15.1 | GET /me / B | profile.read / A,R,F,E,V,D | none → Profile |
| API-084 / FR15.2 | GET /me/permissions / B | profile.read / A,R,F,E,V,D | scope → PermissionSet |
| API-085 / FR15.3 | GET /local/users / L | users.manage / A | cursor → Page[Profile] |
| API-086 / FR15.3 | POST /local/users/{id}/grants / L | users.manage / A | role_id,scope_id,expiry? → Grant |
| API-087 / FR15.3 | DELETE /local/grants/{id} / L | users.manage / A | expected_version → Ack |
| API-088 / FR15.4 | PATCH /me/preferences / B | profile.write / A,R,F,E,V,D | locale,theme,expected_version → Profile |
| API-089 / FR15.4 | POST /me/sign-out / B | profile.write / A,R,F,E,V,D | none → Ack |

## M16 — API contracts
| API / FR | Method & route / environment | Permission / roles | Request → response |
| --- | --- | --- | --- |
| API-090 / FR16.1 | GET /audit / B | audit.read / A,R,F,E,V,D | Filter,cursor → Page[Audit] |
| API-091 / FR16.2 | GET /system/quota / B | system.read / A,E,R,D | none → QuotaStatus |
| API-092 / FR16.2 | GET /system/metrics / B | system.read / A,E,R,V,D | Filter → SystemMetrics |
| API-093 / FR16.3 | GET /system/health / B | system.read / A,R,F,E,V,D | none → Health |
| API-094 / FR16.3 | GET /audit/export / B | audit.export / A,R,V,D | Filter,format → BoundedExport |
| API-095 / FR16.4 | GET /local/system/infra / L | system.infra / A,E | Filter → InfraMetrics |
| API-096 / FR16.4 | GET /system/evidence / B | system.read / A,R,E,V,D | run_id → ReportManifest |

## Common protocol & internal services
POST/PATCH/DELETE require Idempotency-Key (≤128 chars), correlation UUID generated if absent, expected_version for versioned writes (integer ≥1). GET reads never mutate business state; audit export read event allowed as system side effect. HTTP 200/201 success; 202 only when a durable local job exists and status endpoint/evidence available; 400 INVALID_STATE, 401 AUTH_REQUIRED, 403 FORBIDDEN, 404 NOT_FOUND_OR_SCOPE, 409 VERSION_CONFLICT / IDEMPOTENCY_CONFLICT / LEASE_EXPIRED / CURSOR_CONFLICT, 422 VALIDATION_ERROR, 429 RATE_LIMIT / RESOURCE_BUDGET_EXHAUSTED / CAPACITY_EXHAUSTED, 503 SCORING_UNAVAILABLE. 429/503 include Retry-After where meaningful; error {code,message,request_id,field_errors[],retryable}. No stack trace or secret. Static paths /export,/queue-metrics registered before parameter routes. Public read access via Auth + API; Realtime private scope only, no direct writes. Provider sign-in/logout through Supabase Auth adapter; no custom password API. Local training/pipeline/registry actions are authorized CLI/worker or specified local endpoints; run_ref polled via GET /experiments or /data/pipelines. Reconciliation/cleanup admin local/maintainer jobs not exposed publicly. Full OpenAPI generation and executable schema validation remain development outputs; catalog is design contract.

Recovery clarification: POST /replay/control supports RESOLVE_QUARANTINE as an audited control command with run_id, expected_version, source_order, reason and disposition RETRY/SKIP. Local E/R or own demo D only for registered synthetic source and own scope; never bypass invalid validation. Covered by FR02.1 child control API and Q15. GET /replay/{id}/status supplies pending failure reason and unresolved cursor. Do not expose arbitrary event payload editing.

## R02 operation and internal service contracts
Existing 96 public/local API IDs unchanged; following contracts internal, not additional public endpoints. Each invocation requires correlation ID and resolved scope except IS-06 bootstrap and IS-09 global admission/settlement (verified principal or purpose-bound system actor, no operational reads). Local-only worker/CLI uses purpose-bound service principal. GET remains read-only; public cannot submit raw source event, arbitrary artifact or label. Standard errors in §23 plus REQUEST_IN_PROGRESS, SCOPE_REQUIRED, PAUSED_CAPACITY, DEPLOYMENT_MISMATCH; 409 state/version conflicts, 429 budget/capacity, 503 unavailable, retry hint only if recovery possible.
| Service ID / parent | Input and output | Guard, error & test |
| --- | --- | --- |
| IS-01 / FR02.2,FR04.2 | Original request/key/digest + run; durable progress, terminal Batch | Lease/fence/CAS; Q25,Q26 |
| IS-02 / FR04.1,FR13.2 | Run/ordered event + feature/label manifests; typed vector or missing reason | As-of only; T04.1,Q13 |
| IS-03 / FR04.3,FR10.3 | Eligible actions, interval budget, active count; slot reservation or infeasible; CapacityCommand request/approve/apply | Atomic counters, command guards and one-time approval; Q27,Q28a/b |
| IS-04 / FR04.4 | Pinned binding + runtime health + feature result; Decision or pause | Conditional integrity; Q29,Q33 |
| IS-05 / FR13.3 | Validated envelope, origin, consumer, digest; inbox/outbox effect ACK | Conflict quarantine; Q03,Q15 |
| IS-06 / FR15.1,FR15.2 | Verified subject + selector; resolved scope/grants/projection; bootstrap verified-unscoped → atomic Session | Default deny; sole bootstrap exception §29; Q07a/b,Q20a,Q30–Q32 |
| IS-07 / FR08.3,FR09.3,FR14.3 | Exact target hash, expected version, maker/checker; immutable approval | Typed actor and exact target content; revalidate grant/scope/purpose; Q35,Q35a |
| IS-08 / FR14.3 | Approved content hash + immutable approval + verified deployment envelope/golden evidence + expected pointer; activation record | Atomic CAS; Q33,Q33a |
| IS-09 / FR16.2 | Operation, resource vector, scope/window/attempt; reservation token or denial; settle actual/overrun by observation revision | Canonical locks; overrun debit even after expiry; Q34,Q34a/b |
| IS-10 / FR02.3,FR15.4 | Scope, token expiry and notification version; notification or deny | Publish eligibility + lease; Q36 |
| IS-11 / FR05.4,FR06.2,FR10.2 | Decision/cohort ref + bounded parameters; exact explanation/graph/scenario or explicit unavailable | Operation caps §36; Q21,Q34 |
| IS-12 / FR12.1,FR13.1 | Admitted manifest + config hash, authorized local job; durable run status | PENDING/RUNNING/SUCCEEDED/FAILED/CANCELLED; no cloud training; T12.1,T13.1 |
| IS-13 / FR01.1,FR11.2,FR14.4 | Scope/filter/clock/maturity + metric version; typed metrics/report | N/A/insufficient-data; Q22,Q16 |
| IS-14 / FR16.1,FR16.4 | Expected committed action/event IDs + audit/outbox state; reconciliation report | Read-only redacted evidence; Q03,Q25 |
For API-008 replay control, use REQUEST_CAPACITY_EXTENSION, APPROVE_CAPACITY_EXTENSION and APPLY_CAPACITY_EXTENSION per §29. Legacy EXTEND_REVIEW_BUDGET is not an external action; application is server-only after exact approval. CapacityCommand binds run_id, interval_start, extension 1–20 cumulative max20, expected_version, reason, target_hash, request key and approval_id where applicable; returns request/approval status or updated capacity/version. Does not advance clock or cursor. No client privilege escalation; operation may be denied by quota. Active workspace selector via authorized request context, no new endpoint. Async SHAP public on-demand bounded synchronous or explicit unavailable; 202 only durable local job with status reference. Internal job cancellation only authorized local operation; completed research reports immutable.

---

# 24 / API semantics & scoring workflow
## Request and response data definitions
| Field | Type / constraint | Description |
|---|---|---|
| scenario_id | UUID or registered ID | Server-controlled source/scenario; no arbitrary upload |
| expected_cursor | bigint ≥0 | Last terminal source order, authoritative per replay run; not page cursor |
| batch_size | integer 1–5 | Bound workload; default 5, adaptive smaller on pressure |
| idempotency_key | opaque string ≤128 chars | Unique within session/operation |
| transaction_id | UUID | Canonical persisted event |
| probability | float [0,1] or null | Calibrated fraud probability; null if unscored |
| anomaly_score | float or null | Separate metric with scale metadata |
| risk_level | enum or null | Derived from configured policy bands |
| action | enum | APPROVE / VERIFY / REVIEW / DECLINE, simulated |
| reason_codes | array of structured IDs | Policy result + optional model explanation ref |
| model_version / policy_version | immutable IDs | Exact decision provenance |
| feature_snapshot_id | UUID or null | Required SCORED; optional UNSCORED; absent INVALID |
| processing_ms | nonnegative | Server measured; UI latency separately |
| next_cursor / quota_remaining | bigint / integer | Last committed or authorized skipped order; quota remaining is integer business count |

Example conceptual flow: demo client requests five registered events; API authenticates and checks quota, verifies expected cursor, calculates features and decisions, commits each event with deterministic ID, then returns results and cursor. Partial batch response includes status per event; client retries terminal unresolved suffix menggunakan key baru dan committed cursor; original key hanya digunakan untuk original request yang identik, termasuk recovery sebelum terminal response (§18). No endpoint may allow client to choose true labels, arbitrary model file paths, privileged role or master policy version. A separate authorized simulator endpoint can select predefined source ground truth reveal schedule; UI never receives hidden labels before release.
Local broker topic names: transaction.received.v1, decision.created.v1, alert.created.v1, label.available.v1, dlq.v1. Partition by source/session/customer for single-entity ordering; cross-entity update still uses DB lock/version contract. Event payload includes schema version, event ID, trace ID, event time and producer; consumers reject unsupported major version.

## Typed interface schemas (common payload definitions)
Notation required unless `?`; PathId UUID; registered ID strings ≤128; timestamps UTC ISO-8601; amount numeric decimal string ≤20 digits, scale ≤4; probabilities finite [0,1]; nonfinite rejected; enums exact §14/15/18. `Filter` = scope inferred, dataset_profile?, replay_id?, start/end? (start<end), currency/unit?, label_as_of?, channel?, risk_band?, action?, status?, model_version?, amount_min/max?, search? ≤100 chars; allowed group/sort fields per module; cursor opaque signed scope+query hash+last sort key, expires with session; limit 1–100 default25. `Page[T]` = items:T[], next_cursor?, total? (bounded only), calculated_at, provenance. Mutation envelope = resource/version + request_id; Ack = id,status,version?,request_id. IDs server-owned except allowed references. `format` enum CSV/JSON, report download bounded and formula-safe. Scope from verified JWT + active grants + explicit authorized workspace selector (§29); client selector tidak memberi privilege.
| Schema family | Required fields and validation |
| --- | --- |
| Session / Replay / ReplayStatus | id, state, expires_at, limits, run_id?, cursor, version, scenario_id, simulation_clock, speed, bundle_id, quota_remaining, event_lag?, mode; action enum PAUSE/RESUME/STOP/RESET/RESOLVE_QUARANTINE/REQUEST_CAPACITY_EXTENSION/APPROVE_CAPACITY_EXTENSION; APPLY_CAPACITY_EXTENSION server-only; speed 1–5 public, batch 1–5; global caps |
| Batch / EventSummary | run_id, request_id, ordered items[≤5] {source_order,event_id,status,transaction_id?,decision_id?,error_code?}, committed_cursor,next_cursor,quota_remaining,lease_epoch,mode; terminal COMMITTED/SKIPPED; QUARANTINED blocks until authorized skip; unresolved RETRYABLE/NOT_ATTEMPTED/PAUSED_CAPACITY; partial response 200 with explicit batch_status |
| TxSummary / TxDetail / Provenance | id,source,run_id,source_event_time,received_at,amount,unit,status,decision?,risk_band?,label_status?,provenance; detail adds snapshot_ref, related_case?, timeline[], bundle/model/policy versions, reason_codes; no private truth |
| FeatureSummary / Decision / RuleTrace / EngineStatus | manifest_id,as_of,feature names/types/values/missing flags; decision id,status,p?,anomaly?,action,bundle_id,policy_version,snapshot_id?,reason_codes[],decision_at,processing_ms; rules id,priority,matched,result,reason; health version and degradation |
| Explanation / GlobalExplanation / ExplanationStatus | decision_id,bundle_id,snapshot_hash,explainer_version,mode,scale,base?,contributions[{feature,value,contribution}],additivity_error?,status,reason?; global run/sample/importance/method/source; cache exact |
| Graph / EntityDetail / GraphMetrics | nodes[{id,kind,label}],edges[{from,to,event_ref,observed_at,type}],as_of,depth≤2 public,truncated,counts; metrics degree/components; no hidden truth |
| Alert / QueueMetrics | id,decision_id,severity,priority,state,assignee_id?,due_at,version,created_at; count/backlog/overdue/capacity/as_of; action ACKNOWLEDGE/DISMISS/REASSIGN/ESCALATE with reason for dismiss/escalate |
| Case / CaseDetail / Evidence / LabelStatus | id,alert_id,state,revision_no,version,assignee?,disposition?,timeline[],evidence[]; evidence reference_type/id?, note≤2000, checksum, observed_at; submit disposition FRAUD/LEGITIMATE/INCONCLUSIVE, reason≤1000; result APPROVED/RETURNED/REJECTED; label source/available_at/status |
| Policy / PolicyVersion / VersionDiff / Approval / Activation | id,name≤100,dataset_profile,version,status,rules[],config,hash,maker; rule typed condition/action/priority/mandatory; config thresholds/cost/capacity; diff from/to and field changes; approval target_id,target_hash,expected_revision,maker/checker actor IDs and kinds,result,reason,time,simulated; activation bundle/content_hash/release_envelope_hash/effective_at/prior/version |
| StrategyOptions / ScenarioResult / ScenarioRun | cohort_id,bundle_id,K int≥0,LGF∈[0,1], costs decimal≥0, action effectiveness∈[0,1], eligible_actions; output scenario_id,assumptions,baseline_cost,candidate_cost,net_benefit,review_count,feasible,expected vs labeled metrics,online vs hindsight,cohort hash |
| KpiSet / RiskBreakdown / Comparison / Series / CohortSet / SegmentSet | metrics[] {kpi_id,value?,numerator?,denominator?,unit,scope,filter_hash,calculated_at,label_as_of?,status,sample_count}; buckets with start/end or segment; comparison comparable period, no mixed unit |
| SavedView / BoundedExport | id,surface allowlist,name≤80,filters,columns allowlist,version; export metadata source/count/format/as_of; ≤1000 rows, no hidden fields, CSV escape leading =,+,-,@ and control chars |
| RunRef / Experiment / Evaluation / ReportManifest | run_id,status,manifest_hash,dataset/split/code versions,actual started/finished,metrics with sample/units,report_ref/hash,license,mode=RESEARCH_REPORT; refs allowlisted |
| QualityReport / Lineage / Pipeline / DeadLetter / Recovery | run_id,source/version,rule/count,severity,hash,as_of,transformation edges,invalid count; deadletter redacted reason/status/original event; recovery id/status/retry_count |
| Model / Bundle / DriftReport | model/version,bundle/content_hash (manifest_hash alias for bundle content),release_envelope_hash? for verified activation,feature/calibration/policy refs,status,approval,report refs; drift window/metrics/sample count/label coverage; no public deploy |
| Profile / PermissionSet / Grant | subject,display_name?,locale EN/ID,theme light/dark/system,scope,grants,version; permission codes + scope/expiry; no token/secret in payload |
| Audit / QuotaStatus / SystemMetrics / Health / InfraMetrics | actor pseudonym,action,target,time,correlation,redacted diff; quota resource/limit/used/reserved/actual_consumed/overrun/unused/estimate/as_of/state; health status OK/DEGRADED/OFFLINE/QUOTA, metrics p95/TPS/error/lag measured interval/environment; report source |
Contract fixtures for replay: request {run_id,expected_cursor,batch_size:5}; same key/digest after timeout returns immutable response if terminal; otherwise recovers durable original request under current fence. Partial batch items orders 11,12 COMMITTED; 13 RETRYABLE;14,15 NOT_ATTEMPTED; committed_cursor=12; next retry new idempotency key cursor12. Conflict with changed digest 409. Example data illustrative, not actual execution. For write response, optimistic lock updated_version increments once; 409 on stale update. No public unrestricted arbitrary dataset or model upload. Per-route specific field bounds in §14, §18, §22 and §36 apply. Implementation generates JSON Schema/OpenAPI from these contracts and refines exact nullable fields via ADR without weakening requirements.

## R02 response/error invariants
Batch response includes batch_status enum COMPLETED/PARTIAL_TERMINAL/FAILED_TERMINAL; status endpoint may show PROCESSING/PARTIAL_IN_PROGRESS; ordered source progress, cursor, retry directive SAME_ORIGINAL_KEY / NEW_SUFFIX_KEY / WAIT / STOP, blocked reason and request ID. SAME_ORIGINAL_KEY requires original payload unchanged. Terminal 200 partial response is immutable; 409 REQUEST_IN_PROGRESS for unfinished concurrent request. Decision schema follows §14 matrix; INVALID is event error, not Decision. PAUSED_CAPACITY/UNAVAILABLE is replay state, no committed transaction for blocked order. Strategy response feasible=false includes unmet constraints and null candidate cost/benefit; no fabricated optimization. Policy/case/model approval body exact target_hash and expected_revision/expected_version; server calculates hash and revalidates authorization at commit. Model activation output includes deployment_ref, content_hash, release_envelope_hash, verification report hash and pointer version; no ACTIVE without VERIFIED. Pagination opaque cursor binds scope, projection, query hash, sort and expiry; replay cursor bigint separate. Every error redacted, stable code and request_id.

## R03 typed contract fixtures (specification, not executed)
API-005: request {scenario_id?}, verified anonymous bearer, Idempotency-Key; no active scope selector. 201 created, 200 same original key/result while active; 409 ACTIVE_SESSION_EXISTS (no second scope), 409 IDEMPOTENCY_CONFLICT, 401 invalid JWT, 403 non-anonymous or failed admission policy, 429 resource/rate, 410 SESSION_EXPIRED for terminal replay after expiry. Response Session {id,scope_id,state,expires_at,limits,version,mode}; no auth tokens or checker credential. Same-key concurrent unfinished 409 REQUEST_IN_PROGRESS. Scope chosen server-side only.
API-008 CapacityCommand: REQUEST_CAPACITY_EXTENSION {run_id,interval_start,extension,reason,expected_version}; durable request stored in idempotency_requests.progress (one typed immutable CapacityCommand payload, not the replay-specific max-five event array; command_id=request id, terminal request response records submission only, approval references command and target hash). Response {command_id,target_hash,status=PENDING_APPROVAL,expected_version}. APPROVE_CAPACITY_EXTENSION {run_id,command_id,target_hash,expected_version,result,reason}; local distinct Risk Manager checker or fixed scoped sandbox script; result APPROVED/REJECTED. Server invokes APPLY only on approved exact command within same transaction, under §36 locks; approval, capacity version and applied_at commit together. No client APPLY. Stale run/interval/version 409, ordinary control permission alone 403, cap exhausted 429. No clock advance. Replay normal response remains Replay; capacity commands return typed command/approval/replay summary.
Approval commands: target_hash SHA-256 (64 lowercase hex), expected_revision and expected_version positive integers; server recomputes from submitted content; mismatch 409 TARGET_HASH_MISMATCH, revoked/invalid checker 403, stale revision/version 409. BUNDLE approval targets content_hash, not envelope. Local promote accepts verified envelope reference/hash and verifies rather than trusting supplied proof. Local job status exact enum PENDING/RUNNING/SUCCEEDED/FAILED/CANCELLED; cancellation is authorized local service, never new public API.
Common error mapping adds 410 SESSION_EXPIRED, 409 ACTIVE_SESSION_EXISTS/TARGET_HASH_MISMATCH/REQUEST_IN_PROGRESS; no API returns hidden truth or raw principal credentials. All operational reads and mutations still require resolved scope; exception does not permit arbitrary table access.

---

# 25 / Machine learning — methodology & research design
## Research protocol
1. Profile DS-A and verify counts, licenses, schema, duplicate IDs, event-time gaps and prevalence. Establish baseline dummy and rule-only cost. Repeat separately for DS-B/DS-C with adapter-specific features.
2. Build chronological train/tune/calibration/policy/test periods; candidate 50/15/10/10/15 for train/tune/calibration/policy/final test by event time after warm-up; no fixed split until profiling. Choose actual dates from data availability; insert label-delay gaps or enforce maturity cutoff at every training/tuning boundary. Run rolling temporal backtests. Fit preprocessing only on eligible training rows; never resample before split.
3. Benchmark Logistic Regression, Decision Tree or rule baseline, Random Forest, XGBoost, LightGBM; compare class weighting and unweighted. Select by AP, precision/recall at capacity, cost, stability and latency, not accuracy. Use bounded search budget, seeds and split manifests. Isolation Forest P1 anomaly; Autoencoder optional P1 if resource budget permits; LSTM/GRU/GNN P2.
4. Calibrate selected model on separate calibration data using sigmoid or isotonic based on sample size and validation reliability. Tune action thresholds on dedicated chronological policy tuning period after calibration, then freeze. Evaluate holdout once after selection; do not tune on it. Use temporal block bootstrap for uncertainty when practical.
5. Persist model, preprocessor, feature manifest, calibration, policy config, training code revision, run metadata, environment lock, evaluation artifacts and dataset checksum. Verify signed/hashed artifacts and golden vectors before serving. Cloud runtime excludes training dependencies, MLflow server, PyTorch, full dataset and notebook libraries; SHAP included only if size/latency passes PoC or compute verified on demand elsewhere.

## Label protocol & sampling
Simulate label availability using documented delay distribution (e.g. 7 days for delayed confirmation; alternative immediate analyst review), fixed seed and source status. Never use future label in features. Unknown labels excluded from supervised fit unless using explicitly justified semi-supervised method (out of core scope). Evaluation on matured cohort with censoring disclosure; retain alert-review selection bias warning. Model predicted probability and investigation outcome are separate from synthetic truth. A model may not self-label training data.

## Scientific validation protocol — frozen holdout
Train: fit preprocessor, class weights and model only on matured training labels. Tune: rolling chronological folds with label maturity cutoffs; choose algorithm/hyperparameters via AP and capacity utility, never final holdout. Calibration: independent natural-prevalence period, sigmoid vs isotonic selection within calibration using time folds; record calibration mapping and score scale. Policy: independent later period, freeze cost parameters, eligible actions, capacity K and thresholds. Test: one sealed future period, label maturity before evaluation; no fit, tune or threshold change; failures require new future holdout or clearly label reused holdout exploratory. If five splits lack enough positives, nested temporal OOF design documented at G3, with final independent test retained. Keep all fit timestamps and hashes in split manifest. Label-delay gap or as-of exclusion applied at every boundary; purge overlapping future windows where required.

Three label domains: source_truth (private synthetic truth + scheduled release); analyst_disposition (versioned outcome with evidence and checker, not ground truth by default); verified_training_label (independently justified status, provenance, available_at, verified_by and supersedes). Inconclusive, pending, unknown and withdrawn labels never negatives. Selection bias from reviewed-only data reported; do not infer population prevalence from reviewed labels. Corrections append versions; evaluations use label-as-of cutoff; retraining requires eligibility check. Test same-timestamp order, delayed release, cold-start, concept drift, missing entity, prohibited fields and scenario holdout. No model metrics invented.

R02 research parity: freeze split/warm-up manifest and feature code at G3/G4; fit preprocessors only on training window; label maturity gap based on actual release schedule. Tune → calibrate → policy optimize → one sealed final test (50/15/10/10/15 candidate); warm-up history may precede each split but future events/labels never enter features. Record scenario holdout and cold-start separately; use chronological replay with same parity fixtures as serving. Thresholds and model choice remain empirical decisions; no performance claims before experiments.

---

# 26 / ML metrics, calibration & model selection
| Metric | Definition / usage |
|---|---|
| Precision | TP / (TP + FP); alert quality |
| Recall | TP / (TP + FN); detection coverage |
| FPR | FP / (FP + TN); burden on legitimate transactions |
| Average Precision | Σ (Rₙ − Rₙ₋₁) Pₙ; primary ranking metric |
| Precision@K | Fraud among top min(K,N) / min(K,N); N eligible ranked candidates, K fixed per interval; K=0 or N=0 → N/A |
| Recall@K | Fraud in top K / all matured fraud in same interval |
| Amount-weighted recall | Σ amount of detected matured fraud / Σ amount of all matured fraud |
| ROC-AUC | Ranking discrimination; secondary to AP under imbalance |
| Brier score | (1/N) Σ (pᵢ − yᵢ)²; lower is better |
| Log loss | −(1/N) Σ [yᵢ ln pᵢ + (1−yᵢ) ln(1−pᵢ)] with epsilon clipping |
| Cost | Sum of action-dependent costs; compare identical labeled cohort |

Zero denominator → N/A; report sample size and prevalence. AP baseline = prevalence in expectation for random ranking. Calibration curve, bin count, Brier and reliability by time/segment; use class-weighted training if useful but calibrate on natural prevalence. PR curve, confusion matrix at selected operating point, ROC, learning curve, errors by segment and confidence intervals (where enough sample). Distinguish AP from trapezoidal PR-AUC.
## Selection gate
Candidate must beat dummy and documented rule baseline on chosen validation utility, and demonstrate acceptable capacity, calibration and latency. AP improvement and cost bounds finalized after baseline experiment; no arbitrary guarantee of 0.90 ROC-AUC or 85% recall. Report test metrics even if disappointing. No model promoted if data leakage or serving mismatch; holdout failure returns to research with a new future holdout. Report training CPU/RAM, duration, package size, seeds and actual sample counts.

## Quantitative promotion protocol
| Gate | Pass criterion (design target, not measured) |
| --- | --- |
| ML-G1 | Zero leakage assertions, all admitted required quality rules pass; source-specific feature parity |
| ML-G2 | Validation AP > dummy AP and selected rule baseline AP (rank scores defined); report temporal block confidence intervals; if insufficient samples mark inconclusive, no promotion |
| ML-G3 | Policy-tune expected cost ≤ documented rule baseline, review slots ≤K, no mandatory-policy violation; report labeled holdout cost separately |
| ML-G4 | Brier score ≤ natural-prevalence constant baseline on calibration/policy validation; reliability bins + support; final test Brier reported and cannot tune on test |
| ML-G5 | Holdout AP/cost/calibration meet thresholds frozen at G4 before opening holdout; no hidden metric deletion, no target ROC-AUC guarantee |
| ML-G6 | Warm inference p95 and package/runtime pass NFR03/04 and G0/production serving check; golden vectors pass |
| ML-G7 | Separate scenario/cold-start/drift/ablation report; absence of real-world generalization explicitly noted |
| ML-G8 | Verified model card, artifact license, checker and rollback proof |
Confidence intervals use block bootstrap by day (or declared independent time block), fixed seed, report sample/positive counts; when insufficient data report N/A. Thresholds chosen by owner/risk manager before final test, stored in manifest with signed date. No automatic promotion from drift; exact measured results pending.

## R02 drift metric contract
PSI = Σ_b (q_b−p_b) ln(q_b/p_b), reference proportions p and current q with fixed bins learned on training/reference only; include separate missing/out-of-range bucket. Smooth by adding 0.5 count per bin then renormalize both distributions. Store bin edges/hash, reference/current intervals, model/bundle, count, missing fraction and label_as_of. Initial minimum 200 samples/window and ≥2 nonempty bins; below minimum report INSUFFICIENT_DATA, not zero drift. Warning thresholds calibrated from historical stable windows at G4, not universal cutoffs. Prediction drift uses fixed probability bins; performance degradation uses matured labels and AP/recall/calibration confidence intervals. Drift is a review trigger, not auto-promotion.

---

# 27 / Financial risk mathematics & KPI dictionary
Fraud probability p = calibrated P(Fraud | X). RiskScore = 100 × p; anomaly score separate. For event i with amount A and loss-given-fraud fraction LGF, ELᵢ = pᵢ × Aᵢ × LGFᵢ. LGF includes recovery assumptions, bounded 0–1. Expected action cost: EC(a) = p × C(a,F) + (1−p) × C(a,L). Optimal action a* = argmin EC(a) subject to mandatory policy, eligible actions and review capacity K. Include verify/review operational cost and residual fraud, legitimate friction/false-decline cost, and infrastructure/ops where applicable. Baseline cost − candidate cost = estimated benefit; may be negative. Cost assumptions and currency stored with run.
Illustration (synthetic IDR): p=0.15, A=Rp10m, LGF=0.8, review cost Rp25k, prevention 90%, false-decline cost Rp150k. Approve EC Rp1.2m; review EC Rp145k; decline EC Rp127.5k assuming complete prevention and no fraud decline cost. Verify modeled separately with its own effectiveness and friction. These are example calculations, not optimal thresholds for real payments.
| KPI | Formula / scope |
|---|---|
| Transaction volume/value | Count distinct committed events / sum amounts per compatible unit |
| Confirmed fraud rate | Verified fraud / matured verified cohort; unknown count shown |
| Alert rate / backlog | Distinct alerts / scored events; unresolved alerts at cutoff |
| Potential loss prevented | Σ expected avoided loss under policy vs baseline; simulated |
| Residual loss | Σ fraud cost remaining after action, expected or observed-labeled |
| SLA attainment | Cases/alerts within deadline / eligible completed cohort |
| Case resolution time | Closed_at − opened_at; median/p95 |
| Approval / review rate | Count action / valid decided cohort |
| p95 latency / TPS | 95th percentile measured duration; committed events / wall seconds |
| Data freshness | Now − last successful ingest/event; event lag separate |
| Audit completeness | Critical actions with required audit / all critical actions |

M01/M10/M11 use same definitions, source, period, unit and maturity filters. No aggregation across incompatible currencies or cohorts. Charts display N/A when denominator absent.

## Capacity-aware online vs historical optimization
For event i and eligible action set Aᵢ, define Cᵢ(a,F) and Cᵢ(a,L) in same currency; ECᵢ(a)=pᵢ Cᵢ(a,F)+(1−pᵢ)Cᵢ(a,L). Batch backtest minimizes ΣᵢΣₐ xᵢₐ ECᵢ(a), subject to Σₐ xᵢₐ=1; Σᵢ xᵢ,REVIEW≤K; x∈{0,1}; ineligible actions fixed 0; mandatory review fixed 1. If mandatory count>K, infeasible (show backlog/hold, never silently relax). For simple single review resource, reserve mandatory slots, rank optional review by savings versus best eligible non-review action, take positive savings until K; deterministic tie by event order and ID. Live policy cannot know future; use remaining admission budget and active slots, mandatory reservation buffer and deterministic current-event savings threshold frozen from policy tuning; if capacity unavailable, pause mandatory reviews, choose eligible non-review only for optional review. Log remaining slots and reason; evaluate online policy and hindsight optimizer separately.

Example: 3 optional transactions with review savings Rp100k, Rp30k, Rp80k, K=2 → historical selects 1 and 3, savings Rp180k before any shared costs; streaming may select differently because future unknown. All four actions specify prevention/recovery fraction, review/verify cost, legitimate friction/false decline, residual loss; do not double-count LGF recovery. Report expected and matured labeled realized simulation separately; no real money prevented claim.
## KPI semantic contract — additional definitions
| KPI ID / source | Numerator / denominator or computation | Scope / N/A rule |
| --- | --- | --- |
| K01 transactions / tx | distinct committed events; sum amount | source unit, run/session, event-time window; zero if empty |
| K02 scored / decisions | count SCORED; valid minus scored = UNSCORED | exclude invalid/quarantine |
| K03 high-risk rate / decisions | high+critical / SCORED | unrounded bands, N/A if no scored |
| K04 observed fraud / verified labels | verified fraud / mature verified cohort | label cutoff; not population prevalence |
| K05 label coverage / labels | verified mature eligible / eligible tx | label-as-of, N/A zero eligible |
| K06 alerts / alerts | distinct scored actionable alerts / scored eligible | unscored alerts separate; backlog at cutoff |
| K07 review utilization / ledger | admitted / (K+extension); active/L separately | simulation interval and run, zero denominator N/A |
| K08 amount recall / labels | flagged-at-decision verified fraud value / all matured verified fraud value | same unit and cutoff; zero denominator N/A |
| K09 SLA / cases | eligible closed on time / eligible closed | clock defined at alert creation, wall operational SLA; open overdue separate |
| K10 expected loss / decision | Σ p A LGF | scored only, assumptions, missing count |
| K11 policy benefit / scenario | baseline cost − candidate cost | identical cohort, cost assumption, currency; may be negative |
| K12 latency / telemetry | p50/p95/p99 inference or commit duration | warm/cold, environment, sample size |
| K13 throughput / telemetry | committed / elapsed wall seconds | window & environment, invalid/retry separate |
| K14 freshness / telemetry | wall now − last successful ingestion | historical simulation lag separate |
| K15 audit completeness / audit | audited expected critical action IDs / independently reconciled expected action IDs | reconcile ledger, denominator zero N/A |
Metrics contract: each response carries kpi_id, source/version, session/run, time window [start,end), timezone, currency/unit, label_as_of, filter hash, numerator/denominator where applicable, sample count, calculated_at and status (live/replay/snapshot/stale/N/A). Dashboard/export/reports use identical query semantics; comparative cohorts must have comparable windows and label maturity. T01/T11/T16 reconciliation.

## R02 capacity semantics and recovery (R05)
Admission budget B(t)=max(0,K_t+E_t−N_admitted,t−N_reserved,t), where K is configured limit per simulation interval, E is authorized extension and N_admitted counts committed first review admissions (monotonic). Concurrent availability C(t)=max(0,L−N_active−N_active_reserved), where L is run-level active case/alert capacity. REVIEW requires both B>0 and C>0 (reopen only C>0). Slots reserved atomically, released on final closure or authorized dismissal of unlinked alert, or cancel-before-commit; no refund of committed admissions. Active backlog includes actionable REVIEW alerts before case creation. New simulation interval determined by candidate source time, but while blocked do not advance committed clock or expose labels. If B exhausted within same interval, manager may approve bounded extension via API-008 CapacityCommand and CAPACITY approval target (distinct maker, one-time apply under §36 locks; demo simulated checker, max 20 extra/interval and overall 500/session limit, no silent auto-extension) or terminate run; C exhaustion resolved by closing an authorized case or dismissing its unlinked alert or stop. If K=0 and no authorized extension possible, stop is always available. RESUME requires capacity guard or policy/rule correction via new run; no policy swap mid-run. Capacity pause is intentional and visible, not automatic approval; no guarantee automatic resume when no operator acts. Historical optimization may be infeasible; return reason and unmet constraints, never relax mandatory review.
| KPI | R02 semantic refinement |
| --- | --- |
| Volume | distinct committed valid transactions only; skipped/quarantined/blocked separately |
| Alert rate | scored actionable alerts / scored tx; UNSCORED review alert count separately |
| Review utilization | admitted/(K+extension) per simulation interval; active/L separately; zero denominator N/A |
| Case resolution/SLA | wall-clock from alert/case creation to closure; simulation elapsed separately named; reopened revision own duration |
| Fraud amount recall | labeled fraud amount flagged at decision / matured verified fraud amount, same unit/cohort; not prevented amount |
| Expected loss | Σ calibrated p × amount × LGF on SCORED; unscored amount and coverage shown separately |
| Freshness | source cutoff, processing lag (receive vs scheduled replay emit), report computed time distinct |
| Audit completeness | expected committed action IDs reconciled against audit log; missing numerator counts independent ledger |
All metrics include scope, run, unit, filter hash, event-time window and label_as_of, server calculated_at, mode and sample count; zero denominator N/A. §06 and §11 consume same semantic definitions.

---

# 28 / MLOps & model governance
**Model lifecycle & approval gate**

```mermaid
flowchart TB
    D["Dataset + feature validation"]
    T["Train / track experiments"]
    V["Temporal test + calibration + cost"]
    S["Shadow challenger"]
    G["Maker-checker promotion gate"]
    C["Champion artifact / deployment"]
    M["Drift + matured performance"]
    R["Rollback / new candidate"]
    D --> T
    T --> V
    V --> S
    S --> G
    G -->|approved| X[Stage / deploy / verify hash + golden]
    X -->|verified CAS| C
    C -->|monitor| M
    M -->|incident / drift| R
    R -->|retrain| T
    R -->|restore prior| C
```

MLflow local tracking and registry [S09]; DVC/checksums for data versions, Git revision, environment lock. Candidate model becomes challenger; shadow score identical eligible events, no policy effect. Promotion record requires data quality, temporal holdout evidence, calibration, business cost/capacity, reproducibility, package/latency, security and maker-checker approval. CI publishes only immutable permitted model artifacts and verified report manifest; no untrusted pickle uploads. Rollback restores prior artifact + calibration + feature schema + compatible policy; preserve old decisions. Never silently change model within a session without version visibility.
Monitor drift by feature distributions, missingness, prediction distribution and matured outcome performance. Drift alarm thresholds calibrated at G4 using §26 reference windows; diagnostic trigger only, not proof of degradation. Recalibration/retraining proposed when sustained drift or performance loss confirmed; approval required. Public reports show actual local run timestamps and labels, not fake live registry/infra.

## Immutable release bundle & activation contract
Content manifest: immutable bundle_id, scope, model artifact + type/hash, preprocessor, ordered feature manifest/code hash, calibrator, compatible policy version and cost/threshold config, dataset/split hashes, runtime lock and dependency versions, evaluation run/report hashes, golden inputs/outputs/tolerances, license decision and source build commit. Compute content_hash separately; exclude approval references/outcomes, deployment evidence, lifecycle and hash itself. Approval and verified envelope are separate records per FSC-03 below. Artifact paths allowlisted, verify checksum before load (no untrusted pickle); artifact and manifest stored immutable. Active pointer is one per environment + dataset profile + scope. Activation transaction validates approval/hash, verified deployment record and effective time, compatibility, expected prior pointer; append activation record, swap pointer atomically, publish event. Every replay run pins bundle + compatible policy on start; in-flight calls verify pinned bundle and state; policy changes require new replay run, not retroactive updates. Rollback activates prior bundle only after deployment compatibility and serving verification via new record; no historical decision changes. If old runtime unavailable, pause new replay until compatible build restored. Public registry read-only except sandbox policy draft; maintainer CI deploys signed/hashed permitted artifacts, never downloads arbitrary models from client.

SHAP modes: exact live contribution on declared raw margin/scale with base + sum tolerance; verified cache keyed bundle + feature_snapshot hash + explainer version/output scale; historical report clearly separate; rule reasons separately labeled; unavailable if no exact calculation. Native tree contribution accepted only after golden parity/additivity against SHAP reference on same scale; no substitution with global importance. Public bounded max 1 explanation request at a time/session, cache exact results, quota gate; failure returns explicit unavailable, local report remains. G0 representative model POC verifies memory/size/time; G4/G9 repeat actual champion. Monitor drift on sample-supported features and prediction distributions; PSI threshold diagnostic, no autonomous retraining. Shadow uses same eligible events, no action effect; feedback labels only after maturity.

Sandbox policy activation creates a scoped release binding (release_bundles.scope_id NOT NULL) using unchanged verified model, preprocessor, calibration and feature manifest; server validates compatibility and computes new content_hash. A simulated checker approval is recorded as simulated, no global release authorization. Master model artifact stays immutable; new scope pointer only affects next replay. Local approval identity is independent. When model loading fails before a valid bundle exists, do not invent a decision version: pause replay; if pinned compatible binding is known but inference transiently fails, UNSCORED REVIEW is allowed only per §14 guard; mismatched deployed hash always pauses, no fabricated score.

## R02 serving activation & rollback
| Stage | Gate / evidence |
| --- | --- |
| APPROVED | Scientific and governance checks on immutable manifest; distinct maker/checker |
| STAGED | Package exact artifact, feature code, preprocessor, calibration, dependency lock, compatible policy and prior bundle retention |
| DEPLOYED | Candidate deployment_ref, immutable digest, environment/profile; not yet serving pointer |
| VERIFIED | Auth/health, actual golden inference, artifact checksum, runtime compatibility and resource smoke test; store evidence hash |
| ACTIVE | Atomic CAS of scoped active pointer; target content_hash, approval and verified release_envelope_hash match; effective time reached; new replay only |
| FAILED_DEPLOYMENT / RETIRED | No new replay; old pointer remains unless explicit verified rollback; record reason |
Controlled CI deployment; public no hot swap or admin control. Runtime checks pinned binding content hash, verified release envelope and deployed artifact hash at every scoring call; mismatch pauses run before fake decision. Retain old artifacts for active run or stop gracefully if unavailable; rollback restores verified deployment and matching pointer only after golden/compatibility checks. Existing decisions remain immutable. Global artifact is read-only; policy-bound binding created per scope, including local master workspace. Sandbox simulated approval cannot promote global model. No active state solely from database pointer change.
**R02 serving activation lifecycle**

```mermaid
stateDiagram-v2
    REGISTERED --> VALIDATED
    VALIDATED --> SHADOW_TESTED
    SHADOW_TESTED --> APPROVED
    APPROVED --> STAGED
    STAGED --> DEPLOYED
    DEPLOYED --> VERIFIED: golden / hash / smoke
    VERIFIED --> ACTIVE: content / approval / envelope CAS
    DEPLOYED --> FAILED_DEPLOYMENT: mismatch
    ACTIVE --> RETIRED: new active binding
    RETIRED --> STAGED: approved rollback
```
Q33 uses old deployed hash with new pointer candidate: activation rejected, prior active retained. G4 serving compatibility precedes G5; G8 shadow/rollback fault evidence extends baseline, not first implementation of version pinning.

## FSC-03 — non-circular content / approval / deployment binding
Canonical hash input = UTF-8 deterministic JSON (RFC 8785 compatible canonicalization, no NaN/Infinity; amounts/precision-sensitive numbers as canonical decimal strings). Sort keys, stable arrays where order semantic; SHA-256 lowercase hex. Content manifest excludes content_hash field itself, approvals, checker decision, mutable status and deployment evidence. content_hash = SHA256(canonical content manifest). Approval target_hash = content_hash for BUNDLE; for CASE/POLICY/CAPACITY hash the immutable submitted target, scope and revision/command fields, excluding checker decision and approval ID. Maker submits hash and version; checker approves same immutable content. Approval record contains target_hash, target_revision, distinct typed actor IDs, result, reason, timestamp and simulated flag. No hash is recomputed merely to add approval.
Release envelope = canonical {scope_id,bundle_id,content_hash,approval_id,approval_target_hash,approval_result,environment,dataset_profile,deployment_ref,artifact_hash,golden_report_hash,verified_at}. release_envelope_hash = SHA256(envelope); exclude envelope hash itself and pointer/status. Activation requires APPROVED matching target, actual deployment verification and pointer CAS; envelope stored with model_activations, immutable. For local master BUNDLE approval target_hash must equal content_hash; for scoped sandbox policy binding the referenced approval is exact POLICY target_hash, simulated=true allowed only same demo scope. IS-08 verifies approved policy content/version in binding, unchanged admitted verified global model/feature/calibration/runtime artifacts, and actual serving verification for the scoped binding; never confers global promotion. Bind scope, profile and environment in all references. Rollback creates new verified envelope and pointer record; reuse prior approval only if target unchanged and still eligible; otherwise new approval. Old runs retain pinned bundle and compatible deployment; unavailable → controlled pause.
Illustrative acceptance (no runtime): manifest M → content hash H; approval A targets H; verified deployment D produces envelope E; changing A or D changes E, not H. Editing M changes H, invalidates A and E. Mismatch denies activation, previous pointer unchanged (Q33a).

---

# 29 / Security, privacy & RBAC
Role groups: Administrator (A), Risk Manager (R), Fraud Analyst (F), ML & Data Engineer (E), Executive/Auditor (V). Viewer entitlements separate executive aggregates vs auditor scoped audit. Demo is separate constrained access profile. Admin does not inherit fraud approval; permission checks at API and DB, no UI-only enforcement.
| Permission | A | R | F | E | V | Demo |
|---|---|---|---|---|---|---|
| Dashboard/aggregate | Y | Y | Y | Y | Y | Own |
| Transaction detail | Scope | Y | Y | Scope | Scope | Own |
| Investigate/submit | - | Y | Y | - | - | Own |
| Approve case | - | Y* | - | - | - | Scripted* |
| Draft policy | - | Y | - | - | - | Own draft |
| Approve/activate | - | Y* | - | - | - | Sandbox* |
| Train/registry request | - | - | - | Y | - | Read |
| Promote model | - | Y* | - | Request | - | - |
| Data pipeline / recovery | - | - | - | Y | - | Read |
| Manage user grants | Y | - | - | - | - | - |
| Audit log | Scope | Y | Scope | Scope | Scope | Own |

Y = permitted in granted scope; * = checker distinct from maker. Public demo checker uses explicit simulated second persona with separate identity or server-controlled scripted approval, never real privileged identity; if not supported, show read-only verified case. Actual maker-checker tested locally with two users. All demo data scoped by session and owner, expiry enforced. Never expose Supabase service-role key, model signing secret, internal admin routes or raw research labels. RLS enabled on all public exposed tables, default deny; sensitive labels/registry/admin in private schema. Server privileged writes explicitly re-check authorization and scope; prefer restricted DB roles. Auth token validation, CSRF for cookie mutations, CORS allowlist, secure cookies where used, rate limiting and secret rotation. No PAN/CVV/PII. No PCI DSS/OJK compliance claim.

## Permission-level authorization and identity lifecycle
Public: Supabase anonymous sign-in with free CAPTCHA/Turnstile if terms/availability verified at G0; configure provider rate limit and enforce per-owner/session/IP/global admission limits. JWT signature, issuer, audience, expiry, subject, is_anonymous; role/grants fetched server-side, never client claims. Session state CREATED→ACTIVE→EXPIRED/TERMINATED→PURGED; one active demo session per anonymous principal, max 3 globally. Access expiry immediate at 15 min; data purge target 24h; admin removes orphan anonymous Auth users after session purge and grace; use controlled maintainer sweep and bounded request cleanup for DB only. If Auth admin cleanup unavailable, stop new admission when user-count budget reached. Anonymous profile cannot link to privilege; no demo real admin route. CAPTCHA protects provider signup directly, not merely app page.

## Named permission matrix — operation-level
| Permission | Allowed roles (union; endpoint row narrows) | Scope and enforcement | API IDs |
| --- | --- | --- | --- |
| alerts.assign | D,F,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-033 |
| alerts.read | D,F,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-032, API-035 |
| alerts.update | D,F,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-034 |
| analytics.export | D,E,F,R,V | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-064 |
| analytics.read | A,D,E,F,R,V | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-001, API-002, API-003, API-004, API-061, API-062, API-063 |
| audit.export | A,D,R,V | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-094 |
| audit.read | A,D,E,F,R,V | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-090 |
| cases.approve | D,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-042 |
| cases.create | D,F,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-036 |
| cases.read | D,F,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-037, API-038 |
| cases.reopen | D,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-043 |
| cases.submit | D,F,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-041 |
| cases.update | D,F,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-031, API-039, API-040 |
| data.read | A,D,E,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-069, API-070, API-073 |
| data.recover | E | Local privileged; explicit granted workspace | API-071, API-072 |
| demo.control | D | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-009 |
| demo.create | Bootstrap-only (no D grant yet) | API-005 verified anonymous JWT, fixed admission only; issued D after commit; no operational scope before success | API-005 |
| demo.read | D | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-006 |
| engine.read | D,E,F,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-020, API-021, API-022, API-023 |
| experiments.read | D,E,R,V | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-066, API-067, API-068 |
| experiments.train | E | Local privileged; explicit granted workspace | API-065 |
| explain.read | D,E,F,R,V | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-024, API-025, API-026, API-027 |
| labels.read | D,E,F,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-044 |
| labels.verify | R | Local privileged; explicit granted workspace | API-045 |
| models.approve | R | Local privileged; explicit granted workspace | API-079 |
| models.promote | R | Local privileged; explicit granted workspace | API-080, API-081 |
| models.read | D,E,R,V | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-074, API-077, API-082 |
| models.register | E | Local privileged; explicit granted workspace | API-075 |
| models.shadow | E | Local privileged; explicit granted workspace | API-076 |
| models.submit | E | Local privileged; explicit granted workspace | API-078 |
| network.read | D,F,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-028, API-029, API-030 |
| policies.activate | D,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-053, API-054 |
| policies.approve | D,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-052 |
| policies.create | D,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-047 |
| policies.edit | D,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-048 |
| policies.read | D,E,F,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-046, API-049 |
| policies.submit | D,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-051 |
| policies.test | D,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-050 |
| profile.read | A,D,E,F,R,V | Own profile only | API-083, API-084 |
| profile.write | A,D,E,F,R,V | Own profile only | API-088, API-089 |
| replay.control | D,E,F,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-007, API-008 |
| replay.read | D,E,F,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-011, API-012 |
| replay.score | D,E,F,R | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-010 |
| strategy.read | D,F,R,V | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-055, API-059, API-060 |
| strategy.save | D,F,R,V | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-058 |
| strategy.simulate | D,F,R,V | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-056, API-057 |
| system.infra | A,E | Local privileged; explicit granted workspace | API-095 |
| system.read | A,D,E,F,R,V | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-091, API-092, API-093, API-096 |
| transactions.detail | A,D,E,F,R,V | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-014, API-016 |
| transactions.export | D,E,F,R,V | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-015 |
| transactions.read | A,D,E,F,R,V | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-013 |
| users.manage | A | Local privileged; explicit granted workspace | API-085, API-086, API-087 |
| views.read | D,E,F,R,V | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-018 |
| views.write | D,E,F,R,V | Own session D; granted scope; assigned case F; V explicit entitlement; checker guard where applicable | API-017, API-019 |
Field projection: V executive receives aggregates by default, transaction details only with explicit read grant and masked entity identifiers; V auditor receives scoped redacted audit via audit.read entitlement; E reads feature vectors and run references only with engineer scope, no direct source_truth public; D sees only own synthetic scope and sanitized global evidence, never private labels or admin grants; A sees identity and system status, fraud transaction detail only if explicitly entitled and never gains case/model/policy approval. F case update only assigned or allowed unassigned self-claim; R may reassign/approve except own proposal. SQLAlchemy restricted service role/procedure must apply scope filters and composite FK, no unrestricted service-role bypass; RLS authenticated anonymous vs permanent claims; revoke SELECT/INSERT/UPDATE/DELETE on operational tables from browser; API projection and private notification only. Policy enforcement tests both API and direct database/Realtime boundary. Supabase Auth admin cleanup restricted maintainer context; no public endpoint.

Demo scripted checker uses distinct non-login SYSTEM profile tied to sandbox scope and a simulated=true approval flag; cannot authenticate, grant privileges, or approve master records. Maker/checker constraint compares actor identity and approval target revision. Real authorization uses local distinct authenticated accounts. Role code D is an access profile, not sixth operational role group.

## R02 API-first authorization & identity bootstrap
| Principal | Scope resolution | Guard |
| --- | --- | --- |
| Anonymous demo | exactly one server-created own active demo session | Auth JWT verified, CAPTCHA/rate/global admission, expiry; no client role grant |
| Local user | explicit workspace selector if multiple grants; sole active grant otherwise | validate scope against current grants every request; ambiguous selector 409 SCOPE_REQUIRED |
| Executive / auditor | selected entitled workspace with aggregate/audit projection | no raw transaction/ground truth unless separately named permission |
| System principal | non-login purpose-bound scoped credential | no user role grant, no global approval by sandbox checker |
JWT signature, issuer, audience, expiry verified server-side; role/scope resolved from authoritative grants, not client claims. Bootstrap anonymous profile/scope/session/fixed D grant/scoped SYSTEM checker atomically through restricted bootstrap service under §36 locks; if failure rollback and cleanup idempotently, no orphan entitlement. Local profile auto-provision only after approved grant; no anonymous local admin. Logout/expiry/termination invalidates admission immediately. API query/mutation uses restricted non-BYPASSRLS backend role; transaction-local subject/scope/permission context set and validated inside transaction, cleared on commit/rollback; pooled reuse must not retain context. No unrestricted service-role for normal requests; Auth admin cleanup separate minimal credential. All operational tables private, browser grants revoked; RLS defense-in-depth matches scope and operation. Browser communicates via Auth and private Realtime notification only, no direct operational PostgREST SELECT or mutation. Notification envelope contains scope, resource type, opaque ID, version, event kind; no record detail/labels; actual detail re-fetched through API. For expiry/revocation, use bounded subscription lease and server-side publish eligibility check; revoke subscription at expiry/permission change, reconnect reauth; stale connection must receive no additional scoped data. If provider cannot enforce this, disable Realtime and use authorized capped polling. API field projection allowlisted per permission, assignment and scope; saved views/export enforce same projection. SSR/cache no-store for session-private data; static sanitized reports separate. Q30–Q32/Q36 required before public release.

## FSC-01 — bootstrap-only access, typed principals and command-specific authorization
| State | Allowed behavior |
| --- | --- |
| PRE_AUTH | Auth provider sign-in only; no operational access |
| AUTHENTICATED_UNSCOPED | Verify signature, issuer, audience, expiry, anonymous claim; only API-005 admission, no operational read/write |
| BOOTSTRAP | Restricted server BOOTSTRAP principal checks rate, CAPTCHA/admission policy, global resource reservation, existing active owner and idempotency. Lock global admission then verified principal; client cannot pick scope, grant, checker or actor. |
| ACTIVE_SESSION | One atomic commit creates HUMAN profile if needed, own scope/session, fixed D grant, scoped non-login checker, original response. Current grants required on every operational request. |
| EXPIRED / FAILED | Access denied; no partial grant; same-key recovery returns original valid result or expiry error; external anonymous Auth orphan cleanup separately, never cross-session. |
Global bootstrap reservation and ledger exception permits null scope only for API-005/IS-06/IS-09 bootstrap. On admission failure, charge attempted resource even if no session created. Partial unique active owner prevents concurrent duplicate; same-key immutable result, changed digest conflict, another active owner session returns ACTIVE_SESSION_EXISTS. No operational permission granted to unscoped JWT; bootstrap credential private, cannot select unrelated rows or issue arbitrary grants. D remains access profile, not extra role. Local users require approved grant; scope selection server-authorized.
Actor mapping: HUMAN profile maps auth_subject to JWT; SYSTEM profiles have no Auth user, password, JWT or role grant; server resolves actor from purpose-bound context only. BOOTSTRAP system actor creates fixed D only. SANDBOX_CHECKER created once per DEMO scope; script may approve own scoped case/policy/capacity only, with simulated flag, exact target hash and maker distinct; never BUNDLE/global/local approvals. All approval, case revision and audit actor references resolve profile IDs; user cannot pass checker identity. Local checker is separate authenticated human and active named permission; maker/checker grants rechecked at commit.
| API-008 action | Guard (within current scope) |
| --- | --- |
| PAUSE/RESUME/STOP/RESET | replay.control plus allowed state; START remains API-007 |
| RESOLVE_QUARANTINE | replay.control AND recovery entitlement: local E/R or own demo D registered synthetic source; audited reason |
| REQUEST_CAPACITY_EXTENSION | replay.control AND capacity.request; local F/R or own D; fixed bounded command, immutable hash/version |
| APPROVE_CAPACITY_EXTENSION | capacity.approve; local R checker distinct from maker; own D invokes fixed SANDBOX_CHECKER, cannot act as checker itself |
| APPLY_CAPACITY_EXTENSION | internal IS-03/IS-07 server-only purpose-bound command after exact approval; no API access; apply once, recheck interval/version/cap |
Named permissions capacity.request (F,R,D) and capacity.approve (R; D only scripted invocation) extend permission registry, not role groups or routes; grant on least privilege. `replay.control` alone never authorizes capacity approval or apply. Q07a/b,Q20a,Q28a/b,Q30a,Q35a mandatory. No direct private table access or RLS relaxation.

---

# 30 / Threat model & reliability controls
| Threat / failure | Control | Test evidence |
|---|---|---|
| Cross-session IDOR | RLS, composite scope keys, JWT and server auth | T15.2 negative API/DB |
| Privilege escalation | Server role grant checks; no client role claim | T15.3 |
| Replay/duplicate request | Digest, unique key, atomic quota/cursor | T02.2/T04.2 |
| SQL/DSL injection | Parameterized SQL, typed allowlist rules | T09.1, security suite |
| XSS / CSV injection | Output escaping, CSP, export sanitizer | T03.3, ZAP |
| Artifact poisoning | Allowlisted immutable artifact + hash verification | T14.1 |
| Label/feature leakage | Private label store, as-of test, manifest | T04.1/T12.3 |
| DoS / quota exhaustion | Bounded batch, rate/usage caps, no unbounded uploads | T02.1/NFR01 |
| Event loss / broker crash | Outbox/inbox, retry, DLQ, recovery test | T13.3 |
| Stale feature/model | Version checks, degraded review, rollback | T04.4/T14.3 |
| Logs exposing secrets | Redaction, minimal telemetry, retention | T16.3 |
| Dependency vulnerability | Lockfiles, Trivy, secret scan, patch review | Release gate |

Operational runbook: detect via health/metrics → pause demo or replay → capture redacted correlation ID, model/policy version and last successful cursor → classify transient/permanent → retry bounded or quarantine → restore known good release → reconcile transaction/decision/alert counts → record incident and corrective action. Local backup: encrypted dump/artifact manifest to local controlled storage, restore to isolated DB and compare counts/checksums; public limited data regenerable from permitted fixtures. Target recovery in controlled test ≤15 min local; RPO 0 committed business events within tested restart, not guarantee for hardware loss. No availability SLA.

## Additional threat paths & privacy controls
| Threat | Control / negative test |
| --- | --- |
| Anonymous account farming | Provider CAPTCHA/rate limit, admission cap, expiry and maintainer user cleanup; Q07/Q20 |
| Cross-session SSR/cache leak | Private routes dynamic/no-store; response Cache-Control private,no-store; static pages only sanitized public snapshot; test two users sequential and parallel Q07 |
| Service-role bypass | Restricted DB user/procedure with scoped grants, no client service key; server authorization before any privileged query; direct RLS tests Q07 |
| Realtime unauthorized subscription | Private scoped channels and RLS, no hidden labels in published tables; reconnect with revalidated token T02.3 |
| Quota exhaustion via expensive endpoint | Reserve resource units per action, rate cap and budget fail-closed; Q10 |
| Race / stale lease | Fencing token and version guard, atomic commit; TN15 |
| Model/feature mismatch | Bundle hash and golden vectors, reject activation TN18 |
| Evidence / export abuse | No public uploads; allowlisted reference and max length, plain text escape, formula-safe export T03.3 |
| Ground truth disclosure | Private schema no browser/Realtime grants; projection excludes source scenario; Q13 |
**Threat DFD — trust boundaries**

```mermaid
flowchart LR
    U[Untrusted browser] --> A[Auth / rate gate]
    A --> F[FastAPI scoped services]
    F --> D[Restricted DB role / RLS]
    D --> P[Private labels / registry]
    D --> R[Private minimal notification]
    R --> U
    F -->|authorized field projection| U
    M[Maintainer CI / local trusted] --> F
    M --> P
```
No direct browser edge to private schema or privileged mutation. RLS default deny; semua operational tables private dan tidak diberi SELECT/INSERT/UPDATE/DELETE kepada anon/authenticated browser roles; query/mutation melalui FastAPI. Realtime private notification minimal saja, tanpa payload record. For shared aggregate snapshots publish sanitized separate static assets. CORS exact allowlist, bearer only for API; if cookies use CSRF and secure SameSite. Secrets rotate on leak; redact auth header, payload PII, source labels. Backup local encrypted; public session data regenerable, no persistent personal customer data. Retention and audit purge below.

R02 threat controls: direct DB bypass denied by revoked browser grants/private schema, not merely scope-only RLS; backend role least privilege and transaction-local scope verified in reused pool (Q31,Q32). Resource abuse: global + per-operation limits before costly processing; unknown/stale telemetry fail closed; provider free-plan/no billing boundary (Q34). Active notification revocation at expiry: private bounded notification or HTTP polling fallback (Q36). Approval replay attack: submitted content hash and expected revision plus current checker grant (Q35).

---

# 31 / NFR — engineering quality targets
| ID | Requirement / target | Verification |
|---|---|---|
| NFR01 | Rp0; no paid plan/upgrade; hard public quota and offline fallback | Billing screenshot/usage, cap test |
| NFR02 | Local sustained 20 TPS target; stretch 100 TPS; 10-min test | k6 + broker/DB metrics; report hardware |
| NFR03 | Local warm inference p95 ≤100 ms; e2e p95 ≤500 ms; stretch 50/200 ms | Measured load test |
| NFR04 | Public warm batch p95 ≤2 s for 5 events target; cold start separately reported, timeout/degraded UX | Cloud PoC benchmark |
| NFR05 | 0 duplicate effects or lost committed events in controlled recovery | Fault injection and reconcile |
| NFR06 | 100% critical action audit coverage | Reconcile actions/audit |
| NFR07 | 0 unresolved critical security findings; verified-unscoped bootstrap only, deny unauthorized access, no system impersonation | ZAP/Trivy/manual auth tests |
| NFR08 | WCAG 2.2 AA target; keyboard, contrast, focus, non-color state | axe/manual checks |
| NFR09 | Responsive 320–1920 CSS px; no body overflow/overlap; compact and comfortable density | Playwright screenshots |
| NFR10 | EN default + ID complete UI strings, units/timezone, accessibility labels | Locale regression |
| NFR11 | Reproducible build/training using pinned dependencies and manifests | Clean build + rerun |
| NFR12 | No fabricated metrics; mode/source/version/freshness visible | UI/source reconciliation |
| NFR13 | Session expiry and target 24h purge; bounded graph/export | Auth/retention tests |
| NFR14 | Independent static showcase accessible if backend/frontend unavailable; no false live state | Simulated outage E2E |

Targets are engineering acceptance proposals pending PoC, not achieved results. Record sample size, warm/cold, concurrency, test duration, errors and hardware for every benchmark. If cloud performance fails, reduce batch/feature workload or adopt free fallback; do not silently relax target or pay. Public target is intentionally different from local continuous streaming benchmark. NFR waiver must be documented and accepted before release, except Rp0 and security which are non-negotiable.

| ID | Requirement / measurable target | Verification |
| --- | --- | --- |
| NFR15 | Concurrency: canonical lock order, no lost update, stale fence commit or duplicate effects in 20 parallel same-cursor requests; 100 duplicate retries | TN15 race/lease/fault fixtures |
| NFR16 | Public bounded batch ≤5; 500 events/session, 1000/day, 3 active sessions; all costly endpoints bounded; actual overrun never truncated; settle once and throttle | TN16 quota boundary + measured resource budget |
| NFR17 | Controlled local restart ≤15 min; 0 lost committed effects in tested recovery; hardware loss excluded | TN17 kill/restart + reconciliation |
| NFR18 | 100% content/approval/envelope integrity and golden parity within manifest tolerance; incompatible versions rejected | TN18 activation/rollback fixtures |
| NFR19 | Every committed SCORED decision has canonical event, same-transaction snapshot, scoped pinned bundle, audit and applicable alert; UNSCORED has known bundle, nullable snapshot, null p/anomaly/risk and REVIEW + reason/alert/slot; INVALID/PAUSED no decision; 0 orphan/cross-scope FK | TN19 DB reconciliation |
| NFR20 | Unscored/stale/offline/quota state explicit; no fabricated score; independent static available in controlled provider outage test | TN20 failure E2E |
| NFR21 | Clean local setup and CI reproduce build/test with locked versions; separate training/serving dependencies | TN21 clean clone test |
| NFR22 | Expiry denies access immediately; DB purge target 24h, anonymous identity cleanup checked daily when maintainer active; paused service cannot guarantee purge SLA; block admission if backlog exceeds limit | TN22 clock/cleanup tests |

R02 measurement supplements (NFR IDs unchanged): TN01 verify account no-billing configuration; TN04 cloud cold/warm p95 per successful bounded batch with sample size; TN05 offered/committed/skipped/rejected separate, no duplicate effects; TN06 independent committed action ledger vs audit; TN13 immediate expiry, 24h target purge/backlog admission stop; TN15 Q25–Q28 race and recovery; TN16 Q34 operation resource vector; TN17 reconstruct unfinished request; TN18 Q33 deployed hash + golden verification; TN19 Q29/Q30 conditional integrity; TN20 capacity pause and independent static; TN22 Q36 revocation and pooled context. No performance target waived implicitly. All NOT RUN.

---

# 32 / Precision Finance — design system & identity
Custom design language: financial operations terminal + analytical workspace. Use functional visual hierarchy, distinct layouts, neutral surfaces, restrained semantic risk colors, no generic template, no excessive glass, gradients, decorative cards, stock images, giant headings, artificial filler or meaningless badges. Radix primitives may support interactions; visual system custom. Reference patterns from Stripe Radar, Linear, Bloomberg-style terminals and graph workspaces without copying branding/UI.
| Token | Dark / Carbon | Light / Porcelain |
|---|---|---|
| Canvas | #0B1017 | #F4F6F8 |
| Surface | #111923 | #FFFFFF |
| Elevated | #182330 | #E8EDF2 |
| Border | #293645 | #D7DEE6 |
| Text primary | #E6EDF5 | #172333 |
| Text secondary | #8F9EAE | #607083 |
| Brand / action | #2165E8 | #2165E8 |
| Semantic base | Teal #0D9488; amber #D97706; red #DC2626; neutral #64748B; ML #7C6CB0 | Adjust foreground shades per contrast tests |

Typography: IBM Plex Sans headings and KPI tabular figures, Inter body/table, IBM Plex Mono IDs/logs. Headings 24–28px, sections 16–18, body 13–14, table 12–13, metric 28–36. Spacing 4/8/12/16/24/32/48px; radius input 6, buttons 6–8, panels 8–10. Border 1px; subtle elevation only. Sidebar 224–248px / collapsed 64; header 52–60; rows 36/44/52; desktop 12-col grid; 120–250ms transitions. Use risk text+symbol, never color alone. Contrast 4.5:1 normal text, 3:1 large text and relevant UI components; target WCAG 2.2 AA [S10].

## Operational tokens and component anatomy
| Token / component | Normative specification |
| --- | --- |
| Surface hierarchy | canvas → workspace surface → selected row → overlay; panel borders 1px, use elevation only for menu/drawer/dialog; no decorative gradients |
| Text hierarchy | Page title 24–28, section 16–18, body 14, metadata/table 12–13, mono ID 12; ≥4.5:1 normal text, ≥3:1 controls/large text; semantic shades checked per theme |
| Grid | 12 columns desktop; 24px page gutter, 16px panel gap; tablet 16px, mobile 12px; header 56px, sidebar 240/64px |
| Table | Header sticky, row 36/44/52 density, right-align amounts, stable sort affordance, selected state + keyboard focus, column resize/visibility; bounded horizontal scroll only within table |
| Risk indicator | Label + icon/shape + score; no color-only; raw score decimal display, severity band unrounded; null → Unscored |
| Metric strip | Label, value/unit, delta with comparable period, freshness, tooltip formula; no gratuitous icon or separate card per KPI |
| Inspector | Context title, entity ID/copy, primary action, provenance, collapsible evidence; width 400–560 desktop; full-screen mobile |
| Form | Label and helper/error tied to input; action bar with submit/cancel, disable while pending, explicit destructive confirm; preserve draft on recoverable error |
| Graph | Canvas plus zoom/reset, legend, filter, list alternative, node focus and inspector; no inference of guilt from link |
| States | Skeleton of same geometry, empty reason/action, error retry, stale timestamp, permission denied, quota and offline mode; no fake values |
| Motion | 120–250ms, no looping ornament; reduced-motion disables nonessential animations; visible focus and restoration |
| Typography/license | IBM Plex Sans/Mono and Inter; bundled open-source license notices; no paid assets |
No generic template acceptance: do not use default component appearance, giant hero, all-card grid, gratuitous gradients, stock images, excessive shadows, arbitrary icon/emoji density, ornamental AI copy, broken or fake actions. Reviewer checks screen hierarchy against primary job, density, alignment, actual chart purpose, coherent tokens and no overflow. G1 rubric and G9 screenshots required; design reference is inspiration, not copied branding.

## R02 component state tokens and accessibility
| Token / component | Required states / contract |
| --- | --- |
| Surface | canvas, panel, elevated, selected, hover, disabled; theme-specific solid layers; no blanket glass/gradient |
| Foreground | primary, secondary, muted, disabled, inverse; validate normal text ≥4.5:1, large ≥3:1, relevant nontext/focus ≥3:1 |
| Semantic risk | separate foreground/background/border per severity and theme; icon/text label, never color alone; unscored N/A distinct |
| Action button | primary/secondary/destructive/default/hover/pressed/focus/loading/disabled; spinner preserves width; disabled reason; no duplicated submit |
| Table / filter | compact/comfortable density, resize, keyboard row focus/selection, sort state, stale/empty/error, URL or saved scoped view, reset; mobile reflow |
| Inspector / dialog | focus trap when modal, focus restoration, escape, unsaved-change confirmation, resize desktop and full-screen mobile |
| KPI / chart | unit, time range, denominator, source/freshness; accessible table alternative, keyboard filter, null/no-data not zero; no decorative charts |
| Graph | pan/zoom, selected node, truncated warning and keyboard list alternative; cap display; no inaccessible graph-only evidence |
| Form / timeline | inline errors, expected-version conflict, actor/revision/clock type, retry hints, permission-restricted states |
| Replay | running/paused/capacity/unavailable/expired/quota; explicit recovery action and current cursor; no fake live indicator |
Theme-specific token values for hover/selected/focus etc finalized from selected prototype at G1 with contrast measurements; no universal semantic hex reuse. Motion 120–250ms, reduced-motion honored. Component review at 320, 360, 768, 1024, 1280, 1440, 1920 CSS px; EN/ID and both themes, keyboard and 200% zoom/reflow. G1 rubric ≥90/100 plus no functional/accessibility blocker, selected prototype evidence; G9 compare implemented visual screenshots to approved design and task flow. No generic template or AI slop; layout based on actual operational job.

---

# 33 / UI architecture — page-specific layouts
| Surface | Layout & interaction pattern |
|---|---|
| Login | Branded split, compact form, clear demo entry, no irrelevant marketing |
| M01 Command | KPI strip + risk trend + priority queue; linked filters |
| M02 Live | Event terminal + inspector; replay control, connection/lag |
| M03 Transactions | Virtualized table, filter builder, detail drawer |
| M04 Engine | Decision trace, model/policy control status, history |
| M05 Explain | SHAP waterfall and feature table; version and scale |
| M06 Network | Graph canvas, entity inspector, list alternative |
| M07 Alerts | Priority queue, SLA/assignment, batch controls scoped |
| M08 Cases | Three-pane queue/evidence/timeline; resizable and keyboard |
| M09 Policies | Rule builder, version diff, dry-run and approval |
| M10 Strategy | Parameter rail + comparison results, cost chart/table |
| M11 Analytics | Linked charts, cohort tables, drilldown |
| M12 ML Lab | Research comparison, PR/calibration, artifact explorer |
| M13 Data | Pipeline DAG, quality table, lineage, event status |
| M14 MLOps | Registry, promotion/rollback history, drift report |
| M15 Access | User table, permission matrix, session/security controls |
| M16 System | Logs, health strip, latency/lag, audit table |
| About | Technical case study, repository link, verified evidence, limitations |

Component system: shell, command palette, filter toolbar, advanced table, data density toggle, inline metric, risk indicator, contextual drawer, evidence list, timeline, version diff, graph inspector, chart legend, pipeline DAG, log viewer, toasts and confirmation. Every action has loading/error/empty/disabled/success states; destructive actions require explicit confirmation. Saved views and filters retain scope. Financial amounts align right with tabular numerals. Long IDs truncate with copy affordance; charts include accessible table or summary.

## Screen-level specification — 18 primary screens
| Screen | Primary job | Layout / placement | Primary action | Data and state | Adaptive behavior |
| --- | --- | --- | --- | --- | --- |
| Login | Authenticate/demo access | Split 40/60, brand/short rationale left, form right | Continue / start demo | Auth errors, CAPTCHA, session cap | Mobile single form, clear focus, no promo hero |
| M01 Overview | Understand risk and workload | 12-col KPI strip, trend 8 + distribution 4, queue full width | Inspect priority alert | KPI source/denominator/staleness | Stack charts then queue, comparable filter persists |
| M02 Live | Control replay and inspect events | Toolbar + stream 8/12 + inspector 4/12, sticky status | Start/pause replay | Cursor, lease, lag, quota, unscored | Mobile run controls + list → full detail |
| M03 Transactions | Find transaction | Full-width filter/table, drawer 480px | Open detail / export | Empty result, pagination, restricted fields | Compact rows with amount/time/risk, drawer full screen |
| M04 Engine | Inspect model and policy decision | Status strip, trace step list + reason panel | Inspect decision trace | Missing bundle or stale feature | Stack trace and reasons, no fake p |
| M05 Explainability | Understand contribution | Selected transaction header, waterfall 7 + feature table 5 | Generate exact explanation | Scale/cache/unavailable | Accessible table and chart summary |
| M06 Network | Explore observed relationships | Full canvas + 320–400px inspector, top graph tools | Expand entity | Node cap, truncation, source link | List alternative, graph canvas pan/zoom |
| M07 Alerts | Prioritize work | Compact filter/queue, selection action toolbar, SLA rail | Acknowledge/assign | Escalated/overdue/empty | Priority list with row action menu |
| M08 Cases | Investigate and submit | Resizable queue 260, evidence center, timeline 320 | Submit proposal/checker approve | Revision conflict, evidence missing, returned | Step queue → evidence → decision, preserve draft |
| M09 Policies | Build and approve rule | Draft table + editor, version diff split, dry-run result | Validate / submit | Conflict, invalid DSL, self-approval | Sequential editor/diff/approval |
| M10 Strategy | Compare expected cost | Parameter rail 320 + cost result chart and table | Run scenario | Infeasible, assumptions, N/A | Form accordion then results, explicit mode |
| M11 Analytics | Compare cohorts | Linked chart grid, filter rail and drill table | Drill into cohort | Low sample, incompatible units | Stack charts with shared filter drawer |
| M12 ML Lab | Review experiments | Experiment table + PR/calibration plot + report links | Compare models | Report timestamp, unavailable run | Model selector and accessible metric table |
| M13 Data | Check data quality | Pipeline DAG + run/status table + lineage inspector | Inspect quality issue | Quarantine/pending/local-only | Run list → lineage detail |
| M14 Model Ops | Inspect registry/lifecycle | Registry table + bundle detail + drift plot | Local request promote / public view evidence | Incompatible artifact, approval required | Tabs registry/metrics/activation |
| M15 Access | Manage permitted identity | User table + permission matrix + session panel | Edit own preference / local grant | Forbidden, expired, no public admin | Compact profile, scoped permission list |
| M16 System | Check service health and usage | Health strip + resource meter/table + logs | Inspect quota/audit | Unknown usage, stale, degraded | Stack status/usage and log viewer |
| About | Review project evidence | Editorial case study with architecture and report index | Start guided tour / open GitHub | Static/offline and actual vs illustrative | Readable single column, links accessible |
Each screen has header (title, mode/source, freshness, context actions), focus order top-to-bottom/left-to-right, navigation breadcrumb or workspace anchor, specific permission controls, visible loading/empty/error/offline states. Module route links to FR and API catalog; role variants hide unauthorized navigation but server denies direct calls. Screen acceptance: primary action completes with corresponding test, no placeholder buttons, 320–1920 CSS px reflow, both themes/locales, visual hierarchy rubric G1/G9. Login and About use FR-P01/T-P01 and NFR08–14; public evidence pages show local-only actions as report links, never fake controls.

---

# 34 / UI/UX prototypes & responsive acceptance
**Layout concept — investigation-first workbench**

```mermaid
flowchart LR
    N["Navigation / modules / saved views"]
    Q["Case queue / priority / SLA"]
    W["Evidence workspace / transaction / SHAP / related entities"]
    I["Context inspector / timeline / decision"]
    M["Mobile / queue → detail → decision"]
    N --> Q
    Q -->|select| W
    W -->|context| I
    Q -->|adaptive| M
```

Three distinct interactive HTML prototypes must be designed before implementation: P-01 Carbon Risk Terminal (dense operations, compact navigation); P-02 Porcelain Analytics Studio (executive editorial analytical grid); P-03 Atlas Intelligence Workspace (investigation-first docked inspector, resizable split views; recommended candidate, not selected). Same data fixture, task flows and content; visual distinction through navigation, density, type, layout, components and palette. Both themes and responsive behavior in each. Prototype is not production code and is a separate future deliverable.
Evaluate weighted rubric: task usability 25%, visual hierarchy/density 20%, custom identity 15%, layout/component fit 15%, accessibility 10%, responsive behavior 10%, motion/interaction consistency 5%. Minimum weighted score 90/100; no blocking functional/accessibility issue. Score each dimension 0–5, weighted score = Σ(weight × rating/5); identical fixtures/tasks across prototypes. Task tests: find high risk, inspect explanation, assign case, simulate policy, locate model evidence. Record completion, errors, accessibility issues and reviewer notes. Select concept after audit; no UI implementation before decision gate.
Desktop ≥1280px full workbench; tablet 768–1279 collapsed nav and adaptive panels; mobile 320–767 single-pane step flow, full-screen detail, compact table/list and bounded horizontal table scroll. Support keyboard shortcuts (discoverable), focus restoration, reduced motion, screen reader names, target size and clear empty/error/offline/quota states. EN default, ID locale with full translated navigation, labels, errors, charts, dates/numbers and aria text; IDs and source terminology stable. Use unit/currency explicit, no implicit conversion.

## Design review protocol & responsive matrix
Test 320, 360, 390, 768, 1024, 1280, 1440, 1920 CSS px, both EN/ID and themes; 200% text zoom and 400% reflow at 1280 CSS viewport (effective 320), keyboard-only, reduced motion, screen reader smoke, axe + manual focus/contrast. Complex table/graph may scroll within container with accessible alternative; no body overflow. Task usability: reviewer finds risk, inspects explanation, submits case, compares strategy and finds model evidence; log time, errors, completion and screenshots; at least 5 reviewers if available; if not, record limitation and gate remains conditional until agreed evidence. Design approval records prototype version, rubric, screenshot baseline, exceptions, owner. Each of three prototypes covers 18 screen types with shared fixture and differing layout/navigational patterns; selection at G1, not presumed. G9 visual regression compare selected baseline (approved changes through CR), do not claim WCAG conformance from automated scan alone.

---

# 35 / Technology stack & repository strategy
| Layer | Baseline / constraints |
|---|---|
| Web | Next.js, React, TypeScript, Tailwind + custom tokens, Radix, next-intl, next-themes |
| UI tooling | ECharts, Cytoscape.js, TanStack Table/Virtual/Query, Zustand where needed, React Hook Form/Zod, Motion, cmdk, resizable panels, Lucide, Storybook |
| API | Python, FastAPI, Pydantic, SQLAlchemy, Alembic; shared domain and feature package |
| Data/ML | PostgreSQL, Parquet, Polars/Pandas, DuckDB, Pandera, sklearn, XGBoost, LightGBM, SHAP, NetworkX |
| Local engineering | Docker Engine/Compose or eligible free Desktop, Kafka KRaft, Redis-compatible free local engine, MLflow, DVC, Prometheus/Grafana, OpenTelemetry |
| Public | Vercel Hobby, Supabase Free Auth/Postgres/Realtime, lightweight model artifacts; optional Render Free |
| QA/CI | Pytest, Vitest, Testing Library, Playwright, axe-core, k6, ZAP, Trivy, GitHub Actions |

Repository planned: apps/web; services/api; workers/replay; packages/domain, features, contracts; research/notebooks, reports; infra/local; migrations; tests/unit, integration, e2e, data, ml, load; docs/architecture, adr, api, model-cards, qa; artifacts/manifests. No raw restricted datasets, secrets, giant artifacts or private keys committed. Lock package/runtime versions after PoC; license inventory (including Redis distribution and UI dependencies) mandatory. Training profiles local only. Avoid Kubernetes, Spark/Flink, Airflow, Neo4j, paid LLM, managed Kafka/Redis unless approved P2 and zero-cost remains feasible. Use free tools and optional open-source fonts with notices. This is directory/design specification, not source code.

## Compatibility, dependency and licensing governance
Freeze exact Python/Node/Postgres/model library versions at G0; lock npm and Python dependencies and Docker image digests. Train/serve split: cloud only FastAPI, validation/DB, selected model/preprocessor/calibrator and bounded explanation implementation; no MLflow server, notebook, full datasets or GPU. Local cache candidate Valkey or license-reviewed Redis-compatible distribution; no unapproved license. Maintain inventory package, version, source, SPDX/license, transitive dependency, environment, vulnerability result, justification, upgrade owner; include fonts/icons and dataset/artifact redistribution separately. Generate SBOM at CI, secret scan, Trivy and license review; deny unknown or prohibited licenses until reviewed. G0 compatibility matrix tests local Windows/WSL2 or Linux, CI Linux, provider Python runtime, native wheels, Postgres pooler, Auth/RLS, model serialization; G4 retest actual champion. No paid license or commercial UI kit. GitHub Pages static build as separate artifact, no runtime API dependency.

---

# 36 / Zero-cost deployment & capacity management
| Resource | Rp0 implementation / limits |
|---|---|
| Frontend/API | Vercel Hobby personal noncommercial; subdomain + HTTPS [S05,S06] |
| Database/Auth/Realtime | Supabase Free; 500 MB DB, 2M Realtime messages/month [S07] |
| CI | GitHub public standard runners free; artifact/storage quotas monitored [S08] |
| Training/stream/MLflow | Local existing machine; no recurring cloud compute |
| Fallback API | Render Free 750 instance hours/month; sleeps after idle 15 min [S11] |
| Design/test | Open-source tooling; no paid template, LLM API or custom domain |
| Total recurring service fee | Rp0; no paid account upgrade or billable dependency |

Public baseline caps (initial, may decrease after G0): 1–5 TPS, ≤5 events/request, 500 events/session, 15 min expiry, 1,000 events/day globally, max 3 concurrent active demo sessions, graph ≤200 nodes/400 edges, export ≤1,000 rows, max 1 concurrent explanation/session. Per-owner/IP limits (initial 10 batch requests/minute per session; max 3 demo admissions/IP/hour, tune conservatively); 1–5 TPS is burst replay speed, not guaranteed sustained throughput; 10 batches/min × 5 events = at most 50 events/min per session sustained initially. Effective TPS is limited by rate, cursor/lease and resource budget. Public session data target 24h, scope expiry immediate. All operations bounded server-side. No upgrade when quota exhausted.
Free services can pause, cold-start, change terms, or hit limits. Supabase may pause after low activity over a week. No artificial keep-alive abuse, no paid fallback. Electricity/internet/device costs excluded because existing resources assumed. Snapshot fallback is honest and useful, but does not satisfy live inference acceptance by itself.

## Unified resource budget controller (M16)
Provider figures below are planning reference from official documentation, not verified account entitlements. Recheck dashboard and scope of allowance at G0 and G10, including other projects in same account. If limit unknown, disable corresponding heavy operation until measured; no card/trial requiring billing, no auto upgrade.
| Resource | Reference allowance / guard | Measurement |
| --- | --- | --- |
| Vercel CPU | 4 active CPU-hours/month; internal cap 80% = 3.2h | provider usage + measured active CPU estimate |
| Vercel memory | 360 GB-hours/month; cap 288 | provider meter; memory × instance duration estimate |
| Vercel invocations | 1M/month reference; reconcile actual dashboard; cap 80% | all functions incl SSR, retries, cold starts |
| Vercel data/build/log | verify transfer, build, request/body, function duration, bundle, logs at G0 | provider dashboard; no reliance on fixed bundle limit |
| Supabase DB | 500 MB/project; 400 MB initial protection | pg database size + provider usage; include indexes/bloat |
| Supabase egress | 5 GB uncached and 5 GB cached/month reference, track separately | provider dashboard + payload estimates |
| Supabase Realtime | 2M messages/month; 100 msg/s reference; verify peak connections | fanout × updates; subscription count |
| Supabase Auth/Storage | verify MAU, signup rate, storage bytes, file sizes; no unrestricted uploads | Auth counts and storage bytes |
| GitHub Actions/Pages | public standard runners free; Pages limits, artifacts/build quotas verify | CI minutes/artifact bytes/static size |
| Render fallback | 750 free instance hours/workspace/month; idle sleep; verify memory/egress | only if G0 passes; no paid alternative |
U_r = (provider-reconciled usage + unreported estimated usage + reserved work)/allowance; Umax=max across resources. Never double-count overlapping provider and app windows; reconcile using timestamp and conservative upper bound. If telemetry stale >24h or unknown, restrict heavy endpoints until owner verifies dashboard. <60% normal; 60–79% warning/disable heavy exports; 80–89% halt new replay and live SHAP, allow bounded read; 90–99% read-only static/limited cached summary, no expensive API; ≥100% independent static only. Hard admission checks reserve projected units before operation; if any projected resource reaches or exceeds 80% for costly writes, deny 429 RESOURCE_BUDGET_EXHAUSTED. Rate limits applied to reads/auth too; app controls cannot guarantee platform-wide malicious traffic won't consume quotas, provider free plan/no-billing configuration is final cost boundary. Provider unavailable → GitHub Pages; no paid failover.

Example calculation 1,000/day × 30 × 100 ms active CPU / 3,600,000 = 0.833 CPU-hours plus overhead. Old 5,000/day would use 4.167h before overhead; therefore reduced cap. At 1 KB raw/event, 30k events/month ≈30 MB raw, plus indexes, snapshots, WAL, audit and retention. Realtime example 30k × 2 updates × 2 subscribers =120k messages before other traffic. Actual measurements include CPU, RAM, invocations, egress, fanout, auth and failed attempts; not guaranteed fits. Daily cap derived as min of all residual resource budgets / measured upper-bound per-event cost, safety reserve 20%; cap never raised without owner/PoC. Monthly reset uses provider billing cycle, not arbitrary calendar; daily demo count UTC; review capacity uses simulation interval. Rate and quota counters reserved atomically; cleanup only refunds unused estimates, not consumed compute.

## R02 per-operation budget admission (AUD2-006,019)
| Operation | Initial hard workload bound | Resources reserved |
| --- | --- | --- |
| Auth/bootstrap | 3 attempts/min per client key; 3 concurrent active global sessions | Auth/MAU, invocations, DB writes, CPU |
| Replay batch | 1–5 events; 10 batches/min/session; 500/session; 1,000/day global | CPU, memory-duration, invocation, DB/WAL, egress, realtime fanout |
| Read/filter/status | 30 requests/min/session; page≤100; max 3 concurrent reads globally | CPU, invocation, DB query, egress |
| SHAP | 1 concurrent/session and global; 3/min/session; exact cached or unavailable | CPU, memory-duration, artifact/response bytes |
| Graph | 3/min/session; depth≤2, nodes≤200, edges≤400; 1 concurrent global | CPU, DB, egress |
| Strategy simulation | 2/min/session; cohort≤500 events, ≤3 candidate policies, 1 concurrent global | CPU, memory, DB, egress |
| Export | 1/min/session; ≤1,000 rows, ≤1 MB; 1 concurrent global | Query, serialization, transfer |
| Notification | ≤1 active subscription/session, coalesced minimal notification; poll ≥5s if needed | Realtime messages/fanout, invocations, egress |
| Local training / load benchmark | local only; resource profile chosen at G0, CPU models | no public compute |
Initial limits are conservative design caps, not verified provider allowances. Lower automatically on resource protection; raise only via ADR/PoC. Define vector c_o,r = measured conservative upper bound per operation/resource incl cold starts, failed attempts and overhead; no measurement means deny heavy operation until G0. For each resource/window, U_r=(O_r+E_r+R_r)/L_r; reserve vector atomically under canonical lock order below (global then scoped counters) before expensive operation; deny if projected U≥0.8 for costly operations or session/global caps exceeded. O provider reconciled at cutoff, E estimated since cutoff, R outstanding only; avoid overlapping windows, use conservative max if uncertain. Record actual/estimated consumed units including overrun under FSC-02 below; failed/timeout attempts debit measured or conservative bound if unknown. Reservation expiry fences business commit only; late usage settlement still allowed; no refund for compute already spent. Read/health/auth also bounded (minimal admission path itself consumes resources). Warning≥60%, costly admission denied≥80%, ≥90% read-only static/limited cached, ≥100% independent static. Provider usage stale>24h or unknown → deny heavy workloads; maintainer checks dashboard and no paid billing. Free-tier traffic can still exhaust availability before app check; no paid upgrade/payment activation is final cost boundary.
Public offered sustained max 50 events/min/session (10 batches ×5); burst 1–5 TPS, 3 sessions global, 1,000/day hard business cap; actual lower of remaining budget and limits. Local benchmark 20 TPS offered for 10min=12,000 offered; report committed/skipped/rejected/error, local 100 TPS stretch only if hardware. Public benchmark representative bounded batch, no claim same TPS as Kafka. CPU illustration 30,000×100ms=0.833h plus overhead, 80% of 4h=3.2h. With assumed other CPU 1h, remaining scoring 2.2h gives theoretical 2,640/day at 30-day cycle; hard cap 1,000/day still binds. At 500ms/event, ceiling becomes 528/day; all other resources may further reduce. G0 records actual per-operation cost and effective cap before live admission.

## FSC-02 — realized resource accounting and canonical lock order
For each reservation amount R≥0 and absolute actual/conservative consumption C≥0: overrun=max(0,C−R), unused=max(0,R−C). Admission cap applies to new reservations, never to recorded C. `quota_reservations.actual_consumed` may exceed amount; `quota_counters.used` may exceed limit after actual overrun. Do not roll back or clamp actual use. Settlement independent of business success/lease: token identifies original reservation, not authority to mutate transactions. Expiry removes outstanding R once and charges conservative full R if actual unknown; later trusted observation updates cumulative consumption with revision under lock. Keep reservation and usage evidence until reconciled/purge eligible; no client usage reports trusted. Unused computed for display; release outstanding reservation exactly once (not unused again after debit).
Ledger: `usage_metrics` stores absolute observation keyed reservation_id + observation_revision; duplicate revision/different payload rejected, old revisions cannot regress state. Settlement atomically updates reservation, outstanding reserved counter and debit delta = new cumulative accounted amount − previously accounted amount. Increase on new measured overrun; reduce estimate only on verified reconciliation proving lower consumption, never erase actual verified usage or double-refund. For failed/timeout unknown use conservative R (or known larger bound); stale worker may submit trusted late resource telemetry but cannot commit business effect. Global and scoped ledgers represent same operation at different aggregation levels; do not sum them as two provider costs. Provider O/E cutoff excludes already reconciled observations; when attribution uncertain retain conservative upper bound, no unsafe admission. For resource gauges (DB/storage), reconcile measured current stock and pending increments, not lifetime bytes; quota windows preserve period and provider scope. Charge admission overhead/denied attempts conservatively.
Example: reserve 100 ms, actual 140 ms. Outstanding reservation falls by 100; used increases 140; overrun 40; unused 0. Duplicate revision delta=0. If expired first with provisional debit 100, late 140 adds only 40. Record overrun even if used exceeds allowance, flag system event, deny costly admission at projected U≥80%, transition to read-only/static at thresholds; no paid upgrade. If 70 ms actual before expiry: debit 70, release 100 reservation; unused 30 informational. Q34a checks all three paths, including failed attempt and late observation.
| Order | Lock class (only required rows; stable ascending key within class) |
| --- | --- |
| 1 | Global quota counters (resource,period,scope_key), global admission serialization |
| 2 | Scoped quota counters, quota reservation rows |
| 3 | Principal/profile and scope/session/grant rows (bootstrap verified principal serialized by global admission; create new scope after admission) |
| 4 | Replay run, idempotency request row/progress and replay lease; bootstrap has no run, lock request after principal |
| 5 | Review capacity interval and slot rows, approval command state |
| 6 | Feature keys by canonical scope/run/entity/window order |
| 7 | Business target rows, version/pointer, audit, event/outbox and evidence append |
All lock acquisition paths (reserve, commit, expiry, cleanup, capacity, activation, rollback, settlement) use this order or acquire a subset in same order. Identify needed keys before transaction; if new earlier-class key discovered, release/retry with full ordered set, no lock inversion. No DB lock held during inference/provider calls. Bounded retry on deadlock/serialization failure with idempotency and fencing; no duplicate business effect; settlement may use accounting-only subset. Q34b/TN15 verify concurrent cleanup, replay and capacity. G0b must measure costs and test guards; provider configuration remains final Rp0 boundary.

---

# 37 / Deployment runbook & feasibility gate
## Pre-flight (G0) — prove before full implementation
Deploy minimal representative inference path with self-authored representative artifact and feature fixture; confirm free Hobby eligibility, function bundle size, memory, timeout, cold/warm latency, region/DB pool, Auth token/RLS, Realtime subscription, rate/quota and no paid plan. Provider docs may change; verify actual current dashboard limits at deployment. Avoid claiming a fixed bundle ceiling where runtime options differ. If Python bundle too large, minimize serving deps, export a compatible smaller model or use Render Free after testing memory/sleep/egress; parity and license remain mandatory. If no free backend passes, keep v1.0 release gate open and public snapshot labeled until solved.
## Release pipeline
Local: existing PC (candidate 16GB RAM, 4 cores minimum; 32GB recommended for simultaneous profiles), train and validate; create artifact manifest and verified reports. CI: lint/type checks, unit/data/ML tests, integration with isolated services, build, secret/dependency scan, E2E and visual regression, package size report. Deploy staging/preview on free allocation; use separate isolated fixture scope; apply migrations with backup/rollback plan. Run public smoke, auth cross-session, quota, cold-start and fallback tests. Promote approved commit/model manifest, record release tag v1.0 and exact URLs. No secrets in public repo or screenshots.
Operational review: inspect free quota dashboard, DB bytes, error/latency, session cleanup; disable writes at cap or incident. Manual restore Supabase if paused; show offline evidence until back. Rollback frontend/API to known good deployment and compatible model/policy manifest; schema changes backward-compatible or restore documented backup. Publish measured evidence and known limitations. No real financial connection or SLA.

## Gate G0 feasibility matrix and independent fallback runbook
| PoC item | Pass evidence / decision |
| --- | --- |
| Account eligibility | Hobby personal noncommercial, Supabase Free, GitHub public standard; screenshots/terms + no paid billing activation |
| Representative model | Self-authored fixture + trained representative tabular artifact shape (not final restricted dataset); package size, native wheels, actual prediction golden vectors |
| Runtime | Cold/warm timing, p95 batch, active CPU/memory estimate, max timeout, concurrency; report hardware/provider and errors |
| DB/auth | Pooler connection limits, transaction/locking, RLS, anon CAPTCHA and cross-scope tests |
| SHAP | Exact native/SHAP parity with representative model; otherwise bounded unavailable and historical verified report; final champion retest |
| Budget | Measure per operation and estimate every quota resource, fail-closed at cap; verify no paid fallback |
| Static | GitHub Pages static export works without Vercel/Supabase/network API, direct portfolio link and offline label |
| Fallback | Render free only if tested eligible/limits; if no free actual inference passes, release HOLD, not claim full release |
G0 uses self-authored legal fixture, not unadmitted dataset; G3 verifies license before source ingestion; G4 actual champion must repeat serving parity and resource checks; G9/G10 actual environment evidence. Runbook: detect degradation → disable costly endpoints → display mode + static link → check provider quota/pausing → restore free project manually if permitted → reconcile cursor, outbox, session expiry → smoke tests → restore admission under budget. If Vercel unavailable, portfolio README links GitHub Pages independently. Maintainer checks usage and cleanup daily while demo active; no artificial keepalive or external paid scheduler. If provider inactive/paused, static remains independently accessible subject to GitHub availability; no uptime guarantee. Deployment costs excluding owned hardware/electricity/internet.

## R02 G0 exit criteria and stop conditions
| Gate | Mandatory exit evidence | Current status |
| --- | --- | --- |
| G0a | All six AUD2 P0 plus AUD3-001–010 corrected in canonical contracts; §43 focused closure record; 36 QA cases + subcases, stable IDs, residual runtime risks assigned to gates | PASS — R03 specification review only; runtime NOT RUN |
| G0b account | Provider current quotas/terms and free-plan screenshots; no paid billing, domain, trial or mandatory paid dependency | NOT RUN |
| G0b serving | Representative legal fixture/model; actual golden inference, package/dependency compatibility, cold/warm p95 and active CPU/memory/egress recorded | NOT RUN |
| G0b data/security | Restricted DB role/pooler, verified-unscoped bootstrap/concurrent admission/cleanup, cross-scope denial, transaction-local context reuse, expiry/private notifications or polling | NOT RUN |
| G0b reliability | Interrupted batch durable progress, same/new-key distinction, quota settlement incl overrun/late telemetry, lock order, scope binding, capacity pause/recovery | NOT RUN |
| G0b fallback | Independent Pages static evidence accessible without live provider; no fabricated live state | NOT RUN |
| G0b decision | Measured per-operation resource vector and caps, actual free inference succeeds; if no free path then HOLD, static showcase not full release | NOT RUN |
Use self-authored fixture only before G3 admission. G0b is future authorized PoC, not performed in document revision. G4 re-test actual champion and artifact; G5 minimum reliability/security; G8 advanced local broker, rollback; G9/G10 final actual runtime evidence. Provider figures are planning inputs inherited R01, not verified account entitlements. No payment method/automatic upgrades; if primary fails optimize or test permitted free fallback, otherwise HOLD.

---

# 38 / QA strategy & test plan
| Test family | Coverage / tools | Evidence |
|---|---|---|
| Unit | Domain rules, cost, features, metrics; Pytest/Vitest | JUnit and golden fixtures |
| Integration | PostgreSQL, Redis, Kafka, auth, API and worker | Container test logs |
| Contract | Event version/schema, REST OpenAPI and error shape | Contract fixtures |
| Data/ML | Pandera, temporal leakage, parity, calibration, reproducibility | Dataset/model cards, test report |
| E2E | Replay → alert → case → checker → KPI; role tests | Playwright traces |
| Reliability | Duplicate, crash, DLQ, late events, reconnect | Reconciliation logs |
| Performance | k6 local 20 TPS/10min and stretch; public bounded batch | p50/p95/p99, throughput, errors |
| Security | OWASP ZAP, Trivy, secret scan, negative auth | Findings and remediation |
| UI/accessibility | Visual regression both themes/locales, axe/manual | Screenshot baseline, accessibility report |
| UAT | Role journeys and financial simulation review | Signed simulated UAT record |

Test case template: ID, linked FR/NFR, environment, precondition, fixture, steps, expected result, actual result, evidence, severity, status, defect ID. Defect lifecycle New → Triaged → In progress → Fixed → Retest → Closed/Reopened. Blocker/critical: security cross-tenant, lost/duplicated decision, leakage, misleading metrics, paid charge exposure or broken primary journey. No release with blocker/critical or failed mandatory criteria. Target all 64 parent functional acceptance tests, child operation tests, 22 NFR and cross-cutting tests passed; test IDs in modules are planned, not executed. No user data or actual bank environment used for security tests. Performance testing on owned environment only.

## Cross-cutting QA case catalog (NOT RUN)
| Test ID | Scenario / fixture | Linked requirements | Expected result |
| --- | --- | --- | --- |
| Q01 | 20 parallel batches same cursor | FR02.2,NFR15,R07 | One lease; one contiguous commit; losers 409 |
| Q02 | 100 retries same event/key, changed digest | FR04.2,NFR05,R07 | One decision/alert; original result; changed digest 409 |
| Q03 | kill after DB commit before response/offset | FR13.3,NFR17,R07 | Retry original result; durable inbox; no duplicate effect |
| Q04 | lease expiry while old worker scores | FR02.2,NFR15,R07 | Stale epoch rejected; reclaim safe |
| Q05 | model switch while replay active | FR14.3,NFR18,R11 | Pinned bundle; new run required; old decision unchanged |
| Q06 | maker approves own policy/case/model | FR08.3,FR09.3,FR14.3,R10 | 403; no activation; audit deny |
| Q07 | two anonymous users, direct API/DB/Realtime and SSR cache | FR15.2,NFR07,R15 | No cross-session row, token or cached response |
| Q08 | session expiry during batch | FR02.1,FR15.4,NFR22,R12 | No new commit after expiry; access denied; cleanup bounded |
| Q09 | Realtime disconnect/resubscribe | FR02.3,NFR20 | HTTP cursor resync exact, no missing/duplicate rows |
| Q10 | quota 59/60/79/80/90/100%, unknown/stale | FR16.2,NFR01,NFR16,R14 | Threshold transitions; reserve denied; static available |
| Q11 | Vercel/Supabase unavailable | FR01.3,NFR14,NFR20 | Independent Pages direct link; no misleading live data |
| Q12 | tampered calibration/feature schema | FR14.1,NFR18,R04 | Bundle rejected; previous active preserved |
| Q13 | same-time event and future label injection | FR04.1,FR12.3,R03,R09 | No unavailable feature, label denied |
| Q14 | EN/ID, 2 themes, widths 320–1920 | FR15.4,NFR08,NFR09,NFR10,FR-P01 | No overflow, localized UI, keyboard/focus, visible mode |
| Q15 | partial failure event 3 of 5 | FR02.2,FR13.3,NFR15,NFR19 | 1–2 commit, 3 retry, 4–5 not attempted; cursor contiguous |
| Q16 | scenario holdout / ablation / drift | FR12.2,FR12.3,NFR11 | Independent split, fixed threshold; report limitation |
| Q17 | license and release evidence admission | FR12.4,FR14.1,NFR11,NFR12 | Artifact/report hash and publication permission; block uncertain |
| Q18 | graph cap, export formula, malicious rule | FR06.2,FR03.3,FR09.1,NFR07 | Bounded result; formula-safe; typed DSL reject |
| Q19 | review capacity K=0 and mandatory overflow | FR04.3,FR10.3,R05 | Pause mandatory, optimizer infeasible; no unsafe approve |
| Q20 | cleanup failure / paused provider | FR15.4,FR16.2,NFR22 | Expiry immediate; admission frozen at backlog; no SLA claim |
| Q21 | SHAP stale cache/scale mismatch | FR05.1,FR05.4,NFR18 | No cached stale explanation; unavailable honest |
| Q22 | KPI denominator/currency/maturity mismatch | FR01.1,FR11.2,R13 | Reconciled counts, N/A zero, no unit mixing |
| Q23 | policy tie and score decimals 29.7/59.9/89.9 | FR04.3,FR09.1,R05 | No gap, deterministic conflict→review |
| Q24 | reopen case and correct label | FR08.3,FR08.4,R09,R10 | New revision; prior historical label kept; eligibility as-of |
| Q25 | Crash after orders 11–12 committed before terminal response | FR02.2,FR04.2,NFR15,NFR17,R07 | Same key recovers durable prefix under new fence; no duplicate; terminal response reconstructed |
| Q26 | Terminal partial followed by old key with changed suffix | FR02.2,NFR15,R07 | 409 digest conflict; new key+current cursor valid; old identical request returns original |
| Q27 | K=0 mandatory review; active capacity available | FR04.3,FR10.3,NFR20,R05 | PAUSED_CAPACITY; no decision/cursor/label advance; authorized extension or stop |
| Q28 | Admission full / active full; closure and extension | FR02.1,FR04.3,NFR15,NFR20,R05 | Closure releases active only; extension authorized and bounded; no permanent deadlock or future label |
| Q29 | UNSCORED with known bundle, no snapshot; INVALID variant | FR04.4,NFR19,R06 | Null p/anomaly/risk; REVIEW+slot+alert; invalid/pause no decision; SCORED without snapshot rejected |
| Q30 | Sandbox A attempts B binding and direct activation | FR14.3,FR15.2,NFR07,NFR19,R04 | Composite FK/API deny; no cross-scope row or pointer change |
| Q31 | Browser direct SELECT private table / restricted field | FR03.1,FR15.2,NFR07,R15 | DB grant denied; authorized API projection only |
| Q32 | Pool connection reused between scopes after rollback | FR15.2,NFR07,NFR15,R15 | Context cleared; next transaction resolves own scope; no row leak |
| Q33 | New pointer candidate but old runtime artifact | FR14.3,FR04.2,NFR18,R11 | Activation held; previous pointer preserved; pinned mismatch pauses |
| Q34 | Concurrent SHAP/graph/export/strategy/replay near resource limit | FR05.4,FR06.2,FR10.2,FR16.2,NFR01,NFR16,R14 | Atomic per-resource reservation denies projected overshoot; actual overrun recorded, charge failed attempts; no paid upgrade |
| Q35 | Submitted draft edited or checker grant revoked | FR08.3,FR09.3,FR14.3,NFR07,R10 | Hash/revision or permission mismatch denied; one terminal approval |
| Q36 | Expired session with Realtime subscription still connected | FR02.3,FR15.4,NFR22,R15 | No further private notification; token revoked/reconnect denied or polling fallback |
All child tests in §06–13 and TN01–TN22 are planned, status NOT RUN. Test data: self-authored deterministic fixtures first; admitted dataset only after G3. Parent acceptance PASS only if all applicable child + cross-cutting tests pass; environment-specific N/A requires rationale, e.g. public local-only training report rather than local API. Performance: local 20 TPS/10min (12k expected offered events), record actual offered vs committed/failed, CPU/RAM and p95/p99; stretch 100 TPS only if hardware permits. Public benchmark bounded by actual caps (no load test against provider abuse limits), representative 5-event batches with cold/warm separated, report sample size and budget use. Security scanning only authorized own environment; critical findings block release. Test evidence names test ID, build SHA, fixture hash, environment, timestamp, expected/actual, output/log/screenshot and reviewer. Regression runs after any schema, bundle, policy, UI token or provider change. No test executed at blueprint stage.

## R03 QA subcases — 36 parent Q IDs retained; all NOT RUN
| Subcase / parent | Fixture and expected result | Linked requirements / gate |
| --- | --- | --- |
| Q07a / Q07 | Fresh verified anonymous JWT without profile/scope: only API-005 succeeds, fixed own D grant; operational API before commit denied | FR02.1,FR15.1/2,API-005,IS-06,NFR07,R12,R15 / G0b,G2 |
| Q07b / Q07 | Two parallel bootstrap requests; same key recovers original, changed digest conflicts, distinct key no second active session | FR02.1,API-005,IS-06,NFR15,R07,R12 / G0b,G2 |
| Q20a / Q20 | Fault after Auth signup/before DB commit: no scope/grant orphan, debit attempted compute, idempotent identity cleanup | FR15.4,FR16.2,IS-06/09,NFR22,R12,R14 / G0b,G9 |
| Q28a / Q28 | Operator with replay.control only attempts approve/apply; 403; local distinct R or scripted scoped checker required | FR02.1,FR04.3,API-008,IS-03/07,NFR07,R05,R10 / G5,G6 |
| Q28b / Q28 | Two apply attempts same approval, stale version, cumulative extension>20; one successful increment only, no clock advance | FR02.1,FR10.3,API-008,IS-03,NFR15,R05,R10 / G5 |
| Q30a / Q30 | SYSTEM checker A attempts B scope or login/grant/global operation; deny, no pointer mutation | FR15.2,FR14.3,IS-06/07/08,NFR07,R15 / G2,G9 |
| Q33a / Q33 | Content unchanged after approval; edit content or mismatch envelope/deployment/golden hash; reject activation, old pointer intact | FR14.3,API-079/080,IS-08,NFR18,R04,R11 / G4,G8 |
| Q34a / Q34 | R=100/C=140, expiry provisional 100 then 140, duplicate observation, C=70, failed attempt; record 140/40 overrun or 70/30 unused, no duplicate/refund, throttle | FR16.2,IS-09,NFR01/16,R14 / G0b,G9 |
| Q34b / Q34 | Concurrent cleanup, late settlement, replay and capacity commands; ordered locks, bounded retry, no lost debit/duplicate effect | FR02.2,FR16.2,IS-01/03/09,NFR15/17,R07,R14 / G5,G9 |
| Q35a / Q35 | Simulated checker attempts global BUNDLE approval; ordinary user supplies actor ID; reject. Changed target hash/revision or revoked human grant rejects | FR08.3,FR09.3,FR14.3,API-042/052/079,IS-07,NFR07/18,R10,R11 / G6,G8 |
Subcases are design fixtures, not executed tests; applicable parent Q passes only when all subcases pass. TN01/07/15/16/18/19/22 include relevant subcases; G0b representative bootstrap/accounting checks precede full implementation; later actual tests remain mandatory.

Verification coverage check: 64 parent requirements, 96 API-linked child operation tests, 22 NFR, 36 cross-cutting cases and one guided-tour requirement. All 96 API IDs unique; every parent mapped to at least one child. Test inventory is design-level, with detailed executable cases generated during development.

---

# 39 / Delivery roadmap & milestones
| Phase | Deliverable | Exit gate |
|---|---|---|
| 0 | Blueprint baseline, ADR, free provider PoC | G0a design + G0b feasibility, no-cost confirmed |
| 1 | 3 HTML prototypes, design system review | G1 selection & UX rubric |
| 2 | Repo, auth, migrations, fixtures, CI | G2 clean setup, RBAC foundation |
| 3 | Data adapters, feature manifest, baseline training | G3 dataset license/profile + leakage tests |
| 4 | Champion candidate, calibration, cost baseline | G4 holdout and serving parity |
| 5 | Scoring, replay, command center, transactions | G5 P0 end-to-end + quota |
| 6 | Alerts, cases, rules, SHAP, audit | G6 maker-checker and explainability |
| 7 | Graph, advanced analytics, simulator, ML lab | G7 P1 business value evidence |
| 8 | MLOps, local Kafka/recovery, observability | G8 model governance/reliability |
| 9 | QA, security, responsive/bilingual polish | G9 release tests and defect closure |
| 10 | Public free deployment, offline snapshot, case study | G10 release evidence |

Milestone 1 Core Fraud Intelligence = phases 0–6; Milestone 2 Expert Financial Risk Operations = phases 7–8; Milestone 3 Production-Oriented Portfolio Release = phases 9–10. P0 requirements may be integrated across phases; P1 required before final release. Revised planning range 406–675 engineering hours including design/PoC/QA; recalibrate after G0/G1. This is a workload estimate, not a delivery promise. Scope changes require CR. P2 extensions (GNN, LSTM, LLM investigation assistant, distributed stream processing) outside v1.0. Development has not begun.

## Gate dependencies and release control
G0a specification review closes design blockers; G0b free PoC uses self-authored representative fixture. G1 after G0a and G0b; G2 after selected design and proof of architecture. G3 license admission before dataset use; G4 sealed holdout and actual champion serving recheck before G5. G2 schema/security/event contracts; G4 immutable bundle and serving parity; G5 atomic scoring, pinning, quota, outbox, minimum recovery and capacity before G6 case/policy; G7 advanced reports use versioned committed data; G8 advanced local Kafka, shadow, verified activation/rollback and fault tests; G9 all P0/P1, security and UI; G10 only after zero-cost proof + public actual inference + independent static. Each gate owner records entry, exit evidence, decision PASS/HOLD, residual risk, failed tests and rollback; G0a PASS at R03 specification level; G0b–G10 pending. P0 audit fixes specified now; PoC/test gates remain open. No application development authorized by this document alone; explicit authorization for G0b required.

R02 dependency acceptance: G2 restricted DB role + composite FKs + event contract; G3 warm-up/label clock; G4 serving bundle compatibility and legal model evidence; G5 minimum viable reliability (IS-01–05,09, Q25–Q29) required before any public live demo; G6 maker-checker and label revision; G7 analytics and strategy; G8 advanced local broker recovery/activation rollback/observability, not first version pinning; G9 complete 36 QA, design/accessibility/security; G10 actual free inference and independent showcase. G0a/G0b separate decisions; no implementation authorization here.

---

# 40 / Risk register & mitigation ownership
| Risk | L/I | Control / owner |
|---|---|---|
| RK01 Data leakage / label delay | H/H | As-of split, prohibited fields, maturity; ML engineer |
| RK02 Synthetic domain bias | H/H | Separate benchmarks, disclosure, no production claim; ML engineer |
| RK03 Dataset license/redistribution | M/H | Terms review, checksums, no restricted raw public; owner |
| RK04 Class imbalance/false alarms | H/H | AP, capacity K, cost simulation; risk manager |
| RK05 Cloud function package/latency | H/H | G0 proof, lightweight artifact, free fallback; engineer |
| RK06 Free quota/change/pausing | H/H | Caps, no upgrades, snapshot; owner/admin |
| RK07 Data bloat/realtime fanout | M/H | Retention, aggregation, monitor, stop at threshold; data engineer |
| RK08 Duplicate/lost events | M/H | Outbox, inbox, transaction locks, recovery tests; engineer |
| RK09 Model drift or incompatible artifact | M/H | Version gates, monitoring, rollback; ML engineer |
| RK10 Cross-tenant/security abuse | M/H | RLS, least privilege, scoped API, rate limit; admin |
| RK11 Overengineering/scope creep | H/M | Milestones, optional profiles, change control; owner |
| RK12 UI generic/inaccessible | M/H | Prototype rubric, custom system, manual/axe; UX/QA |
| RK13 AI-generated code quality | M/H | Human review, tests, dependency audit; owner |
| RK14 Hardware limitation | M/M | Sample/Parquet, CPU models, profile-based local runs; engineer |
| RK15 Misleading portfolio claims | M/H | Actual evidence, source labels, no compliance claims; owner |
| RK16 Approval bypass/label poisoning | M/H | Distinct checker, verified label policy; risk manager |

L/I = likelihood / impact, qualitative H high, M medium. All risks open at design stage. Review each phase; record mitigation proof, residual rating and accountable owner. Non-negotiable zero-cost and data/security constraints cannot be waived merely to meet schedule.

| Risk | L/I | Trigger / preventive control / contingency | Owner / evidence |
| --- | --- | --- | --- |
| RK17 Vercel suspension | M/H | 503 or account restriction; independent Pages; switch portfolio link to static | Owner / TN20 |
| RK18 CPU exhaustion | H/H | Umax≥60%; resource reservation/cap; stop replay | Engineer / TN16 |
| RK19 Anonymous abuse | M/H | Signup spikes; CAPTCHA/rate limits; freeze admission and purge | Admin / TN22 |
| RK20 Feature race | M/H | Version mismatch; ordered locking/fence; retry or quarantine | Engineer / TN15 |
| RK21 Bundle mismatch | M/H | Hash/manifest mismatch; activation gate; rollback | ML engineer / TN18 |
| RK22 Synthetic shortcut | H/H | High scenario dependence; holdout/ablation; disclose/no production claim | ML engineer / ML-G7 |
| RK23 Feedback contamination | M/H | Unverified label offered; separated domains; quarantine label | Risk manager / Q24 |
| RK24 Cache leakage | M/H | Cross-session response; no-store/RLS; disable endpoint/revoke tokens | Admin / Q07 |
| RK25 Partial batch recovery | M/H | Cursor gap; atomic per-event/fence; retry suffix | Engineer / TN17 |
| RK26 Generic UI deviation | M/H | Rubric <90/100 or screenshot drift; G1/G9 gate; revise implementation | UX/QA / TN09 |
Residual risk for all RK01–RK26: UNASSESSED until mitigation evidence exists. Risk owner reviews each gate; record trigger, likelihood/impact before and after, control, evidence ID, residual rating and acceptance decision. RK01–16 controls retained above; risk-specific evidence from linked test family at G9. Security, data validity and Rp0 cannot be waived. Incident requires reopening risk and corrective action.

## R02 risk closure and evidence (26 existing IDs)
| Residual risk | Existing risk / owner | Evidence required |
| --- | --- | --- |
| Interrupted batch, capacity pause | RK04,RK20,RK25 / risk manager + engineer | Q25–Q29; no lost prefix, deterministic recovery |
| Scoped bundle/activation mismatch | RK21 / ML engineer | Q30,Q33; actual verified deployment |
| Direct DB/pooler/subscription leak | RK10,RK19,RK24 / security owner | Q31,Q32,Q36; negative tests |
| Operation quota abuse | RK06,RK17,RK18 / owner | Q34 and G0b actual provider usage |
| Approval revision contamination | RK16,RK23 / risk manager | Q35,Q24 |
| Prototype deviation | RK26 / product owner | G1 rubric and G9 visual evidence |
Each risk record: trigger, inherent L/I, mitigation ID, test/report hash, owner, residual L/I after observed evidence, accepted_by/date or HOLD, next review gate. Until tests run, residual rating UNASSESSED and status OPEN. Close only with reproducible passing evidence, reviewer and affected requirement links; no closure by documentation presence alone. P0 cost/security/data integrity cannot be waived. New critical risk reopens gate and requires ADR/CR. No new risk IDs needed; map residuals to existing register.

R03 residual risk links (no new IDs): RK10/RK19/RK24 bootstrap and typed principal → Q07a/b,Q20a,Q30a; RK06/RK17/RK18 accounting → Q34a/b + G0b; RK16/RK21/RK23 approval/hash → Q28a/b,Q33a,Q35a; RK20/RK25 lock/recovery → Q34b; owners unchanged. Design remediation verified in §43; runtime risk remains OPEN/UNASSESSED until measured evidence. G0a PASS is not waiver of Rp0/security/data integrity. Owner approved correction scope; no residual runtime acceptance implied.

---

# 41 / Requirements traceability matrix
| Business | Module / functional range | Test IDs | Release gate |
|---|---|---|---|
| BR01, BR06 | M01 FR01.1–01.4 | T01.1–01.4 | G5/G10 |
| BR01, BR05, BR06 | M02 FR02.1–02.4 | T02.1–02.4 | G5/G10 |
| BR01, BR03, BR05 | M03 FR03.1–03.4 | T03.1–03.4 | G5 |
| BR01, BR02, BR04 | M04 FR04.1–04.4 | T04.1–04.4 | G4/G5 |
| BR03, BR04 | M05 FR05.1–05.4 | T05.1–05.4 | G6 |
| BR03 | M06 FR06.1–06.4 | T06.1–06.4 | G7 |
| BR02, BR03 | M07 FR07.1–07.4 | T07.1–07.4 | G6 |
| BR03, BR04, BR05 | M08 FR08.1–08.4 | T08.1–08.4 | G6 |
| BR02, BR03, BR05 | M09 FR09.1–09.4 | T09.1–09.4 | G6 |
| BR02 | M10 FR10.1–10.4 | T10.1–10.4 | G7 |
| BR02, BR03 | M11 FR11.1–11.4 | T11.1–11.4 | G7 |
| BR04 | M12 FR12.1–12.4 | T12.1–12.4 | G4/G7 |
| BR04, BR05 | M13 FR13.1–13.4 | T13.1–13.4 | G3/G8 |
| BR04, BR05 | M14 FR14.1–14.4 | T14.1–14.4 | G8 |
| BR05, BR07 | M15 FR15.1–15.4 | T15.1–15.4 | G2/G9 |
| BR04, BR05, BR06 | M16 FR16.1–16.4 | T16.1–16.4 | G8/G10 |
| BR06 | NFR01,04,13,14 / R12,R14 | TN01,04,13,14 | G0/G10 |
| BR01, BR05 | NFR02,03,05,06,07 | TN02,03,05,06,07 | G8/G9 |
| BR07 | NFR08,09,10 | TN08,09,10 | G1/G9 |
| BR04 | NFR11,12 | TN11,12 | G4/G10 |

Traceability convention: FRxx.y maps one-to-one to Txx.y defined in module pages; NFRxx maps TNxx. R01–R16 enforced through relevant FR and cross-cutting tests; mapping follows. Every test status remains NOT RUN, evidence pending. Requirement changes update linked tests and gates.

## Granular traceability — parent requirements, operation contracts and tests
FR parent IDs remain stable. Each child FR suffix is API numeric ID, maps one-to-one to operation test Txx.y-NNN defined in §06–13. This table links each parent individually to rule/data, API children, tests and gate. BR mappings use module outcomes. Q cases in §38 and TN tests apply in addition. All NOT RUN.
| FR / BR | Rules / data entities | API children / test IDs | Gate |
| --- | --- | --- | --- |
| FR01.1 / BR01,BR06 | R13 / kpi_snapshots,transactions | API-001; T01.1 + each corresponding suffix | G5/G10 |
| FR01.2 / BR01,BR06 | R09,R13 / decisions,feedback_labels | API-002; T01.2 + each corresponding suffix | G5/G10 |
| FR01.3 / BR01,BR06 | R13,R14 / kpi_snapshots,alerts | API-003; T01.3 + each corresponding suffix | G5/G10 |
| FR01.4 / BR01,BR06 | R02,R13 / kpi_snapshots | API-004; T01.4 + each corresponding suffix | G5/G10 |
| FR02.1 / BR01,BR05,BR06 | R12,R14 / demo_sessions,replay_runs,quota_counters | API-005, API-006, API-007, API-008, API-009; T02.1 + each corresponding suffix | G5/G10 |
| FR02.2 / BR01,BR05,BR06 | R03,R07,R12 / replay_leases,idempotency_requests,transactions | API-010; T02.2 + each corresponding suffix | G5/G10 |
| FR02.3 / BR01,BR05,BR06 | R07,R15 / events_outbox,replay_runs | API-011; T02.3 + each corresponding suffix | G5/G10 |
| FR02.4 / BR01,BR05,BR06 | R04,R06,R13 / decisions,usage_metrics | API-012; T02.4 + each corresponding suffix | G5/G10 |
| FR03.1 / BR01,BR03,BR05 | R15 / transactions,saved_views | API-013, API-017, API-018, API-019; T03.1 + each corresponding suffix | G5 |
| FR03.2 / BR01,BR03,BR05 | R04 / transactions,decisions,cases | API-014; T03.2 + each corresponding suffix | G5 |
| FR03.3 / BR01,BR03,BR05 | R15,R16 / audit_logs,transactions | API-015; T03.3 + each corresponding suffix | G5 |
| FR03.4 / BR01,BR03,BR05 | R02,R09,R13 / dataset_versions,feedback_labels | API-016; T03.4 + each corresponding suffix | G5 |
| FR04.1 / BR01,BR02,BR04 | R02,R03 / feature_manifests,feature_state | API-020; T04.1 + each corresponding suffix | G4/G5 |
| FR04.2 / BR01,BR02,BR04 | R04,R07 / release_bundles,decisions | API-021; T04.2 + each corresponding suffix | G4/G5 |
| FR04.3 / BR01,BR02,BR04 | R05 / rule_executions,review_slots | API-022; T04.3 + each corresponding suffix | G4/G5 |
| FR04.4 / BR01,BR02,BR04 | R06 / decisions,system_events | API-023; T04.4 + each corresponding suffix | G4/G5 |
| FR05.1 / BR03,BR04 | R04 / explanations,feature_snapshots | API-024; T05.1 + each corresponding suffix | G6 |
| FR05.2 / BR03,BR04 | R04,R13 / explanations,rule_executions | API-025; T05.2 + each corresponding suffix | G6 |
| FR05.3 / BR03,BR04 | R13 / experiment_runs | API-026; T05.3 + each corresponding suffix | G6 |
| FR05.4 / BR03,BR04 | R04,R14 / explanations,release_bundles | API-027; T05.4 + each corresponding suffix | G6 |
| FR06.1 / BR03 | R02,R03 / entity_links,transactions | API-028; T06.1 + each corresponding suffix | G7 |
| FR06.2 / BR03 | R12,R15 / entities,entity_links | API-029; T06.2 + each corresponding suffix | G7 |
| FR06.3 / BR03 | R13 / entity_links | API-030; T06.3 + each corresponding suffix | G7 |
| FR06.4 / BR03 | R10,R15 / case_evidence,cases | API-031; T06.4 + each corresponding suffix | G7 |
| FR07.1 / BR02,BR03 | R07,R08 / alerts,decisions | API-032; T07.1 + each corresponding suffix | G6 |
| FR07.2 / BR02,BR03 | R08,R15 / alert_events,alerts | API-033, API-034; T07.2 + each corresponding suffix | G6 |
| FR07.3 / BR02,BR03 | R05,R13 / alerts,review_capacity | API-035; T07.3 + each corresponding suffix | G6 |
| FR07.4 / BR02,BR03 | R08 / cases,alerts | API-036; T07.4 + each corresponding suffix | G6 |
| FR08.1 / BR03,BR04,BR05 | R08,R15 / cases,case_evidence | API-037, API-038, API-039, API-040; T08.1 + each corresponding suffix | G6 |
| FR08.2 / BR03,BR04,BR05 | R09,R10 / case_revisions,analyst_dispositions | API-041; T08.2 + each corresponding suffix | G6 |
| FR08.3 / BR03,BR04,BR05 | R10,R11 / approvals,case_revisions | API-042, API-043; T08.3 + each corresponding suffix | G6 |
| FR08.4 / BR03,BR04,BR05 | R09 / feedback_labels,source_truth | API-044, API-045; T08.4 + each corresponding suffix | G6 |
| FR09.1 / BR02,BR03,BR05 | R05 / policy_versions,risk_rules | API-046, API-047, API-048, API-049; T09.1 + each corresponding suffix | G6 |
| FR09.2 / BR02,BR03,BR05 | R02,R05 / scenario_runs,policy_versions | API-050; T09.2 + each corresponding suffix | G6 |
| FR09.3 / BR02,BR03,BR05 | R10,R11 / approvals,active_pointers | API-051, API-052, API-053; T09.3 + each corresponding suffix | G6 |
| FR09.4 / BR02,BR03,BR05 | R04,R11 / policy_activations,release_bundles | API-054; T09.4 + each corresponding suffix | G6 |
| FR10.1 / BR02 | R02,R05 / scenario_runs,review_capacity | API-055; T10.1 + each corresponding suffix | G7 |
| FR10.2 / BR02 | R02,R13 / scenario_runs | API-056; T10.2 + each corresponding suffix | G7 |
| FR10.3 / BR02 | R05 / review_capacity,scenario_runs | API-057; T10.3 + each corresponding suffix | G7 |
| FR10.4 / BR02 | R13,R16 / scenario_runs | API-058, API-059, API-060; T10.4 + each corresponding suffix | G7 |
| FR11.1 / BR02,BR03 | R02,R13 / transactions,kpi_snapshots | API-061; T11.1 + each corresponding suffix | G7 |
| FR11.2 / BR02,BR03 | R09,R13 / feedback_labels,kpi_snapshots | API-062; T11.2 + each corresponding suffix | G7 |
| FR11.3 / BR02,BR03 | R13 / kpi_snapshots,transactions | API-063; T11.3 + each corresponding suffix | G7 |
| FR11.4 / BR02,BR03 | R13,R16 / kpi_snapshots | API-064; T11.4 + each corresponding suffix | G7 |
| FR12.1 / BR04 | R02,R03 / experiment_runs,dataset_versions | API-065; T12.1 + each corresponding suffix | G4/G7 |
| FR12.2 / BR04 | R03,R09 / experiment_runs | API-066; T12.2 + each corresponding suffix | G4/G7 |
| FR12.3 / BR04 | R03,R09 / calibrations,experiment_runs | API-067; T12.3 + each corresponding suffix | G4/G7 |
| FR12.4 / BR04 | R13 / experiment_runs,model_versions | API-068; T12.4 + each corresponding suffix | G4/G7 |
| FR13.1 / BR04,BR05 | R02,R03 / quality_reports | API-069; T13.1 + each corresponding suffix | G3/G8 |
| FR13.2 / BR04,BR05 | R02,R04 / pipeline_runs,feature_manifests | API-070; T13.2 + each corresponding suffix | G3/G8 |
| FR13.3 / BR04,BR05 | R07 / events_outbox,events_inbox,dead_letters | API-071, API-072; T13.3 + each corresponding suffix | G3/G8 |
| FR13.4 / BR04,BR05 | R03,R13 / quality_reports,feature_state | API-073; T13.4 + each corresponding suffix | G3/G8 |
| FR14.1 / BR04,BR05 | R04 / release_bundles,model_versions,calibrations | API-074, API-075; T14.1 + each corresponding suffix | G8 |
| FR14.2 / BR04,BR05 | R04,R13 / experiment_runs,release_bundles | API-076, API-077; T14.2 + each corresponding suffix | G8 |
| FR14.3 / BR04,BR05 | R10,R11 / approvals,model_activations,active_pointers | API-078, API-079, API-080, API-081; T14.3 + each corresponding suffix | G8 |
| FR14.4 / BR04,BR05 | R09,R13 / drift_reports,feedback_labels | API-082; T14.4 + each corresponding suffix | G8 |
| FR15.1 / BR05,BR07 | R15 / profiles,scopes | API-083; T15.1 + each corresponding suffix | G2/G9 |
| FR15.2 / BR05,BR07 | R12,R15 / role_grants,permissions,scopes | API-084; T15.2 + each corresponding suffix | G2/G9 |
| FR15.3 / BR05,BR07 | R10,R15 / role_grants,audit_logs | API-085, API-086, API-087; T15.3 + each corresponding suffix | G2/G9 |
| FR15.4 / BR05,BR07 | R12,R15 / profiles,demo_sessions | API-088, API-089; T15.4 + each corresponding suffix | G2/G9 |
| FR16.1 / BR04,BR05,BR06 | R04,R13,R15 / audit_logs | API-090; T16.1 + each corresponding suffix | G8/G10 |
| FR16.2 / BR04,BR05,BR06 | R12,R14 / quota_counters,quota_reservations,usage_metrics | API-091, API-092; T16.2 + each corresponding suffix | G8/G10 |
| FR16.3 / BR04,BR05,BR06 | R06,R13,R15 / system_events,audit_logs | API-093, API-094; T16.3 + each corresponding suffix | G8/G10 |
| FR16.4 / BR04,BR05,BR06 | R07,R13 / events_inbox,events_outbox,usage_metrics | API-095, API-096; T16.4 + each corresponding suffix | G8/G10 |
FR-P01 → BR07, BR06; R13/R14, profile/session/read-only report; T-P01 + Q14, Q11; G1/G9/G10. Cross-cutting QA cases Q01–Q24 link to exact FR/NFR/rules in §38; API operation tests provide positive/negative assertions. Internal non-API behavior verified by Q/TN cases, not forced into public API.
| NFR | Business / test | Gate / evidence |
| --- | --- | --- |
| NFR01 | BR06 / TN01 | G0/G10; verification §31 |
| NFR02 | BR05 / TN02 | G8/G9; verification §31 |
| NFR03 | BR05 / TN03 | G8/G9; verification §31 |
| NFR04 | BR06 / TN04 | G0/G10; verification §31 |
| NFR05 | BR05 / TN05 | G8/G9; verification §31 |
| NFR06 | BR05 / TN06 | G8/G9; verification §31 |
| NFR07 | BR05 / TN07 | G8/G9; verification §31 |
| NFR08 | BR07 / TN08 | G1/G9; verification §31 |
| NFR09 | BR07 / TN09 | G1/G9; verification §31 |
| NFR10 | BR07 / TN10 | G1/G9; verification §31 |
| NFR11 | BR04 / TN11 | G4/G8/G9; verification §31 |
| NFR12 | BR04 / TN12 | G8/G9; verification §31 |
| NFR13 | BR06 / TN13 | G8/G9; verification §31 |
| NFR14 | BR06 / TN14 | G0/G10; verification §31 |
| NFR15 | BR05 / TN15 | G8/G9; verification §31 |
| NFR16 | BR06 / TN16 | G0/G10; verification §31 |
| NFR17 | BR05 / TN17 | G8/G9; verification §31 |
| NFR18 | BR04 / TN18 | G4/G8/G9; verification §31 |
| NFR19 | BR05 / TN19 | G8/G9; verification §31 |
| NFR20 | BR06 / TN20 | G0/G10; verification §31 |
| NFR21 | BR04 / TN21 | G4/G8/G9; verification §31 |
| NFR22 | BR06 / TN22 | G8/G9; verification §31 |

## R02 semantic RTM supplements
| Parent FR / rule | Operation & data | Verification / gate |
| --- | --- | --- |
| FR02.2,FR04.2 / R07 | IS-01; idempotency_requests, replay_runs, decisions, leases | Q25,Q26,TN15,TN17 / G5 |
| FR02.1,FR04.3,FR10.3 / R05 | IS-03; review_capacity,review_slots,replay_runs | Q27,Q28,TN20 / G5 |
| FR04.4 / R06 | IS-04; decisions,feature_snapshots,alerts | Q29,TN19 / G5 |
| FR14.3,FR15.2 / R04,R11 | IS-06,IS-08; release_bundles,active_pointers | Q30,Q33,TN18,TN19 / G4/G8 |
| FR03.1,FR15.2 / R15 | IS-06; role_grants,scopes,private operational tables | Q31,Q32,TN07 / G2/G9 |
| FR05.4,FR06.2,FR10.2,FR16.2 / R14 | IS-09,IS-11; quota_counters,quota_reservations | Q34,TN01,TN16 / G0b/G9 |
| FR08.3,FR09.3,FR14.3 / R10 | IS-07; approvals,case_revisions,policy_versions | Q35,TN07 / G6/G8 |
| FR02.3,FR15.4 / R12,R15 | IS-10; demo_sessions,role_grants | Q36,TN22 / G5/G9 |
| FR04.1,FR13.2 / R03,R09 | IS-02; feature_state,feedback_labels | Q13 + warm-up boundary fixture / G3/G4 |
| FR13.3 / R07 | IS-05; inbox/outbox/dead_letters | Q03,Q15 external origin fixture / G5/G8 |
| FR01.1,FR11.2,FR14.4 / R13 | IS-13; kpi_snapshots,drift_reports | Q22,Q16 / G7/G8 |
| FR-P01,NFR08–10 | Screen/token state rubric + task flow | Q14,G1/G9 |
Parent requirement is not passed by GET endpoint alone. Each linked child/API test must validate actual behavior, permissions, state transitions, positive/negative boundary; internal contracts test actual scoring, recovery, activation, quota and projection. Record test ID, expected/actual, version/fixture, environment, evidence hash and verdict. Structural coverage remains 64/64 parent FR and 96/96 API IDs; semantic evidence pending.

## R03 focused semantic RTM (existing parent/child IDs)
| Finding / parent | Canonical contract/data | Evidence / gate |
| --- | --- | --- |
| AUD3-001 / FR02.1,FR15.1/2 | API-005,IS-06; profiles,scopes,role_grants,demo_sessions,idempotency_requests | Q07a/b,Q20a,TN07/TN15/TN22 / G0b,G2 |
| AUD3-002 / FR16.2 | IS-09; quota_counters,quota_reservations,usage_metrics | Q34a,TN01/TN16 / G0b,G9 |
| AUD3-003 / FR14.3 | API-079/080,IS-08; release_bundles,approvals,model_activations | Q33a,TN18 / G4,G8 |
| AUD3-004 / FR08.3,FR09.3,FR15.2 | API-042/052,IS-06/07; profiles,approvals,case_revisions | Q30a,Q35a,TN07 / G2,G6 |
| AUD3-005 / FR02.1,FR04.3,FR10.3 | API-008,IS-03/07; review_capacity,approvals,idempotency_requests | Q28a/b,TN15 / G5,G6 |
| AUD3-006 / FR02.2,FR16.2 | IS-01/03/09; quota/lease/capacity/feature rows | Q34b,TN15/TN17 / G5,G9 |
| AUD3-007 / existing FR,NFR | Q subcase table §38; parent acceptance includes subcases | Q07a–Q35a as listed / G0b–G9 |
| AUD3-008 / FR04.4,FR02.1 | §21/22 optional snapshot and run ownership | Q29,Q30,TN19 / G2,G5 |
| AUD3-009 / FR08.3,FR09.3,FR12.1,FR13.1,FR14.3 | API-042/052/079/080,IS-12; hashes, revisions, CANCELLED enum | contract fixtures + Q33a,Q35a / G2–G8 |
| AUD3-010 / governance | §37,40,43 closure register | G0a document PASS; all runtime NOT RUN |
R03 rule links: R05→Q28a/b; R07→Q07b,Q34b; R10→Q28a/b,Q35a; R11→Q33a; R12→Q07a/b,Q20a; R14→Q34a/b; R15→Q07a,Q30a,Q35a. Other R01/R02 mappings retained.

---

# 42 / Business-rule traceability & release readiness
| Rule | Linked requirements | Verification |
|---|---|---|
| R01 | FR02.1, FR04.3, FR10.2 | T02.1, T04.3, T10.2 |
| R02–R03 | FR04.1, FR12.2–12.3, FR13.2 | T04.1, T12.2–12.3, T13.2 |
| R04 | FR03.2, FR04.2, FR16.1 | T03.2, T04.2, T16.1 |
| R05–R06 | FR04.3–04.4, FR10.3 | T04.3–04.4, T10.3 |
| R07–R08 | FR02.2, FR07.1, FR07.4, FR13.3 | T02.2, T07.1, T07.4, T13.3 |
| R09 | FR08.4, FR12.3 | T08.4, T12.3 |
| R10–R11 | FR08.3, FR09.3–09.4, FR14.3 | T08.3, T09.3–09.4, T14.3 |
| R12–R14 | FR02.1, FR01.3, FR16.2, NFR01/12/13/14 | T02.1, T01.3, T16.2, TN01/12/13/14 |
| R15–R16 | FR03.3, FR15.2, FR16.3, NFR07 | T03.3, T15.2, T16.3, TN07 |

## Definition of Done (all pending)
G0 no-cost PoC; G1 selected prototype; legal dataset and artifact terms checked; all 16 modules meet applicable environment-specific acceptance; 64 parent FR tests plus child scenarios, 22 NFR tests and cross-cutting QA passed; measured model/operating cost reports; local recovery and rollback demonstrated; public actual inference and isolated sandbox; zero billable dependencies, snapshot fallback; professional bilingual light/dark responsive UI; no critical defects or security findings; README, model/dataset cards, architecture, OpenAPI, QA report, deployment/runbook, known limitations, demo video and case study. Release checklist owner signs evidence, not merely ticks boxes. Public offline snapshot alone does not qualify as successful full release.

## Rule-level verification — individual mapping
| Rule | Parent FR / cross-cutting | Evidence / gate |
| --- | --- | --- |
| R01 | FR02.1,FR04.3,FR10.2 | Linked parent/child test; simulated-only review |
| R02 | FR01.4, FR03.4, FR04.1, FR06.1, FR09.2, FR10.1, FR10.2, FR11.1, FR12.1, FR13.1, FR13.2 | Linked parent/child test; simulated-only review |
| R03 | FR02.2, FR04.1, FR06.1, FR12.1, FR12.2, FR12.3, FR13.1, FR13.4 | Q13 |
| R04 | FR02.4, FR03.2, FR04.2, FR05.1, FR05.2, FR05.4, FR09.4, FR13.2, FR14.1, FR14.2, FR16.1 | Q12 |
| R05 | FR04.3, FR07.3, FR09.1, FR09.2, FR10.1, FR10.3 | Q19, Q23 |
| R06 | FR02.4, FR04.4, FR16.3 | Linked parent/child test; simulated-only review |
| R07 | FR02.2, FR02.3, FR04.2, FR07.1, FR13.3, FR16.4 | Q01, Q02, Q03, Q04 |
| R08 | FR07.1, FR07.2, FR07.4, FR08.1 | Linked parent/child test; simulated-only review |
| R09 | FR01.2, FR03.4, FR08.2, FR08.4, FR11.2, FR12.2, FR12.3, FR14.4 | Q13, Q24 |
| R10 | FR06.4, FR08.2, FR08.3, FR09.3, FR14.3, FR15.3 | Q06, Q24 |
| R11 | FR08.3, FR09.3, FR09.4, FR14.3 | Q05 |
| R12 | FR02.1, FR02.2, FR06.2, FR15.2, FR15.4, FR16.2 | Q08 |
| R13 | FR01.1, FR01.2, FR01.3, FR01.4, FR02.4, FR03.4, FR05.2, FR05.3, FR06.3, FR07.3, FR10.2, FR10.4, FR11.1, FR11.2, FR11.3, FR11.4, FR12.4, FR13.4, FR14.2, FR14.4, FR16.1, FR16.3, FR16.4 | Q22 |
| R14 | FR01.3, FR02.1, FR05.4, FR16.2 | Q10 |
| R15 | FR02.3, FR03.1, FR03.3, FR06.2, FR06.4, FR07.2, FR08.1, FR15.1, FR15.2, FR15.3, FR15.4, FR16.1, FR16.3 | Q07 |
| R16 | FR03.3, FR10.4, FR11.4 | Linked parent/child test; simulated-only review |

R02 rule evidence supplements: R03 Q13 (clock/warm-up); R04 Q29,Q30,Q33; R05 Q27,Q28; R06 Q29; R07 Q25,Q26; R10 Q35; R11 Q33; R12 Q28,Q36; R14 Q34; R15 Q30–Q32,Q36. All 16 rule IDs preserved. Definition of Done requires Q01–Q36 (all applicable) and 22 NFR, no critical findings, actual verified public inference and independent fallback; 30 original, 20 Audit II and 10 Audit III findings reviewed at specification level; runtime evidence required, including R03 subcases; no runtime claims.

---

# 43 / Reference register & open decisions
References accessed 02 Dec 2026; provider quotas and terms must be rechecked at G0. Source counts refer to published data, not independent profiling. Links are documentation/research inputs, not evidence of implemented functionality.
| Ref | Source |
|---|---|
| S01 | Handbook simulation: https://fraud-detection-handbook.github.io/fraud-detection-handbook/Chapter_3_GettingStarted/SimulatedDataset.html |
| S02 | Handbook baseline/label delay: https://fraud-detection-handbook.github.io/fraud-detection-handbook/Chapter_3_GettingStarted/BaselineModeling.html |
| S03 | PaySim metadata: https://www.kaggle.com/datasets/ealaxi/paysim1 |
| S04 | IEEE-CIS data & terms: https://www.kaggle.com/c/ieee-fraud-detection/rules |
| S05 | Vercel Hobby/limits: https://vercel.com/docs/plans/hobby ; https://vercel.com/docs/functions/limitations |
| S06 | Python runtime: https://vercel.com/docs/functions/runtimes/python |
| S07 | Supabase pricing/pausing: https://supabase.com/pricing ; https://supabase.com/docs/guides/platform/free-project-pausing ; https://supabase.com/docs/guides/realtime/pricing |
| S08 | GitHub Actions billing: https://docs.github.com/en/billing/concepts/product-billing/github-actions |
| S09 | MLflow registry: https://mlflow.org/docs/latest/ml/model-registry/ |
| S10 | WCAG 2.2: https://www.w3.org/TR/WCAG22/ |
| S11 | Render Free: https://render.com/docs/free |

Open design decisions: select final UI prototype at G1; pin versions and verify runtime constraints at G0; validate dataset counts/license and exact split dates at G3; select champion, calibration and threshold/cost parameters at G4; verify cloud SHAP strategy and model bundle; validate caps, latency, retention and security at G9/G10. No source code, training, deployment, external resource creation or paid service activation is part of this deliverable.

## Additional reference register (R01)
| Ref | Official reference / purpose |
| --- | --- |
| S12 | https://vercel.com/docs/plans/hobby ; https://vercel.com/docs/functions/usage-and-pricing — CPU, memory, invocation allowances |
| S13 | https://supabase.com/pricing ; https://supabase.com/docs/guides/realtime/limits ; https://supabase.com/docs/guides/platform/manage-your-usage/egress — resource limits |
| S14 | https://supabase.com/docs/guides/auth/auth-anonymous ; https://supabase.com/docs/guides/auth/auth-captcha — anonymous auth controls |
| S15 | https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits — independent static hosting |
| S16 | https://vercel.com/docs/functions/runtimes/python ; https://vercel.com/docs/functions/limitations — runtime limits; provider docs may differ by configuration |
Provider references rechecked during R01 preparation; actual account entitlements, deployment package compatibility and all operational metrics must be verified at G0. No claim of actual deployment or test success.

## Audit remediation register — 30/30 tracked
| Finding / severity | Package / section | Specification change | Verification still pending |
| --- | --- | --- | --- |
| AUD-001 / P0 | RP-01 / §36 | Multiresource quotas and reduced public caps | TN16,Q10,G0 |
| AUD-002 / P0 | RP-01 / §17,37 | Independent GitHub Pages fallback | TN14,Q11,G10 |
| AUD-003 / P0 | RP-02 / §18,22,24 | Atomic event, fencing, lease, quota/cursor | Q01–Q04,Q15,TN15 |
| AUD-004 / P0 | RP-03 / §20,25 | Clock and point-in-time state | Q13,T04.1 |
| AUD-005 / P0 | RP-03 / §19,25,26 | Synthetic scenario bias tests | Q16,ML-G7 |
| AUD-006 / P0 | RP-07 / §29–30 | Anon identity, RLS, cleanup and cache isolation | Q07,Q08,Q20,TN22 |
| AUD-007 / P0 | RP-06 / §28,22 | Immutable release bundle and activation | Q05,Q12,TN18 |
| AUD-008 / P0 | RP-05 / §21–24 | Domain ERD, typed schema and endpoint catalog | TN19,API tests |
| AUD-009 / P1 | RP-03 / §20,25 | Separated truth, disposition, verified labels | Q13,Q24 |
| AUD-010 / P1 | RP-03 / §25–26 | Five-stage temporal and independent policy tuning | Q16,ML-G1–8 |
| AUD-011 / P1 | RP-04 / §27 | Capacity optimization, online vs hindsight | Q19,T10.3 |
| AUD-012 / P1 | RP-04 / §14 | Rule priority, conflict and decimal bands | Q23,T09.1 |
| AUD-013 / P1 | RP-02 / §16,18,20 | Event catalog, partition and replay | Q03,Q15,T13.3 |
| AUD-014 / P1 | RP-06 / §28,37 | Exact SHAP modes and representative PoC | Q21,G0/G4 |
| AUD-015 / P1 | RP-02 / §15,18 | State transition and reopen guards | Q06,Q24,T08.3 |
| AUD-016 / P1 | RP-04 / §27 | KPI semantic contracts | Q22,T01.1 |
| AUD-017 / P1 | RP-07 / §23,29 | Operation permission and field scopes | Q06,Q07,T15.2 |
| AUD-018 / P1 | RP-01 / §22,36 | Bounded retention, purge and maintenance | Q20,TN22 |
| AUD-019 / P1 | RP-05 / §06–13,23 | Child FR and APIs for subfeatures | Child operation tests |
| AUD-020 / P1 | RP-08 / §32–34 | Screen-level anatomy and custom component standard | G1/G9,Q14 |
| AUD-021 / P1 | RP-09 / §41–42 | Parent/child/API/rule/data/test mapping | RTM structural check |
| AUD-022 / P1 | RP-09 / §31,38 | Additional NFR and cross-cutting test cases | Q01–Q24,TN15–22 |
| AUD-023 / P1 | RP-10 / §37,39 | Dependency gates and evidence | G0–G10 |
| AUD-024 / P1 | RP-03 / §19,35,43 | License admission and reproducibility | G3,Q17 |
| AUD-025 / P2 | RP-10 / §01,35 | ADR and dependency inventory | G0,G2,TN21 |
| AUD-026 / P2 | RP-10 / §40 | 26 risks and residual status | G9 risk review |
| AUD-027 / P2 | RP-08 / §03,33 | Guided recruiter requirement | T-P01,G1/G9 |
| AUD-028 / P2 | RP-08 / §31–34 | 320px, locale/theme/accessibility matrix | Q14,TN08–10 |
| AUD-029 / P2 | RP-09 / §04,15–21,30 | C4, state, ERD and DFD expansion | Diagram/schema review |
| AUD-030 / P2 | RP-10 / §35,43 | License inventory and attribution | G2,Q17 |
Disposition for all rows: SPECIFIED IN R01; runtime evidence OPEN. No issue is marked CLOSED/TESTED. Gate owner validates implementation and evidence before release. Open decisions: actual provider quotas/compatibility G0; selected prototype G1; dataset licenses/split dates G3; frozen ML thresholds/champion G4; actual benchmark/SHAP/rollback G4–G9; public billing and fallback evidence G10. Documentation readiness target 96/100 was Audit I projection; Audit II R01 score 90.2/100; R02 target 97.1/100 is projection only, not audited score. Requirements consistency checked structurally; does not guarantee engineering or legal compliance. No app code, PoC, training or deployment performed.

Historical structural verification R01: 43 numbered chapters, 16 module groups, 64 parent FR IDs, 96 unique API contracts and linked child tests, 22 NFR, 16 business rules, 58 proposed database tables, 18 diagrams, 24 cross-cutting QA cases, 26 risk entries and 30 audit remediation rows. This check validates ID/count consistency, not completeness of future executable OpenAPI/DDL or runtime proof.

## R02 remediation register — all 20 findings
| Finding / severity | Package / section | Specification change | Verification pending |
| --- | --- | --- | --- |
| AUD2-001 / P0 | R02-RP01 / §18,24 | Canonical same-key recovery and new suffix key | Q25,Q26 |
| AUD2-002 / P0 | R02-RP01 / §14,15,18,27 | Separate admission/active capacity; explicit extension/stop and no clock leap | Q27,Q28 |
| AUD2-003 / P0 | R02-RP02 / §21,22,28 | Scoped binding composite FK, global artifacts read-only | Q30,Q33 |
| AUD2-004 / P0 | R02-RP03 / §04,23,29,30 | Private operational schema and API-first permission | Q31,Q32,Q36 |
| AUD2-005 / P0 | R02-RP02 / §14,22,24,31 | Conditional SCORED/UNSCORED integrity | Q29,TN19 |
| AUD2-006 / P0 | R02-RP05 / §17,18,36,37 | Per-operation vector reservation and no-billing gate | Q34,G0b |
| AUD2-007 / P1 | R02-RP01 / §18,22,24 | Durable per-event progress and terminal response recovery | Q25 |
| AUD2-008 / P1 | R02-RP04 / §19,20,25 | Warm-up, candidate clock, label projection, window parity | Q13,T04.1 |
| AUD2-009 / P1 | R02-RP02 / §16,22 | Origin namespace and conditional local outbox FK | Q03,Q15 |
| AUD2-010 / P1 | R02-RP04 / §28,37,39 | Staged/deployed/verified/active lifecycle | Q33 |
| AUD2-011 / P1 | R02-RP03 / §22,23,29 | Explicit active scope and bootstrap/revocation | Q30–Q32,Q36 |
| AUD2-012 / P1 | R02-RP02 / §23,24 | 14 internal service contracts and response invariants | IS-01–IS-14 tests |
| AUD2-013 / P1 | R02-RP04 / §26,27 | KPI denominators/clock and drift bins/smoothing | Q16,Q22 |
| AUD2-014 / P1 | R02-RP03 / §15,22,29 | Approval hash, revision, revoke, exceptional states | Q24,Q35 |
| AUD2-015 / P1 | R02-RP06 / §31,38,41,42 | Conditional NFR and semantic RTM, Q25–Q36 | TN15–TN22,Q25–Q36 |
| AUD2-016 / P1 | R02-RP07 / §37,39 | G2/G4/G5 minimum reliability before G8 | G5/G8 |
| AUD2-017 / P2 | R02-RP06 / §15,21,22 | ERD and state alignment with scoped FK | Diagram review,Q30 |
| AUD2-018 / P2 | R02-RP07 / §32–34 | Component state tokens and design acceptance | G1/G9,Q14 |
| AUD2-019 / P2 | R02-RP05 / §31,36,37 | Local vs public workload, resource caps | G0b,TN16 |
| AUD2-020 / P2 | R02-RP07 / §40,43 | Risk evidence and closure governance | G9/G10 |
Historical disposition R02: SPECIFIED IN R02; G0a review was OPEN at R02. Current G0a decision recorded in R03 closure below; no runtime evidence or new numerical readiness claim. G0b uses authorized future PoC; no application coding, deployment or training performed. Preserve R01 audit history. Baseline requirements remain Rp0, dual-environment, 16 modules, custom Precision Finance, light/dark, bilingual and responsive. Review semantic consistency during G0a; do not invent measured values.

R02 structural targets: 43 numbered chapters, 16 modules, 64 parent FR, 96 API-linked child FR and API IDs, 58 table definitions, 22 NFR, 16 rules, 21 diagram definitions, 36 cross-cutting QA cases, 26 risk entries, 30 historical and 20 residual audit rows, 14 internal service contracts. All are specification-level. G0a at R02 was open; current R03 verdict below.

Document verification: canonical IDs and table counts reconciled between Markdown and generated DOCX; runtime evidence still NOT RUN. Mermaid sources are specification diagrams; DOCX graphics rendered from corresponding graph/sequence definitions. No executable migration, OpenAPI test or cloud deployment has been performed.

## R03 final specification closure register — FSC-01–FSC-05
| Finding / severity | Package / canonical evidence | Focused verification (design) | Future test / status |
| --- | --- | --- | --- |
| AUD3-001 / P0 | FSC-01; §22 bootstrap ledger, §23 API-005, §24 fixture, §29 states | No pre-existing scope/grant required for admission; atomic fixed grant, unique active owner, no operational access until commit | Q07a/b,Q20a; SPEC PASS; NOT RUN |
| AUD3-002 / P0 | FSC-02; §18,22,36 accounting | R=100/C=140 permitted; 40 overrun, 0 unused; late settlement adds 40 after provisional 100; no cap truncation | Q34a,TN16; SPEC PASS; NOT RUN |
| AUD3-003 / P1 | FSC-03; §15,22,28 | Content hash excludes approval/deployment; approval binds content; envelope references immutable approval and verification; no cycle | Q33a; SPEC PASS; NOT RUN |
| AUD3-004 / P1 | FSC-01; §22,29 | SYSTEM typed profile has null Auth subject and no grant; scoped purpose guard, FK valid; no global BUNDLE approval | Q30a,Q35a; SPEC PASS; NOT RUN |
| AUD3-005 / P1 | FSC-01; §23,24,27,29 | API-008 request/approve/apply distinct; apply server-only, exact one-time approval; control permission alone insufficient | Q28a/b; SPEC PASS; NOT RUN |
| AUD3-006 / P1 | FSC-02; §18,22,36 | Single ordered lock contract used across settlement, scoring, capacity and cleanup; no reverse acquisition | Q34b; SPEC PASS; NOT RUN |
| AUD3-007 / P1 | FSC-04; §38,41,42 | Ten named subcases linked to parents, FR, IS, NFR, rules and gates; no test falsely passed | All listed subcases; SPEC PASS; NOT RUN |
| AUD3-008 / P2 | FSC-04; §21,22 | Core transaction owned by replay run; snapshot optional for UNSCORED; local/public distinction reflected in diagrams | Q29,TN19; SPEC PASS; NOT RUN |
| AUD3-009 / P2 | FSC-04; §22–24 | API approval target hash/revision/version and activation envelope; CANCELLED in local job schemas | Q33a,Q35a,contract tests; SPEC PASS; NOT RUN |
| AUD3-010 / P2 | FSC-05; §37,40,43 | Explicit G0a decision, scope lock and evidence register; runtime risk still OPEN | G0b–G10; SPEC PASS; NOT RUN |
**G0a closure decision: PASS — document/specification only.** Review date 02 Desember 2026, review ID FS-AUD-003/FSC-R03. Basis: approved correction scope, canonical constraints and cross-reference checks, two critical blockers removed at specification level; all ten findings disposition SPEC PASS, not runtime-closed. Reviewer: document author performing focused verification (not independent external auditor). Owner approval of correction instruction is recorded; actual residual runtime risk acceptance is deferred to relevant gates. No new readiness percentage asserted. No change to product v1.0 or functional scope. G0b technical feasibility NOT RUN; actual provider entitlements, model package/latency, security, migration/DDL, OpenAPI, Mermaid renderer, data licensing and training evidence remain open. No service activation, application coding, training or deployment authorized/performed. If any gate evidence contradicts design, reopen affected finding, use ADR/CR, never waive cost/security/integrity.
