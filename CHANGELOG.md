# Changelog — FRAUDSHIELD v1.0

All notable specification, governance, verification, PoC, and documentation changes are recorded chronologically below. **`G0a` (`R03`)** and **`G0b` (`FS-G0B-001`, `P0`–`P7`, `$0.00`)** are **PASS**; **`G1` (Human UI Prototype Selection)** (`P-01 Carbon v1.2` upgraded and Chrome/reviewer-verified candidate alongside `v1.1`/`v1.0` history), full frontend app (`apps/web/`), and model training (`G3`–`G4`) remain **pending**.

---

## [1.2-carbon] — 2026-12-06

Elevated [`FRAUDSHIELD_v1.1_P_CARBON_RISK_TERMINAL.html`](docs/design/prototypes/FRAUDSHIELD_v1.1_P_CARBON_RISK_TERMINAL.html) (`7a8cee0`) into [`FRAUDSHIELD_v1.2_P_CARBON_RISK_TERMINAL.html`](docs/design/prototypes/FRAUDSHIELD_v1.2_P_CARBON_RISK_TERMINAL.html) (`f582e02` → `ae554a8` → `e5d1f8f` → `4a75a47` → `16d4229`) to eliminate uniform boxed grids and static charts/inspectors while preserving strict single-file offline HTML, `FIX`, `rolePerm`, `esc()`, `csvCell()`, `18` views, and **Zero AI-Slop**.

### Mapped Improvements (`v1.1 -> v1.2`)

- **12-Column Asymmetric Bento Grid & Tonal Depth — FASE A (`f582e02`, `16d4229`):**
  - Replaced repeated `.split` containers across `Overview`, `Live`, `Engine`, `Explainability`, `Network`, `Policies`, `Strategy`, `Analytics`, `ML Lab`, `Data`, `Models`, `Access`, `System`, and `About` with `.bento` (`repeat(12, minmax(0, 1fr))` + `.span-8/4`, `.span-7/5`, `.span-6/6`, `.bento-col`) and equal-height flex panel stretching.
  - Deepened 3-layer Carbon tonal separation (`--sunken: #05080d`, `--bg: #080c12`, `--surface: #0f1621` + `--shadow-card` specular hairline; Light `--bg: #eef2f6`, `--sunken: #e4e9f0`, `--surface: #ffffff`) without gradients, neon glow, or blur.
  - Streamlined `.pagehead` + recessed slim `.contextbar` + `.filter-dock` (saving vertical above-the-fold chrome on `Overview` & `Analytics`).
- **Master-Detail Live Inspector, Segmented Controls & KPI Micro-Bars — FASE B (`ae554a8`, `16d4229`):**
  - Added default-open collapsible `.master-detail.has-inspector` (`368px` sticky Side Inspector on `>=1200px` in `Transactions` & `Alerts`, live-synced on row click and `j`/`k`, with matched empty-filter fallback).
  - Upgraded `.tabs` and `.chipbar` to recessed `--sunken` segmented tracks with elevated `--surface` active capsules and `aria-pressed` / `aria-controls` / `aria-labelledby` wiring (`#network-view-panel`).
  - Added deterministic `FIX`-computed `.metric-bar` micro-bars inside `UI.Metric`.
- **Interactive SVG Charts, Edge Highlights & Compositor Choreography — FASE C (`e5d1f8f`, `16d4229`):**
  - Added hover + keyboard-operable `.chart-hit` (`role="button"` inside `<svg role="group">`) vertical crosshair + floating `.chart-tip` (`Escape` dismissible, `.bad` color contrast & narrow wrap) on `trend()`.
  - Made `distribution()` band bars 1-click `.dist-btn` filter controls with persistent `id="dist-band-*"` focus retention.
  - Added `network()` SVG connected-edge focus (`.edge-hot`/`.edge-dim`) on selection, pointer hover, and keyboard `focusin`/`focusout`.
  - Added compositor-only route stagger choreography (`cardEnter` `<=84ms` KPI stagger + `45ms` bento reveal), button `:active` `scale(0.985)`, and dialog pop/slide easing while respecting `body.reduced-motion` and `@media (prefers-reduced-motion: reduce)`.
- **Mobile Bottom Sheet & Coarse Touch Hardening — FASE D + Hardening (`4a75a47`, `16d4229`):**
  - Added `@media (max-width: 767px)` `.overlay:not(.center) .dialog` bottom-sheet slide-up (`slideSheetUp` + `env(safe-area-inset-bottom)`), mobile full-width wrapping `.chipbar`, subtle table row left-accent hover highlight, restored `.banner`/`.banner.warn`/`.banner.bad` CSS rules, hoisted `hideChartTip`/`showChartTip`/`setGraphFocus`, moved `#command-empty` outside `role="listbox"`, and expanded `@media (pointer: coarse)` specificity.

