"""Minimal Vercel serverless ASGI entrypoint for G0b P3/P4 preview validation."""

import os
from pathlib import Path
import sys
from typing import Any

from fastapi import FastAPI
from fastapi.responses import JSONResponse

_REPO_ROOT = Path(__file__).resolve().parents[1]
for _rel in ("packages/domain", "packages/features", "services/api"):
    _candidate = str(_REPO_ROOT / _rel)
    if _candidate not in sys.path:
        sys.path.insert(0, _candidate)

from fraudshield_serving.app import ScoreRequest, health as serving_health, score as serving_score  # noqa: E402


def create_vercel_app(*, dsn: str | None = None, serving_only: bool | None = None) -> FastAPI:
    """Build combined thin-DB FastAPI app for Vercel preview, failing closed when DB config is absent outside LOCAL."""
    resolved_dsn = dsn or os.environ.get("FS_API_DSN") or os.environ.get("DATABASE_URL")
    runtime_mode = os.environ.get("FS_RUNTIME_MODE", "").strip().upper()
    allow_serving_only = (
        serving_only
        if serving_only is not None
        else (os.environ.get("FS_P3_SERVING_ONLY", "0").strip() == "1" or runtime_mode == "LOCAL")
    )

    if resolved_dsn:
        from fraudshield_api.app import create_app
        from fraudshield_api.db import DatabaseManager

        db_mgr = DatabaseManager(dsn=resolved_dsn, use_null_pool=True)
        app = create_app(db=db_mgr)
    else:
        if not allow_serving_only:
            raise RuntimeError(
                "FS_API_DSN or DATABASE_URL must be configured when FS_RUNTIME_MODE != LOCAL (or set FS_P3_SERVING_ONLY=1 for P3 smoke)"
            )
        app = FastAPI(title="FRAUDSHIELD G0b P3 Preview (Serving-Only)", version="0.3.0-p3-smoke")

        @app.api_route("/api/v1/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
        def api_db_not_configured(path: str) -> JSONResponse:
            return JSONResponse(
                status_code=503,
                content={
                    "code": "DB_NOT_CONFIGURED",
                    "message": "Database backend not bound to this isolated P3 serving preview",
                    "request_id": "p3-serving-only",
                    "field_errors": [],
                    "retryable": False,
                },
                headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
            )

    @app.get("/health")
    def p3_health() -> dict[str, Any]:
        payload = serving_health()
        payload["db_bound"] = bool(resolved_dsn)
        payload["runtime_mode"] = os.environ.get("FS_RUNTIME_MODE", "LOCAL")
        return payload

    @app.post("/local/poc/score")
    def p3_score(req: ScoreRequest) -> dict[str, Any]:
        return serving_score(req)

    return app


app = create_vercel_app()
