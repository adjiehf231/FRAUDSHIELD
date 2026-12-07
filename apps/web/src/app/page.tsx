'use client';

import { useCallback, useEffect, useState, type CSSProperties, type FormEvent } from 'react';
import { MetricStrip } from '@/components/ui/MetricStrip';
import { Panel } from '@/components/ui/Panel';
import { RiskGauge } from '@/components/ui/RiskGauge';
import { RiskTag } from '@/components/ui/RiskTag';
import { SelectPopover } from '@/components/ui/SelectPopover';
import { SplitSash } from '@/components/ui/SplitSash';
import { TerminalShell, type WorkbenchSection } from '@/components/ui/TerminalShell';
import { Toast, type ToastMessage } from '@/components/ui/Toast';
import {
  approveCaseDecision,
  approvePolicy,
  controlReplay,
  createCase,
  createDemoSession,
  fetchAnalyticsCohorts,
  fetchBackendHealth,
  fetchDecisionExplanation,
  fetchMlExperiments,
  fetchModelRegistry,
  fetchNetworkGraph,
  fetchSystemQuota,
  fetchSystemTelemetry,
  fetchTransactions,
  postLocalScore,
  runReplayBatch,
  simulateStrategy,
  startReplay,
  type ApiErrorShape,
  type CohortsResponse,
  type DemoSession,
  type ExplanationResponse,
  type HealthResponse,
  type ModelRegistryResponse,
  type NetworkGraphResponse,
  type QuotaItem,
  type ReplayRunState,
  type ScoreResponse,
  type StrategySimResponse,
  type TransactionRecord,
} from '@/lib/api';

interface LocalCaseDraft {
  case_id: string;
  decision_id: string;
  disposition: string;
  reason: string;
  revision: number;
  target_hash?: string;
  state: string;
}

