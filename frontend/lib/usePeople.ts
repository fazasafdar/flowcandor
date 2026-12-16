"use client";

import { useEffect, useState } from "react";

import { fetchPeople } from "./api";
import type { PeopleResponse } from "./peopleTypes";

export type PeopleState =
  | { status: "loading"; data: null; error: null }
  | { status: "ready"; data: PeopleResponse; error: null }
  | { status: "error"; data: null; error: Error };

/** Loads the CEO's selector list once. retry() asks again after an error. */
export function usePeople() {
  const [state, setState] = useState<PeopleState>({ status: "loading", data: null, error: null });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setState({ status: "loading", data: null, error: null });
    fetchPeople(controller.signal)
      .then((data) => setState({ status: "ready", data, error: null }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        const failure = error instanceof Error ? error : new Error("Something went wrong.");
        setState({ status: "error", data: null, error: failure });
      });
    return () => controller.abort();
  }, [attempt]);

  return { ...state, retry: () => setAttempt((count) => count + 1) };
}