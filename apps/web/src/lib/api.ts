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

export interface NetworkGraphResponse {
  cap_nodes: number;
  cap_edges: number;
  max_depth: number;
  nodes: Array<{ id: string; entity_type: string; label: string }>;
  edges: Array<{ id: string; src: string; dst: string; link_type: string }>;
}

export interface StrategySimResponse {
  scenario_id: string;
  scored_count: number;
  unscored_mandatory: number;
  wanted: number;
  budget_k: number;
  feasible: boolean;
  baseline_cost: number;
  candidate_cost: number | null;
  avoided: number | null;
  mode: string;
}

export interface CohortsResponse {
  total_events: number;
  scored_events: number;
  high_risk_events: number;
  predicted_high_rate: number | null;
  breakdown: Array<{ unit: string; status: string; risk_band: string | null; count: number }>;
}

export interface ModelRegistryResponse {
  bundles: Array<{ id: string; status: string; content_hash: string; created_at: string | null }>;
  active_pointers: Array<{
    environment: string;
    dataset_profile: string;
    bundle_id: string;
    revision: number;
    content_hash: string;
  }>;
}

export interface ApiErrorShape {
  status: number;
  code: string;
  message: string;
}

const API_BASE = '/api/backend';

function authHeaders(session?: DemoSession | null, idempotent = false): Record<string, string> {
  const h: Record<string, string> = { 'Content-Type': 'application/json' };
  if (session?.access_token && session.access_token !== 'BFF_COOKIE_SESSION') {
    h.Authorization = `Bearer ${session.access_token}`;
  }
  if (session?.scope_id) h['X-Scope-Id'] = session.scope_id;
  if (idempotent) {
    if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
      h['Idempotency-Key'] = crypto.randomUUID();
    } else if (typeof crypto !== 'undefined' && typeof crypto.getRandomValues === 'function') {
      const bytes = new Uint8Array(16);
      crypto.getRandomValues(bytes);
      h['Idempotency-Key'] = `fs-${Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('')}`;
    } else {
      throw new Error('Cryptographic RNG unavailable for Idempotency-Key');
    }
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
    const body = (await parseJsonSafe(res)) as Record<string, unknown> | null;
    if (!res.ok) return { ok: false, error: toErr(res, body, 'HEALTH_ERROR') };
    const health = (body || {}) as unknown as HealthResponse;
    if (health.db_bound === undefined) {
      const sysRes = await fetch(`${API_BASE}/api/v1/system/health`, { cache: 'no-store' }).catch(() => null);
      if (sysRes && sysRes.ok) {
        const sysBody = (await parseJsonSafe(sysRes)) as Record<string, unknown> | null;
        const comps = (sysBody?.components || {}) as Record<string, unknown>;
        health.db_bound = comps.database === 'up';
        if (!health.runtime_mode && typeof sysBody?.mode === 'string') {
          health.runtime_mode = sysBody.mode;
        }
      }
    }
    return { ok: true, data: health };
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

export async function terminateDemoSession(session: DemoSession): Promise<void> {
  try {
    await fetch(`${API_BASE}/api/v1/demo/sessions/${session.scope_id}/terminate`, {
      method: 'POST',
      headers: authHeaders(session, true),
      cache: 'no-store',
    });
  } catch {
    // Best-effort server termination on sign-out
  }
  try {
    await fetch('/api/local-session', { method: 'DELETE', cache: 'no-store' });
  } catch {
    // Ignore cookie cleanup errors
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
    const rawItems = Array.isArray(body?.items) ? body.items : Array.isArray(body) ? body : [];
    const items: TransactionRecord[] = rawItems.map((r: Record<string, unknown>) => {
      const prob = r.probability != null ? Number(r.probability) : null;
      const riskScore =
        r.risk_score != null
          ? Number(r.risk_score)
          : prob != null && Number.isFinite(prob)
            ? Math.round(prob * 100)
            : null;
      const band =
        typeof r.risk_band === 'string' && r.risk_band
          ? r.risk_band
          : typeof r.band === 'string' && r.band
            ? r.band
            : riskScore == null
              ? 'UNSCORED'
              : riskScore >= 80
                ? 'CRITICAL'
                : riskScore >= 55
                  ? 'HIGH'
                  : riskScore >= 25
                    ? 'MEDIUM'
                    : 'LOW';
      return {
        tx_id: String(r.tx_id || r.source_tx_id || r.id || ''),
        decision_id: typeof r.decision_id === 'string' ? r.decision_id : undefined,
        amount: Number(r.amount || 0),
        band,
        action: String(r.action || r.decision_status || 'PENDING'),
        risk_score: riskScore,
        event_time: typeof r.event_time === 'string' ? r.event_time : undefined,
      };
    });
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
        simulated: payload.simulated ?? false,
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
        simulated: payload.simulated ?? false,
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
    const items = Array.isArray(body?.counters)
      ? body.counters
      : Array.isArray(body?.items)
        ? body.items
        : Array.isArray(body?.quotas)
          ? body.quotas
          : [];
    return { ok: true, items };
  } catch (err) {
    return { ok: false, items: [], error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function fetchNetworkGraph(
  session: DemoSession,
  seedEntityId?: string | null,
): Promise<{ ok: boolean; data?: NetworkGraphResponse; error?: ApiErrorShape }> {
  try {
    const qs = seedEntityId ? `?limit=48&seed_entity_id=${encodeURIComponent(seedEntityId)}` : '?limit=24';
    const res = await fetch(`${API_BASE}/api/v1/network/graph${qs}`, {
      cache: 'no-store',
      headers: authHeaders(session),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'GRAPH_UNAVAILABLE') };
    return { ok: true, data: body as NetworkGraphResponse };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function saveCaseNote(
  session: DemoSession,
  caseId: string,
  payload: { note?: string; assignee?: string },
): Promise<{ ok: boolean; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/cases/${caseId}/notes`, {
      method: 'POST',
      headers: authHeaders(session),
      body: JSON.stringify(payload),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'CASE_NOTE_ERROR') };
    return { ok: true };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function linkEntityToCase(
  session: DemoSession,
  caseId: string,
  payload: { entity_id: string; label: string; link_type?: string },
): Promise<{ ok: boolean; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/cases/${caseId}/links`, {
      method: 'POST',
      headers: authHeaders(session),
      body: JSON.stringify(payload),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'CASE_LINK_ERROR') };
    return { ok: true };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function fetchCaseDossier(
  session: DemoSession,
  caseId: string,
): Promise<{ ok: boolean; data?: Record<string, unknown>; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/cases/${caseId}/dossier`, {
      cache: 'no-store',
      headers: authHeaders(session),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'DOSSIER_ERROR') };
    return { ok: true, data: body as Record<string, unknown> };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function simulateStrategy(
  session: DemoSession,
  payload: { threshold: number; k_limit: number; lgf: number; review_cost: number; prevention: number; mode: 'online' | 'hindsight' },
): Promise<{ ok: boolean; data?: StrategySimResponse; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/strategy/simulate`, {
      method: 'POST',
      headers: authHeaders(session),
      body: JSON.stringify(payload),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'STRATEGY_ERROR') };
    return { ok: true, data: body as StrategySimResponse };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function fetchAnalyticsCohorts(
  session: DemoSession,
): Promise<{ ok: boolean; data?: CohortsResponse; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/analytics/cohorts`, {
      cache: 'no-store',
      headers: authHeaders(session),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'ANALYTICS_UNAVAILABLE') };
    return { ok: true, data: body as CohortsResponse };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function fetchMlExperiments(
  session: DemoSession,
): Promise<{ ok: boolean; items: Array<Record<string, unknown>>; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/ml/experiments`, {
      cache: 'no-store',
      headers: authHeaders(session),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, items: [], error: toErr(res, body, 'EXPERIMENTS_UNAVAILABLE') };
    return { ok: true, items: Array.isArray(body?.items) ? body.items : [] };
  } catch (err) {
    return { ok: false, items: [], error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function fetchModelRegistry(
  session: DemoSession,
): Promise<{ ok: boolean; data?: ModelRegistryResponse; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/models/registry`, {
      cache: 'no-store',
      headers: authHeaders(session),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'REGISTRY_UNAVAILABLE') };
    return { ok: true, data: body as ModelRegistryResponse };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function fetchSystemTelemetry(
  session: DemoSession,
): Promise<{ ok: boolean; data?: { dlq_count: number; drift_reports: Array<Record<string, unknown>> }; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/system/telemetry`, {
      cache: 'no-store',
      headers: authHeaders(session),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'TELEMETRY_UNAVAILABLE') };
    return { ok: true, data: body as { dlq_count: number; drift_reports: Array<Record<string, unknown>> } };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}


export interface EdaProfile {
  source: string;
  dataset: string;
  total_rows: number;
  fraud_count: number;
  legit_count: number;
  fraud_rate_pct: number;
  imbalance_ratio?: number;
  fraud_amount_ratio_p50?: number;
  high_risk_types_share_pct?: number;
  zero_amount_count?: number;
  unique_entities: number;
  time_span_hours: number;
  by_type: Array<{ type: string; count: number; fraud_count: number; fraud_rate: number; share_pct: number }>;
  amount_quantiles: {
    fraud: { p50: number; p90: number; p99: number; max: number };
    legit: { p50: number; p90: number; p99: number; max: number };
  };
  amount_buckets?: Array<{ tier: string; legit_count: number; fraud_count: number; legit_pct: number; fraud_pct: number }>;
  hourly_pattern?: Array<{ window: string; count: number; fraud_count: number; fraud_rate_pct: number }>;
  split_summary?: Array<{ split: string; rows: number; fraud_count: number }>;
  temporal_drift: Array<{ bucket: string; count: number; fraud_count: number; fraud_rate_pct: number }>;
  excluded_columns: Array<{ column: string; reason: string }>;
}

export async function fetchDataEda(
  session: DemoSession,
): Promise<{ ok: boolean; eda: EdaProfile | null; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/data/eda`, {
      cache: 'no-store',
      headers: authHeaders(session),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, eda: null, error: toErr(res, body, 'EDA_UNAVAILABLE') };
    return { ok: true, eda: (body?.eda as EdaProfile) || null };
  } catch (err) {
    return { ok: false, eda: null, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function runLocalEdaAndTrain(
  session: DemoSession,
  opts: { max_rows: number; use_class_weight: boolean; force_synthetic?: boolean },
): Promise<{ ok: boolean; eda?: EdaProfile; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/ml/local/run-eda-train`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...authHeaders(session) },
      body: JSON.stringify(opts),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'LOCAL_TRAIN_FAILED') };
    return { ok: true, eda: body?.eda as EdaProfile };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function seedSyntheticDemo(
  session: DemoSession,
): Promise<{
  ok: boolean;
  data?: {
    events_processed: number;
    edges_created: number;
    bundle_id: string;
    cases?: Array<{
      case_id: string;
      decision_id: string;
      disposition: string;
      reason: string;
      revision: number;
      target_hash?: string;
      state: string;
    }>;
  };
  error?: ApiErrorShape;
}> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/demo/seed-synthetic`, {
      method: 'POST',
      headers: authHeaders(session),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'SEED_SYNTHETIC_FAILED') };
    return { ok: true, data: body as { events_processed: number; edges_created: number; bundle_id: string } };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export interface AlertRecord {
  id: string;
  decision_id: string;
  tx_id: string;
  severity: string;
  state: string;
  risk_band: string;
  risk_score: number | null;
  amount: number;
  version: number;
  created_at?: string | null;
}

export interface PolicyVersionRecord {
  policy_version_id: string;
  policy_id: string;
  name: string;
  version: number;
  status: string;
  target_hash: string;
  config: Record<string, unknown>;
  created_at?: string | null;
}

export async function fetchAlerts(
  session: DemoSession,
): Promise<{ ok: boolean; items: AlertRecord[]; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/alerts`, { cache: 'no-store', headers: authHeaders(session) });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, items: [], error: toErr(res, body, 'ALERTS_UNAVAILABLE') };
    return { ok: true, items: Array.isArray(body?.items) ? (body.items as AlertRecord[]) : [] };
  } catch (err) {
    return { ok: false, items: [], error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function transitionAlert(
  session: DemoSession,
  alertId: string,
  state: 'ACK' | 'NEW',
): Promise<{ ok: boolean; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/alerts/${alertId}/transition`, {
      method: 'POST',
      headers: authHeaders(session),
      body: JSON.stringify({ state }),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'ALERT_TRANSITION_FAILED') };
    return { ok: true };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function fetchCases(
  session: DemoSession,
): Promise<{ ok: boolean; items: Array<Record<string, unknown>>; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/cases`, { cache: 'no-store', headers: authHeaders(session) });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, items: [], error: toErr(res, body, 'CASES_UNAVAILABLE') };
    return { ok: true, items: Array.isArray(body?.items) ? body.items : [] };
  } catch (err) {
    return { ok: false, items: [], error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function fetchPolicies(
  session: DemoSession,
): Promise<{ ok: boolean; items: PolicyVersionRecord[]; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/policies`, { cache: 'no-store', headers: authHeaders(session) });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, items: [], error: toErr(res, body, 'POLICIES_UNAVAILABLE') };
    return { ok: true, items: Array.isArray(body?.items) ? (body.items as PolicyVersionRecord[]) : [] };
  } catch (err) {
    return { ok: false, items: [], error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}

export async function createPolicyDraft(
  session: DemoSession,
  name: string,
  threshold: number,
): Promise<{ ok: boolean; data?: Record<string, unknown>; error?: ApiErrorShape }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/policies`, {
      method: 'POST',
      headers: authHeaders(session),
      body: JSON.stringify({ name, threshold }),
    });
    const body = await parseJsonSafe(res);
    if (!res.ok) return { ok: false, error: toErr(res, body, 'POLICY_CREATE_FAILED') };
    return { ok: true, data: body as Record<string, unknown> };
  } catch (err) {
    return { ok: false, error: { status: 0, code: 'BACKEND_UNREACHABLE', message: String(err) } };
  }
}
