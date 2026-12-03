# Open Questions & Pending Authorizations — FRAUDSHIELD

## OQ-G0B-001 — Owner Execution Authorization (`P0`–`P7`) & Provider Account Inspection
- **Status:** Partially Authorized (`P0` & `P1` Executed & `PASS`; `P2`–`P7` Staged Per Checkpoint; Overall `G0b` Remains `HOLD`)
- **Context:** Owner `adjiehf231` authorized `G0b P0` (`TC-01`–`TC-02`, `Rp0`, `2026-12-03T14:47+07:00`) and staged local continuation (`P1` `TC-03`–`TC-07`). `P0` passed (`Vercel Hobby`: `1M` invocations, `100 GB-Hrs` non-Fluid duration ceiling, `4h` Fluid CPU, `100 GB` transfer; `Supabase Free`: `Spend cap enabled`, `$0.00`, `11` meters `< 1%`; `GitHub Free`: `2,000 Actions min/mo`, Public Pages free) with `0` cloud provisioning. `P1` local reference passed (`TC-03`–`TC-07`, `26/26` pytest). Cloud provisioning (`P3+`) remains blocked until `P2` passes, `E01` freshness (`<= 24h`) is rechecked, Vercel `Payment Method`/`2FA` is inspected, and Supabase `+ New project` free active-slot headroom is confirmed.

## OQ-G0B-002 — Free-Tier Python Native Package & Realtime Revocation Feasibility (`D09`, `Q32`, `Q36`)
- **Status:** Partially Measured Locally (`P1` `TC-03` `PASS`; `P3`–`P4` Vercel/Supabase Live Evidence Pending)
- **Context:** `P1` verified isolated `xgboost-cpu==3.2.0` (`scipy==1.17.0`, `numpy==2.3.5`, `fastapi==0.110.0`) builds cleanly (`189.64 MiB` / `198.85 MB` Linux `cp312-manylinux` wheels `< 200 MB` `80%` guard; `56.29 MB` local RSS). Because `scipy` + `numpy` + `xgboost-cpu` occupy `~180.7 MiB` on Linux, `P3` cloud endpoints must keep DB access thin (HTTP/REST or separated function footprint). Supavisor `SET LOCAL` pooling (`Q32`) and Supabase Realtime revocation vs $\ge 5\text{s}$ polling (`Q36`) await `P2`–`P4`.

## OQ-UX-001 — G1 Prototype Selection (`P-01 Carbon` vs `P-02 Porcelain` vs `P-03 Atlas`)
- **Status:** Open (Pending `G0b PASS` + Rubric Review $\ge 90/100$)
- **Context:** Three interactive HTML prototypes exist under `docs/design/prototypes/`, with `P-03 Atlas` recommended in `R03 §34` but formally unselected until G1 evaluation.
