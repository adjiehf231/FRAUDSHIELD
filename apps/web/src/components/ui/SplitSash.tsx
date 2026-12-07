'use client';

import { useRef, useState } from 'react';

interface SplitSashProps {
  label: string;
  value: number;
  min: number;
  max: number;
  defaultVal: number;
  invert?: boolean;
  onResize: (next: number) => void;
}

export function SplitSash({
  label,
  value,
  min,
  max,
  defaultVal,
  invert = false,
  onResize,
}: SplitSashProps) {
  const [dragging, setDragging] = useState(false);
  const startRef = useRef<{ x: number; v: number } | null>(null);

  return (
    <div
      className="fs-sash"
      role="separator"
      aria-orientation="vertical"
      aria-label={label}
      aria-valuenow={value}
      aria-valuemin={min}
      aria-valuemax={max}
      tabIndex={0}
      data-dragging={dragging ? '1' : undefined}
      onPointerDown={(e) => {
        e.preventDefault();
        startRef.current = { x: e.clientX, v: value };
        setDragging(true);
        e.currentTarget.setPointerCapture?.(e.pointerId);
      }}
      onPointerMove={(e) => {
        if (!startRef.current) return;
        const dx = e.clientX - startRef.current.x;
        const next = invert ? startRef.current.v - dx : startRef.current.v + dx;
        onResize(Math.max(min, Math.min(max, Math.round(next))));
      }}
      onPointerUp={() => {
        startRef.current = null;
        setDragging(false);
      }}
      onPointerCancel={() => {
        startRef.current = null;
        setDragging(false);
      }}
      onDoubleClick={() => onResize(defaultVal)}
      onKeyDown={(e) => {
        if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
          e.preventDefault();
          const step = e.key === 'ArrowRight' ? 16 : -16;
          const next = invert ? value - step : value + step;
          onResize(Math.max(min, Math.min(max, next)));
        }
      }}
    />
  );
}
