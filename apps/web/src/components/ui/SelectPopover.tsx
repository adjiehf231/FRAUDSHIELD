'use client';

import { useEffect, useRef, useState } from 'react';

export interface SelectOption {
  value: string;
  label: string;
}

interface SelectPopoverProps {
  id: string;
  label: string;
  options: SelectOption[];
  value: string;
  disabled?: boolean;
  onChange: (value: string) => void;
}

export function SelectPopover({
  id,
  label,
  options,
  value,
  disabled = false,
  onChange,
}: SelectPopoverProps) {
  const [open, setOpen] = useState(false);
  const [pos, setPos] = useState<{ left: number; top: number; minWidth: number }>({
    left: 8,
    top: 8,
    minWidth: 168,
  });
  const wrapRef = useRef<HTMLDivElement>(null);
  const trigRef = useRef<HTMLButtonElement>(null);
  const popRef = useRef<HTMLDivElement>(null);

  const selected = options.find((o) => o.value === value) || options[0] || { value: '', label: '' };

  function openMenu() {
    if (disabled || !trigRef.current) return;
    const r = trigRef.current.getBoundingClientRect();
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const popH = Math.min(260, options.length * 36 + 12);
    const minW = Math.max(r.width, 168);
    const left = Math.min(vw - minW - 8, Math.max(8, r.left));
    const openAbove = r.bottom + popH + 8 > vh && r.top > popH + 12;
    const top = openAbove ? Math.max(8, r.top - popH - 4) : Math.min(vh - popH - 8, r.bottom + 4);
    setPos({ left, top, minWidth: minW });
    setOpen(true);
  }

  useEffect(() => {
    if (!open) return;
    const activeOpt = popRef.current?.querySelector<HTMLButtonElement>('[aria-selected="true"]')
      || popRef.current?.querySelector<HTMLButtonElement>('[role="option"]');
    activeOpt?.focus();

    function onDocClick(e: MouseEvent) {
      if (!wrapRef.current?.contains(e.target as Node)) setOpen(false);
    }
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape') {
        e.preventDefault();
        setOpen(false);
        trigRef.current?.focus();
      }
    }
    document.addEventListener('mousedown', onDocClick);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onDocClick);
      document.removeEventListener('keydown', onKey);
    };
  }, [open]);

  function handleListKey(e: React.KeyboardEvent<HTMLDivElement>) {
    const btns = Array.from(popRef.current?.querySelectorAll<HTMLButtonElement>('[role="option"]') || []);
    const cur = btns.indexOf(document.activeElement as HTMLButtonElement);
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp' || e.key === 'Home' || e.key === 'End') {
      e.preventDefault();
      const next =
        e.key === 'Home'
          ? 0
          : e.key === 'End'
            ? btns.length - 1
            : (cur + (e.key === 'ArrowDown' ? 1 : btns.length - 1)) % btns.length;
      btns[next]?.focus();
    } else if (e.key === 'Tab') {
      e.preventDefault();
      setOpen(false);
      trigRef.current?.focus();
    }
  }

  return (
    <div ref={wrapRef} className="fs-select-wrap">
      <button
        ref={trigRef}
        id={id}
        type="button"
        className="fs-select-trigger"
        role="combobox"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label={label}
        disabled={disabled}
        onClick={() => (open ? setOpen(false) : openMenu())}
        onKeyDown={(e) => {
          if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
            e.preventDefault();
            openMenu();
          }
        }}
      >
        <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          {selected.label}
        </span>
        <svg width="14" height="14" viewBox="0 0 16 16" aria-hidden="true">
          <path
            d="M4.5 6.5l3.5 3.5 3.5-3.5"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.6"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </button>

      {open ? (
        <div
          ref={popRef}
          className="fs-select-pop"
          role="listbox"
          aria-label={label}
          style={{ left: pos.left, top: pos.top, minWidth: pos.minWidth }}
          onKeyDown={handleListKey}
        >
          {options.map((opt) => {
            const isSel = opt.value === selected.value;
            return (
              <button
                key={opt.value}
                type="button"
                role="option"
                className="fs-select-opt"
                aria-selected={isSel}
                tabIndex={isSel ? 0 : -1}
                onClick={() => {
                  onChange(opt.value);
                  setOpen(false);
                  trigRef.current?.focus();
                }}
              >
                <span>{opt.label}</span>
                {isSel ? <span className="mono">✓</span> : null}
              </button>
            );
          })}
        </div>
      ) : null}
    </div>
  );
}
