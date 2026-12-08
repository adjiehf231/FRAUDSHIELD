"""IS-06 JWT authentication, atomic API-005 bootstrap, RBAC/scope resolution, orphan cleanup, and purge."""

import base64
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import hmac
import json
import math
import os
import threading
from typing import Any, Callable
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.engine import Connection

from fraudshield_domain import canonical_json_bytes, sha256_hex

from .accounting import ensure_counter, reserve_quota, settle_reservation
from .db import DatabaseManager, LockClass, LockOrderTracker
from .errors import ApiError

DEFAULT_JWT_SECRET = "local-g0b-p2-api-jwt-secret-min-32-chars"
DEFAULT_JWT_ISSUER = "fraudshield-local-auth"
DEFAULT_JWT_AUDIENCE = "authenticated"

BOOTSTRAP_ACTOR_UUID = UUID("00000000-0000-4000-8000-000000000001")
DEMO_ROLE_UUID = UUID("10000000-0000-4000-8000-000000000006")
DEFAULT_DATASET_VERSION_UUID = UUID("20000000-0000-4000-8000-000000000002")
DEFAULT_FEATURE_MANIFEST_UUID = UUID("20000000-0000-4000-8000-000000000003")
DEFAULT_MODEL_VERSION_UUID = UUID("20000000-0000-4000-8000-000000000005")
DEFAULT_CALIBRATION_UUID = UUID("20000000-0000-4000-8000-000000000006")

MODEL_ARTIFACT_SHA256 = "fbddf8d4b99b9b4ff9af57f3ac3d0d691a1afaec6b8e42c97af2656f772f1a4f"
P1_CONTENT_HASH = "3c807c757ba5e8cbc7514632e596cdbec1c386df2d2da08bbbe769bba4a3d7c2"
P1_GOLDEN_HASH = "b3c9c9246f59775f2e9d722bde1607302833e0e54e982f399222c9b1a00662e4"

REGISTERED_SCENARIOS = frozenset({"g0b-default-v1", "F-R01", "F-R02", "F-R03", "F-R04", "F-R05", "F-C01", "T01"})


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * ((4 - len(segment) % 4) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def mint_test_jwt(
    *,
    subject: UUID | str,
    is_anonymous: bool = True,
    secret: str | None = None,
    issuer: str = DEFAULT_JWT_ISSUER,
    audience: str = DEFAULT_JWT_AUDIENCE,
    expires_delta: timedelta = timedelta(minutes=15),
    now: datetime | None = None,
) -> str:
    """Mint HS256 JWT cleanly for local G0b P2 tests (never used for SYSTEM principals)."""
    ref_now = now or datetime.now(timezone.utc)
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(subject),
        "iss": issuer,
        "aud": audience,
        "iat": int(ref_now.timestamp()),
        "exp": int((ref_now + expires_delta).timestamp()),
        "is_anonymous": is_anonymous,
        "role": "authenticated",
    }
    signing_input = (
        f"{_b64url_encode(json.dumps(header, separators=(',', ':')).encode('utf-8'))}."
        f"{_b64url_encode(json.dumps(payload, separators=(',', ':')).encode('utf-8'))}"
    )
    key = (secret or os.environ.get("FS_API_JWT_SECRET") or DEFAULT_JWT_SECRET).encode("utf-8")
    sig = hmac.new(key, signing_input.encode("utf-8"), hashlib.sha256).digest()
    return f"{signing_input}.{_b64url_encode(sig)}"


@dataclass(frozen=True, slots=True)
class VerifiedToken:
    subject: UUID
    is_anonymous: bool
    issuer: str
    audience: str
    expires_at: datetime


