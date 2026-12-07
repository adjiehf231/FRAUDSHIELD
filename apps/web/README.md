# apps/web

Next.js + TypeScript Precision Finance frontend implementing the **Carbon v1.4 (Frosted Bento + Ambient Slate)** Design System (`src/styles/tokens.css`, `src/styles/carbon-v14.css`) and a partial vertical slice wired to `api/index.py` (`/health`, `/local/poc/score`, `/api/v1/transactions`).

## Local Development

```bash
# Terminal 1: Start FastAPI serving/API preview
uvicorn api.index:app --reload --port 8000

# Terminal 2: Start Next.js web app
npm --prefix apps/web run dev
```

`FS_API_ORIGIN` defaults to `http://127.0.0.1:8000` (proxied via `/api/backend/*`).
