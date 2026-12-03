# FRAUDSHIELD — UI/UX MASTER SPECIFICATION

**Precision Finance Design System · v1.0**

Real-Time Financial Fraud Detection & Risk Intelligence

**FS-UX-SPEC-001 · 02 Desember 2026 · Design exploration baseline**

Dokumen pendamping Master Blueprint FS-BP-001 v1.0 R03, bukan pengganti requirement produk. Menerjemahkan 16 modul dan 18 screen types menjadi kontrak desain, interaction patterns, komponen, state, dan prototyping brief yang dapat diuji.

| Design control | Status |
| --- | --- |
| G0a | PASS — specification level |
| G0b | HOLD — P1–P7 deferred; conditional local GO tetap berlaku |
| G1 | NOT STARTED — eksplorasi desain saja |
| Scope | 16 modul, 18 layar utama, EN default + ID, light/dark, 320–1920 px |
| Cost | Rp0 incremental service cost; open-source assets |
| Prototype | Carbon, Porcelain, Atlas — dibuat & diremediasi pra-G1, belum dipilih (G1 pending) |
| Implementation | Tidak ada aplikasi, training, provisioning atau deployment |

**Document map**

01 Governance & information architecture · 02 Visual foundations · 03 Semantic tokens · 04 Components & interaction · 05–10 Screen contracts (18 screens) · 11 State & permission matrix · 12 Shared tasks and fixtures · 13 Prototype directions · 14 Review protocol & handoff.

**Design intent**

Financial operations terminal + analytical workspace. Prioritaskan evidence, keputusan, provenance, dan recovery; bukan dekorasi. Desain harus profesional, premium, modern, industrial, purpose-driven, tanpa AI slop dan tanpa generic template.

---

# 01 / Governance & information architecture

**Source hierarchy.** R03 §05–13, §14–15, §23–24, §27–30, §31–34 dan §39 tetap authoritative. Detail bertanda “usulan” di dokumen ini adalah design working decisions, bukan perubahan FR/API, permission, business rule atau gate. G1 formal hanya setelah G0b PASS.

| Navigation group (EN / ID) | Routes / content |
| --- | --- |
| Workspace / Ruang kerja | M01 /overview · M02 /live · M03 /transactions |
| Fraud Operations / Operasi fraud | M04 /engine · M05 /explainability · M06 /network · M07 /alerts · M08 /cases · M09 /policies |
| Intelligence / Inteligensi | M10 /strategy · M11 /analytics |
| Engineering / Rekayasa | M12 /ml-lab · M13 /data · M14 /models |
| Administration / Administrasi | M15 /access · M16 /system |
| Entry & evidence | Login · About Project · guided tour (not additional modules) |

**Shell contract.** Desktop: sidebar 240 px (64 collapsed), header 56 px, 24 px page gutters, 16 px panel gap, 12-column workspace. Header always exposes source/mode, scope or dataset, freshness and context actions. Role-aware nav; contextual links retain scope/filter; command palette only exposes authorized destinations. Mobile uses one-pane navigation and detail screens; no hover-only action.

**Authority.** A Administrator, R Risk Manager, F Fraud Analyst, E ML & Data Engineer, V Executive/Auditor, D constrained demo profile. UI visibility is not authorization: R03 §29 permission matrix and endpoint guard remain final. No admin inherits fraud approval. No public training or global promotion. No client-created privileged identity.

**Mode language.** Prototype / Prototipe; Local / Lokal; Public demo / Demo publik; Verified snapshot / Snapshot terverifikasi; Offline / Luring. Prototype uses synthetic fixtures, visibly labeled and never represented as live measured outcomes. Report links require actual evidence; until available, use explicit “Not available / Belum tersedia”.

---

# 02 / Precision Finance — visual foundations

| Role | Dark (Carbon) | Light (Porcelain) |
| --- | --- | --- |
| Canvas | #0B1017 | #F4F6F8 |
| Surface | #111923 | #FFFFFF |
| Elevated | #182330 | #E8EDF2 |
| Border | #293645 | #D7DEE6 |
| Text primary | #E6EDF5 | #172333 |
| Text secondary | #8F9EAE | #556578 |
| Brand | #2165E8 | #2165E8 |

