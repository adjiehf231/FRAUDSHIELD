# apps/web

Next.js + TypeScript Precision Finance frontend implementing the **Carbon v1.4 (Frosted Bento + Ambient Slate)** Design System (`src/styles/tokens.css`, `src/styles/carbon-v14.css`) and vertical slices wired to `api/index.py`.

## Local Development

```powershell
# Terminal 1: Start FastAPI serving/API preview (Postgres 16 on :5433)
$env:FS_RUNTIME_MODE = "LOCAL"
$env:FS_API_DSN = "postgresql://fs_api_role:fs_local_api_pw_dev@127.0.0.1:5433/fraudshield_p2"
$env:FS_API_JWT_SECRET = "local-g0b-p2-api-jwt-secret-min-32-chars"
python -m uvicorn api.index:app --reload --port 8000

# Terminal 2: Start Next.js web app (requires explicit FS_RUNTIME_MODE=LOCAL & FS_API_JWT_SECRET)
$env:FS_RUNTIME_MODE = "LOCAL"
$env:FS_API_JWT_SECRET = "local-g0b-p2-api-jwt-secret-min-32-chars"
npm --prefix apps/web run dev
```

`FS_API_ORIGIN` defaults to `http://127.0.0.1:8000` (proxied via `/api/backend/*`). `/api/local-session` fails closed (`403`) unless `FS_RUNTIME_MODE=LOCAL` is explicitly configured.
