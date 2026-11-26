import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { Repertorizer } from "@/components/Repertorizer";
import * as api from "@/lib/api/client";
import { headPain, headPainMorning, result } from "@/test/fixtures";

vi.mock("@/lib/api/client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api/client")>();
  return {
    ...actual,
    searchRubrics: vi.fn(),
    searchRemedies: vi.fn(),
    repertorize: vi.fn(),
    getDataset: vi.fn(),
    getRemedy: vi.fn(),
  };
});

const mocked = vi.mocked(api);

beforeEach(() => {
  vi.clearAllMocks();
  mocked.getDataset.mockResolvedValue({ name: "SAMPLE", is_sample: true, loaded_at: "2026-01-01T00:00:00Z" });
  mocked.searchRubrics.mockResolvedValue([headPain, headPainMorning]);
  mocked.repertorize.mockImplementation(async (rubrics) => ({
    results: [result({ selected: rubrics.length })],
    selected_count: rubrics.length,
    max_possible: rubrics.reduce((sum, r) => sum + 3 * (r.weight ?? 1), 0),
  }));
  mocked.searchRemedies.mockResolvedValue([{ id: 10, abbrev: "Smp-alp.", name: "SAMPLE Remedy Alpha" }]);
  mocked.getRemedy.mockResolvedValue({
    id: 10,
    abbrev: "Smp-alp.",
    name: "SAMPLE Remedy Alpha",
    sections: [{ heading: "Mind", body: "SAMPLE placeholder text." }],
  });
});

describe("Repertorizer main screen", () => {
  it("shows the sample banner, the data source and the disclaimer", async () => {
    render(<Repertorizer />);
    expect(await screen.findByText(/SAMPLE DATA/)).toBeInTheDocument();
    expect(screen.getAllByText("Data source: SAMPLE")[0]).toBeInTheDocument();
    expect(screen.getByLabelText("Medical disclaimer")).toBeInTheDocument();
  });

  it("search → add rubric → live results → change importance", async () => {
    const user = userEvent.setup();
    render(<Repertorizer />);

    await user.type(screen.getByRole("searchbox", { name: "Search symptoms" }), "head pain");
    await user.click(await screen.findByRole("button", { name: "Add HEAD > Pain" }));

    expect(screen.getByRole("button", { name: "HEAD > Pain already added" })).toBeDisabled();
    const results = await screen.findByRole("list", { name: "Top remedies" });
    expect(within(results).getByText("SAMPLE Remedy Alpha")).toBeInTheDocument();
    expect(mocked.repertorize).toHaveBeenLastCalledWith([{ rubric_id: 1, weight: 1 }]);

    const group = screen.getByRole("group", { name: /How important is HEAD > Pain/ });
    await user.click(within(group).getByRole("button", { name: "Very important" }));
    await waitFor(() =>
      expect(mocked.repertorize).toHaveBeenLastCalledWith([{ rubric_id: 1, weight: 3 }]),
    );
  });

  it("opens remedy information from a result", async () => {
    const user = userEvent.setup();
    render(<Repertorizer />);
    await user.type(screen.getByRole("searchbox", { name: "Search symptoms" }), "head");
    await user.click(await screen.findByRole("button", { name: "Add HEAD > Pain" }));
    await user.click(await screen.findByRole("button", { name: "Read about this remedy" }));

    const dialog = await screen.findByRole("dialog");
    expect(await within(dialog).findByText("SAMPLE placeholder text.")).toBeInTheDocument();
    expect(mocked.getRemedy).toHaveBeenCalledWith(10);
  });

  it("looks up a remedy by name and opens its text without choosing symptoms", async () => {
    const user = userEvent.setup();
    render(<Repertorizer />);
    await user.type(screen.getByRole("searchbox", { name: "Search remedies" }), "alpha");
    await user.click(await screen.findByRole("button", { name: "Read about SAMPLE Remedy Alpha" }));

    const dialog = await screen.findByRole("dialog");
    expect(await within(dialog).findByText("SAMPLE placeholder text.")).toBeInTheDocument();
    expect(mocked.searchRemedies).toHaveBeenLastCalledWith("alpha", expect.anything());
    expect(mocked.getRemedy).toHaveBeenCalledWith(10);
    expect(mocked.repertorize).not.toHaveBeenCalled();
  });

  it("clearing all symptoms removes results", async () => {
    const user = userEvent.setup();
    render(<Repertorizer />);
    await user.type(screen.getByRole("searchbox", { name: "Search symptoms" }), "head");
    await user.click(await screen.findByRole("button", { name: "Add HEAD > Pain" }));
    await screen.findByRole("list", { name: "Top remedies" });

    await user.click(screen.getByRole("button", { name: "Clear all" }));
    expect(screen.queryByRole("list", { name: "Top remedies" })).not.toBeInTheDocument();
    expect(screen.getByText(/Choose one or more symptoms/)).toBeInTheDocument();
  });

  it("shows a friendly error if results cannot be loaded", async () => {
    mocked.repertorize.mockRejectedValue(new api.ApiError("Something went wrong. Please try again."));
    const user = userEvent.setup();
    render(<Repertorizer />);
    await user.type(screen.getByRole("searchbox", { name: "Search symptoms" }), "head");
    await user.click(await screen.findByRole("button", { name: "Add HEAD > Pain" }));
    expect(await screen.findByText("Something went wrong. Please try again.")).toBeInTheDocument();
  });
});
