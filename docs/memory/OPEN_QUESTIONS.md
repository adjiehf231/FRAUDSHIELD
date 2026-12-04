# Open Questions & Pending Authorizations — FRAUDSHIELD

## OQ-G0B-001 — Owner Execution Authorization (`P0`–`P7`) & Provider Account Inspection
- **Status:** Partially Authorized (`P0`–`P4` `PASS` at `Rp0`; `P5`–`P7` Cloud Execution Staged; Overall `G0b` Remains `HOLD`)
- **Context:** Owner `adjiehf231` authorized `G0b P0`, `P1`, `P2-Dst`, `Opsi A`, `GO P3 Cloud`, and `GO P4 Cloud` (`Rp0`). Completed `P3` (`TC-29`) & `P4` (`TC-30`): bounded `6 / 20` cloud HTTP batches (`13 / 100` offered events) passed across Vercel Hobby (`dpl_5NdATSnmn6W4HuEiTR61Dk8Dyrno`, `70.86 MB` `[sin1]`) and Supabase Free (`fkopaemuwihdvkntjfiu`, `ap-southeast-1`), with `0` residual scopes/transactions after FK-safe cleanup. Remaining: owner authorization for `P5` (`TC-31`–`TC-34` latency & meter reconciliation), `P6` (`TC-37` static showcase), and `P7` (`TC-38`–`TC-39` teardown).

## OQ-G0B-002 — Free-Tier Python Native Package & Realtime Revocation Feasibility (`D09`, `Q32`, `Q36`)
- **Status:** Verified in Cloud `P3` & `P4` (`TC-29`/`TC-30 PASS`; In-Process Polling Caveat Documented for Multi-Instance `G2+`)
- **Context:** Verified `requirements.txt` (`26` deps, `0` CVEs) packs to **`70.86 MB`** in Vercel `sin1`, passes `V01`–`V04` (`|Δp| <= 4.94e-8`), enforces `404 PGRST205` & `406` PostgREST schema denial, passes 2-way cursor race `[200, 409]`, cross-scope IDOR denial (`404`), `PAUSED_CAPACITY`, crash/lease fencing, append-only SQL triggers, overrun settlement, and real Supabase PG17 `SQLSTATE 40001` collision retry over `pg8000` + `NullPool` + Supavisor `6543`. Single warm instance enforced `429 Retry-After: 5` on polling fallback; note `ScopedNotificationBroker` is in-process, so horizontal multi-instance polling/realtime revocation requires shared DB/Supabase Realtime persistence before `G2+` multi-instance scaling.

## OQ-UX-001 — G1 Prototype Selection (`P-01 Carbon` vs `P-02 Porcelain` vs `P-03 Atlas`)
- **Status:** Open (Pending `G0b PASS` + Rubric Review $\ge 90/100$)
- **Context:** Three interactive HTML prototypes exist under `docs/design/prototypes/`, with `P-03 Atlas` recommended in `R03 §34` but formally unselected until G1 evaluation.
