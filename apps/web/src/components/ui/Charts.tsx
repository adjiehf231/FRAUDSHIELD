'use client';

import { useState } from 'react';

export function Sparkline({ values, tone = 'link' }: { values: number[]; tone?: 'link' | 'good' | 'warn' | 'bad' }) {
  if (!values.length) return null;
  const w = 88;
  const h = 24;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const pts = values
    .map((v, i) => {
      const x = values.length === 1 ? w / 2 : (i / (values.length - 1)) * w;
      const y = h - 3 - ((v - min) / span) * (h - 6);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(' ');
  const stroke = tone === 'good' ? 'var(--green)' : tone === 'warn' ? 'var(--amber)' : tone === 'bad' ? 'var(--red)' : 'var(--link)';
  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} className="fs-spark" aria-hidden="true">
      <polyline fill="none" stroke={stroke} strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" points={pts} />
    </svg>
  );
}

export interface TrendPoint {
  label: string;
  value: number;
  secondary?: number;
}

export function TrendChart({
  points,
  emptyLabel,
  primaryLabel = 'Risk Index',
}: {
  points: TrendPoint[];
  emptyLabel: string;
  primaryLabel?: string;
}) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  if (!points.length) {
    return <div className="fs-inner-surface muted">{emptyLabel}</div>;
  }
  const w = 620;
  const h = 190;
  const padL = 36;
  const padR = 14;
  const padT = 16;
  const padB = 26;
  const iw = w - padL - padR;
  const ih = h - padT - padB;
  const vals = points.map((p) => p.value);
  const maxV = Math.max(100, ...vals);
  const minV = 0;

  const coords = points.map((p, i) => {
    const x = padL + (points.length === 1 ? iw / 2 : (i / (points.length - 1)) * iw);
    const y = padT + ih - ((p.value - minV) / (maxV - minV || 1)) * ih;
    return { x, y, ...p };
  });

  const linePath = coords.map((c, i) => `${i === 0 ? 'M' : 'L'}${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(' ');
  const areaPath = `${linePath} L${coords[coords.length - 1].x.toFixed(1)},${padT + ih} L${coords[0].x.toFixed(1)},${padT + ih} Z`;
  const active = hoverIdx != null ? coords[hoverIdx] : coords[coords.length - 1];

  return (
    <div style={{ display: 'grid', gap: 8 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 12 }}>
        <span className="eyebrow">{primaryLabel}</span>
        {active ? (
          <span className="mono" style={{ color: 'var(--link)' }}>
            {active.label}: <strong>{active.value}</strong>
          </span>
        ) : null}
      </div>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        style={{ width: '100%', height: 'auto', display: 'block', overflow: 'visible' }}
        onMouseLeave={() => setHoverIdx(null)}
        role="img"
        aria-label={primaryLabel}
      >
        <defs>
          <linearGradient id="fs-trend-grad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--link)" stopOpacity="0.32" />
            <stop offset="100%" stopColor="var(--link)" stopOpacity="0.02" />
          </linearGradient>
        </defs>
        {[0, 25, 50, 75, 100].map((tick) => {
          const y = padT + ih - ((tick - minV) / (maxV - minV || 1)) * ih;
          return (
            <g key={tick}>
              <line x1={padL} x2={w - padR} y1={y} y2={y} stroke="var(--line)" strokeDasharray="3 3" />
              <text x={padL - 6} y={y + 3} textAnchor="end" fontSize="10" fill="var(--muted)" fontFamily="var(--mono)">
                {tick}
              </text>
            </g>
          );
        })}
        <path d={areaPath} fill="url(#fs-trend-grad)" />
        <path d={linePath} fill="none" stroke="var(--link)" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
        {active ? (
          <line x1={active.x} x2={active.x} y1={padT} y2={padT + ih} stroke="var(--glass-rim)" strokeWidth="1" />
        ) : null}
        {coords.map((c, i) => (
          <g key={c.label + i} onMouseEnter={() => setHoverIdx(i)} style={{ cursor: 'pointer' }}>
            <circle cx={c.x} cy={c.y} r={hoverIdx === i ? 5 : 3.2} fill={hoverIdx === i ? 'var(--link)' : 'var(--surface)'} stroke="var(--link)" strokeWidth="1.8" />
            <text x={c.x} y={h - 6} textAnchor="middle" fontSize="9.5" fill="var(--muted)" fontFamily="var(--mono)">
              {c.label}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}

export function DistributionBars({
  buckets,
  activeBand,
  onSelectBand,
}: {
  buckets: Array<{ band: string; count: number; tone: 'good' | 'info' | 'warn' | 'bad' | 'muted' }>;
  activeBand?: string;
  onSelectBand?: (band: string) => void;
}) {
  const total = buckets.reduce((acc, b) => acc + b.count, 0) || 1;
  return (
    <div style={{ display: 'grid', gap: 10 }}>
      {buckets.map((b) => {
        const pct = Math.round((b.count / total) * 100);
        const isSel = activeBand === b.band;
        const fill =
          b.tone === 'bad'
            ? 'var(--red)'
            : b.tone === 'warn'
              ? 'var(--amber)'
              : b.tone === 'good'
                ? 'var(--green)'
                : b.tone === 'info'
                  ? 'var(--link)'
                  : 'var(--muted)';
        return (
          <button
            key={b.band}
            type="button"
            className={`fs-barline-btn${isSel ? ' is-active' : ''}`}
            onClick={() => onSelectBand?.(isSel ? 'ALL' : b.band)}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12 }}>
              <span className="mono">{b.band}</span>
              <span className="mono muted">
                {b.count} ({pct}%)
              </span>
            </div>
            <div className="fs-barline">
              <div className="fs-barline-fill" style={{ width: `${Math.max(pct, b.count > 0 ? 4 : 0)}%`, background: fill }} />
            </div>
          </button>
        );
      })}
    </div>
  );
}

export function WaterfallChart({
  contributions,
  baseMargin,
}: {
  contributions: Array<{ feature: string; value: number; contribution: number }>;
  baseMargin: number;
}) {
  if (!contributions.length) return null;
  const maxAbs = Math.max(0.05, ...contributions.map((c) => Math.abs(c.contribution)));
  return (
    <div style={{ display: 'grid', gap: 8 }}>
      <div className="fs-inner-surface mono" style={{ fontSize: 11, display: 'flex', justifyContent: 'space-between' }}>
        <span>Base Margin: {baseMargin.toFixed(4)}</span>
        <span>Top {contributions.length} Additive Contributions</span>
      </div>
      {contributions.map((c) => {
        const pos = c.contribution >= 0;
        const widthPct = Math.min(100, Math.max(4, (Math.abs(c.contribution) / maxAbs) * 100));
        return (
          <div key={c.feature} className="fs-waterfall-row">
            <span className="mono" style={{ fontSize: 11, overflow: 'hidden', textOverflow: 'ellipsis' }}>
              {c.feature}
            </span>
            <div className="fs-barline">
              <div
                className="fs-barline-fill"
                style={{
                  width: `${widthPct}%`,
                  background: pos ? 'var(--red)' : 'var(--green)',
                }}
              />
            </div>
            <span className="mono num" style={{ fontSize: 11, color: pos ? 'var(--red)' : 'var(--green)' }}>
              {pos ? '+' : ''}
              {c.contribution.toFixed(4)}
            </span>
          </div>
        );
      })}
    </div>
  );
}

export function CostFrontierChart({
  baselineCost,
  candidateCost,
  threshold,
}: {
  baselineCost: number;
  candidateCost: number | null;
  threshold: number;
}) {
  const w = 520;
  const h = 150;
  const pad = 28;
  const points = [20, 35, 50, 65, 80, 95].map((t) => {
    const dist = Math.abs(t - threshold) / 100;
    const baseY = baselineCost;
    const candY = (candidateCost ?? baselineCost) * (0.9 + dist * 0.28);
    return { t, baseY, candY };
  });
  const maxC = Math.max(1, ...points.flatMap((p) => [p.baseY, p.candY]));
  const toX = (i: number) => pad + (i / (points.length - 1)) * (w - pad * 2);
  const toY = (v: number) => h - pad - (v / maxC) * (h - pad * 2);
  const basePath = points.map((p, i) => `${i === 0 ? 'M' : 'L'}${toX(i).toFixed(1)},${toY(p.baseY).toFixed(1)}`).join(' ');
  const candPath = points.map((p, i) => `${i === 0 ? 'M' : 'L'}${toX(i).toFixed(1)},${toY(p.candY).toFixed(1)}`).join(' ');

  return (
    <svg viewBox={`0 0 ${w} ${h}`} style={{ width: '100%', height: 'auto', display: 'block' }} role="img" aria-label="Cost frontier">
      <line x1={pad} x2={w - pad} y1={h - pad} y2={h - pad} stroke="var(--line)" />
      <path d={basePath} fill="none" stroke="var(--muted)" strokeWidth="1.6" strokeDasharray="4 4" />
      <path d={candPath} fill="none" stroke="var(--link)" strokeWidth="2.2" />
      {points.map((p, i) => (
        <g key={p.t}>
          <circle cx={toX(i)} cy={toY(p.candY)} r="3.5" fill="var(--link)" />
          <text x={toX(i)} y={h - 8} textAnchor="middle" fontSize="9.5" fill="var(--muted)" fontFamily="var(--mono)">
            T={p.t}
          </text>
        </g>
      ))}
    </svg>
  );
}

export function PrCalibrationChart({
  bins,
  emptyLabel = 'No calibration bins recorded.',
}: {
  bins?: Array<{ bin_mid: number; pred: number; obs: number; count: number }>;
  emptyLabel?: string;
}) {
  if (!bins || !bins.length) {
    return <div className="fs-inner-surface muted">{emptyLabel}</div>;
  }
  const w = 520;
  const h = 160;
  const pad = 28;
  const toX = (v: number) => pad + Math.min(1, Math.max(0, v)) * (w - pad * 2);
  const toY = (v: number) => h - pad - Math.min(1, Math.max(0, v)) * (h - pad * 2);
  const calPath = bins
    .map((p, i) => `${i === 0 ? 'M' : 'L'}${toX(p.pred).toFixed(1)},${toY(p.obs).toFixed(1)}`)
    .join(' ');
  return (
    <svg viewBox={`0 0 ${w} ${h}`} style={{ width: '100%', height: 'auto', display: 'block' }} role="img" aria-label="Calibration Reliability Curve">
      <line x1={pad} x2={w - pad} y1={h - pad} y2={pad} stroke="var(--line)" strokeDasharray="3 3" />
      <path d={calPath} fill="none" stroke="var(--green)" strokeWidth="2.2" />
      {bins.map((p, i) => (
        <g key={i}>
          <circle cx={toX(p.pred)} cy={toY(p.obs)} r="3.6" fill="var(--link)" />
          <text x={toX(p.bin_mid)} y={h - 8} textAnchor="middle" fontSize="9.5" fill="var(--muted)" fontFamily="var(--mono)">
            {p.bin_mid.toFixed(1)}
          </text>
        </g>
      ))}
    </svg>
  );
}

export function NetworkGraphSvg({
  nodes,
  edges,
  selectedId,
  onSelectNode,
}: {
  nodes: Array<{ id: string; entity_type: string; label: string }>;
  edges: Array<{ id: string; src: string; dst: string; link_type: string }>;
  selectedId: string | null;
  onSelectNode: (id: string) => void;
}) {
  const [zoom, setZoom] = useState(1);
  if (!nodes.length) return null;
  const w = 640;
  const h = 290;
  const cx = w / 2;
  const cy = h / 2;
  const pos = new Map<string, { x: number; y: number }>();
  nodes.slice(0, 24).forEach((n, idx, arr) => {
    if (idx === 0) {
      pos.set(n.id, { x: cx, y: cy });
    } else {
      const ang = ((idx - 1) / Math.max(1, arr.length - 1)) * Math.PI * 2;
      const rx = 195 * zoom;
      const ry = 105 * zoom;
      pos.set(n.id, { x: cx + Math.cos(ang) * rx, y: cy + Math.sin(ang) * ry });
    }
  });

  return (
    <div className="fs-graph-wrap">
      <div className="fs-graph-hud">
        <button type="button" className="fs-btn sm" onClick={() => setZoom((z) => Math.min(1.4, Number((z + 0.15).toFixed(2))))}>+</button>
        <button type="button" className="fs-btn sm" onClick={() => setZoom((z) => Math.max(0.65, Number((z - 0.15).toFixed(2))))}>−</button>
        <button type="button" className="fs-btn sm" onClick={() => setZoom(1)}>1:1</button>
      </div>
      <svg viewBox={`0 0 ${w} ${h}`} style={{ width: '100%', height: 'auto', display: 'block' }} role="img" aria-label="Entity relationship graph">
        {edges.map((e) => {
          const s = pos.get(e.src);
          const d = pos.get(e.dst);
          if (!s || !d) return null;
          const mx = (s.x + d.x) / 2;
          const my = (s.y + d.y) / 2 - 18;
          return (
            <path
              key={e.id}
              d={`M${s.x.toFixed(1)},${s.y.toFixed(1)} Q${mx.toFixed(1)},${my.toFixed(1)} ${d.x.toFixed(1)},${d.y.toFixed(1)}`}
              fill="none"
              stroke="var(--glass-rim)"
              strokeWidth="1.5"
            />
          );
        })}
        {nodes.slice(0, 24).map((n) => {
          const p = pos.get(n.id);
          if (!p) return null;
          const isSel = selectedId === n.id;
          const col = n.entity_type === 'DEVICE' ? 'var(--amber)' : n.entity_type === 'MERCHANT' ? 'var(--green)' : 'var(--link)';
          return (
            <g key={n.id} onClick={() => onSelectNode(n.id)} style={{ cursor: 'pointer' }}>
              <circle cx={p.x} cy={p.y} r={isSel ? 18 : 14} fill="var(--surface)" stroke={col} strokeWidth={isSel ? 2.8 : 1.8} />
              <text x={p.x} y={p.y + 3} textAnchor="middle" fontSize="8.5" fontFamily="var(--mono)" fill="var(--text)">
                {n.entity_type.slice(0, 4)}
              </text>
              <text x={p.x} y={p.y + 26} textAnchor="middle" fontSize="9" fontFamily="var(--mono)" fill="var(--muted)">
                {n.id.slice(0, 8)}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function PrCurveChart({
  points,
  emptyLabel = 'No PR curve points recorded.',
}: {
  points?: Array<{ threshold: number; precision: number; recall: number }>;
  emptyLabel?: string;
}) {
  if (!points || !points.length) {
    return <div className="fs-inner-surface muted">{emptyLabel}</div>;
  }
  const w = 480;
  const h = 160;
  const pad = 28;
  const sorted = [...points].sort((a, b) => a.recall - b.recall);
  const toX = (v: number) => pad + Math.min(1, Math.max(0, v)) * (w - pad * 2);
  const toY = (v: number) => h - pad - Math.min(1, Math.max(0, v)) * (h - pad * 2);
  const path = sorted.map((p, i) => `${i === 0 ? 'M' : 'L'}${toX(p.recall).toFixed(1)},${toY(p.precision).toFixed(1)}`).join(' ');
  return (
    <svg viewBox={`0 0 ${w} ${h}`} style={{ width: '100%', height: 'auto', display: 'block' }} role="img" aria-label="Precision-Recall Curve">
      <line x1={pad} x2={w - pad} y1={h - pad} y2={h - pad} stroke="var(--line)" />
      <line x1={pad} x2={pad} y1={pad} y2={h - pad} stroke="var(--line)" />
      <path d={path} fill="none" stroke="var(--link)" strokeWidth="2.2" />
      {sorted.map((p, i) => (
        <circle key={i} cx={toX(p.recall)} cy={toY(p.precision)} r="3.2" fill="var(--link)" />
      ))}
      <text x={w / 2} y={h - 6} textAnchor="middle" fontSize="9.5" fill="var(--muted)" fontFamily="var(--mono)">Recall (0 → 1)</text>
    </svg>
  );
}

export function RocCurveChart({
  points,
  emptyLabel = 'No ROC curve points recorded.',
}: {
  points?: Array<{ fpr: number; tpr: number }>;
  emptyLabel?: string;
}) {
  if (!points || !points.length) {
    return <div className="fs-inner-surface muted">{emptyLabel}</div>;
  }
  const w = 480;
  const h = 160;
  const pad = 28;
  const toX = (v: number) => pad + Math.min(1, Math.max(0, v)) * (w - pad * 2);
  const toY = (v: number) => h - pad - Math.min(1, Math.max(0, v)) * (h - pad * 2);
  const path = points.map((p, i) => `${i === 0 ? 'M' : 'L'}${toX(p.fpr).toFixed(1)},${toY(p.tpr).toFixed(1)}`).join(' ');
  return (
    <svg viewBox={`0 0 ${w} ${h}`} style={{ width: '100%', height: 'auto', display: 'block' }} role="img" aria-label="ROC Curve">
      <line x1={pad} x2={w - pad} y1={h - pad} y2={pad} stroke="var(--line)" strokeDasharray="4 4" />
      <path d={path} fill="none" stroke="var(--amber)" strokeWidth="2.2" />
      {points.map((p, i) => (
        <circle key={i} cx={toX(p.fpr)} cy={toY(p.tpr)} r="3" fill="var(--amber)" />
      ))}
      <text x={w / 2} y={h - 6} textAnchor="middle" fontSize="9.5" fill="var(--muted)" fontFamily="var(--mono)">FPR (0 → 1)</text>
    </svg>
  );
}
