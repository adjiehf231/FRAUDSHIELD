# Chrome Verification & Technical Report — `FRAUDSHIELD v1.2` Carbon Precision Studio

- **Target Prototype:** [`FRAUDSHIELD_v1.2_P_CARBON_RISK_TERMINAL.html`](../FRAUDSHIELD_v1.2_P_CARBON_RISK_TERMINAL.html) (`main` @ `16d4229`; live Chrome & Lighthouse audit executed on `4a75a47` prior to `16d4229` hardening; baselines [`v1.0`](../FRAUDSHIELD_v1.0_P_CARBON_RISK_TERMINAL.html) @ `f2a51dd` and [`v1.1`](../FRAUDSHIELD_v1.1_P_CARBON_RISK_TERMINAL.html) @ `7a8cee0` preserved)
- **Automated Verification Harness (`16d4229`):** [`scripts/verify/verify-v12-carbon.js`](../../../../scripts/verify/verify-v12-carbon.js) (`864` matrix renders + `.banner` CSS + `role="group"` SVG + DOM morphing + Side Inspector step sync + `dist-btn` toggle + negative stale/role/403/maker-checker guards -> **PASS**) & [`scripts/verify/verify-prototypes.js`](../../../../scripts/verify/verify-prototypes.js) (**PASS**)
- **Independent Reviews (`16d4229`):**
  - `code-reviewer` (`9693bdb6`): **`APPROVE`** (`0` blocking, `0` should-fix, `0` nits; `[finding-01]`–`[finding-08]` closed)
  - `ux-engineer` (`45b084a5`): **`APPROVED` (`PASS`)** (WCAG 2.2 AA & UX Gate PASS; `0` S1, `0` S2, `0` S3, `1` non-blocking S4 cascade nit on `.ctxmenu button`)
- **Live Browser Agent (`4a75a47`):** `browser` (`38d35bdf`, Chrome DevTools MCP)
- **Archived Artifacts (`docs/design/prototypes/after/`):**
  - [`carbon_v12_flows.mp4`](carbon_v12_flows.mp4) (`1,549,660` bytes — Flows 1–3 Chrome screencast)
  - [`lighthouse-v12-dark.snapshot.json`](lighthouse-v12-dark.snapshot.json) (`117,844` bytes) & [`lighthouse-v12-light.snapshot.json`](lighthouse-v12-light.snapshot.json) (`117,834` bytes)

---

## 1. Bento Grid, Interactive Charts & Master-Detail Inspector (`38d35bdf` @ `4a75a47`)

| Area | Observed Live Result | Measured / Inspected Evidence |
|---|---|---|
| **12-Col Asymmetric `.bento`** | **PASS** | `grid-template-columns: repeat(12, minmax(0, 1fr))` at `1440×900` (`span-8` chart `722.752px`, `span-4` `.dist-btn` `334.951px`); `.filter-dock` & KPI `.metric-bar` (`3px`) cleanly aligned |
| **Interactive Trend Tooltip** | **PASS** | `Shift+Tab` to `.chart-hit` (`Orders 10–12`) opened `.chart-tip` cleanly (`"Order 10–12 · 3 events · 1 high"`, unclipped) |
| **1-Click Distribution Filter** | **PASS** | Clicking `.dist-btn` `HIGH 4 · 33.3%` navigated to `#overview?filter=HIGH` (`Processed events = 4`, `Estimated loss = IDR 22.92M`); `Reset` restored `#overview` |
| **Live Side Inspector (`#transactions` & `#alerts`)** | **PASS** | Default `inspector-pane` open on `1440×900`; `j` stepped live from `TX-A-0107` -> `TX-A-0104`; `Enter` opened `Transaction detail` modal & `Escape` restored focus; `Hide/Show inspector` toggled `expanded=false/true` cleanly |
| **Core Flows 1–3** | **PASS** | **Flow 1:** `5` clicks from `#alerts` (`6` incl. nav, vs `9` `v1.0` baseline) -> `CLOSED` (`v6`, Overview `Active cases` `4→3`); **Flow 2:** `2` clicks (`#transactions?filter=high`, `j`/`k`/`Enter`/`Escape`); **Flow 3:** `Advance window` -> `Next event` (`PAUSED CAPACITY`) -> `+2` -> `16/16 STOPPED` |
| **Network Edge Highlight & Tabs** | **PASS** | Hovered `DEV-A-07` (`edge-hot` / `edge-dim` active); segmented `UI.Tabs` toggled `Graph` ↔ `Accessible list` |
| **`Ctrl+K` Empty State & `Reduce motion` & `EN/ID` & `403`** | **PASS** | Query `"zzzzz"` cleared `aria-activedescendant`; `body.reduced-motion` verified `0s`; `ID` on `#live` rendered `IDR 18.100.000` (`0` `NaN`); `F · Analyst` `#policies` showed standalone `403 Access restricted`; all `18/18` screens rendered cleanly |