### Verification Evidence (`v1.2-carbon`)
- **Automated (`16d4229`):** [`scripts/verify/verify-v12-carbon.js`](scripts/verify/verify-v12-carbon.js) (`864` renders + `.banner`/morph/`role="group"`/`dist-band-HIGH`/Side Inspector/security assertions) & [`scripts/verify/verify-prototypes.js`](scripts/verify/verify-prototypes.js) -> **PASS**.
- **Independent Reviewers (`16d4229`):** `code-reviewer` (`9693bdb6`) -> **`APPROVE`** (`0/0/0`); `ux-engineer` (`45b084a5`) -> **`APPROVED`** (`WCAG 2.2 AA PASS`, `0` S1/S2/S3, `1` S4 `.ctxmenu` cascade nit).
- **Live Chrome DevTools (`38d35bdf` @ `4a75a47`):** Lighthouse `snapshot` **Accessibility `100/100`** & **Best Practices `100/100`** (Dark & Light), Bento 12-col + `.chart-tip` + `.dist-btn` + Live Side Inspector + Flows 1–3 (`5`/`6` clicks Alert triage, `2` clicks High-risk, `16/16 STOPPED`), `18/18` views, `517.5px` bottom-sheet verification; `.mp4` & JSON archived in [`CHROME_VERIFICATION_REPORT_V12.md`](docs/design/prototypes/after/CHROME_VERIFICATION_REPORT_V12.md) (*disclosure:* post-hardening Chrome reconnect on `16d4229` hit `DevToolsActivePort` `BLOCKED` after server restart).

---

## [1.1-carbon] — 2026-12-05

Enhanced [`FRAUDSHIELD_v1.0_P_CARBON_RISK_TERMINAL.html`](docs/design/prototypes/FRAUDSHIELD_v1.0_P_CARBON_RISK_TERMINAL.html) into single-file offline production-grade [`FRAUDSHIELD_v1.1_P_CARBON_RISK_TERMINAL.html`](docs/design/prototypes/FRAUDSHIELD_v1.1_P_CARBON_RISK_TERMINAL.html) across FASE 1–7 plus post-review hardening (`8` commits, baseline `FIX` dataset, `rolePerm`, `18` views, `esc()`, and `csvCell()` preserved).

### Mapped Changes by Evaluation Rubric Criterion

- **Task Usability (`15%`) & Hierarchy / Density (`10%`) — FASE 2, FASE 3 (`a696a06`, `4192a0c`, `a1d783f`):**
  - Replaced full `#app.innerHTML` wipes with persistent shell mounting (`mountShell`) + keyed region reconciliation (`patchWorkspace`, `reconcileNode`, `syncKeyedTbody`, `syncNavigation`), preserving focus, `<details open>`, table/nav scroll offsets, and form drafts across renders.
  - Reordered primary navigation by operator workflow (`Overview`, `Transactions`, `Alerts`, `Cases`, `Live`, `Network`, then analysis/admin/meta) and added progressive `<details class="disclosure">` for secondary sections.
  - Accelerated all 3 core operational flows beyond the `>= 30%` step-reduction target:
    - **Flow 1 (Triage Alert -> Close Case):** `9 -> 6` clicks (`-33.3%`) via Alerts `Triage` direct handoff, 1-click `Analyst` assignment pills, 1-click `Use observed signal note`, `Assign, Save & Submit` (`casequicksubmit`), and distinct checker approval.
    - **Flow 2 (High-Risk Search & Inspect):** `4 -> 2` clicks (`-50.0%`) via Overview `High+Critical` action (`#transactions?filter=high`), `High + Critical` quick chip, clickable sortable columns (`sortcol`), `j`/`k`/`Enter` row navigation, and URL `#hash` filter persistence (`buildHash`/`parseHash`).
    - **Flow 3 (Live Replay Execution):** `5 -> 3` clicks to `PAUSED_CAPACITY` and `10 -> 6` clicks for full `16/16` completion (`-40.0%`) via auto-start `Next event` / `Advance window` and immediate capacity readiness after approval.
  - Added batch Alert checkboxes + bulk `Acknowledge selected` with `10s` hover/focus-paused Undo toast + inline `Undo last ack`, density switch (`Compact`/`Comfy`), Command Palette (`Ctrl+K`) utility/search commands with auto-close, and `?` Keyboard Shortcuts modal.

- **Responsive Behavior (`10%`) — FASE 4 (`a1f5f79`, `a1d783f`):**
  - Added `@container (max-width: 460px)` split/panel stacking, fixed `.mobile-bottom` 5-tab navigation bar (`<= 767px`), `inert` sibling background containment when `#mobile-drawer` opens, sticky Column 1 horizontal scrolling (`561px–1279px`), stacked `.resp-table` mobile card rows (`<= 560px`) with `.mobile-select-all`, `@media (pointer: coarse)` `44×44` targets (`.checkcell`, controls), landscape compact header (`max-height: 500px`, `var(--head)`), and `<= 340px` (`400%` reflow) 1-column KPI grid.