class AuthJWTVerifier:
    """Strict server-side HS256 JWT validator ignoring client role/scope claims."""

    def __init__(
        self,
        *,
        secret: str | None = None,
        issuer: str = DEFAULT_JWT_ISSUER,
        audience: str = DEFAULT_JWT_AUDIENCE,
    ) -> None:
        env_secret = os.environ.get("FS_API_JWT_SECRET")
        runtime_mode = os.environ.get("FS_RUNTIME_MODE", "").strip().upper()
        if runtime_mode != "LOCAL" and not (secret or env_secret):
            raise RuntimeError("FS_API_JWT_SECRET must be explicitly configured when FS_RUNTIME_MODE != LOCAL")
        self._secret = (secret or env_secret or DEFAULT_JWT_SECRET).encode("utf-8")
        self._issuer = issuer
        self._audience = audience

    def verify_bearer(self, authorization: str | None, *, now: datetime | None = None) -> VerifiedToken:
        if not authorization or not authorization.startswith("Bearer "):
            raise ApiError(status_code=401, code="AUTH_REQUIRED", message="Missing bearer token")
        token = authorization[len("Bearer ") :].strip()
        parts = token.split(".")
        if len(parts) != 3:
            raise ApiError(status_code=401, code="AUTH_REQUIRED", message="Malformed JWT format")
        header_b64, payload_b64, sig_b64 = parts
        try:
            header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
            payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
            sig_bytes = _b64url_decode(sig_b64)
        except Exception as exc:
            raise ApiError(status_code=401, code="AUTH_REQUIRED", message="Invalid JWT encoding") from exc

        if not isinstance(header, dict) or header.get("alg") != "HS256":
            raise ApiError(status_code=401, code="AUTH_REQUIRED", message="Unsupported JWT algorithm")
        if not isinstance(payload, dict):
            raise ApiError(status_code=401, code="AUTH_REQUIRED", message="Malformed JWT payload")
        expected_sig = hmac.new(
            self._secret, f"{header_b64}.{payload_b64}".encode("utf-8"), hashlib.sha256
        ).digest()
        if not hmac.compare_digest(sig_bytes, expected_sig):
            raise ApiError(status_code=401, code="AUTH_REQUIRED", message="Invalid JWT signature")

        if payload.get("iss") != self._issuer or payload.get("aud") != self._audience:
            raise ApiError(status_code=401, code="AUTH_REQUIRED", message="Invalid JWT issuer or audience")

        exp_raw = payload.get("exp")
        if isinstance(exp_raw, bool) or not isinstance(exp_raw, (int, float)) or not math.isfinite(float(exp_raw)):
            raise ApiError(status_code=401, code="AUTH_REQUIRED", message="Missing or invalid JWT exp claim")
        try:
            expires_at = datetime.fromtimestamp(float(exp_raw), tz=timezone.utc)
        except (OverflowError, OSError, ValueError) as exc:
            raise ApiError(status_code=401, code="AUTH_REQUIRED", message="Out-of-range JWT exp claim") from exc
        ref_now = now or datetime.now(timezone.utc)
        if expires_at <= ref_now:
            raise ApiError(status_code=401, code="AUTH_REQUIRED", message="JWT token has expired")

        try:
            subject = UUID(str(payload.get("sub")))
        except Exception as exc:
            raise ApiError(status_code=401, code="AUTH_REQUIRED", message="Invalid JWT subject UUID") from exc

        is_anon = payload.get("is_anonymous")
        if not isinstance(is_anon, bool):
            raise ApiError(status_code=401, code="AUTH_REQUIRED", message="Invalid is_anonymous claim")

        return VerifiedToken(
            subject=subject,
            is_anonymous=is_anon,
            issuer=self._issuer,
            audience=self._audience,
            expires_at=expires_at,
        )


@dataclass(frozen=True, slots=True)
class AuthorizedContext:
    subject: UUID
    scope_id: UUID
    scope_kind: str
    role_code: str
    permissions: frozenset[str]
    session_id: UUID | None
    sandbox_checker_id: UUID | None


@dataclass
class OrphanAuthAdapter:
    """Tracks external Auth anonymous identities to prove F-B03 atomic rollback and idempotent cleanup."""

    max_backlog: int = 5
    _lock: threading.Lock = field(default_factory=threading.Lock)
    _external_users: dict[UUID, dict[str, Any]] = field(default_factory=dict)
    _cleanup_log: list[dict[str, Any]] = field(default_factory=list)

    def create_external_user(self, subject: UUID) -> None:
        with self._lock:
            self._external_users[subject] = {
                "subject": str(subject),
                "created_at": datetime.now(timezone.utc).isoformat(),
                "orphan": True,
            }

    def mark_committed(self, subject: UUID) -> None:
        with self._lock:
            if subject in self._external_users:
                self._external_users[subject]["orphan"] = False

    def orphan_count(self) -> int:
        with self._lock:
            return sum(1 for u in self._external_users.values() if u["orphan"])

    def is_admission_frozen(self) -> bool:
        return self.orphan_count() >= self.max_backlog

    def cleanup_orphan_auth_user(self, conn: Connection, subject: UUID) -> bool:
        """Idempotently remove orphan external Auth user only when no active session remains in DB."""
        active = conn.execute(
            text(
                """
                SELECT count(*) FROM fs_private.demo_sessions
                 WHERE owner_id = :subj AND state IN ('CREATED', 'ACTIVE')
                """
            ),
            {"subj": str(subject)},
        ).scalar_one()
        if int(active) > 0:
            raise ApiError(
                status_code=409,
                code="ACTIVE_SESSION_EXISTS",
                message="Cannot purge Auth user while active demo session exists",
            )
        with self._lock:
            existed = subject in self._external_users and self._external_users[subject]["orphan"]
            if subject in self._external_users:
                del self._external_users[subject]
            self._cleanup_log.append(
                {"subject": str(subject), "removed": existed, "at": datetime.now(timezone.utc).isoformat()}
            )
            return existed

    def has_external_user(self, subject: UUID) -> bool:
        with self._lock:
            return subject in self._external_users

    def clear(self) -> None:
        with self._lock:
            self._external_users.clear()
            self._cleanup_log.clear()


def _utc_day_period(ref_now: datetime) -> datetime:
    utc = ref_now.astimezone(timezone.utc)
    return utc.replace(hour=0, minute=0, second=0, microsecond=0)