---

## 2. Lighthouse Audits (`snapshot` Mode, Desktop, `#overview?filter=high` @ `4a75a47`)

| Theme | Accessibility | Best Practices | SEO | Agentic Browsing | Passed / Failed Audits |
|---|---:|---:|---:|---:|---|
| Dark (`:root`) | **`100`** | **`100`** | `80` | `33` | `38` passed / `3` failed (`robots-txt`, `llms-txt`, `ard-schema` due to `file:///` origin; `0` Accessibility or Best Practices failures) |
| Light (`[data-theme="light"]`) | **`100`** | **`100`** | `80` | `33` | `38` passed / `3` failed (same `file:///` audits; `0` Accessibility or Best Practices failures) |

---

## 3. Responsive Viewport Verification & Mobile Bottom Sheet (`4a75a47`)

- **`1920×1080` (`1443.7px` `main` clamped by OS ~`1680px`):** Full `230px` sidebar + 12-col Bento + `368px` Live Inspector.
- **`1440×900` & `1280×800` (`main` `1036.68px`):** Full `230px` sidebar, master-detail split active (`>=1200px`).
- **`1024×768` (`main` `946.532px`) & `768×1024` (`main` `690.392px`):** Collapsed `64px` icon rail (`<=1279px`), `.master-detail` stacks cleanly below `1200px`.
- **`844×390` (Landscape, `main` `766.708px`):** `@media (max-height: 500px) and (max-width: 920px)` applied compact `48px` header & `padding-bottom: 60px`.
- **`390×844` / `360×800` (clamped by Windows Chrome to `517.544px` viewport / `502.632px` `main`):** Confirmed `@media (max-width: 767px)` **Native Bottom Sheet** (`section.dialog`: `width: 100%`, `border-radius: 12px 12px 0 0`, `border-top: 1px solid #5b7088`, `border-left: 0`, `max-height: 88dvh`, `.overlay:not(.center)` `align-items: flex-end`).

---

## 4. Honest Limitations & Re-Test Status

1. **Post-Hardening Chrome Spot-Check on `16d4229` (`BLOCKED` after server restart):** Full live Chrome + Lighthouse (`4a75a47`) ran before commit `16d4229`. After `16d4229` restored `.banner` CSS, changed `trend()` `<svg>` to `role="group"`, fixed `.chart-hit` `Escape` dismiss + hoisted `hideChartTip`, expanded `@media (pointer: coarse)`, and added `dist-band-*` IDs, reconnecting `chrome_devtools` MCP returned `BLOCKED` (`DevToolsActivePort` missing after MCP server restart). Instead, `16d4229` was verified via `verify-v12-carbon.js` (including `.banner` CSS + `role="group"` + VM runtime checks), `verify-prototypes.js`, `code-reviewer` (`APPROVE`), and `ux-engineer` (`APPROVED`).
2. **Lighthouse `snapshot` mode & MCP tool scope:** As in `v1.1`, `lighthouse_audit` ran in `snapshot` mode on `file:///` (Performance/CLS numeric trace metrics omitted), and Windows Chrome clamped narrowest width to `517.544px` (`<517px` mobile/360px/400% zoom verified statically via CSS rules).
3. **One residual non-blocking S4 nit (`45b084a5`):** `.ctxmenu button` (`min-height: 32px` at line 1691) overrides `@media (pointer: coarse)` `.ctxmenu button { min-height: 44px }` (line 1664) in source order (`32px >= 24px` WCAG AA compliant; desktop context-menu trigger).