- **Precision Finance Identity (`5%`) & Unified Component Fit (`5%`) — FASE 1 (`8219f3d`, `a1d783f`):**
  - Standardized 4pt spacing, fluid `clamp()` typography, z-index layers, elevation tokens, hairline `1px` borders, tabular monospace numerics, single blue action accent (`#2563eb` dark / `#1d4ed8` light), and strict risk-band semantic coloring (removed `.metric:nth-child` hardcoded risk colors in favor of `metric--good/warn/bad`).
  - Consolidated all `18` views onto a unified `UI.*` component library (`Button`, `IconButton`, `DisabledAction`, `Tag`, `Band`, `Panel`, `Metric`, `Field`, `Select`, `Tabs`, `Table`, `EmptyState`, `Skeleton`, `Dialog`, `Toast`) with explicit disabled/stale/error/403 states and standalone `403` panel isolation (`pol403` leaks eliminated).

- **Accessibility (`5%`, WCAG 2.2 AA Floor) & Native Feel (`Rasa Native`) — FASE 5, FASE 6 (`ddb461b`, `0ae2735`, `a1d783f`):**
  - Verified Dark & Light contrast (`>= 4.5:1` text, `>= 3.0:1` UI borders including `.chip` `--line-strong`), moved `#footer-slot` outside `<main>` (`contentinfo` landmark), `scroll-padding-bottom`, per-page `SCROLL_POS` restoration, `overscroll-behavior: contain`, `touch-action: manipulation`, `env(safe-area-inset-*)`, `prefers-color-scheme` + guarded `try/catch` storage, dismissible toast, and right-click `#ctx-menu` with focus return.
  - Added non-color SVG glyphs on every risk band, `#replay-live` `aria-live="polite"` announcements, roving tabindex + Arrow navigation on `UI.Tabs` (including `Network`), sidebar, context menu, and `Network` SVG `<g>` nodes, full Command Palette `combobox`/`listbox`/`activedescendant`, `ML Lab` accessible data table alternative, and `@media (forced-colors: active)` `.barline` borders.

- **Motion (`2%`) — FASE 7 (`56aaf5e`, `a1d783f`):**
  - Implemented compositor-only (`transform`/`opacity`) `140ms` route transitions (`document.startViewTransition` with synchronous `onCommitted` focus/scroll + fallback), metric delta count-ups (`<= 500ms`, `id-ID` comma-decimal and `/` fraction safe, `METRIC_RAFS` cleanup), initial trend `stroke-dashoffset` draw, distribution bar `scaleX` grow, `.live-banner-slot` sibling alignment for keyed replay row slide-in + single-iteration `CRITICAL` pulse, tab-hidden pulse pause, and `"Reduce motion / Kurangi gerakan"` toggle substituting instant `Δ`/outline/border indicators.

### Verification Evidence (`v1.1-carbon`)
- **Automated (`scripts/verify/`):** `node scripts/verify/verify-v11-carbon.js` (`864` renders + VM morph/negative security guards) & `node scripts/verify/verify-prototypes.js` -> **PASS**.
- **Independent Reviewers (`a1d783f`):** `code-reviewer` -> **`APPROVE`** (`0/0` blocking/should-fix); `ux-engineer` -> **`APPROVED`** (`WCAG 2.2 AA & UX Gate PASS`, `0` S1/S2/S3).
- **Live Chrome DevTools (`c691cdfa`):** Lighthouse `snapshot` **Accessibility `100/100`**, **Best Practices `100/100`** (Dark & Light), `18/18` screens, Flows 1–3 (`6`/`2`/`3–6` clicks), `id-ID` & `F` 403 checks; artifacts in [`docs/design/prototypes/after/`](docs/design/prototypes/after/CHROME_VERIFICATION_REPORT.md).

---

## [1.0-spec] — 2026-12-03 / 2026-12-04

