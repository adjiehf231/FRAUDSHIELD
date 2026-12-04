# Open Questions & Pending Authorizations — FRAUDSHIELD

## OQ-G0B-001 — Owner Execution Authorization (`P0`–`P7`) & Provider Account Inspection
- **Status:** Closed (`G0b PASS` at `Rp0` / `$0.00`, `2026-12-04`)
- **Context:** Full `P0`–`P7` (`TC-01`–`TC-34`, `TC-37`–`TC-39`) completed at `Rp0`: native two-tree inference `|Δp| <= 4.94e-8`, cloud `TC-31` `30×5` `p95 = 1895.0 ms <= 2000 ms`, GitHub Pages run `#47292176315` `success` (`HTTP 200`, `FORBIDDEN=[]`, deleted Vercel preview `HTTP 404`), temporary Supabase `fkopaemuwihdvkntjfiu` & Vercel `fraudshield-g0b-p3` permanently deleted (`0` residual rows), and both Supabase (`Spend cap is enabled`, `$0.00`) & Vercel confirmed at `$0.00`. Optional diagnostics `TC-35`/`36` (`AC-D1`/`AC-D2`) deferred to `G4`/`G5`.

## OQ-G0B-002 — Free-Tier Python Native Package & Realtime Revocation Feasibility (`D09`, `Q32`, `Q36`)
- **Status:** Verified in Cloud `P3` & `P4` (`TC-29`/`TC-30 PASS`; In-Process Polling Caveat Documented for Multi-Instance `G2+`)
- **Context:** Verified `requirements.txt` (`26` deps, `0` CVEs) packs to **`70.86 MB`** in Vercel `sin1`, passes `V01`–`V04` (`|Δp| <= 4.94e-8`), enforces `404 PGRST205` & `406` PostgREST schema denial, passes 2-way cursor race `[200, 409]`, cross-scope IDOR denial (`404`), `PAUSED_CAPACITY`, crash/lease fencing, append-only SQL triggers, overrun settlement, and real Supabase PG17 `SQLSTATE 40001` collision retry over `pg8000` + `NullPool` + Supavisor `6543`. Single warm instance enforced `429 Retry-After: 5` on polling fallback; note `ScopedNotificationBroker` is in-process, so horizontal multi-instance polling/realtime revocation requires shared DB/Supabase Realtime persistence before `G2+` multi-instance scaling.

## OQ-UX-001 — G1 Prototype Selection (`P-01 Carbon` vs `P-02 Porcelain` vs `P-03 Atlas`)
- **Status:** Open (Pre-`G1` `DEF-UX-001`..`016` S2/S3 Remediation Verified Clean by `ux-engineer`; Awaiting Live Chrome Check / Human Rubric Scoring $\ge 90/100$)
- **Context:** All `8` initial `S2` findings + `2` round-1 CSS regressions (`DEF-UX-014`/`015`) + key `S3`/`S4` parity/localization gaps across `P-01 Carbon`, `P-02 Porcelain`, and `P-03 Atlas` have been fixed cleanly (`0` open `S1`/`S2` code/CSS defects per `ux-engineer` round-2 sign-off and expanded `scripts/verify/verify-prototypes.js`). Pending before formal `G1` close: live Chrome browser verification (`320–1920px`, `200%`/`400%` zoom, `UX-T01`–`UX-T05`, blocked earlier because `DevToolsActivePort` was unavailable) and owner rubric scoring/concept choice (`D-UX03`).