Base colors from R03 §32. Brand is a seed, not universal foreground. Use separate text/action/focus shades according to contrast checks. Risk semantic seeds teal #0D9488, amber #D97706, red #DC2626, neutral #64748B, ML #7C6CB0; colors never convey meaning alone.

| Typography / layout | Contract |
| --- | --- |
| Heading | IBM Plex Sans, 24–28 px page, 16–18 px section; no oversized hero |
| Body / table | Inter 13–14 px body, 12–13 px table; line height 1.4–1.6 (proposed) |
| Metric / ID | IBM Plex Sans tabular numbers 28–36 px; IBM Plex Mono 12 px IDs/logs |
| Spacing | 4 / 8 / 12 / 16 / 24 / 32 / 48 px; input radius 6; button 6–8; panel 8–10 |
| Density | 36 / 44 / 52 px row height; mobile controls prefer 44 px target; WCAG 2.2 AA target |
| Responsive | ≥1280 full workbench; 768–1279 collapsed/adaptive; 320–767 single pane; 16/12 px gutters tablet/mobile |
| Motion | 120–250 ms; proposed 150 ms hover/focus and 200 ms drawer; reduced motion removes nonessential movement |
| Assets | Self-host licensed open fonts; local SVG icons with license; system fallback; no paid images or external font request required |

Design discipline: strong baseline alignment, restrained border lines, meaningful chart area, whitespace proportional to task. Use surface hierarchy rather than colored card overload. Chart axis/unit and provenance stay visible. Icons complement text, not substitute it.

---

# 03 / Semantic tokens — candidate pairs

These are proposed token values for prototyping, not G1-approved values. Ratios calculated using sRGB relative luminance for solid foreground/background pairs; normal text target ≥4.5:1. Full component contrast, opacity, disabled states and focus testing remain pending.

| Semantic role | Dark fg / bg | Ratio | Light fg / bg | Ratio |
| --- | --- | --- | --- | --- |
| Positive / Normal | #5EEAD4 / #133632 | 8.86:1 | #0F766E / #E2F5F0 | 4.84:1 |
| Attention / Medium | #FBBF24 / #372B16 | 8.28:1 | #92400E / #FFF3DB | 6.45:1 |
| High / Critical | #FCA5A5 / #3A1D25 | 8.00:1 | #B91C1C / #FDE9E9 | 5.55:1 |
| Unscored / Neutral | #CBD5E1 / #273342 | 8.63:1 | #475569 / #E8EDF2 | 6.43:1 |
| ML / Explanation | #D4C7FF / #2D2543 | 9.20:1 | #5B409B / #F0EBFF | 6.80:1 |
| Info / Link | #9AC1FF / #182C47 | 7.68:1 | #1D4ED8 / #E7F0FF | 5.84:1 |

| Interaction | Dark candidate | Light candidate |
| --- | --- | --- |
| Primary button bg / text | #2165E8 / #FFFFFF | #2165E8 / #FFFFFF |
| Button hover bg / text | #1D57CB / #FFFFFF | #1D57CB / #FFFFFF |
| Button pressed bg / text | #1746A6 / #FFFFFF | #1746A6 / #FFFFFF |
| Row hover surface | #182330 | #F0F4F8 |
| Row selected surface | #20344D | #E1ECFF |
| Focus ring | #9AC1FF | #1D4ED8 |
| Disabled / muted on raised | #8F9EAE / #182330 (5.80:1) | #556578 / #E8EDF2 (5.07:1) |

Primary white text on brand base: 5.13:1. Light `--muted` (`#556578`) updated from `#607083` (`4.30:1` on `#E8EDF2`) to achieve `5.07:1` on `#E8EDF2` (`--raised`), `5.51:1` on `#F4F6F8` (`--bg`), `5.97:1` on `#FFFFFF` (`--surface`), and `5.01:1` on `#E1ECFF` (`--selected`). Focus candidate on surface: dark 9.64:1, light 6.70:1. Focus ring proposed 2 px + 2 px separation; check against adjacent selected surfaces and overlays. Disabled styling must include explicit reason where relevant, not low opacity alone.

