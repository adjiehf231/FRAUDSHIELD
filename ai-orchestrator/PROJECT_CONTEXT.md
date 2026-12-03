# Project Context Configuration — FRAUDSHIELD v1.0

> **Active Project Context:** Configures the Universal AI Master Orchestrator for **FRAUDSHIELD** (`FS-BP-001 R03`). Bindings below adapt orchestrator prompts, specialists, and adapters to FRAUDSHIELD's dual-environment (Local Full + Public Rp0) architecture and Precision Finance design system.

---

## 1. Project Metadata
- **Project Name (`${PROJECT_NAME}`):** "FRAUDSHIELD"
- **Project Identifier (`${PROJECT_ID}`):** "FS"
- **Primary Domain (`${PROJECT_DOMAIN}`):** "fraudshield.local"
- **Database Name (`${DB_NAME}`):** "fraudshield_db"
- **OpenRouter Model (`${OPENROUTER_MODEL}`):** `openrouter/auto`
- **Target Audience / Personas:** Fraud Analyst (F), Risk Manager (R), ML & Data Engineer (E), Administrator (A), Executive/Auditor (V), Constrained Demo Profile (D), Recruiter/Reviewer
- **Repository Type:** Dual-Stack Polyglot Monorepo (Next.js TypeScript Frontend + Python FastAPI Backend + ML Research)

---

## 2. Technology Stack Profile
- **Frontend Framework:** Next.js (App Router), React, TypeScript, Tailwind CSS + Custom Precision Finance Tokens, Radix Primitives, `next-intl` (EN default + ID), `next-themes` (Carbon dark / Porcelain light)
- **Data Visualization & UI Tooling:** ECharts, Cytoscape.js, TanStack Table/Virtual/Query, React Hook Form + Zod, Motion, `cmdk`, Lucide SVG Icons
- **Backend Authority:** Python FastAPI, Pydantic v2, SQLAlchemy, Alembic (`services/api/`), Shared Feature & Domain Packages (`packages/domain/`, `packages/features/`, `packages/contracts/`)
- **API Protocol:** REST `/api/v1` (`API-001`..`API-096`, 14 internal services `IS-01`..`IS-14`, `Idempotency-Key`, optimistic `expected_version`, keyset pagination)
- **Database & Storage:** PostgreSQL (58 canonical tables with `scope_id` composite foreign keys, `non-BYPASSRLS` backend role, transactional inbox/outbox), Supabase Auth/Postgres/Realtime (Public Rp0)
- **Streaming, Cache & MLOps (Local Full):** Kafka KRaft single-broker, Valkey/Redis-compatible derived cache, MLflow, Parquet, Polars/Pandas, DuckDB, Pandera, scikit-learn, XGBoost, LightGBM, SHAP, NetworkX
- **Public Zero-Cost Hosting:** Vercel Hobby (Frontend + bounded Python functions), Supabase Free, GitHub Pages (independent static fallback showcase), Render Free (conditional fallback only)
- **Verification & Quality Assurance:** Pytest, Vitest, Testing Library, Playwright + `@axe-core/playwright`, k6, OWASP ZAP, Trivy, Gitleaks

---

## 3. Directory Structure Mapping
- **Source Root (`${SRC_DIR}`):** `services/api`
- **Component Primitives (`${COMPONENTS_DIR}`):** `apps/web/src/components`
- **Domain/Feature Modules (`${MODULES_DIR}`):** `packages/domain`
- **Documentation Root (`${DOCS_DIR}`):** `docs`
- **Living Memory Root:** `docs/memory` (`PROJECT_STATE.md`, `DECISIONS.md`, `OPEN_QUESTIONS.md`, `HEURISTICS.md`)
- **Test Suites Root:** `tests` (`unit`, `integration`, `e2e`, `data`, `ml`, `load`)

---

## 4. Change Request & Blueprint Traceability Governance
- **CR Prefix (`${CR_PREFIX}`):** `CR-FS-` (e.g., `CR-FS-2026-001`)
- **Requirement Prefix:** `FR01`–`FR16` (64 parent FR, 96 API-linked child FR), `R01`–`R16`, `BR01`–`BR07`, `NFR01`–`NFR22`
- **Test Case Prefix:** `T01`–`T16`, `TN01`–`TN22`, `Q01`–`Q36` (+10 subcases), `TC-01`–`TC-39` (G0b)
- **Authoritative Baseline:** `docs/architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md` (`FS-BP-001 v1.0 R03`) + `docs/adr/`

---

## 5. UI/UX & Craft Preferences (Precision Finance / Anti-AI-Slop)
- **Design Aesthetic:** Precision Finance — Carbon Dark (`#0B1017` canvas / `#111923` surface / `#182330` elevated) & Porcelain Light (`#F4F6F8` canvas / `#FFFFFF` surface / `#E8EDF2` elevated)
- **Typography & Icons:** IBM Plex Sans (headings/tabular KPI), Inter (body/tables), IBM Plex Mono (IDs/logs); Local SVG Icons only (zero emoji icons)
- **Primary Accent Token:** `#2165E8` (Brand seed), Teal `#0D9488`, Amber `#D97706`, Red `#DC2626`, Neutral `#64748B`, ML `#7C6CB0`
- **Default Locale:** `en` (`en-US`) default + complete `id` (`id-ID`) bilingual parity
- **Accessibility & Responsive Gate:** WCAG 2.2 Level AA mandatory (`>= 4.5:1` normal text, `>= 3:1` controls/focus), `320–1920` CSS px fluid layouts, `prefers-reduced-motion` support, explicit `SCORED` / `UNSCORED` / `INVALID` / `PAUSED_CAPACITY` / `PAUSED_UNAVAILABLE` states

---

## 6. Regulatory, Privacy & Zero-Cost Boundaries
- **Simulation & Privacy Boundary:** Simulated-only financial fraud operations (`R01`, `R15`); zero real PAN, CVV, bank credentials, or real customer PII; zero regulatory/compliance certification claims
- **Authorization & Isolation:** API-first scoped authorization (`scope_id` composite FKs), `non-BYPASSRLS` backend role, private operational schema (no browser PostgREST reads/writes), distinct maker-checker (`R10`), typed `HUMAN` vs `SYSTEM` principals (`ADR-15`)
- **Zero-Cost Operational Guard (`R14`, `ADR-12`, `ADR-16`):** Strictly `Rp0` recurring service cost; atomic resource reservation & overrun settlement (`projected U >= 0.8` denies heavy admission with `429 RESOURCE_BUDGET_EXHAUSTED`); no automatic paid upgrades
