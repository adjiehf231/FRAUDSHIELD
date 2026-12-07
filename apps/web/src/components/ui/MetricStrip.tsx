export interface MetricItem {
  label: string;
  value: string;
  note?: string;
  tone?: 'default' | 'good' | 'warn' | 'bad';
}

export function MetricStrip({ items }: { items: MetricItem[] }) {
  return (
    <div className="fs-metricstrip" role="region" aria-label="Key telemetry metrics">
      {items.map((m) => (
        <div key={m.label} className="fs-metric">
          <span className="eyebrow">{m.label}</span>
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
          {m.note ? <small>{m.note}</small> : null}
        </div>
      ))}
    </div>
  );
}
