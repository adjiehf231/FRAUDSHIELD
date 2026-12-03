"""Create canonical G0b P2 operational schema, composite scope FKs, RLS policies, and FSC-01/02/03 triggers.

Revision ID: 0001_g0b_p2_core
Revises:
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0001_g0b_p2_core"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_GLOBAL_CATALOG_TABLES = (
    "roles",
    "permissions",
    "role_permissions",
    "datasets",
    "dataset_versions",
    "feature_manifests",
    "models",
    "model_versions",
    "calibrations",
)

_BOOTSTRAP_PROVISIONED_TABLES = (
    "policies",
    "policy_versions",
    "risk_rules",
    "release_bundles",
    "approvals",
    "policy_activations",
    "model_activations",
    "active_pointers",
)

_STRICT_SCOPED_OPS_TABLES = (
    "replay_runs",
    "replay_leases",
    "review_capacity",
    "review_slots",
    "entities",
    "transactions",
    "feature_state",
    "feature_snapshots",
    "decisions",
    "rule_executions",
    "alerts",
    "alert_events",
    "cases",
    "case_revisions",
    "case_events",
    "feedback_labels",
    "events_outbox",
    "events_inbox",
    "dead_letters",
)


def upgrade() -> None:
    op.execute(
        """
        CREATE OR REPLACE FUNCTION fs_private.ctx_scope_id() RETURNS uuid
        LANGUAGE sql STABLE SECURITY INVOKER AS $$
            SELECT NULLIF(current_setting('app.current_scope_id', true), '')::uuid;
        $$;

        CREATE OR REPLACE FUNCTION fs_private.ctx_subject() RETURNS uuid
        LANGUAGE sql STABLE SECURITY INVOKER AS $$
            SELECT NULLIF(current_setting('app.current_subject', true), '')::uuid;
        $$;

        CREATE OR REPLACE FUNCTION fs_private.ctx_purpose() RETURNS text
        LANGUAGE sql STABLE SECURITY INVOKER AS $$
            SELECT COALESCE(NULLIF(current_setting('app.current_purpose', true), ''), '');
        $$;

        -- 1. Identity, RBAC & Tenancy
        CREATE TABLE fs_private.profiles (
            subject uuid PRIMARY KEY,
            actor_kind varchar(16) NOT NULL CHECK (actor_kind IN ('HUMAN', 'SYSTEM')),
            auth_subject uuid UNIQUE,
            system_purpose varchar(32) CHECK (system_purpose IN ('BOOTSTRAP', 'SANDBOX_CHECKER')),
            system_scope_id uuid,
            display_name varchar(80) NOT NULL,
            locale varchar(4) NOT NULL DEFAULT 'EN' CHECK (locale IN ('EN', 'ID')),
            theme varchar(16) NOT NULL DEFAULT 'dark' CHECK (theme IN ('light', 'dark', 'system')),
            version bigint NOT NULL DEFAULT 1 CHECK (version >= 1),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT chk_profiles_actor_shape CHECK (
                (actor_kind = 'HUMAN' AND auth_subject = subject AND system_purpose IS NULL AND system_scope_id IS NULL)
                OR
                (actor_kind = 'SYSTEM' AND auth_subject IS NULL AND system_purpose IS NOT NULL)
            ),
            CONSTRAINT chk_profiles_system_scope CHECK (
                actor_kind = 'HUMAN'
                OR (system_purpose = 'BOOTSTRAP' AND system_scope_id IS NULL)
                OR (system_purpose = 'SANDBOX_CHECKER' AND system_scope_id IS NOT NULL)
            )
        );
        CREATE UNIQUE INDEX uq_profiles_system_bootstrap
            ON fs_private.profiles (system_purpose)
            WHERE system_purpose = 'BOOTSTRAP';
        CREATE UNIQUE INDEX uq_profiles_sandbox_checker_scope
            ON fs_private.profiles (system_scope_id)
            WHERE system_purpose = 'SANDBOX_CHECKER';

        CREATE TABLE fs_private.roles (
            id uuid PRIMARY KEY,
            code varchar(32) NOT NULL UNIQUE
        );

        CREATE TABLE fs_private.permissions (
            code varchar(80) PRIMARY KEY,
            description varchar(200) NOT NULL
        );

        CREATE TABLE fs_private.role_permissions (
            role_id uuid NOT NULL REFERENCES fs_private.roles(id),
            permission_code varchar(80) NOT NULL REFERENCES fs_private.permissions(code),
            PRIMARY KEY (role_id, permission_code)
        );

        CREATE TABLE fs_private.scopes (
            id uuid PRIMARY KEY,
            kind varchar(32) NOT NULL CHECK (kind IN ('LOCAL_WORKSPACE', 'DEMO')),
            owner_id uuid NOT NULL REFERENCES fs_private.profiles(subject) ON DELETE RESTRICT,
            expires_at timestamptz,
            state varchar(16) NOT NULL CHECK (state IN ('ACTIVE', 'EXPIRED', 'PURGED')),
            version bigint NOT NULL DEFAULT 1 CHECK (version >= 1),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now()
        );

        ALTER TABLE fs_private.profiles
            ADD CONSTRAINT fk_profiles_system_scope
            FOREIGN KEY (system_scope_id) REFERENCES fs_private.scopes(id)
            ON DELETE RESTRICT DEFERRABLE INITIALLY DEFERRED;

        CREATE TABLE fs_private.role_grants (
            id uuid PRIMARY KEY,
            subject uuid NOT NULL REFERENCES fs_private.profiles(subject) ON DELETE RESTRICT,
            role_id uuid NOT NULL REFERENCES fs_private.roles(id) ON DELETE RESTRICT,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            granted_by uuid NOT NULL REFERENCES fs_private.profiles(subject) ON DELETE RESTRICT,
            expires_at timestamptz,
            revoked_at timestamptz,
            version bigint NOT NULL DEFAULT 1 CHECK (version >= 1),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_role_grants_subject_role_scope UNIQUE (subject, role_id, scope_id),
            CONSTRAINT uq_role_grants_scope_id UNIQUE (scope_id, id)
        );

        CREATE TABLE fs_private.demo_sessions (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL UNIQUE REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            owner_id uuid NOT NULL REFERENCES fs_private.profiles(subject) ON DELETE RESTRICT,
            expires_at timestamptz NOT NULL,
            state varchar(16) NOT NULL CHECK (state IN ('CREATED', 'ACTIVE', 'EXPIRED', 'TERMINATED', 'PURGED')),
            version bigint NOT NULL DEFAULT 1 CHECK (version >= 1),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_demo_sessions_scope_id UNIQUE (scope_id, id)
        );
        CREATE UNIQUE INDEX uq_demo_sessions_active_owner
            ON fs_private.demo_sessions (owner_id)
            WHERE state IN ('CREATED', 'ACTIVE');
        CREATE INDEX idx_demo_sessions_state_expiry
            ON fs_private.demo_sessions (state, expires_at);

        -- 2. Global Admitted Artifact Catalog (Read-Only at Serving)
        CREATE TABLE fs_private.datasets (
            id uuid PRIMARY KEY,
            code varchar(24) NOT NULL UNIQUE,
            domain varchar(40) NOT NULL,
            title varchar(160) NOT NULL
        );

        CREATE TABLE fs_private.dataset_versions (
            id uuid PRIMARY KEY,
            dataset_id uuid NOT NULL REFERENCES fs_private.datasets(id),
            version varchar(40) NOT NULL,
            checksum char(64) NOT NULL,
            schema_hash char(64) NOT NULL,
            terms_ref text NOT NULL,
            admission_status varchar(32) NOT NULL,
            manifest_ref text NOT NULL,
            CONSTRAINT uq_dataset_versions_ver UNIQUE (dataset_id, version)
        );

        CREATE TABLE fs_private.feature_manifests (
            id uuid PRIMARY KEY,
            dataset_version_id uuid NOT NULL REFERENCES fs_private.dataset_versions(id),
            schema_hash char(64) NOT NULL UNIQUE,
            ordered_schema jsonb NOT NULL,
            code_hash char(64) NOT NULL,
            availability_rules jsonb NOT NULL
        );

        CREATE TABLE fs_private.models (
            id uuid PRIMARY KEY,
            name varchar(80) NOT NULL,
            dataset_profile varchar(40) NOT NULL,
            CONSTRAINT uq_models_name_profile UNIQUE (name, dataset_profile)
        );

        CREATE TABLE fs_private.model_versions (
            id uuid PRIMARY KEY,
            model_id uuid NOT NULL REFERENCES fs_private.models(id),
            artifact_hash char(64) NOT NULL,
            artifact_ref text NOT NULL,
            version varchar(40) NOT NULL,
            CONSTRAINT uq_model_versions_ver UNIQUE (model_id, version)
        );

        CREATE TABLE fs_private.calibrations (
            id uuid PRIMARY KEY,
            model_version_id uuid NOT NULL REFERENCES fs_private.model_versions(id),
            method varchar(16) NOT NULL CHECK (method IN ('IDENTITY', 'SIGMOID', 'ISOTONIC')),
            artifact_hash char(64) NOT NULL,
            split_hash char(64) NOT NULL
        );

        -- 3. Scoped Policy & Bundle Bindings
        CREATE TABLE fs_private.policies (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            name varchar(100) NOT NULL,
            dataset_profile varchar(40) NOT NULL,
            version bigint NOT NULL DEFAULT 1,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_policies_scope_id UNIQUE (scope_id, id)
        );

        CREATE TABLE fs_private.policy_versions (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            policy_id uuid NOT NULL,
            version int NOT NULL CHECK (version >= 1),
            hash char(64) NOT NULL,
            status varchar(24) NOT NULL CHECK (status IN ('DRAFT', 'SUBMITTED', 'APPROVED', 'REJECTED', 'ACTIVE', 'SUPERSEDED')),
            config jsonb NOT NULL,
            maker uuid NOT NULL REFERENCES fs_private.profiles(subject),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_policy_versions_scope_id UNIQUE (scope_id, id),
            CONSTRAINT uq_policy_versions_num UNIQUE (policy_id, version),
            CONSTRAINT fk_policy_versions_policy FOREIGN KEY (scope_id, policy_id)
                REFERENCES fs_private.policies(scope_id, id) ON DELETE RESTRICT
        );

        CREATE TABLE fs_private.risk_rules (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            policy_version_id uuid NOT NULL,
            priority int NOT NULL CHECK (priority >= 1),
            condition jsonb NOT NULL,
            action varchar(16) NOT NULL CHECK (action IN ('APPROVE', 'VERIFY', 'REVIEW', 'DECLINE')),
            mandatory bool NOT NULL DEFAULT false,
            CONSTRAINT fk_risk_rules_pv FOREIGN KEY (scope_id, policy_version_id)
                REFERENCES fs_private.policy_versions(scope_id, id) ON DELETE RESTRICT
        );

        CREATE TABLE fs_private.release_bundles (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            model_version_id uuid NOT NULL REFERENCES fs_private.model_versions(id),
            feature_manifest_id uuid NOT NULL REFERENCES fs_private.feature_manifests(id),
            calibration_id uuid NOT NULL REFERENCES fs_private.calibrations(id),
            policy_version_id uuid NOT NULL,
            content_hash char(64) NOT NULL,
            manifest jsonb NOT NULL,
            status varchar(24) NOT NULL CHECK (status IN ('REGISTERED', 'VALIDATED', 'SHADOW_TESTED', 'APPROVED', 'STAGED', 'DEPLOYED', 'VERIFIED', 'ACTIVE', 'RETIRED', 'REJECTED', 'FAILED_DEPLOYMENT')),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_release_bundles_scope_id UNIQUE (scope_id, id),
            CONSTRAINT uq_release_bundles_scope_hash UNIQUE (scope_id, content_hash),
            CONSTRAINT fk_release_bundles_pv FOREIGN KEY (scope_id, policy_version_id)
                REFERENCES fs_private.policy_versions(scope_id, id) ON DELETE RESTRICT
        );

        -- 4. Replay Runs, Idempotency & Accounting
        CREATE TABLE fs_private.replay_runs (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            session_id uuid,
            dataset_version_id uuid NOT NULL REFERENCES fs_private.dataset_versions(id),
            bundle_id uuid NOT NULL,
            state varchar(24) NOT NULL CHECK (state IN ('CREATED', 'RUNNING', 'PAUSED', 'PAUSED_CAPACITY', 'PAUSED_UNAVAILABLE', 'STOPPED', 'COMPLETED', 'EXPIRED')),
            cursor bigint NOT NULL DEFAULT 0 CHECK (cursor >= 0),
            simulation_clock timestamptz NOT NULL,
            active_review_limit int NOT NULL CHECK (active_review_limit >= 0),
            active_review_count int NOT NULL DEFAULT 0 CHECK (active_review_count >= 0),
            active_review_reserved int NOT NULL DEFAULT 0 CHECK (active_review_reserved >= 0),
            speed numeric(5,2) NOT NULL DEFAULT 1.00,
            version bigint NOT NULL DEFAULT 1 CHECK (version >= 1),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_replay_runs_scope_id UNIQUE (scope_id, id),
            CONSTRAINT fk_replay_runs_bundle FOREIGN KEY (scope_id, bundle_id)
                REFERENCES fs_private.release_bundles(scope_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_replay_runs_session FOREIGN KEY (scope_id, session_id)
                REFERENCES fs_private.demo_sessions(scope_id, id) ON DELETE RESTRICT,
            CONSTRAINT chk_replay_runs_active_cap CHECK (active_review_count + active_review_reserved <= active_review_limit)
        );
        CREATE UNIQUE INDEX uq_replay_runs_active_scope
            ON fs_private.replay_runs (scope_id)
            WHERE state IN ('CREATED', 'RUNNING', 'PAUSED', 'PAUSED_CAPACITY', 'PAUSED_UNAVAILABLE');

        CREATE TABLE fs_private.idempotency_requests (
            id uuid PRIMARY KEY,
            scope_id uuid REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            bootstrap_subject uuid,
            created_scope_id uuid REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            operation varchar(80) NOT NULL,
            key varchar(128) NOT NULL,
            digest char(64) NOT NULL,
            status varchar(32) NOT NULL CHECK (status IN ('RESERVED', 'PROCESSING', 'PARTIAL_IN_PROGRESS', 'COMPLETED', 'PARTIAL_TERMINAL', 'FAILED_TERMINAL')),
            run_id uuid,
            original_cursor bigint,
            source_manifest jsonb,
            progress jsonb NOT NULL DEFAULT '[]'::jsonb,
            response jsonb,
            epoch bigint NOT NULL DEFAULT 1 CHECK (epoch >= 1),
            expires_at timestamptz NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT chk_idemp_bootstrap_scope CHECK (
                (scope_id IS NOT NULL)
                OR (operation = 'API-005' AND bootstrap_subject IS NOT NULL)
            ),
            CONSTRAINT fk_idemp_run FOREIGN KEY (scope_id, run_id)
                REFERENCES fs_private.replay_runs(scope_id, id) ON DELETE RESTRICT
        );
        CREATE UNIQUE INDEX uq_idemp_scoped
            ON fs_private.idempotency_requests (scope_id, operation, key)
            WHERE scope_id IS NOT NULL;
        CREATE UNIQUE INDEX uq_idemp_bootstrap
            ON fs_private.idempotency_requests (bootstrap_subject, operation, key)
            WHERE scope_id IS NULL AND operation = 'API-005';
        CREATE INDEX idx_idemp_status_expiry
            ON fs_private.idempotency_requests (status, expires_at);

        CREATE TABLE fs_private.quota_counters (
            resource varchar(40) NOT NULL,
            period_start timestamptz NOT NULL,
            scope_key varchar(80) NOT NULL,
            used numeric(20,6) NOT NULL DEFAULT 0 CHECK (used >= 0),
            reserved numeric(20,6) NOT NULL DEFAULT 0 CHECK (reserved >= 0),
            limit_value numeric(20,6) NOT NULL CHECK (limit_value >= 0),
            reconciled_at timestamptz NOT NULL DEFAULT now(),
            version bigint NOT NULL DEFAULT 1 CHECK (version >= 1),
            PRIMARY KEY (resource, period_start, scope_key)
        );

        CREATE TABLE fs_private.quota_reservations (
            id uuid PRIMARY KEY,
            scope_id uuid REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            replay_id uuid,
            request_id uuid REFERENCES fs_private.idempotency_requests(id) ON DELETE RESTRICT,
            operation varchar(80) NOT NULL,
            resource varchar(40) NOT NULL,
            period_start timestamptz NOT NULL,
            scope_key varchar(80) NOT NULL,
            amount numeric(20,6) NOT NULL CHECK (amount >= 0),
            actual_consumed numeric(20,6) NOT NULL DEFAULT 0 CHECK (actual_consumed >= 0),
            accounted_amount numeric(20,6) NOT NULL DEFAULT 0 CHECK (accounted_amount >= 0),
            overrun numeric(20,6) GENERATED ALWAYS AS (GREATEST(0, actual_consumed - amount)) STORED,
            unused numeric(20,6) GENERATED ALWAYS AS (GREATEST(0, amount - actual_consumed)) STORED,
            settlement_revision bigint NOT NULL DEFAULT 0 CHECK (settlement_revision >= 0),
            epoch bigint NOT NULL DEFAULT 1 CHECK (epoch >= 1),
            expires_at timestamptz NOT NULL,
            state varchar(16) NOT NULL CHECK (state IN ('RESERVED', 'CONSUMED', 'RELEASED', 'EXPIRED')),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_quota_res_counter FOREIGN KEY (resource, period_start, scope_key)
                REFERENCES fs_private.quota_counters(resource, period_start, scope_key),
            CONSTRAINT fk_quota_res_replay FOREIGN KEY (scope_id, replay_id)
                REFERENCES fs_private.replay_runs(scope_id, id) ON DELETE RESTRICT
        );
        CREATE INDEX idx_quota_res_expiry
            ON fs_private.quota_reservations (state, expires_at);

        CREATE TABLE fs_private.usage_metrics (
            id uuid PRIMARY KEY,
            scope_id uuid REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            resource varchar(40) NOT NULL,
            interval_start timestamptz NOT NULL,
            value numeric(20,6) NOT NULL CHECK (value >= 0),
            unit varchar(20) NOT NULL,
            source varchar(40) NOT NULL,
            observed_at timestamptz NOT NULL DEFAULT now(),
            reservation_id uuid REFERENCES fs_private.quota_reservations(id) ON DELETE RESTRICT,
            observation_revision bigint CHECK (observation_revision IS NULL OR observation_revision >= 1),
            provider_cutoff timestamptz,
            payload_digest char(64)
        );
        CREATE UNIQUE INDEX uq_usage_res_rev
            ON fs_private.usage_metrics (reservation_id, observation_revision)
            WHERE reservation_id IS NOT NULL AND observation_revision IS NOT NULL;

        CREATE TABLE fs_private.system_events (
            id uuid PRIMARY KEY,
            scope_id uuid REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            severity varchar(16) NOT NULL CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
            event_type varchar(64) NOT NULL,
            correlation_id uuid NOT NULL,
            redacted_details jsonb NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        );

        -- 5. Replay Leasing & Capacity Control
        CREATE TABLE fs_private.replay_leases (
            replay_id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            epoch bigint NOT NULL CHECK (epoch >= 1),
            owner_token uuid NOT NULL,
            expires_at timestamptz NOT NULL,
            expected_cursor bigint NOT NULL CHECK (expected_cursor >= 0),
            CONSTRAINT fk_replay_leases_run FOREIGN KEY (scope_id, replay_id)
                REFERENCES fs_private.replay_runs(scope_id, id) ON DELETE RESTRICT
        );

        CREATE TABLE fs_private.review_capacity (
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            run_id uuid NOT NULL,
            interval_start timestamptz NOT NULL,
            capacity int NOT NULL CHECK (capacity >= 0),
            extension int NOT NULL DEFAULT 0 CHECK (extension >= 0 AND extension <= 20),
            used int NOT NULL DEFAULT 0 CHECK (used >= 0),
            reserved int NOT NULL DEFAULT 0 CHECK (reserved >= 0),
            version bigint NOT NULL DEFAULT 1 CHECK (version >= 1),
            PRIMARY KEY (scope_id, run_id, interval_start),
            CONSTRAINT fk_review_cap_run FOREIGN KEY (scope_id, run_id)
                REFERENCES fs_private.replay_runs(scope_id, id) ON DELETE RESTRICT,
            CONSTRAINT chk_review_cap_bounds CHECK (used + reserved <= capacity + extension)
        );

        -- 6. Fraud Operations: Entities, Transactions, Features, Decisions, Slots, Alerts, Cases
        CREATE TABLE fs_private.entities (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            dataset_version_id uuid NOT NULL REFERENCES fs_private.dataset_versions(id),
            source_entity_key varchar(128) NOT NULL,
            kind varchar(24) NOT NULL CHECK (kind IN ('CUSTOMER', 'TERMINAL', 'ACCOUNT', 'DEVICE', 'MERCHANT')),
            CONSTRAINT uq_entities_scope_id UNIQUE (scope_id, id),
            CONSTRAINT uq_entities_key UNIQUE (scope_id, dataset_version_id, kind, source_entity_key)
        );

        CREATE TABLE fs_private.transactions (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            replay_id uuid NOT NULL,
            dataset_version_id uuid NOT NULL REFERENCES fs_private.dataset_versions(id),
            source_tx_id varchar(128) NOT NULL,
            source_order bigint NOT NULL CHECK (source_order >= 0),
            source_event_time timestamptz NOT NULL,
            received_at timestamptz NOT NULL DEFAULT now(),
            amount numeric(20,4) NOT NULL CHECK (amount >= 0),
            unit varchar(16) NOT NULL,
            customer_id uuid,
            counterparty_id uuid,
            payload_hash char(64) NOT NULL,
            CONSTRAINT uq_transactions_scope_id UNIQUE (scope_id, id),
            CONSTRAINT uq_transactions_run_tx UNIQUE (replay_id, source_tx_id),
            CONSTRAINT uq_transactions_run_order UNIQUE (replay_id, source_order),
            CONSTRAINT fk_transactions_run FOREIGN KEY (scope_id, replay_id)
                REFERENCES fs_private.replay_runs(scope_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_transactions_cust FOREIGN KEY (scope_id, customer_id)
                REFERENCES fs_private.entities(scope_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_transactions_cp FOREIGN KEY (scope_id, counterparty_id)
                REFERENCES fs_private.entities(scope_id, id) ON DELETE RESTRICT
        );
        CREATE INDEX idx_tx_scope_run_order
            ON fs_private.transactions (scope_id, replay_id, source_order);

        CREATE TABLE fs_private.feature_state (
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            replay_id uuid NOT NULL,
            entity_id uuid NOT NULL,
            window_code varchar(40) NOT NULL,
            manifest_id uuid NOT NULL REFERENCES fs_private.feature_manifests(id),
            state jsonb NOT NULL,
            last_order bigint NOT NULL CHECK (last_order >= 0),
            version bigint NOT NULL DEFAULT 1 CHECK (version >= 1),
            expires_at timestamptz,
            PRIMARY KEY (scope_id, replay_id, entity_id, window_code),
            CONSTRAINT fk_fstate_run FOREIGN KEY (scope_id, replay_id)
                REFERENCES fs_private.replay_runs(scope_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_fstate_entity FOREIGN KEY (scope_id, entity_id)
                REFERENCES fs_private.entities(scope_id, id) ON DELETE RESTRICT
        );

        CREATE TABLE fs_private.feature_snapshots (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            transaction_id uuid NOT NULL,
            manifest_id uuid NOT NULL REFERENCES fs_private.feature_manifests(id),
            feature_hash char(64) NOT NULL,
            values jsonb NOT NULL,
            as_of timestamptz NOT NULL,
            CONSTRAINT uq_fsnap_scope_id UNIQUE (scope_id, id),
            CONSTRAINT uq_fsnap_tx_manifest UNIQUE (transaction_id, manifest_id),
            CONSTRAINT uq_fsnap_scope_tx_id UNIQUE (scope_id, transaction_id, id),
            CONSTRAINT fk_fsnap_tx FOREIGN KEY (scope_id, transaction_id)
                REFERENCES fs_private.transactions(scope_id, id) ON DELETE RESTRICT
        );

        CREATE TABLE fs_private.decisions (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            transaction_id uuid NOT NULL UNIQUE,
            snapshot_id uuid,
            bundle_id uuid NOT NULL,
            status varchar(16) NOT NULL CHECK (status IN ('SCORED', 'UNSCORED')),
            p double precision,
            anomaly double precision,
            action varchar(16) NOT NULL CHECK (action IN ('APPROVE', 'VERIFY', 'REVIEW', 'DECLINE')),
            risk_band varchar(16) CHECK (risk_band IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
            reason_codes jsonb NOT NULL,
            decision_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_decisions_scope_id UNIQUE (scope_id, id),
            CONSTRAINT fk_decisions_tx FOREIGN KEY (scope_id, transaction_id)
                REFERENCES fs_private.transactions(scope_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_decisions_bundle FOREIGN KEY (scope_id, bundle_id)
                REFERENCES fs_private.release_bundles(scope_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_decisions_snapshot FOREIGN KEY (scope_id, transaction_id, snapshot_id)
                REFERENCES fs_private.feature_snapshots(scope_id, transaction_id, id) ON DELETE RESTRICT,
            CONSTRAINT chk_decisions_scored_unscored CHECK (
                (
                    status = 'SCORED'
                    AND snapshot_id IS NOT NULL
                    AND p IS NOT NULL AND p >= 0.0 AND p <= 1.0
                    AND risk_band IS NOT NULL
                )
                OR
                (
                    status = 'UNSCORED'
                    AND p IS NULL
                    AND anomaly IS NULL
                    AND risk_band IS NULL
                    AND action = 'REVIEW'
                )
            )
        );

        CREATE TABLE fs_private.rule_executions (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            decision_id uuid NOT NULL,
            rule_id uuid NOT NULL REFERENCES fs_private.risk_rules(id),
            matched bool NOT NULL,
            outcome varchar(32) NOT NULL,
            reason varchar(160) NOT NULL,
            CONSTRAINT uq_rule_exec_dec_rule UNIQUE (decision_id, rule_id),
            CONSTRAINT fk_rule_exec_dec FOREIGN KEY (scope_id, decision_id)
                REFERENCES fs_private.decisions(scope_id, id) ON DELETE RESTRICT
        );

        CREATE TABLE fs_private.review_slots (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            run_id uuid NOT NULL,
            interval_start timestamptz NOT NULL,
            decision_id uuid,
            state varchar(16) NOT NULL CHECK (state IN ('RESERVED', 'CONSUMED', 'RELEASED')),
            admission_consumed bool NOT NULL DEFAULT false,
            active_generation int NOT NULL DEFAULT 1 CHECK (active_generation >= 1),
            released_at timestamptz,
            CONSTRAINT uq_review_slots_scope_id UNIQUE (scope_id, id),
            CONSTRAINT fk_review_slots_cap FOREIGN KEY (scope_id, run_id, interval_start)
                REFERENCES fs_private.review_capacity(scope_id, run_id, interval_start) ON DELETE RESTRICT,
            CONSTRAINT fk_review_slots_dec FOREIGN KEY (scope_id, decision_id)
                REFERENCES fs_private.decisions(scope_id, id) ON DELETE RESTRICT
        );
        CREATE UNIQUE INDEX uq_review_slots_decision
            ON fs_private.review_slots (decision_id)
            WHERE decision_id IS NOT NULL;
        CREATE INDEX idx_review_slots_run_state
            ON fs_private.review_slots (scope_id, run_id, state);

        CREATE TABLE fs_private.alerts (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            decision_id uuid NOT NULL UNIQUE,
            severity varchar(16) NOT NULL CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
            priority numeric(16,4) NOT NULL,
            state varchar(24) NOT NULL CHECK (state IN ('NEW', 'ACKNOWLEDGED', 'LINKED', 'DISMISSED')),
            assignee_id uuid REFERENCES fs_private.profiles(subject),
            due_at timestamptz NOT NULL,
            version bigint NOT NULL DEFAULT 1 CHECK (version >= 1),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_alerts_scope_id UNIQUE (scope_id, id),
            CONSTRAINT fk_alerts_dec FOREIGN KEY (scope_id, decision_id)
                REFERENCES fs_private.decisions(scope_id, id) ON DELETE RESTRICT
        );
        CREATE INDEX idx_alerts_queue
            ON fs_private.alerts (scope_id, state, priority DESC, due_at, id);

        CREATE TABLE fs_private.alert_events (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            alert_id uuid NOT NULL,
            actor uuid REFERENCES fs_private.profiles(subject),
            from_state varchar(32) NOT NULL,
            to_state varchar(32) NOT NULL,
            reason text,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_alert_events_alert FOREIGN KEY (scope_id, alert_id)
                REFERENCES fs_private.alerts(scope_id, id) ON DELETE RESTRICT
        );

        CREATE TABLE fs_private.cases (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            alert_id uuid NOT NULL UNIQUE,
            assignee_id uuid REFERENCES fs_private.profiles(subject),
            state varchar(24) NOT NULL CHECK (state IN ('OPEN', 'ASSIGNED', 'INVESTIGATING', 'PENDING_APPROVAL', 'CLOSED', 'RETURNED')),
            current_revision int NOT NULL DEFAULT 1 CHECK (current_revision >= 1),
            opened_at timestamptz NOT NULL DEFAULT now(),
            closed_at timestamptz,
            version bigint NOT NULL DEFAULT 1 CHECK (version >= 1),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_cases_scope_id UNIQUE (scope_id, id),
            CONSTRAINT fk_cases_alert FOREIGN KEY (scope_id, alert_id)
                REFERENCES fs_private.alerts(scope_id, id) ON DELETE RESTRICT
        );

        CREATE TABLE fs_private.case_revisions (
            case_id uuid NOT NULL,
            revision_no int NOT NULL CHECK (revision_no >= 1),
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            maker uuid NOT NULL REFERENCES fs_private.profiles(subject),
            checker uuid REFERENCES fs_private.profiles(subject),
            proposed_disposition varchar(32) CHECK (proposed_disposition IN ('FRAUD', 'LEGITIMATE', 'INCONCLUSIVE')),
            final_disposition varchar(32) CHECK (final_disposition IN ('FRAUD', 'LEGITIMATE', 'INCONCLUSIVE')),
            submitted_hash char(64),
            reason text NOT NULL,
            submitted_at timestamptz,
            approved_at timestamptz,
            PRIMARY KEY (case_id, revision_no),
            CONSTRAINT uq_case_rev_scope_pair UNIQUE (scope_id, case_id, revision_no),
            CONSTRAINT fk_case_rev_case FOREIGN KEY (scope_id, case_id)
                REFERENCES fs_private.cases(scope_id, id) ON DELETE RESTRICT,
            CONSTRAINT chk_case_rev_maker_checker CHECK (checker IS NULL OR maker <> checker)
        );

        CREATE TABLE fs_private.case_events (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            case_id uuid NOT NULL,
            revision_no int NOT NULL,
            type varchar(32) NOT NULL,
            actor uuid REFERENCES fs_private.profiles(subject),
            body jsonb NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_case_events_rev FOREIGN KEY (scope_id, case_id, revision_no)
                REFERENCES fs_private.case_revisions(scope_id, case_id, revision_no) ON DELETE RESTRICT
        );

        -- 7. Ground Truth (Strict Private) & Released Labels
        CREATE TABLE fs_private.source_truth (
            dataset_version_id uuid NOT NULL REFERENCES fs_private.dataset_versions(id),
            source_tx_id varchar(128) NOT NULL,
            truth bool NOT NULL,
            scenario_id varchar(40) NOT NULL,
            source_label_available_at timestamptz NOT NULL,
            PRIMARY KEY (dataset_version_id, source_tx_id)
        );

        CREATE TABLE fs_private.feedback_labels (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            transaction_id uuid NOT NULL,
            version int NOT NULL CHECK (version >= 1),
            status varchar(24) NOT NULL CHECK (status IN ('VERIFIED_FRAUD', 'VERIFIED_LEGITIMATE', 'INCONCLUSIVE', 'WITHDRAWN')),
            source varchar(40) NOT NULL,
            available_at timestamptz NOT NULL,
            verified_by uuid REFERENCES fs_private.profiles(subject),
            evidence_ref text NOT NULL,
            supersedes uuid REFERENCES fs_private.feedback_labels(id),
            CONSTRAINT uq_feedback_labels_tx_ver UNIQUE (transaction_id, version),
            CONSTRAINT fk_feedback_labels_tx FOREIGN KEY (scope_id, transaction_id)
                REFERENCES fs_private.transactions(scope_id, id) ON DELETE RESTRICT
        );
        CREATE INDEX idx_labels_asof
            ON fs_private.feedback_labels (scope_id, transaction_id, available_at, version DESC);

        -- 8. Maker-Checker Approvals & FSC-03 Activations / Pointers
        CREATE TABLE fs_private.approvals (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            target_type varchar(16) NOT NULL CHECK (target_type IN ('CASE', 'POLICY', 'BUNDLE', 'CAPACITY')),
            case_id uuid,
            revision_no int,
            policy_version_id uuid,
            bundle_id uuid,
            capacity_run_id uuid,
            capacity_interval_start timestamptz,
            capacity_extension int CHECK (capacity_extension IS NULL OR (capacity_extension >= 1 AND capacity_extension <= 20)),
            capacity_applied_at timestamptz,
            capacity_command_id uuid REFERENCES fs_private.idempotency_requests(id) ON DELETE RESTRICT,
            target_hash char(64) NOT NULL,
            target_revision bigint NOT NULL CHECK (target_revision >= 1),
            simulated bool NOT NULL DEFAULT false,
            maker uuid NOT NULL REFERENCES fs_private.profiles(subject),
            checker uuid NOT NULL REFERENCES fs_private.profiles(subject),
            result varchar(16) NOT NULL CHECK (result IN ('APPROVED', 'REJECTED', 'RETURNED')),
            reason varchar(1000) NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_approvals_scope_id UNIQUE (scope_id, id),
            CONSTRAINT chk_approvals_maker_checker CHECK (maker <> checker),
            CONSTRAINT chk_approvals_single_target CHECK (
                (target_type = 'CASE' AND case_id IS NOT NULL AND revision_no IS NOT NULL
                    AND policy_version_id IS NULL AND bundle_id IS NULL AND capacity_run_id IS NULL)
                OR (target_type = 'POLICY' AND policy_version_id IS NOT NULL
                    AND case_id IS NULL AND bundle_id IS NULL AND capacity_run_id IS NULL)
                OR (target_type = 'BUNDLE' AND bundle_id IS NOT NULL
                    AND case_id IS NULL AND policy_version_id IS NULL AND capacity_run_id IS NULL)
                OR (target_type = 'CAPACITY' AND capacity_run_id IS NOT NULL
                    AND capacity_interval_start IS NOT NULL AND capacity_extension IS NOT NULL
                    AND capacity_command_id IS NOT NULL
                    AND case_id IS NULL AND policy_version_id IS NULL AND bundle_id IS NULL)
            ),
            CONSTRAINT fk_approvals_case_rev FOREIGN KEY (scope_id, case_id, revision_no)
                REFERENCES fs_private.case_revisions(scope_id, case_id, revision_no) ON DELETE RESTRICT,
            CONSTRAINT fk_approvals_pv FOREIGN KEY (scope_id, policy_version_id)
                REFERENCES fs_private.policy_versions(scope_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_approvals_bundle FOREIGN KEY (scope_id, bundle_id)
                REFERENCES fs_private.release_bundles(scope_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_approvals_cap FOREIGN KEY (scope_id, capacity_run_id, capacity_interval_start)
                REFERENCES fs_private.review_capacity(scope_id, run_id, interval_start) ON DELETE RESTRICT
        );
        CREATE UNIQUE INDEX uq_approvals_capacity_cmd
            ON fs_private.approvals (capacity_command_id)
            WHERE target_type = 'CAPACITY' AND result = 'APPROVED';
        CREATE UNIQUE INDEX uq_approvals_terminal_rev
            ON fs_private.approvals (scope_id, target_type, target_revision, target_hash)
            WHERE result = 'APPROVED';

        CREATE TABLE fs_private.policy_activations (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            policy_version_id uuid NOT NULL,
            bundle_id uuid NOT NULL,
            approval_id uuid NOT NULL,
            effective_at timestamptz NOT NULL DEFAULT now(),
            replaced_id uuid REFERENCES fs_private.policy_activations(id),
            CONSTRAINT uq_policy_act_scope_id UNIQUE (scope_id, id),
            CONSTRAINT fk_policy_act_pv FOREIGN KEY (scope_id, policy_version_id)
                REFERENCES fs_private.policy_versions(scope_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_policy_act_bundle FOREIGN KEY (scope_id, bundle_id)
                REFERENCES fs_private.release_bundles(scope_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_policy_act_app FOREIGN KEY (scope_id, approval_id)
                REFERENCES fs_private.approvals(scope_id, id) ON DELETE RESTRICT
        );

        CREATE TABLE fs_private.model_activations (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            environment varchar(16) NOT NULL CHECK (environment IN ('LOCAL', 'PUBLIC')),
            dataset_profile varchar(40) NOT NULL,
            bundle_id uuid NOT NULL,
            approval_id uuid NOT NULL,
            deployment_ref varchar(200) NOT NULL,
            artifact_hash char(64) NOT NULL,
            content_hash char(64) NOT NULL,
            release_envelope_hash char(64) NOT NULL,
            verified_at timestamptz NOT NULL,
            golden_report_hash char(64) NOT NULL,
            effective_at timestamptz NOT NULL DEFAULT now(),
            previous_id uuid REFERENCES fs_private.model_activations(id),
            CONSTRAINT uq_model_act_scope_id UNIQUE (scope_id, id),
            CONSTRAINT fk_model_act_bundle FOREIGN KEY (scope_id, bundle_id)
                REFERENCES fs_private.release_bundles(scope_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_model_act_app FOREIGN KEY (scope_id, approval_id)
                REFERENCES fs_private.approvals(scope_id, id) ON DELETE RESTRICT
        );

        CREATE TABLE fs_private.active_pointers (
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            environment varchar(16) NOT NULL CHECK (environment IN ('LOCAL', 'PUBLIC')),
            dataset_profile varchar(40) NOT NULL,
            activation_id uuid NOT NULL,
            policy_activation_id uuid NOT NULL,
            version bigint NOT NULL DEFAULT 1 CHECK (version >= 1),
            updated_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (scope_id, environment, dataset_profile),
            CONSTRAINT fk_active_ptr_ma FOREIGN KEY (scope_id, activation_id)
                REFERENCES fs_private.model_activations(scope_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_active_ptr_pa FOREIGN KEY (scope_id, policy_activation_id)
                REFERENCES fs_private.policy_activations(scope_id, id) ON DELETE RESTRICT
        );

        -- 9. Outbox, Inbox, DLQ & Append-Only Audit
        CREATE TABLE fs_private.events_outbox (
            event_id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            event_type varchar(64) NOT NULL,
            aggregate_id uuid NOT NULL,
            envelope jsonb NOT NULL,
            payload_hash char(64) NOT NULL,
            attempts int NOT NULL DEFAULT 0 CHECK (attempts >= 0),
            status varchar(24) NOT NULL CHECK (status IN ('PENDING', 'PROCESSING', 'DISPATCHED', 'FAILED')),
            next_attempt timestamptz NOT NULL DEFAULT now(),
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_outbox_scope_id UNIQUE (scope_id, event_id)
        );
        CREATE INDEX idx_outbox_poll
            ON fs_private.events_outbox (status, next_attempt, event_id);

        CREATE TABLE fs_private.events_inbox (
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            consumer_code varchar(80) NOT NULL,
            origin_namespace varchar(80) NOT NULL,
            event_id uuid NOT NULL,
            local_outbox_id uuid,
            payload_hash char(64) NOT NULL,
            envelope jsonb NOT NULL,
            processed_at timestamptz NOT NULL DEFAULT now(),
            effect_ref uuid,
            PRIMARY KEY (scope_id, consumer_code, origin_namespace, event_id),
            CONSTRAINT chk_inbox_origin_outbox CHECK (
                (origin_namespace = 'local' AND local_outbox_id = event_id)
                OR (origin_namespace <> 'local' AND local_outbox_id IS NULL)
            ),
            CONSTRAINT fk_inbox_outbox FOREIGN KEY (scope_id, local_outbox_id)
                REFERENCES fs_private.events_outbox(scope_id, event_id) ON DELETE RESTRICT
        );

        CREATE TABLE fs_private.dead_letters (
            id uuid PRIMARY KEY,
            scope_id uuid NOT NULL REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            replay_id uuid,
            source_order bigint,
            original_event_id uuid NOT NULL,
            failure_code varchar(64) NOT NULL,
            digest char(64) NOT NULL,
            attempts int NOT NULL DEFAULT 1 CHECK (attempts >= 1),
            redacted_ref text NOT NULL,
            state varchar(16) NOT NULL CHECK (state IN ('OPEN', 'REPLAYED', 'SKIPPED')),
            skip_reason text,
            skipped_by uuid REFERENCES fs_private.profiles(subject),
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_dlq_run FOREIGN KEY (scope_id, replay_id)
                REFERENCES fs_private.replay_runs(scope_id, id) ON DELETE RESTRICT
        );

        CREATE TABLE fs_private.audit_logs (
            id uuid PRIMARY KEY,
            scope_id uuid REFERENCES fs_private.scopes(id) ON DELETE RESTRICT,
            actor_id uuid REFERENCES fs_private.profiles(subject),
            action varchar(80) NOT NULL,
            target_type varchar(40) NOT NULL,
            target_id uuid,
            before_after jsonb NOT NULL,
            correlation_id uuid NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX idx_audit_scope_time
            ON fs_private.audit_logs (scope_id, created_at, id);
        CREATE INDEX idx_audit_corr
            ON fs_private.audit_logs (correlation_id);

        -- 10. Database Integrity & Actor Triggers (FSC-01 / FSC-03)
        CREATE OR REPLACE FUNCTION fs_private.enforce_human_scope_owner()
        RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE
            v_kind varchar(16);
        BEGIN
            SELECT actor_kind INTO v_kind FROM fs_private.profiles WHERE subject = NEW.owner_id;
            IF v_kind IS DISTINCT FROM 'HUMAN' THEN
                RAISE EXCEPTION 'SYSTEM profile cannot own a scope (owner_id=%)', NEW.owner_id;
            END IF;
            RETURN NEW;
        END;
        $$;
        CREATE TRIGGER trg_scopes_human_owner
            BEFORE INSERT OR UPDATE ON fs_private.scopes
            FOR EACH ROW EXECUTE FUNCTION fs_private.enforce_human_scope_owner();

        CREATE OR REPLACE FUNCTION fs_private.enforce_role_grant_guard()
        RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE
            v_subj_kind varchar(16);
            v_granter_kind varchar(16);
            v_granter_purpose varchar(32);
            v_role_code varchar(32);
        BEGIN
            SELECT actor_kind INTO v_subj_kind FROM fs_private.profiles WHERE subject = NEW.subject;
            IF v_subj_kind IS DISTINCT FROM 'HUMAN' THEN
                RAISE EXCEPTION 'SYSTEM profile cannot receive role_grants (subject=%)', NEW.subject;
            END IF;

            SELECT actor_kind, system_purpose
              INTO v_granter_kind, v_granter_purpose
              FROM fs_private.profiles WHERE subject = NEW.granted_by;

            IF v_granter_kind = 'SYSTEM' THEN
                SELECT code INTO v_role_code FROM fs_private.roles WHERE id = NEW.role_id;
                IF v_granter_purpose IS DISTINCT FROM 'BOOTSTRAP' OR v_role_code IS DISTINCT FROM 'D' THEN
                    RAISE EXCEPTION 'BOOTSTRAP actor can issue only fixed D role grant';
                END IF;
            END IF;
            RETURN NEW;
        END;
        $$;
        CREATE TRIGGER trg_role_grants_guard
            BEFORE INSERT OR UPDATE ON fs_private.role_grants
            FOR EACH ROW EXECUTE FUNCTION fs_private.enforce_role_grant_guard();

        CREATE OR REPLACE FUNCTION fs_private.enforce_approval_actor_guard()
        RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE
            v_maker_kind varchar(16);
            v_chk_kind varchar(16);
            v_chk_purpose varchar(32);
            v_chk_scope uuid;
            v_req_perm varchar(80);
            v_has_perm bool;
            v_rev_checker uuid;
        BEGIN
            SELECT actor_kind INTO v_maker_kind FROM fs_private.profiles WHERE subject = NEW.maker;
            IF v_maker_kind IS DISTINCT FROM 'HUMAN' THEN
                RAISE EXCEPTION 'Approval maker must be HUMAN actor';
            END IF;

            SELECT actor_kind, system_purpose, system_scope_id
              INTO v_chk_kind, v_chk_purpose, v_chk_scope
              FROM fs_private.profiles WHERE subject = NEW.checker;

            IF v_chk_kind IS NULL THEN
                RAISE EXCEPTION 'Unknown approval checker profile %', NEW.checker;
            END IF;

            IF NEW.target_type = 'CASE' THEN
                v_req_perm := 'cases.approve';
                SELECT checker INTO v_rev_checker
                  FROM fs_private.case_revisions
                 WHERE scope_id = NEW.scope_id AND case_id = NEW.case_id AND revision_no = NEW.revision_no;
                IF v_rev_checker IS NOT NULL AND v_rev_checker IS DISTINCT FROM NEW.checker THEN
                    RAISE EXCEPTION 'Case revision checker mismatch';
                END IF;
            ELSIF NEW.target_type = 'POLICY' THEN
                v_req_perm := 'policies.approve';
            ELSIF NEW.target_type = 'BUNDLE' THEN
                v_req_perm := 'models.approve';
            ELSIF NEW.target_type = 'CAPACITY' THEN
                v_req_perm := 'capacity.approve';
            END IF;

            IF v_chk_kind = 'SYSTEM' THEN
                IF v_chk_purpose IS DISTINCT FROM 'SANDBOX_CHECKER'
                   OR v_chk_scope IS DISTINCT FROM NEW.scope_id
                   OR NEW.simulated IS DISTINCT FROM true
                   OR NEW.target_type = 'BUNDLE' THEN
                    RAISE EXCEPTION 'SYSTEM checker denied for target_type=% scope=% simulated=%',
                        NEW.target_type, NEW.scope_id, NEW.simulated;
                END IF;
            ELSE
                IF NEW.simulated IS NOT DISTINCT FROM true THEN
                    RAISE EXCEPTION 'HUMAN checker approval cannot mark simulated=true';
                END IF;
                SELECT EXISTS (
                    SELECT 1
                      FROM fs_private.role_grants rg
                      JOIN fs_private.role_permissions rp ON rp.role_id = rg.role_id
                     WHERE rg.subject = NEW.checker
                       AND rg.scope_id = NEW.scope_id
                       AND rg.revoked_at IS NULL
                       AND (rg.expires_at IS NULL OR rg.expires_at > now())
                       AND rp.permission_code = v_req_perm
                ) INTO v_has_perm;
                IF NOT v_has_perm THEN
                    RAISE EXCEPTION 'Checker lacks active named grant % in scope %', v_req_perm, NEW.scope_id;
                END IF;
            END IF;
            RETURN NEW;
        END;
        $$;
        CREATE TRIGGER trg_approvals_actor_guard
            BEFORE INSERT OR UPDATE ON fs_private.approvals
            FOR EACH ROW EXECUTE FUNCTION fs_private.enforce_approval_actor_guard();

        CREATE OR REPLACE FUNCTION fs_private.enforce_active_pointer_pair()
        RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE
            v_m_bundle uuid;
            v_p_bundle uuid;
            v_app_res varchar(16);
        BEGIN
            SELECT ma.bundle_id, a.result
              INTO v_m_bundle, v_app_res
              FROM fs_private.model_activations ma
              JOIN fs_private.approvals a ON a.scope_id = ma.scope_id AND a.id = ma.approval_id
             WHERE ma.scope_id = NEW.scope_id AND ma.id = NEW.activation_id;

            SELECT pa.bundle_id
              INTO v_p_bundle
              FROM fs_private.policy_activations pa
             WHERE pa.scope_id = NEW.scope_id AND pa.id = NEW.policy_activation_id;

            IF v_m_bundle IS NULL OR v_p_bundle IS NULL OR v_m_bundle IS DISTINCT FROM v_p_bundle THEN
                RAISE EXCEPTION 'Active pointer model and policy activations must share same bundle in scope';
            END IF;
            IF v_app_res IS DISTINCT FROM 'APPROVED' THEN
                RAISE EXCEPTION 'Active pointer requires APPROVED model activation';
            END IF;
            RETURN NEW;
        END;
        $$;
        CREATE TRIGGER trg_active_pointers_pair
            BEFORE INSERT OR UPDATE ON fs_private.active_pointers
            FOR EACH ROW EXECUTE FUNCTION fs_private.enforce_active_pointer_pair();

        CREATE OR REPLACE FUNCTION fs_private.enforce_append_only_record()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF TG_OP = 'DELETE' AND fs_private.ctx_purpose() = 'SYSTEM_CLEANUP' THEN
                RETURN OLD;
            END IF;
            RAISE EXCEPTION 'Table %.% is append-only / immutable (op=%)', TG_TABLE_SCHEMA, TG_TABLE_NAME, TG_OP;
        END;
        $$;
        CREATE TRIGGER trg_audit_logs_immutable
            BEFORE UPDATE OR DELETE ON fs_private.audit_logs
            FOR EACH ROW EXECUTE FUNCTION fs_private.enforce_append_only_record();
        CREATE TRIGGER trg_decisions_immutable
            BEFORE UPDATE OR DELETE ON fs_private.decisions
            FOR EACH ROW EXECUTE FUNCTION fs_private.enforce_append_only_record();
        CREATE TRIGGER trg_model_activations_immutable
            BEFORE UPDATE OR DELETE ON fs_private.model_activations
            FOR EACH ROW EXECUTE FUNCTION fs_private.enforce_append_only_record();
        CREATE TRIGGER trg_policy_activations_immutable
            BEFORE UPDATE OR DELETE ON fs_private.policy_activations
            FOR EACH ROW EXECUTE FUNCTION fs_private.enforce_append_only_record();
        CREATE TRIGGER trg_alert_events_immutable
            BEFORE UPDATE OR DELETE ON fs_private.alert_events
            FOR EACH ROW EXECUTE FUNCTION fs_private.enforce_append_only_record();
        CREATE TRIGGER trg_case_events_immutable
            BEFORE UPDATE OR DELETE ON fs_private.case_events
            FOR EACH ROW EXECUTE FUNCTION fs_private.enforce_append_only_record();
        """
    )

    # 11. Privileges & Row-Level Security (Strict Non-BYPASSRLS Defense)
    for tbl in _GLOBAL_CATALOG_TABLES:
        op.execute(f"REVOKE ALL ON fs_private.{tbl} FROM PUBLIC, fs_browser_anon, fs_browser_auth, fs_authenticator;")
        op.execute(f"GRANT SELECT ON fs_private.{tbl} TO fs_api_role;")
        op.execute(f"ALTER TABLE fs_private.{tbl} ENABLE ROW LEVEL SECURITY;")
        op.execute(
            f"""
            CREATE POLICY pol_{tbl}_read ON fs_private.{tbl}
                FOR SELECT TO fs_api_role USING (true);
            """
        )

    # source_truth strictly hidden from browser & SCOPED_API
    op.execute("REVOKE ALL ON fs_private.source_truth FROM PUBLIC, fs_browser_anon, fs_browser_auth, fs_authenticator;")
    op.execute("GRANT SELECT ON fs_private.source_truth TO fs_api_role;")
    op.execute("ALTER TABLE fs_private.source_truth ENABLE ROW LEVEL SECURITY;")
    op.execute(
        """
        CREATE POLICY pol_source_truth_internal ON fs_private.source_truth
            FOR SELECT TO fs_api_role
            USING (fs_private.ctx_purpose() IN ('LABEL_SERVICE', 'SYSTEM_CLEANUP'));
        """
    )

    rw_tables = (
        "profiles",
        "scopes",
        "role_grants",
        "demo_sessions",
        "idempotency_requests",
        "quota_counters",
        "quota_reservations",
        "usage_metrics",
        "system_events",
        "audit_logs",
    ) + _BOOTSTRAP_PROVISIONED_TABLES + _STRICT_SCOPED_OPS_TABLES

    for tbl in rw_tables:
        op.execute(f"REVOKE ALL ON fs_private.{tbl} FROM PUBLIC, fs_browser_anon, fs_browser_auth, fs_authenticator;")
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON fs_private.{tbl} TO fs_api_role;")
        op.execute(f"ALTER TABLE fs_private.{tbl} ENABLE ROW LEVEL SECURITY;")

    # profiles
    op.execute(
        """
        CREATE POLICY pol_profiles_select ON fs_private.profiles
            FOR SELECT TO fs_api_role USING (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR subject = fs_private.ctx_subject()
                OR (
                    fs_private.ctx_purpose() = 'BOOTSTRAP'
                    AND (system_purpose = 'BOOTSTRAP' OR system_scope_id = fs_private.ctx_scope_id())
                )
                OR (
                    fs_private.ctx_purpose() = 'SCOPED_API'
                    AND (
                        (system_purpose = 'SANDBOX_CHECKER' AND system_scope_id = fs_private.ctx_scope_id())
                        OR EXISTS (
                            SELECT 1 FROM fs_private.role_grants rg
                             WHERE rg.scope_id = fs_private.ctx_scope_id() AND rg.subject = profiles.subject
                        )
                    )
                )
            );
        CREATE POLICY pol_profiles_write ON fs_private.profiles
            FOR INSERT TO fs_api_role WITH CHECK (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR (
                    fs_private.ctx_purpose() = 'BOOTSTRAP'
                    AND (
                        (actor_kind = 'HUMAN' AND subject = fs_private.ctx_subject())
                        OR (actor_kind = 'SYSTEM' AND system_purpose = 'SANDBOX_CHECKER' AND system_scope_id = fs_private.ctx_scope_id())
                    )
                )
            );
        CREATE POLICY pol_profiles_update ON fs_private.profiles
            FOR UPDATE TO fs_api_role
            USING (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR (fs_private.ctx_purpose() = 'SCOPED_API' AND actor_kind = 'HUMAN' AND subject = fs_private.ctx_subject())
            )
            WITH CHECK (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR (fs_private.ctx_purpose() = 'SCOPED_API' AND actor_kind = 'HUMAN' AND subject = fs_private.ctx_subject())
            );
        CREATE POLICY pol_profiles_delete ON fs_private.profiles
            FOR DELETE TO fs_api_role USING (fs_private.ctx_purpose() = 'SYSTEM_CLEANUP');
        """
    )

    # scopes
    op.execute(
        """
        CREATE POLICY pol_scopes_select ON fs_private.scopes
            FOR SELECT TO fs_api_role USING (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR id = fs_private.ctx_scope_id()
                OR (fs_private.ctx_purpose() = 'BOOTSTRAP' AND owner_id = fs_private.ctx_subject())
            );
        CREATE POLICY pol_scopes_insert ON fs_private.scopes
            FOR INSERT TO fs_api_role WITH CHECK (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR (fs_private.ctx_purpose() = 'BOOTSTRAP' AND id = fs_private.ctx_scope_id() AND owner_id = fs_private.ctx_subject())
            );
        CREATE POLICY pol_scopes_update ON fs_private.scopes
            FOR UPDATE TO fs_api_role
            USING (fs_private.ctx_purpose() = 'SYSTEM_CLEANUP' OR (fs_private.ctx_purpose() = 'SCOPED_API' AND id = fs_private.ctx_scope_id()))
            WITH CHECK (fs_private.ctx_purpose() = 'SYSTEM_CLEANUP' OR (fs_private.ctx_purpose() = 'SCOPED_API' AND id = fs_private.ctx_scope_id()));
        CREATE POLICY pol_scopes_delete ON fs_private.scopes
            FOR DELETE TO fs_api_role USING (fs_private.ctx_purpose() = 'SYSTEM_CLEANUP');
        """
    )

    # role_grants
    op.execute(
        """
        CREATE POLICY pol_role_grants_select ON fs_private.role_grants
            FOR SELECT TO fs_api_role USING (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR scope_id = fs_private.ctx_scope_id()
            );
        CREATE POLICY pol_role_grants_insert ON fs_private.role_grants
            FOR INSERT TO fs_api_role WITH CHECK (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR (fs_private.ctx_purpose() IN ('BOOTSTRAP', 'SCOPED_API') AND scope_id = fs_private.ctx_scope_id())
            );
        CREATE POLICY pol_role_grants_update ON fs_private.role_grants
            FOR UPDATE TO fs_api_role
            USING (fs_private.ctx_purpose() = 'SYSTEM_CLEANUP' OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id()))
            WITH CHECK (fs_private.ctx_purpose() = 'SYSTEM_CLEANUP' OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id()));
        CREATE POLICY pol_role_grants_delete ON fs_private.role_grants
            FOR DELETE TO fs_api_role USING (fs_private.ctx_purpose() = 'SYSTEM_CLEANUP');
        """
    )

    # demo_sessions
    op.execute(
        """
        CREATE POLICY pol_demo_sessions_select ON fs_private.demo_sessions
            FOR SELECT TO fs_api_role USING (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR scope_id = fs_private.ctx_scope_id()
                OR (fs_private.ctx_purpose() = 'BOOTSTRAP' AND owner_id = fs_private.ctx_subject())
            );
        CREATE POLICY pol_demo_sessions_insert ON fs_private.demo_sessions
            FOR INSERT TO fs_api_role WITH CHECK (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR (fs_private.ctx_purpose() = 'BOOTSTRAP' AND scope_id = fs_private.ctx_scope_id() AND owner_id = fs_private.ctx_subject())
            );
        CREATE POLICY pol_demo_sessions_update ON fs_private.demo_sessions
            FOR UPDATE TO fs_api_role
            USING (fs_private.ctx_purpose() = 'SYSTEM_CLEANUP' OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id()))
            WITH CHECK (fs_private.ctx_purpose() = 'SYSTEM_CLEANUP' OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id()));
        CREATE POLICY pol_demo_sessions_delete ON fs_private.demo_sessions
            FOR DELETE TO fs_api_role USING (fs_private.ctx_purpose() = 'SYSTEM_CLEANUP');
        """
    )

    # idempotency_requests
    op.execute(
        """
        CREATE POLICY pol_idemp_rw ON fs_private.idempotency_requests
            FOR ALL TO fs_api_role
            USING (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR (fs_private.ctx_purpose() = 'BOOTSTRAP' AND scope_id IS NULL AND operation = 'API-005' AND bootstrap_subject = fs_private.ctx_subject())
                OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id())
            )
            WITH CHECK (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR (fs_private.ctx_purpose() = 'BOOTSTRAP' AND scope_id IS NULL AND operation = 'API-005' AND bootstrap_subject = fs_private.ctx_subject())
                OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id())
            );
        """
    )

    # quota_counters, quota_reservations, usage_metrics, system_events
    op.execute(
        """
        CREATE POLICY pol_quota_counters_rw ON fs_private.quota_counters
            FOR ALL TO fs_api_role
            USING (
                fs_private.ctx_purpose() IN ('GLOBAL_SETTLEMENT', 'SYSTEM_CLEANUP')
                OR (fs_private.ctx_purpose() IN ('BOOTSTRAP', 'SCOPED_API') AND (scope_key = 'global' OR scope_key = fs_private.ctx_scope_id()::text))
            )
            WITH CHECK (
                fs_private.ctx_purpose() IN ('GLOBAL_SETTLEMENT', 'SYSTEM_CLEANUP')
                OR (fs_private.ctx_purpose() IN ('BOOTSTRAP', 'SCOPED_API') AND (scope_key = 'global' OR scope_key = fs_private.ctx_scope_id()::text))
            );

        CREATE POLICY pol_quota_reservations_rw ON fs_private.quota_reservations
            FOR ALL TO fs_api_role
            USING (
                fs_private.ctx_purpose() IN ('GLOBAL_SETTLEMENT', 'SYSTEM_CLEANUP')
                OR (fs_private.ctx_purpose() = 'BOOTSTRAP' AND (scope_id IS NULL OR scope_id = fs_private.ctx_scope_id()))
                OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id())
            )
            WITH CHECK (
                fs_private.ctx_purpose() IN ('GLOBAL_SETTLEMENT', 'SYSTEM_CLEANUP')
                OR (fs_private.ctx_purpose() = 'BOOTSTRAP' AND (scope_id IS NULL OR scope_id = fs_private.ctx_scope_id()))
                OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id())
            );

        CREATE POLICY pol_usage_metrics_rw ON fs_private.usage_metrics
            FOR ALL TO fs_api_role
            USING (
                fs_private.ctx_purpose() IN ('GLOBAL_SETTLEMENT', 'SYSTEM_CLEANUP')
                OR (fs_private.ctx_purpose() = 'BOOTSTRAP' AND (scope_id IS NULL OR scope_id = fs_private.ctx_scope_id()))
                OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id())
            )
            WITH CHECK (
                fs_private.ctx_purpose() IN ('GLOBAL_SETTLEMENT', 'SYSTEM_CLEANUP')
                OR (fs_private.ctx_purpose() = 'BOOTSTRAP' AND (scope_id IS NULL OR scope_id = fs_private.ctx_scope_id()))
                OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id())
            );

        CREATE POLICY pol_system_events_rw ON fs_private.system_events
            FOR ALL TO fs_api_role
            USING (
                fs_private.ctx_purpose() IN ('GLOBAL_SETTLEMENT', 'SYSTEM_CLEANUP')
                OR (fs_private.ctx_purpose() = 'BOOTSTRAP' AND (scope_id IS NULL OR scope_id = fs_private.ctx_scope_id()))
                OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id())
            )
            WITH CHECK (
                fs_private.ctx_purpose() IN ('GLOBAL_SETTLEMENT', 'SYSTEM_CLEANUP')
                OR (fs_private.ctx_purpose() = 'BOOTSTRAP' AND (scope_id IS NULL OR scope_id = fs_private.ctx_scope_id()))
                OR (fs_private.ctx_purpose() = 'SCOPED_API' AND scope_id = fs_private.ctx_scope_id())
            );

        CREATE POLICY pol_audit_logs_rw ON fs_private.audit_logs
            FOR ALL TO fs_api_role
            USING (
                fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                OR (fs_private.ctx_purpose() IN ('BOOTSTRAP', 'SCOPED_API') AND (scope_id = fs_private.ctx_scope_id() OR (scope_id IS NULL AND actor_id = fs_private.ctx_subject())))
                OR fs_private.ctx_purpose() = 'GLOBAL_SETTLEMENT'
            )
            WITH CHECK (
                fs_private.ctx_purpose() IN ('SYSTEM_CLEANUP', 'GLOBAL_SETTLEMENT')
                OR (fs_private.ctx_purpose() IN ('BOOTSTRAP', 'SCOPED_API') AND (scope_id = fs_private.ctx_scope_id() OR scope_id IS NULL))
            );
        """
    )

    for tbl in _BOOTSTRAP_PROVISIONED_TABLES:
        op.execute(
            f"""
            CREATE POLICY pol_{tbl}_scoped ON fs_private.{tbl}
                FOR ALL TO fs_api_role
                USING (
                    fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                    OR (fs_private.ctx_purpose() IN ('BOOTSTRAP', 'SCOPED_API') AND scope_id = fs_private.ctx_scope_id())
                )
                WITH CHECK (
                    fs_private.ctx_purpose() = 'SYSTEM_CLEANUP'
                    OR (fs_private.ctx_purpose() IN ('BOOTSTRAP', 'SCOPED_API') AND scope_id = fs_private.ctx_scope_id())
                );
            """
        )

    for tbl in _STRICT_SCOPED_OPS_TABLES:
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


def downgrade() -> None:
    op.execute(
        """
        DROP TRIGGER IF EXISTS trg_case_events_immutable ON fs_private.case_events;
        DROP TRIGGER IF EXISTS trg_alert_events_immutable ON fs_private.alert_events;
        DROP TRIGGER IF EXISTS trg_policy_activations_immutable ON fs_private.policy_activations;
        DROP TRIGGER IF EXISTS trg_model_activations_immutable ON fs_private.model_activations;
        DROP TRIGGER IF EXISTS trg_decisions_immutable ON fs_private.decisions;
        DROP TRIGGER IF EXISTS trg_audit_logs_immutable ON fs_private.audit_logs;
        DROP TRIGGER IF EXISTS trg_active_pointers_pair ON fs_private.active_pointers;
        DROP TRIGGER IF EXISTS trg_approvals_actor_guard ON fs_private.approvals;
        DROP TRIGGER IF EXISTS trg_role_grants_guard ON fs_private.role_grants;
        DROP TRIGGER IF EXISTS trg_scopes_human_owner ON fs_private.scopes;

        DROP TABLE IF EXISTS fs_private.audit_logs CASCADE;
        DROP TABLE IF EXISTS fs_private.dead_letters CASCADE;
        DROP TABLE IF EXISTS fs_private.events_inbox CASCADE;
        DROP TABLE IF EXISTS fs_private.events_outbox CASCADE;
        DROP TABLE IF EXISTS fs_private.active_pointers CASCADE;
        DROP TABLE IF EXISTS fs_private.model_activations CASCADE;
        DROP TABLE IF EXISTS fs_private.policy_activations CASCADE;
        DROP TABLE IF EXISTS fs_private.approvals CASCADE;
        DROP TABLE IF EXISTS fs_private.feedback_labels CASCADE;
        DROP TABLE IF EXISTS fs_private.source_truth CASCADE;
        DROP TABLE IF EXISTS fs_private.case_events CASCADE;
        DROP TABLE IF EXISTS fs_private.case_revisions CASCADE;
        DROP TABLE IF EXISTS fs_private.cases CASCADE;
        DROP TABLE IF EXISTS fs_private.alert_events CASCADE;
        DROP TABLE IF EXISTS fs_private.alerts CASCADE;
        DROP TABLE IF EXISTS fs_private.review_slots CASCADE;
        DROP TABLE IF EXISTS fs_private.rule_executions CASCADE;
        DROP TABLE IF EXISTS fs_private.decisions CASCADE;
        DROP TABLE IF EXISTS fs_private.feature_snapshots CASCADE;
        DROP TABLE IF EXISTS fs_private.feature_state CASCADE;
        DROP TABLE IF EXISTS fs_private.transactions CASCADE;
        DROP TABLE IF EXISTS fs_private.entities CASCADE;
        DROP TABLE IF EXISTS fs_private.review_capacity CASCADE;
        DROP TABLE IF EXISTS fs_private.replay_leases CASCADE;
        DROP TABLE IF EXISTS fs_private.system_events CASCADE;
        DROP TABLE IF EXISTS fs_private.usage_metrics CASCADE;
        DROP TABLE IF EXISTS fs_private.quota_reservations CASCADE;
        DROP TABLE IF EXISTS fs_private.quota_counters CASCADE;
        DROP TABLE IF EXISTS fs_private.idempotency_requests CASCADE;
        DROP TABLE IF EXISTS fs_private.replay_runs CASCADE;
        DROP TABLE IF EXISTS fs_private.release_bundles CASCADE;
        DROP TABLE IF EXISTS fs_private.risk_rules CASCADE;
        DROP TABLE IF EXISTS fs_private.policy_versions CASCADE;
        DROP TABLE IF EXISTS fs_private.policies CASCADE;
        DROP TABLE IF EXISTS fs_private.calibrations CASCADE;
        DROP TABLE IF EXISTS fs_private.model_versions CASCADE;
        DROP TABLE IF EXISTS fs_private.models CASCADE;
        DROP TABLE IF EXISTS fs_private.feature_manifests CASCADE;
        DROP TABLE IF EXISTS fs_private.dataset_versions CASCADE;
        DROP TABLE IF EXISTS fs_private.datasets CASCADE;
        DROP TABLE IF EXISTS fs_private.demo_sessions CASCADE;
        DROP TABLE IF EXISTS fs_private.role_grants CASCADE;
        ALTER TABLE IF EXISTS fs_private.profiles DROP CONSTRAINT IF EXISTS fk_profiles_system_scope;
        DROP TABLE IF EXISTS fs_private.scopes CASCADE;
        DROP TABLE IF EXISTS fs_private.role_permissions CASCADE;
        DROP TABLE IF EXISTS fs_private.permissions CASCADE;
        DROP TABLE IF EXISTS fs_private.roles CASCADE;
        DROP TABLE IF EXISTS fs_private.profiles CASCADE;

        DROP FUNCTION IF EXISTS fs_private.enforce_append_only_record();
        DROP FUNCTION IF EXISTS fs_private.enforce_active_pointer_pair();
        DROP FUNCTION IF EXISTS fs_private.enforce_approval_actor_guard();
        DROP FUNCTION IF EXISTS fs_private.enforce_role_grant_guard();
        DROP FUNCTION IF EXISTS fs_private.enforce_human_scope_owner();
        DROP FUNCTION IF EXISTS fs_private.ctx_purpose();
        DROP FUNCTION IF EXISTS fs_private.ctx_subject();
        DROP FUNCTION IF EXISTS fs_private.ctx_scope_id();
        """
    )
