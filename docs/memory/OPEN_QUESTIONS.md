# Open Questions & Pending Authorizations — FRAUDSHIELD

## OQ-G0B-001 — Owner Execution Authorization (`P0`–`P7`) & Provider Account Inspection
- **Status:** Partially Authorized (`P0`–`P2` + `P3` Local Prep `PASS`; `P3`–`P7` Cloud Execution Staged; Overall `G0b` Remains `HOLD`)
- **Context:** Owner `adjiehf231` authorized `G0b P0`, `P1`, `P2-Dst`, and **`Opsi A` (`P3` local prep & Linux thin-DB verification)**. Owner confirmed Vercel Hobby & Supabase Free slots remain available (`2026-12-03T19:36+07:00`). Linux `cp312` thin-DB wheel sizing (`207.03 MiB` wheels + `332.9 KiB` source = `207.35 MiB < 238.4 MiB`), `pip-audit` (`0` CVEs across `26` deps), and `pg8000 + NullPool` integration tests passed locally (`0%` cloud). Cloud provisioning (`P3+`) now awaits only: (a) Vercel `2FA` + `npx vercel login` / `npx supabase login` (or GitHub push + Vercel/Supabase dashboard setup), and (b) explicit owner GO for cloud `P3` (`TC-29`, `Rp0`).

## OQ-G0B-002 — Free-Tier Python Native Package & Realtime Revocation Feasibility (`D09`, `Q32`, `Q36`)
- **Status:** Verified Locally (`P1` `TC-03`, `P2` `TC-12`/`TC-14`, & `P3` Linux Wheel Prep `PASS`; Live Cloud Telemetry Pending `P3`–`P4`)
- **Context:** Verified `services/api/requirements-p3-vercel.txt` (`xgboost-cpu==3.2.0`, `scipy==1.17.0`, `numpy==2.3.5`, `pg8000==1.31.7`, `SQLAlchemy==2.0.51`, CVE-patched `fastapi==0.165.0`, `starlette==1.10.0`) totals **`207.03 MiB` (`217.09 MB` decimal)** unpacked on Linux `cp312-manylinux_2_28_x86_64` with `0` CVEs (`pip-audit`) and full `pg8000` + `NullPool` parity against Postgres 16. Local Supavisor-equivalent `set_config(..., true)` `SET LOCAL` pool safety (`TC-12`), `pg8000` `SQLSTATE 40001` retry extraction, and `ScopedNotificationBroker` revocation (`TC-14`) passed; live Supabase Supavisor/Realtime checks await `P3`–`P4`.

## OQ-UX-001 — G1 Prototype Selection (`P-01 Carbon` vs `P-02 Porcelain` vs `P-03 Atlas`)
- **Status:** Open (Pending `G0b PASS` + Rubric Review $\ge 90/100$)
- **Context:** Three interactive HTML prototypes exist under `docs/design/prototypes/`, with `P-03 Atlas` recommended in `R03 §34` but formally unselected until G1 evaluation.
