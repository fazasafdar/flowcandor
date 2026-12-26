"use client";

import { useEffect, useState } from "react";

import { fetchOverview, type OverviewRequest } from "./api";
import type { OverviewResponse } from "./types";

export type OverviewState =
  | { status: "loading"; data: OverviewResponse | null; error: null }
  | { status: "ready"; data: OverviewResponse; error: null }
  | { status: "error"; data: OverviewResponse | null; error: Error };

/** Loads the overview for a period or a Custom range. Keeps the previous data visible while a new one loads. */
export function useOverview(request: OverviewRequest) {
  const [state, setState] = useState<OverviewState>({ status: "loading", data: null, error: null });
  const [attempt, setAttempt] = useState(0);

  // Plain values, so the effect re-runs only when the request really changes.
  const period = "period" in request ? request.period : undefined;
  const start = "period" in request ? undefined : request.start;
  const end = "period" in request ? undefined : request.end;

  useEffect(() => {
    const controller = new AbortController();
    setState((previous) => ({ status: "loading", data: previous.data, error: null }));
    fetchOverview(period ? { period } : { start, end }, controller.signal)
      .then((data) => setState({ status: "ready", data, error: null }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        const failure = error instanceof Error ? error : new Error("Something went wrong.");
        setState((previous) => ({ status: "error", data: previous.data, error: failure }));
      });
    return () => controller.abort();
  }, [period, start, end, attempt]);

  return { ...state, retry: () => setAttempt((count) => count + 1) };
}