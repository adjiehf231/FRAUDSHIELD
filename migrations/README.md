# migrations

Alembic PostgreSQL 16 migrations for FRAUDSHIELD operational & governance schemas (`R03 §21, §22, §35`):
- **Implemented (`G0b P2`):**
  - `0001_g0b_p2_core`: Private schema `fs_private` operational, ledger, leasing, capacity, maker-checker, outbox/inbox, and audit tables with composite `(scope_id, id)` unique/FK guards, `NOBYPASSRLS` RLS policies (`fs_api_role`), revoked browser grants, and `FSC-01/02/03` enforcement triggers.
  - `0002_seed_rbac_g0b`: Deterministic canonical RBAC roles (`A/R/F/E/V/D`), operation permissions, singleton `BOOTSTRAP` system principal, and `DS-D` synthetic G0b model/feature catalog.
- **Deferred (`G2`):** Remaining non-G0b analytical/research/MLflow tables (`experiment_runs`, `pipeline_runs`, `quality_reports`, `drift_reports`, `explanations`, `entity_links`, `case_evidence`, `analyst_dispositions`, `scenario_runs`, `saved_views`, `kpi_snapshots`) remain gated for full `G2` migration expansion.
