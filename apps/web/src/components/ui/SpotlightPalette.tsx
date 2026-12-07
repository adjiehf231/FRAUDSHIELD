'use client';

import { useEffect, useMemo, useRef, useState } from 'react';

export interface SpotlightItem {
  id: string;
  group: string;
  label: string;
  hint?: string;
  onSelect: () => void;
}

export function SpotlightPalette({
  open,
  items,
  onClose,
}: {
  open: boolean;
  items: SpotlightItem[];
  onClose: () => void;
}) {
  const [query, setQuery] = useState('');
  const [activeIdx, setActiveIdx] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (it) => it.label.toLowerCase().includes(q) || it.group.toLowerCase().includes(q),
    );
  }, [items, query]);

  useEffect(() => {
    if (!open) {
      setQuery('');
      setActiveIdx(0);
      return;
    }
    inputRef.current?.focus();
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape') {
        e.preventDefault();
        onClose();
      }
    }
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fs-overlay"
      role="presentation"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <section className="fs-dialog" role="dialog" aria-modal="true" aria-label="Spotlight command palette">
        <div className="fs-dialog-head">
          <input
            ref={inputRef}
            className="fs-input"
            type="search"
            role="combobox"
            aria-expanded="true"
            aria-controls="fs-spotlight-list"
            placeholder="Search modules, replay controls, cases, or commands…"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setActiveIdx(0);
            }}
            onKeyDown={(e) => {
              if (!filtered.length) return;
              if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
                e.preventDefault();
                setActiveIdx((i) => (i + (e.key === 'ArrowDown' ? 1 : filtered.length - 1)) % filtered.length);
              } else if (e.key === 'Enter') {
                e.preventDefault();
                const hit = filtered[activeIdx] || filtered[0];
                if (hit) {
                  onClose();
                  hit.onSelect();
                }
              }
            }}
          />
          <button type="button" className="fs-btn sm" onClick={onClose}>
            Esc
          </button>
        </div>
        <div id="fs-spotlight-list" className="fs-spotlight-list" role="listbox">
          {filtered.length === 0 ? (
            <div className="muted" style={{ padding: 14, fontSize: 13 }}>
              No matching command or module.
            </div>
          ) : (
            filtered.map((it, idx) => (
              <button
                key={it.id}
                type="button"
                role="option"
                aria-selected={idx === activeIdx}
                className={`fs-spotlight-opt${idx === activeIdx ? ' is-active' : ''}`}
                onClick={() => {
                  onClose();
                  it.onSelect();
                }}
              >
                <span className="eyebrow" style={{ minWidth: 74 }}>
                  {it.group}
                </span>
                <span style={{ flex: 1, textAlign: 'left' }}>{it.label}</span>
                {it.hint ? <span className="mono muted">{it.hint}</span> : null}
              </button>
            ))
          )}
        </div>
      </section>
    </div>
  );
}
