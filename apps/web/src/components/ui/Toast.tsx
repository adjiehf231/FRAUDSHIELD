'use client';

import { useEffect, useState } from 'react';

export interface ToastMessage {
  id: number;
  text: string;
  tone?: 'info' | 'warn' | 'bad';
  undoLabel?: string;
  onUndo?: () => void;
}

export function Toast({
  message,
  onDismiss,
}: {
  message: ToastMessage | null;
  onDismiss: () => void;
}) {
  const [hold, setHold] = useState(false);

  useEffect(() => {
    if (!message || hold) return;
    const ms = message.onUndo ? 9000 : 3800;
    const t = setTimeout(onDismiss, ms);
    return () => clearTimeout(t);
  }, [message, hold, onDismiss]);

  if (!message) return null;

  return (
    <div
      className="fs-toast"
      role="status"
      aria-live="polite"
      data-tone={message.tone || 'info'}
      onMouseEnter={() => setHold(true)}
      onMouseLeave={() => setHold(false)}
      onFocusCapture={() => setHold(true)}
      onBlurCapture={() => setHold(false)}
    >
      <span style={{ flex: 1 }}>{message.text}</span>
      {message.onUndo ? (
        <button
          type="button"
          className="fs-btn sm"
          onClick={() => {
            message.onUndo?.();
            onDismiss();
          }}
        >
          {message.undoLabel || 'Undo'}
        </button>
      ) : null}
      <button type="button" className="fs-btn sm" onClick={onDismiss} aria-label="Dismiss toast">
        ×
      </button>
    </div>
  );
}
