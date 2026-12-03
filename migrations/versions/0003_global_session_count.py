"""Add SECURITY DEFINER aggregate for global concurrent demo session cap (API-005 admission, R12).

Revision ID: 0003_global_session_count
Revises: 0002_seed_rbac_g0b
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0003_global_session_count"
down_revision: Union[str, Sequence[str], None] = "0002_seed_rbac_g0b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        CREATE OR REPLACE FUNCTION fs_private.count_active_demo_sessions(p_now timestamptz)
        RETURNS bigint
        LANGUAGE sql
        SECURITY DEFINER
        STABLE
        SET search_path = fs_private, pg_temp
        AS $$
            SELECT count(*) FROM fs_private.demo_sessions
             WHERE state IN ('CREATED', 'ACTIVE') AND expires_at > p_now;
        $$;
        REVOKE ALL ON FUNCTION fs_private.count_active_demo_sessions(timestamptz)
            FROM PUBLIC, fs_browser_anon, fs_browser_auth, fs_authenticator;
        GRANT EXECUTE ON FUNCTION fs_private.count_active_demo_sessions(timestamptz) TO fs_api_role;
        """
    )


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS fs_private.count_active_demo_sessions(timestamptz);")
