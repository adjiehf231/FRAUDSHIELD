# Open Questions & Pending Authorizations — FRAUDSHIELD

## OQ-G0B-001 — Owner Execution Authorization (`P0`–`P7`) & Provider Account Inspection
- **Status:** Partially Authorized (`P0`–`P3` `PASS` at `Rp0`; `P4`–`P7` Cloud Execution Staged; Overall `G0b` Remains `HOLD`)
- **Context:** Owner `adjiehf231` authorized `G0b P0`, `P1`, `P2-Dst`, `Opsi A`, and `GO P3 Cloud` (`Rp0`). Completed `P3` (`TC-29`): created isolated Supabase Free project `fraudshield-g0b-p3` (`fkopaemuwihdvkntjfiu`, `ap-southeast-1` Singapore; `ap-southeast-3` Jakarta unavailable on Supabase CLI), bootstrapped `fs_api_role` (`NOBYPASSRLS`) + Alembic `0001`–`0004`, deployed SSO-protected Vercel Hobby preview `dpl_BBbVzhQfEX6P6VDDEE6staLC5aDL` (`sin1`), and verified `/health`, `/api/v1/system/health`, `V01`–`V04` native parity (`|Δp| <= 4.94e-8 <= 1e-6`), and live DB lifecycle over Supavisor `6543`. Remaining: owner authorization for bounded `P4` (`TC-30`) through `P7` (`TC-39` teardown).

## OQ-G0B-002 — Free-Tier Python Native Package & Realtime Revocation Feasibility (`D09`, `Q32`, `Q36`)
- **Status:** Verified in Cloud `P3` for Native Inference & Supavisor `pg8000 + NullPool` (`TC-29 PASS`; `P4` Security/Realtime Cloud Checks Next)
- **Context:** Verified inline `requirements.txt` + `services/api/requirements-p3-vercel.txt` (`26` deps, `0` CVEs in `pip-audit`) builds cleanly on Vercel Python `3.12` (`7s` cached build), passes `V01`–`V04` parity (`|Δp| <= 4.94e-8`) in `sin1`, denies unexposed `fs_private` access on Supabase PostgREST (`404 PGRST205`), and completes `SET LOCAL` + `pg8000` + `NullPool` transactions via Supavisor `aws-1-ap-southeast-1.pooler.supabase.com:6543`. Live cloud Realtime/security suite (`TC-30`) remains for `P4`.

## OQ-UX-001 — G1 Prototype Selection (`P-01 Carbon` vs `P-02 Porcelain` vs `P-03 Atlas`)
- **Status:** Open (Pending `G0b PASS` + Rubric Review $\ge 90/100$)
- **Context:** Three interactive HTML prototypes exist under `docs/design/prototypes/`, with `P-03 Atlas` recommended in `R03 §34` but formally unselected until G1 evaluation.
