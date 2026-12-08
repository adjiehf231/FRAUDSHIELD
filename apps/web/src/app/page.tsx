'use client';

import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { MetricStrip } from '@/components/ui/MetricStrip';
import {
  TerminalShell,
  type LangCode,
  type PreviewRole,
  type ViewStateMode,
  type WorkbenchSection,
} from '@/components/ui/TerminalShell';
import { Toast, type ToastMessage } from '@/components/ui/Toast';
import { CoreWorkspaceViews } from '@/components/views/CoreWorkspaceViews';
import { EngineeringAdminViews } from '@/components/views/EngineeringAdminViews';
import { IntelligenceViews } from '@/components/views/IntelligenceViews';
import { LoginGate } from '@/components/views/LoginGate';
import {
  approveCaseDecision,
  approvePolicy,
  controlReplay,
  createCase,
  createDemoSession,
  createPolicyDraft,
  fetchAlerts,
  fetchAnalyticsCohorts,
  fetchBackendHealth,
  fetchCaseDossier,
  fetchCases,
  fetchDataEda,
  fetchDecisionExplanation,
  fetchMlExperiments,
  fetchModelRegistry,
  fetchNetworkGraph,
  fetchPolicies,
  fetchSystemQuota,
  fetchSystemTelemetry,
  fetchTransactions,
  linkEntityToCase,
  postLocalScore,
  runLocalEdaAndTrain,
  runReplayBatch,
  saveCaseNote,
  seedSyntheticDemo,
  simulateStrategy,
  startReplay,
  terminateDemoSession,
  transitionAlert,
  type AlertRecord,
  type ApiErrorShape,
  type CohortsResponse,
  type DemoSession,
  type EdaProfile,
  type ExplanationResponse,
  type HealthResponse,
  type ModelRegistryResponse,
  type NetworkGraphResponse,
  type PolicyVersionRecord,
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
  sla_age_minutes?: number;
  notes?: Array<{ note: string; created_at?: string | null }>;
  assignee?: string | null;
  linked_entities?: Array<{ note: string; artifact_ref?: string | null }>;
}

