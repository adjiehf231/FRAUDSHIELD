'use client';

import { useState, type CSSProperties, type FormEvent } from 'react';
import type {
  AlertRecord,
  ApiErrorShape,
  DemoSession,
  HealthResponse,
  ReplayRunState,
  ScoreResponse,
  TransactionRecord,
} from '../../lib/api';

export interface CaseItem {
  case_id: string;
  disposition: string;
  state: string;
  revision: number;
  sla_age_minutes?: number;
  notes?: Array<{ note: string; created_at?: string | null }>;
  assignee?: string | null;
  linked_entities?: Array<{ note: string; artifact_ref?: string | null }>;
}
import { DistributionBars, TrendChart } from '../ui/Charts';
import { FilterBar } from '../ui/FilterBar';
import { MetricStrip } from '../ui/MetricStrip';
import { Panel } from '../ui/Panel';
import { RiskGauge } from '../ui/RiskGauge';
import { RiskTag } from '../ui/RiskTag';
import { SplitSash } from '../ui/SplitSash';
import type { PreviewRole, ViewStateMode, WorkbenchSection } from '../ui/TerminalShell';

export interface CoreWorkspaceProps {
  section: WorkbenchSection;
  onSectionChange: (s: WorkbenchSection) => void;
  T: (en: string, id: string) => string;
  role: PreviewRole;
  viewState: ViewStateMode;
  session: DemoSession | null;
  health: HealthResponse | null;
  txItems: TransactionRecord[];
  txErr: ApiErrorShape | null;
  alertsList: AlertRecord[];
  onTransitionAlert: (alertIds: string[], state: 'ACK' | 'NEW') => void;
  replayRun: ReplayRunState | null;
  replayBusy: boolean;
  onStartReplay: () => void;
  onBatchReplay: () => void;
  onControlReplay: (act: 'PAUSE' | 'RESUME' | 'STOP') => void;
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
  casesList: CaseItem[];
  activeCase: CaseItem | null;
  onSelectCase: (id: string) => void;
  caseDisposition: string;
  setCaseDisposition: (v: string) => void;
  caseReason: string;
  setCaseReason: (v: string) => void;
  onCreateCase: (e: FormEvent) => void;
  onCaseDecision: (act: 'APPROVED' | 'RETURNED') => void;
  onSaveCaseNote?: (caseId: string, payload: { note?: string; assignee?: string }) => void;
  onExportDossier?: (caseId: string) => void;
  selectedDecisionId: string;
  onSelectDecisionId: (id: string) => void;
  queueWidth: number;
  setQueueWidth: (w: number) => void;
  inspWidth: number;
  setInspWidth: (w: number) => void;
  onToast: (msg: string, tone?: 'info' | 'warn' | 'bad') => void;
}

