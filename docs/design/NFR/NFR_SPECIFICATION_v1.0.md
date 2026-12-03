# Non-Functional Requirements (NFR) & `Rp0` Capacity Specification — FRAUDSHIELD v1.0

> **Authoritative Source:** [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §31 (`lines 1790–1822`) & §36 (`lines 1966–2029`).
> **Evidence Status:** All `22` NFR targets (`NFR01`–`NFR22`) and measurement plans (`TN01`–`TN22`) are **engineering acceptance proposals (`NOT RUN`)** until `G0b`–`G10` runtime benchmarks complete.

---

## 1. Core NFR Matrix (`NFR01`–`NFR14` — `R03 §31`)

| ID | Quality Target / Requirement | Verification Method | Target Gate |
|---|---|---|---|
| `NFR01` | Strictly `Rp0` service fee; zero paid plans or auto-upgrades; hard public quotas + offline fallback | Account billing/usage screenshots & cap test (`TN01`) | `G0` / `G10` |
| `NFR02` | Local sustained throughput `20 TPS` over `10 min` (stretch `100 TPS`) | k6 + broker/DB telemetry with hardware specification (`TN02`) | `G8` / `G9` |
| `NFR03` | Local warm inference `p95 <= 100 ms`; E2E `p95 <= 500 ms` (stretch `50 / 200 ms`) | Measured load benchmark (`TN03`) | `G8` / `G9` |
| `NFR04` | Public warm bounded batch `p95 <= 2 s` for `5` events (cold start measured separately) | Cloud PoC benchmark (`TN04`) | `G0` / `G10` |
| `NFR05` | `0` duplicate effects or lost committed events under controlled failure recovery | Fault injection & DB reconciliation (`TN05`) | `G8` / `G9` |
| `NFR06` | `100%` critical action audit ledger coverage | Reconcile committed actions vs `audit_logs` (`TN06`) | `G8` / `G9` |
| `NFR07` | `0` unresolved critical security findings; verified-unscoped bootstrap (`API-005`) only; deny cross-scope access & system impersonation | ZAP / Trivy / manual & negative auth suites (`TN07`) | `G8` / `G9` |
| `NFR08` | WCAG 2.2 Level AA (`>= 4.5:1` text contrast, `>= 3:1` controls/focus, keyboard parity, non-color state cues) | `@axe-core/playwright` + manual keyboard audit (`TN08`) | `G1` / `G9` |
| `NFR09` | Responsive layout across `320–1920` CSS px (`0` body overflow/overlap; compact & comfortable density) | Playwright multi-viewport & locale screenshots (`TN09`) | `G1` / `G9` |
| `NFR10` | Bilingual parity (`EN` default + full `ID` strings, units/timezone, a11y labels) | Locale regression test (`TN10`) | `G1` / `G9` |
| `NFR11` | Reproducible builds & ML training via pinned dependency locks & manifests | Clean clone build & deterministic rerun (`TN11`) | `G4` / `G8` / `G9` |
| `NFR12` | Zero fabricated metrics; visible mode, source, model/policy version, and freshness timestamp | UI vs DB provenance reconciliation (`TN12`) | `G8` / `G9` |
| `NFR13` | Session expiry blocks access immediately; target `24h` public purge; bounded graph/export | Auth expiry & cleanup retention tests (`TN13`) | `G8` / `G9` |
| `NFR14` | Independent GitHub Pages static showcase accessible if Vercel/Supabase unavailable; zero false live state | Controlled outage E2E test (`TN14`) | `G0` / `G10` |

---

## 2. Extended Integrity, Concurrency & Accounting NFRs (`NFR15`–`NFR22` — `R03 §31`)

| ID | Measurable Invariant | Verification Fixture | Target Gate |
|---|---|---|---|
| `NFR15` | Canonical §36 lock order; `0` lost updates, stale lease commits, or duplicate effects across `20` parallel same-cursor calls & `100` retries | `TN15` (`Q01`–`Q04`, `Q25`–`Q28`) | `G8` / `G9` |
| `NFR16` | Public bounded batch `<= 5`, `<= 500` events/session, `<= 1,000` events/day, `<= 3` concurrent demo sessions; **all costly endpoints bounded**; actual overrun never truncated; settle once & throttle | `TN16` (`Q34`, `Q34a/b`) | `G0b` / `G10` |
| `NFR17` | Controlled local process restart recovery `<= 15 min` with `0` lost committed effects (hardware loss excluded) | `TN17` (`Q03`, `Q25`) | `G8` / `G9` |
| `NFR18` | `100%` content hash, approval record, release envelope & golden parity verification within tolerance; incompatible bundle versions rejected | `TN18` (`Q12`, `Q33`, `Q33a`) | `G4` / `G8` / `G9` |
| `NFR19` | Conditional row invariants (`SCORED` with snapshot+bundle; `UNSCORED` with null metrics + `REVIEW`; `INVALID`/`PAUSED` no decision; `0` orphan or cross-scope FK) | `TN19` (`Q29`, `Q30`) | `G8` / `G9` |
| `NFR20` | Explicit `UNSCORED` / `STALE` / `OFFLINE` / `QUOTA` / `PAUSED_CAPACITY` UX with zero fabricated scores + independent static fallback | `TN20` (`Q11`, `Q27`, `Q28`) | `G0` / `G10` |
| `NFR21` | Clean local & CI build from lockfiles with strict training vs serving dependency separation | `TN21` clean-clone CI check | `G4` / `G8` / `G9` |
| `NFR22` | Immediate revocation on expiry; target `24h` purge + daily anonymous cleanup while maintainer active; freeze admission if purge backlog unsafe | `TN22` (`Q08`, `Q20`, `Q20a`, `Q36`) | `G8` / `G9` |

---

## 3. Public `Rp0` Baseline Capacity & Resource Caps (`R03 §36`)

Planning caps (recheck actual free-tier entitlements in `G0b E01`–`E10`):
- **Public Replay:** `1–5 TPS` burst (`<= 10` batches/min/session, `<= 5` events/batch, `<= 50` events/min sustained), `<= 500` events/session, `15 min` session TTL, `<= 1,000` events/day globally, `<= 3` concurrent active demo sessions, `<= 3` demo admissions/IP/hour.
- **Public UI & Query Bounds:** Network graph `<= 200` nodes / `<= 400` edges, export `<= 1,000` rows, max `1` concurrent SHAP explanation/session.
- **Provider Budgets & Safety Cutoff:** Any heavy admission stops cleanly (`429 RESOURCE_BUDGET_EXHAUSTED`) once projected utilization `U >= 0.8` (`80%` internal ceiling). Never waive `Rp0` or auto-upgrade billing tiers; if performance fails in `G0b`, scale down workload or trigger `Render Free` / `GitHub Pages` fallback via ADR/CR.