Risk coding: LOW / MEDIUM / HIGH / CRITICAL labels plus symbols; distinguish HIGH and CRITICAL by label/shape even if color family shared. Unscored = null score, not 0. Data missing = N/A, not a green state. Risk band determined on unrounded score per R03. Chart colors are candidate categorical palette; use direct labels or patterns to distinguish series.

---

# 04 / Component & interaction contracts

| Component | Anatomy / behavior / acceptance |
| --- | --- |
| Shell & command palette | Scoped nav, breadcrumbs, keyboard-discoverable search, active route; no unauthorized action; return focus on close. |
| Metric strip | Label, value/unit, denominator, comparable delta, cutoff, drill-through; null → N/A. No invented values. |
| Filter toolbar | Scope, dataset, date/time, unit, active chips, reset, saved view; same filter context across linked widgets; preserve on drill/back. |
| Data table | Sticky header; stable sort/keyset; right-aligned money; selection, resize and column visibility; keyboard row focus; bounded inner scroll; copy IDs. |
| Inspector / modal | Context title, copy ID, provenance, allowed action; 400–560 px desktop when appropriate; full screen mobile; modal trap and restore focus. |
| Risk / status marker | Text + symbol + score where scored; semantic color with contrast; error and unknown differentiated. |
| Chart / graph | Units, axes, legend, accessible data alternative; pan/zoom/reset, list fallback, truncation and cap; no guilt from edges. |
| Form / diff / approval | Label and inline errors, version guard, explicit draft vs active, confirmation for destructive actions; prevent duplicate submit; preserve recoverable draft. |
| Timeline / log viewer | Actor, event/processing or label time, revision, correlation; sanitized fields; stable ordering; stale marker. |
| Replay control | Run ID, cursor, clock, lag, quota, expiry; state-aware start/pause/resume/stop; no fake connection or success. |
| Notification | Inline for blocking errors; toast for transient feedback with accessible announcement; no silent loss; retry only when safe. |

**Keyboard contract (proposal).** Tab/Shift+Tab traverse controls in visual reading order; Enter activates buttons; Space toggles selection; Escape closes modal or palette with focus return. Arrow keys for composite menu/tab/grid patterns only where appropriate. Shortcut discovery in command palette; never override typing. Use semantic HTML and programmatic labels; avoid nested interactive row controls.

**Responsive contract.** At small widths move filters to drawer, maintain context, collapse ancillary content; no hiding mandatory reason/permission/expiry. Charts/tables may scroll inside their own container; provide accessible alternative. Use meaningful skeleton geometry and explicit empty state, never synthetic skeleton-as-data.

---

# 05 / Screen contracts — 01–03

## Login / Masuk

**Trace:** Entry · FR-P01, FR15.1, FR15.4; API-005 bootstrap

| Aspect | Screen contract |
| --- | --- |
| Layout | 40/60 branded split; concise project rationale, sign-in/demo form; mobile single form. |
| Task & controls | Continue / Start demo; EN/ID and theme toggle; verified-unscoped JWT before session admission. |
| Data & states | Auth error, CAPTCHA, admission cap, pending or expired; no operational data before scope. |
| Acceptance | Keyboard sign-in; invalid/expired token rejected; a pending bootstrap cannot double-submit. |

## M01 — Risk Command Center / Pusat kendali risiko

**Trace:** /overview · FR01.1–4 · API-001–004

| Aspect | Screen contract |
| --- | --- |
| Layout | KPI strip; risk trend 8 cols + distribution 4; priority queue below. |
| Task & controls | Shared dataset/session/period/currency filter; compare; drill to transaction or case. |
| Data & states | Separate predicted high risk, alerts, matured fraud, estimated loss; denominator and cutoff; N/A when no denominator. |
| Acceptance | Filter updates all; drill/back retains scope; stale snapshot prominently labeled. |

## M02 — Live Monitoring / Pemantauan langsung

**Trace:** /live · FR02.1–4 · API-005–012

| Aspect | Screen contract |
| --- | --- |
| Layout | Replay toolbar + event stream 8/12 and inspector 4/12; sticky status; mobile list → detail. |
| Task & controls | Start, pause, resume, stop, reset own session; inspect event and reconnect via cursor. |
| Data & states | Run ID, event/received time, lag, cursor, quota, lease status; PAUSED_CAPACITY or UNAVAILABLE with safe next action. |
| Acceptance | No fake live state; no unsafe retry; no clock advance for paused event; terminal partial vs interrupted key distinct. |

