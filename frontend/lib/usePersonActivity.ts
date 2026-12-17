"use client";

import { useEffect, useState } from "react";

import { fetchPersonActivity } from "./api";
import type { PeriodCode, PersonActivityResponse } from "./peopleTypes";

export type PersonActivityState =
  | { status: "loading"; data: PersonActivityResponse | null; error: null }
  | { status: "ready"; data: PersonActivityResponse; error: null }
  | { status: "error"; data: PersonActivityResponse | null; error: Error };

/**
 * Loads one person's activity for one period and one page of records.
 * Keeps the previous figures visible while a new period or page loads.
 * The page gives this a fresh start for each person (key={personRef}), so figures never carry across people.
 */
export function usePersonActivity(personRef: string, period: PeriodCode, page = 1) {
  const [state, setState] = useState<PersonActivityState>({ status: "loading", data: null, error: null });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setState((previous) => ({ status: "loading", data: previous.data, error: null }));
    fetchPersonActivity(personRef, period, page, controller.signal)
      .then((data) => setState({ status: "ready", data, error: null }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        const failure = error instanceof Error ? error : new Error("Something went wrong.");
        setState((previous) => ({ status: "error", data: previous.data, error: failure }));
      });
    return () => controller.abort();
  }, [personRef, period, page, attempt]);

  return { ...state, retry: () => setAttempt((count) => count + 1) };
}