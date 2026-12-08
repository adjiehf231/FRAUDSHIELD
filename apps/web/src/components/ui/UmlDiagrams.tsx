'use client';

import { useState } from 'react';

type UmlTab = 'process' | 'sequence' | 'activity' | 'state';

export function UmlDiagrams({ T }: { T: (en: string, id: string) => string }) {
  const [tab, setTab] = useState<UmlTab>('process');

  return (
    <div style={{ display: 'grid', gap: 12 }}>
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        <button type="button" className={`fs-btn sm${tab === 'process' ? ' primary' : ''}`} onClick={() => setTab('process')}>
          {T('1. Business Process & Actors', '1. Proses Bisnis & Aktor')}
        </button>
        <button type="button" className={`fs-btn sm${tab === 'sequence' ? ' primary' : ''}`} onClick={() => setTab('sequence')}>
          {T('2. Real-Time Scoring Sequence', '2. Sequence Penilaian Real-Time')}
        </button>
        <button type="button" className={`fs-btn sm${tab === 'activity' ? ' primary' : ''}`} onClick={() => setTab('activity')}>
          {T('3. Investigation Swimlanes', '3. Swimlane Investigasi Kasus')}
        </button>
        <button type="button" className={`fs-btn sm${tab === 'state' ? ' primary' : ''}`} onClick={() => setTab('state')}>
          {T('4. Governance State Machine', '4. State Machine Tata Kelola')}
        </button>
      </div>

      {tab === 'process' ? (
        <div className="fs-inner-surface" style={{ display: 'grid', gap: 10, overflowX: 'auto' }}>
          <svg viewBox="0 0 920 350" style={{ width: '100%', minWidth: 720, height: 'auto', display: 'block' }} role="img" aria-label="FraudShield End-to-End Business Process">
            <defs>
              <marker id="bp-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--link)" />
              </marker>
              <marker id="bp-loop" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--green)" />
              </marker>
            </defs>

            {[
              {
                x: 16,
                step: 'STAGE 01',
                t1: T('Transaction', 'Tangkap'),
                t2: T('Capture', 'Transaksi'),
                a1: T('Payment Channel', 'Kanal Bayar /'),
                a2: T('Core Banking', 'Core Banking'),
                d1: T('Transfer, Cash-Out', 'Transfer, Cash-Out'),
                d2: T('Payment Events', 'Event Pembayaran'),
                out: 'TX Event',
                stroke: 'var(--line-strong)',
              },
              {
                x: 194,
                step: 'STAGE 02',
                t1: T('Real-Time', 'Penilaian Risiko'),
                t2: T('Risk Scoring', 'Real-Time'),
                a1: T('XGBoost &', 'Mesin ML &'),
                a2: T('Policy Engine', 'Kebijakan'),
                d1: T('24h Velocity +', 'Velositas 24j +'),
                d2: T('Calibrated Prob', 'Prob Terkalibrasi'),
                out: '0–100 Score',
                stroke: 'var(--link)',
              },
              {
                x: 372,
                step: 'STAGE 03',
                t1: T('Alert Triage', 'Triase Alert'),
                t2: T('& SLA Queue', '& Antrean SLA'),
                a1: T('Fraud Analyst', 'Analis Fraud'),
                a2: T('(Maker)', '(Maker)'),
                d1: T('SHAP Evidence &', 'Bukti SHAP &'),
                d2: T('Entity Graph', 'Graf Entitas'),
                out: 'Alert Ticket',
                stroke: 'var(--amber)',
              },
              {
                x: 550,
                step: 'STAGE 04',
                t1: T('Dual-Control', 'Keputusan'),
                t2: T('Decision', 'Dua-Tahap'),
                a1: T('Risk Supervisor', 'Supervisor Risiko'),
                a2: T('(Checker)', '(Checker)'),
                d1: T('4-Eyes Sign-Off:', 'Audit 4-Mata:'),
                d2: T('Fraud / Benign', 'Fraud / Aman'),
                out: 'Final Audit',
                stroke: 'var(--red)',
              },
              {
                x: 728,
                step: 'STAGE 05',
                t1: T('Policy &', 'Siklus Model'),
                t2: T('Model Loop', '& Kebijakan'),
                a1: T('Risk & ML', 'Tata Kelola'),
                a2: T('Governance', 'Risiko & ML'),
                d1: T('Threshold Tuning', 'Kalibrasi Ambang'),
                d2: T('& Retraining', '& Retraining'),
                out: 'New Bundle',
                stroke: 'var(--green)',
              },
            ].map((s, idx) => (
              <g key={s.step}>
                <rect x={s.x} y="24" width="160" height="226" rx="10" fill="var(--surface)" stroke={s.stroke} strokeWidth="1.4" />
                <text x={s.x + 12} y="46" fill="var(--link)" fontSize="9.5" fontFamily="var(--mono)" fontWeight="700">{s.step}</text>
                <text x={s.x + 12} y="66" fill="var(--text)" fontSize="12" fontWeight="700">
                  <tspan x={s.x + 12} dy="0">{s.t1}</tspan>
                  <tspan x={s.x + 12} dy="15">{s.t2}</tspan>
                </text>
                <line x1={s.x + 12} y1="92" x2={s.x + 148} y2="92" stroke="var(--line)" />
                <text x={s.x + 12} y="110" fill="var(--muted)" fontSize="9.5" fontFamily="var(--mono)">{T('Actor:', 'Aktor:')}</text>
                <text x={s.x + 12} y="125" fill="var(--text)" fontSize="10.5" fontWeight="600">
                  <tspan x={s.x + 12} dy="0">{s.a1}</tspan>
                  <tspan x={s.x + 12} dy="14">{s.a2}</tspan>
                </text>
                <text x={s.x + 12} y="160" fill="var(--muted)" fontSize="9.5" fontFamily="var(--mono)">{T('Output:', 'Keluaran:')}</text>
                <text x={s.x + 12} y="175" fill="var(--muted)" fontSize="10">
                  <tspan x={s.x + 12} dy="0">{s.d1}</tspan>
                  <tspan x={s.x + 12} dy="13">{s.d2}</tspan>
                </text>
                <rect x={s.x + 12} y="206" width="136" height="28" rx="6" fill="var(--glass-inner)" stroke="var(--line)" />
                <text x={s.x + 80} y="224" textAnchor="middle" fill="var(--text)" fontSize="10" fontFamily="var(--mono)">
                  {s.out}
                </text>
                {idx < 4 ? (
                  <line x1={s.x + 160} y1="138" x2={s.x + 176} y2="138" stroke="var(--link)" strokeWidth="1.8" markerEnd="url(#bp-arrow)" />
                ) : null}
              </g>
            ))}

            {/* Continuous Feedback Loop */}
            <path d="M 808 250 L 808 308 L 274 308 L 274 254" fill="none" stroke="var(--green)" strokeWidth="1.6" strokeDasharray="5 3" markerEnd="url(#bp-loop)" />
            <rect x="356" y="294" width="370" height="26" rx="6" fill="var(--surface)" stroke="var(--green)" />
            <text x="541" y="311" textAnchor="middle" fill="var(--green)" fontSize="10" fontFamily="var(--mono)" fontWeight="600">
              {T('Confirmed Labels -> Champion/Challenger Calibration', 'Label Terkonfirmasi -> Kalibrasi Champion/Challenger')}
            </text>
          </svg>
          <p className="muted" style={{ margin: 0, fontSize: 12 }}>
            {T(
              'FraudShield connects real-time payment screening with human-in-the-loop maker-checker investigation and closed-loop policy/model calibration.',
              'FraudShield menghubungkan penyaringan pembayaran real-time dengan investigasi maker-checker manusia dan umpan balik tertutup untuk kalibrasi kebijakan serta model.',
            )}
          </p>
        </div>
      ) : null}

      {tab === 'sequence' ? (
        <div className="fs-inner-surface" style={{ display: 'grid', gap: 10, overflowX: 'auto' }}>
          <svg viewBox="0 0 920 310" style={{ width: '100%', minWidth: 720, height: 'auto', display: 'block' }} role="img" aria-label="UML Sequence Diagram">
            <defs>
              <marker id="uml-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--link)" />
              </marker>
              <marker id="uml-arrow-ret" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--green)" />
              </marker>
            </defs>
            {[
              { x: 92, label: T('Payment Channel', 'Kanal Bayar') },
              { x: 282, label: T('Risk & Feature API', 'API Risiko & Fitur') },
              { x: 482, label: T('XGBoost + Policy', 'XGBoost + Kebijakan') },
              { x: 682, label: T('Alert & Case Desk', 'Meja Alert & Kasus') },
              { x: 842, label: T('Supervisor', 'Supervisor') },
            ].map((a) => (
              <g key={a.label}>
                <rect x={a.x - 68} y="14" width="136" height="32" rx="6" fill="var(--surface)" stroke="var(--link)" />
                <text x={a.x} y="34" textAnchor="middle" fill="var(--text)" fontSize="10.5" fontFamily="var(--mono)">{a.label}</text>
                <line x1={a.x} y1="46" x2={a.x} y2="292" stroke="var(--line-strong)" strokeDasharray="4 4" />
              </g>
            ))}

            <line x1="92" y1="80" x2="282" y2="80" stroke="var(--link)" strokeWidth="1.6" markerEnd="url(#uml-arrow)" />
            <text x="187" y="72" textAnchor="middle" fill="var(--text)" fontSize="10" fontFamily="var(--mono)">1. Submit TX</text>

            <line x1="282" y1="118" x2="482" y2="118" stroke="var(--link)" strokeWidth="1.6" markerEnd="url(#uml-arrow)" />
            <text x="382" y="110" textAnchor="middle" fill="var(--text)" fontSize="10" fontFamily="var(--mono)">2. Enrich 24h & Score</text>

            <line x1="482" y1="156" x2="282" y2="156" stroke="var(--green)" strokeWidth="1.6" strokeDasharray="5 3" markerEnd="url(#uml-arrow-ret)" />
            <text x="382" y="148" textAnchor="middle" fill="var(--green)" fontSize="10" fontFamily="var(--mono)">3. Band (ALLOW/BLOCK)</text>

            <line x1="282" y1="194" x2="92" y2="194" stroke="var(--green)" strokeWidth="1.6" strokeDasharray="5 3" markerEnd="url(#uml-arrow-ret)" />
            <text x="187" y="186" textAnchor="middle" fill="var(--green)" fontSize="10" fontFamily="var(--mono)">4. Real-Time Gate</text>

            <line x1="482" y1="228" x2="682" y2="228" stroke="var(--link)" strokeWidth="1.6" markerEnd="url(#uml-arrow)" />
            <text x="582" y="220" textAnchor="middle" fill="var(--text)" fontSize="10" fontFamily="var(--mono)">5. Open Alert Ticket</text>

            <line x1="682" y1="264" x2="842" y2="264" stroke="var(--link)" strokeWidth="1.6" markerEnd="url(#uml-arrow)" />
            <text x="762" y="256" textAnchor="middle" fill="var(--text)" fontSize="10" fontFamily="var(--mono)">6. Checker Sign-Off</text>
          </svg>
          <p className="muted" style={{ margin: 0, fontSize: 12 }}>
            {T(
              'Sequence flow: incoming transactions are enriched with causal 24h velocity features, scored in real time, gated immediately at checkout, and routed to analysts when risk exceeds policy thresholds.',
              'Alur sequence: transaksi masuk diperkaya fitur velositas 24 jam kausal, dinilai secara real-time, langsung diputuskan pada kanal pembayaran, dan diteruskan ke analis bila melampaui ambang kebijakan.',
            )}
          </p>
        </div>
      ) : null}

      {tab === 'activity' ? (
        <div className="fs-inner-surface" style={{ display: 'grid', gap: 10, overflowX: 'auto' }}>
          <svg viewBox="0 0 920 300" style={{ width: '100%', minWidth: 720, height: 'auto', display: 'block' }} role="img" aria-label="UML Activity Swimlanes">
            <defs>
              <marker id="act-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--link)" />
              </marker>
            </defs>

            {[
              { y: 12, h: 86, label: T('Engine', 'Mesin') },
              { y: 108, h: 86, label: T('Analyst (Maker)', 'Analis (Maker)') },
              { y: 204, h: 86, label: T('Supervisor (Checker)', 'Supervisor (Checker)') },
            ].map((lane) => (
              <g key={lane.label}>
                <rect x="12" y={lane.y} width="896" height={lane.h} rx="8" fill="var(--surface)" stroke="var(--line)" />
                <text x="24" y={lane.y + 22} fill="var(--muted)" fontSize="10" fontFamily="var(--mono)" fontWeight="700">{lane.label}</text>
              </g>
            ))}

            {/* Lane 1: Engine */}
            <circle cx="135" cy="56" r="9" fill="var(--green)" />
            <rect x="172" y="36" width="150" height="40" rx="8" fill="var(--glass-inner)" stroke="var(--link)" />
            <text x="247" y="60" textAnchor="middle" fill="var(--text)" fontSize="10.5">{T('Score & Calibrate', 'Skor & Kalibrasi')}</text>
            <polygon points="392,32 438,56 392,80 346,56" fill="var(--glass-inner)" stroke="var(--amber)" />
            <text x="392" y="60" textAnchor="middle" fill="var(--text)" fontSize="9.5">P ≥ Thr?</text>
            <rect x="505" y="36" width="160" height="40" rx="8" fill="var(--glass-inner)" stroke="var(--green)" />
            <text x="585" y="60" textAnchor="middle" fill="var(--green)" fontSize="10.5">{T('Auto Approve TX', 'Setujui TX Otomatis')}</text>

            <line x1="144" y1="56" x2="172" y2="56" stroke="var(--link)" strokeWidth="1.5" markerEnd="url(#act-arrow)" />
            <line x1="322" y1="56" x2="346" y2="56" stroke="var(--link)" strokeWidth="1.5" markerEnd="url(#act-arrow)" />
            <line x1="438" y1="56" x2="505" y2="56" stroke="var(--link)" strokeWidth="1.5" markerEnd="url(#act-arrow)" />
            <text x="470" y="49" textAnchor="middle" fill="var(--muted)" fontSize="9" fontFamily="var(--mono)">No</text>

            {/* Engine -> Analyst */}
            <line x1="392" y1="80" x2="392" y2="130" stroke="var(--link)" strokeWidth="1.5" markerEnd="url(#act-arrow)" />
            <text x="406" y="102" fill="var(--amber)" fontSize="9" fontFamily="var(--mono)">Yes</text>

            {/* Lane 2: Analyst */}
            <rect x="282" y="130" width="220" height="42" rx="8" fill="var(--glass-inner)" stroke="var(--amber)" />
            <text x="392" y="155" textAnchor="middle" fill="var(--text)" fontSize="10.5">{T('Inspect SHAP & Entity Graph', 'Periksa SHAP & Graf Entitas')}</text>
            <rect x="546" y="130" width="210" height="42" rx="8" fill="var(--glass-inner)" stroke="var(--link)" />
            <text x="651" y="155" textAnchor="middle" fill="var(--text)" fontSize="10.5">{T('Draft Case & Disposition', 'Susun Kasus & Disposisi')}</text>

            <line x1="502" y1="151" x2="546" y2="151" stroke="var(--link)" strokeWidth="1.5" markerEnd="url(#act-arrow)" />

            {/* Analyst -> Supervisor */}
            <line x1="651" y1="172" x2="651" y2="226" stroke="var(--link)" strokeWidth="1.5" markerEnd="url(#act-arrow)" />

            {/* Lane 3: Supervisor */}
            <rect x="536" y="226" width="230" height="42" rx="8" fill="var(--glass-inner)" stroke="var(--red)" />
            <text x="651" y="251" textAnchor="middle" fill="var(--text)" fontSize="10.5">{T('Verify 4-Eyes & Final Sign-Off', 'Verifikasi 4-Mata & Pengesahan')}</text>
            <circle cx="835" cy="247" r="10" fill="none" stroke="var(--green)" strokeWidth="2" />
            <circle cx="835" cy="247" r="5" fill="var(--green)" />
            <line x1="766" y1="247" x2="825" y2="247" stroke="var(--link)" strokeWidth="1.5" markerEnd="url(#act-arrow)" />
          </svg>
          <p className="muted" style={{ margin: 0, fontSize: 12 }}>
            {T(
              'Swimlane workflow enforces Separation of Duties: the analyst who investigates and drafts the case cannot self-approve the final fraud disposition.',
              'Alur swimlane menegakkan Pemisahan Tugas (Separation of Duties): analis yang menginvestigasi dan menyusun kasus tidak dapat menyetujui sendiri keputusan akhir.',
            )}
          </p>
        </div>
      ) : null}

      {tab === 'state' ? (
        <div className="fs-inner-surface" style={{ display: 'grid', gap: 10, overflowX: 'auto' }}>
          <svg viewBox="0 0 880 285" style={{ width: '100%', minWidth: 680, height: 'auto', display: 'block' }} role="img" aria-label="UML State Machine">
            <defs>
              <marker id="sm-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--link)" />
              </marker>
            </defs>

            {/* Row 1: Alert Lifecycle */}
            <text x="22" y="34" fill="var(--link)" fontSize="10.5" fontFamily="var(--mono)" fontWeight="700">ALERT LIFECYCLE</text>
            {[
              { x: 22, label: 'OPEN', stroke: 'var(--amber)' },
              { x: 212, label: 'TRIAGING', stroke: 'var(--link)' },
              { x: 402, label: 'ESCALATED', stroke: 'var(--red)' },
              { x: 592, label: 'RESOLVED', stroke: 'var(--green)' },
            ].map((s, i) => (
              <g key={s.label}>
                <rect x={s.x} y="44" width="146" height="40" rx="8" fill="var(--surface)" stroke={s.stroke} />
                <text x={s.x + 73} y="68" textAnchor="middle" fill="var(--text)" fontSize="11" fontFamily="var(--mono)">{s.label}</text>
                {i < 3 ? <line x1={s.x + 146} y1="64" x2={s.x + 190} y2="64" stroke="var(--link)" strokeWidth="1.5" markerEnd="url(#sm-arrow)" /> : null}
              </g>
            ))}

            {/* Row 2: Case Maker-Checker */}
            <text x="22" y="122" fill="var(--link)" fontSize="10.5" fontFamily="var(--mono)" fontWeight="700">CASE MAKER-CHECKER</text>
            {[
              { x: 22, w: 146, label: 'DRAFT', stroke: 'var(--line-strong)' },
              { x: 212, w: 170, label: 'PENDING_CHECKER', stroke: 'var(--amber)' },
              { x: 426, w: 146, label: 'APPROVED', stroke: 'var(--green)' },
              { x: 616, w: 146, label: 'REJECTED', stroke: 'var(--red)' },
            ].map((s, i, arr) => (
              <g key={s.label}>
                <rect x={s.x} y="132" width={s.w} height="40" rx="8" fill="var(--surface)" stroke={s.stroke} />
                <text x={s.x + s.w / 2} y="156" textAnchor="middle" fill="var(--text)" fontSize="10.5" fontFamily="var(--mono)">{s.label}</text>
                {i < 3 ? (
                  <line x1={s.x + s.w} y1="152" x2={arr[i + 1].x} y2="152" stroke="var(--link)" strokeWidth="1.5" markerEnd="url(#sm-arrow)" />
                ) : null}
              </g>
            ))}

            {/* Row 3: Policy Version Lifecycle */}
            <text x="22" y="210" fill="var(--link)" fontSize="10.5" fontFamily="var(--mono)" fontWeight="700">POLICY GOVERNANCE</text>
            {[
              { x: 22, label: 'DRAFT', stroke: 'var(--line-strong)' },
              { x: 212, label: 'SHADOW_TEST', stroke: 'var(--amber)' },
              { x: 402, label: 'ACTIVE', stroke: 'var(--green)' },
              { x: 592, label: 'RETIRED', stroke: 'var(--muted)' },
            ].map((s, i) => (
              <g key={s.label}>
                <rect x={s.x} y="220" width="146" height="40" rx="8" fill="var(--surface)" stroke={s.stroke} />
                <text x={s.x + 73} y="244" textAnchor="middle" fill="var(--text)" fontSize="10.5" fontFamily="var(--mono)">{s.label}</text>
                {i < 3 ? <line x1={s.x + 146} y1="240" x2={s.x + 190} y2="240" stroke="var(--link)" strokeWidth="1.5" markerEnd="url(#sm-arrow)" /> : null}
              </g>
            ))}
          </svg>
          <p className="muted" style={{ margin: 0, fontSize: 12 }}>
            {T(
              'Every state transition is audited with actor role, revision check (optimistic concurrency), and SHA-256 payload hash.',
              'Setiap transisi status diaudit dengan peran aktor, pengecekan revisi (konkurensi optimistik), dan hash payload SHA-256.',
            )}
          </p>
        </div>
      ) : null}
    </div>
  );
}