---

# 06 / Screen contracts — 04–06

## M03 — Transaction Explorer / Penelusur transaksi

**Trace:** /transactions · FR03.1–4 · API-013–019

| Aspect | Screen contract |
| --- | --- |
| Layout | Filter builder, virtualized table, 480 px drawer; mobile compact list/full detail. |
| Task & controls | Search/sort, open detail, save scoped view, bounded export. |
| Data & states | Amounts with currency, stable IDs, pinned decision/model/policy, source reference and label maturity. |
| Acceptance | Authorized stable sorting; retained filters; export ≤1000 rows and sanitized; hidden labels absent. |

## M04 — Decision Engine / Mesin keputusan

**Trace:** /engine · FR04.1–4 · API-020–023

| Aspect | Screen contract |
| --- | --- |
| Layout | Status strip, decision trace step list, reason panel; mobile sequential. |
| Task & controls | Inspect feature snapshot, inference output, evaluated rules and decision. |
| Data & states | SCORED vs UNSCORED vs INVALID/PAUSED; pinned compatible bundle; missing snapshot conditional. |
| Acceptance | Unscored null probability/risk, REVIEW only under guards; invalid/paused no decision; no fabricated score. |

## M05 — Explainable AI / AI yang dapat dijelaskan

**Trace:** /explainability · FR05.1–4 · API-024–027

| Aspect | Screen contract |
| --- | --- |
| Layout | Selected event header, waterfall 7 cols + feature table 5; global importance section. |
| Task & controls | Generate exact explanation or open valid cache; select version; inspect contributions. |
| Data & states | Raw margin vs calibrated p separately; SHAP scale, sample, snapshot/explainer version, cache/error. |
| Acceptance | Accessible table mirrors chart; no causal claim; timeout/unavailable explicit; stale cache rejected. |

---

# 07 / Screen contracts — 07–09

## M06 — Network Intelligence / Inteligensi jaringan

**Trace:** /network · FR06.1–4 · API-028–031

| Aspect | Screen contract |
| --- | --- |
| Layout | Graph canvas + 320–400 px inspector; top tools, accessible list alternate. |
| Task & controls | Expand entity, filter time, zoom/reset, inspect edge, link evidence to case. |
| Data & states | Observed edges, source/time, degree/component; public 200 nodes/400 edges depth 2; truncation explicit. |
| Acceptance | Graph-only evidence forbidden; list keyboard accessible; no linked-entity guilt assertion. |

## M07 — Alerts / Peringatan

**Trace:** /alerts · FR07.1–4 · API-032–036

| Aspect | Screen contract |
| --- | --- |
| Layout | Compact priority queue, filters, selection toolbar, SLA rail; mobile row menu. |
| Task & controls | Acknowledge, assign, dismiss with reason where allowed; open/link case. |
| Data & states | Severity/exposure/age, assigned actor, deadline, escalation orthogonal to lifecycle; capacity counts. |
| Acceptance | Retry dedupe; unauthorized assignment denied; dismissal cannot bypass linked-case guard; no background SLA guarantee. |

## M08 — Cases / Investigasi kasus

**Trace:** /cases · FR08.1–4 · API-037–045

| Aspect | Screen contract |
| --- | --- |
| Layout | Resizable queue 260 px, evidence center, timeline/decision 320 px; mobile queue → evidence → decision. |
| Task & controls | Assign/start, append evidence/notes, submit disposition, distinct checker return/approve/reject; reopen where allowed. |
| Data & states | Revision and actor, evidence provenance, reason, label maturity; expected version; draft persistence. |
| Acceptance | Maker cannot self-approve; conflict preserves draft and reloads version; closure frees active slot once; reopen reacquires. |

---

# 08 / Screen contracts — 10–12

## M09 — Policies / Kebijakan & aturan

**Trace:** /policies · FR09.1–4 · API-046–054

| Aspect | Screen contract |
| --- | --- |
| Layout | Draft table, typed rule editor, split diff, dry-run results; mobile steps. |
| Task & controls | Validate, dry-run, submit, approve, activate/rollback under guards. |
| Data & states | DSL errors, version, target content hash, approval ref, active vs draft, pinned run. |
| Acceptance | Dry-run nonmutating; distinct checker; no demo master write; activate only compatible new run; history remains immutable. |

