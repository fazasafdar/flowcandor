import type { DateRange, OverviewResponse } from "./types";

/** The client preview serves one sample team. Real team IDs come from authentication later. */
export const TEAM_ID = process.env.NEXT_PUBLIC_FLOWCANDOR_TEAM_ID ?? "demo-team";

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
    this.name = "ApiError";
  }
}

const UNAVAILABLE =
  "The FlowCandor data service is not responding. Make sure the backend is running, then try again.";

export async function fetchOverview(range: Partial<DateRange>, signal?: AbortSignal): Promise<OverviewResponse> {
  const params = new URLSearchParams();
  if (range.start) params.set("start", range.start);
  if (range.end) params.set("end", range.end);
  const query = params.size ? `?${params}` : "";

  let response: Response;
  try {
    response = await fetch(`/api/v1/teams/${encodeURIComponent(TEAM_ID)}/overview${query}`, {
      signal,
      headers: { Accept: "application/json" },
      cache: "no-store",
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError(UNAVAILABLE, 0);
  }

  if (!response.ok) {
    if (response.status >= 500) throw new ApiError(UNAVAILABLE, response.status);
    let message = `The request could not be completed (HTTP ${response.status}).`;
    try {
      const body = (await response.json()) as { detail?: unknown };
      if (typeof body.detail === "string") message = body.detail;
    } catch {
      // keep the generic message
    }
    throw new ApiError(message, response.status);
  }
  return (await response.json()) as OverviewResponse;
}
