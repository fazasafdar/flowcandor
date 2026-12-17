import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("../lib/api", () => ({ fetchPersonActivity: vi.fn() }));

import { fetchPersonActivity } from "../lib/api";
import type { PeriodCode, PersonActivityResponse } from "../lib/peopleTypes";
import { usePersonActivity } from "../lib/usePersonActivity";
import { SUMMARY, activityResponse } from "./fixtures/personActivity";

afterEach(() => {
  cleanup();
  vi.mocked(fetchPersonActivity).mockReset();
});

describe("usePersonActivity", () => {
  it("loads page 1 for the given person and period", async () => {
    vi.mocked(fetchPersonActivity).mockResolvedValue(activityResponse());

    const { result } = renderHook(() => usePersonActivity("demo-qa-1", "30d"));

    await waitFor(() => expect(result.current.status).toBe("ready"));
    expect(fetchPersonActivity).toHaveBeenCalledWith("demo-qa-1", "30d", 1, expect.anything());
  });

  it("asks for the records page it is given", async () => {
    vi.mocked(fetchPersonActivity).mockResolvedValue(activityResponse());

    const { result } = renderHook(() => usePersonActivity("demo-qa-1", "30d", 3));

    await waitFor(() => expect(result.current.status).toBe("ready"));
    expect(fetchPersonActivity).toHaveBeenCalledWith("demo-qa-1", "30d", 3, expect.anything());
  });

  it("asks again when the period changes, keeping the old figures until the new ones arrive", async () => {
    let resolveSecond: (value: PersonActivityResponse) => void = () => {};
    vi.mocked(fetchPersonActivity)
      .mockResolvedValueOnce(activityResponse())
      .mockImplementationOnce(
        () =>
          new Promise((resolve) => {
            resolveSecond = resolve;
          }),
      );

    const { result, rerender } = renderHook(({ period }) => usePersonActivity("demo-qa-1", period), {
      initialProps: { period: "7d" as PeriodCode },
    });
    await waitFor(() => expect(result.current.status).toBe("ready"));

    rerender({ period: "30d" });

    await waitFor(() => expect(result.current.status).toBe("loading"));
    expect(result.current.data?.summary.commits).toBe(128);

    act(() => {
      resolveSecond(activityResponse({ ...SUMMARY, commits: 5 }));
    });

    await waitFor(() => expect(result.current.data?.summary.commits).toBe(5));
    expect(fetchPersonActivity).toHaveBeenLastCalledWith("demo-qa-1", "30d", 1, expect.anything());
  });
});