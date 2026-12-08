'use client';

import type { LangCode } from '../ui/TerminalShell';

export function LoginGate({
  lang,
  onLangChange,
  theme,
  onToggleTheme,
  onStartDemo,
  busy,
  errorText,
}: {
  lang: LangCode;
  onLangChange: (l: LangCode) => void;
  theme: 'dark' | 'light';
  onToggleTheme: () => void;
  onStartDemo: (scopeProfile?: string) => void;
  busy: boolean;
  errorText: string | null;
}) {
  const T = (en: string, id: string) => (lang === 'id' ? id : en);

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
              <button
                type="button"
                className="fs-btn sm"
                onClick={onToggleTheme}
                aria-label={T('Toggle color theme', 'Ganti tema warna')}
              >
                {theme === 'dark' ? `☀ ${T('Light', 'Terang')}` : `☾ ${T('Dark', 'Gelap')}`}
              </button>
              <button type="button" className="fs-btn sm" onClick={() => onLangChange(lang === 'en' ? 'id' : 'en')}>
                {lang.toUpperCase()}
              </button>
            </div>
          </div>

          <h2 style={{ margin: 0, font: '650 20px/1.2 var(--heading)' }}>
            {T('Enter the workstation', 'Masuk ke workstation')}
          </h2>

          {errorText ? <div className="fs-banner bad">{errorText}</div> : null}

          <button
            type="button"
            className="fs-btn primary"
            style={{ minHeight: 42, width: '100%' }}
            disabled={busy}
            onClick={() => onStartDemo('g0b-default-v1')}
          >
            {busy ? '…' : T('Login to Workstation', 'Masuk ke Workstation')} →
          </button>
        </div>
      </section>
    </main>
  );
}
