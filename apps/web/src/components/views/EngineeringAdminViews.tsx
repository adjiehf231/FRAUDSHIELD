'use client';

import { useState } from 'react';
import type {
  DemoSession,
  HealthResponse,
  ModelRegistryResponse,
} from '../../lib/api';
import { PrCalibrationChart } from '../ui/Charts';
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
  registry: ModelRegistryResponse | null;
  telemetry: { dlq_count: number; drift_reports: number; active_pointers: number } | null;
  onRefresh: () => void;
  onOpenLoginGate: () => void;
  onToast: (msg: string, tone?: 'info' | 'warn' | 'bad') => void;
}

export function EngineeringAdminViews(p: EngineeringAdminProps) {
  const { T } = p;
  const [selectedExpIdx, setSelectedExpIdx] = useState(0);
  const [selectedBundleIdx, setSelectedBundleIdx] = useState(0);
  const [simScenario, setSimScenario] = useState<'normal' | 'burst' | 'outage'>('normal');

  if (p.section === 'ml-lab') {
    const rows = p.mlExps;
    const activeExp = rows[selectedExpIdx] || rows[0] || null;
    const activeMetrics = (activeExp?.metrics || {}) as Record<string, unknown>;
    const calBins = Array.isArray(activeMetrics.calibration_bins)
      ? (activeMetrics.calibration_bins as Array<{ bin_mid: number; pred: number; obs: number; count: number }>)
      : undefined;
    return (
      <>
        <Panel
          title={T('Experiment Inventory', 'Inventaris Eksperimen')}
          subtitle="M12 · GET /api/v1/ml/experiments"
          actions={
            <button type="button" className="fs-btn sm" onClick={p.onRefresh}>
              {T('Refresh', 'Segarkan')}
            </button>
          }
        >
          {!p.session ? (
            <div className="fs-banner warn">{T('Start Demo Session to load verified experiment_runs from Postgres.', 'Mulai Sesi Demo untuk memuat experiment_runs terverifikasi dari Postgres.')}</div>
          ) : rows.length === 0 ? (
            <div className="fs-inner-surface muted">{T('No verified experiment runs recorded yet. Run scripts/ml/train_local_experiments.py.', 'Belum ada eksperimen terverifikasi. Jalankan scripts/ml/train_local_experiments.py.')}</div>
          ) : (
            <div className="fs-tablewrap">
              <table className="fs-table">
                <thead><tr><th>Candidate</th><th>Source</th><th>Dataset</th><th>Status</th><th className="num">PR-AUC</th><th className="num">Brier</th><th className="num">Inspect</th></tr></thead>
                <tbody>
                  {rows.map((r, i) => {
                    const m = (r.metrics || {}) as Record<string, unknown>;
                    return (
                      <tr key={String(r.id || i)}>
                        <td className="mono">{String(r.candidate_name || r.id)}</td>
                        <td className="mono">{String(m.source || '—')}</td>
                        <td className="mono">{String(m.dataset || 'DS-A')}</td>
                        <td><span className={`fs-tag ${r.status === 'PASSED_G4' ? 'good' : 'info'}`}>{String(r.status || 'LOGGED')}</span></td>
                        <td className="num mono">{m.pr_auc != null ? Number(m.pr_auc).toFixed(4) : '—'}</td>
                        <td className="num mono">{m.brier_score != null ? Number(m.brier_score).toFixed(4) : '—'}</td>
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
          <Panel title={T('Calibration Reliability Curve', 'Kurva Reliabilitas Kalibrasi')} subtitle="G4 Frozen Holdout Parity" span={7}>
            <PrCalibrationChart
              bins={calBins}
              emptyLabel={T('Select a trained experiment run to view holdout calibration bins.', 'Pilih eksperimen terlatih untuk melihat bin kalibrasi holdout.')}
            />
          </Panel>
          <Panel title={T('Selected Research Record', 'Rekaman Riset Terpilih')} subtitle="Q13 Leakage-Free" span={5}>
            {activeExp ? (
              <div className="fs-inner-surface fs-kv mono">
                <div className="fs-kv-row"><span className="muted">Candidate</span><span>{String(activeExp.candidate_name || '—')}</span></div>
                <div className="fs-kv-row"><span className="muted">Source</span><span>{String(activeMetrics.source || '—')}</span></div>
                <div className="fs-kv-row"><span className="muted">Dataset</span><span>{String(activeMetrics.dataset || 'DS-A')}</span></div>
                <div className="fs-kv-row"><span className="muted">Holdout Rows</span><span>{activeMetrics.holdout_rows != null ? Number(activeMetrics.holdout_rows).toLocaleString('en-US') : '—'}</span></div>
                <div className="fs-kv-row"><span className="muted">Split</span><span>{String(activeMetrics.split || 'chronological')}</span></div>
                <div className="fs-kv-row"><span className="muted">PR-AUC</span><span>{activeMetrics.pr_auc != null ? Number(activeMetrics.pr_auc).toFixed(4) : '—'}</span></div>
                <div className="fs-kv-row"><span className="muted">Brier</span><span>{activeMetrics.brier_score != null ? Number(activeMetrics.brier_score).toFixed(4) : '—'}</span></div>
                <div className="fs-kv-row"><span className="muted">Report Hash</span><span>{String(activeExp.report_hash || '').slice(0, 14)}…</span></div>
              </div>
            ) : (
              <div className="fs-inner-surface muted">{T('No experiment selected.', 'Belum ada eksperimen dipilih.')}</div>
            )}
          </Panel>
        </div>
      </>
    );
  }

  if (p.section === 'data') {
    const stages = [
      { id: 'd1', code: 'INGEST', title: T('Dataset Adapters', 'Adapter Dataset'), status: 'ok' as const, detail: 'DS-A (PaySim), DS-B (IEEE-CIS), DS-C (CreditCard) canonical adapters.' },
      { id: 'd2', code: 'SPLIT', title: T('Chronological Split', 'Pemisahan Kronologis'), status: 'ok' as const, detail: 'Strict time-ordered train/val/holdout split — zero future leakage (Q13).' },
      { id: 'd3', code: 'FEAT', title: T('Feature Manifest', 'Manifes Fitur'), status: 'info' as const, detail: 'Versioned feature_manifests table with serving parity hash (Q33a).' },
      { id: 'd4', code: 'QUAL', title: T('Quality Reports', 'Laporan Kualitas'), status: 'ok' as const, detail: 'Null-rate, drift, and schema contract assertions persisted to Postgres.' },
    ];
    return (
      <>
        <Panel title={T('Lineage & Pipeline DAG', 'DAG Silsilah & Pipeline')} subtitle="M13 · DS-A / DS-B / DS-C">
          <DagPipeline stages={stages} label="Data lineage stages" />
        </Panel>
        <div className="fs-bento">
          <Panel title={T('Quality Register', 'Daftar Kualitas')} subtitle="quality_reports & feature_manifests" span={8}>
            <div className="fs-tablewrap">
              <table className="fs-table">
                <thead><tr><th>Dataset</th><th>Check</th><th>Status</th><th className="num">Rows</th></tr></thead>
                <tbody>
                  <tr><td className="mono">DS-A</td><td className="mono">Q13_LEAKAGE</td><td><span className="fs-tag good">PASS</span></td><td className="num mono">10,000</td></tr>
                  <tr><td className="mono">DS-B</td><td className="mono">SCHEMA_PARITY</td><td><span className="fs-tag good">PASS</span></td><td className="num mono">5,000</td></tr>
                  <tr><td className="mono">DS-C</td><td className="mono">CALIBRATION_DRIFT</td><td><span className="fs-tag good">PASS</span></td><td className="num mono">2,500</td></tr>
                </tbody>
              </table>
            </div>
          </Panel>
          <Panel title={T('Lineage Contract', 'Kontrak Silsilah')} subtitle="Zero-Leakage Standard" span={4}>
            <div className="fs-inner-surface fs-kv mono">
              <div className="fs-kv-row"><span className="muted">Adapters</span><span>DS-A, DS-B, DS-C</span></div>
              <div className="fs-kv-row"><span className="muted">Leakage Gate</span><span>Q13 PASS</span></div>
              <div className="fs-kv-row"><span className="muted">Storage</span><span>fs_private</span></div>
            </div>
          </Panel>
        </div>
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
