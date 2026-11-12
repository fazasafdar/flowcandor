"use client";

import { useMemo, useState } from "react";

import type { RiskCategory, RiskItem } from "../../lib/types";
import { AlertIcon, InfoIcon } from "../ui/Icons";
import { Panel } from "../ui/Panel";
import { EmptyMessage } from "../ui/States";

type Filter = RiskCategory | "all";

function SeverityBadge({ severity }: { severity: RiskItem["severity"] }) {
  return (
    <span className={`severity severity--${severity}`}>
      <AlertIcon />
      {severity === "high" ? "High" : "Medium"}
    </span>
  );
}

export function RisksPanel({ risks, asOfText }: { risks: RiskItem[]; asOfText: string }) {
  const [filter, setFilter] = useState<Filter>("all");

  const categories = useMemo(() => {
    const counts = new Map<RiskCategory, { label: string; count: number }>();
    for (const risk of risks) {
      const entry = counts.get(risk.category) ?? { label: risk.category_label, count: 0 };
      entry.count += 1;
      counts.set(risk.category, entry);
    }
    return [...counts.entries()];
  }, [risks]);

  const activeFilter = filter !== "all" && !categories.some(([c]) => c === filter) ? "all" : filter;
  const visible = activeFilter === "all" ? risks : risks.filter((r) => r.category === activeFilter);

  return (
    <Panel
      id="risks"
      title="Team-level blockers and risks"
      subtitle={`Flagged by fixed rules, ${asOfText}. About work, never individuals.`}
    >
      {risks.length === 0 ? (
        <EmptyMessage>No blockers or risks were flagged for this period.</EmptyMessage>
      ) : (
        <>
          <div className="chips" role="group" aria-label="Filter risks by type">
            <button type="button" className="chip" aria-pressed={activeFilter === "all"} onClick={() => setFilter("all")}>
              All <span className="chip__count">{risks.length}</span>
            </button>
            {categories.map(([category, { label, count }]) => (
              <button
                key={category}
                type="button"
                className="chip"
                aria-pressed={activeFilter === category}
                onClick={() => setFilter(category)}
              >
                {label} <span className="chip__count">{count}</span>
              </button>
            ))}
          </div>
          <ul className="risks" aria-live="polite">
            {visible.map((risk) => (
              <li key={risk.id} className="risk">
                <div className="risk__head">
                  <SeverityBadge severity={risk.severity} />
                  <span className="risk__category">{risk.category_label}</span>
                  <span className="risk__project">{risk.project_name}</span>
                </div>
                <p className="risk__title">{risk.title}</p>
                <p className="risk__detail">{risk.detail}</p>
                <p className="risk__rule">
                  <InfoIcon /> {risk.rule}
                </p>
              </li>
            ))}
          </ul>
        </>
      )}
    </Panel>
  );
}