## M10 — Strategy / Simulasi strategi

**Trace:** /strategy · FR10.1–4 · API-055–060

| Aspect | Screen contract |
| --- | --- |
| Layout | Parameter rail 320 px; baseline/candidate cost chart + comparison table. |
| Task & controls | Edit assumptions; simulate/optimize; save/export result. |
| Data & states | Cost units/currency, LGF, threshold, K, online vs hindsight, infeasible result, N/A. |
| Acceptance | Reject negative costs and incompatible currency; capacity constraint explicit; no claim of realized savings. |

## M11 — Analytics / Analitik fraud

**Trace:** /analytics · FR11.1–4 · API-061–064

| Aspect | Screen contract |
| --- | --- |
| Layout | Linked chart grid, filter rail, cohort drill table; mobile stacked. |
| Task & controls | Compare periods/cohorts, drill, export authorized results. |
| Data & states | Predicted rates separate from matured observed rates; denominator, cutoff, low-sample warning. |
| Acceptance | No hidden label use; no zero denominator as zero fraud; filters and sample reconcile. |

---

# 09 / Screen contracts — 13–15

## M12 — ML Laboratory / Laboratorium ML

**Trace:** /ml-lab · FR12.1–4 · API-065–068

| Aspect | Screen contract |
| --- | --- |
| Layout | Experiment table, PR/calibration plots, artifact/report links; mobile metric table. |
| Task & controls | Compare runs; local E training only after gate; public view actual experiment evidence. |
| Data & states | Dataset/split IDs, sample, AP, calibration, report timestamp and hash; unavailable run. |
| Acceptance | No fake training button in demo; same split comparisons; holdout not tuning; unmeasured metrics marked N/A. |

## M13 — Data Engineering / Rekayasa data

**Trace:** /data · FR13.1–4 · API-069–073

| Aspect | Screen contract |
| --- | --- |
| Layout | Pipeline DAG, run status and quality table, lineage inspector; mobile run list/detail. |
| Task & controls | Inspect quarantine, lineage, freshness; local recovery by permission. |
| Data & states | Invalid rows/reasons, source hash, transformations, late events; pending or local-only. |
| Acceptance | DAG has table alternative; source/time explicit; recovery action cannot bypass role/scope. |

## M14 — Model Governance / Tata kelola model

**Trace:** /models · FR14.1–4 · API-074–082

| Aspect | Screen contract |
| --- | --- |
| Layout | Registry table, bundle inspector, drift and activation history; mobile tabs. |
| Task & controls | Inspect registry/drift, local request/approve/promote/rollback by distinct actor. |
| Data & states | Content/approval/envelope hash, deployed runtime, verification, shadow status, prediction vs matured drift. |
| Acceptance | Mismatch rejects activation; prior pointer intact; public read evidence only, no deployment controls. |

---

# 10 / Screen contracts — 16–18

## M15 — Access / Identitas & akses

**Trace:** /access · FR15.1–4 · API-083–089

| Aspect | Screen contract |
| --- | --- |
| Layout | User table, role/permission matrix, session panel; mobile own profile/list. |
| Task & controls | Edit own theme/language, sign out; local authorized grant administration. |
| Data & states | Scope/role, expires at, permission-denied state; no secret or service identity disclosure. |
| Acceptance | Verified-unscoped bootstrap only API-005; expired session denied; no public elevation or impersonation. |

## M16 — System / Sistem & audit

**Trace:** /system · FR16.1–4 · API-090–096

| Aspect | Screen contract |
| --- | --- |
| Layout | Health strip, resource meter/table, audit and log viewer; mobile stack. |
| Task & controls | Inspect quota, audit correlation, health and verified local reports. |
| Data & states | Meter allowance/usage/reservations/overrun, cutoff, errors, latency/lag, stale/unknown. |
| Acceptance | Usage overrun not truncated; no quota with unknown telemetry as safe; sanitized logs; no false local infra claim. |

## About Project / Tentang proyek

**Trace:** FR-P01/T-P01 · NFR08–14; no new module/API

