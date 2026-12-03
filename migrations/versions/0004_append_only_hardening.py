"""Enforce append-only immutability triggers on approvals, usage_metrics, and system_events.

Revision ID: 0004_append_only_hardening
Revises: 0003_global_session_count
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0004_append_only_hardening"
down_revision: Union[str, Sequence[str], None] = "0003_global_session_count"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TRIGGER trg_approvals_immutable
            BEFORE UPDATE OR DELETE ON fs_private.approvals
            FOR EACH ROW EXECUTE FUNCTION fs_private.enforce_append_only_record();
        CREATE TRIGGER trg_usage_metrics_immutable
            BEFORE UPDATE OR DELETE ON fs_private.usage_metrics
            FOR EACH ROW EXECUTE FUNCTION fs_private.enforce_append_only_record();
        CREATE TRIGGER trg_system_events_immutable
            BEFORE UPDATE OR DELETE ON fs_private.system_events
            FOR EACH ROW EXECUTE FUNCTION fs_private.enforce_append_only_record();
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP TRIGGER IF EXISTS trg_system_events_immutable ON fs_private.system_events;
        DROP TRIGGER IF EXISTS trg_usage_metrics_immutable ON fs_private.usage_metrics;
        DROP TRIGGER IF EXISTS trg_approvals_immutable ON fs_private.approvals;
        """
    )
