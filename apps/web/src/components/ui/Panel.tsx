import type { ReactNode } from 'react';

interface PanelProps {
  title: string;
  subtitle?: string;
  actions?: ReactNode;
  span?: 4 | 5 | 7 | 8 | 12;
  children: ReactNode;
}

export function Panel({ title, subtitle, actions, span = 12, children }: PanelProps) {
  return (
    <section className={`fs-panel span-${span}`}>
      <header className="fs-panel-head">
        <div>
          <h2>{title}</h2>
          {subtitle ? <div className="fs-panel-sub">{subtitle}</div> : null}
        </div>
        {actions ? <div>{actions}</div> : null}
      </header>
      <div className="fs-panel-body">{children}</div>
    </section>
  );
}
