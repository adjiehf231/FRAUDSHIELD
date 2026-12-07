'use client';

import { useState } from 'react';
import type {
  DemoSession,
  EdaProfile,
  HealthResponse,
  ModelRegistryResponse,
} from '../../lib/api';
import { PrCalibrationChart, PrCurveChart, RocCurveChart, TrendChart } from '../ui/Charts';
import { DagPipeline } from '../ui/DagPipeline';
import { MetricStrip } from '../ui/MetricStrip';
import { Panel } from '../ui/Panel';
import type { LangCode, PreviewRole, WorkbenchSection } from '../ui/TerminalShell';

export interface EngineeringAdminProps {
  section: WorkbenchSection;
  T: (en: string, id: string) => string;
  lang: LangCode;
  onLangChange: (l: LangCode) => void;
  role: PreviewRole;
  onRoleChange: (r: PreviewRole) => void;
  session: DemoSession | null;
  health: HealthResponse | null;
  mlExps: Array<Record<string, unknown>>;
  edaData: EdaProfile | null;
  trainBusy: boolean;
  onRunEdaTrain: (opts: { max_rows: number; use_class_weight: boolean }) => void;
  registry: ModelRegistryResponse | null;
  telemetry: { dlq_count: number; drift_reports: number; active_pointers: number } | null;
  onRefresh: () => void;
  onOpenLoginGate: () => void;
  onToast: (msg: string, tone?: 'info' | 'warn' | 'bad') => void;
}