### Verified Live & Polished (`G1` Chrome DevTools + Lighthouse `100/100` — `Carbon`, `Porcelain`, `Atlas`)
- Executed full live Google Chrome DevTools verification across all 3 remediated prototypes (`0` console errors, `UX-T01`–`UX-T05 PASS`, `1280×580` Atlas sidebar scroll, `768px` `/strategy` 1-column collapse, mobile drawer Tab trap + `Escape` focus restore, Porcelain dropdown `focusin` auto-close, `EN/ID` & `Dark/Light` parity; Windows Chrome clamped viewport width to `487.72–1673.70 CSS px`).
- Resolved live-caught accessibility & UX items across all 3 prototypes (`DEF-PRE-002`): fixed clean plain-text `aria-label` on mobile Search button, raised `.modnum` contrast to full `--muted` (`opacity:1`) + `aria-hidden="true"`, switched collapsed tablet `.navtext` to `.sr-only` CSS clipping (removing `label-content-name-mismatch`), preserved `#case-assignee` draft across note append, and disabled capacity extension CTA in `stale` state; confirmed **Lighthouse `Accessibility: 100/100` and `Best Practices: 100/100`** on `Carbon` (`1280px` & `768px`), `Porcelain`, and `Atlas` (`verify-prototypes.js` updated).

### Remediated (`G1` Pre-Selection `Opsi 1` — `DEF-UX-001`..`016` Across `Carbon`, `Porcelain`, `Atlas`)
- Executed independent `ux-engineer` code & accessibility audit across [`FRAUDSHIELD_v1.0_P_CARBON_RISK_TERMINAL.html`](docs/design/prototypes/FRAUDSHIELD_v1.0_P_CARBON_RISK_TERMINAL.html), [`FRAUDSHIELD_v1.0_P_PORCELAIN_ANALYTICS_STUDIO.html`](docs/design/prototypes/FRAUDSHIELD_v1.0_P_PORCELAIN_ANALYTICS_STUDIO.html), and [`FRAUDSHIELD_v1.0_P_ATLAS_INTELLIGENCE_WORKSPACE.html`](docs/design/prototypes/FRAUDSHIELD_v1.0_P_ATLAS_INTELLIGENCE_WORKSPACE.html), then remediated all `S2`/`S3`/`S4` defects (`DEF-PRE-002` in [`DEFECT_LOG.md`](docs/qa/DEFECT_LOG.md)): strict `rolePerm` + maker-checker enforcement, filtered Command Palette, persistent inline `role="alert"` / `aria-invalid` / `aria-describedby` form errors, mobile drawer DOM order/dialog/Tab trap with `.sidebar-head` selector alignment, `>=24×24` desktop & `44px` mobile touch targets, Atlas short-viewport `.navscroll` scroll + clamped `--flytop`, Porcelain `1920px` layout alignment + `focusin` dropdown closing, `.strategy-split` `<=900px` collapse, Carbon `Review desk` parity, `staleOps` guard, `WIRE` `0`-denom analytics row, single `<h1>`/`<main>`, Indonesian localization, and unique table `aria-label`s.
- Expanded [`scripts/verify/verify-prototypes.js`](scripts/verify/verify-prototypes.js) with VM & CSS regression guards and passed `ux-engineer` Round-2 review (`0` open `S1`/`S2` static defects; live Chrome browser check & owner rubric scoring pending).

### Closed (`G0b` Gate `PASS` — `P6` Live Pages `TC-37` & `P7` Cloud Teardown `TC-38`/`TC-39` — `Run FS-G0B-001`)
- Verified live GitHub Pages deployment run `#47292176315` (`success`, commit `12d1e26`): `https://adjiehf231.github.io/FRAUDSHIELD/` returned HTTP `200` (`FORBIDDEN=[]`, zero external calls) while the deleted Vercel preview returned HTTP `404` (`TC-37` / `AC11 PASS`).
- Verified permanent deletion of both temporary Supabase `fkopaemuwihdvkntjfiu` and Vercel `fraudshield-g0b-p3` via `supabase projects list` and `vercel projects ls`, `0` residual operational rows, and `$0.00` confirmed on both Supabase (`Free Plan`, `Spend cap is enabled`) and Vercel (`TC-38` / `AC01`–`AC12 PASS`, **`G0b PASS`** at `Rp0`; optional `AC-D1`/`AC-D2` deferred to `G4`/`G5`).

### Added (`G0b P5` `TC-31 PASS`, Pages SHA-256 Fix & Partial `P7` Teardown — `Run FS-G0B-001`)
- Executed owner-approved **`TC-31` (`30 × 5 = 150` warm batches, `150/150` committed, `0` failed)** on `dpl_5NdATSnmn6W4HuEiTR61Dk8Dyrno` (`sin1`) under `R03` `<= 1,000/day` hard cap (`409/1,000`): `min = 1530.83 ms`, `p50 = 1730.69 ms`, **`p95 = 1895.0 ms <= 2000.0 ms` (`PASS`)**, `max = 1910.46 ms`, saved in `E09/tc31-warm-30x5.csv` & `E09/raw-performance-resource.csv`; post-run DB cleanup confirmed `0` residual scopes/transactions and `AC04 PASS` in `E12`.
- Diagnosed GitHub Pages Actions failure (`#47286126918`: `actions/checkout@v4` unsupported on SHA-256 Git repos) and updated [`.github/workflows/pages-showcase.yml`](.github/workflows/pages-showcase.yml) to fetch [`docs/showcase/index.html`](docs/showcase/index.html) directly via `curl` into `_site/`.
- Executed partial `P7` teardown (`E13`): permanently deleted Supabase Free project `fkopaemuwihdvkntjfiu` (`SUPA_DEL_EXIT=0`, verified absent in `supabase projects list -o json`) and removed `.vercel/` + temporary local secret artifact; Vercel `fraudshield-g0b-p3` deletion awaits explicit human confirmation (`--confirm-name`).

