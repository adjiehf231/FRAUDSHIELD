'use client';

import { useEffect, useState, type ReactNode } from 'react';

interface TerminalShellProps {
  activeSection: 'overview' | 'scoring' | 'transactions';
  onSectionChange: (s: 'overview' | 'scoring' | 'transactions') => void;
  backendLabel: string;
  children: ReactNode;
}

export function TerminalShell({
  activeSection,
  onSectionChange,
  backendLabel,
  children,
}: TerminalShellProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');
  const [motion, setMotion] = useState<'auto' | 'full' | 'reduce'>('auto');

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  useEffect(() => {
    document.documentElement.dataset.motion = motion;
  }, [motion]);

  return (
    <div className={`fs-shell${collapsed ? ' is-collapsed' : ''}`}>
      <aside className="fs-sidebar" aria-label="Primary navigation">
        <div className="fs-sidebar-head">
          <div className="fs-brand">
            <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
              <path
                d="M12 2L4 5.5v6.2c0 5.1 3.4 9.7 8 10.8 4.6-1.1 8-5.7 8-10.8V5.5L12 2z"
                fill="none"
                stroke="var(--link)"
                strokeWidth="1.8"
              />
              <path d="M9 12l2 2 4-4" fill="none" stroke="var(--green)" strokeWidth="1.8" />
            </svg>
            <div className="fs-brand-text">
              FraudShield
              <small>PRECISION FINANCE</small>
            </div>
          </div>
          <button
            type="button"
            className="fs-btn sm"
            onClick={() => setCollapsed((v) => !v)}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? '→' : '←'}
          </button>
        </div>
        <nav className="fs-navscroll">
          <button
            type="button"
            className={`fs-navlink${activeSection === 'overview' ? ' is-active' : ''}`}
            onClick={() => onSectionChange('overview')}
          >
            <span className="mono">01</span>
            <span className="fs-nav-label">Command Center</span>
          </button>
          <button
            type="button"
            className={`fs-navlink${activeSection === 'scoring' ? ' is-active' : ''}`}
            onClick={() => onSectionChange('scoring')}
          >
            <span className="mono">02</span>
            <span className="fs-nav-label">Live Scoring Probe</span>
          </button>
          <button
            type="button"
            className={`fs-navlink${activeSection === 'transactions' ? ' is-active' : ''}`}
            onClick={() => onSectionChange('transactions')}
          >
            <span className="mono">03</span>
            <span className="fs-nav-label">Transactions Ledger</span>
          </button>
        </nav>
      </aside>

      <div className="fs-viewport">
        <header className="fs-topbar">
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <span className="eyebrow">CARBON v1.4 · FROSTED BENTO</span>
            <button
              type="button"
              className="fs-omnibar"
              onClick={() => onSectionChange('scoring')}
              aria-label="Jump to Live Scoring Probe"
            >
              <span>Jump to scoring probe or transactions…</span>
              <kbd>⌘K</kbd>
            </button>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <button
              type="button"
              className="fs-btn sm"
              onClick={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
            >
              {theme === 'dark' ? 'Light' : 'Dark'}
            </button>
          </div>
        </header>

        <main className="fs-main" id="main" tabIndex={-1}>
          {children}
        </main>
      </div>

      <footer className="fs-footer-hud">
        <span>FRAUDSHIELD_WEB · {backendLabel}</span>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span>Motion:</span>
          {(['auto', 'full', 'reduce'] as const).map((m) => (
            <button
              key={m}
              type="button"
              className={`fs-btn sm${motion === m ? ' primary' : ''}`}
              onClick={() => setMotion(m)}
            >
              {m}
            </button>
          ))}
        </div>
      </footer>
    </div>
  );
}