| Aspect | Screen contract |
| --- | --- |
| Layout | Editorial technical case study, architecture, report index, limitations; single column mobile. |
| Task & controls | Guided tour or available GitHub/evidence link; skip tour and resume local progress. |
| Data & states | Actual vs illustrative vs unavailable evidence; independent static fallback; no live indicator offline. |
| Acceptance | Seven-step tour retains entitlement; absent report is labeled unavailable; fallback works without live backend at future gate. |

---

# 11 / Operational states & permission matrix

| State | Design response / recovery |
| --- | --- |
| Loading / processing | Preserve geometry; disable duplicate submission; show genuine progress only when known. Server state authoritative. |
| Empty / no result | Explain no matching records vs unavailable source; reset filters or inspect report. Do not render invented zero. |
| Stale / unknown | Show last successful cutoff, source, retry or offline snapshot; resource unknown/stale blocks costly admission. |
| Error / conflict | Inline reason, correlation ID where safe; preserve draft; refresh expected version; retry only per canonical contract. |
| PAUSED_CAPACITY | Show admission vs active capacity separately, cursor unchanged; authorized extension request/approval/apply or stop. |
| PAUSED_UNAVAILABLE | Known missing/mismatched bundle or safe processing unavailable; no fake score; recover/stop when permitted. |
| UNSCORED | Reason + REVIEW + applicable alert/slot; p/anomaly/risk null. No green approval indicator. |
| Expired / terminated | Immediately disable operational access, navigate to safe entry; no stale write; purge target 24h, not guaranteed if paused. |
| Quota / offline | Warn at 60%, heavy admission stops ≥80%, ≥90% bounded cached/static, ≥100% static; unknown/stale explicit. No upgrade CTA. |
| Forbidden | Do not expose unauthorized route/actions; direct calls still denied by API/DB. Explain missing entitlement without sensitive detail. |

**Role behavior:** R03 §29 governs operation-level permissions. Local analyst maker cannot approve own case; Risk Manager checker distinct. Admin grants access but does not inherit fraud approval. Demo checker labeled simulated, server-controlled and scope-bound, no impersonation. Executive/Auditor entitlements separate. For public M12/M13/M14 show evidence/report view rather than fake train, recover or promote button. All role variants preserve source/version/clock semantics.

**Localization:** Translate navigation, labels, field help/errors, charts, status and accessibility text to EN/ID; use locale formatting with explicit ISO currency/unit and timezone. Never translate immutable IDs or provenance hashes. Test long ID copy, text expansion and mixed locale names. EN default.

---

# 12 / Shared prototype tasks & fixture contract

All three concepts use the same synthetic data and tasks; no production dataset or actual model performance claim. Proposed UX fixture namespace UX-FS-001, separate from G0b ML fixtures. Freeze exact IDs, time, counts, selected scope, expected actions and calculation oracle before building. Use R03 canonical lifecycle and cost assumptions; never generate an apparently verified report.

| Task ID (design only) | Start → task → expected end |
| --- | --- |
| UX-T01 · Find high risk | Overview → same-scope risk filter → selected transaction → risk reason visible; back preserves filter. |
| UX-T02 · Explain decision | Transaction → exact illustrative explanation → inspect raw margin, contribution direction and pinned version; distinguish calibrated p. |
| UX-T03 · Assign/submit case | Alert queue → assign → case evidence → proposal; checker view distinct, simulated label; conflict/reopen states included. |
| UX-T04 · Compare strategy | Set valid assumptions → simulate baseline/candidate → capacity/cost comparison → inspect infeasible result; mark all estimates. |
| UX-T05 · Locate model evidence | Model/ML Lab → report or explicit unavailable → inspect version and provenance → About/static path. |

**Guided tour:** Overview → Replay → Inspect alert → Case → Compare policy → Model evidence → Architecture. Skip and resume progress locally; tour does not grant permission. Fallback points to clearly labeled offline/illustrative content until verified evidence exists.

**Minimum fixture variants (proposed):** two isolated synthetic scopes, one mature/one immature label; a SCORED alert, an UNSCORED review, a capacity pause, one expired session, a conflict case, one candidate policy and one immutable prior bundle, a graph truncation scenario, low-sample cohort, unavailable ML report, stale meter and overrun. Provide one zero denominator and one true zero. Use same counts/values in every prototype; keep fixture changes versioned. No invented real accuracy, fraud amount or provider usage.

