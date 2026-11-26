import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { Disclaimer } from "@/components/Disclaimer";
import { ResultsList } from "@/components/ResultsList";
import { SelectedRubrics } from "@/components/SelectedRubrics";
import { Stars } from "@/components/Stars";
import { headPain, headPainMorning, result } from "@/test/fixtures";

describe("Stars", () => {
  it("shows filled stars and an accessible label", () => {
    render(<Stars count={3} />);
    const stars = screen.getByRole("img", { name: "3 out of 5 stars" });
    expect(stars.textContent).toBe("★★★★★");
    expect(stars.firstElementChild?.textContent).toBe("★★★");
  });
});

describe("Disclaimer", () => {
  it("states the tool does not prescribe", () => {
    render(<Disclaimer />);
    expect(screen.getByLabelText("Medical disclaimer")).toHaveTextContent(/does not diagnose or prescribe/);
  });
});

describe("SelectedRubrics", () => {
  const handlers = () => ({ onWeightChange: vi.fn(), onRemove: vi.fn(), onClear: vi.fn() });

  it("shows an empty hint when nothing is chosen", () => {
    render(<SelectedRubrics items={[]} {...handlers()} />);
    expect(screen.getByText(/No symptoms chosen yet/)).toBeInTheDocument();
  });

  it("marks the current importance and reports changes", async () => {
    const h = handlers();
    render(<SelectedRubrics items={[{ rubric: headPain, weight: 2 }]} {...h} />);
    const group = screen.getByRole("group", { name: /How important is HEAD > Pain/ });
    expect(within(group).getByRole("button", { name: "Important" })).toHaveAttribute("aria-pressed", "true");
    expect(within(group).getByRole("button", { name: "Normal" })).toHaveAttribute("aria-pressed", "false");

    await userEvent.click(within(group).getByRole("button", { name: "Very important" }));
    expect(h.onWeightChange).toHaveBeenCalledWith(headPain.id, 3);
  });

  it("removes one or clears all", async () => {
    const h = handlers();
    render(
      <SelectedRubrics
        items={[
          { rubric: headPain, weight: 1 },
          { rubric: headPainMorning, weight: 1 },
        ]}
        {...h}
      />,
    );
    await userEvent.click(screen.getByRole("button", { name: "Remove HEAD > Pain > morning" }));
    expect(h.onRemove).toHaveBeenCalledWith(headPainMorning.id);
    await userEvent.click(screen.getByRole("button", { name: "Clear all" }));
    expect(h.onClear).toHaveBeenCalled();
  });
});

describe("ResultsList", () => {
  it("renders backend results in order with match details", async () => {
    const onOpen = vi.fn();
    render(
      <ResultsList
        results={[result(), result({ rank: 2, remedy_id: 11, name: "SAMPLE Remedy Beta", match_percent: 33.3, stars: 2, covered: 1 })]}
        onOpenRemedy={onOpen}
      />,
    );
    const items = within(screen.getByRole("list", { name: "Top remedies" })).getAllByRole("listitem");
    expect(items).toHaveLength(2);
    expect(items[0]).toHaveTextContent("SAMPLE Remedy Alpha");
    expect(items[0]).toHaveTextContent("88.9% match");
    expect(items[0]).toHaveTextContent("Found in 2 of 2 symptoms");
    expect(items[1]).toHaveTextContent("33.3% match");
    expect(within(items[1]).getByRole("img", { name: "2 out of 5 stars" })).toBeInTheDocument();

    await userEvent.click(within(items[1]).getByRole("button", { name: "Read about this remedy" }));
    expect(onOpen).toHaveBeenCalledWith(11);
  });
});
