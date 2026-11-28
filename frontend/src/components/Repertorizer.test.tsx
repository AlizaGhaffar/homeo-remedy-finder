import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { Repertorizer } from "@/components/Repertorizer";
import * as api from "@/lib/api/client";
import { headPain, headPainMorning, result, searchAnswer } from "@/test/fixtures";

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
  mocked.searchRubrics.mockResolvedValue(searchAnswer([headPain, headPainMorning]));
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

describe("Sentence search", () => {
  it("shows each symptom of the sentence with what was searched and what was left out", async () => {
    const sleep = { id: 3, chapter: "SLEEP", path: "SLEEP > Sleeplessness", remedy_count: 4 };
    mocked.searchRubrics.mockResolvedValue({
      parts: [
        searchAnswer([headPain], { text: "mujhe sar dard xyz", unknown_words: ["xyz"], words: ["head", "pain", "xyz"] })
          .parts[0],
        searchAnswer([sleep], { text: "neend nahi aati", words: ["sleeplessness"], all_words_matched: false })
          .parts[0],
      ],
    });
    const user = userEvent.setup();
    render(<Repertorizer />);

    await user.type(screen.getByRole("searchbox", { name: "Search symptoms" }), "mujhe sar dard xyz aur neend nahi aati");

    const first = await screen.findByRole("list", { name: "Search results for mujhe sar dard xyz" });
    expect(within(first).getByRole("button", { name: "Add HEAD > Pain" })).toBeInTheDocument();
    expect(screen.getByText("head, pain")).toBeInTheDocument();
    expect(screen.getByText(/left out/)).toHaveTextContent("xyz");
    expect(screen.getByText(/Closest matches/)).toBeInTheDocument();
    const second = screen.getByRole("list", { name: "Search results for neend nahi aati" });
    await user.click(within(second).getByRole("button", { name: "Add SLEEP > Sleeplessness" }));
    expect(await screen.findByRole("list", { name: "Chosen symptoms" })).toHaveTextContent("SLEEP > Sleeplessness");
  });

  it("shows 5 rubrics per symptom when there are several, and all on request", async () => {
    const many = Array.from({ length: 7 }, (_, i) => ({ ...headPain, id: 100 + i, path: `HEAD > Pain > ${i}` }));
    mocked.searchRubrics.mockResolvedValue({
      parts: [searchAnswer(many).parts[0], searchAnswer([headPainMorning], { text: "subah" }).parts[0]],
    });
    const user = userEvent.setup();
    render(<Repertorizer />);
    await user.type(screen.getByRole("searchbox", { name: "Search symptoms" }), "sar dard aur subah");

    const first = await screen.findByRole("list", { name: "Search results for head pain" });
    expect(within(first).getAllByRole("listitem")).toHaveLength(5);
    await user.click(screen.getByRole("button", { name: /Show all 7/ }));
    expect(within(first).getAllByRole("listitem")).toHaveLength(7);
  });

  it("says when nothing matched", async () => {
    mocked.searchRubrics.mockResolvedValue(searchAnswer([], { unknown_words: ["zzzz"], words: ["zzzz"] }));
    const user = userEvent.setup();
    render(<Repertorizer />);
    await user.type(screen.getByRole("searchbox", { name: "Search symptoms" }), "zzzz");
    expect(await screen.findByText("No matching symptoms found.")).toBeInTheDocument();
    expect(screen.getByText(/left out/)).toHaveTextContent("zzzz");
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
