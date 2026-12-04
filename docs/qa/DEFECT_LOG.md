# Defect & Issue Tracker — FRAUDSHIELD v1.0

> **Authoritative Policies:** [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §38 (`line 2078`) & `ai-orchestrator` (`defect-lifecycle`, `sdlc-playbook` §6).
> **Current Status:** `0` open runtime or pre-`G1` `S1`/`S2` code/accessibility defects (`G0b` `PASS` at `Rp0`; all 3 `G1` prototypes pass `verify-prototypes.js`, `ux-engineer` round-2 audit, and live Google Chrome + Lighthouse `100/100` Accessibility & `100/100` Best Practices + `UX-T01`–`UX-T05`). Unclamped `<488px` mobile/`1920px` check (due to Windows Chrome DPI clamp), manual screen reader smoke, and moderated owner selection remain pending to close `G1`.

---

## 1. Severity Classification & Gate Blocking Policy

| Severity | Label | Definition in FRAUDSHIELD (`R03 §38` + `defect-lifecycle`) | Gate / SLA Impact |
|---|---|---|---|
| `S1` | **Blocker / Critical** | Cross-tenant / RLS / auth leak, lost/duplicated decision, temporal data/label leakage, misleading fabricated metrics, exposure to billable charges (`> Rp0`), or broken core primary workflow | **Hard release blocker** across `G0b`–`G10`; must resolve before progression |
| `S2` | **Major / High** | Significant functional deviation, missing contract validation, accessibility failure (`WCAG 2.2 AA`), or partial recovery edge flaw | **Release blocker** at `Orchestrator Gate 6` / `R03 G9`; fix before release sign-off |
| `S3` | **Minor / Medium** | Localized UI polish, non-blocking copy mismatch, bounded degraded cosmetic flaw | Track and fix or triage via CR |
| `S4` | **Cosmetic / Trivial** | Spacing, typography fine-tuning with no usability impact | Backlog |

**Defect Lifecycle (`R03 §38`):** `New` $\to$ `Triaged` $\to$ `In progress` $\to$ `Fixed` $\to$ `Retest` $\to$ `Closed` / `Reopened`.
Every `Fixed` -> `Closed` transition requires a **reproduction test / regression case bound in `tests/`** and executed retest output.

---

## 2. Active Open Defect Log

| Defect ID | Severity | Environment | Linked FR / Q / TC | Summary | Status | Owner |
|---|---|---|---|---|---|---|
| *(None)* | — | — | — | No open runtime or `S1`/`S2` defects; `G0b` `PASS` and all 3 `G1` prototypes verified in Chrome (`100/100` A11y & Best Practices, `UX-T01`–`UX-T05 PASS`), awaiting owner `G1` concept choice & rubric scoring. | — | — |

---

## 3. Closed Specification & Pre-`G1` Prototype Remediations (Historical)

| ID | Origin | Fix Summary | Verification Evidence | Status |
|---|---|---|---|---|
| `DEF-PRE-001` | Pre-`G1` UI/UX Audit | Light `--muted` text contrast (`#607083` measured `4.30:1` on `#E8EDF2` `--raised`, < `4.5:1` per [`UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md`](../design/UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md) line 104), loss of focus on `render()`, hardcoded non-canonical case/disposition labels, missing CSV formula neutralization, missing mobile `44px` touch target, and unimplemented role/state simulation across `Atlas`, `Carbon`, `Porcelain` prototypes. | Static pre-`G1` prototype verification defined in [`scripts/verify/verify-prototypes.js`](../../scripts/verify/verify-prototypes.js) (`#556578` `>= 4.5:1` contrast [`5.07:1` on `#E8EDF2`], 8 prototype UI tokens [`CREATED`, `ASSIGNED`, `INVESTIGATING`, `PENDING_APPROVAL`, `CONFIRMED_FRAUD`, `CONFIRMED_LEGITIMATE`, `INCONCLUSIVE`, `SUBMITTED`], 4 forbidden stale tokens, CSV escaping, focus helpers, `18x6x4x2` render VM). *Full runtime/DB enum verification deferred to `G2`–`G9`.* | **Closed (`CR-FS-2026-001` — Pre-`G1` Prototype Scope)** |
| `DEF-PRE-002` | `G1` Pre-Selection `ux-engineer` + Live Chrome Audit (`DEF-UX-001`..`016` + Lighthouse A11y) | Remediated `rolePerm` + maker-checker + filtered Command Palette + dynamic `/access` (`DEF-UX-001`), inline `role="alert"` / `aria-invalid` / `aria-describedby` (`DEF-UX-002`, `016`), mobile drawer DOM/dialog/Tab trap + `.sidebar-head` selector fix (`DEF-UX-003`, `014`), `>=24×24` desktop & `44px` mobile targets (`DEF-UX-004`), `restoreFocus` fallbacks (`DEF-UX-005`), Atlas `.navscroll` scroll + `--flytop` (`DEF-UX-006`), Porcelain `1440px` desktop alignment + `focusin` dropdown close (`DEF-UX-007`, `015`), `.strategy-split` `<=900px` collapse (`DEF-UX-008`), single `<h1>`/`<main>`, Carbon `Review desk`, `staleOps` lock, `WIRE` `0`-denom row, `ID` translations, unique table labels, plus Chrome-caught mobile Search `aria-label` (clean HTML template), Carbon `.modnum` full contrast (`opacity:1`) + `aria-hidden` + `.navtext` `.sr-only` collapsed-rail labeling, and `#case-assignee` draft preservation. | [`scripts/verify/verify-prototypes.js`](../../scripts/verify/verify-prototypes.js) + `ux-engineer` round-2 sign-off + live Google Chrome DevTools walkthrough (`UX-T01`–`UX-T05` PASS, `0` console errors) & Lighthouse (`100/100` Accessibility, `100/100` Best Practices, `0` `color-contrast` / `label-content-name-mismatch` on `Carbon`/`Porcelain`/`Atlas`; note Windows desktop Chrome clamped viewport width to `487.72–1673.70 CSS px`). | **Closed (`G1` Opsi 1 + Live Chrome Pre-Selection Scope)** |

---

## 4. Defect Filing & 5-Whys RCA Template

```markdown
### DEF-FS-<NNN> — <Short Title>
- **Severity / Priority:** S1/S2/S3/S4 | P0/P1/P2
- **Status:** New | Triaged | In progress | Fixed | Retest | Closed | Reopened
- **Environment & Revision:** Local / Public Rp0 | Git OID `<sha256>`
- **Linked Requirement / Test:** `FR*`, `Q*`, `TC-*`
- **Reproduction Steps:** 1... 2... 3...
- **Expected vs Actual:** ...
- **5-Whys Root Cause Analysis:** ...
- **Bound Regression Test & Retest Output:** `<test path>` + verbatim command output
```
