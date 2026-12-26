import type { OverviewRequest } from "./api";
import { parsePeriod } from "./periods";

const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

interface OverviewParams {
  period?: string | string[];
  start?: string | string[];
  end?: string | string[];
}

/**
 * Reads the Overview's request from the web address: Custom dates when both are given in YYYY-MM-DD form,
 * otherwise a period. A missing or unknown period becomes the 7-day default, never an error page.
 */
export function parseOverviewRequest(params: OverviewParams): OverviewRequest {
  const { start, end } = params;
  if (typeof start === "string" && typeof end === "string" && ISO_DATE.test(start) && ISO_DATE.test(end)) {
    return { start, end };
  }
  return { period: parsePeriod(params.period) };
}

/** The web address for an Overview request, for example "/?period=30d" or "/?start=2026-11-01&end=2026-11-09". */
export function overviewAddress(request: OverviewRequest): string {
  const params =
    "period" in request
      ? new URLSearchParams({ period: request.period })
      : new URLSearchParams({ start: request.start ?? "", end: request.end ?? "" });
  return `/?${params}`;
}