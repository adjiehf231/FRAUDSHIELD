# Open Questions & Pending Authorizations — FRAUDSHIELD

## OQ-G0B-001 — Owner Execution Authorization (`P0`–`P7`) & Provider Account Inspection
- **Status:** Nearly Complete (`P0`–`P5` `PASS`; `P6` Static Showcase Verified & SHA-256 Workflow Fixed Pending Push; `P7` Supabase Deleted, Vercel Confirmation & Final `$0.00` Sign-Off Pending)
- **Context:** Under `Opsi A`, `TC-31` (`30×5 = 150` committed, `p50=1730.69ms`, `p95=1895.0ms <= 2000ms`, `409/1,000` R03 daily hard cap, `0` residual DB rows) passed, Supabase `fkopaemuwihdvkntjfiu` was permanently deleted (`SUPA_DEL_EXIT=0`), `.vercel/` & `p3_secrets.json` were removed, and `has_pages=true` was verified (`#47286126918` failed on `actions/checkout@v4` SHA-256, fixed in `.github/workflows/pages-showcase.yml`). Remaining to close `G0b` (`TC-37`/`38`/`39`): (1) user `git push origin main` + live outage check at `https://adjiehf231.github.io/FRAUDSHIELD/`; (2) user approval/execution of `vercel project rm fraudshield-g0b-p3 --confirm-name fraudshield-g0b-p3` (`data.effects`: permanently deletes project and deployments); (3) final `$0.00` billing dashboard confirmation & `E12` sign-off.

## OQ-G0B-002 — Free-Tier Python Native Package & Realtime Revocation Feasibility (`D09`, `Q32`, `Q36`)
- **Status:** Verified in Cloud `P3` & `P4` (`TC-29`/`TC-30 PASS`; In-Process Polling Caveat Documented for Multi-Instance `G2+`)
- **Context:** Verified `requirements.txt` (`26` deps, `0` CVEs) packs to **`70.86 MB`** in Vercel `sin1`, passes `V01`–`V04` (`|Δp| <= 4.94e-8`), enforces `404 PGRST205` & `406` PostgREST schema denial, passes 2-way cursor race `[200, 409]`, cross-scope IDOR denial (`404`), `PAUSED_CAPACITY`, crash/lease fencing, append-only SQL triggers, overrun settlement, and real Supabase PG17 `SQLSTATE 40001` collision retry over `pg8000` + `NullPool` + Supavisor `6543`. Single warm instance enforced `429 Retry-After: 5` on polling fallback; note `ScopedNotificationBroker` is in-process, so horizontal multi-instance polling/realtime revocation requires shared DB/Supabase Realtime persistence before `G2+` multi-instance scaling.

## OQ-UX-001 — G1 Prototype Selection (`P-01 Carbon` vs `P-02 Porcelain` vs `P-03 Atlas`)
- **Status:** Open (Pending `G0b PASS` + Rubric Review $\ge 90/100$)
- **Context:** Three interactive HTML prototypes exist under `docs/design/prototypes/`, with `P-03 Atlas` recommended in `R03 §34` but formally unselected until G1 evaluation.
