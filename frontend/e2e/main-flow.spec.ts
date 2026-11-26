import { expect, test } from "@playwright/test";

test("search → select rubrics → see top 8", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Remedy Finder" })).toBeVisible();
  await expect(page.getByText(/SAMPLE DATA/)).toBeVisible();

  const search = page.getByRole("searchbox", { name: "Search symptoms" });
  for (const [query, rubric] of [
    ["head pain", "HEAD > Pain"],
    ["nausea", "STOMACH > Nausea"],
    ["sleeplessness", "SLEEP > Sleeplessness"],
  ]) {
    await search.fill(query);
    await page.getByRole("button", { name: `Add ${rubric}`, exact: true }).click();
  }

  const chosen = page.getByRole("list", { name: "Chosen symptoms" });
  await expect(chosen.getByRole("listitem")).toHaveCount(3);
  await page
    .getByRole("group", { name: "How important is HEAD > Pain?" })
    .getByRole("button", { name: "Very important" })
    .click();

  const results = page.getByRole("list", { name: "Top remedies" }).getByRole("listitem");
  await expect(results).toHaveCount(8); // these 3 SAMPLE rubrics cover 10 remedies
  await expect(results.first()).toContainText("% match");
  await expect(results.first().getByRole("img", { name: /out of 5 stars/ })).toBeVisible();
  await expect(page.getByLabel("Medical disclaimer")).toBeVisible();

  await results.first().getByRole("button", { name: "Read about this remedy" }).click();
  await expect(page.getByRole("dialog")).toContainText("SAMPLE");
});
