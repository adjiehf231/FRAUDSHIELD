# Gate `G1` Prototype Selection Rubric Template — FRAUDSHIELD v1.0

> **Authoritative Sources:** [`UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md`](UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md) §12–§14 (`lines 375–429`) & [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §34.
> **Gate Status:** **`PASS (Owner Conditional Sign-Off)`** (`2026-12-07`: Owner `adjiehf231` approved progression to `Phase 2 / G2` with `P-01 Carbon v1.4 Frosted Bento`; recorded single-reviewer score `69.5 / 100` preserved honestly, with UI/motion polish items deferred to pre-deploy `G9`/`G10`).

---

## 1. Candidate Prototypes (`docs/design/prototypes/`)

All 3 prototypes implement `18` screen contracts, `6` role permission previews (`D/F/R/E/A/V`), `EN`/`ID`, Carbon Dark / Porcelain Light themes, canonical state simulation, and pre-`G1` WCAG AA remediation (`DEF-PRE-001` static prototype script defined in `scripts/verify/verify-prototypes.js`):

| Candidate | Design Direction | Primary Strength | File Path |
|---|---|---|---|
| `P-01 Carbon Risk Terminal` (`v1.0` baseline / `v1.1` / `v1.2` / `v1.3` / `v1.4` Frosted Bento) | Compact vertical nav, 12-col asymmetric Bento, Live Side Inspector, unified `UI.*` component library, selective Liquid Glass & Frosted Bento (`v1.4`) | High-throughput analyst/triage density (`v1.4`: Frosted Bento + Ambient Slate + semi-solid data backing + `864` matrix renders PASS) | [`v1.0`](prototypes/FRAUDSHIELD_v1.0_P_CARBON_RISK_TERMINAL.html) · [`v1.2`](prototypes/FRAUDSHIELD_v1.2_P_CARBON_RISK_TERMINAL.html) · [`v1.3`](prototypes/FRAUDSHIELD_v1.3_P_CARBON_LIQUID_GLASS.html) · [`v1.4`](prototypes/FRAUDSHIELD_v1.4_P_CARBON_FROSTED_BENTO.html) · [`Audit v1.2`](prototypes/after/CHROME_VERIFICATION_REPORT_V12.md) |
| `P-02 Porcelain Analytics Studio` | Horizontal editorial chapter nav, spacious tables & charts | Executive/reviewer readability & storytelling | [`FRAUDSHIELD_v1.0_P_PORCELAIN_ANALYTICS_STUDIO.html`](prototypes/FRAUDSHIELD_v1.0_P_PORCELAIN_ANALYTICS_STUDIO.html) |
| `P-03 Atlas Intelligence Workspace` | Docked queue/evidence/inspector, resizable split pane (`R03` recommended, unselected) | Deep end-to-end investigation & contextual focus | [`FRAUDSHIELD_v1.0_P_ATLAS_INTELLIGENCE_WORKSPACE.html`](prototypes/FRAUDSHIELD_v1.0_P_ATLAS_INTELLIGENCE_WORKSPACE.html) |

---

## 2. Weighted Scoring Matrix (`Minimum Pass >= 90/100` & `0` Blocking Issues)

Formula (`UI_UX_MASTER_SPECIFICATION §14`): $\text{Score} = \sum (\text{Weight} \times \text{Rating} / 5)$ where each dimension rating is `0–5`.

| Dimension | Weight | Evaluation Criteria | `P-01 Carbon` (0–5) | `P-02 Porcelain` (0–5) | `P-03 Atlas` (0–5) |
|---|---:|---|---:|---:|---:|
| 1. Task Usability | `25%` | Completion across `UX-T01`–`UX-T05`, error recovery, efficiency (`PS01`: `>= 4/5` unassisted, median `<= 5 min`) | `3.5` | `TBD` | `TBD` |
| 2. Visual Hierarchy & Density | `20%` | Signal clarity, KPI scanability, spacing discipline | `3.5` | `TBD` | `TBD` |
| 3. Custom Identity | `15%` | Precision Finance identity; zero AI-slop templates or emoji icons | `3.5` | `TBD` | `TBD` |
| 4. Layout & Component Fit | `15%` | Route-specific affordances, valid disabled states, zero fake actions | `3.5` | `TBD` | `TBD` |
| 5. Accessibility (`WCAG 2.2 AA`) | `10%` | Full keyboard tab order, visible focus (`>= 3:1`), contrast (`>= 4.5:1`), non-color severity cues, `reduced-motion` | `3.5` | `TBD` | `TBD` |
| 6. Responsive Behavior | `10%` | Verified at `320, 360, 390, 768, 1024, 1280, 1440, 1920` CSS px (`0` body overflow), `200%` text zoom, `400%` reflow | `3.5` | `TBD` | `TBD` |
| 7. Motion & Interaction | `5%` | Purposeful transitions, zero decorative loops, focus retention | `3.0` | `TBD` | `TBD` |
| **Total Weighted Score (`0–100`)** | **`100%`** | **Gate Criterion: `>= 90.0` + Zero S1/S2 Functional or A11y Blockers** | **`69.5`** | **`TBD`** | **`TBD`** |

---

## 3. Shared Moderated Task Log (`UX-T01`–`UX-T05` — Fixture `UX-FS-001`)

| Task ID | Task Name | `P-01` Pass / Median (s) | `P-02` Pass / Median (s) | `P-03` Pass / Median (s) | Notes / Open Issues |
|---|---|---|---|---|---|
| `UX-T01` | Find high-risk transaction & preserve filter on back | `PASS (6s, v1.4 Chrome)` | `NOT RUN` | `NOT RUN` | `#transactions?filter=high` preserved (5 rows) |
| `UX-T02` | Inspect illustrative explanation & distinguish calibrated `p` | `PASS (4s, v1.4 Chrome)` | `NOT RUN` | `NOT RUN` | `z=2.752` waterfall vs `p=0.9400` distinct |
| `UX-T03` | Assign alert, attach evidence, submit disposition & inspect conflict/reopen | `PASS (8s, v1.4 Chrome)` | `NOT RUN` | `NOT RUN` | `AL-A-0107` → `CASE-A-302` → `PENDING APPROVAL (v3)` |
| `UX-T04` | Compare baseline vs candidate policy strategy & infeasible `K` state | `PASS (5s, v1.4 Chrome)` | `NOT RUN` | `NOT RUN` | `K=0` → `N/A` + infeasible warning banner |
| `UX-T05` | Inspect Model/ML report availability, provenance & static fallback path | `PASS (6s, v1.4 Chrome)` | `NOT RUN` | `NOT RUN` | `N/A` provenance + `About` evidence index |

---

## 4. `G1` Sign-Off Record (Archive Completed Copy in `docs/reports/` or `docs/design/`)

- **Provisional Pre-Selection Candidate (`2026-12-07`):** **`P-01 Carbon Frosted Bento (v1.4)`** selected by owner (`adjiehf231`) as the provisional `P-01` design direction (`verify-v14-carbon.js` `864` renders PASS; `ux-engineer` WCAG 2.2 AA `0` S1/S2; live Chrome DevTools `UX-T01`–`UX-T05` **5/5 PASS**, `0` console errors, `0` external requests, Dark/Light `1440×900` + mobile `390×844` verified: [`v14-overview-dark.png`](prototypes/after/v14-overview-dark.png), [`v14-overview-light.png`](prototypes/after/v14-overview-light.png), [`v14-mobile-390.png`](prototypes/after/v14-mobile-390.png)). Official numeric scores in Section 2 remain `TBD` until moderated human scoring occurs (`R03 §39` / `PS01`).
- **Selected Concept (`D-UX03`):** **`P-01 Carbon Frosted Bento (v1.4)`** (Owner conditional pass to unblock `Phase 2 / G2`; UI/motion polish deferred to pre-deploy `G9`/`G10`)
- **Reviewers (`>= 5` recommended, or limitation recorded):** `1 (Owner single-reviewer score by adjiehf231 + automated Chrome DevTools UX-T01..UX-T05 trial; sample limitation recorded per PS01)`
- **Blocking Accessibility / Functional Findings:** `0 S1/S2 open in v1.4 ux-engineer WCAG 2.2 AA audit + verify-v14-carbon.js (864 renders PASS) + live Chrome UX-T01..UX-T05 PASS`
- **Owner Final Approval (`adjiehf231`):** `PASS (Conditional — 69.5 / 100 recorded; pre-deploy polish tracked for G9/G10)` | **Date:** `2026-12-07`
