'use client';

import { useCallback, useEffect, useState, type CSSProperties, type FormEvent } from 'react';
import { MetricStrip } from '@/components/ui/MetricStrip';
import { Panel } from '@/components/ui/Panel';
import { RiskGauge } from '@/components/ui/RiskGauge';
import { RiskTag } from '@/components/ui/RiskTag';
import { SelectPopover } from '@/components/ui/SelectPopover';
import { SplitSash } from '@/components/ui/SplitSash';
import {
  TerminalShell,
  type LangCode,
  type PreviewRole,
  type ViewStateMode,
  type WorkbenchSection,
} from '@/components/ui/TerminalShell';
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
  const [lang, setLang] = useState<LangCode>('id');
  const [role, setRole] = useState<PreviewRole>('D');
  const [viewState, setViewState] = useState<ViewStateMode>('normal');
  const T = (en: string, id: string) => (lang === 'id' ? id : en);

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
  const [telemetryData, setTelemetryData] = useState<{
    dlq_count: number;
    drift_reports: Array<Record<string, unknown>>;
  } | null>(null);

  const pushToast = useCallback((text: string, tone: ToastMessage['tone'] = 'info') => {
    setToastMsg({ id: Date.now(), text, tone });
  }, []);

  const refreshStatus = useCallback(
    async (activeSession?: DemoSession | null) => {
      setHealthLoading(true);
      const activeSess = activeSession ?? session;
      if (activeSess) setTxLoading(true);
      const [hRes, tRes] = await Promise.all([
        fetchBackendHealth(),
        activeSess
          ? fetchTransactions(activeSess)
          : Promise.resolve({ ok: true, items: [] as TransactionRecord[], error: undefined as ApiErrorShape | undefined }),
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
    },
    [session, selectedDecisionId],
  );

  useEffect(() => {
    void refreshStatus(null);
  }, [refreshStatus]);

  async function handleBootstrapSession() {
    const res = await createDemoSession('g0b-default-v1');
    if (res.ok && res.data) {
      setSession(res.data);
      pushToast(T(`Demo session active (${res.data.scope_id.slice(0, 8)}…)`, `Sesi demo aktif (${res.data.scope_id.slice(0, 8)}…)`));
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
      pushToast(`${res.data.band || 'OK'} (${res.data.action || 'DONE'})`);
    } else {
      setScoreRes(null);
      setScoreErr(res.error || { status: 0, code: 'SCORE_ERROR', message: 'Scoring failed' });
    }
    setScoring(false);
  }

  async function handleStartReplay() {
    if (!session) {
      pushToast(T('Start Demo Session first.', 'Mulai Sesi Demo dahulu.'), 'warn');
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
      pushToast(T('Replay started', 'Replay dimulai'));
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
      pushToast(T(`Committed batch → cursor ${nextCursor}/16`, `Batch dicatat → kursor ${nextCursor}/16`));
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
        r ? { ...r, state: String(res.data?.state || act), version: Number(res.data?.version || r.version + 1) } : r,
      );
      pushToast(`Replay ${act}`);
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
    setReplayBusy(false);
  }

  async function handleCreateCase(e: FormEvent) {
    e.preventDefault();
    if (!session) {
      pushToast(T('Start Demo Session first.', 'Mulai Sesi Demo dahulu.'), 'warn');
      return;
    }
    if (!selectedDecisionId.trim() || caseReason.trim().length < 3) {
      pushToast(T('Provide Decision UUID and reason (>= 3 chars).', 'Isi Decision UUID dan alasan (>= 3 karakter).'), 'warn');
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
      pushToast(T(`Case ${cid.slice(0, 8)}… created`, `Kasus ${cid.slice(0, 8)}… dibuat`));
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
  }

  async function handleCaseDecision(result: 'APPROVED' | 'RETURNED') {
    const active = casesList.find((c) => c.case_id === activeCaseId) || casesList[0];
    if (!session || !active || !active.target_hash) {
      pushToast(T('Requires active session and case target_hash.', 'Memerlukan sesi aktif dan target_hash kasus.'), 'warn');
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
      setCasesList((prev) => prev.map((c) => (c.case_id === active.case_id ? { ...c, state: result } : c)));
      pushToast(`Case ${result}`);
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
  }

  async function handlePolicyDecision(result: 'APPROVED' | 'RETURNED') {
    if (!session || !policyVersionId.trim() || policyHash.trim().length !== 64) {
      pushToast(T('Requires active session, policy UUID, and 64-char SHA-256 hash.', 'Memerlukan sesi aktif, UUID kebijakan, dan hash SHA-256 64 karakter.'), 'warn');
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
      pushToast(T('Requires active session and decision UUID.', 'Memerlukan sesi aktif dan UUID keputusan.'), 'warn');
      return;
    }
    const res = await fetchDecisionExplanation(session, id);
    if (res.ok && res.data) {
      setExplData(res.data);
      setExplErr(null);
      pushToast(`${T('Explanation', 'Penjelasan')}: ${res.data.explanation_status}`);
    } else {
      setExplData(null);
      setExplErr(res.error || { status: 0, code: 'EXPLANATION_ERROR', message: 'Failed to load explanation' });
    }
  }

  async function handleRunStrategy(e: FormEvent) {
    e.preventDefault();
    if (!session) {
      pushToast(T('Start Demo Session first.', 'Mulai Sesi Demo dahulu.'), 'warn');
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
      pushToast(res.data.feasible ? T('Strategy simulated', 'Strategi disimulasikan') : T('Capacity infeasible', 'Kapasitas tidak layak'), res.data.feasible ? 'info' : 'warn');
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
  const highRiskRows = txItems.filter((t) => t.band === 'HIGH' || t.band === 'CRITICAL');

  return (
    <TerminalShell
      activeSection={section}
      onSectionChange={setSection}
      lang={lang}
      onLangChange={setLang}
      role={role}
      onRoleChange={setRole}
      viewState={viewState}
      onViewStateChange={setViewState}
      backendLabel={backendLabel}
    >
      <div className="fs-panel" style={{ padding: '10px 14px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 10 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <span className={`fs-tag ${session ? 'good' : 'warn'}`}>
            {session ? `SESSION ${session.scope_id.slice(0, 8)}…` : T('NO ACTIVE SESSION', 'BELUM ADA SESI AKTIF')}
          </span>
          <span className="muted" style={{ fontSize: 12 }}>
            {session
              ? T('Bearer token active for Replay, Cases, Network & MLOps APIs.', 'Token Bearer aktif untuk API Replay, Kasus, Jaringan & MLOps.')
              : T('Start a scoped demo session to unlock live Postgres endpoints.', 'Mulai sesi demo tercakup untuk mengaktifkan endpoint Postgres langsung.')}
          </span>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <button type="button" className="fs-btn primary sm" onClick={() => void handleBootstrapSession()}>
            {session ? T('New Session', 'Sesi Baru') : T('Start Demo Session', 'Mulai Sesi Demo')}
          </button>
          <button type="button" className="fs-btn sm" onClick={() => void refreshStatus()}>
            {T('Refresh API', 'Segarkan API')}
          </button>
        </div>
      </div>

      {viewState === 'error' ? (
        <div className="fs-banner bad" role="alert">
          <strong>503 SERVICE_UNAVAILABLE:</strong> {T('Simulated error state preview active in HUD.', 'Simulasi status galat 503 aktif di HUD.')}
        </div>
      ) : viewState === 'stale' ? (
        <div className="fs-banner warn" role="status">
          <strong>STALE / OFFLINE:</strong> {T('Mutations paused in stale state preview.', 'Mutasi dijeda pada pratinjau status basi.')}
        </div>
      ) : healthErr ? (
        <div className="fs-banner warn" role="status">
          <strong>{healthErr.code}:</strong> {healthErr.message}
        </div>
      ) : null}

      <MetricStrip
        items={[
          {
            label: T('Serving Status', 'Status Serving'),
            value: viewState === 'loading' || healthLoading ? '…' : health ? health.status.toUpperCase() : 'OFFLINE',
            note: health?.active_bundle_id || T('No active bundle', 'Belum ada bundle aktif'),
            tone: health?.status === 'ok' ? 'good' : 'warn',
          },
          {
            label: T('Database Binding', 'Koneksi Database'),
            value: viewState === 'loading' || healthLoading ? '…' : health?.db_bound ? 'BOUND' : 'UNBOUND',
            note: health?.runtime_mode || 'LOCAL',
            tone: health?.db_bound ? 'good' : 'warn',
          },
          {
            label: T('Replay Cursor', 'Kursor Replay'),
            value: replayRun ? `${replayRun.cursor}/16` : 'IDLE',
            note: replayRun ? replayRun.state : 'POST /api/v1/replay/start',
            tone: replayRun?.state === 'RUNNING' ? 'good' : 'default',
          },
          {
            label: T('Committed Transactions', 'Transaksi Committed'),
            value: txLoading ? '…' : String(txItems.length),
            note: `${highRiskRows.length} ${T('high/critical', 'tinggi/kritis')}`,
            tone: txErr ? 'warn' : 'default',
          },
        ]}
      />

      {(section === 'overview' || section === 'live') && (
        <Panel
          title={T('Live Transaction Monitoring', 'Pemantauan Transaksi Langsung')}
          subtitle="POST /api/v1/replay/start · /batch · /control"
          actions={
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              <button type="button" className="fs-btn primary sm" disabled={replayBusy || viewState === 'stale'} onClick={() => void handleStartReplay()}>
                {T('Start Run', 'Mulai Run')}
              </button>
              <button type="button" className="fs-btn sm" disabled={replayBusy || !replayRun || viewState === 'stale'} onClick={() => void handleBatchReplay()}>
                {T('Step Batch (+2)', 'Majukan (+2)')}
              </button>
              <button type="button" className="fs-btn sm" disabled={replayBusy || !replayRun || viewState === 'stale'} onClick={() => void handleControlReplay(replayRun?.state === 'PAUSED' ? 'RESUME' : 'PAUSE')}>
                {replayRun?.state === 'PAUSED' ? T('Resume', 'Lanjutkan') : T('Pause', 'Jeda')}
              </button>
              <button type="button" className="fs-btn sm" disabled={replayBusy || !replayRun || viewState === 'stale'} onClick={() => void handleControlReplay('STOP')}>
                {T('Stop', 'Berhenti')}
              </button>
            </div>
          }
        >
          <div className="fs-replay-track" role="group" aria-label={T('16-slot replay timeline', 'Lini masa replay 16 slot')}>
            {Array.from({ length: 16 }, (_, idx) => {
              const cur = replayRun?.cursor ?? 0;
              const done = idx < cur;
              const isCur = idx === cur - 1;
              return (
                <div key={idx} className={`fs-replay-slot${done ? ' is-done' : ''}${isCur ? ' is-cur' : ''}`}>
                  {String(idx + 1).padStart(2, '0')}
                </div>
              );
            })}
          </div>
        </Panel>
      )}

      {section === 'cases' ? (
        <div className="fs-triple" style={{ '--q-w': `${queueWidth}px`, '--i-w': `${inspWidth}px` } as CSSProperties}>
          <Panel title={T('Case queue', 'Antrean kasus')} subtitle={`${casesList.length} ${T('session cases', 'kasus sesi')}`}>
            {casesList.length === 0 ? (
              <div className="fs-inner-surface muted">{T('No cases created yet.', 'Belum ada kasus dibuat.')}</div>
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

          <SplitSash label={T('Resize case queue', 'Ubah ukuran antrean')} value={queueWidth} min={180} max={380} defaultVal={230} onResize={setQueueWidth} />

          <Panel title={T('Evidence workspace', 'Ruang bukti')} subtitle="POST /api/v1/cases">
            <form onSubmit={handleCreateCase} style={{ display: 'grid', gap: 10 }}>
              <label style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">{T('Decision UUID', 'UUID Keputusan')}</span>
                <input className="fs-input" placeholder="UUID" value={selectedDecisionId} onChange={(e) => setSelectedDecisionId(e.target.value)} />
              </label>
              <div style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">{T('Proposed disposition', 'Usulan disposisi')}</span>
                <SelectPopover
                  id="case-disposition-select"
                  label={T('Proposed disposition', 'Usulan disposisi')}
                  value={disposition}
                  onChange={setDisposition}
                  options={[
                    { value: 'FRAUD', label: T('Confirmed fraud', 'Fraud terkonfirmasi') },
                    { value: 'LEGITIMATE', label: T('Confirmed legitimate', 'Sah terkonfirmasi') },
                    { value: 'INCONCLUSIVE', label: T('Inconclusive', 'Tidak konklusif') },
                  ]}
                />
              </div>
              <label style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">{T('Evidence reason', 'Alasan bukti')}</span>
                <input className="fs-input" placeholder={T('Observed evidence…', 'Bukti yang teramati…')} value={caseReason} onChange={(e) => setCaseReason(e.target.value)} />
              </label>
              <button type="submit" className="fs-btn primary" disabled={viewState === 'stale'}>
                {T('Create Case & Submit', 'Buat Kasus & Ajukan')}
              </button>
            </form>
          </Panel>

          <SplitSash label={T('Resize decision inspector', 'Ubah ukuran inspektur')} value={inspWidth} min={240} max={480} defaultVal={330} invert onResize={setInspWidth} />

          <Panel title={T('Decision & maker-checker', 'Keputusan & maker-checker')} subtitle="POST /api/v1/cases/{id}/decision">
            {activeCase ? (
              <div style={{ display: 'grid', gap: 10 }}>
                <div className="fs-inner-surface mono" style={{ fontSize: 12, display: 'grid', gap: 4 }}>
                  <div>Case: {activeCase.case_id}</div>
                  <div>Disposition: {activeCase.disposition}</div>
                  <div>State: {activeCase.state}</div>
                  <div>Revision: v{activeCase.revision}</div>
                </div>
                <div style={{ display: 'flex', gap: 8 }}>
                  <button type="button" className="fs-btn primary" onClick={() => void handleCaseDecision('APPROVED')}>{T('Approve', 'Setujui')}</button>
                  <button type="button" className="fs-btn" onClick={() => void handleCaseDecision('RETURNED')}>{T('Return', 'Kembalikan')}</button>
                </div>
              </div>
            ) : (
              <div className="fs-inner-surface muted">{T('Select or create a case.', 'Pilih atau buat kasus.')}</div>
            )}
          </Panel>
        </div>
      ) : section === 'alerts' ? (
        <Panel title={T('Alert Management', 'Manajemen Peringatan')} subtitle={T('Scoped HIGH & CRITICAL review queue', 'Antrean tinjauan TINGGI & KRITIS')}>
          {highRiskRows.length === 0 ? (
            <div className="fs-inner-surface muted">{T('No high/critical alerts in current scope. Run Live Replay first.', 'Belum ada peringatan tinggi/kritis. Jalankan Pemantauan langsung dahulu.')}</div>
          ) : (
            <div className="fs-tablewrap">
              <table className="fs-table">
                <thead>
                  <tr><th>TX ID</th><th>Band</th><th>Action</th><th className="num">Amount</th><th>{T('Triage', 'Triase')}</th></tr>
                </thead>
                <tbody>
                  {highRiskRows.map((tx) => (
                    <tr key={tx.tx_id}>
                      <td className="mono">{tx.tx_id}</td>
                      <td><RiskTag band={tx.band} /></td>
                      <td className="mono">{tx.action}</td>
                      <td className="num mono">{tx.amount.toLocaleString('en-US')}</td>
                      <td>
                        <button
                          type="button"
                          className="fs-btn primary sm"
                          onClick={() => {
                            if (tx.decision_id) setSelectedDecisionId(tx.decision_id);
                            setSection('cases');
                          }}
                        >
                          {T('Open Case', 'Buka Kasus')}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>
      ) : section === 'network' ? (
        <Panel
          title={T('Network Intelligence', 'Inteligensi Jaringan')}
          subtitle="GET /api/v1/network/graph · max 200 nodes · depth 2"
          actions={<button type="button" className="fs-btn sm" onClick={() => void refreshStatus()}>{T('Refresh', 'Segarkan')}</button>}
        >
          {!session ? (
            <div className="fs-banner warn">{T('Start Demo Session to query /api/v1/network/graph.', 'Mulai Sesi Demo untuk mengambil graf jaringan.')}</div>
          ) : (
            <div style={{ display: 'grid', gap: 12 }}>
              <div className="fs-inner-surface mono" style={{ fontSize: 12 }}>
                Nodes: {graphData?.nodes.length ?? 0} / {graphData?.cap_nodes ?? 200} · Edges: {graphData?.edges.length ?? 0} / {graphData?.cap_edges ?? 400}
              </div>
              <div className="fs-tablewrap">
                <table className="fs-table">
                  <thead><tr><th>Entity ID</th><th>Type</th><th>Label</th></tr></thead>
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
      ) : section === 'engine' ? (
        <Panel title={T('Decision Engine & Scoring Probe', 'Mesin Keputusan & Probe Skor')} subtitle="POST /local/poc/score → fraudshield_serving">
          <form onSubmit={handleScoreSubmit} style={{ display: 'grid', gap: 12, maxWidth: 460 }}>
            <label style={{ display: 'grid', gap: 4 }}>
              <span className="eyebrow">{T('Transaction Amount (IDR)', 'Nominal Transaksi (IDR)')}</span>
              <input className="fs-input" type="number" min={0} step="1000" value={amount} onChange={(e) => setAmount(e.target.value)} />
            </label>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
              <label style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">{T('Prior Count (24h)', 'Jumlah 24 Jam')}</span>
                <input className="fs-input" type="number" min={0} step={1} value={priorCount} onChange={(e) => setPriorCount(e.target.value)} />
              </label>
              <label style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">{T('Review Slots', 'Slot Tinjauan')}</span>
                <input className="fs-input" type="number" min={0} step={1} value={reviewSlots} onChange={(e) => setReviewSlots(e.target.value)} />
              </label>
            </div>
            <button type="submit" className="fs-btn primary" disabled={scoring}>{scoring ? '…' : T('Execute Score Probe', 'Jalankan Probe Skor')}</button>
          </form>
          {scoreErr ? <div className="fs-banner bad">{scoreErr.code}: {scoreErr.message}</div> : null}
          <div className="fs-inner-surface" style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
            <RiskGauge score={derivedScore} />
            <div style={{ display: 'grid', gap: 6 }}>
              <RiskTag band={scoreRes?.band || (derivedScore === null ? 'UNSCORED' : 'MEDIUM')} />
              <div className="mono" style={{ fontSize: 12 }}>Action: <strong>{scoreRes?.action || '—'}</strong></div>
              <div className="muted mono" style={{ fontSize: 11 }}>Bundle: {scoreRes?.bundle_id || health?.active_bundle_id || 'N/A'}</div>
            </div>
          </div>
        </Panel>
      ) : section === 'explainability' ? (
        <Panel
          title={T('Explainable AI — Additive Log-Odds', 'Penjelasan AI — Log-Odds Aditif')}
          subtitle="GET /api/v1/decisions/{decision_id}/explanation"
          actions={<button type="button" className="fs-btn primary sm" onClick={() => void handleFetchExplanation()}>{T('Load Explanation', 'Muat Penjelasan')}</button>}
        >
          <input className="fs-input" style={{ maxWidth: 420 }} placeholder="Decision UUID" value={selectedDecisionId} onChange={(e) => setSelectedDecisionId(e.target.value)} />
          {explErr ? (
            <div className="fs-banner bad">{explErr.code}: {explErr.message}</div>
          ) : explData ? (
            explData.explanation_status !== 'AVAILABLE' ? (
              <div className="fs-banner warn">{explData.explanation_status}: {explData.note}</div>
            ) : (
              <div className="fs-tablewrap">
                <table className="fs-table">
                  <thead><tr><th>Feature</th><th className="num">Value</th><th className="num">Margin</th></tr></thead>
                  <tbody>
                    {explData.contributions.map((c) => (
                      <tr key={c.feature}>
                        <td className="mono">{c.feature}</td>
                        <td className="num mono">{c.value}</td>
                        <td className="num mono" style={{ color: c.contribution >= 0 ? 'var(--red)' : 'var(--green)' }}>
                          {c.contribution >= 0 ? `+${c.contribution}` : c.contribution}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )
          ) : (
            <div className="fs-inner-surface muted">{T('Enter a scored Decision UUID and click Load Explanation.', 'Masukkan Decision UUID berskor lalu klik Muat Penjelasan.')}</div>
          )}
        </Panel>
      ) : section === 'policies' ? (
        <div className="fs-bento">
          <Panel title={T('Risk Policy & Threshold Scrubber', 'Kebijakan Risiko & Penggeser Ambang')} subtitle="POST /api/v1/policies/{id}/approve" span={7}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span className="eyebrow">{T('Candidate Threshold (0–100)', 'Ambang Kandidat (0–100)')}</span>
              <span className="mono">{txItems.filter((t) => t.risk_score != null && t.risk_score >= policyThreshold).length}/{txItems.filter((t) => t.risk_score != null).length} hits</span>
            </div>
            <input type="range" min={0} max={100} value={policyThreshold} onChange={(e) => { setPolicyThreshold(Number(e.target.value)); setPolicyState('DRAFT'); }} />
            <pre className="fs-inner-surface mono" style={{ margin: 0, fontSize: 12 }}>{`WHEN risk_score >= ${policyThreshold}\nTHEN REVIEW\nELSE baseline_action`}</pre>
            <input className="fs-input" placeholder="Policy Version UUID" value={policyVersionId} onChange={(e) => setPolicyVersionId(e.target.value)} />
            <input className="fs-input" placeholder="64-hex target_hash" value={policyHash} onChange={(e) => setPolicyHash(e.target.value)} />
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span className="fs-tag info">STATE: {policyState}</span>
              <div style={{ display: 'flex', gap: 8 }}>
                <button type="button" className="fs-btn primary sm" onClick={() => void handlePolicyDecision('APPROVED')}>{T('Approve', 'Setujui')}</button>
                <button type="button" className="fs-btn sm" onClick={() => void handlePolicyDecision('RETURNED')}>{T('Return', 'Kembalikan')}</button>
              </div>
            </div>
          </Panel>
          <Panel title={T('System Quota', 'Kuota Sistem')} subtitle="GET /api/v1/system/quota" span={5}>
            {!session ? (
              <div className="fs-banner warn">{T('Start Demo Session to view quota.', 'Mulai Sesi Demo untuk melihat kuota.')}</div>
            ) : quotaErr ? (
              <div className="fs-banner warn">{quotaErr.code}: {quotaErr.message}</div>
            ) : (
              <div className="fs-tablewrap">
                <table className="fs-table">
                  <thead><tr><th>Resource</th><th>Scope</th><th className="num">Used / Limit</th></tr></thead>
                  <tbody>
                    {quotaItems.map((q, i) => (
                      <tr key={i}><td className="mono">{q.resource}</td><td className="mono">{q.scope_key}</td><td className="num mono">{q.used} / {q.limit_value}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Panel>
        </div>
      ) : section === 'strategy' ? (
        <div className="fs-bento">
          <Panel title={T('Strategy Simulator', 'Simulator Strategi')} subtitle="POST /api/v1/strategy/simulate" span={5}>
            <form onSubmit={handleRunStrategy} style={{ display: 'grid', gap: 10 }}>
              <label style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">{T('Review Threshold (0–100)', 'Ambang Tinjauan (0–100)')}</span>
                <input className="fs-input" type="number" min={0} max={100} value={strThreshold} onChange={(e) => setStrThreshold(e.target.value)} />
              </label>
              <label style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">{T('Admission Capacity K', 'Kapasitas Penerimaan K')}</span>
                <input className="fs-input" type="number" min={0} max={50} value={strK} onChange={(e) => setStrK(e.target.value)} />
              </label>
              <button type="submit" className="fs-btn primary">{T('Run Scenario', 'Jalankan Skenario')}</button>
            </form>
          </Panel>
          <Panel title={T('Cost-Frontier Result', 'Hasil Kurva Biaya')} subtitle="fs_private.scenario_runs" span={7}>
            {strSim ? (
              <div style={{ display: 'grid', gap: 10 }}>
                {!strSim.feasible ? <div className="fs-banner warn">{T('Infeasible capacity', 'Kapasitas tidak layak')} ({strSim.wanted} &gt; {strSim.budget_k})</div> : <span className="fs-tag good">{T('Feasible', 'Layak')}</span>}
                <div className="fs-inner-surface mono" style={{ fontSize: 12 }}>
                  Baseline: {strSim.baseline_cost.toLocaleString('en-US')} · Candidate: {strSim.candidate_cost !== null ? strSim.candidate_cost.toLocaleString('en-US') : 'N/A'}
                </div>
              </div>
            ) : (
              <div className="fs-inner-surface muted">{T('Run a simulation to inspect cost frontier.', 'Jalankan simulasi untuk melihat perbandingan biaya.')}</div>
            )}
          </Panel>
        </div>
      ) : section === 'analytics' ? (
        <Panel title={T('Fraud Analytics Cohorts', 'Kohor Analitik Fraud')} subtitle="GET /api/v1/analytics/cohorts">
          <div className="fs-inner-surface mono" style={{ fontSize: 12 }}>
            Total: {cohortsData?.total_events ?? 0} · Scored: {cohortsData?.scored_events ?? 0} · High Rate:{' '}
            {cohortsData?.predicted_high_rate != null ? `${(cohortsData.predicted_high_rate * 100).toFixed(1)}%` : 'N/A'}
          </div>
        </Panel>
      ) : section === 'ml-lab' ? (
        <Panel title={T('ML Laboratory Inventory', 'Inventaris Lab ML')} subtitle="GET /api/v1/ml/experiments">
          <div className="fs-inner-surface muted">
            {mlExps.length === 0 ? T('No verified experiment runs recorded yet (zero fabricated metrics).', 'Belum ada eksperimen terverifikasi (nol metrik rekaan).') : `${mlExps.length} experiment records`}
          </div>
        </Panel>
      ) : section === 'data' ? (
        <Panel title={T('Data Engineering & Quality (G3)', 'Rekayasa & Kualitas Data (G3)')} subtitle="DS-A / DS-B / DS-C · Q13 Chronological Leakage Guard">
          <div className="fs-inner-surface mono" style={{ fontSize: 12 }}>
            Adapters: DS-A, DS-B, DS-C · Chronological Split: train &lt; val &lt; holdout · Immature Label Gate: ACTIVE
          </div>
        </Panel>
      ) : section === 'models' ? (
        <Panel title={T('Model Release Registry', 'Registri Rilis Model')} subtitle="GET /api/v1/models/registry · API-079">
          <div className="fs-tablewrap">
            <table className="fs-table">
              <thead><tr><th>Bundle ID</th><th>Status</th><th>Content Hash</th></tr></thead>
              <tbody>
                {(registryData?.bundles || []).map((b) => (
                  <tr key={b.id}><td className="mono">{b.id.slice(0, 12)}…</td><td><span className="fs-tag info">{b.status}</span></td><td className="mono">{b.content_hash.slice(0, 16)}…</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      ) : section === 'access' ? (
        <Panel title={T('Access & Role Preview', 'Akses & Pratinjau Peran')} subtitle={`Active role: ${role} · non-BYPASSRLS`}>
          <div className="fs-inner-surface mono" style={{ fontSize: 12 }}>
            Role {role} · Auth: /api/local-session (FS_RUNTIME_MODE=LOCAL only) · DB Isolation: fs_api_role NOBYPASSRLS
          </div>
        </Panel>
      ) : section === 'system' ? (
        <Panel title={T('System & MLOps Telemetry', 'Sistem & Telemetri MLOps')} subtitle="GET /api/v1/system/telemetry">
          <div className="fs-inner-surface mono" style={{ fontSize: 12 }}>
            DLQ: {telemetryData?.dlq_count ?? 0} · Drift Reports: {telemetryData?.drift_reports.length ?? 0} · Active Pointers: {registryData?.active_pointers.length ?? 0}
          </div>
        </Panel>
      ) : section === 'about' ? (
        <Panel title={T('FraudShield Architecture & Gates', 'Arsitektur & Gate FraudShield')} subtitle="FRAUDSHIELD v1.4 · Carbon Frosted Bento">
          <div className="fs-inner-surface mono" style={{ fontSize: 12, display: 'grid', gap: 4 }}>
            <div>Blueprint: FS-BP-001 R03 · Design: P-01 Carbon v1.4 Frosted Bento</div>
            <div>Schema: 58/58 canonical tables in fs_private (Alembic 0006_g9_rls_write_hardening)</div>
            <div>Gates: G0a/G0b/G1(Cond)/G2/G3/G4/G5/G6/G7/G8/G9 PASS</div>
          </div>
        </Panel>
      ) : (
        <div className="fs-bento">
          <Panel title={T('Live Scoring Probe', 'Probe Skor Langsung')} subtitle="POST /api/backend/local/poc/score" span={5}>
            <form onSubmit={handleScoreSubmit} style={{ display: 'grid', gap: 12 }}>
              <label htmlFor="probe-amount" style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">{T('Transaction Amount (IDR)', 'Nominal Transaksi (IDR)')}</span>
                <input id="probe-amount" name="amount" className="fs-input" type="number" min={0} step="1000" value={amount} onChange={(e) => setAmount(e.target.value)} />
              </label>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                <label htmlFor="probe-prior-count" style={{ display: 'grid', gap: 4 }}>
                  <span className="eyebrow">{T('Prior Count (24h)', 'Jumlah 24 Jam')}</span>
                  <input id="probe-prior-count" name="prior_count_24h" className="fs-input" type="number" min={0} step={1} value={priorCount} onChange={(e) => setPriorCount(e.target.value)} />
                </label>
                <label htmlFor="probe-review-slots" style={{ display: 'grid', gap: 4 }}>
                  <span className="eyebrow">{T('Review Slots', 'Slot Tinjauan')}</span>
                  <input id="probe-review-slots" name="review_slots_available" className="fs-input" type="number" min={0} step={1} value={reviewSlots} onChange={(e) => setReviewSlots(e.target.value)} />
                </label>
              </div>
              <button type="submit" className="fs-btn primary" disabled={scoring}>{scoring ? '…' : T('Execute Score Probe', 'Jalankan Probe Skor')}</button>
            </form>
            {scoreErr ? <div className="fs-banner bad">{scoreErr.code}: {scoreErr.message}</div> : null}
            <div className="fs-inner-surface" style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
              <RiskGauge score={derivedScore} />
              <div style={{ display: 'grid', gap: 6 }}>
                <RiskTag band={scoreRes?.band || (derivedScore === null ? 'UNSCORED' : 'MEDIUM')} />
                <div className="mono" style={{ fontSize: 12 }}>Action: <strong>{scoreRes?.action || '—'}</strong></div>
              </div>
            </div>
          </Panel>

          <Panel title={T('Transactions Ledger', 'Buku Besar Transaksi')} subtitle="GET /api/backend/api/v1/transactions" span={7}>
            {txErr ? (
              <div className="fs-banner warn">{txErr.code}: {txErr.message}</div>
            ) : txItems.length === 0 ? (
              <div className="fs-inner-surface muted">{T('No committed transactions yet. Start Demo Session & run Live Replay.', 'Belum ada transaksi committed. Mulai Sesi Demo & jalankan Pemantauan langsung.')}</div>
            ) : (
              <div className="fs-tablewrap">
                <table className="fs-table">
                  <thead>
                    <tr><th>TX ID</th><th>Band</th><th>Action</th><th className="num">Score</th><th className="num">Amount</th></tr>
                  </thead>
                  <tbody>
                    {txItems.map((tx) => (
                      <tr key={tx.tx_id} onClick={() => tx.decision_id && setSelectedDecisionId(tx.decision_id)} style={{ cursor: 'pointer' }}>
                        <td className="mono">{tx.tx_id}</td>
                        <td><RiskTag band={tx.band} /></td>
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
        </div>
      )}

      <Toast message={toastMsg} onDismiss={() => setToastMsg(null)} />
    </TerminalShell>
  );
}
