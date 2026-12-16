import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({ usePathname: vi.fn() }));

import { usePathname } from "next/navigation";
import { MainNav } from "../components/ui/MainNav";

afterEach(cleanup);

function renderAt(path: string) {
  vi.mocked(usePathname).mockReturnValue(path);
  render(<MainNav />);
}

describe("MainNav", () => {
  it("marks People as the current page on /people", () => {
    renderAt("/people");

    expect(screen.getByRole("link", { name: "People" }).getAttribute("aria-current")).toBe("page");
    expect(screen.getByRole("link", { name: "Overview" }).getAttribute("aria-current")).toBeNull();
  });

  it("marks Overview as current only on the home page", () => {
    renderAt("/");

    expect(screen.getByRole("link", { name: "Overview" }).getAttribute("aria-current")).toBe("page");
    expect(screen.getByRole("link", { name: "People" }).getAttribute("aria-current")).toBeNull();
  });
});