### Added (`G0b P5`–`P7` Probes, Meter Reconciliation & Static Showcase — `Run FS-G0B-001`)
- Executed `TC-32`, `TC-33` (`>= 3x` cloud probes across all enabled ops: `POC-SCORE` `110.58 ms` `p50`, `API-010-5EV` `1772.62 ms` `p50`, `2525.37 ms` cloud cold, `0.872 ms` local inference `p95`, `503 DB_NOT_CONFIGURED` degraded check), `TC-34` envelope reconciliation (`14.77 MB` Supabase DB, `10.15 KB` / `<= 7.74 s` journey), and recorded `TC-35`/`TC-36` (`AC-D1`/`AC-D2`) deferrals in `E09`–`E10`; held `TC-31` `30×5` CSV re-run cleanly at `259 / 300` PLAN daily PoC events.
- Added zero-API, sanitized static PoC showcase [`docs/showcase/index.html`](docs/showcase/index.html) (`7,930` bytes) and GitHub Pages deployment workflow [`.github/workflows/pages-showcase.yml`](.github/workflows/pages-showcase.yml) (`TC-37` / `E11`), plus pre-teardown `E13` (`0` residual scopes/transactions) and draft `E12` gate summary.

### Added (`G0b P4` Bounded Cloud Security & Reliability Suite `TC-30` — `Run FS-G0B-001`)
- Fixed `pg8000` extended-query `SQLSTATE 42P18` error on optional `run_id` filter in [`app.py`](services/api/fraudshield_api/app.py) (`GET /api/v1/transactions`), added filtered + unfiltered regression assertions to [`test_g0b_p3_prep.py`](tests/integration/test_g0b_p3_prep.py), and redeployed preview **`dpl_5NdATSnmn6W4HuEiTR61Dk8Dyrno`** (`70.86 MB` `[sin1]`).
- Executed owner-authorized **`G0b P4` (`TC-30`, `Rp0`, `6 / 20` HTTP batches, `13 / 100` offered events)**: verified cloud bootstrap/idempotency/conflicts (`TC-08`), PostgREST schema denial (`404 PGRST205` / `406`, `TC-11`), cross-scope IDOR `404` & Supavisor `6543` unscoped RLS `0` rows (`TC-12`), case/bundle maker-checker & `SYSTEM` DB trigger (`TC-13`), warm-worker `>= 5s` polling `429` & `410 SESSION_EXPIRED` cutoff (`TC-14`/`20`), bounded 2-way cursor race `[200, 409]` & contiguous `[11..15]` (`TC-15`/`16`), `PAUSED_CAPACITY` & sandbox capacity extension (`TC-21`/`22`), PG17 crash/lease fencing & append-only triggers (`TC-17`/`23`), overrun settlement & `REPEATABLE READ` `40001` retry (`TC-24`/`27`), and clean FK-safe purge (`TC-28`, `0` residual scopes/transactions), recorded in `E05`–`E08`.

### Added (`G0b P3` Cloud Provisioning & `TC-29` Verification — `Run FS-G0B-001`)
- Refreshed `E01` free-tier meter snapshot and provisioned isolated Supabase Free project `fraudshield-g0b-p3` (`fkopaemuwihdvkntjfiu`, region `ap-southeast-1` Singapore, `Spend cap enabled` `$0`, `PostgreSQL 17.12`), bootstrapped `fs_api_role` (`NOBYPASSRLS`) + schemas, executed Alembic `0001`–`0004`, and verified `404 PGRST205` PostgREST schema isolation.
- Updated inline [`requirements.txt`](requirements.txt) for Vercel Python builder compatibility, pinned `regions: ["sin1"]` in [`vercel.json`](vercel.json) (removing path-mutating rewrites for FastAPI zero-config routing), added `.vercel/` to [`.gitignore`](.gitignore) & [`.vercelignore`](.vercelignore), and deployed SSO-protected preview `dpl_BBbVzhQfEX6P6VDDEE6staLC5aDL` (`Python 3.12`) with server-side encrypted env vars (`Supavisor :6543` + `pg8000` + `NullPool`).
- Verified **`TC-29 PASS` (`Rp0`)**: `/health` & `/api/v1/system/health` (`200 ok` in `sin1`), golden vectors `V01`–`V04` (`|Δz|=0.0`, `|Δp| <= 4.94e-8 <= 1e-6`, discrete exact), `422` input guards, and full live DB lifecycle (`/demo/sessions` -> `/replay/start` -> `/replay/batch` -> `/system/quota` -> `/terminate`) followed by `purge_scope_fk_safe`.