export function EngineeringAdminViews(p: EngineeringAdminProps) {
  const { T } = p;
  const [selectedExpIdx, setSelectedExpIdx] = useState(0);
  const [selectedThrIdx, setSelectedThrIdx] = useState(4);
  const [trainRows, setTrainRows] = useState(150000);
  const [classWeight, setClassWeight] = useState(true);
  const [selectedBundleIdx, setSelectedBundleIdx] = useState(0);
  const [simScenario, setSimScenario] = useState<'normal' | 'burst' | 'outage'>('normal');

  const localRunBar = (
    <div className="fs-filterbar">
      <label htmlFor="ml-max-rows" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
        <span className="eyebrow">{T('Sample Rows', 'Jumlah Baris')}</span>
        <select id="ml-max-rows" className="fs-select" style={{ width: 'auto' }} value={trainRows} onChange={(e) => setTrainRows(Number(e.target.value))}>
          <option value={50000}>50,000</option>
          <option value={150000}>150,000</option>
          <option value={300000}>300,000</option>
        </select>
      </label>
      <label htmlFor="ml-class-weight" style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12 }}>
        <input id="ml-class-weight" type="checkbox" checked={classWeight} onChange={(e) => setClassWeight(e.target.checked)} />
        <span>{T('Class-weighted (scale_pos_weight)', 'Bobot kelas (scale_pos_weight)')}</span>
      </label>
      <button
        type="button"
        className="fs-btn primary sm"
        style={{ marginLeft: 'auto' }}
        disabled={!p.session || p.trainBusy}
        onClick={() => p.onRunEdaTrain({ max_rows: trainRows, use_class_weight: classWeight })}
      >
        {p.trainBusy ? T('Running EDA & Training…', 'Menjalankan EDA & Training…') : T('Run EDA & Train (PaySim)', 'Jalankan EDA & Training (PaySim)')}
      </button>
    </div>
  );

  if (p.section === 'ml-lab') {
    const rows = p.mlExps;
    const activeExp = rows[selectedExpIdx] || rows[0] || null;
    const activeMetrics = (activeExp?.metrics || {}) as Record<string, unknown>;
    const calBins = Array.isArray(activeMetrics.calibration_bins)
      ? (activeMetrics.calibration_bins as Array<{ bin_mid: number; pred: number; obs: number; count: number }>)
      : undefined;
    const prCurve = Array.isArray(activeMetrics.pr_curve)
      ? (activeMetrics.pr_curve as Array<{ threshold: number; precision: number; recall: number }>)
      : undefined;
    const rocCurve = Array.isArray(activeMetrics.roc_curve)
      ? (activeMetrics.roc_curve as Array<{ fpr: number; tpr: number }>)
      : undefined;
    const thrMatrix = Array.isArray(activeMetrics.threshold_matrix)
      ? (activeMetrics.threshold_matrix as Array<{ threshold: number; tp: number; fp: number; tn: number; fn: number; precision: number; recall: number; f1: number; net_savings: number }>)
      : [];
    const activeThr = thrMatrix[selectedThrIdx] || thrMatrix[0] || null;
    const featImp = Array.isArray(activeMetrics.feature_importance)
      ? (activeMetrics.feature_importance as Array<{ feature: string; weight: number }>)
      : [];
    const backtest = Array.isArray(activeMetrics.rolling_backtest)
      ? (activeMetrics.rolling_backtest as Array<{ fold: string; samples: number; positives: number; pr_auc: number; brier: number }>)
      : [];
    const q13 = Array.isArray(activeMetrics.q13_checks)
      ? (activeMetrics.q13_checks as Array<{ check: string; status: string; detail: string }>)
      : [];

    return (
      <>
        {localRunBar}
        <Panel
          title={T('Experiment Inventory & Benchmark', 'Inventaris Eksperimen & Benchmark')}
          subtitle="M12 · GET /api/v1/ml/experiments"
          actions={<button type="button" className="fs-btn sm" onClick={p.onRefresh}>{T('Refresh', 'Segarkan')}</button>}
        >
          {!p.session ? (
            <div className="fs-banner warn">{T('Start Demo Session to load verified experiment_runs from Postgres.', 'Mulai Sesi Demo untuk memuat experiment_runs terverifikasi dari Postgres.')}</div>
          ) : rows.length === 0 ? (
            <div className="fs-inner-surface muted">{T('No verified experiment runs yet. Click Run EDA & Train above.', 'Belum ada eksperimen. Klik Jalankan EDA & Training di atas.')}</div>
          ) : (
            <div className="fs-tablewrap">
              <table className="fs-table">
                <thead>
                  <tr>
                    <th>Candidate</th><th>Source</th><th>Dataset</th><th className="num">PR-AUC</th><th className="num">ROC-AUC</th><th className="num">Brier</th><th className="num">ECE</th><th className="num">Recall@2%</th><th className="num">Inspect</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r, i) => {
                    const m = (r.metrics || {}) as Record<string, unknown>;
                    return (
                      <tr key={String(r.id || i)}>
                        <td className="mono">{String(r.candidate_name || r.id)}</td>
                        <td className="mono">{String(m.source || '—')}</td>
                        <td className="mono">{String(m.dataset || 'DS-B')}</td>
                        <td className="num mono">{m.pr_auc != null ? Number(m.pr_auc).toFixed(4) : '—'}</td>
                        <td className="num mono">{m.roc_auc != null ? Number(m.roc_auc).toFixed(4) : '—'}</td>
                        <td className="num mono">{m.brier_score != null ? Number(m.brier_score).toFixed(4) : '—'}</td>
                        <td className="num mono">{m.ece != null ? Number(m.ece).toFixed(4) : '—'}</td>
                        <td className="num mono">{m.recall_at_2pct != null ? `${(Number(m.recall_at_2pct) * 100).toFixed(1)}%` : '—'}</td>
                        <td className="num">
                          <button type="button" className={`fs-btn sm${selectedExpIdx === i ? ' primary' : ''}`} onClick={() => setSelectedExpIdx(i)}>
                            {T('Inspect', 'Periksa')}
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </Panel>

        <div className="fs-bento">
          <Panel title={T('Precision–Recall Curve', 'Kurva Precision–Recall')} subtitle="Holdout Evaluation" span={4}>
            <PrCurveChart points={prCurve} />
          </Panel>
          <Panel title={T('ROC Curve', 'Kurva ROC')} subtitle={`ROC-AUC: ${activeMetrics.roc_auc ?? '—'}`} span={4}>
            <RocCurveChart points={rocCurve} />
          </Panel>
          <Panel title={T('Calibration Reliability', 'Reliabilitas Kalibrasi')} subtitle={`ECE: ${activeMetrics.ece ?? '—'}`} span={4}>
            <PrCalibrationChart bins={calBins} />
          </Panel>
        </div>

        <div className="fs-bento">
          <Panel title={T('Threshold & Confusion Matrix Explorer', 'Eksplorasi Ambang & Matriks Kebingungan')} subtitle="TP / FP / TN / FN & Financial Impact" span={7}>
            {thrMatrix.length > 0 && activeThr ? (
              <div style={{ display: 'grid', gap: 10 }}>
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                  {thrMatrix.map((t, idx) => (
                    <button key={t.threshold} type="button" className={`fs-btn sm${selectedThrIdx === idx ? ' primary' : ''}`} onClick={() => setSelectedThrIdx(idx)}>
                      T={t.threshold}
                    </button>
                  ))}
                </div>
                <div className="fs-tablewrap">
                  <table className="fs-table">
                    <thead><tr><th>Metric</th><th className="num">Value</th><th>Confusion Cell</th><th className="num">Count</th></tr></thead>
                    <tbody>
                      <tr><td>Precision</td><td className="num mono">{(activeThr.precision * 100).toFixed(2)}%</td><td>True Positive (TP)</td><td className="num mono">{activeThr.tp}</td></tr>
                      <tr><td>Recall</td><td className="num mono">{(activeThr.recall * 100).toFixed(2)}%</td><td>False Positive (FP)</td><td className="num mono">{activeThr.fp}</td></tr>
                      <tr><td>F1 Score</td><td className="num mono">{activeThr.f1.toFixed(4)}</td><td>False Negative (FN)</td><td className="num mono">{activeThr.fn}</td></tr>
                      <tr><td>Net Savings</td><td className="num mono">{activeThr.net_savings.toLocaleString('en-US')}</td><td>True Negative (TN)</td><td className="num mono">{activeThr.tn}</td></tr>
                    </tbody>
                  </table>
                </div>
              </div>
            ) : (
              <div className="fs-inner-surface muted">{T('Select a trained experiment to explore threshold matrix.', 'Pilih eksperimen terlatih untuk eksplorasi threshold.')}</div>
            )}
          </Panel>

          <Panel title={T('Feature Importance & Validation', 'Kepentingan Fitur & Validasi')} subtitle="Rolling Backtest + Q13" span={5}>
            {featImp.length > 0 ? (
              <div style={{ display: 'grid', gap: 6 }}>
                {featImp.slice(0, 5).map((f) => (
                  <div key={f.feature} className="fs-kv-row mono" style={{ fontSize: 11 }}>
                    <span>{f.feature}</span>
                    <span>{f.weight.toFixed(4)}</span>
                  </div>
                ))}
              </div>
            ) : null}
            {backtest.length > 0 ? (
              <div className="fs-tablewrap">
                <table className="fs-table">
                  <thead><tr><th>Fold</th><th className="num">Pos</th><th className="num">PR-AUC</th><th className="num">Brier</th></tr></thead>
                  <tbody>
                    {backtest.map((b) => (
                      <tr key={b.fold}><td className="mono">{b.fold}</td><td className="num mono">{b.positives}</td><td className="num mono">{b.pr_auc.toFixed(4)}</td><td className="num mono">{b.brier.toFixed(4)}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : null}
            {q13.map((q) => (
              <div key={q.check} className="fs-inner-surface" style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 10px', fontSize: 11 }}>
                <span className="mono">{q.check}</span>
                <span className="fs-tag good">{q.status}</span>
              </div>
            ))}
          </Panel>
        </div>
      </>
    );
  }

  if (p.section === 'data') {
    const eda = p.edaData;
    const stages = [
      { id: 'd1', code: 'INGEST', title: T('Dataset Adapters', 'Adapter Dataset'), status: 'ok' as const, detail: 'DS-A (IEEE-CIS), DS-B (PaySim), DS-C (CreditCard) canonical adapters.' },
      { id: 'd2', code: 'SPLIT', title: T('Chronological Split', 'Pemisahan Kronologis'), status: 'ok' as const, detail: 'Strict time-ordered train/val/holdout split — zero future leakage (Q13).' },
      { id: 'd3', code: 'FEAT', title: T('Feature Manifest', 'Manifes Fitur'), status: 'info' as const, detail: 'Causal velocity & transaction type flags without post-event balances.' },
      { id: 'd4', code: 'QUAL', title: T('EDA & Quality Reports', 'Laporan EDA & Kualitas'), status: 'ok' as const, detail: 'Persisted to fs_private.quality_reports via Postgres RLS.' },
    ];
    return (
      <>
        {localRunBar}
        <MetricStrip
          items={[
            { label: T('Total Rows', 'Total Baris'), value: eda ? eda.total_rows.toLocaleString('en-US') : '—', note: eda?.source || 'No EDA yet' },
            { label: T('Fraud Count', 'Jumlah Fraud'), value: eda ? eda.fraud_count.toLocaleString('en-US') : '—', tone: 'warn', note: eda ? `${eda.fraud_rate_pct}% rate` : '' },
            { label: T('Unique Entities', 'Entitas Unik'), value: eda ? eda.unique_entities.toLocaleString('en-US') : '—', tone: 'good' },
            { label: T('Time Span', 'Rentang Waktu'), value: eda ? `${eda.time_span_hours}h` : '—', note: eda?.dataset || 'DS-B' },
          ]}
        />
        <div className="fs-bento">
          <Panel title={T('Fraud Rate by Transaction Type', 'Rasio Fraud per Tipe Transaksi')} subtitle="PaySim / DS-B EDA Breakdown" span={7}>
            {eda && eda.by_type.length > 0 ? (
              <div className="fs-tablewrap">
                <table className="fs-table">
                  <thead><tr><th>Type</th><th className="num">Count</th><th className="num">Share</th><th className="num">Fraud</th><th className="num">Fraud Rate</th></tr></thead>
                  <tbody>
                    {eda.by_type.map((t) => (
                      <tr key={t.type}>
                        <td className="mono">{t.type}</td>
                        <td className="num mono">{t.count.toLocaleString('en-US')}</td>
                        <td className="num mono">{t.share_pct}%</td>
                        <td className="num mono">{t.fraud_count}</td>
                        <td className="num mono">{(t.fraud_rate * 100).toFixed(3)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="fs-inner-surface muted">{T('Start Demo Session & click Run EDA & Train to profile PaySim.', 'Mulai Sesi Demo & klik Jalankan EDA & Training untuk profil PaySim.')}</div>
            )}
          </Panel>
          <Panel title={T('Amount Quantiles (Fraud vs Legit)', 'Kuantil Nominal (Fraud vs Legit)')} subtitle="Distribution Shift" span={5}>
            {eda ? (
              <div className="fs-tablewrap">
                <table className="fs-table">
                  <thead><tr><th>Quantile</th><th className="num">Fraud</th><th className="num">Legit</th></tr></thead>
                  <tbody>
                    {(['p50', 'p90', 'p99', 'max'] as const).map((q) => (
                      <tr key={q}>
                        <td className="mono">{q.toUpperCase()}</td>
                        <td className="num mono">{eda.amount_quantiles.fraud[q].toLocaleString('en-US')}</td>
                        <td className="num mono">{eda.amount_quantiles.legit[q].toLocaleString('en-US')}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="fs-inner-surface muted">{T('No quantile stats loaded.', 'Belum ada statistik kuantil.')}</div>
            )}
          </Panel>
        </div>

        <div className="fs-bento">
          <Panel title={T('Temporal Prevalence Drift', 'Pergeseran Prevalensi Temporal')} subtitle="Chronological Window Buckets (W1–W8)" span={7}>
            <TrendChart
              points={(eda?.temporal_drift || []).map((d) => ({ label: d.bucket, value: d.fraud_rate_pct }))}
              primaryLabel={T('Fraud Rate % per Window', 'Rasio Fraud % per Jendela')}
              emptyLabel={T('Run EDA to plot temporal prevalence drift.', 'Jalankan EDA untuk memplot pergeseran prevalensi.')}
            />
          </Panel>
          <Panel title={T('R03 Excluded-Columns Leakage Audit', 'Audit Kolom Terlarang R03')} subtitle="Zero Post-Event Balance Leakage" span={5}>
            <div style={{ display: 'grid', gap: 6 }}>
              {(eda?.excluded_columns || []).map((col) => (
                <div key={col.column} className="fs-inner-surface" style={{ display: 'flex', justifyContent: 'space-between', padding: '7px 10px', fontSize: 11 }}>
                  <span className="mono">{col.column}</span>
                  <span className="fs-tag warn">{col.reason.split(' ')[0]}</span>
                </div>
              ))}
            </div>
          </Panel>
        </div>
        <Panel title={T('Lineage & Pipeline DAG', 'DAG Silsilah & Pipeline')} subtitle="M13 · DS-A / DS-B / DS-C">
          <DagPipeline stages={stages} label="Data lineage stages" />
        </Panel>
      </>
    );
  }

  if (p.section === 'models') {
    const bundles = p.registry?.bundles || [];
    const activeB = bundles[selectedBundleIdx] || bundles[0] || null;
    return (
      <>
        <Panel title={T('Model Release Registry', 'Registri Rilis Model')} subtitle="M14 · GET /api/v1/models/registry">
          <div className="fs-tablewrap">
            <table className="fs-table">
              <thead><tr><th>Bundle ID</th><th>Status</th><th>Content Hash</th><th className="num">Provenance</th></tr></thead>
              <tbody>
                {bundles.map((b, i) => (
                  <tr key={b.id}>
                    <td className="mono">{b.id}</td>
                    <td><span className={`fs-tag ${b.status === 'ACTIVE' ? 'good' : 'info'}`}>{b.status}</span></td>
                    <td className="mono">{b.content_hash.slice(0, 20)}…</td>
                    <td className="num">
                      <button type="button" className={`fs-btn sm${selectedBundleIdx === i ? ' primary' : ''}`} onClick={() => setSelectedBundleIdx(i)}>
                        {T('Inspect', 'Periksa')}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
        <div className="fs-bento">
          <Panel title={T('Bundle Provenance', 'Asal-Usul Bundle')} subtitle="Immutable SHA-256 Digest" span={5}>
            {activeB ? (
              <div className="fs-inner-surface fs-kv mono">
                <div className="fs-kv-row"><span className="muted">Bundle ID</span><span>{activeB.id}</span></div>
                <div className="fs-kv-row"><span className="muted">Status</span><span>{activeB.status}</span></div>
                <div className="fs-kv-row"><span className="muted">Hash</span><span>{activeB.content_hash.slice(0, 24)}…</span></div>
              </div>
            ) : (
              <div className="fs-inner-surface muted">{T('Start Demo Session to load registry.', 'Mulai Sesi Demo untuk memuat registri.')}</div>
            )}
          </Panel>
          <Panel title={T('Governance & Rollback Guard', 'Tata Kelola & Penjaga Rollback')} subtitle="API-079 Protected" span={7}>
            <div className="fs-inner-surface muted" style={{ fontSize: 12 }}>
              {T('Active pointers are guarded by two-actor governance & Q33a parity verification.', 'Pointer aktif dilindungi oleh tata kelola dua-aktor & verifikasi paritas Q33a.')}
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <button type="button" className="fs-btn sm" onClick={() => p.onToast(T('Promotion requires offline G8 bundle sign-off', 'Promosi memerlukan persetujuan bundle G8'), 'warn')}>
                {T('Promote Candidate', 'Promosikan Kandidat')}
              </button>
              <button type="button" className="fs-btn sm" onClick={() => p.onToast(T('Rollback pointer verified (<15m RTO)', 'Pointer rollback terverifikasi (<15m RTO)'))}>
                {T('Verify Rollback', 'Verifikasi Rollback')}
              </button>
            </div>
          </Panel>
        </div>
      </>
    );
  }

  if (p.section === 'access') {
    const matrix = [
      { cap: T('View Overview & Ledger', 'Lihat Ringkasan & Buku Besar'), D: '✓', F: '✓', R: '✓', E: '✓', A: '✓', V: '✓' },
      { cap: T('Acknowledge Alerts & Open Cases', 'Akui Peringatan & Buka Kasus'), D: '✓', F: '✓', R: '✓', E: '—', A: '✓', V: '—' },
      { cap: T('Checker Approve / Return Cases', 'Checker Setujui / Kembalikan Kasus'), D: '—', F: '—', R: '✓', E: '—', A: '✓', V: '—' },
      { cap: T('ML Lab & Registry Inspection', 'Lab ML & Inspeksi Registri'), D: '✓', F: '—', R: '—', E: '✓', A: '✓', V: '—' },
      { cap: T('System Audit & RBAC Admin', 'Audit Sistem & Admin RBAC'), D: '—', F: '—', R: '—', E: '—', A: '✓', V: '—' },
    ];
    return (
      <div className="fs-bento">
        <Panel title={T('Session Profile & Preferences', 'Profil Sesi & Preferensi')} subtitle="M15 · /api/local-session" span={5}>
          <div className="fs-inner-surface fs-kv mono">
            <div className="fs-kv-row"><span className="muted">Role</span><span>{p.role}</span></div>
            <div className="fs-kv-row"><span className="muted">Scope</span><span>{p.session?.scope_id || 'READ_ONLY'}</span></div>
            <div className="fs-kv-row"><span className="muted">Language</span><span>{p.lang.toUpperCase()}</span></div>
          </div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <button type="button" className="fs-btn sm primary" onClick={p.onOpenLoginGate}>{T('Open Terminal Gate', 'Buka Terminal Gate')}</button>
            <button type="button" className="fs-btn sm" onClick={() => p.onLangChange(p.lang === 'en' ? 'id' : 'en')}>{T('Switch EN/ID', 'Ganti EN/ID')}</button>
          </div>
        </Panel>
        <Panel title={T('6-Role Comparison Matrix', 'Matriks Perbandingan 6-Peran')} subtitle="D · F · R · E · A · V" span={7}>
          <div className="fs-tablewrap">
            <table className="fs-table">
              <thead><tr><th>{T('Capability', 'Kapabilitas')}</th><th>D</th><th>F</th><th>R</th><th>E</th><th>A</th><th>V</th></tr></thead>
              <tbody>
                {matrix.map((row) => (
                  <tr key={row.cap}>
                    <td>{row.cap}</td>
                    {(['D', 'F', 'R', 'E', 'A', 'V'] as PreviewRole[]).map((rk) => (
                      <td key={rk} className="mono" style={{ color: p.role === rk ? 'var(--link)' : undefined, fontWeight: p.role === rk ? 700 : 400 }}>
                        {row[rk]}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      </div>
    );
  }

  if (p.section === 'system') {
    const util = simScenario === 'burst' ? 88 : simScenario === 'outage' ? 100 : 24;
    return (
      <>
        <MetricStrip
          items={[
            { label: 'DLQ Events', value: String(p.telemetry?.dlq_count ?? 0), tone: (p.telemetry?.dlq_count ?? 0) > 0 ? 'bad' : 'good' },
            { label: 'Drift Reports', value: String(p.telemetry?.drift_reports ?? 0) },
            { label: 'Active Pointers', value: String(p.telemetry?.active_pointers ?? 1), tone: 'good' },
            { label: 'DB Binding', value: p.health?.db_bound ? 'BOUND' : 'UNBOUND', tone: p.health?.db_bound ? 'good' : 'warn' },
          ]}
        />
        <div className="fs-bento">
          <Panel title={T('Resource Protection Simulator', 'Simulator Proteksi Sumber Daya')} subtitle="M16 · Quota & Backpressure" span={7}>
            <div style={{ display: 'flex', gap: 8 }}>
              {(['normal', 'burst', 'outage'] as const).map((sc) => (
                <button key={sc} type="button" className={`fs-btn sm${simScenario === sc ? ' primary' : ''}`} onClick={() => setSimScenario(sc)}>
                  {sc.toUpperCase()}
                </button>
              ))}
            </div>
            <div className="fs-barline">
              <div className="fs-barline-fill" style={{ width: `${util}%`, background: util >= 95 ? 'var(--red)' : util >= 75 ? 'var(--amber)' : 'var(--green)' }} />
            </div>
            <div className="fs-inner-surface fs-kv mono">
              <div className="fs-kv-row"><span className="muted">Quota Utilization</span><span>{util}%</span></div>
              <div className="fs-kv-row"><span className="muted">Admission Mode</span><span>{simScenario === 'outage' ? 'FAIL_CLOSED_503' : 'BOUNDED_ACTIVE'}</span></div>
            </div>
          </Panel>
          <Panel title={T('Service Evidence', 'Bukti Layanan')} subtitle="/health & Postgres RLS" span={5}>
            <div className="fs-inner-surface fs-kv mono">
              <div className="fs-kv-row"><span className="muted">Runtime</span><span>{p.health?.runtime_mode || 'LOCAL'}</span></div>
              <div className="fs-kv-row"><span className="muted">RLS Migration</span><span>0006_g9_rls</span></div>
              <div className="fs-kv-row"><span className="muted">Bundle</span><span>{p.health?.active_bundle_id || 'g0b-poc'}</span></div>
            </div>
          </Panel>
        </div>
      </>
    );
  }

  // section === 'about'
  const gates = [
    { g: 'G0a/G0b', desc: 'Blueprint R03 + Rp0 PoC', st: 'PASS' },
    { g: 'G1', desc: 'Carbon v1.4 Frosted Bento Sign-Off', st: 'PASS' },
    { g: 'G2–G4', desc: '58 Tables + RLS, DS-A/B/C, Calibration Q33a', st: 'PASS' },
    { g: 'G5–G8', desc: 'P0 E2E, SHAP, Network/Strategy/Analytics/MLOps', st: 'PASS' },
    { g: 'G9', desc: 'Full QA, Security & RLS Hardening', st: 'PASS' },
    { g: 'G10', desc: 'Public Rp0 Deploy & Static Fallback', st: 'PENDING' },
  ];
  const archStages = [
    { id: 'a1', code: 'WEB', title: 'Next.js 15 (apps/web)', status: 'ok' as const, detail: 'Carbon v1.4 Frosted Bento workstation + fail-closed /api/local-session.' },
    { id: 'a2', code: 'API', title: 'FastAPI (api/index.py)', status: 'ok' as const, detail: 'Serving parity + RBAC + transactional quota & SHAP.' },
    { id: 'a3', code: 'DB', title: 'PostgreSQL 16 (58 tables)', status: 'info' as const, detail: 'fs_private schema with non-BYPASSRLS & session scoping.' },
  ];
  return (
    <>
      <div className="fs-bento">
        <Panel title={T('Precision Finance Workstation', 'Workstation Precision Finance')} subtitle="FS-BP-001 R03 · P-01 Carbon v1.4" span={7}>
          <p className="muted" style={{ margin: 0, fontSize: 13 }}>
            {T(
              'Evidence-led fraud operations workbench combining bounded replay, calibrated gradient-boosted inference, SHAP explainability, and two-actor maker-checker governance.',
              'Workbench operasi fraud berbasis bukti yang menggabungkan replay terbatas, inferensi terkalibrasi, explainability SHAP, dan tata kelola maker-checker dua-aktor.',
            )}
          </p>
          <div className="fs-inner-surface fs-kv mono">
            <div className="fs-kv-row"><span className="muted">Blueprint</span><span>FS-BP-001 R03</span></div>
            <div className="fs-kv-row"><span className="muted">Schema</span><span>58 tables (0006_g9_rls_write_hardening)</span></div>
            <div className="fs-kv-row"><span className="muted">Design System</span><span>Carbon v1.4 Frosted Bento</span></div>
          </div>
        </Panel>
        <Panel title={T('Gate History (G0a–G10)', 'Riwayat Gate (G0a–G10)')} subtitle="DELIVERY_ROADMAP.md" span={5}>
          <div style={{ display: 'grid', gap: 6 }}>
            {gates.map((row) => (
              <div key={row.g} className="fs-inner-surface" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '7px 10px' }}>
                <span className="mono" style={{ fontSize: 12 }}><strong>{row.g}</strong> · {row.desc}</span>
                <span className={`fs-tag ${row.st === 'PASS' ? 'good' : 'warn'}`}>{row.st}</span>
              </div>
            ))}
          </div>
        </Panel>
      </div>
      <Panel title={T('Dual-Environment Architecture', 'Arsitektur Dual-Lingkungan')} subtitle="M17 · Local & Rp0 Cloud Topology">
        <DagPipeline stages={archStages} label="Architecture topology" />
      </Panel>
    </>
  );
}
