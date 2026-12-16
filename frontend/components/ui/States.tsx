import type { ReactNode } from "react";

import { AlertIcon, InfoIcon, RefreshIcon } from "./Icons";

export function DashboardSkeleton() {
  return (
    <div className="skeleton" role="status" aria-live="polite">
      <span className="visually-hidden">Loading the overview…</span>
      <div className="skeleton__head">
        <div className="skeleton__block skeleton__block--title" />
        <div className="skeleton__block skeleton__block--control" />
      </div>
      <div className="tiles">
        {Array.from({ length: 6 }, (_, i) => (
          <div key={i} className="skeleton__block skeleton__block--tile" />
        ))}
      </div>
      <div className="grid grid--2-1">
        <div className="skeleton__block skeleton__block--panel" />
        <div className="skeleton__block skeleton__block--panel" />
      </div>
    </div>
  );
}

export function ErrorState({
  message,
  onRetry,
  title = "The overview could not be loaded",
}: {
  message: string;
  onRetry: () => void;
  title?: string;
}) {
  return (
    <div className="state state--error" role="alert">
      <AlertIcon width={28} height={28} />
      <h2 className="state__title">{title}</h2>
      <p className="state__message">{message}</p>
      <button type="button" className="button button--primary" onClick={onRetry}>
        <RefreshIcon /> Try again
      </button>
    </div>
  );
}

export function InlineAlert({ children, onRetry }: { children: ReactNode; onRetry?: () => void }) {
  return (
    <div className="inline-alert" role="alert">
      <AlertIcon />
      <span>{children}</span>
      {onRetry ? (
        <button type="button" className="button button--ghost" onClick={onRetry}>
          Try again
        </button>
      ) : null}
    </div>
  );
}

export function Note({ children }: { children: ReactNode }) {
  return (
    <p className="note">
      <InfoIcon />
      <span>{children}</span>
    </p>
  );
}

export function EmptyMessage({ children }: { children: ReactNode }) {
  return <p className="empty">{children}</p>;
}