### Added (`G0b P3` Local Thin-DB & Vercel Preview Prep — `Run FS-G0B-001`)
- Implemented pure-Python `pg8000` + `NullPool` + Supavisor `sslmode` normalization & cross-driver `40001`/`40P01` SQLSTATE extraction in [`db.py`](services/api/fraudshield_api/db.py).
- Added minimal Vercel serverless preview entrypoint & bundle configuration: [`api/index.py`](api/index.py), [`vercel.json`](vercel.json), [`.vercelignore`](.vercelignore), [`requirements.txt`](requirements.txt), and CVE-clean [`requirements-p3-vercel.txt`](services/api/requirements-p3-vercel.txt) (`fastapi==0.165.0`, `starlette==1.10.0`, `pg8000==1.31.7`, `SQLAlchemy==2.0.51`, `xgboost-cpu==3.2.0`).
- Verified `207.03 MiB` unpacked Linux `cp312` wheels + `332.9 KiB` runtime source (`207.35 MiB` total `< 250 MB` Vercel limit), **`0` CVEs across `26` dependencies** via `pip-audit`, and [`tests/integration/test_g0b_p3_prep.py`](tests/integration/test_g0b_p3_prep.py) passing end-to-end against Docker Postgres 16.

### Added (`G0b P2` Local Postgres/PostgREST/FastAPI Slice — `Run FS-G0B-001`)
- Executed owner-authorized **`G0b P2` (`TC-08`–`TC-28`, `0%` cloud, `Rp0`)** against real local Docker **PostgreSQL 16 + PostgREST**:
  - [`infra/local/docker-compose.yml`](infra/local/docker-compose.yml) & [`infra/local/init/01-roles.sql`](infra/local/init/01-roles.sql): loopback Postgres `:5433` (`fs_api_role` `NOBYPASSRLS`) and PostgREST `:5434` (`api_public.health_info` only; `REVOKE ALL` on `fs_private` for browser/public roles).
  - [`migrations/versions/`](migrations/versions/0001_g0b_p2_core_schema.py) (`0001`–`0004`): canonical `fs_private` operational/ledger schema with parameterized `ctx_scope_id()`/`ctx_subject()`/`ctx_purpose()`, RLS policies, `chk_decisions_scored_unscored`, `enforce_human_scope_owner()`, `enforce_role_grant_guard()`, `enforce_approval_actor_guard()`, `enforce_active_pointer_pair()`, append-only immutability triggers (`0004`), seeded RBAC (`0002`), and `count_active_demo_sessions()` (`0003`).
  - [`services/api/fraudshield_api/`](services/api/fraudshield_api/app.py): `db.py` (`LockClass 1..7`, `set_config(..., true)`, `40001`/`40P01` retry), `security.py` (`API-005` bootstrap, `IS-06` RBAC/IDOR, FK-safe teardown), `accounting.py` (`IS-09`/`FSC-02` overrun/settlement/thresholds), `notifications.py` (`IS-10` revocation & `>=5s` poll guard), `replay_engine.py` (split-phase `API-010`, epoch leasing, `IS-07`/`08`/`14`, `API-008` capacity), and FastAPI [`app.py`](services/api/fraudshield_api/app.py).
  - [`tests/integration/test_g0b_p2_postgres.py`](tests/integration/test_g0b_p2_postgres.py): verified `47 passed` combined P1 + P2 (`21` P2 integration + `26` P1) after fixing all `security-engineer` (`0/4`) & `code-reviewer` (`6/4`) review findings.
  - Assessed `P3`–`P7` feasibility locally (`P1` isolated venv `202.58 MiB` + full `P2` deps leaves thin Vercel `< 250 MB` margin -> `P3` requires Linux thin-DB verification; `gh`/`vercel`/`supabase` CLIs missing and cloud accounts need `2FA`/free-slot verification).

