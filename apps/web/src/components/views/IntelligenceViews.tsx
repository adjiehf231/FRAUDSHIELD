'use client';

import { useState, type FormEvent } from 'react';
import type {
  ApiErrorShape,
  CohortsResponse,
  DemoSession,
  ExplanationResponse,
  HealthResponse,
  NetworkGraphResponse,
  PolicyVersionRecord,
  QuotaItem,
  ScoreResponse,
  StrategySimResponse,
  TransactionRecord,
} from '../../lib/api';
import {
  CostFrontierChart,
  DistributionBars,
  NetworkGraphSvg,
  TrendChart,
  WaterfallChart,
} from '../ui/Charts';
import { DagPipeline } from '../ui/DagPipeline';
import { FilterBar } from '../ui/FilterBar';
import { MetricStrip } from '../ui/MetricStrip';
import { Panel } from '../ui/Panel';
import { RiskGauge } from '../ui/RiskGauge';
import { RiskTag } from '../ui/RiskTag';
import type { WorkbenchSection } from '../ui/TerminalShell';
import { exportTransactionsCsv } from './CoreWorkspaceViews';

export interface IntelligenceViewsProps {
  section: WorkbenchSection;
  onSectionChange: (s: WorkbenchSection) => void;
  T: (en: string, id: string) => string;
  session: DemoSession | null;
  health: HealthResponse | null;
  txItems: TransactionRecord[];
  graphData: NetworkGraphResponse | null;
  onRefresh: () => void;
  onFocusGraphEntity?: (entityId: string) => void;
  onAttachEntityToCase?: (entityId: string, label: string, linkType: string) => void;
  amount: string;
  setAmount: (v: string) => void;
  priorCount: string;
  setPriorCount: (v: string) => void;
  reviewSlots: string;
  setReviewSlots: (v: string) => void;
  scoring: boolean;
  scoreRes: ScoreResponse | null;
  scoreErr: ApiErrorShape | null;
  derivedScore: number | null;
  onScoreSubmit: (e: FormEvent) => void;
  selectedDecisionId: string;
  onSelectDecisionId: (id: string) => void;
  expData: ExplanationResponse | null;
  expErr: ApiErrorShape | null;
  onLoadExplanation: () => void;
  policyThreshold: number;
  setPolicyThreshold: (v: number) => void;
  policyVersionId: string;
  setPolicyVersionId: (v: string) => void;
  policyHash: string;
  setPolicyHash: (v: string) => void;
  policyState: string;
  setPolicyState: (v: string) => void;
  policiesList: PolicyVersionRecord[];
  onCreatePolicyDraft: (name: string, threshold: number) => void;
  onPolicyDecision: (act: 'APPROVED' | 'RETURNED') => void;
  quotaItems: QuotaItem[];
  quotaErr: ApiErrorShape | null;
  strThreshold: string;
  setStrThreshold: (v: string) => void;
  strK: string;
  setStrK: (v: string) => void;
  strLgf: string;
  setStrLgf: (v: string) => void;
  strCost: string;
  setStrCost: (v: string) => void;
  strPrev: string;
  setStrPrev: (v: string) => void;
  strMode: 'online' | 'hindsight';
  setStrMode: (v: 'online' | 'hindsight') => void;
  strSim: StrategySimResponse | null;
  onRunStrategy: (e: FormEvent) => void;
  cohorts: CohortsResponse | null;
  onToast: (msg: string, tone?: 'info' | 'warn' | 'bad') => void;
}

