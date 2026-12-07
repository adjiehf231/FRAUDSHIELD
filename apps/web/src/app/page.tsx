'use client';

import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { MetricStrip } from '@/components/ui/MetricStrip';
import { Panel } from '@/components/ui/Panel';
import { RiskGauge } from '@/components/ui/RiskGauge';
import { RiskTag } from '@/components/ui/RiskTag';
import { TerminalShell } from '@/components/ui/TerminalShell';
import {
  fetchBackendHealth,
  fetchTransactions,
  postLocalScore,
  type ApiErrorShape,
  type HealthResponse,
  type ScoreResponse,
  type TransactionRecord,
} from '@/lib/api';

export default function RiskWorkbenchPage() {
  const [section, setSection] = useState<'overview' | 'scoring' | 'transactions'>('overview');
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthErr, setHealthErr] = useState<ApiErrorShape | null>(null);
  const [healthLoading, setHealthLoading] = useState(true);

  const [amount, setAmount] = useState('4200000');
  const [priorCount, setPriorCount] = useState('3');
  const [reviewSlots, setReviewSlots] = useState('1');
  const [scoreRes, setScoreRes] = useState<ScoreResponse | null>(null);
  const [scoreErr, setScoreErr] = useState<ApiErrorShape | null>(null);
  const [scoring, setScoring] = useState(false);

  const [txItems, setTxItems] = useState<TransactionRecord[]>([]);
  const [txErr, setTxErr] = useState<ApiErrorShape | null>(null);
  const [txLoading, setTxLoading] = useState(true);

  const refreshStatus = useCallback(async () => {
    setHealthLoading(true);
    setTxLoading(true);
    const [hRes, tRes] = await Promise.all([fetchBackendHealth(), fetchTransactions()]);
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
    } else {
      setTxItems([]);
      setTxErr(tRes.error || { status: 0, code: 'TX_UNAVAILABLE', message: 'Transactions unavailable' });
    }
    setTxLoading(false);
  }, []);

  useEffect(() => {
    void refreshStatus();
  }, [refreshStatus]);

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
    } else {
      setScoreRes(null);
      setScoreErr(res.error || { status: 0, code: 'SCORE_ERROR', message: 'Scoring failed' });
    }
    setScoring(false);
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

  return (
    <TerminalShell
      activeSection={section}
      onSectionChange={setSection}
      backendLabel={backendLabel}
    >
      {healthErr ? (
        <div className="fs-banner warn" role="status">
          <strong>Backend disconnected ({healthErr.code}):</strong>
          <span>
            Start FastAPI (`uvicorn api.index:app --port 8000`) to test live `/health`,
            `/local/poc/score`, and `/api/v1/transactions`. No synthetic metrics are fabricated.
          </span>
          <button type="button" className="fs-btn sm" onClick={() => void refreshStatus()}>
            Retry
          </button>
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
            label: 'Last Probe Score',
            value: derivedScore === null ? 'N/A' : String(derivedScore),
            note: scoreRes?.action ? `Action: ${scoreRes.action}` : 'Run live scoring probe',
            tone: derivedScore !== null && derivedScore >= 80 ? 'bad' : 'default',
          },
          {
            label: 'Loaded Transactions',
            value: txLoading ? '—' : String(txItems.length),
            note: txErr ? txErr.code : 'GET /api/v1/transactions',
            tone: txErr ? 'warn' : 'default',
          },
        ]}
      />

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
            actions={
              <button type="button" className="fs-btn sm" onClick={() => void refreshStatus()}>
                Refresh
              </button>
            }
          >
            {txErr ? (
              <div className="fs-banner warn" role="status">
                <strong>{txErr.code}:</strong>
                <span>{txErr.message}</span>
              </div>
            ) : txItems.length === 0 ? (
              <div className="fs-inner-surface muted">
                No committed transactions returned for this scope.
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
    </TerminalShell>
  );
}