### Added (`G0b P0` & `P1` Local Reference Path — `Run FS-G0B-001`)
- Executed owner-authorized **`G0b P0` (`E01`, `TC-01`–`TC-02`, `Rp0`)** provider meter/billing verification (`Vercel Hobby` `1M` invocations / `100 GB-Hrs` non-Fluid duration ceiling / `4h` Fluid CPU / `100 GB` transfer; `Supabase Free` `Spend cap enabled` / `$0.00` / `11` meters `< 1%`; `GitHub Free` `2,000 Actions min/mo` / Public Pages free) plus local host `initial E02` inventory (`0` cloud provisioning).
- Implemented local **`G0b P1` (`TC-03`–`TC-07`, `0` model training, `0%` cloud)** representative inference & verification slice:
  - [`packages/domain/`](packages/domain/fraudshield_domain/scoring.py) (`scoring.py`, `canonical.py` non-circular `FSC-03` hash & CAS guards, `R03 §14` tie-break priority)
  - [`packages/features/`](packages/features/fraudshield_features/as_of.py) (point-in-time `as-of` count, DST-safe UTC normalization, `float32` bounds & prohibited label quarantine)
  - [`services/api/`](services/api/fraudshield_serving/runtime.py) (`BundleRuntime`, fail-closed FastAPI [`app.py`](services/api/fraudshield_serving/app.py), locked serving dependencies [`requirements-serving.lock.txt`](services/api/requirements-serving.lock.txt) with `xgboost-cpu==3.2.0` measured at `189.64 MiB` / `198.85 MB` Linux `cp312` wheels)
  - [`artifacts/manifests/g0b_poc_two_tree_v1/`](artifacts/manifests/g0b_poc_two_tree_v1/manifest.json) (self-authored deterministic two-tree XGBoost JSON artifact without training)
  - [`scripts/verify/verify-p1-serving.py`](scripts/verify/verify-p1-serving.py), pure-stdlib independent [`tests/ml/oracle_reference.py`](tests/ml/oracle_reference.py), and [`tests/ml/test_g0b_p1_local.py`](tests/ml/test_g0b_p1_local.py) (`26 passed, 0 failed`).

### Added (`CR-FS-2026-003` — PRD, Delivery Roadmap, Extended Architecture, API Index, G1 Rubric & Memory Sync)
- Synchronized living project memory ([`docs/memory/PROJECT_STATE.md`](docs/memory/PROJECT_STATE.md), [`docs/memory/SESSION_HANDOFF.md`](docs/memory/SESSION_HANDOFF.md)) with SHA-256 Git repository history, 33 manual `.agents/rules/` agent definitions, and current `G0a PASS` / `G0b HOLD` / `G1 NOT STARTED` baseline.
- Extracted remaining canonical `MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md` and `UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md` specification indexes:
  - [`docs/product/PRD_FRAUDSHIELD_v1.0.md`](docs/product/PRD_FRAUDSHIELD_v1.0.md) (`R03 §03`, `§05`: 6 personas, 18 routes, `P0`/`P1`/`P2` release policy, `PS01`–`PS04`, `FR-P01`)
  - [`docs/governance/DELIVERY_ROADMAP.md`](docs/governance/DELIVERY_ROADMAP.md) (`R03 §39`: Phases 0–10, Milestones 1–3, `406–675` planning hours disclaimer, `G0a`–`G10` dependency graph)
  - [`docs/architecture/SYSTEM_ARCHITECTURE_OVERVIEW.md`](docs/architecture/SYSTEM_ARCHITECTURE_OVERVIEW.md) (`R03 §04`, `§16`–`§18`: C4 boundaries, Local Full 9 Kafka topics, Public `Rp0` + GitHub Pages fallback, Tx A/B lease recovery)
  - [`docs/architecture/SECURITY_AND_THREAT_MODEL.md`](docs/architecture/SECURITY_AND_THREAT_MODEL.md) (`R03 §29`–`§30`: roles `A/R/F/E/V` + `D`, permission matrices, `FSC-01` isolation, 12 core + 9 extended threats)
  - [`docs/architecture/ML_AND_MLOPS_ARCHITECTURE.md`](docs/architecture/ML_AND_MLOPS_ARCHITECTURE.md) (`R03 §25`–`§28`: 5-stage chronological splits, 3 label domains, `ML-G1`–`ML-G8`, `PSI`, `EL`/`EC`, `SHAP`, `FSC-03`)
  - [`docs/api/API_CONTRACT_INDEX.md`](docs/api/API_CONTRACT_INDEX.md) (`R03 §23`–`§24`: `/api/v1` endpoints `API-001`–`API-096`, error/retry codes, internal services `IS-01`–`IS-14`)
  - [`docs/design/G1_REVIEW_RUBRIC_TEMPLATE.md`](docs/design/G1_REVIEW_RUBRIC_TEMPLATE.md) (`UI_UX_MASTER_SPECIFICATION §12`–`§14`: 7-dimension `>= 90/100` scorecard & `UX-T01`–`UX-T05` unexecuted template)
- Cross-linked new artifacts across `README.md`, `docs/README.md`, `docs/api/README.md`, `docs/product/BRD_FRAUDSHIELD_v1.0.md`, `docs/governance/PROJECT_GOVERNANCE_AND_ROADMAP.md`, and `scripts/verify/verify-docs.js`.

