'use client';

export function FilterBar({
  search,
  onSearchChange,
  bandFilter,
  onBandFilterChange,
  onExportCsv,
  searchPlaceholder,
  exportLabel,
}: {
  search: string;
  onSearchChange: (v: string) => void;
  bandFilter: string;
  onBandFilterChange: (v: string) => void;
  onExportCsv?: () => void;
  searchPlaceholder: string;
  exportLabel?: string;
}) {
  const bands = ['ALL', 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'UNSCORED'];
  return (
    <div className="fs-filterbar">
      <input
        id="fs-filter-search"
        name="filter_search"
        className="fs-input"
        style={{ maxWidth: 260 }}
        placeholder={searchPlaceholder}
        value={search}
        onChange={(e) => onSearchChange(e.target.value)}
        aria-label={searchPlaceholder}
      />
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        {bands.map((b) => (
          <button
            key={b}
            type="button"
            className={`fs-btn sm${bandFilter === b ? ' primary' : ''}`}
            onClick={() => onBandFilterChange(b)}
          >
            {b}
          </button>
        ))}
      </div>
      {onExportCsv ? (
        <button type="button" className="fs-btn sm" style={{ marginLeft: 'auto' }} onClick={onExportCsv}>
          {exportLabel || 'Export CSV'}
        </button>
      ) : null}
    </div>
  );
}
