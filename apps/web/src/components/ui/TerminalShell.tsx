'use client';

import { useEffect, useState, type ReactNode } from 'react';
import { SelectPopover } from './SelectPopover';
import { SpotlightPalette, type SpotlightItem } from './SpotlightPalette';

export type WorkbenchSection =
  | 'overview'
  | 'transactions'
  | 'alerts'
  | 'cases'
  | 'live'
  | 'network'
  | 'engine'
  | 'explainability'
  | 'policies'
  | 'strategy'
  | 'analytics'
  | 'ml-lab'
  | 'data'
  | 'models'
  | 'access'
  | 'system'
  | 'about';

export type PreviewRole = 'D' | 'F' | 'R' | 'E' | 'A' | 'V';
export type ViewStateMode = 'normal' | 'loading' | 'error' | 'stale';
export type LangCode = 'en' | 'id';

interface NavEntry {
  id: WorkbenchSection;
  num: string;
  en: string;
  idLabel: string;
  icon: string;
}

const NAV_GROUPS: Array<{ titleEn: string; titleId: string; code: string; items: NavEntry[] }> = [
  {
    titleEn: 'Core workspace',
    titleId: 'Ruang kerja inti',
    code: '01',
    items: [
      { id: 'overview', num: '01', en: 'Overview', idLabel: 'Ringkasan', icon: 'grid' },
      { id: 'transactions', num: '02', en: 'Transactions', idLabel: 'Transaksi', icon: 'table' },
      { id: 'alerts', num: '03', en: 'Alerts', idLabel: 'Peringatan', icon: 'bell' },
      { id: 'cases', num: '04', en: 'Cases', idLabel: 'Kasus', icon: 'folder' },
      { id: 'live', num: '05', en: 'Live', idLabel: 'Pemantauan', icon: 'pulse' },
      { id: 'network', num: '06', en: 'Network', idLabel: 'Jaringan', icon: 'network' },
    ],
  },
  {
    titleEn: 'Intelligence & policy',
    titleId: 'Inteligensi & kebijakan',
    code: '02',
    items: [
      { id: 'engine', num: '07', en: 'Decision engine', idLabel: 'Mesin keputusan', icon: 'cpu' },
      { id: 'explainability', num: '08', en: 'Explainable AI', idLabel: 'Penjelasan AI', icon: 'bars' },
      { id: 'policies', num: '09', en: 'Policies', idLabel: 'Kebijakan', icon: 'rules' },
      { id: 'strategy', num: '10', en: 'Strategy', idLabel: 'Strategi', icon: 'sliders' },
      { id: 'analytics', num: '11', en: 'Analytics', idLabel: 'Analitik', icon: 'chart' },
    ],
  },
  {
    titleEn: 'Engineering',
    titleId: 'Rekayasa',
    code: '03',
    items: [
      { id: 'ml-lab', num: '12', en: 'ML laboratory', idLabel: 'Lab ML', icon: 'flask' },
      { id: 'data', num: '13', en: 'Data quality', idLabel: 'Kualitas data', icon: 'database' },
      { id: 'models', num: '14', en: 'Model registry', idLabel: 'Registri model', icon: 'layers' },
    ],
  },
  {
    titleEn: 'Admin & project',
    titleId: 'Administrasi & proyek',
    code: '04',
    items: [
      { id: 'access', num: '15', en: 'Access & roles', idLabel: 'Akses & peran', icon: 'shield' },
      { id: 'system', num: '16', en: 'System & audit', idLabel: 'Sistem & audit', icon: 'terminal' },
      { id: 'about', num: '17', en: 'About', idLabel: 'Tentang', icon: 'info' },
    ],
  },
];

