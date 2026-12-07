'use client';

import { useState } from 'react';

export interface DagStage {
  id: string;
  code: string;
  title: string;
  status: 'ok' | 'info' | 'warn';
  detail: string;
}

export function DagPipeline({ stages, label }: { stages: DagStage[]; label: string }) {
  const [selected, setSelected] = useState(0);
  const active = stages[selected] || stages[0];
  return (
    <div style={{ display: 'grid', gap: 10 }}>
      <div className="fs-dag" role="group" aria-label={label}>
        {stages.map((st, idx) => (
          <button
            key={st.id}
            type="button"
            className={`fs-dag-node${idx === selected ? ' is-active' : ''}`}
            onClick={() => setSelected(idx)}
          >
            <span className="eyebrow">{st.code}</span>
            <strong style={{ fontSize: 12 }}>{st.title}</strong>
          </button>
        ))}
      </div>
      {active ? (
        <div className="fs-inner-surface" style={{ fontSize: 12 }}>
          <strong className="mono">{active.code} · {active.title}:</strong>{' '}
          <span className="muted">{active.detail}</span>
        </div>
      ) : null}
    </div>
  );
}
