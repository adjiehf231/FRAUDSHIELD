# Open Questions & Pending Authorizations — FRAUDSHIELD

## OQ-G0B-001 — Owner Execution Authorization (`P0`–`P7`) & Provider Account Inspection
- **Status:** Partially Complete (`P0`–`P4` `PASS`; `P5` `TC-32`/`33`/`34` Verified, `TC-31` Held at `259/300` Daily Events; `P6` Static Artifact Ready; `P7` Held Pending `TC-31` & Pages Toggle)
- **Context:** On `2026-12-04` UTC (`259 / 300` PLAN daily PoC events used), `TC-32` (`2525.37 ms` cloud cold / `0.872 ms` local inf `p95`), `TC-33` (`>= 3x` probes across all `11` enabled ops, `API-010-5EV` `1772.62 ms` `p50`), `TC-34` (`7.74 s` / `10.15 KB` journey), `TC-35/36` deferrals, and `P6` static showcase ([`docs/showcase/index.html`](../../docs/showcase/index.html)) completed cleanly with `0` residual DB scopes/txs. Remaining before permanent `P7` deletion (`TC-38`/`39`): (1) owner decision to run `TC-31` (`30×5 = 150` CSV sample) either today under `R03 1,000/day` (`409/1,000`, `Rp0`) or after `2026-12-05T00:00Z` (`<= 300/day`); (2) owner enabling GitHub **Settings -> Pages -> Source: GitHub Actions** (`adjiehf231/FRAUDSHIELD`) + push; (3) permanent `P7` deletion of temporary `fraudshield-g0b-p3` & final billing screenshots.

## OQ-G0B-002 — Free-Tier Python Native Package & Realtime Revocation Feasibility (`D09`, `Q32`, `Q36`)
- **Status:** Verified in Cloud `P3` & `P4` (`TC-29`/`TC-30 PASS`; In-Process Polling Caveat Documented for Multi-Instance `G2+`)
- **Context:** Verified `requirements.txt` (`26` deps, `0` CVEs) packs to **`70.86 MB`** in Vercel `sin1`, passes `V01`–`V04` (`|Δp| <= 4.94e-8`), enforces `404 PGRST205` & `406` PostgREST schema denial, passes 2-way cursor race `[200, 409]`, cross-scope IDOR denial (`404`), `PAUSED_CAPACITY`, crash/lease fencing, append-only SQL triggers, overrun settlement, and real Supabase PG17 `SQLSTATE 40001` collision retry over `pg8000` + `NullPool` + Supavisor `6543`. Single warm instance enforced `429 Retry-After: 5` on polling fallback; note `ScopedNotificationBroker` is in-process, so horizontal multi-instance polling/realtime revocation requires shared DB/Supabase Realtime persistence before `G2+` multi-instance scaling.

## OQ-UX-001 — G1 Prototype Selection (`P-01 Carbon` vs `P-02 Porcelain` vs `P-03 Atlas`)
- **Status:** Open (Pending `G0b PASS` + Rubric Review $\ge 90/100$)
- **Context:** Three interactive HTML prototypes exist under `docs/design/prototypes/`, with `P-03 Atlas` recommended in `R03 §34` but formally unselected until G1 evaluation.