export function IntelligenceViews(p: IntelligenceViewsProps) {
  const { T } = p;
  const [netTab, setNetTab] = useState<'graph' | 'list'>('graph');
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [strHorizon, setStrHorizon] = useState('30d');
  const [anSearch, setAnSearch] = useState('');
  const [anBand, setAnBand] = useState('ALL');

  if (p.section === 'network') {
    const nodes = p.graphData?.nodes || [];
    const edges = p.graphData?.edges || [];
    const selNode = nodes.find((n) => n.id === selectedNodeId) || nodes[0] || null;
    return (
      <div className="fs-bento">
        <Panel
          title={T('Entity Relationship Map', 'Peta Relasi Entitas')}
          subtitle={T('Connected accounts, devices & merchants (depth 2)', 'Akun, perangkat & merchant terhubung (kedalaman 2)')}
          span={8}
          actions={
            <div style={{ display: 'flex', gap: 6 }}>
              <button type="button" className={`fs-btn sm${netTab === 'graph' ? ' primary' : ''}`} onClick={() => setNetTab('graph')}>
                {T('Graph', 'Graf')}
              </button>
              <button type="button" className={`fs-btn sm${netTab === 'list' ? ' primary' : ''}`} onClick={() => setNetTab('list')}>
                {T('Accessible list', 'Daftar aksesibel')}
              </button>
              <button type="button" className="fs-btn sm" onClick={p.onRefresh}>{T('Refresh', 'Segarkan')}</button>
            </div>
          }
        >
          {!p.session ? (
            <div className="fs-banner warn">{T('Start Demo Session to query /api/v1/network/graph.', 'Mulai Sesi Demo untuk mengambil graf jaringan.')}</div>
          ) : netTab === 'graph' && nodes.length > 0 ? (
            <NetworkGraphSvg nodes={nodes} edges={edges} selectedId={selNode?.id || null} onSelectNode={setSelectedNodeId} />
          ) : (
            <div className="fs-tablewrap">
              <table className="fs-table">
                <thead><tr><th>Entity ID</th><th>Type</th><th>Label</th></tr></thead>
                <tbody>
                  {nodes.map((n) => (
                    <tr key={n.id} onClick={() => setSelectedNodeId(n.id)} style={{ cursor: 'pointer', background: selNode?.id === n.id ? 'var(--selected)' : undefined }}>
                      <td className="mono">{n.id}</td>
                      <td><span className="fs-tag info">{n.entity_type}</span></td>
                      <td>{n.label}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>
        <Panel title={T('Entity Inspector', 'Inspektur Entitas')} subtitle={T('Graph Topology Summary', 'Ringkasan Topologi Graf')} span={4}>
          <div className="fs-inner-surface fs-kv mono">
            <div className="fs-kv-row"><span className="muted">Nodes</span><span>{nodes.length} / {p.graphData?.cap_nodes ?? 200}</span></div>
            <div className="fs-kv-row"><span className="muted">Edges</span><span>{edges.length} / {p.graphData?.cap_edges ?? 400}</span></div>
            <div className="fs-kv-row"><span className="muted">Selected</span><span>{selNode ? selNode.id.slice(0, 12) : '—'}</span></div>
            <div className="fs-kv-row"><span className="muted">Type</span><span>{selNode?.entity_type || '—'}</span></div>
          </div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <button
              type="button"
              className="fs-btn sm"
              disabled={!selNode || !p.onFocusGraphEntity}
              onClick={() => selNode && p.onFocusGraphEntity?.(selNode.id)}
            >
              {T('Explore 2-Hop Ego-Graph', 'Telusuri Ego-Graph 2-Hop')}
            </button>
            <button
              type="button"
              className="fs-btn primary sm"
              disabled={!selNode}
              onClick={() => {
                if (selNode && p.onAttachEntityToCase) {
                  p.onAttachEntityToCase(selNode.id, selNode.label, selNode.entity_type);
                } else {
                  p.onToast(T(`Attached entity ${selNode?.id.slice(0, 8)} to case draft`, `Entitas ${selNode?.id.slice(0, 8)} dilampirkan ke draf kasus`));
                  p.onSectionChange('cases');
                }
              }}
            >
              {T('Attach to case draft', 'Lampirkan ke kasus')}
            </button>
          </div>
        </Panel>
      </div>
    );
  }

  if (p.section === 'engine') {
    const stages = [
      { id: 's1', code: 'S1', title: T('Input Validation', 'Validasi Input'), status: 'ok' as const, detail: T('Strict schema & non-negative bounds validation.', 'Validasi skema ketat & batas non-negatif.') },
      { id: 's2', code: 'S2', title: T('Feature Assembly', 'Perakitan Fitur'), status: 'ok' as const, detail: T('24h causal velocity & transaction amount assembly.', 'Perakitan fitur kecepatan 24 jam & nominal transaksi.') },
      { id: 's3', code: 'S3', title: T('Risk Model', 'Model Risiko'), status: 'info' as const, detail: `${T('Active model', 'Model aktif')}: ${p.health?.active_bundle_id || 'paysim-xgb-v1'}` },
      { id: 's4', code: 'S4', title: T('Calibration', 'Kalibrasi'), status: 'ok' as const, detail: T('Calibrated fraud probability mapping (0–100%).', 'Pemetaan probabilitas fraud terkalibrasi (0–100%).') },
      { id: 's5', code: 'S5', title: T('Policy & Capacity', 'Kebijakan & Kapasitas'), status: 'warn' as const, detail: T('Threshold & review slot capacity evaluation.', 'Evaluasi ambang batas & kapasitas tinjauan.') },
      { id: 's6', code: 'S6', title: T('Decision Trace', 'Jejak Keputusan'), status: 'ok' as const, detail: T('Auditable decision record & SHAP attribution.', 'Rekaman keputusan & atribusi fitur SHAP.') },
    ];
    return (
      <>
        <MetricStrip
          items={[
            { label: T('Active Model', 'Model Aktif'), value: p.health?.active_bundle_id || 'paysim-xgb-v1', tone: 'good' },
            { label: T('Derived Score', 'Skor Terhitung'), value: p.derivedScore != null ? `${Math.round(p.derivedScore)}/100` : T('READY', 'SIAP'), tone: 'default' },
            { label: T('Action', 'Aksi'), value: p.scoreRes?.action || '—', tone: 'default' },
            { label: T('Latency', 'Latensi'), value: p.scoreRes?.latency_ms != null ? `${p.scoreRes.latency_ms}ms` : '<15ms', tone: 'good' },
          ]}
        />
        <div className="fs-bento">
          <Panel title={T('6-Stage Scoring Pipeline', 'Alur Mesin Skor 6-Tahap')} subtitle={T('Deterministic Risk Decision Flow', 'Alur Keputusan Risiko Deterministik')} span={7}>
            <DagPipeline stages={stages} label={T('Scoring pipeline stages', 'Tahap pipeline skor')} />
          </Panel>
          <Panel title={T('Disposition & Live Probe', 'Disposisi & Probe Langsung')} subtitle={T('Instant risk evaluation', 'Evaluasi risiko instan')} span={5}>
            <form onSubmit={p.onScoreSubmit} style={{ display: 'grid', gap: 10 }}>
              <label htmlFor="eng-amount" style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">{T('Amount (IDR)', 'Nominal (IDR)')}</span>
                <input id="eng-amount" className="fs-input" type="number" min={0} step="1000" value={p.amount} onChange={(e) => p.setAmount(e.target.value)} />
              </label>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
                <input className="fs-input" type="number" min={0} value={p.priorCount} onChange={(e) => p.setPriorCount(e.target.value)} aria-label="Prior 24h" />
                <input className="fs-input" type="number" min={0} value={p.reviewSlots} onChange={(e) => p.setReviewSlots(e.target.value)} aria-label="Review slots" />
              </div>
              <button type="submit" className="fs-btn primary" disabled={p.scoring}>{p.scoring ? '…' : T('Execute Score Probe', 'Jalankan Probe Skor')}</button>
            </form>
            <div className="fs-inner-surface" style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
              <RiskGauge score={p.derivedScore} />
              <div style={{ display: 'grid', gap: 4 }}>
                <RiskTag band={p.scoreRes?.band || (p.derivedScore === null ? 'UNSCORED' : 'MEDIUM')} />
                <span className="mono" style={{ fontSize: 12 }}>Reason: {p.scoreRes?.reason_code || 'THRESHOLD_POLICY'}</span>
              </div>
            </div>
          </Panel>
        </div>
      </>
    );
  }

  if (p.section === 'explainability') {
    return (
      <>
        <MetricStrip
          items={[
            { label: T('Method', 'Metode'), value: p.expData?.method || 'SHAP', tone: 'good' },
            { label: T('Status', 'Status'), value: p.expData?.explanation_status || 'READY', tone: 'default' },
            { label: T('Base Margin', 'Margin Dasar'), value: p.expData ? p.expData.base_margin.toFixed(3) : '—' },
            { label: T('Calibrated P', 'P Terkalibrasi'), value: p.expData?.calibrated_p != null ? `${(p.expData.calibrated_p * 100).toFixed(1)}%` : '—' },
          ]}
        />
        <div className="fs-bento">
          <Panel
            title={T('Feature Attribution Waterfall', 'Waterfall Atribusi Fitur')}
            subtitle={T('Additive SHAP contributions per decision', 'Kontribusi SHAP aditif per keputusan')}
            span={7}
            actions={
              <div style={{ display: 'flex', gap: 6 }}>
                <input className="fs-input" style={{ width: 220 }} placeholder={T('Decision ID…', 'ID Keputusan…')} value={p.selectedDecisionId} onChange={(e) => p.onSelectDecisionId(e.target.value)} />
                <button type="button" className="fs-btn primary sm" onClick={p.onLoadExplanation}>{T('Load', 'Muat')}</button>
              </div>
            }
          >
            {p.expErr ? (
              <div className="fs-banner warn">{p.expErr.code}: {p.expErr.message}</div>
            ) : p.expData && p.expData.contributions.length > 0 ? (
              <WaterfallChart contributions={p.expData.contributions} baseMargin={p.expData.base_margin} />
            ) : (
              <div className="fs-inner-surface muted">{T('Select a scored transaction or enter Decision ID to view feature attribution.', 'Pilih transaksi berskor atau masukkan ID Keputusan untuk melihat atribusi fitur.')}</div>
            )}
          </Panel>
          <Panel title={T('Feature Contribution Table', 'Tabel Kontribusi Fitur')} subtitle={T('Exact Log-Odds Breakdown', 'Rincian Log-Odds Fitur')} span={5}>
            {p.expData && p.expData.contributions.length > 0 ? (
              <div className="fs-tablewrap">
                <table className="fs-table">
                  <thead><tr><th>Feature</th><th className="num">Value</th><th className="num">Margin</th></tr></thead>
                  <tbody>
                    {p.expData.contributions.map((c) => (
                      <tr key={c.feature}>
                        <td className="mono">{c.feature}</td>
                        <td className="num mono">{c.value}</td>
                        <td className="num mono">{c.contribution >= 0 ? `+${c.contribution.toFixed(4)}` : c.contribution.toFixed(4)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="fs-inner-surface muted">{T('No explanation loaded.', 'Belum ada penjelasan dimuat.')}</div>
            )}
          </Panel>
        </div>
      </>
    );
  }

  if (p.section === 'policies') {
    const scored = p.txItems.filter((t) => t.risk_score != null);
    const hits = scored.filter((t) => (t.risk_score ?? 0) >= p.policyThreshold).length;
    const histBins = Array.from({ length: 16 }, (_, b) => {
      const lo = b * (100 / 16);
      const hi = (b + 1) * (100 / 16);
      const count = scored.filter((t) => (t.risk_score ?? 0) >= lo && (t.risk_score ?? 0) < hi).length;
      return { lo, count };
    });
    const maxBin = Math.max(1, ...histBins.map((b) => b.count));

    return (
      <div className="fs-bento">
        <Panel title={T('Rule Editor & Threshold Histogram', 'Editor Aturan & Histogram Ambang')} subtitle={T('Interactive risk threshold & dual-control policy editor', 'Editor ambang risiko & kebijakan kontrol ganda')} span={7}>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span className="eyebrow">{T('Candidate Threshold (0–100)', 'Ambang Kandidat (0–100)')}</span>
            <span className="mono">{hits}/{scored.length} hits</span>
          </div>
          <div className="fs-policy-hist" aria-label="Score distribution histogram">
            {histBins.map((b, i) => (
              <div
                key={i}
                className={`fs-policy-bar${b.lo >= p.policyThreshold ? ' is-hit' : ''}`}
                style={{ height: `${Math.max(10, Math.round((b.count / maxBin) * 100))}%` }}
              />
            ))}
          </div>
          <input type="range" min={0} max={100} value={p.policyThreshold} onChange={(e) => { p.setPolicyThreshold(Number(e.target.value)); p.setPolicyState('DRAFT'); }} />
          <pre className="fs-inner-surface mono" style={{ margin: 0, fontSize: 12 }}>{`WHEN risk_score >= ${p.policyThreshold}\nTHEN REVIEW\nELSE baseline_action`}</pre>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
            <span className="fs-tag info">STATE: {p.policyState}</span>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <button type="button" className="fs-btn sm" onClick={() => p.onCreatePolicyDraft(`threshold-${p.policyThreshold}`, p.policyThreshold)}>{T('Save Draft', 'Simpan Draf')}</button>
              <button type="button" className="fs-btn sm" onClick={() => p.onToast(T(`Dry-run: ${hits} transactions impacted`, `Uji Kering: ${hits} transaksi terdampak`))}>{T('Dry-run', 'Uji Kering')}</button>
              <button type="button" className="fs-btn primary sm" onClick={() => p.onPolicyDecision('APPROVED')}>{T('Approve', 'Setujui')}</button>
              <button type="button" className="fs-btn sm" onClick={() => p.onPolicyDecision('RETURNED')}>{T('Return', 'Kembalikan')}</button>
            </div>
          </div>
          {p.policiesList.length > 0 ? (
            <div className="fs-tablewrap">
              <table className="fs-table">
                <thead><tr><th>{T('Policy', 'Kebijakan')}</th><th>{T('Version', 'Versi')}</th><th>{T('Status', 'Status')}</th></tr></thead>
                <tbody>
                  {p.policiesList.map((pol) => (
                    <tr
                      key={pol.policy_version_id}
                      onClick={() => {
                        p.setPolicyVersionId(pol.policy_version_id);
                        p.setPolicyHash(pol.target_hash);
                        p.setPolicyState(pol.status);
                        const thr = Number((pol.config as Record<string, unknown>)?.score_threshold);
                        if (Number.isFinite(thr)) p.setPolicyThreshold(thr);
                      }}
                      style={{ cursor: 'pointer', background: p.policyVersionId === pol.policy_version_id ? 'var(--selected)' : undefined }}
                    >
                      <td className="mono">{pol.name}</td>
                      <td className="mono">v{pol.version}</td>
                      <td><span className="fs-tag info">{pol.status}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : null}
        </Panel>

        <Panel title={T('Version Comparison & Capacity Quotas', 'Perbandingan Versi & Kuota Kapasitas')} subtitle={T('Baseline diff & operational limits', 'Perbandingan baseline & batas operasional')} span={5}>
          <div className="fs-diff">
            <span className="muted">- baseline_threshold = 70</span>
            <span style={{ color: 'var(--green)' }}>+ candidate_threshold = {p.policyThreshold}</span>
          </div>
          {!p.session ? (
            <div className="fs-banner warn">{T('Start Demo Session to view quota.', 'Mulai Sesi Demo untuk melihat kuota.')}</div>
          ) : p.quotaErr ? (
            <div className="fs-banner warn">{p.quotaErr.code}: {p.quotaErr.message}</div>
          ) : (
            <div className="fs-tablewrap">
              <table className="fs-table">
                <thead><tr><th>Resource</th><th>Scope</th><th className="num">Used / Limit</th></tr></thead>
                <tbody>
                  {p.quotaItems.map((q, i) => (
                    <tr key={i}><td className="mono">{q.resource}</td><td className="mono">{q.scope_key}</td><td className="num mono">{q.used} / {q.limit_value}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>
      </div>
    );
  }

  if (p.section === 'strategy') {
    return (
      <div className="fs-bento">
        <Panel title={T('Scenario Assumptions', 'Asumsi Skenario')} subtitle={T('Expected-loss & review capacity modeling', 'Pemodelan kerugian & kapasitas tinjauan')} span={5}>
          <form onSubmit={p.onRunStrategy} style={{ display: 'grid', gap: 8 }}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
              <label style={{ display: 'grid', gap: 3 }}>
                <span className="eyebrow">{T('Threshold (0–100)', 'Ambang (0–100)')}</span>
                <input className="fs-input" type="number" min={0} max={100} value={p.strThreshold} onChange={(e) => p.setStrThreshold(e.target.value)} />
              </label>
              <label style={{ display: 'grid', gap: 3 }}>
                <span className="eyebrow">{T('Capacity K', 'Kapasitas K')}</span>
                <input className="fs-input" type="number" min={0} max={50} value={p.strK} onChange={(e) => p.setStrK(e.target.value)} />
              </label>
              <label style={{ display: 'grid', gap: 3 }}>
                <span className="eyebrow">LGF</span>
                <input className="fs-input" type="number" step="0.05" min={0} max={1} value={p.strLgf} onChange={(e) => p.setStrLgf(e.target.value)} />
              </label>
              <label style={{ display: 'grid', gap: 3 }}>
                <span className="eyebrow">{T('Review Cost', 'Biaya Tinjauan')}</span>
                <input className="fs-input" type="number" step="1000" value={p.strCost} onChange={(e) => p.setStrCost(e.target.value)} />
              </label>
              <label style={{ display: 'grid', gap: 3 }}>
                <span className="eyebrow">{T('Prevention Rate', 'Laju Pencegahan')}</span>
                <input className="fs-input" type="number" step="0.05" min={0} max={1} value={p.strPrev} onChange={(e) => p.setStrPrev(e.target.value)} />
              </label>
              <label style={{ display: 'grid', gap: 3 }}>
                <span className="eyebrow">{T('Mode / Horizon', 'Mode / Horizon')}</span>
                <select className="fs-select" value={p.strMode} onChange={(e) => p.setStrMode(e.target.value === 'hindsight' ? 'hindsight' : 'online')}>
                  <option value="online">online ({strHorizon})</option>
                  <option value="hindsight">hindsight ({strHorizon})</option>
                </select>
              </label>
            </div>
            <label style={{ display: 'grid', gap: 3 }}>
              <span className="eyebrow">{T('Window Horizon', 'Jendela Horizon')}</span>
              <select className="fs-select" value={strHorizon} onChange={(e) => setStrHorizon(e.target.value)}>
                <option value="7d">7 days</option>
                <option value="30d">30 days</option>
                <option value="90d">90 days</option>
              </select>
            </label>
            <div style={{ display: 'flex', gap: 8 }}>
              <button type="submit" className="fs-btn primary" style={{ flex: 1 }}>{T('Run Scenario', 'Jalankan Skenario')}</button>
              <button type="button" className="fs-btn sm" onClick={() => { p.setStrThreshold('55'); p.setStrK('10'); p.setStrLgf('0.80'); p.setStrCost('25000'); p.setStrPrev('0.90'); p.setStrMode('online'); }}>
                {T('Reset', 'Reset')}
              </button>
            </div>
          </form>
        </Panel>

        <Panel title={T('Baseline vs Candidate Cost-Frontier', 'Baseline vs Kandidat Kurva Biaya')} subtitle={T('Net financial impact & capacity feasibility', 'Dampak finansial bersih & kelayakan kapasitas')} span={7}>
          {p.strSim ? (
            <div style={{ display: 'grid', gap: 10 }}>
              {!p.strSim.feasible ? (
                <div className="fs-banner warn">{T('Infeasible capacity', 'Kapasitas tidak layak')} ({p.strSim.wanted} &gt; {p.strSim.budget_k})</div>
              ) : (
                <span className="fs-tag good">{T('Feasible Strategy', 'Strategi Layak')}</span>
              )}
              <CostFrontierChart
                baselineCost={p.strSim.baseline_cost}
                candidateCost={p.strSim.candidate_cost}
                threshold={Number(p.strThreshold) || 55}
              />
              <div className="fs-inner-surface fs-kv mono">
                <div className="fs-kv-row"><span>Baseline Cost</span><span>{p.strSim.baseline_cost.toLocaleString('en-US')}</span></div>
                <div className="fs-kv-row"><span>Candidate Cost</span><span>{p.strSim.candidate_cost !== null ? p.strSim.candidate_cost.toLocaleString('en-US') : 'N/A'}</span></div>
                <div className="fs-kv-row"><span>Avoided Loss</span><span>{p.strSim.avoided !== null ? p.strSim.avoided.toLocaleString('en-US') : 'N/A'}</span></div>
              </div>
            </div>
          ) : (
            <div className="fs-inner-surface muted">{T('Run a simulation to plot Cost-Frontier curve.', 'Jalankan simulasi untuk memplot kurva Cost-Frontier.')}</div>
          )}
        </Panel>
      </div>
    );
  }

  // section === 'analytics'
  const cohortRows = (p.cohorts?.breakdown || []).filter((b) => {
    const matchBand = anBand === 'ALL' || (b.risk_band || 'UNSCORED') === anBand;
    const matchQ = !anSearch.trim() || b.unit.toLowerCase().includes(anSearch.toLowerCase()) || b.status.toLowerCase().includes(anSearch.toLowerCase());
    return matchBand && matchQ;
  });
  return (
    <>
      <FilterBar
        search={anSearch}
        onSearchChange={setAnSearch}
        bandFilter={anBand}
        onBandFilterChange={setAnBand}
        onExportCsv={() => exportTransactionsCsv(p.txItems)}
        searchPlaceholder={T('Filter cohort unit or status…', 'Filter unit kohor atau status…')}
        exportLabel={T('Export CSV', 'Ekspor CSV')}
      />
      <MetricStrip
        items={[
          { label: T('Total Events', 'Total Event'), value: String(p.cohorts?.total_events ?? 0) },
          { label: T('Scored Events', 'Event Berskor'), value: String(p.cohorts?.scored_events ?? 0), tone: 'good' },
          { label: T('High Risk', 'Risiko Tinggi'), value: String(p.cohorts?.high_risk_events ?? 0), tone: 'warn' },
          { label: T('High Rate', 'Rasio Tinggi'), value: p.cohorts?.predicted_high_rate != null ? `${(p.cohorts.predicted_high_rate * 100).toFixed(1)}%` : '0.0%' },
        ]}
      />
      <div className="fs-bento">
        <Panel title={T('Source-Order Cohorts', 'Kohor Urutan Transaksi')} subtitle={T('Risk score trend across cohort window', 'Tren skor risiko pada jendela kohor')} span={8}>
          <TrendChart
            points={p.txItems.map((t, i) => ({ label: `#${i + 1}`, value: t.risk_score ?? 0 }))}
            primaryLabel={T('Cohort Risk Trajectory', 'Lintasan Risiko Kohor')}
            emptyLabel={T('No cohort series yet.', 'Belum ada seri kohor.')}
          />
        </Panel>
        <Panel title={T('Cohort Breakdown', 'Rincian Kohor')} subtitle={T('Risk Tier Distribution', 'Distribusi Tingkat Risiko')} span={4}>
          <DistributionBars
            buckets={[
              { band: 'HIGH_RISK', count: p.cohorts?.high_risk_events ?? 0, tone: 'warn' },
              {
                band: 'STANDARD',
                count: Math.max(0, (p.cohorts?.scored_events ?? 0) - (p.cohorts?.high_risk_events ?? 0)),
                tone: 'good',
              },
              {
                band: 'UNSCORED',
                count: Math.max(0, (p.cohorts?.total_events ?? 0) - (p.cohorts?.scored_events ?? 0)),
                tone: 'muted',
              },
            ]}
          />
        </Panel>
      </div>
      <Panel title={T('Channel Cohorts Table', 'Tabel Kohor Kanal')} subtitle={`${cohortRows.length} rows`}>
        <div className="fs-tablewrap">
          <table className="fs-table">
            <thead><tr><th>Unit</th><th>Status</th><th>Risk Band</th><th className="num">Count</th></tr></thead>
            <tbody>
              {cohortRows.map((c, idx) => (
                <tr key={idx}>
                  <td className="mono">{c.unit}</td>
                  <td className="mono">{c.status}</td>
                  <td><RiskTag band={c.risk_band || 'UNSCORED'} /></td>
                  <td className="num mono">{c.count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </>
  );
}