export default function RiskWorkbenchPage() {
  const [section, setSection] = useState<WorkbenchSection>('overview');
  const [lang, setLang] = useState<LangCode>('id');
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');
  const [role, setRole] = useState<PreviewRole>('D');
  const [viewState, setViewState] = useState<ViewStateMode>('normal');
  const T = (en: string, id: string) => (lang === 'id' ? id : en);

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem('fs-theme');
      if (saved === 'light' || saved === 'dark') {
        setTheme(saved);
      }
    } catch {
      // ignore storage errors
    }
  }, []);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      window.localStorage.setItem('fs-theme', theme);
    } catch {
      // ignore storage errors
    }
  }, [theme]);

  const toggleTheme = useCallback(() => {
    setTheme((t) => (t === 'dark' ? 'light' : 'dark'));
  }, []);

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
  const [alertsList, setAlertsList] = useState<AlertRecord[]>([]);
  const [policiesList, setPoliciesList] = useState<PolicyVersionRecord[]>([]);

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
  const [strLgf, setStrLgf] = useState('0.80');
  const [strCost, setStrCost] = useState('25000');
  const [strPrev, setStrPrev] = useState('0.90');
  const [strMode, setStrMode] = useState<'online' | 'hindsight'>('online');
  const [strSim, setStrSim] = useState<StrategySimResponse | null>(null);
  const [cohortsData, setCohortsData] = useState<CohortsResponse | null>(null);
  const [mlExps, setMlExps] = useState<Array<Record<string, unknown>>>([]);
  const [edaData, setEdaData] = useState<EdaProfile | null>(null);
  const [trainBusy, setTrainBusy] = useState(false);
  const [seedBusy, setSeedBusy] = useState(false);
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
        const firstDec = tRes.items.find((it) => it.decision_id)?.decision_id;
        if (firstDec) {
          setSelectedDecisionId((prev) => prev || firstDec);
        }
      } else {
        setTxItems([]);
        setTxErr(tRes.error || { status: 0, code: 'TX_UNAVAILABLE', message: 'Transactions unavailable' });
      }
      setTxLoading(false);

      if (activeSess) {
        const [qRes, gRes, cRes, mRes, eRes, rRes, tTel, aRes, csRes, pRes] = await Promise.all([
          fetchSystemQuota(activeSess),
          fetchNetworkGraph(activeSess),
          fetchAnalyticsCohorts(activeSess),
          fetchMlExperiments(activeSess),
          fetchDataEda(activeSess),
          fetchModelRegistry(activeSess),
          fetchSystemTelemetry(activeSess),
          fetchAlerts(activeSess),
          fetchCases(activeSess),
          fetchPolicies(activeSess),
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
        if (eRes.ok) setEdaData(eRes.eda);
        if (rRes.ok && rRes.data) setRegistryData(rRes.data);
        if (tTel.ok && tTel.data) setTelemetryData(tTel.data);
        if (aRes.ok) setAlertsList(aRes.items);
        if (csRes.ok) setCasesList(csRes.items as unknown as LocalCaseDraft[]);
        if (pRes.ok) {
          setPoliciesList(pRes.items);
          if (pRes.items[0]) {
            setPolicyVersionId((prev) => prev || pRes.items[0].policy_version_id);
            setPolicyHash((prev) => prev || pRes.items[0].target_hash);
          }
        }
      }
    },
    [session],
  );

  useEffect(() => {
    try {
      const saved = window.sessionStorage.getItem('fs_local_session');
      if (saved) {
        const parsed = JSON.parse(saved) as DemoSession;
        if (parsed?.access_token && parsed?.scope_id) {
          setSession(parsed);
          setEnteredWorkstation(true);
        }
      }
    } catch {
      // Ignore malformed storage
    }
  }, []);

  useEffect(() => {
    void refreshStatus(session);
  }, [refreshStatus, session]);

  useEffect(() => {
    document.getElementById('main')?.scrollTo({ top: 0 });
  }, [section]);

  useEffect(() => {
    if (section === 'explainability' && session && selectedDecisionId.trim() && explData?.decision_id !== selectedDecisionId.trim()) {
      void fetchDecisionExplanation(session, selectedDecisionId.trim()).then((res) => {
        if (res.ok && res.data) {
          setExplData(res.data);
          setExplErr(null);
        } else {
          setExplData(null);
          setExplErr(res.error || { status: 0, code: 'EXPLANATION_ERROR', message: 'Failed to load explanation' });
        }
      });
    }
  }, [section, session, selectedDecisionId, explData?.decision_id]);

  const [enteredWorkstation, setEnteredWorkstation] = useState(false);
  const [loginBusy, setLoginBusy] = useState(false);
  const [loginErr, setLoginErr] = useState<string | null>(null);

  async function handleBootstrapSession(scopeProfile = 'g0b-default-v1') {
    setLoginBusy(true);
    setLoginErr(null);
    const res = await createDemoSession(scopeProfile);
    if (res.ok && res.data) {
      setSession(res.data);
      try { window.sessionStorage.setItem('fs_local_session', JSON.stringify(res.data)); } catch { /* noop */ }
      setEnteredWorkstation(true);
      pushToast(T('Session active', 'Sesi aktif'));
      void refreshStatus(res.data);
    } else {
      const errText = `${res.error?.code || 'SESSION_ERROR'}: ${res.error?.message}`;
      setLoginErr(errText);
      pushToast(errText, 'bad');
    }
    setLoginBusy(false);
  }

  function handleSignOut() {
    if (session) {
      void terminateDemoSession(session);
    }
    try { window.sessionStorage.removeItem('fs_local_session'); } catch { /* noop */ }
    setSession(null);
    setEnteredWorkstation(false);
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
      const nextState = typeof res.data.state === 'string' ? res.data.state : replayRun.state;
      const nextVer = Number(res.data.version ?? replayRun.version);
      setReplayRun((r) => (r ? { ...r, cursor: nextCursor, state: nextState, version: nextVer } : r));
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
      simulated: false,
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
    const matchedPolicy = policiesList.find((p) => p.policy_version_id === policyVersionId.trim());
    const res = await approvePolicy(session, policyVersionId.trim(), {
      target_revision: matchedPolicy?.version ?? 1,
      target_hash: policyHash.trim(),
      result,
      reason: `Workbench policy ${result.toLowerCase()} (threshold ${policyThreshold})`,
      simulated: false,
    });
    if (res.ok) {
      setPolicyState(result);
      pushToast(`Policy ${result}`);
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
  }

  async function handleSaveCaseNote(caseId: string, payload: { note?: string; assignee?: string }) {
    if (!session) return;
    const res = await saveCaseNote(session, caseId, payload);
    if (res.ok) {
      pushToast(T('Case evidence saved to database', 'Bukti kasus disimpan ke database'));
      await refreshStatus(session);
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
  }

  async function handleAttachEntityToCase(entityId: string, label: string, linkType: string) {
    const targetCase = casesList.find((c) => c.case_id === activeCaseId) || casesList[0];
    if (!session || !targetCase) {
      pushToast(T('Create or select a case first.', 'Buat atau pilih kasus terlebih dahulu.'), 'warn');
      setSection('cases');
      return;
    }
    const res = await linkEntityToCase(session, targetCase.case_id, {
      entity_id: entityId,
      label,
      link_type: linkType,
    });
    if (res.ok) {
      pushToast(T(`Linked ${label} to case ${targetCase.case_id.slice(0, 8)}`, `Entitas ${label} ditautkan ke kasus ${targetCase.case_id.slice(0, 8)}`));
      await refreshStatus(session);
      setSection('cases');
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
  }

  async function handleExportDossier(caseId: string) {
    if (!session) return;
    const res = await fetchCaseDossier(session, caseId);
    if (res.ok && res.data) {
      const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `fraudshield-dossier-${caseId.slice(0, 8)}.json`;
      a.click();
      URL.revokeObjectURL(url);
      pushToast(T('SAR/STR Dossier exported', 'Dossier SAR/STR diekspor'));
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
  }

  async function handleFocusGraphEntity(entityId: string) {
    if (!session) return;
    const res = await fetchNetworkGraph(session, entityId);
    if (res.ok && res.data) {
      setGraphData(res.data);
      pushToast(T('Loaded 2-hop ego-graph', 'Ego-graph 2-hop dimuat'));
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
      lgf: Math.max(0, Math.min(1, Number(strLgf) || 0.8)),
      review_cost: Math.max(0, Number(strCost) || 25000),
      prevention: Math.max(0, Math.min(1, Number(strPrev) || 0.9)),
      mode: strMode === 'hindsight' ? 'hindsight' : 'online',
    });
    if (res.ok && res.data) {
      setStrSim(res.data);
      pushToast(res.data.feasible ? T('Strategy simulated', 'Strategi disimulasikan') : T('Capacity infeasible', 'Kapasitas tidak layak'), res.data.feasible ? 'info' : 'warn');
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
  }

  async function handleRunEdaTrain(opts: { max_rows: number; use_class_weight: boolean }) {
    if (!session) {
      pushToast(T('Start Demo Session first.', 'Mulai Sesi Demo dahulu.'), 'warn');
      return;
    }
    setTrainBusy(true);
    const res = await runLocalEdaAndTrain(session, opts);
    if (res.ok) {
      if (res.eda) setEdaData(res.eda);
      pushToast(T('EDA & ML training completed', 'EDA & training ML selesai'));
      await refreshStatus(session);
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
    setTrainBusy(false);
  }

  async function handleSeedSynthetic() {
    if (!session) {
      pushToast(T('Start Demo Session first.', 'Mulai Sesi Demo dahulu.'), 'warn');
      return;
    }
    setSeedBusy(true);
    const res = await seedSyntheticDemo(session);
    if (res.ok && res.data) {
      if (Array.isArray(res.data.cases) && res.data.cases.length > 0) {
        setCasesList((prev) => [...(res.data?.cases || []), ...prev]);
        setActiveCaseId(res.data.cases[0].case_id);
      }
      pushToast(
        T(
          `Seeded ${res.data.events_processed} DS-D events, ${res.data.cases?.length || 0} cases & ${res.data.edges_created} graph edges (${res.data.bundle_id})`,
          `${res.data.events_processed} event DS-D, ${res.data.cases?.length || 0} kasus & ${res.data.edges_created} relasi graf dimuat (${res.data.bundle_id})`,
        ),
      );
      await refreshStatus(session);
    } else {
      pushToast(`${res.error?.code}: ${res.error?.message}`, 'bad');
    }
    setSeedBusy(false);
  }

  async function handleTransitionAlert(alertIds: string[], nextState: 'ACK' | 'NEW') {
    if (!session || alertIds.length === 0) return;
    const results = await Promise.all(alertIds.map((id) => transitionAlert(session, id, nextState)));
    const firstErr = results.find((r) => !r.ok)?.error;
    if (firstErr) {
      pushToast(`${firstErr.code}: ${firstErr.message}`, 'bad');
      return;
    }
    pushToast(
      nextState === 'ACK'
        ? T(`Acknowledged ${alertIds.length} alert(s)`, `${alertIds.length} peringatan diakui`)
        : T(`Reopened ${alertIds.length} alert(s)`, `${alertIds.length} peringatan dibuka kembali`),
    );
    await refreshStatus(session);
  }

  async function handleCreatePolicyDraft(name: string, threshold: number) {
    if (!session) {
      pushToast(T('Start a session first.', 'Mulai sesi terlebih dahulu.'), 'warn');
      return;
    }
    const res = await createPolicyDraft(session, name, threshold);
    if (res.ok && res.data) {
      const pvId = String(res.data.policy_version_id || '');
      const hash = String(res.data.target_hash || '');
      if (pvId) setPolicyVersionId(pvId);
      if (hash) setPolicyHash(hash);
      setPolicyState('SUBMITTED');
      pushToast(T('Policy draft saved', 'Draf kebijakan disimpan'));
      await refreshStatus(session);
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
    ? T('Connecting…', 'Menghubungkan…')
    : health
      ? `${T('Online', 'Aktif')} · ${health.active_bundle_id || 'paysim-xgb-v1'}`
      : T('Offline', 'Luring');

  const activeCase = casesList.find((c) => c.case_id === activeCaseId) || casesList[0] || null;
  const highRiskRows = txItems.filter((t) => t.band === 'HIGH' || t.band === 'CRITICAL');

  if (!enteredWorkstation) {
    return (
      <LoginGate
        lang={lang}
        onLangChange={setLang}
        theme={theme}
        onToggleTheme={toggleTheme}
        busy={loginBusy}
        errorText={loginErr}
        onStartDemo={(scopeProfile) => void handleBootstrapSession(scopeProfile)}
      />
    );
  }

  return (
    <TerminalShell
      activeSection={section}
      onSectionChange={setSection}
      lang={lang}
      onLangChange={setLang}
      theme={theme}
      onToggleTheme={toggleTheme}
      role={role}
      onRoleChange={setRole}
      viewState={viewState}
      onViewStateChange={setViewState}
      backendLabel={backendLabel}
    >
      <div className="fs-panel" style={{ padding: '10px 14px', display: 'flex', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 10 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, minWidth: 0 }}>
          <span className={`fs-tag ${session ? 'good' : 'warn'}`}>
            {session ? T('ACTIVE WORKSPACE', 'WORKSPACE AKTIF') : T('READ-ONLY PREVIEW', 'PRATINJAU BACA-SAJA')}
          </span>
          <span className="muted" style={{ fontSize: 12 }}>
            {session
              ? T('Live scoring, alerts, cases, and risk analytics are enabled.', 'Skor langsung, peringatan, kasus, dan analitik risiko aktif.')
              : T('Start an analyst session to enable live investigation and case actions.', 'Mulai sesi analis untuk mengaktifkan investigasi dan tindakan kasus.')}
          </span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'nowrap', marginLeft: 'auto' }}>
          <button type="button" className="fs-btn primary sm" onClick={() => void handleBootstrapSession()}>
            {session ? T('New Session', 'Sesi Baru') : T('Start Session', 'Mulai Sesi')}
          </button>
          <button type="button" className="fs-btn sm" disabled={!session || seedBusy} onClick={() => void handleSeedSynthetic()}>
            {seedBusy ? T('Loading Sample…', 'Memuat Sampel…') : T('Load Sample Data', 'Muat Data Simulasi')}
          </button>
          <button type="button" className="fs-btn sm" onClick={() => void refreshStatus()}>
            {T('Refresh', 'Segarkan')}
          </button>
          {session ? (
            <button type="button" className="fs-btn sm" onClick={handleSignOut}>
              {T('Sign Out', 'Keluar')}
            </button>
          ) : null}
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
            label: T('Risk Engine', 'Mesin Risiko'),
            value: viewState === 'loading' || healthLoading ? '…' : health ? T('READY', 'SIAP') : T('OFFLINE', 'LURING'),
            note: health?.active_bundle_id || T('No active model', 'Belum ada model aktif'),
            tone: health?.status === 'ok' ? 'good' : 'warn',
            spark: [88, 92, 95, 94, 98, 99],
          },
          {
            label: T('Data Store', 'Penyimpanan Data'),
            value: viewState === 'loading' || healthLoading ? '…' : health?.db_bound ? T('CONNECTED', 'TERHUBUNG') : T('DISCONNECTED', 'TERPUTUS'),
            note: T('Currency: IDR · Timezone: UTC', 'Mata uang: IDR · Zona waktu: UTC'),
            tone: health?.db_bound ? 'good' : 'warn',
            spark: [100, 100, 100, 100, 100],
          },
          {
            label: T('Stream Progress', 'Progres Aliran'),
            value: replayRun ? `${replayRun.cursor}/16` : T('READY', 'SIAP'),
            note: replayRun ? replayRun.state : T('16-event transaction window', 'Jendela 16 transaksi'),
            tone: replayRun?.state === 'RUNNING' ? 'good' : 'default',
            spark: [0, 2, 4, 6, replayRun?.cursor ?? 0],
          },
          {
            label: T('Processed Transactions', 'Transaksi Diproses'),
            value: txLoading ? '…' : String(txItems.length),
            note: `${highRiskRows.length} ${T('high/critical', 'tinggi/kritis')}`,
            tone: txErr ? 'warn' : 'default',
            spark: txItems.length > 1 ? txItems.map((t) => t.risk_score ?? 12) : [10, 14, 12, 18],
          },
        ]}
      />

      {(['overview', 'transactions', 'alerts', 'cases', 'live'] as WorkbenchSection[]).includes(section) ? (
        <CoreWorkspaceViews
          section={section}
          onSectionChange={setSection}
          T={T}
          role={role}
          viewState={viewState}
          session={session}
          health={health}
          txItems={txItems}
          txErr={txErr}
          alertsList={alertsList}
          onTransitionAlert={(ids, st) => void handleTransitionAlert(ids, st)}
          replayRun={replayRun}
          replayBusy={replayBusy}
          onStartReplay={() => void handleStartReplay()}
          onBatchReplay={() => void handleBatchReplay()}
          onControlReplay={(act) => void handleControlReplay(act)}
          amount={amount}
          setAmount={setAmount}
          priorCount={priorCount}
          setPriorCount={setPriorCount}
          reviewSlots={reviewSlots}
          setReviewSlots={setReviewSlots}
          scoring={scoring}
          scoreRes={scoreRes}
          scoreErr={scoreErr}
          derivedScore={derivedScore}
          onScoreSubmit={handleScoreSubmit}
          casesList={casesList}
          activeCase={activeCase}
          onSelectCase={setActiveCaseId}
          caseDisposition={disposition}
          setCaseDisposition={setDisposition}
          caseReason={caseReason}
          setCaseReason={setCaseReason}
          onCreateCase={handleCreateCase}
          onCaseDecision={(act) => void handleCaseDecision(act)}
          onSaveCaseNote={(cid, pl) => void handleSaveCaseNote(cid, pl)}
          onExportDossier={(cid) => void handleExportDossier(cid)}
          selectedDecisionId={selectedDecisionId}
          onSelectDecisionId={setSelectedDecisionId}
          queueWidth={queueWidth}
          setQueueWidth={setQueueWidth}
          inspWidth={inspWidth}
          setInspWidth={setInspWidth}
          onToast={pushToast}
        />
      ) : (['network', 'engine', 'explainability', 'policies', 'strategy', 'analytics'] as WorkbenchSection[]).includes(section) ? (
        <IntelligenceViews
          section={section}
          onSectionChange={setSection}
          T={T}
          session={session}
          health={health}
          txItems={txItems}
          graphData={graphData}
          onRefresh={() => void refreshStatus()}
          onFocusGraphEntity={(eid) => void handleFocusGraphEntity(eid)}
          onAttachEntityToCase={(eid, lbl, ltype) => void handleAttachEntityToCase(eid, lbl, ltype)}
          amount={amount}
          setAmount={setAmount}
          priorCount={priorCount}
          setPriorCount={setPriorCount}
          reviewSlots={reviewSlots}
          setReviewSlots={setReviewSlots}
          scoring={scoring}
          scoreRes={scoreRes}
          scoreErr={scoreErr}
          derivedScore={derivedScore}
          onScoreSubmit={handleScoreSubmit}
          selectedDecisionId={selectedDecisionId}
          onSelectDecisionId={setSelectedDecisionId}
          expData={explData}
          expErr={explErr}
          onLoadExplanation={() => void handleFetchExplanation()}
          policyThreshold={policyThreshold}
          setPolicyThreshold={setPolicyThreshold}
          policyVersionId={policyVersionId}
          setPolicyVersionId={setPolicyVersionId}
          policyHash={policyHash}
          setPolicyHash={setPolicyHash}
          policyState={policyState}
          setPolicyState={setPolicyState}
          policiesList={policiesList}
          onCreatePolicyDraft={(name, thr) => void handleCreatePolicyDraft(name, thr)}
          onPolicyDecision={(act) => void handlePolicyDecision(act)}
          quotaItems={quotaItems}
          quotaErr={quotaErr}
          strThreshold={strThreshold}
          setStrThreshold={setStrThreshold}
          strK={strK}
          setStrK={setStrK}
          strLgf={strLgf}
          setStrLgf={setStrLgf}
          strCost={strCost}
          setStrCost={setStrCost}
          strPrev={strPrev}
          setStrPrev={setStrPrev}
          strMode={strMode}
          setStrMode={setStrMode}
          strSim={strSim}
          onRunStrategy={handleRunStrategy}
          cohorts={cohortsData}
          onToast={pushToast}
        />
      ) : (
        <EngineeringAdminViews
          section={section}
          T={T}
          lang={lang}
          onLangChange={setLang}
          role={role}
          onRoleChange={setRole}
          session={session}
          health={health}
          mlExps={mlExps}
          edaData={edaData}
          trainBusy={trainBusy}
          onRunEdaTrain={(opts) => void handleRunEdaTrain(opts)}
          registry={registryData}
          telemetry={{
            dlq_count: telemetryData?.dlq_count ?? 0,
            drift_reports: telemetryData?.drift_reports.length ?? 0,
            active_pointers: registryData?.active_pointers.length ?? 0,
          }}
          onRefresh={() => void refreshStatus()}
          onSectionChange={setSection}
          onOpenLoginGate={() => setEnteredWorkstation(false)}
          onToast={pushToast}
        />
      )}

      <Toast message={toastMsg} onDismiss={() => setToastMsg(null)} />
    </TerminalShell>
  );
}