function NavIcon({ name }: { name: string }) {
  const paths: Record<string, string> = {
    grid: 'M3 3h7v7H3zm11 0h7v7h-7zM3 14h7v7H3zm11 0h7v7h-7z',
    table: 'M3 5h18v14H3zM3 10h18M9 10v9',
    bell: 'M18 8a6 6 0 10-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.7 21a2 2 0 01-3.4 0',
    folder: 'M3 6h6l2 2h10v11H3z',
    pulse: 'M3 12h4l3-7 4 14 3-7h4',
    network: 'M6 6h4v4H6zm8 8h4v4h-4zm0-8h4v4h-4zM10 8h4M8 10v4l6 2',
    cpu: 'M7 7h10v10H7zM9 3v4m6-4v4m-6 10v4m6-4v4M3 9h4m-4 6h4m10-6h4m-4 6h4',
    bars: 'M4 20V10m6 10V4m6 16v-8m4 8H2',
    rules: 'M4 6h16M4 12h10M4 18h14',
    sliders: 'M4 7h16M4 17h16M9 4v6M15 14v6',
    chart: 'M3 17l6-6 4 4 8-8',
    flask: 'M9 3h6m-5 0v5l-5 9a2 2 0 001.7 3h10.6a2 2 0 001.7-3l-5-9V3',
    database: 'M4 6c0 1.7 3.6 3 8 3s8-1.3 8-3-3.6-3-8-3-8 1.3-8 3zm0 0v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6',
    layers: 'M12 3l9 4.5-9 4.5-9-4.5L12 3zm0 9l9 4.5-9 4.5-9-4.5',
    shield: 'M12 3l7 3v5c0 4.5-3 8.5-7 10-4-1.5-7-5.5-7-10V6l7-3z',
    terminal: 'M4 6h16v12H4zM8 10l3 2-3 2m4 0h4',
    info: 'M12 12v5m0-9h.01M12 21a9 9 0 110-18 9 9 0 010 18z',
  };
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={{ flex: 'none' }}>
      <path d={paths[name] || paths.info} />
    </svg>
  );
}

interface TerminalShellProps {
  activeSection: WorkbenchSection;
  onSectionChange: (s: WorkbenchSection) => void;
  lang: LangCode;
  onLangChange: (l: LangCode) => void;
  role: PreviewRole;
  onRoleChange: (r: PreviewRole) => void;
  viewState: ViewStateMode;
  onViewStateChange: (v: ViewStateMode) => void;
  backendLabel: string;
  children: ReactNode;
}

