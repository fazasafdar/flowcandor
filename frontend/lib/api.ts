import type { PeopleResponse, PeriodCode, PersonActivityResponse } from "./peopleTypes";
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

/** The team's part of every API address, for example "/api/v1/teams/demo-team". */
function teamPath(): string {
  return `/api/v1/teams/${encodeURIComponent(TEAM_ID)}`;
}

/** Sends a GET request and returns the JSON answer. Every page uses this, so errors are handled one way. */
async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, {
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
  return (await response.json()) as T;
}

/** A period code (the backend works out the dates) or a Custom start/end range. */
export type OverviewRequest = { period: PeriodCode } | Partial<DateRange>;

export async function fetchOverview(request: OverviewRequest, signal?: AbortSignal): Promise<OverviewResponse> {
  const params = new URLSearchParams();
  if ("period" in request) {
    params.set("period", request.period);
  } else {
    if (request.start) params.set("start", request.start);
    if (request.end) params.set("end", request.end);
  }
  const query = params.size ? `?${params}` : "";
  return getJson<OverviewResponse>(`${teamPath()}/overview${query}`, signal);
}

/** The CEO's selector list: confirmed people, sorted by name, with no activity numbers. */
export function fetchPeople(signal?: AbortSignal): Promise<PeopleResponse> {
  return getJson<PeopleResponse>(`${teamPath()}/people`, signal);
}

/** One person's activity for one period: summary, current work and one page of records (50 per page). */
export function fetchPersonActivity(
  personRef: string,
  period: PeriodCode,
  page = 1,
  signal?: AbortSignal,
): Promise<PersonActivityResponse> {
  const params = new URLSearchParams({ period, page: String(page) });
  const path = `${teamPath()}/people/${encodeURIComponent(personRef)}/activity?${params}`;
  return getJson<PersonActivityResponse>(path, signal);
}