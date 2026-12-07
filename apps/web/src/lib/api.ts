export interface HealthResponse {
  status: string;
  active_bundle_id?: string | null;
  db_bound?: boolean;
  runtime_mode?: string;
}

export interface DemoSession {
  access_token: string;
  scope_id: string;
  session_id?: string;
  role?: string;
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
  decision_id?: string;
  amount: number;
  band: string;
  action: string;
  risk_score: number | null;
  event_time?: string;
}

export interface ReplayRunState {
  run_id: string;
  state: string;
  cursor: number;
  version: number;
}

export interface QuotaItem {
  resource: string;
  scope_key: string;
  used: number;
  reserved: number;
  limit_value: number;
  reconciled_at?: string | null;
}

export interface ExplanationResponse {
  decision_id: string;
  decision_status: string;
  explanation_status: string;
  method: string;
  base_margin: number;
  raw_margin: number | null;
  calibrated_p: number | null;
  contributions: Array<{ feature: string; value: number; contribution: number }>;
  note: string;
}

export interface ApiErrorShape {
  status: number;
  code: string;
  message: string;
}

const API_BASE = '/api/backend';

function authHeaders(session?: DemoSession | null, idempotent = false): Record<string, string> {
  const h: Record<string, string> = { 'Content-Type': 'application/json' };
  if (session?.access_token) h.Authorization = `Bearer ${session.access_token}`;
  if (session?.scope_id) h['X-Scope-Id'] = session.scope_id;
  if (idempotent) {
    h['Idempotency-Key'] =
      typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
        ? crypto.randomUUID()
        : `fs-${Date.now()}-${Math.random().toString(16).slice(2)}`;
  }
  return h;
}

async function parseJsonSafe(res: Response) {
  try {
    return await res.json();
  } catch {
    return null;
  }
}

function toErr(res: Response, body: Record<string, unknown> | null, fallbackCode: string): ApiErrorShape {
  return {
    status: res.status,
    code: String(body?.code || fallbackCode),
    message: String(body?.message || body?.detail || `HTTP ${res.status}`),
  };
}

export async function fetchBackendHealth(): Promise<{
  ok: boolean;
  data?: HealthResponse;
  error?: ApiErrorShape;
}> {
  try {
    const res = await fetch(`${API_BASE}/health`, { cache: 'no-store' });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'HEALTH_ERROR') };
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

export async function createDemoSession(scenarioId = 'g0b-default-v1'): Promise<{
  ok: boolean;
  data?: DemoSession;
  error?: ApiErrorShape;
}> {
  try {
    const res = await fetch('/api/local-session', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scenario_id: scenarioId }),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'SESSION_ERROR') };
    return { ok: true, data: body as DemoSession };
  } catch (err) {
    return {
      ok: false,
      error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) },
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
    if (!res.ok) return { ok: false, error: toErr(res, body, 'SCORE_ERROR') };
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