Task log: reviewer code / concept & version / locale / theme / width / task ID / completed? / seconds / errors / assistance / screenshot / issue severity / notes. No user identifiers in public evidence.

---

# 13 / Three prototype design directions

| Direction | Distinct layout / identity / interaction |
| --- | --- |
| P-01 Carbon Risk Terminal | Dense operations. Compact vertical navigation, command bar, sharp panel dividers, high-density tables, event rail and inline risk labels. Emphasize scan speed and keyboard workflow. Both themes, not dark-only. |
| P-02 Porcelain Analytics Studio | Editorial analytical layout. Clear metric strip and chapter-like workspace headers, spacious chart/table rhythm, lighter navigation, contextual drawer rather than persistent multi-pane on all screens. Both themes, not light-only. |
| P-03 Atlas Intelligence Workspace | Investigation-first workbench. Docked queue/evidence/inspector on task-relevant pages, resizable split view, contextual tabs and saved workspace. Both themes; stack into focused steps on mobile. Recommended in R03, not selected. |

**Same scope for fair comparison:** 18 screen types per concept, 5 shared tasks, identical fixture, permissions and mode labels. Every primary interaction must perform an observable fixture action (navigation, filter, selection, draft, validation, state change), or be explicitly unavailable. No placeholder success, live fake status or generic dashboard clone. Distinguish through layout, navigation, density, typography rhythm and component grouping; not merely theme or color.

**Prototype artifact proposal:** three standalone interactive HTML prototypes with bundled assets or offline-safe fallbacks; local-only synthetic state, no credentials, no calls to provider APIs, no training/deployment. Shared fixture version and documented interaction assumptions. HTML prototype is not production application. Confirm visual concepts before build; do not treat this written brief as a selected design.

**Design QA before handoff:** navigation and tasks work, no broken controls, no horizontal body overflow, responsive drawer and keyboard focus, both themes/locales, reduced motion, no fabricated backend evidence. Record limitations. Formal G1 selection remains blocked until G0b PASS.

---

# 14 / Design review protocol & handoff

| Dimension | Weight | What reviewer verifies |
| --- | --- | --- |
| Task usability | 25% | Five task completion, errors, efficiency, clear recovery |
| Visual hierarchy/density | 20% | Priority and data legibility; appropriate spacing |
| Custom identity | 15% | Precision Finance; no AI slop or generic template |
| Layout/component fit | 15% | Page-specific job, meaningful controls, no fake action |
| Accessibility | 10% | Keyboard, focus, contrast, names, non-color state |
| Responsive behavior | 10% | All required viewports and reflow, no body overflow |
| Motion/interaction | 5% | Consistent transitions, no decorative looping, reduced motion |

Weighted score = sum(weight × rating / 5), each rating 0–5. Minimum 90/100 and no blocking functional/accessibility issue. Score per concept only after evidence; no projected score presented as achieved. Test 320, 360, 390, 768, 1024, 1280, 1440, 1920 CSS px; EN/ID × light/dark; 200% text zoom, 400% reflow at 1280 (effective 320); keyboard only, reduced motion, screen-reader smoke, axe and manual checks. At least 5 reviewers if available, otherwise record limitation and conditional gate. R03 §34; Q14, FR-P01, NFR08–10, NFR12–14, NFR20.

**Design deliverables:** approved prototype version and screenshots, token contrast report, component/state inventory, responsive and locale matrix, task logs, issue register, rubric and owner sign-off. G9 compares implementation to selected baseline. Do not claim WCAG conformance from axe alone.

**Open design decisions:** D-UX01 token interaction candidates and contrast testing; D-UX02 exact fixture counts and asset packaging; D-UX03 concept selection after comparative review; D-UX04 reviewer availability. None changes canonical requirements.

**Sources:** Master Blueprint FraudShield v1.0 R03, §05–13, §14–15, §23–24, §27–34, §38–39; SHA-256 1336cc4c19cbd3600b629aa5d0bab40dc0ae4f6456f56c663d93148279e67d45. G0b Execution Master Plan v1.0 and conversation owner decision (P1 deferred). No external visual reference assets copied. G0b remains HOLD; G1 remains NOT STARTED.
