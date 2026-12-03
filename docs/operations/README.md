# Deployment, Rollback & Operational Runbooks — FRAUDSHIELD v1.0

> **Authoritative Baseline:** [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §35, §36 & §37.
> **Current Status:** Specification-only (`G0b HOLD`, `G2`–`G10 PENDING`). Executable runbooks below will be authored strictly after `G0b` provider verification and `G2`–`G8` foundation/MLOps milestones.

---

## Planned Operational Documents (`sdlc-playbook` #12, #14 & `R03 §35–37`)

| Document | Target Gate | Required Scope |
|---|---|---|
| `COMPATIBILITY_AND_LICENSING.md` | `G0b` / `G2` | Pinned Node/Python/Postgres/model versions, SPDX license inventory, font/icon/Valkey attribution |
| `DEPLOYMENT_AND_ROLLBACK_RUNBOOK.md` | `G2` / `G5` / `G8` / `G10` | Local Docker Compose topology, Supabase migrations/RLS verification, Vercel Hobby / Render Free deploy, atomic bundle rollback (`Q33a`), GitHub Pages independent showcase |
| `OPERATIONAL_SOP.md` | `G5` / `G8` / `G10` | `Rp0` quota monitoring (`U < 0.8`), cold-start & Supabase pause handling, bounded `24h` public purge job, local encrypted DB backup & quarterly restore drill (`TN17`) |