export async function fetchTransactions(session?: DemoSession | null): Promise<{
  ok: boolean;
  items: TransactionRecord[];
  error?: ApiErrorShape;
}> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/transactions?limit=16`, {
      cache: 'no-store',
      headers: authHeaders(session),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, items: [], error: toErr(res, body, 'TX_UNAVAILABLE') };
    const items = Array.isArray(body?.items) ? body.items : Array.isArray(body) ? body : [];
    return { ok: true, items };
  } catch (err) {
    return {
      ok: false,
      items: [],
      error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) },
    };
  }
}

export async function startReplay(session: DemoSession, scenarioId = 'F-R01'): Promise<{
  ok: boolean;
  data?: ReplayRunState;
  error?: ApiErrorShape;
}> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/replay/start`, {
      method: 'POST',
      headers: authHeaders(session, true),
      body: JSON.stringify({ scenario_id: scenarioId, initial_cursor: 0 }),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'REPLAY_START_ERROR') };
    return { ok: true, data: body as ReplayRunState };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function runReplayBatch(
  session: DemoSession,
  runId: string,
  expectedCursor: number,
  batchSize = 2,
): Promise<{ ok: boolean; data?: Record<string, unknown>; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/replay/batch`, {
      method: 'POST',
      headers: authHeaders(session, true),
      body: JSON.stringify({ run_id: runId, expected_cursor: expectedCursor, batch_size: batchSize }),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'REPLAY_BATCH_ERROR') };
    return { ok: true, data: body as Record<string, unknown> };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function controlReplay(
  session: DemoSession,
  runId: string,
  action: 'PAUSE' | 'RESUME' | 'STOP',
  expectedVersion: number,
): Promise<{ ok: boolean; data?: Record<string, unknown>; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/replay/control`, {
      method: 'POST',
      headers: authHeaders(session, true),
      body: JSON.stringify({ run_id: runId, action, expected_version: expectedVersion }),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'REPLAY_CTRL_ERROR') };
    return { ok: true, data: body as Record<string, unknown> };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function createCase(
  session: DemoSession,
  decisionId: string,
  proposedDisposition: string,
  reason: string,
): Promise<{ ok: boolean; data?: Record<string, unknown>; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/cases`, {
      method: 'POST',
      headers: authHeaders(session),
      body: JSON.stringify({
        decision_id: decisionId,
        proposed_disposition: proposedDisposition,
        reason,
      }),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'CASE_CREATE_ERROR') };
    return { ok: true, data: body as Record<string, unknown> };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function approveCaseDecision(
  session: DemoSession,
  caseId: string,
  payload: {
    target_revision: number;
    target_hash: string;
    result: 'APPROVED' | 'RETURNED';
    reason: string;
    simulated?: boolean;
  },
): Promise<{ ok: boolean; data?: Record<string, unknown>; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/cases/${caseId}/decision`, {
      method: 'POST',
      headers: authHeaders(session),
      body: JSON.stringify({
        target_revision: payload.target_revision,
        target_hash: payload.target_hash,
        result: payload.result,
        reason: payload.reason,
        environment: 'LOCAL',
        simulated: payload.simulated ?? true,
      }),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'CASE_DECISION_ERROR') };
    return { ok: true, data: body as Record<string, unknown> };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function approvePolicy(
  session: DemoSession,
  policyVersionId: string,
  payload: {
    target_revision: number;
    target_hash: string;
    result: 'APPROVED' | 'RETURNED';
    reason: string;
    simulated?: boolean;
  },
): Promise<{ ok: boolean; data?: Record<string, unknown>; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/policies/${policyVersionId}/approve`, {
      method: 'POST',
      headers: authHeaders(session),
      body: JSON.stringify({
        target_revision: payload.target_revision,
        target_hash: payload.target_hash,
        result: payload.result,
        reason: payload.reason,
        environment: 'LOCAL',
        simulated: payload.simulated ?? true,
      }),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'POLICY_APPROVE_ERROR') };
    return { ok: true, data: body as Record<string, unknown> };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function fetchDecisionExplanation(
  session: DemoSession,
  decisionId: string,
): Promise<{ ok: boolean; data?: ExplanationResponse; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/decisions/${decisionId}/explanation`, {
      cache: 'no-store',
      headers: authHeaders(session),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'EXPLANATION_UNAVAILABLE') };
    return { ok: true, data: body as ExplanationResponse };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function fetchSystemQuota(session: DemoSession): Promise<{
  ok: boolean;
  items: QuotaItem[];
  error?: ApiErrorShape;
}> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/system/quota`, {
      cache: 'no-store',
      headers: authHeaders(session),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, items: [], error: toErr(res, body, 'QUOTA_UNAVAILABLE') };
    const items = Array.isArray(body?.items) ? body.items : Array.isArray(body?.quotas) ? body.quotas : [];
    return { ok: true, items };
  } catch (err) {
    return { ok: false, items: [], error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}
