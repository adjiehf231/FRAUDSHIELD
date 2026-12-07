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
            <div className="eyebrow">{T('FINANCIAL RISK OPERATIONS', 'OPERASI RISIKO FINANSIAL')}</div>
          </div>
        </div>

        <div>
          <div className="eyebrow">{T('RISK INTELLIGENCE WORKSTATION', 'WORKSTATION INTELIGENSI RISIKO')}</div>
          <h1>{T('Risk intelligence, in focus.', 'Inteligensi risiko, dalam fokus.')}</h1>
          <p className="muted" style={{ marginTop: 14, maxWidth: 520 }}>
            {T(
              'Real-time transaction scoring, alert triage, network analysis, and dual-control case investigation in one precision finance workbench.',
              'Penilaian risiko transaksi real-time, triase peringatan, analisis jaringan, dan investigasi kasus dua-tahap dalam satu meja kerja finansial.',
            )}
          </p>
        </div>

        <div className="fs-miniflow">
          <div>
            <span className="eyebrow">01 · {T('Monitor & Score', 'Pantau & Nilai')}</span>
            <p className="muted" style={{ margin: '6px 0 0', fontSize: 13 }}>
              {T(
                'Calibrated risk scoring, live transaction stream, and automated alert routing.',
                'Skor risiko terkalibrasi, aliran transaksi langsung, dan perutean peringatan otomatis.',
              )}
            </p>
          </div>
          <div>
            <span className="eyebrow">02 · {T('Investigate & Govern', 'Investigasi & Tata Kelola')}</span>
            <p className="muted" style={{ margin: '6px 0 0', fontSize: 13 }}>
              {T(
                'Feature attribution explainability, entity graph, and maker-checker case approval.',
                'Penjelasan kontribusi fitur, graf entitas, dan persetujuan kasus maker-checker.',
              )}
            </p>
          </div>
        </div>

        <small className="mono muted">FraudShield Risk Operations Terminal · PaySim + Sample Scenarios</small>
      </section>

      <section className="fs-entry">
        <div className="fs-entry-inner">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span className="eyebrow">{T('ACCESS TERMINAL', 'TERMINAL AKSES')}</span>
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
            <div className="fs-banner warn">410 SESSION_EXPIRED: {T('Session expired. Start a new workspace session.', 'Sesi kedaluwarsa. Mulai sesi workspace baru.')}</div>
          ) : entryState === 'auth_error' ? (
            <div className="fs-banner bad">401 AUTH_REQUIRED: {T('Invalid or missing authorization token.', 'Token otorisasi tidak valid atau kosong.')}</div>
          ) : entryState === 'admission_cap' ? (
            <div className="fs-banner warn">429 ACTIVE_SESSION_EXISTS: {T('Concurrent session limit reached.', 'Batas sesi konkuren tercapai.')}</div>
          ) : null}

          {errorText ? <div className="fs-banner bad">{errorText}</div> : null}

          <label htmlFor="login-state" style={{ display: 'grid', gap: 4 }}>
            <span className="eyebrow">{T('Access Condition Preview', 'Pratinjau Kondisi Akses')}</span>
            <select
              id="login-state"
              className="fs-select"
              value={entryState}
              onChange={(e) => setEntryState(e.target.value as 'normal' | 'auth_error' | 'admission_cap' | 'expired')}
            >
              <option value="normal">{T('Normal', 'Normal')}</option>
              <option value="auth_error">{T('Unauthorized (401)', 'Tidak Diizinkan (401)')}</option>
              <option value="admission_cap">{T('Session Limit (429)', 'Batas Sesi (429)')}</option>
              <option value="expired">{T('Expired (410)', 'Kedaluwarsa (410)')}</option>
            </select>
          </label>

          <label htmlFor="login-scope" style={{ display: 'grid', gap: 4 }}>
            <span className="eyebrow">{T('Workspace Profile', 'Profil Workspace')}</span>
            <select id="login-scope" className="fs-select" value={scope} onChange={(e) => setScope(e.target.value)}>
              <option value="g0b-default-v1">{T('Standard Risk Desk (Profile A)', 'Meja Risiko Standar (Profil A)')}</option>
              <option value="g0b-shadow-v1">{T('Challenger Evaluation (Profile B)', 'Evaluasi Penantang (Profil B)')}</option>
            </select>
          </label>

          <button
            type="button"
            className="fs-btn primary"
            disabled={busy}
            onClick={() => onStartDemo(scope)}
          >
            {busy ? '…' : T('Enter Workstation', 'Masuk ke Workstation')} →
          </button>

          <button type="button" className="fs-btn sm" onClick={onBypassToReadOnly}>
            {T('Preview workspace (read-only)', 'Pratinjau workspace (baca-saja)')}
          </button>

          <div className="fs-inner-surface muted" style={{ fontSize: 12 }}>
            {T(
              'Isolated analyst workspace. All transaction reviews, alerts, and policy approvals operate in a sandboxed local environment.',
              'Workspace analis terisolasi. Seluruh tinjauan transaksi, peringatan, dan persetujuan kebijakan berjalan di lingkungan lokal terisolasi.',
            )}
          </div>
        </div>
      </section>
    </main>
  );
}
