export function RiskGauge({ score }: { score: number | null }) {
  const r = 42;
  const cx = 60;
  const cy = 54;
  const arcLen = Math.PI * r;
  const val = score === null ? 0 : Math.max(0, Math.min(100, score));
  const dash = (val / 100) * arcLen;
  const stroke =
    score === null
      ? 'var(--muted)'
      : score >= 80
        ? 'var(--red)'
        : score >= 50
          ? 'var(--amber)'
          : 'var(--green)';

  return (
    <svg
      width="120"
      height="68"
      viewBox="0 0 120 68"
      role="img"
      aria-label={`Risk score gauge: ${score === null ? 'N/A' : `${Math.round(val)}/100`}`}
    >
      <path
        d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`}
        fill="none"
        stroke="var(--line-strong)"
        strokeWidth="8"
        strokeLinecap="round"
      />
      <path
        d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`}
        fill="none"
        stroke={stroke}
        strokeWidth="8"
        strokeLinecap="round"
        strokeDasharray={`${dash.toFixed(1)} ${arcLen.toFixed(1)}`}
      />
      <text
        x={cx}
        y={cy - 8}
        textAnchor="middle"
        style={{ font: '700 20px var(--mono)', fill: 'var(--text)' }}
      >
        {score === null ? 'N/A' : Math.round(score)}
      </text>
      <text
        x={cx}
        y={cy + 10}
        textAnchor="middle"
        style={{ font: '600 9px var(--sans)', fill: 'var(--muted)' }}
      >
        / 100
      </text>
    </svg>
  );
}
