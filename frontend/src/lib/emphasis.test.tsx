import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { renderEmphasis } from "@/lib/emphasis";

function html(text: string): string {
  return render(<p>{renderEmphasis(text)}</p>).container.innerHTML;
}

describe("renderEmphasis", () => {
  it("turns *text* into italics", () => {
    expect(html("A *burning* heat. *No thirst*.")).toBe(
      "<p>A <em>burning</em> heat. <em>No thirst</em>.</p>",
    );
  });

  it("leaves text without markers and lone asterisks as is", () => {
    expect(html("Plain text")).toBe("<p>Plain text</p>");
    expect(html("2 * 3 is six")).toBe("<p>2 * 3 is six</p>");
  });

  it("does not let source text inject HTML", () => {
    expect(html("*<b>x</b>*")).toBe("<p><em>&lt;b&gt;x&lt;/b&gt;</em></p>");
  });
});