export function TerminalShell({
  activeSection,
  onSectionChange,
  lang,
  onLangChange,
  role,
  onRoleChange,
  viewState,
  onViewStateChange,
  backendLabel,
  children,
}: TerminalShellProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');
  const [motion, setMotion] = useState<'auto' | 'full' | 'reduce'>('auto');
  const [spotlightOpen, setSpotlightOpen] = useState(false);

  const T = (en: string, id: string) => (lang === 'id' ? id : en);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  useEffect(() => {
    document.documentElement.dataset.motion = motion;
  }, [motion]);

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setSpotlightOpen((v) => !v);
      } else if (e.key === '[' && !(e.target as HTMLElement)?.matches?.('input,textarea')) {
        setCollapsed((v) => !v);
      }
    }
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, []);

  const allItems = NAV_GROUPS.flatMap((g) => g.items);
  const currentMod = allItems.find((i) => i.id === activeSection) || allItems[0];

  const spotlightItems: SpotlightItem[] = [
    ...allItems.map((n) => ({
      id: `nav-${n.id}`,
      group: T('Module', 'Modul'),
      label: T(n.en, n.idLabel),
      hint: `M${n.num}`,
      onSelect: () => onSectionChange(n.id),
    })),
    {
      id: 'cmd-theme',
      group: T('Command', 'Perintah'),
      label: T(`Switch theme (${theme === 'dark' ? 'Light' : 'Dark'})`, `Ganti tema (${theme === 'dark' ? 'Terang' : 'Gelap'})`),
      hint: 'THEME',
      onSelect: () => setTheme((t) => (t === 'dark' ? 'light' : 'dark')),
    },
    {
      id: 'cmd-lang',
      group: T('Command', 'Perintah'),
      label: T('Switch language (EN / ID)', 'Ganti bahasa (EN / ID)'),
      hint: lang.toUpperCase(),
      onSelect: () => onLangChange(lang === 'en' ? 'id' : 'en'),
    },
  ];

  return (
    <div className={`fs-shell${collapsed ? ' is-collapsed' : ''}`}>
      <div
        className={`fs-drawer-backdrop${mobileNavOpen ? ' is-open' : ''}`}
        onClick={() => setMobileNavOpen(false)}
        aria-hidden="true"
      />
      <aside className={`fs-sidebar${mobileNavOpen ? ' is-mobile-open' : ''}`} aria-label={T('Primary navigation', 'Navigasi utama')}>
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
            aria-label={collapsed ? T('Expand sidebar', 'Buka sidebar') : T('Collapse sidebar', 'Lipat sidebar')}
          >
            {collapsed ? '→' : '←'}
          </button>
        </div>

        <nav className="fs-navscroll">
          {NAV_GROUPS.map((grp) => (
            <div key={grp.code} className="fs-nav-group">
              <div className="fs-nav-group-label">
                <span>{T(grp.titleEn, grp.titleId)}</span>
                <span>{grp.code}</span>
              </div>
              {grp.items.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className={`fs-navlink${activeSection === item.id ? ' is-active' : ''}`}
                  onClick={() => {
                    onSectionChange(item.id);
                    setMobileNavOpen(false);
                  }}
                >
                  <NavIcon name={item.icon} />
                  <span className="fs-nav-label">{T(item.en, item.idLabel)}</span>
                  <span className="fs-modnum">{item.num}</span>
                </button>
              ))}
            </div>
          ))}
        </nav>

        <div className="fs-sidebar-foot">
          <div className="fs-modebox">
            <strong className="mono" style={{ color: 'var(--link)' }}>
              {role} · {T('Risk Terminal', 'Terminal Risiko')}
            </strong>
            <span className="muted">
              {T('Active Environment · Local', 'Lingkungan Aktif · Lokal')}
            </span>
          </div>
        </div>
      </aside>

      <div className="fs-viewport">
        <header className="fs-topbar">
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, minWidth: 0 }}>
            <button
              type="button"
              className="fs-btn sm fs-mobile-menu-btn"
              onClick={() => setMobileNavOpen((v) => !v)}
              aria-label={T('Toggle navigation menu', 'Buka/tutup menu navigasi')}
            >
              ☰
            </button>
            <span className="eyebrow" style={{ whiteSpace: 'nowrap' }}>
              FS / {T(currentMod.en, currentMod.idLabel)} · {currentMod.num}
            </span>
            <button
              type="button"
              className="fs-omnibar"
              onClick={() => setSpotlightOpen(true)}
              aria-label={T('Open Spotlight command palette', 'Buka palet perintah Spotlight')}
            >
              <span>{T('Search TX, cases, modules…', 'Cari TX, kasus, modul…')}</span>
              <kbd>⌘K</kbd>
            </button>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <button
              type="button"
              className="fs-btn sm"
              onClick={() => onLangChange(lang === 'en' ? 'id' : 'en')}
              aria-label={T('Switch language', 'Ganti bahasa')}
            >
              {lang.toUpperCase()}
            </button>
            <button
              type="button"
              className="fs-btn sm"
              onClick={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
            >
              {theme === 'dark' ? T('Light', 'Terang') : T('Dark', 'Gelap')}
            </button>
          </div>
        </header>

        <main className="fs-main" id="main" tabIndex={-1}>
          {children}
        </main>
      </div>

      <footer className="fs-footer-hud">
        <span>FraudShield · {backendLabel}</span>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
          <span>{T('Role', 'Peran')}</span>
          <SelectPopover
            id="hud-role"
            label={T('Role preview', 'Pratinjau peran')}
            value={role}
            onChange={(v) => onRoleChange(v as PreviewRole)}
            options={[
              { value: 'D', label: 'D · Demo' },
              { value: 'F', label: T('F · Analyst', 'F · Analis') },
              { value: 'R', label: T('R · Manager', 'R · Manajer') },
              { value: 'E', label: T('E · ML Eng', 'E · ML Eng') },
              { value: 'A', label: 'A · Admin' },
              { value: 'V', label: T('V · Auditor', 'V · Auditor') },
            ]}
          />
          <span>{T('State', 'Status')}</span>
          <SelectPopover
            id="hud-state"
            label={T('View state', 'Status tampilan')}
            value={viewState}
            onChange={(v) => onViewStateChange(v as ViewStateMode)}
            options={[
              { value: 'normal', label: 'Normal' },
              { value: 'loading', label: T('Loading', 'Memuat') },
              { value: 'error', label: T('Error 503', 'Galat 503') },
              { value: 'stale', label: T('Stale', 'Basi') },
            ]}
          />
          <span>{T('Motion', 'Gerakan')}</span>
          <SelectPopover
            id="hud-motion"
            label={T('Motion mode', 'Mode gerakan')}
            value={motion}
            onChange={(v) => setMotion(v as 'auto' | 'full' | 'reduce')}
            options={[
              { value: 'auto', label: T('Auto', 'Otomatis') },
              { value: 'full', label: T('Full', 'Penuh') },
              { value: 'reduce', label: T('Reduced', 'Kurangi') },
            ]}
          />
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
