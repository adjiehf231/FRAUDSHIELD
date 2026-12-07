"""Complete remaining 11 canonical tables (58/58) with strict RLS & fs_api_role grants for Gate G2.

Revision ID: 0005_g2_complete_58_tables
Revises: 0004_append_only_hardening
Create Date: 2026-12-07
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0005_g2_complete_58_tables"
down_revision: Union[str, Sequence[str], None] = "0004_append_only_hardening"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_SCOPED_NEW_TABLES = (
    "entity_links",
    "explanations",
    "case_evidence",
    "analyst_dispositions",
    "drift_reports",
    "scenario_runs",
    "saved_views",
    "kpi_snapshots",
)

_OPTIONAL_SCOPE_NEW_TABLES = (
    "experiment_runs",
    "pipeline_runs",
)

_ALL_NEW_TABLES = _SCOPED_NEW_TABLES + _OPTIONAL_SCOPE_NEW_TABLES + ("quality_reports",)


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE fs_private.entity_links (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE CASCADE,
            src_entity_id uuid NOT NULL REFERENCES fs_private.entities(id) ON DELETE CASCADE,
            dst_entity_id uuid NOT NULL REFERENCES fs_private.entities(id) ON DELETE CASCADE,
            link_type varchar(48) NOT NULL,
            tx_id uuid REFERENCES fs_private.transactions(id) ON DELETE SET NULL,
            observed_at timestamptz NOT NULL DEFAULT now(),
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX idx_entity_links_scope ON fs_private.entity_links(scope_id, observed_at DESC);

        CREATE TABLE fs_private.explanations (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE CASCADE,
            decision_id uuid NOT NULL REFERENCES fs_private.decisions(id) ON DELETE CASCADE,
            method varchar(32) NOT NULL DEFAULT 'ADDITIVE_MARGIN',
            base_margin numeric(12, 6) NOT NULL DEFAULT 0,
            calibrated_p numeric(8, 6),
            contributions jsonb NOT NULL DEFAULT '[]'::jsonb,
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX idx_explanations_scope_dec ON fs_private.explanations(scope_id, decision_id);

        CREATE TABLE fs_private.case_evidence (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE CASCADE,
            case_id uuid NOT NULL REFERENCES fs_private.cases(id) ON DELETE CASCADE,
            revision_no integer NOT NULL DEFAULT 1 CHECK (revision_no >= 1),
            evidence_type varchar(40) NOT NULL DEFAULT 'OBSERVATION',
            note text NOT NULL,
            artifact_ref varchar(255),
            created_by uuid NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX idx_case_evidence_scope_case ON fs_private.case_evidence(scope_id, case_id);

        CREATE TABLE fs_private.analyst_dispositions (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE CASCADE,
            tx_id uuid NOT NULL REFERENCES fs_private.transactions(id) ON DELETE CASCADE,
            case_id uuid REFERENCES fs_private.cases(id) ON DELETE SET NULL,
            disposition varchar(32) NOT NULL,
            reason_code varchar(64) NOT NULL,
            actor_subject uuid NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX idx_analyst_disp_scope_tx ON fs_private.analyst_dispositions(scope_id, tx_id);

        CREATE TABLE fs_private.experiment_runs (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            scope_id uuid REFERENCES fs_private.scopes(id) ON DELETE CASCADE,
            dataset_version_id uuid REFERENCES fs_private.dataset_versions(id) ON DELETE SET NULL,
            candidate_name varchar(80) NOT NULL,
            status varchar(32) NOT NULL DEFAULT 'NOT_RUN',
            metrics jsonb NOT NULL DEFAULT '{}'::jsonb,
            report_hash char(64),
            created_at timestamptz NOT NULL DEFAULT now()
        );

        CREATE TABLE fs_private.pipeline_runs (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            scope_id uuid REFERENCES fs_private.scopes(id) ON DELETE CASCADE,
            dataset_version_id uuid REFERENCES fs_private.dataset_versions(id) ON DELETE SET NULL,
            stage varchar(48) NOT NULL,
            status varchar(32) NOT NULL,
            row_count integer NOT NULL DEFAULT 0 CHECK (row_count >= 0),
            reject_count integer NOT NULL DEFAULT 0 CHECK (reject_count >= 0),
            started_at timestamptz NOT NULL DEFAULT now(),
            finished_at timestamptz
        );

        CREATE TABLE fs_private.quality_reports (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            pipeline_run_id uuid NOT NULL REFERENCES fs_private.pipeline_runs(id) ON DELETE CASCADE,
            check_name varchar(80) NOT NULL,
            status varchar(32) NOT NULL,
            detail jsonb NOT NULL DEFAULT '{}'::jsonb,
            created_at timestamptz NOT NULL DEFAULT now()
        );

        CREATE TABLE fs_private.drift_reports (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE CASCADE,
            model_version_id uuid REFERENCES fs_private.model_versions(id) ON DELETE SET NULL,
            window_label varchar(64) NOT NULL,
            psi_score numeric(10, 6),
            status varchar(32) NOT NULL DEFAULT 'UNAVAILABLE',
            created_at timestamptz NOT NULL DEFAULT now()
        );

        CREATE TABLE fs_private.scenario_runs (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE CASCADE,
            threshold integer NOT NULL CHECK (threshold BETWEEN 0 AND 100),
            k_limit integer NOT NULL CHECK (k_limit >= 0),
            lgf numeric(5, 4) NOT NULL CHECK (lgf >= 0 AND lgf <= 1),
            review_cost numeric(18, 2) NOT NULL CHECK (review_cost >= 0),
            prevention numeric(5, 4) NOT NULL CHECK (prevention >= 0 AND prevention <= 1),
            mode varchar(24) NOT NULL DEFAULT 'online',
            result jsonb NOT NULL DEFAULT '{}'::jsonb,
            created_at timestamptz NOT NULL DEFAULT now()
        );

        CREATE TABLE fs_private.saved_views (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE CASCADE,
            owner_subject uuid NOT NULL,
            page_key varchar(48) NOT NULL,
            name varchar(120) NOT NULL,
            filter_state jsonb NOT NULL DEFAULT '{}'::jsonb,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX idx_saved_views_scope ON fs_private.saved_views(scope_id, page_key);

        CREATE TABLE fs_private.kpi_snapshots (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE CASCADE,
            run_id uuid REFERENCES fs_private.replay_runs(id) ON DELETE SET NULL,
            period_label varchar(64) NOT NULL,
            metrics jsonb NOT NULL DEFAULT '{}'::jsonb,
            created_at timestamptz NOT NULL DEFAULT now()
        );
        """
    )

    for tbl in _ALL_NEW_TABLES:
        op.execute(
            f"""
            GRANT SELECT, INSERT, UPDATE, DELETE ON fs_private.{tbl} TO fs_api_role;
            ALTER TABLE fs_private.{tbl} ENABLE ROW LEVEL SECURITY;
            ALTER TABLE fs_private.{tbl} FORCE ROW LEVEL SECURITY;
            """
        )

    for tbl in _SCOPED_NEW_TABLES:
        op.execute(
            f"""
            CREATE POLICY pol_{tbl}_scoped ON fs_private.{tbl}
                FOR ALL TO fs_api_role
                USING (
                    fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                    OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id())
                )
                WITH CHECK (
                    fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                    OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id())
                );
            """
        )

    for tbl in _OPTIONAL_SCOPE_NEW_TABLES:
        op.execute(
            f"""
            CREATE POLICY pol_{tbl}_rw ON fs_private.{tbl}
                FOR ALL TO fs_api_role
                USING (
                    fs_private.ctx_purpose() IN ('SYSTEM_CLEANUP', 'GLOBAL_SETTLEMENT')
                    OR (fs_private.ctx_purpose() = 'SCOPED_API' AND (scope_id = fs_private.ctx_scope_id() OR scope_id IS NULL))
                )
                WITH CHECK (
                    fs_private.ctx_purpose() IN ('SYSTEM_CLEANUP', 'GLOBAL_SETTLEMENT')
                    OR (fs_private.ctx_purpose() = 'SCOPED_API' AND (scope_id = fs_private.ctx_scope_id() OR scope_id IS NULL))
                );
            """
        )

    op.execute(
        """
        CREATE POLICY pol_quality_reports_rw ON fs_private.quality_reports
            FOR ALL TO fs_api_role
            USING (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR EXISTS (
                    SELECT 1 FROM fs_private.pipeline_runs pr
                     WHERE pr.id = pipeline_run_id
                       AND (pr.scope_id = fs_private.ctx_scope_id() OR pr.scope_id IS NULL)
                )
            )
            WITH CHECK (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR EXISTS (
                    SELECT 1 FROM fs_private.pipeline_runs pr
                     WHERE pr.id = pipeline_run_id
                       AND (pr.scope_id = fs_private.ctx_scope_id() OR pr.scope_id IS NULL)
                )
            );
        """
    )


def downgrade() -> None:
    for tbl in reversed(_ALL_NEW_TABLES):
        op.execute(f"DROP TABLE IF EXISTS fs_private.{tbl} CASCADE;")
