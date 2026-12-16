import type { DataSource } from "../../lib/types";

/** Persistent notice whenever the data is sample data. It must never be hidden or dismissible. */
export function SampleDataBanner({ source }: { source: DataSource }) {
  if (source.kind !== "demo") return null;
  return (
    <div className="sample-banner" role="note" aria-label="Sample data notice">
      <span className="sample-banner__tag">{source.label}</span>
      <span>{source.disclaimer}</span>
    </div>
  );
}
