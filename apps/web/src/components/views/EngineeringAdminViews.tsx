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
import { UmlDiagrams } from '../ui/UmlDiagrams';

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
  onSectionChange: (s: WorkbenchSection) => void;
  onOpenLoginGate: () => void;
  onToast: (msg: string, tone?: 'info' | 'warn' | 'bad') => void;
}

export function EngineeringAdminViews(p: EngineeringAdminProps) {
  const { T } = p;
  const [selectedExpIdx, setSelectedExpIdx] = useState<number | null>(null);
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
    const defaultExpIdx = Math.max(
      0,
      rows.findIndex((r) => String(r.status) === 'PASSED_G4' || String(r.candidate_name || '').includes('XGBoost')),
    );
    const effExpIdx = selectedExpIdx !== null && selectedExpIdx < rows.length ? selectedExpIdx : defaultExpIdx;
    const activeExp = rows[effExpIdx] || rows[0] || null;
    const activeExpName = String(activeExp?.candidate_name || activeExp?.id || '—');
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
    const effThrIdx = Math.min(selectedThrIdx, Math.max(0, thrMatrix.length - 1));
    const activeThr = thrMatrix[effThrIdx] || thrMatrix[0] || null;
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
          subtitle={T('Chronological holdout evaluation across candidate models', 'Evaluasi holdout kronologis lintas kandidat model')}
          actions={<button type="button" className="fs-btn sm" onClick={p.onRefresh}>{T('Refresh', 'Segarkan')}</button>}
        >
          {!p.session ? (
            <div className="fs-banner warn">{T('Start a session to load model benchmark records.', 'Mulai sesi untuk memuat rekaman benchmark model.')}</div>
          ) : rows.length === 0 ? (
            <div className="fs-inner-surface muted">{T('No model benchmark runs yet. Click Run EDA & Train above.', 'Belum ada hasil benchmark. Klik Jalankan EDA & Training di atas.')}</div>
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
                      <tr key={String(r.id || i)} className={effExpIdx === i ? 'is-selected' : undefined}>
                        <td className="mono">{String(r.candidate_name || r.id)}</td>
                        <td className="mono">{String(m.source || '—')}</td>
                        <td className="mono">{String(m.dataset || 'DS-B')}</td>
                        <td className="num mono">{m.pr_auc != null ? Number(m.pr_auc).toFixed(4) : '—'}</td>
                        <td className="num mono">{m.roc_auc != null ? Number(m.roc_auc).toFixed(4) : '—'}</td>
                        <td className="num mono">{m.brier_score != null ? Number(m.brier_score).toFixed(4) : '—'}</td>
                        <td className="num mono">{m.ece != null ? Number(m.ece).toFixed(4) : '—'}</td>
                        <td className="num mono">{m.recall_at_2pct != null ? `${(Number(m.recall_at_2pct) * 100).toFixed(1)}%` : '—'}</td>
                        <td className="num">
                          <button type="button" className={`fs-btn sm${effExpIdx === i ? ' primary' : ''}`} onClick={() => setSelectedExpIdx(i)}>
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
          <Panel
            title={T('Threshold & Confusion Matrix Explorer', 'Eksplorasi Ambang & Matriks Kebingungan')}
            subtitle={`${T('Model', 'Model')}: ${activeExpName} · ${T('Active Threshold', 'Ambang Aktif')}: T=${activeThr ? activeThr.threshold : '—'}`}
            span={7}
          >
            {thrMatrix.length > 0 && activeThr ? (
              <div style={{ display: 'grid', gap: 10 }}>
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                  {thrMatrix.map((t, idx) => (
                    <button
                      key={t.threshold}
                      type="button"
                      className={`fs-btn sm${effThrIdx === idx ? ' primary' : ''}`}
                      onClick={() => setSelectedThrIdx(idx)}
                      aria-pressed={effThrIdx === idx}
                    >
                      T={t.threshold}
                    </button>
                  ))}
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, minmax(0, 1fr))', gap: 8 }}>
                  <div className="fs-inner-surface" style={{ padding: '8px 10px' }}>
                    <div className="eyebrow">TP</div>
                    <strong className="mono" style={{ color: 'var(--green)' }}>{activeThr.tp}</strong>
                  </div>
                  <div className="fs-inner-surface" style={{ padding: '8px 10px' }}>
                    <div className="eyebrow">FP</div>
                    <strong className="mono" style={{ color: 'var(--amber)' }}>{activeThr.fp}</strong>
                  </div>
                  <div className="fs-inner-surface" style={{ padding: '8px 10px' }}>
                    <div className="eyebrow">FN</div>
                    <strong className="mono" style={{ color: 'var(--red)' }}>{activeThr.fn}</strong>
                  </div>
                  <div className="fs-inner-surface" style={{ padding: '8px 10px' }}>
                    <div className="eyebrow">TN</div>
                    <strong className="mono">{activeThr.tn}</strong>
                  </div>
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

          <Panel title={T('Feature Importance & Validation', 'Kepentingan Fitur & Validasi')} subtitle={T('Temporal Backtest & Leakage Checks', 'Backtest Temporal & Cek Kebocoran')} span={5}>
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
      { id: 'd1', code: 'INGEST', title: T('Dataset Adapters', 'Adapter Dataset'), status: 'ok' as const, detail: T('Standardized PaySim, IEEE-CIS, and CreditCard ingestion.', 'Ingesti standar dataset PaySim, IEEE-CIS, dan CreditCard.') },
      { id: 'd2', code: 'SPLIT', title: T('Chronological Split', 'Pemisahan Kronologis'), status: 'ok' as const, detail: T('Strict time-ordered train/validation/holdout split without future leakage.', 'Pemisahan kronologis ketat tanpa kebocoran data masa depan.') },
      { id: 'd3', code: 'FEAT', title: T('Feature Engineering', 'Rekayasa Fitur'), status: 'info' as const, detail: T('Causal 24h velocity & transaction-type flags excluding post-event balances.', 'Kecepatan 24 jam kausal & tipe transaksi tanpa kolom saldo pasca-transaksi.') },
      { id: 'd4', code: 'QUAL', title: T('EDA & Quality Profile', 'Profil EDA & Kualitas'), status: 'ok' as const, detail: T('Automated distribution, quantile, and prevalence drift checks.', 'Pemeriksaan distribusi, kuantil, dan pergeseran prevalensi otomatis.') },
    ];
    return (
      <>
        {localRunBar}
        <MetricStrip
          items={[
            { label: T('Total Rows', 'Total Baris'), value: eda ? eda.total_rows.toLocaleString('en-US') : '—', note: eda?.source || 'No EDA yet' },
            { label: T('Fraud Count', 'Jumlah Fraud'), value: eda ? eda.fraud_count.toLocaleString('en-US') : '—', tone: 'warn', note: eda ? `${eda.fraud_rate_pct}% rate (1 : ${eda.imbalance_ratio ?? '—'})` : '' },
            { label: T('Unique Entities', 'Entitas Unik'), value: eda ? eda.unique_entities.toLocaleString('en-US') : '—', tone: 'good', note: eda ? `${eda.zero_amount_count ?? 0} zero-amt` : '' },
            { label: T('Time Span', 'Rentang Waktu'), value: eda ? `${eda.time_span_hours}h` : '—', note: eda?.dataset || 'DS-B' },
          ]}
        />
        {eda ? (
          <div className="fs-panel" style={{ padding: '12px 16px', display: 'grid', gap: 6 }}>
            <span className="eyebrow">{T('Key Exploratory Findings', 'Temuan Kunci Eksplorasi Data (EDA)')}</span>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 10, fontSize: 12 }}>
              <div className="fs-inner-surface">
                <strong>{T('Class Imbalance:', 'Ketidakseimbangan Kelas:')}</strong>{' '}
                <span className="muted">
                  1 : {eda.imbalance_ratio ?? '—'} ({eda.fraud_rate_pct}% fraud) — {T('requires PR-AUC & class-weighted training.', 'membutuhkan PR-AUC & bobot kelas.')}
                </span>
              </div>
              <div className="fs-inner-surface">
                <strong>{T('Channel Concentration:', 'Konsentrasi Kanal:')}</strong>{' '}
                <span className="muted">
                  {eda.high_risk_types_share_pct ?? 100}% {T('of fraud occurs in TRANSFER & CASH_OUT.', 'fraud terjadi pada TRANSFER & CASH_OUT.')}
                </span>
              </div>
              <div className="fs-inner-surface">
                <strong>{T('Nominal Multiplier:', 'Pengali Nominal:')}</strong>{' '}
                <span className="muted">
                  {T('Fraud median (P50) is', 'Median fraud (P50)')} <strong>{eda.fraud_amount_ratio_p50 ?? '—'}×</strong> {T('higher than legit median.', 'lebih tinggi dari transaksi normal.')}
                </span>
              </div>
            </div>
          </div>
        ) : null}
        <div className="fs-bento">
          <Panel title={T('Fraud Rate by Transaction Type', 'Rasio Fraud per Tipe Transaksi')} subtitle={T('Segment volume share & fraud rate', 'Porsi volume segmen & rasio fraud')} span={7}>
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
                        <td className="num mono" style={{ color: t.fraud_count > 0 ? 'var(--amber)' : undefined }}>{(t.fraud_rate * 100).toFixed(3)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="fs-inner-surface muted">{T('Start a session & click Run EDA & Train to profile dataset.', 'Mulai sesi & klik Jalankan EDA & Training untuk profil dataset.')}</div>
            )}
          </Panel>
          <Panel title={T('Amount Quantiles (Fraud vs Legit)', 'Kuantil Nominal (Fraud vs Legit)')} subtitle={T('Nominal distribution spread', 'Sebaran nominal transaksi')} span={5}>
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
          <Panel title={T('Amount Tier Distribution (Legit vs Fraud)', 'Distribusi Tingkat Nominal (Normal vs Fraud)')} subtitle={T('Where fraud transactions cluster by nominal tier', 'Klasterisasi transaksi fraud berdasarkan rentang nominal')} span={5}>
            {eda?.amount_buckets && eda.amount_buckets.length > 0 ? (
              <div style={{ display: 'grid', gap: 10 }}>
                {eda.amount_buckets.map((b) => (
                  <div key={b.tier} style={{ display: 'grid', gap: 4 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11 }} className="mono">
                      <span>{b.tier}</span>
                      <span className="muted">Legit {b.legit_pct}% · <strong style={{ color: 'var(--amber)' }}>Fraud {b.fraud_pct}%</strong></span>
                    </div>
                    <div className="fs-barline" style={{ height: 6 }}>
                      <div className="fs-barline-fill" style={{ width: `${Math.max(b.legit_pct, 2)}%`, background: 'var(--link)' }} />
                    </div>
                    <div className="fs-barline" style={{ height: 6 }}>
                      <div className="fs-barline-fill" style={{ width: `${Math.max(b.fraud_pct, b.fraud_count > 0 ? 4 : 0)}%`, background: 'var(--amber)' }} />
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="fs-inner-surface muted">{T('Run EDA to inspect nominal tiers.', 'Jalankan EDA untuk melihat rentang nominal.')}</div>
            )}
          </Panel>
          <Panel title={T('Time-of-Day Fraud Pattern', 'Pola Fraud Berdasarkan Jam')} subtitle={T('Fraud rate % across 4-hour daily windows', 'Rasio fraud % pada jendela waktu 4 jam')} span={7}>
            <TrendChart
              points={(eda?.hourly_pattern || []).map((h) => ({ label: h.window, value: h.fraud_rate_pct }))}
              primaryLabel={T('Fraud Rate % by Hour Window', 'Rasio Fraud % per Jendela Jam')}
              emptyLabel={T('Run EDA to plot hourly fraud pattern.', 'Jalankan EDA untuk memplot pola jam.')}
            />
          </Panel>
        </div>

        <div className="fs-bento">
          <Panel title={T('Temporal Prevalence Drift', 'Pergeseran Prevalensi Temporal')} subtitle={T('Chronological Window Buckets (W1–W8)', 'Jendela Kronologis (W1–W8)')} span={7}>
            <TrendChart
              points={(eda?.temporal_drift || []).map((d) => ({ label: d.bucket, value: d.fraud_rate_pct }))}
              primaryLabel={T('Fraud Rate % per Window', 'Rasio Fraud % per Jendela')}
              emptyLabel={T('Run EDA to plot temporal prevalence drift.', 'Jalankan EDA untuk memplot pergeseran prevalensi.')}
            />
          </Panel>
          <Panel title={T('Chronological Split & Leakage Audit', 'Pembagian Kronologis & Audit Kebocoran')} subtitle={T('Train/Val/Holdout health & stripped fields', 'Kesehatan split & kolom yang dikecualikan')} span={5}>
            {eda?.split_summary && eda.split_summary.length > 0 ? (
              <div className="fs-tablewrap">
                <table className="fs-table">
                  <thead><tr><th>Split</th><th className="num">Rows</th><th className="num">Fraud</th></tr></thead>
                  <tbody>
                    {eda.split_summary.map((sp) => (
                      <tr key={sp.split}>
                        <td className="mono">{sp.split}</td>
                        <td className="num mono">{sp.rows.toLocaleString('en-US')}</td>
                        <td className="num mono">{sp.fraud_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : null}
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
        <Panel title={T('Lineage & Pipeline Flow', 'Alur Silsilah & Pipeline Data')} subtitle={T('End-to-end data preparation stages', 'Tahapan persiapan data end-to-end')}>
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
        <Panel title={T('Model Release Registry', 'Registri Rilis Model')} subtitle={T('Verified scoring model bundles & active pointers', 'Bundle model skor terverifikasi & pointer aktif')}>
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
              <div className="fs-inner-surface muted">{T('Start a session to load model registry.', 'Mulai sesi untuk memuat registri model.')}</div>
            )}
          </Panel>
          <Panel title={T('Governance & Rollback Guard', 'Tata Kelola & Penjaga Rollback')} subtitle={T('Dual-control promotion & parity verification', 'Promosi kontrol ganda & verifikasi paritas')} span={7}>
            <div className="fs-inner-surface muted" style={{ fontSize: 12 }}>
              {T('Active model pointers require dual-control approval (POST /api/v1/local/models/{id}/approve) and serving parity verification before promotion.', 'Pointer model aktif memerlukan persetujuan dua-aktor dan verifikasi paritas sebelum promosi.')}
            </div>
            <div className="fs-inner-surface fs-kv mono" style={{ fontSize: 12 }}>
              <div className="fs-kv-row"><span className="muted">{T('Active Bundle', 'Bundle Aktif')}</span><span>{p.health?.active_bundle_id || 'paysim-xgb-v1'}</span></div>
              <div className="fs-kv-row"><span className="muted">{T('Registered Bundles', 'Bundle Terdaftar')}</span><span>{p.registry?.bundles.length ?? 0}</span></div>
              <div className="fs-kv-row"><span className="muted">{T('Active Pointers', 'Pointer Aktif')}</span><span>{p.registry?.active_pointers.length ?? 0}</span></div>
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
        <Panel title={T('Session Profile & Preferences', 'Profil Sesi & Preferensi')} subtitle={T('Current analyst role & workspace scope', 'Peran analis & cakupan workspace aktif')} span={5}>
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
          <Panel title={T('Resource Protection Simulator', 'Simulator Proteksi Sumber Daya')} subtitle={T('Quota & Backpressure Guardrails', 'Batas Kuota & Pengaman Beban')} span={7}>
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
          <Panel title={T('Service Health Summary', 'Ringkasan Kesehatan Layanan')} subtitle={T('Runtime & Active Model Status', 'Status Runtime & Model Aktif')} span={5}>
            <div className="fs-inner-surface fs-kv mono">
              <div className="fs-kv-row"><span className="muted">Environment</span><span>{p.health?.runtime_mode || 'LOCAL'}</span></div>
              <div className="fs-kv-row"><span className="muted">Data Store</span><span>{p.health?.db_bound ? 'CONNECTED' : 'DISCONNECTED'}</span></div>
              <div className="fs-kv-row"><span className="muted">Active Model</span><span>{p.health?.active_bundle_id || 'paysim-xgb-v1'}</span></div>
            </div>
          </Panel>
        </div>
      </>
    );
  }

  // section === 'about'
  const datasets = [
    {
      name: 'PaySim (ealaxi/paysim1)',
      domain: T('Mobile Money Simulation', 'Simulasi Mobile Money'),
      license: 'CC-BY-SA-4.0',
      detail: T('6.36M source transactions (~0.129% fraud). Post-event balance & flagged columns excluded to prevent data leakage.', '6,36 juta transaksi (~0,129% fraud). Kolom saldo pasca-transaksi & flag dikecualikan untuk mencegah kebocoran data.'),
    },
    {
      name: 'IEEE-CIS Fraud Detection (Kaggle)',
      domain: T('E-Commerce Card Benchmark', 'Benchmark Kartu E-Commerce'),
      license: 'Competition Rules',
      detail: T('Chronological labeled card transaction benchmark with temporal holdout.', 'Benchmark transaksi kartu berlabel kronologis dengan pemisahan holdout temporal.'),
    },
    {
      name: 'CreditCard Fraud (ULB / Kaggle)',
      domain: T('European Cardholders', 'Pemegang Kartu Eropa'),
      license: 'DbCL v1.0',
      detail: T('Anonymized PCA transaction benchmark for rare-event calibration.', 'Benchmark transaksi teranonimasi untuk kalibrasi kejadian langka.'),
    },
    {
      name: 'Sample Simulation (Local Scenarios)',
      domain: T('End-to-End Risk Testing', 'Pengujian Risiko End-to-End'),
      license: 'Internal Fixture',
      detail: T('Deterministic normal, velocity burst, boundary, and fraud-ring scenarios scored live by the active model.', 'Skenario normal, lonjakan kecepatan, batas, dan cincin fraud yang dinilai langsung oleh model aktif.'),
    },
  ];
  const tourSteps: Array<{ label: string; sec: WorkbenchSection }> = [
    { label: T('1. Overview', '1. Ringkasan'), sec: 'overview' },
    { label: T('2. Transactions', '2. Transaksi'), sec: 'transactions' },
    { label: T('3. Alerts', '3. Peringatan'), sec: 'alerts' },
    { label: T('4. Cases', '4. Kasus'), sec: 'cases' },
    { label: T('5. Network', '5. Jaringan'), sec: 'network' },
    { label: T('6. Explainability', '6. Penjelasan AI'), sec: 'explainability' },
    { label: T('7. ML Lab', '7. Lab ML'), sec: 'ml-lab' },
  ];
  const archStages = [
    { id: 'a1', code: 'SCORE', title: T('Real-Time Risk Scoring', 'Penilaian Risiko Real-Time'), status: 'ok' as const, detail: T('XGBoost risk scoring (paysim-xgb-v1) with calibrated probability and expected-cost action selection.', 'Penilaian risiko XGBoost (paysim-xgb-v1) dengan probabilitas terkalibrasi dan pemilihan aksi berbasis biaya.') },
    { id: 'a2', code: 'EXPLAIN', title: T('SHAP & Network Graph', 'SHAP & Graf Jaringan'), status: 'info' as const, detail: T('Additive feature attributions per decision plus entity-link relationship mapping.', 'Atribusi fitur aditif per keputusan serta pemetaan relasi entitas.') },
    { id: 'a3', code: 'GOVERN', title: T('Dual-Control Governance', 'Tata Kelola Kontrol Ganda'), status: 'ok' as const, detail: T('Maker-checker case & policy approval with strict role-based isolation.', 'Persetujuan kasus & kebijakan maker-checker dengan isolasi berbasis peran.') },
  ];
  return (
    <>
      <div className="fs-bento">
        <Panel title={T('About FraudShield', 'Tentang FraudShield')} subtitle={T('Financial Risk Intelligence & Decision Workbench', 'Workbench Inteligensi & Keputusan Risiko Finansial')} span={7}>
          <p className="muted" style={{ margin: 0, fontSize: 13 }}>
            {T(
              'FraudShield is an evidence-led financial risk operations workbench combining real-time machine learning inference, bounded transaction streaming, additive SHAP explainability, entity relationship analysis, strategy cost-frontier simulation, and dual-control case governance.',
              'FraudShield adalah workbench operasi risiko finansial berbasis bukti yang menggabungkan inferensi machine learning real-time, aliran transaksi terkontrol, penjelasan SHAP aditif, analisis graf relasi entitas, simulasi kurva biaya strategi, serta tata kelola kasus kontrol ganda.',
            )}
          </p>
          <div className="fs-inner-surface fs-kv mono">
            <div className="fs-kv-row"><span className="muted">{T('Active Scoring Model', 'Model Skor Aktif')}</span><span>{p.health?.active_bundle_id || 'paysim-xgb-v1'}</span></div>
            <div className="fs-kv-row"><span className="muted">{T('Risk Bands', 'Tingkat Risiko')}</span><span>LOW (&lt;30) · MEDIUM (30–59) · HIGH (60–89) · CRITICAL (90+)</span></div>
            <div className="fs-kv-row"><span className="muted">{T('Action Policy', 'Kebijakan Aksi')}</span><span>APPROVE · VERIFY · REVIEW · DECLINE</span></div>
            <div className="fs-kv-row"><span className="muted">{T('Languages', 'Bahasa')}</span><span>English (EN) · Bahasa Indonesia (ID)</span></div>
          </div>
          <div style={{ display: 'grid', gap: 6 }}>
            <span className="eyebrow">{T('7-Step Guided Walkthrough', 'Tur Panduan 7-Langkah')}</span>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              {tourSteps.map((st) => (
                <button key={st.sec} type="button" className="fs-btn sm" onClick={() => p.onSectionChange(st.sec)}>
                  {st.label}
                </button>
              ))}
            </div>
          </div>
        </Panel>

        <Panel title={T('Operational Boundaries & Privacy', 'Batasan Operasional & Privasi')} subtitle={T('Scope, Compliance & Simulation Notice', 'Cakupan, Kepatuhan & Pemberitahuan Simulasi')} span={5}>
          <div className="fs-inner-surface" style={{ fontSize: 12, display: 'grid', gap: 8 }}>
            <div>
              <strong>{T('Simulation Environment:', 'Lingkungan Simulasi:')}</strong>{' '}
              <span className="muted">
                {T(
                  'All transactions, alerts, and approve/review/decline actions run on public benchmark and synthetic datasets.',
                  'Seluruh transaksi, peringatan, dan tindakan approve/review/decline berjalan pada dataset benchmark publik dan data sintetis.',
                )}
              </span>
            </div>
            <div>
              <strong>{T('No Live Banking / PII:', 'Tanpa Perbankan Nyata / PII:')}</strong>{' '}
              <span className="muted">
                {T(
                  'No connection to production core banking systems, real customer accounts, or real monetary transfers.',
                  'Tidak terhubung ke sistem inti perbankan produksi, akun nasabah nyata, ataupun transfer dana nyata.',
                )}
              </span>
            </div>
            <div>
              <strong>{T('Leakage Prevention:', 'Pencegahan Kebocoran Data:')}</strong>{' '}
              <span className="muted">
                {T(
                  'Models are trained strictly chronologically with post-event balance and oracle flag fields excluded.',
                  'Model dilatih secara kronologis ketat dengan mengecualikan kolom saldo pasca-transaksi dan flag oracle.',
                )}
              </span>
            </div>
          </div>
        </Panel>
      </div>

      <Panel title={T('Dataset Sources & Attribution', 'Sumber Dataset & Atribusi')} subtitle={T('Benchmarks & Simulation Datasets Used in FraudShield', 'Dataset Benchmark & Simulasi yang Digunakan di FraudShield')}>
        <div className="fs-tablewrap">
          <table className="fs-table">
            <thead>
              <tr>
                <th>{T('Dataset', 'Dataset')}</th>
                <th>{T('Domain', 'Domain')}</th>
                <th>{T('License / Terms', 'Lisensi / Ketentuan')}</th>
                <th>{T('Notes & Usage', 'Catatan & Penggunaan')}</th>
              </tr>
            </thead>
            <tbody>
              {datasets.map((d) => (
                <tr key={d.name}>
                  <td className="mono">{d.name}</td>
                  <td>{d.domain}</td>
                  <td><span className="fs-tag info">{d.license}</span></td>
                  <td className="muted" style={{ fontSize: 12 }}>{d.detail}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      <Panel title={T('Business Process & UML Diagrams', 'Alur Bisnis Program & Diagram UML')} subtitle={T('End-to-end Sequence, Activity & State Machine diagrams', 'Diagram Sequence, Activity & State Machine lengkap')}>
        <UmlDiagrams T={T} />
      </Panel>

      <Panel title={T('System Capabilities & Decision Flow', 'Kapabilitas Sistem & Alur Keputusan')} subtitle={T('How transactions move from scoring to governance', 'Bagaimana transaksi diproses dari penilaian hingga tata kelola')}>
        <DagPipeline stages={archStages} label="System capabilities" />
      </Panel>
    </>
  );
}
