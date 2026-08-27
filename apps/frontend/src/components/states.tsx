/* Shared loading / error / empty state blocks, styled with the existing design
   tokens so every screen speaks the same visual language (FE-008/013/014/016). */

import type { ReactNode } from "react";
import { AlertIcon } from "./icons";

export function Spinner({ size = 22 }: { size?: number }) {
  return (
    <span
      aria-hidden
      style={{
        display: "inline-block",
        width: size,
        height: size,
        borderRadius: "50%",
        border: `${Math.max(2, Math.round(size / 9))}px solid var(--border-strong)`,
        borderTopColor: "var(--accent)",
        animation: "tdle-spin 0.7s linear infinite",
      }}
    />
  );
}

/** Centered loading state with a spinner and label. */
export function LoadingState({ label = "Loading…" }: { label?: string }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="center"
      style={{ flexDirection: "column", gap: 14, padding: "48px 20px", color: "var(--muted)" }}
    >
      <Spinner size={28} />
      <span style={{ fontSize: 14 }}>{label}</span>
    </div>
  );
}

/** Error card with an optional retry action. */
export function ErrorState({
  title = "Something went wrong",
  message,
  onRetry,
  retryLabel = "Try again",
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
  retryLabel?: string;
}) {
  return (
    <div
      role="alert"
      className="card"
      style={{ display: "flex", flexDirection: "column", gap: 12, alignItems: "flex-start", borderColor: "var(--danger)" }}
    >
      <span style={{ display: "inline-flex", alignItems: "center", gap: 8, color: "var(--danger)", fontWeight: 700 }}>
        <AlertIcon size={18} /> {title}
      </span>
      <span style={{ fontSize: 14, color: "var(--muted)" }}>{message}</span>
      {onRetry && (
        <button type="button" className="btn btn-secondary" style={{ height: 44, padding: "0 18px" }} onClick={onRetry}>
          {retryLabel}
        </button>
      )}
    </div>
  );
}

/** Neutral empty state for lists / not-yet-populated sections. */
export function EmptyState({ children }: { children: ReactNode }) {
  return (
    <div
      className="card-2"
      style={{ padding: "28px 20px", textAlign: "center", color: "var(--muted-2)", fontSize: 14 }}
    >
      {children}
    </div>
  );
}
