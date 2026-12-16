import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("../lib/api", () => ({ fetchPeople: vi.fn() }));

import { fetchPeople } from "../lib/api";
import type { PeopleResponse } from "../lib/peopleTypes";
import { usePeople } from "../lib/usePeople";

const SAMPLE: PeopleResponse = {
  meta: {
    team_id: "demo-team",
    team_name: "Demo team",
    data_source: { kind: "demo", label: "Sample data", disclaimer: "Generated sample data." },
  },
  people: [
    { ref: "demo-dev-1", display_name: "Demo Developer 1" },
    { ref: "demo-qa-1", display_name: "Demo QA 1" },
  ],
};

afterEach(() => {
  cleanup();
  vi.mocked(fetchPeople).mockReset();
});

describe("usePeople", () => {
  it("starts in the loading state, then gives the people list", async () => {
    vi.mocked(fetchPeople).mockResolvedValue(SAMPLE);

    const { result } = renderHook(() => usePeople());

    expect(result.current.status).toBe("loading");
    await waitFor(() => expect(result.current.status).toBe("ready"));
    expect(result.current.data?.people).toHaveLength(2);
  });

  it("reports a failed request as the error state, with its message", async () => {
    vi.mocked(fetchPeople).mockRejectedValue(new Error("The FlowCandor data service is not responding."));

    const { result } = renderHook(() => usePeople());

    await waitFor(() => expect(result.current.status).toBe("error"));
    expect(result.current.error?.message).toContain("not responding");
  });

  it("asks again when retry is called", async () => {
    vi.mocked(fetchPeople).mockRejectedValueOnce(new Error("Down")).mockResolvedValueOnce(SAMPLE);

    const { result } = renderHook(() => usePeople());
    await waitFor(() => expect(result.current.status).toBe("error"));

    act(() => {
      result.current.retry();
    });

    await waitFor(() => expect(result.current.status).toBe("ready"));
    expect(fetchPeople).toHaveBeenCalledTimes(2);
  });
});