export function exportTransactionsCsv(rows: TransactionRecord[]) {
  const header = 'tx_id,band,action,risk_score,amount\n';
  const body = rows.map((r) => `${r.tx_id},${r.band},${r.action},${r.risk_score ?? ''},${r.amount}`).join('\n');
  const blob = new Blob([header + body], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'fraudshield-transactions.csv';
  a.click();
  URL.revokeObjectURL(url);
}

export function CoreWorkspaceViews(p: CoreWorkspaceProps) {
  const { T, txItems } = p;
  const [search, setSearch] = useState('');
  const [bandFilter, setBandFilter] = useState('ALL');
  const [selectedTxId, setSelectedTxId] = useState<string | null>(null);
  const [ackIds, setAckIds] = useState<string[]>([]);
  const [selectedAlerts, setSelectedAlerts] = useState<string[]>([]);
  const [lastAckUndo, setLastAckUndo] = useState<string[]>([]);
  const [caseNotes, setCaseNotes] = useState<string[]>([
    'Initial telemetry check: velocity & review-slot boundary captured.',
  ]);
  const [caseAssignee, setCaseAssignee] = useState('F · Analyst-1');
  const [selectedSlot, setSelectedSlot] = useState<number | null>(null);

  const filteredTx = txItems.filter((t) => {
    const matchBand = bandFilter === 'ALL' || t.band === bandFilter;
    const q = search.trim().toLowerCase();
    const matchQ = !q || t.tx_id.toLowerCase().includes(q) || t.action.toLowerCase().includes(q) || t.band.toLowerCase().includes(q);
    return matchBand && matchQ;
  });

  const activeTx = filteredTx.find((t) => t.tx_id === selectedTxId) || filteredTx[0] || null;
  const highRiskRows = txItems.filter((t) => t.band === 'HIGH' || t.band === 'CRITICAL');

  const bandBuckets: Array<{ band: string; count: number; tone: 'good' | 'info' | 'warn' | 'bad' | 'muted' }> = [
    { band: 'CRITICAL', count: txItems.filter((t) => t.band === 'CRITICAL').length, tone: 'bad' },
    { band: 'HIGH', count: txItems.filter((t) => t.band === 'HIGH').length, tone: 'warn' },
    { band: 'MEDIUM', count: txItems.filter((t) => t.band === 'MEDIUM').length, tone: 'info' },
    { band: 'LOW', count: txItems.filter((t) => t.band === 'LOW').length, tone: 'good' },
    { band: 'UNSCORED', count: txItems.filter((t) => t.band === 'UNSCORED').length, tone: 'muted' },
  ];

  const trendPoints = txItems.map((t, idx) => ({
    label: `#${idx + 1}`,
    value: t.risk_score ?? 0,
  }));

  if (p.section === 'overview') {
    return (
      <>
        <FilterBar
          search={search}
          onSearchChange={setSearch}
          bandFilter={bandFilter}
          onBandFilterChange={setBandFilter}
          onExportCsv={() => {
            exportTransactionsCsv(filteredTx);
            p.onToast(T('Exported transactions CSV', 'CSV transaksi diekspor'));
          }}
          searchPlaceholder={T('Filter TX ID, band, or action…', 'Filter TX ID, band, atau aksi…')}
          exportLabel={T('Export CSV', 'Ekspor CSV')}
        />

        <div className="fs-bento">
          <Panel
            title={T('Risk Score Trajectory', 'Lintasan Skor Risiko')}
            subtitle={T('Real-time transaction risk trend across recent events', 'Tren skor risiko transaksi terkini')}
            span={8}
          >
            <TrendChart
              points={trendPoints}
              primaryLabel={T('Transaction Risk Score (0–100)', 'Skor Risiko Transaksi (0–100)')}
              emptyLabel={T('Start a session and run stream or sample data to plot risk trend.', 'Mulai sesi dan jalankan aliran atau data simulasi untuk memplot grafik.')}
            />
          </Panel>
          <Panel title={T('Band Distribution', 'Distribusi Band')} subtitle={T('Click a band to filter the queue', 'Klik band untuk memfilter antrean')} span={4}>
            <DistributionBars buckets={bandBuckets} activeBand={bandFilter} onSelectBand={setBandFilter} />
          </Panel>
        </div>

        <div className="fs-bento">
          <Panel title={T('Priority Transaction Queue', 'Antrean Transaksi Prioritas')} subtitle={T('Scored transaction ledger (IDR)', 'Buku besar transaksi terskor (IDR)')} span={8}>
            {p.txErr ? (
              <div className="fs-banner warn">{p.txErr.code}: {p.txErr.message}</div>
            ) : filteredTx.length === 0 ? (
              <div className="fs-inner-surface muted">{T('No transactions matching filter. Load sample data or start stream.', 'Belum ada transaksi sesuai filter. Muat data simulasi atau mulai aliran.')}</div>
            ) : (
              <div className="fs-tablewrap">
                <table className="fs-table">
                  <thead>
                    <tr><th>TX ID</th><th>Band</th><th>Action</th><th className="num">Score</th><th className="num">Amount</th></tr>
                  </thead>
                  <tbody>
                    {filteredTx.map((tx) => (
                      <tr
                        key={tx.tx_id}
                        onClick={() => {
                          setSelectedTxId(tx.tx_id);
                          if (tx.decision_id) p.onSelectDecisionId(tx.decision_id);
                        }}
                        style={{ cursor: 'pointer', background: activeTx?.tx_id === tx.tx_id ? 'var(--selected)' : undefined }}
                      >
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

          <Panel title={T('Review Desk & Live Probe', 'Meja Tinjauan & Probe Langsung')} subtitle={T('Instant risk scoring simulator', 'Simulator penilaian risiko instan')} span={4}>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              <button type="button" className="fs-btn sm" onClick={() => { p.setAmount('65000'); p.setPriorCount('0'); p.setReviewSlots('2'); }}>
                {T('Normal', 'Normal')}
              </button>
              <button type="button" className="fs-btn sm" onClick={() => { p.setAmount('250000'); p.setPriorCount('1'); p.setReviewSlots('1'); }}>
                {T('Medium', 'Menengah')}
              </button>
              <button type="button" className="fs-btn sm" onClick={() => { p.setAmount('12800000'); p.setPriorCount('4'); p.setReviewSlots('1'); }}>
                {T('Velocity Burst', 'Lonjakan Kecepatan')}
              </button>
            </div>
            <div className="fs-inner-surface fs-kv">
              <div className="fs-kv-row"><span className="muted">{T('Selected TX', 'TX Terpilih')}</span><span className="mono">{activeTx ? activeTx.tx_id.slice(0, 12) : '—'}</span></div>
              <div className="fs-kv-row"><span className="muted">{T('Active Model', 'Model Aktif')}</span><span className="mono">{p.health?.active_bundle_id || '—'}</span></div>
              <div className="fs-kv-row"><span className="muted">{T('Open Cases', 'Kasus Terbuka')}</span><span className="mono">{p.casesList.length}</span></div>
            </div>
            <form onSubmit={p.onScoreSubmit} style={{ display: 'grid', gap: 10 }}>
              <label htmlFor="probe-amount" style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">{T('Transaction Amount (IDR)', 'Nominal Transaksi (IDR)')}</span>
                <input id="probe-amount" name="amount" className="fs-input" type="number" min={0} step="1000" value={p.amount} onChange={(e) => p.setAmount(e.target.value)} />
              </label>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
                <label htmlFor="probe-prior-count" style={{ display: 'grid', gap: 4 }}>
                  <span className="eyebrow">{T('Prior 24h', 'Jumlah 24J')}</span>
                  <input id="probe-prior-count" name="prior_count_24h" className="fs-input" type="number" min={0} value={p.priorCount} onChange={(e) => p.setPriorCount(e.target.value)} />
                </label>
                <label htmlFor="probe-review-slots" style={{ display: 'grid', gap: 4 }}>
                  <span className="eyebrow">{T('Review Slots', 'Slot Tinjauan')}</span>
                  <input id="probe-review-slots" name="review_slots_available" className="fs-input" type="number" min={0} value={p.reviewSlots} onChange={(e) => p.setReviewSlots(e.target.value)} />
                </label>
              </div>
              <button type="submit" className="fs-btn primary" disabled={p.scoring}>{p.scoring ? '…' : T('Execute Score Probe', 'Jalankan Probe Skor')}</button>
            </form>
            {p.scoreErr ? <div className="fs-banner bad">{p.scoreErr.code}: {p.scoreErr.message}</div> : null}
            <div className="fs-inner-surface" style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
              <RiskGauge score={p.derivedScore} />
              <div style={{ display: 'grid', gap: 4 }}>
                <RiskTag band={p.scoreRes?.band || (p.derivedScore === null ? 'UNSCORED' : 'MEDIUM')} />
                <span className="mono" style={{ fontSize: 12 }}>Action: <strong>{p.scoreRes?.action || '—'}</strong></span>
              </div>
            </div>
          </Panel>
        </div>
      </>
    );
  }

  if (p.section === 'transactions') {
    return (
      <>
        <FilterBar
          search={search}
          onSearchChange={setSearch}
          bandFilter={bandFilter}
          onBandFilterChange={setBandFilter}
          onExportCsv={() => exportTransactionsCsv(filteredTx)}
          searchPlaceholder={T('Search TX ID, action, band…', 'Cari TX ID, aksi, band…')}
          exportLabel={T('Export CSV', 'Ekspor CSV')}
        />
        <div className="fs-split-two" style={{ '--insp-w': `${p.inspWidth}px` } as CSSProperties}>
          <Panel title={T('Transactions Explorer', 'Penjelajah Transaksi')} subtitle={`${filteredTx.length} ${T('records', 'rekaman')}`}>
            {filteredTx.length === 0 ? (
              <div className="fs-inner-surface muted">{T('No transactions available. Run Live Replay or adjust filter.', 'Belum ada transaksi. Jalankan Pemantauan atau ubah filter.')}</div>
            ) : (
              <div className="fs-tablewrap">
                <table className="fs-table">
                  <thead>
                    <tr><th>TX ID</th><th>Band</th><th>Action</th><th className="num">Score</th><th className="num">Amount</th></tr>
                  </thead>
                  <tbody>
                    {filteredTx.map((tx) => (
                      <tr
                        key={tx.tx_id}
                        onClick={() => {
                          setSelectedTxId(tx.tx_id);
                          if (tx.decision_id) p.onSelectDecisionId(tx.decision_id);
                        }}
                        style={{ cursor: 'pointer', background: activeTx?.tx_id === tx.tx_id ? 'var(--selected)' : undefined }}
                      >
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

          <SplitSash label={T('Resize inspector', 'Ubah ukuran inspektur')} value={p.inspWidth} min={260} max={480} defaultVal={340} invert onResize={p.setInspWidth} />

          <Panel title={T('Live Inspector', 'Inspektur Langsung')} subtitle={T('Decision & Risk Telemetry', 'Telemetri Keputusan & Risiko')}>
            {activeTx ? (
              <div style={{ display: 'grid', gap: 10 }}>
                <div className="fs-inner-surface" style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
                  <RiskGauge score={activeTx.risk_score} />
                  <div style={{ display: 'grid', gap: 4 }}>
                    <RiskTag band={activeTx.band} />
                    <span className="mono" style={{ fontSize: 12 }}>{activeTx.action}</span>
                  </div>
                </div>
                <div className="fs-inner-surface fs-kv">
                  <div className="fs-kv-row"><span className="muted">TX ID</span><span className="mono">{activeTx.tx_id}</span></div>
                  <div className="fs-kv-row"><span className="muted">Amount</span><span className="mono">{activeTx.amount.toLocaleString('en-US')}</span></div>
                  <div className="fs-kv-row"><span className="muted">Decision</span><span className="mono">{activeTx.decision_id || 'UNSCORED'}</span></div>
                </div>
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                  <button type="button" className="fs-btn sm primary" onClick={() => p.onSectionChange('explainability')}>
                    {T('Explain (SHAP)', 'Jelaskan (SHAP)')}
                  </button>
                  <button type="button" className="fs-btn sm" onClick={() => p.onSectionChange('cases')}>
                    {T('Open Case', 'Buka Kasus')}
                  </button>
                </div>
              </div>
            ) : (
              <div className="fs-inner-surface muted">{T('Select a transaction row to inspect.', 'Pilih baris transaksi untuk diperiksa.')}</div>
            )}
          </Panel>
        </div>
      </>
    );
  }

  if (p.section === 'alerts') {
    const readOnlyRole = p.role === 'V';
    const alertRows = p.alertsList.length > 0
      ? p.alertsList
      : highRiskRows.map((t) => ({
          id: t.tx_id,
          decision_id: t.decision_id || '',
          tx_id: t.tx_id,
          severity: t.band,
          state: ackIds.includes(t.tx_id) ? 'ACK' : 'NEW',
          risk_band: t.band,
          risk_score: t.risk_score,
          amount: t.amount,
          version: 1,
        }));
    const activeAlert = alertRows.find((r) => r.id === selectedTxId || r.tx_id === selectedTxId) || alertRows[0] || null;
    const ackCount = alertRows.filter((a) => a.state === 'ACK').length;
    return (
      <>
        <MetricStrip
          items={[
            { label: T('Total Alerts', 'Total Peringatan'), value: String(alertRows.length), tone: alertRows.length > 0 ? 'warn' : 'default' },
            { label: 'CRITICAL', value: String(alertRows.filter((r) => r.risk_band === 'CRITICAL').length), tone: 'bad' },
            { label: 'HIGH', value: String(alertRows.filter((r) => r.risk_band === 'HIGH').length), tone: 'warn' },
            { label: T('Acknowledged', 'Diakui'), value: String(ackCount), tone: 'good' },
          ]}
        />
        {readOnlyRole ? (
          <div className="fs-banner warn">403 READ_ONLY_ROLE: {T('Auditor role cannot acknowledge alerts.', 'Peran Auditor tidak dapat mengakui peringatan.')}</div>
        ) : null}
        <div className="fs-filterbar">
          <button
            type="button"
            className="fs-btn sm"
            onClick={() => setSelectedAlerts(selectedAlerts.length === alertRows.length ? [] : alertRows.map((r) => r.id))}
          >
            {T('Toggle Select All', 'Pilih Semua')}
          </button>
          <button
            type="button"
            className="fs-btn sm primary"
            disabled={readOnlyRole || selectedAlerts.length === 0}
            onClick={() => {
              setLastAckUndo(selectedAlerts);
              if (p.alertsList.length > 0) {
                p.onTransitionAlert(selectedAlerts, 'ACK');
              } else {
                setAckIds((prev) => Array.from(new Set([...prev, ...selectedAlerts])));
                p.onToast(T(`Acknowledged ${selectedAlerts.length} alert(s)`, `${selectedAlerts.length} peringatan diakui`));
              }
              setSelectedAlerts([]);
            }}
          >
            {T('Acknowledge selected', 'Akui terpilih')} ({selectedAlerts.length})
          </button>
          <button
            type="button"
            className="fs-btn sm"
            disabled={readOnlyRole || lastAckUndo.length === 0}
            onClick={() => {
              if (p.alertsList.length > 0) {
                p.onTransitionAlert(lastAckUndo, 'NEW');
              } else {
                setAckIds((prev) => prev.filter((id) => !lastAckUndo.includes(id)));
              }
              setLastAckUndo([]);
            }}
          >
            {T('Undo last ack', 'Urungkan ack terakhir')}
          </button>
        </div>

        <div className="fs-split-two" style={{ '--insp-w': `${p.inspWidth}px` } as CSSProperties}>
          <Panel title={T('Alert Triage Queue', 'Antrean Triase Peringatan')} subtitle={T('HIGH & CRITICAL risk queue', 'Antrean risiko TINGGI & KRITIS')}>
            {alertRows.length === 0 ? (
              <div className="fs-inner-surface muted">{T('No high/critical alerts in current scope. Load sample data or run stream.', 'Belum ada peringatan tinggi/kritis. Muat data simulasi atau jalankan aliran transaksi.')}</div>
            ) : (
              <div className="fs-tablewrap">
                <table className="fs-table">
                  <thead>
                    <tr><th aria-label="Select" /><th>TX ID</th><th>Band</th><th>State</th><th className="num">Amount</th></tr>
                  </thead>
                  <tbody>
                    {alertRows.map((al) => {
                      const checked = selectedAlerts.includes(al.id);
                      return (
                        <tr key={al.id} onClick={() => setSelectedTxId(al.id)} style={{ cursor: 'pointer', background: activeAlert?.id === al.id ? 'var(--selected)' : undefined }}>
                          <td onClick={(e) => e.stopPropagation()}>
                            <input
                              type="checkbox"
                              checked={checked}
                              onChange={(e) =>
                                setSelectedAlerts((prev) =>
                                  e.target.checked ? [...prev, al.id] : prev.filter((id) => id !== al.id),
                                )
                              }
                            />
                          </td>
                          <td className="mono">{al.tx_id}</td>
                          <td><RiskTag band={al.risk_band} /></td>
                          <td className="mono">{al.state}</td>
                          <td className="num mono">{al.amount.toLocaleString('en-US')}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </Panel>
          <SplitSash label={T('Resize alert inspector', 'Ubah ukuran inspektur')} value={p.inspWidth} min={260} max={480} defaultVal={340} invert onResize={p.setInspWidth} />
          <Panel title={T('Alert Inspector', 'Inspektur Peringatan')} subtitle={T('Triage & Escalation', 'Triase & Eskalasi')}>
            {activeAlert ? (
              <div style={{ display: 'grid', gap: 10 }}>
                <div className="fs-inner-surface fs-kv">
                  <div className="fs-kv-row"><span className="muted">TX ID</span><span className="mono">{activeAlert.tx_id}</span></div>
                  <div className="fs-kv-row"><span className="muted">Band</span><RiskTag band={activeAlert.risk_band} /></div>
                  <div className="fs-kv-row"><span className="muted">Score</span><span className="mono">{activeAlert.risk_score ?? 'N/A'}</span></div>
                  <div className="fs-kv-row"><span className="muted">State</span><span className="mono">{activeAlert.state}</span></div>
                </div>
                <button
                  type="button"
                  className="fs-btn primary sm"
                  onClick={() => {
                    if (activeAlert.decision_id) p.onSelectDecisionId(activeAlert.decision_id);
                    p.onSectionChange('cases');
                  }}
                >
                  {T('Escalate to Case', 'Eskalasi ke Kasus')}
                </button>
              </div>
            ) : (
              <div className="fs-inner-surface muted">{T('Select an alert to inspect.', 'Pilih peringatan untuk diperiksa.')}</div>
            )}
          </Panel>
        </div>
      </>
    );
  }

  if (p.section === 'cases') {
    const stepState = p.activeCase?.state || 'DRAFT';
    const steps = ['DRAFT', 'SUBMITTED', 'CHECKER', 'CLOSED'];
    const doneIdx =
      stepState === 'CLOSED' || stepState === 'APPROVED' || stepState === 'RETURNED'
        ? 3
        : stepState === 'PENDING_APPROVAL' || stepState === 'PENDING_CHECKER'
          ? 2
          : 1;
    return (
      <div className="fs-triple" style={{ '--q-w': `${p.queueWidth}px`, '--i-w': `${p.inspWidth}px` } as CSSProperties}>
        <Panel title={T('Case queue', 'Antrean kasus')} subtitle={`${p.casesList.length} ${T('session cases', 'kasus sesi')}`}>
          {p.casesList.length === 0 ? (
            <div className="fs-inner-surface muted">{T('No cases created yet.', 'Belum ada kasus dibuat.')}</div>
          ) : (
            <div style={{ display: 'grid', gap: 6 }}>
              {p.casesList.map((c) => (
                <button
                  key={c.case_id}
                  type="button"
                  className={`fs-btn${p.activeCase?.case_id === c.case_id ? ' primary' : ''}`}
                  style={{ justifyContent: 'space-between' }}
                  onClick={() => p.onSelectCase(c.case_id)}
                >
                  <span className="mono">{c.case_id.slice(0, 8)}</span>
                  <span className="fs-tag info">{c.state}</span>
                </button>
              ))}
            </div>
          )}
        </Panel>

        <SplitSash label={T('Resize case queue', 'Ubah ukuran antrean')} value={p.queueWidth} min={180} max={360} defaultVal={230} onResize={p.setQueueWidth} />

        <Panel title={T('Evidence workspace', 'Ruang bukti')} subtitle={T('Case Investigation & Notes', 'Investigasi Kasus & Catatan')}>
          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            <button type="button" className="fs-btn sm" onClick={() => p.onSectionChange('transactions')}>{T('Inspect TX', 'Lihat TX')}</button>
            <button type="button" className="fs-btn sm" onClick={() => p.onSectionChange('explainability')}>{T('Risk Attribution', 'Atribusi Risiko')}</button>
          </div>
          <form onSubmit={p.onCreateCase} style={{ display: 'grid', gap: 10 }}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
              <label style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">{T('Disposition', 'Disposisi')}</span>
                <select className="fs-select" value={p.caseDisposition} onChange={(e) => p.setCaseDisposition(e.target.value)}>
                  <option value="FRAUD">FRAUD</option>
                  <option value="LEGITIMATE">LEGITIMATE</option>
                  <option value="INCONCLUSIVE">INCONCLUSIVE</option>
                </select>
              </label>
              <label style={{ display: 'grid', gap: 4 }}>
                <span className="eyebrow">{T('Decision ID', 'ID Keputusan')}</span>
                <input className="fs-input" placeholder="UUID…" value={p.selectedDecisionId} onChange={(e) => p.onSelectDecisionId(e.target.value)} />
              </label>
            </div>
            <label style={{ display: 'grid', gap: 4 }}>
              <span className="eyebrow">{T('Evidence reason', 'Alasan bukti')}</span>
              <input className="fs-input" placeholder={T('Observed evidence…', 'Bukti yang teramati…')} value={p.caseReason} onChange={(e) => p.setCaseReason(e.target.value)} />
            </label>
            <div style={{ display: 'flex', gap: 8 }}>
              <button type="submit" className="fs-btn primary" disabled={p.viewState === 'stale'}>{T('Create Case & Submit', 'Buat Kasus & Ajukan')}</button>
              <button
                type="button"
                className="fs-btn sm"
                onClick={() => {
                  if (p.caseReason.trim()) {
                    if (p.activeCase && p.onSaveCaseNote) {
                      p.onSaveCaseNote(p.activeCase.case_id, { note: p.caseReason.trim() });
                    } else {
                      setCaseNotes((prev) => [...prev, p.caseReason.trim()]);
                      p.onToast(T('Evidence note pinned', 'Catatan bukti disematkan'));
                    }
                  } else {
                    p.onToast(T('Enter an evidence note first.', 'Masukkan catatan bukti terlebih dahulu.'), 'warn');
                  }
                }}
              >
                {T('Pin Note', 'Sematkan Catatan')}
              </button>
            </div>
          </form>
          <div className="fs-inner-surface" style={{ display: 'grid', gap: 6 }}>
            <span className="eyebrow">{T('Evidence Notes & Linked Entities', 'Catatan Bukti & Entitas Tertaut')}</span>
            {(p.activeCase?.notes || []).map((n, i) => (
              <div key={`db-n-${i}`} className="muted" style={{ fontSize: 12 }}>• {n.note}</div>
            ))}
            {(p.activeCase?.linked_entities || []).map((le, i) => (
              <div key={`db-l-${i}`} className="mono" style={{ fontSize: 11, color: 'var(--link)' }}>↳ {le.note}</div>
            ))}
            {caseNotes.map((n, i) => (
              <div key={i} className="muted" style={{ fontSize: 12 }}>• {n}</div>
            ))}
          </div>
        </Panel>

        <SplitSash label={T('Resize decision inspector', 'Ubah ukuran inspektur')} value={p.inspWidth} min={240} max={480} defaultVal={330} invert onResize={p.setInspWidth} />

        <Panel title={T('Decision & maker-checker', 'Keputusan & maker-checker')} subtitle={T('Dual-Control Sign-Off', 'Persetujuan Kontrol Ganda')}>
          <div className="fs-gov-stepper">
            {steps.map((s, idx) => (
              <div key={s} className={`fs-gov-step${idx <= doneIdx ? ' is-done' : ''}`}>{s}</div>
            ))}
          </div>
          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            {['F · Analyst-1', 'R · Checker-1'].map((a) => {
              const activeAsgn = p.activeCase?.assignee || caseAssignee;
              return (
                <button
                  key={a}
                  type="button"
                  className={`fs-btn sm${activeAsgn === a ? ' primary' : ''}`}
                  onClick={() => {
                    setCaseAssignee(a);
                    if (p.activeCase && p.onSaveCaseNote) {
                      p.onSaveCaseNote(p.activeCase.case_id, { assignee: a });
                    }
                  }}
                >
                  {a}
                </button>
              );
            })}
          </div>
          {p.activeCase ? (
            <div style={{ display: 'grid', gap: 10 }}>
              <div className="fs-inner-surface fs-kv mono">
                <div className="fs-kv-row"><span>Case</span><span>{p.activeCase.case_id.slice(0, 12)}</span></div>
                <div className="fs-kv-row"><span>Disposition</span><span>{p.activeCase.disposition}</span></div>
                <div className="fs-kv-row"><span>State</span><span>{p.activeCase.state}</span></div>
                <div className="fs-kv-row"><span>Revision</span><span>v{p.activeCase.revision}</span></div>
                <div className="fs-kv-row"><span>SLA Age</span><span>{p.activeCase.sla_age_minutes ?? 0}m</span></div>
              </div>
              {p.onExportDossier ? (
                <button type="button" className="fs-btn sm" onClick={() => p.onExportDossier!(p.activeCase!.case_id)}>
                  {T('Export SAR/STR Dossier (JSON)', 'Ekspor Dossier SAR/STR (JSON)')}
                </button>
              ) : null}
              <div style={{ display: 'flex', gap: 8 }}>
                <button type="button" className="fs-btn primary" onClick={() => p.onCaseDecision('APPROVED')}>{T('Approve', 'Setujui')}</button>
                <button type="button" className="fs-btn" onClick={() => p.onCaseDecision('RETURNED')}>{T('Return', 'Kembalikan')}</button>
              </div>
            </div>
          ) : (
            <div className="fs-inner-surface muted">{T('Select or create a case.', 'Pilih atau buat kasus.')}</div>
          )}
        </Panel>
      </div>
    );
  }

  // section === 'live'
  const slotTx = selectedSlot != null ? txItems[selectedSlot] || activeTx : activeTx;
  return (
    <>
      <Panel
        title={T('Live Transaction Monitoring', 'Pemantauan Transaksi Langsung')}
        subtitle={T('16-Slot Stream & Batch Controls', 'Kontrol Aliran & Batch 16-Slot')}
        actions={
          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            <button type="button" className="fs-btn primary sm" disabled={p.replayBusy || p.viewState === 'stale'} onClick={p.onStartReplay}>{T('Start Run', 'Mulai Run')}</button>
            <button type="button" className="fs-btn sm" disabled={p.replayBusy || !p.replayRun || p.viewState === 'stale'} onClick={p.onBatchReplay}>{T('Step Batch (+2)', 'Majukan (+2)')}</button>
            <button type="button" className="fs-btn sm" disabled={p.replayBusy || !p.replayRun || p.viewState === 'stale'} onClick={() => p.onControlReplay(p.replayRun?.state === 'PAUSED' ? 'RESUME' : 'PAUSE')}>
              {p.replayRun?.state === 'PAUSED' ? T('Resume', 'Lanjutkan') : T('Pause', 'Jeda')}
            </button>
            <button type="button" className="fs-btn sm" disabled={p.replayBusy || !p.replayRun || p.viewState === 'stale'} onClick={() => p.onControlReplay('STOP')}>{T('Stop', 'Berhenti')}</button>
          </div>
        }
      >
        <div className="fs-replay-track" role="group" aria-label={T('16-slot replay timeline', 'Lini masa replay 16 slot')}>
          {Array.from({ length: 16 }, (_, idx) => {
            const cur = p.replayRun?.cursor ?? 0;
            const done = idx < cur;
            const isCur = idx === cur - 1;
            return (
              <button
                key={idx}
                type="button"
                className={`fs-replay-slot${done ? ' is-done' : ''}${isCur ? ' is-cur' : ''}`}
                style={{ cursor: 'pointer' }}
                onClick={() => setSelectedSlot(idx)}
              >
                {String(idx + 1).padStart(2, '0')}
              </button>
            );
          })}
        </div>
      </Panel>
      <div className="fs-bento">
        <Panel title={T('Event Stream', 'Aliran Transaksi')} subtitle={`${txItems.length} ${T('events', 'transaksi')}`} span={8}>
          <div className="fs-tablewrap">
            <table className="fs-table">
              <thead><tr><th>TX ID</th><th>Band</th><th>Action</th><th className="num">Amount</th></tr></thead>
              <tbody>
                {txItems.map((tx) => (
                  <tr key={tx.tx_id} onClick={() => setSelectedTxId(tx.tx_id)} style={{ cursor: 'pointer' }}>
                    <td className="mono">{tx.tx_id}</td>
                    <td><RiskTag band={tx.band} /></td>
                    <td className="mono">{tx.action}</td>
                    <td className="num mono">{tx.amount.toLocaleString('en-US')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
        <Panel title={T('Slot Decision Inspector', 'Inspektur Keputusan Slot')} subtitle={T('Selected Slot Telemetry', 'Telemetri Slot Terpilih')} span={4}>
          {slotTx ? (
            <div style={{ display: 'grid', gap: 10 }}>
              <RiskGauge score={slotTx.risk_score} />
              <div className="fs-inner-surface fs-kv mono">
                <div className="fs-kv-row"><span>TX</span><span>{slotTx.tx_id}</span></div>
                <div className="fs-kv-row"><span>Action</span><span>{slotTx.action}</span></div>
                <div className="fs-kv-row"><span>Amount</span><span>{slotTx.amount.toLocaleString('en-US')}</span></div>
              </div>
            </div>
          ) : (
            <div className="fs-inner-surface muted">{T('Click a slot or start replay.', 'Klik slot atau mulai replay.')}</div>
          )}
        </Panel>
      </div>
    </>
  );
}
