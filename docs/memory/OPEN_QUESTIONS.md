# Open Questions & Pending Authorizations — FRAUDSHIELD

## OQ-G0B-001 — Owner Execution Authorization (`P0`–`P7`) & Provider Account Inspection
- **Status:** Partially Authorized (`P0`–`P2` Executed Locally & `PASS`; `P3`–`P7` Staged Per Prerequisites; Overall `G0b` Remains `HOLD`)
- **Context:** Owner `adjiehf231` authorized `G0b P0` (`TC-01`–`TC-02`, `Rp0`, `2026-12-03T14:47+07:00`), `P1`, and `lanjut G0b P2-Dst`. `P0`–`P2` passed `100%` locally (`47/47` combined P1+P2 pytest against Docker PostgreSQL 16 + PostgREST `:5433/:5434`, `0%` cloud usage, `Rp0`). Cloud provisioning (`P3+`) remains blocked pending: (a) local CLI availability/auth (`gh`, `vercel`, `supabase` currently `MISSING`), (b) Vercel Hobby `2FA` & `Payment Method` confirmation from owner account, (c) Supabase `+ New project` free active-slot confirmation (`Spend cap enabled`), and (d) Linux `P3` thin-DB wheel build verification `< 250 MB` (`P1` serving venv alone is `202.58 MiB`).

## OQ-G0B-002 — Free-Tier Python Native Package & Realtime Revocation Feasibility (`D09`, `Q32`, `Q36`)
- **Status:** Verified Locally (`P1` `TC-03` & `P2` `TC-12`/`TC-14` `PASS`; `P3`–`P4` Cloud Allocation Pending `E08` Linux Measurement)
- **Context:** `P1` verified isolated `xgboost-cpu==3.2.0` (`scipy==1.17.0`, `numpy==2.3.5`, `fastapi==0.110.0`) at `202.58 MiB` (`212.42 MB` Windows; `189.64 MiB` / `198.85 MB` Linux `cp312-manylinux` wheels) & `57.18 MB` RSS. Adding full local `P2` deps (`sqlalchemy` `17.06 MiB`, `psycopg2-binary` `6.74 MiB`, `cryptography` `10.52 MiB`) leaves zero margin under Vercel's `250 MB` unzipped cap; therefore `P3` requires a thin-DB pure-Python driver split (`pg8000` + stdlib HS256 JWT without `cryptography`/`alembic`) measured on Linux `python:3.12-slim` before deploy. Local Supavisor-equivalent `set_config(..., true)` `SET LOCAL` pool safety (`TC-12`) and `ScopedNotificationBroker` immediate revocation vs `>= 5s` HTTP polling fallback (`TC-14`) passed `P2`; Supabase cloud telemetry/Supavisor live checks await `P3`–`P4`.

## OQ-UX-001 — G1 Prototype Selection (`P-01 Carbon` vs `P-02 Porcelain` vs `P-03 Atlas`)
- **Status:** Open (Pending `G0b PASS` + Rubric Review $\ge 90/100$)
- **Context:** Three interactive HTML prototypes exist under `docs/design/prototypes/`, with `P-03 Atlas` recommended in `R03 §34` but formally unselected until G1 evaluation.
