'use client';

import { useState } from 'react';

type UmlTab = 'sequence' | 'activity' | 'state';

export function UmlDiagrams({ T }: { T: (en: string, id: string) => string }) {
  const [tab, setTab] = useState<UmlTab>('sequence');

  return (
    <div style={{ display: 'grid', gap: 12 }}>
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        <button type="button" className={`fs-btn sm${tab === 'sequence' ? ' primary' : ''}`} onClick={() => setTab('sequence')}>
          {T('1. UML Sequence (Business Flow)', '1. UML Sequence (Alur Bisnis)')}
        </button>
        <button type="button" className={`fs-btn sm${tab === 'activity' ? ' primary' : ''}`} onClick={() => setTab('activity')}>
          {T('2. UML Activity (Decision Tree)', '2. UML Activity (Alur Keputusan)')}
        </button>
        <button type="button" className={`fs-btn sm${tab === 'state' ? ' primary' : ''}`} onClick={() => setTab('state')}>
          {T('3. UML State Machine (Governance)', '3. UML State Machine (Tata Kelola)')}
        </button>
      </div>

      {tab === 'sequence' ? (
        <div className="fs-inner-surface" style={{ display: 'grid', gap: 10 }}>
          <svg viewBox="0 0 760 280" style={{ width: '100%', height: 'auto', display: 'block' }} role="img" aria-label="UML Sequence Diagram">
            <defs>
              <marker id="uml-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--link)" />
              </marker>
              <marker id="uml-arrow-ret" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--green)" />
              </marker>
            </defs>
            {[
              { x: 75, title: T('Channel / TX', 'Kanal / TX') },
              { x: 225, title: T('Risk Engine', 'Mesin Risiko') },
              { x: 375, title: T('Policy & Alert', 'Kebijakan & Alert') },
              { x: 525, title: T('Analyst (Maker)', 'Analis (Maker)') },
              { x: 675, title: T('Manager (Checker)', 'Manajer (Checker)') },
            ].map((actor) => (
              <g key={actor.x}>
                <rect x={actor.x - 62} y="10" width="124" height="30" rx="6" fill="var(--surface)" stroke="var(--glass-rim)" />
                <text x={actor.x} y="29" textAnchor="middle" fontSize="10.5" fontWeight="600" fill="var(--text)" fontFamily="var(--mono)">
                  {actor.title}
                </text>
                <line x1={actor.x} y1="40" x2={actor.x} y2="262" stroke="var(--line-strong)" strokeDasharray="4 4" />
              </g>
            ))}

            {/* 1. Submit TX */}
            <line x1="75" y1="68" x2="221" y2="68" stroke="var(--link)" strokeWidth="1.6" markerEnd="url(#uml-arrow)" />
            <text x="148" y="61" textAnchor="middle" fontSize="9.5" fill="var(--text)" fontFamily="var(--mono)">1. {T('Submit TX (amount, 24h)', 'Kirim TX (nominal, 24j)')}</text>

            {/* 2. Score & SHAP */}
            <line x1="225" y1="102" x2="371" y2="102" stroke="var(--link)" strokeWidth="1.6" markerEnd="url(#uml-arrow)" />
            <text x="298" y="95" textAnchor="middle" fontSize="9.5" fill="var(--text)" fontFamily="var(--mono)">2. {T('Score (0–100) + SHAP', 'Skor (0–100) + SHAP')}</text>

            {/* 3. Policy Action */}
            <line x1="375" y1="136" x2="229" y2="136" stroke="var(--green)" strokeWidth="1.5" strokeDasharray="4 3" markerEnd="url(#uml-arrow-ret)" />
            <text x="302" y="129" textAnchor="middle" fontSize="9.5" fill="var(--green)" fontFamily="var(--mono)">3. APPROVE / REVIEW / DECLINE</text>

            {/* 4. Trigger Alert if HIGH/CRITICAL */}
            <line x1="375" y1="170" x2="521" y2="170" stroke="var(--link)" strokeWidth="1.6" markerEnd="url(#uml-arrow)" />
            <text x="448" y="163" textAnchor="middle" fontSize="9.5" fill="var(--amber)" fontFamily="var(--mono)">4. {T('HIGH/CRIT Alert', 'Alert TINGGI/KRIT')}</text>

            {/* 5. Open Case */}
            <line x1="525" y1="204" x2="671" y2="204" stroke="var(--link)" strokeWidth="1.6" markerEnd="url(#uml-arrow)" />
            <text x="598" y="197" textAnchor="middle" fontSize="9.5" fill="var(--text)" fontFamily="var(--mono)">5. {T('Submit Case + Notes', 'Ajukan Kasus + Bukti')}</text>

            {/* 6. Dual Control Sign-Off */}
            <line x1="675" y1="238" x2="529" y2="238" stroke="var(--green)" strokeWidth="1.5" strokeDasharray="4 3" markerEnd="url(#uml-arrow-ret)" />
            <text x="602" y="231" textAnchor="middle" fontSize="9.5" fill="var(--green)" fontFamily="var(--mono)">6. {T('Approve / Return', 'Setujui / Kembalikan')}</text>
          </svg>
          <div className="muted" style={{ fontSize: 12 }}>
            {T(
              'Every transaction is scored in real time; low-risk traffic is auto-approved while high-risk alerts enter dual-control analyst/manager review.',
              'Setiap transaksi dinilai secara real-time; transaksi risiko rendah disetujui otomatis sementara peringatan risiko tinggi masuk tinjauan kontrol ganda analis/manajer.',
            )}
          </div>
        </div>
      ) : tab === 'activity' ? (
        <div className="fs-inner-surface" style={{ display: 'grid', gap: 10 }}>
          <svg viewBox="0 0 760 220" style={{ width: '100%', height: 'auto', display: 'block' }} role="img" aria-label="UML Activity Diagram">
            <defs>
              <marker id="act-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--muted)" />
              </marker>
            </defs>
            <circle cx="34" cy="110" r="10" fill="var(--link)" />
            <line x1="44" y1="110" x2="78" y2="110" stroke="var(--muted)" strokeWidth="1.5" markerEnd="url(#act-arrow)" />

            <rect x="80" y="88" width="125" height="44" rx="8" fill="var(--surface)" stroke="var(--glass-rim)" />
            <text x="142" y="107" textAnchor="middle" fontSize="10" fontWeight="600" fill="var(--text)" fontFamily="var(--mono)">{T('Validate Input', 'Validasi Input')}</text>
            <text x="142" y="122" textAnchor="middle" fontSize="9" fill="var(--muted)" fontFamily="var(--mono)">{T('amount >= 0', 'nominal >= 0')}</text>

            <line x1="205" y1="110" x2="245" y2="110" stroke="var(--muted)" strokeWidth="1.5" markerEnd="url(#act-arrow)" />

            <rect x="247" y="88" width="135" height="44" rx="8" fill="var(--surface)" stroke="var(--link)" />
            <text x="314" y="107" textAnchor="middle" fontSize="10" fontWeight="600" fill="var(--link)" fontFamily="var(--mono)">{T('XGBoost Score', 'Skor XGBoost')}</text>
            <text x="314" y="122" textAnchor="middle" fontSize="9" fill="var(--muted)" fontFamily="var(--mono)">0 – 100 + SHAP</text>

            {/* 4 Branches */}
            <line x1="382" y1="110" x2="430" y2="34" stroke="var(--green)" strokeWidth="1.5" markerEnd="url(#act-arrow)" />
            <line x1="382" y1="110" x2="430" y2="85" stroke="var(--link)" strokeWidth="1.5" markerEnd="url(#act-arrow)" />
            <line x1="382" y1="110" x2="430" y2="136" stroke="var(--amber)" strokeWidth="1.5" markerEnd="url(#act-arrow)" />
            <line x1="382" y1="110" x2="430" y2="187" stroke="var(--red)" strokeWidth="1.5" markerEnd="url(#act-arrow)" />

            <rect x="432" y="14" width="160" height="36" rx="8" fill="var(--surface)" stroke="var(--green)" />
            <text x="512" y="36" textAnchor="middle" fontSize="10" fill="var(--green)" fontFamily="var(--mono)">&lt;30 LOW → APPROVE</text>

            <rect x="432" y="65" width="160" height="36" rx="8" fill="var(--surface)" stroke="var(--link)" />
            <text x="512" y="87" textAnchor="middle" fontSize="10" fill="var(--link)" fontFamily="var(--mono)">30–59 MED → VERIFY</text>

            <rect x="432" y="116" width="160" height="36" rx="8" fill="var(--surface)" stroke="var(--amber)" />
            <text x="512" y="138" textAnchor="middle" fontSize="10" fill="var(--amber)" fontFamily="var(--mono)">60–89 HIGH → REVIEW</text>

            <rect x="432" y="167" width="160" height="36" rx="8" fill="var(--surface)" stroke="var(--red)" />
            <text x="512" y="189" textAnchor="middle" fontSize="10" fill="var(--red)" fontFamily="var(--mono)">90+ CRIT → DECLINE</text>

            <line x1="592" y1="134" x2="624" y2="134" stroke="var(--amber)" strokeWidth="1.5" markerEnd="url(#act-arrow)" />
            <line x1="592" y1="185" x2="624" y2="144" stroke="var(--red)" strokeWidth="1.5" markerEnd="url(#act-arrow)" />

            <rect x="626" y="110" width="120" height="48" rx="8" fill="var(--surface)" stroke="var(--amber)" />
            <text x="686" y="131" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="var(--text)" fontFamily="var(--mono)">{T('Alert & Case', 'Alert & Kasus')}</text>
            <text x="686" y="146" textAnchor="middle" fontSize="9" fill="var(--muted)" fontFamily="var(--mono)">{T('Audit Log', 'Log Audit')}</text>
          </svg>
          <div className="muted" style={{ fontSize: 12 }}>
            {T(
              'Invalid inputs are quarantined safely; valid scores route deterministically by risk band and available analyst review capacity.',
              'Input tidak valid dikarantina secara aman; skor valid diarahkan secara deterministik menurut tingkat risiko dan kapasitas tinjauan analis.',
            )}
          </div>
        </div>
      ) : (
        <div className="fs-inner-surface" style={{ display: 'grid', gap: 10 }}>
          <svg viewBox="0 0 760 210" style={{ width: '100%', height: 'auto', display: 'block' }} role="img" aria-label="UML State Machine Diagram">
            <defs>
              <marker id="st-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--link)" />
              </marker>
            </defs>
            {/* Alert Lifecycle Row */}
            <text x="16" y="34" fontSize="10" fontWeight="700" fill="var(--muted)" fontFamily="var(--mono)">{T('ALERT LIFECYCLE', 'SIKLUS PERINGATAN')}</text>
            <rect x="16" y="46" width="150" height="38" rx="8" fill="var(--surface)" stroke="var(--amber)" />
            <text x="91" y="69" textAnchor="middle" fontSize="10.5" fill="var(--amber)" fontFamily="var(--mono)">NEW (OPEN)</text>
            <line x1="166" y1="65" x2="226" y2="65" stroke="var(--link)" strokeWidth="1.6" markerEnd="url(#st-arrow)" />
            <rect x="228" y="46" width="160" height="38" rx="8" fill="var(--surface)" stroke="var(--link)" />
            <text x="308" y="69" textAnchor="middle" fontSize="10.5" fill="var(--link)" fontFamily="var(--mono)">ACK (TRIAGED)</text>
            <line x1="388" y1="65" x2="448" y2="65" stroke="var(--link)" strokeWidth="1.6" markerEnd="url(#st-arrow)" />
            <rect x="450" y="46" width="190" height="38" rx="8" fill="var(--surface)" stroke="var(--green)" />
            <text x="545" y="69" textAnchor="middle" fontSize="10.5" fill="var(--green)" fontFamily="var(--mono)">LINKED_TO_CASE</text>

            {/* Case Lifecycle Row */}
            <text x="16" y="122" fontSize="10" fontWeight="700" fill="var(--muted)" fontFamily="var(--mono)">{T('CASE GOVERNANCE (DUAL-CONTROL)', 'TATA KELOLA KASUS (KONTROL GANDA)')}</text>
            <rect x="16" y="136" width="170" height="42" rx="8" fill="var(--surface)" stroke="var(--link)" />
            <text x="101" y="161" textAnchor="middle" fontSize="10.5" fill="var(--link)" fontFamily="var(--mono)">PENDING_APPROVAL</text>

            <line x1="186" y1="148" x2="270" y2="148" stroke="var(--green)" strokeWidth="1.6" markerEnd="url(#st-arrow)" />
            <rect x="272" y="126" width="190" height="36" rx="8" fill="var(--surface)" stroke="var(--green)" />
            <text x="367" y="148" textAnchor="middle" fontSize="10.5" fill="var(--green)" fontFamily="var(--mono)">APPROVED (CLOSED)</text>

            <line x1="186" y1="168" x2="270" y2="178" stroke="var(--amber)" strokeWidth="1.6" markerEnd="url(#st-arrow)" />
            <rect x="272" y="168" width="220" height="36" rx="8" fill="var(--surface)" stroke="var(--amber)" />
            <text x="382" y="190" textAnchor="middle" fontSize="10" fill="var(--amber)" fontFamily="var(--mono)">RETURNED (REVISION +1)</text>

            <path d="M 492 186 C 560 186, 560 112, 101 112 L 101 134" fill="none" stroke="var(--muted)" strokeWidth="1.3" strokeDasharray="4 3" markerEnd="url(#st-arrow)" />
          </svg>
          <div className="muted" style={{ fontSize: 12 }}>
            {T(
              'Alerts transition from NEW to ACK or escalate into Cases; Cases require an independent Checker to Approve or Return for revision.',
              'Peringatan beralih dari NEW ke ACK atau dieskalasi menjadi Kasus; Kasus memerlukan Checker independen untuk Menyetujui atau Mengembalikan revisi.',
            )}
          </div>
        </div>
      )}
    </div>
  );
}