### Added (`CR-FS-2026-002` — Enterprise Documentation & Antigravity Workspace Integration)
- Added master documentation navigation map at [`docs/README.md`](docs/README.md) aligning Blueprint `R03 §35` with `ai-orchestrator` 15 mandatory enterprise documents (`sdlc-playbook`).
- Added formal governance and planning extracts grounded strictly in `MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`:
  - [`docs/governance/PROJECT_GOVERNANCE_AND_ROADMAP.md`](docs/governance/PROJECT_GOVERNANCE_AND_ROADMAP.md) (RACI, Milestones 1–3, `G0a`–`G10` gate dependencies)
  - [`docs/governance/CHANGE_REQUEST_REGISTER.md`](docs/governance/CHANGE_REQUEST_REGISTER.md) (`CR-FS-2026-001`..`002`)
  - [`docs/governance/RISK_REGISTER.md`](docs/governance/RISK_REGISTER.md) (`RK01`–`RK26`)
  - [`docs/adr/README.md`](docs/adr/README.md) (`D01`–`D10`, `ADR-01`–`ADR-19`)
  - [`docs/product/BRD_FRAUDSHIELD_v1.0.md`](docs/product/BRD_FRAUDSHIELD_v1.0.md)
  - [`docs/product/SRS/SRS_FRAUDSHIELD_v1.0.md`](docs/product/SRS/SRS_FRAUDSHIELD_v1.0.md)
  - [`docs/design/NFR/NFR_SPECIFICATION_v1.0.md`](docs/design/NFR/NFR_SPECIFICATION_v1.0.md) (`NFR01`–`NFR22` & `§36` `Rp0` caps)
  - [`docs/architecture/DATA_DICTIONARY_AND_ERD_OVERVIEW.md`](docs/architecture/DATA_DICTIONARY_AND_ERD_OVERVIEW.md) (58 canonical tables overview)
  - [`docs/qa/MASTER_TEST_STRATEGY_AND_RTM.md`](docs/qa/MASTER_TEST_STRATEGY_AND_RTM.md) (`Q01`–`Q36` + 10 subcases & RTM)
  - [`docs/qa/DEFECT_LOG.md`](docs/qa/DEFECT_LOG.md)
  - Structured stage placeholders under [`docs/reports/README.md`](docs/reports/README.md) and [`docs/operations/README.md`](docs/operations/README.md)
- Added [`scripts/verify/sync-antigravity-rules.js`](scripts/verify/sync-antigravity-rules.js) and generated 33 `trigger: manual` rule files in `.agents/rules/` so all orchestrator/specialist roles can be `@rules:`-mentioned in Antigravity IDE with zero automatic token overhead.

### Added & Changed (`CR-FS-2026-001` — Project Setup, S2/D01 Closure & Pre-G1 Remediation)
- Initialized `R03 §35` directory layout (`apps/`, `services/`, `workers/`, `packages/`, `research/`, `infra/`, `migrations/`, `tests/`, `artifacts/`, `docs/`, `scripts/verify/`).
- Integrated `AI-MASTER-ORCHESTRATOR-DEVELOPMENT` (`0822520`) at `ai-orchestrator/` bound to `PROJECT_ID: FS`, initialized `docs/memory/` (`7` indexed entries), registered workspace checks in [`orchestrator-checks.json`](orchestrator-checks.json), and deployed Antigravity plugin `universal-orchestrator`.
- Published [`docs/adr/ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md`](docs/adr/ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md) and consolidated [`docs/qa/G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md`](docs/qa/G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md), closing missing source `S2` transparently and reconciling `D01` to self-authored two-tree artifact without training in `G0b P1`.
- Remediated all 3 pre-`G1` HTML prototypes (`Atlas`, `Carbon`, `Porcelain`) and `UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md` for WCAG AA light `--muted` contrast (`#556578`), focus preservation, canonical `R03 §15/§24` state enums, 44px mobile touch targets, role/state preview simulation, and formula-safe CSV export.
- Cleaned non-Antigravity host adapters from repository root so root keeps only Antigravity & Antigravity IDE entrypoints (`AGENTS.md`, `.agents/`).

---

## [1.0-R03] — 2026-12-02 (Frozen Specification Baseline)

- Completed controlled specification closure `FSC-01`–`FSC-05` (`FS-BP-001 v1.0 R03`, `G0a PASS` at specification level only; runtime `G0b`–`G10` unexecuted).
- Preserved historical remediation records `R01` (`30` audit findings, `ADR-01`–`ADR-08`) and `R02` (`20` audit findings, `ADR-09`–`ADR-14`, `14` internal services `IS-01`–`IS-14`, `Q25`–`Q36`).
