'use client';

import { useState } from 'react';
import type { LangCode } from '../ui/TerminalShell';

export function LoginGate({
  lang,
  onLangChange,
  onStartDemo,
  onBypassToReadOnly,
  busy,
  errorText,
}: {
  lang: LangCode;
  onLangChange: (l: LangCode) => void;
  onStartDemo: (scopeProfile: string) => void;
  onBypassToReadOnly: () => void;
  busy: boolean;
  errorText: string | null;
}) {
  const [entryState, setEntryState] = useState<'normal' | 'auth_error' | 'admission_cap' | 'expired'>('normal');
  const [scope, setScope] = useState('g0b-default-v1');
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');

  const T = (en: string, id: string) => (lang === 'id' ? id : en);

  function toggleTheme() {
    const next = theme === 'dark' ? 'light' : 'dark';
    setTheme(next);
    document.documentElement.dataset.theme = next;
  }

  return (
    <main id="main" className="fs-login" tabIndex={-1}>
      <section className="fs-intro">
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 2L4 5.5v6.2c0 5.1 3.4 9.7 8 10.8 4.6-1.1 8-5.7 8-10.8V5.5L12 2z" fill="none" stroke="var(--link)" strokeWidth="1.8" />
            <path d="M9 12l2 2 4-4" fill="none" stroke="var(--green)" strokeWidth="1.8" />
          </svg>
          <div>
            <strong style={{ font: '700 15px/1.1 var(--heading)' }}>FraudShield</strong>
            <div className="eyebrow">PRECISION FINANCE WORKBENCH</div>
          </div>
        </div>

        <div>
          <div className="eyebrow">CARBON PRECISION WORKSTATION / {T('LOCAL TERMINAL', 'TERMINAL LOKAL')}</div>
          <h1>{T('Risk intelligence, in focus.', 'Inteligensi risiko, dalam fokus.')}</h1>
          <p className="muted" style={{ marginTop: 14, maxWidth: 520 }}>
            {T(
              'Financial operations and evidence-led investigation. Wired to local FastAPI + PostgreSQL 16 with RLS scoping.',
              'Operasi finansial dan investigasi berbasis bukti. Terhubung ke FastAPI + PostgreSQL 16 lokal dengan cakupan RLS.',
            )}
          </p>
        </div>

        <div className="fs-miniflow">
          <div>
            <span className="eyebrow">01 · {T('Monitor', 'Pantau')}</span>
            <p className="muted" style={{ margin: '6px 0 0', fontSize: 13 }}>
              {T(
                'Bounded replay, calibrated risk gauge, and deterministic decision trace.',
                'Replay terbatas, pengukur risiko terkalibrasi, dan jejak keputusan deterministik.',
              )}
            </p>
          </div>
          <div>
            <span className="eyebrow">02 · {T('Investigate', 'Investigasi')}</span>
            <p className="muted" style={{ margin: '6px 0 0', fontSize: 13 }}>
              {T(
                'Evidence ledger, SHAP waterfall, and distinct maker-checker governance.',
                'Buku besar bukti, waterfall SHAP, dan tata kelola maker-checker terpisah.',
              )}
            </p>
          </div>
        </div>

        <small className="mono muted">FS-BP-001 R03 · UX-FS-001 · CARBON v1.4 FROSTED BENTO</small>
      </section>

      <section className="fs-entry">
        <div className="fs-entry-inner">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span className="eyebrow">FS / TERMINAL GATE</span>
            <div style={{ display: 'flex', gap: 6 }}>
              <button type="button" className="fs-btn sm" onClick={toggleTheme}>
                {theme === 'dark' ? T('Light', 'Terang') : T('Dark', 'Gelap')}
              </button>
              <button type="button" className="fs-btn sm" onClick={() => onLangChange(lang === 'en' ? 'id' : 'en')}>
                {lang.toUpperCase()}
              </button>
            </div>
          </div>

          <h2 style={{ margin: 0, font: '650 20px/1.2 var(--heading)' }}>
            {T('Enter the workstation', 'Masuk ke workstation')}
          </h2>

          {entryState === 'expired' ? (
            <div className="fs-banner warn">410 SESSION_EXPIRED: {T('Start a new scoped demo session.', 'Mulai sesi demo tercakup yang baru.')}</div>
          ) : entryState === 'auth_error' ? (
            <div className="fs-banner bad">401 AUTH_REQUIRED: {T('Simulated missing/invalid JWT signature.', 'Simulasi tanda tangan JWT tidak valid/kosong.')}</div>
          ) : entryState === 'admission_cap' ? (
            <div className="fs-banner warn">429 ACTIVE_SESSION_EXISTS: {T('Simulated concurrent session cap.', 'Simulasi batas sesi konkuren.')}</div>
          ) : null}

          {errorText ? <div className="fs-banner bad">{errorText}</div> : null}

          <label htmlFor="login-state" style={{ display: 'grid', gap: 4 }}>
            <span className="eyebrow">{T('Entry state preview', 'Pratinjau status masuk')}</span>
            <select
              id="login-state"
              className="fs-select"
              value={entryState}
              onChange={(e) => setEntryState(e.target.value as 'normal' | 'auth_error' | 'admission_cap' | 'expired')}
            >
              <option value="normal">{T('Normal', 'Normal')}</option>
              <option value="auth_error">{T('Auth error (401)', 'Galat autentikasi (401)')}</option>
              <option value="admission_cap">{T('Admission cap (429)', 'Batas sesi (429)')}</option>
              <option value="expired">{T('Expired (410)', 'Kedaluwarsa (410)')}</option>
            </select>
          </label>

          <label htmlFor="login-scope" style={{ display: 'grid', gap: 4 }}>
            <span className="eyebrow">{T('Scoped profile', 'Profil cakupan')}</span>
            <select id="login-scope" className="fs-select" value={scope} onChange={(e) => setScope(e.target.value)}>
              <option value="g0b-default-v1">{T('Scope A (g0b-default-v1)', 'Cakupan A (g0b-default-v1)')}</option>
              <option value="g0b-shadow-v1">{T('Scope B (g0b-shadow-v1)', 'Cakupan B (g0b-shadow-v1)')}</option>
            </select>
          </label>

          <button
            type="button"
            className="fs-btn primary"
            disabled={busy}
            onClick={() => onStartDemo(scope)}
          >
            {busy ? '…' : T('Start local demo', 'Mulai demo lokal')} →
          </button>

          <button type="button" className="fs-btn sm" onClick={onBypassToReadOnly}>
            {T('Preview workspace without session (read-only)', 'Pratinjau workspace tanpa sesi (baca-saja)')}
          </button>

          <div className="fs-inner-surface muted" style={{ fontSize: 12 }}>
            {T(
              'Fail-closed local gate: /api/local-session issues an RLS-scoped JWT only when FS_RUNTIME_MODE=LOCAL.',
              'Gate lokal fail-closed: /api/local-session menerbitkan JWT tercakup RLS hanya saat FS_RUNTIME_MODE=LOCAL.',
            )}
          </div>
        </div>
      </section>
    </main>
  );
}
