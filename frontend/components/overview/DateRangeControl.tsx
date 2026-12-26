"use client";

import { useState, type FormEvent } from "react";

import type { OverviewRequest } from "../../lib/api";
import type { PeriodCode } from "../../lib/peopleTypes";
import { PERIOD_OPTIONS } from "../../lib/periods";
import type { DateRange } from "../../lib/types";
import { SegmentedControl } from "../ui/SegmentedControl";

export type RangeSelection = PeriodCode | "custom";

interface DateRangeControlProps {
  selection: RangeSelection;
  applied: DateRange;
  earliest: string;
  latest: string;
  onSelect: (selection: RangeSelection, request: OverviewRequest) => void;
}

/** The six shared period buttons (the backend works out their dates) plus Custom dates, Overview only. */
export function DateRangeControl({ selection, applied, earliest, latest, onSelect }: DateRangeControlProps) {
  const [customOpen, setCustomOpen] = useState(selection === "custom");
  const [draft, setDraft] = useState<DateRange>(applied);
  const [error, setError] = useState<string | null>(null);

  const options = [
    ...PERIOD_OPTIONS.map((option) => ({ value: option.value as RangeSelection, label: option.label })),
    { value: "custom" as RangeSelection, label: "Custom", title: "Choose start and end dates" },
  ];

  function handleChange(value: RangeSelection) {
    if (value === "custom") {
      setDraft(applied);
      setError(null);
      setCustomOpen(true);
      return;
    }
    setCustomOpen(false);
    onSelect(value, { period: value });
  }

  function applyCustom(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!draft.start || !draft.end) return setError("Choose both a start and an end date.");
    if (draft.start > draft.end) return setError("The start date must be on or before the end date.");
    if (draft.start < earliest || draft.end > latest)
      return setError("Choose dates within the available history shown below.");
    setError(null);
    onSelect("custom", draft);
  }

  return (
    <div className="range">
      <SegmentedControl
        label="Date range"
        options={options}
        value={customOpen ? "custom" : selection}
        onChange={handleChange}
      />
      {customOpen ? (
        <form className="range__custom" onSubmit={applyCustom} noValidate>
          <label>
            <span>From</span>
            <input
              type="date"
              value={draft.start}
              min={earliest}
              max={draft.end || latest}
              onChange={(e) => setDraft({ ...draft, start: e.target.value })}
            />
          </label>
          <label>
            <span>To</span>
            <input
              type="date"
              value={draft.end}
              min={draft.start || earliest}
              max={latest}
              onChange={(e) => setDraft({ ...draft, end: e.target.value })}
            />
          </label>
          <button type="submit" className="button button--primary">
            Apply
          </button>
          {error ? (
            <p className="range__error" role="alert">
              {error}
            </p>
          ) : null}
        </form>
      ) : null}
    </div>
  );
}