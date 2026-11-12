"use client";

import { useEffect, useState } from "react";

import { fetchOverview } from "./api";
import type { DateRange, OverviewResponse } from "./types";

export type OverviewState =
  | { status: "loading"; data: OverviewResponse | null; error: null }
  | { status: "ready"; data: OverviewResponse; error: null }
  | { status: "error"; data: OverviewResponse | null; error: Error };

/** Loads the overview for a range. Keeps the previous data visible while a new range loads. */
export function useOverview(range: Partial<DateRange>) {
  const [state, setState] = useState<OverviewState>({ status: "loading", data: null, error: null });
  const [attempt, setAttempt] = useState(0);
  const { start, end } = range;

  useEffect(() => {
    const controller = new AbortController();
    setState((previous) => ({ status: "loading", data: previous.data, error: null }));
    fetchOverview({ start, end }, controller.signal)
      .then((data) => setState({ status: "ready", data, error: null }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        const failure = error instanceof Error ? error : new Error("Something went wrong.");
        setState((previous) => ({ status: "error", data: previous.data, error: failure }));
      });
    return () => controller.abort();
  }, [start, end, attempt]);

  return { ...state, retry: () => setAttempt((count) => count + 1) };
}
