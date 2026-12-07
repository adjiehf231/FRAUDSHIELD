'use client';

import { useEffect, useState, type ReactNode } from 'react';
import { SpotlightPalette, type SpotlightItem } from './SpotlightPalette';

export type WorkbenchSection =
  | 'overview'
  | 'scoring'
  | 'transactions'
  | 'replay'
  | 'cases'
  | 'policies'
  | 'explainability'
  | 'network'
  | 'strategy'
  | 'analytics'
  | 'mlops';

interface TerminalShellProps {
  activeSection: WorkbenchSection;
  onSectionChange: (s: WorkbenchSection) => void;
  backendLabel: string;
  children: ReactNode;
}

const NAV_ITEMS: Array<{ id: WorkbenchSection; num: string; label: string }> = [
  { id: 'overview', num: '01', label: 'Command Center' },
  { id: 'transactions', num: '02', label: 'Transactions' },
  { id: 'cases', num: '03', label: 'Cases Workbench' },
  { id: 'replay', num: '04', label: 'Live Replay' },
  { id: 'scoring', num: '05', label: 'Scoring Probe' },
  { id: 'policies', num: '06', label: 'Policies & Quota' },
  { id: 'explainability', num: '07', label: 'Explainable AI' },
  { id: 'network', num: '08', label: 'Network Graph' },
  { id: 'strategy', num: '09', label: 'Strategy Sim' },
  { id: 'analytics', num: '10', label: 'Analytics & ML' },
  { id: 'mlops', num: '11', label: 'MLOps Registry' },
];

export function TerminalShell({
  activeSection,
  onSectionChange,
  backendLabel,
  children,
}: TerminalShellProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');
  const [motion, setMotion] = useState<'auto' | 'full' | 'reduce'>('auto');
  const [spotlightOpen, setSpotlightOpen] = useState(false);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  useEffect(() => {
    document.documentElement.dataset.motion = motion;
  }, [motion]);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setSpotlightOpen((v) => !v);
      }
    }
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, []);

  const spotlightItems: SpotlightItem[] = [
    ...NAV_ITEMS.map((n) => ({
      id: `nav-${n.id}`,
      group: 'Module',
      label: n.label,
      hint: `M${n.num}`,
      onSelect: () => onSectionChange(n.id),
    })),
    {
      id: 'cmd-theme',
      group: 'Command',
      label: `Switch theme to ${theme === 'dark' ? 'Light' : 'Dark'}`,
      hint: 'THEME',
      onSelect: () => setTheme((t) => (t === 'dark' ? 'light' : 'dark')),
    },
    {
      id: 'cmd-motion',
      group: 'Command',
      label: `Cycle Motion mode (current: ${motion})`,
      hint: 'MOTION',
      onSelect: () => setMotion((m) => (m === 'auto' ? 'full' : m === 'full' ? 'reduce' : 'auto')),
    },
  ];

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
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`fs-navlink${activeSection === item.id ? ' is-active' : ''}`}
              onClick={() => onSectionChange(item.id)}
            >
              <span className="mono">{item.num}</span>
              <span className="fs-nav-label">{item.label}</span>
            </button>
          ))}
        </nav>
      </aside>

      <div className="fs-viewport">
        <header className="fs-topbar">
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <span className="eyebrow">CARBON v1.4 · FROSTED BENTO</span>
            <button
              type="button"
              className="fs-omnibar"
              onClick={() => setSpotlightOpen(true)}
              aria-label="Open Spotlight command palette"
            >
              <span>Search modules, replay, cases…</span>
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

      <SpotlightPalette
        open={spotlightOpen}
        items={spotlightItems}
        onClose={() => setSpotlightOpen(false)}
      />
    </div>
  );
}
