"""PostgreSQL 16 connection pool, transaction-local SET LOCAL context, and §36 lock enforcement."""

from contextlib import contextmanager
from dataclasses import dataclass, field
from enum import IntEnum
import os
import random
import ssl
import time
from typing import Any, Callable, Iterator
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from uuid import UUID

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import DBAPIError
from sqlalchemy.pool import NullPool, QueuePool

from .errors import LockOrderViolationError

DEFAULT_API_DSN = "postgresql+psycopg2://fs_api_role:fs_local_api_pw_dev@127.0.0.1:5433/fraudshield_p2"


def _extract_pgcode(exc: DBAPIError) -> str | None:
    """Extract PostgreSQL SQLSTATE across psycopg2 (.pgcode), psycopg (.sqlstate), and pg8000 (.args[0]['C'])."""
    orig = getattr(exc, "orig", None)
    if orig is None:
        return None
    code = getattr(orig, "pgcode", None) or getattr(orig, "sqlstate", None)
    if isinstance(code, str) and code:
        return code
    args = getattr(orig, "args", ())
    if args and isinstance(args[0], dict):
        val = args[0].get("C")
        if isinstance(val, str) and val:
            return val
    return None


def _normalize_dsn_and_connect_args(dsn: str) -> tuple[str, dict[str, Any]]:
    """Normalize pg8000/Supavisor SSL params safely without passing invalid psycopg2-only query args."""
    if "+pg8000" not in dsn:
        return dsn, {}
    parsed = urlsplit(dsn)
    params = dict(parse_qsl(parsed.query, keep_blank_values=True))
    connect_args: dict[str, Any] = {}
    sslmode = params.pop("sslmode", None)
    if sslmode and sslmode.lower() in {"require", "verify-ca", "verify-full"}:
        ctx = ssl.create_default_context()
        if sslmode.lower() == "require":
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
        connect_args["ssl_context"] = ctx
    clean_query = urlencode(params)
    normalized = urlunsplit((parsed.scheme, parsed.netloc, parsed.path, clean_query, parsed.fragment))
    return normalized, connect_args


class LockClass(IntEnum):
    """Canonical R03 §36 / FSC-02 cross-operation lock acquisition order (1 -> 7)."""

    GLOBAL_QUOTA = 1
    SCOPED_QUOTA = 2
    PRINCIPAL_SCOPE = 3
    RUN_LEASE_IDEMP = 4
    CAPACITY_APPROVAL = 5
    FEATURE_KEY = 6
    BUSINESS_AUDIT_OUTBOX = 7


@dataclass
class LockOrderTracker:
    """Enforces monotonic ascending lock classes and ascending keys within each class."""

    acquired: list[tuple[int, str]] = field(default_factory=list)

    def acquire(self, lock_class: LockClass, resource_key: str) -> None:
        cls_val = int(lock_class)
        norm_key = str(resource_key)
        if self.acquired:
            prev_cls, prev_key = self.acquired[-1]
            if cls_val < prev_cls:
                raise LockOrderViolationError(
                    f"Canonical §36 lock inversion: attempted class {cls_val} ({norm_key}) "
                    f"after class {prev_cls} ({prev_key})"
                )
            if cls_val == prev_cls and norm_key < prev_key:
                raise LockOrderViolationError(
                    f"Non-canonical key order within lock class {cls_val}: {norm_key!r} < {prev_key!r}"
                )
        self.acquired.append((cls_val, norm_key))


class DatabaseManager:
    """Manages SQLAlchemy QueuePool using restricted NOBYPASSRLS backend role."""

    def __init__(
        self,
        dsn: str | None = None,
        *,
        pool_size: int = 10,
        max_overflow: int = 15,
        use_null_pool: bool | None = None,
    ) -> None:
        env_dsn = os.environ.get("FS_API_DSN")
        runtime_mode = os.environ.get("FS_RUNTIME_MODE", "").strip().upper()
        if runtime_mode != "LOCAL" and not (dsn or env_dsn):
            raise RuntimeError("FS_API_DSN must be explicitly configured when FS_RUNTIME_MODE != LOCAL")
        resolved_dsn = dsn or env_dsn or DEFAULT_API_DSN
        normalized_dsn, connect_args = _normalize_dsn_and_connect_args(resolved_dsn)
        self.dsn = normalized_dsn
        null_pool_mode = (
            use_null_pool
            if use_null_pool is not None
            else os.environ.get("FS_DB_POOL_MODE", "").strip().lower() == "null"
        )
        engine_kwargs: dict[str, Any] = {
            "pool_pre_ping": True,
            "future": True,
            "connect_args": connect_args,
        }
        if null_pool_mode:
            engine_kwargs["poolclass"] = NullPool
        else:
            engine_kwargs["poolclass"] = QueuePool
            engine_kwargs["pool_size"] = pool_size
            engine_kwargs["max_overflow"] = max_overflow
        self.engine: Engine = create_engine(normalized_dsn, **engine_kwargs)

    def dispose(self) -> None:
        self.engine.dispose()

    @contextmanager
    def tx_context(
        self,
        *,
        purpose: str,
        scope_id: str | UUID | None = None,
        subject: str | UUID | None = None,
        lock_tracker: LockOrderTracker | None = None,
        isolation_level: str | None = None,
    ) -> Iterator[tuple[Connection, LockOrderTracker]]:
        """Open a PostgreSQL transaction and bind parameterized SET LOCAL RLS context."""
        tracker = lock_tracker if lock_tracker is not None else LockOrderTracker()
        scope_str = str(scope_id) if scope_id is not None else ""
        subject_str = str(subject) if subject is not None else ""

        with self.engine.connect() as conn:
            if isolation_level is not None:
                conn = conn.execution_options(isolation_level=isolation_level)
            with conn.begin():
                conn.execute(
                    text(
                        """
                        SELECT
                            set_config('app.current_purpose', :purpose, true),
                            set_config('app.current_scope_id', :scope_id, true),
                            set_config('app.current_subject', :subject, true)
                        """
                    ),
                    {
                        "purpose": purpose,
                        "scope_id": scope_str,
                        "subject": subject_str,
                    },
                )
                yield conn, tracker

    def run_with_serialization_retry(
        self,
        fn: Callable[[int], Any],
        *,
        max_attempts: int = 4,
        base_backoff_s: float = 0.015,
    ) -> tuple[Any, int]:
        """Retry bounded Postgres SQLSTATE 40001/40P01 conflicts with jitter (TC-28)."""
        attempt = 0
        while True:
            attempt += 1
            try:
                return fn(attempt), attempt
            except DBAPIError as exc:
                pgcode = _extract_pgcode(exc)
                if pgcode not in {"40001", "40P01"} or attempt >= max_attempts:
                    raise
                delay = base_backoff_s * (2 ** (attempt - 1)) + random.uniform(0.0, 0.01)
                time.sleep(delay)
