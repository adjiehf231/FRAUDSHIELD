"""Split experiment_runs, pipeline_runs, and quality_reports RLS into SELECT vs strict scoped write (Gate G9)."""

from typing import Sequence, Union

from alembic import op

revision: str = "0006_g9_rls_write_hardening"
down_revision: Union[str, Sequence[str], None] = "0005_g2_complete_58_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        DROP POLICY IF EXISTS pol_experiment_runs_rw ON fs_private.experiment_runs;
        CREATE POLICY pol_experiment_runs_select ON fs_private.experiment_runs
            FOR SELECT TO fs_api_role
            USING (
                fs_private.ctx_purpose() IN ('SYSTEM_CLEANUP', 'GLOBAL_SETTLEMENT')
                OR (fs_private.ctx_purpose() = 'SCOPED_API' AND (scope_id = fs_private.ctx_scope_id() OR scope_id IS NULL))
            );
        CREATE POLICY pol_experiment_runs_write ON fs_private.experiment_runs
            FOR ALL TO fs_api_role
            USING (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id())
            )
            WITH CHECK (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id())
            );

        DROP POLICY IF EXISTS pol_pipeline_runs_rw ON fs_private.pipeline_runs;
        CREATE POLICY pol_pipeline_runs_select ON fs_private.pipeline_runs
            FOR SELECT TO fs_api_role
            USING (
                fs_private.ctx_purpose() IN ('SYSTEM_CLEANUP', 'GLOBAL_SETTLEMENT')
                OR (fs_private.ctx_purpose() = 'SCOPED_API' AND (scope_id = fs_private.ctx_scope_id() OR scope_id IS NULL))
            );
        CREATE POLICY pol_pipeline_runs_write ON fs_private.pipeline_runs
            FOR ALL TO fs_api_role
            USING (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id())
            )
            WITH CHECK (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id())
            );

        DROP POLICY IF EXISTS pol_quality_reports_rw ON fs_private.quality_reports;
        CREATE POLICY pol_quality_reports_select ON fs_private.quality_reports
            FOR SELECT TO fs_api_role
            USING (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR EXISTS (
                    SELECT 1 FROM fs_private.pipeline_runs pr
                     WHERE pr.id = pipeline_run_id
                       AND (pr.scope_id = fs_private.ctx_scope_id() OR pr.scope_id IS NULL)
                )
            );
        CREATE POLICY pol_quality_reports_write ON fs_private.quality_reports
            FOR ALL TO fs_api_role
            USING (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR EXISTS (
                    SELECT 1 FROM fs_private.pipeline_runs pr
                     WHERE pr.id = pipeline_run_id AND pr.scope_id = fs_private.ctx_scope_id()
                )
            )
            WITH CHECK (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR EXISTS (
                    SELECT 1 FROM fs_private.pipeline_runs pr
                     WHERE pr.id = pipeline_run_id AND pr.scope_id = fs_private.ctx_scope_id()
                )
            );
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP POLICY IF EXISTS pol_quality_reports_write ON fs_private.quality_reports;
        DROP POLICY IF EXISTS pol_quality_reports_select ON fs_private.quality_reports;
        DROP POLICY IF EXISTS pol_pipeline_runs_write ON fs_private.pipeline_runs;
        DROP POLICY IF EXISTS pol_pipeline_runs_select ON fs_private.pipeline_runs;
        DROP POLICY IF EXISTS pol_experiment_runs_write ON fs_private.experiment_runs;
        DROP POLICY IF EXISTS pol_experiment_runs_select ON fs_private.experiment_runs;
        """
    )
