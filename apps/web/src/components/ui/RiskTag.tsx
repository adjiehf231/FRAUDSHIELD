export type RiskBand = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL' | 'UNSCORED';

export function RiskTag({ band }: { band: RiskBand | string }) {
  const norm = String(band || 'UNSCORED').toUpperCase();
  const cls =
    norm === 'CRITICAL' || norm === 'HIGH'
      ? 'bad'
      : norm === 'MEDIUM' || norm === 'REVIEW'
        ? 'warn'
        : norm === 'LOW' || norm === 'APPROVE'
          ? 'good'
          : '';

  return (
    <span className={`fs-tag ${cls}`}>
      <svg width="10" height="10" viewBox="0 0 12 12" aria-hidden="true">
        {norm === 'CRITICAL' ? (
          <polygon points="6,1 11,11 1,11" fill="none" stroke="currentColor" strokeWidth="1.8" />
        ) : norm === 'HIGH' ? (
          <polygon points="6,1 11,6 6,11 1,6" fill="none" stroke="currentColor" strokeWidth="1.8" />
        ) : norm === 'MEDIUM' ? (
          <rect x="2" y="2" width="8" height="8" fill="none" stroke="currentColor" strokeWidth="1.8" />
        ) : (
          <circle cx="6" cy="6" r="4" fill="none" stroke="currentColor" strokeWidth="1.8" />
        )}
      </svg>
      {norm}
    </span>
  );
}
