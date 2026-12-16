import type { PeriodCode } from "./peopleTypes";

/** The approved period buttons, in order. The backend works out the exact dates for each code. */
export const PERIOD_OPTIONS: { value: PeriodCode; label: string }[] = [
  { value: "7d", label: "7 days" },
  { value: "14d", label: "14 days" },
  { value: "30d", label: "30 days" },
  { value: "3m", label: "3 months" },
  { value: "6m", label: "6 months" },
  { value: "12m", label: "12 months" },
];

/** Approved 2026-12-15: the same default as the Overview, so both pages cover the same dates. */
export const DEFAULT_PERIOD: PeriodCode = "7d";

/** Reads the period from the web address. Missing or unknown values become the default, never an error. */
export function parsePeriod(value: string | string[] | undefined): PeriodCode {
  const match = PERIOD_OPTIONS.find((option) => option.value === value);
  return match ? match.value : DEFAULT_PERIOD;
}

/** The button text for a period code, for example "30 days". */
export function periodLabel(period: PeriodCode): string {
  return PERIOD_OPTIONS.find((option) => option.value === period)?.label ?? period;
}