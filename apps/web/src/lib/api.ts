export interface HealthResponse {
  status: string;
  active_bundle_id?: string | null;
  db_bound?: boolean;
  runtime_mode?: string;
}

export interface ScoreResponse {
  bundle_id?: string;
  probability?: number | null;
  risk_score?: number | null;
  band?: string;
  action?: string;
  reason_code?: string;
  latency_ms?: number;
  [key: string]: unknown;
}

export interface TransactionRecord {
  tx_id: string;
  amount: number;
  band: string;
  action: string;
  risk_score: number | null;
  event_time?: string;
}

export interface ApiErrorShape {
  status: number;
  code: string;
  message: string;
}

const API_BASE = '/api/backend';

async function parseJsonSafe(res: Response) {
  try {
    return await res.json();
  } catch {
    return null;
  }
}

export async function fetchBackendHealth(): Promise<{
  ok: boolean;
  data?: HealthResponse;
  error?: ApiErrorShape;
}> {
  try {
    const res = await fetch(`${API_BASE}/health`, { cache: 'no-store' });
    const body = await parseJsonSafe(res);
    if (!res.ok) {
      return {
        ok: false,
        error: {
          status: res.status,
          code: body?.code || 'HEALTH_ERROR',
          message: body?.message || `HTTP ${res.status}`,
        },
      };
    }
    return { ok: true, data: body as HealthResponse };
  } catch (err) {
    return {
      ok: false,
      error: {
        status: 0,
        code: 'BACKEND_UNREACHABLE',
        message: err instanceof Error ? err.message : 'FastAPI backend not reachable',
      },
    };
  }
}

export async function postLocalScore(payload: {
  amount: number;
  prior_count_24h: number;
  review_slots_available: number;
}): Promise<{ ok: boolean; data?: ScoreResponse; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/local/poc/score`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        features: {
          amount: payload.amount,
          prior_count_24h: payload.prior_count_24h,
        },
        review_slots_available: payload.review_slots_available,
      }),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) {
      return {
        ok: false,
        error: {
          status: res.status,
          code: body?.code || 'SCORE_ERROR',
          message: body?.message || body?.detail || `HTTP ${res.status}`,
        },
      };
    }
    return { ok: true, data: body as ScoreResponse };
  } catch (err) {
    return {
      ok: false,
      error: {
        status: 0,
        code: 'BACKEND_UNREACHABLE',
        message: err instanceof Error ? err.message : 'FastAPI backend not reachable',
      },
    };
  }
}

export async function fetchTransactions(): Promise<{
  ok: boolean;
  items: TransactionRecord[];
  error?: ApiErrorShape;
}> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/transactions?limit=16`, { cache: 'no-store' });
    const body = await parseJsonSafe(res);
    if (!res.ok) {
      return {
        ok: false,
        items: [],
        error: {
          status: res.status,
          code: body?.code || 'TX_UNAVAILABLE',
          message: body?.message || `HTTP ${res.status}`,
        },
      };
    }
    const items = Array.isArray(body?.items) ? body.items : Array.isArray(body) ? body : [];
    return { ok: true, items };
  } catch (err) {
    return {
      ok: false,
      items: [],
      error: {
        status: 0,
        code: 'BACKEND_UNREACHABLE',
        message: err instanceof Error ? err.message : 'FastAPI backend not reachable',
      },
    };
  }
}
