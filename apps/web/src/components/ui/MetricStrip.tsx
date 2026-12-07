import { Sparkline } from './Charts';

export interface MetricItem {
  label: string;
  value: string;
  note?: string;
  tone?: 'default' | 'good' | 'warn' | 'bad';
  spark?: number[];
}

export function MetricStrip({ items }: { items: MetricItem[] }) {
  return (
    <div className="fs-metricstrip" role="region" aria-label="Key telemetry metrics">
      {items.map((m) => (
        <div key={m.label} className="fs-metric">
          <span className="eyebrow">{m.label}</span>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
            <strong
              style={
                m.tone === 'bad'
                  ? { color: 'var(--red)' }
                  : m.tone === 'warn'
                    ? { color: 'var(--amber)' }
                    : m.tone === 'good'
                      ? { color: 'var(--green)' }
                      : undefined
              }
            >
              {m.value}
            </strong>
            {m.spark && m.spark.length > 1 ? (
              <Sparkline values={m.spark} tone={m.tone === 'default' ? 'link' : m.tone} />
            ) : null}
          </div>
          {m.note ? <small>{m.note}</small> : null}
        </div>
      ))}
    </div>
  );
}