class BootstrapAndAuthService:
    """Implements API-005 bootstrap, strict session/scope/RBAC checks, and bounded teardown."""

    def __init__(
        self,
        db: DatabaseManager,
        *,
        jwt_verifier: AuthJWTVerifier | None = None,
        orphan_adapter: OrphanAuthAdapter | None = None,
        global_session_cap: int = 3,
        global_daily_admission_limit: Decimal = Decimal("1000"),
    ) -> None:
        self.db = db
        self.jwt = jwt_verifier or AuthJWTVerifier()
        self.orphans = orphan_adapter or OrphanAuthAdapter()
        self.global_session_cap = global_session_cap
        self.global_daily_admission_limit = global_daily_admission_limit

    def resolve_authorized_context(
        self,
        *,
        authorization: str | None,
        required_permission: str,
        requested_scope_id: UUID | None = None,
        now: datetime | None = None,
    ) -> AuthorizedContext:
        """Verify JWT, reject unscoped/expired tokens, and load server-side RBAC grants."""
        token = self.jwt.verify_bearer(authorization, now=now)
        ref_now = now or datetime.now(timezone.utc)

        with self.db.tx_context(purpose="SYSTEM_CLEANUP", subject=token.subject) as (conn, _):
            # Reject SYSTEM actor subjects unconditionally (SYSTEM has auth_subject NULL).
            prof = (
                conn.execute(
                    text("SELECT subject, actor_kind FROM fs_private.profiles WHERE subject = :subj"),
                    {"subj": str(token.subject)},
                )
                .mappings()
                .first()
            )
            if prof is None:
                raise ApiError(
                    status_code=403,
                    code="SCOPE_REQUIRED",
                    message="Authenticated principal has no provisioned workspace or demo scope",
                )
            if prof["actor_kind"] != "HUMAN":
                raise ApiError(status_code=403, code="FORBIDDEN", message="SYSTEM actors cannot authenticate")

            grants = (
                conn.execute(
                    text(
                        """
                        SELECT rg.scope_id, rg.expires_at AS grant_expires_at,
                               s.kind AS scope_kind, s.state AS scope_state,
                               s.expires_at AS scope_expires_at, r.code AS role_code
                          FROM fs_private.role_grants rg
                          JOIN fs_private.scopes s ON s.id = rg.scope_id
                          JOIN fs_private.roles r ON r.id = rg.role_id
                         WHERE rg.subject = :subj
                           AND rg.revoked_at IS NULL
                         ORDER BY r.code ASC
                        """
                    ),
                    {"subj": str(token.subject)},
                )
                .mappings()
                .all()
            )
            if not grants:
                raise ApiError(
                    status_code=403,
                    code="SCOPE_REQUIRED",
                    message="No active role grant available",
                )

            distinct_scope_ids = list(dict.fromkeys(str(g["scope_id"]) for g in grants))
            if requested_scope_id is not None:
                matching = [g for g in grants if str(g["scope_id"]) == str(requested_scope_id)]
                if not matching:
                    # Existence Oracle / IDOR defense: foreign scope selector never reveals existence.
                    raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Scope not found or unauthorized")
                chosen = matching[0]
            elif len(distinct_scope_ids) == 1:
                matching = grants
                chosen = grants[0]
            else:
                raise ApiError(
                    status_code=409,
                    code="SCOPE_REQUIRED",
                    message="Multiple active grants; explicit authorized scope selector required",
                )

            scope_id = UUID(str(chosen["scope_id"]))
            if chosen["scope_state"] != "ACTIVE" or (
                chosen["scope_expires_at"] is not None and chosen["scope_expires_at"] <= ref_now
            ):
                raise ApiError(status_code=410, code="SESSION_EXPIRED", message="Scope has expired")

            session_id: UUID | None = None
            sandbox_checker_id: UUID | None = None
            if chosen["scope_kind"] == "DEMO":
                ds = (
                    conn.execute(
                        text(
                            """
                            SELECT id, state, expires_at
                              FROM fs_private.demo_sessions
                             WHERE scope_id = :scope_id
                            """
                        ),
                        {"scope_id": str(scope_id)},
                    )
                    .mappings()
                    .first()
                )
                if ds is None or ds["state"] != "ACTIVE" or ds["expires_at"] <= ref_now:
                    raise ApiError(status_code=410, code="SESSION_EXPIRED", message="Demo session expired or inactive")
                session_id = UUID(str(ds["id"]))
                chk = conn.execute(
                    text(
                        """
                        SELECT subject FROM fs_private.profiles
                         WHERE system_purpose = 'SANDBOX_CHECKER' AND system_scope_id = :scope_id
                        """
                    ),
                    {"scope_id": str(scope_id)},
                ).scalar_one_or_none()
                if chk is not None:
                    sandbox_checker_id = UUID(str(chk))

            unexpired_grants = [
                g for g in matching if g["grant_expires_at"] is None or g["grant_expires_at"] > ref_now
            ]
            if not unexpired_grants:
                raise ApiError(
                    status_code=403,
                    code="SCOPE_REQUIRED",
                    message="All role grants in scope have expired",
                )
            chosen_role_code = str(unexpired_grants[0]["role_code"])

            perm_rows = conn.execute(
                text(
                    """
                    SELECT rp.permission_code
                      FROM fs_private.role_grants rg
                      JOIN fs_private.role_permissions rp ON rp.role_id = rg.role_id
                     WHERE rg.subject = :subj
                       AND rg.scope_id = :scope_id
                       AND rg.revoked_at IS NULL
                       AND (rg.expires_at IS NULL OR rg.expires_at > :now)
                    """
                ),
                {"subj": str(token.subject), "scope_id": str(scope_id), "now": ref_now},
            ).scalars().all()
            perms = frozenset(str(p) for p in perm_rows)

        if required_permission not in perms:
            raise ApiError(
                status_code=403,
                code="FORBIDDEN",
                message=f"Missing required permission: {required_permission}",
            )

        return AuthorizedContext(
            subject=token.subject,
            scope_id=scope_id,
            scope_kind=str(chosen["scope_kind"]),
            role_code=chosen_role_code,
            permissions=perms,
            session_id=session_id,
            sandbox_checker_id=sandbox_checker_id,
        )

    def bootstrap_demo_session(
        self,
        *,
        authorization: str | None,
        idempotency_key: str,
        scenario_id: str = "g0b-default-v1",
        correlation_id: UUID | None = None,
        now: datetime | None = None,
        inject_fault_before_commit: bool = False,
        on_after_reserve_hook: Callable[[], None] | None = None,
    ) -> tuple[int, dict[str, Any]]:
        """Execute API-005 / IS-06 atomic anonymous bootstrap under FSC-01 and §36 lock ordering."""
        token = self.jwt.verify_bearer(authorization, now=now)
        if not token.is_anonymous:
            raise ApiError(
                status_code=403,
                code="FORBIDDEN",
                message="API-005 bootstrap permits verified anonymous JWT only",
            )
        if scenario_id not in REGISTERED_SCENARIOS:
            raise ApiError(
                status_code=422,
                code="VALIDATION_ERROR",
                message=f"Unregistered scenario_id: {scenario_id!r}",
                field_errors=[{"field": "scenario_id", "message": "Must match registered catalog"}],
            )
        if not idempotency_key or len(idempotency_key) > 128:
            raise ApiError(
                status_code=422,
                code="VALIDATION_ERROR",
                message="Idempotency-Key must be 1..128 characters",
            )
        if self.orphans.is_admission_frozen():
            raise ApiError(
                status_code=503,
                code="ADMISSION_FROZEN_BACKLOG",
                message="Bootstrap admission temporarily halted pending orphan cleanup backlog",
                retryable=True,
                retry_after=30,
            )

        ref_now = now or datetime.now(timezone.utc)
        period_start = _utc_day_period(ref_now)
        req_digest = sha256_hex(
            canonical_json_bytes({"operation": "API-005", "scenario_id": scenario_id})
        )
        corr = correlation_id or uuid4()
        new_scope_id = uuid4()
        session_id = uuid4()
        checker_id = uuid4()

        def _reserve_attempt() -> tuple[int, dict[str, Any]] | UUID:
            with self.db.tx_context(
                purpose="BOOTSTRAP", scope_id=None, subject=token.subject
            ) as (conn, tracker):
                # Lock Class 1: serialize bootstrap admissions globally & verify global counter.
                tracker.acquire(LockClass.GLOBAL_QUOTA, "advisory:api_005_global")
                conn.execute(text("SELECT pg_advisory_xact_lock(900005)"))

                ensure_counter(
                    conn,
                    resource="demo_admissions",
                    period_start=period_start,
                    scope_key="global",
                    limit_value=self.global_daily_admission_limit,
                    reconciled_at=ref_now,
                )

                # Check global idempotency table FIRST if identical request already exists.
                existing_req = (
                    conn.execute(
                        text(
                            """
                            SELECT id, digest, status, created_scope_id, response, expires_at
                              FROM fs_private.idempotency_requests
                             WHERE scope_id IS NULL AND operation = 'API-005'
                               AND bootstrap_subject = :subj AND key = :key
                             FOR UPDATE
                            """
                        ),
                        {"subj": str(token.subject), "key": idempotency_key},
                    )
                    .mappings()
                    .first()
                )
                if existing_req is not None:
                    if existing_req["digest"] != req_digest:
                        raise ApiError(
                            status_code=409,
                            code="IDEMPOTENCY_CONFLICT",
                            message="Idempotency-Key reused with different bootstrap payload digest",
                        )
                    if existing_req["status"] in {"RESERVED", "PROCESSING", "PARTIAL_IN_PROGRESS"}:
                        raise ApiError(
                            status_code=409,
                            code="REQUEST_IN_PROGRESS",
                            message="Bootstrap request with same Idempotency-Key already in progress",
                            retryable=True,
                            retry_after=1,
                        )
                    if existing_req["status"] == "COMPLETED" and existing_req["response"] is not None:
                        created_sid = str(existing_req["created_scope_id"])
                        sess = (
                            conn.execute(
                                text(
                                    """
                                    SELECT ds.state, ds.expires_at
                                      FROM fs_private.demo_sessions ds
                                     WHERE ds.owner_id = :subj AND ds.scope_id = :sid
                                    """
                                ),
                                {"subj": str(token.subject), "sid": created_sid},
                            )
                            .mappings()
                            .first()
                        )
                        if sess is None or sess["state"] != "ACTIVE" or sess["expires_at"] <= ref_now:
                            raise ApiError(
                                status_code=410,
                                code="SESSION_EXPIRED",
                                message="Previously bootstrapped session expired or terminated",
                            )
                        self.orphans.mark_committed(token.subject)
                        return 200, dict(existing_req["response"])
                    if existing_req["status"] == "FAILED_TERMINAL":
                        raise ApiError(
                            status_code=503,
                            code="BOOTSTRAP_FAILED",
                            message="Previous bootstrap attempt failed terminally for this Idempotency-Key; retry with a new key",
                            retryable=True,
                        )

                # Check global active session cap & one active session per owner.
                active_owner = conn.execute(
                    text(
                        """
                        SELECT count(*) FROM fs_private.demo_sessions
                         WHERE owner_id = :subj AND state IN ('CREATED', 'ACTIVE') AND expires_at > :now
                        """
                    ),
                    {"subj": str(token.subject), "now": ref_now},
                ).scalar_one()
                if int(active_owner) > 0:
                    raise ApiError(
                        status_code=409,
                        code="ACTIVE_SESSION_EXISTS",
                        message="Anonymous owner already holds an active demo session",
                    )

                active_global = conn.execute(
                    text("SELECT fs_private.count_active_demo_sessions(:now)"),
                    {"now": ref_now},
                ).scalar_one()
                if int(active_global) >= self.global_session_cap:
                    raise ApiError(
                        status_code=429,
                        code="RATE_LIMIT",
                        message="Global concurrent demo session cap reached",
                        retryable=True,
                        retry_after=30,
                    )

                res_receipt = reserve_quota(
                    conn,
                    tracker,
                    scope_id=None,
                    operation="API-005",
                    resource="demo_admissions",
                    period_start=period_start,
                    scope_key="global",
                    amount=Decimal("1"),
                    ttl_seconds=60,
                    now=ref_now,
                )

                req_id = uuid4()
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.idempotency_requests (
                            id, scope_id, bootstrap_subject, operation, key, digest, status, expires_at
                        ) VALUES (
                            :id, NULL, :subj, 'API-005', :key, :digest, 'RESERVED', :exp
                        )
                        """
                    ),
                    {
                        "id": str(req_id),
                        "subj": str(token.subject),
                        "key": idempotency_key,
                        "digest": req_digest,
                        "exp": ref_now + timedelta(hours=24),
                    },
                )
                self.orphans.create_external_user(token.subject)
                return res_receipt.reservation_id

        phase1 = _reserve_attempt()
        if isinstance(phase1, tuple):
            return phase1
        reservation_id = phase1

        if on_after_reserve_hook is not None:
            on_after_reserve_hook()

        try:
            with self.db.tx_context(
                purpose="BOOTSTRAP", scope_id=new_scope_id, subject=token.subject
            ) as (conn, tracker):
                # Lock Class 1 -> Class 3 -> Class 4 per R03 §36 (bootstrap has no run; request after principal).
                tracker.acquire(LockClass.GLOBAL_QUOTA, "advisory:api_005_global")
                conn.execute(text("SELECT pg_advisory_xact_lock(900005)"))

                # Re-check one active owner constraint before mutation.
                active_owner = conn.execute(
                    text(
                        """
                        SELECT count(*) FROM fs_private.demo_sessions
                         WHERE owner_id = :subj AND state IN ('CREATED', 'ACTIVE') AND expires_at > :now
                        """
                    ),
                    {"subj": str(token.subject), "now": ref_now},
                ).scalar_one()
                if int(active_owner) > 0:
                    raise ApiError(
                        status_code=409,
                        code="ACTIVE_SESSION_EXISTS",
                        message="Concurrent bootstrap completed for another key",
                    )

                active_global = conn.execute(
                    text("SELECT fs_private.count_active_demo_sessions(:now)"),
                    {"now": ref_now},
                ).scalar_one()
                if int(active_global) >= self.global_session_cap:
                    raise ApiError(
                        status_code=429,
                        code="RATE_LIMIT",
                        message="Global concurrent demo session cap reached",
                        retryable=True,
                        retry_after=30,
                    )

                tracker.acquire(LockClass.PRINCIPAL_SCOPE, f"profile:{token.subject}")
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.profiles (
                            subject, actor_kind, auth_subject, system_purpose, system_scope_id, display_name
                        ) VALUES (
                            :subj, 'HUMAN', :subj, NULL, NULL, 'Demo Sandbox User'
                        )
                        ON CONFLICT (subject) DO NOTHING
                        """
                    ),
                    {"subj": str(token.subject)},
                )

                expires_at = ref_now + timedelta(minutes=15)
                tracker.acquire(LockClass.PRINCIPAL_SCOPE, f"scope:{new_scope_id}")
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.scopes (id, kind, owner_id, expires_at, state)
                        VALUES (:sid, 'DEMO', :owner, :exp, 'ACTIVE')
                        """
                    ),
                    {"sid": str(new_scope_id), "owner": str(token.subject), "exp": expires_at},
                )

                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.demo_sessions (id, scope_id, owner_id, expires_at, state)
                        VALUES (:sess_id, :sid, :owner, :exp, 'ACTIVE')
                        """
                    ),
                    {
                        "sess_id": str(session_id),
                        "sid": str(new_scope_id),
                        "owner": str(token.subject),
                        "exp": expires_at,
                    },
                )

                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.profiles (
                            subject, actor_kind, auth_subject, system_purpose, system_scope_id, display_name
                        ) VALUES (
                            :cid, 'SYSTEM', NULL, 'SANDBOX_CHECKER', :sid, 'Scoped Sandbox Checker'
                        )
                        """
                    ),
                    {"cid": str(checker_id), "sid": str(new_scope_id)},
                )

                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.role_grants (id, subject, role_id, scope_id, granted_by, expires_at)
                        VALUES (:gid, :subj, :role_id, :sid, :by_actor, :exp)
                        """
                    ),
                    {
                        "gid": str(uuid4()),
                        "subj": str(token.subject),
                        "role_id": str(DEMO_ROLE_UUID),
                        "sid": str(new_scope_id),
                        "by_actor": str(BOOTSTRAP_ACTOR_UUID),
                        "exp": expires_at,
                    },
                )

                self._provision_initial_scope_bundle(
                    conn,
                    scope_id=new_scope_id,
                    maker_id=token.subject,
                    checker_id=checker_id,
                    ref_now=ref_now,
                )

                response_body = {
                    "id": str(session_id),
                    "scope_id": str(new_scope_id),
                    "state": "ACTIVE",
                    "expires_at": expires_at.isoformat(),
                    "limits": {
                        "max_batch_size": 5,
                        "max_events_per_session": 500,
                        "daily_global_cap": 1000,
                        "session_ttl_minutes": 15,
                    },
                    "version": 1,
                    "mode": "DEMO",
                    "scenario_id": scenario_id,
                }

                # Fault injection hook AFTER provisioning inside uncommitted tx to prove F-B03 rollback!
                if inject_fault_before_commit:
                    raise RuntimeError("F-B03 simulated pre-commit bootstrap failure")

                tracker.acquire(LockClass.RUN_LEASE_IDEMP, f"idemp:{token.subject}:{idempotency_key}")
                conn.execute(
                    text(
                        """
                        UPDATE fs_private.idempotency_requests
                           SET status = 'COMPLETED',
                               created_scope_id = :sid,
                               response = CAST(:resp AS jsonb),
                               updated_at = now()
                         WHERE scope_id IS NULL AND operation = 'API-005'
                           AND bootstrap_subject = :subj AND key = :key
                        """
                    ),
                    {
                        "sid": str(new_scope_id),
                        "resp": json.dumps(response_body),
                        "subj": str(token.subject),
                        "key": idempotency_key,
                    },
                )

                tracker.acquire(LockClass.BUSINESS_AUDIT_OUTBOX, f"audit:{new_scope_id}")
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.audit_logs (
                            id, scope_id, actor_id, action, target_type, target_id, before_after, correlation_id
                        ) VALUES (
                            :id, :sid, :actor, 'DEMO_SESSION_BOOTSTRAPPED', 'SESSION', :sess_id, CAST(:ba AS jsonb), :corr
                        )
                        """
                    ),
                    {
                        "id": str(uuid4()),
                        "sid": str(new_scope_id),
                        "actor": str(token.subject),
                        "sess_id": str(session_id),
                        "ba": json.dumps({"scenario_id": scenario_id, "role": "D"}),
                        "corr": str(corr),
                    },
                )

        except Exception as exc:
            # F-B03: Transaction rolled back atomically; settle conservative admission debit & record FAILED_TERMINAL!
            with self.db.tx_context(purpose="GLOBAL_SETTLEMENT", subject=token.subject) as (conn, tracker):
                settle_reservation(
                    conn,
                    tracker,
                    reservation_id=reservation_id,
                    actual_consumed=Decimal("1"),
                    observation_revision=1,
                    source="api_005_failed_attempt",
                    correlation_id=corr,
                )
            with self.db.tx_context(purpose="BOOTSTRAP", scope_id=None, subject=token.subject) as (conn, _):
                conn.execute(
                    text(
                        """
                        UPDATE fs_private.idempotency_requests
                           SET status = 'FAILED_TERMINAL',
                               response = CAST(:resp AS jsonb),
                               updated_at = now()
                         WHERE scope_id IS NULL AND operation = 'API-005'
                           AND bootstrap_subject = :subj AND key = :key
                        """
                    ),
                    {
                        "resp": json.dumps(
                            {"code": "BOOTSTRAP_FAILED", "message": "Bootstrap transaction rolled back before commit"}
                        ),
                        "subj": str(token.subject),
                        "key": idempotency_key,
                    },
                )
            if isinstance(exc, ApiError):
                raise
            raise ApiError(
                status_code=503,
                code="BOOTSTRAP_FAILED",
                message="Bootstrap rolled back before commit; zero orphan DB state created",
                retryable=True,
            ) from exc

        self.orphans.mark_committed(token.subject)
        with self.db.tx_context(purpose="GLOBAL_SETTLEMENT", subject=token.subject) as (conn, tracker):
            settle_reservation(
                conn,
                tracker,
                reservation_id=reservation_id,
                actual_consumed=Decimal("1"),
                observation_revision=1,
                source="api_005_committed",
                correlation_id=corr,
            )
        return 201, response_body

    def _provision_initial_scope_bundle(
        self,
        conn: Connection,
        *,
        scope_id: UUID,
        maker_id: UUID,
        checker_id: UUID,
        ref_now: datetime,
    ) -> UUID:
        policy_id = uuid4()
        pv_id = uuid4()
        bundle_id = uuid4()
        policy_cfg = {
            "policy_profile": "g0b_poc_cost_matrix_v1",
            "mandatory_review_prior_count_gte": 3,
            "costs": {"APPROVE_F": 100.0, "DECLINE_L": 100.0, "VERIFY": 90.0, "REVIEW": 80.0},
        }
        policy_hash = sha256_hex(canonical_json_bytes({"scope_id": str(scope_id), "config": policy_cfg}))

        conn.execute(
            text(
                """
                INSERT INTO fs_private.policies (id, scope_id, name, dataset_profile)
                VALUES (:pid, :sid, 'g0b-poc-cost-matrix', 'synthetic_demo')
                """
            ),
            {"pid": str(policy_id), "sid": str(scope_id)},
        )
        conn.execute(
            text(
                """
                INSERT INTO fs_private.policy_versions (
                    id, scope_id, policy_id, version, hash, status, config, maker
                ) VALUES (
                    :pvid, :sid, :pid, 1, :phash, 'ACTIVE', CAST(:cfg AS jsonb), :maker
                )
                """
            ),
            {
                "pvid": str(pv_id),
                "sid": str(scope_id),
                "pid": str(policy_id),
                "phash": policy_hash,
                "cfg": json.dumps(policy_cfg),
                "maker": str(maker_id),
            },
        )
        bundle_manifest = {
            "bundle_id": str(bundle_id),
            "scope_id": str(scope_id),
            "model_content_hash": P1_CONTENT_HASH,
            "artifact_hash": MODEL_ARTIFACT_SHA256,
            "policy_hash": policy_hash,
        }
        bundle_content_hash = sha256_hex(canonical_json_bytes(bundle_manifest))
        conn.execute(
            text(
                """
                INSERT INTO fs_private.release_bundles (
                    id, scope_id, model_version_id, feature_manifest_id, calibration_id,
                    policy_version_id, content_hash, manifest, status
                ) VALUES (
                    :bid, :sid, :mvid, :fmid, :cid, :pvid, :chash, CAST(:man AS jsonb), 'ACTIVE'
                )
                """
            ),
            {
                "bid": str(bundle_id),
                "sid": str(scope_id),
                "mvid": str(DEFAULT_MODEL_VERSION_UUID),
                "fmid": str(DEFAULT_FEATURE_MANIFEST_UUID),
                "cid": str(DEFAULT_CALIBRATION_UUID),
                "pvid": str(pv_id),
                "chash": bundle_content_hash,
                "man": json.dumps(bundle_manifest),
            },
        )
        approval_id = uuid4()
        conn.execute(
            text(
                """
                INSERT INTO fs_private.approvals (
                    id, scope_id, target_type, policy_version_id, target_hash, target_revision,
                    simulated, maker, checker, result, reason
                ) VALUES (
                    :aid, :sid, 'POLICY', :pvid, :phash, 1, true, :maker, :checker,
                    'APPROVED', 'Initial sandbox bootstrap simulated policy approval'
                )
                """
            ),
            {
                "aid": str(approval_id),
                "sid": str(scope_id),
                "pvid": str(pv_id),
                "phash": policy_hash,
                "maker": str(maker_id),
                "checker": str(checker_id),
            },
        )
        pa_id = uuid4()
        conn.execute(
            text(
                """
                INSERT INTO fs_private.policy_activations (
                    id, scope_id, policy_version_id, bundle_id, approval_id, effective_at
                ) VALUES (
                    :paid, :sid, :pvid, :bid, :aid, :eff
                )
                """
            ),
            {
                "paid": str(pa_id),
                "sid": str(scope_id),
                "pvid": str(pv_id),
                "bid": str(bundle_id),
                "aid": str(approval_id),
                "eff": ref_now,
            },
        )
        ma_id = uuid4()
        envelope_hash = sha256_hex(
            canonical_json_bytes(
                {
                    "scope_id": str(scope_id),
                    "bundle_id": str(bundle_id),
                    "content_hash": bundle_content_hash,
                    "artifact_hash": MODEL_ARTIFACT_SHA256,
                    "environment": "LOCAL",
                    "dataset_profile": "synthetic_demo",
                }
            )
        )
        conn.execute(
            text(
                """
                INSERT INTO fs_private.model_activations (
                    id, scope_id, environment, dataset_profile, bundle_id, approval_id,
                    deployment_ref, artifact_hash, content_hash, release_envelope_hash,
                    verified_at, golden_report_hash, effective_at
                ) VALUES (
                    :maid, :sid, 'LOCAL', 'synthetic_demo', :bid, :aid,
                    'local-p2-serving-v1', :ahash, :chash, :ehash, :v_at, :ghash, :eff
                )
                """
            ),
            {
                "maid": str(ma_id),
                "sid": str(scope_id),
                "bid": str(bundle_id),
                "aid": str(approval_id),
                "ahash": MODEL_ARTIFACT_SHA256,
                "chash": bundle_content_hash,
                "ehash": envelope_hash,
                "v_at": ref_now,
                "ghash": P1_GOLDEN_HASH,
                "eff": ref_now,
            },
        )
        conn.execute(
            text(
                """
                INSERT INTO fs_private.active_pointers (
                    scope_id, environment, dataset_profile, activation_id, policy_activation_id, version
                ) VALUES (
                    :sid, 'LOCAL', 'synthetic_demo', :maid, :paid, 1
                )
                """
            ),
            {"sid": str(scope_id), "maid": str(ma_id), "paid": str(pa_id)},
        )
        return bundle_id

    def terminate_or_expire_scope(
        self,
        *,
        scope_id: UUID,
        state: str = "TERMINATED",
        now: datetime | None = None,
    ) -> None:
        """Immediately terminate or back-date expiry of a scope/session (TC-14 / TC-20)."""
        if state not in {"TERMINATED", "EXPIRED"}:
            raise ValueError("state must be TERMINATED or EXPIRED")
        ref_now = now or datetime.now(timezone.utc)
        scope_state = "EXPIRED"
        with self.db.tx_context(purpose="SYSTEM_CLEANUP", scope_id=scope_id) as (conn, _):
            conn.execute(
                text(
                    """
                    UPDATE fs_private.demo_sessions
                       SET state = :s_state,
                           expires_at = LEAST(expires_at, :now),
                           version = version + 1,
                           updated_at = now()
                     WHERE scope_id = :sid
                    """
                ),
                {"s_state": state, "now": ref_now, "sid": str(scope_id)},
            )
            conn.execute(
                text(
                    """
                    UPDATE fs_private.scopes
                       SET state = :sc_state,
                           expires_at = COALESCE(LEAST(expires_at, :now), :now),
                           version = version + 1,
                           updated_at = now()
                     WHERE id = :sid
                    """
                ),
                {"sc_state": scope_state, "now": ref_now, "sid": str(scope_id)},
            )

    def purge_scope_fk_safe(self, *, scope_id: UUID, batch_limit: int = 50) -> dict[str, int]:
        """Bounded FK-safe scope teardown requiring zero unsettled reservations (R03 §22 / TC-38)."""
        if batch_limit < 1:
            raise ValueError("batch_limit must be >= 1")
        deleted: dict[str, int] = {}
        with self.db.tx_context(purpose="SYSTEM_CLEANUP", scope_id=scope_id) as (conn, _):
            conn.execute(
                text("SELECT id FROM fs_private.scopes WHERE id = :sid FOR UPDATE"),
                {"sid": str(scope_id)},
            )
            unsettled = conn.execute(
                text(
                    """
                    SELECT count(*) FROM fs_private.quota_reservations
                     WHERE scope_id = :sid AND state = 'RESERVED'
                    """
                ),
                {"sid": str(scope_id)},
            ).scalar_one()
            if int(unsettled) > 0:
                raise ApiError(
                    status_code=409,
                    code="INVALID_STATE",
                    message="Cannot purge scope while RESERVED quota_reservations remain unsettled",
                )

            conn.execute(
                text("UPDATE fs_private.feedback_labels SET supersedes = NULL WHERE scope_id = :sid"),
                {"sid": str(scope_id)},
            )
            ordered_scoped_tables = (
                "audit_logs",
                "dead_letters",
                "events_inbox",
                "events_outbox",
                "active_pointers",
                "model_activations",
                "policy_activations",
                "approvals",
                "case_events",
                "case_revisions",
                "cases",
                "alert_events",
                "alerts",
                "review_slots",
                "rule_executions",
                "decisions",
                "feature_snapshots",
                "feature_state",
                "feedback_labels",
                "transactions",
                "entities",
                "review_capacity",
                "replay_leases",
                "usage_metrics",
                "system_events",
                "quota_reservations",
                "idempotency_requests",
                "replay_runs",
                "release_bundles",
                "risk_rules",
                "policy_versions",
                "policies",
                "role_grants",
                "demo_sessions",
            )
            self_fk_cols = {
                "model_activations": "previous_id",
                "policy_activations": "replaced_id",
            }
            for tbl in ordered_scoped_tables:
                total_deleted = 0
                ref_col = self_fk_cols.get(tbl)
                while True:
                    if ref_col is not None:
                        res = conn.execute(
                            text(
                                f"DELETE FROM fs_private.{tbl} t WHERE t.ctid IN ("
                                f"  SELECT x.ctid FROM fs_private.{tbl} x"
                                f"   WHERE x.scope_id = :sid"
                                f"     AND NOT EXISTS ("
                                f"       SELECT 1 FROM fs_private.{tbl} c WHERE c.{ref_col} = x.id"
                                f"     )"
                                f"   LIMIT :lim"
                                f")"
                            ),
                            {"sid": str(scope_id), "lim": batch_limit},
                        )
                    else:
                        res = conn.execute(
                            text(
                                f"DELETE FROM fs_private.{tbl} WHERE ctid IN ("
                                f"  SELECT ctid FROM fs_private.{tbl} WHERE scope_id = :sid LIMIT :lim"
                                f")"
                            ),
                            {"sid": str(scope_id), "lim": batch_limit},
                        )
                    cnt = int(res.rowcount or 0)
                    total_deleted += cnt
                    if cnt == 0 or (ref_col is None and cnt < batch_limit):
                        break
                deleted[tbl] = total_deleted

            conn.execute(
                text(
                    """
                    UPDATE fs_private.idempotency_requests
                       SET created_scope_id = NULL
                     WHERE created_scope_id = :sid
                    """
                ),
                {"sid": str(scope_id)},
            )
            checker_ids = conn.execute(
                text(
                    """
                    SELECT subject FROM fs_private.profiles
                     WHERE system_purpose = 'SANDBOX_CHECKER' AND system_scope_id = :sid
                    """
                ),
                {"sid": str(scope_id)},
            ).scalars().all()
            conn.execute(
                text("DELETE FROM fs_private.profiles WHERE system_scope_id = :sid"),
                {"sid": str(scope_id)},
            )
            deleted["sandbox_checkers"] = len(checker_ids)
            sc_del = conn.execute(text("DELETE FROM fs_private.scopes WHERE id = :sid"), {"sid": str(scope_id)})
            deleted["scopes"] = int(sc_del.rowcount or 0)
        return deleted