export default function RiskWorkbenchPage() {
  const [section, setSection] = useState<WorkbenchSection>('overview');
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthErr, setHealthErr] = useState<ApiErrorShape | null>(null);
  const [healthLoading, setHealthLoading] = useState(true);

  const [session, setSession] = useState<DemoSession | null>(null);
  const [toastMsg, setToastMsg] = useState<ToastMessage | null>(null);

  const [amount, setAmount] = useState('4200000');
  const [priorCount, setPriorCount] = useState('3');
  const [reviewSlots, setReviewSlots] = useState('1');
  const [scoreRes, setScoreRes] = useState<ScoreResponse | null>(null);
  const [scoreErr, setScoreErr] = useState<ApiErrorShape | null>(null);
  const [scoring, setScoring] = useState(false);

  const [txItems, setTxItems] = useState<TransactionRecord[]>([]);
  const [txErr, setTxErr] = useState<ApiErrorShape | null>(null);
  const [txLoading, setTxLoading] = useState(true);

  const [replayRun, setReplayRun] = useState<ReplayRunState | null>(null);
  const [replayBusy, setReplayBusy] = useState(false);

  const [queueWidth, setQueueWidth] = useState(230);
  const [inspWidth, setInspWidth] = useState(330);
  const [selectedDecisionId, setSelectedDecisionId] = useState('');
  const [disposition, setDisposition] = useState('FRAUD');
  const [caseReason, setCaseReason] = useState('');
  const [casesList, setCasesList] = useState<LocalCaseDraft[]>([]);
  const [activeCaseId, setActiveCaseId] = useState<string | null>(null);

  const [policyThreshold, setPolicyThreshold] = useState(75);
  const [policyVersionId, setPolicyVersionId] = useState('');
  const [policyHash, setPolicyHash] = useState('');
  const [policyState, setPolicyState] = useState('DRAFT');
  const [quotaItems, setQuotaItems] = useState<QuotaItem[]>([]);
  const [quotaErr, setQuotaErr] = useState<ApiErrorShape | null>(null);
  const [explData, setExplData] = useState<ExplanationResponse | null>(null);
  const [explErr, setExplErr] = useState<ApiErrorShape | null>(null);

  const [graphData, setGraphData] = useState<NetworkGraphResponse | null>(null);
  const [strThreshold, setStrThreshold] = useState('75');
  const [strK, setStrK] = useState('3');
  const [strSim, setStrSim] = useState<StrategySimResponse | null>(null);
  const [cohortsData, setCohortsData] = useState<CohortsResponse | null>(null);
  const [mlExps, setMlExps] = useState<Array<Record<string, unknown>>>([]);
  const [registryData, setRegistryData] = useState<ModelRegistryResponse | null>(null);
  const [telemetryData, setTelemetryData] = useState<{ dlq_count: number; drift_reports: Array<Record<string, unknown>> } | null>(null);

  const pushToast = useCallback((text: string, tone: ToastMessage['tone'] = 'info') => {
    setToastMsg({ id: Date.now(), text, tone });
  }, []);

  const refreshStatus = useCallback(async (activeSession?: DemoSession | null) => {
    setHealthLoading(true);
    setTxLoading(true);
    const [hRes, tRes] = await Promise.all([
      fetchBackendHealth(),
      fetchTransactions(activeSession ?? session),
    ]);
    if (hRes.ok && hRes.data) {
      setHealth(hRes.data);
      setHealthErr(null);
    } else {
      setHealth(null);
      setHealthErr(hRes.error || { status: 0, code: 'UNKNOWN', message: 'Health check failed' });
    }
    setHealthLoading(false);

    if (tRes.ok) {
      setTxItems(tRes.items);
      setTxErr(null);
      if (tRes.items[0]?.decision_id && !selectedDecisionId) {
        setSelectedDecisionId(tRes.items[0].decision_id);
      }
    } else {
      setTxItems([]);
      setTxErr(tRes.error || { status: 0, code: 'TX_UNAVAILABLE', message: 'Transactions unavailable' });
    }
    setTxLoading(false);

    const activeSess = activeSession ?? session;
    if (activeSess) {
      const [qRes, gRes, cRes, mRes, rRes, tTel] = await Promise.all([
        fetchSystemQuota(activeSess),
        fetchNetworkGraph(activeSess),
        fetchAnalyticsCohorts(activeSess),
        fetchMlExperiments(activeSess),
        fetchModelRegistry(activeSess),
        fetchSystemTelemetry(activeSess),
      ]);
      if (qRes.ok) {
        setQuotaItems(qRes.items);
        setQuotaErr(null);
      } else {
        setQuotaItems([]);
        setQuotaErr(qRes.error || { status: 0, code: 'QUOTA_UNAVAILABLE', message: 'Quota unavailable' });
      }
      if (gRes.ok && gRes.data) setGraphData(gRes.data);
      if (cRes.ok && cRes.data) setCohortsData(cRes.data);
      if (mRes.ok) setMlExps(mRes.items);
      if (rRes.ok && rRes.data) setRegistryData(rRes.data);
      if (tTel.ok && tTel.data) setTelemetryData(tTel.data);
    }
  }, [session, selectedDecisionId]);

  useEffect(() => {
    void refreshStatus(null);
  }, [refreshStatus]);

  async function handleBootstrapSession() {
    const res = await createDemoSession('g0b-default-v1');
    if (res.ok && res.data) {
      setSession(res.data);
      pushToast(`Demo session started (scope ${res.data.scope_id.slice(0, 8)}…)`);
      void refreshStatus(res.data);
    } else {
      pushToast(`${res.error?.code || 'SESSION_ERROR'}: ${res.error?.message}`, 'bad');
    }
  }

  async function handleScoreSubmit(e: FormEvent) {
    e.preventDefault();
    setScoring(true);
    setScoreErr(null);
    const res = await postLocalScore({
      amount: Math.max(0, Number(amount) || 0),
      prior_count_24h: Math.max(0, Math.round(Number(priorCount) || 0)),
      review_slots_available: Math.max(0, Math.round(Number(reviewSlots) || 0)),
    });
    if (res.ok && res.data) {
      setScoreRes(res.data);
      pushToast(`Scored: ${res.data.band || 'OK'} (${res.data.action || 'DONE'})`);
    } else {
      setScoreRes(null);
      setScoreErr(res.error || { status: 0, code: 'SCORE_ERROR', message: 'Scoring failed' });
    }
    setScoring(false);
  }

  async function handleStartReplay() {
    if (!session) {
      pushToast('Start a Demo Session first to obtain Bearer scope token.', 'warn');
      return;
    }
    setReplayBusy(true);
    const res = await startReplay(session, 'F-R01');
    if (res.ok && res.data) {
      setReplayRun({
        run_id: String(res.data.run_id),
        state: String(res.data.state || 'RUNNING'),
        cursor: Number(res.data.cursor || 0),
        version: Number(res.data.version || 1),
      });
      pushToast(`Replay run started (${String(res.data.run_id).slice(0, 8)}…)`);
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
    setReplayBusy(false);
  }

  async function handleBatchReplay() {
    if (!session || !replayRun) return;
    setReplayBusy(true);
    const res = await runReplayBatch(session, replayRun.run_id, replayRun.cursor, 2);
    if (res.ok && res.data) {
      const nextCursor = Number(res.data.next_cursor ?? replayRun.cursor + 2);
      setReplayRun((r) => (r ? { ...r, cursor: nextCursor } : r));
      pushToast(`Committed replay batch → cursor ${nextCursor}/16`);
      void refreshStatus(session);
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
    setReplayBusy(false);
  }

  async function handleControlReplay(act: 'PAUSE' | 'RESUME' | 'STOP') {
    if (!session || !replayRun) return;
    setReplayBusy(true);
    const res = await controlReplay(session, replayRun.run_id, act, replayRun.version);
    if (res.ok && res.data) {
      setReplayRun((r) =>
        r
          ? {
              ...r,
              state: String(res.data?.state || act),
              version: Number(res.data?.version || r.version + 1),
            }
          : r,
      );
      pushToast(`Replay ${act} applied`);
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
    setReplayBusy(false);
  }

  async function handleCreateCase(e: FormEvent) {
    e.preventDefault();
    if (!session) {
      pushToast('Start a Demo Session first.', 'warn');
      return;
    }
    if (!selectedDecisionId.trim() || caseReason.trim().length < 3) {
      pushToast('Provide decision UUID and reason (>= 3 chars).', 'warn');
      return;
    }
    const res = await createCase(session, selectedDecisionId.trim(), disposition, caseReason.trim());
    if (res.ok && res.data) {
      const cid = String(res.data.case_id || `CASE-${Date.now()}`);
      const item: LocalCaseDraft = {
        case_id: cid,
        decision_id: selectedDecisionId.trim(),
        disposition,
        reason: caseReason.trim(),
        revision: Number(res.data.revision || 1),
        target_hash: res.data.target_hash ? String(res.data.target_hash) : undefined,
        state: String(res.data.state || 'PENDING_APPROVAL'),
      };
      setCasesList((prev) => [item, ...prev]);
      setActiveCaseId(cid);
      setCaseReason('');
      pushToast(`Case ${cid.slice(0, 8)}… created`);
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
  }

  async function handleCaseDecision(result: 'APPROVED' | 'RETURNED') {
    const active = casesList.find((c) => c.case_id === activeCaseId) || casesList[0];
    if (!session || !active || !active.target_hash) {
      pushToast('Requires active session and case target_hash from API.', 'warn');
      return;
    }
    const res = await approveCaseDecision(session, active.case_id, {
      target_revision: active.revision,
      target_hash: active.target_hash,
      result,
      reason: `Workbench ${result.toLowerCase()} decision`,
      simulated: true,
    });
    if (res.ok) {
      setCasesList((prev) =>
        prev.map((c) => (c.case_id === active.case_id ? { ...c, state: result } : c)),
      );
      pushToast(`Case ${result}`);
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
  }

  async function handlePolicyDecision(result: 'APPROVED' | 'RETURNED') {
    if (!session || !policyVersionId.trim() || policyHash.trim().length !== 64) {
      pushToast('Requires active session, policy UUID, and 64-char SHA-256 hash.', 'warn');
      return;
    }
    const res = await approvePolicy(session, policyVersionId.trim(), {
      target_revision: 1,
      target_hash: policyHash.trim(),
      result,
      reason: `Workbench policy ${result.toLowerCase()} (threshold ${policyThreshold})`,
      simulated: true,
    });
    if (res.ok) {
      setPolicyState(result);
      pushToast(`Policy ${result}`);
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
  }

  async function handleFetchExplanation(targetDecisionId?: string) {
    const id = (targetDecisionId ?? selectedDecisionId).trim();
    if (!session || !id) {
      pushToast('Requires active session and decision UUID.', 'warn');
      return;
    }
    const res = await fetchDecisionExplanation(session, id);
    if (res.ok && res.data) {
      setExplData(res.data);
      setExplErr(null);
      pushToast(`Explanation: ${res.data.explanation_status}`);
    } else {
      setExplData(null);
      setExplErr(res.error || { status: 0, code: 'EXPLANATION_ERROR', message: 'Failed to load explanation' });
    }
  }

  async function handleRunStrategy(e: FormEvent) {
    e.preventDefault();
    if (!session) {
      pushToast('Start Demo Session first.', 'warn');
      return;
    }
    const res = await simulateStrategy(session, {
      threshold: Math.max(0, Math.min(100, Math.round(Number(strThreshold) || 0))),
      k_limit: Math.max(0, Math.min(50, Math.round(Number(strK) || 0))),
      lgf: 0.8,
      review_cost: 25000,
      prevention: 0.9,
      mode: 'online',
    });
    if (res.ok && res.data) {
      setStrSim(res.data);
      pushToast(res.data.feasible ? 'Strategy simulated' : 'Capacity infeasible', res.data.feasible ? 'info' : 'warn');
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
  }

  const derivedScore =
    scoreRes?.risk_score != null
      ? Number(scoreRes.risk_score)
      : scoreRes?.probability != null
        ? Math.round(Number(scoreRes.probability) * 100)
        : null;

  const backendLabel = healthLoading
    ? 'CHECKING_BACKEND'
    : health
      ? `CONNECTED · ${health.runtime_mode || 'LOCAL'} · DB=${health.db_bound ? 'BOUND' : 'UNBOUND'}`
      : `OFFLINE (${healthErr?.code || 'UNREACHABLE'})`;

  const activeCase = casesList.find((c) => c.case_id === activeCaseId) || casesList[0] || null;

  return (
    <TerminalShell
      activeSection={section}
      onSectionChange={setSection}
      backendLabel={backendLabel}
    >
      <div className="fs-panel" style={{ padding: '10px 14px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 10 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <span className={`fs-tag ${session ? 'good' : 'warn'}`}>
            {session ? `SESSION ${session.scope_id.slice(0, 8)}…` : 'NO ACTIVE SESSION'}
          </span>
          <span className="muted" style={{ fontSize: 12 }}>
            {session
              ? 'Bearer token active for Replay & Cases API calls.'
              : 'Bootstrap a scoped demo session to unlock Replay & Cases endpoints.'}
          </span>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <button type="button" className="fs-btn primary sm" onClick={() => void handleBootstrapSession()}>
            {session ? 'New Session' : 'Start Demo Session'}
          </button>
          <button type="button" className="fs-btn sm" onClick={() => void refreshStatus()}>
            Refresh API
          </button>
        </div>
      </div>

      {healthErr ? (
        <div className="fs-banner warn" role="status">
          <strong>Backend disconnected ({healthErr.code}):</strong>
          <span>
            Start FastAPI (`uvicorn api.index:app --port 8000`) to connect `/health`,
            `/local/poc/score`, and `/api/v1/*`.
          </span>
        </div>
      ) : null}

      <MetricStrip
        items={[
          {
            label: 'Serving Status',
            value: healthLoading ? 'CHECKING' : health ? health.status.toUpperCase() : 'OFFLINE',
            note: health?.active_bundle_id || 'No active bundle',
            tone: health?.status === 'ok' ? 'good' : 'warn',
          },
          {
            label: 'Database Binding',
            value: healthLoading ? '—' : health?.db_bound ? 'BOUND' : 'UNBOUND',
            note: health?.runtime_mode || 'FS_RUNTIME_MODE',
            tone: health?.db_bound ? 'good' : 'warn',
          },
          {
            label: 'Replay Cursor',
            value: replayRun ? `${replayRun.cursor}/16` : 'IDLE',
            note: replayRun ? replayRun.state : 'POST /api/v1/replay/start',
            tone: replayRun?.state === 'RUNNING' ? 'good' : 'default',
          },
          {
            label: 'Loaded Transactions',
            value: txLoading ? '—' : String(txItems.length),
            note: txErr ? txErr.code : 'GET /api/v1/transactions',
            tone: txErr ? 'warn' : 'default',
          },
        ]}
      />

      {(section === 'overview' || section === 'replay') && (
        <Panel
          title="Live Replay Monitoring (Slice B)"
          subtitle="POST /api/v1/replay/start, /batch, /control"
          actions={
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              <button type="button" className="fs-btn primary sm" disabled={replayBusy} onClick={() => void handleStartReplay()}>
                Start Run
              </button>
              <button type="button" className="fs-btn sm" disabled={replayBusy || !replayRun} onClick={() => void handleBatchReplay()}>
                Step Batch (+2)
              </button>
              <button type="button" className="fs-btn sm" disabled={replayBusy || !replayRun} onClick={() => void handleControlReplay(replayRun?.state === 'PAUSED' ? 'RESUME' : 'PAUSE')}>
                {replayRun?.state === 'PAUSED' ? 'Resume' : 'Pause'}
              </button>
              <button type="button" className="fs-btn sm" disabled={replayBusy || !replayRun} onClick={() => void handleControlReplay('STOP')}>
                Stop
              </button>
            </div>
          }
        >
          <div className="fs-replay-track" role="group" aria-label="16-slot replay timeline">
            {Array.from({ length: 16 }, (_, idx) => {
              const cur = replayRun?.cursor ?? 0;
              const done = idx < cur;
              const isCur = idx === cur - 1;
              return (
                <div
                  key={idx}
                  className={`fs-replay-slot${done ? ' is-done' : ''}${isCur ? ' is-cur' : ''}`}
                >
                  {String(idx + 1).padStart(2, '0')}
                </div>
              );
            })}
          </div>
        </Panel>
      )}

      {section === 'network' ? (
        <Panel
          title="Network Intelligence (G7 / M06)"
          subtitle="GET /api/v1/network/graph · max 200 nodes · depth 2"
          actions={
            <button type="button" className="fs-btn sm" onClick={() => void refreshStatus()}>
              Refresh Graph
            </button>
          }
        >
          {!session ? (
            <div className="fs-banner warn">Start Demo Session to query `/api/v1/network/graph`.</div>
          ) : (
            <div style={{ display: 'grid', gap: 12 }}>
              <div className="fs-inner-surface mono" style={{ fontSize: 12 }}>
                Nodes: {graphData?.nodes.length ?? 0} / {graphData?.cap_nodes ?? 200} · Edges: {graphData?.edges.length ?? 0} / {graphData?.cap_edges ?? 400}
              </div>
              <div className="fs-tablewrap">
                <table className="fs-table">
                  <thead>
                    <tr>
                      <th>Entity ID</th>
                      <th>Type</th>
                      <th>Label</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(graphData?.nodes || []).map((n) => (
                      <tr key={n.id}>
                        <td className="mono">{n.id}</td>
                        <td><span className="fs-tag info">{n.entity_type}</span></td>
                        <td className="mono">{n.label}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </Panel>
      ) : section === 'strategy' ? (
        <div className="fs-bento">
          <Panel title="Strategy Simulator (G7 / M10)" subtitle="POST /api/v1/strategy/simulate" span={5}>
            <form onSubmit={handleRunStrategy} style={{ display: 'grid', gap: 10 }}>
              <label style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">Review Threshold (0–100)</span>
                <input className="fs-input" type="number" min={0} max={100} value={strThreshold} onChange={(e) => setStrThreshold(e.target.value)} />
              </label>
              <label style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">Admission Capacity K</span>
                <input className="fs-input" type="number" min={0} max={50} value={strK} onChange={(e) => setStrK(e.target.value)} />
              </label>
              <button type="submit" className="fs-btn primary">Run Scenario</button>
            </form>
          </Panel>
          <Panel title="Cost-Frontier Result" subtitle="Persisted to fs_private.scenario_runs" span={7}>
            {strSim ? (
              <div style={{ display: 'grid', gap: 10 }}>
                {!strSim.feasible ? (
                  <div className="fs-banner warn">
                    Infeasible capacity: requested reviews ({strSim.wanted}) exceed K ({strSim.budget_k}).
                  </div>
                ) : (
                  <div className="fs-tag good">Capacity feasible in scope</div>
                )}
                <div className="fs-inner-surface mono" style={{ fontSize: 12, display: 'grid', gap: 4 }}>
                  <div>Scenario ID: {strSim.scenario_id}</div>
                  <div>Baseline Expected Loss: {strSim.baseline_cost.toLocaleString('en-US')}</div>
                  <div>Candidate Expected Cost: {strSim.candidate_cost !== null ? strSim.candidate_cost.toLocaleString('en-US') : 'N/A'}</div>
                  <div>Estimated Benefit: {strSim.avoided !== null ? strSim.avoided.toLocaleString('en-US') : 'N/A'}</div>
                </div>
              </div>
            ) : (
              <div className="fs-inner-surface muted">Run a strategy simulation to compare baseline vs candidate expected cost.</div>
            )}
          </Panel>
        </div>
      ) : section === 'analytics' ? (
        <div className="fs-bento">
          <Panel title="Fraud Analytics Cohorts (G7 / M11)" subtitle="GET /api/v1/analytics/cohorts" span={7}>
            {!session ? (
              <div className="fs-banner warn">Start Demo Session to load scoped cohort metrics.</div>
            ) : (
              <div style={{ display: 'grid', gap: 10 }}>
                <div className="fs-inner-surface mono" style={{ fontSize: 12 }}>
                  Total: {cohortsData?.total_events ?? 0} · Scored: {cohortsData?.scored_events ?? 0} · High Rate:{' '}
                  {cohortsData?.predicted_high_rate != null ? `${(cohortsData.predicted_high_rate * 100).toFixed(1)}%` : 'N/A'}
                </div>
                <div className="fs-tablewrap">
                  <table className="fs-table">
                    <thead>
                      <tr><th>Unit</th><th>Status</th><th>Band</th><th className="num">Count</th></tr>
                    </thead>
                    <tbody>
                      {(cohortsData?.breakdown || []).map((b, i) => (
                        <tr key={i}>
                          <td className="mono">{b.unit}</td>
                          <td className="mono">{b.status}</td>
                          <td><RiskTag band={b.risk_band || 'UNSCORED'} /></td>
                          <td className="num mono">{b.count}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </Panel>
          <Panel title="ML Laboratory Inventory (G7 / M12)" subtitle="GET /api/v1/ml/experiments" span={5}>
            {mlExps.length === 0 ? (
              <div className="fs-inner-surface muted">No verified experiment runs recorded yet (`NOT_RUN`, zero fabricated scores).</div>
            ) : (
              <div className="fs-inner-surface mono" style={{ fontSize: 12 }}>{mlExps.length} experiment records</div>
            )}
          </Panel>
        </div>
      ) : section === 'mlops' ? (
        <div className="fs-bento">
          <Panel title="Model Registry & Active Pointers (G8 / M14)" subtitle="GET /api/v1/models/registry · API-079" span={7}>
            {!session ? (
              <div className="fs-banner warn">Start Demo Session to inspect scoped model registry & pointers.</div>
            ) : (
              <div className="fs-tablewrap">
                <table className="fs-table">
                  <thead>
                    <tr><th>Bundle ID</th><th>Status</th><th>Content Hash</th></tr>
                  </thead>
                  <tbody>
                    {(registryData?.bundles || []).map((b) => (
                      <tr key={b.id}>
                        <td className="mono">{b.id.slice(0, 12)}…</td>
                        <td><span className="fs-tag info">{b.status}</span></td>
                        <td className="mono">{b.content_hash.slice(0, 16)}…</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Panel>
          <Panel title="MLOps Telemetry & DLQ (G8)" subtitle="GET /api/v1/system/telemetry" span={5}>
            <div className="fs-inner-surface mono" style={{ fontSize: 12, display: 'grid', gap: 6 }}>
              <div>Active Pointers: {registryData?.active_pointers.length ?? 0}</div>
              <div>Dead Letters (DLQ): {telemetryData?.dlq_count ?? 0}</div>
              <div>Drift Reports: {telemetryData?.drift_reports.length ?? 0}</div>
            </div>
          </Panel>
        </div>
      ) : section === 'explainability' ? (
        <div className="fs-bento">
          <Panel
            title="Explainable AI — Additive Log-Odds (M05 / Q24)"
            subtitle="GET /api/v1/decisions/{decision_id}/explanation"
            span={12}
            actions={
              <button
                type="button"
                className="fs-btn primary sm"
                onClick={() => void handleFetchExplanation()}
              >
                Load Explanation
              </button>
            }
          >
            <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
              <input
                className="fs-input"
                style={{ maxWidth: 420 }}
                placeholder="Decision UUID from committed transaction"
                value={selectedDecisionId}
                onChange={(e) => setSelectedDecisionId(e.target.value)}
              />
              {!session ? (
                <span className="fs-tag warn">Start Demo Session first</span>
              ) : null}
            </div>
            {explErr ? (
              <div className="fs-banner bad" role="alert">
                <strong>{explErr.code}:</strong> {explErr.message}
              </div>
            ) : explData ? (
              explData.explanation_status !== 'AVAILABLE' ? (
                <div className="fs-banner warn" role="status">
                  <strong>{explData.explanation_status}:</strong> {explData.note}
                </div>
              ) : (
                <div style={{ display: 'grid', gap: 12 }}>
                  <div className="fs-inner-surface mono" style={{ fontSize: 12, display: 'flex', gap: 20, flexWrap: 'wrap' }}>
                    <span>Decision: {explData.decision_status}</span>
                    <span>Raw margin (z): {explData.raw_margin}</span>
                    <span>Calibrated p: {explData.calibrated_p}</span>
                    <span>Base: {explData.base_margin}</span>
                  </div>
                  <div className="fs-tablewrap">
                    <table className="fs-table">
                      <thead>
                        <tr>
                          <th>Feature</th>
                          <th className="num">Input Value</th>
                          <th className="num">Signed Margin Contribution</th>
                        </tr>
                      </thead>
                      <tbody>
                        {explData.contributions.map((c) => (
                          <tr key={c.feature}>
                            <td className="mono">{c.feature}</td>
                            <td className="num mono">{c.value}</td>
                            <td
                              className="num mono"
                              style={{ color: c.contribution >= 0 ? 'var(--red)' : 'var(--green)' }}
                            >
                              {c.contribution >= 0 ? `+${c.contribution}` : c.contribution}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )
            ) : (
              <div className="fs-inner-surface muted">
                Enter a scored Decision UUID (from Transactions after running Live Replay) and click Load Explanation.
              </div>
            )}
          </Panel>
        </div>
      ) : section === 'policies' ? (
        <div className="fs-bento">
          <Panel
            title="Risk Policy & Threshold Scrubber (Slice D)"
            subtitle="POST /api/v1/policies/{policy_version_id}/approve"
            span={7}
          >
            <div style={{ display: 'grid', gap: 10 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span className="eyebrow">Candidate Threshold (0–100)</span>
                <span className="mono">
                  {txItems.filter((t) => t.risk_score != null && t.risk_score >= policyThreshold).length}/
                  {txItems.filter((t) => t.risk_score != null).length} scored hits
                </span>
              </div>
              <input
                type="range"
                min={0}
                max={100}
                step={1}
                value={policyThreshold}
                onChange={(e) => {
                  setPolicyThreshold(Number(e.target.value));
                  setPolicyState('DRAFT');
                }}
                aria-label="Candidate review threshold"
              />
              <pre className="fs-inner-surface mono" style={{ margin: 0, fontSize: 12 }}>
                {`WHEN risk_score >= ${policyThreshold}\nTHEN REVIEW\nELSE baseline_action`}
              </pre>
              <label style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">Policy Version UUID</span>
                <input
                  className="fs-input"
                  placeholder="UUID of policy version"
                  value={policyVersionId}
                  onChange={(e) => setPolicyVersionId(e.target.value)}
                />
              </label>
              <label style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">Target SHA-256 Hash (64 chars)</span>
                <input
                  className="fs-input"
                  placeholder="64-hex target_hash"
                  value={policyHash}
                  onChange={(e) => setPolicyHash(e.target.value)}
                />
              </label>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
                <span className="fs-tag info">STATE: {policyState}</span>
                <div style={{ display: 'flex', gap: 8 }}>
                  <button
                    type="button"
                    className="fs-btn primary sm"
                    onClick={() => void handlePolicyDecision('APPROVED')}
                  >
                    Approve Policy
                  </button>
                  <button
                    type="button"
                    className="fs-btn sm"
                    onClick={() => void handlePolicyDecision('RETURNED')}
                  >
                    Return
                  </button>
                </div>
              </div>
            </div>
          </Panel>

          <Panel
            title="System Quota Counters"
            subtitle="GET /api/v1/system/quota"
            span={5}
            actions={
              <button type="button" className="fs-btn sm" onClick={() => void refreshStatus()}>
                Refresh
              </button>
            }
          >
            {!session ? (
              <div className="fs-banner warn" role="status">
                Start Demo Session to query `/api/v1/system/quota`.
              </div>
            ) : quotaErr ? (
              <div className="fs-banner warn" role="status">
                <strong>{quotaErr.code}:</strong> {quotaErr.message}
              </div>
            ) : quotaItems.length === 0 ? (
              <div className="fs-inner-surface muted">No quota counter rows returned yet.</div>
            ) : (
              <div className="fs-tablewrap">
                <table className="fs-table">
                  <thead>
                    <tr>
                      <th>Resource</th>
                      <th>Scope</th>
                      <th className="num">Used / Limit</th>
                      <th className="num">Reserved</th>
                    </tr>
                  </thead>
                  <tbody>
                    {quotaItems.map((q, idx) => (
                      <tr key={`${q.resource}-${q.scope_key}-${idx}`}>
                        <td className="mono">{q.resource}</td>
                        <td className="mono">{q.scope_key}</td>
                        <td className="num mono">
                          {q.used} / {q.limit_value}
                        </td>
                        <td className="num mono">{q.reserved}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Panel>
        </div>
      ) : section === 'cases' ? (
        <div
          className="fs-triple"
          style={{ '--q-w': `${queueWidth}px`, '--i-w': `${inspWidth}px` } as CSSProperties}
        >
          <Panel title="Case Queue" subtitle={`${casesList.length} session cases`}>
            {casesList.length === 0 ? (
              <div className="fs-inner-surface muted">
                No cases created in this session yet. Submit a decision on the center pane.
              </div>
            ) : (
              <div style={{ display: 'grid', gap: 6 }}>
                {casesList.map((c) => (
                  <button
                    key={c.case_id}
                    type="button"
                    className={`fs-btn${activeCase?.case_id === c.case_id ? ' primary' : ''}`}
                    style={{ justifyContent: 'space-between' }}
                    onClick={() => setActiveCaseId(c.case_id)}
                  >
                    <span className="mono">{c.case_id.slice(0, 8)}…</span>
                    <span className="mono">{c.state}</span>
                  </button>
                ))}
              </div>
            )}
          </Panel>

          <SplitSash
            label="Resize case queue"
            value={queueWidth}
            min={180}
            max={380}
            defaultVal={230}
            onResize={setQueueWidth}
          />

          <Panel title="Cases Workbench (Slice C)" subtitle="POST /api/v1/cases">
            <form onSubmit={handleCreateCase} style={{ display: 'grid', gap: 10 }}>
              <label style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">Decision UUID</span>
                <input
                  className="fs-input"
                  placeholder="UUID from scored transaction"
                  value={selectedDecisionId}
                  onChange={(e) => setSelectedDecisionId(e.target.value)}
                />
              </label>
              <div style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">Proposed Disposition</span>
                <SelectPopover
                  id="case-disposition-select"
                  label="Proposed Disposition"
                  value={disposition}
                  onChange={setDisposition}
                  options={[
                    { value: 'FRAUD', label: 'Confirmed Fraud' },
                    { value: 'LEGITIMATE', label: 'Confirmed Legitimate' },
                    { value: 'INCONCLUSIVE', label: 'Inconclusive' },
                  ]}
                />
              </div>
              <label style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">Evidence Reason</span>
                <input
                  className="fs-input"
                  placeholder="Observed evidence summary…"
                  value={caseReason}
                  onChange={(e) => setCaseReason(e.target.value)}
                />
              </label>
              <button type="submit" className="fs-btn primary">
                Create Case & Submit for Approval
              </button>
            </form>
          </Panel>

          <SplitSash
            label="Resize decision inspector"
            value={inspWidth}
            min={240}
            max={480}
            defaultVal={330}
            invert
            onResize={setInspWidth}
          />

          <Panel title="Maker-Checker Decision" subtitle="POST /api/v1/cases/{id}/decision">
            {activeCase ? (
              <div style={{ display: 'grid', gap: 10 }}>
                <div className="fs-inner-surface mono" style={{ fontSize: 12, display: 'grid', gap: 4 }}>
                  <div>Case: {activeCase.case_id}</div>
                  <div>Disposition: {activeCase.disposition}</div>
                  <div>State: {activeCase.state}</div>
                  <div>Revision: v{activeCase.revision}</div>
                </div>
                <div style={{ display: 'flex', gap: 8 }}>
                  <button
                    type="button"
                    className="fs-btn primary"
                    onClick={() => void handleCaseDecision('APPROVED')}
                  >
                    Approve
                  </button>
                  <button
                    type="button"
                    className="fs-btn"
                    onClick={() => void handleCaseDecision('RETURNED')}
                  >
                    Return
                  </button>
                </div>
              </div>
            ) : (
              <div className="fs-inner-surface muted">Select or create a case to review.</div>
            )}
          </Panel>
        </div>
      ) : (
        <div className="fs-bento">
          {(section === 'overview' || section === 'scoring') && (
            <Panel
              title="Live Scoring Probe"
              subtitle="POST /api/backend/local/poc/score → fraudshield_serving"
              span={section === 'scoring' ? 12 : 5}
            >
              <form onSubmit={handleScoreSubmit} style={{ display: 'grid', gap: 12 }}>
                <label style={{ display: 'grid', gap: 4 }}>
                  <span className="eyebrow">Transaction Amount (IDR)</span>
                  <input
                    className="fs-input"
                    type="number"
                    min={0}
                    step="1000"
                    value={amount}
                    onChange={(e) => setAmount(e.target.value)}
                  />
                </label>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                  <label style={{ display: 'grid', gap: 4 }}>
                    <span className="eyebrow">Prior Count (24h)</span>
                    <input
                      className="fs-input"
                      type="number"
                      min={0}
                      step={1}
                      value={priorCount}
                      onChange={(e) => setPriorCount(e.target.value)}
                    />
                  </label>
                  <label style={{ display: 'grid', gap: 4 }}>
                    <span className="eyebrow">Review Slots Available</span>
                    <input
                      className="fs-input"
                      type="number"
                      min={0}
                      step={1}
                      value={reviewSlots}
                      onChange={(e) => setReviewSlots(e.target.value)}
                    />
                  </label>
                </div>
                <button type="submit" className="fs-btn primary" disabled={scoring}>
                  {scoring ? 'Scoring…' : 'Execute Score Probe'}
                </button>
              </form>

              {scoreErr ? (
                <div className="fs-banner bad" role="alert">
                  <strong>{scoreErr.code}:</strong> {scoreErr.message}
                </div>
              ) : null}

              <div className="fs-inner-surface" style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
                <RiskGauge score={derivedScore} />
                <div style={{ display: 'grid', gap: 6 }}>
                  <RiskTag band={scoreRes?.band || (derivedScore === null ? 'UNSCORED' : 'MEDIUM')} />
                  <div className="mono" style={{ fontSize: 12 }}>
                    Action: <strong>{scoreRes?.action || '—'}</strong>
                  </div>
                  <div className="muted mono" style={{ fontSize: 11 }}>
                    Bundle: {scoreRes?.bundle_id || health?.active_bundle_id || 'N/A'}
                  </div>
                </div>
              </div>
            </Panel>
          )}

          {(section === 'overview' || section === 'transactions') && (
            <Panel
              title="Transactions Ledger"
              subtitle="GET /api/backend/api/v1/transactions"
              span={section === 'transactions' ? 12 : 7}
            >
              {txErr ? (
                <div className="fs-banner warn" role="status">
                  <strong>{txErr.code}:</strong>
                  <span>{txErr.message}</span>
                </div>
              ) : txItems.length === 0 ? (
                <div className="fs-inner-surface muted">
                  No committed transactions returned for this scope yet. Run Live Replay to commit events.
                </div>
              ) : (
                <div className="fs-tablewrap">
                  <table className="fs-table">
                    <thead>
                      <tr>
                        <th>TX ID</th>
                        <th>Band</th>
                        <th>Action</th>
                        <th className="num">Score</th>
                        <th className="num">Amount</th>
                      </tr>
                    </thead>
                    <tbody>
                      {txItems.map((tx) => (
                        <tr key={tx.tx_id}>
                          <td className="mono">{tx.tx_id}</td>
                          <td>
                            <RiskTag band={tx.band} />
                          </td>
                          <td className="mono">{tx.action}</td>
                          <td className="num mono">{tx.risk_score ?? 'N/A'}</td>
                          <td className="num mono">{tx.amount.toLocaleString('en-US')}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Panel>
          )}
        </div>
      )}

      <Toast message={toastMsg} onDismiss={() => setToastMsg(null)} />
    </TerminalShell>
  );
}
