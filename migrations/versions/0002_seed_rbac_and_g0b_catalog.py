"""Seed canonical RBAC roles/permissions, BOOTSTRAP system principal, and G0b synthetic catalog.

Revision ID: 0002_seed_rbac_g0b
Revises: 0001_g0b_p2_core
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0002_seed_rbac_g0b"
down_revision: Union[str, Sequence[str], None] = "0001_g0b_p2_core"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Canonical deterministic UUIDs for seeded static reference entities (never credentials).
BOOTSTRAP_ACTOR_UUID = "00000000-0000-4000-8000-000000000001"
ROLE_IDS = {
    "A": "10000000-0000-4000-8000-000000000001",
    "R": "10000000-0000-4000-8000-000000000002",
    "F": "10000000-0000-4000-8000-000000000003",
    "E": "10000000-0000-4000-8000-000000000004",
    "V": "10000000-0000-4000-8000-000000000005",
    "D": "10000000-0000-4000-8000-000000000006",
}

DATASET_ID = "20000000-0000-4000-8000-000000000001"
DATASET_VERSION_ID = "20000000-0000-4000-8000-000000000002"
FEATURE_MANIFEST_ID = "20000000-0000-4000-8000-000000000003"
MODEL_ID = "20000000-0000-4000-8000-000000000004"
MODEL_VERSION_ID = "20000000-0000-4000-8000-000000000005"
CALIBRATION_ID = "20000000-0000-4000-8000-000000000006"

MODEL_ARTIFACT_SHA256 = "fbddf8d4b99b9b4ff9af57f3ac3d0d691a1afaec6b8e42c97af2656f772f1a4f"
IDENTITY_PREPROCESS_HASH = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
FEATURE_SCHEMA_HASH = "cb3553b96f2a55932081f3d4a05bae08e2901797b0384c75f2531f0d38b35144"
SPLIT_HASH = "0000000000000000000000000000000000000000000000000000000000000000"


def upgrade() -> None:
    op.execute(
        f"""
        INSERT INTO fs_private.profiles (
            subject, actor_kind, auth_subject, system_purpose, system_scope_id, display_name, locale, theme
        ) VALUES (
            '{BOOTSTRAP_ACTOR_UUID}', 'SYSTEM', NULL, 'BOOTSTRAP', NULL, 'Bootstrap System Principal', 'EN', 'dark'
        ) ON CONFLICT DO NOTHING;

        INSERT INTO fs_private.roles (id, code) VALUES
            ('{ROLE_IDS["A"]}', 'A'),
            ('{ROLE_IDS["R"]}', 'R'),
            ('{ROLE_IDS["F"]}', 'F'),
            ('{ROLE_IDS["E"]}', 'E'),
            ('{ROLE_IDS["V"]}', 'V'),
            ('{ROLE_IDS["D"]}', 'D')
        ON CONFLICT DO NOTHING;

        INSERT INTO fs_private.permissions (code, description) VALUES
            ('demo.create', 'Bootstrap anonymous demo session'),
            ('demo.read', 'Read own demo session metadata'),
            ('demo.control', 'Control/terminate own demo session'),
            ('replay.control', 'Control replay run lifecycle'),
            ('replay.read', 'Read replay events and cursor status'),
            ('replay.score', 'Execute bounded replay batch scoring'),
            ('capacity.request', 'Request interval review capacity extension'),
            ('capacity.approve', 'Approve bounded interval capacity extension'),
            ('transactions.read', 'Read scoped transactions summary'),
            ('transactions.detail', 'Read scoped transaction provenance/detail'),
            ('transactions.export', 'Bounded formula-safe transaction export'),
            ('engine.read', 'Read feature snapshots, decisions, and engine status'),
            ('alerts.read', 'Read scoped alert queue'),
            ('alerts.assign', 'Assign alert within scope'),
            ('alerts.update', 'Transition alert state'),
            ('cases.create', 'Open case from actionable alert'),
            ('cases.read', 'Read scoped cases'),
            ('cases.update', 'Update assigned/claimed case'),
            ('cases.submit', 'Submit case disposition for maker-checker'),
            ('cases.approve', 'Approve/return case disposition'),
            ('cases.reopen', 'Reopen closed case with new revision'),
            ('labels.read', 'Read released matured feedback labels'),
            ('labels.verify', 'Local verified label ground-truth transition'),
            ('policies.read', 'Read scoped policies'),
            ('policies.create', 'Create draft policy in own scope'),
            ('policies.edit', 'Edit policy draft'),
            ('policies.test', 'Run bounded policy dry-run'),
            ('policies.submit', 'Submit policy version for checker review'),
            ('policies.approve', 'Approve/reject policy version'),
            ('policies.activate', 'Activate/rollback approved policy bundle'),
            ('models.read', 'Read read-only model registry metadata'),
            ('models.approve', 'Approve local master BUNDLE promotion'),
            ('models.promote', 'Promote verified bundle in local scope'),
            ('audit.read', 'Read redacted scoped audit trail'),
            ('audit.export', 'Export bounded redacted audit trail'),
            ('system.read', 'Read scoped system metrics and quota status')
        ON CONFLICT DO NOTHING;

        -- Demo (D) profile permissions
        INSERT INTO fs_private.role_permissions (role_id, permission_code)
        SELECT '{ROLE_IDS["D"]}', p.code
        FROM fs_private.permissions p
        WHERE p.code IN (
            'demo.read', 'demo.control',
            'replay.control', 'replay.read', 'replay.score',
            'capacity.request',
            'transactions.read', 'transactions.detail', 'transactions.export',
            'engine.read',
            'alerts.read', 'alerts.assign', 'alerts.update',
            'cases.create', 'cases.read', 'cases.update', 'cases.submit',
            'labels.read',
            'policies.read', 'policies.create', 'policies.edit', 'policies.test', 'policies.submit', 'policies.activate',
            'models.read',
            'audit.read', 'audit.export', 'system.read'
        ) ON CONFLICT DO NOTHING;

        -- Risk Manager (R)
        INSERT INTO fs_private.role_permissions (role_id, permission_code)
        SELECT '{ROLE_IDS["R"]}', p.code
        FROM fs_private.permissions p
        WHERE p.code IN (
            'replay.control', 'replay.read', 'replay.score',
            'capacity.request', 'capacity.approve',
            'transactions.read', 'transactions.detail', 'transactions.export',
            'engine.read',
            'alerts.read', 'alerts.assign', 'alerts.update',
            'cases.create', 'cases.read', 'cases.update', 'cases.submit', 'cases.approve', 'cases.reopen',
            'labels.read', 'labels.verify',
            'policies.read', 'policies.create', 'policies.edit', 'policies.test', 'policies.submit', 'policies.approve', 'policies.activate',
            'models.read', 'models.approve', 'models.promote',
            'audit.read', 'audit.export', 'system.read'
        ) ON CONFLICT DO NOTHING;

        -- Fraud Analyst (F)
        INSERT INTO fs_private.role_permissions (role_id, permission_code)
        SELECT '{ROLE_IDS["F"]}', p.code
        FROM fs_private.permissions p
        WHERE p.code IN (
            'replay.control', 'replay.read', 'replay.score',
            'capacity.request',
            'transactions.read', 'transactions.detail', 'transactions.export',
            'engine.read',
            'alerts.read', 'alerts.assign', 'alerts.update',
            'cases.create', 'cases.read', 'cases.update', 'cases.submit',
            'labels.read', 'policies.read', 'audit.read', 'system.read'
        ) ON CONFLICT DO NOTHING;

        -- ML/Data Engineer (E)
        INSERT INTO fs_private.role_permissions (role_id, permission_code)
        SELECT '{ROLE_IDS["E"]}', p.code
        FROM fs_private.permissions p
        WHERE p.code IN (
            'replay.control', 'replay.read', 'replay.score',
            'transactions.read', 'transactions.detail', 'transactions.export',
            'engine.read', 'labels.read', 'policies.read',
            'models.read', 'audit.read', 'system.read'
        ) ON CONFLICT DO NOTHING;

        -- Viewer / Auditor (V)
        INSERT INTO fs_private.role_permissions (role_id, permission_code)
        SELECT '{ROLE_IDS["V"]}', p.code
        FROM fs_private.permissions p
        WHERE p.code IN (
            'transactions.read', 'transactions.export',
            'models.read', 'audit.read', 'audit.export', 'system.read'
        ) ON CONFLICT DO NOTHING;

        -- Admin (A): identity & system only, never fraud approvals
        INSERT INTO fs_private.role_permissions (role_id, permission_code)
        SELECT '{ROLE_IDS["A"]}', p.code
        FROM fs_private.permissions p
        WHERE p.code IN (
            'transactions.read', 'audit.read', 'audit.export', 'system.read'
        ) ON CONFLICT DO NOTHING;

        -- Synthetic G0b Catalog (DS-D, zero external datasets, zero training)
        INSERT INTO fs_private.datasets (id, code, domain, title) VALUES
            ('{DATASET_ID}', 'DS-D', 'SYNTHETIC_DEMO', 'Self-Authored Deterministic G0b PoC Synthetic Suite')
        ON CONFLICT DO NOTHING;

        INSERT INTO fs_private.dataset_versions (
            id, dataset_id, version, checksum, schema_hash, terms_ref, admission_status, manifest_ref
        ) VALUES (
            '{DATASET_VERSION_ID}', '{DATASET_ID}', 'g0b-p2-synthetic-v1',
            '{MODEL_ARTIFACT_SHA256}', '{FEATURE_SCHEMA_HASH}',
            'internal-self-authored-synthetic', 'ADMITTED',
            'docs/qa/G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md#03'
        ) ON CONFLICT DO NOTHING;

        INSERT INTO fs_private.feature_manifests (
            id, dataset_version_id, schema_hash, ordered_schema, code_hash, availability_rules
        ) VALUES (
            '{FEATURE_MANIFEST_ID}', '{DATASET_VERSION_ID}', '{FEATURE_SCHEMA_HASH}',
            '["amount", "prior_count_24h"]'::jsonb,
            '{IDENTITY_PREPROCESS_HASH}',
            '{{"prior_count_24h": "(t-24h, t] strictly prior source_order"}}'::jsonb
        ) ON CONFLICT DO NOTHING;

        INSERT INTO fs_private.models (id, name, dataset_profile) VALUES
            ('{MODEL_ID}', 'g0b_poc_two_tree_v1', 'synthetic_demo')
        ON CONFLICT DO NOTHING;

        INSERT INTO fs_private.model_versions (
            id, model_id, artifact_hash, artifact_ref, version
        ) VALUES (
            '{MODEL_VERSION_ID}', '{MODEL_ID}',
            '{MODEL_ARTIFACT_SHA256}',
            'artifacts/manifests/g0b_poc_two_tree_v1/model.xgb.json',
            '1.0.0'
        ) ON CONFLICT DO NOTHING;

        INSERT INTO fs_private.calibrations (
            id, model_version_id, method, artifact_hash, split_hash
        ) VALUES (
            '{CALIBRATION_ID}', '{MODEL_VERSION_ID}', 'IDENTITY',
            '{IDENTITY_PREPROCESS_HASH}', '{SPLIT_HASH}'
        ) ON CONFLICT DO NOTHING;
        """
    )


def downgrade() -> None:
    op.execute(
        f"""
        DELETE FROM fs_private.calibrations WHERE id = '{CALIBRATION_ID}';
        DELETE FROM fs_private.model_versions WHERE id = '{MODEL_VERSION_ID}';
        DELETE FROM fs_private.models WHERE id = '{MODEL_ID}';
        DELETE FROM fs_private.feature_manifests WHERE id = '{FEATURE_MANIFEST_ID}';
        DELETE FROM fs_private.dataset_versions WHERE id = '{DATASET_VERSION_ID}';
        DELETE FROM fs_private.datasets WHERE id = '{DATASET_ID}';
        DELETE FROM fs_private.role_permissions;
        DELETE FROM fs_private.permissions;
        DELETE FROM fs_private.roles;
        DELETE FROM fs_private.profiles WHERE subject = '{BOOTSTRAP_ACTOR_UUID}';
        """
    )
